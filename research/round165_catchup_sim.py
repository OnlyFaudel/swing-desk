"""Round 165 (Improver, Dec 12 2026, imp-20261205-1): catch-up at the close through the whole-account simulator.

Round 155's rule: on a day the other four miners (CCJ NXE UEC DNN UUUU) are up 2%+ on average by 3:45 PM (official
15-minute candles: move from the previous day's last candle to the close of the 3:30-3:45 bar), a miner lagging their
average by 5+ points is bought at the close and sold at the next close. Here it runs inside research/earned_sizing.py
(hook S["extra"]) next to every live rule, with the live sizing (APPROVED: luck-bar tiers from 1/4, caps 20/30/60, 1x
fund, 80% overnight) and with today's fixed sizes (BASE), at 10% and 20% of the account as the rule's tested size.
Proof (next.json): the account is not worse on return and worst drop in both halves (2016-20 from the first 200-day
average, 2021-26), and the rule's own trades survive without UEC and NXE. 2 trials (sizes) in family catch_up.
Run after research/round64_data_official.py.  Output: research/round165_catchup_sim.json
"""
import glob, json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import earned_sizing as es

MINERS = ["CCJ", "NXE", "UEC", "DNN", "UUUU"]
rows = []
for f in sorted(glob.glob(os.path.join(HERE, "..", "data", "candles15", "*.csv.gz"))):
    c = pd.read_csv(f); c = c[c["t"].isin(MINERS)]
    c["d"], c["hm"] = c["ts"].str[:10], c["ts"].str[11:16]
    last = c[c["hm"] <= "15:45"].groupby(["t", "d"])["close"].last().rename("last")
    at = c[c["hm"] == "15:30"].groupby(["t", "d"])["close"].last().rename("p1545")
    rows.append(pd.concat([last, at], axis=1).reset_index())
cd = pd.concat(rows)
last = cd.pivot(index="d", columns="t", values="last"); last.index = pd.to_datetime(last.index)
p1545 = cd.pivot(index="d", columns="t", values="p1545"); p1545.index = pd.to_datetime(p1545.index)
r1545 = (p1545 / last.shift(1) - 1)
r1545 = r1545.mask(r1545.abs() > 0.6).reindex(es.idx)
SIG = {}
for i, d in enumerate(es.idx):
    row = r1545.iloc[i]
    for t in MINERS:
        others = [x for x in MINERS if x != t]
        o = row[others].dropna()
        if len(o) >= 2 and not np.isnan(row[t]) and o.mean() >= 0.02 and row[t] <= o.mean() - 0.05:
            SIG.setdefault(i, []).append(t)
print("signal days", len(SIG), "first", es.idx[min(SIG)].date() if SIG else None)


def rule(size, drop=()):
    def fn(i, held):
        ts = [t for t in SIG.get(i, []) if t not in drop and es.ok.iat[i, es.CI[t]] and es.CI[t] not in held]
        if not ts or i + 1 >= len(es.idx):
            return None
        return [(es.CI[t], size / len(ts)) for t in ts], i + 1
    return fn


es.FAMILY["catchup"] = "catch_up"
n_cu = es.TRIALS.get("catchup") or int((es._LEDGER.get("catch_up") or {}).get("trials") or 13)
es.TRIALS["catchup"] = n_cu + 2
es.BARS["catchup"] = round(max(2.0, np.sqrt(2 * np.log(n_cu + 2))), 2)
APPROVED = dict(es.APPROVED, bars=es.BARS)
RULES = es.ALLR + ("catchup",)


def halves(e):
    out = {}
    for nm, (a, b) in {"2016-20": (None, "2020-12-31"), "2021-26": ("2021-01-01", None), "all": (None, None)}.items():
        w = e.loc[a:b]
        out[nm] = dict(cagr=round(es.cagr(w), 2), worst_drop=round(es.dd(w), 2), end_per_1000=round(1000 * w.iloc[-1] / w.iloc[0]))
    return out


def trades(res):
    tr = res['trades']; tr = tr[tr.rule == "catchup"]
    def s(x):
        n = len(x)
        return dict(n=n, avg_pct=round(x.ret.mean() * 100, 2) if n else None,
                    t=round(float(x.ret.mean() / (x.ret.std(ddof=1) / np.sqrt(n))), 2) if n > 2 else None)
    return {"all": s(tr), "without_UEC_NXE": s(tr[~tr.tk.isin(["UEC", "NXE"])]),
            "2016-20": s(tr[tr.entry <= pd.Timestamp("2020-12-31")]) if len(tr) and not isinstance(tr.entry.iloc[0], str) else s(tr[tr.entry.astype(str) <= "2020-12-31"]),
            "2021-26": s(tr[tr.entry.astype(str) >= "2021-01-01"]), "dollars": round(float((tr.ret * tr.cost).sum()), 1)}


if __name__ == "__main__":
    start = str(max(pd.Timestamp("2016-01-01"), es.sma.first_valid_index()).date())
    out = {"about": __doc__.strip().split("\n")[0], "signal_days": len(SIG), "bar": es.BARS["catchup"], "family_n": es.TRIALS["catchup"], "runs": {}}
    base0 = es.run(start, dict(es.BASE, _used={}))
    out["runs"]["today's sizes"] = {"account": halves(base0['e'])}
    out["runs"]["live sizing (APPROVED)"] = {"account": halves(es.run(start, dict(APPROVED, _used={}, ext_rec=base0['rec']))['e'])}
    for size in (0.10, 0.20):
        ext = {"catchup": rule(size)}
        b = es.run(start, dict(es.BASE, _used={}, extra=ext), rules=RULES)
        out["runs"][f"today's sizes + catch-up {int(size*100)}%"] = {"account": halves(b['e']), "rule": trades(b)}
        a = es.run(start, dict(APPROVED, _used={}, extra=ext, ext_rec=b['rec']), rules=RULES)
        out["runs"][f"live sizing + catch-up {int(size*100)}%"] = {"account": halves(a['e']), "rule": trades(a), "tier_path": a['tlog'].get("catchup")}
    json.dump(out, open(os.path.join(HERE, "round165_catchup_sim.json"), "w"), indent=1, default=str)
    for k, v in out["runs"].items():
        print(f"{k:38s}", {h: (x['cagr'], x['worst_drop']) for h, x in v['account'].items()}, v.get('rule', {}).get('all'), v.get('rule', {}).get('without_UEC_NXE'))
