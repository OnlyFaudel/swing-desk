"""Round 155 (Improver, Dec 5 2026): catch-up. Queue imp-20261203-catchup, family catch_up.

Faudel, Dec 3: a uranium stock that lags its group on a day the group rises (LEU fell while the rest rose, then caught up
the next day): does it catch up over the next 1-3 sessions?

Different from the pairs test rejected in November (two-legged, any day, the spread between two names): this is long
only, only on days the stock's own sub-group rose, bought at the NEXT open (the lag is known at the close), sold at the
close 1 or 3 sessions later. Official daily bars (officialdaily.load: adjusted ret, overnight ron), 0.2% round trip,
one observation per signal day (stocks averaged), 2016-20 and 2021-26, and each result also net of what the rest of the
sub-group did over the same window (if the laggard only rises because the group keeps rising, it isn't catching up).
6 variants fixed up front + 1 control. Independent check: the same rule on the power names (CEG, VST, TLN) and on all six
uranium names with LEU in the group. Run: python3 research/round155_catch_up.py"""
import json, math, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import officialdaily as od

COST = 0.002
MINERS = ["CCJ", "NXE", "UEC", "DNN", "UUUU"]
URANIUM = MINERS + ["LEU"]
POWER = ["CEG", "VST", "TLN"]
ret = od.load(URANIUM + POWER, "2016-01-01", "2026-12-04", "ret")
ron = od.load(URANIUM + POWER, "2016-01-01", "2026-12-04", "ron")
day = (1 + ret) / (1 + ron) - 1  # open to close


def fwd(names, h):
    """Return from the next open to the close h sessions after the signal day."""
    f = (1 + day[names].shift(-1))
    for k in range(2, h + 1):
        f = f * (1 + ret[names].shift(-k))
    return f - 1


def test(names, rise, lag, h, down_only=False, control=False):
    R = ret[names]
    rows = []
    F = fwd(names, h)
    for t in names:
        others = [x for x in names if x != t]
        g = R[others].mean(axis=1)
        gf = F[others].mean(axis=1)
        sig = (g >= rise) & (R[t] <= g - lag) if not control else R[t].notna()
        if down_only:
            sig = (g >= rise) & (R[t] < 0)
        sig = sig & R[others].notna().sum(axis=1).ge(2) & F[t].notna()
        d = pd.DataFrame({"net": F[t] - COST, "vs_group": F[t] - gf})[sig]
        rows.append(d)
    d = pd.concat(rows)
    per = d.groupby(level=0).mean()  # one observation per signal day
    out = {}
    for col in ("net", "vs_group"):
        for name, x in (("all", per[col]), ("2016-20", per[col][:"2020-12-31"]), ("2021-26", per[col]["2021-01-01":])):
            n = len(x)
            out[f"{col}_{name}"] = {"days": n, "mean_pct": round(float(x.mean()) * 100, 3) if n else None,
                                    "t": round(float(x.mean() / (x.std(ddof=1) / math.sqrt(n))), 2) if n > 2 and x.std() > 0 else None}
    return out


V = {"v1 group +2%, lags by 3+ pts, hold 1": (0.02, 0.03, 1, False), "v2 group +2%, lags by 3+ pts, hold 3": (0.02, 0.03, 3, False),
     "v3 group +2%, lags by 5+ pts, hold 1": (0.02, 0.05, 1, False), "v4 group +2%, lags by 5+ pts, hold 3": (0.02, 0.05, 3, False),
     "v5 group +2%, stock down, hold 1": (0.02, 0, 1, True), "v6 group +2%, stock down, hold 3": (0.02, 0, 3, True)}
res = {"about": __doc__.split("\n\n")[0], "cost_round_trip": COST, "n_variants": len(V) + 1,
       "bar": round(max(2.0, math.sqrt(2 * math.log(len(V) + 1))), 2), "miners": {}, "check_uranium_with_LEU": {}, "check_power": {}}
for k, (rise, lag, h, dn) in V.items():
    res["miners"][k] = test(MINERS, rise, lag, h, dn)
    res["check_uranium_with_LEU"][k] = test(URANIUM, rise, lag, h, dn)
    res["check_power"][k] = test(POWER, rise, lag, h, dn)
res["miners"]["control: every day, hold 1"] = test(MINERS, 0, 0, 1, control=True)
res["miners"]["control: every day, hold 3"] = test(MINERS, 0, 0, 3, control=True)
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "round155_catch_up.json"), "w"), indent=1)
print("bar", res["bar"])
for grp in ("miners", "check_uranium_with_LEU", "check_power"):
    print(grp)
    for k, v in res[grp].items():
        f = lambda z: "n/a" if z["mean_pct"] is None else f"{z['mean_pct']:+.2f}% t {z['t']}"
        print(f"  {k:42s} days {v['net_all']['days']:4d} net {f(v['net_all'])} | 16-20 {f(v['net_2016-20'])} | 21-26 {f(v['net_2021-26'])} | "
              f"vs group {f(v['vs_group_all'])} (halves {f(v['vs_group_2016-20'])} / {f(v['vs_group_2021-26'])})")


# ---------------------------------------------------------------- part 2: buy the laggard at the close
# Part 1 showed where the catch-up is: the laggard gaps up overnight (+0.3% to +0.9% by stock) while the others give back
# the next day; a next-open buy misses it. So: read the lag at 3:45 PM from the official 15-minute candles (each stock's
# move from the previous day's last candle to the close of the 3:30-3:45 bar), buy at the close, sell at the next open,
# the next close or the third close. 6 more variants (lag 3 / 5 pts x 3 exits): the family's count is 13, bar 2.26.
import glob

rows = []
for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "candles15", "*.csv.gz"))):
    c = pd.read_csv(f)
    c = c[c["t"].isin(URANIUM)]
    c["d"], c["hm"] = c["ts"].str[:10], c["ts"].str[11:16]
    last = c[c["hm"] <= "15:45"].groupby(["t", "d"])["close"].last().rename("last")           # the day's last regular candle
    at = c[c["hm"] == "15:30"].groupby(["t", "d"])["close"].last().rename("p1545")           # known at 3:45 PM
    rows.append(pd.concat([last, at], axis=1).reset_index())
cd = pd.concat(rows)
last = cd.pivot(index="d", columns="t", values="last"); last.index = pd.to_datetime(last.index)
p1545 = cd.pivot(index="d", columns="t", values="p1545"); p1545.index = pd.to_datetime(p1545.index)
r1545 = (p1545 / last.shift(1) - 1).reindex(ret.index)
bad = (r1545.abs() > 0.6)  # a split between two days' candles (unadjusted): no signal that day
r1545 = r1545.mask(bad)


def test2(names, rise, lag, exit_):
    S = r1545[names]
    if exit_ == "next open":
        F = ron[names].shift(-1)
    elif exit_ == "next close":
        F = ret[names].shift(-1)
    else:
        F = (1 + ret[names].shift(-1)) * (1 + ret[names].shift(-2)) * (1 + ret[names].shift(-3)) - 1
    out_rows = []
    for t in names:
        others = [x for x in names if x != t]
        g = S[others].mean(axis=1)
        sig = (g >= rise) & (S[t] <= g - lag) & S[others].notna().sum(axis=1).ge(2) & F[t].notna()
        out_rows.append(pd.DataFrame({"net": F[t] - COST, "vs_group": F[t] - F[others].mean(axis=1)})[sig])
    per = pd.concat(out_rows).groupby(level=0).mean()
    out = {}
    for col in ("net", "vs_group"):
        for name, x in (("all", per[col]), ("2016-20", per[col][:"2020-12-31"]), ("2021-26", per[col]["2021-01-01":])):
            n = len(x)
            out[f"{col}_{name}"] = {"days": n, "mean_pct": round(float(x.mean()) * 100, 3) if n else None,
                                    "t": round(float(x.mean() / (x.std(ddof=1) / math.sqrt(n))), 2) if n > 2 and x.std() > 0 else None}
    return out


res["n_variants"] = 13
res["bar"] = round(max(2.0, math.sqrt(2 * math.log(13))), 2)
res["at_the_close_miners"], res["at_the_close_check_uranium_with_LEU"] = {}, {}
print("part 2: lag read at 3:45 PM, bought at the close; bar", res["bar"])
for lag in (0.03, 0.05):
    for ex in ("next open", "next close", "third close"):
        k = f"group +2% by 3:45 PM, lags by {int(lag * 100)}+ pts, sell at the {ex}"
        res["at_the_close_miners"][k] = test2(MINERS, 0.02, lag, ex)
        res["at_the_close_check_uranium_with_LEU"][k] = test2(URANIUM, 0.02, lag, ex)
for grp in ("at_the_close_miners", "at_the_close_check_uranium_with_LEU"):
    print(grp)
    for k, v in res[grp].items():
        f = lambda z: "n/a" if z["mean_pct"] is None else f"{z['mean_pct']:+.2f}% t {z['t']}"
        print(f"  {k:58s} days {v['net_all']['days']:4d} net {f(v['net_all'])} | 16-20 {f(v['net_2016-20'])} | 21-26 {f(v['net_2021-26'])} | "
              f"vs group {f(v['vs_group_all'])} (halves {f(v['vs_group_2016-20'])} / {f(v['vs_group_2021-26'])})")
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "round155_catch_up.json"), "w"), indent=1)
