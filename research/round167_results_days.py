"""Round 167 (Improver, Dec 12 2026, imp-20261208-2): our rules' trades that hold through a company's results day.

Every trade the whole-account simulator makes (research/earned_sizing.py, today's sizes, official prices, 0.2%) in our
10 nuclear names, split by whether the lot was held over a results day (memory/earnings_dates.json "past": the day of
the release; a lot bought at the close the day before or earlier and sold on or after it). Results dates are announced
weeks ahead, so a rule could know them at the buy. Question: do held-through-results trades do worse or swing more, so
that skipping or halving them helps? Only 2021-26 has results dates for most names (2016-20 has 3): one half only.
Output: research/round167_results_days.json
"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import earned_sizing as es

ED = json.load(open(os.path.join(HERE, "..", "memory", "earnings_dates.json")))["past"]
start = str(max(pd.Timestamp("2016-01-01"), es.sma.first_valid_index()).date())
r = es.run(start, dict(es.BASE, _used={}))
tr = r["trades"].copy(); tr = tr[tr.tk.isin(es.NUC)]
tr["entry"] = pd.to_datetime(tr.entry); tr["exit"] = pd.to_datetime(tr.exit)
first = {t: min(v) for t, v in ED.items() if v}


def over(row):
    return any(row.entry < pd.Timestamp(d) <= row.exit for d in ED.get(row.tk, []))


tr["covered"] = [pd.Timestamp(first.get(t, "2100-01-01")) <= e for t, e in zip(tr.tk, tr.entry)]   # results dates known for this stock by then
tr["through"] = tr.apply(over, axis=1)
tr = tr[tr.covered]


def s(x):
    n = len(x)
    if n == 0:
        return dict(n=0)
    return dict(n=n, avg_pct=round(x.ret.mean() * 100, 2), sd_pct=round(x.ret.std(ddof=1) * 100, 2) if n > 1 else None,
                worst_pct=round(x.ret.min() * 100, 1), won=round((x.ret > 0).mean(), 2), dollars=round(float((x.ret * x.cost).sum()), 1))


a, b = tr[tr.through], tr[~tr.through]
diff = a.ret.mean() - b.ret.mean()
se = np.sqrt(a.ret.var(ddof=1) / len(a) + b.ret.var(ddof=1) / len(b)) if len(a) > 1 else np.nan
out = {"about": __doc__.strip().split("\n")[0], "trades_with_dates": len(tr), "through_results": s(a), "not_through": s(b),
       "diff_pct": round(diff * 100, 2), "t_diff": round(float(diff / se), 2) if se == se else None,
       "by_rule": {k: s(g) for k, g in a.groupby("rule")}, "by_stock": {k: s(g) for k, g in a.groupby("tk")},
       "through_trades": [dict(rule=x.rule, tk=x.tk, entry=str(x.entry.date()), exit=str(x.exit.date()), ret_pct=round(x.ret * 100, 1)) for x in a.itertuples()]}
json.dump(out, open(os.path.join(HERE, "round167_results_days.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "through_trades"}, indent=1)); print(out["through_trades"])
