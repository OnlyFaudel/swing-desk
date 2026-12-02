"""No restart while data jobs run (Faudel, Nov 30): jobguard lists the bot's jobs from /proc, holds new code while any
runs, never restarts a held update in market hours, alerts after 3 h; pushcheck blocks code pushes in market hours,
while jobs run, or while an update waits."""
import os, sys, time, json, tempfile, subprocess, datetime as dt
from zoneinfo import ZoneInfo
sys.path.insert(0, os.getcwd())
import jobguard as J, pushcheck as P
ET = ZoneInfo("America/New_York")

root = tempfile.mkdtemp()
open(os.path.join(root, "options_rec.py"), "w").write("import time\ntime.sleep(30)\n")
open(os.path.join(root, "other.py"), "w").write("import time\ntime.sleep(30)\n")
# nothing running in that folder yet
assert J.running(root) == [], J.running(root)
# a job like the bot's (nice + python + script + args, started in the bot's folder, its own session)
p = subprocess.Popen(["nice", "-n", "15", sys.executable, "options_rec.py", "full", "rest"], cwd=root, start_new_session=True)
# a python process in ANOTHER folder is not ours
q = subprocess.Popen([sys.executable, os.path.join(root, "other.py")], cwd=tempfile.mkdtemp(), start_new_session=True)
time.sleep(0.6)
jobs = J.running(root)
assert len(jobs) == 1 and jobs[0]["job"] == "options_rec.py full rest" and jobs[0]["pid"] == p.pid, jobs
assert jobs[0]["minutes"] == 0 and len(jobs[0]["since"]) == 5, jobs
# a second copy of the bot itself (a manual run.py) is not a data job
open(os.path.join(root, "run.py"), "w").write("import time\ntime.sleep(30)\n")
r_ = subprocess.Popen([sys.executable, "run.py", "intel"], cwd=root, start_new_session=True)
time.sleep(0.4)
assert [j["job"] for j in J.running(root)] == ["options_rec.py full rest"], J.running(root)
r_.kill(); r_.wait()

st = {}
now = dt.datetime(2026, 11, 30, 16, 20, tzinfo=ET)  # Monday, after the close
J.note(st, now, jobs)
assert st["jobs_running"]["jobs"][0]["job"] == "options_rec.py full rest" and st["jobs_running"]["at"] == "2026-11-30 16:20"
# new code arrives while it runs: wait
assert J.new_code(st, now, "run.py\nkeyed.py", jobs) is False
assert st["restart_pending"]["files"] == ["keyed.py", "run.py"] and st["restart_pending"]["waiting_for"] == ["options_rec.py full rest"]
assert J.ready(st, now, True, jobs) == (False, "jobs")
# more code arrives: merged
J.new_code(st, now, "secrets_guard.py", jobs)
assert st["restart_pending"]["files"] == ["keyed.py", "run.py", "secrets_guard.py"]
# the job ends: next loop restarts (after the close)
p.kill(); p.wait()
assert J.running(root) == []
assert J.ready(st, dt.datetime(2026, 11, 30, 18, 2, tzinfo=ET), True, []) == (True, "")
# with nothing running, new code restarts at once (as before), and clears any old wait
st2 = {"restart_pending": {"since": "x", "files": []}}
assert J.new_code(st2, now, "run.py", []) is True and "restart_pending" not in st2
# a held update whose jobs end in market hours waits for 4:05 PM; a non-trading day doesn't
st3 = {"restart_pending": {"since": "2026-12-01 06:00", "files": ["run.py"]}}
assert J.ready(st3, dt.datetime(2026, 12, 1, 9, 40, tzinfo=ET), True, []) == (False, "market")
assert J.ready(st3, dt.datetime(2026, 12, 1, 16, 5, tzinfo=ET), True, []) == (True, "")
assert J.ready(st3, dt.datetime(2026, 12, 5, 11, 0, tzinfo=ET), False, []) == (True, "")
# alert once after 3 hours of waiting on jobs (not for the market-hours hold)
st4 = {"restart_pending": {"since": "2026-11-30 16:20", "files": ["run.py"], "waiting_for": ["options_rec.py full rest"]}}
assert J.overdue(st4, dt.datetime(2026, 11, 30, 18, 0, tzinfo=ET)) is None
m = J.overdue(st4, dt.datetime(2026, 11, 30, 19, 30, tzinfo=ET))
assert m and "options_rec.py full rest" in m and "3 hours" in m, m
assert J.overdue(st4, dt.datetime(2026, 11, 30, 21, 0, tzinfo=ET)) is None  # once
st5 = {"restart_pending": {"since": "2026-12-01 06:00", "files": ["run.py"], "waiting_for": ["market hours (restarts at 4:05 PM)"]}}
assert J.overdue(st5, dt.datetime(2026, 12, 1, 12, 0, tzinfo=ET)) is None
q.kill(); q.wait()

# ---------------------------------------------------------------- pushcheck
assert P.restarts_bot("run.py") and P.restarts_bot("tools/x.py") and P.restarts_bot("config.json") and P.restarts_bot("deploy/setup_vm.sh")
assert not P.restarts_bot("research/round87_pairs.py") and not P.restarts_bot("PUSHING.md") and not P.restarts_bot("research/hunt/requests.json")
mon = lambda h, m: dt.datetime(2026, 11, 30, h, m, tzinfo=ET)
ok, out = P.check(mon(11, 0), fetch=False, state={}, outgoing=["research/x.py", "research/hunt/requests.json"])
assert ok and "nothing in this push restarts" in out[0], out
ok, out = P.check(mon(11, 0), fetch=False, state={}, outgoing=["run.py"])
assert not ok and "market hours" in out[-1], out
# a Saturday morning is not market hours
ok, out = P.check(dt.datetime(2026, 12, 5, 11, 0, tzinfo=ET), fetch=False, state={"jobs_running": {"at": "2026-12-05 10:50", "jobs": []}}, outgoing=["run.py"])
assert ok, out
# Thanksgiving (holiday) is not market hours either
ok, out = P.check(dt.datetime(2026, 11, 26, 11, 0, tzinfo=ET), fetch=False, state={"jobs_running": {"at": "2026-11-26 10:55", "jobs": []}}, outgoing=["run.py"])
assert ok, out
# jobs running at the last save
stj = {"jobs_running": {"at": "2026-11-30 17:20", "jobs": [{"job": "records.py evening", "since": "17:40", "minutes": 5}]}}
ok, out = P.check(mon(17, 25), fetch=False, state=stj, outgoing=["run.py"])
assert not ok and "records.py evening" in out[-1], out
# an earlier push still waiting
ok, out = P.check(mon(19, 0), fetch=False, state={"jobs_running": {"at": "2026-11-30 18:55", "jobs": []},
                                                   "restart_pending": {"since": "2026-11-30 18:10", "waiting_for": ["x.py"]}}, outgoing=["run.py"])
assert not ok and "still waiting" in out[-1], out
# quiet and fresh: go
ok, out = P.check(mon(19, 10), fetch=False, state={"jobs_running": {"at": "2026-11-30 19:02", "jobs": []}}, outgoing=["run.py", "research/a.py"])
assert ok and out[-1].startswith("Go: no data job"), out
# stale (no save for 2 hours): wait
ok, out = P.check(mon(21, 10), fetch=False, state={"jobs_running": {"at": "2026-11-30 19:02", "jobs": []}}, outgoing=["run.py"])
assert not ok and "minutes old" in out[-1], out
# older bot (no jobs_running yet): the evening window blocks, later goes
ok, out = P.check(mon(17, 50), fetch=False, state={}, outgoing=["keyed.py"])
assert not ok and "3:45-6:30 PM" in out[-1], out
ok, out = P.check(mon(19, 10), fetch=False, state={}, outgoing=["keyed.py"])
assert ok, out
print("t27 jobguard + pushcheck: all passed")
