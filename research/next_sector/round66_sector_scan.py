"""Round 66 (2026-11-29): the desk's crash-rebound tests on ten candidate sectors (see candidates.md for the results)."""
import math, numpy as np, pandas as pd
data = pd.read_pickle("/tmp/sect/data.pkl")
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from round66_sector_scan_data import SECTORS  # run round66_sector_scan_data.py first: it downloads /tmp/sect/data.pkl
spy = data["SPY"]["Close"]; COST = 0.2
def tstat(x):
    x = np.asarray(x, float)
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else 0.0
def run(tickers, cond, h, lag=1):
    rows = []
    for t in tickers:
        if t not in data: continue
        d = data[t]; c = d["Close"]; v = d["Volume"]; s = spy.reindex(c.index)
        r1, r5 = c.pct_change(), c.pct_change(5)
        hi20 = c.rolling(20).max().shift(1)
        sr1 = s.pct_change()
        ok = (c >= 3) & ((c * v).rolling(20).mean() >= 5e6)
        m = cond(dict(r1=r1, r5=r5, hi20=hi20, c=c, sr1=sr1)) & ok
        fwd = ((c.shift(-h - lag) / c.shift(-lag) - 1) - (s.shift(-h - lag) / s.shift(-lag) - 1)) * 100 - COST
        last = -10**9
        idx = c.index
        mm = m.to_numpy(); ff = fwd.to_numpy()
        for j in np.flatnonzero(mm & ~np.isnan(ff)):
            if j >= last + h:
                rows.append((idx[j], t, ff[j])); last = j
    df = pd.DataFrame(rows, columns=["date","t","x"])
    if df.empty: return None
    day = df.groupby("date").x.mean()
    out = {"trades": len(df), "days": len(day), "avg": day.mean(), "t": tstat(day)}
    for nm, a, b in (("08-18","2008-01-01","2018-12-31"),("19-26","2019-01-01","2099-01-01")):
        dd = day[(day.index >= a) & (day.index <= b)]
        out[nm] = (len(dd), dd.mean() if len(dd) else float("nan"), tstat(dd))
    return out
sharp = lambda f: f["r5"] <= -0.15
panic = lambda f: (f["sr1"] <= -0.02) & (f["r1"] <= -0.03) & (f["c"] / f["hi20"] - 1 <= -0.15)
deep = lambda f: f["r5"] <= -0.25
print(f"{'sector':32s} {'test':6s} {'days':>5s} {'avg%':>6s} {'t':>5s} | {'08-18 days/avg/t':>22s} | {'19-26 days/avg/t':>22s}")
res = {}
for name, tk in SECTORS.items():
    for lab, cond, h in (("sharp", sharp, 10), ("panic", panic, 5), ("deep", deep, 10)):
        o = run(tk, cond, h)
        if not o: 
            print(f"{name:32s} {lab:6s} none"); continue
        res[(name, lab)] = o
        a, b = o["08-18"], o["19-26"]
        print(f"{name:32s} {lab:6s} {o['days']:5d} {o['avg']:+6.2f} {o['t']:+5.1f} | {a[0]:5d} {a[1]:+6.2f} {a[2]:+5.1f}   | {b[0]:5d} {b[1]:+6.2f} {b[2]:+5.1f}")
# volatility, history depth and correlation with our basket (daily returns, 2019-2026)
def basket(tk, start="2019-01-01"):
    r = pd.concat([data[t]["Close"].pct_change() for t in tk if t in data], axis=1)
    return r[r.index >= start].mean(axis=1)
ours = basket(SECTORS["uranium_nuclear (ours)"])
print()
print(f"{'sector':32s} {'names w/ 2008 data':>18s} {'ann.vol 19-26':>14s} {'corr w/ ours':>13s} {'corr w/ SPY':>12s} {'basket 2019-26 x SPY':>20s}")
for name, tk in SECTORS.items():
    b = basket(tk)
    old = sum(1 for t in tk if t in data and data[t].index[0] <= pd.Timestamp("2008-06-30"))
    sp = spy.pct_change().reindex(b.index)
    grow = (1 + b.fillna(0)).prod() / (1 + sp.fillna(0)).prod()
    print(f"{name:32s} {old:>10d}/{len(tk):<7d} {b.std()*math.sqrt(252)*100:13.0f}% {b.corr(ours):13.2f} {b.corr(sp):12.2f} {grow:19.1f}x")
