"""Round 182 (Night Shift, Dec 21 2026): the red team's Dec 20 idea. "Test on history a rule of one combined cap on the power
trio plus SMR and NNE (the AI-power bet), say 20% of the account, measured against the worst 5% of 5-day outcomes. Check the
cost: capping can block good bets."

Written before the first run:
  Account   research/earned_sizing.py with the APPROVED live settings (tiers + caps 20/30/60, 1x S&P fund, 80% overnight),
            official prices from Oct 2016, 0.2% round-trip costs. The cap is added at the buy (and at the slot swap): a buy may
            only bring the group's open lots up to CAP of the account; nothing is force-sold. Tier records are unchanged (they
            grade every signal).
  Primary   CEG VST TLN SMR NNE at 20%. It helps only if the average of the worst 5% of 5-day account outcomes is better in
            BOTH halves (2016-20, 2021-26), the worst drop is no deeper, and the yearly return falls by less than 0.5 points.
  Others    the same five at 10%, 15%, 30%; plus OKLO (which the idea leaves out) at 10%, 15%, 20%, 30%. 8 variants in all.
  Luck      the same 20% cap on 12 random five-stock groups of our own list: is the gain about THIS group?
  One bet?  daily correlations inside the five vs each with our other names, 2024-06 on (NNE listed May 2024).
Limits: SMR has prices only from Dec 2020 and NNE from May 2024, CEG from Feb 2022, so 2016-20 tests VST and TLN alone. The
simulator holds the coded rules only, not the agents' own picks, team book or Patient Levels.

Result: rejected. The five together averaged 1.7% of the account and passed 20% on 5-6 days in ten years; the 20% cap trimmed
3 buys on 2 days (Jul 31 2024, Dec 17 2026) and changed nothing measurable (worst-5% 5-day outcome 2021-26 -3.24% -> -3.23%,
2016-20 identical). Tighter caps cut the AI-power rule, which earns: 10% costs 0.95 points a year in 2021-26 (weekly t -1.8) for
0.05 points of tail. The random-group check says nothing: a 20% cap never touched any of the 12 groups (cut from 40 for time)."""
import json, os, sys
from multiprocessing import Pool
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import earned_sizing as E
src = open(os.path.join(HERE, "earned_sizing.py")).read()
src = src[src.index("def run(start, S"):src.index("def part_lot(")]
def sub(a, b):
    global src
    assert src.count(a) == 1, (src.count(a), a); src = src.replace(a, b)
sub("        def buy(j, frac, k, x=None", """        def groom(j, freed=None):
            if not S.get("grp") or COLS[j] not in S["grp"]:
                return np.inf
            return S["gcap"] * val - sum(lotval(p) for p in pos if COLS[p['j']] in S["grp"] and p is not freed)

        def buy(j, frac, k, x=None""")
sub("want = min(val * frac * bk, limit, room(k))",
    "want0 = min(val * frac * bk, limit, room(k)); want = min(want0, groom(j)); S['_cut'].append((d, k, COLS[j], max(0.0, want0 - max(0.0, want)) / val)) if want0 >= 5 and want < want0 else None")
sub('min(room("sharp", lotval(p)), ', 'min(groom(j, p), room("sharp", lotval(p)), ')
sub("expo.append(ex / val)", "S['_g'].append(sum(lotval(p) for p in pos if COLS[p['j']] in S['watch']) / val); expo.append(ex / val)")
exec(src, E.__dict__)
FIVE = ("CEG", "VST", "TLN", "SMR", "NNE"); START = str(E.sma.first_valid_index().date())
H = {"2016-20": (START, "2020-12-31"), "2021-26": ("2021-01-01", "2026-12-31"), "all": (START, "2026-12-31")}
UNC = None
def go(a):
    grp, cap = a
    S = dict(E.APPROVED, _used={}, ext_rec=UNC, grp=grp, gcap=cap, _cut=[], _g=[], watch=grp or FIVE)
    r = E.run(START, S); e = r["e"]; o = {}
    for h, (x, y) in H.items():
        w = e.loc[x:y]; f = (w.shift(-5) / w - 1).dropna() * 100; q = f.quantile(.05)
        o[h] = dict(cagr=round(E.cagr(w), 2), dd=round(E.dd(w), 2), es5=round(f[f <= q].mean(), 3), q5=round(q, 3), worst5=round(f.min(), 2))
    cut = pd.DataFrame(S["_cut"], columns=["d", "rule", "tk", "cut"])
    o["cuts"] = dict(n=len(cut), days=int(cut.d.nunique()), by_rule=cut.rule.value_counts().to_dict(), by_tk=cut.tk.value_counts().to_dict(),
                     avg_cut_pct=round(cut["cut"].mean() * 100, 1) if len(cut) else 0)
    g = pd.Series(S["_g"], index=e.index) * 100
    o["group_weight"] = dict(avg=round(g.mean(), 2), max=round(g.max(), 1), days_over_10=int((g > 10).sum()), days_over_20=int((g > 20).sum()), days=len(g),
                             over20_by_year={str(k): int(v) for k, v in (g > 20).groupby(g.index.year).sum().items() if v})
    o["_e"] = e; return a, o
if __name__ == "__main__":
    UNC = E.run(START, dict(E.BASE, _used={}, _cut=[], _g=[], watch=FIVE))["rec"]
    G = {"five": FIVE, "five+OKLO": FIVE + ("OKLO",)}
    jobs = [(None, 1.0)] + [(G["five"], c) for c in (.2, .1, .15, .3)] + [(G["five+OKLO"], c) for c in (.1, .15, .2, .3)]
    rng = np.random.default_rng(182); pool_ = [t for t in E.U if t not in FIVE and t in E.CI]
    rnd = [(tuple(sorted(rng.choice(pool_, 5, replace=False))), .2) for _ in range(12)]
    with Pool(os.cpu_count()) as p:      # fork: the children read UNC
        res = p.map(go, jobs + rnd, chunksize=1)
    base = res[0][1]; out = {"start": START, "end": str(E.idx[-1].date()), "variants": {}, "random20": []}
    be = base["_e"]
    for (grp, cap), o in res[:len(jobs)]:
        w = (o["_e"].pct_change(5) - be.pct_change(5)).iloc[5::5].dropna() * 100
        o["t_weekly_diff"] = round(w.mean() / (w.std(ddof=1) / np.sqrt(len(w))), 2) if w.std() > 0 else None
        nm = "today (no group cap)" if not grp else f"{'five+OKLO' if len(grp) == 6 else 'five'} {int(cap * 100)}%"
        out["variants"][nm] = {k: v for k, v in o.items() if k != "_e"}
        print(nm, json.dumps(out["variants"][nm]))
    for (grp, cap), o in res[len(jobs):]:
        out["random20"].append(dict(grp=grp, n=o["cuts"]["n"], **{f"{h}_{m}": round(o[h][m] - base[h][m], 3) for h in H for m in ("cagr", "dd", "es5")}))
    d = pd.DataFrame(out["random20"]); print(d.drop(columns="grp").describe().round(3).to_string())
    r = E.R.loc["2024-06-01":]; o_ = [t for t in E.NUC + ["OKLO"] if t not in FIVE]
    c = r[list(FIVE) + o_].corr(); inn = c.loc[list(FIVE), list(FIVE)].where(~np.eye(5, dtype=bool)).stack()
    out["corr"] = dict(inside_five=round(inn.mean(), 2), trio=round(c.loc["CEG", ["VST", "TLN"]].mean(), 2), smr_nne=round(c.loc["SMR", "NNE"], 2),
                       trio_vs_smr_nne=round(c.loc[["CEG", "VST", "TLN"], ["SMR", "NNE"]].values.mean(), 2), smr_nne_vs_oklo=round(c.loc[["SMR", "NNE"], "OKLO"].mean(), 2),
                       smr_nne_vs_uranium=round(c.loc[["SMR", "NNE"], ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU"]].values.mean(), 2),
                       trio_vs_uranium=round(c.loc[["CEG", "VST", "TLN"], ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU"]].values.mean(), 2))
    print(out["corr"]); json.dump(out, open(os.path.join(HERE, "round182_ai_power_cap.json"), "w"), indent=1, default=float)
