"""Round 124 (Decision-Makers, thread 2: regulators and dockets).
Do state decisions that keep nuclear plants paid (ZEC/CMC laws, state commission votes, court rulings upholding them)
move the plant owners, and does the move last?

Owners: EXC (owned the Illinois/New York/NJ-share nuclear fleet until the Feb 1 2022 spin), CEG (after), PEG (Salem/Hope
Creek operator). Benchmark XLU (and SPY as the independent check). Official daily prices only (officialdaily, data/daily).
Day 0 = the day the decision was public (votes during the session; bill passages often in the evening, so day 0 and
day 1 are shown and the 2-day sum is the reaction). Drift = close of day 1 (certainly after the news, no look-ahead) to
20 sessions later, minus 0.2% round-trip cost. One number per event (average of that event's owners) = clustered by day.
Placebo: the same owners on every other day of the same period (2-day and drift), so the event average is compared with
what any day gives.

Events (dates checked against official or press sources in the 2026-12-02 Decision-Makers run):
  2016-08-01 NY PSC adopts the Clean Energy Standard with ZECs (Ginna, Nine Mile, FitzPatrick)            EXC
  2016-12-01 Illinois General Assembly passes the Future Energy Jobs Act (Clinton, Quad Cities ZECs)        EXC
  2018-05-23 NJ Gov. Murphy signs the ZEC law (S2313)                                                    PEG, EXC
  2018-09-13 7th Circuit upholds the Illinois ZEC (EPSA v. Star)                                         EXC
  2018-09-27 2nd Circuit upholds the New York ZEC (Coalition for Competitive Electricity v. Zibelman)    EXC
  2019-04-15 Supreme Court denies certiorari in both ZEC cases                                           EXC
  2019-04-18 NJ BPU awards ZECs to Salem 1-2 and Hope Creek (first round)                                PEG, EXC
  2021-04-27 NJ BPU extends ZECs (second round, through May 2025)                                        PEG, EXC
  2021-09-13 Illinois Senate passes CEJA (carbon mitigation credits for Byron, Dresden, Braidwood), signed Sep 15  EXC
  2026-01-22 NY PSC extends ZECs through 2049 ('ZEC 2.0')                                               CEG
  2026-06-11 NY PSC approves the ZEC 2.0 implementation plan                                            CEG
Prices before 2016 have no official source yet, so the test covers 2016-20 and 2021-26 only.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import numpy as np, pandas as pd
import officialdaily

COST = 0.002
EVENTS = [
    ("2016-08-01", "NY PSC CES/ZEC adopted", ["EXC"]),
    ("2016-12-01", "IL FEJA passes", ["EXC"]),
    ("2018-05-23", "NJ ZEC law signed", ["PEG", "EXC"]),
    ("2018-09-13", "7th Cir upholds IL ZEC", ["EXC"]),
    ("2018-09-27", "2nd Cir upholds NY ZEC", ["EXC"]),
    ("2019-04-15", "SCOTUS denies cert (ZEC)", ["EXC"]),
    ("2019-04-18", "NJ BPU ZEC round 1", ["PEG", "EXC"]),
    ("2021-04-27", "NJ BPU ZEC round 2", ["PEG", "EXC"]),
    ("2021-09-13", "IL Senate passes CEJA", ["EXC"]),
    ("2026-01-22", "NY PSC ZEC 2.0 through 2049", ["CEG"]),
    ("2026-06-11", "NY PSC ZEC 2.0 plan", ["CEG"]),
]


def main():
    r = officialdaily.load(["EXC", "PEG", "CEG", "XLU", "SPY"], "2016-01-01", None, "ret").sort_index()
    idx = r.index
    rows = []
    for d, name, owners in EVENTS:
        t = idx.searchsorted(pd.Timestamp(d))
        if t + 21 >= len(idx):
            continue
        res = {"date": d, "event": name}
        for b in ["XLU", "SPY"]:
            ex = r[owners].sub(r[b], axis=0)
            day0 = ex.iloc[t].mean()
            day1 = ex.iloc[t + 1].mean()
            drift = ex.iloc[t + 2:t + 22].sum().mean() - COST
            res[f"d0_{b}"], res[f"d1_{b}"], res[f"two_{b}"], res[f"drift_{b}"] = day0, day1, day0 + day1, drift
        rows.append(res)
    ev = pd.DataFrame(rows)
    pd.set_option("display.width", 200)
    fmt = ev.copy()
    for c in fmt.columns[2:]:
        fmt[c] = (fmt[c] * 100).round(1)
    print(fmt.to_string(index=False))

    def summ(df, label):
        out = {"n": len(df)}
        for c in ["two_XLU", "drift_XLU", "two_SPY", "drift_SPY"]:
            x = df[c].values
            sd = x.std(ddof=1) if len(x) > 1 else np.nan
            out[c] = (round(x.mean() * 100, 2), round(x.mean() / (sd / np.sqrt(len(x))), 2) if len(x) > 1 else None,
                      int((x > 0).sum()))
        print(label, out)
        return out

    yr = ev["date"].str[:4].astype(int)
    summary = {"all": summ(ev, "ALL (mean %, t, #positive):"),
               "2016_20": summ(ev[yr <= 2020], "2016-20:"),
               "2021_26": summ(ev[yr >= 2021], "2021-26:")}

    # placebo: every day for the same owner sets, excluding +-5 sessions around events
    ex_x = r[["EXC", "PEG"]].mean(axis=1) - r["XLU"]
    ex_x = ex_x.loc[:"2022-01-31"]
    two = ex_x + ex_x.shift(-1)
    drift = ex_x[::-1].rolling(20).sum()[::-1].shift(-2) - COST
    print("placebo EXC/PEG vs XLU 2016-Jan 2022: any-day 2-day %.2f%%, 20-session drift %.2f%%"
          % (two.mean() * 100, drift.mean() * 100))
    c = (r["CEG"] - r["XLU"]).dropna()
    print("placebo CEG vs XLU 2022-26: any-day 2-day %.2f%%, drift %.2f%%"
          % ((c + c.shift(-1)).mean() * 100, (c[::-1].rolling(20).sum()[::-1].shift(-2) - COST).mean() * 100))
    return ev, summary


if __name__ == "__main__":
    main()
