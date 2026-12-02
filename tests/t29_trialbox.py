"""Researchers' tests reach the trial ledger once each (trialbox.py)."""
import os, sys, json, tempfile
sys.path.insert(0, os.getcwd())
import trialbox as T
d = tempfile.mkdtemp()
T.LEDGER = os.path.join(d, "ledger.json"); T.INBOX = os.path.join(d, "inbox.json")
json.dump({"strategies": {"safety_nets": {"trials": 29, "verdict": "old"}}}, open(T.LEDGER, "w"))
json.dump({"items": [{"id": "a", "family": "safety_nets", "n": 110, "what": "round 86", "verdict": "none", "by": "chat", "at": "x"},
                     {"id": "b", "family": "pairs_nuclear", "n": 40, "what": "pairs", "verdict": "v"},
                     {"id": "", "family": "x", "n": 5}, {"id": "c", "family": "", "n": 5}, {"id": "d", "family": "y", "n": -3},
                     {"id": "e", "family": "z", "n": "lots"}, "junk"]}, open(T.INBOX, "w"))
got = T.apply_inbox()
assert [g["id"] for g in got] == ["a", "b"], got
L = json.load(open(T.LEDGER))
assert L["strategies"]["safety_nets"]["trials"] == 139 and L["strategies"]["pairs_nuclear"]["trials"] == 40
assert T.apply_inbox() == [] and json.load(open(T.LEDGER))["strategies"]["safety_nets"]["trials"] == 139, "counted once"
assert T.bar("safety_nets") == 3.14, T.bar("safety_nets")
assert T.bar(n=1) == 2.0 and T.bar(n=900) == 3.69
assert T.add("day_night", 60, "v") == 60 and T.add("day_night", 3) == 63
assert T.add("next_sector", 0, set_total=900) == 900 and T.add("next_sector", 0, set_total=10) == 900
print("t29 trialbox: all passed")
