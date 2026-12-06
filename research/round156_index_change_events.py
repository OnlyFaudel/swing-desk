"""Round 156 (Creator thread 4, 2026-12-05 evening ET): after one of our names is announced as joining (or leaving) an
index, does the stock drift over the next 5 / 20 sessions?

Why: the Hunter's 'index_change' card (30 dated announcements 2017-2026 in research/hunt/events.json) was the last
untested event card, and the Dec 11 Russell day (UROY, IMSR, FISN join; URG, EU leave) makes it timely.
Outside evidence says the index effect has mostly gone: S&P 500 additions gained ~7% on announcement in the 1990s and
under 1% in the 2010s (Greenwood-Sammon 2022, "The Disappearing Index Effect"), and Russell additions are bought ahead
of the effective day by funds that front-run the published lists. Prior: no edge left after the announcement.

No look-ahead: the Hunter dates each row to the first session that could react (lists go out after the close the day
before, or before/during that session). Entry is that session's close; the day-0 move is context, not tradeable.
Direction set from the title before looking at returns: 'removal' when the row's type is index_removal or the title
says deleted/deletions/moves down, else 'addition' (a move up to a bigger index counts as an addition).
Measure: adjusted return over the next 5 / 20 sessions minus (a) SPY, (b) the equal-weight average of the other core
names, minus 0.2% round-trip cost. Same-entry-day events are averaged first (clustered by day).
Eras 2016-20 and 2021-26 (official prices start 2016). House hurdle: |t| >= 3 overall and the same sign with
t >= 1.5 in both eras; only then the whole-account simulator.
Variants: 2 directions x 2 horizons x 2 benchmarks = 8, + day-0 for additions x 2 benchmarks = 10 (family index_change).

  python3 research/round156_index_change_events.py   # needs data/daily linked -> research/round156_index_change_events.json
"""
import json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import officialdaily  # noqa: E402

COST = 0.002
CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE"]
HOR = [5, 20]
OUT = os.path.join(HERE, "round156_index_change_events.json")


def direction(e):
    t = e["title"].lower()
    if e.get("type") == "index_removal" or "deleted from" in t.split(":")[0][:60] or "deletions" in t or "moves down" in t:
        return "removal"
    return "addition"


def stat(x):
    x = np.asarray([v for v in x if v == v], float)
    if len(x) < 2:
        return {"n": int(len(x)), "mean_pct": round(float(x.mean()) * 100, 2) if len(x) else None, "median_pct": None, "t": None, "win": None}
    return {"n": int(len(x)), "mean_pct": round(float(x.mean()) * 100, 2), "median_pct": round(float(np.median(x)) * 100, 2),
            "t": round(float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))), 2), "win": round(float((x > 0).mean()), 2)}


def eras(byday, col):
    return {"all": stat(byday[col]), "2016-20": stat(byday[byday.era == "2016-20"][col]), "2021-26": stat(byday[byday.era == "2021-26"][col])}


def main():
    ev = [e for e in json.load(open(os.path.join(HERE, "hunt", "events.json"))) if e.get("card") == "index_change"]
    tks = sorted(set(CORE) | {e["ticker"] for e in ev})
    ret = officialdaily.load(tks + ["SPY"], "2016-01-01", None, "ret")
    vol = officialdaily.load(tks + ["SPY"], "2016-01-01", None, "volume")
    ret = ret.where(vol > 0)                 # fact 113: zero-volume filler rows before a listing are not prices
    ret.index = pd.to_datetime(ret.index)
    days = ret.index
    rows, day0, skipped = [], [], []
    for e in ev:
        tk, d, dr = e["ticker"], pd.Timestamp(e["date"]), direction(e)
        if tk not in ret.columns:
            skipped.append([tk, e["date"], "no price file"])
            continue
        i = int(days.searchsorted(d))
        if i >= len(days) or days[i] != d or ret[tk].iloc[i] != ret[tk].iloc[i]:
            skipped.append([tk, e["date"], "no price that day"])
            continue
        era = "2016-20" if e["date"] < "2021-01-01" else "2021-26"
        others = [c for c in CORE if c != tk and ret[c].iloc[i] == ret[c].iloc[i]]
        day0.append({"ticker": tk, "date": e["date"], "dir": dr, "era": era, "entry_day": e["date"],
                     "vs_spy": float(ret[tk].iloc[i] - ret["SPY"].iloc[i]), "vs_peers": float(ret[tk].iloc[i] - ret[others].iloc[i].mean())})
        for h in HOR:
            if i + h >= len(days):
                skipped.append([tk, e["date"], f"{h} sessions not finished"])
                continue
            w = ret.iloc[i + 1:i + h + 1]
            if w[tk].isna().any():
                skipped.append([tk, e["date"], f"gap in prices, {h}"])
                continue
            own = float((1 + w[tk]).prod() - 1)
            spy = float((1 + w["SPY"]).prod() - 1)
            peers = [c for c in CORE if c != tk and not w[c].isna().any()]
            peer = float(np.mean([(1 + w[c]).prod() - 1 for c in peers]))
            rows.append({"ticker": tk, "date": e["date"], "dir": dr, "era": era, "entry_day": e["date"], "h": h,
                         "vs_spy": own - spy - COST, "vs_peers": own - peer - COST, "raw": own})
    df, d0 = pd.DataFrame(rows), pd.DataFrame(day0)
    res, variants = {}, 0
    for dr in ("addition", "removal"):
        for h in HOR:
            for b in ("vs_spy", "vs_peers"):
                variants += 1
                d = df[(df.h == h) & (df.dir == dr)]
                res[f"{dr}|{h}|{b}"] = eras(d.groupby(["era", "entry_day"])[b].mean().reset_index(), b)
    for b in ("vs_spy", "vs_peers"):
        variants += 1
        res[f"day0|addition|{b}"] = eras(d0[d0.dir == "addition"].groupby(["era", "entry_day"])[b].mean().reset_index(), b)
    passed = [k for k, v in res.items() if not k.startswith("day0") and v["all"]["t"] is not None and abs(v["all"]["t"]) >= 3
              and all(v[e]["t"] is not None and v[e]["t"] * np.sign(v["all"]["t"]) >= 1.5 for e in ("2016-20", "2021-26"))]
    out = {"built": "2026-12-05", "events": len(ev), "additions": int(sum(direction(e) == "addition" for e in ev)),
           "removals": int(sum(direction(e) == "removal" for e in ev)), "variants": variants, "cost_round_trip": COST,
           "prices_through": str(days[-1].date()), "passed_house_hurdle": passed, "skipped": skipped, "results": res,
           "rows_20": df[df.h == 20].drop(columns=["h", "raw"]).round(4).to_dict("records"),
           "rows_5": df[df.h == 5].drop(columns=["h", "raw"]).round(4).to_dict("records"),
           "day0_rows": d0.drop(columns=["entry_day"]).round(4).to_dict("records")}
    json.dump(out, open(OUT, "w"), indent=1)
    print("events", len(ev), "add", out["additions"], "rem", out["removals"], "variants", variants, "passed", passed)
    print("skipped", skipped)
    for k, v in res.items():
        print(f"{k:24s} all {v['all']}  | 16-20 {v['2016-20']}  | 21-26 {v['2021-26']}")
    print(df[df.h == 20][["ticker", "date", "dir", "vs_spy", "vs_peers"]].round(3).to_string())
    print(d0[["ticker", "date", "dir", "vs_spy", "vs_peers"]].round(3).to_string())


if __name__ == "__main__":
    main()
