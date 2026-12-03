"""No raw prices in the public repo or on the page (Faudel, Dec 3 2026: "percentages instead of raw prices on the public
page and in the public state file. Also add a price check to the push guard, like the key check, so raw prices can't
reach the public repo again.").

Checks: the saved state.json has no last_prices or spark, the private file has them and a restart gets them back
unchanged; the page's state has percentages, our held positions' marks and the benchmark's value instead; the detector
flags price keys, price bars and price tables but not code or a clean state; the VM's save keeps a file with prices out
of the push (and alerts); pushcheck stops a push that carries prices."""
import json, os, subprocess, sys, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import pricepublic as P

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


T = tempfile.mkdtemp()
st = {"book": {"cash": 500.0, "lots": {"CCJ": {"trade": {"qty": 2.0, "cost": 140.0}}, "UEC": {"trade": {"qty": 0, "cost": 0}}},
               "trades": [{"ticker": "CCJ", "entry": 70.0, "exit": 72.1, "ret": 3.0}]},
      "last_prices": {"CCJ": 71.5, "UEC": 13.2, "SPY": 600.0},
      "spark": {"CCJ": [["2026-11-30", 65.0], ["2026-12-01", 70.0], ["2026-12-02", 70.5]],
                "UEC": [["2026-11-30", 12.0], ["2026-12-01", 12.5], ["2026-12-02", 13.0]]},
      "armed": {"UEC": {"entry": 12.54, "stop": 12.0, "target": 13.8}}, "benchmark": {"shares": {"SPY": 1.5}}}

# 1) save and load: public state without raw prices, private file with them, a restart gets them back
import run
run.STATE_PATH = os.path.join(T, "state.json")
P.PRIVATE_FILE = os.path.join(T, "data", "intraday", "state_private.json")
run.feed.flush = lambda st: None
run.save_state(st)
pub = json.load(open(run.STATE_PATH))
check("last_prices" not in pub and "spark" not in pub, "the public state.json has no raw prices")
check(not P.find("state.json", open(run.STATE_PATH, "rb").read()), "the detector finds nothing in the saved public state")
check(pub["marks"] == {"CCJ": 71.5} and pub["benchmark_now"] == 900.0, "our held position's mark and the benchmark's value")
v = pub["px_view"]
check(v["UEC"]["vs_entry_pct"] == round((13.2 / 12.54 - 1) * 100, 2) and v["CCJ"]["spark_pct"][0] == ["2026-11-30", 0.0],
      "percentages: distance to the buy price, the last 30 days from the first day")
back = run.load_state()
check(back["last_prices"] == st["last_prices"] and back["spark"] == st["spark"], "after a restart the bot has its prices back")
check(st["last_prices"] and st["spark"], "saving doesn't take the prices out of the running bot")

# 2) the page's state
import dashboard
s = dashboard.slim(st)
check("last_prices" not in s and "spark" not in s and s.get("px_view") and s.get("marks") == {"CCJ": 71.5}, "the page gets no raw prices")
html = open("web/app.html").read()
check("S.last_prices" not in html and "S.spark" not in html and "S.marks" in html and "S.px_view" in html,
      "the page reads marks and percentages, not raw prices")

# 3) the detector
check(P.find("state.json", json.dumps({"x": 1, "last_prices": {"CCJ": 70.1}}).encode()), "flags last_prices with values")
check(P.find("docs/index.html", b'<script>const S={"spark":{"CCJ":[["2026-12-01",70]]}}</script>'), "flags spark on the page")
check(not P.find("state.json", json.dumps({"last_prices": {}, "spark": {}}).encode()), "empty keys are fine")
bars = json.dumps([{"t": f"2026-12-0{i % 9 + 1}", "open": 70 + i, "high": 71 + i, "low": 69 + i, "close": 70.5 + i} for i in range(12)])
check(P.find("memory/x.json", bars.encode()), "flags price bars")
check(P.find("research/x.csv", b"date,open,high,low,close,volume\n2026-12-01,70,71,69,70.5,100\n"), "flags a price table")
check(P.find("data/daily/2026-12.csv.gz", b"") and not P.find("tests/t40_scoreboard.py", b'"last_prices": {"CCJ": 1}'),
      "flags the private folders; not code and its fixtures")

# 4) the VM's save keeps a file with prices out of the push, and alerts
R = os.path.join(T, "repo"); B = os.path.join(T, "remote.git")
env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
g = lambda *a: subprocess.run(["git", "-C", R, *a], capture_output=True, text=True, env=env)
subprocess.run(["git", "init", "-q", "--bare", "-b", "main", B], check=True)
subprocess.run(["git", "clone", "-q", B, R], check=True, capture_output=True)
g("config", "user.name", "t"); g("config", "user.email", "t@t")  # the VM's clone has its own identity
open(os.path.join(R, "README.md"), "w").write("x\n"); g("add", "-A"); g("commit", "-qm", "seed"); g("branch", "-M", "main"); g("push", "-q", "-u", "origin", "main")
os.makedirs(os.path.join(R, "memory"))
open(os.path.join(R, "memory", "notes.json"), "w").write('{"ok": 1}\n')
open(os.path.join(R, "memory", "leak.json"), "w").write(json.dumps({"last_prices": {"CCJ": 70.1}}))
g("add", "-A"); g("commit", "-qm", "desk save")
run.ROOT = R
alerts = []
run.notify_once = lambda st_, k, t, b, **kw: alerts.append((t, b))
st2 = {}
check(run.price_guard(st2, dt.datetime(2026, 12, 3, 21, 0)) is True, "the save goes on without the file")
files = g("show", "--name-only", "--format=", "HEAD").stdout.split()
check("memory/leak.json" not in files and "memory/notes.json" in files, f"the file with prices stays on the VM: {files}")
check(os.path.exists(os.path.join(R, "memory", "leak.json")) and alerts and alerts[0][0] == "Save blocked: raw prices in a file",
      "kept on disk, and Faudel is told")

# 6) prices written into sentences (Faudel, Dec 3 4:23 PM: "entry at 7.60", "sits at 2.05")
text = ("Bought NXE 3% above a patient-level entry at 7.60; Denison sits at 2.05; CCJ $71.50; RSI below 30, VIX at 18.4, "
        "t 2.35 vs bar 2.20, 3 sessions, 2016 to 2026 at 10:05, stop 6.90, UUUU 9.85")
found = P.sentence_prices(text)
check(found == ["at 7.60", "at 2.05", "$71.50", "stop 6.90", "UUUU 9.85"], f"finds the prices written into sentences: {found}")
clean = P.strip_prices(text)
check(not any(x in clean for x in ("7.60", "2.05", "71.50", "6.90", "9.85")) and all(x in clean for x in (
      "RSI below 30", "VIX at 18.4", "t 2.35 vs bar 2.20", "3%", "3 sessions", "2016 to 2026", "at 10:05")),
      f"takes them out and keeps percentages, readings, counts, years and times: {clean}")
check(P.find("memory/galapagos/ai_signals.jsonl", b'{"why": "entry at 7.60"}\n'), "flags prices in the islands' text")
check(not P.find("memory/feed.json", b'{"text": "Bought 2 CCJ at $70.12"}'), "our own trades quoted elsewhere are fine")
import aiislands
src = open("aiislands.py").read()
check(src.count("pricepublic.strip_prices(") >= 3, "the AI islands' reasons and words are stripped where they're written")
os.makedirs(os.path.join(R, "memory", "galapagos"), exist_ok=True)
open(os.path.join(R, "memory", "galapagos", "ai_signals.jsonl"), "w").write(json.dumps({"why": "Denison sits at 2.05 with a level"}) + "\n")
g("add", "-A"); g("commit", "-qm", "desk save 2")
alerts.clear()
check(run.price_guard(st2, dt.datetime(2026, 12, 3, 22, 0)) is True and not alerts, "the save cleans the islands' file and goes on")
pushed = g("show", "HEAD:memory/galapagos/ai_signals.jsonl").stdout
check("2.05" not in pushed and "[price]" in pushed, f"the clean version is what goes out: {pushed.strip()}")

# 5) pushcheck stops a push that carries prices
import pushcheck
pushcheck.ROOT = R
open(os.path.join(R, "memory", "leak2.json"), "w").write(json.dumps({"spark": {"UEC": [["2026-12-01", 12.5]]}}))
g("add", "-A"); g("commit", "-qm", "research")
cwd = os.getcwd(); os.chdir(R)
try:
    g("fetch", "-q", "origin", "main")
    go, lines = pushcheck.check(now=dt.datetime(2026, 12, 3, 21, 0, tzinfo=pushcheck.ET), fetch=False, state={})
finally:
    os.chdir(cwd)
check(not go and "raw prices" in lines[0], f"pushcheck stops it: {lines[:1]}")
print("ALL OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
