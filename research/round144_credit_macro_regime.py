"""Round 144 (Explorer, credit_macro beat, first run). Does the credit / rates / dollar / utilities backdrop change
what our nuclear basket does next, or how well sharp drops rebound?

Official daily prices only (officialdaily.load, 2016 on). DGS10/DGS3MO are not in the price files yet, so the regimes
are read from official fund prices: IEF (7-10y Treasuries: falls when yields jump), HYG minus IEF (junk bonds vs
Treasuries: falls when credit spreads widen), UUP (dollar), XLU minus SPY (money hiding in utilities), and HYG under
its own 200-day average (slow credit trend). Fixed thresholds (no full-sample percentiles), all known at close t.

Outcomes, entered at the close of t+1 (a full session after the signal, no look-ahead):
  basket20 : equal-weight CCJ NXE UEC DNN UUUU LEU BWXT CEG VST TLN, next 20 sessions minus SPY
  rebound10: a name down 15%+ over 5 sessions (first such day in 10): next 10 sessions minus SPY, 0.2% costs
Each cell is compared with ALL days (or all sharp drops) of the same era; t-stats use one number per calendar month
(month means of regime days minus the era's average), so overlapping days are not counted as independent.
Variants: 5 regimes x 2 sides x 2 outcomes = 20.
Run: python3 datarepo.py link ../swing-desk-data ; python3 research/round144_credit_macro_regime.py
"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import officialdaily as od

OURS = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
MAC = ["SPY", "IEF", "HYG", "UUP", "XLU"]
ERAS = [("2016-20", "2016-01-01", "2020-12-31"), ("2021-26", "2021-01-01", "2026-12-31")]


def main():
    spy = od.load(["SPY"], field="close").SPY.dropna(); idx = spy.index            # SPY days only (holiday-row trap)
    ret = od.load(OURS + MAC, field="ret").reindex(idx)
    vol = od.load(OURS, field="volume").reindex(idx)
    ret[OURS] = ret[OURS].where(vol > 0)
    cum = (1 + ret.fillna(0)).cumprod()
    r20 = cum / cum.shift(20) - 1
    hyg200 = cum.HYG / cum.HYG.rolling(200).mean() - 1
    reg = {
        "yields_jump (IEF 20d <= -2%)": r20.IEF <= -.02, "yields_drop (IEF 20d >= +2%)": r20.IEF >= .02,
        "credit_stress (HYG-IEF 20d <= -2%)": (r20.HYG - r20.IEF) <= -.02,
        "credit_easing (HYG-IEF 20d >= +2%)": (r20.HYG - r20.IEF) >= .02,
        "dollar_up (UUP 20d >= +2%)": r20.UUP >= .02, "dollar_down (UUP 20d <= -2%)": r20.UUP <= -.02,
        "utilities_lead (XLU-SPY 20d >= +4%)": (r20.XLU - r20.SPY) >= .04,
        "utilities_lag (XLU-SPY 20d <= -4%)": (r20.XLU - r20.SPY) <= -.04,
        "junk_below_200d": hyg200 < 0, "junk_above_200d": hyg200 >= 0,
    }
    bret = ret[OURS].mean(axis=1)                                                    # equal weight of names trading
    bcum = (1 + bret.fillna(0)).cumprod()
    fwd = lambda c, h: c.shift(-(1 + h)) / c.shift(-1) - 1                           # enter close t+1, hold h
    basket20 = fwd(bcum, 20) - fwd(cum.SPY, 20)
    # sharp drops: name down 15%+ in 5 sessions, first in 10
    ev = []
    for t in OURS:
        c = cum[t].where(ret[t].notna())
        hit = (c / c.shift(5) - 1) <= -.15
        first = hit & ~(hit.shift(1).rolling(10, min_periods=1).max().fillna(0).astype(bool))
        f = fwd(cum[t], 10) - fwd(cum.SPY, 10) - .002
        for d in idx[first.fillna(False).values]:
            if not np.isnan(f[d]): ev.append((d, t, f[d]))
    E = pd.DataFrame(ev, columns=["d", "t", "x"]).set_index("d").sort_index()

    def cell(x, base):
        x = x.dropna()
        if len(x) < 5: return {"n": int(len(x))}
        m = (x - base).groupby(x.index.to_period("M")).mean()
        t = m.mean() / (m.std() / np.sqrt(len(m))) if len(m) > 2 and m.std() > 0 else float("nan")
        return {"n": int(len(x)), "months": int(len(m)), "mean": round(x.mean() * 100, 2),
                "vs_all": round((x.mean() - base) * 100, 2), "win": int(round((x > 0).mean() * 100)), "t": round(float(t), 1)}

    out = {"about": __doc__.split("\n")[0], "last_day": str(idx[-1].date()), "variants": 20, "eras": {}}
    for name, a, b in ERAS + [("all", "2016-01-01", "2026-12-31")]:
        bb = basket20[a:b]; ee = E[a:b]
        o = {"all_days": {"basket20": {"n": int(bb.notna().sum()), "mean": round(bb.mean() * 100, 2)},
                          "rebound10": {"n": int(len(ee)), "mean": round(ee.x.mean() * 100, 2),
                                        "win": int(round((ee.x > 0).mean() * 100))}}}
        for k, mask in reg.items():
            mk = mask[a:b]
            o[k] = {"days_pct": int(round(mk.mean() * 100)),
                    "basket20": cell(bb[mk], bb.mean()),
                    "rebound10": cell(ee.x[mask.reindex(ee.index).values], ee.x.mean())}
        out["eras"][name] = o
    out["now"] = {k: bool(v.iloc[-1]) for k, v in reg.items()}
    out["now_values"] = {"IEF_20d": round(r20.IEF.iloc[-1] * 100, 2), "HYG-IEF_20d": round((r20.HYG - r20.IEF).iloc[-1] * 100, 2),
                         "UUP_20d": round(r20.UUP.iloc[-1] * 100, 2), "XLU-SPY_20d": round((r20.XLU - r20.SPY).iloc[-1] * 100, 2),
                         "HYG_vs_200d": round(hyg200.iloc[-1] * 100, 2)}
    # Part 2: Fed rate-HIKE decision days (a 25bp hike is priced for Dec 9 2026). Dates typed from the Fed's published
    # statement days (not read from a file this run; check against research/macro_release_dates.json when the VM builds it).
    # Measures, group minus SPY: into5 (5 sessions before, ending the close before), day0 (decision day), after5 and
    # after20 (from the decision-day close). 3 groups x 4 measures = 12 more variants (32 in all).
    HIKES = ["2016-12-14", "2017-03-15", "2017-06-14", "2017-12-13", "2018-03-21", "2018-06-13", "2018-09-26", "2018-12-19",
             "2022-03-16", "2022-05-04", "2022-06-15", "2022-07-27", "2022-09-21", "2022-11-02", "2022-12-14", "2023-02-01",
             "2023-03-22", "2023-05-03", "2023-07-26", "2026-09-16"]
    groups = {"basket": OURS, "uranium": ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU"], "power": ["CEG", "VST", "TLN", "BWXT"]}
    gc = {g: (1 + ret[m].mean(axis=1).fillna(0)).cumprod() for g, m in groups.items()}
    rows = []
    for d in HIKES:
        i = idx.get_loc(pd.Timestamp(d)); r = {"d": d}
        for g, c in gc.items():
            x = lambda a, b: ((c.iloc[b] / c.iloc[a] - 1) - (cum.SPY.iloc[b] / cum.SPY.iloc[a] - 1)) if b < len(idx) else np.nan
            r.update({f"{g}_into5": x(i - 6, i - 1), f"{g}_day0": x(i - 1, i), f"{g}_after5": x(i, i + 5), f"{g}_after20": x(i, i + 20)})
        r["spy_day0"] = cum.SPY.iloc[i] / cum.SPY.iloc[i - 1] - 1
        rows.append(r)
    H = pd.DataFrame(rows).set_index("d")

    def hs(X):
        o = {"n": int(len(X))}
        for k in X.columns:
            v = X[k].dropna()
            o[k] = {"mean": round(v.mean() * 100, 2), "median": round(v.median() * 100, 2), "win": int(round((v > 0).mean() * 100)),
                    "t": round(float(v.mean() / (v.std() / np.sqrt(len(v)))), 1), "n": int(len(v))}
        return o
    out["variants"] = 32
    out["hike_days"] = {"2016-18": hs(H[:"2018-12-31"]), "2022-26": hs(H["2022-01-01":]), "all": hs(H),
                        "rows": {d: {k: round(float(v) * 100, 2) for k, v in r.items() if k != "d" and not pd.isna(v)} for d, r in zip(H.index, rows)}}
    json.dump(out, open(f"{HERE}/round144_credit_macro_regime.json", "w"), indent=1)
    for era in ("2016-18", "2022-26", "all"):
        print("HIKES", era, {k: (v["mean"], v["t"], v["win"]) if isinstance(v, dict) else v for k, v in out["hike_days"][era].items()})
    for era, o in out["eras"].items():
        print("==", era, o["all_days"])
        for k, v in o.items():
            if k != "all_days": print(f"  {k:38s} {v['days_pct']:3d}% | b20 {v['basket20']} | reb {v['rebound10']}")
    print(out["now"], out["now_values"])


if __name__ == "__main__":
    main()
