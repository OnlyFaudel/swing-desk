"""Round 130: the history check for the cycle-bottom thesis (research/thesis/cycle_bottom_thesis.md).

Question: when a uranium stock or fund first fell to half its 2-year high, how often did it get back to 75% of that
high within about 7 months (146 sessions, Dec 2 2026 to Jun 30 2027), and how did it do over 6 and 12 months? Split by
whether the uranium term price (Cameco month-end, the month before) was higher than a year earlier, i.e. whether the
fall came inside a commodity upswing like now.

Official prices only (officialdaily, Alpaca, adjusted daily returns, 2016 on; the 2011-2015 half needs the VM-only
Tiingo prices and is not here). Episodes: the first close at or below 50% of the trailing 2-year high (at least a year
of history), at most one per ticker per 12 months. Episodes within 20 sessions of each other across tickers form one
cluster (one market event). Writes research/thesis/history_check.json (counts and percentages only, no prices).
"""
import csv
import json
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import officialdaily as od  # noqa: E402

TICKERS = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "URA", "URNM", "NLR", "LEU"]
HORIZON = 146          # sessions, Dec 2 2026 to Jun 30 2027
TARGET = 0.75          # back to 75% of the 2-year high
OUT = os.path.join(ROOT, "research", "thesis", "history_check.json")


def term_up_yoy():
    """{'YYYY-MM': True/False}: Cameco's month-end term price above its level 12 months earlier."""
    rows = list(csv.DictReader(open(os.path.join(ROOT, "research", "thesis", "uranium_prices.csv"))))
    term = {r["month"]: float(r["term_usd_lb"]) for r in rows if r.get("term_usd_lb")}
    out = {}
    for m, v in term.items():
        y, mo = int(m[:4]), int(m[5:7])
        prev = f"{y - 1}-{mo:02d}"
        if prev in term:
            out[m] = v > term[prev]
    return out


def main():
    R = od.load(TICKERS, "2016-01-01", None, "ret")
    up = term_up_yoy()
    eps = []
    for t in TICKERS:
        if t not in R:
            continue
        r = R[t].dropna()
        p = (1 + r).cumprod()
        hi = p.rolling(504, min_periods=252).max()
        ratio = p / hi
        last_start = None
        for i in range(1, len(p)):
            if pd.isna(ratio.iloc[i]) or pd.isna(ratio.iloc[i - 1]):
                continue
            if ratio.iloc[i] <= 0.5 < ratio.iloc[i - 1] and (last_start is None or i - last_start >= 252):
                last_start = i
                d = p.index[i]
                month_before = (d.to_period("M") - 1).strftime("%Y-%m")
                fut = p.iloc[i + 1:i + 1 + HORIZON]
                e = {"ticker": t, "date": str(d.date()), "term_up_yoy": up.get(month_before),
                     "complete": len(fut) == HORIZON}
                if len(fut):
                    e["reached_75pct_of_high"] = bool((fut / hi.iloc[i]).max() >= TARGET)
                    e["best_pct"] = round(float(fut.max() / p.iloc[i] - 1) * 100, 1)
                    e["worst_pct"] = round(float(fut.min() / p.iloc[i] - 1) * 100, 1)
                for n, k in ((126, "ret_6m_pct"), (252, "ret_12m_pct")):
                    if i + n < len(p):
                        e[k] = round(float(p.iloc[i + n] / p.iloc[i] - 1) * 100, 1)
                eps.append(e)
    eps.sort(key=lambda e: e["date"])
    # clusters: one market event, however many tickers it caught
    cl, cur = [], []
    for e in eps:
        if cur and (pd.Timestamp(e["date"]) - pd.Timestamp(cur[-1]["date"])).days > 30:
            cl.append(cur)
            cur = []
        cur.append(e)
    if cur:
        cl.append(cur)

    def summary(es):
        done = [e for e in es if e.get("complete")]
        s = {"episodes": len(es), "complete": len(done),
             "reached_75pct": sum(1 for e in done if e["reached_75pct_of_high"])}
        for k in ("ret_6m_pct", "ret_12m_pct"):
            v = sorted(e[k] for e in es if k in e)
            if v:
                s[k.replace("_pct", "_median_pct")] = v[len(v) // 2]
                s[k.replace("_pct", "_up_share_pct")] = round(100 * sum(1 for x in v if x > 0) / len(v))
        return s

    res = {"made": "2026-12-02", "source": "officialdaily (Alpaca, adjusted), 2016-01 to 2026-12-02; Cameco month-end term price",
           "rule": f"first close at or below 50% of the 2-year high; success = back to {int(TARGET * 100)}% of that high within {HORIZON} sessions",
           "all": summary(eps), "term_rising": summary([e for e in eps if e["term_up_yoy"]]),
           "term_falling": summary([e for e in eps if e["term_up_yoy"] is False]),
           "clusters": [{"from": c[0]["date"], "to": c[-1]["date"], "tickers": [e["ticker"] for e in c],
                         "term_up_yoy": c[0]["term_up_yoy"],
                         "complete": all(e.get("complete") for e in c),
                         "reached_75pct": sum(1 for e in c if e.get("reached_75pct_of_high"))} for c in cl],
           "episodes": eps}
    json.dump(res, open(OUT, "w"), indent=1)
    print(json.dumps({k: res[k] for k in ("all", "term_rising", "term_falling")}, indent=1))
    for c in res["clusters"]:
        print(c)


if __name__ == "__main__":
    main()
