"""Round 141 (Creator thread 4, idea lab, 2026-12-04): does a 5%+ stake disclosure (Schedule 13D/13G) in one of our names
predict the stock afterwards?

Why: thread 1 keeps reading 13D/13G filings (facts 43, 81, 82, 105), the playbook has a card "5% stakes disclosed
(13D/13G) and activists", and the Hunter has now dated 34 of them 2016-2026 (research/hunt/events.json, card
stake_disclosed). Nobody has measured what the stock did next, so agents could read the card's raw averages as a signal.

No look-ahead: a filing counts from the first close after it was public. Rows whose 'published' shows an EDGAR
acceptance time already carry the first session as their date (entry = that day's close). Rows with only a signature
date ("time not shown") may have been accepted after 16:00 ET, so the main test enters at the NEXT session's close
(entry 'safe'); a second pass enters at the listed date's close for every row (entry 'same') to show the difference.

Groups (from the filing itself, set before looking at returns):
  all      every row
  index    passive index/ETF managers crossing 5% (Vanguard, BlackRock, State Street, Global X, VanEck)
  holder   a non-index holder reporting a new or larger 5%+ stake (QIA, Beutel Goodman, Li Ka Shing, MMCAP, Rubric's
           first filing, ECP, Capital International, Barclays, L1, Bawabeh's first 13D, Ananym's activist pitch)
  cut      a holder reporting a smaller stake or dropping below 5% (Rubric x3, Bawabeh, Barclays, QIA Aug 2025)
Measure: stock's adjusted return over the next 5 / 20 / 60 sessions minus (a) SPY and (b) the equal-weight average of
the other 12 core names, minus 0.2% round-trip cost on the long side. Events sharing an entry day are averaged first
(clustered by day). Eras 2016-20 and 2021-26 (official prices start 2016).
House hurdle for a rule: |t| >= 3 overall and the same sign with t >= 1.5 in both eras; then the whole-account simulator.
Variants: 4 groups x 3 horizons x 2 benchmarks (24) + entry 'same' for 'all' (6) = 30 (family stake_disclosures).

  python3 research/round141_stake_disclosures.py     # needs data/daily linked -> research/round141_stake_disclosures.json
"""
import json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import officialdaily  # noqa: E402

COST = 0.002
CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE"]
INDEX = ["Vanguard", "BlackRock", "State Street", "Global X", "VanEck"]
OTHER = ["L1 Capital"]                       # a non-index name in a mixed row keeps it out of 'index'
CUT = ["down to", "cut to", "below 5%"]
QIA_CUT = ("VST", "2025-08-05")              # 22.9M -> 18.7M shares: a smaller stake, though still above 5%
HOR = [5, 20, 60]
OUT = os.path.join(HERE, "round141_stake_disclosures.json")


def group(e):
    t = e["title"]
    if any(k in t for k in CUT) or (e["ticker"], e["date"]) == QIA_CUT:
        return "cut"
    if any(k in t for k in INDEX) and not any(k in t for k in OTHER):
        return "index"
    return "holder"


def stat(x):
    x = np.asarray([v for v in x if v == v], float)
    if len(x) < 2:
        return {"n": int(len(x)), "mean_pct": round(float(x.mean()) * 100, 2) if len(x) else None, "t": None, "win": None}
    return {"n": int(len(x)), "mean_pct": round(float(x.mean()) * 100, 2),
            "t": round(float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))), 2), "win": round(float((x > 0).mean()), 2)}


def main():
    ev = [e for e in json.load(open(os.path.join(HERE, "hunt", "events.json"))) if e["card"] == "stake_disclosed"]
    ret = officialdaily.load(CORE + ["SPY"], "2016-01-01", None, "ret")
    vol = officialdaily.load(CORE + ["SPY"], "2016-01-01", None, "volume")
    ret = ret.where(vol > 0)                 # fact 113: zero-volume filler rows before a listing are not prices
    ret.index = pd.to_datetime(ret.index)
    days = ret.index
    rows = []
    for e in ev:
        tk, d = e["ticker"], pd.Timestamp(e["date"])
        i0 = days.searchsorted(d)            # first session on or after the listed date
        timed = " ET" in e.get("published", "") and "not shown" not in e.get("published", "")
        for entry in ("safe", "same"):
            i = i0 + (0 if (timed or entry == "same") else 1)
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
                rows.append({"ticker": tk, "date": e["date"], "entry_day": str(days[i].date()), "entry": entry, "h": h,
                             "group": group(e), "vs_spy": own - spy - COST, "vs_peers": own - peer - COST, "raw": own})
    df = pd.DataFrame(rows)
    df["era"] = np.where(df.entry_day < "2021-01-01", "2016-20", "2021-26")
    res, variants = {}, 0
    for entry, groups in (("safe", ["all", "index", "holder", "cut"]), ("same", ["all"])):
        for g in groups:
            for h in HOR:
                for b in ("vs_spy", "vs_peers"):
                    variants += 1
                    d = df[(df.entry == entry) & (df.h == h)]
                    if g != "all":
                        d = d[d.group == g]
                    byday = d.groupby(["era", "entry_day"])[b].mean().reset_index()
                    res[f"{entry}|{g}|{h}|{b}"] = {"all": stat(byday[b]), "2016-20": stat(byday[byday.era == "2016-20"][b]),
                                                   "2021-26": stat(byday[byday.era == "2021-26"][b])}
    counts = {g: int(sum(group(e) == g for e in ev)) for g in ("index", "holder", "cut")}
    passed = [k for k, v in res.items() if v["all"]["t"] is not None and abs(v["all"]["t"]) >= 3
              and all(v[e]["t"] is not None and v[e]["t"] * np.sign(v["all"]["t"]) >= 1.5 for e in ("2016-20", "2021-26"))]
    out = {"built": "2026-12-04", "events": len(ev), "groups": counts, "variants": variants, "cost_round_trip": COST,
           "prices_through": str(days[-1].date()), "passed_house_hurdle": passed, "results": res,
           "rows_safe_20": df[(df.entry == "safe") & (df.h == 20)].drop(columns=["entry", "h", "era", "raw"]).round(4).to_dict("records")}
    json.dump(out, open(OUT, "w"), indent=1)
    print("events", len(ev), counts, "variants", variants, "passed", passed)
    for k, v in res.items():
        print(f"{k:28s} all {v['all']}  | 16-20 {v['2016-20']}  | 21-26 {v['2021-26']}")


if __name__ == "__main__":
    main()
