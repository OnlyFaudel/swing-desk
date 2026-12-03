"""Round 134 (Night Shift, 2026-12-03): does the evening Research Lab erase the research queue, owner questions included?

Found while reading the queue: state.json research_queue held 17 items at 16:06 ET Dec 2 (commit e1379f0) and 0 at 16:13 ET
(commit e9d48cb), the minute the Research Lab wrote its notebook entry. research_lab.session() ends with
    st["research_queue"] = []
which drops EVERY queued item, whoever queued it: owner questions (run.py, "from": "owner"), Radar questions ("from": "radar"),
Questioner and Instant-review items. Only the last 5 are even shown to the Research Lead (as "owner_questions"), and the lab can
only test one feature of the practice trades, so most of them cannot be answered there.

This script proves it with the real code, no prices needed: it copies the repo to a scratch folder (the lab writes
research/trial_ledger.json, which must not change in the real repo), loads the real practice trades (data/shadow/trades.jsonl),
puts one owner question, one Radar question and one Questioner item in an in-memory state, stubs the AI desk with a fixed
idea, runs research_lab.session(), and prints the queue before and after.

Run: python3 research/round134_queue_wipe.py   (writes research/round134_queue_wipe.json)
"""
import json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    tmp = tempfile.mkdtemp(prefix="r134_")
    dst = os.path.join(tmp, "repo")
    shutil.copytree(HERE, dst, ignore=shutil.ignore_patterns(".git", "docs", "memory", "state.json", "__pycache__"))
    code = r'''
import json, sys
sys.path.insert(0, ".")
import research_lab

class Desk:
    available = True
    def ask(self, role, speed, prompt, payload=None, max_tokens=None):
        if role == "researcher" and "Propose" in prompt:
            Desk.seen_owner_questions = (payload or {}).get("owner_questions")
            return {"say": "", "ideas": [{"feature": "hour", "op": "<", "value": "11", "claim": "worse", "why": "repro"}]}
        return {"say": "ok", "notes": []}

queue = [
    {"q": "Is the Comanche Peak vote priced in?", "date": "2026-12-02", "from": "owner",
     "asked": "is the comanche peak vote priced in already?"},
    {"q": "Radar: why did LEU move on Nov 6?", "date": "2026-12-02", "from": "radar"},
    {"q": "Questioner: Event study on PJM capacity auction days", "date": "2026-12-02"},
]
st = {"research_queue": [dict(x) for x in queue], "notebook": []}
before = [x.get("from", "-") for x in st["research_queue"]]
res = research_lab.session(st, Desk())
after = [x.get("from", "-") for x in st.get("research_queue", [])]
print(json.dumps({"ideas_tested": len(res), "queue_before": before, "queue_after": after,
                  "shown_to_research_lead_as_owner_questions": getattr(Desk, "seen_owner_questions", None)}))
'''
    out = subprocess.run([sys.executable, "-c", code], cwd=dst, capture_output=True, text=True, timeout=300)
    shutil.rmtree(tmp, ignore_errors=True)
    line = [l for l in out.stdout.splitlines() if l.startswith("{")]
    if not line:
        print(out.stdout[-2000:], out.stderr[-2000:])
        sys.exit(1)
    r = json.loads(line[-1])
    r["verdict"] = ("WIPED: every queued item, owner and Radar questions included, is gone after one lab session"
                    if r["queue_before"] and not r["queue_after"] else "queue kept")
    print(json.dumps(r, indent=1))
    json.dump(r, open(os.path.join(HERE, "research", "round134_queue_wipe.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
