"""The live basket gate in every agent's head (Faudel, Dec 3 2026).

Nov 30-Dec 2 the Patient Levels basket gate was open (the bot's own sync reading), yet old lessons about the gate made 38
agent messages and 85 Level Analyst skips say it was closed, and Risk advised cancelling the CEG and BWXT buys on that
premise (Night Shift round 137). Now every agent call carries the bot's live reading, and while the gate is open no lesson
or teammate line that says it's closed reaches an agent; anything else that says so gets the live reading after it.
This test fails if an agent is told the gate is closed while it's open. The skips made on that false premise are
re-graded as their own group."""
import os, sys, json, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import agents, feed, misses

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


sent = []
agents.mock_answer = lambda role, user: (sent.append(user), {"say": "ok"})[1]
cfg = json.load(open("config.json"))
cfg.update(agents_enabled=True)
stale = ["A winning trade that skipped the basket gate is a process failure; grade it on process, not P&L.",
         "Basket gate closed (basket below 10-day average): skip level buys until it reopens.",
         "Log the pulse as down and hold off."]


def ask(pulse_up, payload=None, mates=None):
    st = {"sync": {"pulse_up": pulse_up, "basket_vs_avg_pct": 7.43 if pulse_up else -1.2, "time": "2026-12-02 15:57"},
          "lessons": [{"lesson": x} for x in stale]}
    feed.CUR = {"msgs": [{"who": "risk", "text": m} for m in (mates or [])]}
    sent.clear()
    agents.Desk(cfg, st).ask("level", "fast", "Level Analyst.", payload or {"setup": {"ticker": "CEG", "entry": 237.77}},
                             post=False)
    feed.CUR = None
    return sent[-1]


# 1) gate open: the reading is there, and nothing tells the agent it's closed
u = ask(True, mates=["Basket gate is closed, so cancel the CEG and BWXT buys.", "CEG looks fine at the level."])
check("OPEN: level buys are allowed" in u and "+7.43%" in u, "the live reading (open) is in the agent's context")
sent_json = json.loads(u.split("\n\nLIVE READING")[0])
told = sent_json.get("desk_lessons_from_our_mistakes", []) + sent_json.get("teammates_said", [])
check(told and not any(agents.GATE_CLOSED_RX.search(t) for t in told),
      "no lesson or teammate tells the agent the gate is closed while it's open")
rest = u.split("\n\nLIVE READING")[0]
check(not agents.GATE_CLOSED_RX.search(rest) or u.rstrip().endswith(u[u.rfind("LIVE READING"):].rstrip()) and "OPEN" in u[u.rfind("LIVE READING"):],
      "anything else in the context that mentions a closed gate (a desk fact, our data) is followed by the live reading")
check("CEG looks fine at the level" in u and "skipped the basket gate is a process failure" in u,
      "lessons and messages that don't claim it's closed still get through")
# a closed claim from anywhere else (our data, a desk fact) gets the live reading right after it
u = ask(True, payload={"OUR_DATA": ["desk fact: level buys are paused while the basket is below its 10-day average"]})
tail = u[u.rfind("level buys are paused"):]
check("LIVE READING" in tail and "OPEN" in tail, "a stale claim from another source is followed by the live reading")

# 2) gate closed: the agent is told it's closed, and the lessons stay
u = ask(False)
check("CLOSED: level buys are paused" in u and "Basket gate closed (basket below" in u, "closed gate: told so, lessons kept")
# 3) no reading yet: nothing invented
st = {"lessons": [{"lesson": stale[1]}]}
sent.clear(); agents.Desk(cfg, st).ask("level", "fast", "Level Analyst.", {"x": 1}, post=False)
check("live_readings" not in sent[-1] and "LIVE READING" not in sent[-1], "no reading before the first sync check")

# 4) the skips made on the false premise are re-graded as their own group
x = {"decision": "SKIP", "date": "2026-11-30", "reason": "Basket gate closed (basket below 10-day average); level inside value"}
check(misses.false_gate_premise(x), "a Nov 30 skip blaming a closed gate is a false premise")
check(not misses.false_gate_premise({**x, "decision": "PAUSED"}), "the code's own pause is not")
check(not misses.false_gate_premise({**x, "date": "2026-11-25"}), "before Nov 29 the agent could be asked while it was shut")
check(not misses.false_gate_premise({**x, "reason": "level sits in a thin zone"}), "other skip reasons are not")
d = tempfile.mkdtemp()
misses.SKIPS = os.path.join(d, "skip_grades.json")
log = [{"ticker": "NXE", "date": "2026-11-30", "time": "10:05", "entry": 7.16, "stop": 6.9, "target": 7.6, "decision": "SKIP",
        "reason": x["reason"]},
       {"ticker": "UEC", "date": "2026-12-01", "time": "10:05", "entry": 13.1, "stop": 12.6, "target": 13.9, "decision": "SKIP",
        "reason": "Basket gate closed; skip"},
       {"ticker": "CEG", "date": "2026-12-01", "time": "11:05", "entry": 237.77, "stop": 230, "target": 250, "decision": "SKIP",
        "reason": "earnings next week"},
       {"ticker": "DNN", "date": "2026-11-24", "time": "10:05", "entry": 1.88, "stop": 1.8, "target": 2.0, "decision": "PAUSED",
        "reason": "level buys are paused while the basket is below its 10-day average"}]
out = misses.grade_skips({"setup_log": log}, dt.date(2026, 12, 3), load=lambda *a, **k: None)
fp = out.get("false_premise") or {}
check(fp.get("skips") == 2 and fp.get("by_day") == {"2026-11-30": 1, "2026-12-01": 1}, f"two false-premise skips found: {fp}")
check("Level Analyst skips on a false premise (gate was open)" in out["groups"], "they get their own graded group")
saved = json.load(open(misses.SKIPS))["items"]
check(sum(1 for v in saved.values() if v.get("premise")) == 2, "the tag is kept in memory/skip_grades.json")
print("ALL OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
