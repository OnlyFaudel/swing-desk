"""The trial ledger is never written back from a failed read (Improver, Dec 5 2026).

research/trial_ledger.json holds every family's trial count (204 families); the luck bar is max(2, sqrt(2 ln N)). Four
modules write it. Three of them (trialbox, bench, discovery) read it with "on any error, start from an empty ledger" and
then saved, two of them straight onto the file with no temp file. One read that caught another writer mid-save (or a
cut-off file) would have replaced all the families with one, and every bar would have dropped to 2. Now every writer goes
through trialbox: a strict read, and an unreadable ledger is never saved. This breaks the file and calls each writer."""
import os, sys, json, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import trialbox, bench, research_lab

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


d = tempfile.mkdtemp()
P = os.path.join(d, "research", "trial_ledger.json")
os.makedirs(os.path.dirname(P))
trialbox.LEDGER = bench.LEDGER = P
trialbox.INBOX = os.path.join(d, "research", "trials_inbox.json")
GOOD = {"strategies": {f"family_{i}": {"trials": 10 + i} for i in range(204)}, "inbox_applied": ["old-1"]}
GOOD["strategies"]["bench_returns"] = {"trials": 3, "source": "kept"}
BROKEN = json.dumps(GOOD)[:5000]  # a file caught mid-write: cut off, not JSON
json.dump({"items": [{"id": "new-1", "at": "2026-12-05 19:30", "by": "improver", "family": "leader_follow", "n": 11, "what": "w", "verdict": "v"}]},
          open(trialbox.INBOX, "w"))
item = {"name": "an idea"}
box = {"attempts": 3, "items": {"a": item}}


def writers():
    """Every module that writes the ledger, each doing its usual write."""
    trialbox.add("event_cards", 5)
    applied = trialbox.apply_inbox()
    bench._attempt(box, item, False, "t 1.2 under the bar", dt.date(2026, 12, 5))
    research_lab.ROOT = d
    research_lab._trial(2)
    trialbox.set_family("auto_discovery", {"trials": 475, "verdict": "x"}, replace=True)
    return applied


# 1. a ledger that can't be read: nobody writes it back
open(P, "w").write(BROKEN)
applied = writers()
check(open(P).read() == BROKEN, "an unreadable ledger is left exactly as it is by all four writers (it was replaced by a near-empty one)")
check(applied == [], "the inbox's entries are not marked as counted, so the next evening adds them")
check(trialbox.set_family("x", {"trials": 1}) is None, "set_family says it wrote nothing")

# 2. a readable ledger: every writer adds its own line and keeps the other 204 families
json.dump(GOOD, open(P, "w"))
box["attempts"] = 3  # _attempt counts this try itself
applied = writers()
L = json.load(open(P))
S = L["strategies"]
check(all(S.get(f"family_{i}", {}).get("trials") == 10 + i for i in range(204)), "all 204 families keep their counts")
check(S["event_cards"]["trials"] == 5, "trialbox.add counts")
check([a["id"] for a in applied] == ["new-1"] and S["leader_follow"]["trials"] == 11 and "new-1" in L["inbox_applied"] and "old-1" in L["inbox_applied"],
      "the inbox entry is counted once and remembered")
check(S["bench_returns"]["trials"] == 4 and S["bench_returns"].get("source") == "kept" and "an idea" in S["bench_returns"]["verdict"],
      "the bench sets its own line and keeps its other fields")
check(S["shadow_patterns"]["trials"] == 2, "the research lab counts its trials")
check(S["auto_discovery"] == {"trials": 475, "verdict": "x"}, "discovery replaces its own line")
check(trialbox.bar("family_203") == round(max(2.0, (2 * __import__("math").log(213)) ** 0.5), 2), "the luck bar still comes from the family's count")

# 3. no ledger at all (a first run) is an empty ledger, as before
os.remove(P)
check(trialbox.add("first", 3) == 3 and json.load(open(P))["strategies"]["first"]["trials"] == 3, "a missing ledger starts empty and is created")

# 4. a file that is JSON but not a ledger is not written over either
json.dump([1, 2, 3], open(P, "w"))
trialbox.add("event_cards", 5)
check(json.load(open(P)) == [1, 2, 3], "a file that isn't a ledger is left alone")

# 5. no module writes the ledger file directly any more
root = os.path.dirname(os.path.abspath(trialbox.__file__))
direct = [m for m in ("bench", "discovery", "research_lab") if "json.dump(L, open(" in open(os.path.join(root, m + ".py")).read()
          and "trial_ledger" in open(os.path.join(root, m + ".py")).read().split("json.dump(L, open(")[0][-600:]]
check(not direct, f"bench, discovery and the research lab go through trialbox ({direct})")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
