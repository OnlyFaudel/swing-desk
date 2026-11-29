"""Round 66b: do open-market insider BUYS in our universe predict returns? (EDGAR Form 4, 2008-2026)

Data: research/insider_trades_edgar.csv.gz (round66_insider_edgar.py), prices /tmp/sz/daily_max.pkl (round64_data.py).
Entry: close of the first trading day AFTER the Form 4 filing date (filing date has no time stamp; an after-hours
filing is only public that evening, so this is the earliest safe close). Cost 0.20% round trip.
Returns vs SPY and vs the equal-weight universe basket, 5/20/60 trading days. t-stats are clustered by entry day
(events sharing an entry day are averaged first). One event per stock per 20 trading days. TSM excluded (its Form 4
prices are Taiwan shares, not the ADR).
"""
import numpy as np, pandas as pd

COST = 0.002
D = pd.read_csv("research/insider_trades_edgar.csv.gz", parse_dates=["filed", "traded"])
px = pd.read_pickle("/tmp/sz/daily_max.pkl")["Close"]
px = px[px.index >= "2006-01-01"]
spy = px["SPY"]
uni = [t for t in px.columns if t not in ("SPY", "URA", "URNM", "TSM")]
ret = px[uni].pct_change()
basket = (1 + ret.mean(axis=1).fillna(0)).cumprod()
dates = px.index

P = D[(D.code == "P") & (D.officer | D.director) & (D.usd >= 10_000) & D.ticker.isin(uni)].copy()
P["ceo_cfo"] = P.title.fillna("").str.contains(r"CEO|Chief Executive|CFO|Chief Financial|President", case=False)


def entry_idx(d):
    i = dates.searchsorted(d, side="right")  # first trading day strictly after the filing date
    return i if i < len(dates) else None


def events(kind):
    out = []
    for t, g in P.groupby("ticker"):
        g = g.sort_values("filed")
        last = -999
        for _, r in g.iterrows():
            win = g[(g.filed <= r.filed) & (g.filed > r.filed - pd.Timedelta(days=30))]
            n_ins = win.owner_cik.nunique()
            usd30 = win.usd.sum()
            ok = {"any buy >=$10k": True,
                  "any buy >=$50k": r.usd >= 50_000,
                  "CEO/CFO/President buy >=$100k": r.ceo_cfo and r.usd >= 100_000,
                  "cluster: 2+ insiders in 30d": n_ins >= 2,
                  "cluster: 3+ insiders in 30d": n_ins >= 3,
                  "big: $250k+ bought in 30d": usd30 >= 250_000}[kind]
            if not ok:
                continue
            i = entry_idx(r.filed)
            if i is None or i - last < 20 or pd.isna(px[t].iloc[i]):
                continue
            last = i
            out.append((t, i, r.filed))
    return out


def fwd(t, i, n):
    if i + n >= len(dates):
        return np.nan, np.nan, np.nan
    c = px[t]
    if pd.isna(c.iloc[i + n]):
        return np.nan, np.nan, np.nan
    r = c.iloc[i + n] / c.iloc[i] - 1
    return r - (spy.iloc[i + n] / spy.iloc[i] - 1) - COST, r - (basket.iloc[i + n] / basket.iloc[i] - 1) - COST, r - COST


def tclust(df, col):
    d = df.groupby("i")[col].mean().dropna()
    return d.mean(), d.mean() / d.std() * np.sqrt(len(d)) if len(d) > 2 else np.nan, len(d)


rows = []
for kind in ["any buy >=$10k", "any buy >=$50k", "CEO/CFO/President buy >=$100k", "cluster: 2+ insiders in 30d",
             "cluster: 3+ insiders in 30d", "big: $250k+ bought in 30d"]:
    ev = events(kind)
    recs = []
    for t, i, f in ev:
        rec = dict(t=t, i=i, yr=dates[i].year)
        for n in (5, 20, 60):
            rec[f"s{n}"], rec[f"b{n}"], rec[f"r{n}"] = fwd(t, i, n)
        prior = px[t].iloc[i] / px[t].iloc[max(i - 60, 0)] - 1
        rec["after_drop"] = prior <= -0.20
        recs.append(rec)
    E = pd.DataFrame(recs)
    if E.empty:
        continue
    for era, m in (("2008-18", (E.yr >= 2008) & (E.yr <= 2018)), ("2019-26", E.yr >= 2019)):
        x = E[m]
        if len(x) < 3:
            continue
        line = dict(kind=kind, era=era, n=len(x), stocks=x.t.nunique())
        for n in (5, 20, 60):
            mu, tt, nd = tclust(x, f"s{n}")
            line[f"vsSPY_{n}d"] = f"{mu*100:+.2f}% (t {tt:.1f})"
        mu, tt, _ = tclust(x, "b20")
        line["vsBasket_20d"] = f"{mu*100:+.2f}% (t {tt:.1f})"
        line["win20"] = f"{(x.s20 > 0).mean()*100:.0f}%"
        line["median20"] = f"{x.s20.median()*100:+.2f}%"
        rows.append(line)
    E.to_pickle(f"/tmp/f345/ev_{kind[:12].replace(' ', '_').replace('/', '')}.pkl")

R = pd.DataFrame(rows)
pd.set_option("display.width", 250, "display.max_columns", 20)
print(R.to_string(index=False))

# after-a-drop subset for the main cluster definition (insiders buying into a 20%+ 60-day fall)
for kind in ["any buy >=$10k", "cluster: 2+ insiders in 30d"]:
    E = pd.read_pickle(f"/tmp/f345/ev_{kind[:12].replace(' ', '_').replace('/', '')}.pkl")
    for era, m in (("2008-18", (E.yr >= 2008) & (E.yr <= 2018)), ("2019-26", E.yr >= 2019)):
        for dd in (True, False):
            x = E[m & (E.after_drop == dd)]
            if len(x) < 3:
                continue
            mu, tt, nd = tclust(x, "s20")
            mu60, tt60, _ = tclust(x, "s60")
            print(f"{kind:30s} {era} after 20%+ drop={dd!s:5s} n={len(x):3d} 20d vs SPY {mu*100:+.2f}% (t {tt:.1f}) 60d {mu60*100:+.2f}% (t {tt60:.1f}) win {(x.s20>0).mean()*100:.0f}%")
