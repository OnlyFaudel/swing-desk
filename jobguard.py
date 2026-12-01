"""No restart while data jobs run (Faudel, Nov 30 2026: "make tonight's timing the rule: no pushes while data jobs are
running").

New code reaches the bot when a save pulls it, and the bot restarts to load it. A restart ends every job the bot started
(systemd stops the whole service), and some jobs can't be redone: the after-close option chains (options_rec.py full rest,
4:10-6 PM) only exist while the quotes are live. On Nov 30 a 4:05 PM push restarted the bot at 4:15 and cut that recording
short. So:
  - running() lists the bot's jobs from the operating system (every Python process started in the bot's folder except
    the bot itself), so a job added later is covered without registering it anywhere;
  - when new code arrives while any job runs, the restart waits (st["restart_pending"]) and happens at the first loop
    after the last job ends. A restart that had to wait never lands in market hours (9:25 AM-4:05 PM on trading days):
    it waits for 4:05;
  - the list is saved in state.json (st["jobs_running"]) so a chat session or researcher can see it before pushing
    (pushcheck.py, PUSHING.md);
  - after 3 hours of waiting the owner gets one alert naming the jobs (a job that hangs would otherwise hold new code
    back forever). The jobs are never killed for a restart.
"""
import datetime as dt
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
WAIT_ALERT_H = 3
MARKET = (dt.time(9, 25), dt.time(16, 5))


def _boot():
    try:
        for line in open("/proc/stat"):
            if line.startswith("btime"):
                return int(line.split()[1])
    except Exception:
        pass
    return None


def running(root=ROOT, me=None):
    """The bot's jobs now: [{"pid", "job" ("options_rec.py full rest"), "since" ("HH:MM" New York), "minutes"}]."""
    me = os.getpid() if me is None else me
    root = os.path.realpath(root)
    boot, hz = _boot(), os.sysconf("SC_CLK_TCK") if hasattr(os, "sysconf") else 100
    out = []
    try:
        pids = [p for p in os.listdir("/proc") if p.isdigit()]
    except Exception:
        return out
    for p in pids:
        pid = int(p)
        if pid == me:
            continue
        try:
            if os.path.realpath(os.readlink(f"/proc/{p}/cwd")) != root:
                continue
            cmd = [c.decode("utf-8", "replace") for c in open(f"/proc/{p}/cmdline", "rb").read().split(b"\0") if c]
            if not cmd or "python" not in os.path.basename(cmd[0]):
                continue
            stat = open(f"/proc/{p}/stat").read()
            fields = stat.rsplit(")", 1)[1].split()
            if fields[0] in ("Z", "X"):  # finished, not yet reaped
                continue
            if any(a.endswith("run.py") for a in cmd[1:2]):  # another copy of the bot itself (a manual run): not a data job
                continue
            started = None
            if boot:
                started = boot + int(fields[19]) / hz
            since = dt.datetime.fromtimestamp(started) if started else None
            args = [os.path.basename(a) if i == 0 else a for i, a in enumerate(c for c in cmd[1:] if not c.startswith("-"))]
            out.append({"pid": pid, "job": " ".join(args)[:80] or os.path.basename(cmd[0]),
                        "since": _et(since).strftime("%H:%M") if since else "",
                        "minutes": round((dt.datetime.now() - since).total_seconds() / 60) if since else None})
        except Exception:
            continue
    return sorted(out, key=lambda j: j["pid"])


def _et(t):
    try:
        from zoneinfo import ZoneInfo
        return t.astimezone(ZoneInfo("America/New_York"))
    except Exception:
        return t


def note(st, now, jobs=None):
    """Save the current list in state (every loop): what a pusher checks."""
    jobs = running() if jobs is None else jobs
    st["jobs_running"] = {"at": now.strftime("%Y-%m-%d %H:%M"), "jobs": [{k: j[k] for k in ("job", "since", "minutes")} for j in jobs]}
    return jobs


def new_code(st, now, changed, jobs=None):
    """New code arrived. True = restart now (no job running); False = wait, recorded in st["restart_pending"]."""
    jobs = running() if jobs is None else jobs
    if not jobs:
        st.pop("restart_pending", None)
        return True
    rp = st.get("restart_pending") or {"since": now.strftime("%Y-%m-%d %H:%M"), "files": []}
    rp["files"] = sorted(set(rp["files"]) | set(f for f in changed.split("\n") if f))[:30]
    rp["waiting_for"] = [j["job"] for j in jobs]
    st["restart_pending"] = rp
    return False


def key_request(st, now, root=ROOT):
    """deploy/add-key.sh leaves the new key's NAME (never its value) in .restart_request (git-ignored). The restart it
    needs then waits for a safe moment exactly like new code (ready(): no data job, not in market hours). Returns the
    names taken; the file is removed."""
    import re
    rq = os.path.join(root, ".restart_request")
    if not os.path.exists(rq):
        return []
    try:
        names = sorted({n for n in open(rq).read().split() if re.fullmatch(r"[A-Z][A-Z0-9_]{2,39}", n)})[:10]
    finally:
        os.remove(rq)
    if names:
        rp = st.get("restart_pending") or {"since": now.strftime("%Y-%m-%d %H:%M"), "files": []}
        rp["files"] = sorted(set(rp.get("files") or []) | {f"new key: {n}" for n in names})[:30]
        st["restart_pending"] = rp
    return names


def ready(st, now, trading_day, jobs=None):
    """A waiting restart: (go, why). Goes at the first loop with no job running, never inside market hours."""
    rp = st.get("restart_pending")
    if not rp:
        return False, ""
    jobs = running() if jobs is None else jobs
    if jobs:
        rp["waiting_for"] = [j["job"] for j in jobs]
        return False, "jobs"
    if trading_day and MARKET[0] <= now.time() < MARKET[1]:
        rp["waiting_for"] = ["market hours (restarts at 4:05 PM)"]
        return False, "market"
    return True, ""


def overdue(st, now):
    """The alert text once the restart has waited WAIT_ALERT_H hours on jobs, else None (the caller sends it once)."""
    rp = st.get("restart_pending")
    if not rp or rp.get("alerted"):
        return None
    try:
        since = dt.datetime.strptime(rp["since"], "%Y-%m-%d %H:%M")
    except Exception:
        return None
    hours = (now.replace(tzinfo=None) - since).total_seconds() / 3600
    if hours < WAIT_ALERT_H or rp.get("waiting_for", [""])[0].startswith("market hours"):
        return None
    rp["alerted"] = now.strftime("%Y-%m-%d %H:%M")
    jobs = ", ".join(rp.get("waiting_for") or []) or "a job"
    return (f"New code has waited {hours:.0f} hours to load: still running: {jobs}. The bot restarts by itself when they "
            "finish; nothing is killed. If a job looks stuck, it needs a look.")
