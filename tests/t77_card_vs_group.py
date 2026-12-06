"""A playbook card "breaks" on the stock's own move, not the group's (Improver, Dec 5 2026).

playbook.check graded each event's raw 5-day move against its card's median. Nov 8-27 the group fell for two weeks and
then rebounded: 95 "card broke" lines went into the failure log, 93 of them pointing the way the whole group went (the
average miss was 9.9 points raw, 3.6 once the other nine names' move was taken out). On the desk's real events the old
rule called 103 of 277 graded events broken; on the move vs the group (x5) it is 43. Events with no group reading are
graded on the raw move, as before."""
import os, sys, json, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import playbook, failures

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


d = tempfile.mkdtemp()
failures.PATH = os.path.join(d, "failures.json")
today = dt.date(2026, 12, 5)


def mv(n, med):
    return {"n": n, "avg": med, "median": med, "up_share": 0.5}


CARDS = {"restart": {"stocks": {
    "CCJ": {"n": 174, "moves": {"r5": mv(174, -0.1), "x5": mv(40, -0.2)}},     # a card with its own vs-the-group record
    "DNN": {"n": 60, "moves": {"r5": mv(60, 0.4), "x5": mv(3, 5.0)}},          # too few vs-the-group examples: its raw median stands in
    "UUUU": {"n": 80, "moves": {"r5": mv(80, -1.8), "x5": mv(30, -0.5)}},
    "NXE": {"n": 50, "moves": {"r5": mv(50, -0.2)}}}}}


def ev(t, r5, x5, day="2026-11-25"):
    return {"ticker": t, "date": day, "type": "news_restart", "title": f"{t}: reactor restart news", "r5": r5, "x5": x5}


def run(events):
    if os.path.exists(failures.PATH):
        os.remove(failures.PATH)
    out = playbook.check(events, CARDS, today=today)
    F = json.load(open(failures.PATH))["items"] if os.path.exists(failures.PATH) else []
    return {x[1]: x for x in out}, [f for f in F if f["kind"] == "card_broke"]


# 1. the whole group rebounds: the stock is up 10.9% but only 0.4% more than the group
out, F = run([ev("CCJ", 10.9, 0.4)])
check(out["CCJ"][5] is True and not F, "CCJ +10.9% in a week the group rose 10.5%: the card did not break (it did before)")
check(out["CCJ"][3] == -0.2 and out["CCJ"][4] == 0.4, "it is graded on the move vs the group against the card's vs-the-group median")

# 2. a real break: the stock itself went far the other way
out, F = run([ev("UUUU", 21.9, 9.7)])
check(out["UUUU"][5] is False and len(F) == 1, "UUUU +9.7% vs the group against a card that says -0.5%: the card broke")
check("vs the group" in F[0]["expected"] and "+9.7% vs the group" in F[0]["happened"] and "median of 30" in F[0]["expected"],
      f"the failure line says it is measured vs the group: {F[0]['expected']} / {F[0]['happened'][:30]}")

# 3. a group sell-off: the stock fell with everyone, no more
out, F = run([ev("CCJ", -12.4, -0.9, "2026-11-13")], )
check(not F or out["CCJ"][5] is True, "CCJ -12.4% in a week the group fell 11.5%: not a broken card")

# 4. a card with too few vs-the-group examples: the event's vs-the-group move against the card's raw median
out, F = run([ev("DNN", 15.1, 1.2)])
check(out["DNN"][5] is True and out["DNN"][3] == 0.4 and out["DNN"][4] == 1.2, "DNN: 3 vs-the-group examples are too few, the raw median stands in; +1.2% vs the group is no break")
out, F = run([ev("DNN", 15.1, -6.0)])
check(out["DNN"][5] is False and len(F) == 1, "and -6.0% vs the group against +0.4% is one")

# 5. no group reading for the event: graded on the raw move, exactly as before
out, F = run([ev("NXE", 9.9, None)])
check(out["NXE"][5] is False and out["NXE"][4] == 9.9 and "vs the group" not in F[0]["expected"], "an event with no group reading is graded on its raw move, as before")
out, F = run([ev("NXE", -1.0, None)])
check(out["NXE"][5] is True and not F, "and a raw move on the card's side is fine")

# 6. unchanged edges: ungraded and old events and the basket itself are skipped
out, F = run([ev("CCJ", None, None), ev("CCJ", 10.9, 9.0, "2026-10-01"), {**ev("CCJ", 10.9, 9.0), "ticker": "_basket"}])
check(not out and not F, "events with no 5-day result, older than 21 days, or about the basket are not graded")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
