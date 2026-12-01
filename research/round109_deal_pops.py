"""Round 109 (Creator, thread 4 idea lab, 2026-12-01): do our names FADE after their own customer / partner / government-award
headline pops? And is a deal pop any different from any other big up day?

Why: thread 3 (Dec 1) found SMR's Sep 2 2025 TVA framework pop (+16.7% in two days) was all given back by day 4, and round92
found power-company data-center deals fade over 20 sessions (n 10, 2024-26). The live rule earnings_pop BUYS after a +8%
earnings day (post-earnings drift). Agents could be tempted to extend it to "deal pops" (OKLO-Meta, SMR-TVA, LEU-DOE ...).
This tests whether a company's OWN deal headline is followed by drift (buy it) or fade (don't buy; trim into it).

PART A, curated deal headlines (company's own customer, offtake, partner or government award), dates from company releases
and dated press (sources in the desk fact). Day d = first session the news could trade; because some releases came after the
close or the date is +-1 day uncertain, the reaction window is close d-1 -> close d+1 and the ENTRY is the close of d+1
(the news has been public for at least a full session: no look-ahead). Drift = entry -> +5/+10/+20 sessions, vs SPY and vs
NLR (VanEck uranium+nuclear ETF, the peer check), minus 0.2% round-trip cost. Same-day events are averaged into one number
per day (clustered). Baseline = every session for the same tickers over 2022-2026 (same 20-session window, vs SPY).

PART B, any big pop (price only, both house eras): core 10 + OKLO/SMR/NNE, 2-day reaction (close d-1 -> close d+1) >= +10%
vs SPY, not overlapping an earlier pop of the same name within 20 sessions, Part A days removed. Same entry/exits.
Eras 2016-20 and 2021-26 (official data starts 2016; nothing earlier, per the house rules). Earnings pops are NOT removed
(no official earnings-date history before 2025), so Part B mixes earnings, sector and deal days.

Data: officialdaily.load() only (Alpaca SIP daily bars with adjusted ret). No yfinance.
Run: python3 research/round109_deal_pops.py   -> research/round109_deal_pops.json
"""
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
import officialdaily as od  # noqa: E402

COST = 0.002
CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
REACT = ["OKLO", "SMR", "NNE"]
LISTED = {"OKLO": "2024-05-13", "SMR": "2022-05-05", "NNE": "2024-05-09", "TLN": "2023-07-01", "CEG": "2022-02-02"}

# (day d, ticker, kind, what)   kind: customer = power/offtake/customer deal; partner = fuel/industrial partnership;
#                                     award = government contract, loan or award
DEALS = [
    ("2023-10-05", "SMR", "customer", "ENTRA1/Standard Power 24-module (~2 GW) data-center plan (stock popped Fri Oct 6)"),
    ("2024-09-20", "CEG", "customer", "Microsoft 20-yr PPA, Crane (TMI-1) restart"),
    ("2024-12-18", "OKLO", "customer", "Switch 12 GW master power agreement (Axios/Bloomberg Dec 18)"),
    ("2025-06-03", "CEG", "customer", "Meta 20-yr PPA, Clinton"),
    ("2025-06-11", "OKLO", "award", "Air Force/DLA notice of intent to award, Eielson AFB microreactor (BusinessWire 2025-06-11)"),
    ("2025-06-11", "TLN", "customer", "Amazon 1.92 GW Susquehanna PPA"),
    ("2025-06-20", "LEU", "award", "DOE extends Centrus HALEU production contract"),
    ("2025-07-22", "OKLO", "partner", "Vertiv and Liberty Energy collaborations (ANS Jul 23)"),
    ("2025-08-25", "LEU", "partner", "KHNP/POSCO investment talks for Piketon expansion (Korea-US summit)"),
    ("2025-09-02", "SMR", "customer", "TVA-ENTRA1 6 GW NuScale framework"),
    ("2025-09-29", "VST", "customer", "Comanche Peak 20-yr 1.2 GW PPA (8-K; buyer later named AWS)"),
    ("2025-10-17", "OKLO", "partner", "newcleo/Blykalla up-to-$2B US fuel facilities partnership (BusinessWire 2025-10-17)"),
    ("2025-10-28", "CCJ", "partner", "US government-Brookfield-Cameco $80B Westinghouse reactor partnership"),
    ("2025-11-24", "NNE", "customer", "BaRupOn 1 GW KRONOS feasibility study (Texas)"),
    ("2026-01-09", "OKLO", "customer", "Meta 1.2 GW Pike County campus"),
    ("2026-01-09", "VST", "customer", "Meta 20-yr PPAs Perry/Davis-Besse + uprates"),
    ("2026-02-09", "CEG", "customer", "CyrusOne 380 MW at Freestone TX"),
    ("2026-03-02", "CCJ", "customer", "India long-term uranium supply deal (~$2.6B)"),
    ("2026-06-18", "OKLO", "partner", "Centrus fuel agreement, Piketon"),
    ("2026-06-18", "LEU", "customer", "Oklo fuel agreement, Piketon"),
    ("2026-06-18", "UUUU", "award", "US $725M conditional rare-earth financing commitment"),
    ("2026-07-06", "LEU", "award", "$900M DOE HALEU enrichment contract finalised (released Jul 3, market closed)"),
    ("2026-09-17", "LEU", "customer", "Antares multi-year HALEU supply contract"),
    ("2026-10-01", "CEG", "customer", "Amazon 20-yr Calvert Cliffs (after close Sep 30)"),
    ("2026-10-06", "CEG", "customer", "Google 20-yr PPA + PJM supply"),
    ("2026-10-27", "UUUU", "award", "A$180M Australian government financing, Donald rare-earth project"),
]

T = CORE + REACT + ["SPY", "NLR"]
ret = od.load(T, "2016-01-01", None, "ret")
close = od.load(T, "2016-01-01", None, "close")
for t, d0 in LISTED.items():
    ret.loc[ret.index < pd.Timestamp(d0), t] = np.nan
lv = (1 + ret.fillna(0)).cumprod().where(ret.notna() | close.notna())  # adjusted level, NaN before listing
days = ret.index


def cum(t, i0, i1):
    if i1 >= len(days) or i0 < 0:
        return np.nan
    a, b = lv[t].iloc[i0], lv[t].iloc[i1]
    return b / a - 1 if a > 0 and not np.isnan(a) and not np.isnan(b) else np.nan


def event(t, d):
    i = days.searchsorted(pd.Timestamp(d))
    out = {"react": cum(t, i - 1, i + 1) - cum("SPY", i - 1, i + 1), "react_d0": cum(t, i - 1, i) - cum("SPY", i - 1, i)}
    e = i + 1
    for h in (1, 2, 5, 10, 20):
        out[f"spy{h}"] = cum(t, e, e + h) - cum("SPY", e, e + h) - COST
        out[f"nlr{h}"] = cum(t, e, e + h) - cum("NLR", e, e + h) - COST
    out["d0close_spy20"] = cum(t, i, i + 20) - cum("SPY", i, i + 20) - COST  # only valid for pre-open news
    return i, out


def stats(v):
    v = pd.Series(v).dropna()
    n = len(v)
    if n == 0:
        return {"n": 0}
    sd = v.std(ddof=1) if n > 1 else np.nan
    return {"n": n, "mean": round(v.mean() * 100, 2), "median": round(v.median() * 100, 2),
            "t": round(v.mean() / sd * np.sqrt(n), 2) if n > 1 and sd > 0 else None, "up": round((v > 0).mean() * 100)}


res = {"about": __doc__.split("\n")[0], "deals": [], "A": {}, "B": {}}
rows = []
for d, t, k, w in DEALS:
    i, o = event(t, d)
    rows.append(dict(date=str(days[i].date()), t=t, kind=k, what=w, **{x: (None if np.isnan(y) else round(y * 100, 2)) for x, y in o.items()}))
A = pd.DataFrame(rows)
res["deals"] = rows
print(A[["date", "t", "kind", "react", "spy5", "spy10", "spy20", "nlr20"]].to_string(index=False))

# clustered by day (same-day events averaged)
Ad = A.groupby("date").mean(numeric_only=True)
print(f"\nPART A deal headlines: {len(A)} events on {len(Ad)} days")
for c in ("react", "spy1", "spy2", "spy5", "spy10", "spy20", "nlr5", "nlr20", "d0close_spy20"):
    s = stats(Ad[c] / 100)
    res["A"][c] = s
    print(f"  {c:14s} {s}")
for k in ("customer", "partner", "award"):
    s = stats(A[A.kind == k].groupby("date").mean(numeric_only=True)["spy20"] / 100)
    res["A"][f"spy20_{k}"] = s
    print(f"  spy20 {k:9s} {s}")
big = A[A.react >= 10].groupby("date").mean(numeric_only=True)
res["A"]["spy20_react10plus"] = stats(big["spy20"] / 100)
res["A"]["spy5_react10plus"] = stats(big["spy5"] / 100)
print("  reaction >= +10%: spy5", res["A"]["spy5_react10plus"], "spy20", res["A"]["spy20_react10plus"])
# leave-one-out on the 20-session mean
loo = [Ad.drop(x)["spy20"].mean() for x in Ad.index]
res["A"]["spy20_leave_one_out_range"] = [round(min(loo), 2), round(max(loo), 2)]
print("  spy20 leave-one-out mean range", res["A"]["spy20_leave_one_out_range"])

# baseline: any session, same tickers, 2022-2026, entry close e -> e+20 vs SPY
base = []
tick = sorted(set(A.t))
for t in tick:
    s = lv[t]
    f = (s.shift(-20) / s - 1) - (lv["SPY"].shift(-20) / lv["SPY"] - 1) - COST
    base.append(f["2022-01-01":].dropna())
b = pd.concat(base)
res["A"]["baseline_any_day_spy20"] = stats(b)
print("  baseline any day (same tickers 2022-26) spy20:", {k: v for k, v in stats(b).items() if k != "t"})

# PART B: any big 2-day pop (>= +10% vs SPY), both eras
deal_keys = {(r["t"], r["date"]) for r in rows}
evB = []
for t in CORE + REACT:
    r2 = (lv[t] / lv[t].shift(2) - 1) - (lv["SPY"] / lv["SPY"].shift(2) - 1)  # close d-1 -> close d+1 at index d+1
    last = -999
    for j in np.where(r2.values >= 0.10)[0]:
        i = j - 1  # day d
        if i - last < 20 or i < 2:
            continue
        last = i
        if any((t, str(days[x].date())) in deal_keys for x in (i - 1, i, i + 1)):
            continue
        _, o = event(t, days[i])
        evB.append(dict(date=str(days[i].date()), t=t, yr=days[i].year, **o))
B = pd.DataFrame(evB)
for era, m in (("2016-20", B.yr <= 2020), ("2021-26", B.yr >= 2021), ("2024-26", B.yr >= 2024), ("all", B.yr > 0)):
    Bd = B[m].groupby("date").mean(numeric_only=True)
    res["B"][era] = {c: stats(Bd[c]) for c in ("react", "spy5", "spy10", "spy20", "nlr20")}
    print(f"PART B any pop {era}: days {len(Bd)} | spy5 {res['B'][era]['spy5']} | spy20 {res['B'][era]['spy20']} | nlr20 {res['B'][era]['nlr20']}")
for t in CORE + REACT:
    x = B[B.t == t]
    res["B"].setdefault("by_ticker_spy20", {})[t] = stats(x["spy20"])
json.dump(res, open(os.path.join(ROOT, "research", "round109_deal_pops.json"), "w"), indent=1, default=float)
print("saved research/round109_deal_pops.json")
