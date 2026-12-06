"""Every test counts (Faudel, Nov 30 2026: "Run them through the Hunter and the trial ledger with the same luck check as
everything else").

The trial ledger (research/trial_ledger.json) is written only on the VM, so researchers never collide with it. They append
what they tested to research/trials_inbox.json instead:
  {"id": "hunter-2026-12-01-1", "at": "2026-12-01 10:12", "by": "hunter", "family": "safety_nets", "n": 12,
   "what": "hedge re-test on new data, 12 variants", "verdict": "none cleared t >= 3.1", "for": "req-..."}
Each evening the bot adds every new entry to its family's count (a new family is created) and remembers the entry's id,
so nothing is counted twice. The bot's own labs call add() directly.

The luck bar for a family is max(2, sqrt(2 ln N)) on the t-stat (trades on the same day averaged first): bar(family).
"""
import datetime as dt
import json
import math
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(ROOT, "research", "trial_ledger.json")
INBOX = os.path.join(ROOT, "research", "trials_inbox.json")


UNREADABLE = "_unreadable"


def _load():
    """The ledger. A missing file is an empty ledger; a file that is there but can't be read (caught mid-write, cut off) is
    marked, and _save never writes a marked ledger back: Dec 5 2026, every writer used to fall back to an empty ledger on any
    read error and save it, which would have replaced all 204 families with one and dropped every luck bar to 2."""
    try:
        L = json.load(open(LEDGER))
        if not isinstance(L, dict) or not isinstance(L.get("strategies", {}), dict):
            raise ValueError("not a ledger")
    except FileNotFoundError:
        L = {}
    except Exception as e:
        print("trial ledger unreadable, nothing will be written:", type(e).__name__, str(e)[:100])
        L = {UNREADABLE: True}
    L.setdefault("strategies", {})
    return L


def _save(L):
    if L.get(UNREADABLE):
        return False
    L["updated"] = str(dt.date.today())
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    json.dump(L, open(LEDGER + ".tmp", "w"), indent=1)
    os.replace(LEDGER + ".tmp", LEDGER)
    return True


def set_family(family, fields, replace=False):
    """The one way for the bot's other labs (bench.py, discovery.py, research_lab.py) to set their own family's line: a
    strict read, the family's fields set (or the whole line replaced), a write through a temp file. Returns the family's
    line, or None when the ledger couldn't be read (nothing is written; the next run sets it)."""
    L = _load()
    if L.get(UNREADABLE):
        return None
    s = dict(fields) if replace else {**(L["strategies"].get(family) or {}), **fields}
    L["strategies"][family] = s
    _save(L)
    return s


def count(family):
    v = _load()["strategies"].get(family) or {}
    return int(v.get("trials") or 0)


def bar(family=None, n=None):
    """The t-stat a result must clear in this family (after its own trials are counted)."""
    n = n if n is not None else count(family)
    return round(max(2.0, math.sqrt(2 * math.log(max(n, 2)))), 2)


def add(family, n, verdict=None, source=None, L=None, set_total=None):
    """Count n more trials in a family (or set its total once, for a family whose history is already counted elsewhere)."""
    own = L is None
    L = L or _load()
    s = L["strategies"].setdefault(family, {"trials": 0})
    if set_total is not None:
        s["trials"] = max(int(s.get("trials") or 0), int(set_total))
    else:
        s["trials"] = int(s.get("trials") or 0) + int(n)
    if verdict:
        s["verdict"] = str(verdict)[:1200]
    if source:
        s["source"] = str(source)[:300]
    if own:
        _save(L)
    return s["trials"]


def apply_inbox():
    """Add researchers' new entries to the ledger. Returns the entries applied."""
    try:
        box = json.load(open(INBOX))
    except Exception:
        return []
    items = box.get("items") if isinstance(box, dict) else box
    if not isinstance(items, list):
        return []
    L = _load()
    if L.get(UNREADABLE):
        return []  # nothing is marked applied, so the next evening adds them
    done = set(L.get("inbox_applied") or [])
    applied = []
    for e in items:
        if not isinstance(e, dict):
            continue
        i, fam = str(e.get("id") or ""), str(e.get("family") or "").strip()
        try:
            n = int(e.get("n") or 0)
        except Exception:
            n = 0
        if not i or i in done or not fam or n <= 0 or n > 5000:
            continue
        add(fam, n, f"{e.get('at', '')} {e.get('by', '')}: {e.get('what', '')} -> {e.get('verdict', '')}".strip(), e.get("for"), L)
        done.add(i)
        applied.append({"id": i, "family": fam, "n": n})
    if applied:
        L["inbox_applied"] = sorted(done)[-2000:]
        _save(L)
    return applied
