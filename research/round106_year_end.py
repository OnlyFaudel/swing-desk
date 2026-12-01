"""Night Shift round 106 (2026-12-01): the live year-end bounce rule re-tested on OFFICIAL prices before it fires (Dec 18 2026).

Live rule (run.py seasonal_check): first session on/after Dec 18, ~15:30-15:58, buy the 3 worst year-to-date names of the
week's lineup (the 10 core names) at 10% of the account each, sell ~Jan 13; second tier (config year_end_wide): the 5 worst
year-to-date among related + tier-2 big stocks (price >= $3, > 150 sessions this year) at 3% each, sell ~Jan 15.
Its record (+13.9% a year, up 15 of 19, trial ledger year_end_bounce / year_end_wide) is Yahoo 2007-2025.

Here: data/daily (officialdaily.load, Alpaca SIP adjusted returns) only, year-ends Dec 2016 .. Dec 2025 (10), halves
2016-20 (5) and 2021-25 (5). One number per year (an equal-weight portfolio), t across years. 0.2% round-trip cost.
Entry at the signal-day close (live buys ~15:30-15:58) and, as a check, the next close. YTD from the year's first close to the
signal close (no look-ahead). Comparisons: SPY (where the cash would sit), the rest of the same list (is "worst" worth
anything beyond the group's own December strength?), the 3 BEST names, and the same rule on the 18th of every other month
(is December special, as the tax-loss-selling reason says?). Independent check: every liquid official stock ($5+, $5M/day),
worst decile vs best decile vs SPY.

Run: python3 research/round106_year_end.py   -> prints tables, writes research/round106_year_end.json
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
CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
CORE_PLUS = CORE + ["OKLO", "SMR", "NNE", "LTBR", "ASPI"]
cfg = json.load(open(os.path.join(ROOT, "config.json")))
POOL = [t for t in dict.fromkeys((cfg["panic_rebound"].get("related_universe") or []) + (cfg["sharp_drop"].get("tier2_universe") or []))
        if t not in CORE]

R = officialdaily.load(None, "2016-01-01", "2026-11-30", "ret")
C = officialdaily.load(None, "2016-01-01", "2026-11-30", "close")
V = officialdaily.load(None, "2016-01-01", "2026-11-30", "volume")
# the files also hold EIA/Treasury rows on market holidays (Jan 1, MLK day ...): keep only days SPY traded
_days = V.index[V["SPY"].fillna(0) > 0]
R, C, V = R.loc[_days], C.loc[_days], V.loc[_days]
idx = R.index
# filler rows (volume 0, ret 0.0; ops fact) -> NaN so they never count as a real price
R = R.where(V > 0)
TR = (1 + R.fillna(0)).cumprod().where(R.notna() | (V > 0))  # total-return index (NaN where not trading)
DV = (C * V).rolling(20, min_periods=10).mean()


def first_on_or_after(ts):
    j = idx.searchsorted(pd.Timestamp(ts))
    return j if j < len(idx) else None


def trailing(i0, i1, cols):
    """From each name's first real close at or after i0 (as live: first close of the year it has) to i1."""
    a = TR.iloc[i0:i1 + 1][cols].bfill().iloc[0]
    return TR.iloc[i1][cols] / a - 1


def hold(i_in, i_out, cols):
    """Total return per name from close i_in to close i_out (adjusted), net of costs."""
    a, b = TR.iloc[i_in][cols], TR.iloc[i_out][cols]
    return (b / a) * (1 - COST / 2) / (1 + COST / 2) - 1


def eligible(names, i_sig, y0, need=150, minpx=3.0, mindv=0.0):
    out = []
    for t in names:
        if t not in TR.columns:
            continue
        s = R[t].iloc[y0:i_sig + 1]
        if s.notna().sum() <= need or pd.isna(TR[t].iloc[i_sig]):
            continue
        if C[t].iloc[i_sig] < minpx or (mindv and (pd.isna(DV[t].iloc[i_sig]) or DV[t].iloc[i_sig] < mindv)):
            continue
        out.append(t)
    return out


def one_year(names, sig_ts, exit_ts, n=3, lag=0, y_start=None, lookback=None, minpx=3.0, mindv=0.0, need=150):
    i_sig = first_on_or_after(sig_ts)
    i_out = first_on_or_after(exit_ts)
    if i_sig is None or i_out is None or i_out <= i_sig + lag:
        return None
    y0 = first_on_or_after(y_start) if y_start else i_sig - lookback
    cols = eligible(names, i_sig, y0, need=need, minpx=minpx, mindv=mindv)
    if len(cols) < n + 2:
        return None
    ytd = trailing(y0, i_sig, cols).sort_values()
    worst, best = list(ytd.index[:n]), list(ytd.index[-n:])
    rest = [t for t in cols if t not in worst]
    i_in = i_sig + lag
    rw = hold(i_in, i_out, worst)
    spy = float(hold(i_in, i_out, ["SPY"]).iloc[0]) + COST  # SPY with no trading cost (cash already parked there)
    return dict(sig=str(idx[i_sig].date()), out=str(idx[i_out].date()), worst={t: round(float(ytd[t]) * 100, 1) for t in worst},
                worst_ret=float(rw.mean()), names_ret={t: round(float(rw[t]) * 100, 1) for t in worst},
                rest_ret=float(hold(i_in, i_out, rest).mean()), best_ret=float(hold(i_in, i_out, best).mean()), spy=spy, n_list=len(cols))


def stats(xs):
    xs = np.array([x for x in xs if x is not None and not np.isnan(x)])
    if len(xs) < 2:
        return dict(n=len(xs), avg=round(float(xs.mean()) * 100, 2) if len(xs) else None)
    t = xs.mean() / (xs.std(ddof=1) / np.sqrt(len(xs))) if xs.std(ddof=1) > 0 else np.nan
    return dict(n=int(len(xs)), avg=round(float(xs.mean()) * 100, 2), med=round(float(np.median(xs)) * 100, 2),
                t=round(float(t), 2), up=int((xs > 0).sum()))


def run(label, names, n, exit_md, lag=0, minpx=0.0, mindv=0.0):
    rows = []
    for y in range(2016, 2026):
        r = one_year(names, f"{y}-12-18", f"{y + 1}-{exit_md}", n=n, lag=lag, y_start=f"{y}-01-01", minpx=minpx, mindv=mindv)
        if r:
            r["year"] = y
            rows.append(r)
    out = {"label": label, "years": rows}
    for era, ys in (("2016-20", range(2016, 2021)), ("2021-25", range(2021, 2026)), ("all", range(2016, 2026))):
        rr = [r for r in rows if r["year"] in ys]
        out[era] = {"worst": stats([r["worst_ret"] for r in rr]),
                    "worst_vs_spy": stats([r["worst_ret"] - r["spy"] for r in rr]),
                    "worst_vs_rest": stats([r["worst_ret"] - r["rest_ret"] for r in rr]),
                    "rest_vs_spy": stats([r["rest_ret"] - r["spy"] for r in rr]),
                    "best_vs_spy": stats([r["best_ret"] - r["spy"] for r in rr])}
    return out


def other_months(names, n, hold_sessions=16, lookback=240, minpx=3.0, mindv=0.0):
    """Same rule on the 18th of every month (trailing ~1-year return instead of YTD), hold ~16 sessions: is December special?"""
    res = {}
    for y in range(2017, 2027):
        for m in range(1, 13):
            i_sig = first_on_or_after(f"{y}-{m:02d}-18")
            if i_sig is None or i_sig < lookback or i_sig + hold_sessions >= len(idx):
                continue
            r = one_year(names, idx[i_sig], idx[i_sig + hold_sessions], n=n, lookback=lookback, minpx=minpx, mindv=mindv, need=150)
            if r:
                res.setdefault(m, []).append(r["worst_ret"] - r["spy"])
    return {m: stats(v) for m, v in sorted(res.items())}


def broad(lag=0):
    """Every liquid official stock (not a fund on our lists is fine; ETFs are few), worst/best decile YTD."""
    names = [t for t in TR.columns if not t.startswith("^") and t not in ("DGS3MO", "DGS10", "HENRYHUB", "WTI", "BRENT")]
    rows = []
    for y in range(2016, 2026):
        i_sig = first_on_or_after(f"{y}-12-18")
        i_out = first_on_or_after(f"{y + 1}-01-13")
        y0 = first_on_or_after(f"{y}-01-01")
        cols = eligible(names, i_sig, y0, minpx=5.0, mindv=5e6)
        ytd = trailing(y0, i_sig, cols).sort_values()
        k = max(len(cols) // 10, 5)
        w, b = list(ytd.index[:k]), list(ytd.index[-k:])
        spy = float(hold(i_sig + lag, i_out, ["SPY"]).iloc[0]) + COST
        rows.append(dict(year=y, n=len(cols), worst=float(hold(i_sig + lag, i_out, w).mean()) - spy,
                         best=float(hold(i_sig + lag, i_out, b).mean()) - spy, allm=float(hold(i_sig + lag, i_out, cols).mean()) - spy))
    out = {"years": rows}
    for era, ys in (("2016-20", range(2016, 2021)), ("2021-25", range(2021, 2026))):
        rr = [r for r in rows if r["year"] in ys]
        out[era] = {k: stats([r[k] for r in rr]) for k in ("worst", "best", "allm")}
        out[era]["worst_minus_best"] = stats([r["worst"] - r["best"] for r in rr])
    return out


if __name__ == "__main__":
    res = {}
    res["core3_live"] = run("live: 3 worst YTD of our 10, Dec 18 close -> Jan 13 close", CORE, 3, "01-13")
    res["core3_next"] = run("check: entry next close", CORE, 3, "01-13", lag=1)
    res["coreplus3"] = run("check: 3 worst of our 10 + OKLO/SMR/NNE/LTBR/ASPI", CORE_PLUS, 3, "01-13")
    res["core3_jan31"] = run("check: hold to Jan 31", CORE, 3, "01-31")
    res["wide5_live"] = run("live tier 2: 5 worst YTD of related + big stocks ($3+), Dec 18 -> Jan 15", POOL, 5, "01-15", minpx=3.0)
    res["wide5_liquid"] = run("check: tier 2 with $5M/day", POOL, 5, "01-15", minpx=3.0, mindv=5e6)
    res["months_core3"] = other_months(CORE, 3, minpx=0.0)
    res["months_wide5"] = other_months(POOL, 5)
    res["broad_decile"] = broad()
    # today's picks if the rule fired on the Nov 30 2026 close (informational)
    i_now = len(idx) - 1
    y0 = first_on_or_after("2026-01-01")
    for lab, names, n in (("core", CORE, 3), ("wide", POOL, 5)):
        cols = eligible(names, i_now, y0, minpx=0.0 if lab == "core" else 3.0)
        ytd = trailing(y0, i_now, cols).sort_values()
        res[f"now_{lab}"] = {t: round(float(ytd[t]) * 100, 1) for t in ytd.index[:n + 2]}
    res["now_asof"] = str(idx[i_now].date())

    for k in ("core3_live", "core3_next", "coreplus3", "core3_jan31", "wide5_live", "wide5_liquid"):
        r = res[k]
        print(f"\n== {r['label']}")
        for y in r["years"]:
            print(f"  {y['year']} {y['sig']}->{y['out']} worst {y['worst']} -> {y['worst_ret']*100:+.1f}% | rest {y['rest_ret']*100:+.1f} "
                  f"best {y['best_ret']*100:+.1f} SPY {y['spy']*100:+.1f}")
        for era in ("2016-20", "2021-25", "all"):
            print(f"  {era}: " + "; ".join(f"{m} {v}" for m, v in r[era].items()))
    for k in ("months_core3", "months_wide5"):
        print(f"\n== {k} (worst vs SPY by signal month, trailing 240 sessions, 16-session hold)")
        for m, v in res[k].items():
            print(f"  {m:2d} {v}")
    print("\n== broad decile (all liquid official stocks, vs SPY)")
    for y in res["broad_decile"]["years"]:
        print(f"  {y['year']} n {y['n']} worst {y['worst']*100:+.1f} best {y['best']*100:+.1f} all {y['allm']*100:+.1f}")
    for era in ("2016-20", "2021-25"):
        print(f"  {era}: {res['broad_decile'][era]}")
    print("\nnow (as of", res["now_asof"], "):", res["now_core"], res["now_wide"])
    json.dump(res, open(os.path.join(ROOT, "research", "round106_year_end.json"), "w"), indent=1, default=str)
