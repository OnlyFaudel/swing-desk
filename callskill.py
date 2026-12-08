"""Calls against the field and the base rate, in shadow (Blueprint v1, item 1; Dec 8 2026).

Faudel, Dec 7: "+189% only counts as skill if it beat holding them." The same holds for a call. grading.py scores a call
on the claim as made and its probability against a coin flip. In a field where four stocks in five rose, a coin flip is
the wrong yardstick: "up" is right most days for knowing nothing, and "down" is wrong most days however good the
reason. Regraded on Dec 8: 87% of the agents' calls said down while 82% of the field's stocks went up.

So every graded call gets three more numbers here, from the official daily prices, over one window for the stock and for
its field (the 84 stocks, pattern_lab.universe "all"; the called stock left out):

  the window   from the last close on or before the call's date to the close of its last session (the same last session
               the grade uses: run.sessions_after). A call made during a session is measured from that day's close: the
               part of the move it could not have seen coming is the only part counted.
  base rate    the share of field stocks that moved the called way over that window (by more than 0.2%, the grade's own
               threshold): what calling that direction on a random field stock would have scored.
  edge         the stock's move minus the field's average move, signed by the call: did the agent pick a stock that did
               better (up) or worse (down) than just holding the field? Picking skill, like an island's.

Per seat: how often it was right next to the base rate (plain counts over its calls), the share of its calls that said
down next to the share of the field that rose, and the edge with its t against the luck bar for the number of seats
measured (trialbox.bar). The t counts each call day once, since calls on one day rise and fall together; the verdict
comes from the edge alone and stays "too early" under 10 call days.

Shadow: st["call_skill"] is written once a day and posted once a week. Nothing reads it. The grades that set each
agent's say, the rewrites and the sizes are untouched (grading.py, sizing.py) until a test says to swap the yardstick.
Percentages only: nothing here carries a price.
"""
import datetime as dt
import math

MIN_MOVE = 0.002   # a move under 0.2% is nobody's hit (grading.grade)
MIN_FIELD = 20     # field stocks with prices over the whole window, or the call is left out
MIN_DAYS = 10      # call days before a seat gets a verdict
KEEP_DAYS = 120    # calendar days of calls in the measure
RUN_AFTER = dt.time(6, 0)   # once a day, when last evening's official prices are in
POST_AFTER = dt.time(9, 0)  # Saturdays


def field_of(cfg):
    import pattern_lab
    return list(pattern_lab.universe(cfg or {})["all"])


def _load(tickers, start, end):
    import officialdaily
    return officialdaily.load(sorted(tickers), start=start, end=end, field="ret")


def _moves(ret):
    """ret: frame of adjusted close-to-close returns (fractions), rows = sessions. Returns (days, tickers, move) where
    move(a, b) is each ticker's move from the close of row a to the close of row b (NaN if any day inside is missing)."""
    import numpy as np
    days = [str(d)[:10] for d in ret.index]
    lr = np.log1p(ret.values.astype(float))
    gaps = np.isnan(lr).cumsum(axis=0)
    cum = np.nancumsum(lr, axis=0)

    def move(a, b):
        m = np.expm1(cum[b] - cum[a])
        m[(gaps[b] - gaps[a]) > 0] = np.nan
        return m
    return days, list(ret.columns), move


def window(days, date, n):
    """(a, b): rows of the last close on or before `date` and of the call's last session (n sessions after the first
    session on or after `date`). None when the last session isn't in the prices yet."""
    import bisect
    date = str(date)[:10]
    a = bisect.bisect_right(days, date) - 1          # last session on or before the call
    first = bisect.bisect_left(days, date)           # first session on or after it
    b = first + int(n)
    if a < 0 or b >= len(days) or b <= a:
        return None
    return a, b


def measure(calls, ret, field):
    """One row per graded call on a field stock whose window is complete."""
    import numpy as np
    if ret is None or len(ret) < 2:
        return []
    days, cols, move = _moves(ret)
    col = {t: j for j, t in enumerate(cols)}
    fidx = [col[t] for t in field if t in col]
    rows = []
    for c in calls:
        t = c.get("ticker")
        if c.get("result") not in ("right", "wrong") or c.get("direction") not in ("up", "down") or t not in col or t not in field:
            continue
        w = window(days, c.get("date"), c.get("days") or 0)
        if not w:
            continue
        m = move(*w)
        me = m[col[t]]
        others = np.array([m[j] for j in fidx if j != col[t]])
        others = others[~np.isnan(others)]
        if me != me or len(others) < MIN_FIELD:
            continue
        up = c["direction"] == "up"
        sgn = 1.0 if up else -1.0
        base = float(((others > MIN_MOVE) if up else (others < -MIN_MOVE)).mean())
        rows.append({"role": c.get("role"), "date": str(c.get("date"))[:10], "down": not up,
                     "hit": 1.0 if sgn * me > MIN_MOVE else 0.0, "base": base,
                     "field_up": float((others > MIN_MOVE).mean()),
                     "edge": sgn * (float(me) - float(others.mean())) * 100})
    return rows


def _t(by_day):
    """t of the daily means (calls on one day count once)."""
    k = len(by_day)
    if k < 3:
        return None
    mu = sum(by_day) / k
    var = sum((x - mu) ** 2 for x in by_day) / (k - 1)
    if var <= 1e-12 * max(1.0, mu * mu):  # every day the same: no spread to measure against
        return None
    return mu / math.sqrt(var / k)


def summarize(rows, bar):
    """A seat's record from its rows: hits above the base rate, edge against the field, its lean, a verdict."""
    if not rows:
        return None
    by = {}
    for r in rows:
        by.setdefault(r["date"], []).append(r)
    mean = lambda xs: sum(xs) / len(xs)
    d_hit = [mean([r["hit"] for r in v]) for v in by.values()]
    d_base = [mean([r["base"] for r in v]) for v in by.values()]
    d_above = [h - b for h, b in zip(d_hit, d_base)]
    d_edge = [mean([r["edge"] for r in v]) for v in by.values()]
    n, k = len(rows), len(by)
    # counts are over calls; the two tests count each call day once (calls on one day rise and fall together)
    rec = {"calls": n, "days": k,
           "down_pct": round(100 * mean([1.0 if r["down"] else 0.0 for r in rows])),
           "field_up_pct": round(100 * mean([r["field_up"] for r in rows])),
           "hit_pct": round(100 * mean([r["hit"] for r in rows])),
           "base_pct": round(100 * mean([r["base"] for r in rows])),
           "above_base_by_day_pts": round(100 * mean(d_above), 1),
           "edge_pct": round(mean(d_edge), 2)}
    ta, te = _t(d_above), _t(d_edge)
    rec["above_base_t"] = None if ta is None else round(ta, 2)
    rec["edge_t"] = None if te is None else round(te, 2)
    if k < MIN_DAYS or te is None:
        rec["verdict"] = f"too early ({k} call day{'s' if k != 1 else ''}; needs {MIN_DAYS})"
    elif te >= bar:
        rec["verdict"] = "picks better than its field"
    elif te <= -bar:
        rec["verdict"] = "picks worse than its field"
    else:
        rec["verdict"] = "no skill shown yet"
    if rec["down_pct"] >= 70 and rec["field_up_pct"] >= 60:
        rec["lean"] = "leans down in a rising field"
    elif rec["down_pct"] <= 30 and rec["field_up_pct"] <= 40:
        rec["lean"] = "leans up in a falling field"
    return rec


def build(st, cfg, today, load=None):
    """The whole view from the graded calls of the last KEEP_DAYS days."""
    import trialbox
    today = str(today)[:10]
    since = str(dt.date.fromisoformat(today) - dt.timedelta(days=KEEP_DAYS))
    calls = [c for c in st.get("calls") or [] if c.get("result") in ("right", "wrong") and since <= str(c.get("date"))[:10] <= today]
    view = {"as_of": today, "shadow": True, "graded": len(calls),
            "note": "Beside the grades that set say and size; nothing reads these numbers yet (callskill.py)."}
    if not calls:
        view["why"] = "no graded calls yet"
        return view
    field = field_of(cfg)
    first = min(str(c["date"])[:10] for c in calls)
    start = str(dt.date.fromisoformat(first) - dt.timedelta(days=10))
    try:
        ret = (load or _load)(set(field), start, today)
    except Exception as e:
        view["why"] = f"prices not read ({type(e).__name__})"
        return view
    rows = measure(calls, ret, set(field))
    if not rows:
        view["why"] = "no call has a complete window in the official prices yet"
        return view
    roles = sorted({r["role"] for r in rows if r["role"]})
    bar = trialbox.bar(n=max(len(roles), 2))
    view.update({"since": first, "field": len(field), "bar": bar, "measured": len(rows),
                 "all": summarize(rows, bar),
                 "roles": {role: summarize([r for r in rows if r["role"] == role], bar) for role in roles}})
    return view


def line(view):
    """The weekly post, in plain words. Percentages only."""
    a = (view or {}).get("all")
    if not a:
        return None
    seats = sorted(((r, v) for r, v in (view.get("roles") or {}).items() if v and v["calls"] >= 8 and v.get("edge_t") is not None),
                   key=lambda x: -x[1]["edge_pct"])
    txt = (f"Calls against the field, in shadow: {view['measured']} graded calls on {a['days']} days since {view['since']}. "
           f"{a['down_pct']}% said down while {a['field_up_pct']}% of our {view['field']} stocks rose. "
           f"They were right {a['hit_pct']}% of the time; calling the same direction on a random stock of the field is right {a['base_pct']}%. "
           f"Against the field, the called stocks made {a['edge_pct']:+.2f}%"
           + (f" (t {a['edge_t']:+.2f}; the bar is {view['bar']})" if a.get("edge_t") is not None else "")
           + f": {a['verdict']}.")
    if seats:
        txt += " By seat: " + ", ".join(f"{r} {v['edge_pct']:+.2f}% (t {v['edge_t']:+.1f}, {v['days']} days)" for r, v in seats[:6]) + "."
    return txt + " Nothing uses these numbers yet: they run beside the grades that set each seat's say and size."


def tick(st, cfg, now, post=None, load=None):
    """Once a day after 6 AM New York time: rebuild st["call_skill"]. One post the first time, then Saturdays."""
    if now.time() < RUN_AFTER:
        return None
    today = str(now.date())
    flags = st.setdefault("flags", {})
    view = st.get("call_skill")
    if flags.get("callskill") != today:
        view = build(st, cfg, today, load)
        st["call_skill"] = view
        flags["callskill"] = today
    week = "%d-W%02d" % now.isocalendar()[:2]
    due = not flags.get("callskill_post") or (now.weekday() == 5 and now.time() >= POST_AFTER and flags.get("callskill_post") != week)
    if post and due and view and view.get("all"):
        txt = line(view)
        if txt:
            post(txt)
            flags["callskill_post"] = week
    return view
