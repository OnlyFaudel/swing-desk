"""The price files live in the private repo (Faudel, Dec 2 2026: "Move the price files to the private repo tonight after
the evening jobs." Alpaca's terms: you cannot redistribute Alpaca API data, and the public repo held 10 years of it).

What moves (DIRS): the daily, 5- and 15-minute and intraday price files, the minute execution prices (labs), the
opening-range minute file (orbsip), the saved option quotes and their summaries, and the news vault (it holds Alpaca's
news headlines too). Results computed from them (research files, the page's percentages) stay public.

On the VM (it has the private repo's own deploy key, /home/desk/.ssh/swing_desk_data, write access):
  migrate()  once, at the first safe moment after the evening jobs (no job writing those folders, not 9:25 AM-4:05 PM on
             a trading day, not before 8:30 PM on one): clone swing-desk-data next to the bot, copy the folders in, push,
             check every file arrived (size and checksum), stop tracking them in the public repo (git rm --cached: the
             files stay on disk), then swap each folder for a link into the private clone. The old folders are kept in
             .moved/ for 7 days. Every step can be repeated safely; a failed step stops the move and alerts once.
  save()     with every GitHub save: commit and push whatever changed in the private clone.
Elsewhere (the research sessions, a chat session): `python3 datarepo.py link ../swing-desk-data` links the same folders to
a clone of the private repo, so code that reads data/daily keeps working. `python3 datarepo.py status` shows where each
folder points.
"""
import datetime as dt
import re
import hashlib
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
DIRS = ["data/daily", "data/candles5", "data/candles15", "data/intraday", "data/labs", "data/orbsip", "data/options",
        "data/options_summary", "data/vault"]
DEFAULT = {"url": "git@github.com:OnlyFaudel/swing-desk-data.git", "path": "/home/desk/swing-desk-data",
           "key": "/home/desk/.ssh/swing_desk_data", "move": False, "not_before": "20:30"}
KEEP_DAYS = 7


def conf(cfg):
    c = dict(DEFAULT)
    c.update((cfg or {}).get("data_repo") or {})
    return c


def _env(c):
    env = dict(os.environ)
    key = c.get("key") or ""
    if str(c.get("url", "")).startswith("git@") and key and os.path.exists(key):
        env["GIT_SSH_COMMAND"] = f"ssh -i {key} -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new"
    return env


def _git(path, *args, env=None, timeout=900):
    try:
        r = subprocess.run(["git", "-C", path, *args], capture_output=True, text=True, timeout=timeout, env=env)
        return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()
    except Exception as e:
        return 1, "", f"{type(e).__name__}: {e}"


def _scrub(t):
    try:
        import secrets_guard
        return secrets_guard.scrub(str(t))
    except Exception:
        return str(t)


def status(root=ROOT):
    out = {}
    for d in DIRS:
        p = os.path.join(root, d)
        tracked = bool(_git(root, "ls-files", "--", d)[1])
        out[d] = {"is": "link" if os.path.islink(p) else "folder" if os.path.isdir(p) else "missing",
                  "to": os.readlink(p) if os.path.islink(p) else None, "tracked_in_public": tracked}
    return out


def blocking_jobs(jobs):
    """Jobs that could be writing the moved folders. The 1-minute candles (CANDLE_MIN=1) write bigdata/ on the VM's disk
    only, so their long night backfill doesn't hold the move."""
    out = []
    for j in jobs or []:
        env = ""
        try:
            env = open(f"/proc/{j['pid']}/environ", "rb").read().decode("utf-8", "replace")
        except Exception:
            pass
        if "CANDLE_MIN=1\0" in env + "\0":
            continue
        out.append(j)
    return out


def _files(base):
    for dp, _, fs in os.walk(base):
        for f in fs:
            yield os.path.relpath(os.path.join(dp, f), base)


def _sha(p):
    h = hashlib.sha1()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def copy_in(src_root, dst_root, dirs=DIRS):
    """Copy every file of the folders (real folders only) into the private clone when it's missing or different."""
    n = 0
    for d in dirs:
        src = os.path.join(src_root, d)
        if not os.path.isdir(src) or os.path.islink(src):
            continue
        for rel in _files(src):
            a, b = os.path.join(src, rel), os.path.join(dst_root, d, rel)
            if os.path.exists(b) and os.path.getsize(a) == os.path.getsize(b) and _sha(a) == _sha(b):
                continue
            os.makedirs(os.path.dirname(b), exist_ok=True)
            shutil.copy2(a, b)
            n += 1
    return n


def verify(src_root, dst_root, dirs=DIRS):
    """Every file of the folders is in the private clone, byte for byte. Returns the problems (empty = all there)."""
    bad = []
    for d in dirs:
        src = os.path.join(src_root, d)
        if not os.path.isdir(src) or os.path.islink(src):
            continue
        for rel in _files(src):
            a, b = os.path.join(src, rel), os.path.join(dst_root, d, rel)
            if not os.path.exists(b) or os.path.getsize(a) != os.path.getsize(b) or _sha(a) != _sha(b):
                bad.append(f"{d}/{rel}")
    return bad


def _replay_and_push(path, env):
    """The remote moved: fetch it, replay our own commits on top, push once more. (rc, stderr of the last step)."""
    rc, _, err = _git(path, "fetch", "origin", "main", env=env)
    if rc:
        return rc, err
    rc, _, err = _git(path, "-c", "user.name=swing-desk VM", "-c", "user.email=OnlyFaudel@users.noreply.github.com",
                      "rebase", "FETCH_HEAD", env=env)
    if rc:
        _git(path, "rebase", "--abort", env=env)
        print("private repo: someone else changed files under data/; our commit waits (", _scrub(err)[:160], ")")
        return rc, err
    rc, _, err = _git(path, "push", "--progress", "origin", "HEAD:main", env=env)
    return rc, err


def commit_push(c, msg, env=None, guard=None):
    """Commit and push the private clone. (rc, bytes sent). guard(path) runs between the commit and the push: False
    blocks the push (rc 3; the commit waits in the clone for the next save)."""
    path = c["path"]
    env = env or _env(c)
    try:  # private values hidden in every changed text file first, as in the public saves
        import secrets_guard
        secrets_guard.scrub_files(path, paths=("data",))
    except Exception as e:
        print("secrets guard (private repo): scrub failed", type(e).__name__, _scrub(e)[:120])
    _git(path, "add", "-A", "--", "data")
    if _git(path, "diff", "--cached", "--quiet")[0] != 0:
        rc, _, err = _git(path, "-c", "user.name=swing-desk VM", "-c", "user.email=OnlyFaudel@users.noreply.github.com",
                          "commit", "-qm", msg)
        if rc:
            return rc, 0
    if guard is not None and not guard(path):
        return 3, 0
    rc, _, err = _git(path, "push", "--progress", "origin", "HEAD:main", env=env)
    if rc and re.search(r"rejected|fetch first|non-fast-forward", err or ""):
        # Someone else wrote to the private repo since our last push (Dec 8: the Time Machine's workflow file and its
        # results live there too). We only ever commit under data/, so our commits replay cleanly on top of theirs. If
        # they don't (another writer touched data/), put the clone back as it was: the commit waits for the next save.
        rc, err = _replay_and_push(path, env)
    sent = 0
    try:
        m = re.findall(r"Writing objects: 100% \(\d+/\d+\), ([\d.]+) (bytes|KiB|MiB|GiB)", err)
        if m:
            sent = int(float(m[-1][0]) * {"bytes": 1, "KiB": 1024, "MiB": 1048576, "GiB": 1073741824}[m[-1][1]])
    except Exception:
        pass
    return rc, sent


def leak_guard(st, now, alert=None):
    """Faudel, Nov 30: "Before every save or push, check every outgoing file for the actual value of every key and private
    setting in the VM's env file. If any value shows up anywhere, block the push, fix it, and alert me." The private repo's
    pushes get the same check as the public saves (run.py save_guard): returns guard(path) for commit_push."""
    def guard(path):
        import secrets_guard
        g = st.setdefault("secrets_guard", {"blocked": [], "check_errors": 0})
        try:
            hits = secrets_guard.outgoing(path)
            g["private_check_errors"] = 0
        except Exception as e:  # a check that can't run blocks the push too (alert after three in a row)
            g["private_check_errors"] = g.get("private_check_errors", 0) + 1
            print("secrets guard (private repo): check failed", type(e).__name__, _scrub(e)[:120])
            if alert and g["private_check_errors"] >= 3:
                alert("secrets_check_private", "Price-file saves paused: leak check not running",
                      f"The check for keys in the private repo's outgoing files failed {g['private_check_errors']} times in "
                      f"a row ({type(e).__name__}), so nothing goes to swing-desk-data until it works again. Trading goes on.")
            return False
        g["private_checked_at"] = now.strftime("%Y-%m-%d %H:%M")
        if not hits:
            return True
        names = sorted({n for h in hits for n in h["names"]})
        paths = sorted({h["path"] for h in hits})
        done = secrets_guard.fix(path, hits, f"data {now:%Y-%m-%d %H:%M} (leak check: hid {', '.join(names)} in "
                                             f"{len(paths)} file(s))")
        ok_ = not secrets_guard.outgoing(path)
        g["blocked"] = (g.get("blocked") or [])[-20:] + [{"at": now.strftime("%Y-%m-%d %H:%M"), "repo": "swing-desk-data",
                                                         "settings": names, "files": paths[:10], "fixed": ok_,
                                                         "kept_on_vm": done.get("kept_local")}]
        if alert:
            alert(f"secrets_block_private:{now:%H}:{','.join(names)}", "Save blocked: private value in a file",
                  f"{', '.join(names)} showed up in {', '.join(paths[:5])}{' and more' if len(paths) > 5 else ''} (the "
                  "private repo's save). " + ("Hid it and pushed the clean version." if ok_ else
                                              "It is still there after the fix, so these saves stay blocked until it's gone "
                                              "(ask Claude).")
                  + (f" Kept off GitHub: {', '.join(done['kept_local'][:5])}." if done.get("kept_local") else ""))
        return ok_
    return guard


def _ignored(root, d):
    return _git(root, "check-ignore", "-q", "--no-index", d)[0] == 0  # --no-index: still-tracked folders count too


def migrate(st, now, cfg, jobs=(), trading_day=True, alert=None, root=ROOT):
    """The one-time move (see the module notes). Returns what it did ('waiting: ...', 'moved', 'done', 'error: ...')."""
    c = conf(cfg)
    dr = st.setdefault("data_repo", {})
    if dr.get("moved_at"):
        return "done"
    if not c.get("move"):
        return "waiting: not switched on"
    if trading_day and not (dt.time(16, 5) <= now.time()):
        return "waiting: market day before 4:05 PM"
    nb = dt.datetime.strptime(c.get("not_before") or "20:30", "%H:%M").time()
    if trading_day and now.time() < nb:
        return f"waiting: after the evening jobs ({nb:%H:%M})"
    busy = blocking_jobs(jobs)
    if busy:
        dr["waiting_for"] = [j.get("job") for j in busy][:5]
        return "waiting: " + ", ".join(dr["waiting_for"])
    path, env = c["path"], _env(c)
    dr.pop("waiting_for", None)

    def fail(step, err):
        dr["error"] = {"at": now.strftime("%Y-%m-%d %H:%M"), "step": step, "why": _scrub(err)[:300]}
        if alert and not dr.get("alerted"):
            dr["alerted"] = now.strftime("%Y-%m-%d %H:%M")
            alert("data_repo", "Price files: the move stopped",
                  f"Moving the price files to the private repo stopped at '{step}': {_scrub(err)[:160]}. Nothing was "
                  "removed from the public repo; it tries again in an hour.")
        dr["retry_after"] = time.time() + 3600
        return f"error: {step}"

    if time.time() < dr.get("retry_after", 0):
        return "waiting: retry in an hour"
    if not os.path.isdir(os.path.join(path, ".git")):  # 1. the private clone, next to the bot
        os.makedirs(os.path.dirname(path) or "/", exist_ok=True)
        try:
            r = subprocess.run(["git", "clone", "-q", "--single-branch", "--branch", "main", c["url"], path],
                               capture_output=True, text=True, timeout=1800, env=env)
            if r.returncode:
                return fail("clone", r.stderr)
        except Exception as e:
            return fail("clone", e)
    copied = copy_in(root, path)  # 2. the VM's files into it, and pushed
    rc, sent = commit_push(c, f"VM price files as of {now:%Y-%m-%d %H:%M}", env, guard=leak_guard(st, now, alert))
    if rc:
        return fail("push to the private repo", "git push failed")
    try:
        import egress
        egress.add("git", sent + 8000)
    except Exception:
        pass
    missing = verify(root, path)  # 3. everything arrived?
    if missing:
        return fail("check", f"{len(missing)} files differ, e.g. {missing[0]}")
    for d in DIRS:  # the moved folders must be ignored by the public repo before they stop being tracked
        if os.path.isdir(os.path.join(root, d)) and not _ignored(root, d):
            return fail("ignore list", f"{d} isn't in .gitignore")
    tracked = [d for d in DIRS if _git(root, "ls-files", "--", d)[1]]  # 4. out of the public repo (the files stay on disk)
    if tracked:
        rc, _, err = _git(root, "rm", "-r", "-q", "--cached", "--", *tracked)
        if rc:
            return fail("untrack", err)
        rc, _, err = _git(root, "commit", "-qm", "Price files moved to the private data repo (swing-desk-data): Alpaca's "
                                                 "terms don't allow sharing their data")
        if rc:
            return fail("untrack commit", err)
    stamp = now.strftime("%Y%m%d-%H%M")  # 5. each folder becomes a link into the private clone
    try:
        import vault
        lock = vault._L
    except Exception:
        lock = None
    try:
        if lock:
            lock.acquire()
        for d in DIRS:
            p = os.path.join(root, d)
            if os.path.islink(p):
                continue
            os.makedirs(os.path.join(path, d), exist_ok=True)
            if os.path.isdir(p):
                keep = os.path.join(root, ".moved", stamp, d)
                os.makedirs(os.path.dirname(keep), exist_ok=True)
                os.rename(p, keep)
            os.symlink(os.path.join(path, d), p)
    except Exception as e:
        return fail("links", e)
    finally:
        if lock:
            lock.release()
    late = copy_in(os.path.join(root, ".moved", stamp), path)  # a file written during the swap still makes it
    if late:
        commit_push(c, f"VM price files written during the move ({late})", env, guard=leak_guard(st, now, alert))
    _, head, _ = _git(path, "rev-parse", "HEAD")
    dr.update(moved_at=now.strftime("%Y-%m-%d %H:%M"), dirs=list(DIRS), private_head=head[:10], copied=copied + late,
              untracked=tracked, kept=f".moved/{stamp}")
    dr.pop("error", None)
    return "moved"


def save(st, cfg, now=None, alert=None):
    """With every GitHub save: push what changed in the private clone (after the move), through the same leak check as
    the public saves."""
    dr = st.get("data_repo") or {}
    if not dr.get("moved_at"):
        return None
    c = conf(cfg)
    if not os.path.isdir(os.path.join(c["path"], ".git")):
        return None
    now = now or dt.datetime.now()
    rc, sent = commit_push(c, f"data {now:%Y-%m-%d %H:%M}", guard=leak_guard(st, now, alert))
    try:
        import egress
        egress.add("git", sent + (8000 if sent else 0))
    except Exception:
        pass
    dr["last_save"] = {"at": now.strftime("%Y-%m-%d %H:%M"), "ok": rc == 0}
    if rc == 0:
        dr["fail_since"] = 0
    else:
        dr["fail_since"] = dr.get("fail_since") or time.time()
    return rc


def tidy(st, now=None, root=ROOT):
    """The old folders kept in .moved/ go after KEEP_DAYS days."""
    base = os.path.join(root, ".moved")
    if not os.path.isdir(base):
        return 0
    now = now or dt.datetime.now()
    n = 0
    for stamp in os.listdir(base):
        try:
            t = dt.datetime.strptime(stamp, "%Y%m%d-%H%M")
        except ValueError:
            continue
        if (now - t).days >= KEEP_DAYS:
            shutil.rmtree(os.path.join(base, stamp), ignore_errors=True)
            n += 1
    return n


def link(path, root=ROOT):
    """For a research session or a chat session: link the folders to a clone of the private repo."""
    path = os.path.abspath(path)
    done = []
    for d in DIRS:
        p, target = os.path.join(root, d), os.path.join(path, d)
        if os.path.islink(p) or not os.path.isdir(target):
            continue
        if os.path.isdir(p):
            if any(True for _ in _files(p)):
                continue  # a real folder with files: leave it alone
            os.rmdir(p)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        os.symlink(target, p)
        done.append(d)
    return done


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "link":
        print("linked:", link(sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(ROOT), "swing-desk-data")))
    else:
        import json
        print(json.dumps(status(), indent=1))
