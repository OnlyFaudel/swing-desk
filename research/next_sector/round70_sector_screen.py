"""Round 70 (2026-11-29, Night Shift run 3, NEXT SECTOR thread): the pre-test screen candidates.md asked for, plus the
untested sectors.

Lesson from round 67: on precious-metals miners the crash-rebound rules beat the S&P but were ~0 against the miners' own
ETF, i.e. the machine was only collecting the whole group's bounce. So every basket here is judged three ways:
  vs SPY        (house rule)
  vs sector ETF (where one exists for the trade's dates)
  vs LOO basket (equal-weight average of the OTHER names in the basket, rebuilt daily; works for every sector, incl.
                 shipping and coal, which have no usable ETF)
and the screen reports how much of each crash is the group's: for every sharp-drop signal, the LOO basket's own 5-day
move on that day ("group share" = median of LOO 5d move / stock 5d move) and the share of signals where the group was
down less than 5% ("own-news crashes").

Rules (live versions, as in research/round64_darwin_sweep.py and round67_pm_rules.py):
  sharp: stock down 15%+ in 5 sessions; sell at a +10% close or after 10 sessions
  panic: S&P -2% and stock -3% on the day and 15%+ under its 20-day high; +10% close or 6 sessions
Entry at the signal close (lag 0, how live buys at 3:30-3:40 PM) and at the next close (lag 1, round-66 style).
0.2% round-trip costs, no overlapping trades in a stock, trades on the same day averaged first (t-stats on days),
liquidity filter price >= $3 and 20-day dollar volume >= $5M, both eras (2008-18, 2019-26) and four sub-periods.
Survivorship: baskets are today's listed names (failed shippers/coal miners/banks are missing); flatters rebounds.

Run: python3 research/next_sector/round70_sector_screen.py --download   (once; writes /tmp/r70/raw.pkl)
     python3 research/next_sector/round70_sector_screen.py
"""
import math, os, sys
import numpy as np, pandas as pd

SECTORS = {  # name: (tickers, sector ETF or None)
    "nuclear (ours, core 13)": (["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE"], "URA"),
    "grid equipment / electrification": (["ETN", "PWR", "HUBB", "POWL", "AYI", "MTZ", "PRIM", "EME", "AZZ", "ATKR", "NVT", "VRT", "GEV", "WCC", "DY", "FIX", "ESE", "MYRG"], "GRID"),
    "oil services": (["SLB", "HAL", "BKR", "NOV", "RIG", "VAL", "NE", "HP", "PTEN", "OII", "WFRD", "TDW", "NBR", "LBRT", "WHD", "DO" , "CLB", "RES"], "OIH"),
    "shipping / tankers": (["FRO", "STNG", "DHT", "TNK", "NAT", "TK", "INSW", "GOGL", "SBLK", "DSX", "EGLE", "GNK", "ZIM", "DAC", "CMRE", "GSL", "SFL", "TRMD"], None),
    "homebuilders": (["DHI", "LEN", "PHM", "TOL", "KBH", "NVR", "MTH", "TPH", "BZH", "HOV", "MHO", "CCS", "LGIH", "TMHC", "MDC"], "ITB"),
    "regional banks": (["ZION", "KEY", "CMA", "FHN", "WAL", "CFG", "HBAN", "RF", "MTB", "FITB", "CFR", "EWBC", "BOKF", "WBS", "SNV", "PNFP", "WTFC", "CADE"], "KRE"),
    "solar": (["FSLR", "ENPH", "SEDG", "RUN", "CSIQ", "JKS", "ARRY", "SHLS", "DQ", "NXT", "SPWR"], "TAN"),
    "coal": (["BTU", "CNR", "AMR", "HCC", "ARLP", "NRP", "METC", "SXC", "ARCH", "CEIX"], None),
    "rare earths, names with 2008 data": (["ALB", "SQM", "FCX", "SCCO", "TECK", "UAMY", "IDR", "AMR"], "REMX"),
    "cannabis": (["TLRY", "CGC", "ACB", "CRON", "SNDL", "CURLF", "GTBIF"], "MSOS"),
}
ETFS = sorted({e for _, e in SECTORS.values() if e} | {"SPY", "XLI", "XLE"})
COST = 0.002
OUT = "/tmp/r70"

if "--download" in sys.argv:
    import yfinance as yf
    os.makedirs(OUT, exist_ok=True)
    tk = sorted({t for v, _ in SECTORS.values() for t in v} | set(ETFS))
    raw = yf.download(tk, start="2006-06-01", auto_adjust=True, progress=False, threads=True)
    raw.to_pickle(f"{OUT}/raw.pkl"); print("wrote", raw.shape, "missing:", [t for t in tk if raw["Close"][t].dropna().empty])
    sys.exit()

raw = pd.read_pickle(f"{OUT}/raw.pkl")
C, V = raw["Close"].copy(), raw["Volume"]
idx = C.index
spy = C["SPY"]
R = C.pct_change(fill_method=None)
# drop obviously broken prints (single-day moves > +300% / < -90% that reverse) so one bad series can't make a row
bad = (R > 3) | (R < -0.9)
C = C.mask(bad); R = C.pct_change(fill_method=None)
r5 = C.pct_change(5, fill_method=None); hi20 = C.rolling(20).max()
ok = (C >= 3) & ((C * V).rolling(20).mean() >= 5e6)
START = int(np.searchsorted(idx, pd.Timestamp("2008-01-01")))


def tstat(x):
    x = np.asarray(x, float)
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else 0.0


def loo_index(tickers):
    """Per ticker: cumulative index of the equal-weight daily return of the OTHER basket names (NaN-safe)."""
    tk = [t for t in tickers if t in C.columns]
    r = R[tk].clip(-0.5, 1.0)
    s, n = r.sum(axis=1, min_count=1).fillna(0), r.notna().sum(axis=1)
    out = {}
    for t in tk:
        own = r[t].fillna(0); cnt = n - r[t].notna().astype(int)
        m = ((s - own) / cnt.where(cnt > 0)).fillna(0)
        out[t] = (1 + m).cumprod()
    return pd.DataFrame(out)


def trade(c, b, e, rule):
    """Exit bar and return minus benchmark minus cost, in %, for an entry at bar e; None if not complete."""
    hold = 10 if rule == "sharp" else 6
    if e + hold > len(c) - 1 or np.isnan(c[e]): return None
    x = e + hold
    for k in range(e + 1, e + hold + 1):
        if c[k] >= c[e] * 1.10: x = k; break
    if np.isnan(c[x]) or np.isnan(b[e]) or np.isnan(b[x]): return None
    return x, ((c[x] / c[e] - 1) - (b[x] / b[e] - 1) - COST) * 100


def test(tickers, etf, rule, lag):
    tk = [t for t in tickers if t in C.columns and C[t].notna().sum() > 150]
    loo = loo_index(tk)
    if rule == "sharp":
        m = (r5[tk] <= -0.15) & ok[tk]
    else:
        m = (R[tk] <= -0.03) & (C[tk] / hi20[tk] - 1 <= -0.15) & ok[tk] & (spy.pct_change() <= -0.02).to_numpy()[:, None]
    rows = []
    E = C[etf].to_numpy() if etf else None
    for t in tk:
        c = C[t].to_numpy(); L = loo[t].to_numpy(); busy = -1
        lr5 = (loo[t] / loo[t].shift(5) - 1).to_numpy(); sr5 = r5[t].to_numpy()
        for i in np.flatnonzero(m[t].to_numpy()):
            if i < START or i <= busy: continue
            e = i + lag
            a = trade(c, spy.to_numpy(), e, rule)
            if a is None: continue
            x, vs_spy = a
            vs_loo = trade(c, L, e, rule)[1]
            vs_etf = np.nan
            if E is not None and not np.isnan(E[e]) and not np.isnan(E[x]) and E[e] > 0:
                vs_etf = trade(c, E, e, rule)[1]
            rows.append((idx[i], t, vs_spy, vs_loo, vs_etf, sr5[i], lr5[i])); busy = x
    return pd.DataFrame(rows, columns=["date", "t", "spy", "loo", "etf", "r5", "g5"])


def summ(df, col):
    d = df.dropna(subset=[col]).groupby("date")[col].mean()
    if len(d) < 3: return "   n/a                                   "
    e1, e2 = d.loc[:"2018"], d.loc["2019":]
    q = [d.loc[a:b].mean() if len(d.loc[a:b]) else np.nan for a, b in (("2008", "2012"), ("2013", "2018"), ("2019", "2022"), ("2023", "2026"))]
    return (f"{len(d):4d}d {d.mean():+5.2f} t{tstat(d):+4.1f} | {e1.mean() if len(e1) else np.nan:+5.2f} ({len(e1)}) "
            f"{e2.mean() if len(e2) else np.nan:+5.2f} ({len(e2)}) | " + " ".join(f"{v:+5.1f}" for v in q))


if __name__ == "__main__":
    n = 0; keep = {}
    print("Columns per benchmark: signal days, avg % per trade-day, t | 2008-18 (days) 2019-26 (days) | 08-12 13-18 19-22 23-26\n")
    for name, (tk, etf) in SECTORS.items():
        have = [t for t in tk if t in C.columns and C[t].notna().sum() > 150]
        old = sum(1 for t in have if C[t].first_valid_index() <= pd.Timestamp("2008-06-30"))
        print(f"=== {name}: {len(have)} names, {old} with 2008 data; ETF {etf or 'none'}"
              + (f" from {C[etf].first_valid_index().date()}" if etf and C[etf].notna().any() else ""))
        for rule in ("sharp", "panic"):
            for lag in (0, 1):
                df = test(tk, etf, rule, lag); n += 3
                keep[(name, rule, lag)] = df
                if df.empty: print(f"  {rule} lag{lag}: none"); continue
                print(f"  {rule:5s} lag{lag} vs SPY {summ(df, 'spy')}")
                print(f"  {'':11s} vs LOO {summ(df, 'loo')}")
                print(f"  {'':11s} vs ETF {summ(df, 'etf')}")
        df = keep[(name, "sharp", 0)]
        if len(df):
            share = (df.g5 / df.r5).clip(-1, 2)
            own = df.g5 > -0.05
            print(f"  screen (sharp, lag0, {len(df)} trades): group share of the crash median {share.median():.2f}, "
                  f"own-news crashes (group down <5%) {own.mean() * 100:.0f}%; vs SPY own-news {df[own].spy.mean():+.2f}% "
                  f"(n{own.sum()}) vs group crashes {df[~own].spy.mean():+.2f}% (n{(~own).sum()}); "
                  f"vs LOO own {df[own].loo.mean():+.2f}% group {df[~own].loo.mean():+.2f}%")
        print()
    print(f"{n} sector x rule x entry x benchmark combinations (plus the own/group split per sector)")
    pd.to_pickle(keep, f"{OUT}/trades.pkl")
