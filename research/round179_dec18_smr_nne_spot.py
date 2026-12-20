"""Round 179 (Night Shift, Dec 20 2026 03:05 ET): the Radar's blind spot SMR +15.7% / NNE +14.2% on Fri Dec 18 2026
("cause not found"). Shape check on official Alpaca daily data: overnight gap vs the day, the high-beta tape, and the
residual after a speculative factor (equal-weight RGTI/IONQ/QBTS, betas fit Jun 1-Dec 17 2026). One day, n=1: context only,
no rule, 0 variants traded. Run: python3 datarepo.py link ../swing-desk-data && python3 research/round179_dec18_smr_nne_spot.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import officialdaily as od

OURS = ["SMR", "NNE", "OKLO", "LEU", "ASPI", "LTBR", "CCJ"]
r = od.load(None, "2026-06-01", "2026-12-18", "ret").dropna(axis=1, thresh=100)
ron = od.load(OURS + ["RGTI", "IONQ", "QBTS", "SPY"], "2026-12-18", "2026-12-18", "ron")
day = r.loc["2026-12-18"].dropna()
spec = r[["RGTI", "IONQ", "QBTS"]].mean(axis=1)
pre, sp = r.loc[:"2026-12-17"].fillna(0), spec.loc[:"2026-12-17"].fillna(0)
beta = pre.apply(lambda c: np.cov(c, sp)[0, 1] / sp.var())
resid = day - beta.reindex(day.index) * spec.loc["2026-12-18"]
print("Dec 18 top 25:", (day.sort_values().tail(25) * 100).round(1).to_dict())
print("speculative factor:", round(spec.loc["2026-12-18"] * 100, 1), "% ; overnight gaps:", (ron.iloc[0] * 100).round(1).to_dict())
hb = day.index[beta.reindex(day.index) > 0.6]
print(f"high-beta names (beta>0.6): {len(hb)}, median {day[hb].median()*100:.1f}% vs all {day.median()*100:.1f}%")
for t in OURS:
    print(t, f"ret {day.get(t, np.nan)*100:.1f}%  beta {beta.get(t, np.nan):.2f}  residual {resid.get(t, np.nan)*100:.1f}%")
