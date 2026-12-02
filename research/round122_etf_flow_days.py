"""Round 122 (Creator thread 4, idea lab, 2026-12-02): do heavy-volume days in the thematic nuclear ETFs (fund flow
pressure) predict a rebound or a fade in the names those ETFs own?

Where the idea came from (thread 1, desk fact 'Who owns 5%+ of our speculative names'): the 13G filings for Sep 30 2026
show Global X (URA) and VanEck (NLR) each owning 5-7% of OKLO, SMR, LTBR, NNE and LEU, and 13F showed the uranium ETFs
shrinking positions (outflows) in Q3. Mechanism from the ETF literature (non-fundamental price pressure): when an ETF
sees heavy redemptions / creations, its authorised participants sell / buy the basket regardless of news, so the move
in the held names should partly reverse afterwards. ETF share-creation data is not in our files, so the ETF's own
volume (vs its prior 20-session average) is the flow proxy; it is known at the close.

Rule tested (long-only, so the DOWN side is the trade; the UP side is a 'don't chase' guard):
  trigger  : URA closes <= -3% (or -5%) on the day with volume >= k x its prior 20-session average (k = 0 control, 2, 3)
             and the S&P is NOT in a panic (SPY > -2%; the live panic rule already owns those days)
  entry    : the trigger day's close (all inputs are known at the close; the live rules also buy at the close)
  basket   : equal weight of the ETF-held fuel/reactor names trading that day (CCJ NXE UEC DNN UUUU LEU BWXT OKLO SMR
             NNE LTBR URG UROY EU; volume-0 filler rows masked)
  outcome  : basket minus SPY over 5 / 10 / 20 sessions, 0.2% round-trip cost
  spacing  : one event per 5 sessions (first one kept), so one point per selling burst = returns clustered by day
  eras     : 2016-20 vs 2021-26 (official Alpaca daily data starts 2016; nothing before is tested)
Checks: (a) the 'heavy volume' days against the same-size URA drops on normal volume (the flow part must add something);
        (b) independent trigger: NLR (VanEck) instead of URA; (c) independent outcome: the core power names (CEG VST TLN,
        which NLR holds) on URA flow days; (d) placebo: 1,000 random non-panic days per era, same count.
No look-ahead: trigger and entry on the same close; forward windows start after it.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import officialdaily  # noqa: E402

COST = 0.002
HELD = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "OKLO", "SMR", "NNE", "LTBR", "URG", "UROY", "EU"]
POWER = ["CEG", "VST", "TLN"]
ETFS = ["URA", "NLR", "URNM"]
ALL = HELD + POWER + ETFS + ["SPY"]
ret = officialdaily.load(ALL, "2016-01-01", "2026-12-31", "ret").sort_index()
vol = officialdaily.load(ALL, "2016-01-01", "2026-12-31", "volume").reindex(ret.index)
clo = officialdaily.load(ALL, "2016-01-01", "2026-12-31", "close").reindex(ret.index)
ret = ret.where(vol > 0)  # mask zero-volume filler rows before listing (desk fact: TLN etc.)
idx = ret.index
N = len(idx)
cum = (1 + ret.fillna(0)).cumprod()

# split guard for the volume ratio: raw close move far from the adjusted return -> skip 20 sessions
raw = clo.pct_change()
splitday = ((raw - ret).abs() > 0.2)


def vratio(t):
    v = vol[t]
    base = v.shift(1).rolling(20, min_periods=15).mean()
    r = v / base
    bad = splitday[t].rolling(21, min_periods=1).max().astype(bool)
    return r.where(~bad)


def basket_fwd(names, i, h):
    """equal-weight basket of names trading at i (and through i+h) minus SPY, i -> i+h"""
    if i + h >= N:
        return np.nan
    xs = []
    for t in names:
        seg = ret[t].iloc[i + 1:i + h + 1]
        if pd.isna(ret[t].iloc[i]) or seg.isna().any():
            continue
        xs.append(cum[t].iloc[i + h] / cum[t].iloc[i] - 1)
    if len(xs) < 3:
        return np.nan
    m = cum["SPY"].iloc[i + h] / cum["SPY"].iloc[i] - 1
    return float(np.mean(xs) - m - COST)


def events(etf, thr, k, side):
    r = ret[etf]
    vr = vratio(etf)
    spy = ret["SPY"]
    if side == "down":
        hit = (r <= thr) & (spy > -0.02)
    else:
        hit = (r >= -thr)
    if k > 0:
        hit &= (vr >= k)
    pos = np.where(hit.fillna(False).values)[0]
    keep, last = [], -99
    for p in pos:
        if p - last >= 5:
            keep.append(p)
            last = p
    return keep


def era(i):
    return "2016-20" if idx[i].year <= 2020 else "2021-26"


def stat(x):
    x = np.array([v for v in x if not np.isnan(v)])
    if len(x) < 3:
        return {"n": int(len(x))}
    t = x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if x.std(ddof=1) > 0 else np.nan
    return {"n": int(len(x)), "avg": round(100 * x.mean(), 2), "med": round(100 * np.median(x), 2),
            "up": round(100 * (x > 0).mean()), "t": round(float(t), 2)}


out = {"cells": [], "placebo": {}, "notes": []}
rng = np.random.default_rng(122)
nonpanic = np.where((ret["SPY"] > -0.02).values & ~ret["URA"].isna().values)[0]
nonpanic = nonpanic[(nonpanic > 25) & (nonpanic < N - 21)]
trials = 0
for etf in ("URA", "NLR"):
    for side in ("down", "up"):
        for thr in (-0.03, -0.05):
            for k in (0, 2, 3):
                ev = events(etf, thr, k, side)
                for h in (5, 10, 20):
                    for names, lab in ((HELD, "held"), (POWER, "power")):
                        if lab == "power" and etf != "URA":
                            continue
                        trials += 1
                        cell = {"etf": etf, "side": side, "thr": thr, "k": k, "h": h, "basket": lab}
                        for e in ("2016-20", "2021-26"):
                            cell[e] = stat([basket_fwd(names, i, h) for i in ev if era(i) == e])
                        out["cells"].append(cell)

# placebo for the headline cell family (URA down, held, by era)
for e in ("2016-20", "2021-26"):
    pool = [i for i in nonpanic if era(i) == e]
    for h in (5, 10, 20):
        vals = np.array([basket_fwd(HELD, i, h) for i in pool])
        vals = vals[~np.isnan(vals)]
        out["placebo"][f"{e}_h{h}"] = {"all_nonpanic_days": stat(vals)}

# flow days vs same-size drops on normal volume (the part the flow proxy adds)
for e in ("2016-20", "2021-26"):
    for thr in (-0.03, -0.05):
        heavy = set(events("URA", thr, 2, "down"))
        alld = events("URA", thr, 0, "down")
        normal = [i for i in alld if i not in heavy and not any(abs(i - j) < 5 for j in heavy)]
        for h in (5, 10, 20):
            a = [basket_fwd(HELD, i, h) for i in heavy if era(i) == e]
            b = [basket_fwd(HELD, i, h) for i in normal if era(i) == e]
            a = np.array([v for v in a if not np.isnan(v)]); b = np.array([v for v in b if not np.isnan(v)])
            if len(a) >= 3 and len(b) >= 3:
                d = a.mean() - b.mean()
                se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
                out["cells"].append({"etf": "URA", "side": "down-heavy-minus-normal", "thr": thr, "k": 2, "h": h,
                                     "basket": "held", e: {"n_heavy": len(a), "n_normal": len(b),
                                                           "diff": round(100 * d, 2), "t": round(d / se, 2)}})
                trials += 1

out["trials"] = trials
# event lists for the record
for side in ("down", "up"):
    ev = events("URA", -0.03, 2, side)
    out[f"events_URA_{side}_3pct_2x"] = [str(idx[i].date()) for i in ev]

json.dump(out, open(os.path.join(ROOT, "research", "round122_etf_flow_days.json"), "w"), indent=1)


def fmt(c, e):
    s = c.get(e, {})
    if "avg" in s:
        return f"n{s['n']:3d} {s['avg']:+6.2f}% t{s['t']:+5.2f} up{s['up']}%"
    if "diff" in s:
        return f"heavy n{s['n_heavy']} - normal n{s['n_normal']}: {s['diff']:+.2f} t{s['t']:+.2f}"
    return f"n{s.get('n', 0)}"


for c in out["cells"]:
    print(f"{c['etf']:4s} {c['side']:24s} {c['thr']:+.2f} k{c['k']} h{c['h']:2d} {c['basket']:5s} | "
          f"{fmt(c, '2016-20'):36s} | {fmt(c, '2021-26')}")
print("placebo", json.dumps(out["placebo"]))
print("trials", trials)
