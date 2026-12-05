"""Round 147 (Night Shift, Dec 5 2026): the Mistakes-review fix queued Dec 4.
"For Patient Level buys, set the stop at the larger of the support-based stop or 2.5% below entry (or 1.5x the stock's
5-day average daily range), and skip the trade if that pushes R:R below 2. Passes only if average R per trade is higher
in both eras (2016-20, 2021-26), at least 100 trades, no worse max drawdown."

Method: the live engine (patient.simulate, LIVE settings: buy 0.4% above the nearest hourly swing low, stop 1.2% below
it, target = nearest swing high, reward:risk >= 1.5, order rests 35 hourly bars, held up to 21) replayed on hourly bars
built from OFFICIAL 15-minute candles (data/candles15, Alpaca, 2016-2026). Only the stop and the minimum reward:risk
change. No look-ahead: swing points need 5 later bars before they count (same as live), the 5-day range uses the five
sessions before the bar. Costs 0.1% round trip. A stop touched inside an hourly bar counts as hit before the target.
Not modelled: the live volume filter and the 15:30 last-entry time (same for every variant).
Run: python3 datarepo.py link ../swing-desk-data ; python3 research/round147_patient_level_wider_stop.py
"""
import os, sys, glob, json
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import patient

CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
NEWER = ["OKLO", "SMR", "NNE", "LTBR", "ASPI"]
P = dict(patient.LIVE)
STOPS = ["current", "pct2.5", "range1.5", "widest"]
EXIT_ONLY = ["exit_pct2.5", "exit_range1.5"]   # same trades as today (filter on the current stop), only the exit stop is wider
RRS = [1.5, 2.0]


def hourly():
    fr = [pd.read_csv(f) for f in sorted(glob.glob(os.path.join(ROOT, "data", "candles15", "*.csv.gz")))]
    d = pd.concat(fr, ignore_index=True); d = d[d.t.isin(CORE + NEWER)].copy()
    d["ts"] = pd.to_datetime(d.ts)
    mins = d.ts.dt.hour * 60 + d.ts.dt.minute
    d = d[(mins >= 570) & (mins < 960)].copy(); mins = mins[d.index]
    d["bucket"] = d.ts.dt.normalize() + pd.to_timedelta((570 + ((mins - 570) // 60) * 60).values, unit="m")
    out = {}
    for t, g in d.groupby("t"):
        h = g.groupby("bucket").agg(Open=("open", "first"), High=("high", "max"), Low=("low", "min"),
                                    Close=("close", "last"), Volume=("volume", "sum"))
        out[t] = h
    return out


def adr5(h):
    """Average (high-low)/close of the five sessions BEFORE each bar's session, as a fraction."""
    day = h.index.normalize()
    dd = h.groupby(day).agg(H=("High", "max"), L=("Low", "min"), C=("Close", "last"))
    a = ((dd.H - dd.L) / dd.C).rolling(5).mean().shift(1)
    return a.reindex(day).values


def zones(h):
    """Nearest support Z and resistance R the live engine would use at each bar (independent of the stop)."""
    k, look = P["k"], P["look"]
    L, H, C = h.Low.values, h.High.values, h.Close.values
    plo, phi = h.plo.values, h.phi.values
    n = len(h); Z = np.full(n, np.nan); R = np.full(n, np.nan)
    for i in range(look * 2 + k, n - 1):
        prev = C[i - 1]
        a = slice(i - look, i - k); b = slice(i - look * 2, i - k)
        s = L[a][plo[a] & (L[a] < prev * 0.995)]
        r = H[b][phi[b] & (H[b] > prev * 1.01)]
        if len(s) and len(r): Z[i] = s.max(); R[i] = r.min()
    return Z, R


def simulate(h, Z, R, adr, stop_mode, rr):
    O, H, L, C = (h[c].values for c in ("Open", "High", "Low", "Close"))
    idx = h.index; n = len(h); trades = []
    i = P["look"] * 2 + P["k"]
    while i < n - 1:
        if Z[i] != Z[i]: i += 1; continue
        prev = C[i - 1]; e = Z[i] * (1 + P["front"] / 100); s0 = Z[i] * (1 - P["pad"] / 100)
        s = s0
        if stop_mode in ("pct2.5", "widest"): s = min(s, e * 0.975)
        if stop_mode in ("range1.5", "widest"):
            if adr[i] != adr[i]: i += 1; continue
            s = min(s, e * (1 - 1.5 * adr[i]))
        if not (s < e) or R[i] - e < rr * (e - s) or e >= prev: i += 1; continue
        if stop_mode == "exit_pct2.5": s = min(s, e * 0.975)
        if stop_mode == "exit_range1.5" and adr[i] == adr[i]: s = min(s, e * (1 - 1.5 * adr[i]))
        f = None
        for j in range(i, min(i + P["valid"], n)):
            if L[j] <= e: f = j; break
        if f is None: i += 1; continue
        ep = min(e, O[f]); risk = ep - s; out = None
        if risk <= 0: i += 1; continue
        for j in range(f, min(f + P["maxh"], n)):
            if L[j] <= s: out = (min(s, O[j] if j > f else ep), j); break
            if H[j] >= R[i] and j > f: out = (max(R[i], O[j]), j); break
        if out is None: j = min(f + P["maxh"], n - 1); out = (C[j], j)
        ret = out[0] / ep - 1 - P["cost_rt"] / 100
        trades.append((idx[f], idx[out[1]], ret, ret / (risk / ep), risk / ep, out[0] <= s))
        i = out[1] + 1
    return trades


def summ(tr):
    if len(tr) < 5: return {"n": len(tr)}
    d = pd.DataFrame(tr, columns=["tin", "tout", "ret", "R", "risk", "stopped"]).sort_values("tout")
    day = d.groupby(d.tin.dt.normalize())
    def tclus(col):
        s = day[col].sum()
        return round(float(d[col].sum() / np.sqrt((s ** 2).sum())), 2)
    def dd(col):
        c = d[col].cumsum().values
        return round(float((np.maximum.accumulate(np.r_[0, c]) - np.r_[0, c]).max()), 2)
    return {"n": len(d), "avg_R": round(float(d.R.mean()), 3), "t_R_by_day": tclus("R"),
            "avg_ret_pct": round(float(d.ret.mean() * 100), 3), "t_ret_by_day": tclus("ret"),
            "sum_ret_pct": round(float(d.ret.sum() * 100), 1), "win_pct": round(float((d.ret > 0).mean() * 100), 1),
            "stopped_pct": round(float(d.stopped.mean() * 100), 1), "avg_risk_pct": round(float(d.risk.mean() * 100), 2),
            "maxdd_R": dd("R"), "maxdd_ret_pct": round(dd("ret") * 100, 1)}


def main():
    hs = hourly(); res = {"tickers": {t: [str(h.index[0].date()), len(h)] for t, h in hs.items()}, "cells": {}}
    prepd = {}
    for t, h in hs.items():
        hp = patient.prep(h); Z, R = zones(hp); prepd[t] = (hp, Z, R, adr5(hp))
    for sm, rr in [(a, b) for a in STOPS for b in RRS] + [(a, 1.5) for a in EXIT_ONLY]:
        if True:
            allt = {t: simulate(*prepd[t], sm, rr) for t in prepd}
            for grp, names in (("core10", CORE), ("newer5", NEWER)):
                tr = [x for t in names if t in allt for x in allt[t]]
                for era, lo, hi in (("2016-20", "2016", "2021"), ("2021-26", "2021", "2027")):
                    sub = [x for x in tr if pd.Timestamp(lo) <= x[0] < pd.Timestamp(hi)]
                    res["cells"][f"{sm}|rr{rr}|{grp}|{era}"] = summ(sub)
            # independent check: leave the best core stock out, by era
            for era, lo, hi in (("2016-20", "2016", "2021"), ("2021-26", "2021", "2027")):
                per = {t: sum(x[3] for x in allt.get(t, []) if pd.Timestamp(lo) <= x[0] < pd.Timestamp(hi)) for t in CORE}
                best = max(per, key=per.get)
                sub = [x for t in CORE if t != best and t in allt for x in allt[t] if pd.Timestamp(lo) <= x[0] < pd.Timestamp(hi)]
                res["cells"][f"{sm}|rr{rr}|core10_less_best|{era}"] = dict(summ(sub), left_out=best)
    res["variants"] = len(STOPS) * len(RRS) + len(EXIT_ONLY)
    json.dump(res, open(os.path.join(ROOT, "research", "round147_patient_level_wider_stop.json"), "w"), indent=1)
    for k, v in res["cells"].items():
        print(k, v)


if __name__ == "__main__":
    main()
