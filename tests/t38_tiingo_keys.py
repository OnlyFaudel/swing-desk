"""t38: Tiingo key support (Dec 1). add-key.sh accepts TIINGO_API_KEY and asks for a safe restart; jobguard.key_request
turns the request into a waiting restart that never lands in market hours; keycheck.tiingo tests the key with the key in
the header only and scrubs every reason; tiingo.py keeps its own budget, raises LimitHit at the limits, and stores and
records nothing private."""
import datetime as dt
import io
import json
import os
import subprocess
import sys
import tempfile
import urllib.error

REPO = "/home/claude/swing-desk"
FAKE = "tg_FAKE_7f3a9c2e5b1d4e8f9a0b1c2d3e4f5a6b"
os.environ["TIINGO_API_KEY"] = FAKE
BIG = tempfile.mkdtemp()
os.environ["DESK_BIG"] = BIG
sys.path.insert(0, os.getcwd())

fails = []


def check(cond, what):
    if not cond:
        fails.append(what)
        print("FAIL:", what)


# 1. add-key.sh
sh = open(os.path.join(REPO, "deploy/add-key.sh")).read()
r = subprocess.run(["bash", "-n", os.path.join(REPO, "deploy/add-key.sh")], capture_output=True, text=True)
check(r.returncode == 0, f"add-key.sh syntax: {r.stderr[:200]}")
check("TIINGO_API_KEY" in sh.split("NAMES=")[1].split("\n")[0], "add-key.sh accepts TIINGO_API_KEY")
body = sh.split("DIR=")[1]
check(body.index("is-active") < body.index("systemctl restart"), "add-key.sh restarts directly only when the bot isn't running")
check(".restart_request" in body, "add-key.sh leaves a restart request")
check("$VAL" not in body, "add-key.sh never writes the key's value anywhere but the env file")
gi = open(os.path.join(REPO, ".gitignore")).read().split()
check(".restart_request" in gi and "bigdata/" in gi, ".gitignore keeps the request file and bigdata/ out of git")

# 2. jobguard.key_request + ready
import jobguard
root = tempfile.mkdtemp()
open(os.path.join(root, ".restart_request"), "w").write("TIINGO_API_KEY\nbad name; rm -rf /\nTIINGO_API_KEY\nx\n")
st = {}
now = dt.datetime(2026, 12, 2, 11, 0)
names = jobguard.key_request(st, now, root)
check(names == ["TIINGO_API_KEY"], f"key_request names: {names}")
check(not os.path.exists(os.path.join(root, ".restart_request")), "key_request removes the request file")
check("new key: TIINGO_API_KEY" in st.get("restart_pending", {}).get("files", []), "restart_pending records the key's name")
check(jobguard.key_request(st, now, root) == [], "no request file: nothing to do")
go, why = jobguard.ready(st, now, True, [])
check(not go and why == "market", f"no restart in market hours: {go} {why}")
go, why = jobguard.ready(st, dt.datetime(2026, 12, 2, 16, 10), True, [{"job": "options_rec.py full rest"}])
check(not go and why == "jobs", "no restart while a data job runs")
go, why = jobguard.ready(st, dt.datetime(2026, 12, 2, 18, 10), True, [])
check(go, "restart once safe")

# 3. keycheck.tiingo
import keycheck
seen = {}


def fake_get(status, body):
    def g(url, headers, data=None, timeout=25):
        seen["url"], seen["headers"] = url, headers
        return status, body
    return g


keycheck._get = fake_get(200, json.dumps({"ticker": "SPY", "startDate": "1993-01-29", "name": "SPDR S&P 500"}))
res = keycheck.tiingo()
check(res["ok"] and res["history_from"] == "1993-01-29", f"tiingo ok: {res}")
check(FAKE not in seen["url"] and seen["headers"].get("Authorization") == f"Token {FAKE}", "key in the header, never the URL")
keycheck._get = fake_get(401, json.dumps({"detail": f"Invalid token {FAKE}."}))
res = keycheck.tiingo()
check(not res["ok"] and "refused" in res["why"], f"tiingo refused: {res}")
check(FAKE not in json.dumps(res), "a refused key's reason never carries the key")
keycheck._get = fake_get(200, json.dumps({"detail": "Error: You have run over your hourly request allocation."}))
res = keycheck.tiingo()
check(not res["ok"] and res.get("kind") == "limit", f"tiingo limit in a 200 body: {res}")
keycheck._get = fake_get(429, "")
res = keycheck.tiingo()
check(not res["ok"] and res.get("kind") == "limit", "tiingo 429 is the limit")
check("TIINGO_API_KEY" in [n for n, _ in [("TIINGO_API_KEY", 1)]] and "Tiingo" in keycheck._line("TIINGO_API_KEY", {"ok": True}),
      "key test line has a label")
del os.environ["TIINGO_API_KEY"]
check(keycheck.tiingo() is None, "no key: no test")
os.environ["TIINGO_API_KEY"] = FAKE

# 4. tiingo.fetch / budget / download / tick
import tiingo


class FakeResp(io.BytesIO):
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


calls = []


def fake_open(req, timeout=40):
    calls.append(req)
    t = req.full_url.split("/daily/")[1].split("/")[0]
    if t == "uec":
        raise urllib.error.HTTPError(req.full_url, 429, "Too Many", {}, io.BytesIO(b'{"detail":"limit"}'))
    rows = [{"date": "2011-01-03T00:00:00.000Z", "close": 10.0, "adjClose": 9.5, "adjOpen": 9.4, "adjHigh": 9.6,
             "adjLow": 9.3, "adjVolume": 1000, "divCash": 0.0, "splitFactor": 1.0, "secret": FAKE}]
    return FakeResp(json.dumps(rows).encode())


tiingo.urllib.request.urlopen = fake_open
tiingo.time.sleep = lambda s: None
rows = tiingo.fetch("CCJ")
check(rows and rows[0]["adjClose"] == 9.5, "fetch returns rows")
req = calls[-1]
check(FAKE not in req.full_url and req.headers.get("Authorization") == f"Token {FAKE}", "fetch: key in header only")
try:
    tiingo.fetch("UEC")
    check(False, "429 raises LimitHit")
except tiingo.LimitHit:
    pass
res = tiingo.download(["CCJ", "UEC", "DNN"])
check(res["got"] == ["CCJ"] and res["limit"] and "DNN" not in res["got"], f"download stops at the limit: {res}")
stored = open(os.path.join(BIG, "tiingo", "CCJ.json.gz"), "rb").read()
import gzip
txt = gzip.decompress(stored).decode()
check(FAKE not in txt and "secret" not in txt, "stored rows keep only price fields")
check(tiingo.have()["CCJ"]["rows"] == 1, "have() sees the stored file")
# own budget: 40 an hour
p, b = tiingo._budget()
b["calls"] = [__import__("time").time()] * 40
json.dump(b, open(p, "w"))
try:
    tiingo.fetch("DNN")
    check(False, "own budget stops the 41st call")
except tiingo.LimitHit:
    pass
json.dump({"calls": []}, open(p, "w"))
# tick: before 7:30 PM nothing; after, one try a day; limit alerts
alerts = []
st = {}
check(tiingo.tick(st, dt.datetime(2026, 12, 2, 18, 0), lambda *a: alerts.append(a)) is None, "tick waits for 7:30 PM")
out = tiingo.tick(st, dt.datetime(2026, 12, 2, 19, 31), lambda *a: alerts.append(a))
check(out is not None and st["tiingo"]["tried"] == "2026-12-02", "tick runs once after 7:30 PM")
check(any(a[0] == "tiingo:limit" for a in alerts), "the limit alerts Faudel")
check(FAKE not in json.dumps(st), "state never carries the key")
check(tiingo.tick(st, dt.datetime(2026, 12, 2, 21, 0), lambda *a: alerts.append(a)) is None, "one try a day")
check(tiingo.tick({}, dt.datetime(2026, 12, 2, 20, 0), None, {"tiingo": {"enabled": False}}) is None, "config can turn it off")

# 5. run.py and the others compile
for f in ("run.py", "tiingo.py", "keycheck.py", "jobguard.py", "keyed.py"):
    r = subprocess.run([sys.executable, "-m", "py_compile", f], capture_output=True, text=True)
    check(r.returncode == 0, f"{f} compiles: {r.stderr[:200]}")
src = open("run.py").read()
check("jobguard.key_request(st, now)" in src and "tiingo.tick(st, now" in src and "import tiingo" in src, "run.py wires both in")

print("t38 OK" if not fails else f"t38 FAILED: {len(fails)}")
sys.exit(1 if fails else 0)
