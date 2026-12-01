"""Round 102 (Night Shift, 2026-12-01): should the desk TRIM CEG/VST/TLN into the PJM capacity-auction pop, and when?

Questioner (Nov 30): "Before Dec 15, the desk should write an explicit rule for CEG, VST and TLN: whether any position is
trimmed into a pop on the release day, and at what level. Then test it on past PJM capacity-auction days (pop on day 1-2,
fade over 20 sessions) against holding through, and check that it passes the basket-below-10-day-average gate."

Data: official daily prices only (officialdaily.load, Alpaca SIP, 2016 on) + data/candles15 for the release-day path.
TLN's rows from Dec 2016 to Jul 9 2024 are zero-volume filler (close 14.0, ret 0.0) -> masked; TLN counts from 2024-07-10.
VST from 2017-05-10, CEG from 2022-02-02. Merchant basket = equal weight of what exists: VST, NRG, CEG, TLN.
Independent checks: the regulated owners PEG/EXC (EXC held CEG until Feb 2022), vs SPY instead of XLU, and every
same-size 2-day pop of the basket on any day (the base rate the auction fade has to beat).

Events: PJM Base Residual Auction results days (research/hunt/calendar.json, checked against PJM reports/releases).
Results are posted after the close, so day 1 (next session) is the reaction day. RTO price $/MW-day vs prior auction.
Costs: 0.2% for a trim (sell now + buy back later). Eras 2016-20 and 2021-26. One number per event (basket average).
Run: python3 research/round102_pjm_trim.py   (writes research/round102_pjm_trim.json)
"""
import gzip, io, json, os, sys
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import officialdaily as od

EVENTS = [  # posted date, delivery year, RTO price, prior RTO price
    ("2016-05-24", "2019/20", 100.00, 164.77),
    ("2017-05-23", "2020/21", 76.53, 100.00),
    ("2018-05-23", "2021/22", 140.00, 76.53),
    ("2021-06-02", "2022/23", 50.00, 140.00),
    ("2022-06-21", "2023/24", 34.13, 50.00),
    ("2023-02-27", "2024/25", 28.92, 34.13),
    ("2024-07-30", "2025/26", 269.92, 28.92),
    ("2025-07-22", "2026/27", 329.17, 269.92),
    ("2025-12-17", "2027/28", 333.44, 329.17),
    ("2026-07-14", "2028/29", 325.00, 333.44),
]
MERCH = ["VST", "NRG", "CEG", "TLN"]
REG = ["PEG", "EXC"]
NUC = ["CCJ", "LEU", "BWXT", "OKLO", "SMR"]
COST = 0.002
H = 20

T = MERCH + REG + NUC + ["XLU", "SPY"]
f = {k: od.load(T, "2016-01-01", None, k) for k in ("close", "open", "ret", "ron", "volume")}
bad = f["volume"] <= 0
for k in ("close", "open", "ret", "ron"):
    f[k] = f[k].mask(bad)
f["ret"].loc[:"2024-07-10", "TLN"] = np.nan  # first real TLN close is Jul 10 2024; no ret across the gap
f["ron"].loc[:"2024-07-10", "TLN"] = np.nan
ret, ron = f["ret"], f["ron"]
dates = ret.index


def grow(tk, i0, i1, from_open=False):
    """Compound return of tk from close of row i0 (or open of row i0+1 if from_open) to close of row i1."""
    r = ret[tk].iloc[i0 + 1:i1 + 1]
    if r.isna().any() or len(r) < i1 - i0:
        return np.nan
    g = (1 + r).prod()
    if from_open:
        g = g / (1 + ron[tk].iloc[i0 + 1])
    return g - 1


def basket(names, i0, i1, from_open=False, bench=None):
    vals = []
    for tk in names:
        x = grow(tk, i0, i1, from_open)
        if np.isnan(x):
            continue
        if bench:
            b = grow(bench, i0, i1, from_open)
            x = x - b
        vals.append(x)
    return np.mean(vals) if vals else np.nan, len(vals)


def tstat(x):
    x = np.array([v for v in x if not np.isnan(v)])
    if len(x) < 2 or x.std(ddof=1) == 0:
        return np.nan
    return x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))


out = {"events": [], "rules": {}, "base_rate": {}, "intraday": [], "variants": 0}
rows = []
for d, dy, p, prior in EVENTS:
    i0 = dates.get_indexer([pd.Timestamp(d)])[0]  # posted after this close
    e = {"posted": d, "delivery": dy, "price": p, "prior": prior, "chg_pct": round(100 * (p / prior - 1), 1)}
    for grp, names in (("merch", MERCH), ("reg", REG), ("nuc", NUC)):
        for bench in ("XLU", "SPY"):
            # day 0 (in case it leaked during the session), day 1 open gap, day 1, days 1-2
            e[f"{grp}_{bench}_d0"] = basket(names, i0 - 1, i0, bench=bench)[0]
            e[f"{grp}_{bench}_gap1"] = np.nanmean([ron[t].iloc[i0 + 1] - ron[bench].iloc[i0 + 1] for t in names])
            e[f"{grp}_{bench}_d1"] = basket(names, i0, i0 + 1, bench=bench)[0]
            e[f"{grp}_{bench}_d12"] = basket(names, i0, i0 + 2, bench=bench)[0]
            # what a holder keeps by NOT trimming, from each trim point to day 1+H
            e[f"{grp}_{bench}_after_open1"] = basket(names, i0, i0 + 1 + H, from_open=True, bench=bench)[0]
            e[f"{grp}_{bench}_after_d1"] = basket(names, i0 + 1, i0 + 1 + H, bench=bench)[0]
            e[f"{grp}_{bench}_after_d2"] = basket(names, i0 + 2, i0 + 1 + H, bench=bench)[0]
        # absolute (trim to cash): what the holder gives up
        e[f"{grp}_abs_after_open1"] = basket(names, i0, i0 + 1 + H, from_open=True)[0]
        e[f"{grp}_abs_after_d1"] = basket(names, i0 + 1, i0 + 1 + H)[0]
        e[f"{grp}_abs_after_d2"] = basket(names, i0 + 2, i0 + 1 + H)[0]
        e[f"{grp}_abs_after_d1_10"] = basket(names, i0 + 1, i0 + 11)[0]
        e[f"{grp}_n"] = basket(names, i0, i0 + 1)[1]
    e["names_merch"] = [t for t in MERCH if not np.isnan(grow(t, i0, i0 + 1))]
    rows.append(e)
ev = pd.DataFrame(rows)
out["events"] = json.loads(ev.round(4).to_json(orient="records"))

# Trim rules: trimming at point P saves -(return after P) - cost (absolute, trim to cash); also vs XLU.
up = ev["chg_pct"] > 0
cap = ev["price"] >= 269  # the four cap-era auctions + 2024's 9x jump
rules = {}
for point in ("open1", "d1", "d2"):
    for cond_name, cond in (("all", ev.index == ev.index), ("price_up", up), ("price_high", cap),
                            ("pop_d1_ge2", ev["merch_XLU_d1"] >= 0.02), ("pop_d1_ge4", ev["merch_XLU_d1"] >= 0.04)):
        for basis in ("abs", "XLU"):
            col = f"merch_{basis}_after_{point}" if basis == "abs" else f"merch_XLU_after_{point}"
            saved = -ev.loc[cond, col] - COST
            key = f"trim_{point}_{cond_name}_{basis}"
            rules[key] = {"n": int(saved.notna().sum()), "mean_saved": round(float(saved.mean()), 4) if saved.notna().any() else None,
                          "median_saved": round(float(saved.median()), 4) if saved.notna().any() else None,
                          "wins": int((saved > 0).sum()), "t": round(float(tstat(saved)), 2) if saved.notna().sum() > 1 else None,
                          "by_event": {pst: round(float(-v - COST), 4) for pst, v in zip(ev.loc[cond, "posted"], ev.loc[cond, col]) if not np.isnan(v)}}
            out["variants"] += 1
out["rules"] = rules

# Independent checks on the same events: regulated owners and nuclear names
for grp in ("reg", "nuc"):
    for cond_name, cond in (("price_up", up), ("price_high", cap)):
        s = -ev.loc[cond, f"{grp}_XLU_after_d1"] - COST
        out["rules"][f"check_{grp}_trim_d1_{cond_name}_XLU"] = {"n": int(s.notna().sum()), "mean_saved": round(float(s.mean()), 4),
                                                                "t": round(float(tstat(s)), 2)}
        out["variants"] += 1

# Base rate: every 2-day pop of the merchant basket vs XLU of the same size, non-overlapping, what happens over the next 20.
bk = pd.DataFrame({t: ret[t] for t in MERCH}).mean(axis=1, skipna=True)
xl = ret["XLU"]
ex = (bk - xl)
pop2 = (1 + bk).rolling(2).apply(np.prod, raw=True) - (1 + xl).rolling(2).apply(np.prod, raw=True)
fwd = pd.Series(np.nan, index=dates)
fwd_abs = pd.Series(np.nan, index=dates)
cb = (1 + bk.fillna(0)).cumprod()
cx = (1 + xl.fillna(0)).cumprod()
for i in range(len(dates) - H):
    fwd.iloc[i] = (cb.iloc[i + H] / cb.iloc[i]) - (cx.iloc[i + H] / cx.iloc[i])
    fwd_abs.iloc[i] = cb.iloc[i + H] / cb.iloc[i] - 1
evdays = set()
for d, *_ in EVENTS:
    i0 = dates.get_indexer([pd.Timestamp(d)])[0]
    evdays.update(dates[i0:i0 + 3])
base = {}
for thr in (0.02, 0.04, 0.06):
    for era, (a, b) in (("2016-20", ("2016-01-01", "2020-12-31")), ("2021-26", ("2021-01-01", "2026-12-31"))):
        sel, last = [], -999
        for i, dte in enumerate(dates):
            if dte < pd.Timestamp(a) or dte > pd.Timestamp(b) or dte in evdays or np.isnan(fwd.iloc[i]):
                continue
            if pop2.iloc[i] >= thr and i - last >= H:
                sel.append(i)
                last = i
        f_x = np.array([fwd.iloc[i] for i in sel])
        f_a = np.array([fwd_abs.iloc[i] for i in sel])
        allx = fwd[(fwd.index >= a) & (fwd.index <= b)].dropna()
        base[f"pop2_ge{int(thr*100)}_{era}"] = {"n": len(sel), "next20_vs_XLU": round(float(f_x.mean()), 4) if len(sel) else None,
                                                 "t": round(float(tstat(f_x)), 2) if len(sel) > 1 else None,
                                                 "next20_abs": round(float(f_a.mean()), 4) if len(sel) else None,
                                                 "share_down_vs_XLU": round(float((f_x < 0).mean()), 2) if len(sel) else None,
                                                 "any_day_next20_vs_XLU": round(float(allx.mean()), 4)}
        out["variants"] += 1
out["base_rate"] = base


# Release-day path from 15-minute bars (CEG/VST/TLN/NRG are in data/candles15 if the bot saved them)
def c15(month):
    p = os.path.join(ROOT, "data", "candles15", f"{month}.csv.gz")
    if not os.path.exists(p):
        return None
    return pd.read_csv(p)


trim1030 = []
for d, dy, p, prior in EVENTS:
    i0 = dates.get_indexer([pd.Timestamp(d)])[0]
    d0, d1 = dates[i0], dates[i0 + 1]
    m = pd.concat([x for x in (c15(d0.strftime("%Y-%m")), c15(d1.strftime("%Y-%m"))) if x is not None]).drop_duplicates()
    path, keep = {}, []
    for tk in ("CEG", "VST", "TLN", "NRG"):
        x = m[m["t"] == tk].sort_values("ts")
        x0 = x[x["ts"].str.startswith(d0.strftime("%Y-%m-%d"))]
        x1 = x[x["ts"].str.startswith(d1.strftime("%Y-%m-%d"))]
        if x0.empty or x1.empty or np.isnan(ret[tk].iloc[i0 + 1]):
            continue
        pc = x0["close"].iloc[-1]  # same-source close the evening the results come out
        at = lambda hhmm: x1[x1["ts"].str.endswith(hhmm)]["close"]
        path[tk] = {"open": round(float(x1["open"].iloc[0] / pc - 1), 4),
                    **{h: (round(float(at(h).iloc[0] / pc - 1), 4) if len(at(h)) else None) for h in ("09:45", "10:30", "12:00", "14:00", "15:45")},
                    "high": round(float(x1["high"].max() / pc - 1), 4), "high_at": x1.loc[x1["high"].idxmax(), "ts"][-5:]}
        if len(at("10:30")):
            # trim at the 10:30 bar close: what the holder gives up = 10:30 -> day-1 close (bars) then day-1 close -> day 21 (daily)
            g = x1["close"].iloc[-1] / at("10:30").iloc[0] * (1 + grow(tk, i0 + 1, i0 + 1 + H)) - 1
            keep.append((tk, g, grow(tk, i0 + 1, i0 + 1 + H)))
    if path:
        r = {"posted": d, "day1": str(d1.date()), "path_vs_prev_close": path}
        if keep:
            r["trim1030_saved"] = round(float(-np.mean([k[1] for k in keep]) - COST), 4)
            r["trim_close_saved_same_names"] = round(float(-np.mean([k[2] for k in keep]) - COST), 4)
        out["intraday"].append(r)
for cond_name, lst in (("price_up", [e for e in out["intraday"] if e["posted"] in set(ev.loc[up, "posted"])]),
                       ("price_high", [e for e in out["intraday"] if e["posted"] in set(ev.loc[cap, "posted"])])):
    a = [e["trim1030_saved"] for e in lst if "trim1030_saved" in e]
    c = [e["trim_close_saved_same_names"] for e in lst if "trim1030_saved" in e]
    out["rules"][f"trim_1030_{cond_name}_abs"] = {"n": len(a), "mean_saved": round(float(np.mean(a)), 4), "t": round(float(tstat(a)), 2),
                                                  "vs_close_trim_same_names": round(float(np.mean(c)), 4)}
    out["variants"] += 1

json.dump(out, open(os.path.join(ROOT, "research", "round102_pjm_trim.json"), "w"), indent=1, default=float)

pd.set_option("display.width", 220)
cols = ["posted", "delivery", "chg_pct", "merch_n", "merch_XLU_d0", "merch_XLU_gap1", "merch_XLU_d1", "merch_XLU_d12",
        "merch_XLU_after_d1", "merch_abs_after_d1", "merch_abs_after_d1_10", "merch_SPY_after_d1", "reg_XLU_d1", "reg_XLU_after_d1", "nuc_XLU_after_d1"]
print(ev[cols].round(3).to_string())
for k, v in rules.items():
    if v["n"]:
        print(k, {kk: vv for kk, vv in v.items() if kk != "by_event"})
for k, v in out["rules"].items():
    if k.startswith("check"):
        print(k, v)
for k, v in base.items():
    print(k, v)
for x in out["intraday"]:
    print(x["posted"], x["day1"], x.get("trim1030_saved"), x.get("trim_close_saved_same_names"), x["path_vs_prev_close"])
for k, v in out["rules"].items():
    if k.startswith("trim_1030"):
        print(k, v)
print("variants", out["variants"])
