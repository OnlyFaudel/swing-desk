"""Round 169 (Improver, Dec 13 2026, imp-20261211-1): Patient Levels through the whole-account simulator.

Patient Levels sits at 1/4 size with history_bets 0: its tier is earned from research/earned_records.json, written by the
daily simulator (research/earned_sizing.py), which has no hourly level buys. Round 161 found an edge over the field
(t 5.09 close to close, 6,804 trades) but never reached sizing. Proof asked (next.json): put the hourly level buys, with
the live basket gate and volume filter, into a whole-account run next to the daily rules; ship a history record only if
the account's return rises and its worst drop does not, in both halves.

Trades: round 147's copy of the live engine (current stop, reward:risk 1.5, order rests 35 hourly bars, held up to 21) on
hourly bars from OFFICIAL 15-minute candles (data/candles15), core 10, 0.1% round trip, plus the two live filters
round 147 left out, both judged at the bar the order is armed (only bars already closed):
  basket gate   no new order while the 10-stock basket (equal-weight, chained hourly returns) is below its 70-hour
                average (config sync.pulse_filter)
  volume filter patient.volume_profile(last 140 closed bars, entry)["skip"] (run.py candidates)
Not modelled: the earnings blackout, the skew veto, the agents, the 15:30 last-entry time and the pulse/partner size
multipliers (0.8-1.4x; with the gate on, a buy only happens when the pulse is up).
Account: each trade enters the simulator on its fill day AT ITS FILL PRICE and leaves AT ITS EXIT PRICE (hook added to
earned_sizing.buy: items may carry a price; S["exits"]). Exits are booked on the session after the exit bar (the cash
sits one extra night: conservative on capacity, exact on P&L). Tested size 20% of the account per order (config
paper_unleashed.trade_size_pct), then the live tiers (APPROVED: from 1/4, luck bar of family patient_levels).
2 trials in family patient_levels: tested size 20% and 10%. Halves 2016-20 (from the first 200-day average) and 2021-26.
Run: python3 datarepo.py link ../swing-desk-data ; python3 research/round169_patient_levels_sim.py
"""
import json, os, sys, time
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
import patient
import round147_patient_level_wider_stop as r147

CORE = r147.CORE
P = r147.P


def simulate_armed(h, Z, R, gate, rr=1.5):
    """r147.simulate (stop 'current') that also returns the arming bar, with the basket gate and volume filter applied there."""
    O, H, L, C = (h[c].values for c in ("Open", "High", "Low", "Close"))
    idx = h.index; n = len(h); out_ = []
    i = P["look"] * 2 + P["k"]
    skipped = {"gate": 0, "volume": 0}
    while i < n - 1:
        if Z[i] != Z[i]: i += 1; continue
        prev = C[i - 1]; e = Z[i] * (1 + P["front"] / 100); s = Z[i] * (1 - P["pad"] / 100)
        if not (s < e) or R[i] - e < rr * (e - s) or e >= prev: i += 1; continue
        g = gate.get(idx[i - 1])
        if g is False:
            skipped["gate"] += 1; i += 1; continue
        vp = patient.volume_profile(h.iloc[max(0, i - 140):i], e)
        if vp and vp.get("skip"):
            skipped["volume"] += 1; i += 1; continue
        f = None
        for j in range(i, min(i + P["valid"], n)):
            if L[j] <= e: f = j; break
        if f is None: i += 1; continue
        ep = min(e, O[f]); risk = ep - s; out = None
        if risk <= 0: i += 1; continue
        for j in range(f, min(f + P["maxh"], n)):
            if L[j] <= s: out = (min(s, O[j] if j > f else ep), j); break
            if H[j] >= R[i] and j > f: out = (max(R[i], O[j]), j); break
        if out is None: j = min(f + P["maxh"], n - 1); out = (C[j], j)
        ret = out[0] / ep - 1 - P["cost_rt"] / 100
        out_.append((idx[f], idx[out[1]], float(ret), float(ep), float(out[0])))
        i = out[1] + 1
    return out_, skipped


def build():
    hs = {t: h for t, h in r147.hourly().items() if t in CORE}
    closes = pd.DataFrame({t: h.Close for t, h in hs.items()}).sort_index()
    r = closes.pct_change(fill_method=None).mean(axis=1).fillna(0)
    basket = (1 + r).cumprod(); avg = basket.rolling(70).mean()
    gate = {ts: (bool(b > a) if a == a else None) for ts, b, a in zip(basket.index, basket.values, avg.values)}
    rows, sk = [], {"gate": 0, "volume": 0}
    for t, h in hs.items():
        hp = patient.prep(h); Z, R = r147.zones(hp)
        tr, s_ = simulate_armed(hp, Z, R, gate)
        sk = {k: sk[k] + s_[k] for k in sk}
        rows += [(t, a, b, ret, ep, xp) for a, b, ret, ep, xp in tr]
    d = pd.DataFrame(rows, columns=["t", "tin", "tout", "ret", "ep", "xp"])
    return d, sk


def tstat(x):
    x = np.asarray(x, float); n = len(x)
    return round(float(x.mean() / (x.std(ddof=1) / np.sqrt(n))), 2) if n > 2 else None


def to_days(d, es):
    """trade -> (entry day index, exit day index) on the simulator's daily index; drops trades off the index."""
    di = {ts: k for k, ts in enumerate(es.idx)}
    a = d.tin.dt.tz_localize(None).dt.normalize().map(di); b = d.tout.dt.tz_localize(None).dt.normalize().map(di)
    d = d.assign(i_in=a, i_out=b).dropna(subset=["i_in", "i_out"])
    return d.astype({"i_in": int, "i_out": int})


def rule(d, es, size):
    by = {}
    for r in d.itertuples():
        if r.t in es.CI:
            by.setdefault(r.i_in, []).append(r)
    EXIT = {}

    def fn(i, held):
        items, seen = [], set()
        for r in by.get(i, []):
            j = es.CI[r.t]
            if j in held or j in seen or not es.ok.iat[i, j]:
                continue
            seen.add(j); EXIT[(j, i)] = (r.i_out, r.xp); items.append((j, size, r.ep))
        return (items, max(EXIT[(j_, i)][0] for j_, _, _ in items)) if items else None

    def xf(p, i):
        xi, xp = EXIT[(p['j'], p['i'])]
        return ("sell", xp) if (i >= xi and i > p['i']) else "hold"
    return fn, xf


if __name__ == "__main__":
    t0 = time.time()
    d, sk = build()
    print("trades", len(d), "skipped", sk, round(time.time() - t0), "s")
    import earned_sizing as es
    d = to_days(d, es)
    day = d.tin.dt.tz_localize(None).dt.normalize()
    own = {}
    for nm, m in (("2016-20", day < "2021-01-01"), ("2021-26", day >= "2021-01-01"), ("all", day == day)):
        s_ = d[m].groupby(day[m]).ret.sum()
        own[nm] = dict(n=int(m.sum()), days=len(s_), avg_pct=round(float(d[m].ret.mean() * 100), 3),
                       t_day=round(float(s_.sum() / np.sqrt((s_ ** 2).sum())), 2), won_pct=round(float((d[m].ret > 0).mean() * 100), 1))
    print("filtered trades", own)
    es.FAMILY["level"] = "patient_levels"
    n0 = int((es._LEDGER.get("patient_levels") or {}).get("trials") or 0)
    es.TRIALS["level"] = n0 + 2
    es.BARS["level"] = round(max(2.0, np.sqrt(2 * np.log(n0 + 2))), 2)
    APPROVED = dict(es.APPROVED, bars=es.BARS)
    RULES = es.ALLR + ("level",)

    def halves(e):
        out = {}
        for nm, (a, b) in {"2016-20": (None, "2020-12-31"), "2021-26": ("2021-01-01", None), "all": (None, None)}.items():
            w = e.loc[a:b]
            out[nm] = dict(cagr=round(es.cagr(w), 2), worst_drop=round(es.dd(w), 2))
        return out

    def ruletr(res):
        tr = res['trades']; tr = tr[tr.rule == "level"]
        e_ = pd.to_datetime(tr.entry)
        return {h: dict(n=int(m.sum()), avg_pct=round(float(tr[m].ret.mean() * 100), 3) if m.sum() else None, t=tstat(tr[m].ret),
                        dollars_per_1000=round(float((tr[m].ret * tr[m].cost).sum()), 1))
                for h, m in (("2016-20", e_ < "2021-01-01"), ("2021-26", e_ >= "2021-01-01"))}
    start = str(max(pd.Timestamp("2016-01-01"), es.sma.first_valid_index()).date())
    out = {"about": __doc__.strip().split("\n")[0], "start": start, "skipped_at_arming": sk, "trades_with_live_filters": own,
           "bar": es.BARS["level"], "family_n": es.TRIALS["level"], "runs": {}}
    base0 = es.run(start, dict(es.BASE, _used={}))
    out["runs"]["today's sizes"] = {"account": halves(base0['e'])}
    a0 = es.run(start, dict(APPROVED, _used={}, ext_rec=base0['rec']))
    out["runs"]["live sizing (APPROVED)"] = {"account": halves(a0['e'])}
    for size in (0.20, 0.10):
        fn, xf = rule(d, es, size)
        b = es.run(start, dict(es.BASE, _used={}, extra={"level": fn}, exits={"level": xf}), rules=RULES)
        out["runs"][f"today's sizes + levels {int(size*100)}%"] = {"account": halves(b['e']), "rule": ruletr(b)}
        fn, xf = rule(d, es, size)
        a = es.run(start, dict(APPROVED, _used={}, extra={"level": fn}, exits={"level": xf}, ext_rec=b['rec']), rules=RULES)
        rec = np.array([x for _, x in b['rec']['level']])
        out["runs"][f"live sizing + levels {int(size*100)}%"] = {"account": halves(a['e']), "rule": ruletr(a), "tier_path": a['tlog'].get("level"),
                                                               "record": dict(bets=len(rec), avg_pct=round(float(rec.mean() * 100), 3), t=tstat(rec),
                                                                              won_pct=round(float((rec > 0).mean() * 100), 1))}
    json.dump(out, open(os.path.join(HERE, "round169_patient_levels_sim.json"), "w"), indent=1, default=str)
    for k, v in out["runs"].items():
        print(f"{k:34s}", {h: (x['cagr'], x['worst_drop']) for h, x in v['account'].items()}, v.get('rule'), v.get('record'))
    print(round(time.time() - t0), "s")
