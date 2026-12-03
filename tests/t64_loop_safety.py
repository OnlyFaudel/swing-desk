# t64: the main loop's safety net, after the Dec 2 crash. The Galápagos tick hit a NameError (subprocess wasn't imported
# there); its except handler then failed with UnboundLocalError, because main() also imported secrets_guard further down,
# which made the name local to the whole of main(). The bot exited at start 3 times in 2 minutes and rolled itself back.
# The same trap sat behind every except handler in main() since Nov 30: any failing tick would have crashed the bot.
#
# 1) No function in any module reads a module-level name on a line before the function's own later import or assignment
#    of that same name (the shape that raises UnboundLocalError).
# 2) The Galápagos tick runs through the evening window, the morning window, a quiet hour and a Saturday without raising,
#    and starts its background jobs only when it should.
# 3) The market step does nothing with the market closed, and runs with it open (shadow mode, no keys, no network).
import ast, glob, json, os, sys, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"


def module_names(tree):
    out = set()
    for n in tree.body:
        if isinstance(n, ast.Import):
            out |= {a.asname or a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            out |= {a.asname or a.name for a in n.names}
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(n.name)
        elif isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                out |= {x.id for x in ast.walk(t) if isinstance(x, ast.Name)}
    return out


def own(node):  # a function's own statements, without the bodies of functions or classes defined inside it
    for c in ast.iter_child_nodes(node):
        if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            yield ("def", c)
            continue
        yield ("node", c)
        yield from own(c)


def risky(path):
    tree = ast.parse(open(path, encoding="utf-8").read())
    g = module_names(tree)
    hits = []
    for f in [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
        first, loads, declared = {}, [], set()
        bind = lambda nm, ln: first.__setitem__(nm, min(first.get(nm, 10 ** 9), ln))
        for kind, n in own(f):
            if kind == "def":
                if not isinstance(n, ast.Lambda):
                    bind(n.name, n.lineno)
            elif isinstance(n, (ast.Global, ast.Nonlocal)):
                declared |= set(n.names)
            elif isinstance(n, ast.Import):
                for a in n.names:
                    bind(a.asname or a.name.split(".")[0], n.lineno)
            elif isinstance(n, ast.ImportFrom):
                for a in n.names:
                    bind(a.asname or a.name, n.lineno)
            elif isinstance(n, ast.Name):
                if isinstance(n.ctx, (ast.Store, ast.Del)):
                    bind(n.id, n.lineno)
                else:
                    loads.append(n)
            elif isinstance(n, ast.ExceptHandler) and n.name:
                bind(n.name, n.lineno)
        args = {a.arg for a in ast.walk(f.args) if isinstance(a, ast.arg)}
        for n in loads:
            if n.id in g and n.id in first and n.id not in declared and n.id not in args and n.lineno < first[n.id]:
                hits.append(f"{os.path.basename(path)}:{n.lineno} {f.name}() reads {n.id} before its own binding on line {first[n.id]}")
    return hits


# ---- 1) the static check, on every module of the bot (and the shape of the Dec 2 crash, to prove the check catches it)
crash = '''
import secrets_guard
def main():
    try:
        tick()
    except Exception as e:
        print(secrets_guard.scrub(str(e)))
    import secrets_guard
    secrets_guard.scrub_files(".")
'''
d = tempfile.mkdtemp()
open(os.path.join(d, "crash_shape.py"), "w").write(crash)
assert risky(os.path.join(d, "crash_shape.py")), "the check must catch the Dec 2 crash's shape"
hits = []
for p in sorted(glob.glob("*.py")):
    if p.startswith("t") and p[1:2].isdigit():  # the tests themselves (copied beside the code by run.sh)
        continue
    try:
        hits += risky(p)
    except SyntaxError as e:
        hits.append(f"{p}: syntax error {e}")
assert not hits, "UnboundLocalError traps:\n" + "\n".join(hits)

# ---- 2) the Galápagos tick, as the main loop runs it
import subprocess
import islands, memmeter, jobguard, feed
T = tempfile.mkdtemp()
islands.DIR = os.path.join(T, "gp")
import run

launched = []


class FakeProc:
    def __init__(self, args, **kw):
        launched.append(list(args))
        assert kw.get("start_new_session") and kw.get("stdout") is not None, kw


subprocess.Popen = FakeProc
jobguard.running = lambda *a, **k: []
posts = []
feed.post = lambda *a, **k: posts.append(a)
run.notify = lambda *a, **k: posts.append(("notify",) + a)


def tick(when, st):
    launched.clear()
    run.galapagos_tick(st, when)
    return [a[a.index(sys.executable) + 1:] for a in launched]


st = {"book": {"cash": 1000.0, "lots": {}, "trades": []}, "galapagos": {}}
wed = dt.datetime(2026, 12, 2, 19, 30)                         # a trading day, inside the evening window
assert tick(wed, st) == [["islandrun.py", "evening"]], launched
assert os.path.exists(islands.path("mem.json")) and os.path.exists(islands.path("gates.json")), os.listdir(islands.DIR)
assert tick(wed + dt.timedelta(minutes=10), st) == [], "no second try within 30 minutes"
st["galapagos"]["run_try"] -= 1900
assert tick(wed + dt.timedelta(minutes=45), st) == [["islandrun.py", "evening"]], "a retry after 30 minutes"
islands.save("books.json", {"books": {}, "day": "2026-12-02"})
st["galapagos"]["run_try"] -= 1900
assert tick(wed + dt.timedelta(minutes=90), st) == [], "done for the day once the books carry today's date"

jobguard.running = lambda *a, **k: [{"pid": 1, "job": "officialdaily.py", "since": "x", "minutes": 3}]
st2 = {"book": {"cash": 1000.0, "lots": {}, "trades": []}, "galapagos": {}}
assert tick(dt.datetime(2026, 12, 3, 19, 30), st2) == [], "never beside a price job"
jobguard.running = lambda *a, **k: []

assert tick(dt.datetime(2026, 12, 3, 14, 0), st2) == [], "nothing in a quiet hour"
assert tick(dt.datetime(2026, 12, 5, 19, 30), st2) == [], "no evening run on a Saturday"
assert tick(dt.datetime(2026, 12, 3, 9, 40), st2) == [], "no morning orders while phase 2's gate is closed"
st2["galapagos"]["gates"] = {"phase2": {"open": True, "since": "2026-12-03 09:00", "why": "test"}}
assert tick(dt.datetime(2026, 12, 3, 9, 40), st2) == [["islandrun.py", "morning"]], "morning orders once phase 2 is open"
assert tick(dt.datetime(2026, 12, 3, 9, 50), st2) == [], "once a morning"
assert tick(dt.datetime(2026, 12, 6, 4, 30), st2) == [["research/kraken_history.py", "--vm"]], "the Kraken's monthly retest"
assert "view" in st2["galapagos"] and "gates" in st2["galapagos"]["view"], st2["galapagos"].keys()
json.dumps(st2, default=str)                                       # the state still saves

# ---- 3) the market step: nothing when closed; shadow mode when open (no lab keys, no network)
assert run.galapagos_market(st2, {}, None, {"CCJ": 60.0}, dt.datetime(2026, 12, 3, 20, 0), False) is None
run.market.market_open = lambda *a, **k: True                    # (it reads the real clock; this is a market-hours loop)
run.galapagos_market(st2, {}, None, {"CCJ": 60.0}, dt.datetime(2026, 12, 3, 10, 0), True)
print("OK t64: no UnboundLocalError traps in", len(glob.glob("*.py")), "files; the Galápagos tick and market step run cleanly")
