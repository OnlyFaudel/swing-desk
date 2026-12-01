"""Hunter check (Dec 1 2026, thin_card-64d738c98b): how many sessions pass between an insider's trade date (what the
insider cards date events by) and the Form 4 filing date (the earliest day the market could know). Official data only:
memory/insider_trades.json (SEC Form 4, last 400 days) and officialdaily for the trading calendar and the move the
card credits to days nobody could see yet. No rule is tested (no trials)."""
import json, sys, collections
import numpy as np
sys.path.insert(0, '.')
import officialdaily

doc = json.load(open('memory/insider_trades.json'))
rows = []
for t, rs in doc['trades'].items():
    for r in rs:
        if r['code'] == 'P' or (r['code'] == 'S' and not r.get('plan_10b5_1')):
            rows.append((t, r['date'], r['filed'], r['code'], r.get('value_usd') or 0))
ev = sorted({(t, d, f, c) for t, d, f, c, v in rows})
tick = sorted({e[0] for e in ev})
px = officialdaily.load(tick, '2025-06-01', '2026-12-01', 'close')
days = px.index
def sess(d):
    return int(np.searchsorted(days.values, np.datetime64(d)))
lag = collections.Counter(); gap = []
for t, d, f, c in ev:
    i, j = sess(d), sess(f)
    lag[min(j - i, 6)] += 1
    if j > i and j < len(days) and t in px:
        c0 = px[t]
        a, b = c0.iloc[i - 1] if i > 0 else np.nan, c0.iloc[j - 1]
        gap.append((t, d, f, c, round((b / a - 1) * 100, 2)))
print('events (P buys and non-plan sales, one per stock/trade date/filing date):', len(ev))
print('sessions from trade date to filing date:', dict(sorted(lag.items())), '(6 = 6 or more)')
print('share filed on a later session than the trade:', round(sum(v for k, v in lag.items() if k > 0) / len(ev), 2))
g = np.array([x[4] for x in gap])
print('move from the close before the trade to the close before the filing day (the part the card books before anyone knew):',
      'n', len(g), 'mean %.2f' % g.mean(), 'median %.2f' % np.median(g), 'mean |move| %.2f' % np.abs(g).mean())
for x in sorted(gap, key=lambda x: -abs(x[4]))[:6]: print('  ', x)
