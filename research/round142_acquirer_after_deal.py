"""Round 142 (Night Shift, 2026-12-04): after one of our names announces an acquisition, does the ACQUIRER's stock
drift (up or down) over the next 5 / 20 / 60 sessions?

Why: the Creator's Dec 4 note left the Hunter's 'acquisition' card (39 dated announcements 2016-2026 in
research/hunt/events.json) as the next untested card. The card's raw day-0 averages could be read as a signal.
Outside evidence says acquirers on average gain nothing on announcement and stock-paid deals underperform
(Loughran-Vijh 1997; Betton-Eckbo-Thorburn 2008), so the economic prior is "no edge, maybe a short on share deals".

No look-ahead: the Hunter dates each row to the first session that could react. Rows whose 'published' shows the
release was out before or during that session (a clock time, "before the open", "after the close" of the day before,
"first session") enter at that session's close. Rows with only a dateline ("time not printed") may have come after
16:00 ET, so they enter at the NEXT session's close. The day-0 move itself is reported for the timed rows only and
is not tradeable (context).

Groups, set from the title before looking at returns:
  all     every row                       power  CEG / VST / TLN          fuel   everyone else
  big     deal value >= $1B (BIG list)    small  the rest
  shares  title says the acquirer pays in its own shares ("shares", "all-share", "all-stock", "share per")
  cash    the rest
Measure: acquirer's adjusted return over the next 5 / 20 / 60 sessions minus (a) SPY, (b) the equal-weight average
of the other 12 core names, minus 0.2% round-trip cost. Same-entry-day events are averaged first (clustered by day).
Eras 2016-20 and 2021-26 (official prices start 2016). House hurdle: |t| >= 3 overall and the same sign with
t >= 1.5 in both eras; only then the whole-account simulator.
Variants: 7 groups x 3 horizons x 2 benchmarks = 42, + day-0 for 'all' x 2 benchmarks = 44 (family acquirer_drift).

  python3 research/round142_acquirer_after_deal.py   # needs data/daily linked -> research/round142_acquirer_after_deal.json
"""
import json, os, re, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import officialdaily  # noqa: E402

COST = 0.002
CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE"]
POWER = {"CEG", "VST", "TLN"}
BIG = {("CCJ", "2022-10-12"), ("CEG", "2025-01-10"), ("CEG", "2023-06-01"), ("VST", "2023-03-06"), ("VST", "2017-10-30"),
       ("VST", "2024-09-19"), ("VST", "2025-05-16"), ("VST", "2026-01-05"), ("TLN", "2025-07-18"), ("TLN", "2026-01-15"),
       ("UUUU", "2026-06-23")}
SHARE_WORDS = ["shares", "all-share", "all-stock", "share per"]
TIMED_WORDS = ["before the open", "after the close", "first session", "dated from the next session", "during the session"]
HOR = [5, 20, 60]
GROUPS = ["all", "power", "fuel", "big", "small", "shares", "cash"]
OUT = os.path.join(HERE, "round142_acquirer_after_deal.json")


def timed(e):
    p = e.get("published", "")
    return any(w in p for w in TIMED_WORDS) or bool(re.search(r"\b\d{1,2}:\d{2}\b", p))


def tags(e):
    t = e["title"].lower()
    return {"all", "power" if e["ticker"] in POWER else "fuel", "big" if (e["ticker"], e["date"]) in BIG else "small",
            "shares" if any(w in t for w in SHARE_WORDS) else "cash"}


def stat(x):
    x = np.asarray([v for v in x if v == v], float)
    if len(x) < 2:
        return {"n": int(len(x)), "mean_pct": round(float(x.mean()) * 100, 2) if len(x) else None, "median_pct": None, "t": None, "win": None}
    return {"n": int(len(x)), "mean_pct": round(float(x.mean()) * 100, 2), "median_pct": round(float(np.median(x)) * 100, 2),
            "t": round(float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))), 2), "win": round(float((x > 0).mean()), 2)}


def eras(byday, col):
    return {"all": stat(byday[col]), "2016-20": stat(byday[byday.era == "2016-20"][col]), "2021-26": stat(byday[byday.era == "2021-26"][col])}


def main():
    ev = [e for e in json.load(open(os.path.join(HERE, "hunt", "events.json"))) if e["card"] == "acquisition"]
    ret = officialdaily.load(CORE + ["SPY"], "2016-01-01", None, "ret")
    vol = officialdaily.load(CORE + ["SPY"], "2016-01-01", None, "volume")
    ret = ret.where(vol > 0)                 # fact 113: zero-volume filler rows before a listing are not prices
    ret.index = pd.to_datetime(ret.index)
    days = ret.index
    rows, day0 = [], []
    for e in ev:
        tk, d = e["ticker"], pd.Timestamp(e["date"])
        i0 = int(days.searchsorted(d))
        tm = timed(e)
        i = i0 + (0 if tm else 1)
        if tm and i0 < len(days) and days[i0] == d and ret[tk].iloc[i0] == ret[tk].iloc[i0]:
            others = [c for c in CORE if c != tk and ret[c].iloc[i0] == ret[c].iloc[i0]]
            day0.append({"ticker": tk, "date": e["date"], "era": "2016-20" if e["date"] < "2021-01-01" else "2021-26",
                         "entry_day": e["date"], "vs_spy": float(ret[tk].iloc[i0] - ret["SPY"].iloc[i0]),
                         "vs_peers": float(ret[tk].iloc[i0] - ret[others].iloc[i0].mean())})
        for h in HOR:
            if i + h >= len(days):
                continue
            w = ret.iloc[i + 1:i + h + 1]
            if w[tk].isna().any():
                continue
            own = float((1 + w[tk]).prod() - 1)
            spy = float((1 + w["SPY"]).prod() - 1)
            peers = [c for c in CORE if c != tk and not w[c].isna().any()]
            peer = float(np.mean([(1 + w[c]).prod() - 1 for c in peers]))
            rows.append({"ticker": tk, "date": e["date"], "entry_day": str(days[i].date()), "timed": tm, "h": h,
                         "tags": sorted(tags(e)), "vs_spy": own - spy - COST, "vs_peers": own - peer - COST, "raw": own})
    df = pd.DataFrame(rows)
    df["era"] = np.where(df.entry_day < "2021-01-01", "2016-20", "2021-26")
    res, variants = {}, 0
    for g in GROUPS:
        for h in HOR:
            for b in ("vs_spy", "vs_peers"):
                variants += 1
                d = df[(df.h == h) & df.tags.apply(lambda t: g in t)]
                byday = d.groupby(["era", "entry_day"])[b].mean().reset_index()
                res[f"{g}|{h}|{b}"] = eras(byday, b)
    d0 = pd.DataFrame(day0)
    for b in ("vs_spy", "vs_peers"):
        variants += 1
        res[f"day0|all|{b}"] = eras(d0.groupby(["era", "entry_day"])[b].mean().reset_index(), b)
    # robustness on the headline (all, 20 sessions, vs SPY): leave one ticker out; not counted as new variants (same rule)
    base = df[df.h == 20]
    loo = {tk: stat(base[base.ticker != tk].groupby("entry_day")["vs_spy"].mean()) for tk in sorted(base.ticker.unique())}
    counts = {g: int(sum(g in tags(e) for e in ev)) for g in GROUPS}
    passed = [k for k, v in res.items() if not k.startswith("day0") and v["all"]["t"] is not None and abs(v["all"]["t"]) >= 3
              and all(v[e]["t"] is not None and v[e]["t"] * np.sign(v["all"]["t"]) >= 1.5 for e in ("2016-20", "2021-26"))]
    out = {"built": "2026-12-04", "events": len(ev), "timed_rows": int(sum(timed(e) for e in ev)), "groups": counts,
           "variants": variants, "cost_round_trip": COST, "prices_through": str(days[-1].date()),
           "passed_house_hurdle": passed, "results": res, "leave_one_ticker_out_all_20_vs_spy": loo,
           "rows_20": df[df.h == 20].drop(columns=["h", "era", "raw"]).round(4).to_dict("records"),
           "day0_rows": d0.drop(columns=["era", "entry_day"]).round(4).to_dict("records")}
    json.dump(out, open(OUT, "w"), indent=1)
    print("events", len(ev), "timed", out["timed_rows"], counts, "variants", variants, "passed", passed)
    for k, v in res.items():
        print(f"{k:22s} all {v['all']}  | 16-20 {v['2016-20']}  | 21-26 {v['2021-26']}")
    print("LOO", {k: (v["mean_pct"], v["t"]) for k, v in loo.items()})


if __name__ == "__main__":
    main()
