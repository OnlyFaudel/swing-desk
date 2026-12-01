"""Round 112 (Creator, thread 1 -> idea lab): does SECTOR-WIDE insider buying time our nuclear/uranium/power basket?

Earlier rounds tested insider trades stock by stock (rejected: 'Buying after insider purchases', round 99 routine vs
opportunistic). This asks the aggregate question from the literature (Seyhun 1988, Lakonishok-Lee 2001: insiders as a
group buy before market rebounds): when many insiders across our whole 80-stock energy/power/infra universe buy in the
open market at once, does our core basket do better over the next 20/60 sessions?

Data: research/insider_trades_edgar.csv.gz (SEC Insider Transactions Data Sets, Form 4 2006 - 2026 Q3), officers and
directors only, open-market buys (code P) and sales (S) >= $10k. A filing counts from the session AFTER its filing date
(filings land until 22:00 ET), entry at that session's close. Prices: officialdaily (Alpaca SIP daily, adjusted ret), 2016 on.

Signals (computed each session t from filings dated <= t-1):
  buyers30  distinct (insider, stock) buyers in the last 30 calendar days
  breadth30 distinct stocks with an insider buy in the last 30 days
  npr60     buyers / (buyers + sellers), distinct insiders, last 60 days (net purchase ratio)
Each is turned into a percentile vs its own prior 504 sessions (no look-ahead). Events: percentile >= 0.90 (and 0.80),
non-overlapping per hold. Targets: equal-weight core basket (13 names, whichever were listed), vs SPY, and vs the
same basket's all-days average. Eras 2016-20 and 2021-26 (no official prices before 2016). Confound check: insider buying
spikes in sell-offs, so the same test is run inside 'basket down >= 15% over 60 sessions' days only.
Output: research/round112_insider_breadth.json
"""
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import officialdaily  # noqa: E402

CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE"]
COST = 0.002
HOLDS = [20, 60]


def load_insiders():
    d = pd.read_csv(os.path.join(ROOT, "research", "insider_trades_edgar.csv.gz"))
    d = d[(d["officer"] | d["director"]) & d["code"].isin(["P", "S"]) & (d["usd"] >= 10_000)].copy()
    d["filed"] = pd.to_datetime(d["filed"])
    return d


def signals(ins, days):
    out = {}
    buys = ins[ins.code == "P"]
    sells = ins[ins.code == "S"]
    for t in days:
        last = t - pd.Timedelta(days=1)  # filings dated <= t-1 (calendar), entry at t close
        b30 = buys[(buys.filed > last - pd.Timedelta(days=30)) & (buys.filed <= last)]
        b60 = buys[(buys.filed > last - pd.Timedelta(days=60)) & (buys.filed <= last)]
        s60 = sells[(sells.filed > last - pd.Timedelta(days=60)) & (sells.filed <= last)]
        nb = b60.owner_cik.astype(str).add(b60.ticker).nunique()
        ns = s60.owner_cik.astype(str).add(s60.ticker).nunique()
        out[t] = {"buyers30": b30.owner_cik.astype(str).add(b30.ticker).nunique(),
                  "breadth30": b30.ticker.nunique(),
                  "npr60": nb / (nb + ns) if nb + ns else np.nan}
    return pd.DataFrame.from_dict(out, orient="index")


def pct_rank(s, win=504):
    vals = s.values
    out = np.full(len(vals), np.nan)
    for i in range(win, len(vals)):
        w = vals[i - win:i]
        w = w[~np.isnan(w)]
        if len(w) > 100 and not np.isnan(vals[i]):
            out[i] = (w < vals[i]).mean() + 0.5 * (w == vals[i]).mean()
    return pd.Series(out, index=s.index)


def tstat(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if len(x) < 3 or x.std(ddof=1) == 0:
        return float("nan")
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))


def main():
    ins = load_insiders()
    ret = officialdaily.load(CORE + ["SPY"], "2014-01-01", "2026-12-31", "ret")
    ret = ret.dropna(how="all")
    basket = ret[[c for c in CORE if c in ret]].mean(axis=1, skipna=True)
    spy = ret["SPY"]
    days = ret.index
    # signal series on a business-day calendar back to 2012 so the 2016 percentiles have a 2-year history
    cal = pd.bdate_range("2013-01-01", days[-1])
    sig = signals(ins, cal)
    pr = sig.apply(pct_rank)
    pr = pr.reindex(days)
    sig = sig.reindex(days)
    lvl = (1 + basket).cumprod()
    dd60 = lvl / lvl.shift(60) - 1
    data_end = ins.filed.max()

    def fwd(series, h):
        c = (1 + series).cumprod()
        return c.shift(-h) / c - 1

    res = {"about": __doc__.strip().splitlines()[0], "insider_data_end": str(data_end.date()), "cells": []}
    eras = {"2016-20": ("2016-01-01", "2020-12-31"), "2021-26": ("2021-01-01", "2026-12-31")}
    fb = {h: fwd(basket, h) for h in HOLDS}
    fs = {h: fwd(spy, h) for h in HOLDS}
    n_cells = 0
    rows = []
    for name in ["buyers30", "breadth30", "npr60"]:
        for thr in [0.9, 0.8]:
            for cond in ["all", "selloff"]:
                for h in HOLDS:
                    for era, (a, b) in eras.items():
                        n_cells += 1
                        mask = (days >= a) & (days <= b) & (days <= data_end)
                        base_mask = mask & fb[h].notna()
                        if cond == "selloff":
                            base_mask = base_mask & (dd60 <= -0.15)
                        hit = base_mask & (pr[name] >= thr)
                        # non-overlapping entries
                        ent, last = [], None
                        for d in days[hit]:
                            if last is None or days.get_loc(d) - days.get_loc(last) >= h:
                                ent.append(d)
                                last = d
                        r = fb[h].loc[ent] - COST
                        x = (fb[h] - fs[h]).loc[ent] - COST
                        bl = (fb[h] - fs[h])[base_mask].mean() - COST
                        rows.append({"signal": name, "pct": thr, "cond": cond, "hold": h, "era": era,
                                     "n": len(ent), "abs": r.mean(), "vs_spy": x.mean(), "t_vs_spy": tstat(x),
                                     "base_vs_spy": bl, "edge": x.mean() - bl, "win": (x > 0).mean() if len(x) else np.nan,
                                     "dates": [str(d.date()) for d in ent][:40]})
    df = pd.DataFrame(rows)
    pd.set_option("display.width", 220)
    print(df.drop(columns="dates").round(4).to_string())
    # monthly (non-overlapping) correlation of month-end percentile with next-month basket-vs-SPY
    me = pr.resample("ME").last()
    mret = ((1 + basket).resample("ME").prod() - 1) - ((1 + spy).resample("ME").prod() - 1)
    corr = {}
    for name in ["buyers30", "breadth30", "npr60"]:
        for era, (a, b) in eras.items():
            z = pd.DataFrame({"s": me[name], "y": mret.shift(-1)}).loc[a:min(b, str(data_end.date()))].dropna()
            n_cells += 1
            rho = z.s.corr(z.y)
            corr[f"{name} {era}"] = {"n_months": len(z), "corr": rho,
                                    "t": rho * np.sqrt((len(z) - 2) / (1 - rho ** 2)) if len(z) > 3 else None,
                                    "top_quintile_next_month": z.y[z.s >= 0.8].mean(), "rest": z.y[z.s < 0.8].mean()}
    # independent check: the insiders' own 80-stock universe (equal weight) vs SPY, same month-end test
    uni = sorted(ins.ticker.unique())
    uret = officialdaily.load(uni, "2016-01-01", "2026-12-31", "ret").mean(axis=1, skipna=True)
    mu = ((1 + uret).resample("ME").prod() - 1) - ((1 + spy).resample("ME").prod() - 1)
    for name in ["buyers30", "breadth30", "npr60"]:
        for era, (a, b) in eras.items():
            z = pd.DataFrame({"s": me[name], "y": mu.shift(-1)}).loc[a:min(b, str(data_end.date()))].dropna()
            n_cells += 1
            rho = z.s.corr(z.y)
            corr[f"universe80 {name} {era}"] = {"n_months": len(z), "corr": rho,
                                               "t": rho * np.sqrt((len(z) - 2) / (1 - rho ** 2)),
                                               "top_quintile_next_month": z.y[z.s >= 0.8].mean(), "rest": z.y[z.s < 0.8].mean()}
    print(json.dumps(corr, indent=1, default=float))
    res["cells"] = json.loads(df.to_json(orient="records"))
    res["monthly"] = corr
    res["n_variants"] = n_cells
    res["recent_signal"] = {str(k.date()): v for k, v in sig.dropna().iloc[-5:].to_dict(orient="index").items()}
    res["recent_pct"] = {str(k.date()): v for k, v in pr.dropna().iloc[-5:].to_dict(orient="index").items()}
    json.dump(res, open(os.path.join(ROOT, "research", "round112_insider_breadth.json"), "w"), indent=1, default=float)
    print("variants", n_cells)


if __name__ == "__main__":
    main()
