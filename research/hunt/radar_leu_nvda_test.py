"""Radar test (unanswered-8fba214205): does an AI-chip rally day (NVDA +6%+, optionally S&P +2%+) lift LEU more
than CCJ/BWXT, and does it hold 5 sessions later?  Official daily prices only (officialdaily.load, Alpaca adjusted
ret). Prices only, no outside series, so load() is fine. Run after `python3 datarepo.py link ../swing-desk-data`.
Prints summary statistics only (no prices)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import numpy as np, pandas as pd, officialdaily as o

COST = 0.002
T = ['NVDA', 'SPY', 'LEU', 'CCJ', 'BWXT', 'URA']
r = o.load(T, '2016-01-01', '2026-12-31', 'ret').dropna(subset=['NVDA', 'SPY'])
lr = np.log1p(r)

def fwd(h, lag=1):  # compound return over sessions d+lag .. d+lag+h-1 (entry at close of d+lag-1)
    return np.expm1(lr[::-1].rolling(h).sum()[::-1].shift(-lag))

# 60-day beta to SPY known before the day (for day-0 residuals)
def resid(s):
    cov = r[s].rolling(60).cov(r.SPY).shift(1); var = r.SPY.rolling(60).var().shift(1)
    return r[s] - (cov / var) * r.SPY

trig = {'nvda6_spy2': (r.NVDA >= .06) & (r.SPY >= .02), 'nvda6': r.NVDA >= .06,
        'control_spy2_nvda<3': (r.SPY >= .02) & (r.NVDA < .03)}
halves = {'2016-20': ('2016', '2020'), '2021-26': ('2021', '2026')}

def st(x):
    x = x.dropna(); n = len(x)
    return f"{x.mean()*100:+.2f}% (n {n}, t {x.mean()/x.std(ddof=1)*np.sqrt(n):.1f})" if n > 2 else f"n {n}"

out = []
for tn, m in trig.items():
    for hn, (a, b) in halves.items():
        d = r.index[m & (r.index >= a) & (r.index <= b + '-12-31')]
        peers = r.loc[d, ['CCJ', 'BWXT']].mean(axis=1)
        line = [f"{tn} {hn}: days {len(d)}",
                f" day0 LEU-peers {st(r.loc[d,'LEU']-peers)}",
                f" day0 LEU beta-resid {st(resid('LEU')[d])} | CCJ {st(resid('CCJ')[d])} | BWXT {st(resid('BWXT')[d])}"]
        for h in (5, 10):
            f = fwd(h)
            line.append(f" next {h}d from day0 close: LEU-SPY-cost {st(f.loc[d,'LEU']-f.loc[d,'SPY']-COST)};"
                        f" LEU-peers {st(f.loc[d,'LEU']-f.loc[d,['CCJ','BWXT']].mean(axis=1))};"
                        f" CCJ-SPY {st(f.loc[d,'CCJ']-f.loc[d,'SPY'])}; BWXT-SPY {st(f.loc[d,'BWXT']-f.loc[d,'SPY'])}")
        out += line
# holding the field: LEU vs SPY over any 5 / 10 sessions, per half (non-overlapping, every 5th / 10th day)
for h in (5, 10):
    f = fwd(h, lag=1)
    for hn, (a, b) in halves.items():
        for s_ in ('LEU', 'CCJ', 'BWXT'):
            x = (f[s_] - f.SPY)[a:b + '-12-31'].iloc[::h]
            out.append(f"hold {s_}-SPY any {h}d {hn}: {st(x)}")
print("\n".join(out))
