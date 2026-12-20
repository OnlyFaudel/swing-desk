"""Round 180 (Explorer, world_fleet beat run 1, Dec 20 2026): do China's State Council batch approvals of new reactors
move our uranium names?

Events (State Council meeting dates, World Nuclear News / Caixin / Power Magazine / Bloomberg, fetched Dec 20 2026):
Sep 2 2020 (4 units), Apr 20 2022 (6), Sep 14 2022 (4), Jul 31 2023 (6), Dec 29 2023 (4), Aug 19 2024 (11),
Apr 27 2025 (10, a Sunday), Jul 31 2026 (8). 2016-19 approvals (the 2019 restart batch) not dated here: 2016-20 half
holds 1 event, so this is a 2021-26 result only.
Day 0 = first US session on/after the meeting date (Beijing announces during its day = before the US open). Reads
official daily adjusted returns (officialdaily.load 'ret'); no outside series, so load() is fine.
Measures: excess vs SPY of CCJ, NXE, UEC, DNN, URA, LEU on day -1, day 0 and days +1..+5; luck bar = the same window
on every other session 2020-26 (percentile of the event mean among all sessions).
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import pandas as pd
import officialdaily

EVENTS = ["2020-09-02", "2022-04-20", "2022-09-14", "2023-07-31", "2023-12-29", "2024-08-19", "2025-04-27", "2026-07-31"]
NAMES = ["CCJ", "NXE", "UEC", "DNN", "URA", "LEU"]

r = officialdaily.load(NAMES + ["SPY"], "2020-01-01", "2026-12-19", "ret").dropna(how="all")
ex = r[NAMES].sub(r["SPY"], axis=0)
basket = ex[["CCJ", "NXE", "UEC", "DNN"]].mean(axis=1)
idx = r.index


def win(series, i, a, b):
    if i + a < 0 or i + b >= len(series):
        return np.nan
    return float((1 + series.iloc[i + a:i + b + 1]).prod() - 1)


rows = []
for e in EVENTS:
    i = int(idx.searchsorted(pd.Timestamp(e)))
    row = {"event": e, "day0": idx[i].date().isoformat()}
    for nm, s in [("basket", basket), ("URA", ex["URA"]), ("CCJ", ex["CCJ"]), ("LEU", ex["LEU"])]:
        row[nm + "_d-1"] = win(s, i, -1, -1)
        row[nm + "_d0"] = win(s, i, 0, 0)
        row[nm + "_d1_5"] = win(s, i, 1, 5)
    rows.append(row)
t = pd.DataFrame(rows).set_index("event")
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 20)
print((t.drop(columns="day0") * 100).round(2))
print("\nmeans %:")
print((t.drop(columns="day0").mean() * 100).round(2))

# luck bar: same windows on every session
ev_pos = [int(idx.searchsorted(pd.Timestamp(e))) for e in EVENTS]
for nm, s in [("basket", basket), ("URA", ex["URA"])]:
    for a, b, lab in [(0, 0, "d0"), (1, 5, "d1_5"), (0, 5, "d0_5")]:
        allw = np.array([win(s, i, a, b) for i in range(5, len(s) - 6)])
        allw = allw[~np.isnan(allw)]
        evm = np.nanmean([win(s, i, a, b) for i in ev_pos])
        # random 8-event draws: share whose mean beats the event mean
        rng = np.random.default_rng(180)
        draws = rng.choice(allw, size=(20000, len(EVENTS))).mean(axis=1)
        print(f"{nm} {lab}: events mean {evm*100:+.2f}%  all-session mean {allw.mean()*100:+.2f}% sd {allw.std()*100:.2f}%"
              f"  share of random 8-day draws >= events: {(draws >= evm).mean():.2f}")
