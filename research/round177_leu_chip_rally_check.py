"""Round 177 (Night Shift, Dec 19 2026): independent check of the Hunter's radar test (radar_leu_nvda_test.py).
Question (Radar, Dec 18): does a broad AI-chip rally day lift LEU more than CCJ/BWXT, and does it hold 5 sessions?
Different design from the Hunter's: trigger on the chip FUND (SMH +4% and SPY +2%) instead of one stock, peers
include the uranium fund URA, forward returns beta-adjusted (60-day beta to SPY known before the day), triggers
de-overlapped (a trigger within 5 sessions of the previous one is dropped), and every number is set against a
control (SPY +2% days with SMH under +2%) so a give-back that also follows plain market days is not called AI.
Official daily prices only (officialdaily.load ret), 2016-20 and 2021-26 (no official source before 2016).
Entry at the trigger-day close; 0.2% round-trip cost on the tradeable cells. Prints statistics only, no prices."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd, officialdaily as o

COST = 0.002
T = ['SMH', 'NVDA', 'SPY', 'LEU', 'CCJ', 'BWXT', 'URA']
r = o.load(T, '2016-01-01', '2026-12-31', 'ret').dropna(subset=['SMH', 'SPY'])
lr = np.log1p(r.fillna(0))

def fwd(h):  # sessions d+1..d+h, entry at the close of d
    return np.expm1(lr[::-1].rolling(h).sum()[::-1].shift(-1))

beta = {s: (r[s].rolling(60).cov(r.SPY) / r.SPY.rolling(60).var()).shift(1) for s in ['LEU', 'CCJ', 'BWXT', 'URA']}

def dedupe(mask, gap=5):
    keep, last = [], -99
    for i, m in enumerate(mask.values):
        if m and i - last > gap:
            keep.append(r.index[i]); last = i
    return pd.DatetimeIndex(keep)

def st(x):
    x = pd.Series(x).dropna(); n = len(x)
    if n < 3: return f"n {n}"
    return f"{x.mean()*100:+.2f}% (n {n}, t {x.mean()/x.std(ddof=1)*np.sqrt(n):.1f}, up {100*(x>0).mean():.0f}%)"

trig = {'chip_rally SMH+4 SPY+2': (r.SMH >= .04) & (r.SPY >= .02),
        'control SPY+2 SMH<2': (r.SPY >= .02) & (r.SMH < .02),
        'chip_rally_loose SMH+3 SPY+1.5': (r.SMH >= .03) & (r.SPY >= .015)}
halves = {'2016-20': ('2016-01-01', '2020-12-31'), '2021-26': ('2021-01-01', '2026-12-31')}
f5, f10 = fwd(5), fwd(10)
for tn, m in trig.items():
    for hn, (a, b) in halves.items():
        d = dedupe(m & (r.index >= a) & (r.index <= b))
        peers = r.loc[d, ['CCJ', 'BWXT', 'URA']].mean(axis=1)
        print(f"{tn} {hn}: days {len(d)}")
        print(f"  day0 LEU-peers(CCJ,BWXT,URA) {st(r.loc[d,'LEU']-peers)}; LEU beta-resid {st(r.loc[d,'LEU']-beta['LEU'][d]*r.loc[d,'SPY'])}")
        for h, f in ((5, f5), (10, f10)):
            ex = f.loc[d, 'LEU'] - beta['LEU'][d] * f.loc[d, 'SPY']
            pf = f.loc[d, ['CCJ', 'BWXT', 'URA']].mean(axis=1)
            print(f"  next {h}d: LEU beta-adj {st(ex)}; LEU-peers {st(f.loc[d,'LEU']-pf)}; LEU raw-cost {st(f.loc[d,'LEU']-COST)}")
# holding the field: LEU raw over any 5/10 sessions, non-overlapping
for h, f in ((5, f5), (10, f10)):
    for hn, (a, b) in halves.items():
        x = f.LEU[a:b].iloc[::h]; ex = (f.LEU - beta['LEU'] * f.SPY)[a:b].iloc[::h]
        print(f"hold LEU any {h}d {hn}: raw {st(x)}; beta-adj {st(ex)}")
print("latest chip-rally days:", [str(x.date()) for x in r.index[trig['chip_rally SMH+4 SPY+2']][-4:]])
