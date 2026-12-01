"""Round 107 (Decision-Makers researcher, thread 5: contracts and grants): does a big government contract
announcement move BWXT, and does the move last?

Question: the Navy's Naval Nuclear Propulsion Program (NNPP), NNSA and the Army hand BWXT multi-billion contract
packages a few times a year, and BWXT press-releases them. Is the day after a contract release a buy (follow-through)
or a fade (priced in, like the DOE loans in round 72)?

Events: BWXT's own releases of government awards, dates read on 2026-12-01 from investors.bwxt.com, bwxt.com and
trade press (GovConWire, Virginia Business, WDBJ). Time of day: BWXT releases these at 07:15-08:15 ET (pre-market)
except the Janus selection (16:05, after the close). An event counts only from the moment it was public:
  pre-market release -> day 0 = that session (prev close -> close), first tradable entry = day-0 close;
  after-close release -> day 0 = next session.
Feb releases often sit within a week of Q4 earnings (BWXT reports late Feb), so the day-0 move is partly earnings;
the drift after day 0 is what a rule could trade.
Measure: BWXT minus SPY (main) and BWXT minus the mean of HII and GD (independent check: the other two Navy shipbuilding
contractors, same budget), official daily 'ret' (officialdaily.load), day 0 and drift day-0 close -> +5 / +20 sessions,
0.2% round-trip cost on the drift. One ticker per event and no two events share a day, so clustering by day = per event.
Baseline: BWXT's average 20-session excess return over all days in the same era (what you'd get buying any day).
Eras: 2016-20 and 2021-26 (no official prices before 2016).
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import officialdaily

COST = 0.002
# date of release, after_close flag, amount $M, label
EVENTS = [
    ("2018-02-26", False, 492, "NNPP option exercises (GovConWire 2018-02-28, 'said Monday')"),
    ("2018-03-20", False, 151, "NNPP naval fuel options (GovConWire 2018-03-21, 'said Tuesday')"),
    ("2019-10-17", False, 806, "NNPP long-lead material contract (bwxt.com dateline)"),
    ("2020-02-18", False, 1000, "NNPP $1B components (dateline Feb 17 2020 = Presidents Day holiday -> first session Feb 18)"),
    ("2021-04-20", False, 2200, "NNPP $2.2B components + fuel (WDBJ 08:58 EDT)"),
    ("2022-02-23", False, 1040, "NNPP $1B options (bwxt.com dateline)"),
    ("2023-10-24", False, 300, "NNPP naval fuel $300M (Nasdaq release URL dated 2023-10-24)"),
    ("2025-02-19", False, 2100, "NNPP $2.1B components (07:15)"),
    ("2025-07-17", False, 2600, "NNPP $2.6B components (08:15)"),
    ("2026-05-07", False, 1450, "NNPP $1.4B (08:00)"),
    ("2026-08-26", True, 0, "Army Janus: BANR selected for Fort Campbell (16:05, after close; $2.2B program total)"),
    ("2026-10-01", False, 189, "NNPP naval fuel $189M (08:00)"),
]
# Not included: Feb 2017 $795M NNPP options (exact day not retrieved), Sep 3 2026 NNSA $4M lithium design (too small).


def main():
    tick = ["BWXT", "SPY", "HII", "GD"]
    r = officialdaily.load(tick, "2016-01-01", "2026-11-30", "ret").dropna(how="all")
    idx = r.index
    peer = r[["HII", "GD"]].mean(axis=1)

    def fwd(series_a, series_b, pos, n):
        seg_a = series_a.iloc[pos + 1: pos + 1 + n]
        seg_b = series_b.iloc[pos + 1: pos + 1 + n]
        if len(seg_a) < n:
            return np.nan
        return float((1 + seg_a).prod() - (1 + seg_b).prod())

    rows = []
    for d, after, amt, label in EVENTS:
        pos = idx.searchsorted(np.datetime64(d))
        if after:
            pos += 1
        row = {"date": d, "day0": str(idx[pos])[:10], "amount_musd": amt, "label": label}
        for bname, bser in (("spy", r["SPY"]), ("peers", peer)):
            row[f"day0_vs_{bname}"] = round(float(r["BWXT"].iloc[pos] - bser.iloc[pos]) * 100, 2)
            for n in (5, 20):
                v = fwd(r["BWXT"], bser, pos, n)
                row[f"d{n}_vs_{bname}"] = None if np.isnan(v) else round((v - COST) * 100, 2)
        rows.append(row)
        print(row["day0"], f"{amt:>5}", row["day0_vs_spy"], row["d5_vs_spy"], row["d20_vs_spy"], "| peers",
              row["day0_vs_peers"], row["d5_vs_peers"], row["d20_vs_peers"], "|", label[:50])

    # baselines: any-day 20-session excess (no cost), per era
    base = {}
    for era, a, b in (("2016-20", "2016-01-01", "2020-12-31"), ("2021-26", "2021-01-01", "2026-11-30")):
        out = {}
        for bname, bser in (("spy", r["SPY"]), ("peers", peer)):
            vals = []
            for p in range(len(idx) - 21):
                if not (np.datetime64(a) <= idx[p] <= np.datetime64(b)):
                    continue
                vals.append(fwd(r["BWXT"], bser, p, 20))
            vals = np.array(vals)
            out[f"d20_vs_{bname}"] = round(float(np.nanmean(vals)) * 100, 2)
        base[era] = out

    def summ(sel):
        out = {"n": len(sel)}
        for k in ("day0_vs_spy", "d5_vs_spy", "d20_vs_spy", "day0_vs_peers", "d5_vs_peers", "d20_vs_peers"):
            a = np.array([x[k] for x in sel if x[k] is not None], dtype=float)
            if len(a) == 0:
                continue
            out[k] = round(float(a.mean()), 2)
            if len(a) > 2:
                out["t_" + k] = round(float(a.mean() / (a.std(ddof=1) / np.sqrt(len(a)))), 2)
            if k.startswith("d20"):
                out["share_pos_" + k] = round(float((a > 0).mean()), 2)
        return out

    s = {"all": summ(rows),
         "2016-20": summ([x for x in rows if x["day0"] < "2021"]),
         "2021-26": summ([x for x in rows if x["day0"] >= "2021"]),
         "big_ge_1000M": summ([x for x in rows if x["amount_musd"] >= 1000]),
         "baseline_any_day": base}
    print(json.dumps(s, indent=1))
    json.dump({"written": "2026-12-01 (Decision-Makers researcher)", "events": rows, "summary": s,
               "note": "BWXT only, 12 events (4 in 2016-20); context unless both eras and both benchmarks agree"},
              open(os.path.join(os.path.dirname(__file__), "round107_contract_awards.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
