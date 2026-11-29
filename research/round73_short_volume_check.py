"""Round 73c: robustness of 'sharp drop + high short-volume ratio rebounds better' (from round73_short_volume.py).

The first pass counted every day a stock sat 15%+ down over 5 sessions (overlapping windows). Here each stock trades the
way the live sharp_drop rule does: one trade at a time per stock, take profit at a +10% close, else sell after 10
sessions, return minus SPY over the same days, 0.2% cost, trades averaged per entry day.

Two timings:
  live : signal and buy at the day-0 close; the svr filter can only use FINRA files through day -1 (they post after 6pm)
  lag1 : buy at the day+1 close; the filter uses files through day 0 (the Pattern Lab convention)
Groups by the svr percentile (5-day short-volume ratio minus its 60-day norm, ranked over the stock's trailing year):
  high >= 0.7, mid, low <= 0.3.
Also: by year, without 2020, without the single best stock, nuclear vs related, and (--wide) the tier-2 big-stock list
as an out-of-sample universe (/tmp/shvw files, /tmp/wide/wide.pkl closes).
"""
import glob, os, sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from round73_short_volume import universe, tstat, NUC  # noqa: E402

COST, TP, HOLD, DROP = 0.2, 10.0, 10, -15.0


def load(raw):
    recs = []
    for f in sorted(glob.glob(f"{raw}/*.txt")):
        d = os.path.basename(f)[:8]
        for ln in open(f).read().splitlines():
            p = ln.split("|")
            if len(p) >= 6:
                try:
                    recs.append((d, p[2], float(p[3]), float(p[5])))
                except ValueError:
                    pass
    g = pd.DataFrame(recs, columns=["d", "t", "sv", "tv"]).groupby(["d", "t"])[["sv", "tv"]].sum().reset_index()
    g["d"] = pd.to_datetime(g.d)
    return g.pivot(index="d", columns="t", values="sv"), g.pivot(index="d", columns="t", values="tv")


def svr_pct(sv, tv, names):
    s5 = sv[names].rolling(5, min_periods=4).sum() / tv[names].rolling(5, min_periods=4).sum()
    s60 = sv[names].rolling(60, min_periods=40).sum() / tv[names].rolling(60, min_periods=40).sum()
    return ((s5 - s60) * 100).rolling(252, min_periods=120).rank(pct=True)


def trades(C, V, spy, pct, names, timing):
    out = []
    ret5 = (C / C.shift(5) - 1) * 100
    dollar = (C * V).rolling(20).mean() if V is not None else None
    n = len(C)
    for t in names:
        c = C[t].values
        r5 = ret5[t].values
        pv = pct[t].values
        dv = dollar[t].values if dollar is not None else np.full(n, 1e9)
        i, busy_until = 60, -1
        while i < n - HOLD - 2:
            if i > busy_until and r5[i] <= DROP and c[i] >= 3 and dv[i] >= 5e6:
                e = i if timing == "live" else i + 1
                p = pv[i - 1] if timing == "live" else pv[i]
                if not np.isfinite(p):
                    i += 1
                    continue
                x = e + HOLD
                for k in range(e + 1, e + HOLD + 1):
                    if c[k] / c[e] - 1 >= TP / 100:
                        x = k
                        break
                if np.isfinite(c[e]) and np.isfinite(c[x]):
                    r = (c[x] / c[e] - 1) * 100 - (spy[x] / spy[e] - 1) * 100 - COST
                    out.append(dict(t=t, d=C.index[e], r=r, p=p))
                busy_until = x
                i = x + 1
                continue
            i += 1
    return pd.DataFrame(out)


def summarize(df, label):
    rows = []
    for g, m in (("high", df.p >= 0.7), ("mid", (df.p > 0.3) & (df.p < 0.7)), ("low", df.p <= 0.3), ("all", df.p == df.p)):
        s = df[m]
        if len(s) < 10:
            continue
        per = s.groupby("d").r.mean()
        a, b = per[per.index < "2019-01-01"], per[per.index >= "2019-01-01"]
        rows.append(dict(set=label, svr=g, trades=len(s), mean=per.mean(), t=tstat(per), m_09_18=a.mean(), t_09_18=tstat(a),
                         n_09_18=len(a), m_19_26=b.mean(), t_19_26=tstat(b), n_19_26=len(b), hit=(s.r > 0).mean()))
    hi, lo = df[df.p >= 0.7].groupby("d").r.mean(), df[df.p <= 0.3].groupby("d").r.mean()
    if len(hi) > 5 and len(lo) > 5:
        diff = hi.mean() - lo.mean()
        se = np.sqrt(hi.var() / len(hi) + lo.var() / len(lo))
        rows.append(dict(set=label, svr="high-low", mean=diff, t=diff / se))
    return rows


def main():
    nuc, rel = universe()
    sv, tv = load("/tmp/shv")
    px = pd.read_pickle("/tmp/sz/daily_max.pkl")
    idx = px["Close"]["SPY"].dropna().index
    idx = idx[(idx >= sv.index[0]) & (idx <= sv.index[-1])]
    names = [t for t in nuc + rel if t in px["Close"] and t in sv]
    C, V = px["Close"][names].reindex(idx), px["Volume"][names].reindex(idx)
    spy = px["Close"]["SPY"].reindex(idx).values
    pct = svr_pct(sv.reindex(idx), tv.reindex(idx), names)
    rows = []
    res = {}
    for timing in ("live", "lag1"):
        df = trades(C, V, spy, pct, names, timing)
        res[timing] = df
        rows += summarize(df, f"{timing} all")
        rows += summarize(df[df.t.isin(nuc)], f"{timing} nuclear10")
        rows += summarize(df[~df.t.isin(nuc)], f"{timing} related")
        rows += summarize(df[df.d.dt.year != 2020], f"{timing} ex-2020")
        best = df[df.p >= 0.7].groupby("t").r.sum().idxmax()
        rows += summarize(df[df.t != best], f"{timing} ex-{best}")
    if "--wide" in sys.argv and os.path.exists("/tmp/shvw"):
        svw, tvw = load("/tmp/shvw")
        w = pd.read_pickle("/tmp/wide/wide.pkl")
        wc = w["Adj Close"] if "Adj Close" in w else w["Close"]
        wv = w["Volume"]
        wn = [t for t in svw.columns if t in wc and t not in names]
        Cw, Vw = wc[wn].reindex(idx), wv[wn].reindex(idx)
        pw = svr_pct(svw.reindex(idx), tvw.reindex(idx), wn)
        for timing in ("live", "lag1"):
            df = trades(Cw, Vw, spy, pw, wn, timing)
            res["wide_" + timing] = df
            rows += summarize(df, f"WIDE {timing}")
    out = pd.DataFrame(rows)
    pd.set_option("display.width", 250)
    print(out.round(2).to_string(index=False))
    d = res["live"]
    d["y"] = d.d.dt.year
    d["grp"] = np.where(d.p >= 0.7, "high", np.where(d.p <= 0.3, "low", "mid"))
    print("\nlive timing, mean excess per trade by year:")
    print(d.pivot_table(index="y", columns="grp", values="r", aggfunc=["mean", "count"]).round(1).to_string())
    return res


if __name__ == "__main__":
    main()
