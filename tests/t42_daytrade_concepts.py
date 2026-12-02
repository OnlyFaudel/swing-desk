"""t42: day-trader concepts as exact rules (daytrade_concepts.py, Dec 1): each rule on hand-built 1-minute days (opening
range, sweep, fair value gap, break of structure, order block, yesterday's high), long only, costs, the am window, the
cache/update/evaluate loop with the family's luck bar, and speed on a full day."""
import datetime as dt
import gzip
import json
import os
import sys
import tempfile
import time

BIG = tempfile.mkdtemp()
os.environ["DESK_BIG"] = BIG
sys.path.insert(0, os.getcwd())
import numpy as np
import pandas as pd

fails = []


def check(cond, what):
    if not cond:
        fails.append(what)
        print("FAIL:", what)


import daytrade_concepts as D


def day(prices, start="09:30", vol=1000, day="2026-11-30", t="CCJ", pre=None):
    """1-minute bars from a list of (open, high, low, close) or closes; minutes from `start`."""
    rows = []
    t0 = dt.datetime.strptime(f"{day} {start}", "%Y-%m-%d %H:%M")
    for k, p in enumerate(prices):
        o, h, l, c = p if isinstance(p, tuple) else (p, p, p, p)
        ts = t0 + dt.timedelta(minutes=k)
        rows.append({"t": t, "ts": ts.strftime("%Y-%m-%d %H:%M:%S"), "open": o, "high": h, "low": l, "close": c,
                     "volume": vol if not isinstance(vol, list) else vol[k]})
    if pre:
        p0 = dt.datetime.strptime(f"{day} 08:00", "%Y-%m-%d %H:%M")
        for k, p in enumerate(pre):
            rows.append({"t": t, "ts": (p0 + dt.timedelta(minutes=k)).strftime("%Y-%m-%d %H:%M:%S"), "open": p, "high": p,
                         "low": p, "close": p, "volume": 100})
    return pd.DataFrame(rows)


cost = D.cost("CCJ")
check(abs(cost - (0.0003 + D.half_spread("CCJ"))) < 1e-12, "cost = fee + half the spread")

# opening range: up 9:30-9:35, break above 10.10 at 9:40, close 10.50
p = [(10.0, 10.0, 10.0, 10.0)] + [(10.0, 10.1, 9.95, 10.05)] * 4 + [(10.05, 10.08, 10.0, 10.06)] * 5 + [(10.1, 10.2, 10.1, 10.2)] + [10.3] * 379
res = D.stock_day(day(p), "CCJ", {})
check("or5|all" in res, f"or5 fires: {sorted(res)[:6]}")
exp = round((10.3 / 10.2 - 1 - 2 * cost) * 100, 3)
check(res.get("or5|all") == exp, f"or5: entry at the 10.20 close, out at 10.30: {res.get('or5|all')} vs {exp}")
check(res.get("or5|am") == exp, "or5 also in the morning window")
pdown = [(10.0, 10.0, 10.0, 10.0)] + [(10.0, 10.0, 9.8, 9.85)] * 9 + [10.2] * 380
check("or5|all" not in D.stock_day(day(pdown), "CCJ", {}), "a range that closed down: no long")

# sweep of yesterday's low 10.00 at 10:00, back above within 5 minutes, VWAP above: target VWAP
p = [10.5] * 30 + [(10.0, 10.0, 9.98, 9.99), (9.99, 10.0, 9.97, 9.99), (9.99, 10.03, 9.99, 10.02)] + [10.4] * 357
res = D.stock_day(day(p), "CCJ", {"y_low": 10.0})
v = res.get("sweep_prev_5|all")
check(v is not None and v > 0, f"sweep: bought the reclaim, hit the VWAP target: {v}")
check(res.get("sweep_prev_5|all") == res.get("sweep_prev_15|all"), "same signal with the 15-minute window")
pre = D.stock_day(day(p, pre=[10.6] * 30), "CCJ", {})
check(not any(k.startswith("sweep_prev") for k in pre), "no yesterday's low, no prev sweep")

# fair value gap on 1-minute candles: c1 high 10.00, c2 up, c3 low 10.05 at 9:40; back to 10.05 at 10:00; target 2R
p = [10.0] * 9 + [(9.98, 10.0, 9.95, 9.99), (10.0, 10.1, 10.0, 10.09), (10.06, 10.12, 10.05, 10.10)] + [10.15] * 8 + \
    [(10.1, 10.1, 10.05, 10.06)] + [10.3] * 369
res = D.stock_day(day(p), "CCJ", {})
v = res.get("fvg_1m_10|all")
entry, stop = 10.05, 10.0 * 0.9995
exp = round(((entry + 2 * (entry - stop)) / entry - 1 - 2 * cost) * 100, 3)
check(v == exp, f"fvg 1m: entry at the gap top, 2R target: {v} vs {exp}")

# yesterday's high on 2x the average minute's volume
vols = [1000] * 390
vols[20] = 5000
p = [10.4] * 20 + [(10.45, 10.6, 10.45, 10.6)] + [10.7] * 369
res = D.stock_day(day(p, vol=vols), "CCJ", {"y_high": 10.5, "adv20": 390000, "usual": 0.04})
check(res.get("yhl_2v|all") == round((10.7 / 10.6 - 1 - 2 * cost) * 100, 3), f"yhl 2v: {res.get('yhl_2v|all')}")
check("yhl_3v|all" in res and "yhl_2v|am" in res, "3x also (5000 >= 3000) and in the morning")
vols2 = [1000] * 390
res = D.stock_day(day(p, vol=vols2), "CCJ", {"y_high": 10.5, "adv20": 390000, "usual": 0.04})
check("yhl_2v|all" not in res, "no volume, no trade")

# the am window: a breakout at 11:30 counts for "all" only
p = [(10.0, 10.0, 10.0, 10.0)] + [(10.0, 10.1, 9.95, 10.05)] * 4 + [10.06] * 115 + [(10.1, 10.2, 10.1, 10.2)] + [10.3] * 269
res = D.stock_day(day(p), "CCJ", {})
check("or5|all" in res and "or5|am" not in res, "after 11:00: not in the morning version")

# order block and break of structure produce well-formed results on a noisy day
rng = np.random.default_rng(3)
walk = 20 * np.cumprod(1 + rng.normal(0, 0.0015, 390))
bars = [(float(walk[i - 1] if i else walk[0]), float(max(walk[i], walk[i - 1] if i else walk[0]) * 1.0007),
         float(min(walk[i], walk[i - 1] if i else walk[0]) * 0.9993), float(walk[i])) for i in range(390)]
t0 = time.time()
res = D.stock_day(day(bars), "AMD", {"y_high": 20.2, "y_low": 19.8, "adv20": 3.9e6, "usual": 0.03})
el = time.time() - t0
check(all(isinstance(v, float) for v in res.values()) and all(k.split("|")[0] in D.RULES for k in res), f"results well-formed: {res}")
check(el < 0.5, f"one stock-day in {el:.3f}s")

# update / evaluate: cache per day; the luck bar; a rule that wins in both halves passes
os.makedirs(os.path.join(BIG, "candles1", "2026"), exist_ok=True)
f = os.path.join(BIG, "candles1", "2026", "2026-11-30.csv.gz")
day([(10.0, 10.0, 10.0, 10.0)] + [(10.0, 10.1, 9.95, 10.05)] * 9 + [(10.1, 10.2, 10.1, 10.2)] + [10.3] * 379).to_csv(f, index=False, compression="gzip")
n = D.update(10, ctx_fn=lambda tickers, days: {})
check(n == 1 and os.path.exists(os.path.join(D.CACHE, "2026-11-30.json")), "update caches the day")
check(D.update(10, ctx_fn=lambda tickers, days: {}) == 0, "cached days are skipped")
cache = tempfile.mkdtemp()
rng = np.random.default_rng(5)
for k, d0 in enumerate(pd.bdate_range("2017-01-02", periods=260)):
    json.dump({"or5|all": {"CCJ": float(0.3 + rng.normal(0, 1))}, "or15|all": {"CCJ": float(rng.normal(0, 1))}},
              open(os.path.join(cache, f"{d0.date()}.json"), "w"))
out = os.path.join(tempfile.mkdtemp(), "dc.json")
doc = D.evaluate(cache, out)
check(doc["trials"] == 38 and doc["bar"] == 2.7, f"38 trials, bar 2.7: {doc['trials']} {doc['bar']}")
check(doc["variants"]["or5|all"]["status"] == "passes" and "or5|all" in doc["passes"], f"a real edge passes: {doc['variants']['or5|all']}")
check(doc["variants"]["or15|all"]["status"] == "tested", "noise is tested, not passed")
check(doc["variants"]["fvg_1m_10|all"]["status"] == "collecting", "no data: collecting")
check(doc["best"][0]["rule"] == "or5|all", "best listed first")
src = open("daytrade_concepts.py").read()
check("yfinance" not in src and "yfshim" not in src, "no Yahoo")
dsrc = open("daytrade.py").read()
check("daytrade_concepts.nightly(" in dsrc, "the nightly day-trading run also runs the concepts")
print("t42 OK" if not fails else f"t42 FAILED: {len(fails)}")
sys.exit(1 if fails else 0)
