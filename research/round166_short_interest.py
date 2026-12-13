"""Round 166 (Improver, weekend data audit Dec 12 2026): does FINRA short interest predict our stocks' next two weeks?

memory/short_interest.json holds about 26 settlements per stock (Oct 31 2025 to Nov 30 2026). FINRA publishes about 7
business days after each settlement; a settlement counts here from the close of the 9th trading session after it (later
than publication, so nothing is used before it was public). For each settlement, the stocks with data are ranked by
(a) the change in shares short since the last settlement, (b) days to cover; the score is the rank correlation with the
next 10 sessions' adjusted return net of the average of the same stocks (picking, not timing), one value per settlement,
t over settlements. Also the top fifth minus the bottom fifth. 2 variants, new family short_interest (bar 2.0).
Single period only: the file begins in late Oct 2025 (2016-20 needs FINRA's archive, data request imp-20261205-4).
Output: research/round166_short_interest.json
"""
import json, os, sys
import numpy as np, pandas as pd
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, ROOT)
import officialdaily as od

SI = json.load(open(os.path.join(ROOT, "memory", "short_interest.json")))["by_ticker"]
rows = [dict(t=t, d=r["date"], chg=r.get("change_pct"), dtc=r.get("days_to_cover")) for t, v in SI.items() for r in v
        if not r.get("split")]
df = pd.DataFrame(rows)
tick = sorted(df.t.unique())
ret = od.load(tick, "2025-10-01", "2026-12-11", "ret")
days = ret.index
LAG, H = 9, 10
out = {"about": __doc__.strip().split("\n")[0], "stocks": len(tick), "settlements": int(df.d.nunique()), "lag_sessions": LAG, "horizon": H}
res = {}
for feat in ("chg", "dtc"):
    ics, spreads, dates = [], [], []
    for d, g in df.groupby("d"):
        k = days.searchsorted(pd.Timestamp(d), side="right") + LAG - 1    # the close of the 9th session after the settlement
        if k + H >= len(days):
            continue
        fwd = (1 + ret.iloc[k + 1:k + 1 + H]).prod() - 1
        g = g.dropna(subset=[feat]).set_index("t")
        g = g[g.index.isin(fwd.dropna().index)]
        if len(g) < 15:
            continue
        f = fwd[g.index]; f = f - f.mean()
        ics.append(g[feat].rank().corr(f.rank())); dates.append(d)
        q = g[feat].rank(pct=True)
        spreads.append(f[q >= 0.8].mean() - f[q <= 0.2].mean())
    a, s = np.array(ics), np.array(spreads)
    tt = lambda x: round(float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))), 2) if len(x) > 2 else None
    res[feat] = dict(settlements=len(a), rank_corr=round(float(a.mean()), 3), t=tt(a), top_minus_bottom_fifth_pct=round(float(s.mean()) * 100, 2),
                     t_spread=tt(s), first=dates[0] if dates else None, last=dates[-1] if dates else None)
out["results"] = {"change in shares short": res["chg"], "days to cover": res["dtc"]}
json.dump(out, open(os.path.join(ROOT, "research", "round166_short_interest.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
