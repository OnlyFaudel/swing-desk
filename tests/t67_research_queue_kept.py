"""Research questions stay until a desk fact answers them (Faudel, Dec 3 2026).

Until Dec 3 the evening Research Lab ended with st["research_queue"] = [], which erased every queued question, the owner's
and the Radar's included (Night Shift round 134: 17 on Dec 2, four wipes since Nov 23). Checks: no code anywhere empties
the queue; the lab session leaves it as it was; an answered question still leaves (announce_answers); the wiped ones come
back once, without the answered ones or duplicates."""
import ast, glob, json, os, sys, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


# 1) nothing assigns an empty list to the queue or clears it
bad = []
for p in sorted(glob.glob("*.py")):
    if p.startswith("t") and p[1:2].isdigit():
        continue
    tree = ast.parse(open(p, encoding="utf-8").read())
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.List) and not n.value.elts:
            for t in n.targets:
                if isinstance(t, ast.Subscript) and "research_queue" in ast.dump(t):
                    bad.append(f"{p}:{n.lineno}")
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "clear"
                and "research_queue" in ast.dump(n.func.value)):
            bad.append(f"{p}:{n.lineno}")
check(not bad, f"no code empties the research queue {bad}")

# 2) the lab session reads the queue (owner_questions) but never writes it
import research_lab
src = ast.parse(open("research_lab.py", encoding="utf-8").read())
sess = [n for n in src.body if isinstance(n, ast.FunctionDef) and n.name == "session"][0]
writes = [n.lineno for n in ast.walk(sess) if isinstance(n, (ast.Assign, ast.AugAssign, ast.Delete))
          and "research_queue" in ast.dump(n.targets[0] if isinstance(n, (ast.Assign, ast.Delete)) else n.target)]
check(not writes and "research_queue" in ast.dump(sess), f"the lab session reads the queue and never writes it {writes}")
q0 = [{"q": "Why did UUUU drop on Dec 1?", "date": "2026-12-01", "from": "owner", "asked": "why did uuuu drop"},
      {"q": "Radar: CEG gap with no story", "date": "2026-12-02", "from": "radar"},
      {"q": "Questioner: event study on PJM auction days", "date": "2026-12-02"}]

# 3) answered questions still leave; the wiped ones come back once
import run, factbook
facts = [{"topic": "UUUU", "answers_question": "why did uuuu drop", "verdict": "No story: it fell with the group."}]
factbook.load = lambda *a, **k: facts
run.notify = lambda *a, **k: None
st2 = {"research_queue": [dict(x) for x in q0], "flags": {}}
run.announce_answers(st2, dt.date(2026, 12, 3), dt.datetime(2026, 12, 3, 20, 0))
qs = [x["q"] for x in st2["research_queue"]]
check(q0[0]["q"] not in qs and q0[1]["q"] in qs and q0[2]["q"] in qs, "an answered question leaves the queue; the others stay")
check(len(qs) > 2 and st2.get("restored_queues"), "the real restore file put the wiped questions back on the first pass")
st2 = {"research_queue": [dict(x) for x in q0[1:]], "flags": {}}
d = tempfile.mkdtemp()
path = os.path.join(d, "restore.json")
json.dump({"id": "restore-test", "items": [q0[0], {"q": "Questioner: lost question A", "date": "2026-11-27"},
                                            {"q": "Radar: lost question B", "date": "2026-11-30", "from": "radar"}, q0[2]]},
          open(path, "w"))
n = run.restore_research_queue(st2, path)
qs = [x["q"] for x in st2["research_queue"]]
check(n == 2 and "Questioner: lost question A" in qs and "Radar: lost question B" in qs, f"the two lost, unanswered questions came back ({n})")
check(qs.count(q0[2]["q"]) == 1 and q0[0]["q"] not in qs, "no duplicates, and the answered one stays answered")
check(run.restore_research_queue(st2, path) == 0, "a restore file is applied once")
r = json.load(open("research/research_queue_restore.json"))
check(r.get("id") and len(r.get("items") or []) > 0 and all(x.get("q") for x in r["items"]), "the real restore file is well formed")
print("ALL OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
