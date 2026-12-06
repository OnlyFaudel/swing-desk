"""Round 152 (Improver, Dec 5 2026): leader and followers, intraday. Queue item imp-20261203-leader, family leader_follow.

Faudel, Dec 3: "when CCJ (or the big names) moves in the first 30-60 minutes, do UUUU, UEC, DNN and NXE follow by the
close?"

Data: official 15-minute candles (data/candles15: CCJ, UUUU, UEC, DNN since 2016, NXE since May 2017) and the official
daily file's adjusted overnight return ("ron") for the move from the prior close, so splits and dividends don't fake a
gap. No Yahoo. Long only (cash account).

Signal: CCJ's move by 10:00 (the 9:30 and 9:45 bars have closed) or by 10:30 (through the 10:15 bar), from the prior
official close, or from the open. Buy the followers at the open of the next bar (10:00 or 10:30), sell at the day's last
regular bar's close. 0.2% round trip; a second line adds one cent of spread per share (DNN and NXE trade at a few
dollars or less, so a cent is a lot).

Variants, fixed before looking (11 trials):
  1-8  window {10:00, 10:30} x CCJ up at least {1.5%, 3%} from the prior close x {all four followers, laggards only:
       followers whose own move from the prior close is under half of CCJ's}
  9-10 window {10:00, 10:30}, CCJ up at least 1.5% from the open, all four
  11   control: buy the four at 10:00 every day (10:30 control also shown, same trial)
One observation per signal day (mean across the followers bought). t on the daily observations, whole period, 2016-20
and 2021-26, net of cost; "vs other days" is signal days against all other days in the same window (Welch t).
Luck bar max(2, sqrt(2 ln 11)) = 2.19.

Independent check (not a trial of its own, a second construction of the best variant): leader = median move of CCJ,
BWXT and LEU from the 5-minute candles (data/candles5), followers' return in excess of SPY over the same window.

Run: python3 datarepo.py link ../swing-desk-data && python3 research/round152_leader_follow.py
"""
import glob
import json
import math
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
import officialdaily  # noqa: E402

LEAD = "CCJ"
FOLLOW = ["UUUU", "UEC", "DNN", "NXE"]
COST = 0.002
SPLIT = "2021-01-01"


def read(folder, tickers):
    fr = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data", folder, "*.csv.gz"))):
        d = pd.read_csv(f, usecols=["t", "ts", "open", "close"])
        fr.append(d[d["t"].isin(tickers)])
    d = pd.concat(fr, ignore_index=True)
    d["day"] = d["ts"].str[:10]
    d["hm"] = d["ts"].str[11:16]
    return d[(d["hm"] >= "09:30") & (d["hm"] < "16:00")]


def pivots(d):
    """per ticker: the day's first open, the close of given bars, the open of given bars, the last close."""
    out = {}
    for t, g in d.groupby("t"):
        g = g.sort_values("ts")
        first = g.groupby("day").first()
        last = g.groupby("day").last()
        cl = g.pivot_table(index="day", columns="hm", values="close", aggfunc="last")
        op = g.pivot_table(index="day", columns="hm", values="open", aggfunc="first")
        # only days that really start at 9:30 (no late first print standing in for the open)
        okday = first["hm"] == "09:30"
        out[t] = {"open": first["open"][okday], "last": last["close"], "last_hm": last["hm"], "cl": cl, "op": op}
    return out


def tstat(x):
    x = np.asarray([v for v in x if v is not None and not np.isnan(v)], float)
    if len(x) < 3 or x.std(ddof=1) == 0:
        return None
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x))))


def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 3 or len(b) < 3:
        return None
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return float((a.mean() - b.mean()) / se) if se > 0 else None


def summarize(sig, other):
    """sig, other: Series (day -> return net of cost)."""
    def part(s, o):
        if len(s) == 0:
            return {"days": 0}
        return {"days": int(len(s)), "avg_pct": round(float(s.mean()) * 100, 3), "t": (round(tstat(s), 2) if tstat(s) is not None else None),
                "won": round(float((s > 0).mean()), 3),
                "vs_other_days_pct": round(float(s.mean() - o.mean()) * 100, 3) if len(o) else None,
                "vs_other_days_t": (round(welch(s, o), 2) if len(o) and welch(s, o) is not None else None)}
    return {"whole": part(sig, other), "2016-20": part(sig[sig.index < SPLIT], other[other.index < SPLIT]),
            "2021-26": part(sig[sig.index >= SPLIT], other[other.index >= SPLIT])}


def main():
    c15 = pivots(read("candles15", [LEAD, "SPY"] + FOLLOW))
    ron = officialdaily.load([LEAD, "BWXT", "LEU", "SPY"] + FOLLOW, "2016-01-01", None, "ron")
    ron.index = ron.index.strftime("%Y-%m-%d")
    px = officialdaily.load(FOLLOW, "2016-01-01", None, "close")
    px.index = px.index.strftime("%Y-%m-%d")

    WIN = {"10:00": ("09:45", "10:00"), "10:30": ("10:15", "10:30")}  # (last closed bar, bar we buy at the open of)

    def move_from_prev(p, t, bar):  # move from the prior official close to the close of `bar`
        m = p[t]["cl"][bar] / p[t]["open"] - 1
        return ((1 + ron[t].reindex(m.index)) * (1 + m) - 1).dropna()

    def move_from_open(p, t, bar):
        return (p[t]["cl"][bar] / p[t]["open"] - 1).dropna()

    def fwd(p, t, buybar):  # buy at the open of `buybar`, sell at the last regular bar's close (must be later)
        ok = p[t]["last_hm"] > buybar
        return (p[t]["last"] / p[t]["op"][buybar] - 1)[ok].dropna()

    F = {w: pd.DataFrame({t: fwd(c15, t, WIN[w][1]) for t in FOLLOW}) for w in WIN}
    spread = {w: (0.01 / px.reindex(F[w].index)).reindex(columns=FOLLOW) for w in WIN}  # one cent per share, round trip
    own = {w: pd.DataFrame({t: move_from_prev(c15, t, WIN[w][0]) for t in FOLLOW}) for w in WIN}

    def run(w, lead_move, thr, laggards, extra_cost=False, fw=None):
        f = (fw if fw is not None else F[w]).copy()
        net = f - COST - (spread[w].reindex(f.index) if extra_cost else 0)
        days = lead_move.index[lead_move >= thr]
        mask = pd.DataFrame(True, index=net.index, columns=net.columns)
        if laggards:
            lm = lead_move.reindex(net.index)
            mask = own[w].reindex(net.index).lt(lm * 0.5, axis=0)
        sel = net.where(mask)
        daily = sel.mean(axis=1).dropna()
        sig = daily[daily.index.isin(days)]
        oth_all = net.mean(axis=1).dropna()
        other = oth_all[~oth_all.index.isin(days)]
        return sig, other

    res = {"about": "round 152 leader_follow: CCJ's first 30/60 minutes vs UUUU, UEC, DNN, NXE to the close; returns in % per "
                    "signal day, net of 0.2% round trip; see the script's docstring", "trials": 11,
           "bar": round(max(2.0, math.sqrt(2 * math.log(11))), 2), "variants": {}}
    k = 0
    for w in WIN:
        lp = move_from_prev(c15, LEAD, WIN[w][0])
        for thr in (0.015, 0.03):
            for lag in (False, True):
                k += 1
                name = f"v{k}: by {w}, CCJ +{thr * 100:g}% from prior close, {'laggards only' if lag else 'all four'}"
                sig, oth = run(w, lp, thr, lag)
                r = summarize(sig, oth)
                sig2, oth2 = run(w, lp, thr, lag, extra_cost=True)
                r["with_one_cent_spread"] = {"avg_pct": round(float(sig2.mean()) * 100, 3), "t": round(tstat(sig2) or 0, 2)}
                res["variants"][name] = r
    for w in WIN:
        k += 1
        lo = move_from_open(c15, LEAD, WIN[w][0])
        sig, oth = run(w, lo, 0.015, False)
        res["variants"][f"v{k}: by {w}, CCJ +1.5% from the open, all four"] = summarize(sig, oth)
    res["control"] = {}
    for w in WIN:
        net = (F[w] - COST).mean(axis=1).dropna()
        gross = F[w].mean(axis=1).dropna()
        res["control"][f"buy the four at {w} every day"] = {
            "net": summarize(net, net.iloc[0:0]), "gross_avg_pct": round(float(gross.mean()) * 100, 3)}
    res["one_cent_spread_pct_of_price"] = {
        h: {t: round(float((0.01 / px[t][(px.index < SPLIT) if h == "2016-20" else (px.index >= SPLIT)]).median()) * 100, 2)
            for t in FOLLOW} for h in ("2016-20", "2021-26")}

    # best variant by whole-period t, then the independent check on it
    best = max((n for n in res["variants"] if n.split(":")[0] in [f"v{i}" for i in range(1, 11)]),
               key=lambda n: res["variants"][n]["whole"].get("t") or -9)
    res["best"] = best
    w = "10:00" if "by 10:00" in best else "10:30"
    thr = 0.03 if "+3%" in best else 0.015
    lag = "laggards" in best
    c5 = pivots(read("candles5", ["CCJ", "BWXT", "LEU"]))
    bar5 = {"10:00": "09:55", "10:30": "10:25"}[w]
    med = pd.DataFrame({t: move_from_prev(c5, t, bar5) for t in ("CCJ", "BWXT", "LEU")}).dropna().median(axis=1)
    spyf = fwd(c15, "SPY", WIN[w][1])
    fx = F[w].sub(spyf.reindex(F[w].index), axis=0)
    sig, oth = run(w, med, thr, lag, fw=fx)
    res["independent_check"] = {"what": f"same rule as the best variant, but the leader is the median move of CCJ, BWXT and LEU "
                                        f"from the 5-minute candles (through the {bar5} bar) and the followers' return is in excess "
                                        f"of SPY over the same window", **summarize(sig, oth)}
    # second look: the same best variant, every other variant's sign by half (how many point the same way in both halves)
    same = sum(1 for n, r in res["variants"].items()
               if (r["2016-20"].get("avg_pct") or 0) * (r["2021-26"].get("avg_pct") or 0) > 0)
    res["same_sign_both_halves"] = f"{same} of {len(res['variants'])}"
    b = res["variants"][best]
    passed = ((b["whole"].get("t") or 0) >= res["bar"] and (b["2016-20"].get("avg_pct") or 0) > 0
              and (b["2021-26"].get("avg_pct") or 0) > 0)
    res["verdict"] = "pass" if passed else "fail"
    json.dump(res, open(os.path.join(ROOT, "research", "round152_leader_follow.json"), "w"), indent=1)
    for n, r in res["variants"].items():
        print(n)
        for h in ("whole", "2016-20", "2021-26"):
            print("   ", h, r[h])
        if "with_one_cent_spread" in r:
            print("    +1c spread", r["with_one_cent_spread"])
    print("control", json.dumps(res["control"], indent=0)[:900])
    print("spread", res["one_cent_spread_pct_of_price"])
    print("best", best)
    print("check", json.dumps(res["independent_check"]))
    print("bar", res["bar"], "verdict", res["verdict"], "same sign", res["same_sign_both_halves"])


if __name__ == "__main__":
    main()
