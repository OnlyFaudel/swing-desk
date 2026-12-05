"""Round 145 (Explorer, social_web beat, 2026-12-05): days like Fri Dec 4 2026.

Dec 4 2026: our 15 core names fell 6.1% on average while the S&P fell 1.5% and the
Nasdaq-100 fund 2.6% (an AI-trade selloff, no company news). Question: after a
tech-led down day on which the nuclear basket falls much more than the S&P, does
the basket bounce, keep falling, or do nothing over the next 5/10/20 sessions?

Official daily prices only (officialdaily, 2016 on). Basket = equal-weight mean of
the core names that traded that day. Excess = basket minus SPY, compounded from the
NEXT session's close-to-close return (no look-ahead: the signal is known at the
close of day 0, entry at that close, 0.2% round-trip cost taken off).
Events closer than the horizon to the previous event are dropped (clustered by time).
Variants: 2 thresholds x 3 horizons = 6.
"""
import json
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
import pandas as pd
import officialdaily as od

CORE = ['CCJ', 'NXE', 'UEC', 'DNN', 'UUUU', 'LEU', 'BWXT', 'CEG', 'VST', 'TLN',
        'OKLO', 'SMR', 'NNE', 'LTBR', 'ASPI']
COST = 0.002

d = od.load(CORE + ['SPY', 'QQQ'], '2016-01-01', '2026-12-05', 'ret')
if d.abs().max().max() > 1.5:
    d = d / 100.0
basket = d[CORE].mean(axis=1)
spy, qqq = d['SPY'], d['QQQ']
ex = basket - spy
out = {'dec4_2026': {'basket': round(float(basket.iloc[-1]) * 100, 2), 'spy': round(float(spy.iloc[-1]) * 100, 2),
                     'qqq': round(float(qqq.iloc[-1]) * 100, 2),
                     'rank_worst_excess': int((ex <= ex.iloc[-1]).sum()), 'days': int(len(ex))}, 'variants': []}


def fwd(series, i, h):
    seg = series.iloc[i + 1:i + 1 + h]
    return float((1 + seg).prod() - 1) if len(seg) == h else None


def stats(xs):
    xs = np.array(xs)
    if len(xs) < 2:
        return {'n': int(len(xs))}
    return {'n': int(len(xs)), 'mean_pct': round(xs.mean() * 100, 2), 'median_pct': round(float(np.median(xs)) * 100, 2),
            'up_share': round(float((xs > 0).mean()), 2), 't': round(xs.mean() / (xs.std(ddof=1) / np.sqrt(len(xs))), 2)}


for thr in (-0.03, -0.04):
    sig = (ex <= thr) & (qqq <= -0.02)
    idx = [i for i in range(len(d)) if sig.iloc[i]]
    for h in (5, 10, 20):
        rows, last = [], -10 ** 9
        for i in idx:
            if i - last < h:
                continue
            b, s = fwd(basket, i, h), fwd(spy, i, h)
            if b is None:
                continue
            rows.append((d.index[i], b - s - COST))
            last = i
        era1 = [x for dt, x in rows if str(dt)[:4] <= '2020']
        era2 = [x for dt, x in rows if str(dt)[:4] >= '2021']
        # baseline: every non-overlapping h-session window
        base = [fwd(basket, i, h) - fwd(spy, i, h) for i in range(0, len(d) - h - 1, h)]
        out['variants'].append({'basket_minus_spy_max': thr, 'qqq_max': -0.02, 'horizon': h,
                                'all': stats([x for _, x in rows]), '2016_20': stats(era1), '2021_26': stats(era2),
                                'baseline_mean_pct': round(float(np.mean(base)) * 100, 2),
                                'dates': [str(dt)[:10] for dt, _ in rows]})

json.dump(out, open('research/round145_ai_selloff_days.json', 'w'), indent=1)
print(json.dumps(out['dec4_2026']))
for v in out['variants']:
    print(v['basket_minus_spy_max'], v['horizon'], 'all', v['all'], '| 16-20', v['2016_20'], '| 21-26', v['2021_26'], '| base', v['baseline_mean_pct'])
print(out['variants'][0]['dates'])
