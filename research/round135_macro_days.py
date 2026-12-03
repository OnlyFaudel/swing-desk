"""Round 135 (Night Shift, 2026-12-03): do US macro release days move our stocks?

Owner question (Dec 2 15:50 ET): "you guys are taking into account the gdp tmr right?"
There was no GDP release on Dec 3 (BEA's Q3 2026 second estimate came out Nov 25), but the testable part is general:
on GDP, jobs-report, CPI and Fed-decision days, do our 10 names move more than usual, and is there a direction?

House rules: official daily prices only (officialdaily.load, data/daily, 2016 on), halves 2016-20 and 2021-26,
one number per release day (so returns are clustered by day), placebo = every other trading day, no look-ahead
(the release day's own close-to-close return is the reaction; the "drift" is the next 5 sessions after it).

Release dates come from research/macro_release_dates.json, which this script does not build. DATA REQUEST for the VM:
fill it from the official calendars (FRED/ALFRED release dates API: release_id 53 GDP, 50 Employment Situation,
10 CPI; FOMC statement days from federalreserve.gov fomccalendars), 2016-01-01 to today, format
{"gdp": ["YYYY-MM-DD", ...], "jobs": [...], "cpi": [...], "fomc": [...]}. Optional finer GDP keys
(gdp_advance, gdp_second, gdp_third) are used too when present.

Run (price files linked):  python3 research/round135_macro_days.py   -> research/round135_macro_days.json
"""
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
OURS = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
DATES = os.path.join(ROOT, "research", "macro_release_dates.json")
OUT = os.path.join(ROOT, "research", "round135_macro_days.json")
HALVES = [("2016-20", "2016-01-01", "2020-12-31"), ("2021-26", "2021-01-01", "2026-12-31")]


def tstat(x):
    x = [v for v in x if v == v]
    n = len(x)
    if n < 3:
        return None
    m = sum(x) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1))
    return round(m / (sd / math.sqrt(n)), 2) if sd > 0 else None


def diff_t(a, b):
    """Welch t for mean(a) - mean(b)."""
    a = [v for v in a if v == v]
    b = [v for v in b if v == v]
    if len(a) < 3 or len(b) < 3:
        return None
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    va = sum((v - ma) ** 2 for v in a) / (len(a) - 1)
    vb = sum((v - mb) ** 2 for v in b) / (len(b) - 1)
    se = math.sqrt(va / len(a) + vb / len(b))
    return round((ma - mb) / se, 2) if se > 0 else None


def day_table(R):
    """Per trading day: basket return minus SPY, mean |stock - SPY|, |SPY|, and the next-5-session basket minus SPY."""
    import pandas as pd
    cols = [c for c in OURS if c in R]
    ex = R[cols].sub(R["SPY"], axis=0)
    t = pd.DataFrame(index=R.index)
    t["basket_ex"] = ex.mean(axis=1, skipna=True)
    t["abs_ex"] = ex.abs().mean(axis=1, skipna=True)
    t["abs_spy"] = R["SPY"].abs()
    cum = (1 + R[cols].mean(axis=1, skipna=True)).cumprod()
    cs = (1 + R["SPY"]).cumprod()
    t["drift5"] = (cum.shift(-5) / cum - 1) - (cs.shift(-5) / cs - 1)
    return t


def compare(t, days, a, b):
    import pandas as pd
    s = t[(t.index >= pd.Timestamp(a)) & (t.index <= pd.Timestamp(b))]
    ev = s.index.isin(days)
    e, o = s[ev], s[~ev]
    pct = lambda v: None if v != v else round(100 * v, 3)
    out = {"days": int(ev.sum())}
    for col in ("abs_ex", "abs_spy", "basket_ex", "drift5"):
        out[col] = {"event": pct(e[col].mean()), "other": pct(o[col].mean()),
                    "diff_t": diff_t(list(e[col]), list(o[col]))}
    out["basket_ex"]["t"] = tstat(list(e["basket_ex"]))
    out["drift5"]["t"] = tstat(list(e["drift5"].dropna()))
    return out


def main():
    import pandas as pd
    import officialdaily as od
    if not os.path.exists(DATES):
        print("no research/macro_release_dates.json yet: data request for the VM (see docstring)")
        return None
    rel = json.load(open(DATES))
    R = od.load(OURS + ["SPY"], "2016-01-01", None, "ret")
    if R.empty or "SPY" not in R:
        print("price files: not linked (officialdaily returned nothing)")
        return None
    t = day_table(R)
    res = {"note": "official daily 2016-26; one number per day; event = the release day's close-to-close; "
                   "abs_ex = mean |stock - SPY| over our 10; drift5 = next 5 sessions basket minus SPY",
           "kinds": {}}
    for kind, ds in rel.items():
        if not isinstance(ds, list) or not ds:
            continue
        days = pd.to_datetime(sorted(set(ds)))
        res["kinds"][kind] = {"all": compare(t, days, "2016-01-01", "2026-12-31")}
        for name, a, b in HALVES:
            res["kinds"][kind][name] = compare(t, days, a, b)
    res["variants"] = 4 * len(res["kinds"])  # 4 measures per release kind
    json.dump(res, open(OUT, "w"), indent=1)
    print(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    main()
