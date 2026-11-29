"""Round 75 (2026-11-29, Sector Scout run 1): hydrogen and fuel cells, the first untested sector on README.md's
"What like ours means (test these first)" list.

Pass bar (README.md), in order, stop at the first failure:
  1. screen: sharp-drop or panic rule beats the S&P after 0.2% costs in BOTH 2008-18 and 2019-26, live exits, entry
     at the signal close (lag 0) and at the next close (lag 1), trades averaged per day;
  2. new names; 3. whole-account simulator; 4. correlation with the nuclear desk (only reached if 1 passes).
Same rule code as research/next_sector/round70_sector_screen.py (copied, not imported: that file reads /tmp/r70 at
import), judged vs SPY, vs the clean-energy ETF PBW (no hydrogen ETF with 2008 history; HDRO/HJEN start 2021) and vs the
leave-one-out (LOO) basket.

Baskets (today's listed names, so survivorship flatters: Nikola, Hyzon, Advent, Hydrogenics' old listing are gone):
  core US hydrogen / fuel cells: PLUG, FCEL, BLDP, BE, CLNE, GEVO, HYLN (pure-ish plays) + APD, LIN, CMI (big
  hydrogen-exposed industrials). Westport (WPRT) returned only 2026 prices and Chart (GTLS) is gone, so both are out.
  pure plays only: PLUG, FCEL, BLDP, BE.
  NEW names for check 2: ITM.L, CWR.L, NEL.OL, PCELL.ST (European pure plays, local-currency prices vs SPY: rough;
  not tradable on Alpaca, so they can only serve as an out-of-sample check).

Run: python3 research/next_sector/round75_hydrogen.py --download   (once; /tmp/r75/raw.pkl)
     python3 research/next_sector/round75_hydrogen.py
"""
import math, os, sys
import numpy as np, pandas as pd

SECTORS = {
    "hydrogen core US (10)": (["PLUG", "FCEL", "BLDP", "BE", "CLNE", "GEVO", "HYLN", "APD", "LIN", "CMI"], "PBW"),
    "hydrogen pure plays (4)": (["PLUG", "FCEL", "BLDP", "BE"], "PBW"),
    "hydrogen small/mid only (7)": (["PLUG", "FCEL", "BLDP", "BE", "CLNE", "GEVO", "HYLN"], "PBW"),
    "NEW: European pure plays (4)": (["ITM.L", "CWR.L", "NEL.OL", "PCELL.ST"], None),
}
NUCLEAR = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE"]
COST = 0.002
OUT = "/tmp/r75"

if "--download" in sys.argv:
    import yfinance as yf
    os.makedirs(OUT, exist_ok=True)
    tk = sorted({t for v, _ in SECTORS.values() for t in v} | set(NUCLEAR) | {"SPY", "PBW", "ICLN", "URA"})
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
# European prices are in pence / NOK / SEK: the $3 price floor means nothing there, keep the dollar-volume-like floor only
for t in ("ITM.L", "CWR.L", "NEL.OL", "PCELL.ST"):
    if t in C.columns:
        fx = 0.0125 if t.endswith(".L") else 0.095  # pence->USD ~0.0125, NOK/SEK->USD ~0.095 (rough, for the floor only)
        ok[t] = ((C[t] * V[t] * fx).rolling(20).mean() >= 2e6)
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
    H = SECTORS["hydrogen small/mid only (7)"][0]
    for a, b in (("2010", "2018"), ("2019", "2026")):
        print(f"corr {a}-{b}: hydrogen small/mid basket vs nuclear core {bk(H, a, b).corr(bk(NUCLEAR, a, b)):.2f}, vs SPY "
              f"{bk(H, a, b).corr(R['SPY'].loc[a:b]):.2f}")
    print(f"\n{n} sector x rule x entry x benchmark combinations")
