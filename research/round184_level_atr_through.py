"""Round 184 (Night Shift, Dec 21 2026): the mistakes review's Dec 11 idea for Patient Levels, its two parts kept apart.
"Skip a level buy when the stop is under 1.5x the stock's average daily range (ATR) below entry, or when the fill is
'traded through' the zone (price already under the support level). Otherwise widen the stop to 1.5x ATR and size down so
the dollar risk stays the same." Passes only if R per trade rises AND the share stopped out within a day falls in both eras,
with no loss in account return. (Round 147 already rejected a wider stop that also had to clear reward:risk 2.)

Method: round 169's copy of the live engine WITH its two live filters (basket gate, volume), hourly bars built from official
15-minute candles, core ten, 0.1% round trip, 2016-20 and 2021-26, t-stats clustered by entry day. ATR = 14-session average
true range of the sessions BEFORE the arming bar, over the last close. A stop touched inside a bar counts before the target.
Variants (6 besides today's rule):
  skip_gap    traded through, as knowable at the fill: the bar opens already under the support level -> no buy
  sell_break  traded through, one hour later: the fill bar closes under the support level -> sell at that close
  atr_skip15  arm only if today's stop is at least 1.5x ATR below entry (the idea as written)
  atr_skip05  the same at 0.5x ATR (a filter that still leaves trades)
  atr_stop    same buys, exit stop 1.5x ATR below entry, size x (today's risk / new risk): same dollar risk
  both        skip_gap + atr_stop (the idea without the filter that removes everything)
Whole account: earned_sizing's simulator at today's sizes (BASE), levels at 20% of the account a trade (atr_stop scaled down).
Not modelled: earnings blackout, skew veto, agents, 15:30 last-entry time (same for every variant).
Run: python3 datarepo.py link ../swing-desk-data ; python3 research/round184_level_atr_through.py
"""
import json, os, sys, time
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
import patient
import round147_patient_level_wider_stop as r147
import round169_patient_levels_sim as r169
P, CORE = r147.P, r147.CORE
VARS = ["today", "skip_gap", "sell_break", "atr_skip15", "atr_skip05", "atr_stop", "both"]
COLS = ["t", "tin", "tout", "ret", "ep", "xp", "risk0", "risk", "stopped", "days", "gap", "atr"]


def atr14(h):
    day = h.index.normalize()
    d = h.groupby(day).agg(H=("High", "max"), L=("Low", "min"), C=("Close", "last")); pc = d.C.shift()
    tr = pd.concat([d.H - d.L, (d.H - pc).abs(), (d.L - pc).abs()], axis=1).max(axis=1)
    return (tr.rolling(14).mean() / d.C).shift(1).reindex(day).values


def sim(t, h, Z, R, atr, gate, vskip, v):
    O, H, L, C = (h[c].values for c in ("Open", "High", "Low", "Close"))
    idx = h.index; n = len(h); out_ = []; dayno = pd.factorize(idx.normalize())[0]
    i = P["look"] * 2 + P["k"]
    while i < n - 1:
        if Z[i] != Z[i] or atr[i] != atr[i]: i += 1; continue
        prev = C[i - 1]; e = Z[i] * (1 + P["front"] / 100); s0 = Z[i] * (1 - P["pad"] / 100)
        if R[i] - e < 1.5 * (e - s0) or e >= prev or gate.get(idx[i - 1]) is False: i += 1; continue
        need = {"atr_skip15": 1.5, "atr_skip05": 0.5}.get(v)
        if need and (e - s0) / e < need * atr[i]: i += 1; continue
        if i not in vskip:
            vp = patient.volume_profile(h.iloc[max(0, i - 140):i], e); vskip[i] = bool(vp and vp.get("skip"))
        if vskip[i]: i += 1; continue
        f = next((j for j in range(i, min(i + P["valid"], n)) if L[j] <= e), None)
        if f is None: i += 1; continue
        gap = O[f] < Z[i]
        if gap and v in ("skip_gap", "both"): i = f + 1; continue
        ep = min(e, O[f]); r0 = ep - s0
        if r0 <= 0: i += 1; continue
        s = min(s0, ep * (1 - 1.5 * atr[i])) if v in ("atr_stop", "both") else s0
        out = None
        for j in range(f, min(f + P["maxh"], n)):
            if L[j] <= s: out = (min(s, O[j] if j > f else ep), j, True); break
            if H[j] >= R[i] and j > f: out = (max(R[i], O[j]), j, False); break
            if v == "sell_break" and j == f and C[j] < Z[i]: out = (C[j], j, False); break
        if out is None: j = min(f + P["maxh"], n - 1); out = (C[j], j, False)
        out_.append((t, idx[f], idx[out[1]], float(out[0] / ep - 1 - P["cost_rt"] / 100), float(ep), float(out[0]), r0 / ep,
                     (ep - s) / ep, out[2], int(dayno[out[1]] - dayno[f]), bool(gap), float(atr[i])))
        i = out[1] + 1
    return out_


def tday(d, x):
    s = x.groupby(d.tin.dt.normalize()).sum()
    return round(float(s.sum() / np.sqrt((s ** 2).sum())), 2) if len(s) > 5 else None


def summ(d):
    if len(d) < 5: return {"n": len(d)}
    R_ = d.ret / d.risk; c = (R_[d.tout.sort_values().index]).cumsum().values
    return dict(n=len(d), avg_R=round(float(R_.mean()), 3), t_R=tday(d, R_), avg_ret_pct=round(float(d.ret.mean() * 100), 3),
                t_ret=tday(d, d.ret), sum_R=round(float(R_.sum()), 1), worst_run_R=round(float((np.maximum.accumulate(np.r_[0, c]) - np.r_[0, c]).max()), 1),
                stopped_pct=round(float(d.stopped.mean() * 100), 1), stopped_same_or_next_day_pct=round(float((d.stopped & (d.days <= 1)).mean() * 100), 1),
                risk_pct=round(float(d.risk.mean() * 100), 2))


if __name__ == "__main__":
    t0 = time.time()
    hs = {t: h for t, h in r147.hourly().items() if t in CORE}
    cl = pd.DataFrame({t: h.Close for t, h in hs.items()}).sort_index()
    b = (1 + cl.pct_change(fill_method=None).mean(axis=1).fillna(0)).cumprod(); a = b.rolling(70).mean()
    gate = {ts: (bool(x > y) if y == y else None) for ts, x, y in zip(b.index, b.values, a.values)}
    rows = {v: [] for v in VARS}
    for t, h in hs.items():
        hp = patient.prep(h); Z, R = r147.zones(hp); at = atr14(hp); vs = {}
        for v in VARS: rows[v] += sim(t, hp, Z, R, at, gate, vs, v)
    D = {v: pd.DataFrame(x, columns=COLS) for v, x in rows.items()}
    print("trades built", round(time.time() - t0), "s", flush=True)
    res = {"about": __doc__.split("\n")[0], "variants": len(VARS) - 1, "per_trade": {}, "account": {}}
    ERAS = {"2016-20": ("2016", "2021"), "2021-26": ("2021", "2027")}
    cut = lambda d, k: d[(d.tin >= pd.Timestamp(ERAS[k][0])) & (d.tin < pd.Timestamp(ERAS[k][1]))] if len(d) else d
    for v, d in D.items():
        for k in ERAS: res["per_trade"][f"{v}|{k}"] = summ(cut(d, k)); print(v, k, res["per_trade"][f"{v}|{k}"], flush=True)
    base = D["today"]; res["split_of_todays_trades"] = {}
    for k in ERAS:
        d = cut(base, k); q = d.risk0 / d.atr
        res["split_of_todays_trades"][k] = dict(opened_under_support=summ(d[d.gap]), other=summ(d[~d.gap]),
            stop_over_atr={"median": round(float(q.median()), 2), "max": round(float(q.max()), 2)},
            by_stop_over_atr_third={n_: summ(d[m]) for n_, m in (("tightest", q <= q.quantile(1/3)), ("middle", (q > q.quantile(1/3)) & (q <= q.quantile(2/3))), ("widest", q > q.quantile(2/3)))})
    # leave the best stock out
    res["less_best"] = {}
    for k in ERAS:
        best = cut(base, k).groupby("t").ret.sum().idxmax()
        res["less_best"][k] = dict(left_out=best, **{v: summ(cut(d, k)[cut(d, k).t != best]) for v, d in D.items() if len(d)})
    json.dump(res, open(os.path.join(HERE, "round184_level_atr_through.json"), "w"), indent=1, default=str)
    print(json.dumps(res["split_of_todays_trades"], indent=0), flush=True)
    import earned_sizing as es
    es.FAMILY["level"] = "patient_levels"; es.TRIALS["level"] = 50; es.BARS["level"] = 2.8
    start = str(max(pd.Timestamp("2016-01-01"), es.sma.first_valid_index()).date())
    def acct(e):
        o = {}
        for nm, (x, y) in {"2016-20": (None, "2020-12-31"), "2021-26": ("2021-01-01", None)}.items():
            w = e.loc[x:y]; o[nm] = [round(es.cagr(w), 2), round(es.dd(w), 2)]
        return o
    for v in ("today", "skip_gap", "sell_break", "atr_stop", "both"):
        d = r169.to_days(D[v], es); by = {}; EXIT = {}
        for r in d.itertuples(): by.setdefault(r.i_in, []).append(r)
        def fn(i, held):
            items, seen = [], set()
            for r in by.get(i, []):
                if r.t not in es.CI: continue
                j = es.CI[r.t]
                if j in held or j in seen or not es.ok.iat[i, j]: continue
                seen.add(j); EXIT[(j, i)] = (r.i_out, r.xp); items.append((j, 0.20 * r.risk0 / r.risk, r.ep))
            return (items, max(EXIT[(j_, i)][0] for j_, _, _ in items)) if items else None
        def xf(p, i):
            xi, xp = EXIT[(p['j'], p['i'])]
            return ("sell", xp) if (i >= xi and i > p['i']) else "hold"
        o = es.run(start, dict(es.BASE, _used={}, extra={"level": fn}, exits={"level": xf}), rules=es.ALLR + ("level",))
        res["account"][v] = acct(o['e']); print(v, "account [CAGR, worst drop]", res["account"][v], round(time.time() - t0), "s", flush=True)
        json.dump(res, open(os.path.join(HERE, "round184_level_atr_through.json"), "w"), indent=1, default=str)
