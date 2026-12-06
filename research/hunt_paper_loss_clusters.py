"""Hunter, Dec 5 2026: failure_pattern-f1ce4e275e (paper_loss|high beta, 72) and failure_pattern-5e3d9b4629
(paper_loss|AI chips, 34). Reads the practice book (data/shadow/trades.jsonl) and official daily prices
(officialdaily; link the price files first: python3 datarepo.py link ../swing-desk-data). Prints the numbers
in research/hunt/log.md. No Yahoo. Run from the repo root: python3 research/hunt_paper_loss_clusters.py"""
import collections
import json
import os
import sys
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import officialdaily  # noqa: E402
import shadow  # noqa: E402

CUT = "2026-11-07"  # the weekly review of Dec 5 looked back 28 days
L = [json.loads(x) for x in open(os.path.join(ROOT, "data", "shadow", "trades.jsonl")) if x.strip()]
tr = pd.DataFrame(L)
tr["xd"] = tr.exit.str[:10]
tr["ed"] = pd.to_datetime(tr.entry.str[:10])
tr["loss"] = (tr.ret_pct < 0).astype(int)

# 1. The file is not in time order, so a tail slice is not "the newest trades".
breaks = sum(1 for i in range(1, len(L)) if L[i]["entry"] < L[i - 1]["entry"])
print(f"1. file: {len(L)} lines, {breaks} places where the entry time goes backwards")
for n in (3000, 4000):
    print(f"   last {n} lines by group:", dict(collections.Counter(t["group"] for t in L[-n:])))
tail = {id(t) for t in L[-3000:]}
every, seen = collections.Counter(), collections.Counter()
for t in L:
    if t["exit"][:10] >= CUT and t["ret_pct"] < 0:
        every[t["group"]] += 1
        seen[t["group"]] += id(t) in tail
print("   losers closed since", CUT, "by group:", dict(every))
print("   of those, inside the last 3000 lines (what failures.py reads):", dict(seen))

# 2. The window, every group.
w = tr[tr.xd >= CUT]
print(f"2. closed since {CUT}: {len(w)} trades, {w.loss.sum()} losers ({w.loss.mean():.1%}), "
      f"{w.ret_pct.mean():+.2f}% and {w.R.mean():+.2f}R a trade")
print(w.groupby("group").agg(n=("R", "size"), losers=("loss", "sum"), loss_rate=("loss", "mean"), R=("R", "mean"),
                             ret=("ret_pct", "mean")).round(3).to_string())
print(f"   whole record: {len(tr)} trades, {tr.loss.mean():.1%} losers, {tr.ret_pct.mean():+.2f}% and {tr.R.mean():+.2f}R")
slide = w[(w.ed >= "2026-11-09") & (w.ed <= "2026-11-24")]
after = w[(w.ed >= "2026-11-25") & (w.ed <= "2026-12-02")]
print(f"   bought Nov 9-24: {len(slide)} trades, {slide.loss.sum()} losers ({slide.loss.mean():.0%}), "
      f"{slide.loss.sum() / w.loss.sum():.0%} of the window's losers; bought Nov 25-Dec 2: {len(after)}, "
      f"{after.loss.mean():.0%} losers, {after.R.mean():+.2f}R")


def vs_rest(d, g):
    a, b = d[d.group == g].groupby("ed").R.mean(), d[d.group != g].groupby("ed").R.mean()
    x = (a - b).dropna()
    return f"{g} minus the rest, same buy day: {x.mean():+.2f}R, t {x.mean() / (x.std() / np.sqrt(len(x))):+.2f}, {len(x)} days"


for g in ("high beta", "AI chips"):
    print("   window:", vs_rest(w, g), "| whole record:", vs_rest(tr, g))

# 3. How unusual, and how often the weekly flag (10+ trades, 60%+ losers) fires.
d = tr.assign(x=pd.to_datetime(tr.xd)).groupby("x").agg(n=("R", "size"), l=("loss", "sum"))
r = d.asfreq("D").fillna(0).rolling(28).sum()
r = r[r.n >= 100]
lr = r.l / r.n
print(f"3. 28-day windows: {len(lr)}; loss rate median {lr.median():.3f}, 95th {lr.quantile(.95):.3f}, 99th "
      f"{lr.quantile(.99):.3f}, max {lr.max():.3f} on {lr.idxmax().date()}; latest {lr.iloc[-1]:.3f}; "
      f"share at 60%+ {(lr >= .6).mean():.0%}, at 80%+ {(lr >= .8).mean():.1%}")
rows = []
for s in pd.date_range("2024-03-02", "2026-12-05", freq="W-SAT"):
    x = tr[(pd.to_datetime(tr.xd) >= s - pd.Timedelta(days=28)) & (pd.to_datetime(tr.xd) <= s)]
    g = x.groupby("group").loss.agg(["size", "mean"])
    hot = g[(g["size"] >= 10) & (g["mean"] >= .6)].index
    rows.append((len(hot), int((g["size"] >= 10).sum()), "high beta" in hot, "AI chips" in hot))
f = pd.DataFrame(rows, columns=["hot", "elig", "hb", "ai"])
print(f"   weekly flag over {len(f)} Saturdays: high beta flagged {f.hb.mean():.0%}, AI chips {f.ai.mean():.0%}, "
      f"4+ groups {(f.hot >= 4).mean():.0%}, every group {(f.hot == f.elig).mean():.0%}")

# 4. The market over the window (official daily prices).
U = shadow.UNIVERSE
tk = sorted(set(sum(U.values(), [])) | {"SPY", "QQQ", "^VIX"})
ret = officialdaily.load(tk, "2023-12-01", "2026-12-05", "ret")
cl = officialdaily.load(["^VIX", "SPY"], "2023-12-01", "2026-12-05", "close")
ret.index, cl.index = pd.to_datetime(ret.index), pd.to_datetime(cl.index)


def cum(cols, a, b):
    return round(float(((1 + ret.loc[a:b, cols]).prod() - 1).mean() * 100), 1)


for a, b in (("2026-11-09", "2026-11-24"), ("2026-11-25", "2026-12-04")):
    print(f"4. {a} to {b}: SPY {cum(['SPY'], a, b)}%, QQQ {cum(['QQQ'], a, b)}%,", {g: cum(ts, a, b) for g, ts in U.items()})

# 5. Would a volatility or market reading known before the buy have separated the losers? (10 variants)
v, spy, days = cl["^VIX"].dropna(), cl["SPY"].dropna(), ret.index
tr["vix_prev"] = tr.ed.map(v.shift(1).reindex(days).ffill())
tr["vix5"] = tr.ed.map((v / v.shift(5) - 1).shift(1).reindex(days).ffill())
tr["spy10"] = tr.ed.map((spy / spy.rolling(10).mean() - 1).shift(1).reindex(days).ffill())
half = pd.Timestamp("2025-08-01")


def split(mask, name):
    out = [name]
    for lab, sub in (("older", tr[tr.ed < half]), ("newer", tr[tr.ed >= half]),
                     ("newer without Nov 9-Dec 4 2026", tr[(tr.ed >= half) & (tr.ed < "2026-11-09")])):
        a, b = sub[mask.loc[sub.index]], sub[~mask.loc[sub.index]]
        ga, gb = a.groupby("ed").R.mean(), b.groupby("ed").R.mean()
        se = np.sqrt(ga.var() / len(ga) + gb.var() / len(gb))
        out.append(f"{lab}: in {len(a)} trades/{len(ga)} days {a.R.mean():+.3f}R, {a.loss.mean():.0%} losers | out "
                   f"{len(b)} {b.R.mean():+.3f}R, {b.loss.mean():.0%} | t {(ga.mean() - gb.mean()) / se:+.2f}")
    print("\n     ".join(out))


print("5. splits (t on day averages):")
for th in (20, 22, 25):
    split(tr.vix_prev >= th, f"VIX at the prior close {th} or more")
for th in (.15, .30):
    split(tr.vix5 >= th, f"VIX up {th:.0%} or more in 5 sessions")
for th in (1.5, 2.0, 2.5, 3.0):
    split(tr.vol_pct >= th, f"hourly range (ATR) {th}% of price or more")
split(tr.spy10 < 0, "S&P below its 10-day average at the prior close")
