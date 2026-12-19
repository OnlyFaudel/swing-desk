"""Round 176 (Explorer run 55, beat critical_minerals): do China rare-earth export-control steps and the
US DoD-MP deal move UUUU (Energy Fuels, uranium + rare earths) beyond the uranium field (URA)?
Official daily prices (officialdaily.load, ret), 2025-01-02..latest. 6 dated events, day 0 and next 5 sessions,
UUUU and MP vs URA = 4 variants, plus a regression of UUUU on URA and MP. Event dates from public sources
(Thomson Reuters ONESOURCE Nov 9 2026; S&P Global Nov 9 2026; Regfollower Nov 10 2026; 2025 dates as reported).
Only 2025-26 (China's controls start Apr 2025), so no 2016-20 half: context, not a rule."""
import sys, numpy as np
sys.path.insert(0, '.')
import officialdaily as o

EVENTS = {'2025-04-04': 'China Ann.18 (licences on 7 medium/heavy REEs)', '2025-07-10': 'DoD-MP Materials deal',
          '2025-10-09': 'China Ann.55-62 (expanded controls)', '2025-10-30': 'Trump-Xi truce (1-yr suspension)',
          '2025-11-07': 'suspension formalized', '2026-11-09': 'suspension extended to Jan 10 2027'}
r = o.load(['UUUU', 'URA', 'MP', 'SPY'], '2025-01-01', '2026-12-31', 'ret').dropna()
for d, name in EVENTS.items():
    i = r.index.searchsorted(np.datetime64(d)); row = r.iloc[i]; nxt = r.iloc[i + 1:i + 6]
    ex = lambda c: ((1 + nxt[c]).prod() - (1 + nxt['URA']).prod()) * 100
    print(f"{d} {name}: day0 vs URA UUUU {(row.UUUU-row.URA)*100:+.1f} MP {(row.MP-row.URA)*100:+.1f}; "
          f"next5 UUUU {ex('UUUU'):+.1f} MP {ex('MP'):+.1f}")
d = (r.UUUU - r.URA) * 100
print('sd UUUU-URA daily %.1f, 5-day %.1f' % (d.std(), d.rolling(5).sum().std()))
X = np.c_[np.ones(len(r)), r.URA, r.MP]
print('UUUU = a + b*URA + c*MP:', np.linalg.lstsq(X, r.UUUU, rcond=None)[0].round(2))
for y in ['2025', '2026']:
    z = r.loc[y]; print(y, 'corr(UUUU,MP) %.2f corr(UUUU,URA) %.2f' % (z.UUUU.corr(z.MP), z.UUUU.corr(z.URA)))
