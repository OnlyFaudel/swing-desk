"""The aggressive twin (twin.py + run.py hooks): same trades at the rule's own size with no caps, its own cash (no
borrowing, proceeds next session), trades our book couldn't take run alone by their own exits, parking, the weekly score
bad weeks included, and the Saturday section."""
import os, sys, json, datetime as dt, subprocess
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import fakenet; fakenet.install()
subprocess.Popen = lambda *a, **k: None
import market, run, account, feed, radar, twin
NY = radar.NY
when = {"t": dt.datetime(2026, 12, 2, 15, 45, tzinfo=NY)}
market.now_et = lambda: when["t"]
today = when["t"].date()
ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


# 1) pure book mechanics
st = {"flags": {}, "last_prices": {"CCJ": 60.0}}
tw = twin.init(st, 1000.0, today)
check(tw["cash"] == 1000 and tw["start"] == 1000 and twin.init(st, 5.0, today) is tw, "starts with our book's money, once")
got = twin.on_fill(st, {"symbol": "CCJ", "side": "buy", "qty": 75 / 60, "fill_price": 60.0}, {"setup": "panic_rebound", "twin_usd": 300},
                   "pr", 0.0, today, 1000.0)
L = tw["lots"]["CCJ|panic"]
check(abs(got - 300) < 1e-6 and abs(L["qty"] - 5) < 1e-6 and abs(tw["cash"] - 700) < 1e-6, "our $75 earned-size buy is $300 in the twin (the rule's size)")
rec = twin.on_fill(st, {"symbol": "CCJ", "side": "sell", "qty": 0.625, "fill_price": 66.0}, None, "prx", 1.25, today, 1000.0)
check(rec and abs(rec["pnl"] - 2.5 * 6) < 1e-6 and abs(tw["lots"]["CCJ|panic"]["qty"] - 2.5) < 1e-6, f"we sold half: the twin sells half, same price ({rec})")
import copy
check(abs(twin.free(tw, today) - 700) < 1e-6 and abs(twin.free(copy.deepcopy(tw), today + dt.timedelta(days=1)) - 865) < 1e-6,
      "sale money is usable the next session (cash account)")
got = twin.on_fill(st, {"symbol": "UEC", "side": "buy", "qty": 10, "fill_price": 6.0}, {"setup": "sharp_drop", "twin_usd": 2000},
                   "au", 0.0, today, 1000.0)
check(abs(got - 700) < 1e-6 and twin.free(tw, today) < 1e-6, "no borrowing: a $2,000 rule size buys the $700 it has")
check(twin.on_fill(st, {"symbol": "SPY", "side": "buy", "qty": 1, "fill_price": 700}, {}, "pk", 0, today) is None, "parking fills aren't mirrored")

# 2) a trade our book didn't take: market now, exits by its own rules on daily bars
st2 = {"flags": {}, "last_prices": {}}
tw2 = twin.init(st2, 1000.0, today)
s = twin.solo_buy(st2, "NXE", 200, 10.0, {"setup": "sharp_drop", "stop": 9.0, "target": 11.0, "max_days": 3}, "au", today)
check(s and s["status"] == "open" and abs(tw2["cash"] - 800) < 1e-6, "taken alone at the rule's $200")
check(twin.solo_buy(st2, "NXE", 200, 10.0, {"setup": "sharp_drop"}, "au", today) is None, "the same signal the same day: once")
d1 = today + dt.timedelta(days=1)
r = twin.evening(st2, d1, {"NXE": {"low": 9.5, "high": 10.4, "close": 10.1}}, 1000.0, False, None)
check(not r["closed"] and r["mark"]["twin"] == round(800 + 20 * 10.1, 2), "no exit yet; marked at the close")
r = twin.evening(st2, d1 + dt.timedelta(days=1), {"NXE": {"low": 8.8, "high": 11.5, "close": 9.2}}, 1000.0, False, None)
check(r["closed"] and r["closed"][0]["how"] == "stop" and r["closed"][0]["exit"] == 9.0, "stop and target the same day: the stop counts (cautious)")
s = twin.solo_buy(st2, "DNN", 100, 2.0, {"setup": "year_end", "exit_on": "2026-12-04"}, "au", today, key="dnn")
twin.evening(st2, dt.date(2026, 12, 3), {"DNN": {"low": 1.9, "high": 2.2, "close": 2.1}}, 1000.0, False, None)
r = twin.evening(st2, dt.date(2026, 12, 4), {"DNN": {"low": 2.0, "high": 2.3, "close": 2.2}}, 1000.0, False, None)
check(r["closed"] and r["closed"][0]["how"] == "time" and r["closed"][0]["exit"] == 2.2, "sold at the close on its sell date")
s = twin.solo_buy(st2, "UUUU", 100, 5.0, {"setup": "comeback", "max_days": 2}, "au", dt.date(2026, 12, 4), key="u4")
twin.evening(st2, dt.date(2026, 12, 7), {"UUUU": {"low": 4.9, "high": 5.2, "close": 5.1}}, 1000.0, False, None)
r = twin.evening(st2, dt.date(2026, 12, 8), {"UUUU": {"low": 5.0, "high": 5.3, "close": 5.25}}, 1000.0, False, None)
check(r["closed"] and r["closed"][0]["how"] == "time", "held its 2 sessions, then sold at the close")
# a resting limit taken alone: fills when the low reaches it, expires after its date
s = twin.solo_buy(st2, "LEU", 150, None, {"setup": "patient_level", "stop": 95, "target": 120, "max_days": 3, "valid_until": "2026-12-10"},
                  "pl", dt.date(2026, 12, 8), limit=100.0, key="leu")
twin.evening(st2, dt.date(2026, 12, 9), {"LEU": {"low": 101, "high": 104, "close": 103}}, 1000.0, False, None)
check(tw2["solo"]["leu"]["status"] == "pending", "not touched: still resting")
twin.evening(st2, dt.date(2026, 12, 10), {"LEU": {"low": 99.5, "high": 103, "close": 102}}, 1000.0, False, None)
check(tw2["solo"]["leu"]["status"] == "open" and abs(tw2["solo"]["leu"]["cost"] - 150) < 1e-6, "filled at the limit when the low reached it")
s = twin.solo_buy(st2, "BWXT", 150, None, {"setup": "patient_level", "valid_until": "2026-12-10"}, "pl", dt.date(2026, 12, 8), limit=100.0, key="bw")
twin.evening(st2, dt.date(2026, 12, 11), {"BWXT": {"low": 101, "high": 104, "close": 103}}, 1000.0, False, None)
check(tw2["solo"]["bw"]["status"] == "expired", "past its date unfilled: expired")

# 3) parking: idle money earns the fund's day when our book is parked
st3 = {"flags": {}, "last_prices": {}}
tw3 = twin.init(st3, 1000.0, today)
twin.evening(st3, dt.date(2026, 12, 2), {}, 1000.0, True, None)
twin.evening(st3, dt.date(2026, 12, 3), {}, 1010.0, True, 0.01)
check(abs(tw3["cash"] - 1010) < 1e-6, "all idle money parked: +1% on the S&P day")
twin.evening(st3, dt.date(2026, 12, 4), {}, 1010.0, False, -0.02)
twin.evening(st3, dt.date(2026, 12, 7), {}, 1000.0, False, 0.05)
check(abs(tw3["cash"] - 1010 * 0.98) < 1e-6, "not parked: the fund's day doesn't count")

# 4) weekly score, bad weeks included
st4 = {"flags": {}}
tw4 = twin.init(st4, 1000.0, dt.date(2026, 11, 30))
tw4["marks"] = [{"d": "2026-12-01", "twin": 1050, "careful": 1010}, {"d": "2026-12-04", "twin": 1100, "careful": 1020},
                {"d": "2026-12-08", "twin": 990, "careful": 1015}, {"d": "2026-12-11", "twin": 1045, "careful": 1030}]
w = twin.weeks(tw4)
check([x["week"] for x in w] == ["2026-W49", "2026-W50"] and w[0]["twin_pct"] == 10.0 and w[0]["careful_pct"] == 2.0
      and w[1]["twin_pct"] == -5.0 and abs(w[1]["careful_pct"] - 0.98) < 0.01, f"weekly returns per book ({[(x['twin_pct'], x['careful_pct']) for x in w]})")
sc = twin.score(tw4)
check(sc["twin_pct"] == 4.5 and sc["careful_pct"] == 3.0 and sc["twin_worst"] == -10.0 and sc["twin_won_weeks"] == 1, f"totals and the worst drop ({sc})")
ln = twin.lines(tw4)
check("aggressive twin +4.5%" in ln[0] and any("bad week for the twin" in x for x in ln) and "12 weeks" in ln[-1], "the Saturday section: " + ln[0][:100])

# 5) wired into the bot: earned sizing cuts our buy, the twin buys the rule's size; a buy capped to nothing goes alone
st5 = run.load_state()
st5["book"] = account.new_book(1000.0)
st5["armed"], st5["pending_buys"], st5["pending_meta"], st5["flags"] = {}, {}, {}, {}
st5["last_prices"] = {"CCJ": 60.0, "UEC": 6.0, "SPY": 730.0}
st5.pop("twin", None)
twin.init(st5, 1000.0, today)
br = run.brk.make(run.CFG, st5); run.BROKER["b"] = br
ex = run.Exec(st5, br)
o = ex.buy_market("CCJ", 300, 60.0, "pr", {"setup": "panic_rebound", "by": "rules"}, "test panic buy")
run.process_fills(st5, br, ex, today)
tl = st5["twin"]["lots"].get("CCJ|panic") or {}
print("ours:", st5["book"]["lots"].get("CCJ"), "| twin:", tl)
check(o is not None and abs(tl.get("cost", 0) - 300) < 0.5, f"our book bought the earned $75, the twin the rule's $300 (twin {tl.get('cost')})")
st5["book"]["lots"]["UEC"] = {"auto": {"qty": 280 / 6.0, "cost": 280.0, "setup": "sharp_drop", "opened": str(today)}}
o2 = ex.buy_market("NXE", 150, 7.0, "au", {"setup": "sharp_drop", "by": "rules", "stop": 6.3, "target": 8.0}, "test capped buy")
solo = [x for x in st5["twin"]["solo"].values() if x["t"] == "NXE"]
check(o2 is None and solo and abs(solo[0]["cost"] - 150) < 0.5 and solo[0]["stop"] == 6.3, "capped to nothing in our book: the twin takes it alone at $150")
print("t45 OK" if ok else "t45 FAILED")
sys.exit(0 if ok else 1)
