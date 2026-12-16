"""Round 172 (Night Shift, Dec 16 2026): independent check of the Improver's Dec 15 CPI finding.

Claim (improver/log.md, Dec 15): core CPI hotter than the Cleveland Fed nowcast -> uranium miners -0.76% vs +0.63% when
cooler, t -2.63 (2016-20 -0.85, 2021-26 -2.89); power t -1.57, S&P -1.28. The card ran on the seed's 137 CPI days, 7 of
which are not release days (imp-20261215-1).

This check: release days straight from the nowcast chart record (memory/cleveland_nowcast.json "history", 2016 on; actuals
are first-release values: Dec 2022 core shows 0.30, the figure before the Feb 2023 seasonal revision), one bet per day
(equal-weight basket), returns close-to-close on the release day (8:30 AM release, so the whole reaction is inside it).
Questions: (1) does it hold on the clean days; (2) is it the miners or the market (miners minus SPY); (3) does the size of
the miss matter (regression on the miss, and |miss| >= 0.05pp only); (4) is it one year (leave-one-year-out); (5) a
permutation p on the sign split; (6) could you trade it (buy/short at the open after the number: release-day open-to-close
'day' field, 0.2% round trip).
Prints only percentages and t-stats (no prices).
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import officialdaily  # noqa: E402

MINERS = ["CCJ", "UEC", "DNN", "UUUU", "NXE"]
POWER = ["VST", "CEG", "TLN"]
COST = 0.002


def t_welch(a, b):
    a, b = np.asarray(a), np.asarray(b)
    if len(a) < 3 or len(b) < 3:
        return None
    return (a.mean() - b.mean()) / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))


def t_one(a):
    a = np.asarray(a)
    return a.mean() / (a.std(ddof=1) / np.sqrt(len(a))) if len(a) > 2 else None


def main():
    h = json.load(open(os.path.join("memory", "cleveland_nowcast.json")))["history"]
    rows = []
    for m, r in sorted(h.items()):
        v = r.get("core_cpi") or {}
        if v.get("actual") is None or v.get("nowcast") is None or not v.get("released"):
            continue
        if v["released"] < "2016-01-01":
            continue
        rows.append({"day": v["released"], "miss": v["actual"] - v["nowcast"]})
    ev = pd.DataFrame(rows).set_index("day")
    tk = MINERS + POWER + ["SPY", "URA"]
    R = officialdaily.load(tk, "2016-01-01", None, "ret")
    D = officialdaily.load(tk, "2016-01-01", None, "day")
    R.index = [str(pd.Timestamp(i).date()) for i in R.index]
    D.index = [str(pd.Timestamp(i).date()) for i in D.index]
    ev = ev[ev.index.isin(R.index)].copy()
    out = {"n_days": len(ev), "first": ev.index[0], "last": ev.index[-1]}
    ev["miners"] = R.loc[ev.index, MINERS].mean(axis=1, skipna=True)
    ev["power"] = R.loc[ev.index, POWER].mean(axis=1, skipna=True)
    ev["spy"] = R.loc[ev.index, "SPY"]
    ev["miners_x"] = ev["miners"] - ev["spy"]
    ev["power_x"] = ev["power"] - ev["spy"]
    ev["miners_oc"] = D.loc[ev.index, MINERS].mean(axis=1, skipna=True)
    ev["miners_oc_x"] = ev["miners_oc"] - D.loc[ev.index, "SPY"]
    ev["year"] = [d[:4] for d in ev.index]
    hot, cool = ev[ev.miss > 0], ev[ev.miss < 0]
    out["hot_n"], out["cool_n"] = len(hot), len(cool)
    for col in ["miners", "power", "spy", "miners_x", "power_x", "miners_oc", "miners_oc_x"]:
        hot_c, cool_c, ev_c = hot.dropna(subset=[col]), cool.dropna(subset=[col]), ev.dropna(subset=[col])
        hot, cool, ev_all = hot_c, cool_c, ev
        res = {"n": [len(hot), len(cool)], "hot_pct": round(100 * hot[col].mean(), 2), "cool_pct": round(100 * cool[col].mean(), 2),
               "t": round(t_welch(hot[col], cool[col]), 2)}
        for lab, lo, hi in (("2016_20", "2016", "2020"), ("2021_26", "2021", "2026")):
            hh, cc = hot[(hot.year >= lo) & (hot.year <= hi)][col], cool[(cool.year >= lo) & (cool.year <= hi)][col]
            res["t_" + lab] = round(t_welch(hh, cc), 2)
            res["n_" + lab] = [len(hh), len(cc)]
        # size: regression slope of return on the miss (pp), t via OLS
        x, y = ev_c["miss"].values, ev_c[col].values
        b = np.polyfit(x, y, 1)
        resid = y - np.polyval(b, x)
        se = np.sqrt(resid.var(ddof=2) / ((x - x.mean()) ** 2).sum())
        res["slope_pct_per_0.1pp"] = round(100 * b[0] * 0.1, 2)
        res["t_slope"] = round(b[0] / se, 2)
        # only clear misses
        big = ev_c[ev_c.miss.abs() >= 0.05]
        hot, cool = ev[ev.miss > 0], ev[ev.miss < 0]
        res["clear_miss"] = {"n": [int((big.miss > 0).sum()), int((big.miss < 0).sum())],
                             "t": round(t_welch(big[big.miss > 0][col], big[big.miss < 0][col]), 2)}
        out[col] = res
    # leave one year out, miners total
    loyo = {}
    for y in sorted(ev.year.unique()):
        e = ev[ev.year != y]
        loyo[y] = round(t_welch(e[e.miss > 0]["miners"], e[e.miss < 0]["miners"]), 2)
    out["miners_t_leave_one_year_out"] = loyo
    # permutation p on the miners sign split
    rng = np.random.default_rng(172)
    obs = hot["miners"].mean() - cool["miners"].mean()
    s = (ev.miss > 0).values
    vals = ev["miners"].values
    perm = [vals[p].mean() - vals[~p].mean() for p in (rng.permutation(s) for _ in range(20000))]
    out["miners_perm_p_two_sided"] = round(float(np.mean(np.abs(perm) >= abs(obs))), 4)
    # tradable: after the number (8:30), short miners at the open on hot / buy on cool, close at close, 0.2% round trip
    sig = np.sign(ev.miss)
    pnl = -sig * ev["miners_oc"] - COST  # hot -> short
    pnl_x = -sig * ev["miners_oc_x"] - COST
    out["trade_open_to_close"] = {"mean_pct": round(100 * pnl.mean(), 2), "t": round(t_one(pnl), 2),
                                  "hedged_vs_spy_mean_pct": round(100 * pnl_x.mean(), 2), "hedged_t": round(t_one(pnl_x), 2),
                                  "t_2016_20": round(t_one(pnl[ev.year <= "2020"]), 2),
                                  "t_2021_26": round(t_one(pnl[ev.year > "2020"]), 2)}
    print(json.dumps(out, indent=1))
    json.dump(out, open(os.path.join("research", "round172_cpi_nowcast_check.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
