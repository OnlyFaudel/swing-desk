"""The desk's change log: every improvement tried, tested, shipped, failed or rolled back, and a short post every evening
(Faudel, Dec 1 2026: "Post a short changelog each day: what you tried, what passed, what you shipped and what failed").

Two files, so the VM and the scheduled researchers never write the same one:
- research/changelog_inbox.json: researchers (the Improver, chat sessions) append items, never edit old ones.
  {"about": ..., "items": [{"id" (unique), "at" ("YYYY-MM-DD HH:MM" New York), "by", "kind", "what" (one plain line),
  "why" (the test: numbers, t vs the luck bar, trials), "family" (luck-bar family), "commit" (when shipped), "for"}]}
  kind: tried | passed | shipped | failed | benched | fixed | rolled_back | next
- memory/changelog.json: the VM's own entries: each new code version it starts on (shipped), rollbacks (bootguard.py).
The evening post lists everything since the last one. The Saturday report shows the weeks side by side.
"""
import datetime as dt
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
INBOX = os.path.join(ROOT, "research", "changelog_inbox.json")
OWN = os.path.join(ROOT, "memory", "changelog.json")
KINDS = ("shipped", "rolled_back", "passed", "failed", "benched", "fixed", "tried", "next")
LABEL = {"shipped": "Shipped", "rolled_back": "Rolled back", "passed": "Passed (not shipped yet)", "failed": "Failed",
         "benched": "Benched", "fixed": "Fixed", "tried": "Tried", "next": "Next"}
POST_AT = dt.time(21, 0)
ABOUT = ("Researchers append what they tried, tested, shipped or benched here (never edit old items; the VM's own entries are in "
         "memory/changelog.json). Fields: id (unique), at (YYYY-MM-DD HH:MM New York), by, kind (tried | passed | shipped | "
         "failed | benched | fixed | next), what (one plain line), why (the test: numbers, t vs the luck bar, trials), family, "
         "commit (when shipped), for (request or queue id). The bot posts everything new each evening at 9 PM.")


def _load(path, key):
    try:
        d = json.load(open(path))
    except Exception:
        return []
    items = d.get(key) if isinstance(d, dict) else d
    return [x for x in (items or []) if isinstance(x, dict)]


def add(entry, path=None):
    """One of the VM's own entries (memory/changelog.json)."""
    path = path or OWN
    try:
        d = json.load(open(path))
    except Exception:
        d = {"entries": []}
    e = {"at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "by": "bot", **entry}
    d.setdefault("entries", []).append(e)
    d["entries"] = d["entries"][-2000:]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(d, fh, indent=1)
    os.replace(tmp, path)
    return e


def entries(since=None, until=None):
    """Both logs merged, oldest first; each researcher item once (by id)."""
    seen, out = set(), []
    for e in _load(INBOX, "items") + _load(OWN, "entries"):
        k = e.get("id") or (e.get("at"), e.get("kind"), e.get("what"))
        if k in seen:
            continue
        seen.add(k)
        kind = str(e.get("kind") or "tried").lower()
        at = str(e.get("at") or "")[:16]
        if (since and at <= since) or (until and at > until):
            continue
        out.append({**e, "kind": kind if kind in KINDS else "tried", "at": at})
    return sorted(out, key=lambda e: e["at"])


def _git(*args):
    try:
        r = subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True, timeout=30)
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def note_version(st, fp, commit):
    """At each start: a new code version is a 'shipped' entry naming the code commits since the last version."""
    if not fp or not commit:
        return None
    last = st.get("code_version") or {}
    if last.get("fp") == fp:
        return None
    st["code_version"] = {"fp": fp, "commit": commit, "since": dt.datetime.now().strftime("%Y-%m-%d %H:%M")}
    if not last.get("commit"):
        return None  # the first start with this log: nothing to compare with
    import bootguard
    subs = []
    for ln in _git("log", "--format=%h\t%s", f"{last['commit']}..{commit}").splitlines()[:40]:
        sha, _, subj = ln.partition("\t")
        files = _git("show", "--name-only", "--format=", sha).splitlines()
        if any(bootguard.is_code(f) for f in files) and not subj.startswith(("desk ", "rollback:")):
            subs.append(f"{sha} {subj[:110]}")
    if not subs:
        return None
    return add({"kind": "shipped", "what": f"new code running: {len(subs)} change{'s' if len(subs) != 1 else ''}",
                "why": " | ".join(subs[:8]), "commit": commit[:12]})


def _line(e):
    why = str(e.get("why") or "").strip()
    who = f" [{e['by']}]" if e.get("by") and e.get("by") != "bot" else ""
    return f"- {str(e.get('what') or '').strip()[:150]}{(': ' + why[:170]) if why else ''}{who}"


def text(items, day_label):
    """The post: counts first, then up to 4 lines per kind, most important kinds first."""
    by = {k: [e for e in items if e["kind"] == k] for k in KINDS}
    counts = ", ".join(f"{LABEL[k].split(' (')[0].lower()} {len(by[k])}" for k in ("tried", "passed", "shipped", "failed", "rolled_back")
                       if by[k] or k in ("tried", "shipped", "failed"))
    if not items:
        return (f"Changelog {day_label}: nothing tried, shipped or failed today. The Improver's next run works the open list "
                "(misses, skips, exits, sizing, sources, agents, playbook).")
    lines = [f"Changelog {day_label}: {counts}."]
    for k in KINDS:
        if by[k]:
            lines.append(f"{LABEL[k]}:")
            lines += [_line(e) for e in by[k][:4]]
            if len(by[k]) > 4:
                lines.append(f"- and {len(by[k]) - 4} more (research/changelog_inbox.json)")
    return "\n".join(lines)


def daily(st, now, post):
    """Every evening at 9 PM New York: everything new since the last post."""
    key = f"changelog:{now:%Y-%m-%d}"
    if now.time() < POST_AT or st["flags"].get(key):
        return None
    st["flags"][key] = True
    since = st.get("changelog_posted_to") or (now - dt.timedelta(days=1)).strftime("%Y-%m-%d %H:%M")
    until = now.strftime("%Y-%m-%d %H:%M")
    items = entries(since, until)
    st["changelog_posted_to"] = until
    txt = text(items, f"{now:%a %b} {now.day}")
    post(txt)
    st["changelog_view"] = {"at": until, "counts": {k: sum(1 for e in items if e["kind"] == k) for k in KINDS},
                            "lines": txt.split("\n")[:24]}
    return txt


def weeks(now, n=6):
    """For the Saturday report: per week (Monday start), counts by kind and what shipped."""
    start = (now - dt.timedelta(days=now.weekday())).date()
    every = entries()
    out = []
    for i in range(n):
        a = start - dt.timedelta(days=7 * i)
        b = a + dt.timedelta(days=7)
        items = [e for e in every if str(a) <= e["at"][:10] < str(b)]
        out.append({"week": str(a), **{k: sum(1 for e in items if e["kind"] == k) for k in KINDS},
                    "shipped_what": [str(e.get("what"))[:120] for e in items if e["kind"] == "shipped"][:6]})
    return out
