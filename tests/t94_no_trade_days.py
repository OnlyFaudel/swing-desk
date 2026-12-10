"""Days a stock didn't trade (volume 0) are left out of load(), like days before a listing (Improver, Dec 9 2026).

TLN's file held a stale $14 close at volume 0 on 1,902 days (private Dec 2016-July 2024): every history test read them
as 0% returns. Outside series (^VIX, yields, EIA spot prices) carry volume 0 by design and must stay. volume itself
still shows the 0. After more than DARK_MAX (5) no-trade sessions the next return is chained to a stale price (EXE's new
shares after Chesapeake's bankruptcy: +279% on 2021-02-10), so it is left out too. Fails on the old load()."""
import os, sys, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
import pandas as pd, numpy as np
import officialdaily as O

tmp = tempfile.mkdtemp()
O.OUT = os.path.join(tmp, "data", "daily")
rows = []
for i, d in enumerate(["2025-03-03", "2025-03-04", "2025-03-05", "2025-03-06"]):
    stale = i in (1, 2)  # AAA didn't trade on the 4th and 5th
    rows.append({"t": "AAA", "date": d, "open": 14.0 if stale else 10 + i, "high": 14.0 if stale else 11 + i,
                 "low": 14.0 if stale else 9 + i, "close": 14.0 if stale else 10 + i, "volume": 0 if stale else 500,
                 "ret": 0.0 if stale else (0.30 if i == 3 else 0.01), "ron": 0.0 if stale else 0.0})
    rows.append({"t": "BBB", "date": d, "open": 50, "high": 51, "low": 49, "close": 50 + i, "volume": 900,
                 "ret": 0.02, "ron": 0.0})
    rows.append({"t": "^VIX", "date": d, "open": np.nan, "high": np.nan, "low": np.nan, "close": 20 + i, "volume": 0,
                 "ret": 0.05, "ron": np.nan})
# CCC goes dark for 7 sessions (more than DARK_MAX = 5), then its new shares come back chained to the stale price
for i, d in enumerate(pd.bdate_range("2025-03-03", "2025-03-13").strftime("%Y-%m-%d")):
    dark = 1 <= i <= 7
    rows.append({"t": "CCC", "date": d, "open": 5.0, "high": 5.0, "low": 5.0, "close": 5.0 if dark or i == 0 else 19.0,
                 "volume": 0 if dark else 700, "ret": 2.8 if i == 8 else 0.0, "ron": 2.7 if i == 8 else 0.0})
O._write(2025, 3, pd.DataFrame(rows)[O.COLS])

ret = O.load(None, "2025-03-01", "2025-03-31", "ret")
close = O.load(None, "2025-03-01", "2025-03-31", "close")
vol = O.load(None, "2025-03-01", "2025-03-31", "volume")
day = O.load(None, "2025-03-01", "2025-03-31", "day")
ok = True
def check(name, cond):
    global ok
    print(("ok   " if cond else "FAIL ") + name)
    ok = ok and bool(cond)

check("AAA's no-trade days have no return", ret["AAA"].loc["2025-03-04":"2025-03-05"].isna().all())
check("AAA's no-trade days have no close", close["AAA"].loc["2025-03-04":"2025-03-05"].isna().all())
check("AAA's no-trade days have no open-to-close return", day["AAA"].loc["2025-03-04":"2025-03-05"].isna().all())
check("AAA's traded days stay, the day after carries the move", ret["AAA"].notna().sum() == 2 and abs(ret.at[pd.Timestamp("2025-03-06"), "AAA"] - 0.30) < 1e-9)
check("volume still shows the 0", (vol["AAA"].loc["2025-03-04":"2025-03-05"] == 0).all())
check("other stocks keep every day", ret["BBB"].notna().sum() == 4)
check("outside series (volume 0 by design) keep every day", close["^VIX"].notna().sum() == 4 and ret["^VIX"].notna().sum() == 4)
check("after more than DARK_MAX dark sessions the first return is no move", O.DARK_MAX == 5 and pd.isna(ret["CCC"].get(pd.Timestamp("2025-03-13"))) and pd.isna(day["CCC"].get(pd.Timestamp("2025-03-13"))) and close.at[pd.Timestamp("2025-03-13"), "CCC"] == 19.0)
print("ALL PASSED" if ok else "FAILED")
sys.exit(0 if ok else 1)
