"""The agents' calls are graded right (Dec 2 2026 audit, grading.py): at the official close of their last session, the
claim as made ("vs group" against the group's move), leans apart, a herd of calls counted as one bet, and the learning
(earned say, rewrites, the money rule, the bench) counting bets."""
import os, sys, json, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import grading, agents, ledger, bench
import run

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


CL = {}
grading.official_closes = lambda tickers, start, end: CL
D0, END = "2026-12-07", run.sessions_after("2026-12-07", 3)  # a Monday; 3 sessions later
check(END == "2026-12-10", f"3 sessions after Mon Dec 7 is Thu Dec 10 ({END})")
bk = {"CCJ": 60.0, "NXE": 7.0, "UEC": 6.0, "DNN": 2.0, "UUUU": 5.0}


def call(role, t, direction, vs="abs", p=None, price=None, date=D0, days=3):
    c = {"role": role, "ticker": t, "direction": direction, "days": days, "date": date, "price": price or bk[t], "result": None,
         "why": "test", "spy": 600.0, "bk": dict(bk), "time": "10:00", "vs": vs}
    if p is not None:
        c["p"] = p
    return c


st = {"flags": {"calls_regraded": "2026-12-02"}, "calls": [], "track": {}, "benchmark": {}}
# CCJ +5% while its group (miners) rose +10%: "CCJ down vs group" is RIGHT (it lagged), "CCJ up" in absolute terms is right
st["calls"] += [call("pm", "CCJ", "down", vs="group", p=0.7), call("macro", "CCJ", "up", vs="abs", p=0.6)]
live = {"CCJ": 70.0, "SPY": 610.0}  # the live price now: must NOT be used
run.score_calls(st, live, dt.date(2026, 12, 10))
check(all(c["result"] is None for c in st["calls"]), "not graded on its last day: its session isn't over")
CL.update({("CCJ", END): 63.0, ("NXE", END): 7.7, ("UEC", END): 6.6, ("DNN", END): 2.2, ("UUUU", END): 5.5, ("SPY", END): 606.0})
run.score_calls(st, live, dt.date(2026, 12, 11))
pm_, mac = st["calls"]
check(pm_["move_pct"] == 5.0 and pm_["graded_on"] == END, f"graded with the official close of Dec 10, not the live price ({pm_['move_pct']}%)")
check(pm_["group_move_pct"] == 10.0, f"the group move is computed ({pm_.get('group_move_pct')}%): before Dec 2 the saved basket was dropped first")
check(pm_["result"] == "right" and pm_["claim_true"] and pm_["abs_result"] == "wrong", "'down vs group' while lagging a rising group is right")
check(abs(pm_["brier"] - 0.09) < 1e-9, f"its probability score uses the claim ({pm_['brier']})")
check(mac["result"] == "right" and mac.get("lucky") is True, "an absolute 'up' that only rose with its group is marked lucky")
check(pm_["excess_pct"] == 4.0, f"vs the S&P from official closes ({pm_['excess_pct']})")

# leans and bets: four 'down' calls by one agent on the miners the same day are one bet; a 55% call is a lean
st2 = {"flags": {"calls_regraded": "2026-12-02"}, "calls": [], "track": {}, "benchmark": {}}
for t in ("CCJ", "NXE", "UEC", "DNN"):
    st2["calls"].append(call("level", t, "down", p=0.7))
st2["calls"].append(call("level", "UUUU", "down", p=0.55))
run.score_calls(st2, live, dt.date(2026, 12, 11))
t = st2["track"]["level"]
check(t["forecasts"] == 4 and t["leans"] == 1 and t["right"] == 0, f"4 forecasts (all wrong), 1 lean apart ({t})")
check(t["bets"] == 1 and t["brier_n"] == 1 and t["days"] == 1, "five calls on one group, one day, one direction = one bet")
check("1 separate bets" in agents.record_line(t) and "1 leans" in agents.record_line(t), agents.record_line(t))

# earned say and rewrites need bets on several days
many = {"brier_n": 12, "brier_sum": 12 * 0.36, "days": 3}
check(agents.weight(many) == 1.0, "12 bad bets on 3 days: say stays x1 (needs 5 days)")
many["days"] = 6
check(agents.weight(many) < 1.0, f"12 bad bets on 6 days: say drops (x{agents.weight(many)})")
check(not grading.needs_rewrite({"brier_n": 25, "brier_sum": 25 * 0.36, "days": 4}), "no rewrite on one week's bets")
check(grading.needs_rewrite({"brier_n": 25, "brier_sum": 25 * 0.36, "days": 9}), "a rewrite after 25 bad bets on 9 days")

# the money rule: one stake per bet, leans carry none
cfg = json.load(open("config.json"))
val, stake = ledger.value({"calls": st2["calls"]}, cfg, 30, dt.date(2026, 12, 11))
n = sum(v["n"] for v in val.values())
check(n == 1, f"the money rule values one bet, not five calls ({n})")

# the bench compares bets
d = {"items": {"x": {"kind": "agent_version", "status": "shadow", "spec": {"role": "level", "version": "v2"}, "benched": "2026-12-01",
                     "history": []}}}
bench._load = lambda: d
bench._save = lambda d_: None
st3 = {"calls": st2["calls"] + [dict(c, role="level@v2") for c in st2["calls"]]}
bench.agent_versions(st3, dt.date(2026, 12, 11))
check(d["items"]["x"]["score"]["live"]["n"] == 1 and d["items"]["x"]["score"]["counts"] == "bets", "the bench counts bets")

# the one-time re-grade: an old grade made at the open of its last day is checked against that day's official close
st4 = {"flags": {}, "track": {}, "benchmark": {}, "calls": [dict(call("scout", "CCJ", "down"), result="right", move_pct=-1.0)]}
st4["calls"][0].pop("bk")
run.score_calls(st4, live, dt.date(2026, 12, 11))
c4 = st4["calls"][0]
check(c4["result"] == "wrong" and "was right" in c4.get("regraded", ""), "an old grade is re-checked against the official close")
check(st4["flags"]["calls_regraded"] == "2026-12-02", "the re-check runs once")
c4["result"] = "right"
run.score_calls(st4, live, dt.date(2026, 12, 11))
check(c4["result"] == "right", "after that, graded calls are left alone")

# no official close 3 sessions after its last day: graded with the live price, and says so
CL.clear()
st5 = {"flags": {"calls_regraded": "2026-12-02"}, "track": {}, "benchmark": {}, "calls": [call("risk", "CCJ", "up", p=0.6)]}
run.score_calls(st5, live, dt.date(2026, 12, 11))
check(st5["calls"][0]["result"] is None, "waits for the official close")
run.score_calls(st5, {"CCJ": 66.0, "SPY": 610.0}, dt.date(2026, 12, 16))
check(st5["calls"][0]["result"] == "right" and "live price" in st5["calls"][0].get("graded_with", ""), "late: the live price, noted")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
