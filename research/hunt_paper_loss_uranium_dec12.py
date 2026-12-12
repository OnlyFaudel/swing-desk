"""Hunter, Dec 12 2026: failure_pattern-abab234b88 (paper_loss|uranium/nuclear, 56 in 4 weeks).
Reads the practice book (data/shadow/trades.jsonl) and official daily prices (officialdaily; link the price
files first: python3 datarepo.py link ../swing-desk-data). No Yahoo. Run from the repo root."""
import collections, json, os, sys, warnings
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
CUT = "2026-11-14"   # failures.weekly looks back 28 days from Dec 12
G = "uranium/nuclear"
L = [json.loads(x) for x in open(os.path.join(ROOT, "data", "shadow", "trades.jsonl")) if x.strip()]
tr = pd.DataFrame(L)
tr["xd"] = tr.exit.str[:10]; tr["ed"] = pd.to_datetime(tr.entry.str[:10]); tr["loss"] = (tr.ret_pct < 0).astype(int)
print("fields:", list(tr.columns))
tail = {id(t) for t in L[-3000:]}
every, seen = collections.Counter(), collections.Counter()
for t in L:
    if t["exit"][:10] >= CUT and t["ret_pct"] < 0:
        every[t["group"]] += 1; seen[t["group"]] += id(t) in tail
print("losers closed since", CUT, dict(every)); print("of those in the last 3000 lines:", dict(seen))
w = tr[tr.xd >= CUT]
print(f"window: {len(w)} trades, {w.loss.mean():.1%} losers, {w.R.mean():+.2f}R; record {len(tr)}, {tr.loss.mean():.1%}, {tr.R.mean():+.2f}R")
print(w.groupby("group").agg(n=("R","size"), losers=("loss","sum"), loss_rate=("loss","mean"), R=("R","mean"), ret=("ret_pct","mean")).round(3).to_string())
u = tr[tr.group == G]
print(f"{G} whole record: {len(u)} trades, {u.loss.mean():.1%} losers, {u.R.mean():+.2f}R")
def vs_rest(d, g):
    a, b = d[d.group == g].groupby("ed").R.mean(), d[d.group != g].groupby("ed").R.mean()
    x = (a - b).dropna()
    return f"{x.mean():+.2f}R, t {x.mean()/(x.std()/np.sqrt(len(x))):+.2f}, {len(x)} days"
print(f"{G} minus the rest, same buy day: window {vs_rest(w, G)} | record {vs_rest(tr, G)}")
wu = w[w.group == G]
print("by ticker:"); print(wu.groupby("tk").agg(n=("R","size"), loss_rate=("loss","mean"), R=("R","mean")).round(2).to_string())
print("by buy week:"); print(wu.groupby(wu.ed.dt.to_period("W")).agg(n=("R","size"), loss_rate=("loss","mean"), R=("R","mean")).round(2).to_string())
print("rest by buy week:"); wr=w[w.group!=G]; print(wr.groupby(wr.ed.dt.to_period("W")).agg(n=("R","size"), loss_rate=("loss","mean"), R=("R","mean")).round(2).to_string())
# same-bar exits
wu2 = wu.assign(same=wu.entry == wu.exit)
print("exits on the entry bar:", int(wu2.same.sum()), "of", len(wu2), "| record share for group:", f"{(u.entry==u.exit).mean():.1%}")
# 28-day loss rate for the group over its history, and how often the 60% flag would fire
d = u.assign(x=pd.to_datetime(u.xd)).groupby("x").agg(n=("R","size"), l=("loss","sum"))
r = d.asfreq("D").fillna(0).rolling(28).sum(); r = r[r.n >= 10]; lr = r.l / r.n
print(f"{G} 28-day windows with 10+ trades: {len(lr)}; loss rate median {lr.median():.2f}, 90th {lr.quantile(.9):.2f}, latest {lr.iloc[-1]:.2f}; share >= 60%: {(lr>=.6).mean():.0%}")
# group price path, official closes
import officialdaily
tks = sorted(wu.tk.unique())
px = officialdaily.load(tks + ["SPY"], "2026-11-10", "2026-12-12", "close")
print("official closes, Nov 13 -> latest:"); print((px.iloc[-1] / px.loc[:"2026-11-13"].iloc[-1] - 1).mul(100).round(1).to_string())

# ---- Test (3 variants, family level_fill_context): is a practice buy in the WEAKEST group (by its trailing
# official-close return, known at the prior close) worse than the other groups' buys the same day?
import shadow
groups = {g: list(ts) for g, ts in shadow.UNIVERSE.items()}
allt = sorted({t for ts in groups.values() for t in ts})
cl = officialdaily.load(allt, "2023-10-01", "2026-12-12", "close")
ret = cl.pct_change()
basket = pd.DataFrame({g: ret[[t for t in ts if t in ret]].mean(axis=1) for g, ts in groups.items()})
idx = (1 + basket.fillna(0)).cumprod()
print("groups:", {g: len([t for t in ts if t in cl]) for g, ts in groups.items()})
def test(name, flag):          # flag: DataFrame date x group of bool, known at that date's close
    f = flag.shift(1)          # usable on the next session's buys
    t = tr.copy()
    t["weak"] = [bool(f.at[d, g]) if d in f.index and g in f.columns and f.at[d, g] == f.at[d, g] else None
                 for d, g in zip(t.ed, t.group)]
    t = t[t.weak.notna()]
    out = []
    for lab, part in (("2024-01..2025-07", t[t.ed < "2025-08-01"]), ("2025-08..2026-12", t[t.ed >= "2025-08-01"])):
        a = part[part.weak == True].groupby("ed").R.mean(); b = part[part.weak == False].groupby("ed").R.mean()
        x = (a - b).dropna()
        tt = x.mean() / (x.std() / np.sqrt(len(x))) if len(x) > 2 else float("nan")
        out.append(f"{lab}: weak {len(part[part.weak == True])} trades {part[part.weak == True].R.mean():+.2f}R vs rest "
                   f"{part[part.weak == False].R.mean():+.2f}R; same-day diff {x.mean():+.2f}R t {tt:+.2f} ({len(x)} days)")
    print(name); [print("   ", o) for o in out]
r10 = idx / idx.shift(10) - 1; r20 = idx / idx.shift(20) - 1
test("V1 weakest of 6 groups by 10-session return", r10.eq(r10.min(axis=1), axis=0))
test("V2 weakest of 6 groups by 20-session return", r20.eq(r20.min(axis=1), axis=0))
lag = r10.sub(r10.median(axis=1), axis=0)
test("V3 group 10-session return 5+ points below the median group", lag < -0.05)
print("latest 10-session group returns (official, to the last close):"); print((r10.iloc[-1] * 100).round(1).to_string())
