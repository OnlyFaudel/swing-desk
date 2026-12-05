"""Round 146 (2026-12-05, Night Shift run 1): are DOWN calls made only from the tape's state better than a coin flip?

Queue item (Instant review fix, wrong_calls, 2026-12-04): "Test on history: require a down call to carry a named catalyst
(dated headline, filing, or price break) and check whether down calls made only from 'basket below average / stock below
200-day' beat a coin flip over 2016-2026; if not, retire that as a stand-alone reason for down calls."

Round 105 (fact 117) covered basket trend and after-a-drop triggers. This round adds the stock's own 200-day average and
the two combined, plus two "price break" proxies (the day a stock first closes below its 200-day average; a new 20-day
closing low). Headlines and filings have no dated history file, so the "named catalyst" half is tested only as price breaks.

Official daily data (data/daily, adjusted returns), 2016-20 and 2021-26; nothing before 2016 has an official source.
Price level = compounded adjusted return (so averages are on adjusted prices). State is known at the signal close; the
call is scored close -> close h sessions later (h = 3, 5, 10), absolute and vs SPY. Windows do not overlap: signal days
are every h-th session. Stocks are averaged per signal day first; t-stats are across days. A down call "as a trade" is
short the stock vs SPY, 0.2% round-trip cost. Independent check: the five newer names (OKLO SMR NNE LTBR ASPI).
Variants: 7 states x 3 horizons = 21 on the core ten, 21 on the related five = 42.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
import officialdaily as od  # noqa: E402

NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
REL = ["OKLO", "SMR", "NNE", "LTBR", "ASPI"]
COST = 0.002
HS = [3, 5, 10]
ERAS = {"2016-20": ("2016-01-01", "2020-12-31"), "2021-26": ("2021-01-01", "2026-12-31")}

allt = NUC + REL + ["SPY"]
ret = od.load(allt, "2015-01-01", "2026-12-31", "ret")
vol = od.load(allt, "2015-01-01", "2026-12-31", "volume")
ret = ret.where(vol > 0)  # zero-volume filler rows are not trading days
ret.index = pd.to_datetime(ret.index)
ret = ret[ret["SPY"].notna()]
N = len(ret)
px = (1 + ret.fillna(0)).cumprod().where(ret.notna())
ma200 = px.rolling(200, min_periods=200).mean()
below200 = (px < ma200).where(ma200.notna())
cross200 = (below200 == 1) & (below200.shift(1) == 0)          # first close below the 200-day average
low20 = px < px.shift(1).rolling(20, min_periods=20).min()     # new 20-day closing low
bask = (1 + ret[NUC].mean(axis=1, skipna=True).fillna(0)).cumprod()
bask_dn = bask < bask.rolling(10).mean()                        # basket below its 10-day average at that close

STATES = {
    "any_day": lambda t: pd.Series(True, index=ret.index),
    "stock_below_200d": lambda t: below200[t] == 1,
    "basket_below_10d": lambda t: bask_dn,
    "both": lambda t: (below200[t] == 1) & bask_dn,
    "neither": lambda t: (below200[t] == 0) & ~bask_dn,
    "break_first_close_below_200d": lambda t: cross200[t],
    "break_new_20d_low": lambda t: low20[t],
}


def fwd(col, h):
    lr = np.log1p(ret[col])
    f = lr.shift(-1).rolling(h, min_periods=h).sum().shift(-(h - 1))
    return np.expm1(f)


def tstat(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 2 else None


def run(names, label):
    rows = []
    for h in HS:
        f = pd.DataFrame({t: fwd(t, h) for t in names})
        s = fwd("SPY", h)
        grid = np.zeros(N, bool)
        grid[::h] = True
        for st, fn in STATES.items():
            # breaks are single days: score every break day (one per ticker per h sessions) instead of the grid
            brk = st.startswith("break_")
            for era, (a, b) in ERAS.items():
                em = (ret.index >= a) & (ret.index <= b)
                recs = []
                for t in names:
                    m = fn(t).fillna(False).values & em & ret[t].notna().values & f[t].notna().values
                    if brk:
                        ii, last = [], -10 ** 9
                        for i in np.flatnonzero(m):
                            if i - last >= h:
                                ii.append(i)
                                last = i
                        ii = np.array(ii, int)
                    else:
                        ii = np.flatnonzero(m & grid)
                    for i in ii:
                        recs.append((i, f[t].values[i], s.values[i]))
                if not recs:
                    rows.append({"set": label, "state": st, "h": h, "era": era, "n": 0})
                    continue
                d = pd.DataFrame(recs, columns=["i", "stock", "spy"])
                d["rel"] = d["stock"] - d["spy"]
                day = d.groupby("i")[["stock", "rel"]].mean()
                rows.append({
                    "set": label, "state": st, "h": h, "era": era, "n": int(len(d)), "days": int(len(day)),
                    "down_right_pct": round(100 * (d["stock"] < 0).mean(), 1),
                    "down_vs_spy_right_pct": round(100 * (d["rel"] < 0).mean(), 1),
                    "days_basket_of_calls_down_pct": round(100 * (day["stock"] < 0).mean(), 1),
                    "stock_mean_pct": round(100 * day["stock"].mean(), 2),
                    "stock_minus_spy_pct": round(100 * day["rel"].mean(), 2),
                    "t_rel": None if tstat(day["rel"]) is None else round(tstat(day["rel"]), 2),
                    "short_vs_spy_net_pct": round(100 * (-day["rel"].mean() - COST), 2),
                })
    return rows


out = {"core": run(NUC, "core"), "related": run(REL, "related"),
       "data_through": str(ret.index[-1].date()), "variants": 42}
json.dump(out, open(os.path.join(ROOT, "research", "round146_state_only_down_calls.json"), "w"), indent=1)
for lab in ("core", "related"):
    print("==", lab)
    df = pd.DataFrame(out[lab])
    for h in HS:
        x = df[df.h == h]
        print(x[["state", "h", "era", "n", "days", "down_right_pct", "down_vs_spy_right_pct", "stock_mean_pct",
                 "stock_minus_spy_pct", "t_rel", "short_vs_spy_net_pct"]].to_string(index=False))
