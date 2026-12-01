"""Round 115 (Explorer, beat global_supply, 2026-12-01): Kazatomprom quarterly Operations & Trading Update days.

Question: KAP publishes a quarterly operations/trading update at 07:00 London (02:00 New York), before the US open,
on a date known roughly in advance (~Feb 1, ~May 1, ~Aug 1, ~Nov 1; the Feb one carries next-year production
guidance). Is there anything to trade for our uranium names around these days?
  A) run-up: buy close d-5, sell close d-1 (date known ahead, no look-ahead)
  B) hold into it: buy close d-1, sell close d0 (the release lands overnight)
  C) after it: buy close d0, hold 5/10/20 sessions
  D) absolute size of the day-0 move vs an ordinary day (is it an event at all?)
Basket = equal-weight CCJ, NXE, UEC, DNN, UUUU, URG (official Alpaca daily ret, data/daily), minus SPY.
0.2% round-trip cost on every trade. One number per event (clustered by day). Eras 2016-20 / 2021-26.
Control: same windows on every trading day (unconditional basket-minus-SPY), so a 'beat' must beat drift.

Event dates (verified from RNS / exchange / filing links that carry the date; London date = US date, all pre-open):
"""
import os, sys, math
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import officialdaily

EVENTS = {  # date: (quarter, Feb guidance update?)
 "2019-02-01": "4Q18", "2019-11-01": "3Q19", "2020-02-03": "4Q19", "2020-05-04": "1Q20", "2020-08-03": "2Q20",
 "2020-11-02": "3Q20", "2021-02-01": "4Q20", "2021-05-04": "1Q21", "2021-08-02": "2Q21", "2021-11-01": "3Q21",
 "2022-01-27": "4Q21", "2022-05-03": "1Q22", "2022-08-01": "2Q22", "2023-01-27": "4Q22", "2023-04-28": "1Q23",
 "2023-08-01": "2Q23", "2024-02-01": "4Q23", "2024-05-02": "1Q24", "2024-08-01": "2Q24", "2024-11-01": "3Q24",
 "2025-01-27": "4Q24", "2025-05-02": "1Q25", "2025-08-01": "2Q25", "2025-11-03": "3Q25", "2026-02-02": "4Q25",
 "2026-04-30": "1Q26", "2026-08-03": "2Q26", "2026-11-03": "3Q26",
}
# Not found with a dated primary link this run (left out): 1Q19, 2Q19, 3Q22, 3Q23.
MINERS = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "URG"]
COST = 0.002


def tstat(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    if len(x) < 2 or x.std(ddof=1) == 0:
        return float("nan")
    return x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))


def main():
    r = officialdaily.load(MINERS + ["SPY"], "2016-01-01", "2026-12-01", "ret")
    v = officialdaily.load(MINERS, "2016-01-01", "2026-12-01", "volume")
    r = r.where(v.reindex_like(r).fillna(0) > 0) if len(v) else r  # mask pre-listing filler rows
    r["SPY"] = officialdaily.load(["SPY"], "2016-01-01", "2026-12-01", "ret")["SPY"]
    bask = r[MINERS].mean(axis=1, skipna=True)
    ex = (bask - r["SPY"]).dropna()
    lg = np.log1p(ex)
    cum = lg.cumsum()
    idx = ex.index

    def win(i0, i1):  # excess log-return from close i0 to close i1 (positions in idx)
        if i0 < 0 or i1 >= len(idx):
            return np.nan
        return math.expm1(cum.iloc[i1] - cum.iloc[i0])

    rows = []
    for d, q in EVENTS.items():
        dd = pd.Timestamp(d)
        if dd not in idx:
            print("not a trading day / no data:", d); continue
        i = idx.get_loc(dd)
        rows.append(dict(date=d, q=q, feb=q.startswith("4Q"),
                         runup=win(i - 5, i - 1) - COST, into=win(i - 1, i) - COST,
                         d0=ex.iloc[i], absd0=abs(ex.iloc[i]),
                         post5=win(i, i + 5) - COST, post10=win(i, i + 10) - COST, post20=win(i, i + 20) - COST))
    E = pd.DataFrame(rows)
    E["era"] = np.where(E["date"] < "2021-01-01", "2016-20", "2021-26")
    # control: every day
    n = len(idx)
    ctl = dict(runup=[win(i - 5, i - 1) for i in range(5, n)], into=list(ex.values),
               post5=[win(i, i + 5) for i in range(n - 5)], post10=[win(i, i + 10) for i in range(n - 10)],
               post20=[win(i, i + 20) for i in range(n - 20)])
    print("events:", len(E), "abs day-0 excess move: events %.2f%% vs all days %.2f%% (median %.2f vs %.2f)" % (
        100 * E.absd0.mean(), 100 * ex.abs().mean(), 100 * E.absd0.median(), 100 * ex.abs().median()))
    pd.set_option("display.width", 200)
    print(E.assign(**{c: (100 * E[c]).round(1) for c in ["runup", "into", "d0", "post5", "post10", "post20"]})
          .drop(columns=["absd0"]).to_string(index=False))
    print("\nvariant              group     n   mean%   t     up%   control(no cost)%")
    out = []
    for col in ["runup", "into", "post5", "post10", "post20"]:
        for name, g in [("all", E), ("2016-20", E[E.era == "2016-20"]), ("2021-26", E[E.era == "2021-26"]),
                        ("Feb guidance", E[E.feb]), ("non-Feb", E[~E.feb])]:
            x = g[col].dropna()
            c = np.nanmean(ctl[col])
            out.append((col, name, len(x), 100 * x.mean(), tstat(x), 100 * (x > 0).mean(), 100 * c))
            print("%-20s %-9s %3d %7.2f %5.2f %6.0f %8.2f" % out[-1])
    # day-0 direction and size
    print("\nday-0 basket-minus-SPY: mean %.2f%% t %.2f, up %d/%d; Feb-only mean %.2f%% (n %d)" % (
        100 * E.d0.mean(), tstat(E.d0), (E.d0 > 0).sum(), len(E), 100 * E[E.feb].d0.mean(), E.feb.sum()))
    big = E[E.absd0 > 0.04]
    print("day-0 |move|>4%:", big[["date", "q"]].assign(d0=(100 * big.d0).round(1)).to_dict("records"))
    # independent check: per-stock (each miner minus SPY), one number per event = median across stocks
    print("\nindependent check, per-stock median across the 6 miners, close d-1 -> close d0 and d0 -> d+10:")
    for col, (a, b) in {"into": (-1, 0), "post10": (0, 10)}.items():
        vals = []
        for d in E.date:
            i = idx.get_loc(pd.Timestamp(d)); per = []
            for t in MINERS:
                s = (r[t] - r["SPY"]).reindex(idx)
                seg = s.iloc[i + a + 1:i + b + 1]
                if seg.notna().all() and len(seg) == b - a:
                    per.append(np.expm1(np.log1p(seg).sum()) - COST)
            vals.append(np.median(per) if per else np.nan)
        vals = np.array(vals)
        print("  %-7s mean %.2f%% t %.2f" % (col, 100 * np.nanmean(vals), tstat(vals)))
    print("\nvariants counted: 5 windows x 5 groups = 25 (+1 day-0 size, +2 independent checks) = 28")
    return E


if __name__ == "__main__":
    main()
