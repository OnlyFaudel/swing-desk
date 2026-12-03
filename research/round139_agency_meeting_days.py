"""Round 139 (Creator thread 2, government, 2026-12-03): are FERC open-meeting days (and Texas PUC open-meeting days)
event-risk days for the power stocks, and is there any tradeable drift around them?

Why: desk fact 73 tells the agents to "treat FERC meeting days (Dec 17, Jan 21, Feb 18, Mar 18) as event risk", from a
handful of co-location orders (fact 74, round 81: 9 hand-picked decisions). Nobody has checked whether an ORDINARY FERC
meeting day moves CEG/VST/TLN/NRG more than any other Thursday. The Hunter's calendar (research/hunt/calendar.json) now
holds 124 confirmed FERC monthly open-meeting dates 2016-2027 (Federal Register Sunshine notices / FERC pages) and 126
confirmed Texas PUC open-meeting dates (2021-2027 only), so this can be tested on official prices.

No look-ahead: FERC and the PUCT announce their meeting dates months ahead (FERC's yearly schedule; Sunshine Act notice
about a week before), so a position opened before the meeting uses only public information. Meetings start 10:00 ET
(FERC) / 09:30 CT (PUCT), inside the session, so the meeting day's close-to-close return contains the decisions.

Groups (equal weight of what traded that day, minus SPY):
  power = CEG (from its Feb 2022 listing), VST, TLN (from its NYSE listing), NRG, PEG, EXC (until 2022-01-31, the
          Constellation spin)            -> FERC and PUCT tests
  texas = VST, NRG                        -> PUCT tests
  check = CCJ, UEC, DNN (uranium miners; FERC has no reason to move them: anything they share is a market day)
Tests
  vol   : mean |excess| on meeting days (vol_2day: meeting day + next session) vs on all other Thursdays (FERC meets on Thursdays) and vs all other days;
          permutation p (10,000 draws of the same number of non-meeting Thursdays)
  pre5  : close T-6 -> close T-1 (buy a week before, sell the evening before the meeting)
  day0  : close T-1 -> close T
  post5 : close T -> close T+5
  each long or short, 0.2% round trip, t across meetings (one event per meeting day, so returns are already one per day).
Eras: 2016-20 and 2021-26 (official prices start 2016; nothing earlier is tested). PUCT dates start Aug 2021 (its controls too): one era
only, so any PUCT result is context at best.
House hurdle for a rule: |t| >= 3 overall and same sign with t >= 1.5 in both eras; then the whole-account simulator.
Variants: FERC vol (1-day and 2-day) x 2 groups + 3 windows x 2 sides x 2 groups (16); PUCT vol (1-day and 2-day) + 3 windows x 2 sides for the
texas group (8) = 24 (family agency_meeting_days).

  python3 research/round139_agency_meeting_days.py          # needs data/daily linked -> research/round139_agency_meeting_days.json
"""
import json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import officialdaily  # noqa: E402

COST = 0.002
POWER = ["CEG", "VST", "TLN", "NRG", "PEG", "EXC"]
TEXAS = ["VST", "NRG"]
CHECK = ["CCJ", "UEC", "DNN"]
EXC_END = pd.Timestamp("2022-01-31")
LAST = "2026-12-02"
OUT = os.path.join(HERE, "round139_agency_meeting_days.json")
rng = np.random.default_rng(139)


def dates(prefix):
    cal = json.load(open(os.path.join(HERE, "hunt", "calendar.json")))
    return sorted({e["date"] for e in cal if e["what"].startswith(prefix) and e.get("confirmed") is True and e["date"] <= LAST})


def group_excess(ret, names):
    r = ret[[c for c in names if c in ret.columns]].copy()
    if "EXC" in r.columns:
        r.loc[r.index > EXC_END, "EXC"] = np.nan
    g = r.mean(axis=1, skipna=True)
    return (g - ret["SPY"]).dropna()


def tstat(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if len(x) < 3:
        return float("nan")
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if x.std(ddof=1) > 0 else float("nan")


def summarize(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    return {"n": int(len(x)), "mean_pct": round(100 * x.mean(), 3) if len(x) else None,
            "median_pct": round(100 * float(np.median(x)), 3) if len(x) else None,
            "hit": round(float((x > 0).mean()), 3) if len(x) else None, "t": round(tstat(x), 2)}


def windows(ex, ev_idx):
    """ex: daily excess series (positional). Returns dict window -> array of compounded excess per event."""
    v = ex.values
    out = {"pre5": [], "day0": [], "post5": []}
    for i in ev_idx:
        if i - 6 >= 0:
            out["pre5"].append(np.prod(1 + v[i - 5:i]) - 1)       # sessions T-5..T-1 (bought at close T-6)
        out["day0"].append(v[i])
        if i + 5 < len(v):
            out["post5"].append(np.prod(1 + v[i + 1:i + 6]) - 1)  # sessions T+1..T+5 (bought at close T)
    return {k: np.array(a) for k, a in out.items()}


def era_masks(idx_dates):
    d = pd.DatetimeIndex(idx_dates)
    return {"all": np.ones(len(d), bool), "2016-20": d.year <= 2020, "2021-26": d.year >= 2021}


def vol_test(ex, ev_days, start=None, two_day=False):
    if start is not None:
        ex = ex[ex.index >= pd.Timestamp(start)]
    if two_day:   # meeting day + next session (FERC posts orders after the meeting; press digests them overnight)
        ex = (1 + ex) * (1 + ex.shift(-1)) - 1
        ex = ex.dropna()
    absx = ex.abs()
    is_ev = absx.index.isin(ev_days)
    thu = absx.index.dayofweek == 3
    res = {}
    for era, m in era_masks(absx.index).items():
        ev = absx[is_ev & m]
        ctl_thu = absx[thu & ~is_ev & m]
        ctl_all = absx[~is_ev & m]
        if len(ev) < 5:
            continue
        draws = np.array([rng.choice(ctl_thu.values, len(ev), replace=False).mean() for _ in range(10000)])
        res[era] = {"n_meetings": int(len(ev)), "meeting_abs_pct": round(100 * ev.mean(), 3),
                    "other_thursdays_abs_pct": round(100 * ctl_thu.mean(), 3), "all_other_days_abs_pct": round(100 * ctl_all.mean(), 3),
                    "ratio_vs_thursdays": round(ev.mean() / ctl_thu.mean(), 3),
                    "share_meetings_top_decile": round(float((ev > absx[m].quantile(0.9)).mean()), 3),
                    "perm_p_higher": round(float((draws >= ev.mean()).mean()), 4)}
    return res


def direction(ex, ev_days, name):
    pos = [ex.index.get_loc(d) for d in ev_days if d in ex.index]
    w = windows(ex, pos)
    evd = [ex.index[i] for i in pos]
    res = {}
    for k, arr in w.items():
        dd = evd[:len(arr)] if k != "pre5" else [ex.index[i] for i in pos if i - 6 >= 0]
        dd = dd[:len(arr)]
        res[k] = {}
        for era, m in era_masks(dd).items():
            a = arr[m]
            res[k][era] = {"long_net": summarize(a - COST), "short_net": summarize(-a - COST)}
    return res


def verdict_line(direc):
    winners = []
    for k, v in direc.items():
        for side in ("long_net", "short_net"):
            a, e1, e2 = v["all"][side], v["2016-20"][side], v["2021-26"][side]
            if abs(a["t"] or 0) >= 3 and a["t"] > 0 and (e1["t"] or 0) >= 1.5 and (e2["t"] or 0) >= 1.5:
                winners.append(f"{k} {side}")
    return winners


def main():
    ferc = dates("FERC monthly open meeting")
    puct = dates("Texas PUCT open meeting")
    tick = sorted(set(POWER + TEXAS + CHECK + ["SPY"]))
    ret = officialdaily.load(tick, "2016-01-01", LAST, "ret")
    if ret.empty or "SPY" not in ret.columns:
        sys.exit("price files not linked (data/daily empty)")
    sess = ret.index

    def to_session(ds):
        out = []
        for d in ds:
            j = sess.searchsorted(pd.Timestamp(d))
            if j < len(sess) and (sess[j] - pd.Timestamp(d)).days <= 3:
                out.append(sess[j])
        return sorted(set(out))

    fd, pdays = to_session(ferc), to_session(puct)
    groups = {"power": group_excess(ret, POWER), "texas": group_excess(ret, TEXAS), "check": group_excess(ret, CHECK)}
    out = {"about": __doc__.split("\n\n")[0], "made": "2026-12-03", "cost_round_trip": COST,
           "ferc_meetings_used": len(fd), "ferc_first_last": [str(fd[0].date()), str(fd[-1].date())],
           "puct_meetings_used": len(pdays), "puct_first_last": [str(pdays[0].date()), str(pdays[-1].date())],
           "ferc": {}, "puct": {}}
    for g in ("power", "check"):
        ex = groups[g]
        out["ferc"][g] = {"vol": vol_test(ex, fd), "vol_2day": vol_test(ex, fd, two_day=True), "direction": direction(ex, fd, g)}
    # biggest FERC-day moves for the power group (anecdotes for the desk; which orders they were is not checked here)
    ex = groups["power"]
    fx = ex[ex.index.isin(fd)]
    out["ferc"]["power_biggest_days"] = [{"date": str(d.date()), "excess_pct": round(100 * v, 2)}
                                          for d, v in fx.reindex(fx.abs().sort_values(ascending=False).index)[:10].items()]
    for g in ("texas", "power", "check"):
        ex = groups[g]
        out["puct"][g] = {"vol": vol_test(ex, pdays, start="2021-08-01"), "vol_2day": vol_test(ex, pdays, start="2021-08-01", two_day=True),
                          "direction": direction(ex, pdays, g)}
    out["winners"] = {"ferc_power": verdict_line(out["ferc"]["power"]["direction"]),
                      "ferc_check": verdict_line(out["ferc"]["check"]["direction"]),
                      "puct_texas": "one era only (2021-26), no rule possible"}
    out["variants"] = 24
    json.dump(out, open(OUT, "w"), indent=1)
    print(json.dumps(out, indent=1)[:12000])


if __name__ == "__main__":
    main()
