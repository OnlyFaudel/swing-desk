"""Explorer round 138 (beat anomaly_hunter, 2026-12-03): scan unusual-day types that the Pattern Lab has NOT tested yet,
using only Pattern Lab features rebuilt on OFFICIAL daily prices (data/daily, Alpaca SIP, 2016-2026), so the lab's own
2008-18 era stays an independent check of whatever gets queued.

Method copies pattern_lab.py: signal at the close, buy at the NEXT session's close, hold h sessions, no overlapping
trades per stock, return minus SPY over the same days, 0.2% round-trip cost, trades averaged per signal day, t-stat over
days. Eras here: 2016-20 and 2021-26. Tradeable: price >= $3 and 20-day average dollar volume >= $5M.
Gap = official overnight return (ron); intraday = official open-to-close return.

Run: python3 research/round138_anomaly_scan.py   (needs data/daily linked: python3 datarepo.py link ../swing-desk-data)
"""
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import officialdaily  # noqa: E402

NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
REL = [t for t in json.load(open(os.path.join(ROOT, "config.json")))["panic_rebound"]["related_universe"] if t not in NUC]
COST = 0.2


def build():
    names = sorted(set(NUC + REL + ["SPY", "^VIX"]))
    f = {k: officialdaily.load(names, "2016-01-01", None, k) for k in ("close", "high", "low", "volume", "ret", "ron")}
    ix, cols = f["close"].index, f["close"].columns
    f = {k: v.reindex(index=ix, columns=cols) for k, v in f.items()}
    # macro rows (Treasury/EIA) exist on some market holidays: keep only days SPY traded, or rolling windows go NaN
    keep = f["volume"]["SPY"].fillna(0) > 0
    f = {k: v[keep] for k, v in f.items()}
    ret, ron = f["ret"], f["ron"]
    vol = f["volume"]
    # zero-volume filler rows before a listing (desk fact 'Official daily prices ... filler rows') -> mask
    live = vol.fillna(0) > 0
    ret = ret.where(live)
    px = (1 + ret.fillna(0)).cumprod().where(live)  # adjusted price index
    day = ((1 + ret) / (1 + ron) - 1) * 100
    return f, px, ret * 100, ron * 100, day, live


def feats(f, px, r1, gap, intr, live):
    spy = px["SPY"]
    nb = [t for t in NUC if t in r1]
    b1 = r1[nb].mean(axis=1, skipna=True)
    bidx = (1 + b1.fillna(0) / 100).cumprod()
    b5 = bidx.pct_change(5) * 100
    rng = (f["high"] - f["low"]) / f["close"] * 100
    out = {
        "ret_1d": r1, "ret_5d": px.pct_change(5, fill_method=None) * 100, "gap": gap, "intraday": intr,
        "dist_20d": (px / px.rolling(20).mean() - 1) * 100,
        "dist_200d": (px / px.rolling(200).mean() - 1) * 100,
        "off_high_252d": (px / px.rolling(252, min_periods=120).max() - 1) * 100,
        "vol_ratio": f["volume"] / f["volume"].rolling(20).mean(),
        "range": rng, "range_ratio": rng / rng.rolling(20).mean(),
        "weekday": pd.DataFrame({t: px.index.weekday for t in px.columns}, index=px.index),
    }
    ctx = {"spy_ret_1d": r1["SPY"], "spy_dist_200d": (spy / spy.rolling(200).mean() - 1) * 100,
           "basket_ret_1d": b1, "basket_ret_5d": b5}
    for k, v in ctx.items():
        out[k] = pd.DataFrame({t: v for t in px.columns}, index=px.index)
    out["rel_5d"] = out["ret_5d"] - out["basket_ret_5d"]
    tradeable = (f["close"] >= 3) & ((f["close"] * f["volume"]).rolling(20).mean() >= 5e6) & live
    return out, tradeable


def test(F, tradeable, px, conds, h, names, claim):
    spy = px["SPY"].values
    idx = px.index
    rows = []
    for t in names:
        if t not in px:
            continue
        m = tradeable[t].fillna(False).values.copy()
        for c in conds:
            x = F[c[0]][t].values
            with np.errstate(invalid="ignore"):
                m &= {"<=": x <= c[2], ">=": x >= c[2], "==": x == c[2]}[c[1]]
        p = px[t].values
        nxt = -1
        for i in np.flatnonzero(m):
            if i < nxt or i + 1 + h >= len(idx):
                continue
            a, b = i + 1, i + 1 + h
            if np.isnan(p[a]) or np.isnan(p[b]):
                continue
            ex = (p[b] / p[a] - spy[b] / spy[a]) * 100 - COST
            rows.append((idx[i], t, ex))
            nxt = b
    d = pd.DataFrame(rows, columns=["date", "t", "ex"])
    if claim == "lags":
        d["ex"] = -d["ex"] - 2 * COST  # a 'lags' claim scores the shortfall; cost still charged once
    out = {}
    for lab, lo, hi in (("2016-20", "2016", "2020-12-31"), ("2021-26", "2021", "2099")):
        s = d[(d.date >= lo) & (d.date <= hi)].groupby("date").ex.mean()
        n = len(s)
        out[lab] = (n, round(s.mean(), 2) if n else None, round(s.mean() / s.std() * np.sqrt(n), 2) if n > 2 else None)
    s = d.groupby("date").ex.mean()
    out["all"] = (len(s), round(s.mean(), 2) if len(s) else None, round(s.mean() / s.std() * np.sqrt(len(s)), 2) if len(s) > 2 else None)
    return out, d


CANDS = [
    ("C1 leader in a falling group", [("basket_ret_5d", "<=", -8), ("rel_5d", ">=", 8)], 10, "beats"),
    ("C2 gap-and-fade", [("gap", ">=", 4), ("intraday", "<=", -4)], 5, "lags"),
    ("C3 volume dry-up after a crash", [("off_high_252d", "<=", -40), ("vol_ratio", "<=", 0.6), ("range_ratio", "<=", 0.7)], 20, "beats"),
    ("C4 near 52-week high, S&P uptrend", [("off_high_252d", ">=", -2), ("spy_dist_200d", ">=", 0)], 20, "beats"),
    ("C5 gapped down and kept falling", [("gap", "<=", -3), ("intraday", "<=", -3)], 5, "beats"),
    ("C6 Friday drop 5%+", [("weekday", "==", 4), ("ret_1d", "<=", -5)], 2, "beats"),
    ("C7 down on a group-up day", [("basket_ret_1d", ">=", 3), ("ret_1d", "<=", -1)], 5, "lags"),
    ("C8 high-volume thrust in a washout", [("ret_1d", ">=", 8), ("vol_ratio", ">=", 2), ("off_high_252d", "<=", -40)], 10, "beats"),
]

if __name__ == "__main__":
    f, px, r1, gap, intr, live = build()
    F, tradeable = feats(f, px, r1, gap, intr, live)
    print("data", px.index[0].date(), "->", px.index[-1].date(), "| nuclear", len(NUC), "related", len(REL))
    n_var = 0
    res = {}
    for name, conds, h, claim in CANDS:
        for uni, names in (("nuclear", NUC), ("related", REL)):
            o, d = test(F, tradeable, px, conds, h, names, claim)
            n_var += 1
            res[f"{name}|{uni}"] = o
            print(f"{name:38s} {uni:8s} h{h:<2d} {claim:5s} " + " | ".join(f"{k}: n {v[0]} avg {v[1]} t {v[2]}" for k, v in o.items()))
    print("variants", n_var)
    # who matches today (last date) for the candidates
    last = px.index[-1]
    for name, conds, h, claim in CANDS:
        hits = []
        for t in NUC + REL:
            if t not in px or not bool(tradeable[t].get(last, False)):
                continue
            ok = True
            for c in conds:
                x = F[c[0]][t].get(last, np.nan)
                ok &= bool({"<=": x <= c[2], ">=": x >= c[2], "==": x == c[2]}[c[1]])
            if ok:
                hits.append(t)
        print("today", last.date(), name, hits)
