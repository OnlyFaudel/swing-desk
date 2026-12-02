"""Round 126 (Night Shift, 2026-12-02): the LIVE uranium_momentum rule on official prices.

The rule (run.py seasonal_check ~line 2163): when Cameco's month-end uranium SPOT price (UxC/TradeTech average,
memory/intel/uranium_price.json) is up 5%+ on the previous month-end, buy CCJ, UEC, DNN, UUUU and NXE at 4% of the
account each, hold 20 sessions; at most one firing per month. Its feed text claims "+6.5% next month (2007-2026)".
It has never been checked on official prices and it is not in the whole-account simulator (round 64 / 125).
Once sput.json has 21+ daily rows (~Dec 22 2026) the trigger switches to the Sprott trust's NAV-implied price over 21
sessions (any day, still once a month); no official daily uranium history exists in the repo to test that version.

Timing: Cameco posts the month-end row within 1-2 business days (the Nov 30 2026 row was on the page Dec 2 2026;
ANS reported the Nov 2025 row Dec 5 2025). Main entry = close of the 2nd session of the next month; variants 1/3/5.
Prices: officialdaily (Alpaca adjusted daily `ret`), 2016-01 on; eras 2016-20 / 2021-26 (no official source before 2016).
Return = equal-weight basket of the five names that trade (NXE from its NYSE listing), 20 sessions, minus SPY, minus
0.2% round trip. Placebo: the same window after EVERY month (the rule only helps if spot-up months beat that).
One observation per month (windows barely overlap), t across months. Writes research/round126_uranium_momentum.json.
"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import officialdaily as od

NAMES = ["CCJ", "UEC", "DNN", "UUUU", "NXE"]
spot = pd.Series(json.load(open(os.path.join(ROOT, "memory", "intel", "uranium_price.json")))["spot"])
spot.index = pd.PeriodIndex(spot.index, freq="M"); spot = spot.sort_index()
# Nov 2026 month-end read from Cameco's page on 2026-12-02 (not yet in the bot's file)
spot[pd.Period("2026-11", "M")] = 89.78
ch = spot.pct_change()

r = od.load(NAMES + ["SPY", "URA"], "2016-01-01", "2026-12-31", "ret").fillna(np.nan)
days = r.index
COST = 0.002


def window(i0, hold, names=NAMES):
    """compound i0+1 .. i0+hold (bought at the close of session i0)"""
    seg = r.iloc[i0 + 1:i0 + 1 + hold]
    if len(seg) < hold:
        return None
    b = (1 + seg[names]).prod() - 1
    b = b[seg[names].notna().all()]  # names that traded the whole window
    if b.empty:
        return None
    s = (1 + seg["SPY"]).prod() - 1
    return float(b.mean() - COST), float(s), float(b.mean() - COST - s)


def run(th=0.05, entry=2, hold=20, names=NAMES):
    rows = []
    for m in spot.index:
        if m < pd.Period("2016-01", "M") or m >= pd.Period("2026-11", "M"):
            continue
        nxt = m + 1
        sess = days[(days >= nxt.start_time) & (days <= nxt.end_time)]
        if len(sess) < entry:
            continue
        i0 = days.get_loc(sess[entry - 1])
        w = window(i0, hold, names)
        if w is None:
            continue
        rows.append(dict(month=str(m), spot_ch=round(float(ch[m]) * 100, 2), fire=bool(ch[m] >= th), raw=w[0], spy=w[1], ex=w[2],
                         era="2016-20" if m.year <= 2020 else "2021-26"))
    return pd.DataFrame(rows)


def stats(x):
    x = np.asarray(x, float)
    if len(x) < 2:
        return dict(n=len(x), avg=round(float(x.mean()) * 100, 2) if len(x) else None)
    return dict(n=len(x), avg=round(x.mean() * 100, 2), med=round(float(np.median(x)) * 100, 2),
                t=round(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))), 2), won=int((x > 0).mean() * 100))


def summarize(df):
    out = {}
    for era in ("all", "2016-20", "2021-26"):
        d = df if era == "all" else df[df.era == era]
        f, nf = d[d.fire], d[~d.fire]
        diff = None
        if len(f) > 1 and len(nf) > 1:
            se = np.sqrt(f.ex.var(ddof=1) / len(f) + nf.ex.var(ddof=1) / len(nf))
            diff = dict(fire_minus_other=round((f.ex.mean() - nf.ex.mean()) * 100, 2), t=round((f.ex.mean() - nf.ex.mean()) / se, 2))
        out[era] = dict(fire_vs_spy=stats(f.ex), fire_raw=stats(f.raw), every_month_vs_spy=stats(d.ex), other_months_vs_spy=stats(nf.ex),
                        fire_vs_others=diff)
    return out


res = {"what": __doc__.split("\n")[0], "spot_source": "Cameco month-end spot (UxC/TradeTech average), memory/intel/uranium_price.json + Nov 2026 row read 2026-12-02",
       "variants": {}}
main = run()
res["main"] = summarize(main)
res["main_firings"] = main[main.fire][["month", "spot_ch", "raw", "spy", "ex"]].round(4).to_dict("records")
nvar = 0
for th in (0.03, 0.05, 0.07, 0.10):
    for entry in (1, 2, 3, 5):
        for hold in (10, 20):
            res["variants"][f"th{int(th*100)}_e{entry}_h{hold}"] = summarize(run(th, entry, hold)); nvar += 1
# independent instrument: URA instead of the five names
res["variants"]["URA_th5_e2_h20"] = summarize(run(0.05, 2, 20, ["URA"])); nvar += 1
# per-stock (each name alone), main timing
res["per_stock"] = {t: summarize(run(0.05, 2, 20, [t]))["all"]["fire_vs_spy"] for t in NAMES}; nvar += len(NAMES)
# the opposite: spot down 5%+
dn = run(); dn["fire"] = dn.spot_ch <= -5
res["spot_down5"] = summarize(dn); nvar += 1
res["n_variants"] = nvar

print(json.dumps(res["main"], indent=1))
for k, v in res["variants"].items():
    a = v["all"]; print(f"{k:16s} fire n {a['fire_vs_spy']['n']:3d} vs SPY {a['fire_vs_spy'].get('avg')} t {a['fire_vs_spy'].get('t')} | "
                      f"16-20 {v['2016-20']['fire_vs_spy'].get('avg')} 21-26 {v['2021-26']['fire_vs_spy'].get('avg')} | minus others {a['fire_vs_others']}")
print("per stock", res["per_stock"])
print("spot down 5", res["spot_down5"]["all"]["fire_vs_spy"], res["spot_down5"]["all"]["fire_vs_others"])
print(pd.DataFrame(res["main_firings"]).to_string())
print("variants", nvar)
json.dump(res, open(os.path.join(HERE, "round126_uranium_momentum.json"), "w"), indent=1)

# ---- control: is it uranium, or just the miners' own month? (same timing e2/h20 and e1/h10)
def own_month(m, names=NAMES):
    seg = r[(days >= m.start_time) & (days <= m.end_time)][names]
    return float(((1 + seg).prod() - 1)[seg.notna().all()].mean())
ctrl = {}
for entry, hold in ((2, 20), (1, 10), (3, 20)):
    d = run(0.05, entry, hold)
    d["own"] = [own_month(pd.Period(m, "M")) for m in d.month]
    k = int(d.fire.sum())
    top = d.nlargest(k, "own")
    X = np.column_stack([np.ones(len(d)), d.fire.astype(float), d.own])
    beta, *_ = np.linalg.lstsq(X, d.ex.values, rcond=None)
    res_ = d.ex.values - X @ beta
    cov = np.linalg.inv(X.T @ X) * (res_ @ res_) / (len(d) - 3)
    ctrl[f"e{entry}_h{hold}"] = dict(
        fire_months_own_return_avg=round(d[d.fire].own.mean() * 100, 2), other_months_own_avg=round(d[~d.fire].own.mean() * 100, 2),
        top_own_month_same_count_vs_spy=stats(top.ex), top_own_overlap_with_fire=int(top.fire.sum()),
        regression_fire_coef_pct=round(beta[1] * 100, 2), fire_t=round(beta[1] / np.sqrt(cov[1, 1]), 2),
        own_coef=round(beta[2], 3), own_t=round(beta[2] / np.sqrt(cov[2, 2]), 2))
    nvar += 2
res["control_own_momentum"] = ctrl; res["n_variants"] = nvar
print(json.dumps(ctrl, indent=1)); print("variants", nvar)
json.dump(res, open(os.path.join(HERE, "round126_uranium_momentum.json"), "w"), indent=1, default=float)
