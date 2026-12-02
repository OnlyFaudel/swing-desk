"""Round 132 (Explorer, beat etf_flows, 2026-12-02): 'liquidity shock, not a broken thesis'.

Sprott (Oct 28 2026) argues the 2026 uranium-miner slide is fund deleveraging (ETF/hedge-fund selling) while the market is
healthy, and SPUT trades ~17% below NAV (Dec 1). Price-only proxy: a nuclear stock down X% over 20 sessions while the
S&P is above its 200-day average (a sector-only liquidation, not a market crash). Does it beat SPY over the next 10/20
sessions, and better than the same drops in a weak market?

House rules: official Alpaca daily (data/daily via officialdaily.load), 2016-20 vs 2021-26, signal at the close, buy the
NEXT close, hold H sessions, no overlapping trades per stock, 0.2% round-trip cost, returns minus SPY, trades averaged
per signal day before the t-stat. Zero-volume filler rows masked (TLN before Jul 2024).
"""
import itertools, math, os, sys
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import officialdaily as od

NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
ret = od.load(NUC + ["SPY"], "2015-01-01", None, "ret")
vol = od.load(NUC + ["SPY"], "2015-01-01", None, "volume")
ret = ret.where(vol > 0)
px = (1 + ret.fillna(0)).cumprod().where(ret.notna())
spy = px["SPY"]
spy_d200 = (spy / spy.rolling(200).mean() - 1) * 100
r20 = (px / px.shift(20) - 1) * 100
COST = 0.2
ERAS = (("2016-20", "2016-01-01", "2020-12-31"), ("2021-26", "2021-01-01", "2026-12-31"))


def run(thr, spy_min, spy_max, H):
    trades = []
    idx = px.index
    for t in NUC:
        nxt_free = -1
        s = r20[t]
        for i in range(len(idx) - H - 1):
            if i < nxt_free or not (s.iloc[i] <= thr):
                continue
            d = spy_d200.iloc[i]
            if not (spy_min <= d < spy_max):
                continue
            e, x = i + 1, i + 1 + H
            if pd.isna(px[t].iloc[e]) or pd.isna(px[t].iloc[x]):
                continue
            rs = (px[t].iloc[x] / px[t].iloc[e] - 1) * 100
            rm = (spy.iloc[x] / spy.iloc[e] - 1) * 100
            trades.append((idx[i], t, rs - rm - COST))
            nxt_free = x
    df = pd.DataFrame(trades, columns=["date", "t", "ex"])
    out = {}
    for name, a, b in ERAS:
        sub = df[(df.date >= a) & (df.date <= b)]
        day = sub.groupby("date").ex.mean()
        n = len(day)
        m = day.mean() if n else float("nan")
        tt = m / (day.std() / math.sqrt(n)) if n > 2 and day.std() > 0 else float("nan")
        out[name] = (len(sub), n, m, tt, (sub.ex > 0).mean() if len(sub) else float("nan"))
    return out


rows = []
for thr, (lo, hi, lab), H in itertools.product((-20, -25, -30), ((0, 99, "S&P>200d"), (3, 99, "S&P>=+3%"), (-99, 0, "S&P<200d")), (10, 20)):
    o = run(thr, lo, hi, H)
    rows.append((thr, lab, H, o))
    print(f"r20<={thr:>4} {lab:9} H{H:>2} | " + " | ".join(
        f"{k}: trades {v[0]:>3} days {v[1]:>3} ex {v[2]:+5.1f}% t {v[3]:+4.1f} up {v[4]:.0%}" for k, v in o.items()))
print("variants:", len(rows))

# Where we stand at the last saved close
last = px.index[-1]
print("last close", last.date(), "S&P vs 200d %+.1f%%" % spy_d200.iloc[-1])
print((r20.loc[last, NUC]).round(1).to_dict())
r60 = (px / px.shift(60) - 1) * 100
print("60-session:", (r60.loc[last, NUC]).round(1).to_dict())

# The 2026 slide is a 60-session one: same test on 60-session drops (4 more variants)
r20 = r60
for thr, (lo, hi, lab) in itertools.product((-35, -45), ((0, 99, "S&P>200d"), (-99, 0, "S&P<200d"))):
    o = run(thr, lo, hi, 20)
    print(f"r60<={thr:>4} {lab:9} H20 | " + " | ".join(
        f"{k}: trades {v[0]:>3} days {v[1]:>3} ex {v[2]:+5.1f}% t {v[3]:+4.1f} up {v[4]:.0%}" for k, v in o.items()))
print("total variants: 22")

# Pattern Lab proxy (the lab has no 60-session feature): stock 35%+ below its 200-day average while the S&P is above its
# own 200-day (2 more variants)
r20 = (px / px.rolling(200).mean() - 1) * 100
for lab, lo, hi in (("S&P>200d", 0, 99), ("S&P<200d", -99, 0)):
    o = run(-35, lo, hi, 20)
    print(f"d200<=-35 {lab:9} H20 | " + " | ".join(
        f"{k}: trades {v[0]:>3} days {v[1]:>3} ex {v[2]:+5.1f}% t {v[3]:+4.1f} up {v[4]:.0%}" for k, v in o.items()))
print("total variants: 24")
