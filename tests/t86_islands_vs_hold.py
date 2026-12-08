# t86: every island's history next to just holding the same stocks (after-reset item 11, Dec 7 2026).
#
# Faudel, Dec 3: "Show every island's history next to just holding the same stocks over the same years. 2021-26 was a
# huge run for nuclear stocks, so +189% only counts as skill if it beat holding them."
#
# islandrun.vs_hold takes a history test (its trades and its slice's curve) and the field's prices, and says what the
# hold made and what part of a trade's average is the field on any day, the days the rule picked, and the stocks it
# picked. Here: three made-up stocks, and three made-up rules whose answers are known by construction.
import datetime as dt, json, os, sys
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import pandas as pd
import islandrun, islands, pricepublic

ok = True
def check(c, m):
    global ok
    print(("PASS " if c else "FAIL ") + m)
    ok = ok and bool(c)

days = pd.bdate_range("2016-01-04", "2026-12-04")
n = len(days)
i = pd.Series(range(n), index=days, dtype=float)
# UP gains a steady 0.05% a session. FLAT goes nowhere. JUMP is flat, but every 50th session it starts a 10-session climb of 1% a session.
up = 100 * (1.0005 ** i)
flat = pd.Series(50.0, index=days)
step = pd.Series([0.01 if (k % 50) < 10 else 0.0 for k in range(n)], index=days)
jump = 20 * (1 + step).cumprod().shift(1).fillna(20.0) / 1.0
late = pd.Series(30.0, index=days) * (1.001 ** (i - 1500).clip(lower=0)); late[:1500] = float("nan")  # listed in 2021
frame = lambda c: pd.DataFrame({"Open": c, "High": c, "Low": c, "Close": c, "Volume": 1e6}).dropna(subset=["Close"])
data = {"UP": frame(up), "FLAT": frame(flat), "JUMP": frame(jump), "SPY": frame(up)}
spec = {"id": "x", "rule": {"tickers": ["UP", "FLAT", "JUMP"], "horizon": 10}}
D = [str(d.date()) for d in days]
ret = lambda c, a, b: (float(c.iloc[b]) / float(c.iloc[a]) - 1) * 100
field = lambda a, b: (ret(up, a, b) + ret(flat, a, b) + ret(jump, a, b)) / 3


def curve_of(trades, size=0.2):
    v, out, by = 1.0, [], {}
    for t in trades:
        by.setdefault(t["out"], []).append(t["ret_pct"])
    for d in D:
        for r in by.get(d, []):
            v *= 1 + size * r / 100
        out.append((d, v))
    return out


# 1. the rider: buys UP every 37th session and holds 10. It makes money in every half, and adds nothing to holding.
rider = [{"t": "UP", "in": D[k], "out": D[k + 10], "ret_pct": ret(up, k, k + 10)} for k in range(5, n - 12, 37)]
v = islandrun.vs_hold(spec, {"trades": rider}, curve_of(rider), data, {})
a = v["all"]
check(set(v) == {"2016-20", "2021-26", "all"} and a["hold"]["stocks"] == 3, "three windows (each half and both), the hold on the field's three stocks")
want = ((float(up.iloc[-1]) / float(up.iloc[0]) - 1) + 0 + (float(jump.iloc[-1]) / float(jump.iloc[0]) - 1)) / 3 * 100
check(abs(a["hold"]["ret_pct"] - want) < 0.05 and a["hold"]["worst_pct"] <= 0, f"the hold is equal money in each, left alone: {a['hold']['ret_pct']}% (by hand {want:.2f}%)")
check(a["trade_pct"] > 0.4 and not a["beat_hold"],
      f"a rule that only buys the steady riser: every trade wins ({a['trade_pct']}% a trade), and its slice ({a['slice_pct']}%) still doesn't beat holding ({a['hold']['ret_pct']}%)")
check(abs(a["trade_pct"] - (a["any_day_pct"] + a["timing_pct"] + a["picking_pct"])) < 0.01, "a trade's average = the field on any day + timing + picking")

# 2. the picker: on the session a climb starts it buys JUMP, the one stock that climbs.
picker = [{"t": "JUMP", "in": D[k], "out": D[k + 10], "ret_pct": ret(jump, k, k + 10)} for k in range(50, n - 12, 50)]
p = islandrun.vs_hold(spec, {"trades": picker}, curve_of(picker), data, {})["all"]
check(p["picking_pct"] > 5 and p["timing_pct"] > 1, f"a rule that picks the stock about to climb: picking {p['picking_pct']}% a trade, and the days it picks are good ones for the field too (timing {p['timing_pct']}%)")

# 3. the timer: the same days, but it buys the whole field. All of its edge is timing.
timer = [{"t": t_, "in": D[k], "out": D[k + 10], "ret_pct": ret(c_, k, k + 10)} for k in range(50, n - 12, 50) for t_, c_ in (("UP", up), ("FLAT", flat), ("JUMP", jump))]
t = islandrun.vs_hold(spec, {"trades": timer}, curve_of(timer, 0.33), data, {})["all"]
check(abs(t["picking_pct"]) < 0.01 and t["timing_pct"] > 1 and t["buy_days"] == len(timer) // 3,
      f"a rule that buys the whole field on those days: timing {t['timing_pct']}%, picking {t['picking_pct']}%; three buys on one day are one bet ({t['buy_days']} days)")

# 3b. the t is by buy day: trades with noise around the field have a picking t near zero, far under any luck bar
import random
random.seed(7)
noisy = [{"t": "UP", "in": D[k], "out": D[k + 10], "ret_pct": field(k, k + 10) + random.gauss(0, 3)} for k in range(7, n - 12, 11)]
z = islandrun.vs_hold(spec, {"trades": noisy}, curve_of(noisy), data, {})["all"]
check(z["picking_t"] is not None and abs(z["picking_t"]) < 2.4 and z["buy_days"] == len(noisy), f"noise around the field: picking {z['picking_pct']}% a trade, t {z['picking_t']} on {z['buy_days']} buy days: no edge")

# 4. a stock listed later waits in cash; a half with no trades still has its hold
data2 = dict(data, LATE=frame(late))
s2 = {"id": "y", "rule": {"tickers": ["UP", "LATE"], "horizon": 10}}
h = islandrun.vs_hold(s2, {"trades": []}, [(d, 1.0) for d in D], data2, {})
c16, n16 = islandrun.hold_curve(data2, ["UP", "LATE"], days[days <= "2020-12-31"])
check(n16 == 1 and h["2021-26"]["hold"]["stocks"] == 2 and h["2016-20"]["hold"]["stocks"] == 1 and h["2016-20"]["buy_days"] == 0 and h["2016-20"]["picking_t"] is None,
      "a stock that wasn't listed yet isn't in that half's hold; a window with no trades has a hold and no verdict on the rule")

# 5. the cards: every code island carries the comparison (round 160), in percentages only
sp = json.load(open("research/galapagos/species.json"))
code = [x for x in sp["species"] if x.get("kind") == "code"]
need = {"slice_pct", "beat_hold", "buy_days", "trade_pct", "any_day_pct", "timing_pct", "timing_t", "picking_pct", "picking_t"}
check(code and all(need <= set(((x["history"].get(k) or {}).get("split") or {})) and "ret_pct" in ((x["history"].get(k) or {}).get("hold") or {})
                   for x in code for k in ("2016-20", "2021-26", "all")) and all(x["history"].get("as_of") for x in code),
      f"all {len(code)} code islands' cards carry the hold and the split for each half and both, with the day the prices ran to")
check(not any(x["history"][k]["split"]["beat_hold"] for x in code for k in ("2016-20", "2021-26")),
      "as traded, no island beat holding its field in either half (what round 160 found; change this line when one does)")
c1 = next(x for x in code if x["id"] == "c-001")
check(c1["history"]["2021-26"]["hold"]["ret_pct"] > c1["history"]["2021-26"]["ret_pct"] > 100 and "holding the same stocks" in (c1["retests"][0].get("vs_hold_note") or ""),
      f"the Fear Relief Buyer's 2021-26: {c1['history']['2021-26']['ret_pct']}% next to {c1['history']['2021-26']['hold']['ret_pct']}% for holding; its same-day re-test says where it stands too")
check(not pricepublic.find("research/galapagos/species.json", open("research/galapagos/species.json", "rb").read()), "nothing on the cards trips the price check")
reg = islands.sync({"species": {"c-001": {"id": "c-001", "kind": "code", "history": {"old": 1}}}}, {})
check(reg["species"]["c-001"]["history"]["2021-26"]["split"]["picking_t"] is not None, "the lab's registry takes the cards' new numbers at its next sync")
js = open("web/galapagos.js").read()
check(all(k in js for k in ("Holding the same ${h.hold.stocks} stocks", "It did not beat holding them.", "Skill is an edge over holding its field.",
                            "the days it picked", "the stocks it picked", "r.vs_hold_note", "prices through")) and ".hist .vh" in open("web/app.html").read(),
      "the island card shows the hold, the split and the verdict, in the history test and under a re-test")
print("ALL OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
