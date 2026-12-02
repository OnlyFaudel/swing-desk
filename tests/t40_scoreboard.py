"""t40: the honest scoreboard (live paper attribution adds up; nuclear vs other; parking from the realized total) and the
Saturday report (once, Saturdays from 9 AM, computed by code, scoreboard first, published as its own page)."""
import datetime as dt
import json
import os
import sys
import tempfile

sys.path.insert(0, os.getcwd())
fails = []


def check(cond, what):
    if not cond:
        fails.append(what)
        print("FAIL:", what)


import scoreboard

st = {"book": {"equity": [["2026-11-20", 1000.0, 0, 0], ["2026-11-23", 1030.0, 0, 0], ["2026-11-24", 1000.0, 0, 0],
                          ["2026-11-25", 1050.0, 0, 0]],
               "cash": 900.0, "realized_st": 20.0, "realistic_costs": 1.5,
               "trades": [{"ticker": "UUUU", "setup": "panic_rebound", "pnl": 16.0}, {"ticker": "AMD", "setup": "sharp_drop", "pnl": 9.0},
                          {"ticker": "CEG", "setup": "patient_level", "pnl": -1.0}],
               "lots": {"SPY": {"park": {"qty": 1.0, "cost": 600.0}}, "SMR": {"auto": {"qty": 10.0, "cost": 30.0, "setup": "sharp_drop"}},
                        "CCJ": {"trade": {"qty": 0.0, "cost": 0.0}}}},
      "benchmark": {"shares": {"SPY": 1.6}, "equity": [["2026-11-20", 1000.0], ["2026-11-23", 1010.0], ["2026-11-25", 1020.0]]},
      "last_prices": {"SPY": 650.0, "SMR": 3.5, "AMD": 400.0}}
lv = scoreboard.live(st)
fr = lv["from"]
check(fr["nuclear_and_uranium_trades"] == 20.0, f"nuclear: UUUU 16 + CEG -1 + SMR open +5 = 20: {fr}")
check(fr["other_stock_trades"] == 9.0, "other: AMD 9")
park_expected = (20.0 - 24.0) + (1.0 * 650.0 - 600.0)
check(abs(fr["parking_fund"] - park_expected) < 1e-6, f"parking = realized total - trades + open fund lot: {fr['parking_fund']} vs {park_expected}")
total = fr["nuclear_and_uranium_trades"] + fr["other_stock_trades"] + fr["parking_fund"] + fr["tbills_cash_and_rest"]
check(abs(total - lv["gain_usd"]) < 0.02, f"the parts add up to the gain: {total} vs {lv['gain_usd']}")
check(lv["account"]["worst_drop_pct"] == -2.9 or lv["account"]["worst_drop_pct"] <= -2.9, f"worst drop 1030 -> 1000: {lv['account']}")
check(lv["hold_1x_sp500"]["now_usd"] == 1040.0, f"S&P hold = 1.6 shares x 650: {lv['hold_1x_sp500']}")
check(lv["too_early"] and "far too short" in " ".join(scoreboard.lines_live(lv)), "a few days is called a record, not a verdict")
check(scoreboard.live({"book": {}}) is None, "no daily record: nothing")

docs = tempfile.mkdtemp()
posts, notes = [], []
sat = dt.datetime(2026, 12, 5, 9, 1)
check(scoreboard.saturday(st, {}, dt.datetime(2026, 12, 4, 9, 1), lambda *a: posts.append(a), None, docs) is None, "not on Friday")
check(scoreboard.saturday(st, {}, dt.datetime(2026, 12, 5, 8, 59), lambda *a: posts.append(a), None, docs) is None, "not before 9 AM")
p = scoreboard.saturday(st, {}, sat, lambda *a: posts.append(a), lambda *a: notes.append(a), docs)
check(p and os.path.exists(p) and p.endswith("desk-2026-12-05.html"), f"page written: {p}")
html = open(p).read()
check(html.index("The scoreboard: live paper") < html.index("What we missed this week"), "the scoreboard comes first")
check("Were the skips right?" in html and "Exit test" in html and "How each agent developed" in html and "Day-trader concepts" in html
      and "Big money" in html, "all sections present")
check(len(posts) == 1 and len(notes) == 1 and "weekly/desk-2026-12-05.html" in posts[0][0], "posted and notified once")
check(scoreboard.saturday(st, {}, dt.datetime(2026, 12, 5, 10, 0), lambda *a: posts.append(a), None, docs) is None and len(posts) == 1,
      "once a Saturday")
check(not os.path.exists(os.path.join(docs, "notes.json")), "not added to the research-notes list")
rs = open("run.py").read()
check("scoreboard.saturday(st, CFG, now" in rs and "import scoreboard" in rs, "run.py wires the Saturday report in")
print("t40 OK" if not fails else f"t40 FAILED: {len(fails)}")
sys.exit(1 if fails else 0)
