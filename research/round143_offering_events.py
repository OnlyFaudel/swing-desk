"""Round 143 (Explorer, dilution beat). Equity and convertible raises in our core names on OFFICIAL daily prices.

House-standard rerun of round 78's question (does a name lag, or bounce, after it sells new shares?) with what a cloud
run can reach: the Hunter's 16 verified share_offering events (research/hunt/events.json, each with its publication
time checked against 15-minute bars where possible) plus 3 dated at-the-market launches already in desk facts
(OKLO May 13 2026 and Sep 11 2026, SMR Aug 11 2026; time of day unknown, so only the day+1 entry is clean for them).
The full EDGAR 424B5 list (round78 'download') still needs the VM.

Day 0 = first session that could react. Measures, stock minus benchmark (SPY and URA), costs 0.2% round trip:
  pre20 : 20 sessions before day 0        react : close before -> day-0 close (not tradeable)
  e0_h  : buy day-0 close, hold h          e1_h  : buy day+1 close, hold h (safe when the time of day is unknown)
h = 5, 20, 40. Eras 2016-20 / 2021-26. t-stats on month means. Variants: 2 entries x 3 holds x 2 benchmarks = 12.
Run: python3 datarepo.py link ../swing-desk-data ; python3 research/round143_offering_events.py
"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import officialdaily as od

EXTRA = [("OKLO", "2026-05-13", "atm"), ("OKLO", "2026-09-11", "atm"), ("SMR", "2026-08-11", "atm")]


def main():
    ev = [(x["ticker"], x["date"], "convertible" if "convertible" in x["title"].lower() else
           ("atm" if "at-the-market" in x["title"].lower() else "equity"))
          for x in json.load(open(f"{HERE}/hunt/events.json")) if x.get("card") == "share_offering"] + EXTRA
    tick = sorted({t for t, _, _ in ev})
    spy = od.load(["SPY"], field="close").SPY.dropna(); idx = spy.index          # SPY days only (holiday-row trap)
    px = od.load(tick + ["URA"], field="close").reindex(idx)
    vol = od.load(tick, field="volume").reindex(idx)
    px[tick] = px[tick].where(vol > 0)                                             # mask filler rows
    ret = od.load(tick + ["URA", "SPY"], field="ret").reindex(idx)
    cum = (1 + ret.fillna(0)).cumprod().where(px.assign(SPY=spy).notna())          # adjusted total-return index

    def ex(t, b, a, c, cost=0.0):
        if a < 0 or c >= len(idx): return np.nan
        return (cum[t].iloc[c] / cum[t].iloc[a] - 1) - (cum[b].iloc[c] / cum[b].iloc[a] - 1) - cost

    rows = []
    for t, d, kind in ev:
        i = idx.searchsorted(pd.Timestamp(d))
        r = dict(t=t, d=idx[i], kind=kind)
        for b in ("SPY", "URA"):
            r[f"pre20_{b}"] = ex(t, b, i - 21, i - 1); r[f"react_{b}"] = ex(t, b, i - 1, i)
            for h in (5, 20, 40):
                r[f"e0_{h}_{b}"] = ex(t, b, i, i + h, .002); r[f"e1_{h}_{b}"] = ex(t, b, i + 1, i + 1 + h, .002)
        rows.append(r)
    R = pd.DataFrame(rows).sort_values("d")
    out = {}

    def summ(X, label):
        res = {"n": int(len(X))}
        for c in [k for k in R.columns if k not in ("t", "d", "kind")]:
            v = X[c].dropna()
            if len(v) < 3: continue
            m = v.groupby(X.loc[v.index, "d"].dt.to_period("M")).mean()
            tt = m.mean() / (m.std() / np.sqrt(len(m))) if len(m) > 2 and m.std() > 0 else float("nan")
            res[c] = dict(n=int(len(v)), mean=round(v.mean() * 100, 2), median=round(v.median() * 100, 2),
                          win=int(round((v > 0).mean() * 100)), t=round(float(tt), 1))
        out[label] = res
        print(f"\n{label}  n={len(X)}")
        for c, s in res.items():
            if c != "n": print(f"  {c:12s} n{s['n']:3d} mean {s['mean']:+7.2f}%  med {s['median']:+7.2f}%  win {s['win']:3d}%  t {s['t']:+.1f}")

    summ(R, "all 2016-26"); summ(R[R.d < "2021"], "2016-20"); summ(R[R.d >= "2021"], "2021-26")
    summ(R[R.kind != "convertible"], "equity+atm only"); summ(R[R.kind == "convertible"], "convertibles")
    summ(R[R.t == "DNN"], "DNN only"); summ(R[R.t != "DNN"], "ex-DNN")
    # baseline: the same names on any day, hold 20 vs SPY and URA after cost
    base = {}
    for b in ("SPY", "URA"):
        f = (cum[tick].shift(-20) / cum[tick] - 1).sub(cum[b].shift(-20) / cum[b] - 1, axis=0) - .002
        base[b] = {e: round(float(f.loc[a:z].stack().mean()) * 100, 2) for e, a, z in (("2016-20", "2016", "2020-12-31"), ("2021-26", "2021", "2027"))}
    print("\nbaseline hold-20, same names any day:", base)
    pd.set_option("display.width", 250)
    print(R[["t", "d", "kind", "pre20_SPY", "react_SPY", "e0_5_URA", "e0_20_URA", "e1_20_URA", "e0_40_URA"]].round(3).to_string(index=False))
    json.dump(dict(events=len(R), variants=12, baseline_hold20=base, results=out,
                   rows=[dict(t=r.t, d=str(r.d.date()), kind=r.kind) for r in R.itertuples()]),
              open(f"{HERE}/round143_offering_events.json", "w"), indent=1)


if __name__ == "__main__":
    main()
