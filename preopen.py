"""Before the open (Faudel, Dec 1 2026): "Every evening before the open, post what conditions we're in, which setups should
press or back off, and what the team is improving next."

Posted by code (no AI cost) at 8:45 PM New York on evenings before a trading day:
- Conditions: the market's weather (conditions.py: uranium trend, VIX calm/nervous/panicky, S&P trend) and the sector's
  (moment.py: the uranium miners vs their 2-year high and off their 60-day low, the term price).
- Setups: each one's size tomorrow (earned-sizing tier) and whether it presses or backs off in these conditions, why.
- Next: what the team is improving next (research/improver/next.json, written by the Improver every run).
"""
import datetime as dt
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
NEXT = os.path.join(ROOT, "research", "improver", "next.json")
POST_AT = dt.time(20, 45)


def next_session(today, is_holiday=None):
    d = today + dt.timedelta(days=1)
    while d.weekday() >= 5 or (is_holiday and is_holiday(d)):
        d += dt.timedelta(days=1)
    return d


def improving(limit=3):
    """[(what, why)] from the Improver's queue, most important first."""
    try:
        d = json.load(open(NEXT))
    except Exception:
        return []
    items = d.get("items") if isinstance(d, dict) else d
    out = []
    for x in items or []:
        if isinstance(x, dict) and x.get("what") and str(x.get("status", "open")) in ("open", "testing", "next"):
            out.append((str(x["what"])[:140], str(x.get("why") or "")[:140]))
    return out[:limit]


def build(st, today, tiers, mview, weather, nxt, events_=None):
    """The post text. tiers: sizing.table rows; mview: moment.view; weather: conditions.label text; events_: tomorrow's
    events with their cards' verdicts and the team's registered odds (events.tomorrow_lines)."""
    day = next_session(today)
    lines = [f"Before the open, {day:%a %b} {day.day}."]
    sec = []
    if mview.get("miners_vs_2y_high_pct") is not None:
        sec.append(f"uranium miners {mview['miners_vs_2y_high_pct']:+.0f}% from their 2-year high and "
                   f"{mview.get('miners_off_60d_low_pct', 0):+.0f}% off their 60-day low")
    t = mview.get("term") or {}
    if t.get("usd"):
        sec.append(f"term price ${t['usd']:.2f} ({t['month']}{', a record' if t.get('record') else (', a 3-year high' if t.get('high_36m') else '')})")
    lines.append("Conditions: " + "; ".join([weather] + sec) + "."
                 + (" That's a deep sector drawdown: setups proven stronger in these conditions press, losing ones back off." if mview.get("deep") else ""))
    if events_ is not None:
        lines.append("Events (official times, New York; the team's odds are registered now and graded tomorrow evening): "
                     + ("; ".join(events_) if events_ else "none on the official calendars") + ".")
    acts = mview.get("setups") or {}
    pressed = [f"{v['name']} ({v['why'].split(': ', 1)[-1]})" for v in acts.values() if v["action"] == "press"]
    backed = [f"{v['name']} ({v['why'].split(': ', 1)[-1]})" for v in acts.values() if v["action"] == "back off"]
    if pressed:
        lines.append("Press: " + "; ".join(pressed) + ".")
    if backed:
        lines.append("Back off: " + "; ".join(backed) + ".")
    if mview.get("deep") and not pressed and not backed:
        sd = acts.get("sharp_drop") or {}
        lines.append("Press or back off: none yet. No setup is proven stronger in deep drawdowns (2016-26 test: bets averaged "
                     "+6.3% vs +1.8% otherwise, but t 2.3 is under the luck bar); live bets in these conditions keep adding evidence."
                     + (f" Closest: Sharp drop, {sd['why'].split(': ', 1)[-1]}." if sd.get("why", "").startswith("normal:") else ""))
    if tiers:
        by = {}
        for r in tiers:
            by.setdefault(r["tier_name"], []).append(r["name"])
        lines.append("Sizes: " + "; ".join(f"{k} ({', '.join(v)})" for k, v in by.items() if v) + ".")
    if nxt:
        lines.append("Improving next: " + "; ".join(f"{w}" + (f": {y}" if y else "") for w, y in nxt) + ".")
    else:
        lines.append("Improving next: the Improver's first run picks from today's misses, skips, exits and sizing.")
    return "\n".join(lines)


def tick(st, now, cfg, post, is_holiday=None):
    """Evenings before a trading day, once."""
    today = now.date()
    if now.time() < POST_AT or st["flags"].get(f"preopen:{today}"):
        return None
    nxt_day = today + dt.timedelta(days=1)  # the evening before a trading day: Sunday to Thursday, not before a holiday
    if nxt_day.weekday() >= 5 or (is_holiday and is_holiday(nxt_day)):
        return None
    st["flags"][f"preopen:{today}"] = True
    import conditions
    import moment
    import sizing
    try:
        moment.series(today, rebuild=True)
    except Exception as e:
        print("moment series", type(e).__name__, str(e)[:100])
    mview = moment.view(st, today, cfg=cfg)
    tiers = [r for r in sizing.table(st, nxt_day, cfg) if r["setup"] not in ("conviction", "team_idea")]
    try:
        weather = conditions.label(conditions.tag(today))
    except Exception:
        weather = "market weather unknown"
    try:
        import events
        ev = events.tomorrow_lines(st, today, is_holiday)
    except Exception as e:
        ev = [f"event calendar unreadable ({type(e).__name__})"]
    txt = build(st, today, tiers, mview, weather, improving(), ev)
    st["preopen_view"] = {"date": str(today), "for": str(nxt_day), "text": txt, "deep": mview.get("deep"),
                          "actions": {k: v["action"] for k, v in (mview.get("setups") or {}).items()}}
    post(txt)
    return txt
