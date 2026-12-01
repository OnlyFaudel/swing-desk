"""Round 100 (Hunter, req-second-sector-official, 2026-12-01): a second sector that does NOT crash on uranium's worst
days and that our machine could trade the same way. Official data only (officialdaily.load, Alpaca daily from 2016; no
Yahoo), so the eras are 2016-20 and 2021-26 (no official source before 2016 yet).

Faudel, Nov 30: "Instead of an opposite sector, look for one that doesn't crash on the same days as nuclear and that our
system could trade the same way. Show me candidates and how they did on uranium's worst days."

Part A (this script, default):
 1. Nuclear core basket = equal weight of CCJ NXE UEC DNN UUUU LEU BWXT CEG VST TLN that traded each day (adjusted ret).
    Its worst 5% of days and its crashes (peak to trough 25%+, same walk as round 86).
 2. Every fund in round86_opposite_data.py and every Sector Scout basket in rounds 66-82 (US-listed names only; foreign
    tickers have no Alpaca data), as an equal-weight basket of the names that traded each day: average return on the
    nuclear basket's worst 5% of days, share of those days it fell, daily correlation, return in each crash; overall and
    per era.
 3. Tradeability: sharp drops (15%+ in 5 sessions, liquid: price >= $3, 20-day dollar volume >= $5M; one per name per
    10 sessions) per name per year, and how many names are liquid.
    Rank: "doesn't crash with uranium" score = mean of the per-era worst-5% returns and the median crash return;
    "machine can trade it" = sharp drops per name per year and liquid names.
Part B (--check): the round-70 screen (sharp and panic rebound rules vs SPY, vs the group's ETF, vs the leave-one-out
    basket, entry lag 0 and 1, 0.2% costs, t on days) on the top baskets, per era.

Luck: family next_sector (about 900 trials before this round; bar t >= 3.7).
Writes research/next_sector/round100_results.json.
Run: python3 research/next_sector/round100_second_sector_official.py [--check NAME1,NAME2,...]
"""
import ast, json, math, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
import officialdaily  # noqa: E402

CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
NUCLEAR_ALL = CORE + ["OKLO", "SMR", "NNE"]
ERAS = {"16-20": ("2016-01-01", "2020-12-31"), "21-26": ("2021-01-01", "2026-12-31")}
OUT = os.path.join(HERE, "round100_results.json")


# ------------------------------------------------------------------ baskets from the earlier scripts (parsed, not run)
def _lit(node, env):
    if isinstance(node, ast.Name):
        return env[node.id]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _lit(node.left, env) + _lit(node.right, env)
    if isinstance(node, ast.List):
        return [_lit(e, env) for e in node.elts]
    if isinstance(node, ast.Tuple):
        return tuple(_lit(e, env) for e in node.elts)
    if isinstance(node, ast.Dict):
        return {_lit(k, env): _lit(v, env) for k, v in zip(node.keys, node.values)}
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Call) and getattr(node.func, "id", "") in ("sorted", "list"):
        return list(_lit(node.args[0], env))
    raise ValueError("not literal")


def module_lits(path):
    env = {}
    for st in ast.parse(open(path).read()).body:
        if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name):
            try:
                env[st.targets[0].id] = _lit(st.value, env)
            except Exception:
                pass
    return env


def us(tks):
    return [t for t in tks if isinstance(t, str) and "." not in t and not t.startswith("^")]


def scout_baskets():
    """name -> (tickers, etf or None, source round)."""
    B = {}
    def add(name, tks, etf, src):
        tks = [t for t in dict.fromkeys(us(tks)) if t not in NUCLEAR_ALL]
        if len(tks) >= 3:
            B[name] = (tks, etf, src)
    e = module_lits(os.path.join(HERE, "round66_sector_scan_data.py"))
    for k, v in e.get("SECTORS", {}).items():
        add(f"r66 {k}", v, None, "round66")
    e = module_lits(os.path.join(HERE, "round67_pm_rules.py"))
    add("r67 gold majors", e["MAJORS"], "GDX", "round67")
    add("r67 silver", e["SILVER_ORIG"], "SIL", "round67")
    if "JUNIORS_NEW" in e: add("r67 PM juniors (new names)", e["JUNIORS_NEW"], "GDXJ", "round67")
    add("r67 royalty", e["ROYALTY"], "GDX", "round67")
    e = module_lits(os.path.join(HERE, "round68_cancer_mrna_scan.py"))
    for k, v in e.get("BASKETS", {}).items():
        add(f"r68 {k}", v, "XBI", "round68")
    e = module_lits(os.path.join(HERE, "round70_sector_screen.py"))
    for k, (v, etf) in e.get("SECTORS", {}).items():
        add(f"r70 {k}", v, etf, "round70")
    e = module_lits(os.path.join(HERE, "round71_grid_check.py"))
    if "NEW" in e: add("r71 grid (new names)", e["NEW"], "GRID", "round71")
    for f, r in (("round75_hydrogen.py", "round75"), ("round76_lithium.py", "round76"), ("round77_steel.py", "round77"),
                 ("round79_fertilizers.py", "round79"), ("round82_china_adrs.py", "round82")):
        e = module_lits(os.path.join(HERE, f))
        for k, v in e.get("SECTORS", {}).items():
            tks, etf = (v if isinstance(v, tuple) else (v, None))
            add(f"{r[:1]}{r[5:]} {k}", tks, etf, r)
        for k in ("CORE", "NEWA", "LONG", "SMALL"):
            if k in e and isinstance(e[k], list):
                add(f"{r[:1]}{r[5:]} {k.lower()} list", e[k], None, r)
    return B


def funds():
    e = module_lits(os.path.join(HERE, "round86_opposite_data.py"))
    return e["CANDIDATES"]


# ------------------------------------------------------------------ helpers
def tstat(x):
    x = np.asarray(x, float)
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else 0.0


def drawdowns(r, depth=0.25):
    eq = np.cumprod(1 + r.fillna(0))
    peak, peak_d, eps, in_dd, trough, trough_d = eq.iloc[0], eq.index[0], [], False, None, None
    for d, v in eq.items():
        if v >= peak:
            if in_dd and trough / peak - 1 <= -depth:
                eps.append((peak_d, trough_d, trough / peak - 1))
            peak, peak_d, in_dd, trough, trough_d = v, d, False, None, None
        else:
            in_dd = True
            if trough is None or v < trough:
                trough, trough_d = v, d
    if in_dd and trough is not None and trough / peak - 1 <= -depth:
        eps.append((peak_d, trough_d, trough / peak - 1))
    return eps


def load_all(tickers):
    R = officialdaily.load(tickers, "2016-01-01", None, "ret")
    C = officialdaily.load(tickers, "2016-01-01", None, "close")
    V = officialdaily.load(tickers, "2016-01-01", None, "volume")
    R = R.where(R.abs() < 0.8)  # bad prints, as in round 86
    return R, C, V


def part_a():
    B = scout_baskets()
    F = funds()
    allt = sorted(set(CORE) | {t for v in B.values() for t in v[0]} | set(F) | {e for v in B.values() for e in [v[1]] if e}
                  | {"SPY", "URA", "URNM"})
    R, C, V = load_all(allt)
    missing = sorted(t for t in allt if t not in R.columns)
    basket = R[[c for c in CORE if c in R]].mean(axis=1, skipna=True).dropna()
    eps = drawdowns(basket)
    cut_all = basket.quantile(0.05)
    worst = {"all": basket[basket <= cut_all].index}
    for era, (a, b) in ERAS.items():
        s = basket.loc[a:b]; worst[era] = s[s <= s.quantile(0.05)].index
    # tradeability inputs
    r5 = C / C.shift(5) - 1
    ok = (C >= 3) & ((C * V).rolling(20).mean() >= 5e6)
    sharp = (r5 <= -0.15) & ok
    years = len(basket) / 252

    def sharp_count(tks):
        n = 0
        for t in tks:
            if t not in sharp: continue
            hits = np.flatnonzero(sharp[t].to_numpy()); last = -99
            for i in hits:
                if i - last >= 10: n += 1; last = i
        return n

    def describe(name, r, tks, kind, etf=None, src=None):
        r = r.reindex(basket.index)
        row = {"name": name, "kind": kind, "src": src, "etf": etf, "tickers": tks,
               "n_names": int(sum(1 for t in tks if t in R)),
               "since": str(r.first_valid_index().date()) if r.notna().any() else None}
        for era in ("all",) + tuple(ERAS):
            if era == "all":
                rb, rc = basket, r
            else:
                a, b = ERAS[era]; rb, rc = basket.loc[a:b], r.loc[a:b]
            okk = rc.notna()
            if okk.sum() < 250:
                row[f"corr_{era}"] = row[f"worst5_{era}"] = row[f"fell_{era}"] = None; continue
            row[f"corr_{era}"] = round(float(rb[okk].corr(rc[okk])), 2)
            w = rc.reindex(worst[era]).dropna()
            row[f"worst5_{era}"] = round(float(w.mean() * 100), 2)
            row[f"fell_{era}"] = round(float((w < 0).mean() * 100), 0)
        crash = []
        for p, t, d in eps:
            seg = r[(r.index > p) & (r.index <= t)]
            if seg.notna().sum() < max(5, 0.8 * len(seg)):
                crash.append(None); continue
            crash.append(round(float(np.prod(1 + seg.dropna()) - 1) * 100, 1))
        row["crash"] = crash
        cv = [x for x in crash if x is not None]
        row["crash_up"] = f"{sum(x > 0 for x in cv)}/{len(cv)}"
        row["crash_median"] = round(float(np.median(cv)), 1) if cv else None
        if kind == "basket":
            liq = [t for t in tks if t in ok and ok[t].iloc[-260:].mean() > 0.5]
            n = sharp_count(tks)
            row["liquid_names_now"] = len(liq)
            row["sharp_per_name_year"] = round(n / max(1, row["n_names"]) / years, 2)
            row["sharp_total"] = n
        return row

    rows = []
    for name, (tks, etf, src) in B.items():
        have = [t for t in tks if t in R]
        if len(have) < 3: continue
        r = R[have].clip(-0.5, 1.0).mean(axis=1, skipna=True)
        rows.append(describe(name, r, have, "basket", etf, src))
    for s, label in F.items():
        if s in R and R[s].notna().sum() > 400:
            rows.append(describe(f"{s} ({label})", R[s], [s], "fund"))
    rows.append(describe("URA (uranium ETF, yardstick)", R["URA"], ["URA"], "fund"))

    def score(x):
        w = [x.get(f"worst5_{e}") for e in ERAS]
        if None in w: return None
        cm = x["crash_median"] if x["crash_median"] is not None else -99
        return round((w[0] + w[1]) / 2 + cm / 10, 2)
    for x in rows:
        x["no_crash_score"] = score(x)

    res = {"for": "req-second-sector-official", "built": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"),
           "data": "officialdaily (Alpaca adjusted ret) 2016-01 to " + str(basket.index[-1].date()),
           "basket": {"names": CORE, "days": len(basket),
                      "cagr_16_20": round(((1 + basket.loc[:'2020']).prod() ** (252 / len(basket.loc[:'2020'])) - 1) * 100, 1),
                      "cagr_21_26": round(((1 + basket.loc['2021':]).prod() ** (252 / len(basket.loc['2021':])) - 1) * 100, 1),
                      "worst5_cut": {"all": round(float(cut_all) * 100, 2), **{e: round(float(basket.loc[a:b].quantile(0.05)) * 100, 2) for e, (a, b) in ERAS.items()}},
                      "worst5_mean": {k: round(float(basket.reindex(v).mean()) * 100, 2) for k, v in worst.items()},
                      "worst5_days": {k: len(v) for k, v in worst.items()},
                      "crashes": [(str(p.date()), str(t.date()), round(d * 100, 1)) for p, t, d in eps]},
           "missing_tickers": missing, "rows": rows}
    json.dump(res, open(OUT, "w"), indent=1, default=str)
    b = res["basket"]
    print("Nuclear core basket (official):", b["days"], "days; %/yr 16-20", b["cagr_16_20"], "21-26", b["cagr_21_26"])
    print("worst 5% cut", b["worst5_cut"], "mean", b["worst5_mean"])
    print("crashes:", b["crashes"])
    print("missing tickers:", len(missing), missing[:60])
    df = pd.DataFrame(rows)
    pd.set_option("display.width", 260); pd.set_option("display.max_rows", 300); pd.set_option("display.max_colwidth", 44)
    cols = ["name", "n_names", "corr_16-20", "corr_21-26", "worst5_16-20", "worst5_21-26", "fell_all", "crash_up",
            "crash_median", "sharp_per_name_year", "liquid_names_now", "no_crash_score"]
    print(df.sort_values("no_crash_score", ascending=False)[cols].to_string(index=False))
    return res


# ------------------------------------------------------------------ part B: the round-70 screen on chosen baskets
COST = 0.002


def part_b(names):
    res = json.load(open(OUT))
    rows = {x["name"]: x for x in res["rows"]}
    sel = [rows[n] for n in names]
    allt = sorted({t for x in sel for t in x["tickers"]} | {x["etf"] for x in sel if x.get("etf")} | {"SPY"})
    R, C, V = load_all(allt)
    R = R.clip(-0.5, 1.0).reindex(C.index); V = V.reindex(C.index)
    idx = C.index; spy = C["SPY"].to_numpy(); spyr = C["SPY"].pct_change()
    r5 = C / C.shift(5) - 1; hi20 = C.rolling(20).max()
    ok = (C >= 3) & ((C * V).rolling(20).mean() >= 5e6)
    out, n_var = {}, 0

    def trade(c, b, e, hold):
        if e + hold > len(c) - 1 or np.isnan(c[e]): return None
        x = e + hold
        for k in range(e + 1, e + hold + 1):
            if c[k] >= c[e] * 1.10: x = k; break
        if np.isnan(c[x]) or np.isnan(b[e]) or np.isnan(b[x]) or b[e] <= 0: return None
        return x, ((c[x] / c[e] - 1) - (b[x] / b[e] - 1) - COST) * 100

    for x in sel:
        tk = [t for t in x["tickers"] if t in C and C[t].notna().sum() > 150]
        rr = R[tk]; s, n = rr.sum(axis=1, min_count=1).fillna(0), rr.notna().sum(axis=1)
        etf = x.get("etf") if x.get("etf") in C else None
        E = C[etf].to_numpy() if etf else None
        res_b = {}
        for rule in ("sharp", "panic"):
            if rule == "sharp":
                m = (r5[tk] <= -0.15) & ok[tk]; hold = 10
            else:
                m = (R[tk] <= -0.03) & (C[tk] / hi20[tk] - 1 <= -0.15) & ok[tk] & (spyr <= -0.02).to_numpy()[:, None]; hold = 6
            for lag in (0, 1):
                trades = []
                for t in tk:
                    own = rr[t].fillna(0); cnt = n - rr[t].notna().astype(int)
                    L = (1 + ((s - own) / cnt.where(cnt > 0)).fillna(0)).cumprod().to_numpy()
                    c = C[t].to_numpy(); busy = -1
                    for i in np.flatnonzero(m[t].to_numpy()):
                        if i <= busy: continue
                        e = i + lag
                        a = trade(c, spy, e, hold)
                        if a is None: continue
                        xb, vs = a
                        lo = trade(c, L, e, hold); lo = lo[1] if lo else np.nan
                        ve = np.nan
                        if E is not None:
                            q = trade(c, E, e, hold); ve = q[1] if q else np.nan
                        trades.append((idx[i], t, vs, lo, ve)); busy = xb
                df = pd.DataFrame(trades, columns=["date", "t", "spy", "loo", "etf"])
                key = f"{rule} lag{lag}"; res_b[key] = {}
                for col in ("spy", "etf", "loo"):
                    n_var += 1
                    d = df.dropna(subset=[col]).groupby("date")[col].mean() if len(df) else pd.Series(dtype=float)
                    if len(d) < 3: res_b[key][col] = None; continue
                    ent = {"days": len(d), "avg": round(d.mean(), 2), "t": round(tstat(d), 2)}
                    for era, (a, b) in ERAS.items():
                        z = d.loc[a:b]
                        ent[era] = {"days": len(z), "avg": round(z.mean(), 2) if len(z) else None,
                                    "t": round(tstat(z), 2) if len(z) > 2 else None}
                    res_b[key][col] = ent
                    print(f"{x['name'][:40]:40s} {key:11s} vs {col.upper():3s} {ent['days']:4d}d {ent['avg']:+6.2f} t{ent['t']:+5.2f} | "
                          f"16-20 {ent['16-20']['avg'] if ent['16-20']['avg'] is not None else float('nan'):+6.2f} ({ent['16-20']['days']}) t{ent['16-20']['t'] or 0:+5.2f} | "
                          f"21-26 {ent['21-26']['avg'] if ent['21-26']['avg'] is not None else float('nan'):+6.2f} ({ent['21-26']['days']}) t{ent['21-26']['t'] or 0:+5.2f}")
        out[x["name"]] = res_b
    res["check1"] = out
    res["check1_variants"] = n_var
    json.dump(res, open(OUT, "w"), indent=1, default=str)
    print("variants:", n_var)


if __name__ == "__main__":
    if "--check" in sys.argv:
        part_b(sys.argv[sys.argv.index("--check") + 1].split("|"))
    else:
        part_a()
