"""Round 82 (2026-11-29, Sector Scout run 5): China ADRs (US-listed Chinese internet, consumer, education and EV names).
README.md's "test these first" list is done or does not genuinely fit (hydrogen 75, lithium 76, steel 77, fertilizers 79
rejected; uranium-adjacent Canadian juniors are our own theme, so they can never be a separate bet (check 4), and they
trade on the TSX-V, not Alpaca; airlines and casinos are rated a weaker fit there). So this is a NEW sector proposed with
the same traits: a theme group that booms and busts together on policy (Beijing's 2021 crackdown, stimulus rallies in
Sep 2024, US delisting and tariff threats), heavy retail interest and high short interest in the small/mid names, a
long-term demand story (Chinese consumption, cheap valuations) so crashes get bought back, and a driver that is not US
power demand.

Pass bar (README.md), in order, stop at the first failure:
  1. screen: sharp-drop or panic rule beats the S&P after 0.2% costs in BOTH 2008-18 and 2019-26, live exits, entry
     at the signal close (lag 0) and at the next close (lag 1), trades averaged per day;
  2. new names; 3. whole-account simulator; 4. correlation with the nuclear desk.
Same rule code as research/next_sector/round79_fertilizers.py (copied, not imported), judged vs SPY, vs FXI (China large
caps, from 2004; KWEB only starts 2013) and vs the leave-one-out (LOO) basket.

Baskets (today's listed names, so survivorship flatters a lot here: SINA, Sohu's Changyou, Ctrip-era peers, Perfect World,
Shanda, Giant, 51job, Home Inns, Qihoo 360, Momo's peers, Luckin (delisted 2020, now OTC), the SOE ADRs (China Mobile,
PetroChina, Sinopec, China Life, Chalco, the airlines; delisted 2021-23) and many small frauds are gone):
  core US-tradable (16): BABA, PDD, JD, BIDU, NTES, TCOM, EDU, TAL, VIPS, HTHT, BILI, NIO, LI, XPEV, FUTU, BEKE.
  long history (7, listed by 2012): BIDU, NTES, TCOM, EDU, TAL, HTHT, VIPS.
  small/mid high-beta (8): BILI, NIO, XPEV, LI, FUTU, TAL, EDU, VIPS.
  NEW names for check 2 (A), US-listed Chinese names not in the core (juniors, mid-tiers, recent listings): SOHU, MLCO,
  JOYY, ATHM, WB, MOMO, IQ, TME, YMM, ZTO, NOAH, QFIN, FINV, LX, GOTU, HUYA, DOYU, KC, TIGR, GDS, MNSO, BZ, YRD, XNET,
  CAAS, UTSI (Chinese solar left out: round 70 tested solar).
  NEW names for check 2 (B), Hong Kong-listed Chinese tech/consumer names with 2008 history, in HKD vs SPY (rough; not on
  Alpaca): Tencent 0700, Lenovo 0992, ZTE 0763, Kingsoft 3888, Geely 0175, BYD 1211, Sunny Optical 2382, AAC 2018,
  Kingdee 0268, Li Ning 2331, Anta 2020, Galaxy Entertainment 0027, BYD Electronic 0285, SMIC 0981.

Run: python3 research/next_sector/round82_china_adrs.py --download   (once; /tmp/r82/raw.pkl)
     python3 research/next_sector/round82_china_adrs.py
"""
import math, os, sys
import numpy as np, pandas as pd

CORE = ["BABA", "PDD", "JD", "BIDU", "NTES", "TCOM", "EDU", "TAL", "VIPS", "HTHT", "BILI", "NIO", "LI", "XPEV", "FUTU", "BEKE"]
LONG = ["BIDU", "NTES", "TCOM", "EDU", "TAL", "HTHT", "VIPS"]
SMALL = ["BILI", "NIO", "XPEV", "LI", "FUTU", "TAL", "EDU", "VIPS"]
NEWA = ["SOHU", "MLCO", "JOYY", "ATHM", "WB", "MOMO", "IQ", "TME", "YMM", "ZTO", "NOAH", "QFIN", "FINV", "LX", "GOTU",
        "HUYA", "DOYU", "KC", "TIGR", "GDS", "MNSO", "BZ", "YRD", "XNET", "CAAS", "UTSI"]
NEWB = ["0700.HK", "0992.HK", "0763.HK", "3888.HK", "0175.HK", "1211.HK", "2382.HK", "2018.HK", "0268.HK", "2331.HK",
        "2020.HK", "0027.HK", "0285.HK", "0981.HK"]
SECTORS = {
    "China ADRs core US-tradable (16)": (CORE, "FXI"),
    "long history, listed by 2012 (7)": (LONG, "FXI"),
    "small/mid high-beta (8)": (SMALL, "FXI"),
    "NEW (A): US-listed Chinese names not in the core (26)": (NEWA, "FXI"),
    "NEW (B): Hong Kong-listed tech/consumer (14)": (NEWB, "FXI"),
    "NEW, A + B together": (NEWA + NEWB, "FXI"),
}
NUCLEAR = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE"]
COST = 0.002
OUT = "/tmp/r82"
FX = {".HK": 0.128}

if "--download" in sys.argv:
    import yfinance as yf
    os.makedirs(OUT, exist_ok=True)
    tk = sorted({t for v, _ in SECTORS.values() for t in v} | set(NUCLEAR) | {"SPY", "FXI", "KWEB", "MCHI", "URA"})
    raw = yf.download(tk, start="2006-06-01", auto_adjust=True, progress=False, threads=True)
    raw.to_pickle(f"{OUT}/raw.pkl"); print("wrote", raw.shape); sys.exit()

raw = pd.read_pickle(f"{OUT}/raw.pkl")
C, V = raw["Close"].copy(), raw["Volume"]
keep = C["SPY"].notna()
C, V = C.loc[keep].copy(), V.loc[keep].copy()
FOREIGN = [t for t in C.columns if "." in t]
C[FOREIGN] = C[FOREIGN].ffill(limit=3)
idx = C.index; spy = C["SPY"]
R = C.pct_change(fill_method=None)
C = C.mask((R > 3) | (R < -0.9)); R = C.pct_change(fill_method=None)
r5 = C.pct_change(5, fill_method=None); hi20 = C.rolling(20).max()
ok = (C >= 3) & ((C * V).rolling(20).mean() >= 5e6)
# foreign names: price floor US$3 equivalent, dollar-volume floor US$5M at rough FX (suspended days have no volume)
for t in FOREIGN:
    fx = FX["." + t.split(".")[-1]]
    ok[t] = (C[t] * fx >= 3) & (V[t] > 0) & ((C[t] * V[t] * fx).rolling(20).mean() >= 5e6)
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
    H = CORE
    for a, b in (("2010", "2018"), ("2019", "2026")):
        print(f"corr {a}-{b}: China ADR core basket vs nuclear core {bk(H, a, b).corr(bk(NUCLEAR, a, b)):.2f}, vs SPY "
              f"{bk(H, a, b).corr(R['SPY'].loc[a:b]):.2f}")
    # group level: FXI / KWEB down 10%+ in 5 sessions, then 10 sessions (live exit at +10%), vs SPY, signal and next close
    for G, lag in [(g, l) for g in ("FXI", "KWEB") for l in (0, 1)]:
        g = pd.DataFrame(index=idx); c = C[G].to_numpy(); m = (r5[G] <= -0.10).to_numpy(); busy = -1; out = []
        for i in np.flatnonzero(m):
            if i < START or i <= busy: continue
            a = trade(c, spy.to_numpy(), i + lag, 10)
            if a: out.append((idx[i], a[1])); busy = a[0]
        d = pd.Series(dict(out))
        print(f"{G} group crash (-10%/5d), lag{lag}: {len(d)} signals {d.mean():+.2f} t{tstat(d):+.1f} | 08-18 "
              f"{d.loc[:'2018'].mean():+.2f} ({len(d.loc[:'2018'])}) 19-26 {d.loc['2019':].mean():+.2f} ({len(d.loc['2019':])})")
    print(f"\n{n} sector x rule x entry x benchmark combinations")
