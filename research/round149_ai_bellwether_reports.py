"""Round 149 (Explorer, datacenter_buildout beat, 2026-12-05): Oracle and Broadcom report days.

Broadcom reports Wed Dec 9 2026 after the close and Oracle reports in the same
fortnight; the Dec 4 sell-off showed our names trade with the AI build-out.
Question: on the session the market reacts to an Oracle or Broadcom report, does
the nuclear/power basket move with the reporter, and is there anything to do at
that close (next 5 / 10 sessions, basket minus S&P)?

Official daily prices only (officialdaily, 2016 on). No official earnings-date file
exists on the desk, so the reaction session is INFERRED from prices: in each report
window (Oracle: days 5-28 of Mar/Jun/Sep/Dec; Broadcom: day 25 of the month before
to day 16 of Mar/Jun/Sep/Dec) the session with the largest |stock minus S&P| move
among sessions with volume >= 1.3x its 20-day average. A heuristic, not a calendar.
Signal known at the close of the reaction session, entry at that close, 0.2% cost.
Variants: 2 directions (reporter +3% / -3% vs S&P) x 2 horizons = 4, both reporters pooled.
"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np, pandas as pd
import officialdaily as od

CORE = ['CCJ','NXE','UEC','DNN','UUUU','LEU','BWXT','CEG','VST','TLN','OKLO','SMR','NNE','LTBR','ASPI']
POWER = ['CEG','VST','TLN']
COST = 0.002
REP = ['ORCL','AVGO']
r = od.load(CORE+['SPY']+REP, '2016-01-01', '2026-12-05', 'ret')
if r.abs().max().max() > 1.5: r = r/100.0
r = r[r['SPY'].notna()]                      # drop holiday rows the macro series add
v = od.load(REP, '2016-01-01', '2026-12-05', 'volume').reindex(r.index)
vr = v / v.rolling(20).mean().shift(1)
basket = r[CORE].mean(axis=1); power = r[POWER].mean(axis=1); spy = r['SPY']
bx = basket - spy; px = power - spy

def fwd(s, i, h):
    seg = s.iloc[i+1:i+1+h]
    return np.nan if len(seg) < h else float((1+seg).prod()-1)

rows = []
for t in REP:
    if t not in r or r[t].notna().sum() < 500: print('missing', t); continue
    ex = r[t] - spy
    for y in range(2016, 2027):
        for m in (3, 6, 9, 12):
            if t == 'ORCL':
                a, b = pd.Timestamp(y, m, 5), pd.Timestamp(y, m, 28)
            else:
                a, b = pd.Timestamp(y, m, 1) - pd.Timedelta(days=5), pd.Timestamp(y, m, 16)
            w = ex[(ex.index >= a) & (ex.index <= b) & (vr[t] >= 1.3)]
            if w.empty: continue
            d = w.abs().idxmax(); i = r.index.get_loc(d)
            rows.append(dict(date=str(d.date()), rep=t, rep_x=float(ex[d]), bx0=float(bx[d]), px0=float(px[d]),
                             b5=fwd(basket, i, 5)-fwd(spy, i, 5)-COST, b10=fwd(basket, i, 10)-fwd(spy, i, 10)-COST))
E_ = pd.DataFrame(rows).sort_values('date').reset_index(drop=True)
E_['era'] = np.where(E_.date < '2021', '2016-20', '2021-26')
def st(x):
    x = x.dropna(); n = len(x)
    if n < 2: return dict(n=n)
    return dict(n=n, mean=round(x.mean()*100, 2), median=round(x.median()*100, 2), t=round(x.mean()/x.std(ddof=1)*np.sqrt(n), 2), up=round((x > 0).mean()*100))
out = {'events': len(E_), 'same_day': {}, 'after': {}}
for era in ('2016-20', '2021-26', '2024-26'):
    e = E_[E_.date >= '2024'] if era == '2024-26' else E_[E_.era == era]
    out['same_day'][era] = dict(n=len(e), corr_basket=round(e.rep_x.corr(e.bx0), 2), corr_power=round(e.rep_x.corr(e.px0), 2),
        basket_when_rep_down3=st(e[e.rep_x <= -.03].bx0), basket_when_rep_up3=st(e[e.rep_x >= .03].bx0))
    for nm, sel in (('rep_up3', e.rep_x >= .03), ('rep_down3', e.rep_x <= -.03)):
        for h in ('b5', 'b10'):
            out['after'][f'{era} {nm} {h}'] = st(e[sel][h])
out['last_8'] = E_.tail(8).round(4).to_dict('records')
out['dec_reports'] = E_[E_.date.str[5:7].isin(['12'])].tail(6).round(4).to_dict('records')
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'round149_ai_bellwether_reports.json'), 'w'), indent=1)
print(json.dumps(out, indent=1))

# ---- checks added the same run: any-day baseline, one event per fortnight, and Nvidia as the independent sample ----
def anyday(h, a, b):
    idx = [i for i in range(len(r)-h-1) if a <= str(r.index[i].date()) < b]
    x = pd.Series([fwd(basket, i, h)-fwd(spy, i, h)-COST for i in idx[::h]])
    return st(x)
chk = {'baseline': {f'{a[:4]}-{b[:4]} any day {h}': anyday(h, a, b) for a, b in (('2016', '2021'), ('2021', '2027'), ('2024', '2027')) for h in (5, 10)}}
up = E_[E_.rep_x >= .03].copy(); up['d'] = pd.to_datetime(up.date)
keep = []; last = None
for _, row in up.iterrows():                      # Oracle and Broadcom report days apart: keep the first of each fortnight
    if last is None or (row.d - last).days > 16: keep.append(row); last = row.d
U = pd.DataFrame(keep)
chk['first_of_fortnight'] = {f'{era} {h}': st(U[(U.date >= a) & (U.date < b)][h]) for era, a, b in (('2016-20', '2016', '2021'), ('2021-26', '2021', '2027'), ('2024-26', '2024', '2027')) for h in ('b5', 'b10')}
nv = od.load(['NVDA'], '2016-01-01', '2026-12-05', 'ret').reindex(r.index)['NVDA']
if nv.abs().max() > 1.5: nv = nv/100.0
nvv = od.load(['NVDA'], '2016-01-01', '2026-12-05', 'volume').reindex(r.index)['NVDA']; nvr = nvv/nvv.rolling(20).mean().shift(1)
nx = nv - spy; nrows = []
for y in range(2016, 2027):
    for m in (2, 5, 8, 11):
        w = nx[(nx.index >= pd.Timestamp(y, m, 12)) & (nx.index <= pd.Timestamp(y, m, 28) + pd.Timedelta(days=3)) & (nvr >= 1.3)]
        if w.empty: continue
        d = w.abs().idxmax(); i = r.index.get_loc(d)
        nrows.append(dict(date=str(d.date()), rep_x=float(nx[d]), b5=fwd(basket, i, 5)-fwd(spy, i, 5)-COST, b10=fwd(basket, i, 10)-fwd(spy, i, 10)-COST))
N = pd.DataFrame(nrows)
chk['nvidia'] = {f'{era} {nm} {h}': st(N[(N.date >= a) & (N.date < b) & sel][h]) for era, a, b in (('2016-20', '2016', '2021'), ('2021-26', '2021', '2027'), ('2024-26', '2024', '2027'))
                 for nm, sel in (('up3', N.rep_x >= .03), ('down3', N.rep_x <= -.03)) for h in ('b5', 'b10')}
chk['up_events_2024_26'] = E_[(E_.rep_x >= .03) & (E_.date >= '2024')][['date', 'rep', 'rep_x', 'bx0', 'b5', 'b10']].round(3).to_dict('records')
out['checks'] = chk
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'round149_ai_bellwether_reports.json'), 'w'), indent=1)
for k, v in chk.items():
    print(k)
    for kk in (v if isinstance(v, dict) else []): print('  ', kk, json.dumps(v[kk]))
    if isinstance(v, list):
        for x in v: print('  ', json.dumps(x))
