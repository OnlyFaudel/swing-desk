"""Hedges on the bench (hedgebench.py): benched once with starting numbers on official data, worst-day results logged on
paper, quarterly re-test on new data only, attempts counted, a pass goes to the Hunter."""
import os, sys, json, tempfile, datetime as dt
from zoneinfo import ZoneInfo
sys.path.insert(0, os.getcwd())
import numpy as np, pandas as pd
import officialdaily as O, hedgebench as H, bench, trialbox
ET = ZoneInfo("America/New_York")
tmp = tempfile.mkdtemp()
O.OUT = os.path.join(tmp, "daily"); O.PROG = os.path.join(O.OUT, "_progress.json")
os.makedirs(O.OUT); json.dump({"_complete": True}, open(O.PROG, "w"))
bench.PATH = os.path.join(tmp, "bench.json"); bench.LEDGER = os.path.join(tmp, "ledger.json")
trialbox.LEDGER = bench.LEDGER
json.dump({"strategies": {"safety_nets": {"trials": 139}}}, open(bench.LEDGER, "w"))
H.STATE = os.path.join(tmp, "hedge_bench.json")
rng = np.random.default_rng(1)
days = pd.bdate_range("2016-01-04", "2019-06-28")
basket = rng.normal(0.0005, 0.03, len(days))
rows = []
for i, d in enumerate(days):
    for t in H.CORE:
        rows.append((t, d, basket[i] + rng.normal(0, 0.005)))
    hed = {"SH": -0.5 * basket[i] + rng.normal(0, 0.003), "PSQ": -0.4 * basket[i] + rng.normal(0, 0.004),
           "VIXY": -1.5 * basket[i] - 0.002 + rng.normal(0, 0.01), "TLT": rng.normal(0.0002, 0.008), "IEF": rng.normal(0.0001, 0.004),
           "UUP": rng.normal(0, 0.003), "BIL": 0.00008, "DBMF": rng.normal(0.0002, 0.006), "KMLM": rng.normal(0.0002, 0.007)}
    for t, v in hed.items():
        rows.append((t, d, v))
df = pd.DataFrame(rows, columns=["t", "date", "ret"])
df["date"] = df["date"].dt.strftime("%Y-%m-%d")
for c in ("open", "high", "low", "close"):
    df[c] = 10.0
df["volume"] = 100; df["ron"] = 0.0
for (y, m), g in df.groupby([df.date.str[:4].astype(int), df.date.str[5:7].astype(int)]):
    O._write(y, m, g[O.COLS])
posts, hunts = [], []
bench_day = dt.date(2018, 11, 30)
# not before 6:40 PM
assert H.tick({"flags": {}}, bench_day, dt.datetime(2018, 11, 30, 17, 0, tzinfo=ET)) is None
st = {"flags": {}}
out = H.tick(st, bench_day, dt.datetime(2018, 11, 30, 18, 45, tzinfo=ET), posts.append, lambda *a: hunts.append(a))
assert out["benched"] and len(out["benched"]) == 9, out
B = json.load(open(bench.PATH))
sh = B["items"][out["benched"]["SH"]]
assert sh["status"] == "bench" and sh["spec"]["family"] == "safety_nets" and sh["spec"]["baseline"]["all"]["avg_on_worst_pct"] > 0, sh["spec"]["baseline"]["all"]
assert sh["spec"]["baseline"]["2016-20"] and posts and "Hedges on the bench" in posts[0]
d = json.load(open(H.STATE)); assert d["last_day"] == "2018-11-30" and d["threshold"] < 0
# once a day; benching only once
assert H.tick(st, bench_day, dt.datetime(2018, 11, 30, 19, 0, tzinfo=ET)) is None
assert H.bench_them(st, bench_day) is None
# the next evenings log worst days on paper
n = H.daily(st, dt.date(2019, 2, 28))
B = json.load(open(bench.PATH))
assert n > 0 and len(B["items"][out["benched"]["SH"]]["paper"]) > 0, n
# quarterly: not on a non-quarter month, nor on a day that isn't the first trading day, nor with <60 new days
assert H.quarterly(st, dt.date(2019, 2, 1)) is None
assert H.quarterly(st, dt.date(2019, 3, 5)) is None
res = H.quarterly(st, dt.date(2019, 3, 1), posts.append, lambda *a: hunts.append(a))
assert res is not None and len(json.load(open(H.STATE))["retests"]) == 1  # 62 new trading days by Mar 1 2019
hunts.clear()
res = H.quarterly(st, dt.date(2019, 6, 3), posts.append, lambda *a: hunts.append(a))
assert res and set(res) == set(H.HEDGES), res
L = json.load(open(bench.LEDGER))
assert L["strategies"]["bench_returns"]["trials"] >= 9, L["strategies"].get("bench_returns")
# synthetic SH: rises on worst days, big t -> passes; BIL/UUP don't
assert res["SH"]["passed"] and not res["UUP"]["passed"] and not res["BIL"]["passed"], {h: (r["passed"], r["t_on_worst"], r["avg_on_worst_pct"]) for h, r in res.items()}
assert hunts and hunts[0][0] == "bench_recheck" and "SH" in hunts[0][2]
assert H.quarterly(st, dt.date(2019, 6, 3)) is None, "once per quarter"
print("t31 hedgebench: all passed;", {h: r["passed"] for h, r in res.items()})
