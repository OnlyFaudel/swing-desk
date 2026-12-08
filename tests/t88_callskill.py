# t88: calls against the field and the base rate, in shadow (Blueprint v1 item 1, Dec 8 2026).
#
# Faudel, Dec 7: "+189% only counts as skill if it beat holding them." The same for a call: in a field where most
# stocks rise, "up" is right for knowing nothing and "down" is wrong whatever the reason. callskill.py gives every
# graded call its base rate (what the same direction on a random field stock scored) and its edge (the stock against
# the field's average, signed by the call), and a verdict per seat by call day against the luck bar.
#
# Here: a made-up field of 35 stocks that mostly rise 0.5% a session, and four made-up seats whose answers are known by
# construction. Nothing else in the state may change: it runs in shadow.
import copy, datetime as dt, os, sys
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import pandas as pd
import callskill, pattern_lab

ok = True
def check(c, m):
    global ok
    print(("PASS " if c else "FAIL ") + m)
    ok = ok and bool(c)

NUC = list(pattern_lab.NUC)
REL = [f"R{k:02d}" for k in range(25)]
cfg = {"panic_rebound": {"related_universe": REL}}
field = callskill.field_of(cfg)
check(len(field) == 35 and "CCJ" in field and "R24" in field, "the field is the lab's own list of stocks (35 here)")

days = pd.bdate_range("2026-10-01", "2026-11-27")
D = [str(d.date()) for d in days]
n = len(days)
ret = pd.DataFrame(0.005, index=days, columns=field + ["SPY"])
ret["CCJ"] = [0.008 if k % 2 else 0.012 for k in range(n)]   # beats the field every session
ret["UEC"] = 0.0                                              # goes nowhere
ret["DNN"] = -0.003                                           # falls
ret["R00"] = 0.007                                            # a little better than the field
ret["R01"] = 0.003                                            # a little worse
loads = []
def load(tickers, start, end):
    loads.append((len(tickers), start, end))
    return ret[[t for t in ret.columns if t in tickers]].loc[start:end]

def call(role, t, d, direction, n_days=3, result="wrong", **kw):
    return dict({"role": role, "ticker": t, "date": d, "direction": direction, "days": n_days, "price": 10.0, "result": result}, **kw)

calls = []
for k in range(12):
    d = D[2 + 3 * k]
    calls.append(call("picker", "CCJ", d, "up", result="right"))                        # the stock that beats the field
    calls.append(call("bear", "R00" if k % 2 else "R01", d, "down"))                   # down on ordinary risers
    calls.append(call("sharp", "DNN" if k % 2 else "UEC", d, "down"))                  # down on the two that lag
for k in range(3):
    calls.append(call("rookie", "CCJ", D[4 + 2 * k], "up", result="right"))
calls.append(call("picker", "SPY", D[5], "up", result="right"))                         # not a field stock
calls.append(call("picker", "CCJ", D[-2], "up", result="right"))                        # its last session isn't in the prices yet
calls.append(call("picker", "CCJ", D[6], "up", result=None))                            # not graded yet
calls.append(call("weekend", "CCJ", "2026-10-10", "up", result="right"))                # a Saturday call

# --- the window: from the last close on or before the call to the close of its last session
w = callskill.window(D, "2026-10-06", 3)
check(w == (D.index("2026-10-06"), D.index("2026-10-09")), "a call made on a session day runs from that day's close to its third session after")
w = callskill.window(D, "2026-10-10", 3)
check(w == (D.index("2026-10-09"), D.index("2026-10-15")), "a Saturday call runs from Friday's close to the third session after Monday (the grade's own last session)")
check(callskill.window(D, D[-2], 3) is None and callskill.window(D, "2026-09-01", 3) is None, "a window that isn't complete in the prices is left out")

st = {"calls": calls, "track": {"picker": {"calls": 1}}, "flags": {}}
before = copy.deepcopy(st)
view = callskill.build(st, cfg, "2026-11-27", load)
check(st == before, "building the view changes nothing in the state: no call, grade or track record is touched")
r = view["roles"]
check(view["measured"] == 40 and view["graded"] == 42 and view["field"] == 35 and view["bar"] == 2.0 and view["shadow"] is True,
      f"40 calls measured of 42 graded (the off-field one and the unfinished one left out; the ungraded one never counted); the bar for 5 seats is 2.0: {view['measured']}, {view['graded']}, {view['bar']}")

p = r["picker"]
check(p["calls"] == 12 and p["days"] == 12 and p["hit_pct"] == 100 and p["base_pct"] == 94 and p["edge_pct"] > 1.0 and p["edge_t"] > 2.0
      and p["edge_t"] < 1000 and p["verdict"] == "picks better than its field",
      f"the picker: right every time, but so is 94% of the field; its edge over the field is what counts ({p['edge_pct']:+.2f}%, t {p['edge_t']})")
check(callskill._t([1.5] * 12) is None and callskill._t([1.0, 2.0]) is None and round(callskill._t([1.0, 2.0, 3.0]), 3) == 3.464,
      "no t from identical days or from fewer than three; three days of 1, 2, 3 give 3.464")
# calls[0]: CCJ on D[2]; its three sessions are rows 3, 4, 5 (0.8%, 1.2%, 0.8%); the other 34 are 30 plain risers, UEC, DNN, R00, R01
exp = ((1.008 * 1.012 * 1.008 - 1) - ((30 * (1.005 ** 3 - 1) + 0.0 + (0.997 ** 3 - 1) + (1.007 ** 3 - 1) + (1.003 ** 3 - 1)) / 34)) * 100
rows = callskill.measure([calls[0]], ret, set(field))
check(len(rows) == 1 and abs(rows[0]["edge"] - exp) < 1e-6 and abs(rows[0]["base"] - 32 / 34) < 1e-9,
      f"one call by hand: CCJ's three sessions minus the other 34 stocks' average = {exp:+.3f}%; 32 of the 34 rose")

b = r["bear"]
check(b["hit_pct"] == 0 and b["base_pct"] == 3 and b["down_pct"] == 100 and b["field_up_pct"] == 94 and b.get("lean") == "leans down in a rising field"
      and abs(b["edge_t"]) < 2.0 and b["verdict"] == "no skill shown yet",
      f"the bear: never right, and 'down' was right for 3% of the field; no edge either way (t {b['edge_t']}), and its lean is named")

s = r["sharp"]
check(s["hit_pct"] == 50 and s["edge_pct"] > 1.0 and s["edge_t"] > 2.0 and s["verdict"] == "picks better than its field",
      f"the sharp bear: half its down calls 'wrong' in a rising field, yet its stocks lagged the field every time ({s['edge_pct']:+.2f}%, t {s['edge_t']})")

k = r["rookie"]
check(k["days"] == 3 and k["verdict"].startswith("too early (3 call days") and k["edge_pct"] > 0, "three call days is too early for a verdict, whatever the numbers say")
check(r["weekend"]["calls"] == 1 and r["weekend"]["edge_t"] is None and r["weekend"]["verdict"].startswith("too early (1 call day;"), "one call has no t and no verdict")

a = view["all"]
n_days = len({c["date"] for c in calls if c["result"] and c["ticker"] in field and c["date"] != D[-2]})
check(a["calls"] == 40 and a["days"] == n_days == 15 and 0 < a["hit_pct"] < 100, f"all seats together: {a['calls']} calls on {a['days']} call days")

# --- too small a field, no prices, nothing graded: a reason, never a crash
v = callskill.build(st, {}, "2026-11-27", load)
check("all" not in v and "complete window" in v.get("why", ""), "a field too small to be a base rate measures nothing and says why")
def broken(*a):
    raise RuntimeError("price files not linked")
v = callskill.build(st, cfg, "2026-11-27", broken)
check("all" not in v and v.get("why") == "prices not read (RuntimeError)", "unreadable prices give a reason, not an error")
check(callskill.build({"calls": []}, cfg, "2026-11-27", load).get("why") == "no graded calls yet", "no graded calls: says so")

# --- the tick: once a day after 6 AM; one post the first time, then Saturdays; in shadow
posts = []
st = {"calls": calls, "track": {"picker": {"calls": 1}}}
check(callskill.tick(st, cfg, dt.datetime(2026, 11, 27, 5, 59), posts.append, load) is None and "call_skill" not in st, "nothing before 6 AM")
loads.clear()
callskill.tick(st, cfg, dt.datetime(2026, 11, 27, 6, 5), posts.append, load)
callskill.tick(st, cfg, dt.datetime(2026, 11, 27, 9, 0), posts.append, load)
check(len(loads) == 1 and len(posts) == 1 and st["call_skill"]["as_of"] == "2026-11-27", "built once a day; the first view is posted once")
callskill.tick(st, cfg, dt.datetime(2026, 11, 30, 6, 5), posts.append, load)   # Monday of the next week
check(len(loads) == 2 and len(posts) == 1, "rebuilt the next day, no second post on a weekday")
callskill.tick(st, cfg, dt.datetime(2026, 12, 5, 8, 0), posts.append, load)    # Saturday, before 9
check(len(posts) == 1, "Saturday before 9 AM: not yet")
callskill.tick(st, cfg, dt.datetime(2026, 12, 5, 9, 5), posts.append, load)
callskill.tick(st, cfg, dt.datetime(2026, 12, 5, 12, 0), posts.append, load)
check(len(posts) == 2, "one post each Saturday")
check(st["calls"] == calls and st["track"] == {"picker": {"calls": 1}} and all("edge" not in c and "base" not in c for c in st["calls"]),
      "shadow: the calls and the track record that set say and size are exactly as they were")
txt = posts[0]
check(txt.startswith("Calls against the field, in shadow: 40 graded calls on 15 days") and "of our 35 stocks rose" in txt
      and "the bar is 2.0" in txt and "By seat: " in txt and "Nothing uses these numbers yet" in txt and "$" not in txt,
      "the post says what was measured, the lean, the base rate, the edge against its bar, and that nothing uses it; percentages only")
check(callskill.line({"as_of": "x"}) is None, "nothing measured, nothing posted")

# --- wired into the bot's loop, and listed in the frontier's build order
run = open("run.py").read()
check("import callskill" in run or "callskill," in run.split("def ")[0], "run.py imports the module")
check("callskill.tick(st, CFG, now" in run, "the bot's loop calls it every cycle (it runs once a day)")
import json
fr = json.load(open("research/frontier.json"))
check(fr["build_order"][0] == "base-rate-grading" and any(c["id"] == "base-rate-grading" and c["status"] == "build" for c in fr["candidates"]),
      "the frontier file lists it first in the build order")
print("ALL OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
