"""Boot guard: new code that can't run is rolled back by the bot itself (Faudel, Dec 1 2026: "Anything that breaks gets
rolled back automatically").

- The code version is a fingerprint of the code files (every .py outside research/ and tests/, config.json,
  requirements.txt, deploy/). The bot's own saves (state, page, memory) don't change it.
- A version becomes GOOD once the bot has run it for 30 minutes with at least 2 clean cycles.
- A version that isn't the good one is BROKEN when it exits at start 3 times within 30 minutes (4 starts), or when its
  first 3 cycles in a row fail. Then every code file goes back to the good version in one commit, which is pushed;
  Faudel gets one alert, the change log gets the entry, and the bot restarts on the good code.
- The good version itself is never rolled back: if it keeps crashing, that's an outage or the machine, so it alerts.

Only acts inside the always-on service on the VM (`run.py daemon` with AUTO_GIT=1). Its notes live in .bootguard.json
(VM only, not in git). Standard library only, and imported first, so a broken module elsewhere can't stop it.
"""
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import time
import traceback
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(ROOT, ".bootguard.json")
CHANGELOG = os.path.join(ROOT, "memory", "changelog.json")
CRASH_STARTS = 4          # starts of one version within CRASH_WINDOW = 3 quick exits
CRASH_WINDOW = 30 * 60
GOOD_AFTER = 30 * 60      # seconds of running ...
GOOD_CYCLES = 2           # ... and clean cycles before a version is good
BAD_CYCLES = 3            # failed cycles in a row that roll a new version back
BAD_WINDOW = 2 * 3600     # ... within this long after its start
RUN = {}                  # this process: {"fp", "commit", "t", "ok", "bad"}


def _run(*args, timeout=60):
    """(ok, output) of one git command in the bot's folder."""
    try:
        r = subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True, timeout=timeout)
        return r.returncode == 0, r.stdout.strip()
    except Exception:
        return False, ""


def _git(*args, timeout=60):
    ok, out = _run(*args, timeout=timeout)
    return out if ok else ""


def is_code(path):
    """A file whose change changes what the bot runs (a restart loads it)."""
    if path.startswith(("research/", "tests/")):
        return False
    return path.endswith(".py") or path in ("config.json", "requirements.txt") or path.startswith("deploy/")


def fingerprint(commit="HEAD"):
    """(fingerprint of the code files at `commit`, that commit's sha)."""
    sha = _git("rev-parse", commit)
    if not sha:
        return "", ""
    rows = [ln for ln in _git("ls-tree", "-r", sha).splitlines() if ln and is_code(ln.split("\t", 1)[-1])]
    return (hashlib.sha1("\n".join(rows).encode()).hexdigest()[:12] if rows else ""), sha


def active():
    return len(sys.argv) > 1 and sys.argv[1] == "daemon" and os.environ.get("AUTO_GIT") == "1"


def load():
    try:
        return json.load(open(PATH))
    except Exception:
        return {"boots": [], "good": None, "rolled": [], "alerts": {}}


def save(d):
    tmp = PATH + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(d, fh, indent=1)
    os.replace(tmp, PATH)


def _scrub(s):
    try:
        import secrets_guard
        return secrets_guard.scrub(str(s))
    except Exception:
        return "(details hidden: the scrubber could not load)"


def alert(title, body, d=None, key=None):
    """One phone alert (ntfy, straight from here: the bot's own notify may be the broken part), once per key per day."""
    if d is not None and key:
        k = f"{key}:{dt.date.today()}"
        if d.setdefault("alerts", {}).get(k):
            return
        d["alerts"][k] = True
        d["alerts"] = dict(list(d["alerts"].items())[-40:])
    title, body = _scrub(title), _scrub(body)
    print(f"[bootguard] {title} | {body}", flush=True)
    topic = (os.environ.get("NTFY_TOPIC") or "").strip()
    for pre in ("https://", "http://", "ntfy.sh/"):
        topic = topic[len(pre):] if topic.startswith(pre) else topic
    topic = topic.strip("/ ")
    if not topic or os.environ.get("DESK_MOCK") == "1":
        return
    try:
        h = {"Title": title.encode("ascii", "ignore").decode(), "Tags": "rotating_light", "Priority": "high"}
        if os.environ.get("NTFY_TOKEN", "").strip():
            h["Authorization"] = "Bearer " + os.environ["NTFY_TOKEN"].strip()
        urllib.request.urlopen(urllib.request.Request(f"https://ntfy.sh/{topic}", data=body.encode(), headers=h), timeout=15)
    except Exception as e:
        print("[bootguard] alert failed", type(e).__name__, flush=True)


def changelog(entry):
    """Append to the desk's change log (memory/changelog.json): what was tried, shipped, failed or rolled back."""
    try:
        d = json.load(open(CHANGELOG))
    except Exception:
        d = {"entries": []}
    d.setdefault("entries", []).append({"at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), **entry})
    d["entries"] = d["entries"][-2000:]
    os.makedirs(os.path.dirname(CHANGELOG), exist_ok=True)
    tmp = CHANGELOG + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(d, fh, indent=1)
    os.replace(tmp, CHANGELOG)


def _hook(kind, value, tb):
    """An uncaught error: keep its last lines (keys scrubbed) so the alert can say what broke."""
    try:
        d = load()
        d["last_crash"] = {"t": time.time(), "fp": RUN.get("fp"), "tb": _scrub("".join(traceback.format_exception(kind, value, tb))[-1500:])}
        save(d)
    except Exception:
        pass
    sys.__excepthook__(kind, value, tb)


def boot(now=None):
    """Called first thing at every start. Records the start; rolls back a new version that keeps exiting at start."""
    if not active():
        return None
    now = now or time.time()
    fp, sha = fingerprint()
    RUN.clear()
    RUN.update(fp=fp, commit=sha, t=now, ok=0, bad=0)
    sys.excepthook = _hook
    d = load()
    d["boots"] = (d.get("boots") or [])[-60:] + [{"t": now, "fp": fp, "commit": sha}]
    recent = [b for b in d["boots"] if b["fp"] == fp and now - b["t"] <= CRASH_WINDOW]
    out = None
    if fp and len(recent) >= CRASH_STARTS:
        good = d.get("good") or {}
        crash = (d.get("last_crash") or {}).get("tb", "")
        mins = max(1, round((now - recent[0]["t"]) / 60))
        why = f"it exited at start {len(recent) - 1} times in {mins} minute{'s' if mins != 1 else ''}"
        if good.get("fp") and good["fp"] != fp:
            save(d)
            out = rollback(d, why, crash)
            if out:
                os._exit(0)  # systemd starts the good code in 20 seconds
        else:
            alert("Desk keeps crashing at start", f"Code {sha[:8]} ({'the last good version' if good.get('fp') == fp else 'no good version on file yet'}): "
                  f"{why}. Not a code change, so nothing to roll back: likely an outage or the machine. Last error: {crash[-300:]}", d, f"crashloop:{fp}")
    save(d)
    return out


def cycle(ok, now=None, err=None):
    """Called after each full cycle. Marks a version good, or rolls a new one back when its first cycles all fail.
    Returns "rollback" when the caller should save and exit so systemd starts the good code."""
    if not active() or not RUN.get("fp"):
        return None
    now = now or time.time()
    if ok:
        RUN["ok"], RUN["bad"] = RUN["ok"] + 1, 0
        if not RUN.get("marked") and RUN["ok"] >= GOOD_CYCLES and now - RUN["t"] >= GOOD_AFTER:
            d = load()
            if (d.get("good") or {}).get("fp") != RUN["fp"]:
                d["good"] = {"fp": RUN["fp"], "commit": RUN["commit"], "since": now}
                save(d)
            RUN["marked"] = True
        return None
    RUN["bad"] += 1
    d = load()
    good = d.get("good") or {}
    if RUN["bad"] >= BAD_CYCLES and RUN["ok"] == 0 and now - RUN["t"] <= BAD_WINDOW and good.get("fp") and good["fp"] != RUN["fp"]:
        return "rollback" if rollback(d, f"its first {RUN['bad']} cycles all failed", _scrub(err or "")) else None
    return None


def rollback(d, why, crash=""):
    """Every code file back to the good version: one commit, pushed. True when done."""
    good = d.get("good") or {}
    bad_fp, bad_sha = RUN.get("fp"), RUN.get("commit")
    if not good.get("commit") or any(r.get("from_fp") == bad_fp for r in d.get("rolled") or []):
        return False  # nothing to go back to, or this version was already rolled back once (don't fight a re-push)
    rows = [ln.split("\t") for ln in _git("diff", "--name-status", "--no-renames", good["commit"], "HEAD").splitlines() if ln]
    rows = [r for r in rows if is_code(r[-1])]
    files = []
    for row in rows:
        st_, path = row[0], row[-1]
        if st_.startswith("A"):
            _git("rm", "-q", "--", path)
        else:
            _git("checkout", good["commit"], "--", path)
        files.append(path)
    if not files:
        return False
    msg = f"rollback: code back to {good['commit'][:8]} ({why})"
    if not _run("commit", "-q", "-m", msg, "--only", "--", *files)[0]:
        return False
    new_fp, new_sha = fingerprint()
    if not _run("push", "-q", timeout=120)[0]:  # someone pushed meanwhile: replay the rollback on top, keep its side
        _run("pull", "-q", "--rebase", "--autostash", "-X", "theirs", timeout=120)
        _run("push", "-q", timeout=120)
    d["good"] = {"fp": new_fp, "commit": _git("rev-parse", "HEAD") or new_sha, "since": time.time(), "note": "rollback"}
    d.setdefault("rolled", []).append({"t": time.time(), "from_fp": bad_fp, "from": bad_sha, "to": good["commit"], "why": why,
                                       "files": files[:40], "error": crash[-600:]})
    d["rolled"] = d["rolled"][-30:]
    save(d)
    changelog({"kind": "rolled_back", "what": f"code {str(bad_sha)[:8]} rolled back to {good['commit'][:8]}", "why": why,
               "files": files[:40], "error": crash[-300:]})
    alert("Desk rolled back new code", f"New code {str(bad_sha)[:8]} broke ({why}). Every code file is back to {good['commit'][:8]}, "
          f"which ran fine; the bot restarts on it now. Changed files: {', '.join(files[:6])}. Last error: {crash[-240:]}")
    return True
