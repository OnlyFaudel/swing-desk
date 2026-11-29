"""Round 68 (2026-11-29): Faudel's idea, cancer vaccines / mRNA / oncology as the next sector.
Same tests as round 66-67 (sharp drop, panic), entry at the next close, minus the S&P AND minus the biotech fund XBI
(the independent check that sank precious metals), 0.2% costs, no overlapping trades in a stock, trades averaged per day.
Plus a split of sharp drops into the stock's OWN crash (XBI held up) vs the GROUP's crash (XBI fell too), and the
one-day collapses (-30% or worse in a day, usually a failed trial or an FDA rejection).
Run: python3 research/next_sector/round68_cancer_mrna_scan.py   (downloads to /tmp/onc/data.pkl with yfinance)"""
import math, os, numpy as np, pandas as pd

BASKETS = {
    # long history (2008+), so both eras can be tested
    "oncology_rna_genomics_2008": ["EXEL", "INCY", "HALO", "CLDX", "AGEN", "GERN", "NKTR", "IONS", "ALNY", "ARWR",
                                   "NVAX", "ILMN", "SGMO", "DVAX", "INO", "XOMA", "OPK"],
    # the actual mRNA / cancer-vaccine / cell and gene-therapy names (mostly listed after 2013)
    "mrna_cancer_vaccine_new": ["MRNA", "BNTX", "ARCT", "IOVA", "CRSP", "NTLA", "BEAM", "ALLO", "AUTL", "IMTX",
                                "LEGN", "ADPT", "NVAX", "INO"],
}
NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE"]
COST = 0.2


def load():
    p = "/tmp/onc/data.pkl"
    if os.path.exists(p):
        return pd.read_pickle(p)
    import yfinance as yf
    names = sorted({t for v in BASKETS.values() for t in v} | set(NUC) | {"SPY", "XBI", "IBB"})
    raw = yf.download(names, start="2007-01-01", auto_adjust=True, progress=False, threads=True)
    data = {}
    for t in names:
        try:
            d = pd.DataFrame({k: raw[k][t] for k in ("Open", "High", "Low", "Close", "Volume")}).dropna(subset=["Close"])
        except KeyError:
            continue
        if len(d) > 150:
            data[t] = d
    os.makedirs("/tmp/onc", exist_ok=True)
    pd.to_pickle(data, p)
    return data


def tstat(x):
    x = np.asarray(x, float)
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else 0.0


def run(data, tickers, cond, h, bench, lag=1):
    rows = []
    spy, xbi = data["SPY"]["Close"], data["XBI"]["Close"]
    for t in tickers:
        if t not in data:
            continue
        d = data[t]; c = d["Close"]; v = d["Volume"]
        s = spy.reindex(c.index).ffill(); x = xbi.reindex(c.index).ffill()
        b = s if bench == "SPY" else x
        f = dict(r1=c.pct_change(), r5=c.pct_change(5), hi20=c.rolling(20).max().shift(1), c=c,
                 sr1=s.pct_change(), xr5=x.pct_change(5))
        ok = (c >= 3) & ((c * v).rolling(20).mean() >= 5e6) & b.notna()
        m = cond(f) & ok
        fwd = ((c.shift(-h - lag) / c.shift(-lag) - 1) - (b.shift(-h - lag) / b.shift(-lag) - 1)) * 100 - COST
        last = -10**9; idx = c.index; mm = m.to_numpy(); ff = fwd.to_numpy()
        for j in np.flatnonzero(mm & ~np.isnan(ff)):
            if j >= last + h:
                rows.append((idx[j], ff[j])); last = j
    df = pd.DataFrame(rows, columns=["date", "x"])
    if df.empty:
        return None
    day = df.groupby("date").x.mean()
    out = {"days": len(day), "avg": day.mean(), "t": tstat(day)}
    for nm, a, b in (("08-18", "2008-01-01", "2018-12-31"), ("19-26", "2019-01-01", "2099-01-01")):
        dd = day[(day.index >= a) & (day.index <= b)]
        out[nm] = (len(dd), dd.mean() if len(dd) else float("nan"), tstat(dd) if len(dd) > 2 else 0.0)
    return out


RULES = {
    "sharp (5d -15%, hold 10)": (lambda f: f["r5"] <= -0.15, 10),
    "panic (S&P -2%, stock -3%, 15% off high; hold 5)": (lambda f: (f["sr1"] <= -0.02) & (f["r1"] <= -0.03) & (f["c"] / f["hi20"] - 1 <= -0.15), 5),
    "sharp, OWN crash (XBI 5d > -3%)": (lambda f: (f["r5"] <= -0.15) & (f["xr5"] > -0.03), 10),
    "sharp, GROUP crash (XBI 5d <= -7%)": (lambda f: (f["r5"] <= -0.15) & (f["xr5"] <= -0.07), 10),
    "one-day collapse (-30% in a day, hold 10)": (lambda f: f["r1"] <= -0.30, 10),
}


def main():
    data = load()
    print("missing:", sorted({t for v in BASKETS.values() for t in v} - set(data)))
    for bname, tk in BASKETS.items():
        old = sum(1 for t in tk if t in data and data[t].index[0] <= pd.Timestamp("2008-06-30"))
        print(f"\n== {bname}: {old} of {len(tk)} names have 2008 data")
        print(f"{'rule':52s} {'vs':4s} {'days':>5s} {'avg%':>6s} {'t':>5s} | {'2008-18 n/avg/t':>19s} | {'2019-26 n/avg/t':>19s}")
        for rname, (cond, h) in RULES.items():
            for bench in ("SPY", "XBI"):
                o = run(data, tk, cond, h, bench)
                if not o:
                    print(f"{rname:52s} {bench:4s} none"); continue
                a, b = o["08-18"], o["19-26"]
                print(f"{rname:52s} {bench:4s} {o['days']:5d} {o['avg']:+6.2f} {o['t']:+5.1f} | {a[0]:4d} {a[1]:+6.2f} {a[2]:+5.1f}   | {b[0]:4d} {b[1]:+6.2f} {b[2]:+5.1f}")
    # how much these baskets move with ours and with the S&P (daily, 2019-2026)
    def basket(tk, start="2019-01-01"):
        r = pd.concat([data[t]["Close"].pct_change() for t in tk if t in data], axis=1)
        return r[r.index >= start].mean(axis=1)
    ours = basket(NUC); spy = data["SPY"]["Close"].pct_change()
    print()
    for bname, tk in BASKETS.items():
        b = basket(tk)
        print(f"{bname:30s} corr with our basket {b.corr(ours):.2f}, with the S&P {b.corr(spy.reindex(b.index)):.2f}, "
              f"yearly volatility {b.std() * math.sqrt(252) * 100:.0f}%")
    # our own names: how much of the sharp-drop bounce is the stock's own (vs URA, from Nov 2010)?
    print("\n(10 rule x bench variants per basket, 20 in all; a single t near 2 means little)")


if __name__ == "__main__":
    main()
