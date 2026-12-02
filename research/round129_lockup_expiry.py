"""Round 129 (Creator, thread 1 -> idea lab): IPO lock-up expiries. Do stocks sag into the day pre-IPO holders
(founders, VC/PE funds, executives) may first sell, and is that a reason for the bot to avoid buying or holding a fresh
listing into it?

Literature: Field & Hanka (2001), Brav & Gompers (2003): about -1% to -3% abnormal return around the standard 180-day
lock-up expiry, larger for VC-backed IPOs, with volume jumping ~40%. The date is printed in the IPO prospectus, so it
is public from the IPO day: no look-ahead.

Data: official Alpaca daily prices (officialdaily, data/daily, 2016 on). Events: every TRADITIONAL IPO (incl. ADR
IPOs) in the ~670-ticker official universe whose first traded day is in the data. Excluded by hand: SPAC mergers (the
data carries the SPAC shell's history), spin-offs, mergers, re-listings/up-listings from OTC or Canada, direct listings
(PLTR, COIN), ETFs. The first data day is checked against the curated IPO day.
Lock-up end = IPO day + 180 calendar days; day 0 = first session on/after it (the first day locked shares can trade;
early releases tied to earnings, common in 2020-21, only blur this and bias the test toward zero).

Measures (event day 0), excess vs SPY and (independent check) vs the equal-weight universe:
  pre10 = close(-11) -> close(-1); around = close(-6) -> close(+5); d0 = day 0; post10 = close(0) -> close(+10);
  post20 = close(0) -> close(+20); vol ratio = mean volume days 0..+2 / mean volume days -25..-6.
Tradable reading for a long-only bot: 'avoid' = the pre10+day0 return is what a holder gives up; a 'buy after unlock'
rule = post10/post20 minus 0.2% round-trip cost.
Clustered t: events on the same day 0 are averaged first. Eras by day 0: 2016-20 vs 2021-26.
Placebo: the same stocks, same window lengths, centred on random sessions between IPO+100 and IPO+300 calendar days,
at least 15 sessions from the real day 0; 2,000 draws -> share of placebo means at or below the real mean.

Run anywhere (no network):  python3 research/round129_lockup_expiry.py  -> research/round129_lockup_expiry.json
"""
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import officialdaily  # noqa: E402

OUT = os.path.join(ROOT, "research", "round129_lockup_expiry.json")
COST = 0.002

# ticker: (IPO day, group). group 'energy' = energy/power/materials/industrial, the kind of name the bot trades.
IPOS = {
    "NTLA": ("2016-05-06", "other"), "ATKR": ("2016-06-10", "energy"), "CRSP": ("2016-10-19", "other"),
    "ZTO": ("2016-10-27", "other"), "GDS": ("2016-11-02", "other"), "METC": ("2017-02-03", "energy"),
    "SNAP": ("2017-03-02", "other"), "HCC": ("2017-04-13", "energy"), "ROKU": ("2017-09-28", "other"),
    "FINV": ("2017-11-10", "other"), "LX": ("2017-12-21", "other"), "LBRT": ("2018-01-12", "energy"),
    "WHD": ("2018-02-08", "energy"), "BILI": ("2018-03-28", "other"), "IQ": ("2018-03-29", "other"),
    "HUYA": ("2018-05-11", "other"), "AUTL": ("2018-06-22", "other"), "TLRY": ("2018-07-19", "other"),
    "BE": ("2018-07-25", "energy"), "PDD": ("2018-07-26", "other"), "ALLO": ("2018-10-11", "other"),
    "MRNA": ("2018-12-07", "other"), "TME": ("2018-12-12", "other"), "QFIN": ("2018-12-14", "other"),
    "NFE": ("2019-01-31", "energy"), "FUTU": ("2019-03-08", "other"), "TIGR": ("2019-03-20", "other"),
    "ZM": ("2019-04-18", "other"), "UBER": ("2019-05-10", "other"), "GOTU": ("2019-06-06", "other"),
    "DOYU": ("2019-07-17", "other"), "SNDL": ("2019-08-01", "other"), "BNTX": ("2019-10-10", "other"),
    "BEAM": ("2020-02-06", "other"), "KC": ("2020-05-08", "other"), "LEGN": ("2020-06-05", "other"),
    "LI": ("2020-07-30", "other"), "BEKE": ("2020-08-13", "other"), "XPEV": ("2020-08-27", "other"),
    "MNSO": ("2020-10-15", "other"), "ABNB": ("2020-12-10", "other"), "SHLS": ("2021-01-27", "energy"),
    "ZIM": ("2021-01-28", "other"), "APP": ("2021-04-15", "other"), "BZ": ("2021-06-11", "other"),
    "YMM": ("2021-06-22", "other"), "HOOD": ("2021-07-29", "other"), "IREN": ("2021-11-17", "energy"),
    "ASPI": ("2022-11-10", "energy"), "NXT": ("2023-02-09", "energy"), "ARM": ("2023-09-14", "other"),
    "UMAC": ("2024-02-14", "other"), "NNE": ("2024-05-08", "energy"),
}

WIN = {"pre10": (-11, -1), "around": (-6, 5), "d0": (-1, 0), "post10": (0, 10), "post20": (0, 20), "pre10_d0": (-11, 0)}


def cum(r, a, b):
    """compound return of rows a+1..b (positions)"""
    seg = r.iloc[a + 1:b + 1]
    return float(np.prod(1 + seg.fillna(0).values) - 1) if len(seg) == b - a else np.nan


def stats(vals, days):
    s = pd.Series(vals, index=days).dropna()
    if len(s) == 0:
        return {"n": 0}
    g = s.groupby(level=0).mean()
    sd = g.std(ddof=1) if len(g) > 1 else np.nan
    return {"n": int(len(s)), "days": int(len(g)), "mean": round(100 * g.mean(), 2), "med": round(100 * s.median(), 2),
            "up": int(round(100 * (s > 0).mean())), "t": round(float(g.mean() / (sd / np.sqrt(len(g)))), 2) if sd and sd > 0 else None}


def main():
    tick = sorted(IPOS) + ["SPY"]
    ret = officialdaily.load(tick, field="ret")
    vol = officialdaily.load(tick, field="volume")
    allret = officialdaily.load(None, field="ret")
    allret = allret[[c for c in allret.columns if not c.startswith("^") and c not in ("DGS3MO", "DGS10", "HENRYHUB", "WTI", "BRENT")]]
    ew = allret.clip(-0.5, 1.0).mean(axis=1)  # equal-weight universe (clipped so one bad print can't dominate)
    dates = ret.index
    bench = {"spy": ret["SPY"], "ew": ew.reindex(dates)}
    events, skipped = [], []
    for t, (ipo, grp) in IPOS.items():
        if t not in ret.columns:
            skipped.append((t, "no data"))
            continue
        first = ret[t].dropna().index.min()
        if abs((first - pd.Timestamp(ipo)).days) > 5:  # first ret is the 2nd session
            skipped.append((t, f"first data day {first.date()} != IPO {ipo}"))
            continue
        lock = pd.Timestamp(ipo) + pd.Timedelta(days=180)
        pos = dates.searchsorted(lock)
        if pos + 21 >= len(dates):
            skipped.append((t, "lock-up too recent"))
            continue
        events.append({"t": t, "ipo": ipo, "grp": grp, "pos": int(pos), "day0": str(dates[pos].date())})
    res = {"events": [], "skipped": skipped, "cells": {}, "placebo": {}}
    rng = np.random.default_rng(129)
    rows = []
    for e in events:
        p, t = e["pos"], e["t"]
        rec = dict(e)
        for bn, b in bench.items():
            x = (ret[t] - b).fillna(0)
            for w, (a, z) in WIN.items():
                rec[f"{w}_{bn}"] = cum(x + 0, p + a, p + z) if p + a >= 0 else np.nan
        v = vol[t]
        base = v.iloc[max(0, p - 25):p - 5].mean()
        rec["vol_ratio"] = round(float(v.iloc[p:p + 3].mean() / base), 2) if base and base > 0 else None
        rows.append(rec)
        res["events"].append({k: (round(100 * rec[k], 2) if isinstance(rec[k], float) and k != "vol_ratio" else rec[k])
                              for k in ("t", "ipo", "grp", "day0", "pre10_spy", "d0_spy", "post20_spy", "vol_ratio")})
    df = pd.DataFrame(rows)
    df["era"] = np.where(df["day0"] < "2021-01-01", "2016-20", "2021-26")
    groups = {"all": df, "2016-20": df[df.era == "2016-20"], "2021-26": df[df.era == "2021-26"],
              "energy": df[df.grp == "energy"]}
    for gname, g in groups.items():
        for bn in bench:
            for w in WIN:
                vals = g[f"{w}_{bn}"].values
                if w.startswith("post"):
                    vals = vals - COST  # a buy-after-unlock trade pays the round trip
                res["cells"][f"{gname} {w} vs {bn}"] = stats(vals, g["day0"].values)
        res["cells"][f"{gname} vol_ratio median"] = float(np.nanmedian(g["vol_ratio"].astype(float))) if len(g) else None
    # placebo: random centres IPO+100..+300 calendar days, >= 15 sessions from day 0
    for era in ("all", "2016-20", "2021-26"):
        g = groups[era]
        for w in ("pre10", "around", "pre10_d0", "post20"):
            a, z = WIN[w]
            real = g[f"{w}_spy"].mean()
            prep = []
            for _, e in g.iterrows():
                lo = dates.searchsorted(pd.Timestamp(e["ipo"]) + pd.Timedelta(days=100))
                hi = dates.searchsorted(pd.Timestamp(e["ipo"]) + pd.Timedelta(days=300))
                cand = [q for q in range(max(lo, -a), min(hi, len(dates) - z - 1)) if abs(q - e["pos"]) >= 15]
                if cand:
                    x = (ret[e["t"]] - ret["SPY"]).fillna(0).values
                    prep.append((np.array(cand), x))
            draws = []
            for _ in range(2000):
                vals = []
                for cand, x in prep:
                    q = int(rng.choice(cand))
                    vals.append(np.prod(1 + x[q + a + 1:q + z + 1]) - 1)
                draws.append(np.mean(vals))
            draws = np.array(draws)
            res["placebo"][f"{era} {w}"] = {"real": round(100 * real, 2), "placebo_mean": round(100 * float(np.mean(draws)), 2),
                                            "p_le": round(float((draws <= real).mean()), 3)}
    # day-by-day profile: mean / median cumulative excess vs SPY from close(-16), and trimmed mean (drop top+bottom 10%)
    prof = {}
    for era in ("all", "2016-20", "2021-26"):
        g = groups[era]
        for k in (-10, -5, -1, 0, 2, 5, 10, 20):
            v = np.array([cum((ret[e["t"]] - ret["SPY"]).fillna(0), e["pos"] - 16, e["pos"] + k) for _, e in g.iterrows()])
            lo, hi = np.nanpercentile(v, [10, 90])
            prof[f"{era} cum(-15..{k})"] = {"mean": round(100 * np.nanmean(v), 2), "med": round(100 * np.nanmedian(v), 2),
                                           "trim": round(100 * np.nanmean(v[(v >= lo) & (v <= hi)]), 2)}
    res["profile"] = prof
    for k, v in prof.items():
        print(k, v)
    res["n_events"] = len(df)
    res["variants"] = len(WIN) * 2 * len(groups) + 12
    json.dump(res, open(OUT, "w"), indent=1, default=str)
    for k, v in res["cells"].items():
        if "vs spy" in k or "vol" in k:
            print(k, v)
    print("placebo", json.dumps(res["placebo"], indent=0))
    print("skipped", skipped)


if __name__ == "__main__":
    main()
