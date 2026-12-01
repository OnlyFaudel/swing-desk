"""Round 110 (Explorer, beat power_fuel_markets, 2026-12-01): does the uranium price itself tell us anything about the
miners' NEXT month?

Question: our uranium miners have roughly halved since late August 2026 while spot uranium held ~$90 and the term
price hit a record $98-99. Do miners that fall behind the commodity catch up (divergence mean-reversion)? Does
uranium price momentum lead the miners? Or is the commodity price already in the stocks?

Data (official only):
  - Uranium: IMF Primary Commodity Prices, 'Global price of Uranium' (FRED PURANUSDM), monthly average USD/lb,
    2015-01 to 2026-09 (read from fred.stlouisfed.org/data/PURANUSDM on 2026-12-01, last updated 2026-10-22).
    Embedded below so the test is reproducible without network.
  - Stocks: officialdaily (Alpaca SIP daily, adjusted ret), 2016-2026.

No look-ahead: the IMF monthly average for month m is published around the 3rd week of month m+1 (FRED updated Sep
2026 on Oct 22). STRICT lag (L2): the month-m uranium value is used to predict returns in month m+2. A softer lag
(L1, month m+1) is also shown, which is what a desk with a live weekly spot feed could do (month-m average is known
at month-m end); L1 is informational only.

Signals (each month, cross-sectional-free, basket level, then per stock pooled by month):
  U1/U3/U6     uranium % change over 1/3/6 months
  GAP3/GAP6    miners' 3/6-month return minus uranium's 3/6-month change (negative = miners lagging the metal)
Outcome: next-month miner basket return minus SPY (and minus URA for single names), monthly, non-overlapping.
Tested as: correlation/slope t-stat (Newey-West not needed for 1-month horizon non-overlapping), and top-vs-bottom
tercile spread, separately for 2016-20 and 2021-26.
Costs: one round trip 0.2% per month a position is taken (only matters for the tercile timing version).
"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import officialdaily  # noqa: E402

U = """2015-01,35.8977 2015-02,38.1875 2015-03,39.3182 2015-04,38.8409 2015-05,35.6905 2015-06,36.0455 2015-07,36.2826
2015-08,36.0952 2015-09,37.0568 2015-10,37.2386 2015-11,35.9643 2015-12,35.1630 2016-01,34.6905 2016-02,34.0071
2016-03,30.1065 2016-04,27.8167 2016-05,27.9545 2016-06,27.3523 2016-07,25.8452 2016-08,25.9022 2016-09,24.8750
2016-10,21.4881 2016-11,18.5682 2016-12,19.2159 2017-01,22.1705 2017-02,25.1500 2017-03,24.6413 2017-04,23.2500
2017-05,21.6413 2017-06,19.7500 2017-07,20.3643 2017-08,20.4065 2017-09,20.4286 2017-10,20.2341 2017-11,22.3455
2017-12,24.6905 2018-01,23.3696 2018-02,21.7625 2018-03,21.7273 2018-04,20.8452 2018-05,21.9783 2018-06,23.0714
2018-07,23.4159 2018-08,26.0478 2018-09,27.1075 2018-10,27.5087 2018-11,28.9341 2018-12,28.7619 2019-01,28.7109
2019-02,28.6450 2019-03,27.2024 2019-04,25.7045 2019-05,24.6848 2019-06,24.4750 2019-07,25.2283 2019-08,25.2841
2019-09,25.4119 2019-10,24.9174 2019-11,24.9881 2019-12,25.6250 2020-01,24.6413 2020-02,24.6875 2020-03,24.6614
2020-04,29.9636 2020-05,33.5119 2020-06,33.0886 2020-07,32.3609 2020-08,31.3762 2020-09,29.9818 2020-10,29.6364
2020-11,29.4857 2020-12,29.7739 2021-01,29.8571 2021-02,28.6625 2021-03,28.3348 2021-04,29.7523 2021-05,30.2571
2021-06,32.1421 2021-07,32.3386 2021-08,32.1477 2021-09,45.0781 2021-10,38.4762 2021-11,31.0996 2021-12,36.1293
2022-01,36.8729 2022-02,35.8319 2022-03,45.5147 2022-04,48.7047 2022-05,40.8916 2022-06,40.3315 2022-07,38.9392
2022-08,39.8023 2022-09,40.9504 2022-10,41.3036 2022-11,40.9541 2022-12,39.1782 2023-01,40.0634 2023-02,41.3144
2023-03,40.7415 2023-04,41.7620 2023-05,43.4627 2023-06,45.7005 2023-07,45.2475 2023-08,46.3772 2023-09,53.2027
2023-10,57.6464 2023-11,62.2860 2023-12,70.0597 2024-01,80.3635 2024-02,81.3182 2024-03,71.8143 2024-04,71.6389
2024-05,73.9502 2024-06,69.1872 2024-07,68.2519 2024-08,65.2885 2024-09,64.6305 2024-10,66.5111 2024-11,63.1588
2024-12,60.2200 2025-01,58.9596 2025-02,54.3155 2025-03,51.8349 2025-04,52.6851 2025-05,57.3056 2025-06,59.5765
2025-07,58.9473 2025-08,58.9667 2025-09,62.8754 2025-10,63.9588 2025-11,62.2402 2025-12,63.5145 2026-01,69.7124
2026-02,71.2982 2026-03,68.7869 2026-04,69.3947 2026-05,69.0554 2026-06,69.1138 2026-07,69.2338 2026-08,71.0947
2026-09,72.4744"""

MINERS = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "URG"]
SINGLES = MINERS + ["LEU", "URA", "URNM"]


def uranium():
    rows = [x.split(",") for x in U.split()]
    s = pd.Series([float(v) for _, v in rows], index=pd.PeriodIndex([k for k, _ in rows], freq="M"))
    return s


def monthly_returns():
    r = officialdaily.load(SINGLES + ["SPY"], "2016-01-01", "2026-11-30", "ret")
    v = officialdaily.load(SINGLES + ["SPY"], "2016-01-01", "2026-11-30", "volume")
    r = r.where(v > 0)  # mask pre-listing filler rows (desk ops fact)
    m = (1 + r).groupby(r.index.to_period("M")).prod(min_count=10) - 1
    return m * 100


def tstat(x):
    x = pd.Series(x).dropna()
    return (x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 2 else np.nan


def run():
    u = uranium()
    m = monthly_returns()
    basket = m[MINERS].mean(axis=1)
    out_b = basket - m["SPY"]                         # basket vs SPY, month t
    sig = pd.DataFrame({
        "U1": u.pct_change(1) * 100, "U3": u.pct_change(3) * 100, "U6": u.pct_change(6) * 100,
    })
    # miners' own past returns at month-end m (known at m end)
    b3 = (1 + basket / 100).rolling(3).apply(np.prod, raw=True) * 100 - 100
    b6 = (1 + basket / 100).rolling(6).apply(np.prod, raw=True) * 100 - 100
    rows = []
    n_var = 0
    for lag in (1, 2):
        for name in ["U1", "U3", "U6", "GAP3", "GAP6"]:
            if name.startswith("GAP"):
                k = int(name[-1])
                # miners' return through month m+lag-1 (all known at entry) minus uranium change through month m
                us = sig[f"U{k}"].shift(lag - 1)  # uranium value known at entry
                bk = (b3 if k == 3 else b6)
                s = bk.reindex(us.index) - us
                s = s  # aligned at entry month-end
            else:
                s = sig[name].shift(lag - 1)
            # s indexed by the month at whose END we decide; outcome is the next month
            y = out_b.shift(-1)
            d = pd.DataFrame({"s": s, "y": y}).dropna()
            d = d[(d.index >= pd.Period("2016-02", "M"))]
            for era, a, b in (("2016-20", "2016-01", "2020-12"), ("2021-26", "2021-01", "2026-12"), ("all", "2016-01", "2026-12")):
                e = d[(d.index >= pd.Period(a, "M")) & (d.index <= pd.Period(b, "M"))]
                if len(e) < 12:
                    continue
                c = e["s"].corr(e["y"])
                tc = c * np.sqrt((len(e) - 2) / (1 - c * c))
                q = e["s"].quantile([1 / 3, 2 / 3])
                top = e.loc[e["s"] >= q.iloc[1], "y"]
                bot = e.loc[e["s"] <= q.iloc[0], "y"]
                spread = top.mean() - bot.mean()
                tsp = spread / np.sqrt(top.var() / len(top) + bot.var() / len(bot))
                rows.append(dict(lag=lag, sig=name, era=era, n=len(e), corr=round(c, 3), t_corr=round(tc, 2),
                                 top=round(top.mean(), 2), bot=round(bot.mean(), 2), spread=round(spread, 2),
                                 t_spread=round(tsp, 2)))
            n_var += 1
    res = pd.DataFrame(rows)
    pd.set_option("display.width", 200)
    print(res.to_string(index=False))

    # Per-stock pooled divergence (each single name vs URA, own 3m return minus uranium 3m), strict lag 2
    print("\nPer-stock: own 3-month return minus uranium 3-month change (strict lag), next month vs SPY, pooled by month")
    sp = []
    for t in SINGLES:
        r3 = (1 + m[t] / 100).rolling(3).apply(np.prod, raw=True) * 100 - 100
        s = r3 - sig["U3"].shift(1)
        y = (m[t] - m["SPY"]).shift(-1)
        d = pd.DataFrame({"s": s, "y": y, "t": t}).dropna()
        sp.append(d)
    P = pd.concat(sp)
    P["lowq"] = P.groupby(level=0)["s"].transform(lambda x: x <= x.quantile(1 / 3))
    for era, a, b in (("2016-20", "2016-01", "2020-12"), ("2021-26", "2021-01", "2026-12")):
        e = P[(P.index >= pd.Period(a, "M")) & (P.index <= pd.Period(b, "M"))]
        # month-clustered: average per month of laggards minus leaders
        g = e.groupby([e.index, "lowq"])["y"].mean().unstack()
        diff = (g[True] - g[False]).dropna()
        lag_abs = e[e["s"] <= -20].groupby(level=0)["y"].mean()
        print(f"  {era}: laggards-minus-rest {diff.mean():+.2f}%/mo t {tstat(diff):.2f} (months {len(diff)}); "
              f"names lagging uranium by 20+ pts: next month vs SPY {lag_abs.mean():+.2f}% t {tstat(lag_abs):.2f} (months {len(lag_abs)})")
    n_var += 2

    # Current reading
    print("\nCurrent: uranium 3m (Jun->Sep 2026) %+.1f%%, 6m %+.1f%%" % (sig["U3"].iloc[-1], sig["U6"].iloc[-1]))
    print("Miner basket monthly returns 2026:", m.loc["2026", MINERS].mean(axis=1).round(1).to_dict())
    print("variants:", n_var * 1)
    return res


if __name__ == "__main__":
    run()
