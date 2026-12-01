"""Hunter: check when an offering became public using official Alpaca 15-min bars (data/candles15).
For each (ticker, date): prior session close, the date's open, first 15-min bar volume vs the ticker's
20-session median first-bar volume, intraday bars with a big volume burst, and next session's open.
A gap at the date's open with a heavy first bar = public before the open; no gap and a burst later = intraday;
neither, with a gap next morning = after the close. Prints facts only, no returns are stored."""
import sys, pandas as pd, glob, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def bars(month):
    p = f"{ROOT}/data/candles15/{month}.csv.gz"
    return pd.read_csv(p) if os.path.exists(p) else pd.DataFrame()
def load(tk, d):
    d = pd.Timestamp(d); ms = sorted({(d + pd.DateOffset(months=k)).strftime('%Y-%m') for k in (-2, -1, 0, 1)})
    df = pd.concat([bars(m) for m in ms]); df = df[df.t == tk].copy()
    df['day'] = df.ts.str[:10]; df['hm'] = df.ts.str[11:]; return df.reset_index(drop=True)
for arg in sys.argv[1:]:
    tk, d = arg.split(':'); df = load(tk, d)
    days = sorted(df.day.unique());
    if d not in days: print(tk, d, 'no bars that day'); continue
    i = days.index(d); prev, nxt = days[i-1], (days[i+1] if i+1 < len(days) else None)
    fb = df.groupby('day').first(); med = fb.volume.loc[days[max(0,i-20):i]].median()
    pc = df[df.day == prev].close.iloc[-1]; x = df[df.day == d]
    vmed = df[df.day.isin(days[max(0,i-20):i])].groupby('hm').volume.median()
    burst = [(r.ts[11:], round(r.volume / max(vmed.get(r.ts[11:], 1), 1), 1), r.close) for r in x.itertuples() if r.volume > 4 * vmed.get(r.ts[11:], 1e18)]
    out = f"{tk} {d}: prev close {pc:.4g}, open {x.open.iloc[0]:.4g} (gap {100*(x.open.iloc[0]/pc-1):+.1f}%), first-bar vol x{x.volume.iloc[0]/med:.1f}, close {x.close.iloc[-1]:.4g}"
    if nxt: n = df[df.day == nxt]; out += f"; next {nxt} open {n.open.iloc[0]:.4g} (gap {100*(n.open.iloc[0]/x.close.iloc[-1]-1):+.1f}%), first-bar vol x{n.volume.iloc[0]/med:.1f}"
    print(out); print('   bursts (time, x usual, close):', burst[:8])
