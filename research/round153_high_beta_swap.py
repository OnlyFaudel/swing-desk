"""Round 153 (Improver, 2026-12-05): bigger swingers on the days our rebound rules already buy (queue imp-20261203-swing,
family high_beta_swap). Faudel, Dec 3: "on the days our rules already buy the group (panic rebound, sharp drop,
Thanksgiving), would buying the highest-swing names (UUUU often moves about 2x CCJ, both ways) have made more after
costs, and how much worse were the bad days?"

The whole-account simulator is research/earned_sizing.py, loaded here unchanged except for three pick hooks (panic,
sharp, tg); with no variant set the hooks return the rule's own picks. Official prices only
(research/round64_data_official.py builds the /tmp files from data/daily). Swing is known beforehand: the 60 sessions
ending the day BEFORE the buy (beta to the equal-weight basket of our 10 names, or the average absolute daily move).

8 variants, fixed up front (bar = max(2, sqrt(2 ln 8)) = 2.04):
  rank_beta       panic and sharp: among the names that qualify, fill the slots by highest beta (not by the day's drop)
  rank_range      the same, ranked by average absolute daily move
  top2_beta       panic and sharp: only the 2 highest-beta qualifiers, at the dollars the rule would have spent
  swingweight     the rule's own picks, dollars in proportion to beta, same total
  same_risk       rank_beta's picks, each at its size divided by its beta (never more than its normal size)
  swap_any_beta   on a day the rule buys anything: buy the highest-beta of our 10 names instead (qualifying or not), same dollars
  tg_top3_beta    Thanksgiving: the 3 highest-beta names instead of all 10, same dollars
  tg_swingweight  Thanksgiving: all names, dollars in proportion to beta
Evidence: (1) per signal day, variant minus the rule's own picks (account points at the tested size, 0.2% round trip,
the rule's own exit), t by day and by ISO week, whole period and both halves (the simulator starts 2016-10-17, so the
first half is 2016-10 to 2020); (2) the whole account, 2019-26, live settings (APPROVED: luck-bar tiers, caps, 1x fund);
(3) an independent rebuild of (1) for the best variant from officialdaily.load "ret".
Output: research/round153_high_beta_swap.json (statistics only). Run: python3 research/round153_high_beta_swap.py
"""
import json
import math
import os
import sys
import time
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
SRC = open(os.path.join(HERE, "earned_sizing.py")).read().split('if __name__ == "__main__":')[0]
SRC = SRC.replace("os.path.dirname(os.path.abspath(__file__))", repr(HERE))
PATCHES = [
    ('            buy_idea("panic", items)\n',
     '            items = HOOK_PANIC(i, items, [j for _, j in sorted(hits)], [j for _, j in sorted(fill)], max(0, 3 - npan), held, S)\n'
     '            buy_idea("panic", items)\n'),
    ("            ssz = lambda j: (0.15 if r5.iat[i, j] <= -0.20 else 0.10) * P['ssize']\n"
     '            buy_idea("sharp", [(j, ssz(j)) for j in cl_[:max(0, SLOTS - ns)]])\n'
     "            for j in cl_[max(0, SLOTS - ns):]:\n",
     "            ssz = lambda j: (0.15 if r5.iat[i, j] <= -0.20 else 0.10) * P['ssize']\n"
     "            sitems, rest = HOOK_SHARP(i, c1, c2, max(0, SLOTS - ns), ssz, held, S)\n"
     '            buy_idea("sharp", sitems)\n'
     "            for j in rest:\n"),
    ("                buy_idea(\"tg\", [(j, P['tgsize'] / len(js)) for j in js], i + 2)\n",
     "                buy_idea(\"tg\", HOOK_TG(i, [(j, P['tgsize'] / len(js)) for j in js], S), i + 2)\n"),
]
for a, b in PATCHES:
    assert SRC.count(a) == 1, a
    SRC = SRC.replace(a, b)
exec(compile(SRC, "earned_sizing_hooked", "exec"), globals())

VNAMES = ["rank_beta", "rank_range", "top2_beta", "swingweight", "same_risk", "swap_any_beta", "tg_top3_beta", "tg_swingweight"]
BAR = round(max(2.0, math.sqrt(2 * math.log(len(VNAMES)))), 2)
NJ = [CI[t] for t in NUC if t in CI]
_B = R[NUC].mean(axis=1)
BETA = (R.rolling(60, min_periods=40).cov(_B).div(_B.rolling(60, min_periods=40).var(), axis=0)).shift(1).values
RNG = R.abs().rolling(60, min_periods=40).mean().shift(1).values
LOG = []


def sw(i, j, kind="beta"):
    v = (BETA if kind == "beta" else RNG)[i, j]
    return v if v == v else -9.0


def by(js, i, kind="beta"):
    return sorted(js, key=lambda j: -sw(i, j, kind))


def bw(i, j):
    v = BETA[i, j]
    return max(0.1, v) if v == v else 1.0


def psz(i, j):
    vx = vix.iloc[i]; s = 1 if (vx < 25 or vx >= 40) else -1
    s += 1 if R.iat[i, j] <= -0.08 else (-1 if R.iat[i, j] > -0.05 else 0)
    step = [10, 15, 25, 40, 50][max(0, min(4, 2 + s))] if above.iloc[i] else 10
    return min(step, P['pcap']) / 100 * P['psize']


def _variants(i, base, order_beta, order_rng, n, szf, held):
    """every variant's items for one panic or sharp signal; order_*: the qualifiers re-ranked (first n, minus held)"""
    tot = sum(f for _, f in base)
    rb = [j for j in order_beta[:n] if j not in held]
    rr = [j for j in order_rng[:n] if j not in held]
    out = {"rank_beta": [(j, szf(j)) for j in rb], "rank_range": [(j, szf(j)) for j in rr]}
    t2 = rb[:2]
    out["top2_beta"] = [(j, tot / len(t2)) for j in t2] if (t2 and base) else []
    w = [bw(i, j) for j, _ in base]
    out["swingweight"] = [(j, tot * x / sum(w)) for (j, _), x in zip(base, w)] if base else []
    out["same_risk"] = [(j, szf(j) * min(1.0, 1.0 / bw(i, j))) for j in rb]
    top = [j for j in by([j for j in NJ if ok.iat[i, j] and j not in held], i) if sw(i, j) > -9][:len(base)]
    out["swap_any_beta"] = [(j, tot / len(top)) for j in top] if (top and base) else list(base)
    out["tg_top3_beta"] = list(base); out["tg_swingweight"] = list(base)
    return out


def HOOK_PANIC(i, items, hits, fill, n, held, S):
    v = _variants(i, items, by(hits, i) + by(fill, i), by(hits, i, "rng") + by(fill, i, "rng"), n, lambda j: psz(i, j), held)
    if S.get("log"):
        LOG.append((i, "panic", list(items), v))
    return v[S["variant"]] if S.get("variant") else items


def HOOK_SHARP(i, c1, c2, n, ssz, held, S):
    base_order = c1 + c2
    base = [(j, ssz(j)) for j in base_order[:n]]
    ob, orr = by(c1, i) + by(c2, i), by(c1, i, "rng") + by(c2, i, "rng")
    v = _variants(i, base, ob, orr, n, ssz, held)
    if S.get("log"):
        LOG.append((i, "sharp", list(base), v))
    name = S.get("variant")
    if not name:
        return base, base_order[n:]
    order = {"rank_beta": ob, "rank_range": orr, "top2_beta": ob, "same_risk": ob}.get(name, base_order)
    bought = {j for j, _ in v[name]}
    return v[name], [j for j in order[n:] if j not in bought]


def HOOK_TG(i, items, S):
    tot = sum(f for _, f in items)
    top = [j for j, _ in sorted(items, key=lambda z: -sw(i, z[0]))][:3]
    w = [bw(i, j) for j, _ in items]
    v = {k: list(items) for k in VNAMES}
    v["tg_top3_beta"] = [(j, tot / len(top)) for j in top]
    v["tg_swingweight"] = [(j, tot * x / sum(w)) for (j, _), x in zip(items, w)]
    if S.get("log"):
        LOG.append((i, "tg", list(items), v))
    return v[S["variant"]] if S.get("variant") else items


CA = C.values


def fwd(rule, i, j, cost=0.002):
    """the rule's own exit on closes, after costs"""
    e = CA[i, j]; tp, hold = {"panic": (P['ptp'], P['phold']), "sharp": (P['stp'], P['shold']), "tg": (9e9, 2)}[rule]
    px = e
    for k in range(1, int(hold) + 1):
        if i + k >= len(CA):
            break
        c = CA[i + k, j]
        if c != c:
            continue
        px = c
        if c >= e * (1 + tp):
            break
    return px * (1 - cost / 2) / (e * (1 + cost / 2)) - 1


def tstat(xs):
    xs = np.array(xs, float); n = len(xs)
    if n < 3 or xs.std(ddof=1) == 0:
        return None
    return round(float(xs.mean() / (xs.std(ddof=1) / np.sqrt(n))), 2)


def paired(log, name, rules, retf=fwd):
    rows = []
    for i, rule, base, v in log:
        if rule not in rules or not (base or v[name]):
            continue
        b = sum(f * retf(rule, i, j) for j, f in base); x = sum(f * retf(rule, i, j) for j, f in v[name])
        fb, fx = sum(f for _, f in base), sum(f for _, f in v[name])
        rows.append((idx[i], rule, b * 100, x * 100, sorted(j for j, _ in base) != sorted(j for j, _ in v[name]) or
                     any(abs(f1 - f2) > 1e-9 for (_, f1), (_, f2) in zip(sorted(base), sorted(v[name]))),
                     b / fb * 100 if fb else np.nan, x / fx * 100 if fx else np.nan,
                     sum(f * bw(i, j) for j, f in base) / fb if fb else np.nan, sum(f * bw(i, j) for j, f in v[name]) / fx if fx else np.nan))
    df = pd.DataFrame(rows, columns=["d", "rule", "base", "var", "differs", "base_ret", "var_ret", "base_beta", "var_beta"])
    df["diff"] = df["var"] - df["base"]
    out = {}
    for lab, a, b in (("whole", "2016-01-01", "2026-12-31"), ("2016-20", "2016-01-01", "2020-12-31"), ("2021-26", "2021-01-01", "2026-12-31")):
        w = df[(df.d >= a) & (df.d <= b)]
        wk = w.groupby([w.d.dt.isocalendar().year, w.d.dt.isocalendar().week])["diff"].sum()
        out[lab] = dict(days=len(w), differs=int(w.differs.sum()), base_avg=round(w.base.mean(), 3), var_avg=round(w["var"].mean(), 3),
                        diff_avg=round(w["diff"].mean(), 3), t_day=tstat(w["diff"]), weeks=len(wk), t_week=tstat(wk))
    pd_ = (df.var_ret - df.base_ret).dropna()
    out["per_dollar"] = dict(base_ret_pct=round(df.base_ret.mean(), 2), var_ret_pct=round(df.var_ret.mean(), 2), diff=round(pd_.mean(), 3), t_day=tstat(pd_),
                             h1_diff=round(pd_[df.d.reindex(pd_.index) <= "2020-12-31"].mean(), 3), h2_diff=round(pd_[df.d.reindex(pd_.index) >= "2021-01-01"].mean(), 3),
                             picks_beta=dict(base=round(df.base_beta.mean(), 2), var=round(df.var_beta.mean(), 2)))
    out["by_rule"] = {r: dict(days=int((df.rule == r).sum()), diff_avg=round(df[df.rule == r]["diff"].mean(), 3), t_day=tstat(df[df.rule == r]["diff"]))
                      for r in rules if (df.rule == r).any()}
    out["worst5_base"] = [round(x, 2) for x in sorted(df.base)[:5]]; out["worst5_var"] = [round(x, 2) for x in sorted(df["var"])[:5]]
    k = max(1, len(df) // 10)
    out["worst_tenth_avg"] = dict(base=round(float(np.mean(sorted(df.base)[:k])), 2), var=round(float(np.mean(sorted(df["var"])[:k])), 2))
    out["worst_day_when_differs"] = dict(base=round(float(df[df.differs].base.min()), 2), var=round(float(df[df.differs]["var"].min()), 2)) if df.differs.any() else None
    return out, df


START = str(max(pd.Timestamp("2016-01-01"), sma.first_valid_index()).date())


def acct(name):
    """whole account with the variant: its own uncapped record grades the tiers, as live"""
    S0 = dict(BASE, _used={}, variant=name)
    base = run(START, S0)
    res = run(START, dict(APPROVED, _used={}, ext_rec=base['rec'], variant=name))
    out = {}
    for lab, r in (("todays_sizes", base), ("approved", res)):
        st = stats(r); e = r['e'].loc["2019-01-02":"2026-11-30"]; dr = e.pct_change().dropna()
        out[lab] = dict(cagr_19_26=st["cagr_19_26"], worst_drop_19_26=st["worst_drop_19_26"], cagr_19_22=st["cagr_19_22"], cagr_23_26=st["cagr_23_26"],
                        worst_drop_2026=st["worst_drop_2026"], worst_day_pct=round(float(dr.min()) * 100, 2), worst_day=str(dr.idxmin().date()),
                        worst5_days_avg_pct=round(float(dr.nsmallest(5).mean()) * 100, 2),
                        full_cagr=st["full_2016_26"]["cagr"], full_worst=st["full_2016_26"]["worst_drop"], stock_avg=st["stock_exposure"]["avg"])
    return name, out


if __name__ == "__main__":
    t0 = time.time()
    out = {"written": time.strftime("%Y-%m-%d %H:%M"), "queue": "imp-20261203-swing", "family": "high_beta_swap", "variants": VNAMES, "n": len(VNAMES),
           "bar": BAR, "start": START, "halves": "2016-10-17 to 2020 (the simulator's first day) and 2021-26", "cost": "0.2% round trip",
           "swing": "60 sessions ending the day before the buy: beta to the equal-weight basket of our 10 names, or average absolute daily move"}
    b0 = run(START, dict(BASE, _used={}, log=True))
    log = list(LOG); LOG.clear()
    pd.to_pickle(log, "/tmp/round153_log.pkl")
    old = json.load(open(os.path.join(HERE, "earned_sizing.json")))["runs"]
    with Pool(min(9, os.cpu_count() or 2)) as pool:
        accts = dict(pool.map(acct, [None] + VNAMES))
    base = accts.pop(None)
    key = "APPROVED: luck-bar tiers + caps 20/30/60 + 1x fund, stocks and fund at most 80% overnight"
    out["baseline"] = dict(now=base, file_dec1={"approved": {k: old[key][k] for k in ("cagr_19_26", "worst_drop_19_26")},
                                                "todays_sizes": {k: old["today's sizes"][k] for k in ("cagr_19_26", "worst_drop_19_26")}})
    out["signal_days"] = {r: sum(1 for _, k, b, _ in log if k == r and b) for r in ("panic", "sharp", "tg")}
    res = {}
    for name in VNAMES:
        rules = ("tg",) if name.startswith("tg_") else ("panic", "sharp")
        p, _ = paired(log, name, rules)
        a = accts[name]
        w = p["whole"]; h1, h2 = p["2016-20"], p["2021-26"]
        clears = w["t_week"] is not None and w["t_week"] >= BAR and (w["t_day"] or 0) >= BAR
        same = (h1["diff_avg"] or 0) > 0 and (h2["diff_avg"] or 0) > 0
        acct_ok = a["approved"]["cagr_19_26"] >= base["approved"]["cagr_19_26"] and a["approved"]["worst_drop_19_26"] >= base["approved"]["worst_drop_19_26"]
        res[name] = dict(rules=rules, per_bet=p, account=a, clears_bar=bool(clears), same_sign_both_halves=bool(same), account_not_worse=bool(acct_ok),
                         verdict="pass" if (clears and same and acct_ok) else "fail")
        print(f"{name:15s} diff {w['diff_avg']:+.3f} t_day {w['t_day']} t_wk {w['t_week']} | h1 {h1['diff_avg']:+.3f} ({h1['t_day']}) h2 {h2['diff_avg']:+.3f} ({h2['t_day']}) "
              f"| acct {a['approved']['cagr_19_26']} / {a['approved']['worst_drop_19_26']} vs {base['approved']['cagr_19_26']} / {base['approved']['worst_drop_19_26']} "
              f"| worst day {a['approved']['worst_day_pct']} vs {base['approved']['worst_day_pct']} | {res[name]['verdict']}", flush=True)
    out["results"] = res
    # independent check of the per-bet level for the variant with the highest whole-period t: official adjusted returns
    best = max(VNAMES, key=lambda n: res[n]["per_bet"]["whole"]["t_day"] or -9)
    import officialdaily
    tk = sorted({COLS[j] for _, _, b, v in log for n_ in VNAMES for j, _ in list(b) + list(v[n_])})
    cum = (1 + officialdaily.load(tk, "2016-01-01", None, "ret").reindex(idx).fillna(0)).cumprod()
    raw = officialdaily.load(tk, "2016-01-01", None, "close").reindex(idx)
    cv = cum.where(raw.notna()).values; cj = {t: k for k, t in enumerate(cum.columns)}

    def fwd2(rule, i, j, cost=0.002):
        k0 = cj.get(COLS[j])
        if k0 is None or cv[i, k0] != cv[i, k0]:
            return 0.0
        e = cv[i, k0]; tp, hold = {"panic": (P['ptp'], P['phold']), "sharp": (P['stp'], P['shold']), "tg": (9e9, 2)}[rule]
        px = e
        for k in range(1, int(hold) + 1):
            if i + k >= len(cv):
                break
            c = cv[i + k, k0]
            if c != c:
                continue
            px = c
            if c >= e * (1 + tp):
                break
        return px * (1 - cost / 2) / (e * (1 + cost / 2)) - 1

    out["independent_check"] = dict(best_by_t=best, how="same signal days and picks, returns rebuilt from officialdaily.load 'ret' (total-return adjusted) instead of the "
                                    "simulator's price tables (whose big-stock list is split-adjusted only)", variants={})
    for name in VNAMES:
        p2, _ = paired(log, name, ("tg",) if name.startswith("tg_") else ("panic", "sharp"), fwd2)
        out["independent_check"]["variants"][name] = dict(whole=p2["whole"], h1=p2["2016-20"], h2=p2["2021-26"])
        print("independent", name, p2["whole"]["diff_avg"], p2["whole"]["t_day"], p2["whole"]["t_week"], "| h1", p2["2016-20"]["diff_avg"], "h2", p2["2021-26"]["diff_avg"], flush=True)
    out["seconds"] = round(time.time() - t0)
    json.dump(out, open(os.path.join(HERE, "round153_high_beta_swap.json"), "w"), indent=1, default=str)
    print("baseline now", base, "| file", out["baseline"]["file_dec1"], "| bar", BAR, "| signal days", out["signal_days"])
