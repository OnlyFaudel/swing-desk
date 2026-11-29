"""Round 65 (2026-11-29): does buying at ~3:30 PM (live) instead of at the close (backtests) change the rules' results?

The live rules buy between 3:30 and 3:58 PM ET (panic ~3:34, sharp drop and holidays ~3:40); every backtest fills at the close.
Signals are rebuilt at 15:30 prices (no look-ahead): panic = S&P -2% and the stock -3% at 15:30 and 15%+ under its 20-day
high; sharp drop = 15:30 price 15%+ under the close 5 sessions ago; comeback = low 6%+ under yesterday's close made before
15:30 and back above it at 15:30. Measured: close / 15:30 price - 1 (positive = waiting for the close would have cost money),
averaged per day first (trades on the same day move together). Data: data/intraday/*.csv (collected minute summaries,
2016-2026) and /tmp/sz/daily_max.pkl (research/round64_data.py).
Result: all within +-0.2% and none significant in both eras (panic +0.21% t 2.3 in 2021-26 only; sharp drop -0.04/+0.07;
comeback +0.16/+0.09). The backtests' close fills are a fair stand-in for the live entries; no change. 5 measurements.
"""
import pandas as pd, numpy as np, json, glob, os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
fs = sorted(glob.glob(os.path.join(ROOT, "data", "intraday", "*.csv")))
x = pd.concat([pd.read_csv(f, usecols=['t', 'date', 'prev_close', 'open', 'px1530', 'close', 'low', 'high', 'low_min']) for f in fs], ignore_index=True)
x['date'] = pd.to_datetime(x.date); x = x.sort_values(['t', 'date']).drop_duplicates(['t', 'date'])
C = pd.read_pickle('/tmp/sz/daily_max.pkl')['Close']
cfg = json.load(open(os.path.join(ROOT, "config.json")))
NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
U = set(NUC + [t for t in cfg['panic_rebound']['related_universe'] if t not in NUC])
prev, hi20, c5 = C.shift(1), C.rolling(20).max().shift(1), C.shift(5)


def ref(df, frame, name):
    s = frame.stack(); s.name = name; s = s.reset_index(); s.columns = ['date', 't', name]
    return df.merge(s, on=['date', 't'], how='left')


x = ref(x, prev, 'pc'); x = ref(x, hi20, 'hi20'); x = ref(x, c5, 'c5')
spy = x[x.t == 'SPY'][['date', 'px1530', 'pc']].rename(columns={'px1530': 'spy1530', 'pc': 'spy_pc'})
x = x.merge(spy, on='date', how='left')
x = x[(x.t != 'SPY') & x.px1530.notna() & x.close.notna() & x.pc.notna()]
x['r1530'] = x.px1530 / x.pc - 1; x['spy_r1530'] = x.spy1530 / x.spy_pc - 1
x['wait'] = (x.close / x.px1530 - 1) * 100
x['era'] = np.where(x.date < '2021-01-01', '2016-20', '2021-26')
sig = {'all days, our universe': x.t.isin(U),
       'panic-rule days': x.t.isin(U) & (x.spy_r1530 <= -0.02) & (x.r1530 <= -0.03) & (x.px1530 / x.hi20 - 1 <= -0.15),
       'sharp-drop days': x.t.isin(U) & (x.px1530 / x.c5 - 1 <= -0.15),
       'comeback days': x.t.isin(U) & (x.low <= x.pc * 0.94) & (x.low_min <= 360) & (x.px1530 > x.pc),
       'market down 2%+ (any stock)': x.t.isin(U) & (x.spy_r1530 <= -0.02)}
for lab, m in sig.items():
    for era, g in x[m].groupby('era'):
        d = g.groupby('date').wait.mean()
        se = d.std() / np.sqrt(len(d)) if len(d) > 1 else np.nan
        print(f"{lab:28s} {era}: 15:30->close {d.mean():+.2f}% (t {d.mean() / se:+.1f}), days {len(d)}, trades {len(g)}, rose {(g.wait > 0).mean() * 100:.0f}%")
