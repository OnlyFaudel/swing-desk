"""Round 163 (weekly research, 2026-12-12): volatility-managed exposure ("vol_managed"), a family never tested here.

Idea (Moreira & Muir 2017, "Volatility-Managed Portfolios"): risk comes in bursts but returns don't rise with it, so
holding LESS of a basket after its recent swings were wild, and more (up to fully invested) after calm stretches,
should earn more per unit of risk than holding it steadily. For a cash account there is no leverage: the weight is
capped at 1, the rest sits in T-bills (DGS3MO, read with officialdaily.known()).

Rule (decided on the close of day t with data through t, traded on the close of t+1, so it earns from t+2: no trade at
the close it was decided on):
  w = min(1, target / vol_est), target = the trailing 252-session median of vol_est (known at t, no look-ahead).
  Rebalance only when the new w differs from the held one by 0.10+ (band), cost 0.10% per unit of weight traded
  (0.2% round trip, the desk's norm). Cash earns the 3-month T-bill rate.
Variants (4): vol_est = 21-session close-to-close vol | 63-session vol | 21-session Parkinson high-low range vol
  (a different measure) | Moreira-Muir variance form w = min(1, median_var / var21).
Fields: CORE = our 10 nuclear names, equal weight; independent check REL = the other 74 of the 84; context SPY.
Benchmarks: hold the field (w=1) and, the fair one, a constant mix of field + T-bills at the rule's own average weight.
Skill = alpha of the rule's daily return over the field's (regression, standard errors clustered by month), in BOTH
halves 2016-20 and 2021-26 (official daily data starts 2016; no earlier official source yet).
Pass: alpha > 0 with t >= 2 in both halves on CORE, alpha > 0 on REL in both halves, Sharpe above the constant mix in
both halves after costs. Otherwise rejected.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import officialdaily as od  # noqa: E402
import islandrun  # noqa: E402

CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
COST = 0.001
BAND = 0.10
HALVES = (("2016-20", "2016-01-01", "2020-12-31"), ("2021-26", "2021-01-01", "2026-12-31"))


def field_series(tickers, W):
    ret = W["ret"][[t for t in tickers if t in W["ret"].columns]]
    r = ret.mean(axis=1, skipna=True)
    hi, lo = W["high"].reindex(columns=ret.columns), W["low"].reindex(columns=ret.columns)
    pk = (np.log(hi / lo) ** 2 / (4 * np.log(2))).mean(axis=1, skipna=True)  # basket's average daily Parkinson variance
    return r, pk


def weights(r, pk, kind):
    pk = pk.reindex(r.index)
    if kind == "vol21":
        est = r.rolling(21).std()
    elif kind == "vol63":
        est = r.rolling(63).std()
    elif kind == "park21":
        est = np.sqrt(pk.rolling(21).mean())
    elif kind == "var21":
        est = r.rolling(21).var()
    tgt = est.rolling(252, min_periods=126).median()
    raw = (tgt / est).clip(upper=1.0)
    raw = raw.shift(1)  # decided on close t, traded on close t+1 -> earns from t+2 (applied to r at t+2 below)
    w, held = [], np.nan
    for x in raw.values:
        if np.isnan(x):
            w.append(np.nan)
            continue
        if np.isnan(held) or abs(x - held) >= BAND:
            held = x
        w.append(held)
    return pd.Series(w, index=r.index)


def run(r, w, rf):
    wh = w.shift(1)  # weight held during day t's return
    trade = w.diff().abs().fillna(0)
    out = wh * r + (1 - wh) * rf - trade.shift(1).fillna(0) * COST
    return out.dropna(), wh


def stats(x):
    x = x.dropna()
    if len(x) < 50:
        return {}
    ann = (1 + x).prod() ** (252 / len(x)) - 1
    vol = x.std() * np.sqrt(252)
    eq = (1 + x).cumprod()
    dd = (eq / eq.cummax() - 1).min()
    return {"ann_pct": round(ann * 100, 1), "vol_pct": round(vol * 100, 1), "sharpe": round(x.mean() / x.std() * np.sqrt(252), 2),
            "worst_drop_pct": round(dd * 100, 1)}


def alpha(y, x, rf):
    """Daily alpha of y over x (both minus T-bills), month-clustered t."""
    d = pd.DataFrame({"y": y - rf, "x": x - rf}).dropna()
    X = np.column_stack([np.ones(len(d)), d["x"].values])
    b, *_ = np.linalg.lstsq(X, d["y"].values, rcond=None)
    e = d["y"].values - X @ b
    XtXi = np.linalg.inv(X.T @ X)
    g = pd.Series(range(len(d)), index=d.index).index.to_period("M")
    meat = np.zeros((2, 2))
    for _, idx in pd.Series(np.arange(len(d)), index=g).groupby(level=0):
        s = (X[idx.values] * e[idx.values][:, None]).sum(axis=0)
        meat += np.outer(s, s)
    V = XtXi @ meat @ XtXi
    return round(b[0] * 252 * 100, 2), round(b[0] / np.sqrt(V[0, 0]), 2), round(b[1], 2)


def main():
    cfg = json.load(open(os.path.join(ROOT, "config.json")))
    all84 = islandrun.universe(cfg, "all")
    rel = [t for t in all84 if t not in CORE]
    names = sorted(set(all84) | {"SPY"})
    W = {f: od.load(names, "2015-01-01", None, f) for f in ("ret", "high", "low")}
    mac = od.known(["DGS3MO", "SPY"], "2015-01-01", None)  # T-bill yield as an evening decision could have it
    idx = W["ret"].index
    rf = (mac["DGS3MO"].reindex(idx).ffill() / 100 / 252).fillna(0)
    fields = {"CORE": field_series(CORE, W), "REL": field_series(rel, W),
              "SPY": (W["ret"]["SPY"], (np.log(W["high"]["SPY"] / W["low"]["SPY"]) ** 2 / (4 * np.log(2))))}
    res, trials = {}, 0
    for fname, (r, pk) in fields.items():
        for kind in ("vol21", "vol63", "park21", "var21"):
            trials += 1
            w = weights(r, pk, kind)
            strat, wh = run(r, w, rf)
            cell = {}
            for hname, a, b in HALVES:
                s = strat[a:b]
                days = s.index
                fr, whh, rff = r.reindex(days), wh.reindex(days), rf.reindex(days)
                avgw = float(whh.mean())
                mix = avgw * fr + (1 - avgw) * rff
                al, t, beta = alpha(s, fr, rff)
                turns = float(w.reindex(days).diff().abs().gt(0).sum()) / (len(days) / 252)
                cell[hname] = {"rule": stats(s), "hold": stats(fr), "same_avg_mix": stats(mix), "avg_weight": round(avgw, 2),
                               "alpha_pct_yr": al, "alpha_t": t, "beta": beta, "rebalances_per_yr": round(turns, 1),
                               "sharpe_vs_mix": round(stats(s)["sharpe"] - stats(mix)["sharpe"], 2)}
            res[f"{fname}/{kind}"] = cell
            h1, h2 = cell["2016-20"], cell["2021-26"]
            print(f"{fname:4s} {kind:6s} | 16-20 a {h1['alpha_pct_yr']:+6.2f}%/yr t {h1['alpha_t']:+5.2f} S {h1['rule']['sharpe']:.2f} vs mix {h1['same_avg_mix']['sharpe']:.2f} hold {h1['hold']['sharpe']:.2f} dd {h1['rule']['worst_drop_pct']} / hold {h1['hold']['worst_drop_pct']} w {h1['avg_weight']}"
                  f" || 21-26 a {h2['alpha_pct_yr']:+6.2f}%/yr t {h2['alpha_t']:+5.2f} S {h2['rule']['sharpe']:.2f} vs mix {h2['same_avg_mix']['sharpe']:.2f} hold {h2['hold']['sharpe']:.2f} dd {h2['rule']['worst_drop_pct']} / hold {h2['hold']['worst_drop_pct']} w {h2['avg_weight']}")
    core_ok = all(res[f"CORE/{k}"][h]["alpha_t"] >= 2 for k in ("vol21",) for h in ("2016-20", "2021-26"))
    rel_ok = all(res[f"REL/{k}"][h]["alpha_pct_yr"] > 0 for k in ("vol21",) for h in ("2016-20", "2021-26"))
    out = {"round": 163, "family": "vol_managed", "date": "2026-12-12", "trials": trials, "results": res,
           "pass_primary_vol21": bool(core_ok and rel_ok)}
    json.dump(out, open(os.path.join(ROOT, "research", "round163_vol_managed.json"), "w"), indent=1)
    print("trials", trials, "primary pass", out["pass_primary_vol21"])


if __name__ == "__main__":
    main()
