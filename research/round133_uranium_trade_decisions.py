"""Round 133 (Decision-Makers, thread 3: political money and lobbying).

The US miners (Energy Fuels, Ur-Energy, UEC through Uranium Producers of America and their own lobbyists) and the foreign
suppliers (Cameco, which tripled its lobbying in Q3 2026 and added 'Section 232 tariffs') fight over US uranium trade
protection. Question: when Washington decides something in that fight, does the US-miner minus foreign-producer spread
move, and is anything left to trade after the news is public?

Family A, US-miner protection decisions (sign +1 = helps US miners, -1 = refuses them):
  2018-01-16 +1 Energy Fuels / Ur-Energy file the Section 232 uranium petition (press release)
  2018-07-18 +1 Commerce opens the Section 232 uranium investigation
  2019-07-12 -1 Trump declines import quotas (memo released Fri Jul 12 after the close; reaction Mon Jul 15 = day 1)
  2020-04-23 +1 Nuclear Fuel Working Group report: buy US uranium for a reserve ($150M/yr asked)
  2020-12-21 +1 Congress passes the omnibus with $75M for the uranium reserve (evening vote; day 1 = reaction)
  2025-04-15 +1 Trump orders the Section 232 critical-minerals investigation (evening EO)
  2025-11-07 +1 Uranium on the final US critical-minerals list
  2026-01-14 -1 Proclamation 11001: threat found but NO tariff, quota or floor, only negotiations (evening)
Family B, Russian enriched-uranium restrictions (helps US enrichment: LEU; tested LEU minus SPY):
  2020-10-06 Commerce extends the Russian Suspension Agreement (import limits to 2040)
  2023-12-11 House passes the Prohibiting Russian Uranium Imports Act (evening)
  2024-04-30 Senate passes it (evening)
  2024-05-13 Biden signs it
  2024-11-15 Russia restricts enriched-uranium exports to the US (Russian government decision; the mirror case)
  2026-09-18 Trump signs the Graham Sanctioning Russia and Iran Act (orders enforcement of the LEU ban; waivers kept to 2027)

Rules: official daily prices only (officialdaily, data/daily, adjusted ret). Spread = mean(UEC, UUUU, URG) minus
mean(CCJ, DNN, NXE; NXE from May 2017). Day 0 = the day the decision became public, day 1 the next session; the 2-day
sum is the reaction (not tradable). Drift = close of day 1 (surely after the news, no look-ahead) to 20 sessions later,
minus 0.4% cost (two legs, 0.2% round trip each). One number per event = clustered by day. Independent check: US miners
minus URA. Placebo: the same spread on every day. Eras 2016-20 and 2021-26 (no official prices before 2016).
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import officialdaily

US = ["UEC", "UUUU", "URG"]
FOREIGN = ["CCJ", "DNN", "NXE"]
FAM_A = [
    ("2018-01-16", +1, "232 petition filed"),
    ("2018-07-18", +1, "Commerce opens 232"),
    ("2019-07-12", -1, "Trump refuses quota"),
    ("2020-04-23", +1, "NFWG report / reserve"),
    ("2020-12-21", +1, "Omnibus funds reserve"),
    ("2025-04-15", +1, "232 critical minerals ordered"),
    ("2025-11-07", +1, "Uranium on critical list"),
    ("2026-01-14", -1, "Procl. 11001: no tariff"),
]
FAM_B = [
    ("2020-10-06", "Russian Suspension Agmt extended"),
    ("2023-12-11", "House passes Russian ban"),
    ("2024-04-30", "Senate passes Russian ban"),
    ("2024-05-13", "Russian ban signed"),
    ("2024-11-15", "Russia restricts exports to US"),
    ("2026-09-18", "Graham Act signed"),
]


def windows(x, t, cost):
    return x.iloc[t] + x.iloc[t + 1], x.iloc[t + 2:t + 22].sum() - cost


def tstat(v):
    v = np.asarray(v, float)
    return v.mean() / (v.std(ddof=1) / np.sqrt(len(v))) if len(v) > 2 else np.nan


def main():
    r = officialdaily.load(US + FOREIGN + ["URA", "LEU", "SPY"], "2016-01-01", None, "ret").sort_index()
    idx = r.index
    spread = r[US].mean(axis=1) - r[FOREIGN].mean(axis=1)
    vs_ura = r[US].mean(axis=1) - r["URA"]
    leu = r["LEU"] - r["SPY"]

    rows = []
    for d, s, name in FAM_A:
        t = idx.searchsorted(pd.Timestamp(d))
        if t + 22 > len(idx):
            continue
        two, dr = windows(spread, t, 0.004)
        two_u, dr_u = windows(vs_ura, t, 0.004)
        rows.append(dict(date=d, sign=s, event=name, react=two, drift=dr, react_ura=two_u, drift_ura=dr_u,
                         s_react=s * two, s_drift=s * dr, s_drift_ura=s * dr_u))
    a = pd.DataFrame(rows)
    pd.set_option("display.width", 220)
    show = a.copy()
    for c in show.columns[3:]:
        show[c] = (show[c] * 100).round(1)
    print("FAMILY A: US miners (UEC UUUU URG) minus foreign producers (CCJ DNN NXE), % (s_ = signed toward US miners)")
    print(show.to_string(index=False))
    yr = a["date"].str[:4].astype(int)
    for lab, m in [("all", yr > 0), ("2016-20", yr <= 2020), ("2021-26", yr >= 2021)]:
        sub = a[m]
        print(f"  {lab:8s} n={len(sub)} signed react {sub.s_react.mean()*100:+.1f}% (t {tstat(sub.s_react):.2f}, "
              f"{(sub.s_react>0).sum()}/{len(sub)} right way) | signed drift {sub.s_drift.mean()*100:+.1f}% "
              f"(t {tstat(sub.s_drift):.2f}, {(sub.s_drift>0).sum()}/{len(sub)}) | vs URA drift {sub.s_drift_ura.mean()*100:+.1f}%")
    two_any = spread + spread.shift(-1)
    dr_any = spread[::-1].rolling(20).sum()[::-1].shift(-2) - 0.004
    print(f"  placebo any day: 2-day spread {two_any.mean()*100:+.2f}% (sd {two_any.std()*100:.1f}), "
          f"20-session drift {dr_any.mean()*100:+.2f}% (sd {dr_any.std()*100:.1f})")

    rows = []
    for d, name in FAM_B:
        t = idx.searchsorted(pd.Timestamp(d))
        if t + 22 > len(idx):
            continue
        two, dr = windows(leu, t, 0.002)
        two_s, dr_s = windows(spread, t, 0.004)
        rows.append(dict(date=d, event=name, leu_react=two, leu_drift=dr, spread_react=two_s, spread_drift=dr_s))
    b = pd.DataFrame(rows)
    show = b.copy()
    for c in show.columns[2:]:
        show[c] = (show[c] * 100).round(1)
    print("\nFAMILY B: Russian enriched-uranium restrictions, LEU minus SPY and the miner spread, %")
    print(show.to_string(index=False))
    print(f"  n={len(b)} LEU react {b.leu_react.mean()*100:+.1f}% (t {tstat(b.leu_react):.2f}), "
          f"LEU drift {b.leu_drift.mean()*100:+.1f}% (t {tstat(b.leu_drift):.2f}, {(b.leu_drift>0).sum()}/{len(b)} up)")
    l2 = leu + leu.shift(-1)
    ld = leu[::-1].rolling(20).sum()[::-1].shift(-2) - 0.002
    print(f"  placebo LEU any day: 2-day {l2.mean()*100:+.2f}% (sd {l2.std()*100:.1f}), drift {ld.mean()*100:+.2f}% "
          f"(sd {ld.std()*100:.1f})")
    return a, b


if __name__ == "__main__":
    main()
