"""Catalyst calendar: the dated events that move our stocks, in one list for the team and the page.

Sources: each company's next earnings date, and every reminder the team has written (DOE awards, NRC decisions, PJM
auctions, votes, contract deadlines...). Tested 2010-2026 on 442 earnings: the reaction day moves 4.5% on average either
way and there is no reliable drift afterwards (big up reactions faded -1.6% vs the group over 5 days, but the halves
disagree), so the bot steps aside before earnings instead of betting on them.
"""
import datetime as dt
import market, desk_memory


# Fed decision days (2 pm ET, from federalreserve.gov). Tested 2019-2026, 62 decisions: our 10 stocks rose +0.64% on the
# day vs +0.14% on a normal day (both halves agree, +0.73/+0.56) but that's within noise (t about 1.3), and the 3 days
# before were weaker than normal (halves disagree). Context for the team, not a trading rule.
FOMC = ["2026-12-09", "2027-01-27"]

# Market calendar notes with tested history (research/trial_ledger.json: thanksgiving_week). Context, not rules.
CALENDAR = [
    {"date": "2026-11-25", "what": "Wednesday before Thanksgiving. Since 1996 the S&P rose Fri->Wed of this week 73% of years (+0.69% vs +0.14% "
     "normal); our 10 +1.8% (2008-25, up 67%)."},
    {"date": "2026-11-26", "what": "Thanksgiving: market closed."},
    {"date": "2026-12-15", "what": "PJM 2029/30 capacity auction closes (price floor and cap apply). Matters for TLN, VST, CEG. No FERC ruling found "
                                  "on the new delay request as of Nov 25; assume it goes ahead.", "kind": "macro"},
    {"date": "2026-11-27", "what": "Black Friday: market closes at 1 pm, volume about half of normal. Black Friday close -> Monday has been weak: "
     "S&P up only 40% of 30 years, our 10 -0.5%, power trio -1.7% (down 6 of 7 years since 2019)."},
    {"date": "2026-11-30", "what": "Monday after Thanksgiving. Power trio over the next 2 weeks: -4.1% on average since 2019 (up 2 of 7 years); "
     "miners +1.5% (2008-25). Year-end bounce trades start Dec 18."},
]


# reminder wording that refers to a resting order or a setup's buy window: stale once no order is live for that stock
ORDER_WORDS = ("resting buy", "resting order", "resting entry", "resting limit", "buy window", "setup expires", "setup window",
               "valid until", "cancelled buy", "canceled buy", "window for the cancel")
EXIT_WORDS = ("sell date", "exit date", "exits on this date", "position exits", "trade sell", "sell at +10%", "sell near the close on")
MAX_REMINDERS_PER_DAY = 4  # the team's own reminders (2 per stock a day); earnings, calendar and Fed days are never capped

def upcoming(tickers, days=45, today=None, live_orders=None, held=None):
    """live_orders: tickers with an order resting right now. Reminders about a 'resting buy/order' on any other ticker are
    stale (the order was canceled, filled or expired) and are dropped, so agents stop asking about orders that don't exist."""
    today = today or dt.date.today()
    end = str(today + dt.timedelta(days=days))
    out = []
    for t in tickers:
        try:
            d = market.next_earnings(t)
        except Exception:
            d = None
        if d and str(today) <= d <= end:
            out.append({"date": d, "ticker": t, "what": f"{t} earnings (moves about 4-5% either way on the day)", "kind": "earnings"})
    kept, per_day = [], {}
    for w in reversed(desk_memory.watch_all()):  # newest first, so the freshest wording of a reminder is the one kept
        if str(today) <= w["date"] <= end:
            low = w["what"].lower().replace("-", " ").replace("_", " ")
            if live_orders is not None and w.get("ticker") not in live_orders and any(k in low for k in ORDER_WORDS):
                continue  # about an order or setup window that no longer exists (Nov 28: 10+ of these crowded the agents' list)
            if held is not None and w.get("ticker") and w["ticker"] not in held and any(k in low for k in EXIT_WORDS):
                continue  # the sell date of a trade that is already closed
            if any(k["date"] == w["date"] and (k.get("ticker") == w.get("ticker") or desk_memory._same(k["what"], w["what"], 0.5))
                   and desk_memory._same(k["what"], w["what"]) for k in kept):
                continue
            if per_day.get(w["date"], 0) >= MAX_REMINDERS_PER_DAY or (w.get("ticker") and per_day.get((w["date"], w["ticker"]), 0) >= 2):
                continue
            per_day[w["date"]] = per_day.get(w["date"], 0) + 1
            if w.get("ticker"):
                per_day[(w["date"], w["ticker"])] = per_day.get((w["date"], w["ticker"]), 0) + 1
            kept.append(w)
            out.append({"date": w["date"], "ticker": w.get("ticker") or "", "what": w["what"], "kind": "reminder", "by": w.get("by")})
    for c in CALENDAR:
        if str(today) <= c["date"] <= end:
            out.append({"date": c["date"], "ticker": "", "kind": "calendar", "what": c["what"]})
    for d in FOMC:
        if str(today) <= d <= end:
            out.append({"date": d, "ticker": "", "kind": "macro",
                        "what": "Fed rate decision, 2 pm. Since 2019 our stocks averaged +0.6% on Fed days vs +0.1% normally (not a sure thing)"})
    seen, uniq = set(), []
    for x in sorted(out, key=lambda x: x["date"]):
        k = (x["date"], x["what"][:60])
        if k not in seen:
            seen.add(k); uniq.append(x)
    return uniq
