"""Round 98 (Decision-makers, thread 4: ownership and boards).
Question: when a BIG HOLDER sells down (not the company raising money), what happens to our stock?
Known 2025-26 cases in our universe, all public record:
  SMR: Fluor (39% holder) sold 15M shares for $605M (announced Oct 9 2025) and 71M for $1.35B + forward
       sales of the last 40M (announced Feb 17 2026, done Apr 23 2026; Fluor held zero at Sep 30 2026).
  CEG: Energy Capital Partners (Calpine seller, 50M CEG shares received Jan 7 2026) sold 11M in an
       underwritten secondary priced Jun 1 2026 (CEG bought back 2M of them, ~$558M); half the Calpine
       shares were released from lock-up Jun 30 2026 (scheduled), the other half unlock Jun 30 2027.
No look-ahead: start = last close before the news day, end0 = first close surely after it (next session).
Post windows start at end0 (a trader could only act then); 0.2% round-trip cost subtracted from post windows.
Benchmarks: SPY and a same-group peer basket (SMR vs OKLO NNE; CEG vs VST TLN NRG).
The scheduled lock-up date is measured from 5 sessions before to 1/5/20 after, since everyone knew the date.
This is n=3 + 1 in one era (2019-26 only): CONTEXT, not a rule. A proper test needs every underwritten
secondary / registered block sale by selling holders in the 85-stock universe 2008-2026 (SEC 424B filings
naming selling stockholders) - logged as a data request for the VM.
"""
import yfinance as yf, pandas as pd, numpy as np, warnings, json
warnings.filterwarnings("ignore")
NAMES = ['SMR', 'OKLO', 'NNE', 'CEG', 'VST', 'TLN', 'NRG', 'SPY']
px = yf.download(NAMES, start='2025-06-01', auto_adjust=True, progress=False)['Close']
idx = px.index
COST = 0.002
PEERS = {'SMR': ['OKLO', 'NNE'], 'CEG': ['VST', 'TLN', 'NRG']}
EVENTS = [  # (ticker, news calendar day, label)
    ('SMR', '2025-10-09', 'Fluor sells 15M SMR for $605M'),
    ('SMR', '2026-02-17', 'Fluor sells 71M SMR for $1.35B + forward sales of last 40M'),
    ('CEG', '2026-06-01', 'ECP secondary 11M CEG (CEG buys back 2M)'),
]
LOCKUPS = [('CEG', '2026-06-30', 'Half of Calpine sellers 50M CEG shares released')]


def pos_before(day):
    return idx.searchsorted(pd.Timestamp(day)) - 1


def ret(t, a, b):
    if b >= len(idx):
        return np.nan
    return px[t].iloc[b] / px[t].iloc[a] - 1


def rel(t, a, b):
    r = ret(t, a, b)
    peer = np.nanmean([ret(p, a, b) for p in PEERS[t]])
    return r, r - ret('SPY', a, b), r - peer


out = []
for t, day, label in EVENTS:
    a = pos_before(day)
    e0 = idx.searchsorted(pd.Timestamp(day)) + 1  # first close surely after the news
    row = {'ticker': t, 'news': day, 'label': label, 'entry': str(idx[min(e0, len(idx) - 1)].date())}
    r, vs, vp = rel(t, a, e0)
    row['d0'] = {'raw': r, 'vs_spy': vs, 'vs_peers': vp}
    for h in (5, 20, 60):
        r, vs, vp = rel(t, e0, e0 + h)
        row[f'post{h}'] = {'raw': r - COST, 'vs_spy': vs - COST, 'vs_peers': vp - COST}
    out.append(row)
for t, day, label in LOCKUPS:
    d = idx.searchsorted(pd.Timestamp(day))
    row = {'ticker': t, 'lockup': day, 'label': label}
    for name, (a, b) in {'pre5_to_day': (d - 5, d), 'day_to_+1': (d, d + 1), 'day_to_+5': (d, d + 5), 'day_to_+20': (d, d + 20)}.items():
        r, vs, vp = rel(t, a, b)
        row[name] = {'raw': r, 'vs_spy': vs, 'vs_peers': vp}
    out.append(row)


def fmt(x):
    return 'nan' if not np.isfinite(x) else f'{x * 100:+.1f}%'


for row in out:
    print(row.get('news', row.get('lockup')), row['ticker'], row['label'])
    for k, v in row.items():
        if isinstance(v, dict):
            print(f'   {k:12s} raw {fmt(v["raw"])}  vs SPY {fmt(v["vs_spy"])}  vs peers {fmt(v["vs_peers"])}')
ev = [r for r in out if 'news' in r]
for k in ('d0', 'post5', 'post20', 'post60'):
    vals = [r[k]['vs_peers'] for r in ev if np.isfinite(r[k]['vs_peers'])]
    print(f'mean {k} vs peers over {len(vals)} sell-down announcements: {fmt(np.mean(vals))}')
json.dump(out, open('research/round98_holder_selldowns.json', 'w'), indent=1, default=float)
