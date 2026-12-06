"""Round 157 (Explorer, 2026-12-06): two owner-queue tests from the Dec 5 "Send everything" hand-off.

A) PJM capacity auctions: do CEG, VST and TLN drift vs XLU in the 5 sessions BEFORE the results are posted (and in the 5
   before that, the run-in to the bidding window)? Dates: the 10 auctions in round 148 (research/hunt/calendar.json).
   Results post after the close, so "before" = close of day -5 to the close of the posting day. The bidding-window opening
   dates are not on file, so the earlier window (-10 to -5) stands in for "into the opening". Second group NRG+PEG is the
   independent check and the only one with 2016-20 history (VST lists May 2017, CEG Feb 2022, TLN Jul 2024).
B) A stock that falls 7%+ (or 5%+) in the session before its own investor day or earnings: next 5 sessions vs SPY
   (from that close, so the event day is inside), against the same stocks' other 7%+ drops. Events: research/investor_days.json
   (65 days, 2016-26) and memory/earnings_dates.json 'past' (SEC dates, mostly 2021 on). Returns averaged per day first.
Official daily prices only (officialdaily.load). No costs: event reads, nothing traded. Variants: A 2 windows x 2 groups = 4,
B 2 thresholds x 2 horizons = 4; total 8.
Run: python3 research/round157_owner_event_tests.py   (writes research/round157_owner_event_tests.json)
"""
import json, os, sys
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import officialdaily as od

AUCTIONS = ["2016-05-24", "2017-05-23", "2018-05-23", "2021-06-02", "2022-06-21", "2023-02-27", "2024-07-30", "2025-07-22",
            "2025-12-17", "2026-07-14"]
ev = json.load(open(os.path.join(ROOT, "research", "investor_days.json")))["events"]
try:
    past = json.load(open(os.path.join(ROOT, "memory", "earnings_dates.json"))).get("past", {})
except Exception:
    past = {}
events = {(e["ticker"], e["date"], "investor day") for e in ev} | {(t, d, "earnings") for t, ds in past.items() for d in ds}
tick = sorted({t for t, _, _ in events} | {"CEG", "VST", "TLN", "NRG", "PEG", "XLU", "SPY"})
f = {k: od.load(tick, "2016-01-01", None, k) for k in ("ret", "volume")}
ret = f["ret"].mask(~(f["volume"] > 0))
ret = ret[ret["SPY"].notna()]
if "TLN" in ret:
    ret.loc[:"2024-07-10", "TLN"] = np.nan
dates = ret.index
ds = [str(d)[:10] for d in dates]


def cum(tk, i0, i1):
    r = ret[tk].iloc[i0 + 1:i1 + 1] if tk in ret else pd.Series([np.nan])
    if i0 < 0 or i1 >= len(dates) or r.isna().any() or len(r) < i1 - i0:
        return None
    return float((1 + r).prod() - 1)


def tstat(x):
    x = np.array([v for v in x if v is not None], float)
    if len(x) < 2:
        return {"n": int(len(x)), "mean": round(float(x.mean() * 100), 2) if len(x) else None, "t": None, "up": None}
    return {"n": int(len(x)), "mean": round(float(x.mean() * 100), 2), "t": round(float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))), 2),
            "up": int((x > 0).sum())}


def era(d):
    return "2016-20" if d < "2021" else "2021-26"


# ---------------------------------------------------------------- A) PJM run-in
A = {"rows": []}
for d in AUCTIONS:
    i = ds.index(d)
    row = {"posted": d}
    for name, grp in (("merchant", ["CEG", "VST", "TLN"]), ("check", ["NRG", "PEG"])):
        for w, (a, b) in (("pre5", (i - 5, i)), ("pre10to5", (i - 10, i - 5))):
            v = [cum(t, a, b) for t in grp]
            x = cum("XLU", a, b)
            v = [u - x for u in v if u is not None]
            row[f"{name}_{w}"] = round(float(np.mean(v)) * 100, 2) if v else None
    A["rows"].append(row)
for k in ("merchant_pre5", "merchant_pre10to5", "check_pre5", "check_pre10to5"):
    A[k] = {e: tstat([r[k] / 100 for r in A["rows"] if r[k] is not None and era(r["posted"]) == e]) for e in ("2016-20", "2021-26")}
    A[k]["all"] = tstat([r[k] / 100 for r in A["rows"] if r[k] is not None])

# ---------------------------------------------------------------- B) big drop the session before an event
evset = {}
for t, d, kind in events:
    if t in ret and d >= ds[0] and d <= ds[-1]:
        i = int(np.searchsorted(ds, d))  # first session on or after the event date
        evset.setdefault(t, {})[i] = kind
B = {}
cases = []
for thr in (-0.07, -0.05):
    for hz in (5, 1):
        pre, ctl = {}, {}
        for t in evset:
            r = ret[t].values
            for j in range(1, len(r) - hz):
                if not (r[j] <= thr) or np.isnan(r[j]):
                    continue
                fwd = cum(t, j, j + hz)
                s = cum("SPY", j, j + hz)
                if fwd is None:
                    continue
                if (j + 1) in evset[t]:
                    pre.setdefault(ds[j], []).append(fwd - s)
                    if thr == -0.07 and hz == 5:
                        cases.append({"ticker": t, "drop_day": ds[j], "drop": round(r[j] * 100, 1), "event": evset[t][j + 1],
                                      "next5_vs_spy": round((fwd - s) * 100, 1)})
                elif not any((j + k) in evset[t] for k in range(-1, hz + 1)):
                    ctl.setdefault(ds[j], []).append(fwd - s)
        key = f"drop{int(-thr * 100)}_next{hz}"
        B[key] = {}
        for e in ("2016-20", "2021-26", "all"):
            p = [np.mean(v) for d, v in pre.items() if e == "all" or era(d) == e]
            c = [np.mean(v) for d, v in ctl.items() if e == "all" or era(d) == e]
            B[key][e] = {"before_event": tstat(p), "other_drops": tstat(c)}
B["cases_drop7_next5"] = sorted(cases, key=lambda c: c["drop_day"])
B["events_used"] = {t: len(v) for t, v in evset.items()}

out = {"round": 157, "by": "explorer", "date": "2026-12-06", "variants": 8, "A_pjm_run_in": A, "B_drop_before_event": B}
json.dump(out, open(os.path.join(ROOT, "research", "round157_owner_event_tests.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in A.items() if k != "rows"}, indent=0))
for r in A["rows"]:
    print(r)
for k, v in B.items():
    if k.startswith("drop"):
        print(k, json.dumps(v))
print(len(cases), "cases")
for c in B["cases_drop7_next5"]:
    print(c)
print(B["events_used"])
