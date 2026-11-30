"""Round 85 (Explorer, beat power_fuel_markets): does natural gas move the nuclear/merchant power stocks with a lag?

Economic reason: in PJM and ERCOT, gas plants set the marginal power price, so a gas rally raises what nuclear
and other merchant generators earn per MWh. If the market prices that slowly, gas moves today should predict
power-stock excess returns over the next days/weeks.

Data: yfinance daily, 2008-2026. Gas signal = UNG (continuous, no roll jumps) and, as an independent check,
NG=F front month with roll days removed (|1d| > 12% treated as roll/blank). Power group (merchant/nuclear
generators): NRG, PEG (all years), EXC (to 2022-01-31, before the Constellation spin), VST (2016-10+),
CEG (2022-02+), TLN (2023-07+). Benchmarks: SPY and XLU (utilities, to strip the rate/sector effect).
Controls: uranium miners CCJ, DNN, UEC (should not care about gas).

Rules (no look-ahead): signal at the close of day t, buy at the close of t+1, hold H sessions, 0.2% round-trip
cost. Returns are averaged across stocks per day (clustered by day), and trades in the group are non-overlapping
(after a signal, next allowed signal is after exit). Eras: 2008-18 and 2019-26.
"""
import itertools, math
import numpy as np, pandas as pd, yfinance as yf

START = "2007-06-01"
POWER = {"NRG": None, "PEG": None, "EXC": (None, "2022-01-31"), "VST": ("2016-10-05", None),
         "CEG": ("2022-02-02", None), "TLN": ("2023-07-20", None)}
MINERS = ["CCJ", "DNN", "UEC"]
names = list(POWER) + MINERS + ["SPY", "XLU", "UNG", "NG=F"]
raw = yf.download(names, start=START, auto_adjust=True, progress=False, threads=True)["Close"]
px = raw.dropna(subset=["SPY"]).ffill(limit=3)
for t, w in POWER.items():
    if w:
        lo, hi = w
        if lo: px.loc[:lo, t] = np.nan
        if hi: px.loc[hi:, t] = np.nan

COST = 0.2
r1 = px.pct_change() * 100
ng1 = r1["NG=F"].where(r1["NG=F"].abs() < 12)  # blank roll jumps


def cumret(series_1d, n):
    return (series_1d.fillna(0) / 100 + 1).rolling(n).apply(np.prod, raw=True).sub(1).mul(100)


gas = {"UNG": {n: px["UNG"].pct_change(n) * 100 for n in (1, 5, 20)},
       "NG": {1: ng1, 5: cumret(ng1, 5), 20: cumret(ng1, 20)}}


def fwd(t, h):
    """% return from close t+1 to close t+1+h (entry the session after the signal)."""
    p = px[t]
    return (p.shift(-1 - h) / p.shift(-1) - 1) * 100


def group_fwd(group, bench, h):
    rows = []
    for t in group:
        rows.append(fwd(t, h) - fwd(bench, h))
    return pd.concat(rows, axis=1).mean(axis=1, skipna=True) - COST  # clustered by day


def run(sig, group, bench, h, era):
    lo, hi = era
    g = group_fwd(group, bench, h)
    s = sig[(sig.index >= lo) & (sig.index <= hi)]
    days = s[s].index
    out, nxt = [], None
    for d in days:  # non-overlapping
        if nxt is not None and d <= nxt:
            continue
        v = g.get(d)
        if v is None or not np.isfinite(v):
            continue
        out.append(v)
        i = px.index.get_loc(d)
        nxt = px.index[min(i + h + 1, len(px.index) - 1)]
    a = np.array(out)
    if len(a) < 5:
        return len(a), np.nan, np.nan
    return len(a), a.mean(), a.mean() / (a.std(ddof=1) / math.sqrt(len(a)))


ERAS = {"2008-18": ("2008-01-01", "2018-12-31"), "2019-26": ("2019-01-01", "2026-12-31")}
results = []
for src, lb, q, side, h, bench in itertools.product(["UNG", "NG"], [1, 5, 20], [0.9, 0.95], ["up", "down"],
                                                    [5, 10, 20], ["SPY", "XLU"]):
    x = gas[src][lb]
    # thresholds from an expanding window (no look-ahead): today's move vs the prior 2 years' distribution
    thr = x.rolling(504, min_periods=250).quantile(q if side == "up" else 1 - q).shift(1)
    sig = (x > thr) if side == "up" else (x < thr)
    row = dict(src=src, lb=lb, q=q, side=side, h=h, bench=bench)
    for e, rng in ERAS.items():
        n, m, t = run(sig, list(POWER), bench, h, rng)
        row[f"n_{e}"], row[f"m_{e}"], row[f"t_{e}"] = n, m, t
        n2, m2, t2 = run(sig, MINERS, "SPY", h, rng)
        row[f"ctl_m_{e}"] = m2
    results.append(row)
res = pd.DataFrame(results)
N = len(res)
hurdle = max(2.0, math.sqrt(2 * math.log(N)))
# claim: gas up -> power beats; gas down -> power lags. Signed so positive = claim holds.
sgn = np.where(res.side == "up", 1, -1)
for e in ERAS:
    res[f"s_t_{e}"] = res[f"t_{e}"] * sgn
res["both"] = (res["s_t_2008-18"] >= 1) & (res["s_t_2019-26"] >= 1)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
print(f"variants {N}, hurdle {hurdle:.2f}")
cols = ["src", "lb", "q", "side", "h", "bench", "n_2008-18", "m_2008-18", "t_2008-18", "n_2019-26", "m_2019-26",
        "t_2019-26", "ctl_m_2008-18", "ctl_m_2019-26"]
print(res.sort_values("s_t_2019-26", ascending=False)[cols].head(15).round(2).to_string())
print("\nboth eras agree with claim (signed t>=1 each):", int(res.both.sum()), "of", N)
print(res[res.both][cols].round(2).to_string())

# Same-day and lagged sensitivity of the power group to gas (context): regression of daily excess vs XLU on UNG 1d
pw = pd.concat([r1[t] for t in POWER], axis=1).mean(axis=1) - r1["XLU"]
for e, (lo, hi) in ERAS.items():
    m = (pw.index >= lo) & (pw.index <= hi)
    for lag in (0, 1, 2):
        xg = r1["UNG"].shift(lag)[m]; yv = pw[m]
        ok = xg.notna() & yv.notna()
        c = np.corrcoef(xg[ok], yv[ok])[0, 1]
        b = np.polyfit(xg[ok], yv[ok], 1)[0]
        print(f"{e} lag {lag}: corr {c:+.3f} beta {b:+.3f} (power-group excess vs XLU on UNG 1d)")
# Weekly: gas 20d change vs next-20d power excess, overlapping-free monthly sampling
for e, (lo, hi) in ERAS.items():
    s = gas["UNG"][20]; g = group_fwd(list(POWER), "XLU", 20) + COST
    d = pd.concat([s, g], axis=1).dropna()
    d = d[(d.index >= lo) & (d.index <= hi)].iloc[::21]
    c = np.corrcoef(d.iloc[:, 0], d.iloc[:, 1])[0, 1]
    print(f"{e} monthly-sampled corr(gas 20d, next 20d power excess vs XLU): {c:+.3f}, n={len(d)}, t~{c*math.sqrt(len(d)-2)/math.sqrt(1-c*c):+.2f}")
res.to_csv("research/round85_gas_power.csv", index=False)
