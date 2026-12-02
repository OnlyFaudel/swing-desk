"""Round 119 (Night Shift, 2026-12-02): independent check of Pattern Lab's "VIX relief" result (ledger 2026-12-01,
hunter:regime): VIX falls 8%+ in a day from 18+, the stock still 3%+ below its 20-day average -> beats the S&P over 5
sessions. Lab (Yahoo 2008-26, nuclear 10): +0.93%/trade-day, t 1.39 (2008-18 +1.21 t 1.27; 2019-26 +0.97 t 0.93), verdict weak.

House rules: official daily prices only (data/daily via officialdaily.load, 2016 on, so the halves are 2016-20 and 2021-26),
entry at the NEXT close after the signal (LAG=1, as the lab; LAG=0 = same close shown too), 0.2% round trip, return minus
SPY, one trade per stock per horizon window, returns averaged per signal day (clustered by day) before the t-stat.
Checks:
  A. the lab's exact rule on the nuclear 10, horizons 1-20, both halves
  B. independent universes: related list (config panic_rebound.related_universe) and the whole ~660-stock market
  C. placebo / attribution: same stocks 3%+ below the 20-day average with VIX >= 18 on days VIX did NOT drop 8%
     (is it the VIX drop, or just buying dips in a nervous market?)
  D. threshold neighbours (VIX drop 5/8/12%, VIX floor 15/18/22, dist -3/-6)
  E. overlap with the live fear-fading rule (VIX > 30 and down 2 days in a row)
Run: python3 research/round119_vix_relief.py   (writes research/round119_vix_relief.json)
"""
import json, math, os, sys
import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
import officialdaily as od

NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
cfg = json.load(open(os.path.join(ROOT, "config.json")))
REL = [t for t in cfg["panic_rebound"]["related_universe"] if t not in NUC]
COST = 0.2
HALVES = (("2016-20", "2016-01-01", "2020-12-31"), ("2021-26", "2021-01-01", "2026-12-31"))

close = od.load(None, "2016-01-01", None, "close")
ret = od.load(None, "2016-01-01", None, "ret")
vol = od.load(None, "2016-01-01", None, "volume")
idx = close["SPY"].dropna().index
vix = close["^VIX"].reindex(idx).ffill()
close, ret, vol = close.reindex(idx), ret.reindex(idx), vol.reindex(idx)
px = (1 + ret.fillna(0)).cumprod().where(close.notna())  # split/dividend-adjusted index
spy = px["SPY"]
vchg = vix.pct_change() * 100
stocks = [t for t in close.columns if not t.startswith("^") and t not in ("DGS3MO", "DGS10", "HENRYHUB", "WTI", "BRENT", "SPY")]
dist20 = (px / px.rolling(20).mean() - 1) * 100
trad = (close >= 3) & ((close * vol).rolling(20).mean() >= 5e6)


def fwd(h, lag):
    a = (px.shift(-h - lag) / px.shift(-lag) - 1).sub(spy.shift(-h - lag) / spy.shift(-lag) - 1, axis=0)
    return a * 100 - COST


FWD = {(h, lag): fwd(h, lag) for h in (1, 2, 3, 5, 10, 20) for lag in (0, 1)}


def tstat(x):
    x = np.asarray(x, float)
    return 0.0 if len(x) < 2 or x.std(ddof=1) == 0 else float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x))))


def run(names, day_mask, h=5, lag=1, dist=-3.0):
    """day_mask: bool Series over idx (market condition). Stock condition dist20 <= dist and tradeable."""
    names = [t for t in names if t in px.columns]
    F = FWD[(h, lag)][names]
    M = (dist20[names] <= dist) & trad[names] & day_mask.reindex(idx).fillna(False).to_numpy()[:, None] & F.notna()
    rows = []
    for t in names:
        last = -10 ** 9
        col = M[t].to_numpy()
        f = F[t].to_numpy()
        for j in np.flatnonzero(col):
            if j >= last + h:
                rows.append((idx[j], t, f[j]))
                last = j
    if not rows:
        return {"trades": 0}
    d = pd.DataFrame(rows, columns=["date", "t", "r"])
    byday = d.groupby("date")["r"].mean()
    out = {"trades": len(d), "days": int(len(byday)), "avg": round(float(byday.mean()), 2), "t": round(tstat(byday), 2),
           "won": int(round(100 * (byday > 0).mean()))}
    for nm, a, b in HALVES:
        s = byday[(byday.index >= a) & (byday.index <= b)]
        out[nm] = {"days": int(len(s)), "avg": round(float(s.mean()), 2) if len(s) else None, "t": round(tstat(s), 2)}
    return out


def sig(drop=-8.0, floor=18.0):
    return (vchg <= drop) & (vix >= floor)


R = {}
base = sig()
nervous_nodrop = (vix >= 18) & (vchg > -8)  # placebo: nervous market, no relief day
print("signal days (VIX -8% from 18+):", int(base.sum()), "of", len(idx))
R["signal_days"] = int(base.sum())

R["A_lab_rule_nuclear"] = {f"h{h}_lag{lag}": run(NUC, base, h, lag) for h in (1, 2, 3, 5, 10, 20) for lag in (1, 0)}
R["B_related"] = {f"h{h}": run(REL, base, h) for h in (2, 5, 10)}
R["B_market"] = {f"h{h}": run(stocks, base, h) for h in (2, 5, 10)}
R["C_placebo_nuclear"] = {f"h{h}": run(NUC, nervous_nodrop, h) for h in (2, 5, 10)}
R["C_placebo_related"] = {f"h{h}": run(REL, nervous_nodrop, h) for h in (5,)}
R["C_placebo_market"] = {f"h{h}": run(stocks, nervous_nodrop, h) for h in (5,)}
R["C_any_dip_nuclear"] = {f"h{h}": run(NUC, pd.Series(True, index=idx), h) for h in (5,)}
D = {}
for drop in (-5, -8, -12):
    for floor in (15, 18, 22):
        for dist in (-3, -6):
            D[f"drop{drop}_vix{floor}_dist{dist}"] = run(NUC, sig(drop, floor), 5, 1, dist)
R["D_neighbours_nuclear_h5"] = D
fear = (vix > 30) & (vix < vix.shift(1)) & (vix.shift(1) < vix.shift(2))
R["E_overlap"] = {"fear_fade_days": int(fear.sum()), "both": int((fear & base).sum()),
                  "relief_days_with_vix_over_30": int((base & (vix > 30)).sum())}
R["E_relief_vix_18_30_only"] = {f"h{h}": run(NUC, base & (vix <= 30), h) for h in (5, 10)}
# the five most recent signal days and what the nuclear names did
R["recent_signal_days"] = [str(d.date()) for d in base[base].index[-8:]]

json.dump(R, open(os.path.join(ROOT, "research", "round119_vix_relief.json"), "w"), indent=1)


def show(k, v):
    if "trades" in v and v["trades"]:
        print(f"{k:28s} n{v['trades']:5d} days{v['days']:4d} avg{v['avg']:6.2f} t{v['t']:5.2f} won{v['won']:3d}% | "
              + " | ".join(f"{nm} {v[nm]['days']}d {v[nm]['avg']} t{v[nm]['t']}" for nm, _, _ in HALVES))
    else:
        print(k, v)


for sec, val in R.items():
    print("==", sec)
    if isinstance(val, dict):
        for k, v in val.items():
            show(k, v) if isinstance(v, dict) else print(k, v)
    else:
        print(val)


# ---- F. is it the VIX drop or just beta? (added after the first pass)
# beta-adjusted yardstick: stock return minus beta x SPY, beta from the trailing 250 sessions (known at the signal)
r1 = px.pct_change()
sr = spy.pct_change()
beta = r1.rolling(250, min_periods=120).cov(sr).div(sr.rolling(250, min_periods=120).var(), axis=0).clip(0, 4)


def run_beta(names, day_mask, h=10, lag=1, dist=-3.0):
    names = [t for t in names if t in px.columns]
    st = (px[names].shift(-h - lag) / px[names].shift(-lag) - 1)
    mk = (spy.shift(-h - lag) / spy.shift(-lag) - 1)
    F = (st - beta[names].mul(mk, axis=0)) * 100 - COST
    M = (dist20[names] <= dist) & trad[names] & day_mask.reindex(idx).fillna(False).to_numpy()[:, None] & F.notna() & beta[names].notna()
    rows = []
    for t in names:
        last = -10 ** 9
        f = F[t].to_numpy()
        for j in np.flatnonzero(M[t].to_numpy()):
            if j >= last + h:
                rows.append((idx[j], f[j])); last = j
    d = pd.DataFrame(rows, columns=["date", "r"]).groupby("date")["r"].mean()
    out = {"days": int(len(d)), "avg": round(float(d.mean()), 2), "t": round(tstat(d), 2)}
    for nm, a, b in HALVES:
        s = d[(d.index >= a) & (d.index <= b)]
        out[nm] = {"days": int(len(s)), "avg": round(float(s.mean()), 2), "t": round(tstat(s), 2)}
    return out, d


F_ = {}
for h in (5, 10):
    for lag in (1, 0):
        a, da = run_beta(NUC, base, h, lag)
        b, db = run_beta(NUC, nervous_nodrop, h, lag)
        diff = da.mean() - db.mean()
        se = math.sqrt(da.var(ddof=1) / len(da) + db.var(ddof=1) / len(db))
        F_[f"h{h}_lag{lag}"] = {"relief_beta_adj": a, "placebo_beta_adj": b, "relief_minus_placebo": round(float(diff), 2),
                                "t_diff": round(float(diff / se), 2)}
        print(f"F h{h} lag{lag} relief {a} | placebo {b} | diff {diff:.2f} t {diff / se:.2f}")
for h in (10,):
    a, _ = run_beta(REL, base, h); b, _ = run_beta(REL, nervous_nodrop, h)
    F_[f"related_h{h}"] = {"relief_beta_adj": a, "placebo_beta_adj": b}
    print("F related", h, a, b)
    a, _ = run_beta(stocks, base, h); F_[f"market_h{h}"] = {"relief_beta_adj": a}; print("F market", h, a)
R["F_beta_adjusted"] = F_
json.dump(R, open(os.path.join(ROOT, "research", "round119_vix_relief.json"), "w"), indent=1)
for lag in (1, 0):
    a, da = run_beta(REL, base, 10, lag); b, db = run_beta(REL, nervous_nodrop, 10, lag)
    diff = da.mean() - db.mean(); se = math.sqrt(da.var(ddof=1) / len(da) + db.var(ddof=1) / len(db))
    R["F_beta_adjusted"][f"related_h10_lag{lag}_diff"] = {"relief_minus_placebo": round(float(diff), 2), "t_diff": round(float(diff / se), 2)}
    print(f"F related h10 lag{lag} relief {a['avg']} t{a['t']} placebo {b['avg']} diff {diff:.2f} t {diff / se:.2f}")
json.dump(R, open(os.path.join(ROOT, "research", "round119_vix_relief.json"), "w"), indent=1)
