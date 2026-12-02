"""Agent schedules on their cards (agentclock.py, Dec 2 2026): each agent's next run or what wakes it, and its last check
even with nothing to post; a missed schedule alerts Faudel and the Improver once (the watchdog's own jobs aren't alerted
twice, and the watchdog now tells the Improver too); trigger-only agents log their checks and wakes per day."""
import os, sys, json, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
from zoneinfo import ZoneInfo
import agentclock as A
import events
import watchdog

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


d0 = tempfile.mkdtemp()
events.IMPROVER_REQ = os.path.join(d0, "improver.json")
events.DONE = os.path.join(d0, "done.json")
NY = ZoneInfo("America/New_York")
hol = lambda d: False
t0 = dt.datetime(2026, 12, 2, 8, 0, tzinfo=NY)  # Wednesday
st = {"flags": {"radar:2026-12-01": True}, "feed": [{"t": "2026-11-30 16:25", "who": "radar", "text": "Radar tonight"},
                                                     {"t": "2026-12-01 15:40", "who": "postmortem", "text": "AMD"}],
      "chats": [], "last_cycle": "2026-12-02 08:00 ET", "radar_live_at": t0.timestamp()}
A._SEEN.clear()
A.scan(st, t0)
check(st["agent_clock"]["since"] == "2026-12-02 08:00" and not st["agent_clock"].get("flag_at"), "the first look after a start records nothing")
t1 = t0.replace(hour=16, minute=21)
st["flags"]["radar:2026-12-02"] = True
st["radar_live_at"] = t1.timestamp()
st["last_cycle"] = "2026-12-02 16:21 ET"
A.scan(st, t1)
check(st["agent_clock"]["flag_at"]["radar"] == "2026-12-02 16:21", "the 4:20 PM sweep's mark is noted at the minute it appears")
day = st["agent_clock"]["days"]["2026-12-02"]
check(day["radar"]["checks"] >= 2, f"checks counted per day for the wake test ({day['radar']})")
A.worked(st, "radar")
check(st["agent_clock"]["days"][dt.datetime.now(NY).strftime("%Y-%m-%d")]["radar"]["woke"] >= 1, "an AI call counts as a wake")

v = A.view(st, t1, hol)
r = v["radar"]
check(r["checked"] >= "2026-12-02 16:21" and r["result"] == "nothing to post" and r["posted"] == "2026-11-30 16:25",
      f"Radar Scout: checked today with nothing to post, last posted Nov 30 ({r['checked']}, {r['result']})")
check(r["next"] == "Thu 4:20 PM (the 4:20 PM sweep)" and r["wakes"].startswith("a big move") and r["trigger_only"],
      f"its next run (the live watch isn't a run) and what wakes it ({r['next']})")
check(v["postmortem"]["next"] is None, "a trigger-only agent has no next run: its card says what wakes it")
pmv = v["postmortem"]
check(pmv["wakes"] == "a closed trade" and pmv["checked"] >= "2026-12-02 16:21" and pmv["posted"] == "2026-12-01 15:40",
      "Postmortem: wakes on a closed trade, watching every cycle, last posted Dec 1")
check(v["conditions"]["next"].startswith("Wed 8:45 PM"), f"the pre-open post's next run ({v['conditions']['next']})")
check(v["core"]["next"] is None and v["core"]["runs"].startswith("off"), "an agent that's off says so")

alerts, imp = [], []
t2 = t0.replace(hour=17, minute=40)
st["flags"].pop("radar:2026-12-02")
st["radar_live_at"] = t1.timestamp()  # the live check stopped at 4:21
st["last_cycle"] = "2026-12-02 17:40 ET"
out = A.tick(st, t2, hol, lambda ti, b: alerts.append((ti, b)), lambda w, y, r_: imp.append((w, r_)), covered={"premarket:{d}"})
check(any("Radar Scout missed the 4:20 PM sweep" in b for _, b in alerts) and any("the live check hasn't run for 79 minutes" in b for _, b in alerts),
      f"missed schedules alert Faudel ({[b[:70] for _, b in alerts]})")
check(any(w == "agent missed its schedule: Radar Scout" and r_ == "radar" for w, r_ in imp), "and the Improver")
check(not any(b.startswith(("Desk Chief missed the 7 AM", "Nowcast missed")) for _, b in alerts),
      "the 7 AM check-in is the watchdog's (it alerts and retries): not alerted twice")
n = len(alerts)
A.tick(st, t2.replace(minute=50), hol, lambda ti, b: alerts.append((ti, b)), lambda w, y, r_: imp.append((w, r_)), covered={"premarket:{d}"})
check(len(alerts) == n, "once per miss")
check(st["agent_schedule"]["radar"]["late"] and "missed the 4:20 PM sweep" in st["agent_schedule"]["radar"]["late"], "the card shows the miss")

st2 = {"flags": {}, "watchdog_since": "2026-12-01 00:00"}
sent = []
watchdog.check(st2, dt.datetime(2026, 12, 2, 16, 50), lambda n: n.time(), hol, lambda a, b: sent.append(a), lambda txt: None)
reqs = json.load(open(events.IMPROVER_REQ))["items"]
check(sent and any(x["what"].startswith("missed job: Evening review") for x in reqs), "a job the watchdog catches goes to the Improver too")

print("t53 OK" if ok else "t53 FAILED")
sys.exit(0 if ok else 1)
