"""Round 80 (Explorer, beat etf_flows): does the Sprott Physical Uranium Trust selling new units (= buying physical
uranium) predict our uranium names?

Data: SPUT units outstanding from yfinance get_shares_full (ticker SRUUF), Jul 2021 onward (the trust only exists in
this form since Jul 2021, so there is NO 2008-18 era: practice-book material at best). Prices: yfinance daily closes.

Signal (no look-ahead): on day t, units outstanding grew >= X% over the previous 10 sessions, using the share count
known as of t-2 (Yahoo's share-count dates can lag the trust's own reports; 2 extra sessions of slack). Entry at the
close of t+1 (house LAG=1), hold H sessions, return minus SPY, 0.2% round-trip cost. Non-overlapping signals per
ticker; trades on the same entry day are averaged first (clustered by day). Compared against the unconditional
average over the same span and against a momentum control (miners' own 10-day return in the same top bucket),
because the trust can only issue at a premium, i.e. when uranium sentiment is already hot.
"""
import itertools, json, sys
import numpy as np
import pandas as pd
import yfinance as yf

MINERS = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "URA", "URNM", "LEU"]
COST = 0.2


def load():
    sh = yf.Ticker("SRUUF").get_shares_full(start="2021-07-01")
    sh.index = pd.to_datetime(sh.index).tz_localize(None).normalize()
    sh = sh[~sh.index.duplicated(keep="last")].sort_index()
    px = yf.download(MINERS + ["SPY"], start="2021-07-01", auto_adjust=True, progress=False)["Close"]
    px.index = pd.to_datetime(px.index).tz_localize(None)
    units = sh.reindex(px.index, method="ffill")
    return units, px


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 and x.std() > 0 else float("nan")


def run(units, px, thr, h, ctrl=False):
    known = units.shift(2)
    grow = (known / known.shift(10) - 1) * 100
    sig_day = grow >= thr
    if ctrl:  # momentum control: same number of days, chosen by the miners' own 10-day return instead
        mom = (px[MINERS].mean(axis=1) / px[MINERS].mean(axis=1).shift(10) - 1)
        n = int(sig_day.sum())
        sig_day = mom >= mom.dropna().sort_values().iloc[-max(n, 1)] if n else sig_day
    by_day = {}
    for t in MINERS:
        p = px[t].dropna()
        idx = p.index
        nxt_ok = -1
        for i, d in enumerate(idx):
            if i <= nxt_ok or not bool(sig_day.get(d, False)):
                continue
            e = i + 1
            x = e + h
            if x >= len(idx):
                break
            r = (p.iloc[x] / p.iloc[e] - 1) * 100
            s = (px["SPY"].loc[idx[x]] / px["SPY"].loc[idx[e]] - 1) * 100
            by_day.setdefault(idx[e], []).append(r - s - COST)
            nxt_ok = x
    v = [np.mean(a) for a in by_day.values()]
    return len(v), (np.mean(v) if v else float("nan")), tstat(v), sorted(by_day)


def base(px, h):
    out = []
    for t in MINERS:
        p = px[t].dropna()
        r = (p.shift(-h) / p - 1) * 100 - (px["SPY"].reindex(p.index).shift(-h) / px["SPY"].reindex(p.index) - 1) * 100
        out.append(r)
    return pd.concat(out, axis=1).mean(axis=1).dropna().mean() - COST


if __name__ == "__main__":
    units, px = load()
    print("units", units.dropna().index[0].date(), units.dropna().iloc[0], "->", units.dropna().index[-1].date(), units.dropna().iloc[-1])
    g = units.pct_change(10) * 100
    print("10-session growth >0.5%:", int((g >= 0.5).sum()), "days; >2%:", int((g >= 2).sum()))
    rows = []
    for thr, h in itertools.product((0.25, 0.5, 1.0, 2.0), (5, 10, 20)):
        n, m, t, days = run(units, px, thr, h)
        nc, mc, tc, _ = run(units, px, thr, h, ctrl=True)
        rows.append(dict(thr=thr, h=h, n_days=n, mean=round(m, 2), t=round(t, 2), base=round(base(px, h), 2),
                         ctrl_n=nc, ctrl_mean=round(mc, 2), ctrl_t=round(tc, 2)))
    # split halves for the best-looking cell
    df = pd.DataFrame(rows)
    print(df.to_string(index=False))
    for thr, h in ((0.5, 10), (0.5, 20), (1.0, 20)):
        n, m, t, days = run(units, px, thr, h)
        # era split inside the short history: 2021-23 vs 2024-26
        u1 = units.copy(); u1[u1.index >= "2024-01-01"] = np.nan
        u2 = units.copy(); u2[u2.index < "2024-01-01"] = np.nan
        a = run(u1, px, thr, h)
        b = run(u2, px, thr, h)
        print(f"thr {thr} h {h}: all n={n} mean={m:.2f} t={t:.2f} | 2021-23 n={a[0]} mean={a[1]:.2f} t={a[2]:.2f} | 2024-26 n={b[0]} mean={b[1]:.2f} t={b[2]:.2f}")
    print("variants tried:", len(rows) * 2 + 6)
