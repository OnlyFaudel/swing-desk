import json, os, sys, math, glob
sys.path.insert(0, os.getcwd())
import numpy as np, officialdaily as od
files = sorted(glob.glob('data/options_summary/*.json'))
days = [os.path.basename(f)[:10] for f in files]
ret = od.load(None, '2026-09-01', '2026-12-19', 'ret')
idx = [str(d)[:10] for d in ret.index]
rows = []
for f, d in zip(files, days):
    if d not in idx: continue
    i = idx.index(d)
    if i + 1 >= len(idx): continue
    nxt = idx[i + 1]
    s = json.load(open(f))
    for t, v in s.items():
        if t not in ret.columns: continue
        iv = (v.get('atm_iv') or [[None, None]])[0][1]
        r1 = ret[t].iloc[i + 1]
        past = ret[t].iloc[max(0, i - 19):i + 1].dropna()
        if iv is None or np.isnan(r1) or len(past) < 15: continue
        pv, cv = v.get('put_volume') or 0, v.get('call_volume') or 0
        rows.append(dict(day=d, t=t, nxt=abs(r1), r1=r1, iv1=iv / math.sqrt(252), rv=past.std(),
                         pcr=pv / cv if cv else None))
print('obs', len(rows), 'days', len({r['day'] for r in rows}), 'tickers', len({r['t'] for r in rows}))
# 1) does IV beat trailing realized in predicting next |move|? per day: cross-sectional rank corr; and abs error
def spearman(a, b):
    a, b = np.argsort(np.argsort(a)), np.argsort(np.argsort(b)); return np.corrcoef(a, b)[0, 1]
by = {}
for r in rows: by.setdefault(r['day'], []).append(r)
d_err, c_iv, c_rv, pc = [], [], [], []
for d, rs in sorted(by.items()):
    if len(rs) < 8: continue
    n = np.array([x['nxt'] for x in rs]); iv = np.array([x['iv1'] for x in rs]); rv = np.array([x['rv'] for x in rs])
    k = math.sqrt(2 / math.pi)  # E|N(0,s)| = s*sqrt(2/pi)
    d_err.append(np.mean(np.abs(n - k * iv)) - np.mean(np.abs(n - k * rv)))
    c_iv.append(spearman(iv, n)); c_rv.append(spearman(rv, n))
    q = [x for x in rs if x['pcr'] is not None]
    if len(q) >= 8: pc.append(spearman(np.array([x['pcr'] for x in q]), -np.array([x['r1'] for x in q])))
def tstat(x): x = np.array(x); return x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))
print('days used', len(d_err))
print('abs error IV minus realized (neg = IV better): mean %.4f t %.2f' % (np.mean(d_err), tstat(d_err)))
print('rank corr with next |move|: IV %.3f (t %.2f), realized %.3f (t %.2f), IV-minus-realized t %.2f' % (np.mean(c_iv), tstat(c_iv), np.mean(c_rv), tstat(c_rv), tstat(np.array(c_iv) - np.array(c_rv))))
print('put/call volume vs next-day fall, rank corr %.3f t %.2f n %d' % (np.mean(pc), tstat(pc), len(pc)))
