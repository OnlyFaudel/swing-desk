"""Round 118 (Creator thread 3 -> quick test): do company investor / analyst days move the stock?

Events: research/investor_days.json (65 company-hosted investor/analyst days 2016-2026 for our nuclear names and related
power/grid companies, each dated from a press release / SEC filing / company page; 'skip' = stock not yet trading).
Prices: officialdaily (Alpaca official daily, 2016+). No yfinance.

Timing (no look-ahead):
  day0 = first session whose close comes after the event starts (start >= 16:00 ET -> next session).
  ann  = first session whose close comes after the announcement (announcement time unknown, so the session AFTER the
         announcement date is used as the earliest tradeable close).
Windows (stock minus SPY, and minus XLU for the power/utility group as a check):
  runup  : close(ann) -> close(day0-1)        buy once announced, sell the evening before   (cost 0.2%)
  pre5   : close(day0-6) -> close(day0-1)     5 sessions into the event                      (cost 0.2%)
  day0   : close(day0-1) -> close(day0)       reaction (not a trade, for reading)
  post5  : close(day0) -> close(day0+5)       buy the close of the event day                 (cost 0.2%)
  post20 : close(day0) -> close(day0+20)                                                     (cost 0.2%)
Eras: 2016-20 vs 2021-26. Same-day events are averaged into one day (clustered by date). Placebo: same tickers,
500 random draws of dates (same count per era) for the pre5 and post20 windows.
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
ev = [e for e in json.load(open(os.path.join(ROOT, "research", "investor_days.json")))["events"] if not e.get("skip")]
tick = sorted({e["ticker"] for e in ev} | {"SPY", "XLU"})
ret = officialdaily.load(tick, "2016-01-01", "2026-12-31", "ret").sort_index()
idx = ret.index
cum = (1 + ret.fillna(0)).cumprod()


def first_close_after(date, time_et):
    d = pd.Timestamp(date)
    late = time_et is not None and str(time_et)[:2].isdigit() and int(str(time_et)[:2]) >= 16
    pos = idx.searchsorted(d, side="right" if late else "left")
    return pos


def window(t, a, b, bench="SPY"):
    if a < 0 or b >= len(idx) or b <= a:
        return np.nan
    s = cum[t].iloc[b] / cum[t].iloc[a] - 1
    m = cum[bench].iloc[b] / cum[bench].iloc[a] - 1
    if np.isnan(ret[t].iloc[a + 1:b + 1]).any():
        return np.nan
    return s - m


rows = []
for e in ev:
    t = e["ticker"]
    p0 = first_close_after(e["date"], e.get("time_et"))
    if p0 >= len(idx) or pd.isna(ret[t].iloc[p0]):
        continue
    pa = None
    if e.get("announced"):
        pa = idx.searchsorted(pd.Timestamp(e["announced"]), side="right")  # session after the announcement date
    r = {"ticker": t, "date": str(idx[p0].date()), "group": e["group"], "era": "2016-20" if idx[p0].year <= 2020 else "2021-26",
         "targets": e.get("new_targets"), "earn_same_day": bool(e.get("earnings_same_day"))}
    for bench in ("SPY", "XLU"):
        sfx = "" if bench == "SPY" else "_xlu"
        r["runup" + sfx] = window(t, pa, p0 - 1, bench) - COST if pa is not None and p0 - 1 - pa >= 1 else np.nan
        r["pre5" + sfx] = window(t, p0 - 6, p0 - 1, bench) - COST
        r["day0" + sfx] = window(t, p0 - 1, p0, bench)
        r["post5" + sfx] = window(t, p0, p0 + 5, bench) - COST
        r["post20" + sfx] = window(t, p0, p0 + 20, bench) - COST
    rows.append(r)
df = pd.DataFrame(rows)


def stat(x):
    x = x.dropna()
    if len(x) < 3:
        return dict(n=len(x), mean=np.nan, med=np.nan, t=np.nan, up=np.nan)
    return dict(n=len(x), mean=round(x.mean() * 100, 2), med=round(x.median() * 100, 2),
                t=round(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))), 2), up=round((x > 0).mean() * 100))


def clustered(sub, col):
    return sub.groupby("date")[col].mean()


out = {"events_used": len(df), "cells": {}}
cols = ["runup", "pre5", "day0", "post5", "post20"]
for g in ["all", "nuclear_core", "power_grid_related"]:
    for era in ["all", "2016-20", "2021-26"]:
        sub = df if g == "all" else df[df.group == g]
        if era != "all":
            sub = sub[sub.era == era]
        for c in cols + [c + "_xlu" for c in cols]:
            out["cells"][f"{g}|{era}|{c}"] = stat(clustered(sub, c)) if len(sub) else {}
# slices
for name, sub in [("new_targets_yes", df[df.targets == "yes"]), ("not_earnings_day", df[~df.earn_same_day])]:
    for c in cols:
        out["cells"][f"{name}|all|{c}"] = stat(clustered(sub, c))

# placebo: random dates for the same tickers, per era
rng = np.random.default_rng(118)
plac = {}
for era, (lo, hi) in {"2016-20": ("2016-02-01", "2020-12-31"), "2021-26": ("2021-01-04", "2026-10-30")}.items():
    sub = df[df.era == era]
    real = {c: clustered(sub, c).mean() for c in ("pre5", "post20")}
    cand = np.where((idx >= lo) & (idx <= hi))[0]
    sims = {c: [] for c in real}
    for _ in range(500):
        vals = {c: [] for c in real}
        for t in sub.ticker:
            ok = cand[~np.isnan(ret[t].values[cand])]
            p0 = rng.choice(ok)
            vals["pre5"].append(window(t, p0 - 6, p0 - 1) - COST)
            vals["post20"].append(window(t, p0, p0 + 20) - COST)
        for c in real:
            sims[c].append(np.nanmean(vals[c]))
    plac[era] = {c: dict(real=round(real[c] * 100, 2), placebo_mean=round(np.mean(sims[c]) * 100, 2),
                         p_real_above=round(float(np.mean(np.array(sims[c]) >= real[c])), 3)) for c in real}
out["placebo"] = plac
out["events"] = df.round(4).to_dict("records")

for k, v in out["cells"].items():
    if v and not k.endswith("_xlu") or (v and "power" in k):
        print(k, v)
print(json.dumps(plac, indent=1))
json.dump(out, open(os.path.join(ROOT, "research", "round118_investor_days.json"), "w"), indent=1, default=str)
