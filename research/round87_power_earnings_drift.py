"""Round 87 (Night Shift, 2026-11-30): do earnings beats in the power names drift? (Radar question, 2026-11-29)

Question: "Test whether earnings-beat-plus-guidance-raise days in power names (CEG, VST, TLN) predict drift over 5-20 sessions."
CEG (2022), VST (2016) and TLN (2023) are too young alone, so the main group adds the other merchant / nuclear-owning power
names with 2008 history: NRG, PEG, EXC. Independent checks: (a) 25 regulated utilities, (b) our nuclear / uranium names.
Guidance raises have no free history, so "beat" = Yahoo EPS surprise > 0, and "beat + raise" is proxied by a beat with a
strong reaction (the market's own read of the guidance).

Dates: Yahoo earnings dates are sometimes a session or two off (VST Q3 2026: Yahoo Nov 9, SEC 8-K Nov 6), so the reaction
is measured over a window: close of session i0-2 to close of i0+1 (i0 = first session on/after Yahoo's date). Entries at the
window's last close ("signal close", already known then) and the next close ("live", what the bot does). No look-ahead:
the surprise is public on the report day, inside the window.
Excess vs SPY (and vs XLU for utilities), minus 0.2% round-trip cost. Same-day entries averaged into one observation
before the t-stat (clustered by day). Eras 2008-18 and 2019-26.

Run: python3 research/round87_power_earnings_drift.py   (downloads with yfinance, caches in $SCR or /tmp/r87)
"""
import os, json, warnings
import numpy as np, pandas as pd, yfinance as yf
warnings.filterwarnings("ignore")
SCR = os.environ.get("SCR", "/tmp/r87"); os.makedirs(SCR, exist_ok=True)
POWER = ["CEG", "VST", "TLN", "NRG", "PEG", "EXC"]
UTIL = ["NEE", "DUK", "SO", "D", "AEP", "XEL", "ETR", "PCG", "EIX", "FE", "PPL", "AES", "ED", "SRE", "WEC", "ES", "DTE",
        "CNP", "NI", "AEE", "CMS", "PNW", "OGE", "IDA", "LNT"]
NUC = ["CCJ", "BWXT", "LEU", "UEC", "UUUU", "DNN", "NXE", "OKLO", "SMR"]
ALL = POWER + UTIL + NUC
COST = 0.002
H = (5, 10, 20)


def load():
    pf = f"{SCR}/px.pkl"
    if os.path.exists(pf):
        px = pd.read_pickle(pf)
    else:
        px = yf.download(ALL + ["SPY", "XLU"], start="2007-06-01", auto_adjust=True, progress=False)["Close"]
        px.to_pickle(pf)
    ef = f"{SCR}/ed.csv"
    if os.path.exists(ef):
        ed = pd.read_csv(ef, parse_dates=["d"])
    else:
        rows = []
        for t in ALL:
            try:
                e = yf.Ticker(t).get_earnings_dates(limit=100)
            except Exception:
                continue
            if e is None or e.empty:
                continue
            for ts, r in e.iterrows():
                rows.append((t, ts.tz_localize(None).normalize(), r.get("EPS Estimate"), r.get("Reported EPS"), r.get("Surprise(%)")))
        ed = pd.DataFrame(rows, columns=["t", "d", "est", "rep", "surp"]).dropna(subset=["rep"])
        ed = ed.drop_duplicates(["t", "d"]).sort_values(["t", "d"])
        ed.to_csv(ef, index=False)
    return px, ed


def events(px, ed):
    idx = px.index; out = []
    for r in ed.itertuples():
        if r.d < pd.Timestamp("2008-01-01") or r.t not in px:
            continue
        c = px[r.t]; i0 = idx.searchsorted(r.d)
        if i0 < 3 or i0 + 2 + max(H) >= len(idx) or np.isnan(c.iloc[i0 - 2]) or np.isnan(c.iloc[i0 + 1]):
            continue
        s, xl = px["SPY"], px["XLU"]
        rx = (c.iloc[i0 + 1] / c.iloc[i0 - 2] - 1) - (s.iloc[i0 + 1] / s.iloc[i0 - 2] - 1)
        surp = r.surp if pd.notna(r.surp) else ((r.rep - r.est) / abs(r.est) * 100 if pd.notna(r.est) and r.est else np.nan)
        row = dict(t=r.t, d=idx[i0], yr=idx[i0].year, surp=surp, rx=rx,
                   grp="power" if r.t in POWER else "util" if r.t in UTIL else "nuc")
        for lag, k0 in (("sig", i0 + 1), ("live", i0 + 2)):
            row[f"day_{lag}"] = idx[k0]
            for h in H:
                a = c.iloc[k0 + h] / c.iloc[k0] - 1
                row[f"x{h}_{lag}"] = a - (s.iloc[k0 + h] / s.iloc[k0] - 1) - COST
                row[f"u{h}_{lag}"] = a - (xl.iloc[k0 + h] / xl.iloc[k0] - 1) - COST
        if not np.isnan(row["x20_live"]):
            out.append(row)
    return pd.DataFrame(out)


def stat(df, col, lag):
    if len(df) < 3:
        return dict(n=len(df), m=np.nan, t=np.nan, hit=np.nan)
    g = df.groupby(f"day_{lag}")[col].mean()  # cluster by entry day
    t = g.mean() / g.std() * np.sqrt(len(g)) if len(g) > 2 and g.std() > 0 else np.nan
    return dict(n=len(df), m=g.mean() * 100, t=t, hit=(df[col] > 0).mean() * 100)


def main():
    px, ed = load()
    E = events(px, ed)
    E.to_csv(f"{SCR}/events.csv", index=False)
    res = []; nvar = 0
    filters = {
        "all reports": lambda d: d.index == d.index,
        "beat": lambda d: d.surp > 0,
        "miss": lambda d: d.surp < 0,
        "beat & react>0": lambda d: (d.surp > 0) & (d.rx > 0),
        "beat & react>=+2%": lambda d: (d.surp > 0) & (d.rx >= 0.02),
        "beat & react>=+4%": lambda d: (d.surp > 0) & (d.rx >= 0.04),
        "beat & react>=+6%": lambda d: (d.surp > 0) & (d.rx >= 0.06),
        "beat & react>=+8%": lambda d: (d.surp > 0) & (d.rx >= 0.08),
        "beat>=10% & react>=+4%": lambda d: (d.surp >= 10) & (d.rx >= 0.04),
        "react<=-4% (any)": lambda d: d.rx <= -0.04,
    }
    for grp in ("power", "util", "nuc"):
        G = E[E.grp == grp]
        for fname, f in filters.items():
            S = G[f(G)]
            for lag in ("sig", "live"):
                for h in H:
                    for bench in ("x", "u"):
                        if bench == "u" and grp == "nuc":
                            continue
                        col = f"{bench}{h}_{lag}"; nvar += 1
                        row = dict(grp=grp, f=fname, lag=lag, h=h, vs="SPY" if bench == "x" else "XLU")
                        for era, m in (("08_18", S.yr <= 2018), ("19_26", S.yr >= 2019)):
                            st = stat(S[m], col, lag)
                            row.update({f"{k}_{era}": v for k, v in st.items()})
                        res.append(row)
    R = pd.DataFrame(res)
    R.to_csv(f"{SCR}/results.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
    cols = ["grp", "f", "lag", "h", "vs", "n_08_18", "m_08_18", "t_08_18", "hit_08_18", "n_19_26", "m_19_26", "t_19_26", "hit_19_26"]
    print(f"events: {len(E)} ({E.groupby('grp').size().to_dict()}); variants {nvar}")
    print(R[(R.lag == "live")][cols].round(2).to_string(index=False))
    # the 2026 power-name reports, for the record
    rec = E[(E.grp == "power") & (E.yr >= 2025)][["t", "d", "surp", "rx", "x20_live"]]
    print(rec.round(3).to_string(index=False))
    json.dump({"variants": nvar, "events": int(len(E))}, open(f"{SCR}/meta.json", "w"))


if __name__ == "__main__":
    main()
