"""Earned sizing (sizing.py) + the 1x fund counted in the overnight total (run.py Exec.keep_total, park_check)."""
import os, sys, json, time, datetime as dt, subprocess
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import fakenet; fakenet.install()
subprocess.Popen = lambda *a, **k: None
import market, run, sizing, account, feed, radar
NY = radar.NY
when = {"t": dt.datetime(2026, 12, 2, 15, 45, tzinfo=NY)}
market.now_et = lambda: when["t"]
today = when["t"].date()
ok = True
def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)

# 1) starting tiers from the official 2016-26 record and the luck bars
st = {"book": account.new_book(1000.0), "flags": {}, "armed": {}, "pending_buys": {}, "pending_meta": {}}
tiers = {r["setup"]: r["tier_name"] for r in sizing.table(st, today, run.CFG)}
print(tiers)
# year-end's record has t = 2.06; its tier depends on its family's luck bar, which rises as the team logs year-end trials
ye_bar = sizing.bar("year_end_bounce")
ye_want = "Earning" if 2.06 >= ye_bar else "New"
check(tiers["ai_power"] == "Best" and tiers["year_end"] == ye_want, f"AI power day Best; year-end {ye_want} (t 2.06 vs its bar {ye_bar})")
check(all(tiers[s] == "New" for s in ("panic_rebound", "sharp_drop", "fear_fade", "thanksgiving", "comeback", "patient_level", "conviction")),
      "panic, sharp drop, fear, Thanksgiving, comeback, patient levels, conviction start New")

# 2) allow(): tier multiplier and each cap on a $1,000 account
px = {"CCJ": 60.0, "UEC": 6.0, "NXE": 7.0, "VST": 120.0, "SPY": 730.0}
usd, note = sizing.allow(st, "panic_rebound", "CCJ", 300, 1000, px, today, run.CFG)
check(abs(usd - 75) < 0.01 and "New" in note["cuts"][0], f"panic $300 rule size -> $75 at New (got {usd:.2f})")
usd, note = sizing.allow(st, "ai_power", "VST", 50, 1000, px, today, run.CFG)
check(abs(usd - 50) < 0.01, f"AI power day keeps its full size (got {usd:.2f})")
usd, note = sizing.allow(st, "conviction", "CCJ", 210, 1000, px, today, run.CFG)
check(abs(usd - 50) < 0.01, f"conviction $210 -> 5% team-call size $50 (got {usd:.2f})")
# same-week rebound position: $280 of rebound lots opened 2 days ago -> $20 room under 30%
b = st["book"]
b["lots"]["UEC"] = {"auto": {"qty": 280 / 6.0, "cost": 280.0, "setup": "sharp_drop", "opened": str(today - dt.timedelta(days=2))}}
usd, note = sizing.allow(st, "panic_rebound", "CCJ", 300, 1000, px, today, run.CFG)
check(abs(usd - 20) < 0.01 and any("rebound" in c for c in note["cuts"]), f"same-week rebound cap leaves $20 (got {usd:.2f})")
# a non-rebound setup ignores the rebound cap but not the idea cap: the same sharp-drop idea this week has $280 in already
usd, note = sizing.allow(st, "sharp_drop", "NXE", 150, 1000, px, today, run.CFG)
check(usd <= 0.01, f"sharp drop already used $280 of its 20%/week idea and 30% rebound room -> $0 (got {usd:.2f})")
usd, note = sizing.allow(st, "earnings_pop", "VST", 200, 1000, px, today, run.CFG)
check(abs(usd - 50) < 0.01, f"earnings pop $200 at New -> $50, no rebound cap (got {usd:.2f})")
# single stocks at most 60%: $590 of stock -> $10 room
b["lots"]["UEC"]["auto"]["opened"] = "2026-11-02"
b["lots"]["CCJ"] = {"trade": {"qty": 310 / 60.0, "cost": 310.0, "setup": "patient_level", "opened": "2026-11-03"}}
usd, note = sizing.allow(st, "ai_power", "VST", 150, 1000, px, today, run.CFG)
check(abs(usd - 10) < 0.01 and any("single stocks" in c for c in note["cuts"]), f"60% single-stock cap leaves $10 (got {usd:.2f})")
# live bets: closed trades after the cutover join the record, one bet per ISO week, only once the week is over
b["lots"].clear()
b["trades"] = [{"ticker": "CCJ", "setup": "panic_rebound", "entry_time": "2026-12-02 15:50", "exit_time": "2026-12-08 15:50",
                "dollars": 75, "pnl": 6, "realistic_pnl": 5.8}]
lb = sizing.live_bets(st, "panic_rebound", "2026-12-01", dt.date(2026, 12, 9))
check(len(lb) == 1 and abs(lb[0]["ret"] - 5.8 / 75) < 1e-9, f"a closed live week counts as one bet ({lb})")
check(sizing.live_bets(st, "panic_rebound", "2026-12-01", dt.date(2026, 12, 3)) == [], "the current week is not graded yet")

# 3) Exec end to end on the paper broker: the order is the earned size, the feed says why
st = run.load_state()
st["flags"].pop("sizing_live_v1", None)
st.setdefault("sizing", {}).pop("ticked", None)
st["book"] = account.new_book(1000.0)
st["armed"], st["pending_buys"], st["pending_meta"] = {}, {}, {}
st["last_prices"] = dict(px)
br = run.brk.make(run.CFG, st); run.BROKER["b"] = br
ex = run.Exec(st, br)
n0 = len(feed.BUF)
o = ex.buy_market("CCJ", 300, 60.0, "pr", {"setup": "panic_rebound", "by": "rules"}, "test panic buy")
pend = list((st.get("pending_buys") or {}).values())
got = (o or {}).get("notional") or (pend[0]["usd"] if pend else None)
print("order:", o, "| pending:", pend)
check(o is not None and got is not None and abs(float(got) - 75) < 0.5, f"Exec.buy_market sends the earned $75, not $300 (got {got})")
check(any("earned $75" in p["text"] for p in feed.BUF[n0:]), "the Risk Manager posts the cut and the record behind it")
# keep_total: $760 of SPY parked, a $75 stock buy -> sell about $35 of SPY so stocks + fund stay within 80%
st["book"] = account.new_book(1000.0)
st["book"]["cash"] = 240.0
st["book"]["lots"]["SPY"] = {"park": {"qty": 760 / 730.0, "cost": 760.0}}
st["pending_buys"], st["pending_meta"] = {}, {}
st["park_trend"] = {"date": str(today), "above": True, "spy": 730.0, "sma200": 700.0}
check(run.park_ticker(st) == "SPY" and run.park_target(st) == "SPY", "above the 200-day the fund is SPY (1x), not SSO")
sold = []
real_sell = br.market_sell
br.market_sell = lambda t, q, p, tag: (sold.append((t, round(q * p, 2), tag)), real_sell(t, q, p, tag))[1]
ex.keep_total("CCJ", 75, 60.0)
print("fund sales:", sold)
check(sold and sold[0][0] == "SPY" and 30 <= sold[0][1] <= 40, f"sells ~$35 of SPY before the stock buy ({sold})")
# T-bills don't count
sold.clear()
st["park_trend"]["above"] = False
st["book"]["lots"]["SGOV"] = {"park": {"qty": 7.0, "cost": 700.0}}
st["book"]["lots"].pop("SPY", None)
ex.keep_total("CCJ", 75, 60.0)
check(not sold, "money in T-bills (SGOV) is not trimmed")

# park_check: stocks $100, cash $900 -> park at most 80% - 10% = $700 in SPY (keep 10% cash anyway)
when["t"] = dt.datetime(2026, 12, 2, 15, 55, tzinfo=NY)
st["book"] = account.new_book(900.0)
st["book"]["lots"]["CCJ"] = {"trade": {"qty": 100 / 60.0, "cost": 100.0, "setup": "patient_level", "opened": "2026-11-20"}}
st["pending_buys"], st["pending_meta"], st["armed"] = {}, {}, {}
st["park_trend"] = {"date": str(today), "above": True, "spy": 730.0, "sma200": 700.0}
st["flags"].pop(f"park:{today}", None)
bought = []
real_buy = br.market_buy
br.market_buy = lambda t, n, p, tag: (bought.append((t, round(n, 2), tag)), real_buy(t, n, p, tag))[1]
import yfshim
yfshim.download = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("offline in test"))
run.park_check(st, ex, dict(px), today, when["t"])
print("parking buys:", bought)
check(bought and bought[0][0] == "SPY" and 690 <= bought[0][1] <= 700.5, f"parks at most $700 in SPY ({bought})")
# over the cap (stocks grew): trims the fund back down
run.process_fills(st, br, ex, today)
print("park lot after fills:", st["book"]["lots"].get("SPY"), "cash", round(st["book"]["cash"], 2))
sold.clear(); bought.clear()
st["flags"].pop(f"park:{today}", None)
st["book"]["lots"]["CCJ"]["trade"]["qty"] = 250 / 60.0
run.park_check(st, ex, dict(px), today, when["t"])
print("trim:", sold, "buys:", bought)
check(sold and sold[0][0] == "SPY" and 25 <= sold[0][1] <= 35 and not bought, f"stocks grew to $250 (account $1,150): trims ~$30 of SPY to stay within 80% ({sold})")

# 4) sizing_tick posts the table once
n0 = len(feed.BUF)
run.sizing_tick(st, when["t"])
posts = [p for p in feed.BUF[n0:] if p.get("title") == "Earned sizing"]
check(len(posts) == 1 and "AI power day: Best" in posts[0]["text"] and "Panic rebound: New" in posts[0]["text"], "first tick posts the whole table")
run.sizing_tick(st, when["t"])
check(len([p for p in feed.BUF[n0:] if p.get("title") == "Earned sizing"]) == 1, "only once a day")
print("ALL PASS" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
