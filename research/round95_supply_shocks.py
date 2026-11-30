"""Explorer, beat global_supply (2026-11-30): do uranium miners keep running after a SUPPLY-CUT headline
(Kazatomprom guidance cuts, Cameco mine suspensions, Niger/Kazakhstan upheaval)?

Event day d = first US session the news was public (dates from WNN, Cameco, Reuters/Kitco, Motley Fool, Engineering
News; see EVENTS). House timing: decide after the close of d, enter at the close of d+1 (so after-hours news on d is
already priced in by then), hold H sessions, minus 0.2% round-trip, vs SPY. One number per event (equal-weight miner
basket). Control: every other day the same basket rose as much on d / d+1 (generic surge days, non-overlapping).
Usage: python3 research/round95_supply_shocks.py [prices.pkl]   (prices from yfinance if no pickle given)
"""
import sys
import numpy as np
import pandas as pd

MINERS = ["CCJ", "DNN", "UEC", "UUUU", "NXE", "URG"]
EVENTS = [  # (date, label, source confidence)
    ("2017-01-10", "Kazatomprom cuts 2017 output 10%", "WNN Jan 10 2017"),
    ("2017-11-08", "Cameco suspends McArthur River/Key Lake 10 months", "Cameco release Nov 8 2017"),
    ("2017-12-04", "Kazatomprom 20% cut for 3 years", "Engineering News Dec 4 2017"),
    ("2018-07-25", "Cameco extends McArthur suspension indefinitely (Q2 results)", "Cameco Q2 2018 (date from memory, check)"),
    ("2020-03-23", "Cigar Lake to care and maintenance (COVID)", "WNN Mar 24 2020"),
    ("2020-04-07", "Kazatomprom cuts operations for 3 months (COVID)", "WNN Apr 2020 (date from memory)"),
    ("2020-12-14", "Cigar Lake suspended again (COVID)", "AMF filing dated Dec 14 2020"),
    ("2022-01-05", "Kazakhstan unrest (state of emergency)", "date from memory"),
    ("2023-07-26", "Niger coup", "date from memory"),
    ("2024-02-01", "Kazatomprom cuts 2024 guidance 12-14%", "Reuters/Kitco Feb 2 2024"),
    ("2024-06-20", "Niger revokes Orano's Imouraren permit", "WNN (date from memory)"),
    ("2024-08-23", "Kazatomprom cuts 2025 target 17%", "Motley Fool Aug 23 2024"),
    ("2024-12-04", "Orano loses operational control of SOMAIR (Niger)", "date from memory"),
    ("2025-08-22", "Kazatomprom cuts 2026 nominal output ~10%", "WNN Aug 22 2025"),
    ("2026-06-30", "Cigar Lake suspended (McClean Lake acid plant)", "BusinessWire Jun 30 2026 / WNN Jul 2 2026"),
]
HS = (5, 10, 20)
COST = 0.2


def main():
    if len(sys.argv) > 1:
        px = pd.read_pickle(sys.argv[1])["Close"]
    else:
        import yfinance as yf
        px = yf.download(MINERS + ["SPY"], start="2007-01-01", auto_adjust=True, progress=False)["Close"]
    px = px[MINERS + ["SPY"]].dropna(subset=["SPY"])
    r = px.pct_change(fill_method=None) * 100
    bask = r[MINERS].mean(axis=1, skipna=True)
    idx = px.index

    def fwd(i, h):  # basket minus SPY, close of i -> close of i+h, %
        if i + h >= len(idx):
            return np.nan
        b = (px[MINERS].iloc[i + h] / px[MINERS].iloc[i] - 1).mean() * 100
        s = (px["SPY"].iloc[i + h] / px["SPY"].iloc[i] - 1) * 100
        return b - s - COST

    rows = []
    for d, lab, src in EVENTS:
        i = idx.searchsorted(pd.Timestamp(d))
        row = {"date": str(idx[i].date()), "event": lab, "d0": bask.iloc[i], "d1": bask.iloc[i + 1],
               "spy_d0": r["SPY"].iloc[i]}
        for h in HS:
            row[f"x{h}"] = fwd(i + 1, h)  # house entry: close of d+1
            row[f"e{h}"] = fwd(i, h)      # optimistic entry: close of d (only if news was out before the close)
        rows.append(row)
    ev = pd.DataFrame(rows)
    pd.set_option("display.width", 220)
    print(ev.round(1).to_string(index=False))

    def stats(x):
        x = pd.Series(x).dropna()
        t = x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 else np.nan
        return f"n {len(x):3d} mean {x.mean():+6.1f}% median {x.median():+6.1f}% up {100 * (x > 0).mean():3.0f}% t {t:+.2f}"

    print("\nSUPPLY EVENTS (entry close d+1, vs SPY, after cost)")
    for h in HS:
        print(f"  {h:2d}d  all   {stats(ev[f'x{h}'])}")
        for era, a, b in (("08-18", "2008", "2018-12-31"), ("19-26", "2019", "2099")):
            m = (ev.date >= a) & (ev.date <= b)
            print(f"       {era} {stats(ev.loc[m, f'x{h}'])}")
    print("  entry at close of d (only fair if news came before the close):")
    for h in HS:
        print(f"  {h:2d}d        {stats(ev[f'e{h}'])}")

    # control: generic surge days -- 2-day basket move (d0+d1) at least as big as the event median, non-overlapping
    two = bask + bask.shift(-1)
    thr = (ev.d0 + ev.d1).median()
    print(f"\nCONTROL: any day with 2-day miner-basket move >= {thr:.1f}% (median of the events), 2010-2026, non-overlapping 20d")
    evd = set(ev.date)
    for h in HS:
        out, last = [], -999
        for i in range(len(idx) - 25):
            if idx[i].year < 2010 or str(idx[i].date()) in evd:
                continue
            if two.iloc[i] >= thr and i - last > 20:
                out.append(fwd(i + 1, h)); last = i
        print(f"  {h:2d}d  {stats(out)}")
    # all days baseline
    base = [fwd(i, 20) for i in range(idx.searchsorted(pd.Timestamp('2010-01-01')), len(idx) - 21, 20)]
    print(f"  baseline any 20d (2010-26, non-overlapping): {stats(base)}")


if __name__ == "__main__":
    main()
