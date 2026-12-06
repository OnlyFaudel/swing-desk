"""One file, one writer (Improver, Dec 5 2026).

Dec 2-4: the new event calendar (events.py) and the desk's long-term memory (desk_memory.py) both saved
memory/events.json, in different shapes. For two days the memory job, the Level Analyst's context and the playbook cards
were dead, and one printed line showed it (fixed Dec 4, tests/t71_desk_events_file.py). This test reads every bot module's
source (the .py files at the top of the repo, no imports, no network) and lists each save path under memory/, research/
and data/ with the modules that write it: open(path, "w"/"a"), os.replace, shutil copies, pandas to_csv and friends, and
calls to a helper that writes to a path it is given (archive._save, desk_memory.fill, ...), wherever the path is a
constant, a default or built with os.path.join. A path with a second writing module fails unless that module is on the
reviewed list below with its reason. A new second writer: make it save to its own file, or add it here with the reason
its shape is the same."""
import ast, glob, os, sys, json, collections, tempfile

# path -> {module: why it may write this file}. Reviewed Dec 5 2026: every pair below writes the same shape.
ALLOWED = {
    "memory/archive_events.json": {
        "archive": "owner: the list of past sector events",
        "peers": "appends rows in the archive's own row shape through archive._load / archive._save",
        "uprice": "appends rows in the archive's own row shape through archive._load / archive._save",
        "world": "appends rows in the archive's own row shape through archive._load / archive._save",
        "run": "fills each row's outcomes (r0..x20) through desk_memory.fill, the one helper for every event list"},
    "memory/history_events.json": {"history": "owner of the list", "run": "fills outcomes through desk_memory.fill"},
    "memory/hunted_events.json": {"playbook": "owner of the list", "run": "fills outcomes through desk_memory.fill"},
    "memory/people_events.json": {"people": "owner of the list", "run": "fills outcomes through desk_memory.fill"},
    "memory/price_events.json": {"price_events": "owner of the list", "run": "fills outcomes through desk_memory.fill"},
    "memory/changelog.json": {
        "changelog": "owner: appends to {'entries': []}",
        "bootguard": "appends a rollback to the same {'entries': []}; it must stand alone (it imports none of the bot's code)"},
}
# research/trial_ledger.json was on this list with four writers until Dec 5 2026; bench, discovery and the research lab now
# go through trialbox (tests/t76_ledger_safe.py), so it has one writer again and needs no entry.

ROOTS = ("memory", "research", "data")
def scan(repo):
    mods = {}
    for f in sorted(glob.glob(os.path.join(repo, "*.py"))):
        name = os.path.basename(f)[:-3]
        if name.startswith("t") and name[1:2].isdigit():
            continue
        try:
            mods[name] = ast.parse(open(f).read())
        except SyntaxError:
            pass
    consts = {m: {} for m in mods}   # module -> NAME -> path
    def resolve(m, node, local=None):
        """A repo-relative path for an expression, or None."""
        local = local or {}
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            v = node.value
            return v if v.split("/")[0] in ROOTS and "/" in v else None
        if isinstance(node, ast.Name):
            return local.get(node.id) or consts[m].get(node.id)
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in consts:
            return consts[node.value.id].get(node.attr)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            l = resolve(m, node.left, local)
            if l and isinstance(node.right, ast.Constant) and str(node.right.value) in (".tmp", ".new", ".part"):
                return l
            if l and isinstance(node.right, ast.Constant) and isinstance(node.right.value, str):
                return l + node.right.value
            return None
        if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or):
            for v in node.values:
                r = resolve(m, v, local)
                if r: return r
            return None
        if isinstance(node, ast.IfExp):
            return resolve(m, node.body, local) or resolve(m, node.orelse, local)
        if isinstance(node, ast.JoinedStr):
            parts = []
            for v in node.values:
                if isinstance(v, ast.Constant): parts.append(str(v.value))
                else:
                    r = resolve(m, v.value, local) if isinstance(v, ast.FormattedValue) else None
                    parts.append(r if r else "*")
            s = "".join(parts)
            return s if s.split("/")[0] in ROOTS and "/" in s else None
        if isinstance(node, ast.Call):
            fn = node.func
            if isinstance(fn, ast.Attribute) and fn.attr == "join" and node.args:
                parts = []
                for i, a in enumerate(node.args):
                    if isinstance(a, ast.Constant) and isinstance(a.value, str):
                        parts.append(a.value)
                    else:
                        r = resolve(m, a, local)
                        if r: parts.append(r)
                        elif i == 0: parts.append("")      # ROOT / HERE / dirname(...)
                        else: parts.append("*")
                p = "/".join(x for x in parts if x != "")
                return p if p.split("/")[0] in ROOTS and "/" in p else (p if p in ROOTS else None)
            if isinstance(fn, ast.Attribute) and fn.attr in ("abspath", "normpath", "realpath") and node.args:
                return resolve(m, node.args[0], local)
        return None
    for _ in range(3):  # constants may build on each other and on other modules'
        for m, tree in mods.items():
            for n in tree.body:
                for name, value in pairs(n):
                    p = resolve(m, value)
                    if p: consts[m][name] = p
    writes = collections.defaultdict(lambda: collections.defaultdict(list))  # path -> module -> [lines]
    helpers = {}  # (module, func) -> index of the path parameter it writes
    def funcs(tree):
        for n in ast.walk(tree):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                yield n
    def write_targets(call):
        """Expressions a call writes to (path arguments)."""
        fn = call.func
        nm = fn.id if isinstance(fn, ast.Name) else fn.attr if isinstance(fn, ast.Attribute) else ""
        if nm == "open" and call.args:
            mode = None
            if len(call.args) > 1 and isinstance(call.args[1], ast.Constant): mode = call.args[1].value
            for k in call.keywords:
                if k.arg == "mode" and isinstance(k.value, ast.Constant): mode = k.value.value
            if isinstance(mode, str) and mode[:1] in ("w", "a", "x"):
                return [call.args[0]]
        if nm in ("replace", "rename") and isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) and fn.value.id == "os" and len(call.args) == 2:
            return [call.args[1]]
        if nm in ("to_csv", "to_pickle", "to_json", "to_parquet") and call.args:
            return [call.args[0]]
        if nm in ("copy", "copyfile", "copy2", "move") and isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) and fn.value.id == "shutil" and len(call.args) == 2:
            return [call.args[1]]
        return []
    # pass 1: helpers (a function that writes to one of its own parameters)
    for _ in range(2):
        for m, tree in mods.items():
            for f in funcs(tree):
                params = [a.arg for a in f.args.args]
                local = {}
                for n in ast.walk(f):
                    if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
                        v = n.value
                        # tmp = path + ".tmp"
                        if isinstance(v, ast.BinOp) and isinstance(v.left, ast.Name) and v.left.id in params:
                            local[n.targets[0].id] = v.left.id
                for n in ast.walk(f):
                    if not isinstance(n, ast.Call): continue
                    tg = list(write_targets(n))
                    hk = helper_key(m, n, helpers)
                    if hk is not None and len(n.args) > helpers[hk]:
                        tg.append(n.args[helpers[hk]])
                    for t in tg:
                        base = t.left if isinstance(t, ast.BinOp) else t
                        if isinstance(base, ast.Name):
                            nm = local.get(base.id, base.id)
                            if nm in params and resolve(m, base) is None:
                                helpers[(m, f.name)] = params.index(nm)
    # pass 2: write sites
    for m, tree in mods.items():
        for f in list(funcs(tree)) + [tree]:
            local = {}
            body = ast.walk(f) if not isinstance(f, ast.Module) else (x for n in f.body if not isinstance(n, (ast.FunctionDef, ast.ClassDef)) for x in ast.walk(n))
            nodes = list(body)
            if not isinstance(f, ast.Module):  # a path parameter's default (def save(d, path=OUT))
                a = f.args
                for arg, dflt in list(zip(a.args[len(a.args) - len(a.defaults):], a.defaults)) + [(x, y) for x, y in zip(a.kwonlyargs, a.kw_defaults) if y is not None]:
                    p = resolve(m, dflt)
                    if p: local[arg.arg] = p
            for n in nodes:
                for name, value in pairs(n):
                    p = resolve(m, value, local)
                    if p: local[name] = p
            for n in nodes:
                if not isinstance(n, ast.Call): continue
                tg = list(write_targets(n))
                hk = helper_key(m, n, helpers)
                if hk is not None and len(n.args) > helpers[hk]:
                    tg.append(n.args[helpers[hk]])
                for t in tg:
                    p = resolve(m, t, local)
                    if p:
                        writes[p][m].append(n.lineno)
    return writes, consts, helpers
def pairs(n):
    """(name, value) for NAME = value and for A, B = value_a, value_b."""
    if isinstance(n, ast.Assign) and len(n.targets) == 1:
        t, v = n.targets[0], n.value
        if isinstance(t, ast.Name):
            return [(t.id, v)]
        if isinstance(t, ast.Tuple) and isinstance(v, ast.Tuple) and len(t.elts) == len(v.elts):
            return [(a.id, b) for a, b in zip(t.elts, v.elts) if isinstance(a, ast.Name)]
    return []


def helper_key(m, call, helpers):
    fn = call.func
    if isinstance(fn, ast.Name) and (m, fn.id) in helpers: return (m, fn.id)
    if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) and (fn.value.id, fn.attr) in helpers: return (fn.value.id, fn.attr)
    return None


ok = True
n = 0


def check(cond, what):
    global ok, n
    n += 1
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


def second_writers(writes):
    """[(path, module, lines)] for every writer of a shared path that isn't on the reviewed list."""
    bad = []
    for p, ms in sorted(writes.items()):
        if len(ms) < 2:
            continue
        for m, lines in sorted(ms.items()):
            if m not in ALLOWED.get(p, {}):
                bad.append((p, m, lines[:3]))
    return bad


# 1. the scanner sees the Dec 2 collision when it is put back (two modules, one file, each through its own constant)
d = tempfile.mkdtemp()
open(os.path.join(d, "events.py"), "w").write(
    'import os, json\nROOT = os.path.dirname(os.path.abspath(__file__))\nOUT = os.path.join(ROOT, "memory", "events.json")\n'
    'def build():\n    tmp = OUT + ".tmp"\n    json.dump({"events": []}, open(tmp, "w"))\n    os.replace(tmp, OUT)\n')
open(os.path.join(d, "desk_memory.py"), "w").write(
    'import os, json\nDIR = os.path.join(os.path.dirname(__file__), "memory")\nEV = os.path.join(DIR, "events.json")\n'
    'def _save(path, d):\n    json.dump(d, open(path, "w"))\ndef fill(px, path=None):\n    path = path or EV\n    _save(path, [])\n')
open(os.path.join(d, "reader.py"), "w").write(
    'import json, events\ndef read():\n    return json.load(open(events.OUT))\n')
w, _, _ = scan(d)
check(set(w.get("memory/events.json", {})) == {"events", "desk_memory"}, "the Dec 2 collision is seen: events.py and desk_memory.py both write memory/events.json")
check({(p, m) for p, m, _ in second_writers(w)} == {("memory/events.json", "events"), ("memory/events.json", "desk_memory")},
      "and it fails the check (neither is on the reviewed list); a module that only reads the file is not a writer")

# 2. a helper called from another module with that module's own constant counts as a write by the caller
open(os.path.join(d, "calendar2.py"), "w").write(
    'import os, desk_memory\nHERE = os.path.dirname(__file__)\ndef run():\n    desk_memory._save(os.path.join(HERE, "memory", "watch.json"), {})\n')
open(os.path.join(d, "watcher.py"), "w").write(
    'import os, json\nWA = os.path.join(os.path.dirname(__file__), "memory", "watch.json")\ndef save(d, path=WA):\n    with open(path, "w") as fh:\n        json.dump(d, fh)\n')
w, _, _ = scan(d)
check(set(w.get("memory/watch.json", {})) == {"calendar2", "watcher"}, "a write through another module's helper, and one through a default argument, are both seen")

# 3. today's code
writes, consts, helpers = scan(os.getcwd())
mem = [p for p in writes if p.startswith("memory/")]
check(len(writes) >= 80 and len(mem) >= 50, f"the scan reads the bot's modules: {len(writes)} save paths, {len(mem)} under memory/")
ev, dm = consts.get("events", {}).get("OUT"), consts.get("desk_memory", {}).get("EV")
check(ev == "memory/events.json" and dm == "memory/desk_events.json" and "events" in writes.get(ev, {}) and "desk_memory" in writes.get(dm, {}),
      "the event calendar and the desk's memory are seen saving their own files")
check(set(writes.get("memory/archive_events.json", {})) >= {"archive", "peers", "run"}, "shared helpers are followed (archive._save, desk_memory.fill)")
bad = second_writers(writes)
for p, m, lines in bad:
    print(f"  second writer: {p} is saved by {m}.py (line {', '.join(map(str, lines))}) as well as {', '.join(sorted(x for x in writes[p] if x != m))}")
check(not bad, f"no save path under memory/, research/ or data/ has a second writer that isn't reviewed ({sum(1 for v in writes.values() if len(v) > 1)} shared paths, all on the list)")
stale = [(p, m) for p, ms in ALLOWED.items() for m in ms if m not in writes.get(p, {})]
check(not stale, "every entry on the reviewed list is still a real writer" + (f" (stale: {stale})" if stale else ""))
check(all(len(r) > 10 for ms in ALLOWED.values() for r in ms.values()), "every reviewed writer carries its reason")

print(f"{n} checks, " + ("ALL PASSED" if ok else "FAILED"))
sys.exit(0 if ok else 1)
