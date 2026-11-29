"""Round 74 part 2: price test of CEO/CFO exits found by round74_exec_changes.py (reads $SCR/exec_8k.csv).
Day 0 = first session whose 4 pm ET close is after the 8-K acceptance time. Excess = stock minus SPY.
  react  : close before day 0 -> day-0 close (what the news did; not tradeable)
  d0_5 / d0_20 : buy at the day-0 close, hold 5 / 20 sessions, minus 0.2% cost (tradeable after the news)
  d1_20  : buy at the day-1 close (one day to digest), hold 20 sessions
One event per stock per 60 sessions. Eras 2008-18 / 2019-26. t-stat on monthly-clustered means.
"""
import os, warnings
import numpy as np, pandas as pd, yfinance as yf
warnings.filterwarnings("ignore")
SCR = os.environ.get("SCR", "/tmp/sec8k")
E = pd.read_csv(f"{SCR}/exec_8k.csv")
CORE = {"OKLO", "SMR", "NNE", "LTBR", "LEU", "BWXT", "CEG", "VST", "TLN", "UEC", "UUUU", "URG", "ASPI", "NRG"}
pk = f"{SCR}/px.pkl"
if os.path.exists(pk):
    px = pd.read_pickle(pk)
else:
    px = yf.download(sorted(set(E.t)) + ["SPY"], start="2007-01-01", auto_adjust=True, progress=False)["Close"]
    px.to_pickle(pk)
idx = px.index
E["ts"] = pd.to_datetime(E.when, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)


def day0(ts):
    i = idx.searchsorted(ts.normalize())
    if i < len(idx) and idx[i] == ts.normalize() and ts.hour * 60 + ts.minute >= 16 * 60:
        i += 1
    return i


def ex(s, a, b, cost=0.0):
    if a < 0 or b >= len(idx) or not (np.isfinite(s.iloc[a]) and np.isfinite(s.iloc[b])): return np.nan
    return (s.iloc[b] / s.iloc[a] - 1) - (px.SPY.iloc[b] / px.SPY.iloc[a] - 1) - cost


def study(mask, label, gap=60):
    rows, last = [], {}
    for _, e in E[mask].sort_values("ts").iterrows():
        if e.t not in px: continue
        i = day0(e.ts)
        if i >= len(idx) or (e.t in last and i - last[e.t] < gap): continue
        last[e.t] = i
        s = px[e.t]
        rows.append(dict(t=e.t, d=idx[i], react=ex(s, i - 1, i), d0_5=ex(s, i, i + 5, .002),
                         d0_20=ex(s, i, i + 20, .002), d1_20=ex(s, i + 1, i + 21, .002)))
    R = pd.DataFrame(rows).dropna(subset=["react"])
    out = []
    for era, a, b in [("2008-18", "2008", "2019"), ("2019-26", "2019", "2027")]:
        x = R[(R.d >= a) & (R.d < b)]
        line = [f"{label:28s} {era} n{len(x):4d}"]
        for c in ["react", "d0_5", "d0_20", "d1_20"]:
            v = x[c].dropna()
            m = v.groupby(x.loc[v.index, "d"].dt.to_period("M")).mean()
            t = m.mean() / (m.std() / np.sqrt(len(m))) if len(m) > 2 else np.nan
            line.append(f"{c} {v.mean()*100:+5.2f}% (t{t:+4.1f}, win {(v>0).mean()*100:3.0f}%)")
        out.append("  ".join(line))
    print("\n".join(out))
    return R


if __name__ == "__main__":
    print("8-K 5.02 filings", len(E), "| CEO exit", E.ceo_exit.sum(), "| CFO exit", E.cfo_exit.sum(), "| abrupt", E.abrupt.sum())
    allx = study(E.t.notna(), "any 5.02 8-K (baseline)")
    ceo = study(E.ceo_exit, "CEO exit")
    study(E.ceo_exit & E.abrupt, "CEO exit, abrupt")
    study(E.ceo_exit & ~E.abrupt, "CEO exit, planned/retire")
    study(E.cfo_exit & ~E.ceo_exit, "CFO exit (no CEO)")
    cfoa = study(E.cfo_exit & E.abrupt & ~E.ceo_exit, "CFO exit, abrupt")
    study((E.ceo_exit | E.cfo_exit) & E.interim, "exit with interim named")
    study((E.ceo_exit | E.cfo_exit) & E.t.isin(CORE), "CEO/CFO exit, core names")
    # biggest reactions in the core names (context)
    R = study((E.ceo_exit | E.cfo_exit) & E.t.isin(CORE), "core (again, for list)")
    pd.set_option("display.width", 200)
    print((R.set_index(["t", "d"])[["react", "d0_5", "d0_20"]] * 100).round(1).sort_index(level=1).tail(25).to_string())
