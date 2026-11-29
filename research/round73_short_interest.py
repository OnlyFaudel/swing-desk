"""Round 73 (Explorer, short-interest beat): does FINRA short interest predict our stocks?

Data: FINRA consolidated short interest (official API, api.finra.org, dataset otcMarket/consolidatedShortInterest),
twice-monthly settlement dates, available from 2017-12-29 only -> this test covers 2018-2026 (ONE house era; split into
2018-21 and 2022-26 halves). Anything it finds can only go to the practice book.

No look-ahead: FINRA publishes short interest about 7 business days after the settlement date (after the close). We treat
the report as known at the close of settlement + 8 sessions and buy at the NEXT session's close (the lab's LAG=1), hold
10 or 20 sessions, measure return minus SPY over the same days, 0.2% round-trip cost. Trades on the same report date move
together, so they are averaged per report date first (t-stat over report dates).

Run: python3 research/round73_short_interest.py   (needs /tmp/si/all.json from the fetch below and /tmp/sz/daily_max.pkl
from research/round64_data.py)
"""
import json, os, subprocess, sys
import numpy as np
import pandas as pd

SI_FILE = "/tmp/si/all.json"
NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
SPEC = ["OKLO", "SMR", "NNE", "LTBR", "ASPI", "URG"]
OTHER = ["GEV", "NRG", "VRT", "MP", "PCG", "EXC", "POWL", "MOD", "PWR", "ETN", "EQT", "AR", "RRC", "LNG", "FLR", "KBR",
         "HII", "CW", "TECK", "FCX", "SCCO"]
ALL = NUC + SPEC + OTHER
COST = 0.2
PUB_LAG = 8   # sessions from settlement to the report being public
LAG = 1       # buy at the next session's close


def fetch():
    os.makedirs(os.path.dirname(SI_FILE), exist_ok=True)
    res = {}
    for t in ALL:
        body = json.dumps({"limit": 5000, "compareFilters": [{"compareType": "EQUAL", "fieldName": "symbolCode", "fieldValue": t}]})
        r = subprocess.run(["curl", "-s", "-m", "90", "-X", "POST",
                            "https://api.finra.org/data/group/otcMarket/name/consolidatedShortInterest",
                            "-H", "Content-Type: application/json", "-H", "Accept: application/json", "-d", body],
                           capture_output=True, text=True)
        res[t] = json.loads(r.stdout) if r.stdout.startswith("[") else []
    json.dump(res, open(SI_FILE, "w"))


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 and x.std() > 0 else np.nan


def main():
    if not os.path.exists(SI_FILE):
        fetch()
    si = json.load(open(SI_FILE))
    px = pd.read_pickle("/tmp/sz/daily_max.pkl")["Close"]
    spy = px["SPY"].dropna()
    idx = spy.index
    rows = []
    for t in ALL:
        if t not in px or not si.get(t):
            continue
        c = px[t].reindex(idx)
        L = sorted(si[t], key=lambda x: x["settlementDate"])
        q = pd.Series({pd.Timestamp(x["settlementDate"]): x["currentShortPositionQuantity"] for x in L}).astype(float)
        dtc = pd.Series({pd.Timestamp(x["settlementDate"]): x["daysToCoverQuantity"] for x in L}).astype(float)
        for k in range(len(q)):
            sd = q.index[k]
            pos = idx.searchsorted(sd)
            if pos >= len(idx):
                continue
            e = pos + PUB_LAG + LAG
            for h in (10, 20):
                if e + h >= len(idx):
                    continue
                c0, c1 = c.iloc[e], c.iloc[e + h]
                if not (np.isfinite(c0) and np.isfinite(c1)):
                    continue
                r = (c1 / c0 - 1) * 100 - (spy.iloc[e + h] / spy.iloc[e] - 1) * 100 - COST
                prev = q.iloc[max(0, k - 24):k]
                rows.append(dict(t=t, sd=sd, h=h, r=r, dtc=dtc.iloc[k],
                                 chg=(q.iloc[k] / q.iloc[k - 1] - 1) * 100 if k >= 1 and q.iloc[k - 1] > 0 else np.nan,
                                 chg3=(q.iloc[k] / q.iloc[k - 3] - 1) * 100 if k >= 3 and q.iloc[k - 3] > 0 else np.nan,
                                 hi1y=bool(len(prev) >= 12 and q.iloc[k] > prev.max()),
                                 ret20=(c.iloc[pos + PUB_LAG] / c.iloc[pos + PUB_LAG - 20] - 1) * 100 if pos + PUB_LAG >= 20 else np.nan,
                                 grp="nuc" if t in NUC else "spec" if t in SPEC else "other"))
    df = pd.DataFrame(rows)
    # cross-sectional rank of DTC within each report date
    df["dtc_rank"] = df.groupby(["sd", "h"])["dtc"].rank(pct=True)
    tests = {
        "all reports (base rate)": lambda d: d.index == d.index,
        "days to cover >= 7": lambda d: d.dtc >= 7,
        "days to cover top 20% of our list": lambda d: d.dtc_rank >= 0.8,
        "days to cover bottom 20%": lambda d: d.dtc_rank <= 0.2,
        "shorts up 20%+ in one report": lambda d: d.chg >= 20,
        "shorts up 40%+ over 3 reports (6 wks)": lambda d: d.chg3 >= 40,
        "shorts down 20%+ in one report (covering)": lambda d: d.chg <= -20,
        "shorts at a 1-year high": lambda d: d.hi1y,
        "shorts at 1-yr high AND stock up 20%+ in 20d (squeeze set-up)": lambda d: d.hi1y & (d.ret20 >= 20),
        "DTC >= 5 AND stock down 20%+ in 20d (crowded short on a faller)": lambda d: (d.dtc >= 5) & (d.ret20 <= -20),
        "shorts up 20%+ AND stock down 15%+ in 20d": lambda d: (d.chg >= 20) & (d.ret20 <= -15),
    }
    out = []
    for h in (10, 20):
        d0 = df[df.h == h]
        for name, f in tests.items():
            for grp in ("all", "nuc+spec"):
                d = d0 if grp == "all" else d0[d0.grp != "other"]
                s = d[f(d)]
                if len(s) < 10:
                    continue
                per = s.groupby("sd").r.mean()
                h1, h2 = per[per.index < "2022-01-01"], per[per.index >= "2022-01-01"]
                out.append(dict(test=name, grp=grp, h=h, n=len(s), dates=len(per), mean=per.mean(), t=tstat(per),
                                m_18_21=h1.mean(), t_18_21=tstat(h1), m_22_26=h2.mean(), t_22_26=tstat(h2),
                                hit=(s.r > 0).mean()))
    res = pd.DataFrame(out)
    pd.set_option("display.width", 250)
    print(res.round(2).to_string(index=False))
    print("\nvariants tried:", len(res))
    return df, res


if __name__ == "__main__":
    main()
