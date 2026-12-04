"""Night Shift round 140 (2026-12-04): independent check of the Pattern Lab's "promising" verdict on exp-20261203-1,
"gap-up fade bought back": a nuclear stock gaps up 4%+ and closes 4%+ below its open -> beats the S&P over 5 sessions
(Explorer round 138; lab 2008-26: 79 days, +3.01%, t 2.5).

What this adds (written separately from round 138, on OFFICIAL daily prices 2016-2026, data/daily):
  1. the benchmark: vs SPY, vs the other nuclear names (is it the stock or the group?), and beta-adjusted;
  2. the whole path, 1-20 sessions, not only the 5 the claim uses;
  3. the entry: next close (lab), next open, the signal close itself;
  4. placebos: gap-up that HELD, big day-session fall WITHOUT the gap, any 8%+ range day;
  5. other stocks: the 5 newer nuclear names, the 74 related names, every stock in the official universe;
  6. fragility: by ticker, by year, without the best days, median, clustered by day and by month.
House rules: signal known at the close, no overlapping trades per stock, 0.2% round-trip cost, $3+ and $5M/day,
2016-20 and 2021-26 reported separately (no official data before 2016).

Run: python3 research/round140_gapfade_check.py   (needs: python3 datarepo.py link ../swing-desk-data)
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
NEW = ["OKLO", "SMR", "NNE", "LTBR", "ASPI"]
REL = [t for t in json.load(open(os.path.join(ROOT, "config.json")))["panic_rebound"]["related_universe"] if t not in NUC + NEW]
ALL = [t for t in json.load(open(os.path.join(ROOT, "research", "official_universe.json")))["tickers"]]
COST = 0.2
N_VARIANTS = 0


def build():
    names = sorted(set(ALL + NUC + NEW + REL + ["SPY"]))
    f = {k: officialdaily.load(names, "2016-01-01", None, k) for k in ("close", "volume", "ret", "ron")}
    ix, cols = f["close"].index, f["close"].columns
    f = {k: v.reindex(index=ix, columns=cols) for k, v in f.items()}
    keep = f["volume"]["SPY"].fillna(0) > 0          # drop macro-only holiday rows
    f = {k: v[keep] for k, v in f.items()}
    live = f["volume"].fillna(0) > 0                 # drop zero-volume filler rows before a listing
    ret, ron = f["ret"].where(live), f["ron"].where(live)
    px = (1 + ret.fillna(0)).cumprod().where(live)   # adjusted close index
    opn = px.shift(1) * (1 + ron)                    # adjusted open
    intr = ((1 + ret) / (1 + ron) - 1) * 100
    ok = (f["close"] >= 3) & ((f["close"] * f["volume"]).rolling(20).mean() >= 5e6) & live
    return px, opn, ret, ron * 100, intr, ok


def trades(D, names, mask_fn, h=5, entry="next_close", bench="spy"):
    """One row per trade: signal date, ticker, % return minus the benchmark minus cost."""
    global N_VARIANTS
    N_VARIANTS += 1
    px, opn, ret, gap, intr, ok = D
    idx = px.index
    spy_c, spy_o = px["SPY"].values, opn["SPY"].values
    nb = [t for t in NUC if t in ret]
    rows = []
    for t in names:
        if t not in px or t == "SPY":
            continue
        m = (ok[t].fillna(False) & mask_fn(gap[t], intr[t])).values
        c, o = px[t].values, opn[t].values
        if bench == "group":                          # the other nuclear names, equal weight
            others = [x for x in nb if x != t]
            g = (1 + ret[others].mean(axis=1, skipna=True).fillna(0)).cumprod().values
        elif bench == "beta":
            b = (ret[t].rolling(120, min_periods=60).cov(ret["SPY"]) / ret["SPY"].rolling(120, min_periods=60).var()).shift(1).values
        nxt = -1
        for i in np.flatnonzero(m):
            if i < nxt or i + 1 + h >= len(idx):
                continue
            x = i + 1 + h
            if entry == "next_close":
                p0, s0, a = c[i + 1], spy_c[i + 1], i + 1
            elif entry == "next_open":
                p0, s0, a = o[i + 1], spy_o[i + 1], i + 1
            else:                                     # signal close (needs the order in at ~3:55 PM)
                p0, s0, a = c[i], spy_c[i], i
                x = i + h
            if np.isnan(p0) or np.isnan(c[x]):
                continue
            r = c[x] / p0 - 1
            if bench == "spy":
                br = spy_c[x] / s0 - 1
            elif bench == "group":
                if entry == "next_open":
                    continue
                br = g[x] / g[a] - 1
            elif bench == "beta":
                br = (b[i] if not np.isnan(b[i]) else 1.0) * (spy_c[x] / s0 - 1)
            else:
                br = 0.0
            rows.append((idx[i], t, (r - br) * 100 - COST))
            nxt = x
    return pd.DataFrame(rows, columns=["date", "t", "ex"])


def stat(d):
    """Per-day averages; t over days and over months (a month's days share news)."""
    out = {}
    for lab, lo, hi in (("2016-20", "2016", "2020-12-31"), ("2021-26", "2021", "2099"), ("all", "2016", "2099")):
        s = d[(d.date >= lo) & (d.date <= hi)].groupby("date").ex.mean()
        n = len(s)
        if n < 3:
            out[lab] = {"days": n, "avg": round(float(s.mean()), 2) if n else None}
            continue
        mo = s.groupby(s.index.to_period("M")).mean()
        out[lab] = {"days": n, "avg": round(float(s.mean()), 2), "median": round(float(s.median()), 2),
                    "won": int(round((s > 0).mean() * 100)), "t_day": round(float(s.mean() / s.std() * np.sqrt(n)), 2),
                    "months": len(mo), "t_month": round(float(mo.mean() / mo.std() * np.sqrt(len(mo))), 2) if len(mo) > 2 else None}
    return out


def line(lab, o):
    def one(v):
        if v.get("t_day") is None:
            return f"n {v['days']} avg {v.get('avg')}"
        return f"n {v['days']:3d} avg {v['avg']:+5.2f} med {v['median']:+5.2f} won {v['won']}% t {v['t_day']:+.2f} tm {v['t_month']}"
    print(f"{lab:46s} " + " | ".join(f"{k}: {one(v)}" for k, v in o.items()))


if __name__ == "__main__":
    D = build()
    px = D[0]
    print("data", px.index[0].date(), "->", px.index[-1].date(), "| all", len(ALL), "related", len(REL))
    fade = lambda g, i: (g >= 4) & (i <= -4)
    res = {}

    def go(lab, names, fn=fade, **kw):
        d = trades(D, names, fn, **kw)
        res[lab] = stat(d)
        line(lab, res[lab])
        return d

    print("\n1. benchmark (nuclear 10, 5 sessions, buy next close)")
    base = go("vs SPY (the lab's test)", NUC)
    go("vs the other nuclear names", NUC, bench="group")
    go("beta-adjusted vs SPY", NUC, bench="beta")
    go("raw return (no benchmark)", NUC, bench="none")

    print("\n2. path (nuclear 10, vs SPY and vs group, buy next close)")
    for h in (1, 2, 3, 5, 7, 10, 20):
        go(f"h{h} vs SPY", NUC, h=h)
        go(f"h{h} vs group", NUC, h=h, bench="group")

    print("\n3. entry (nuclear 10, 5 sessions)")
    go("buy next open, vs SPY", NUC, entry="next_open")
    go("buy signal close, vs SPY", NUC, entry="signal_close")
    go("buy signal close, vs group", NUC, entry="signal_close", bench="group")

    print("\n4. placebos (nuclear 10, 5 sessions, buy next close)")
    P = {"gap up 4%+ that held (day > -1%)": lambda g, i: (g >= 4) & (i > -1),
         "day-session fall 4%+ without a gap (|gap| < 1%)": lambda g, i: (g.abs() < 1) & (i <= -4),
         "day-session fall 4%+, any gap": lambda g, i: i <= -4,
         "any day with |gap| + |day| >= 8%": lambda g, i: (g.abs() + i.abs()) >= 8,
         "every tradeable day (the group's normal edge)": lambda g, i: g.notna()}
    for k, fn in P.items():
        go(k + " vs SPY", NUC, fn)
        go(k + " vs group", NUC, fn, bench="group")

    print("\n5. other stocks (5 sessions, buy next close)")
    go("newer nuclear 5 (OKLO SMR NNE LTBR ASPI) vs SPY", NEW)
    go("newer nuclear 5 vs group", NEW, bench="group")
    go("related 74 vs SPY", REL)
    go("related 74 beta-adjusted", REL, bench="beta")
    rest = [t for t in ALL if t not in NUC + NEW + REL]
    go("rest of the official universe vs SPY", rest)
    go("rest of the official universe beta-adjusted", rest, bench="beta")

    print("\n6. fragility of the base case (nuclear 10, vs SPY, 5 sessions)")
    s = base.groupby("date").ex.mean()
    print("by year:", {int(y): (len(v), round(float(v.mean()), 2)) for y, v in s.groupby(s.index.year)})
    bt = base.groupby("t").ex.agg(["count", "mean"]).round(2)
    print("by ticker:", {k: (int(r["count"]), float(r["mean"])) for k, r in bt.iterrows()})
    top = s.sort_values(ascending=False)
    for k in (1, 3, 5):
        r = top.iloc[k:]
        print(f"without the best {k} day(s): n {len(r)} avg {r.mean():+.2f} t {r.mean() / r.std() * np.sqrt(len(r)):+.2f}")
    print("best 5 days:", [(d.date().isoformat(), round(float(v), 1)) for d, v in top.head(5).items()])
    print("worst 5 days:", [(d.date().isoformat(), round(float(v), 1)) for d, v in top.tail(5).items()])
    lo = {t: round(float(base[base.t != t].groupby("date").ex.mean().mean()), 2) for t in sorted(base.t.unique())}
    print("leave one ticker out (avg):", lo)
    res["fragility"] = {"by_year": {int(y): [len(v), round(float(v.mean()), 2)] for y, v in s.groupby(s.index.year)},
                        "by_ticker": {k: [int(r["count"]), float(r["mean"])] for k, r in bt.iterrows()},
                        "without_best": {k: round(float(top.iloc[k:].mean()), 2) for k in (1, 3, 5)},
                        "leave_one_ticker_out": lo,
                        "best5": [(d.date().isoformat(), round(float(v), 1)) for d, v in top.head(5).items()]}
    res["variants"] = N_VARIANTS
    res["data_through"] = px.index[-1].date().isoformat()
    print("\nvariants", N_VARIANTS)
    json.dump(res, open(os.path.join(ROOT, "research", "round140_gapfade_check.json"), "w"), indent=1)
