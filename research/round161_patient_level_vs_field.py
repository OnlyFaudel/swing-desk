"""Round 161 (Improver, Dec 11 2026, imp-20261210-2): Patient Level buys are 0 for 5 live since Dec 4. Is that out of
line with the tested record, and does the record itself beat holding the field (CLAUDE.md Dec 7: skill is an edge over
holding the field, judged on timing and picking by buy day, never the trades' average alone)?

Method: round 147's copy of the live engine (current stop, reward:risk 1.5) on hourly bars built from OFFICIAL
15-minute candles (data/candles15), core 10, 0.1% round trip. For every trade, from its fill bar to its exit bar:
  field   = equal-weight return of the core-10 stocks that traded at both bars (hourly closes; the fill bar's close is
            used as the field's start because the trade's own fill price is inside that bar)
  any     = the field's average return over the same number of hourly bars from any bar (riding the field)
  picking = trade - field          (the stock it chose, against the field on the same hours)
  timing  = field - any            (the hours it chose)
  edge    = trade - any            (timing + picking)
t statistics are clustered by fill day (sum per day). Halves 2016-20 and 2021-26. No look-ahead beyond round 147's.
Run: python3 datarepo.py link ../swing-desk-data ; python3 research/round161_patient_level_vs_field.py
"""
import os, sys, json
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "research"))
import patient
import round147_patient_level_wider_stop as r147

CORE = r147.CORE


def tclus(v, day):
    s = pd.Series(v).groupby(day).sum()
    return float(np.sum(v) / np.sqrt((s ** 2).sum())) if len(s) > 1 else float("nan")


def main():
    hs = {t: h for t, h in r147.hourly().items() if t in CORE}
    closes = pd.DataFrame({t: h.Close for t, h in hs.items()}).sort_index()
    idx = closes.index; pos = {ts: i for i, ts in enumerate(idx)}
    C = closes.values
    rows = []
    for t, h in hs.items():
        hp = patient.prep(h); Z, R = r147.zones(hp)
        for tin, tout, ret, Rm, risk, stopped in r147.simulate(hp, Z, R, r147.adr5(hp), "current", 1.5):
            a, b = pos[tin], pos[tout]
            ok = ~np.isnan(C[a]) & ~np.isnan(C[b])
            field = float(np.mean(C[b][ok] / C[a][ok] - 1)) if ok.any() else np.nan
            j = list(closes.columns).index(t)
            own = float(C[b][j] / C[a][j] - 1 - patient.LIVE["cost_rt"] / 100)
            rows.append((t, tin, b - a, ret, field, stopped, own))
    d = pd.DataFrame(rows, columns=["t", "tin", "bars", "ret", "field", "stopped", "own"]).dropna()
    # riding the field: average equal-weight return over k bars from any bar, k = each trade's own length
    with np.errstate(invalid="ignore"):
        anyk = {}
        for k in sorted(d.bars.unique()):
            if k == 0: anyk[k] = 0.0; continue
            fw = np.nanmean(C[k:] / C[:-k] - 1, axis=1)
            anyk[k] = fw
    # same era as the trade: the any-bar average is taken inside the trade's half
    era = np.where(idx < pd.Timestamp("2021-01-01", tz=idx.tz), "2016-20", "2021-26")
    res = {"what": __doc__.split("\n")[0], "cells": {}}
    for name in ("2016-20", "2021-26", "all"):
        sub = d if name == "all" else d[(d.tin < pd.Timestamp("2021-01-01", tz=idx.tz)) == (name == "2016-20")]
        def anyval(k):
            if k == 0: return 0.0
            fw = anyk[k]; m = np.ones(len(fw), bool) if name == "all" else (era[:len(fw)] == name)
            return float(np.nanmean(fw[m]))
        cache = {k: anyval(k) for k in sub.bars.unique()}
        anyv = sub.bars.map(cache).values
        day = sub.tin.dt.normalize().values
        pick = sub.ret.values - sub.field.values; tim = sub.field.values - anyv; edge = sub.ret.values - anyv
        res["cells"][name] = {
            "n": int(len(sub)), "days": int(len(set(day))), "avg_bars": round(float(sub.bars.mean()), 1),
            "trade_pct": round(float(sub.ret.mean() * 100), 3), "t_trade": round(tclus(sub.ret.values, day), 2),
            "any_pct": round(float(anyv.mean() * 100), 3),
            "picking_pct": round(float(pick.mean() * 100), 3), "t_picking": round(tclus(pick, day), 2),
            "timing_pct": round(float(tim.mean() * 100), 3), "t_timing": round(tclus(tim, day), 2),
            "edge_pct": round(float(edge.mean() * 100), 3), "t_edge": round(tclus(edge, day), 2),
            # independent check: how much of the trade comes from the fill and exit prices inside the bars (a limit
            # buy counted filled on a touch) rather than from the stock's close-to-close move over the same bars
            "fill_adv_pct": round(float((sub.ret - sub.own).mean() * 100), 3),
            "t_fill_adv": round(tclus((sub.ret - sub.own).values, day), 2),
            "edge_cc_pct": round(float((sub.own.values - anyv).mean() * 100), 3),
            "t_edge_cc": round(tclus(sub.own.values - anyv, day), 2),
            "win_pct": round(float((sub.ret > 0).mean() * 100), 1),
            "p_0_of_5": round(float((1 - (sub.ret > 0).mean()) ** 5), 3)}
    json.dump(res, open(os.path.join(ROOT, "research", "round161_patient_level_vs_field.json"), "w"), indent=1)
    for k, v in res["cells"].items(): print(k, v)


if __name__ == "__main__":
    main()
