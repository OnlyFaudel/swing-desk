"""Round 100 (Creator, thread 2): how our stocks moved around NRC licensing milestones for their OWN projects.

Question: the NRC now publishes target dates for the reviews our companies depend on (KRONOS draft safety evaluation
Feb 2027 for NNE, Crane restart decision ~Mar-May 2027 for CEG). Is a scheduled NRC milestone something to trade
around, or just a date to know?

Events: company-specific NRC actions 2023-2026 whose dates come from NRC pages / NRC releases read on 2026-12-01,
plus TerraPower's Kemmerer construction permit (Mar 4 2026) as a sympathy event for the listed SMR developers.
Measure: stock minus SPY, official daily returns (officialdaily.load 'ret'), day 0 = announcement day
(prev close -> close, not tradable; NRC releases come out during the day), drift = day-0 close -> +5 / +20 sessions,
0.2% round-trip cost on the drift. One row per (event, ticker); events are on different days so no day clustering needed
beyond averaging tickers within an event (the TerraPower row is the mean of OKLO/SMR/NNE).
No 2016-20 events exist for these names (NNE listed 2024, SMR 2022, OKLO 2024; CEG 2022), so this is 2021-26 only
and is context, not a rule.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import officialdaily

COST = 0.002
EVENTS = [
    # date, tickers, label (source)
    ("2023-01-19", ["SMR"], "NuScale 50 MWe design certification final rule published (Federal Register)"),
    ("2025-05-29", ["SMR"], "NRC approves NuScale US460 77 MWe standard design approval (NRC release 25-033)"),
    ("2025-06-26", ["LEU"], "NRC Amendment 29: Piketon Phase III HALEU operations approved (NRC Piketon page)"),
    ("2026-03-04", ["OKLO", "SMR", "NNE"], "NRC issues TerraPower Kemmerer construction permit (sympathy, first commercial CP in ~10 yrs)"),
    ("2026-05-18", ["NNE"], "NRC dockets KRONOS MMR construction permit application (acceptance review complete)"),
    ("2026-06-03", ["CEG"], "NRC draft environmental assessment + draft FONSI for Crane (TMI-1) restart"),
    ("2026-06-16", ["NNE"], "NRC schedule letter for KRONOS (final SE Sep 2027)"),
    ("2026-09-18", ["CEG"], "NRC final environmental assessment + FONSI for Crane restart"),
]


def main():
    tick = sorted({t for _, ts, _ in EVENTS for t in ts} | {"SPY"})
    r = officialdaily.load(tick, "2022-12-01", "2026-11-30", "ret")
    idx = r.index
    rows = []
    for d, ts, label in EVENTS:
        pos = idx.searchsorted(np.datetime64(d))
        if pos >= len(idx) or str(idx[pos])[:10] != d:
            print("not a trading day / missing", d)
        per = []
        for t in ts:
            ex = (r[t] - r["SPY"])
            day0 = ex.iloc[pos]
            def drift(n):
                seg = r[[t, "SPY"]].iloc[pos + 1: pos + 1 + n]
                if len(seg) < n:
                    return None
                return float((1 + seg[t]).prod() - (1 + seg["SPY"]).prod() - COST)
            per.append((float(day0), drift(5), drift(20)))
        a = np.array([[x if x is not None else np.nan for x in p] for p in per])
        m = np.nanmean(a, axis=0)
        rows.append({"date": d, "tickers": ts, "label": label,
                     "day0_vs_spy": round(m[0] * 100, 1), "d1_5": round(m[1] * 100, 1), "d1_20": round(m[2] * 100, 1),
                     "per_ticker": {t: [round(v * 100, 1) if v is not None else None for v in p] for t, p in zip(ts, per)}})
    for x in rows:
        print(x["date"], ",".join(x["tickers"]), x["day0_vs_spy"], x["d1_5"], x["d1_20"], "|", x["label"][:70])
    arr = np.array([[x["day0_vs_spy"], x["d1_5"], x["d1_20"]] for x in rows], dtype=float)
    summ = {"n_events": len(rows), "mean_day0": round(float(np.nanmean(arr[:, 0])), 1),
            "mean_d1_5": round(float(np.nanmean(arr[:, 1])), 1), "mean_d1_20": round(float(np.nanmean(arr[:, 2])), 1),
            "median_d1_20": round(float(np.nanmedian(arr[:, 2])), 1),
            "share_d1_20_positive": round(float(np.mean(arr[:, 2] > 0)), 2),
            "t_d1_20": round(float(np.nanmean(arr[:, 2]) / (np.nanstd(arr[:, 2], ddof=1) / np.sqrt(len(arr)))), 2)}
    print(summ)
    out = {"written": "2026-12-01 (Creator)", "events": rows, "summary": summ,
           "note": "2021-26 only (no 2016-20 events for these listings); 8 events; context, not a rule"}
    json.dump(out, open(os.path.join(os.path.dirname(__file__), "round100_nrc_milestones.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
