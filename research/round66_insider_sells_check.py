"""Round 66c: heavy insider SELLING in our universe, 2008-2026 (EDGAR Form 4 data sets). Same mechanics as
round66_insider_buys_test.py: act at the close of the first trading day after the filing date, 0.20% cost, vs SPY,
t clustered by entry day, one event per stock per 20 trading days. Officers/directors only. Two variants."""
import numpy as np, pandas as pd
D = pd.read_csv("research/insider_trades_edgar.csv.gz", parse_dates=["filed"])
px = pd.read_pickle("/tmp/sz/daily_max.pkl")["Close"]; px = px[px.index >= "2006-01-01"]; spy = px["SPY"]; dates = px.index
uni = [t for t in px.columns if t not in ("SPY", "URA", "URNM", "TSM")]
S = D[(D.code == "S") & (D.officer | D.director) & (D.usd >= 10_000) & D.ticker.isin(uni)]
# collapse to one row per filing (owner, day)
F = S.groupby(["ticker", "filed", "owner_cik"]).usd.sum().reset_index()
for kind in ("3+ insiders selling in 30d", "$5M+ sold in 30d"):
    rows = []
    for t, g in F.groupby("ticker"):
        g = g.sort_values("filed"); last = -999
        for d in g.filed.unique():
            w = g[(g.filed <= d) & (g.filed > d - pd.Timedelta(days=30))]
            if not (w.owner_cik.nunique() >= 3 if kind.startswith("3+") else w.usd.sum() >= 5e6):
                continue
            i = dates.searchsorted(d, side="right")
            if i + 20 >= len(dates) or i - last < 20 or pd.isna(px[t].iloc[i]) or pd.isna(px[t].iloc[i + 20]):
                continue
            last = i
            c = px[t]
            rows.append(dict(i=i, yr=dates[i].year, s20=c.iloc[i + 20] / c.iloc[i] - 1 - (spy.iloc[i + 20] / spy.iloc[i] - 1)))
    E = pd.DataFrame(rows)
    for era, m in (("2008-18", (E.yr >= 2008) & (E.yr <= 2018)), ("2019-26", E.yr >= 2019)):
        x = E[m]; d = x.groupby("i").s20.mean()
        print(f"{kind:28s} {era} n={len(x):4d} next 20d vs SPY {d.mean()*100:+.2f}% (t {d.mean()/d.std()*np.sqrt(len(d)):.1f}) fell vs SPY {(x.s20<0).mean()*100:.0f}% of the time")
