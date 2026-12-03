"""Saves that survive a history rewrite (Faudel, Dec 2 2026: "On the history: go, but only after you've confirmed the full
backup is in the private repo. Tell me when the VM has re-synced.").

Rewriting the public history (to take the Alpaca price files out of it) gives every commit a new ID. A plain
`git pull --rebase` on the VM would then replay the old commits that touched the price files on top of the new history,
and the fallback `git pull -X ours` would merge the whole old history back in: the next save would publish the price
files again. Two guards:

1. protect(): origin/main may only move forward. The fetch refspec loses its '+', so after a rewrite every pull fails at
   its fetch, before it stashes or merges anything: the bot's own pulls and the service's start-up pull
   (ExecStartPre in deploy/swingdesk.service) alike. Tested: the working tree and the VM's commits stay as they are.
2. check(): before each save, fetch GitHub's main into a side ref and compare. A normal update is a fast-forward. Anything
   else is a rewrite: if GitHub's main carries a marker (.history_rewrite.json, written by the chat session that did the
   rewrite) with an id not applied yet, resync(); otherwise saves stop and Faudel gets one alert, because nobody should
   rewrite the history without saying so.

resync() never uses `git reset --hard`: the branch and the index move to the new history (`git reset --mixed`), the VM's
own files (state, page, memory, orders, data) stay on disk exactly as they are and are committed on top, and only files
that the new history changed and the VM doesn't own (code, research) are taken from it. Files the new history no longer
tracks (the moved price folders, now links to the private repo) are never deleted.
"""
import datetime as dt
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
MARKER = ".history_rewrite.json"
SAFE_REFSPEC = "refs/heads/main:refs/remotes/origin/main"
OWNED = ("state.json", "docs", "orders", "data", "memory", "research/trial_ledger.json", "research/discoveries.json",
         "research/hunt/queue.json")  # what the VM's save commits (run.py), so the VM's copy wins
CODE = (".py", ".sh", ".json", ".txt", ".service", ".html", ".js", ".css", ".md")


def _git(root, *args, timeout=300):
    try:
        r = subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()
    except Exception as e:
        return 1, "", f"{type(e).__name__}: {e}"


def protect(root=ROOT):
    """Make origin/main forward-only (idempotent). True when it had to change the setting."""
    rc, cur, _ = _git(root, "config", "--get-all", "remote.origin.fetch")
    if cur.strip() == SAFE_REFSPEC:
        return False
    _git(root, "config", "--unset-all", "remote.origin.fetch")
    _git(root, "config", "--add", "remote.origin.fetch", SAFE_REFSPEC)
    return True


def _owned(p):
    return any(p == o or p.startswith(o.rstrip("/") + "/") for o in OWNED)


def _half_done(root):
    """A rebase or merge an older pull left half-done: finish nothing, just put it back."""
    g = os.path.join(root, ".git")
    if os.path.isdir(os.path.join(g, "rebase-merge")) or os.path.isdir(os.path.join(g, "rebase-apply")):
        rc, _, _ = _git(root, "rebase", "--abort")
        if rc:  # a rebase that never really started (no head-name) can't be aborted: its leftover folder is just state
            import shutil
            for d in ("rebase-merge", "rebase-apply"):
                shutil.rmtree(os.path.join(g, d), ignore_errors=True)
    if os.path.exists(os.path.join(g, "MERGE_HEAD")):
        _git(root, "merge", "--abort")


def check(st, root=ROOT, now=None, alert=None, push=True):
    """'ok' (nothing unusual), 'offline', 'resynced', 'resynced-code' (new code came with it: restart) or 'blocked'."""
    now = now or dt.datetime.now()
    sy = st.setdefault("git_sync", {})
    protect(root)
    # --refmap= : don't also try to move origin/main (forward-only, so after a rewrite that update fails the whole fetch)
    rc, _, err = _git(root, "fetch", "-q", "--refmap=", "origin", "+refs/heads/main:refs/remotes/origin-check/main", timeout=180)
    if rc:
        return "offline"
    _, known, _ = _git(root, "rev-parse", "-q", "--verify", "refs/remotes/origin/main")
    _, new, _ = _git(root, "rev-parse", "refs/remotes/origin-check/main")
    if not new or not known or known == new:
        return "ok"
    if _git(root, "merge-base", "--is-ancestor", known, new)[0] == 0:
        return "ok"  # an ordinary update: the normal pull takes it
    rc, raw, _ = _git(root, "show", f"{new}:{MARKER}")
    try:
        marker = json.loads(raw) if rc == 0 else None
    except Exception:
        marker = None
    if not marker or not marker.get("id") or marker["id"] in (sy.get("applied") or []):
        if not sy.get("blocked"):
            sy["blocked"] = {"at": now.strftime("%Y-%m-%d %H:%M"), "github": new[:10], "known": known[:10]}
            if alert:
                alert("sync_blocked", "GitHub history changed: saves paused",
                      "GitHub's copy of the bot's history no longer contains the bot's last save, and no planned rewrite "
                      "was announced. The bot stopped saving (nothing was pulled or merged) until a chat session checks it.")
        return "blocked"
    return resync(st, root, new, marker, now, push=push)


def resync(st, root, new, marker, now=None, push=True):
    """Move onto the rewritten history without losing the VM's files (see the module notes)."""
    now = now or dt.datetime.now()
    sy = st.setdefault("git_sync", {})
    _half_done(root)
    _, before, _ = _git(root, "rev-parse", "HEAD")
    _, changed, _ = _git(root, "diff", "--name-only", before, new)
    take = []
    for p in [x for x in changed.splitlines() if x]:
        if _owned(p):
            continue
        if _git(root, "cat-file", "-e", f"{new}:{p}")[0] == 0:
            take.append(p)  # the new history has it (and changed it): take its version
    rc, _, err = _git(root, "reset", "-q", "--mixed", new)
    if rc:
        sy["error"] = f"reset: {err[:200]}"
        return "blocked"
    for i in range(0, len(take), 200):
        _git(root, "checkout", new, "--", *take[i:i + 200])
    for p in OWNED:
        if os.path.exists(os.path.join(root, p)):
            _git(root, "add", "-A", "--", p)
    _git(root, "commit", "-qm", f"desk resync onto the rewritten history ({marker['id']}) {now:%Y-%m-%d %H:%M}")
    _git(root, "update-ref", "refs/remotes/origin/main", new)
    pushed = None
    if push:
        pushed = _git(root, "push", "-q", "origin", "HEAD:main", timeout=600)[0] == 0
    _, head, _ = _git(root, "rev-parse", "HEAD")
    sy.setdefault("applied", []).append(marker["id"])
    sy.pop("blocked", None)
    sy["resynced"] = {"at": now.strftime("%Y-%m-%d %H:%M"), "id": marker["id"], "from": before[:10], "onto": new[:10],
                      "head": head[:10], "pushed": pushed, "code_taken": len([p for p in take if p.endswith(CODE)])}
    return "resynced-code" if any(p.endswith(".py") or p in ("config.json", "requirements.txt") for p in take) else "resynced"
