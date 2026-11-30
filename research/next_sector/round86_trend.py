"""Round 86b: a trend-following machine as the "opposite" desk (round 86 found no stock sector that rises when uranium
falls; trend funds were the only kind with near-zero correlation AND positive returns, but only since 2019-20).

Our own version, testable in both eras, long-only (a $1k cash account can't short; inverse funds are added as plain
assets): every month-end, each asset whose 12-month return beats T-bills is held, weighted by inverse 60-day volatility
(equal risk), the rest sits in T-bills (BIL). Trades at the next close after month-end (no look-ahead), 0.1% cost on
every dollar traded. Assets: US stocks (SPY), emerging (EEM), long and 7-10y Treasuries (TLT, IEF), gold (GLD), silver
(SLV), commodities (DBC), oil (USO), dollar (UUP), yen (FXY), euro (FXE), REITs (VNQ), short S&P (SH).
Compares with the nuclear core basket (equal weight, round 86) and the bot's parking (SSO): correlation, its returns in
the basket's big drawdowns, its own return per era, and a 50/50 blend vs the basket alone and vs basket + T-bills."""
import os, pickle
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
D = pickle.load(open(os.path.join(HERE, "round86_px.pkl"), "rb"))
px = D["px"]
CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
ASSETS = ["SPY", "EEM", "TLT", "IEF", "GLD", "SLV", "DBC", "USO", "UUP", "FXY", "FXE", "VNQ", "SH"]
R = px.pct_change(fill_method=None)
R = R.where(R.abs() < 0.8)
basket = R[CORE].mean(axis=1, skipna=True)


def trend(assets=ASSETS, lookback=252, vol_days=60, cost=0.001, start="2008-01-02", cash="BIL"):
    p = px[assets + [cash]].ffill()
    r = p.pct_change(fill_method=None).fillna(0)
    days = p.index[p.index >= start]
    month_ends = pd.Series(days, index=days).groupby([days.year, days.month]).last().values
    w = pd.Series(0.0, index=assets + [cash]); w[cash] = 1.0
    out, turnover, pending = [], [], None
    for i, d in enumerate(days):
        if pending is not None:  # trade at this close, decided at the previous month-end (no look-ahead)
            tw = pending
            turnover.append(float((tw - w).abs().sum()))
            day_ret = float((w * r.loc[d]).sum()) - cost * float((tw - w).abs().sum())
            w = tw
            pending = None
        else:
            day_ret = float((w * r.loc[d]).sum())
            g = w * (1 + r.loc[d])
            w = g / g.sum() if g.sum() > 0 else w
        out.append(day_ret)
        if d in month_ends:
            hist = p.loc[:d]
            if len(hist) <= lookback + 5:
                continue
            mom = hist.iloc[-1] / hist.iloc[-1 - lookback] - 1
            bill = mom[cash]
            vol = r.loc[:d].iloc[-vol_days:].std()
            live = [a for a in assets if pd.notna(mom[a]) and mom[a] > bill and vol[a] > 0 and hist[a].notna().iloc[-lookback - 1]]
            tw = pd.Series(0.0, index=assets + [cash])
            if live:
                iv = 1 / vol[live]
                tw[live] = (iv / iv.sum()) * min(1.0, len(live) / 4)  # fewer than 4 trends: part of the money stays in T-bills
            tw[cash] = 1 - tw.sum()
            pending = tw
    s = pd.Series(out, index=days)
    return s, float(np.mean(turnover)) if turnover else 0.0


def stats(r):
    r = r.dropna()
    eq = np.cumprod(1 + r)
    cagr = (eq.iloc[-1] ** (252 / len(r)) - 1) * 100
    dd = float((eq / np.maximum.accumulate(eq) - 1).min() * 100)
    sharpe = float(r.mean() / r.std() * np.sqrt(252)) if r.std() > 0 else np.nan
    return round(cagr, 1), round(dd, 1), round(sharpe, 2)


def blend(a, b, w=0.5):
    df = pd.DataFrame({"a": a, "b": b}).dropna()
    out, va, vb, m = [], 1 - w, w, None
    for d, row in df.iterrows():
        if m is not None and d.month != m:
            t = va + vb; va, vb = t * (1 - w), t * w
        m = d.month
        before = va + vb
        va *= 1 + row.a; vb *= 1 + row.b
        out.append((va + vb) / before - 1)
    return pd.Series(out, index=df.index)


if __name__ == "__main__":
    tr, to = trend()
    bil = R["BIL"].reindex(tr.index).fillna(0)
    sso = R["SSO"].reindex(tr.index)
    b = basket.reindex(tr.index)
    print(f"trend machine: average monthly turnover {to:.2f} of the account")
    eras = {"2008-18": ("2008-01-01", "2018-12-31"), "2019-26": ("2019-01-01", "2026-12-31"), "2008-26": ("2008-01-01", "2026-12-31")}
    for era, (x, y) in eras.items():
        m = (tr.index >= x) & (tr.index <= y)
        print(f"\n{era}: trend %/yr, worst, Sharpe {stats(tr[m])} | nuclear basket {stats(b[m])} | SSO {stats(sso[m])}")
        print(f"  correlation with the basket {tr[m].corr(b[m]):.2f}, with SSO {tr[m].corr(sso[m]):.2f}")
        print(f"  50/50 basket + trend {stats(blend(b[m], tr[m]))} | 50/50 basket + T-bills {stats(blend(b[m], bil[m]))}"
              f" | 50/50 SSO + trend {stats(blend(sso[m], tr[m]))} | SSO alone {stats(sso[m])}")
    # the basket's big drawdowns (round 86)
    def drawdowns(r, depth=0.25):
        eq = np.cumprod(1 + r.fillna(0)); peak, pd_, eps, trough, td = eq.iloc[0], eq.index[0], [], None, None
        for d, v in eq.items():
            if v >= peak:
                if trough is not None and trough / peak - 1 <= -depth:
                    eps.append((pd_, td, trough / peak - 1))
                peak, pd_, trough, td = v, d, None, None
            elif trough is None or v < trough:
                trough, td = v, d
        if trough is not None and trough / peak - 1 <= -depth:
            eps.append((pd_, td, trough / peak - 1))
        return eps
    EPS = drawdowns(basket[basket.index >= "2008-01-02"])
    print("\nIn the nuclear basket's drawdowns of 25%+ (basket / trend machine / SSO):")
    for p_, t_, dep in EPS:
        seg = (tr.index > p_) & (tr.index <= t_)
        if seg.sum() < 3:
            continue
        print(f"  {p_.date()} to {t_.date()}: basket {dep:.0%}, trend {np.prod(1 + tr[seg]) - 1:+.0%}, SSO {np.prod(1 + sso[seg].fillna(0)) - 1:+.0%}")
    yr = (1 + tr).groupby(tr.index.year).prod() - 1
    by = (1 + b.fillna(0)).groupby(b.index.year).prod() - 1
    print("\nBy year (trend / basket):", ", ".join(f"{y}: {yr[y]:+.0%}/{by[y]:+.0%}" for y in yr.index))
