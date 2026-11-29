"""Round 81 (Decision-Makers, thread 2: regulators and dockets).
How did the PJM power names react to FERC / PJM / PUCT decisions on co-location and large-load (data-center) rules?

Stocks: TLN, CEG, VST, NRG (the generators whose data-center deals depend on these rules), vs XLU (utilities ETF).
Day 0 = the day the decision was public (FERC open-meeting orders are voted in the morning; filings/letters posted
during or after the session, so day 0 and day 1 are both shown and the 2-day sum is the reaction).
Drift = close of day 1 (first close certainly after the news, no look-ahead) to 20 sessions later, minus 0.2% cost.
One number per event (the basket average), so events on the same day are not double counted.
Only 9 events, all 2024-2026: no 2008-2018 equivalent exists, so this is context, not a rule.

Events (dates from FERC/PJM/PUCT documents found in the Decision-Makers run of 2026-11-29):
  2024-11-01 FERC rejects the amended Talen-Amazon Susquehanna ISA (189 FERC 61,078; 2-1, Chairman Phillips dissent,
             Christie concurring). CONFOUND: CEG Q3 earnings Nov 4 2024; US election Nov 5.
  2025-02-20 FERC show-cause order on PJM co-location rules (EL25-49) and technical-conference follow-up
  2025-10-23 Energy Sec. Wright directs FERC to a large-load interconnection rulemaking (RM26-4, 20 MW threshold)
  2025-12-18 FERC orders PJM to create co-location transmission services (EL25-49, unanimous)
  2026-01-15 White House + PJM governors' principles; PJM Board CIFP large-load decision letter Jan 16
  2026-04-16 FERC partly accepts PJM co-location compliance; intent-to-act order in RM26-4
  2026-06-18 FERC six show-cause orders on large loads (EL26-67..72) instead of a generic final rule
  2026-09-18 Texas PUC adopts the SB 6 large-load interconnection rule (Project 58481; $50k/MW security)
  2026-11-16 PJM files 'Fast Energization' large-load tariff (ER27-531) + TO cost filing ER27-520
"""
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")

NAMES = ["TLN", "CEG", "VST", "NRG"]
BENCH = "XLU"
EVENTS = [
    ("2024-11-01", "FERC rejects Talen-AWS ISA", ["TLN", "CEG", "VST", "NRG"]),
    ("2025-02-20", "FERC PJM co-location show-cause", NAMES),
    ("2025-10-23", "DOE directs FERC large-load rule", NAMES),
    ("2025-12-18", "FERC PJM co-location order", NAMES),
    ("2026-01-15", "WH/governors + PJM Board CIFP", NAMES),
    ("2026-04-16", "FERC co-location compliance order", NAMES),
    ("2026-06-18", "FERC 6 large-load show-cause", NAMES),
    ("2026-09-18", "PUCT SB6 large-load rule", ["VST", "NRG"]),
    ("2026-11-16", "PJM files ER27-531", NAMES),
]
COST = 0.002

px = yf.download(NAMES + [BENCH], start="2024-06-01", auto_adjust=True, progress=False)["Close"]
r = px.pct_change()
ex = r[NAMES].sub(r[BENCH], axis=0)          # daily excess return vs XLU
idx = px.index

rows = []
for d, label, names in EVENTS:
    i = idx.searchsorted(pd.Timestamp(d))
    if i + 1 >= len(idx):
        continue
    d0, d1 = idx[i], idx[i + 1]
    react = (ex.loc[d0, names] + ex.loc[d1, names])
    j = min(i + 1 + 20, len(idx) - 1)
    full = j - (i + 1) == 20
    drift = (px[names].iloc[j] / px[names].iloc[i + 1] - 1) - (px[BENCH].iloc[j] / px[BENCH].iloc[i + 1] - 1) - COST
    rows.append(dict(date=d0.date(), event=label, day0=ex.loc[d0, names].mean() * 100,
                     day1=ex.loc[d1, names].mean() * 100, react2=react.mean() * 100,
                     worst=f"{react.idxmin()} {react.min()*100:+.1f}",
                     drift20=drift.mean() * 100, full20=full,
                     per_stock=" ".join(f"{t}:{react[t]*100:+.1f}" for t in names)))
res = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print(res.round(2).to_string(index=False))

# baseline: any 2-day window and any 20-session drift for the same basket, same period
b2 = (ex[NAMES] + ex[NAMES].shift(-1)).mean(axis=1).dropna() * 100
fwd = (px[NAMES].shift(-20) / px[NAMES] - 1).sub(px[BENCH].shift(-20) / px[BENCH] - 1, axis=0).mean(axis=1).dropna() * 100 - COST * 100
print(f"\nBaseline 2-day excess: mean {b2.mean():+.2f}%, sd {b2.std():.2f}% (n={len(b2)})")
print(f"Baseline 20-session excess after cost: mean {fwd.mean():+.2f}%, sd {fwd.std():.2f}%")
print(f"Events 2-day reaction: mean {res.react2.mean():+.2f}%, median {res.react2.median():+.2f}%, "
      f"negative {int((res.react2<0).sum())}/{len(res)}; |z| of each vs baseline sd: "
      + " ".join(f"{z:+.1f}" for z in (res.react2 - b2.mean()) / b2.std()))
f = res[res.full20]
print(f"Events 20-session drift (full windows only, n={len(f)}): mean {f.drift20.mean():+.2f}%, median {f.drift20.median():+.2f}%, "
      f"negative {int((f.drift20<0).sum())}/{len(f)}")
# independent check: same events vs SPY instead of XLU
spy = yf.download("SPY", start="2024-06-01", auto_adjust=True, progress=False)["Close"].squeeze().pct_change()
chk = []
for d, label, names in EVENTS:
    i = idx.searchsorted(pd.Timestamp(d))
    if i + 1 >= len(idx):
        continue
    d0, d1 = idx[i], idx[i + 1]
    chk.append(((r.loc[d0, names] - spy.loc[d0]) + (r.loc[d1, names] - spy.loc[d1])).mean() * 100)
print("Check vs SPY, 2-day reaction per event: " + " ".join(f"{c:+.1f}" for c in chk))
