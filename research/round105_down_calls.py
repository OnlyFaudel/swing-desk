"""Round 105 (2026-12-01, Night Shift run 3): are single-name DOWN calls worth making, and does basket trend matter?

Queue item (Instant review fix, wrong_calls, Nov 30): "Test on 2008-2026 history whether down calls on single nuclear
names that fire while the basket is rising underperform the group's own bounce; if they do, require basket-trend agreement
before any single-name down call is logged."

Part A - the live record: every call in state.json["calls"] (Nov 23-30, 2026), re-scored on official daily closes
(call-date close -> close `days` sessions later), absolute, vs the stock's group mates (discovery.GROUPS) and vs SPY, split by
the 10-name basket vs its 10-day average at the PRIOR close (known when the call was made). Same-day calls are one cluster.
Reads state.json locally; state.json is never committed.

Part B - history (official data, data/daily, 2016-20 and 2021-26; nothing before 2016 has an official source): for the 10
core names, every day and four "down-call" triggers (any day; stock -3% on the day; stock lags its group mates by 3+ pts;
stock -10% over 5 sessions), forward 3/5/10 sessions: how often the stock is lower (absolute hit rate of a down call), the
stock minus its group mates (relative hit rate), and the stock vs SPY; split by basket above / below its 10-day average at the
signal close. One event per ticker per horizon window (no overlap within a ticker); results averaged per signal day first,
t-stats across days. "Down call as a trade" = short the stock vs its group, 0.2% round-trip cost.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
import officialdaily as od  # noqa: E402

GROUPS = {"miners": ["CCJ", "NXE", "UEC", "DNN", "UUUU"], "fuel and tech": ["LEU", "BWXT"], "power": ["CEG", "VST", "TLN"]}
NUC = [t for g in GROUPS.values() for t in g]
REL = ["OKLO", "SMR", "NNE", "LTBR", "ASPI"]
COST = 0.002
HS = [3, 5, 10]

ret = od.load(NUC + REL + ["SPY", "URA"], "2016-01-01", "2026-12-31", "ret")
vol = od.load(NUC + REL + ["SPY", "URA"], "2016-01-01", "2026-12-31", "volume")
ret = ret.where(vol > 0)  # zero-volume filler rows are not trading days (ops fact, Dec 1)
ret.index = pd.to_datetime(ret.index)
idx = ret.index
N = len(idx)
bask_r = ret[NUC].mean(axis=1, skipna=True).fillna(0)
bask = (1 + bask_r).cumprod()
b_up = (bask > bask.rolling(10).mean()).values  # basket above its 10-day average at that close
mates = {t: [m for g in GROUPS.values() if t in g for m in g if m != t] for t in NUC}
lr = np.log1p(ret)
cum = lr.fillna(0).cumsum()


def fwd(t, i, h):
    """Compounded return of t from close i to close i+h (nan if any day missing)."""
    if i + h >= N:
        return np.nan
    seg = ret[t].iloc[i + 1:i + 1 + h]
    if seg.isna().any() or np.isnan(ret[t].iloc[i]):
        return np.nan
    return float((1 + seg).prod() - 1)


def grp_fwd(t, i, h):
    v = [fwd(m, i, h) for m in mates[t]]
    v = [x for x in v if not np.isnan(x)]
    return float(np.mean(v)) if v else np.nan


def tstat(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if len(x) < 3:
        return np.nan
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))


# ---------------------------------------------------------------- Part A: live calls
out = {"partA": {}, "partB": []}
try:
    st = json.load(open(os.path.join(ROOT, "state.json")))
    calls = st.get("calls", [])
except Exception:
    calls = []
rows = []
pos = {d: k for k, d in enumerate(idx)}
for c in calls:
    d = pd.Timestamp(c["date"])
    if d not in pos or c["ticker"] not in ret.columns:
        continue
    i = pos[d]
    h = int(c.get("days", 3))
    s = fwd(c["ticker"], i, h)
    if np.isnan(s):
        continue
    g = grp_fwd(c["ticker"], i, h) if c["ticker"] in NUC else np.nan
    sp = fwd("SPY", i, h)
    rows.append({"date": c["date"], "ticker": c["ticker"], "dir": c["direction"], "days": h, "role": c.get("role"),
                 "stock": s, "group": g, "spy": sp, "basket_up_prior": bool(b_up[i - 1]),
                 "own_1d": float(ret[c["ticker"]].iloc[i]), "own_5d": float(np.expm1(cum[c["ticker"]].iloc[i] - cum[c["ticker"]].iloc[i - 5]))})
A = pd.DataFrame(rows)
if len(A):
    A["sign"] = np.where(A["dir"] == "down", -1, 1)
    A["abs_right"] = (A["stock"] * A["sign"] > 0)
    A["grp_right"] = ((A["stock"] - A["group"]) * A["sign"] > 0).where(A["group"].notna())
    A["spy_right"] = ((A["stock"] - A["spy"]) * A["sign"] > 0)
    for k, g in A.groupby("dir"):
        days = g.groupby("date")
        out["partA"][k] = {
            "calls": int(len(g)), "dates": int(g["date"].nunique()), "tickers": int(g["ticker"].nunique()),
            "abs_right_pct": round(100 * g["abs_right"].mean(), 1),
            "vs_group_right_pct": round(100 * g["grp_right"].dropna().mean(), 1) if g["grp_right"].notna().any() else None,
            "vs_spy_right_pct": round(100 * g["spy_right"].mean(), 1),
            "stock_mean_pct": round(100 * g["stock"].mean(), 2), "stock_minus_group_pct": round(100 * (g["stock"] - g["group"]).mean(), 2),
            "basket_up_at_call_pct": round(100 * g["basket_up_prior"].mean(), 1),
            "by_date": {d: {"n": int(len(x)), "abs_right": int(x["abs_right"].sum()), "basket_up": bool(x["basket_up_prior"].iloc[0]),
                            "stock_mean_pct": round(100 * x["stock"].mean(), 2),
                            "stock_minus_group_pct": round(100 * (x["stock"] - x["group"]).mean(), 2)} for d, x in days},
            "own_5d_before_mean_pct": round(100 * g["own_5d"].mean(), 2)}
    down = A[A["dir"] == "down"]
    for lab, m in (("basket_up", down["basket_up_prior"]), ("basket_down", ~down["basket_up_prior"])):
        x = down[m]
        if len(x):
            out["partA"]["down_" + lab] = {"calls": int(len(x)), "dates": int(x["date"].nunique()),
                                           "abs_right_pct": round(100 * x["abs_right"].mean(), 1),
                                           "vs_group_right_pct": round(100 * x["grp_right"].dropna().mean(), 1) if x["grp_right"].notna().any() else None}
    out["partA"]["total_calls_in_state"] = len(calls)
    out["partA"]["down_share_of_all_calls_pct"] = round(100 * np.mean([c["direction"] == "down" for c in calls]), 1) if calls else None

# ---------------------------------------------------------------- Part B: history
r1 = ret[NUC]
g1 = pd.DataFrame({t: ret[mates[t]].mean(axis=1, skipna=True) for t in NUC})
r5 = np.expm1(cum[NUC] - cum[NUC].shift(5))
TRIG = {
    "any_day": lambda t, i: True,
    "own_drop_3pct": lambda t, i: r1[t].iloc[i] <= -0.03,
    "lags_group_3pts": lambda t, i: (r1[t].iloc[i] - g1[t].iloc[i]) <= -0.03,
    "down_10pct_5d": lambda t, i: r5[t].iloc[i] <= -0.10,
}
ERAS = {"2016-20": ("2016-02-01", "2020-12-31"), "2021-26": ("2021-01-01", "2026-12-31")}

ev = []  # (trigger, h, date_i, ticker, basket_up, stock, group, spy)
for trig, f in TRIG.items():
    for h in HS:
        for t in NUC:
            last = -10 ** 9
            col = ret[t].values
            for i in range(11, N - h):
                if np.isnan(col[i]) or i - last < h:
                    continue
                try:
                    ok = bool(f(t, i))
                except Exception:
                    ok = False
                if not ok:
                    continue
                s = fwd(t, i, h)
                if np.isnan(s):
                    continue
                g = grp_fwd(t, i, h)
                if np.isnan(g):
                    continue
                last = i
                ev.append((trig, h, i, t, bool(b_up[i]), s, g, fwd("SPY", i, h)))
E = pd.DataFrame(ev, columns=["trig", "h", "i", "t", "bup", "stock", "group", "spy"])
E["date"] = idx[E["i"].values]
E["rel"] = E["stock"] - E["group"]
E["short_rel_net"] = -E["rel"] - COST

for era, (a, b) in ERAS.items():
    Ee = E[(E["date"] >= a) & (E["date"] <= b)]
    for (trig, h), g0 in Ee.groupby(["trig", "h"]):
        for reg, g in (("all", g0), ("basket_up", g0[g0["bup"]]), ("basket_down", g0[~g0["bup"]])):
            if len(g) < 5:
                continue
            d = g.groupby("date").agg(stock=("stock", "mean"), rel=("rel", "mean"), spyx=("spy", "mean"),
                                       down=("stock", lambda x: (x < 0).mean()), reldown=("rel", lambda x: (x < 0).mean()),
                                       short=("short_rel_net", "mean"))
            out["partB"].append({
                "era": era, "trigger": trig, "h": h, "basket": reg, "events": int(len(g)), "days": int(len(d)),
                "down_call_abs_right_pct": round(100 * d["down"].mean(), 1),
                "down_call_vs_group_right_pct": round(100 * d["reldown"].mean(), 1),
                "stock_fwd_pct": round(100 * d["stock"].mean(), 2), "t_stock": round(tstat(d["stock"]), 2),
                "stock_minus_group_pct": round(100 * d["rel"].mean(), 2), "t_rel": round(tstat(d["rel"]), 2),
                "short_vs_group_net_pct": round(100 * d["short"].mean(), 2)})

# independent check: the related speculative names vs each other (no GROUPS mates) - absolute hit rate only
chk = []
for era, (a, b) in ERAS.items():
    for h in (3, 5):
        for reg in ("basket_up", "basket_down"):
            vals = []
            for t in REL:
                col = ret[t].values
                last = -10 ** 9
                for i in range(11, N - h):
                    if np.isnan(col[i]) or i - last < h or not (a <= str(idx[i].date()) <= b):
                        continue
                    if col[i] > -0.03 or (b_up[i] != (reg == "basket_up")):
                        continue
                    s = fwd(t, i, h)
                    if np.isnan(s):
                        continue
                    last = i
                    vals.append((idx[i], s))
            if vals:
                v = pd.DataFrame(vals, columns=["d", "s"]).groupby("d")["s"].mean()
                chk.append({"era": era, "h": h, "basket": reg, "names": "OKLO SMR NNE LTBR ASPI, own -3% day", "days": int(len(v)),
                            "down_call_abs_right_pct": round(100 * (v < 0).mean(), 1), "stock_fwd_pct": round(100 * v.mean(), 2),
                            "t": round(tstat(v), 2)})
out["check_related"] = chk
out["variants"] = len(out["partB"]) + len(chk)
out["data_end"] = str(idx[-1].date())

json.dump(out, open(os.path.join(ROOT, "research", "round105_down_calls.json"), "w"), indent=1)
pd.set_option("display.width", 220)
print(json.dumps(out["partA"], indent=1)[:6000])
B = pd.DataFrame(out["partB"])
print(B.to_string())
print(pd.DataFrame(chk).to_string())
print("variants", out["variants"])
