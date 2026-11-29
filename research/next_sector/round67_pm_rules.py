"""Round 67 (2026-11-29, Night Shift): independent check of the precious-metals result from round66_sector_scan.py.

Round 66 found the sharp-drop and panic rebounds worked on a 15-name precious-metals miner basket in both eras. Here:
  1. the LIVE versions of the rules (as in research/round64_darwin_sweep.py): sharp drop (5-day -15%, sell at a +10% close
     or after 10 sessions), panic (S&P -2%, stock -3%, 15%+ under its 20-day high; +10% or 6 sessions), comeback (S&P under
     its 200-day, low 6%+ under yesterday's close but closes up; stop 15% under entry, 20 sessions), fear fading (VIX > 30
     and falling 2 days: buy the basket, 20 sessions), year-end (Dec 18: 3 worst names YTD, hold to Jan 13);
  2. on NEW names the round-66 test never saw (juniors / mid-tiers, royalty companies) and on sub-baskets (majors, silver);
  3. entry at the signal close (lag 0, how live buys at 3:30-3:40 PM) and at the next close (lag 1, pattern-lab style);
  4. vs the S&P (house rule) and vs GDX (is it more than gold-miner beta?), after 0.2% costs, trades averaged per day,
     both eras and four sub-periods.
Data: python3 research/next_sector/round67_pm_rules.py --download (writes /tmp/pm/raw.pkl), then run without flags.
Caveat: survivorship. Baskets are today's listed names; juniors that went bust (Allied Nevada 2015, etc.) are missing,
which flatters every rebound test on juniors (the nuclear baskets have the same bias).
"""
import math, os, sys
import numpy as np, pandas as pd

MAJORS = ["NEM", "B", "AEM", "KGC", "AU", "GFI", "HMY", "EGO", "IAG", "SSRM"]
SILVER_ORIG = ["PAAS", "AG", "HL", "CDE", "FSM"]
ORIG = MAJORS + SILVER_ORIG
JUNIORS_NEW = ["EXK", "MUX", "SA", "NG", "VGZ", "THM", "BTG", "ASM", "USAS", "DRD", "SKE", "GAU", "USAU", "TRX", "CGAU",
               "GORO", "SVM", "EQX", "HYMC", "IAUX"]
SILVER_ALL = SILVER_ORIG + ["EXK", "ASM", "USAS", "SVM"]
ROYALTY = ["WPM", "FNV", "RGLD", "OR"]
ETF = ["GDX", "GDXJ", "SIL", "SILJ", "GLD", "SLV", "SPY", "^VIX", "^IRX", "SSO"]
COST = 0.002

if "--download" in sys.argv:
    import yfinance as yf
    os.makedirs("/tmp/pm", exist_ok=True)
    raw = yf.download(sorted(set(ORIG + JUNIORS_NEW + ROYALTY + ETF)), start="2006-01-01", auto_adjust=True,
                      progress=False, threads=True)
    raw.to_pickle("/tmp/pm/raw.pkl"); print("wrote /tmp/pm/raw.pkl", raw.shape); sys.exit()

raw = pd.read_pickle("/tmp/pm/raw.pkl")
C, L, V = raw["Close"], raw["Low"], raw["Volume"]
idx = C.index
spy, gdx, vix = C["SPY"], C["GDX"], C["^VIX"].ffill()
above = spy > spy.rolling(200).mean()
R = C.pct_change(); r5 = C.pct_change(5); hi20 = C.rolling(20).max()
ok = (C >= 3) & ((C * V).rolling(20).mean() >= 5e6)
I = {d: i for i, d in enumerate(idx)}


def tstat(x):
    x = np.asarray(x, float)
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else 0.0


def trade(t, i0, rule, lag, bench):
    """Simulate one trade in t signalled at bar i0; returns (return - bench return - cost) in % or None."""
    e = i0 + lag
    if e >= len(idx): return None
    c = C[t].to_numpy(); lo = L[t].to_numpy(); b = bench.to_numpy()
    ent = c[e]
    if np.isnan(ent): return None
    if rule in ("sharp", "panic"):
        tp, hold = 0.10, (10 if rule == "sharp" else 6)
        x = None
        for k in range(e + 1, min(e + hold, len(idx) - 1) + 1):
            x = k
            if c[k] >= ent * (1 + tp): break
        if x is None or e + hold > len(idx) - 1 and c[x] < ent * (1 + tp): return None
        px = c[x]
    elif rule == "comeback":
        x = None; px = None
        for k in range(e + 1, min(e + 20, len(idx) - 1) + 1):
            x = k
            if lo[k] <= ent * 0.85: px = ent * 0.85; break
        if x is None: return None
        if px is None:
            if e + 20 > len(idx) - 1: return None
            px = c[x]
    else:  # fixed exit bar passed in rule as ("fixed", exit_index)
        x = rule[1]
        if x >= len(idx) or x <= e: return None
        px = c[x]
    if np.isnan(px) or np.isnan(b[e]) or np.isnan(b[x]): return None
    return ((px / ent - 1) - (b[x] / b[e] - 1) - COST) * 100, x


def signals(tickers, rule):
    """[(bar index, ticker, rule spec)] at the signal close; rule specs for fixed-exit rules carry the exit bar."""
    out = []
    tk = [t for t in tickers if t in C.columns]
    if rule == "sharp":
        m = (r5[tk] <= -0.15) & ok[tk]
    elif rule == "panic":
        m = (R[tk] <= -0.03) & (C[tk] / hi20[tk] - 1 <= -0.15) & ok[tk]
        m = m & (spy.pct_change() <= -0.02).to_numpy()[:, None]
    elif rule == "comeback":
        m = (L[tk] / C[tk].shift(1) - 1 <= -0.06) & (C[tk] > C[tk].shift(1)) & ok[tk]
        m = m & (~above).to_numpy()[:, None]
    if rule in ("sharp", "panic", "comeback"):
        for j, t in enumerate(tk):
            for i in np.flatnonzero(m[t].to_numpy()):
                out.append((i, t, rule))
        return out
    if rule == "fear":
        last = -99
        vv = vix.to_numpy()
        for i in range(2, len(idx)):
            if vv[i] > 30 and vv[i] < vv[i - 1] < vv[i - 2] and i - last >= 20:
                last = i
                for t in tk:
                    if ok[t].iat[i]: out.append((i, t, ("fixed", i + 20)))
        return out
    if rule == "yearend":
        for y in range(2007, 2026):
            dd = idx[(idx.year == y) & (idx.month == 12) & (idx.day >= 18)]
            nx = idx[idx >= pd.Timestamp(y + 1, 1, 13)]
            if not len(dd) or not len(nx): continue
            i = I[dd[0]]; i0 = I[idx[idx.year == y][0]]
            ytd = sorted((C[t].iat[i] / C[t].iat[i0] - 1, t) for t in tk if ok[t].iat[i] and not np.isnan(C[t].iat[i0]))
            for _, t in ytd[:3]: out.append((i, t, ("fixed", I[nx[0]])))
        return out


def test(tickers, rule, lag, bench=spy):
    rows = []; busy = {}
    for i, t, spec in sorted(signals(tickers, rule), key=lambda z: z[0]):
        if i < I[idx[idx >= "2008-01-01"][0]]: continue
        if i <= busy.get(t, -1): continue  # no overlapping trades in a stock
        spec2 = spec if isinstance(spec, str) else ("fixed", spec[1])
        r = trade(t, i, spec2, lag, bench)
        if r is None: continue
        rows.append((idx[i], t, r[0])); busy[t] = r[1]
    df = pd.DataFrame(rows, columns=["date", "t", "x"])
    if df.empty: return None
    day = df.groupby("date").x.mean()
    o = dict(trades=len(df), days=len(day), avg=day.mean(), t=tstat(day), win=(day > 0).mean() * 100)
    for nm, a, b in (("08-18", "2008", "2018"), ("19-26", "2019", "2026"), ("08-12", "2008", "2012"),
                     ("13-18", "2013", "2018"), ("19-22", "2019", "2022"), ("23-26", "2023", "2026")):
        dd = day.loc[a:b]
        o[nm] = (len(dd), dd.mean() if len(dd) else float("nan"), tstat(dd))
    return o


def show(label, o):
    if not o:
        print(f"{label:44s} none"); return
    a, b = o["08-18"], o["19-26"]
    q = " ".join(f"{o[k][1]:+5.1f}" if o[k][0] else "   na" for k in ("08-12", "13-18", "19-22", "23-26"))
    print(f"{label:44s} {o['days']:4d}d {o['avg']:+6.2f}% t{o['t']:+5.1f} win{o['win']:3.0f}% | "
          f"08-18 {a[0]:3d}d {a[1]:+6.2f} t{a[2]:+4.1f} | 19-26 {b[0]:3d}d {b[1]:+6.2f} t{b[2]:+4.1f} | quads {q}")


if __name__ == "__main__":
    baskets = {"original 15 (round 66)": ORIG, "majors 10": MAJORS, "silver (orig 5)": SILVER_ORIG,
               "NEW juniors/mid-tiers 20": JUNIORS_NEW, "silver all 9": SILVER_ALL, "royalty 4": ROYALTY}
    n = 0
    for rule in ("sharp", "panic", "comeback", "fear", "yearend"):
        print(f"\n=== {rule} ===")
        for bn, tk in baskets.items():
            for lag in (0, 1):
                show(f"{bn} lag{lag} vs SPY", test(tk, rule, lag)); n += 1
            show(f"{bn} lag1 vs GDX", test(tk, rule, 1, gdx)); n += 1
    print(f"\n{n} rule x basket x entry x benchmark combinations")
