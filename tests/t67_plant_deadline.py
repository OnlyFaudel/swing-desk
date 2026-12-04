# t67: the Plant report's deadline leaves room for the reactor watch's one retry. Dec 3: the NRC page failed at 8:30 AM,
# the reactor watch retried an hour later as designed (9:30:10), and the watchdog's 9:30:00 deadline alerted "Missed job:
# Plant report" seconds before the report posted at 9:31. The first try is at 8:30 and a failed try waits 3,600 seconds,
# so the deadline has to sit after 9:30. A second failed try (next at 10:30) still alerts.
import os, re, sys, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import watchdog

job = next(j for j in watchdog.JOBS if j[0] == "Plant report")
src = open("run.py").read()
m = re.search(r'now\.time\(\) >= dt\.time\((\d+), (\d+)\) and st\["flags"\]\.get\(f"reactors:\{today\}"\) is None', src)
assert m, "the reactor watch's first try isn't where this test expects it"
wait = int(re.search(r'st\["reactor_retry_at"\] = time\.time\(\) \+ (\d+)', src).group(1))
retry = dt.datetime(2026, 12, 3, int(m.group(1)), int(m.group(2))) + dt.timedelta(seconds=wait)
due = dt.datetime.combine(retry.date(), job[2])
assert due >= retry + dt.timedelta(minutes=10), f"deadline {job[2]} leaves no room for the retry at {retry:%H:%M}"
assert due < retry + dt.timedelta(seconds=wait), "a second failed try must still alert"


def look(st, h, mi):
    notes = []
    out = watchdog.check(st, dt.datetime(2026, 12, 3, h, mi), lambda n: n.time(), lambda d: False,
                         lambda *a: notes.append(a), lambda *a: None)
    return [o for o in out if o.startswith("Plant report")]


import events
asked = []
events.improver_request = lambda *a, **k: asked.append(a)
base = lambda: {"flags": {"premarket:2026-12-03": True, "weather:2026-12-03": True}, "morning": {"date": "2026-12-03", "prepped": True},
                "watchdog_since": "2026-11-23 16:09"}
st = base()
assert look(st, 9, 31) == [], "9:31 with the retry just done: no alert (Dec 3's false alarm)"
st["flags"]["plantrep:2026-12-03"] = True
assert look(st, 9, 50) == [] and look(st, 12, 0) == []
late = base()
assert look(late, 9, 31) == []
got = look(late, job[2].hour, job[2].minute)
assert got and "retrying now" in got[0], got
assert any("Plant report" in a[0] for a in asked), "the Improver hears about a real miss"
print("ALL OK")
