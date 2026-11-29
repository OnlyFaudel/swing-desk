"""Round 71 (2026-11-29, Night Shift run 3): independent check of the one sector that passed round 70's screen,
grid equipment / electrification (sharp drop at the signal close: +2.2% vs SPY, t 3.2, all four sub-periods positive,
+2.1% vs the GRID ETF; panic +1.4%, t 2.8).

Worries the check addresses:
  1. Hindsight basket: round 70's 17 names are today's winners (PWR, EME, FIX, POWL, VRT, GEV ...). Buying any dip in a
     stock that went up 20x looks good. Control A: the same exit rule entered on EVERY eligible day (always-in baseline),
     so edge = rule - baseline. Control B: 22 NEW names round 70 never saw, chosen as the rest of the electrical-equipment
     / power-contractor group including laggards (AMSC, FLR, TPC, THR, ENS, GNRC, ITRI, VMI, ...).
  2. Is the bounce the group's? vs the GRID ETF and vs the leave-one-out basket (as round 70).
  3. Is it a separate bet from the nuclear desk? Daily-return correlation with our core basket, and the whole-account
     simulator (research/round64_darwin_sweep.py, unchanged, live settings) with grid names as the core list.
Same house rules as round 70: live exits, 0.2% costs, trades per day averaged, both eras, four sub-periods.

Run: python3 research/next_sector/round70_sector_screen.py --download      (/tmp/r70/raw.pkl)
     python3 research/next_sector/round71_grid_check.py --download          (/tmp/r71/raw.pkl, new names)
     python3 research/round64_data.py                                       (/tmp/sz, /tmp/wide; for the account part)
     python3 research/next_sector/round71_grid_check.py [--account]
"""
import json, math, os, subprocess, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ORIG = ["ETN", "PWR", "HUBB", "POWL", "AYI", "MTZ", "PRIM", "EME", "AZZ", "ATKR", "NVT", "VRT", "GEV", "WCC", "DY", "FIX", "ESE", "MYRG"]
NEW = ["AMSC", "FLR", "TPC", "THR", "ENS", "GNRC", "ITRI", "VMI", "PLPC", "IESC", "AGX", "STRL", "GVA", "ACM", "TTEK",
       "BDC", "ROK", "EMR", "AME", "AEIS", "REZI", "LII", "MOD", "TT", "J", "KBR", "GE", "CW", "APOG"]
NUCLEAR = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE"]
COST = 0.002

if "--download" in sys.argv:
    import yfinance as yf
    os.makedirs("/tmp/r71", exist_ok=True)
    raw = yf.download(sorted(set(NEW)), start="2006-06-01", auto_adjust=True, progress=False, threads=True)
    raw.to_pickle("/tmp/r71/raw.pkl"); print("wrote", raw.shape); sys.exit()

a = pd.read_pickle("/tmp/r70/raw.pkl"); b = pd.read_pickle("/tmp/r71/raw.pkl")
raw = pd.concat([a, b.drop(columns=[c for c in b.columns if c in a.columns])], axis=1)
C, V = raw["Close"].copy(), raw["Volume"]
R = C.pct_change(fill_method=None); C = C.mask((R > 3) | (R < -0.9)); R = C.pct_change(fill_method=None)
idx = C.index; spy = C["SPY"]; grid = C["GRID"]
r5 = C.pct_change(5, fill_method=None); hi20 = C.rolling(20).max()
ok = (C >= 3) & ((C * V).rolling(20).mean() >= 5e6)
START = int(np.searchsorted(idx, pd.Timestamp("2008-01-01")))
spy_dn = (spy.pct_change() <= -0.02).to_numpy()


def tstat(x):
    x = np.asarray(x, float)
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else 0.0


def loo(tk):
    r = R[tk].clip(-0.5, 1.0); s, n = r.sum(axis=1, min_count=1).fillna(0), r.notna().sum(axis=1)
    return pd.DataFrame({t: (1 + ((s - r[t].fillna(0)) / (n - r[t].notna().astype(int)).where(lambda z: z > 0)).fillna(0)).cumprod() for t in tk})


def trade(c, bch, e, hold):
    if e + hold > len(c) - 1 or np.isnan(c[e]): return None
    x = e + hold
    for k in range(e + 1, e + hold + 1):
        if c[k] >= c[e] * 1.10: x = k; break
    if np.isnan(c[x]) or np.isnan(bch[e]) or np.isnan(bch[x]): return None
    return x, ((c[x] / c[e] - 1) - (bch[x] / bch[e] - 1) - COST) * 100


def test(tk, rule, lag, bench="spy"):
    tk = [t for t in tk if t in C.columns and C[t].notna().sum() > 150]
    L = loo(tk) if bench == "loo" else None
    rows = []
    for t in tk:
        c = C[t].to_numpy(); okk = ok[t].to_numpy()
        bch = {"spy": spy, "grid": grid}.get(bench)
        bch = L[t].to_numpy() if bench == "loo" else bch.to_numpy()
        if rule == "sharp": m = (r5[t] <= -0.15).to_numpy() & okk; hold = 10
        elif rule == "panic": m = (R[t] <= -0.03).to_numpy() & (C[t] / hi20[t] - 1 <= -0.15).to_numpy() & spy_dn & okk; hold = 6
        else: m = okk.copy(); hold = 10 if rule == "base10" else 6   # always-in baseline, same exit rule
        busy = -1
        for i in np.flatnonzero(m):
            if i < START or i <= busy: continue
            a = trade(c, bch, i + lag, hold)
            if a is None: continue
            rows.append((idx[i], t, a[1])); busy = a[0]
    df = pd.DataFrame(rows, columns=["date", "t", "x"])
    return df.groupby("date").x.mean() if len(df) else pd.Series(dtype=float)


def line(lab, d, base=None):
    if len(d) < 3: print(f"  {lab:40s} n/a"); return
    q = [d.loc[a:b].mean() for a, b in (("2008", "2012"), ("2013", "2018"), ("2019", "2022"), ("2023", "2026"))]
    ex = ""
    if base is not None:
        q2 = [d.loc[a:b].mean() - base.loc[a:b].mean() for a, b in (("2008", "2012"), ("2013", "2018"), ("2019", "2022"), ("2023", "2026"))]
        ex = f" | minus baseline {d.mean() - base.mean():+5.2f} (quads " + " ".join(f"{v:+4.1f}" for v in q2) + ")"
    print(f"  {lab:40s} {len(d):4d}d {d.mean():+5.2f}% t{tstat(d):+4.1f} | 08-18 {d.loc[:'2018'].mean():+5.2f} "
          f"19-26 {d.loc['2019':].mean():+5.2f} | quads " + " ".join(f"{v:+4.1f}" for v in q) + ex)


if __name__ == "__main__" and "--account" not in sys.argv:
    have_new = [t for t in NEW if t in C.columns and C[t].notna().sum() > 150]
    print(f"NEW names with data: {len(have_new)} ({sum(C[t].first_valid_index() <= pd.Timestamp('2008-06-30') for t in have_new)} with 2008 data); "
          f"missing {[t for t in NEW if t not in have_new]}")
    n = 0
    for bn, tk in (("ORIG 18 (round 70)", ORIG), ("NEW names", NEW), ("ALL", ORIG + NEW)):
        print(f"\n=== {bn}")
        for rule, base in (("sharp", "base10"), ("panic", "base6")):
            for lag in (0, 1):
                for bench in ("spy", "grid", "loo"):
                    d = test(tk, rule, lag, bench); bl = test(tk, base, lag, bench); n += 2
                    line(f"{rule} lag{lag} vs {bench}", d, bl)
            line(f"always-in baseline ({base}) vs spy", test(tk, base, 0, "spy"))
    # separate bet? daily correlation of equal-weight baskets, 2019-26 and 2010-18
    bk = lambda tk, a, b: R[[t for t in tk if t in R.columns]].loc[a:b].mean(axis=1)
    for a, b in (("2010", "2018"), ("2019", "2026")):
        print(f"\ncorr {a}-{b}: grid ORIG vs nuclear {bk(ORIG, a, b).corr(bk(NUCLEAR, a, b)):.2f}, grid NEW vs nuclear "
              f"{bk(NEW, a, b).corr(bk(NUCLEAR, a, b)):.2f}, grid ORIG vs SPY {bk(ORIG, a, b).corr(R['SPY'].loc[a:b]):.2f}, "
              f"nuclear vs SPY {bk(NUCLEAR, a, b).corr(R['SPY'].loc[a:b]):.2f}")
    print(f"\n{n} rule x basket x entry x benchmark (incl. baselines) combinations")

if __name__ == "__main__" and "--account" in sys.argv:
    # whole-account simulator via round67_pm_account.py's INNER mode (substitutes data file, core list, related list)
    os.makedirs("/tmp/r71", exist_ok=True)
    raw.drop(columns=[c for c in raw.columns if c[1] in NUCLEAR], errors="ignore").to_pickle("/tmp/r71/daily_grid.pkl")  # no CEG/VST/TLN: AI-power rule stays off
    def stats(e):  # same as round67_pm_account.stats (copied: importing that file needs /tmp/pm data)
        f = lambda x: ((x.iloc[-1] / x.iloc[0]) ** (365.25 / (x.index[-1] - x.index[0]).days) - 1) * 100
        dd = lambda x: (x / x.cummax() - 1).min() * 100
        q = (("2008", "2012"), ("2013", "2018"), ("2019", "2022"), ("2023", "2026"))
        return (f"{f(e):5.1f}%/yr (08-18 {f(e.loc[:'2018']):5.1f}, 19-26 {f(e.loc['2019':]):5.1f}; quads "
                + " ".join(f"{f(e.loc[a:b]):5.1f}" for a, b in q) + f") worst {dd(e):6.1f}%")
    LIVE = dict(RES="0.1", SLOTSWAP="sharp", GMIN="0.06", MUT="psize=0.75")
    acct = os.path.join(HERE, "round67_pm_account.py")

    def sim(tag, **env):
        e = dict(os.environ, INNER="1", EQOUT=f"/tmp/r71/eq_{tag}.pkl", TROUT=f"/tmp/r71/tr_{tag}.pkl", **LIVE, **env)
        out = subprocess.run([sys.executable, acct], env=e, capture_output=True, text=True)
        if out.returncode: print(out.stderr[-1500:])
        return pd.read_pickle(f"/tmp/r71/eq_{tag}.pkl")
    G = dict(DAILY="/tmp/r71/daily_grid.pkl")
    runs = {
        "nuclear_live": sim("nuclear_live", WIDE="1"),
        "nuclear_notier2": sim("nuclear_notier2", WIDE="0"),
        "grid_orig_core_new_related": sim("g1", WIDE="0", NUCL=json.dumps(ORIG), RELL=json.dumps(NEW), **G),
        "grid_orig_only": sim("g2", WIDE="0", NUCL=json.dumps(ORIG), RELL="[]", **G),
        "grid_new_only (no hindsight core)": sim("g3", WIDE="0", NUCL=json.dumps([t for t in NEW if t in C.columns]), RELL="[]", **G),
        "grid_orig_core_live_tier2": sim("g4", WIDE="1", NUCL=json.dumps(ORIG), RELL=json.dumps(NEW), **G),
        "parking_only": sim("park", WIDE="0", NUCL="[]", RELL="[]", DROPRULE="ai"),
    }
    print("Whole account, $1,000 from 2008, live settings:")
    for k, e in runs.items(): print(f"{k:36s} {stats(e)}")
    pk = runs["parking_only"]
    for k in ("grid_orig_core_new_related", "grid_new_only (no hindsight core)", "nuclear_notier2"):
        e = runs[k]
        print(f"{k:36s} daily corr with nuclear_notier2 {e.pct_change().corr(runs['nuclear_notier2'].pct_change()):.2f}, "
              f"ends {e.iloc[-1] / pk.iloc[-1]:.2f}x parking")
    both = runs["nuclear_notier2"] + runs["grid_new_only (no hindsight core)"].reindex(runs["nuclear_notier2"].index).ffill()
    print(f"{'50/50 nuclear_notier2 + grid_new_only':36s} {stats(both)}")
