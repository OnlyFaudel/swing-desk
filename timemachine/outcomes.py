"""Outcomes: what happened after a frame (Blueprint v2, Dec 9 2026). Kept apart from frames on purpose.

frames.py never imports this module and a frame never carries an outcome (leak_check refuses one). A contestant gets
frames; only the scorer gets outcomes.

A frame fills at a price nobody had when it was built: the open (pre), the 10:00 price (am), the next open (eve). A
window of h sessions runs from that fill to the close of the h-th session, counting the fill's own. So one session from
the morning frame is "by today's close", and from the evening frame "by tomorrow's close".

The target is relative: did the name beat the MEDIAN move of the field over the same window? Half the field does, by
construction, whatever the market did. A contestant that leans one way (the agents said "down" 85% of the time while
80% of the field rose) scores nothing for it; only telling the names apart does.

Moves are ratios inside one file on one day, chained with the daily file's returns: (1+ret)/(1+ron) for an open fill,
the intraday file's close over its own 10:00 price for the am fill. Never a level from one file over a level from the
other: the daily file is adjusted for dividends and splits and data/intraday is not.
"""
import bisect
import statistics

from . import frames as F

HORIZONS = (1, 5, 10)
RIPE_SHARE = 0.9  # a window counts once nine in ten of the field have a move for it


def _first_leg(prices, t, day, point):
    """The move from the fill to that day's close, as a fraction; None when a piece is missing."""
    if point == "open":
        r = (prices.daily.get(t) or {}).get(day) or {}
        ret, ron = F._f(r.get("ret")), F._f(r.get("ron"))
        return None if ret is None or ron is None or ron <= -1 else (1.0 + ret) / (1.0 + ron) - 1.0
    r = (prices.intra.get(t) or {}).get(day) or {}
    a, c = F._f(r.get(point)), F._f(r.get("close"))
    return c / a - 1.0 if a and c else None


def moves(prices, day, kind, field, horizons=HORIZONS):
    """{h: {"last": the window's last session, "r": {ticker: move as a fraction}} or None while it isn't ripe}, and
    the fill's session."""
    m = F.MOMENTS[kind]
    S = prices.sessions
    i = bisect.bisect_left(S, day)
    if i >= len(S) or S[i] != day:
        raise ValueError(f"{day} is not a session in these prices")
    f = i + (1 if m["session"] == "next" else 0)
    out = {}
    for h in horizons:
        last = f + h - 1
        if last >= len(S):
            out[h] = None
            continue
        r = {}
        for t in field:
            first = _first_leg(prices, t, S[f], m["fill"])
            rest = [F._f(((prices.daily.get(t) or {}).get(S[k]) or {}).get("ret")) for k in range(f + 1, last + 1)]
            if first is None or any(x is None for x in rest):
                continue
            v = 1.0 + first
            for x in rest:
                v *= 1.0 + x
            r[t] = v - 1.0
        out[h] = {"last": S[last], "r": r} if len(r) >= RIPE_SHARE * len(field) and len(r) >= 2 else None
    return (S[f] if f < len(S) else None), out


def target(r):
    """1 for a name that beat the field's median move, 0 for one that didn't, one half for a name exactly on it."""
    med = statistics.median(r.values())
    return med, {t: (1.0 if v > med else 0.0 if v < med else 0.5) for t, v in r.items()}


def of_frame(prices, frame, horizons=HORIZONS):
    """The outcome file for one frame: per horizon the moves in percent, the field's median and mean, and the target.
    A horizon that isn't ripe is null."""
    fill_day, mv = moves(prices, frame["day"], frame["kind"], frame["field"], horizons)
    out = {"v": 0, "frame": frame["hash"], "t": frame["t"], "day": frame["day"], "kind": frame["kind"],
           "fill": {"session": fill_day, "point": frame["fill"]["point"]}, "h": {}}
    for h in horizons:
        if mv[h] is None:
            out["h"][str(h)] = None
            continue
        r = mv[h]["r"]
        med, y = target(r)
        out["h"][str(h)] = {"last": mv[h]["last"], "n": len(r), "median": round(100 * med, 4),
                            "mean": round(100 * statistics.fmean(r.values()), 4),
                            "r": {t: round(100 * v, 4) for t, v in sorted(r.items())}, "y": dict(sorted(y.items()))}
    return out
