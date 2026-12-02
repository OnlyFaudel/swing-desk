"""Round 116 (Creator, thread 2, 2026-12-02): funding deadlines and shutdowns vs our stocks, redone on OFFICIAL prices.

Why: round89 (Nov 30) used yfinance (now banned for new work) and missed the two 2026 lapses: the partial shutdown of
Sat Jan 31 - Tue Feb 3 2026 (signed Feb 3) and the Homeland-Security-only lapse from Sat Feb 14 to Apr 30 2026 (the NRC
and DOE stayed funded in that one, so it is kept as its own group). The next deadline is Fri Dec 11 2026 (lapse 12:01 am
Sat Dec 12).

Events are calendar dates known in advance, so the PRE window has no look-ahead; whether a lapse happens is known only at
the deadline, so POST windows start the first session after it. Official daily prices (officialdaily.load, Alpaca SIP
adjusted ret) start in 2016, so the 2013 shutdown and the 2011-2015 deadlines drop out. Measured: equal-weight basket minus
SPY (names that traded through the whole window), PRE = 10 sessions up to the last session before the lapse, POST10/POST20
= sessions 1-10 / 1-20 after it. Baseline = every 10/20-session window 2016-2026 (start every 5 sessions). Eras 2016-20 and
2021-26. One observation per event (clustered by day by construction). No trade rule proposed, so no costs.

Run: python3 research/round116_shutdowns_official.py   (writes research/round116_shutdowns_official.json)
"""
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ROOT))
import officialdaily  # noqa: E402

SHUTDOWNS = ["2018-01-20", "2018-12-22", "2025-10-01", "2026-01-31"]
DHS_ONLY = ["2026-02-14"]
AVERTED = ["2017-04-28", "2017-12-08", "2017-12-22", "2018-02-09", "2018-03-23", "2019-11-21", "2019-12-20",
           "2020-12-11", "2021-09-30", "2021-12-03", "2022-02-18", "2022-03-11", "2022-09-30", "2022-12-16",
           "2023-09-30", "2023-11-17", "2024-01-19", "2024-03-08", "2024-12-20", "2025-03-14"]
BASKETS = {"fuel_reactor": ["CCJ", "UEC", "DNN", "UUUU", "LEU", "BWXT", "NLR", "OKLO", "SMR", "NNE"],
           "power": ["EXC", "VST", "CEG", "TLN", "NRG"]}
WINDOWS = {"pre10": (-9, 0), "post10": (1, 10), "post20": (1, 20)}


def comp(rets, a, z):
    seg = rets.iloc[a:z + 1]
    ok = seg.notna().all() & (seg != 0).any()  # mask pre-listing filler rows (ops fact on zero-volume rows)
    return (1 + seg.loc[:, ok]).prod() - 1


def excess(rets, a, z, names):
    c = comp(rets, a, z)
    n = [x for x in names if x in c.index]
    if not n or "SPY" not in c.index:
        return None, 0
    return float(c[n].mean() - c["SPY"]) * 100, len(n)


def main():
    tick = sorted({t for v in BASKETS.values() for t in v} | {"SPY"})
    rets = officialdaily.load(tick, "2016-01-01", "2026-12-31", "ret")
    rets = rets.sort_index()
    idx = rets.index
    rows = []
    for kind, dates in (("shutdown", SHUTDOWNS), ("dhs_only", DHS_ONLY), ("averted", AVERTED)):
        for d in dates:
            d = pd.Timestamp(d)
            il = idx.get_loc(idx[idx < d][-1])
            row = {"date": str(d.date()), "kind": kind, "era": "2016-20" if d.year <= 2020 else "2021-26"}
            for b, names in BASKETS.items():
                for lab, (a, z) in WINDOWS.items():
                    if il + z >= len(idx):
                        continue
                    v, n = excess(rets, il + a, il + z, names)
                    if v is not None:
                        row[f"{b}_{lab}"] = round(v, 2)
                        row[f"{b}_n"] = n
            rows.append(row)
    ev = pd.DataFrame(rows)
    base = {}
    for b, names in BASKETS.items():
        for lab, (a, z) in WINDOWS.items():
            L = z - a + 1
            vals = [excess(rets, s, s + L - 1, names)[0] for s in range(0, len(idx) - L, 5)]
            vals = [v for v in vals if v is not None]
            base[f"{b}_{lab}"] = {"mean": round(float(np.mean(vals)), 2), "median": round(float(np.median(vals)), 2),
                                  "sd": round(float(np.std(vals)), 2), "n": len(vals)}
    summ = {}
    cols = [c for c in ev.columns if c.endswith(tuple(WINDOWS))]
    for kind in ("shutdown", "averted"):
        for era in ("all", "2016-20", "2021-26"):
            sub = ev[ev.kind == kind] if era == "all" else ev[(ev.kind == kind) & (ev.era == era)]
            s = {"n": int(len(sub))}
            for col in cols:
                v = sub[col].dropna()
                if len(v):
                    s[col] = {"mean": round(float(v.mean()), 2), "median": round(float(v.median()), 2),
                              "up_share": round(float((v > 0).mean()), 2),
                              "t": round(float(v.mean() / (v.std(ddof=1) / np.sqrt(len(v)))), 2) if len(v) > 2 else None}
            summ[f"{kind}_{era}"] = s
    out = {"events": rows, "summary": summ, "baseline": base,
           "variants": "2 baskets x 3 windows x 2 groups (shutdown/averted) x 2 eras = 24 cells, no tuning"}
    with open(os.path.join(ROOT, "round116_shutdowns_official.json"), "w") as f:
        json.dump(out, f, indent=1)
    pd.set_option("display.width", 220)
    print(ev.to_string())
    print(json.dumps(summ, indent=1))
    print(json.dumps(base, indent=1))


if __name__ == "__main__":
    main()
