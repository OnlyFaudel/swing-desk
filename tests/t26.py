"""Leak lock-down (Faudel, Nov 30): outgoing check blocks/fixes/alerts, sweep, scrubbed logs/feed/failures/ratekeeper,
EIA key alerts. Uses throwaway git repos with a bare 'origin'; fake key values only."""
import os, sys, json, tempfile, subprocess, gzip, io, types, datetime as dt
sys.path.insert(0, os.getcwd())
FAKE_EIA = "Zq9TEST0key0not0real0value0123456"
FAKE_MAIL = "someone.test@example.org"
os.environ.update({"EIA_API_KEY": FAKE_EIA, "SEC_CONTACT_EMAIL": FAKE_MAIL, "NTFY_TOPIC": "desk-topic-test-123",
                   "ALPACA_PAPER": "true", "AUTO_GIT_TEST": "1", "DESK_BIG": "/home/desk/big", "MYSTERY_SETTING": "private-value-xyz-77"})
import secrets_guard as G

items = dict((n, v) for n, v in G.secret_items(refresh=True))
assert items.get("EIA_API_KEY") == FAKE_EIA and items.get("SEC_CONTACT_EMAIL") == FAKE_MAIL and items.get("NTFY_TOPIC")
assert items.get("MYSTERY_SETTING") == "private-value-xyz-77", "any non-standard setting counts as private"
assert "ALPACA_PAPER" not in items and "DESK_BIG" not in items and "PATH" not in items and "HOME" not in items
vals = G.values()
# url-encoded email is caught too
assert G.find(b"mailto=someone.test%40example.org") == ["SEC_CONTACT_EMAIL"]

def sh(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, shell=True, capture_output=True, text=True)

def new_repo():
    base = tempfile.mkdtemp()
    origin, repo = os.path.join(base, "origin.git"), os.path.join(base, "repo")
    sh(f"git init -q --bare -b main {origin}", base)
    sh(f"git clone -q {origin} {repo}", base)
    sh("git config user.email t@t && git config user.name t && git checkout -q -b main 2>/dev/null; echo '{}' > state.json && mkdir -p docs memory data research && "
       "echo '<p>ok</p>' > docs/index.html && echo '[]' > memory/failures.json && git add -A && git commit -qm init && git push -q -u origin main", repo)
    return repo

# ---------------------------------------------------------------- outgoing: clean commit passes
repo = new_repo()
open(os.path.join(repo, "state.json"), "w").write('{"a": 1}')
sh("git add -A && git commit -qm clean", repo)
assert G.outgoing(repo) == []
# ---------------------------------------------------------------- outgoing: a key in an earlier unpushed commit, later "removed"
open(os.path.join(repo, "memory", "failures.json"), "w").write(json.dumps([{"happened": f"url ...?api_key={FAKE_EIA}"}]))
sh("git add -A && git commit -qm leak1", repo)
open(os.path.join(repo, "memory", "failures.json"), "w").write("[]")
with gzip.open(os.path.join(repo, "data", "x.csv.gz"), "wt") as fh:
    fh.write(f"a,{FAKE_MAIL}\n")
open(os.path.join(repo, "data", "blob.bin"), "wb").write(b"\x00\x01" + FAKE_EIA.encode() + b"\xff\xfe")
open(os.path.join(repo, "docs", "index.html"), "w").write(f"<p>topic desk-topic-test-123 and private-value-xyz-77</p>")
sh("git add -A && git commit -qm leak2", repo)
hits = G.outgoing(repo)
paths = {h["path"] for h in hits}
assert paths == {"memory/failures.json", "data/x.csv.gz", "data/blob.bin", "docs/index.html"}, hits
assert not any(FAKE_EIA in json.dumps(h) for h in hits), "hits never carry values"
done = G.fix(repo, hits, "fixed")
assert G.outgoing(repo) == [], G.outgoing(repo)
assert done["kept_local"] == ["data/blob.bin"] and "data/x.csv.gz" in done["regzipped"] and "docs/index.html" in done["scrubbed"], done
log = sh("git log --format=%s origin/main..HEAD", repo).stdout.split()
assert log == ["fixed"], log  # the unpushed commits were folded into one: the leaky one never leaves
with gzip.open(os.path.join(repo, "data", "x.csv.gz"), "rt") as fh:
    assert FAKE_MAIL not in fh.read()
assert os.path.exists(os.path.join(repo, "data", "blob.bin")), "kept on the VM"
assert "data/blob.bin" not in sh("git ls-files", repo).stdout
assert sh("git push -q origin HEAD:main", repo).returncode == 0
everything = sh("git log -p --all origin/main", repo).stdout
assert FAKE_EIA not in everything and FAKE_MAIL not in everything and "private-value-xyz-77" not in everything

# ---------------------------------------------------------------- run.save_guard: block, fix, alert
import run
run.ROOT = repo
alerts = []
run.notify_once = lambda st, key, title, body: alerts.append((key, title, body))
st = {"flags": {}}
open(os.path.join(repo, "state.json"), "w").write(json.dumps({"keyed_health": {"EIA": {"error": f"api_key={FAKE_EIA}"}}}))
sh("git add -A && git commit -qm leak3", repo)
now = dt.datetime(2026, 11, 30, 19, 40)
assert run.save_guard(st, now) is True
assert alerts and alerts[-1][1] == "Save blocked: private value in a file" and "EIA_API_KEY" in alerts[-1][2] and FAKE_EIA not in alerts[-1][2]
assert st["secrets_guard"]["blocked"][-1]["fixed"] and st["secrets_guard"]["blocked"][-1]["files"] == ["state.json"]
assert FAKE_EIA not in sh("git show HEAD:state.json", repo).stdout
# a check that can't run blocks the push; three in a row alert
real = G.outgoing
run.secrets_guard.outgoing = lambda root: (_ for _ in ()).throw(RuntimeError("git broke"))
for i in range(3):
    assert run.save_guard(st, now) is False
assert alerts[-1][1] == "Saves paused: leak check not running"
run.secrets_guard.outgoing = real

# ---------------------------------------------------------------- sweep: current files and the page
repo2 = new_repo()
open(os.path.join(repo2, "docs", "index.html"), "w").write(f"<p>{FAKE_MAIL}</p>")
os.makedirs(os.path.join(repo2, "research", "hunt"), exist_ok=True)
open(os.path.join(repo2, "research", "hunt", "notes.json"), "w").write(json.dumps({"x": FAKE_EIA}))
open(os.path.join(repo2, "tool.py"), "w").write(f"K = '{FAKE_EIA}'\n")
sh("git add -A && git commit -qm old && git push -q origin main", repo2)
run.ROOT = repo2
st2 = {"flags": {}}
posts = []
run.feed = types.SimpleNamespace(post=lambda who, text, tks=(), **k: posts.append(text))
r = run.secrets_sweep(st2)
assert {x["path"] for x in r["fixed"]} == {"docs/index.html", "research/hunt/notes.json"} and [x["path"] for x in r["code"]] == ["tool.py"], r
assert FAKE_MAIL not in open(os.path.join(repo2, "docs", "index.html")).read()
assert "research/hunt/notes.json" in sh("git diff --cached --name-only", repo2).stdout, "cleaned research file staged for the next save"
assert "Private values found in the repo" in [a[1] for a in alerts] and "tool.py" in alerts[-1][2]
assert run.secrets_sweep(st2) is None, "once"
assert posts and "Leak check" in posts[-1] and FAKE_EIA not in posts[-1]

# ---------------------------------------------------------------- errors and logs are scrubbed before they're stored
import feed, failures
feed.BUF.clear() if hasattr(feed, "BUF") else None
feed.post("system", f"EIA failed: https://api.eia.gov/v2/x?api_key={FAKE_EIA}&a=1")
assert FAKE_EIA not in json.dumps(feed.BUF[-1]) and "api_key=<hidden>&a=1" in feed.BUF[-1]["text"]
failures.PATH = os.path.join(tempfile.mkdtemp(), "failures.json")
failures.log("err", "a fetch", f"URLError ... ?api_key={FAKE_EIA}", why=f"mail {FAKE_MAIL}", key="x")
assert FAKE_EIA not in open(failures.PATH).read() and FAKE_MAIL not in open(failures.PATH).read()
import ratekeeper
ratekeeper.PATH = os.path.join(tempfile.mkdtemp(), "rk.json"); ratekeeper.S.clear(); ratekeeper._loaded["t"] = 1
u = f"https://api.eia.gov/v2/x?api_key={FAKE_EIA}"
ratekeeper.report(u, 404)
assert FAKE_EIA not in json.dumps(ratekeeper.S) and FAKE_EIA not in json.dumps(ratekeeper.view())
assert not ratekeeper.ok(u), "the dead page is still recognised"
# printed output (journal and job logs)
buf = io.StringIO()
w = G._Scrubbed(buf)
print(f"oops {FAKE_EIA} {FAKE_MAIL}", file=w)
assert FAKE_EIA not in buf.getvalue() and FAKE_MAIL not in buf.getvalue() and "<hidden>" in buf.getvalue()
assert isinstance(sys.stdout, G._Scrubbed) and isinstance(sys.stderr, G._Scrubbed), "run.py installs the guard"
assert os.environ["PYTHONPATH"].split(os.pathsep)[0] == os.path.dirname(os.path.abspath(run.__file__))
child = subprocess.run([sys.executable, "-c", f"print('child {FAKE_EIA}')"], capture_output=True, text=True, env=os.environ)
assert FAKE_EIA not in child.stdout and "child <hidden>" in child.stdout, child.stdout + child.stderr
# phone alerts
sent = []
run.notify = run.notify  # the real one, with ntfy and the feed faked
run.feed = types.SimpleNamespace(post=lambda *a, **k: None, say=lambda *a, **k: None, who_for_title=lambda t: "system")
run.ntfy_topic = lambda: None
out = io.StringIO(); old = sys.stdout; sys.stdout = G._Scrubbed(out)
run.notify("EIA down", f"key {FAKE_EIA}")
sys.stdout = old
assert FAKE_EIA not in out.getvalue()

# ---------------------------------------------------------------- EIA key alerts
import keyed, urllib.error
st3 = {}
keyed._eia_result(st3, False, urllib.error.HTTPError("https://api.eia.gov/x", 403, "Forbidden", {}, None))
a = keyed.eia_alert(st3)
assert a and a[0] == "eia_key" and "refused" in a[1] and FAKE_EIA not in a[2]
keyed._eia_result(st3, False, ratekeeper.Cooling("api.eia.gov"))
assert keyed.eia_alert(st3)[0] == "eia_key", "cooling after a refusal keeps the reason"
keyed._eia_result(st3, True)
assert keyed.eia_alert(st3) is None
keyed._eia_result(st3, False, urllib.error.HTTPError("u", 429, "Too Many Requests", {}, None))
assert keyed.eia_alert(st3)[0] == "eia_limit"
keyed._eia_result(st3, True)
keyed._eia_result(st3, False, RuntimeError("EIA error: {'code': 'API_KEY_INVALID'}"))
assert keyed.eia_alert(st3)[0] == "eia_key"
keyed._eia_result(st3, True)
for i in range(11):
    keyed._eia_result(st3, False, urllib.error.URLError("Max retries exceeded"))
    assert keyed.eia_alert(st3) is None, "network trouble under 12 hours doesn't alert (no answer is not a refused key)"
keyed._eia_result(st3, False, urllib.error.URLError(f"Max retries exceeded with url: /v2/x?api_key={FAKE_EIA}"))
a = keyed.eia_alert(st3)
assert a and a[0] == "eia_down" and "nothing to swap" in a[2] and FAKE_EIA not in json.dumps(st3) and FAKE_EIA not in a[2]
print("T26 OK")
