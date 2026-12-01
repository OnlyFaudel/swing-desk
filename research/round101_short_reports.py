"""Round 101 (Explorer, short_interest beat run 2, 2026-12-01): activist short reports on our names, and the general
'stock-specific crash' they are an example of. Official data only (officialdaily: Alpaca SIP adjusted daily, 2016 on).

Part A - event study of the 8 dated activist short reports on our universe (dates from news sources, see the desk fact):
  day0 = first session the report could be traded (published before/during the session -> that day).
  Measures: day0 move; then excess return vs URA (sector) and vs SPY from the close of day0 and of day1 (the desk
  decides the day after a signal) to +5/+20/+60 sessions. 0.2% round-trip cost on the post-event legs.
Part B - generalisation with enough history for the house rules: every day a stock in our universe fell >= 10% (ret)
  while the sector stayed calm (URA >= -1.5%, SPY >= -1.5%) = a stock-specific crash. Buy the NEXT close (no look-ahead),
  hold 5/20/60 sessions, excess vs URA, 0.2% cost, one trade per stock at a time, averaged per signal day, eras
  2016-20 vs 2021-26. Variants: 3 thresholds x 3 horizons x 2 universes = 18, plus 8 in part A.
"""
import math
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import officialdaily as od  # noqa: E402

COST = 0.2
EVENTS = [  # ticker, firm, publication date, day0, note
    ("UEC", "Kerrisdale", "2023-03-23", "2023-03-23", "Fool: -15% Thursday Mar 23"),
    ("SMR", "Iceberg Research", "2023-10-19", "2023-10-19", "published that morning; -12%"),
    ("NNE", "J Capital + Hunterbrook", "2024-07-18", "2024-07-18", "J Capital date inferred from price/news ids; Hunterbrook Jul 19 (Fri), NNE -17% Mon Jul 22; one cluster"),
    ("SMR", "Hunterbrook Media (SEC probe)", "2024-07-29", "2024-07-29", "Fool Jul 29 'crashing today'"),
    ("OKLO", "Kerrisdale", "2024-11-20", "2024-11-20", "Bloomberg Nov 20"),
    ("ASPI", "Fuzzy Panda", "2024-11-26", "2024-11-26", "midday, -18 to -24%"),
    ("UEC", "Spruce Point", "2025-09-18", "2025-09-18", "10:18 ET, -6%"),
    ("NXE", "Culper Research", "2026-02-06", "2026-02-06", "intraday up to -10%"),
]
NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
SPEC = ["OKLO", "SMR", "NNE", "LTBR", "ASPI", "URG", "UROY", "EU"]


def tstat(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if len(x) < 2 or x.std(ddof=1) == 0:
        return float("nan")
    return x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))


def growth(r):
    return (1 + r.fillna(0)).cumprod()


def part_a(R):
    rows = []
    idx = R.index
    G = {c: growth(R[c]) for c in R.columns}
    for t, firm, pub, d0, note in EVENTS:
        i0 = idx.searchsorted(pd.Timestamp(d0))
        row = {"ticker": t, "firm": firm, "day0": str(idx[i0].date()),
               "day0_%": 100 * R[t].iloc[i0], "day0_vsURA": 100 * (R[t].iloc[i0] - R["URA"].iloc[i0]),
               "day1_%": 100 * R[t].iloc[i0 + 1]}
        for start, lab in ((i0, "d0"), (i0 + 1, "d1")):
            for h in (5, 20, 60):
                j = start + h
                if j >= len(idx):
                    row[f"{lab}+{h}_vsURA"] = np.nan
                    row[f"{lab}+{h}_vsSPY"] = np.nan
                    continue
                s = G[t].iloc[j] / G[t].iloc[start] - 1
                u = G["URA"].iloc[j] / G["URA"].iloc[start] - 1
                m = G["SPY"].iloc[j] / G["SPY"].iloc[start] - 1
                row[f"{lab}+{h}_vsURA"] = 100 * (s - u) - COST
                row[f"{lab}+{h}_vsSPY"] = 100 * (s - m) - COST
        rows.append(row)
    return pd.DataFrame(rows)


def part_b(R, names, thr, h):
    idx = R.index
    G = {c: growth(R[c]) for c in R.columns}
    calm = (R["URA"] >= -0.015) & (R["SPY"] >= -0.015)
    trades = []
    for t in names:
        if t not in R:
            continue
        sig = (R[t] <= -thr) & calm
        busy_until = -1
        for i in np.where(sig.values)[0]:
            e = i + 1  # buy the next session's close
            x = e + h
            if e <= busy_until or x >= len(idx) or np.isnan(R[t].iloc[i]):
                continue
            s = G[t].iloc[x] / G[t].iloc[e] - 1
            u = G["URA"].iloc[x] / G["URA"].iloc[e] - 1
            trades.append((idx[i], t, 100 * (s - u) - COST))
            busy_until = x
    d = pd.DataFrame(trades, columns=["date", "t", "x"])
    if d.empty:
        return None
    day = d.groupby("date")["x"].mean()
    out = {"trades": len(d), "days": len(day), "avg": day.mean(), "t": tstat(day), "won": 100 * (day > 0).mean()}
    for lab, a, b in (("2016-20", "2016-01-01", "2020-12-31"), ("2021-26", "2021-01-01", "2026-12-31")):
        s = day[(day.index >= a) & (day.index <= b)]
        out[lab] = (len(s), round(s.mean(), 2) if len(s) else np.nan, round(tstat(s), 2) if len(s) > 1 else np.nan)
    return out


def main():
    tick = sorted(set(NUC + SPEC + ["URA", "SPY"]))
    R = od.load(tick, "2016-01-01", None, "ret")
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    A = part_a(R)
    print("PART A: activist short reports (excess %, after 0.2% cost on post-event legs)")
    print(A.round(1).to_string(index=False))
    for c in [c for c in A.columns if "vs" in c and c != "day0_vsURA"]:
        print(f"  {c:14s} mean {A[c].mean():6.1f}  median {A[c].median():6.1f}  up {int((A[c] > 0).sum())}/{A[c].notna().sum()}  t {tstat(A[c]):.2f}")
    print("\nPART B: stock-specific crash (stock <= -thr, URA and SPY >= -1.5%), buy next close, excess vs URA")
    n = 0
    for uni, names in (("nuclear10", NUC), ("nuclear10+spec", NUC + SPEC)):
        for thr in (0.07, 0.10, 0.15):
            for h in (5, 20, 60):
                n += 1
                o = part_b(R, names, thr, h)
                if o:
                    print(f"  {uni:15s} <=-{int(thr*100):2d}% h{h:2d}: trades {o['trades']:4d} days {o['days']:4d} avg {o['avg']:6.2f} "
                          f"t {o['t']:5.2f} won {o['won']:4.0f}%  2016-20 {o['2016-20']}  2021-26 {o['2021-26']}")
    print(f"\nvariants: part A {len(EVENTS)} events x 12 windows (one family), part B {n}")


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------- part C (added the same run)
# The desk question behind part A: the live sharp-drop rule buys any 15%+ five-session fall. A short report produces a
# STOCK-SPECIFIC fall (sector calm). Do stock-specific sharp drops rebound worse than sector-wide ones?
# Signal: stock 5-session return <= -15% (first day of a new episode: not signalled in the previous 5 sessions).
# Split: idiosyncratic if URA's 5-session return >= -calm, else sector-wide. Entry at the signal close (d0, as the
# live rule buys near the close) or the next close (d1); hold 10 or 20 sessions; excess vs SPY (the rule's yardstick)
# after 0.2% cost; per-day averages; eras 2016-20 / 2021-26. 2 calm levels x 2 holds x 2 entries = 8 variants.
def part_c(R, names, calm, h, lag):
    idx = R.index
    G = {c: growth(R[c]) for c in R.columns}
    r5 = {c: G[c] / G[c].shift(5) - 1 for c in R.columns}
    out = {"idio": [], "broad": []}
    for t in names:
        if t not in R:
            continue
        sig = (r5[t] <= -0.15).values
        last_sig = -99
        busy = -1
        for i in np.where(sig)[0]:
            fresh = i - last_sig > 5
            last_sig = i
            e = i + lag
            x = e + h
            if not fresh or e <= busy or x >= len(idx):
                continue
            s = G[t].iloc[x] / G[t].iloc[e] - 1
            m = G["SPY"].iloc[x] / G["SPY"].iloc[e] - 1
            kind = "idio" if r5["URA"].iloc[i] >= -calm else "broad"
            out[kind].append((idx[i], 100 * (s - m) - COST))
            busy = x
    res = {}
    for k, v in out.items():
        d = pd.DataFrame(v, columns=["date", "x"]).groupby("date")["x"].mean()
        res[k] = d
    return res


def show_c(R):
    print("\nPART C: 15%+ five-session falls, stock-specific (URA calm) vs sector-wide, excess vs SPY")
    for uni, names in (("nuclear10+spec", NUC + SPEC),):
        for calm in (0.03, 0.05):
            for h in (10, 20):
                for lag in (0, 1):
                    res = part_c(R, names, calm, h, lag)
                    line = f"  calm>=-{int(calm*100)}% h{h:2d} lag{lag}:"
                    for k in ("idio", "broad"):
                        d = res[k]
                        e1 = d[d.index < "2021-01-01"]
                        e2 = d[d.index >= "2021-01-01"]
                        line += (f"  {k} n{len(d):3d} avg {d.mean():5.2f} t {tstat(d):5.2f} "
                                 f"[16-20 {e1.mean():5.2f}/{len(e1)} 21-26 {e2.mean():5.2f}/{len(e2)}]")
                    a, b = res["idio"], res["broad"]
                    diff = a.mean() - b.mean()
                    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
                    print(line + f"  diff {diff:5.2f} t {diff / se:5.2f}")


if __name__ == "__main__":
    show_c(od.load(sorted(set(NUC + SPEC + ["URA", "SPY"])), "2016-01-01", None, "ret"))
