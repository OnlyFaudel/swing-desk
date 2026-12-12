"""Hunter, Dec 12 2026: failure_pattern-1bae1bfa56 ("54 failures in 4 weeks: missed_mover|flat/nervous").

1) Base rate: how many field stocks meet misses.py's missed_mover test (up >= 2x the median |daily move| of the prior 60
   sessions, or +15% over 5 sessions) on an ordinary day since 2016, and on high-VIX days (^VIX read with
   officialdaily.known(), so only what was known by that day's close). Descriptive, not a trial.
2) Repeat names: is a stock that was a mover in the prior 20 sessions likelier to be one today? Descriptive.
3) Follow-through (2 trials, family big_move_followthrough): buy a "day" mover at that day's close, hold 1 or 5 sessions,
   minus the same-day average of the whole field over the same window, 0.10% round-trip cost, averaged by mover day
   first, halves 2016-20 and 2021-26.
Official Alpaca daily data (data/daily, linked from the private repo). Prints only percentages and counts."""
import json
import math
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import officialdaily  # noqa: E402
import misses  # noqa: E402

cfg = json.load(open(os.path.join(ROOT, "config.json")))
_, field = misses.universe(cfg)
ret = officialdaily.load(field, "2016-01-01", "2026-12-11", "ret").sort_index()
ret = ret[[c for c in field if c in ret.columns]]
usual = ret.abs().shift(1).rolling(misses.USUAL_DAYS, min_periods=misses.MIN_DAYS).median()
week = (1 + ret).rolling(5).apply(np.prod, raw=True) - 1
day_m = (ret > 0) & (ret >= misses.BIG_X * usual)
week_m = week >= misses.WEEK_PCT / 100
mover = (day_m | week_m) & usual.notna()
priced = usual.notna() & ret.notna()
count = mover.sum(axis=1)
n_priced = priced.sum(axis=1)
share = (count / n_priced.replace(0, np.nan))

try:
    vix = officialdaily.known(["^VIX"], "2016-01-01", "2026-12-11").sort_index()
    vix = vix["^VIX"] if "^VIX" in getattr(vix, "columns", []) else vix.iloc[:, 0]
    vix = vix.reindex(ret.index).ffill()
except Exception as e:  # noqa: BLE001
    print("vix known():", type(e).__name__, str(e)[:120])
    vix = pd.Series(np.nan, index=ret.index)

out = {}
idx = ret.index
full = n_priced >= 0.9 * len(ret.columns)
print(f"field {len(ret.columns)} names; days with 90%+ priced: {int(full.sum())}")
for name, m in [("all days", full), ("2016-20", full & (idx < "2021-01-01")), ("2021-26", full & (idx >= "2021-01-01")),
                ("VIX known >= 20", full & (vix >= 20)), ("VIX known < 20", full & (vix < 20)),
                ("last 4 weeks (Nov 13-Dec 11)", full & (idx >= "2026-11-13")),
                ("Dec 1-11 (logged)", full & (idx >= "2026-12-01"))]:
    c = count[m]
    s = share[m]
    out[name] = {"days": int(m.sum()), "movers_per_day": round(float(c.mean()), 2), "median": float(c.median()),
                 "share_of_field_pct": round(float(s.mean()) * 100, 2),
                 "per_20_sessions": round(float(c.mean()) * 20, 1)}
    print(name, out[name])
# a 20-session window total, how often >= 54
roll = count.where(full).rolling(20).sum().dropna()
out["20_session_totals"] = {"median": float(roll.median()), "p10": float(roll.quantile(.1)), "p90": float(roll.quantile(.9)),
                            "share_of_windows_ge_54_pct": round(float((roll >= 54).mean()) * 100, 1)}
print("20-session totals:", out["20_session_totals"])
recent = count[idx >= "2026-11-13"]
print("daily counts since Nov 13:", {str(k.date()): int(v) for k, v in recent.items()})

# 2) repeat names
prior = mover.shift(1).rolling(20, min_periods=1).max().fillna(0).astype(bool)
a = mover[prior & priced].sum().sum() / max(1, (prior & priced).sum().sum())
b = mover[~prior & priced].sum().sum() / max(1, (~prior & priced).sum().sum())
out["repeat"] = {"p_mover_if_mover_in_prior_20_pct": round(a * 100, 2), "p_mover_otherwise_pct": round(b * 100, 2)}
print("repeat:", out["repeat"])
top = mover[idx >= "2016-01-01"].sum() / priced.sum()
out["most_frequent_movers_pct_of_days"] = {k: round(v * 100, 1) for k, v in top.sort_values(ascending=False).head(8).items()}
print("most frequent:", out["most_frequent_movers_pct_of_days"])

# 3) follow-through
COST = 0.001
res = {}
for h in (1, 5):
    fwd = (1 + ret).iloc[::-1].rolling(h).apply(np.prod, raw=True).iloc[::-1].shift(-1) - 1  # sessions d+1..d+h
    field_avg = fwd.mean(axis=1)
    ex = fwd.sub(field_avg, axis=0) - COST
    ex = ex.where(day_m & usual.notna())
    by_day = ex.mean(axis=1).dropna()
    nmov = ex.notna().sum(axis=1)
    for half, m in [("2016-20", by_day.index < "2021-01-01"), ("2021-26", by_day.index >= "2021-01-01")]:
        x = by_day[m]
        t = x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))
        res[f"hold {h}, {half}"] = {"days": len(x), "trades": int(nmov[x.index].sum()),
                                    "excess_pct": round(x.mean() * 100, 3), "t": round(float(t), 2),
                                    "win_days_pct": round(float((x > 0).mean()) * 100, 1)}
        print(f"hold {h} {half}", res[f"hold {h}, {half}"])
out["followthrough"] = res
N = 36 + 2
out["luck_bar"] = {"family": "big_move_followthrough", "N": N, "bar": round(max(2, math.sqrt(2 * math.log(N))), 2)}
print(out["luck_bar"])
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hunt_missed_mover_dec12.json"), "w"), indent=1)
