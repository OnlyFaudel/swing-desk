"""Hunter test for unanswered-f189c71945 (Radar): does a uranium-peer earnings drop (reporter falls 5%+ on its
results reaction day AND the other miners fall 3%+ that day) predict CCJ/NXE/DNN over the next 5 sessions,
and is it different from miner drops of 3%+ on days with no miner results (macro/sector-led)?
Official prices only (officialdaily, Alpaca daily). Entry at the reaction-day close, exit 5 sessions later, excess
vs SPY, 0.2% round-trip cost. Targets on the same day averaged first (clustered by day). Halves 2016-20 / 2021-26.
Family: peer_earnings_sympathy (trial ledger N=6 before this run; this run adds 3 variants)."""
import json, numpy as np, pandas as pd, sys
sys.path.insert(0, '.')
import officialdaily as o

MINERS = ['CCJ', 'NXE', 'DNN', 'UEC', 'UUUU']
TARGETS = ['CCJ', 'NXE', 'DNN']
R = o.load(MINERS + ['SPY'], '2016-01-01', '2026-12-31', 'ret').sort_index()
idx = R.index
X = R[MINERS].sub(R['SPY'], axis=0)                         # daily excess vs SPY
C = (1 + R).cumprod()
F5 = (C.shift(-5) / C - 1).sub((C['SPY'].shift(-5) / C['SPY'] - 1), axis=0) - 0.002   # next-5 excess, after cost

# results days: the Hunter's sourced list + the bot's earnings calendar
ev = set()
for x in json.load(open('memory/hunted_events.json')):
    if x.get('type') == 'hunted_earnings' and x['ticker'] in MINERS: ev.add((x['ticker'], x['date']))
past = json.load(open('memory/earnings_dates.json'))['past']
for t in MINERS:
    for d in past.get(t, []): ev.add((t, d))
print('results days', len(ev))

rows, rep_days = [], set()
for t, d in sorted(ev):
    i = idx.searchsorted(pd.Timestamp(d))
    if i >= len(idx) - 6: continue
    # reaction day: the results day or the next session, whichever moved the reporter more vs SPY (known by that close)
    j = i if abs(X[t].iloc[i]) >= abs(X[t].iloc[min(i + 1, len(idx) - 1)]) else i + 1
    for k in (i - 1, i, i + 1, j): rep_days.add(k)
    peers = [p for p in MINERS if p != t]
    peer_day = R[peers].iloc[j].mean()
    tg = [p for p in TARGETS if p != t]
    rows.append(dict(d=idx[j], rep=t, rep_ret=R[t].iloc[j], peer_day=peer_day, spy=R['SPY'].iloc[j],
                     f5=F5[tg].iloc[j].mean()))
E = pd.DataFrame(rows).drop_duplicates('d')

# control: miner drops of 3%+ (equal-weight of the 5) on days with no miner results within a session
basket = R[MINERS].mean(axis=1)
ctrl = pd.DataFrame([dict(d=idx[k], peer_day=basket.iloc[k], spy=R['SPY'].iloc[k], f5=F5[TARGETS].iloc[k].mean())
                     for k in range(len(idx) - 6) if basket.iloc[k] <= -0.03 and k not in rep_days])

def report(lab, df):
    out = []
    for era, a, b in (('2016-20', '2016', '2021'), ('2021-26', '2021', '2027')):
        y = df[(df.d >= a) & (df.d < b)].f5.dropna()
        t = y.mean() / y.std(ddof=1) * np.sqrt(len(y)) if len(y) > 2 else float('nan')
        out.append(f"{era}: {y.mean()*100:+.2f}% n{len(y)} t{t:+.2f} hit{(y>0).mean()*100:.0f}%")
    print(f"{lab:58s} | " + ' | '.join(out))

trig = E[(E.rep_ret <= -0.05) & (E.peer_day <= -0.03)]
report('A results-led drop (reporter <=-5%, peers <=-3%)', trig)
report('B  same, S&P down less than 1% that day (not macro)', trig[trig.spy > -0.01])
report('C control: miners <=-3%, no miner results nearby', ctrl)
report('   control, S&P down 1%+ (macro-led)', ctrl[ctrl.spy <= -0.01])
report('   control, S&P not down 1% (sector-led)', ctrl[ctrl.spy > -0.01])
report('ref: every results reaction day (no condition)', E)
print(trig.assign(d=trig.d.dt.date).round(4).to_string(index=False))
