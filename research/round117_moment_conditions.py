"""Round 117: are our setups stronger in conditions like now? (Faudel, Dec 1 2026: "Test whether our setups are stronger
in conditions like now: the sector down 50%+, uranium's term price at a record, a rebound underway. If they are, press
harder in exactly those conditions and back off when they stop working.")

Bets: every signal each setup gave on official prices 2016-Nov 2026, one bet per setup per ISO week
(research/earned_records.json, written by research/earned_sizing.py). Conditions are read at the close before the bet's
week starts (no look-ahead):
  sector drawdown  equal-weight uranium miners (CCJ, UEC, DNN, UUUU, NXE; official adjusted returns) vs its 2-year high
  term price       Cameco month-end long-term indicator (research/thesis/uranium_prices.csv), known from the 5th of the
                   next month; "strong" = at its 36-month high, "rising" = above its level 6 months earlier
  rebound          the miners at least X% above their 60-day low
"Like now" (Dec 1 2026): miners -59% from their 2-year high, term price at a series record ($98, Oct 2026), miners +21%
off their 60-day low. A record term price can't be tested (the only month it happened is now), so its stand-ins are the
36-month high and a rising term price.

For each variant and setup: the mean bet in the condition vs outside it, t of the in-condition mean and of the
difference (Welch). Every (variant, setup) pair is a trial in family moment_conditions; a press needs the difference t
and the in-condition t to clear the luck bar max(2, sqrt(2 ln N)), with at least 2 separate episodes (years) inside.
"""
import datetime as dt
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import officialdaily as od  # noqa: E402

MINERS = ["CCJ", "UEC", "DNN", "UUUU", "NXE"]


def conditions():
    R = od.load(MINERS, "2014-01-01", str(dt.date.today()), "ret").fillna(0)
    idx = (1 + R[MINERS].mean(axis=1)).cumprod()
    dd = idx / idx.rolling(504, min_periods=120).max() - 1
    reb = idx / idx.rolling(60, min_periods=20).min() - 1
    up = pd.read_csv(os.path.join(HERE, "thesis", "uranium_prices.csv"))
    up["known"] = pd.to_datetime(up["month"] + "-01") + pd.offsets.MonthBegin(1) + pd.Timedelta(days=4)
    up = up.set_index("known")["term_usd_lb"].astype(float)
    hi36 = up.rolling(36, min_periods=12).max()
    term_hi = (up >= hi36 - 1e-9).reindex(idx.index, method="ffill")
    term_up = (up > up.shift(6)).reindex(idx.index, method="ffill")
    return pd.DataFrame({"idx": idx, "dd": dd, "reb": reb, "term_hi": term_hi.fillna(False), "term_up": term_up.fillna(False)})


def bets():
    d = json.load(open(os.path.join(HERE, "earned_records.json")))
    out = []
    for setup, xs in d["bets"].items():
        for b in xs:
            y, w = b["week"].split("-W")
            monday = dt.date.fromisocalendar(int(y), int(w), 1)
            out.append({"setup": setup, "week": b["week"], "monday": pd.Timestamp(monday), "ret": float(b["ret"])})
    return pd.DataFrame(out)


VARIANTS = {
    "dd40": lambda c: c.dd <= -0.40,
    "dd50": lambda c: c.dd <= -0.50,
    "dd40+reb10": lambda c: (c.dd <= -0.40) & (c.reb >= 0.10),
    "dd40+reb20": lambda c: (c.dd <= -0.40) & (c.reb >= 0.20),
    "dd50+reb10": lambda c: (c.dd <= -0.50) & (c.reb >= 0.10),
    "dd40+term_hi": lambda c: (c.dd <= -0.40) & c.term_hi,
    "dd40+term_up": lambda c: (c.dd <= -0.40) & c.term_up,
    "dd40+term_up+reb10": lambda c: (c.dd <= -0.40) & c.term_up & (c.reb >= 0.10),
    "like_now": lambda c: (c.dd <= -0.50) & c.term_hi & (c.reb >= 0.10),
}


def tstat(x):
    x = np.asarray(x, float)
    if len(x) < 2 or x.std(ddof=1) == 0:
        return None
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x))))


def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 2 or len(b) < 2:
        return None
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return float((a.mean() - b.mean()) / se) if se > 0 else None


def main():
    c = conditions()
    B = bets()
    prev = c.reindex(B["monday"] - pd.Timedelta(days=1), method="ffill")  # the close before the week starts
    prev.index = B.index
    B = pd.concat([B, prev], axis=1)
    now = c.iloc[-1]
    rows, trials = [], 0
    for name, f in VARIANTS.items():
        inside = f(B).fillna(False)
        for setup, g in B.groupby("setup"):
            m = inside[g.index]
            a, b = g.loc[m, "ret"], g.loc[~m, "ret"]
            trials += 1
            rows.append({"variant": name, "setup": setup, "n_in": int(len(a)), "n_out": int(len(b)),
                         "years_in": sorted({int(x[:4]) for x in g.loc[m, "week"]}),
                         "mean_in_pct": round(a.mean() * 100, 2) if len(a) else None,
                         "mean_out_pct": round(b.mean() * 100, 2) if len(b) else None,
                         "t_in": None if tstat(a) is None else round(tstat(a), 2),
                         "t_diff": None if welch(a, b) is None else round(welch(a, b), 2)})
        allm = inside
        a, b = B.loc[allm, "ret"], B.loc[~allm, "ret"]
        rows.append({"variant": name, "setup": "ALL", "n_in": int(len(a)), "n_out": int(len(b)),
                     "years_in": sorted({int(x[:4]) for x in B.loc[allm, "week"]}),
                     "mean_in_pct": round(a.mean() * 100, 2) if len(a) else None, "mean_out_pct": round(b.mean() * 100, 2),
                     "t_in": None if tstat(a) is None else round(tstat(a), 2),
                     "t_diff": None if welch(a, b) is None else round(welch(a, b), 2)})
    bar = max(2.0, math.sqrt(2 * math.log(trials)))
    passed = [r for r in rows if r["setup"] != "ALL" and r["n_in"] >= 8 and len(r["years_in"]) >= 2
              and (r["t_diff"] or 0) >= bar and (r["t_in"] or 0) >= bar]
    out = {"written": str(dt.date.today()), "trials": trials, "family": "moment_conditions", "luck_bar": round(bar, 2),
           "now": {"date": str(c.index[-1].date()), "miners_vs_2y_high_pct": round(now.dd * 100, 1),
                   "miners_above_60d_low_pct": round(now.reb * 100, 1), "term_at_36m_high": bool(now.term_hi),
                   "term_rising_6m": bool(now.term_up),
                   "variants_true_now": [k for k, f in VARIANTS.items() if bool(f(c.iloc[[-1]]).iloc[0])]},
           "rows": rows, "passed": passed,
           "verdict": ("PRESS: " + ", ".join(f"{r['setup']} in {r['variant']}" for r in passed)) if passed else
                      "No setup is proven stronger in conditions like now: too few past episodes clear the luck bar. Sizes stay as they are; "
                      "the live monitor (conditions.py) grades every setup's bets in these conditions and presses only when the live "
                      "record clears the bar."}
    json.dump(out, open(os.path.join(HERE, "round117_moment_conditions.json"), "w"), indent=1, default=str)
    print(json.dumps({k: out[k] for k in ("trials", "luck_bar", "now", "verdict")}, indent=1, default=str))
    df = pd.DataFrame(rows)
    print(df[df.setup == "ALL"].to_string(index=False))
    print(df[(df.setup != "ALL") & (df.n_in >= 5)].sort_values("t_diff", ascending=False).head(15).to_string(index=False))


if __name__ == "__main__":
    main()
