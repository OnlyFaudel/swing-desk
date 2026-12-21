"""Round 181 (Explorer, Dec 21 2026): Amazon picks X-energy reactors next to a power company's plant.
What did the host utility, X-energy (XE) and OUR small-reactor names do on and after earlier Amazon/hyperscaler picks of a
RIVAL reactor vendor? Official daily adjusted returns (officialdaily), excess vs URA and SPY. Day 0 = first session on/after
the news date; entry = close of day 0 (no look-ahead). No event before 2024 exists, so no both-halves check is possible.
Luck bar: random placements of the same number of days in Oct 2024 - Dec 2026, clustered by day (one basket number a day)."""
import numpy as np, pandas as pd, officialdaily as o
EV = {"2024-10-14": "Google-Kairos", "2024-10-16": "Amazon-X-energy (Dominion, Energy Northwest)",
      "2025-08-18": "Google-Kairos-TVA Hermes 2", "2026-10-19": "Amazon-AEP-X-energy Indiana, 12 Xe-100 / 960 MW"}
OURS = ["SMR", "OKLO", "NNE"]
T = OURS + ["XE", "AEP", "LEU", "BWXT", "CEG", "VST", "TLN", "URA", "SPY"]
r = o.load(T, "2024-06-01", "2026-12-19", "ret")
basket = r[OURS].mean(axis=1)
def win(s, i, a, b):
    x = s.iloc[i + a:i + b + 1]
    return (np.prod(1 + x) - 1) * 100
def ex(i, a, b, s=basket, bench="URA"):
    return win(s, i, a, b) - win(r[bench], i, a, b)
W = {"d0": (0, 0), "+1..5": (1, 5), "+1..20": (1, 20)}
idx = []
for d, n in EV.items():
    i = r.index.get_indexer([pd.Timestamp(d) if not isinstance(r.index[0], str) else d], "bfill")[0]; idx.append(i)
    print(d, n, "->", str(r.index[i])[:10], {k: (round(ex(i, *w), 1), round(ex(i, *w, bench="SPY"), 1)) for k, w in W.items()}, "(ours vs URA, vs SPY)")
    for t in ("SMR", "OKLO", "NNE", "XE", "AEP", "LEU", "VST"):
        if t in r and r[t].iloc[max(0, i):i + 2].notna().all():
            print("   ", t, "raw", {k: round(win(r[t], i, *w), 1) for k, w in W.items()}, "vs SPY", {k: round(ex(i, *w, s=r[t], bench="SPY"), 1) for k, w in W.items()})
start = r.index.get_indexer([EV and "2024-10-01" if isinstance(r.index[0], str) else pd.Timestamp("2024-10-01")], "bfill")[0]
rng = np.random.default_rng(181); days = np.arange(start, len(r) - 21)
for k, w in W.items():
    for b in ("URA", "SPY"):
        allx = np.array([ex(i, *w, bench=b) for i in days]); m = np.mean([ex(i, *w, bench=b) for i in idx])
        dr = rng.choice(allx, (5000, len(idx))).mean(axis=1)
        print(k, "vs", b, "mean", round(m, 2), "any-day", round(np.nanmean(allx), 2), "share of random draws at least as high", round(float((dr >= m).mean()), 3))
# The Oct 14 and Oct 16 2024 windows overlap (one boom counted twice), so the draws above overstate the evidence: one 2024 case only.
for k, w in W.items():
    print(k, "vs SPY: Oct 2024 cases", [round(float(ex(i, *w, bench="SPY")), 1) for i in idx[:2]], "| the two since", [round(float(ex(i, *w, bench="SPY")), 1) for i in idx[2:]])
