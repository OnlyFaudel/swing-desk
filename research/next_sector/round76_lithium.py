"""Round 76 (2026-11-29, Sector Scout run 2): lithium on its own, the next untested sector on README.md's
"What like ours means (test these first)" list (hydrogen was round 75).

Pass bar (README.md), in order, stop at the first failure:
  1. screen: sharp-drop or panic rule beats the S&P after 0.2% costs in BOTH 2008-18 and 2019-26, live exits, entry
     at the signal close (lag 0) and at the next close (lag 1), trades averaged per day;
  2. new names; 3. whole-account simulator; 4. correlation with the nuclear desk (only reached if 1 passes).
Same rule code as research/next_sector/round70_sector_screen.py / round75_hydrogen.py (copied, not imported), judged vs
SPY, vs the lithium ETF LIT (from 2010-07) and vs the leave-one-out (LOO) basket.

Baskets (today's listed names, so survivorship flatters: Livent and Arcadium were bought out, Piedmont merged into Elevra,
old Lithium Americas split in 2023, Orocobre/Allkem/Galaxy are gone; Yahoo had no PLL or Sayona history):
  US-tradable lithium: ALB, SQM, LAR (Lithium Argentina, old Lithium Americas/Western Lithium, Yahoo from 2008-09),
  SGML, SLI, LAC (new, 2023), ATLX, ELVR (2025), IONR. FMC left out: it sold lithium only as a small side business
  until the 2018 Livent spin-off, and is an ag-chemicals company.
  big two only: ALB, SQM (the only names liquid in 2008-12).
  small/mid only: LAR, SGML, SLI, LAC, ATLX, ELVR, IONR.
  NEW names for check 2 (A): PLS.AX, MIN.AX, IGO.AX, LTR.AX, CXO.AX (Australian lithium miners; AUD prices
  vs SPY, rough; not tradable on Alpaca; before ~2016 most were not lithium companies, so 2008-15 trades there are
  really gold/nickel/iron-ore explorers and services).
  NEW names for check 2 (B): Chinese lithium A-shares Ganfeng 002460.SZ, Tianqi 002466.SZ, Chengxin 002240.SZ, Yahua
  002497.SZ, Sinomine 002738.SZ, Yongxing 002756.SZ (CNY prices vs SPY, rough; +-10% daily limits and long trading
  suspensions; not tradable on Alpaca).

Run: python3 research/next_sector/round76_lithium.py --download   (once; /tmp/r76/raw.pkl)
     python3 research/next_sector/round76_lithium.py
"""
import math, os, sys
import numpy as np, pandas as pd

SECTORS = {
    "lithium US-tradable (9)": (["ALB", "SQM", "LAR", "SGML", "SLI", "LAC", "ATLX", "ELVR", "IONR"], "LIT"),
    "lithium big two (2)": (["ALB", "SQM"], "LIT"),
    "lithium small/mid only (7)": (["LAR", "SGML", "SLI", "LAC", "ATLX", "ELVR", "IONR"], "LIT"),
    "NEW: Australian lithium miners (5)": (["PLS.AX", "MIN.AX", "IGO.AX", "LTR.AX", "CXO.AX"], "LIT"),
    "NEW: Chinese lithium A-shares (6)": (["002460.SZ", "002466.SZ", "002240.SZ", "002497.SZ", "002738.SZ", "002756.SZ"], "LIT"),
    "NEW: Australian + Chinese together (11)": (["PLS.AX", "MIN.AX", "IGO.AX", "LTR.AX", "CXO.AX", "002460.SZ", "002466.SZ",
                                                  "002240.SZ", "002497.SZ", "002738.SZ", "002756.SZ"], "LIT"),
}
NUCLEAR = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE"]
COST = 0.002
OUT = "/tmp/r76"

if "--download" in sys.argv:
    import yfinance as yf
    os.makedirs(OUT, exist_ok=True)
    tk = sorted({t for v, _ in SECTORS.values() for t in v} | set(NUCLEAR) | {"SPY", "LIT", "URA"})
    raw = yf.download(tk, start="2006-06-01", auto_adjust=True, progress=False, threads=True)
    raw.to_pickle(f"{OUT}/raw.pkl"); print("wrote", raw.shape); sys.exit()

raw = pd.read_pickle(f"{OUT}/raw.pkl")
C, V = raw["Close"].copy(), raw["Volume"]
# foreign names trade on other calendars: align to the SPY calendar (forward-fill at most 3 days)
keep = C["SPY"].notna()
C, V = C.loc[keep].copy(), V.loc[keep].copy()
FOREIGN = [t for t in C.columns if "." in t]
C[FOREIGN] = C[FOREIGN].ffill(limit=3)
idx = C.index; spy = C["SPY"]
R = C.pct_change(fill_method=None)
C = C.mask((R > 3) | (R < -0.9)); R = C.pct_change(fill_method=None)
r5 = C.pct_change(5, fill_method=None); hi20 = C.rolling(20).max()
ok = (C >= 3) & ((C * V).rolling(20).mean() >= 5e6)
# Australian prices are in AUD: price floor A$0.50 (penny explorers out), dollar-volume floor US$2M at ~0.70 USD/AUD;
# Chinese A-shares in CNY: price floor CNY 3, dollar-volume floor US$5M at ~0.14 USD/CNY (suspended days have no volume)
for t in FOREIGN:
    if t.endswith(".AX"): ok[t] = (C[t] >= 0.5) & ((C[t] * V[t] * 0.70).rolling(20).mean() >= 2e6)
    else: ok[t] = (C[t] >= 3) & (V[t] > 0) & ((C[t] * V[t] * 0.14).rolling(20).mean() >= 5e6)
START = int(np.searchsorted(idx, pd.Timestamp("2008-01-01")))
spy_dn = (spy.pct_change() <= -0.02).to_numpy()


def tstat(x):
    x = np.asarray(x, float)
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else 0.0


def loo_index(tk):
    r = R[tk].clip(-0.5, 1.0); s, n = r.sum(axis=1, min_count=1).fillna(0), r.notna().sum(axis=1)
    return pd.DataFrame({t: (1 + ((s - r[t].fillna(0)) / (n - r[t].notna().astype(int)).where(lambda z: z > 0)).fillna(0)).cumprod() for t in tk})


def trade(c, b, e, hold):
    if e + hold > len(c) - 1 or np.isnan(c[e]): return None
    x = e + hold
    for k in range(e + 1, e + hold + 1):
        if c[k] >= c[e] * 1.10: x = k; break
    if np.isnan(c[x]) or np.isnan(b[e]) or np.isnan(b[x]): return None
    return x, ((c[x] / c[e] - 1) - (b[x] / b[e] - 1) - COST) * 100


def test(tickers, etf, rule, lag):
    tk = [t for t in tickers if t in C.columns and C[t].notna().sum() > 150]
    loo = loo_index(tk); E = C[etf].to_numpy() if etf else None
    hold = 10 if rule == "sharp" else 6
    rows = []
    for t in tk:
        c = C[t].to_numpy(); okk = ok[t].to_numpy(); L = loo[t].to_numpy(); busy = -1
        if rule == "sharp": m = (r5[t] <= -0.15).to_numpy() & okk
        else: m = (R[t] <= -0.03).to_numpy() & (C[t] / hi20[t] - 1 <= -0.15).to_numpy() & spy_dn & okk
        lr5 = (loo[t] / loo[t].shift(5) - 1).to_numpy(); sr5 = r5[t].to_numpy()
        for i in np.flatnonzero(m):
            if i < START or i <= busy: continue
            a = trade(c, spy.to_numpy(), i + lag, hold)
            if a is None: continue
            x, vs = a
            vl = trade(c, L, i + lag, hold)[1]
            ve = np.nan
            if E is not None and not np.isnan(E[i + lag]) and not np.isnan(E[x]):
                ve = trade(c, E, i + lag, hold)[1]
            rows.append((idx[i], t, vs, vl, ve, sr5[i], lr5[i])); busy = x
    return pd.DataFrame(rows, columns=["date", "t", "spy", "loo", "etf", "r5", "g5"])


def summ(df, col):
    d = df.dropna(subset=[col]).groupby("date")[col].mean()
    if len(d) < 3: return "   n/a"
    e1, e2 = d.loc[:"2018"], d.loc["2019":]
    q = [d.loc[a:b].mean() if len(d.loc[a:b]) else np.nan for a, b in (("2008", "2012"), ("2013", "2018"), ("2019", "2022"), ("2023", "2026"))]
    return (f"{len(d):4d}d {d.mean():+5.2f} t{tstat(d):+4.1f} | 08-18 {e1.mean() if len(e1) else np.nan:+5.2f} ({len(e1)}) "
            f"19-26 {e2.mean() if len(e2) else np.nan:+5.2f} ({len(e2)}) | " + " ".join(f"{v:+5.1f}" for v in q))


if __name__ == "__main__":
    n = 0
    print("signal days, avg % per trade-day, t | 2008-18 (days) 2019-26 (days) | 08-12 13-18 19-22 23-26\n")
    for name, (tk, etf) in SECTORS.items():
        have = [t for t in tk if t in C.columns and C[t].notna().sum() > 150]
        old = [t for t in have if C[t].first_valid_index() <= pd.Timestamp("2008-06-30")]
        liq08 = [t for t in old if ok[t].loc["2008":"2012"].mean() > 0.5]
        print(f"=== {name}: {len(have)} names, {len(old)} with 2008 data, {len(liq08)} passing the liquidity filter on most "
              f"2008-12 days {liq08}; missing {[t for t in tk if t not in have]}")
        for rule in ("sharp", "panic"):
            for lag in (0, 1):
                df = test(tk, etf, rule, lag); n += 3
                if df.empty: print(f"  {rule} lag{lag}: none"); continue
                print(f"  {rule:5s} lag{lag} vs SPY {summ(df, 'spy')}")
                print(f"  {'':11s} vs LOO {summ(df, 'loo')}")
                if etf: print(f"  {'':11s} vs {etf} {summ(df, 'etf')}")
                if rule == "sharp" and lag == 0:
                    share = (df.g5 / df.r5).clip(-1, 2)
                    print(f"  {'':11s} group share of the crash (median) {share.median():.2f}; trades per name "
                          + ", ".join(f"{k} {v}" for k, v in df.t.value_counts().items()))
        print()
    bk = lambda tk, a, b: R[[t for t in tk if t in R.columns]].loc[a:b].mean(axis=1)
    H = SECTORS["lithium US-tradable (9)"][0]
    for a, b in (("2010", "2018"), ("2019", "2026")):
        print(f"corr {a}-{b}: lithium US basket vs nuclear core {bk(H, a, b).corr(bk(NUCLEAR, a, b)):.2f}, vs SPY "
              f"{bk(H, a, b).corr(R['SPY'].loc[a:b]):.2f}")
    # group level: LIT down 10%+ in 5 sessions, then 10 sessions (live exit at +10%), vs SPY, signal and next close
    for lag in (0, 1):
        g = pd.DataFrame(index=idx); c = C["LIT"].to_numpy(); m = (r5["LIT"] <= -0.10).to_numpy(); busy = -1; out = []
        for i in np.flatnonzero(m):
            if i < START or i <= busy: continue
            a = trade(c, spy.to_numpy(), i + lag, 10)
            if a: out.append((idx[i], a[1])); busy = a[0]
        d = pd.Series(dict(out))
        print(f"LIT group crash (-10%/5d), lag{lag}: {len(d)} signals {d.mean():+.2f} t{tstat(d):+.1f} | 08-18 "
              f"{d.loc[:'2018'].mean():+.2f} ({len(d.loc[:'2018'])}) 19-26 {d.loc['2019':].mean():+.2f} ({len(d.loc['2019':])})")
    print(f"\n{n} sector x rule x entry x benchmark combinations")
