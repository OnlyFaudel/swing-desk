"""Round 151 (Explorer, beat leveraged_products, 2026-12-05): do leveraged single-stock ETFs push our names into the close?

A 2x daily fund must trade L*(L-1) = 2 times its assets times the stock's move, in the SAME direction as the move, near
the close, every day (a -2x fund 6 times). If these funds are big next to a stock's closing volume, the last 30 minutes
should continue the day's move, and part of it should reverse overnight. The desk buys sharp drops at ~3:30-3:40 PM, so a
push lower into the close would mean buying at the close is cheaper.

Data: official 15-minute candles (data/candles15, Alpaca, 2016 on). For each stock and day:
  x = previous session's last price -> today's 3:30 PM price (%)
  y = 3:30 PM -> the close (%), minus SPY's over the same 30 minutes
  z = the close -> next session's open (%), minus SPY's
Signal days: |x| >= THR. Continuation = sign(x) * y. Days are clustered (averaged per day) before the t-stat.
Eras: 2016-20, 2021-24 (no leveraged funds on these names), 2025-26 (the funds exist). No look-ahead: x is known at 3:30.
Run: python3 research/round151_leveraged_etf_close.py   (price files must be linked: python3 datarepo.py link ...)
"""
import glob, json, math, os, sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WITH = ["OKLO", "SMR", "NNE", "CEG", "VST", "CCJ", "LEU"]  # names with 2x funds (see the desk fact for the list)
WITHOUT = ["BWXT", "DNN", "UEC", "NXE", "UUUU", "TLN"]  # control group
ERAS = (("2016-20", "2016-01-01", "2020-12-31"), ("2021-24", "2021-01-01", "2024-12-31"),
        ("2025-26", "2025-01-01", "2026-12-31"))


def build():
    rows = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "candles15", "*.csv.gz"))):
        d = pd.read_csv(f, usecols=["t", "ts", "open", "close", "volume"])
        d["date"] = d.ts.str[:10]
        d["hm"] = d.ts.str[11:]
        g = d.groupby(["t", "date"])
        a = pd.DataFrame({"open": g.open.first(), "close": g.close.last(), "nbar": g.close.size(),
                          "lastbar": g.hm.last(), "vol": g.volume.sum()})
        p = d[d.hm == "15:15"].set_index(["t", "date"]).close.rename("p330")
        lv = d[d.hm >= "15:30"].groupby(["t", "date"]).volume.sum().rename("vol30")
        rows.append(a.join(p).join(lv))
    a = pd.concat(rows).reset_index().sort_values(["t", "date"])
    a = a[(a.nbar >= 20) & (a.lastbar == "15:45")]  # full sessions only (drops half days and thin days)
    a["prev"] = a.groupby("t").close.shift(1)
    a["nopen"] = a.groupby("t").open.shift(-1)
    a["x"] = (a.p330 / a.prev - 1) * 100
    a["y"] = (a.close / a.p330 - 1) * 100
    a["z"] = (a.nopen / a.close - 1) * 100
    a["share30"] = a.vol30 / a.vol * 100
    s = a[a.t == "SPY"].set_index("date")[["y", "z"]].rename(columns={"y": "sy", "z": "sz"})
    a = a[a.t != "SPY"].join(s, on="date")
    a["y"] -= a.sy
    a["z"] -= a.sz
    return a[(a.x.abs() < 60)].dropna(subset=["x", "y"])


def stat(v):
    v = v.dropna()
    n = len(v)
    if n < 3:
        return {"n": int(n), "mean": None, "t": None}
    return {"n": int(n), "mean": round(float(v.mean()), 3), "t": round(float(v.mean() / (v.std(ddof=1) / math.sqrt(n))), 2),
            "pos": round(float((v > 0).mean()) * 100)}


def cell(a, grp, side, thr, lo, hi):
    d = a[a.t.isin(grp) & (a.date >= lo) & (a.date <= hi)]
    d = d[d.x <= -thr] if side == "down" else d[d.x >= thr]
    sg = -1 if side == "down" else 1
    cont = (d.y * sg).groupby(d.date).mean()  # continuation into the close, per day
    rev = (d.z * -sg).groupby(d.date).mean()  # overnight reversal of the day's direction, per day
    return {"into_close": stat(cont), "overnight_reversal": stat(rev), "raw_y": stat(d.y.groupby(d.date).mean()),
            "share30": round(float(d.share30.mean()), 1) if len(d) else None}


def main():
    a = build()
    out = {"variants": 0, "cells": {}}
    for gname, grp in (("with_2x_funds", WITH), ("without", WITHOUT)):
        for side in ("down", "up"):
            for thr in (5, 8):
                for en, lo, hi in ERAS:
                    k = f"{gname}|{side}|{thr}|{en}"
                    out["cells"][k] = cell(a, grp, side, thr, lo, hi)
                out["variants"] += 1
    # slope of y on x, all days, per era and group (does the last half hour follow the day?)
    for gname, grp in (("with_2x_funds", WITH), ("without", WITHOUT)):
        for en, lo, hi in ERAS:
            d = a[a.t.isin(grp) & (a.date >= lo) & (a.date <= hi)]
            if len(d) > 50:
                b = np.polyfit(d.x, d.y, 1)[0]
                out["cells"][f"slope|{gname}|{en}"] = {"n": int(len(d)), "slope_y_on_x": round(float(b), 4),
                                                      "share30_all_days": round(float(d.share30.mean()), 1)}
        out["variants"] += 1
    # per stock, fund era only, down days 5%+
    for t in WITH + WITHOUT:
        out["cells"][f"stock|{t}|down|5|2025-26"] = cell(a, [t], "down", 5, "2025-01-01", "2026-12-31")
    out["variants"] += 1
    # 2026 only (the funds were largest), down 5%+
    for gname, grp in (("with_2x_funds", WITH), ("without", WITHOUT)):
        out["cells"][f"{gname}|down|5|2026"] = cell(a, grp, "down", 5, "2026-01-01", "2026-12-31")
        out["cells"][f"{gname}|up|5|2026"] = cell(a, grp, "up", 5, "2026-01-01", "2026-12-31")
    out["variants"] += 2
    json.dump(out, open(os.path.join(ROOT, "research", "round151_leveraged_etf_close.json"), "w"), indent=1)
    for k, v in out["cells"].items():
        print(k, json.dumps(v))
    print("variants", out["variants"])


if __name__ == "__main__":
    sys.exit(main())
