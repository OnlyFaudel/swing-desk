"""Round 164 (Improver, Dec 12 2026, imp-20261210-1): does a distress filter known on the day improve the panic rule?

EXE (old Chesapeake) got 11 panic buys from Jan to June 2020, the last the session before it went dark. Filter under
test: skip a panic buy when the stock's close is already X% below its highest close of the past 252 sessions (X = 60, 70,
80%), all known at the buy (closes up to and including the buy day). Every panic signal is graded, uncapped (no slots,
no cash), as the live rule trades it: SPY -2%+ that day, stock -3%+, 15%+ under its 20-day high, price > $3, 20-day dollar
volume > $5M; bought at the close, sold at the first close >= +10% or the 6th session's close; a stock that stops trading
inside the hold is booked at -90% (the simulator's DARK_LOSS). 0.2% round trip. Returns clustered by buy day.
Main: the simulator's own list (research/earned_sizing.py daily_max.pkl, total-return adjusted). Independent check: the
700 wide big stocks (wide.pkl, split-adjusted) where only the filter's removed trades matter.
Run after research/round64_data_official.py.  Output: research/round164_panic_distress.json
"""
import json, os
import numpy as np, pandas as pd
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
N = pd.read_pickle("/tmp/sz/daily_max.pkl"); W = pd.read_pickle("/tmp/wide/wide.pkl")
CFG = json.load(open(os.path.join(ROOT, "config.json")))
NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
REL = [t for t in CFG['panic_rebound']['related_universe'] if t in N['Close'] and t not in NUC]
SPY = N['Close']['SPY']; SR = SPY.pct_change()
COST, DARK = 0.002, 0.9


def signals(C, V, tickers):
    C = C[tickers]; V = V[tickers]
    R = C.pct_change(fill_method=None); hi20 = C.rolling(20, min_periods=20).max()
    hi252 = C.rolling(252, min_periods=200).max(); dv = (C * V).rolling(20).mean()
    out = []
    idx = C.index
    for i in range(253, len(idx)):
        if not (SR.iloc[i] <= -0.02):
            continue
        for t in tickers:
            c = C.iat[i, C.columns.get_loc(t)]
            if not (c > 3 and dv.iat[i, C.columns.get_loc(t)] > 5e6):
                continue
            j = C.columns.get_loc(t)
            if not (R.iat[i, j] <= -0.03 and c / hi20.iat[i, j] - 1 <= -0.15):
                continue
            ret = None
            for k in range(1, 7):
                if i + k >= len(idx):
                    break
                px = C.iat[i + k, j]
                if np.isnan(px):            # went dark inside the hold (a few dark days in a row = gone)
                    if np.isnan(C.iloc[i + k:i + k + 6, j]).all() and i + k + 5 < len(idx):
                        ret = (1 - DARK) * (C.iloc[:i + k, j].dropna().iloc[-1]) / c - 1
                        break
                    continue
                if px >= c * 1.10 or k == 6:
                    ret = px / c - 1
                    break
            if ret is None:
                continue
            out.append(dict(day=idx[i], t=t, ret=ret - COST, dd252=c / hi252.iat[i, j] - 1))
    return pd.DataFrame(out)


def clustered(df):
    if len(df) == 0:
        return dict(n=0, days=0, avg=None, t=None)
    g = df.groupby('day')['ret'].mean()
    t = g.mean() / (g.std(ddof=1) / np.sqrt(len(g))) if len(g) > 2 and g.std() > 0 else None
    return dict(n=len(df), days=len(g), avg=round(df['ret'].mean() * 100, 2), avg_by_day=round(g.mean() * 100, 2),
                t=None if t is None else round(float(t), 2))


def judge(df, name):
    res = {}
    for X in (0.6, 0.7, 0.8):
        cut = df['dd252'] <= -X
        r = {"removed": clustered(df[cut]), "kept": clustered(df[~cut]),
             "removed_names": sorted(set(df[cut]['t']))[:30]}
        for half, (a, b) in {"2016-20": ("2016", "2020"), "2021-26": ("2021", "2026")}.items():
            h = df[(df['day'] >= a) & (df['day'] <= b + "-12-31")]
            hc = h['dd252'] <= -X
            r[half] = {"removed": clustered(h[hc]), "kept": clustered(h[~hc])}
        res[f"drop>{int(X*100)}%"] = r
    res["all"] = clustered(df)
    return res


if __name__ == "__main__":
    main = signals(N['Close'], N['Volume'], NUC + REL)
    wt = [t for t in sorted(set(W.columns.get_level_values(1))) if t not in N['Close'].columns]
    wide = signals(W['Close'], W['Volume'], wt)
    out = {"about": __doc__.strip().split("\n")[0], "panic_universe": judge(main, "main"), "wide_check": judge(wide, "wide"),
           "exe": main[main['t'] == 'EXE'].assign(day=lambda d: d['day'].astype(str)).round(4).to_dict('records')}
    json.dump(out, open(os.path.join(ROOT, "research", "round164_panic_distress.json"), "w"), indent=1, default=str)
    print(json.dumps({k: v for k, v in out.items() if k != 'exe'}, indent=1, default=str))
    print("EXE", out["exe"])
