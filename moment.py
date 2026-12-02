"""Conditions like now: press or back off (Faudel, Dec 1 2026): "Test whether our setups are stronger in conditions like
now: the sector down 50%+, uranium's term price at a record, a rebound underway. If they are, press harder in exactly
those conditions and back off when they stop working."

The test (research/round117_moment_conditions.py, official prices 2016-Nov 2026, 72 trials, luck bar 2.92): bets made
while the uranium miners were 40%+ below their 2-year high averaged +6.3% against +1.8% otherwise, across 6 separate
years. The average itself is solid (t 3.3), but the difference from normal times is t 2.3, under the bar, and no single
setup clears it. Suggestive, not proven: nothing presses yet. "50% down" alone happened only in 2020 and now, and a
record term price only now, so those can't be tested on their own.

The live rule, fixed in advance so it can't be fitted after the fact:
- DEEP: the miners (equal-weight CCJ, UEC, DNN, UUUU, NXE, official adjusted prices) at least 40% below their 2-year
  high at the close before the buy.
- PRESS a setup one earned-sizing tier up (hard caps unchanged) while DEEP holds, once its DEEP bets (2016-26 history
  plus live paper bets, one per setup-week) beat its other bets with t >= the luck bar of family moment_conditions, the
  DEEP bets alone have t >= the bar, there are 8+ of them and they span 2+ separate years.
- BACK OFF one tier while DEEP holds when the setup's last 6 live bets in DEEP average below zero (4+ graded). A pressed
  setup that starts losing drops straight back.
- Outside DEEP nothing changes.
"""
import datetime as dt
import math
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
MINERS = ["CCJ", "UEC", "DNN", "UUUU", "NXE"]
DEEP = -0.40
FAMILY = "moment_conditions"
MIN_IN, MIN_YEARS, LAST, LAST_MIN = 8, 2, 6, 4
_C = {}


CACHE = os.path.join(ROOT, "memory", "moment_series.json")


def series(today=None, rebuild=False):
    """{date: (drawdown vs the 2-year high, rise off the 60-day low)} for the miners index. Built from the official daily
    files once a day (the evening tick) and kept in memory/moment_series.json, so a buy never waits for it."""
    import json
    today = today or dt.date.today()
    if not rebuild and _C.get("day") == str(today) and _C.get("s") is not None:
        return _C["s"]
    if not rebuild:
        try:
            f = json.load(open(CACHE))
            last = max(f["s"]) if f.get("s") else ""
            if f.get("built") and (today - dt.date.fromisoformat(f["built"])).days <= 4 and last:
                s = {k: tuple(v) for k, v in f["s"].items()}
                _C.update(day=str(today), s=s, days=sorted(s))
                return s
        except Exception:
            pass
    import officialdaily as od
    R = od.load(MINERS, "2014-01-01", str(today), "ret")
    if R is None or not len(R):
        return {}
    R = R.reindex(columns=MINERS).fillna(0)
    idx = (1 + R.mean(axis=1)).cumprod()
    dd = idx / idx.rolling(504, min_periods=120).max() - 1
    reb = idx / idx.rolling(60, min_periods=20).min() - 1
    s = {str(d.date()): (None if dd[d] != dd[d] else round(float(dd[d]), 5), None if reb[d] != reb[d] else round(float(reb[d]), 5))
         for d in idx.index}
    _C.update(day=str(today), s=s, days=sorted(s))
    try:
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        json.dump({"built": str(today), "about": "moment.py: the uranium miners' drawdown vs their 2-year high and rise off the "
                   "60-day low, per trading day (official prices)", "s": s}, open(CACHE + ".tmp", "w"))
        os.replace(CACHE + ".tmp", CACHE)
    except Exception:
        pass
    return s


def before(day, s=None):
    """The miners' state at the last close before `day`."""
    s = s if s is not None else series()
    days = _C.get("days") or sorted(s)
    import bisect
    i = bisect.bisect_left(days, str(day)[:10]) - 1
    return s[days[i]] if i >= 0 else (None, None)


def deep(day, s=None):
    d, _ = before(day, s)
    return d is not None and d <= DEEP


def _week_start(week):
    y, w = str(week).split("-W")
    return dt.date.fromisocalendar(int(y), int(w), 1)


def _t(x):
    n = len(x)
    if n < 2:
        return None
    m = sum(x) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1))
    return m / (sd / math.sqrt(n)) if sd > 0 else None


def _welch(a, b):
    if len(a) < 2 or len(b) < 2:
        return None
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    va = sum((v - ma) ** 2 for v in a) / (len(a) - 1)
    vb = sum((v - mb) ** 2 for v in b) / (len(b) - 1)
    se = math.sqrt(va / len(a) + vb / len(b))
    return (ma - mb) / se if se > 0 else None


def evidence(st, setup, today, cfg=None):
    """The setup's bets split by DEEP at their week's start: history (before the cutover) plus live paper bets."""
    import sizing
    c = sizing.cfg_of(cfg)
    s = series(today)
    hist = [b for b in (sizing.history().get(setup) or []) if b.get("closed", "") < c["cutover"]]
    live = sizing.live_bets(st, setup, c["cutover"], today)
    rows = [{**b, "deep": deep(_week_start(b["week"]), s)} for b in hist + live]
    a = [r["ret"] for r in rows if r["deep"]]
    b = [r["ret"] for r in rows if not r["deep"]]
    bar_ = sizing.bar(FAMILY)
    t_in, t_diff = _t(a), _welch(a, b)
    years = sorted({r["week"][:4] for r in rows if r["deep"]})
    ok = len(a) >= MIN_IN and len(years) >= MIN_YEARS and (t_in or 0) >= bar_ and (t_diff or 0) >= bar_
    live_deep = [r["ret"] for r in rows if r.get("live") and r["deep"]][-LAST:]
    return {"n_deep": len(a), "n_other": len(b), "years": years, "mean_deep_pct": round(100 * sum(a) / len(a), 2) if a else None,
            "mean_other_pct": round(100 * sum(b) / len(b), 2) if b else None, "t_deep": None if t_in is None else round(t_in, 2),
            "t_diff": None if t_diff is None else round(t_diff, 2), "bar": round(bar_, 2), "proven": ok,
            "live_deep": len(live_deep), "live_deep_mean_pct": round(100 * sum(live_deep) / len(live_deep), 2) if live_deep else None}


def adjust(st, setup, today, cfg=None):
    """+1 (press), 0, or -1 (back off) earned-sizing tiers for this setup today, and why. Cached for the day."""
    M = st.setdefault("moment", {})
    if M.get("day") != str(today):
        M.clear()
        M["day"] = str(today)
    hit = (M.get("setups") or {}).get(setup)
    if hit is not None:
        return hit["adj"], hit["why"]
    try:
        on = deep(today)
        ev = evidence(st, setup, today, cfg) if on else None
    except Exception as e:
        on, ev = False, None
        M["error"] = f"{type(e).__name__}: {str(e)[:80]}"
    adj, why = 0, "not in a deep sector drawdown: normal sizes" if not on else ""
    if ev:
        backing = ev["live_deep"] >= LAST_MIN and (ev["live_deep_mean_pct"] or 0) < 0
        if backing:
            adj, why = -1, (f"back off: its last {ev['live_deep']} live bets in deep drawdowns average {ev['live_deep_mean_pct']:+.1f}%")
        elif ev["proven"]:
            adj, why = 1, (f"press: in deep drawdowns its bets average {ev['mean_deep_pct']:+.1f}% vs {ev['mean_other_pct']:+.1f}% "
                           f"(t {ev['t_diff']} vs bar {ev['bar']}, {ev['n_deep']} bets, {len(ev['years'])} years)")
        else:
            why = (f"normal: deep-drawdown bets {ev['mean_deep_pct'] if ev['mean_deep_pct'] is not None else '-'}% vs "
                   f"{ev['mean_other_pct'] if ev['mean_other_pct'] is not None else '-'}% otherwise, t {ev['t_diff']} under the bar {ev['bar']} "
                   f"({ev['n_deep']} bets)")
    M.setdefault("setups", {})[setup] = {"adj": adj, "why": why, "evidence": ev}
    return adj, why


def view(st, today, setups=None, cfg=None):
    """Conditions now and each setup's press / normal / back off, for the pre-open post and the page."""
    import sizing
    s = series(today)
    d, r = before(today + dt.timedelta(days=1), s)
    out = {"date": str(today), "deep": d is not None and d <= DEEP,
           "miners_vs_2y_high_pct": None if d is None else round(d * 100, 1),
           "miners_off_60d_low_pct": None if r is None else round(r * 100, 1), "setups": {}}
    try:
        import json
        u = json.load(open(os.path.join(ROOT, "memory", "intel", "uranium_price.json")))
        lt = u.get("long_term") or {}
        ks = sorted(lt)
        if ks:
            last = lt[ks[-1]]
            out["term"] = {"month": ks[-1], "usd": last, "record": last >= max(lt.values()) - 1e-9,
                           "high_36m": last >= max(lt[k] for k in ks[-36:]) - 1e-9}
    except Exception:
        pass
    for k in setups or [k for k, v in sizing.SETUPS.items() if not v.get("team")]:
        adj, why = adjust(st, k, today + dt.timedelta(days=1), cfg) if out["deep"] else (0, "normal sizes (not in a deep drawdown)")
        out["setups"][k] = {"action": {1: "press", -1: "back off"}.get(adj, "normal"), "why": why,
                            "name": (sizing.SETUPS.get(k) or {}).get("name", k)}
    return out
