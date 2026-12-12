"""Night Shift round 162: independent check of the Hunter's answer to the Radar question (unanswered-f189c71945):
does a uranium-peer-led drop predict CCJ/NXE/DNN, separately from macro-led days?
Different design from research/hunt_peer_earnings_drop.py: no earnings calendar at all (it may miss dates). A 'peer-led'
day is one where a single miner (CCJ, NXE, DNN, UEC, UUUU) falls 7%+ AND at least 4 points worse than the other four's
average, while the other four still fall 2%+ (they followed it down). Macro split: S&P down 1%+ that day or not.
Targets CCJ/NXE/DNN minus the leader, entry at that close (known then), exits 1, 5 and 10 sessions later, excess vs SPY,
0.2% round-trip cost, targets averaged per day (one observation per day). Halves 2016-20 / 2021-26. Official daily prices
(officialdaily, Alpaca). Family peer_earnings_sympathy: 3 variants (the three holding periods)."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, '.')
import officialdaily as o

M = ['CCJ', 'NXE', 'DNN', 'UEC', 'UUUU']; T = ['CCJ', 'NXE', 'DNN']
R = o.load(M + ['SPY'], '2016-01-01', '2026-12-31', 'ret').sort_index()
C = (1 + R.fillna(0)).cumprod()
def fwd(h): return (C.shift(-h) / C - 1).sub(C['SPY'].shift(-h) / C['SPY'] - 1, axis=0) - 0.002

rows = []
for k, d in enumerate(R.index):
    r = R.iloc[k]
    for t in M:
        others = r[[x for x in M if x != t]].dropna()
        if pd.isna(r[t]) or len(others) < 3: continue
        if r[t] <= -0.07 and r[t] <= others.mean() - 0.04 and others.mean() <= -0.02:
            rows.append(dict(d=d, k=k, lead=t, lead_ret=r[t], others=others.mean(), spy=r['SPY']))
E_ = pd.DataFrame(rows).sort_values('lead_ret').drop_duplicates('d').sort_values('d')
basket = R[M].mean(axis=1)
ctrl_k = [k for k in range(len(R)) if basket.iloc[k] <= -0.03 and R.index[k] not in set(E_.d)]

def stat(y):
    y = y.dropna()
    if len(y) < 3: return f"{y.mean()*100 if len(y) else float('nan'):+.2f}% n{len(y)}"
    return f"{y.mean()*100:+.2f}% n{len(y)} t{y.mean()/y.std(ddof=1)*np.sqrt(len(y)):+.2f} hit{(y>0).mean()*100:.0f}%"

for h in (1, 5, 10):
    F = fwd(h)
    E_[f'f{h}'] = [F[[x for x in T if x != l]].iloc[k].mean() for k, l in zip(E_.k, E_.lead)]
    ctrl = pd.Series([F[T].iloc[k].mean() for k in ctrl_k], index=R.index[ctrl_k])
    for lab, df in (('peer-led, all', E_), ('peer-led, S&P not down 1%', E_[E_.spy > -0.01]),
                    ('peer-led, S&P down 1%+', E_[E_.spy <= -0.01])):
        out = [stat(df[(df.d >= a) & (df.d < b)][f'f{h}']) for a, b in (('2016', '2021'), ('2021', '2027'))]
        print(f"H{h:<2} {lab:28s} | 2016-20 {out[0]:32s} | 2021-26 {out[1]}")
    out = [stat(ctrl[(ctrl.index >= a) & (ctrl.index < b)]) for a, b in (('2016', '2021'), ('2021', '2027'))]
    print(f"H{h:<2} {'control: miners -3%, no lead':28s} | 2016-20 {out[0]:32s} | 2021-26 {out[1]}")
print(E_.groupby('lead').size().to_dict())
print(E_[E_.lead == 'UEC'].assign(d=E_.d.dt.date)[['d', 'lead_ret', 'others', 'spy', 'f1', 'f5', 'f10']].round(4).to_string(index=False))
