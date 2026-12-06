"""The "Research chats look paused" watch follows each task's own schedule (hunt.overdue; Faudel, Dec 5 2026: "still
expects the old hourly Hunter. Set it to each task's current schedule, so it only alerts when a run is really overdue").

The old rule alerted whenever the Hunter's last run was 3 hours old; since Dec 3 the Hunter runs every 4 hours, so it
alerted every day. Now each scheduled task is checked against its own times (research/budget/schedule.json) and its own
lines in the run log (research/budget/runs.jsonl), with time for the run to finish and for its line to reach the VM."""
import os, sys, json, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
from zoneinfo import ZoneInfo
import hunt

ok = True
NY = ZoneInfo("America/New_York")


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


ny = lambda s: dt.datetime.fromisoformat(s).replace(tzinfo=NY)
clock = lambda x: x.strftime("%Y-%m-%d %H:%M") if x else None

# ---- cron lines
check(hunt._field("*/4", 0, 23) == [0, 4, 8, 12, 16, 20] and hunt._field("1,3,5", 0, 23) == [1, 3, 5] and hunt._field("9-11", 0, 23) == [9, 10, 11]
      and hunt._field("7", 0, 59) == [7] and len(hunt._field("*", 0, 59)) == 60, "cron fields: every 4 hours, a list, a range, one value, any")
H, NS, WK, WB = ("9 */4 * * *", "UTC"), ("5 1,3,5 * * *", "America/New_York"), ("35 13 * * 6", "America/New_York"), ("23 15 * * 0", "America/New_York")
check(clock(hunt.last_fire(*H, ny("2026-12-05 18:30"))) == "2026-12-05 15:09" and clock(hunt.last_fire(*H, ny("2026-12-05 19:09"))) == "2026-12-05 19:09"
      and clock(hunt.last_fire(*H, ny("2026-12-05 19:08"))) == "2026-12-05 15:09", "the Hunter (minute 9 of every 4th hour, UTC) in New York time")
check(clock(hunt.last_fire(*H, ny("2026-07-01 12:00"))) == "2026-07-01 08:09", "and in summer time (12:09 UTC is 8:09 AM)")
check(clock(hunt.last_fire(*NS, ny("2026-12-05 02:00"))) == "2026-12-05 01:05" and clock(hunt.last_fire(*NS, ny("2026-12-05 00:30"))) == "2026-12-04 05:05",
      "the Night Shift (1:05, 3:05 and 5:05 AM New York)")
check(clock(hunt.last_fire(*WK, ny("2026-12-05 13:34"))) == "2026-11-28 13:35" and clock(hunt.last_fire(*WK, ny("2026-12-05 13:36"))) == "2026-12-05 13:35",
      "the weekly research run (Saturdays 1:35 PM)")
check(clock(hunt.last_fire(*WB, ny("2026-12-05 18:00"))) == "2026-11-29 15:23" and clock(hunt.last_fire("23 15 * * 7", "America/New_York", ny("2026-12-06 16:00"))) == "2026-12-06 15:23",
      "the World Brief (Sundays 3:23 PM; day 0 and day 7 are both Sunday)")
check(clock(hunt.last_fire(*H, dt.datetime(2026, 12, 5, 18, 30))) == "2026-12-05 15:09", "a clock time without a zone is read as New York time")

# ---- the schedule file matches the scheduled tasks as they run now
sched = json.load(open(hunt.SCHEDULE))
by = {t["task"]: t for t in sched["tasks"]}
want = {"Hunter": ("9 */4 * * *", "UTC", 25), "Night Shift": ("5 1,3,5 * * *", "America/New_York", 15),
        "Decision-Makers": ("50 4,16 * * *", "America/New_York", 15), "Explorer": ("20 0,8,16 * * *", "America/New_York", 15),
        "Creator": ("40 */8 * * *", "UTC", 15), "Weekly research": ("35 13 * * 6", "America/New_York", 60),
        "Improver": ("7 19 * * *", "America/New_York", None), "World Brief": ("23 15 * * 0", "America/New_York", None)}
check(set(by) == set(want) and all(by[k]["cron"] == v[0] and by[k]["tz"] == v[1] and (v[2] is None or by[k]["cap_min"] == v[2]) for k, v in want.items()),
      "research/budget/schedule.json lists the 8 scheduled tasks with their current times and time caps")
real = hunt._runs()
if real:
    named = [k for k, t in by.items() if any(any(m in str(r["task"]).lower() for m in t["match"]) for r in real)]
    check(len(named) >= 6, f"the task names in the run log are found by the schedule's match words ({sorted(named)})")
check("hourly" not in open("hunt.py").read().split("def alerts(")[1].split("\ndef ")[0], "the alert no longer talks about an hourly Hunter")
check("research/budget/schedule.json" in open("CLAUDE.md").read(), "CLAUDE.md tells every session to keep the schedule file in step")

# ---- overdue
S = {"since": "2026-12-04 00:00", "tasks": [
    {"task": "Hunter", "match": ["hunter"], "cron": "9 */4 * * *", "tz": "UTC", "cap_min": 25},
    {"task": "Night Shift", "match": ["night shift"], "cron": "5 1,3,5 * * *", "tz": "America/New_York", "cap_min": 15},
    {"task": "World Brief", "match": ["world brief"], "cron": "23 15 * * 0", "tz": "America/New_York", "cap_min": 60, "since": "2026-12-06 00:00"},
    {"task": "Broken", "match": ["broken"], "cron": "not a cron line", "tz": "UTC"}]}
line = lambda task, a, b: {"task": task, "start": a, "end": b, "item": "x", "result": "done"}
R = [line("Swing Desk: Playbook & Data Hunter", "2026-12-05 11:09", "2026-12-05 11:13"),
     line("Swing Desk: Playbook & Data Hunter", "2026-12-05 15:09", "2026-12-05 15:13"),
     line("Swing Desk: Night Shift", "2026-12-05 05:05", "2026-12-05 05:08")]
od = lambda when, runs=R: hunt.overdue(ny(when), S, runs)
check(od("2026-12-05 18:14") == [], "3 hours after the Hunter's 3:09 PM run (where the old rule alerted): nothing is overdue")
check(od("2026-12-05 19:40") == [] and od("2026-12-05 21:00") == [], "its 7:09 PM run gets its time cap and the VM's sync time before it counts as late")
late = od("2026-12-05 21:10")
check(len(late) == 1 and late[0] == {"task": "Hunter", "due": "2026-12-05 19:09", "by": "2026-12-05 21:04", "last": "2026-12-05 15:13"},
      f"after that, with no log line, the 7:09 PM run is overdue ({late})")
check(od("2026-12-05 21:10", R + [line("Swing Desk: Playbook & Data Hunter", "2026-12-05 19:02", "2026-12-05 19:20")]) == [],
      "a run that started a few minutes early or ran past its cap still counts")
check(od("2026-12-05 21:10", R + [line("Swing Desk: Hunter", "2026-12-05 19:10", "")]) == [], "a line with only its start counts too")
late = od("2026-12-06 04:00")
check([(x["task"], x["due"]) for x in late] == [("Hunter", "2026-12-05 23:09"), ("Night Shift", "2026-12-06 01:05")],
      f"each task is judged on its own schedule, also while its newest run is still inside its time cap ({[(x['task'], x['due'][11:]) for x in late]})")
check(od("2026-12-06 04:00", R + [line("Swing Desk: Playbook & Data Hunter", "2026-12-06 03:09", "2026-12-06 03:14"),
                                  line("Swing Desk: Night Shift", "2026-12-06 03:05", "2026-12-06 03:07")]) == [],
      "one missed run stops counting once the next run has reported")
check(all(x["task"] != "World Brief" for x in od("2026-12-06 14:00")) and [x["task"] for x in od("2026-12-06 18:00", R + [
    line("Swing Desk: Playbook & Data Hunter", "2026-12-06 15:09", "2026-12-06 15:13"), line("Swing Desk: Night Shift", "2026-12-06 05:05", "2026-12-06 05:08")])] == ["World Brief"],
      "a task isn't checked before the first run its schedule expects; after that it is")
p = os.path.join(tempfile.mkdtemp(), "runs.jsonl")
open(p, "w").write(json.dumps(R[1]) + "\n<<<<<<< HEAD\n\n" + json.dumps(R[2]) + "\n{broken\n")
check([r["task"] for r in hunt._runs(p)] == [R[1]["task"], R[2]["task"]] and hunt._runs(os.path.join(tempfile.mkdtemp(), "none.jsonl")) == [],
      "a damaged line in the run log is skipped; a missing log is an empty one")

# ---- the real log, Dec 4 to Dec 5 evening: no false alarm at any quarter hour
if any(str(r.get("start", "")).startswith("2026-12-04") for r in real):
    t, hits = ny("2026-12-04 00:00"), {}
    while t <= ny("2026-12-05 18:30"):
        seen = [r for r in real if (hunt._clock(r.get("end")) or hunt._clock(r.get("start")) or dt.datetime.max) <= t.replace(tzinfo=None) - dt.timedelta(minutes=60)]
        for o in hunt.overdue(t, sched, seen):
            hits.setdefault((o["task"], o["due"]), clock(t))
        t += dt.timedelta(minutes=15)
    check(hits == {}, f"replaying the real run log (each line seen an hour after its run ended): no false alarm ({hits})")

# ---- the alert
sent = []
once = lambda st, key, title, body, **k: sent.append((key, title, body))
hunt.overdue = lambda now, schedule=None, runs=None: []
st = {"hunt": {"heartbeat": {"hours_since": 3.5}}, "flags": {}}
hunt.alerts(st, once, dt.date(2026, 12, 5), ny("2026-12-05 18:40"))
check(sent == [] and st["hunt"]["overdue"] == [], "3.5 hours since the Hunter's last run, everything on schedule: no alert")
hunt.overdue = lambda now, schedule=None, runs=None: [{"task": "Hunter", "due": "2026-12-05 19:09", "by": "2026-12-05 21:04", "last": "2026-12-05 15:13"},
                                                    {"task": "Creator", "due": "2026-12-05 19:40", "by": "2026-12-05 21:25", "last": None}]
hunt.alerts(st, once, dt.date(2026, 12, 5), ny("2026-12-05 21:30"))
check(len(sent) == 1 and sent[0][0] == "hunt_quiet:2026-12-05" and sent[0][1] == "Research chats look paused"
      and "Hunter (due 7:09 PM, last ran 3:13 PM)" in sent[0][2] and "Creator (due 7:40 PM, last ran never)" in sent[0][2],
      f"overdue runs: one alert a day, naming each late run and its last run ({sent[0][2][:90] if sent else None})")
st["hunt"]["heartbeat"] = {"siblings_failed": ["Swing Desk: Explorer"], "trouble": "the vault look-up is slow"}
hunt.overdue = lambda now, schedule=None, runs=None: []
sent.clear()
hunt.alerts(st, once, dt.date(2026, 12, 5), ny("2026-12-05 21:45"))
check([k for k, _, _ in sent] == ["hunt_failed:2026-12-05", "hunt_trouble:2026-12-05"], "a failed run and the Hunter's own trouble report still alert")

print("t81 OK" if ok else "t81 FAILED")
sys.exit(0 if ok else 1)
