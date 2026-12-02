"""Round 128 (Explorer, NEW beat reactor_orders, 2026-12-02): foreign reactor-vendor decisions and our vendor-linked names.

Question: when a government picks (or drops) a reactor vendor we are exposed to, does the stock move, and does the
move keep going (something to buy/sell a day later) or is it priced on the headline?
  Exposure: CCJ owns 49% of Westinghouse (deal announced 2022-10-11, closed 2023-11-07), BWXT makes AP1000
  components; SMR = NuScale. Abnormal = stock ret minus URA ret (the theme), official Alpaca daily (data/daily).
  Windows: headline = close d-1 -> close d+1 (2 days, timing of releases is not always known),
           drift   = close d+1 -> close d+20 (enter the day after the headline window; 0.2% round trip).
  One number per event; t-stats are on n of 3-6 and only descriptive. Eras: all events are 2022-26 (Westinghouse
  ownership and NuScale's listing both start in 2022), so the house two-era test cannot be run: anecdote only.
Dates (sources in the desk fact): Poland picks Westinghouse 2022-10-28 (US DOE / Polish PM, Fri);
  Czechs pick KHNP over EDF 2024-07-17 (Westinghouse already out, appealed); Westinghouse-KHNP global IP settlement
  2025-01-16; US government $80B Westinghouse partnership 2025-10-28 (domestic, shown separately);
  US-Slovakia intergovernmental agreement for a Westinghouse unit 2026-01-16 (Fri, signed in Florida, after close
  -> 2-day window covers Tue Jan 20); Poland PEJ letter of intent for long-lead items 2026-11-19 (2026-11-20 ENR);
  Romania: US support for NuScale Doicesti 2023-05-20 (Sat G7 -> Mon 2023-05-22); Doicesti FID 2026-02-13.
Variants: 2 windows x 3 stocks x (win/loss/all) looked at = 6 reported numbers, counted as 6 in trials_inbox.
"""
import os, sys, math
import numpy as np
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import officialdaily

EVENTS = [  # (date, stock(s), sign, label)
 ("2022-10-28", ["CCJ", "BWXT"], +1, "Poland picks Westinghouse AP1000"),
 ("2024-07-17", ["CCJ", "BWXT"], -1, "Czechs pick KHNP (Westinghouse out)"),
 ("2025-01-16", ["CCJ", "BWXT"], +1, "Westinghouse-KHNP IP settlement"),
 ("2025-10-28", ["CCJ", "BWXT"], +1, "US gov $80B Westinghouse deal (domestic)"),
 ("2026-01-16", ["CCJ", "BWXT"], +1, "US-Slovakia IGA for Westinghouse unit"),
 ("2026-11-19", ["CCJ", "BWXT"], +1, "Poland LOI long-lead components"),
 ("2023-05-22", ["SMR"], +1, "US backs NuScale Romania (G7)"),
 ("2026-02-13", ["SMR"], +1, "Romania FID for 6 NuScale modules"),
]
COST = 0.002


def main():
    tick = sorted({t for e in EVENTS for t in e[1]} | {"URA", "SPY"})
    r = officialdaily.load(tick, "2022-01-01", None, "ret").fillna(0.0)
    days = r.index
    ab = r.sub(r["URA"], axis=0)
    rows = []
    for d, names, sign, label in EVENTS:
        i = days.searchsorted(pd.Timestamp(d))
        for t in names:
            head = ab[t].iloc[i:i + 2].sum() if i + 1 < len(days) else np.nan
            raw = r[t].iloc[i:i + 2].sum() if i + 1 < len(days) else np.nan
            drift = ab[t].iloc[i + 2:i + 21].sum() - COST if i + 20 < len(days) else np.nan
            rows.append(dict(date=str(days[i].date()), stock=t, sign=sign, event=label,
                             raw_2d=round(raw * 100, 1), head_vs_ura=round(head * 100, 1),
                             drift20_vs_ura=None if np.isnan(drift) else round(drift * 100, 1)))
    df = pd.DataFrame(rows)
    pd.set_option("display.width", 200)
    print(df.to_string(index=False))
    for lab, sub in [("CCJ foreign wins", df[(df.stock == "CCJ") & (df.sign > 0) & ~df.event.str.contains("domestic")]),
                     ("BWXT foreign wins", df[(df.stock == "BWXT") & (df.sign > 0) & ~df.event.str.contains("domestic")]),
                     ("SMR wins", df[df.stock == "SMR"])]:
        for col in ["head_vs_ura", "drift20_vs_ura"]:
            x = sub[col].dropna().astype(float)
            t = x.mean() / (x.std(ddof=1) / math.sqrt(len(x))) if len(x) > 1 and x.std(ddof=1) > 0 else float("nan")
            print(f"{lab:18s} {col:15s} n {len(x)} mean {x.mean():+.1f}% t {t:+.1f}")
    # ordinary-day scale for comparison
    for t in ["CCJ", "BWXT", "SMR"]:
        s = ab[t].rolling(2).sum().abs()
        print(t, "median |2-day vs URA| 2022-26:", round(s.median() * 100, 1), "%")


if __name__ == "__main__":
    main()
