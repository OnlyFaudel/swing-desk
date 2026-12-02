"""Page fix (Dec 1 2026): UUUU's, LEU's, BWXT's and the sector file held bare NaN values, which browsers refuse to read as
JSON, so tapping UUUU showed no snapshot. dossier.page_json writes finite numbers only and checks the file the strict way a
browser does; build_all records any file it can't write; the page reads a file as text and turns a stray NaN or Infinity
value into null (never inside text), and retries a failed file the next time it's opened."""
import os, sys, json, re, shutil, subprocess, tempfile
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import fakenet; fakenet.install()
import dossier
ok = True
def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)

nan, inf = float("nan"), float("inf")
d = {"ticker": "UUUU", "built": "2026-12-01 12:59", "sections": {"Snapshot": {"price": 6.33, "week_pct": 21.26},
     "What history says": {"latest_big_days": [{"date": "2026-11-20", "ret": -9.49, "cat": "market", "a5": nan}]},
     "World": [{"country": "Turkey", "share_of_power_pct": nan, "x": -inf}], "News": [{"title": "Infinity Natural Resources wins NaN award"}]}}
s = dossier.page_json(d)
strict = json.loads(s, parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))
check(strict["sections"]["What history says"]["latest_big_days"][0]["a5"] is None and strict["sections"]["World"][0]["x"] is None, "NaN and Infinity values are written as null")
check(strict["sections"]["News"][0]["title"] == "Infinity Natural Resources wins NaN award", "text that contains the words is left alone")
check(strict["sections"]["Snapshot"]["price"] == 6.33, "real numbers unchanged")

# build_all: the stock file is written readable, and a file that can't be made readable is recorded, not written broken
tmp = tempfile.mkdtemp()
dossier.DIR, dossier.PUB = os.path.join(tmp, "d"), os.path.join(tmp, "p")
dossier.build_one = lambda t, st, data=None: dict(d, ticker=t, name=t)
dossier.build_sector = lambda st: {"name": "SECTOR", "built": "x", "sections": {"World": [{"v": nan}]}}
st = {"active": ["UUUU", "LEU"]}
idx = dossier.build_all(st)
for t in ("UUUU", "LEU", "SECTOR"):
    raw = open(os.path.join(dossier.PUB, f"{t}.json")).read()
    check("NaN" not in re.sub(r'"[^"]*"', '""', raw) and json.loads(raw, parse_constant=lambda c: 1 / 0), f"{t}: the page file reads the strict way")
check([x["ticker"] for x in idx] == ["UUUU", "LEU", "SECTOR"] and idx[0]["price"] == 6.33 and not st.get("page_problems"), "index lists every file with its snapshot price")
class Weird:
    def __str__(self): raise RuntimeError("cannot print")
dossier.build_one = lambda t, st, data=None: {"name": t, "built": "y", "sections": {"Snapshot": {"bad": Weird()}}}
st2 = {"active": ["CCJ"]}
dossier.build_all(st2)
check("dossier:CCJ" in (st2.get("page_problems") or {}), "a file that can't be written cleanly is recorded in page_problems")

# the page: the same files read in node with the page's own fix (when node is here)
node = shutil.which("node")
html = open(os.path.join("web", "app.html")).read()
m = re.search(r"JSON\.parse\(tx\.replace\((/.+?/g),\"\$1null\"\)\)", html)
check(m is not None and "delete window.FILES[V.t]" in html, "the page reads files as text, nulls stray NaN/Infinity, retries failed files")
if node and m:
    js = ("const fix=tx=>JSON.parse(tx.replace(" + m.group(1) + ",\"$1null\"));"
          "const t='{\"a\":NaN,\"b\":[1,-Infinity, NaN],\"c\":{\"d\":Infinity},\"e\":\"Infinity Natural Resources NaN\",\"f\":6.33}';"
          "let plain='ok';try{JSON.parse(t)}catch(e){plain='fails'};const o=fix(t);"
          "console.log(JSON.stringify({plain, a:o.a, b:o.b, d:o.c.d, e:o.e, f:o.f}))")
    out = json.loads(subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=30).stdout)
    check(out["plain"] == "fails" and out["a"] is None and out["b"] == [1, None, None] and out["d"] is None, f"node: a raw NaN file fails, the page's read fixes it {out}")
    check(out["e"] == "Infinity Natural Resources NaN" and out["f"] == 6.33, "node: text and real numbers survive")
print("ALL PASS" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
