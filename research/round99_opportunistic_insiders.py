"""Round 99 (Creator, thread 1: insiders). Routine vs opportunistic insiders (Cohen, Malloy & Pomorski 2012).

Our earlier insider tests (round 66) lumped every Form 4 together: buys failed, sells did not predict drops. The best-known
academic refinement says most insider trades are ROUTINE (the same person trades in the same calendar month every year:
bonus vesting, tax, diversification) and carry no information, while OPPORTUNISTIC trades (the rest) do: opportunistic buys
predict gains and opportunistic sells predict losses. Untested on the desk until now.

Classification (as in the paper, computed at the start of each calendar year Y from that insider's own past trades only):
  - needs at least one trade in each of Y-3, Y-2, Y-1 (any of our ~80 universe tickers; insider = SEC owner CIK)
  - ROUTINE if some calendar month has a trade in all three of those years, else OPPORTUNISTIC
  - no 3-year history -> UNCLASSIFIED (reported, not used as the signal)
Source: research/insider_trades_edgar.csv.gz (SEC Insider Transactions Data Sets 2006 Q1 - 2026 Q3: every open-market buy,
officer/director sales >= $10k). Signal date = Form 4 FILING date (the public moment). Filing time of day is not in the data,
so entry = close of the first session AFTER the filing date (no look-ahead even for after-close filings).

Prices: official only. data/daily is not on main yet, so daily closes come from the repo's Alpaca 15-minute bars
(data/candles15, last bar of each day), which hold our 13 core names + SPY since 2016. Unadjusted closes: day moves over
+-45% are treated as split artefacts and zeroed. U.S. Form 4 filers among them: UEC UUUU LEU BWXT CEG VST TLN OKLO SMR NNE
(CCJ, NXE, DNN insiders report in Canada). Eras 2016-20 and 2021-26 (no official prices before 2016).

Measures: excess return vs SPY (and, as the independent check, vs the equal-weight of the other core names) over 10/20/60
sessions, minus 0.2% round-trip cost (applied to the buy side; for sells the prediction is a NEGATIVE excess, cost not
applied). Same-day signals averaged first (one observation per entry day), t over entry days; a second t uses one
observation per calendar month (overlap check). Baseline = all core-name days. Signal events: one per ticker per filing
date per class; a 'cluster' variant needs 2+ distinct opportunistic insiders in the same ticker within 30 days.

When data/daily exists (VM backfill), the same script automatically widens to every ticker in the insider file that has
official prices (set R99_CANDLES=1 to force the 13-name candle version).

Run: python3 research/round99_opportunistic_insiders.py      -> prints tables, writes research/round99_opportunistic_insiders.json
"""
import glob
import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CORE = ["BWXT", "CCJ", "CEG", "DNN", "LEU", "NNE", "NXE", "OKLO", "SMR", "TLN", "UEC", "UUUU", "VST"]
COST = 0.002
HOLDS = (10, 20, 60)


def closes():
    """Daily returns. Uses data/daily (official adjusted ret, whole insider universe) once the VM has written it;
    until then the 15-minute bars of the 13 core names."""
    global CORE
    if os.path.isdir(os.path.join(ROOT, "data/daily")) and os.environ.get("R99_CANDLES") != "1":
        import sys
        sys.path.insert(0, ROOT)
        import officialdaily
        tick = sorted(pd.read_csv(os.path.join(HERE, "insider_trades_edgar.csv.gz"), usecols=["ticker"]).ticker.unique())
        R = officialdaily.load(tick + ["SPY"], "2016-01-01", None, "ret")
        CORE = [c for c in tick if c in R.columns and c != "SPY"]
        return R
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data/candles15/20*.csv.gz"))):
        d = pd.read_csv(f, usecols=["t", "ts", "close"])
        d["day"] = d.ts.str[:10]
        out.append(d.sort_values("ts").groupby(["t", "day"]).close.last().reset_index())
    C = pd.concat(out).pivot(index="day", columns="t", values="close")
    C.index = pd.to_datetime(C.index)
    R = C.pct_change(fill_method=None)
    R[R.abs() > 0.45] = 0.0          # split artefacts in unadjusted bars
    return R


def classify(ins):
    """Label each trade routine / opportunistic / unclassified from the insider's trades in the 3 prior calendar years."""
    ins = ins.copy()
    ins["fd"] = pd.to_datetime(ins.filed)
    ins["td"] = pd.to_datetime(ins.traded, errors="coerce").fillna(ins.fd)
    ins["y"] = ins.td.dt.year
    ins["m"] = ins.td.dt.month
    hist = ins.groupby(["owner_cik", "y"]).m.apply(set).to_dict()
    lab = {}
    for (cik, y) in ins.groupby(["owner_cik", "y"]).size().index:
        prev = [hist.get((cik, y - k)) for k in (1, 2, 3)]
        if any(p is None for p in prev):
            lab[(cik, y)] = "unclassified"
        else:
            lab[(cik, y)] = "routine" if prev[0] & prev[1] & prev[2] else "opportunistic"
    ins["cls"] = [lab[(c, y)] for c, y in zip(ins.owner_cik, ins.y)]
    return ins


def events(ins, R):
    days = R.index
    rows = []
    sub = ins[ins.ticker.isin(CORE)]
    for (t, fd, code, cls), g in sub.groupby(["ticker", "filed", "code", "cls"]):
        if t not in R.columns:
            continue
        i = days.searchsorted(pd.Timestamp(fd), side="right")       # first session after the filing date
        if i >= len(days) or pd.isna(R[t].iloc[i]):
            continue
        rows.append(dict(t=t, filed=fd, code=code, cls=cls, usd=g.usd.sum(), n_ins=g.owner_cik.nunique(),
                         ciks=tuple(sorted(g.owner_cik.unique())), i=i, entry=days[i]))
    E = pd.DataFrame(rows)
    # cluster flag: 2+ distinct opportunistic insiders, same ticker and side, within 30 days up to this filing
    E["cluster"] = False
    for (t, code), g in E[E.cls == "opportunistic"].groupby(["t", "code"]):
        g = g.sort_values("entry")
        for idx, r in g.iterrows():
            w = g[(g.entry <= r.entry) & (g.entry > r.entry - pd.Timedelta(days=30))]
            E.loc[idx, "cluster"] = len(set(c for cs in w.ciks for c in cs)) >= 2
    return E


def fwd(R, peers=False):
    """Forward cumulative excess return from the close of day i over h sessions, per ticker (dates x tickers)."""
    L = np.log1p(R.fillna(0.0))
    out = {}
    for h in HOLDS:
        cum = L[::-1].rolling(h, min_periods=h).sum()[::-1].shift(-1)       # sum of logs over days i+1 .. i+h
        simple = np.expm1(cum)
        avail = R.notna()[::-1].rolling(h, min_periods=h).sum()[::-1].shift(-1) == h
        simple = simple.where(avail)
        if peers:
            core = [c for c in CORE if c in simple.columns]
            ew = simple[core]
            tot = ew.sum(axis=1)
            cnt = ew.notna().sum(axis=1)
            bench = pd.DataFrame({c: (tot - ew[c].fillna(0)) / (cnt - ew[c].notna()) for c in core})
            out[h] = simple[core] - bench
        else:
            out[h] = simple.sub(simple["SPY"], axis=0)
    return out


def stat(vals, dates):
    s = pd.Series(vals, index=pd.to_datetime(dates)).dropna()
    if len(s) == 0:
        return dict(n=0)
    g = s.groupby(level=0).mean()
    gm = s.groupby(s.index.to_period("M")).mean()
    t = g.mean() / g.std() * np.sqrt(len(g)) if len(g) > 2 and g.std() > 0 else np.nan
    tm = gm.mean() / gm.std() * np.sqrt(len(gm)) if len(gm) > 2 and gm.std() > 0 else np.nan
    return dict(n=int(len(g)), mean=round(float(g.mean()) * 100, 2), med=round(float(g.median()) * 100, 2),
                up=round(float((g > 0).mean()) * 100), t=round(float(t), 2), t_month=round(float(tm), 2))


def main():
    R = closes()
    ins = classify(pd.read_csv(os.path.join(HERE, "insider_trades_edgar.csv.gz")))
    E = events(ins, R)
    F = {"spy": fwd(R), "peers": fwd(R, peers=True)}
    for b, FF in F.items():
        for h in HOLDS:
            E[f"{b}{h}"] = [FF[h][t].iloc[i] if t in FF[h].columns else np.nan for t, i in zip(E.t, E.i)]
    E["era"] = np.where(E.entry.dt.year <= 2020, "2016-20", "2021-26")
    # baseline: every core-name day (excess vs SPY), per era
    base = {}
    for h in HOLDS:
        X = F["spy"][h][[c for c in CORE if c in R.columns]]
        for era, (a, z) in {"2016-20": ("2016", "2020"), "2021-26": ("2021", "2026")}.items():
            v = X.loc[a:z].stack()
            base[f"{era} {h}d"] = round(float(v.mean()) * 100, 2)

    sets = {
        "buys opportunistic": (E.code == "P") & (E.cls == "opportunistic"),
        "buys opportunistic cluster(2+)": (E.code == "P") & (E.cls == "opportunistic") & E.cluster,
        "buys routine": (E.code == "P") & (E.cls == "routine"),
        "buys unclassified": (E.code == "P") & (E.cls == "unclassified"),
        "sells opportunistic": (E.code == "S") & (E.cls == "opportunistic"),
        "sells opportunistic >=$250k": (E.code == "S") & (E.cls == "opportunistic") & (E.usd >= 250e3),
        "sells opportunistic cluster(2+)": (E.code == "S") & (E.cls == "opportunistic") & E.cluster,
        "sells routine": (E.code == "S") & (E.cls == "routine"),
        "sells unclassified": (E.code == "S") & (E.cls == "unclassified"),
    }
    res = {"baseline_mean_excess_vs_spy_pct": base, "cells": {}}
    pd.set_option("display.width", 220)
    print("baseline (all core-name days, mean excess vs SPY %):", base)
    for name, m in sets.items():
        S = E[m]
        cell = {}
        for era in ("2016-20", "2021-26", "all"):
            Se = S if era == "all" else S[S.era == era]
            for b in ("spy", "peers"):
                for h in HOLDS:
                    v = Se[f"{b}{h}"] - (COST if name.startswith("buys") else 0.0)
                    cell[f"{era} {b} {h}d"] = stat(v.values, Se.entry.values)
        res["cells"][name] = cell
        print(f"\n== {name}  (events {m.sum()}, tickers {sorted(S.t.unique())})")
        for k, v in cell.items():
            if v.get("n"):
                print(f"   {k:22s} n {v['n']:4d}  mean {v['mean']:+6.2f}%  med {v['med']:+6.2f}%  up {v['up']:3d}%  "
                      f"t {v['t']:+5.2f}  t(month) {v['t_month']:+5.2f}")
    # current opportunistic flow (latest classified trades in the data set, for context)
    rec = ins[(ins.ticker.isin(CORE)) & (ins.filed >= "2026-07-01")]
    res["recent_2026H2"] = rec.groupby(["ticker", "code", "cls"]).agg(n=("usd", "size"), usd=("usd", "sum"),
                                                                       insiders=("owner_cik", "nunique")
                                                                       ).reset_index().to_dict("records")
    print("\nrecent (filed Jul-Sep 2026):")
    print(pd.DataFrame(res["recent_2026H2"]).to_string(index=False))
    res["class_counts_core"] = ins[ins.ticker.isin(CORE)].groupby(["code", "cls"]).size().unstack(fill_value=0).to_dict()
    res["variants"] = len(sets) * 3 * 2
    json.dump(res, open(os.path.join(HERE, "round99_opportunistic_insiders.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
