"""Round 175 (Explorer, new beat year_end_flows, run 1). Does December tax-loss selling push the year's losers down
into mid-December, and do they rebound late December / early January (the 'January effect')?

Why: US holders can deduct realized losses only if they sell by Dec 31; the wash-sale rule keeps them out 30 days, so
the year's losers face extra selling in December and lose that selling pressure in January. Our small caps (OKLO, NNE,
SMR, LTBR, ASPI, the miners) are retail-heavy and swing 50%+ in a year, which is where the literature finds the effect.
Nobody on the desk had tested it (0 desk facts mention tax-loss or January effect).

Set-up, no look-ahead: decision close D = last session on or before Dec 15 of year Y. YTD = compounded official
adjusted ret from the first session of Y through D (known at D's close). Groups: losers YTD <= -30%; bottom fifth;
top fifth (winners). Windows (entry next session's close-to-close rets, i.e. from close D):
  late  : D -> last session of Y
  jan   : last session of Y -> 10th session of Y+1
  both  : D -> 10th session of Y+1
Equal-weight group return minus SPY, minus 0.2% cost (one round trip). One number per year (returns clustered by
year, so t-stats have n=5 per half: low power, said plainly). Universes: ours (pattern_lab 'all', the tradable set)
and the wide set (every stock/fund in data/daily) for discovery. Eras by Y: 2016-20 and 2021-25.
Variants: 2 universes x 3 windows x 2 loser definitions = 12 (+ winners and the Dec 1->D pressure leg, descriptive).
Run: python3 datarepo.py link ../swing-desk-data ; python3 research/round175_tax_loss_turn.py
"""
import os, sys, json
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import officialdaily as od
import pattern_lab as pl

COST = 0.002
ETF_LIKE = {"SPY", "QQQ", "IWM", "DIA"}


def main():
    cfg = json.load(open(os.path.join(os.path.dirname(HERE), "config.json")))
    ours = sorted(set(pl.universe(cfg)["all"]) - {"SPY", "^VIX"})
    ret = od.load(None, start="2015-12-01", field="ret")
    vol = od.load(None, start="2015-12-01", field="volume").reindex_like(ret)
    ret = ret.where(vol > 0)
    ret = ret[[c for c in ret.columns if not c.startswith("^") and c.isupper() and c not in
               ("DGS3MO", "DGS10", "HENRYHUB", "WTI", "BRENT")]]
    ret = ret[ret["SPY"].notna()]  # drop holiday rows (no SPY session)
    idx = ret.index; spy = ret["SPY"]
    print("sessions", idx[0].date(), "to", idx[-1].date(), "| names", ret.shape[1], "| ours", len([t for t in ours if t in ret]))
    rows = []
    for Y in range(2016, 2026):
        yr = idx[idx.year == Y]; ny = idx[idx.year == Y + 1]
        D = yr[yr <= pd.Timestamp(f"{Y}-12-15")][-1]; E = yr[-1]; J = ny[9]
        d1 = yr[yr >= pd.Timestamp(f"{Y}-12-01")][0]
        ytd = (1 + ret.loc[yr[0]:D]).prod(min_count=150) - 1
        ytd = ytd[ret.loc[yr[0]:D].count() >= 150]

        def win(a, b):  # compounded ret after close a through close b
            r = ret.loc[(ret.index > a) & (ret.index <= b)]
            ok = r.count() >= len(r) - 1
            return ((1 + r.fillna(0)).prod() - 1).where(ok)
        W = {"late": win(D, E), "jan": win(E, J), "both": win(D, J), "pressure": win(d1 - pd.Timedelta(days=1), D)}
        for uname, names in (("ours", [t for t in ours if t in ytd.index]), ("wide", [t for t in ytd.index if t not in ETF_LIKE])):
            y = ytd.reindex(names).dropna()
            q20, q80 = y.quantile(0.2), y.quantile(0.8)
            groups = {"ytd<=-30%": y[y <= -0.30].index, "bottom5th": y[y <= q20].index, "top5th": y[y >= q80].index}
            for g, members in groups.items():
                for w, wr in W.items():
                    v = wr.reindex(members).dropna()
                    if len(v) == 0: continue
                    ex = v.mean() - wr.get("SPY", np.nan) - (COST if w != "pressure" else 0)
                    rows.append(dict(Y=Y, era="2016-20" if Y <= 2020 else "2021-25", uni=uname, group=g, win=w,
                                     n=len(v), ex=ex, hit=float((v - wr["SPY"] > COST).mean())))
    df = pd.DataFrame(rows)
    out = []
    for (u, g, w, e), s in df.groupby(["uni", "group", "win", "era"]):
        m, sd, k = s.ex.mean(), s.ex.std(ddof=1), len(s)
        out.append(dict(uni=u, group=g, win=w, era=e, years=k, avg_names=round(s.n.mean(), 1), mean_pct=round(100 * m, 2),
                        t=round(m / (sd / np.sqrt(k)), 2) if k > 2 and sd > 0 else np.nan,
                        yrs_pos=int((s.ex > 0).sum()), hit=round(s.hit.mean(), 2)))
    o = pd.DataFrame(out)
    pd.set_option("display.width", 200); pd.set_option("display.max_rows", 200)
    print(o.to_string(index=False))
    print("\nper-year, wide bottom5th 'both' and ours ytd<=-30% 'both' (% vs SPY after cost):")
    for u, g in (("wide", "bottom5th"), ("ours", "ytd<=-30%"), ("ours", "bottom5th")):
        s = df[(df.uni == u) & (df.group == g) & (df.win == "both")]
        print(u, g, {int(r.Y): (round(100 * r.ex, 1), int(r.n)) for r in s.itertuples()})
    # 2026 snapshot: our names' YTD through the last saved close
    yr = idx[idx.year == 2026]
    ytd26 = ((1 + ret.loc[yr[0]:]).prod(min_count=150) - 1).reindex(ours).dropna().sort_values()
    print("\n2026 YTD through", idx[-1].date(), "ours <= -30%:", {k: round(100 * v) for k, v in ytd26[ytd26 <= -0.3].items()})
    print("ours bottom fifth:", {k: round(100 * v) for k, v in ytd26[ytd26 <= ytd26.quantile(0.2)].items()})
    o.to_json(os.path.join(HERE, "round175_tax_loss_turn.json"), orient="records", indent=1)


if __name__ == "__main__":
    main()
