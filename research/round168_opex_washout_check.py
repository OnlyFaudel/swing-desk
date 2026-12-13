"""Round 168 (Night Shift, Dec 13 2026): independent check of the Pattern Lab's Dec 12 "promising" result
nuclear|5|beats|day_of_month 15-21 & dist_20d <= -10 ("mid-month options-expiry week washout", by hunter:calendar).

The lab ran it on Yahoo data from 2008. Here: official daily files (officialdaily, Alpaca adjusted returns) 2016-20 and
2021-26, the lab's own rules (enter at the NEXT close, hold 5 sessions, minus SPY, 0.2% cost, one trade per stock per
holding window, returns averaged by signal day), plus the checks the lab does not do:
  B placebo: the same washout on every other day of the month (is days 15-21 adding anything?)
  C the four 7-day bins of the month side by side (is 15-21 just the luckiest of four?)
  D the real options-expiry week (Mon-Fri of the week holding the third Friday) instead of calendar days 15-21
  E against holding the field (equal-weight 10-name basket) instead of SPY
  F 10-session hold; G the related universe (config panic_rebound.related_universe)
No look-ahead: signal uses closes up to day d; entry at close d+1. Prints percentages and counts only.
"""
import json, math
import numpy as np, pandas as pd
import officialdaily as od

NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
COST, LAG = 0.2, 1
ERAS = (("2016-20", "2016-01-01", "2020-12-31"), ("2021-26", "2021-01-01", "2026-12-31"))


def tstat(x):
    x = np.asarray(x, float)
    return 0.0 if len(x) < 2 or x.std(ddof=1) == 0 else float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x))))


def third_friday_week(idx):
    out = np.zeros(len(idx), bool)
    for i, d in enumerate(idx):
        first = d.replace(day=1)
        fri = first + pd.Timedelta(days=(4 - first.weekday()) % 7 + 14)
        out[i] = (fri - pd.Timedelta(days=4)) <= d <= fri
    return out


def run(tickers, bench, h=5, dayfilter=None, opexweek=None, label=""):
    hits = []
    for t in tickers:
        if t not in ret.columns:
            continue
        r = ret[t]  # officialdaily ret is a fraction
        px = (1 + r.fillna(0)).cumprod().where(close[t].notna())
        dist = (px / px.rolling(20).mean() - 1) * 100
        trad = (close[t] >= 3) & ((close[t] * vol[t]).rolling(20).mean() >= 5e6)
        fwd = ((px.shift(-h - LAG) / px.shift(-LAG) - 1) - (bench.shift(-h - LAG) / bench.shift(-LAG) - 1)) * 100 - COST
        m = (dist <= -10) & trad & fwd.notna()
        if dayfilter is not None:
            m &= pd.Series(np.asarray(dayfilter(px.index.day)), index=px.index)
        if opexweek is not None:
            ow = pd.Series(third_friday_week(px.index), index=px.index)
            m &= ow if opexweek else ~ow
        last = -10 ** 9
        for j in np.flatnonzero(m.to_numpy()):
            if j >= last + h:
                hits.append((px.index[j], t, float(fwd.iloc[j])))
                last = j
    df = pd.DataFrame(hits, columns=["date", "t", "x"])
    day = df.groupby("date").x.mean() if len(df) else pd.Series(dtype=float)
    res = {"label": label, "trades": len(df), "days": len(day), "avg": round(float(day.mean()), 2) if len(day) else None,
           "t": round(tstat(day), 2), "won": round(float((day > 0).mean() * 100)) if len(day) else None}
    for n, a, b in ERAS:
        d = day[(day.index >= a) & (day.index <= b)]
        res[n] = {"days": len(d), "avg": round(float(d.mean()), 2) if len(d) else None, "t": round(tstat(d), 2)}
    return res, day


def diff(a, b):
    """Welch t of signal-day means: a minus b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return round(float(a.mean() - b.mean()), 2), round(float((a.mean() - b.mean()) / se), 2)


if __name__ == "__main__":
    cfg = json.load(open("config.json"))
    rel = [t for t in (cfg.get("panic_rebound") or {}).get("related_universe", []) if t not in NUC]
    names = sorted(set(NUC + rel + ["SPY"]))
    close = od.load(names, "2016-01-01", None, "close")
    vol = od.load(names, "2016-01-01", None, "volume")
    ret = od.load(names, "2016-01-01", None, "ret")
    ix = close.index.intersection(ret.index).intersection(vol.index)
    close, vol, ret = close.reindex(ix), vol.reindex(ix), ret.reindex(ix)
    spy = (1 + ret["SPY"].fillna(0)).cumprod()
    field = (1 + ret[NUC].mean(axis=1, skipna=True).fillna(0)).cumprod()
    out = {}
    mid = lambda d: (d >= 15) & (d <= 21)
    A, dA = run(NUC, spy, dayfilter=mid, label="A lab replica: days 15-21, vs SPY, 5d")
    B, dB = run(NUC, spy, dayfilter=lambda d: ~mid(d), label="B placebo: other days, vs SPY, 5d")
    out["A"], out["B"] = A, B
    out["A_minus_B"] = {"all": diff(dA, dB)}
    for n, a, b in ERAS:
        out["A_minus_B"][n] = diff(dA[(dA.index >= a) & (dA.index <= b)], dB[(dB.index >= a) & (dB.index <= b)])
    for lo, hi in ((1, 7), (8, 14), (15, 21), (22, 31)):
        out[f"C bin {lo}-{hi}"] = run(NUC, spy, dayfilter=lambda d, lo=lo, hi=hi: (d >= lo) & (d <= hi), label=f"C days {lo}-{hi}")[0]
    D1, dD1 = run(NUC, spy, opexweek=True, label="D real opex week (Mon-Fri to 3rd Friday)")
    D0, dD0 = run(NUC, spy, opexweek=False, label="D not opex week")
    out["D_opex"], out["D_not"], out["D_diff"] = D1, D0, {"all": diff(dD1, dD0)}
    E1, dE1 = run(NUC, field, dayfilter=mid, label="E days 15-21 vs holding the 10-name field")
    E0, dE0 = run(NUC, field, dayfilter=lambda d: ~mid(d), label="E other days vs field")
    out["E_mid"], out["E_other"], out["E_diff"] = E1, E0, {"all": diff(dE1, dE0)}
    F1, dF1 = run(NUC, spy, h=10, dayfilter=mid, label="F days 15-21, 10d")
    F0, dF0 = run(NUC, spy, h=10, dayfilter=lambda d: ~mid(d), label="F other days, 10d")
    out["F_mid"], out["F_other"], out["F_diff"] = F1, F0, {"all": diff(dF1, dF0)}
    G1, dG1 = run(rel, spy, dayfilter=mid, label=f"G related universe ({len(rel)} names), days 15-21")
    G0, dG0 = run(rel, spy, dayfilter=lambda d: ~mid(d), label="G related, other days")
    out["G_mid"], out["G_other"], out["G_diff"] = G1, G0, {"all": diff(dG1, dG0)}
    for k, v in out.items():
        print(k, json.dumps(v))
    json.dump(out, open("research/round168_opex_washout_check.json", "w"), indent=1)
