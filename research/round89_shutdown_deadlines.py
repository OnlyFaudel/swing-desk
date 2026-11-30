"""Round 89 (Creator, thread 2, 2026-11-30): federal funding deadlines and shutdowns vs our stocks.

Question: the current CR runs out Fri Dec 11 2026 (lapse from 12:01 am Dec 12). Do our names move around funding
deadlines, and differently when a shutdown actually starts? The NRC stops routine licensing/hearings in a lapse once
carryover runs out (2025 lapse plan: 1,837 of 2,665 staff furloughed), so the reactor/fuel names are the ones exposed.

Events (public calendar dates, known in advance, so no look-ahead in the PRE window; the outcome (shutdown or not) is
only known at the deadline, so POST windows start the first session after the deadline):
  shutdowns: 2013-10-01, 2018-01-20, 2018-12-22, 2025-10-01 (the Feb 9 2018 few-hour lapse is counted as averted)
  averted (deadline met within ~2 days of lapse): see AVERTED.
Measured: equal-weight basket minus SPY, PRE = 10 sessions up to the last session before the lapse, POST = sessions
1-10 and 1-20 after it. Baseline = every 10/20-session window in the same years. Costs are irrelevant (no trade rule
is proposed; context only). Eras 2008-18 vs 2019-26.

Run: python3 research/round89_shutdown_deadlines.py   (needs yfinance; writes research/round89_shutdown_deadlines.json)
"""
import json
import os

import numpy as np
import pandas as pd
import yfinance as yf

ROOT = os.path.dirname(os.path.abspath(__file__))
SHUTDOWNS = ["2013-10-01", "2018-01-20", "2018-12-22", "2025-10-01"]
AVERTED = ["2011-04-08", "2011-09-30", "2011-12-16", "2015-09-30", "2015-12-11", "2017-04-28", "2017-12-08",
           "2017-12-22", "2018-02-09", "2018-03-23", "2019-11-21", "2019-12-20", "2020-12-11", "2021-09-30",
           "2021-12-03", "2022-02-18", "2022-03-11", "2022-09-30", "2022-12-16", "2023-09-30", "2023-11-17",
           "2024-01-19", "2024-03-08", "2024-12-20", "2025-03-14"]
BASKETS = {"fuel_reactor": ["CCJ", "UEC", "DNN", "UUUU", "LEU", "BWXT", "NLR", "OKLO", "SMR", "NNE"],
           "power": ["EXC", "VST", "CEG", "TLN", "NRG"]}


def load():
    tick = sorted({t for v in BASKETS.values() for t in v} | {"SPY"})
    px = yf.download(tick, start="2010-01-01", end="2026-11-30", auto_adjust=True, progress=False)["Close"]
    return px.dropna(how="all")


def window(rets, i0, i1):
    """compound return over rows i0..i1 inclusive, per column, then basket mean of available names"""
    seg = rets.iloc[i0:i1 + 1]
    ok = seg.notna().all()
    comp = (1 + seg.loc[:, ok]).prod() - 1
    return comp


def main():
    px = load()
    rets = px.pct_change()
    idx = px.index
    out = {"events": [], "summary": {}}
    for kind, dates in (("shutdown", SHUTDOWNS), ("averted", AVERTED)):
        for d in dates:
            d = pd.Timestamp(d)
            # last session strictly before the lapse moment (12:01 am on date d)
            last = idx[idx < d][-1]
            il = idx.get_loc(last)
            row = {"date": str(d.date()), "kind": kind, "era": "2008-18" if d.year <= 2018 else "2019-26"}
            for b, names in BASKETS.items():
                for lab, (a, z) in {"pre10": (il - 9, il), "post10": (il + 1, il + 10), "post20": (il + 1, il + 20)}.items():
                    if z >= len(idx):
                        continue
                    c = window(rets, a, z)
                    names_ok = [n for n in names if n in c.index]
                    if not names_ok:
                        continue
                    row[f"{b}_{lab}"] = round(float(c[names_ok].mean() - c["SPY"]) * 100, 2)
                    row[f"{b}_n"] = len(names_ok)
            out["events"].append(row)
    ev = pd.DataFrame(out["events"])
    # baseline: all 10/20-session windows (non-overlapping start every 5 sessions) 2011-2026
    base = {}
    for b, names in BASKETS.items():
        for lab, L in (("pre10", 10), ("post10", 10), ("post20", 20)):
            vals = []
            for s in range(300, len(idx) - L, 5):
                c = window(rets, s, s + L - 1)
                n = [x for x in names if x in c.index]
                if n:
                    vals.append(float(c[n].mean() - c["SPY"]) * 100)
            base[f"{b}_{lab}"] = {"mean": round(np.mean(vals), 2), "median": round(np.median(vals), 2),
                                  "sd": round(np.std(vals), 2)}
    out["baseline"] = base
    for kind in ("shutdown", "averted"):
        for era in ("all", "2008-18", "2019-26"):
            sub = ev[ev.kind == kind] if era == "all" else ev[(ev.kind == kind) & (ev.era == era)]
            s = {"n": int(len(sub))}
            for col in [c for c in ev.columns if c.endswith(("pre10", "post10", "post20"))]:
                v = sub[col].dropna()
                if len(v):
                    s[col] = {"mean": round(v.mean(), 2), "median": round(v.median(), 2),
                              "up_share": round(float((v > 0).mean()), 2),
                              "t": round(float(v.mean() / (v.std(ddof=1) / np.sqrt(len(v)))), 2) if len(v) > 2 else None}
            out["summary"][f"{kind}_{era}"] = s
    with open(os.path.join(ROOT, "round89_shutdown_deadlines.json"), "w") as f:
        json.dump(out, f, indent=1)
    pd.set_option("display.width", 200)
    print(ev.to_string())
    print(json.dumps(out["summary"], indent=1))
    print(json.dumps(base, indent=1))


if __name__ == "__main__":
    main()
