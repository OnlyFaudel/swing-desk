"""Round 91 (Decision-makers, thread 3: political money and lobbying).
Question: what do CONGRESSIONAL decisions do to our stocks? Two event sets, both measured as an
equal-weight basket minus SPY, one observation per event (so returns are clustered by day by construction).
  A) Floor votes / bill texts on nuclear and power legislation (IRA 2022, Russian uranium ban, ADVANCE Act,
     OBBBA 2025, Ratepayer Protection Act 2026, BAAJA permitting bill 2026). For the Dec 1-3 2026 House BAAJA vote.
  B) Elections that flip control of a chamber (2010, 2014, 2018, 2026): both eras (2008-18 and 2019-26).
No look-ahead: 'start' = last close BEFORE the calendar day the news came out; 'end0' = first close certainly
AFTER it (next session when the vote time is unknown or after the close). d0 = start->end0; post windows start at end0,
so a trader could only have entered at end0. Cost: 0.2% round trip subtracted from the post windows.
Baskets (only names with a price on that day): reactor/fuel = CCJ UEC DNN UUUU LEU BWXT OKLO SMR NNE LTBR;
power = EXC (until CEG spin, Feb 2022) CEG VST NRG TLN.
"""
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
FUEL = ['CCJ', 'UEC', 'DNN', 'UUUU', 'LEU', 'BWXT', 'OKLO', 'SMR', 'NNE', 'LTBR']
POWER = ['EXC', 'CEG', 'VST', 'NRG', 'TLN']
px = yf.download(FUEL + POWER + ['SPY'], start='2008-01-01', auto_adjust=True, progress=False)['Close']
idx = px.index
COST = 0.002

# (calendar date of the news, first session whose close is surely after it, label, expected sign for nuclear)
VOTES = [
 ('2018-02-09', '2018-02-09', 'Budget Act signed pre-open: 45J nuclear PTC deadline extended', +1),
 ('2022-07-27', '2022-07-28', 'Manchin-Schumer IRA deal (after close): 45U nuclear PTC', +1),
 ('2022-08-07', '2022-08-08', 'Senate passes IRA (Sunday)', +1),
 ('2022-08-12', '2022-08-15', 'House passes IRA (Fri afternoon)', +1),
 ('2023-12-11', '2023-12-12', 'House passes Russian uranium import ban (evening)', +1),
 ('2024-04-30', '2024-05-01', 'Senate passes Russian uranium ban (unanimous consent)', +1),
 ('2024-06-18', '2024-06-19', 'Senate passes ADVANCE Act 88-2', +1),
 ('2025-05-12', '2025-05-13', 'Ways & Means OBBBA text cuts clean-power credits (evening)', -1),
 ('2025-05-22', '2025-05-22', 'House passes OBBBA (pre-open)', -1),
 ('2025-06-16', '2025-06-17', 'Senate Finance text keeps nuclear credits longer (evening)', +1),
 ('2025-07-01', '2025-07-01', 'Senate passes OBBBA (midday)', 0),
 ('2025-07-03', '2025-07-07', 'House passes OBBBA (after the half-day close)', 0),
 ('2026-09-16', '2026-09-17', 'House passes Ratepayer Protection Act 417-3 (data centers pay grid costs)', -1),
 ('2026-11-19', '2026-11-20', 'Senate passes BAAJA permitting bill 62-33', +1),
]
ELECTIONS = [
 ('2010-11-02', '2010-11-03', 'GOP wins the House'),
 ('2014-11-04', '2014-11-05', 'GOP wins the Senate'),
 ('2018-11-06', '2018-11-07', 'Democrats win the House'),
 ('2026-11-03', '2026-11-04', 'Democrats win House and Senate (also Texas/PA/OH governors)'),
]


def basket(names, a, b):
    r = []
    for t in names:
        if t == 'EXC' and idx[a] >= pd.Timestamp('2022-02-02'):
            continue
        s = px[t]
        if b >= len(idx) or not (np.isfinite(s.iloc[a]) and np.isfinite(s.iloc[b])):
            continue
        r.append(s.iloc[b] / s.iloc[a] - 1)
    if not r:
        return np.nan, 0
    return np.mean(r) - (px.SPY.iloc[b] / px.SPY.iloc[a] - 1), len(r)


def study(events, label):
    rows = []
    for ev in events:
        d, e0, lab = ev[0], ev[1], ev[2]
        start = idx.searchsorted(pd.Timestamp(d)) - 1
        end0 = idx.searchsorted(pd.Timestamp(e0))
        row = dict(date=d, event=lab[:62])
        for nm, names in (('fuel', FUEL), ('power', POWER)):
            v, n = basket(names, start, end0)
            row[nm + '_d0'] = v
            row[nm + '_n'] = n
            for h in (5, 20):
                v, _ = basket(names, end0, end0 + h)
                row[f'{nm}_p{h}'] = v - COST if np.isfinite(v) else np.nan
        rows.append(row)
    R = pd.DataFrame(rows).set_index(['date', 'event'])
    pct = [c for c in R.columns if not c.endswith('_n')]
    pd.set_option('display.width', 220)
    print(f'\n=== {label} (% vs SPY; p5/p20 after 0.2% cost, entry at end0 close) ===')
    print((R[pct] * 100).round(1).to_string())
    return R


def summ(R, cols, tag):
    for c in cols:
        x = R[c].dropna()
        if len(x) == 0:
            continue
        t = x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 and x.std() > 0 else np.nan
        print(f'  {tag:20s} {c:9s} n={len(x):2d} mean {x.mean()*100:+6.1f}% median {x.median()*100:+6.1f}% '
              f'up {int((x>0).sum())}/{len(x)} t {t:+.2f}')


V = study(VOTES, 'A) Congressional floor votes and bill texts')
V['sign'] = [e[3] for e in VOTES]
cols = ['fuel_d0', 'fuel_p5', 'fuel_p20', 'power_d0', 'power_p5', 'power_p20']
print('\nSummary A (all votes):'); summ(V, cols, 'all')
fav = V[V.sign > 0]
print('Summary A (votes expected to HELP nuclear):'); summ(fav, cols, 'favorable')
early = V[V.index.get_level_values(0) < '2019-01-01']
print('Summary A 2008-18 (only one event exists):'); summ(early, cols, '2008-18')
late = V[V.index.get_level_values(0) >= '2019-01-01']
print('Summary A 2019-26:'); summ(late, cols, '2019-26')

E = study(ELECTIONS, 'B) Elections that flip a chamber of Congress')
print('\nSummary B:'); summ(E, cols, 'flips')

# baseline: any 1-2 session window and any 20-session window, 2008-2026 (same baskets)
rng = np.random.default_rng(91)
base = {'fuel_d0': [], 'fuel_p20': [], 'power_d0': [], 'power_p20': []}
for i in rng.integers(260, len(idx) - 25, 400):
    for nm, names in (('fuel', FUEL), ('power', POWER)):
        base[nm + '_d0'].append(basket(names, i - 1, i + 1)[0])
        base[nm + '_p20'].append(basket(names, i, i + 20)[0] - COST)
print('\nBaseline (400 random dates 2009-2026):')
for k, v in base.items():
    v = np.array([x for x in v if np.isfinite(x)])
    print(f'  {k:9s} mean {v.mean()*100:+5.2f}% sd {v.std()*100:5.2f}%')

# Robustness: overlapping windows. Keep ONE event per bill (the first public moment), and compare with a 2019-26
# baseline (the sector beat SPY strongly in 2019-26, so a positive 20-day drift is partly just the era).
BILL = {'2018-02-09': 'BBA18', '2022-07-27': 'IRA', '2022-08-07': 'IRA', '2022-08-12': 'IRA', '2023-12-11': 'RUban',
        '2024-04-30': 'RUban', '2024-06-18': 'ADVANCE', '2025-05-12': 'OBBBA', '2025-05-22': 'OBBBA', '2025-06-16': 'OBBBA',
        '2025-07-01': 'OBBBA', '2025-07-03': 'OBBBA', '2026-09-16': 'RPA', '2026-11-19': 'BAAJA'}
V['bill'] = [BILL[d] for d in V.index.get_level_values(0)]
first = V.groupby('bill', sort=False).head(1)
print('\nOne event per bill (first public moment):'); summ(first, cols, 'first-per-bill')
last = V.groupby('bill', sort=False).tail(1)
print('Final vote per bill:'); summ(last, cols, 'final-per-bill')
b2 = {'fuel_p20': [], 'power_p20': []}
i0 = idx.searchsorted(pd.Timestamp('2019-01-02'))
for i in rng.integers(i0, len(idx) - 25, 400):
    for nm, names in (('fuel', FUEL), ('power', POWER)):
        b2[nm + '_p20'].append(basket(names, i, i + 20)[0] - COST)
print('Baseline 2019-26 (400 random dates):')
for k, v in b2.items():
    v = np.array([x for x in v if np.isfinite(x)])
    print(f'  {k:9s} mean {v.mean()*100:+5.2f}% median {np.median(v)*100:+5.2f}% sd {v.std()*100:5.2f}% up {np.mean(v>0)*100:.0f}%')
