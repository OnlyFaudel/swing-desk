"""Round 108 (Night Shift, 2026-12-01): are index-flow closes (Russell reconstitution, quarterly quad witching +
S&P/FTSE rebalance) distorted enough that a close-based signal fired on them (sharp_drop, panic_rebound, year-end
entry at the close) should be discounted or delayed?

Source item: desk fact "Index-fund flow days in December 2026" (verdict says "expect distorted closing prices in our
small names and check any signal fired on those closes twice" - never tested), with Dec 11 (first December Russell
recon) and Dec 18 (quad witching + S&P rebalance, the day the year-end rule buys at the close) ahead.

Official data only: data/daily (Alpaca SIP daily, adjusted ret/ron) and data/candles15 (15-min bars; the 15:45 bar's
close is the official close, so close / 15:30-bar close = the last-15-minutes move, closing auction included).
Eras 2016-20 and 2021-26 (no official data before 2016). Zero-volume filler rows dropped.

Event days:
  RECON  = Russell June reconstitution (4th Friday of June; 2026 Jun 26). No December recon before 2026.
  QUAD   = third Friday of Mar/Jun/Sep/Dec (previous trading day if a holiday, e.g. Thu Jun 18 2026).
  CONTROL= every other Friday (and, as a second baseline, every other day).
Measures, one number per DAY (stocks in a day are not independent):
  A. |last-15-min move| vs SPY, nuclear names with 15-min bars (13).
  B. next-morning give-back: per-day cross-section slope of next-day overnight return (ron, minus SPY) on the
     event-day close-to-close move (minus SPY); negative = closes overshoot and partly reverse at the next open.
     Also the next full day (ret). Done for our nuclear list and for all ~650 official stocks.
  C. the close-based buy signal itself: nuclear stock-days down 5%+ vs SPY at the close; buy that close, sell the
     next close / 5 sessions later, 0.2% round-trip cost, vs the same signal on control days.
"""
import datetime as dt
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import officialdaily  # noqa: E402

NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE", "LTBR", "ASPI",
       "URG", "NRG", "URA", "URNM", "NLR"]
COST = 0.002
RECON = ["2016-06-24", "2017-06-23", "2018-06-22", "2019-06-28", "2020-06-26", "2021-06-25", "2022-06-24",
         "2023-06-23", "2024-06-28", "2025-06-27", "2026-06-26"]


def load_daily():
    frames = []
    for y in range(2016, 2027):
        for m in range(1, 13):
            p = os.path.join(ROOT, "data", "daily", f"{y:04d}-{m:02d}.csv.gz")
            if os.path.exists(p):
                frames.append(pd.read_csv(p))
    d = pd.concat(frames, ignore_index=True)
    d = d[d["t"].str.match(r"^[A-Z.]+$", na=False)]
    d = d[(d["volume"].fillna(0) > 0)]
    d["date"] = pd.to_datetime(d["date"])
    return d


def last15():
    frames = []
    for y in range(2016, 2027):
        for m in range(1, 13):
            p = os.path.join(ROOT, "data", "candles15", f"{y:04d}-{m:02d}.csv.gz")
            if os.path.exists(p):
                c = pd.read_csv(p)
                c = c[c["ts"].str.endswith(("15:30", "15:45"))]
                frames.append(c)
    c = pd.concat(frames, ignore_index=True)
    c["date"] = pd.to_datetime(c["ts"].str[:10])
    c["hm"] = c["ts"].str[11:]
    w = c.pivot_table(index=["date", "t"], columns="hm", values="close", aggfunc="last").dropna()
    w["l15"] = w["15:45"] / w["15:30"] - 1
    return w["l15"].unstack("t")


def third_fridays(days):
    out = []
    s = set(days)
    for y in range(2016, 2027):
        for m in (3, 6, 9, 12):
            d = dt.date(y, m, 15)
            while d.weekday() != 4:
                d += dt.timedelta(days=1)
            ts = pd.Timestamp(d)
            while ts not in s and ts > pd.Timestamp(y, m, 1):
                ts -= pd.Timedelta(days=1)
            if ts in s:
                out.append(ts)
    return out


def tstat(x):
    x = np.asarray([v for v in x if np.isfinite(v)])
    if len(x) < 2 or x.std(ddof=1) == 0:
        return float("nan")
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))


def welch(a, b):
    a = np.asarray([v for v in a if np.isfinite(v)])
    b = np.asarray([v for v in b if np.isfinite(v)])
    if len(a) < 2 or len(b) < 2:
        return float("nan")
    return float((a.mean() - b.mean()) / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)))


def slope(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    x, y = x[m], y[m]
    if len(x) < 5 or np.var(x) == 0:
        return np.nan
    return float(np.cov(x, y, ddof=0)[0, 1] / np.var(x))


def main():
    d = load_daily()
    ret = d.pivot_table(index="date", columns="t", values="ret", aggfunc="last").sort_index()
    ron = d.pivot_table(index="date", columns="t", values="ron", aggfunc="last").sort_index()
    days = list(ret.index)
    spy = ret["SPY"]
    xr = ret.sub(spy, axis=0)                      # close-to-close vs SPY
    xron_next = ron.sub(ron["SPY"], axis=0).shift(-1)   # next overnight vs SPY
    xr_next = xr.shift(-1)
    xr_5 = (np.log1p(ret).rolling(5).sum().shift(-5).apply(np.expm1)).sub(
        np.expm1(np.log1p(spy).rolling(5).sum().shift(-5)), axis=0)

    recon = [pd.Timestamp(x) for x in RECON if pd.Timestamp(x) in set(days)]
    quad = third_fridays(days)
    quad_only = [q for q in quad if q not in set(recon)]
    fridays = [x for x in days if x.weekday() == 4 and x not in set(recon) and x not in set(quad)]
    others = [x for x in days if x not in set(recon) and x not in set(quad)]
    last = days[-1]
    sets = {"recon": recon, "quad": quad_only, "control_fri": fridays, "control_all": others}

    nuc = [t for t in NUC if t in ret.columns]
    stocks = [t for t in ret.columns if t not in ("SPY",) and not t.startswith("^")]
    l15 = last15()
    l15x = l15.drop(columns=["SPY"]).sub(l15["SPY"], axis=0)

    res = {"about": __doc__.strip().splitlines()[0], "recon_days": [str(x.date()) for x in recon],
           "quad_days": len(quad_only), "control_fridays": len(fridays), "nuclear_names": nuc, "all_stocks": len(stocks)}

    def era_of(x):
        return "2016-20" if x.year <= 2020 else "2021-26"

    # A. last-15-minute move size (nuclear names with 15-min bars)
    A = {}
    per_day_abs = l15x.abs().mean(axis=1)
    per_day_vol = None
    for k, ds in sets.items():
        v = per_day_abs.reindex(ds).dropna()
        A[k] = {"days": len(v), "mean_abs_last15_pct": round(100 * v.mean(), 3),
                "by_era": {e: round(100 * v[[era_of(x) == e for x in v.index]].mean(), 3) for e in ("2016-20", "2021-26")}}
    A["recon_vs_fri_t"] = round(welch(per_day_abs.reindex(recon).dropna(), per_day_abs.reindex(fridays).dropna()), 2)
    A["quad_vs_fri_t"] = round(welch(per_day_abs.reindex(quad_only).dropna(), per_day_abs.reindex(fridays).dropna()), 2)
    # does the last-15 move reverse next morning? per-day slope across the 13 names
    l15_next = xron_next.reindex(l15x.index)[l15x.columns]
    rev15 = pd.Series({x: slope(l15x.loc[x].values, l15_next.loc[x].values) for x in l15x.index})
    for k, ds in sets.items():
        v = rev15.reindex(ds).dropna()
        A[k]["slope_next_overnight_on_last15"] = round(v.mean(), 3)
        A[k]["slope_t"] = round(tstat(v), 2)
    A["recon_slope_vs_fri_t"] = round(welch(rev15.reindex(recon).dropna(), rev15.reindex(fridays).dropna()), 2)
    A["quad_slope_vs_fri_t"] = round(welch(rev15.reindex(quad_only).dropna(), rev15.reindex(fridays).dropna()), 2)
    res["A_last15"] = A
    # recon-day last-15 detail per name (biggest prints)
    det = []
    for x in recon:
        if x in l15x.index:
            row = l15x.loc[x].dropna()
            big = row.abs().sort_values(ascending=False).head(3)
            det.append({"date": str(x.date()), "top": {t: round(100 * row[t], 2) for t in big.index},
                        "volume_x_normal": None})
    res["A_recon_detail"] = det

    # volume on event days vs prior 20-day average (nuclear names)
    vol = d.pivot_table(index="date", columns="t", values="volume", aggfunc="last").sort_index()
    vratio = (vol / vol.rolling(20).mean().shift(1))[nuc]
    V = {}
    for k, ds in sets.items():
        v = vratio.reindex(ds).median(axis=1).dropna()
        V[k] = round(v.mean(), 2)
    res["volume_ratio_median_nuclear"] = V

    # B. close-to-close move -> next overnight / next day give-back, per-day slopes
    B = {}
    for label, names in (("nuclear", nuc), ("all", stocks)):
        sx = xr[names]
        s_on = pd.Series({x: slope(sx.loc[x].values, xron_next.loc[x, names].values) for x in sx.index if x != last})
        s_nd = pd.Series({x: slope(sx.loc[x].values, xr_next.loc[x, names].values) for x in sx.index if x != last})
        out = {}
        for k, ds in sets.items():
            row = {}
            for nm, s in (("overnight", s_on), ("next_day", s_nd)):
                v = s.reindex(ds).dropna()
                row[nm] = {"days": len(v), "slope": round(v.mean(), 4), "t": round(tstat(v), 2),
                           "eras": {e: round(v[[era_of(x) == e for x in v.index]].mean(), 4) for e in ("2016-20", "2021-26")}}
            out[k] = row
        for nm, s in (("overnight", s_on), ("next_day", s_nd)):
            out[f"recon_vs_fri_{nm}_t"] = round(welch(s.reindex(recon).dropna(), s.reindex(fridays).dropna()), 2)
            out[f"quad_vs_fri_{nm}_t"] = round(welch(s.reindex(quad_only).dropna(), s.reindex(fridays).dropna()), 2)
        B[label] = out
    res["B_giveback_slopes"] = B

    # C. the close-based buy signal: nuclear stock down 5%+ vs SPY at the close
    C = {}
    for k, ds in sets.items():
        rows = []
        for x in ds:
            if x == last:
                continue
            for t in nuc:
                v = xr.at[x, t] if t in xr.columns else np.nan
                if np.isfinite(v) and v <= -0.05:
                    rows.append((x, t, xr_next.at[x, t] - COST, xr_5.at[x, t] - COST if np.isfinite(xr_5.at[x, t]) else np.nan))
        if not rows:
            C[k] = {"n": 0}
            continue
        df = pd.DataFrame(rows, columns=["date", "t", "n1", "n5"])
        g = df.groupby("date")[["n1", "n5"]].mean()
        C[k] = {"stock_days": len(df), "days": len(g), "next_day_net_pct": round(100 * g["n1"].mean(), 2),
                "next_day_t": round(tstat(g["n1"]), 2), "5d_net_pct": round(100 * g["n5"].mean(), 2),
                "5d_t": round(tstat(g["n5"].dropna()), 2),
                "cases": [f"{r.date.date()} {r.t} n1 {100*r.n1:+.1f}% n5 {100*r.n5:+.1f}%" for r in df.itertuples()]
                if k in ("recon", "quad") else None}
    res["C_down5_close_signal"] = C

    # URG / UROY context (Dec 2026 lists): URG deleted from the Russell 3000, UROY added
    ctx = {}
    for t in ("URG",):
        if t in ret.columns:
            c = d[(d["t"] == t) & (d["date"] >= "2026-10-30")].set_index("date")["close"]
            s = d[(d["t"] == "SPY") & (d["date"] >= "2026-10-30")].set_index("date")["close"]
            ctx[t] = {"rank_day_close": float(c.iloc[0]), "last": float(c.iloc[-1]), "last_date": str(c.index[-1].date()),
                      "chg_pct": round(100 * (c.iloc[-1] / c.iloc[0] - 1), 1),
                      "vs_spy_pct": round(100 * ((c.iloc[-1] / c.iloc[0]) - (s.iloc[-1] / s.iloc[0])), 1),
                      "since_nov13_pct": round(100 * (c.iloc[-1] / c[c.index >= "2026-11-13"].iloc[0] - 1), 1)}
    res["context_dec2026"] = ctx
    res["variants"] = 3 * 2 * 2 + 2 + 4  # A(size, slope) x 2 event sets + B(2 universes x 2 horizons x 2 sets) + C
    json.dump(res, open(os.path.join(ROOT, "research", "round108_index_flow_closes.json"), "w"), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
