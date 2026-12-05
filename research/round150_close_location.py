"""Weekly research round 150 (2026-12-05): CLOSE LOCATION, a family the ledger has never tested.

Idea ("internal bar strength" in the trading literature): a stock that finishes the day at the bottom of its day's
range tends to bounce the next day or two; one that finishes at the top tends to give some back. Our desk already buys
big multi-day drops (sharp_drop, panic); this asks whether WHERE the stock sits in today's range is a signal by itself.

No look-ahead. The desk buys at about 3:30-3:40 PM, so the signal may not use the close it trades at:
  MAIN test (our 10 nuclear names, official 15-minute candles, data/candles15, 2016 on):
      location = (price at 3:30 PM - day's low so far) / (day's high so far - day's low so far), bars 9:30-3:30 only.
      Buy at that day's official close, sell at the close h sessions later.
  INDEPENDENT check (different stocks AND a different measure: the 74 related names, official daily bars):
      location = (close - low) / (high - low) on the full day, buy at the NEXT session's open, sell at the close of
      session h (open-to-close of day 1 from the official overnight return, then close-to-close).
Both: return minus SPY over the same window, 0.2% round-trip cost, one open trade per stock, trades averaged per signal
day and the t-stat taken over signal days (plus a by-month t for holds longer than a day), halves 2016-20 and 2021-26.
Tradeable: close >= $3, 20-day average dollar volume >= $5M, day's range >= 1% of price (a one-tick range says nothing).
Baseline printed beside every result: ALL tradeable stock-days with the same entry and hold (our names beat the S&P on
an average day in 2021-26, so a signal has to beat that, not zero).

Variants (18): low close <=0.10 and <=0.20 x hold 1/3/5 (6); low close <=0.20 on a day already down 3%+ at 3:30 x hold
1/3/5 (3); high close >=0.90 x hold 1/5 (2); control = down 3%+ at 3:30 but NOT at the low, hold 5 (1); daily next-open version <=0.20 x hold 1/3/5 on related (3) and on nuclear (3).

Run: python3 research/round150_close_location.py   (needs: python3 datarepo.py link ../swing-desk-data)
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import officialdaily  # noqa: E402

NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
REL = [t for t in json.load(open(os.path.join(ROOT, "config.json")))["panic_rebound"]["related_universe"] if t not in NUC]
COST = 0.2
ERAS = (("2016-20", "2016-01-01", "2020-12-31"), ("2021-26", "2021-01-01", "2026-12-31"))


def daily():
    names = sorted(set(NUC + REL + ["SPY"]))
    f = {k: officialdaily.load(names, "2016-01-01", None, k) for k in ("close", "high", "low", "volume", "ret", "ron")}
    ix, cols = f["close"].index, f["close"].columns
    f = {k: v.reindex(index=ix, columns=cols) for k, v in f.items()}
    keep = f["volume"]["SPY"].fillna(0) > 0  # macro-only rows on market holidays
    f = {k: v[keep] for k, v in f.items()}
    live = f["volume"].fillna(0) > 0  # zero-volume filler rows before a listing
    f = {k: v.where(live) for k, v in f.items()}
    dv = (f["close"] * f["volume"]).rolling(20).mean()
    f["ok"] = (f["close"] >= 3) & (dv >= 5e6)
    return f


def fwd(f, h, entry):
    """% return of every stock from the entry to the close h sessions later, minus SPY over the same window, minus cost.
    entry 'close': close of day t -> close t+h.  entry 'open': open of t+1 -> close t+h."""
    r = f["ret"]
    lg = np.log1p(r)
    cum = lg.rolling(h).sum().shift(-h)  # close t -> close t+h
    if entry == "open":
        cum = cum - np.log1p(f["ron"]).shift(-1)  # drop the overnight gap into day t+1
    tot = np.expm1(cum) * 100
    return tot.sub(tot["SPY"], axis=0) - COST


def loc_1530():
    """Location of the 3:30 PM price in the day's range so far, and the day's move at 3:30 vs the prior official close."""
    rows = []
    for p in sorted(glob.glob(os.path.join(ROOT, "data", "candles15", "*.csv.gz"))):
        d = pd.read_csv(p, usecols=["t", "ts", "high", "low", "close"])
        d = d[d["t"].isin(NUC)]
        hm = d["ts"].str[11:16]
        d = d[(hm >= "09:30") & (hm < "15:30")].assign(day=d["ts"].str[:10], hm=hm)
        g = d.groupby(["t", "day"])
        a = g.agg(hi=("high", "max"), lo=("low", "min"), n=("close", "size"), last=("hm", "max"))
        a["p"] = d.sort_values("ts").groupby(["t", "day"])["close"].last()
        rows.append(a.reset_index())
    a = pd.concat(rows)
    a = a[(a["last"] == "15:15") & (a["n"] >= 12)]  # a full session with a 3:15-3:30 bar (drops 1 PM closes)
    a["loc"] = (a["p"] - a["lo"]) / (a["hi"] - a["lo"])
    a["rng"] = (a["hi"] - a["lo"]) / a["p"] * 100
    a["day"] = pd.to_datetime(a["day"])
    piv = lambda c: a.pivot(index="day", columns="t", values=c)  # noqa: E731
    return piv("loc"), piv("rng"), piv("p")


def trades(sig, out, h):
    """One open trade per stock: after a signal the stock is busy for h sessions. Returns (day, ticker, ret) rows."""
    res = []
    pos = {d: i for i, d in enumerate(out.index)}
    for t in sig.columns:
        if t not in out:
            continue
        busy = -1
        o = out[t]
        for d in sig.index[sig[t].fillna(False).values]:
            i = pos.get(d)
            if i is None or i <= busy or np.isnan(o.iat[i]):
                continue
            res.append((d, t, o.iat[i]))
            busy = i + h - 1
    return pd.DataFrame(res, columns=["day", "t", "ret"])


def stat(tr):
    out = {}
    for name, a, b in ERAS:
        x = tr[(tr["day"] >= a) & (tr["day"] <= b)]
        byday = x.groupby("day")["ret"].mean()
        bym = byday.groupby(byday.index.to_period("M")).mean()
        t = lambda s: float(s.mean() / (s.std(ddof=1) / np.sqrt(len(s)))) if len(s) > 2 and s.std(ddof=1) > 0 else float("nan")  # noqa: E731
        out[name] = {"avg": round(float(byday.mean()), 2) if len(byday) else None, "days": int(len(byday)),
                     "trades": int(len(x)), "t_day": round(t(byday), 2), "t_month": round(t(bym), 2),
                     "win": round(float((x["ret"] > 0).mean() * 100), 0) if len(x) else None}
    return out


def line(label, s, base=None):
    parts = []
    for e, _, _ in ERAS:
        v = s[e]
        b = f" base {base[e]['avg']:+.2f}" if base else ""
        parts.append(f"{e}: {v['avg']:+.2f}% ({v['days']}d/{v['trades']}tr, t {v['t_day']:.1f}, by month {v['t_month']:.1f}, win {v['win']:.0f}%{b})")
    print(f"{label:46s} " + " | ".join(parts), flush=True)


def main():
    f = daily()
    res = {"cost": COST, "variants": 18, "main": {}, "independent": {}}
    loc, rng, p1530 = loc_1530()
    ix = f["close"].index
    loc, rng, p1530 = (x.reindex(ix) for x in (loc, rng, p1530))
    nuc = [t for t in NUC if t in loc]
    ok = f["ok"][nuc].shift(1).fillna(False) & (rng[nuc] >= 1)  # tradeable as of yesterday's close
    prev = f["close"][nuc].shift(1)
    # day move at 3:30 vs the prior close; skip days where a split makes raw prices incomparable
    move = (p1530[nuc] / prev - 1) * 100
    daymove_ok = (move - f["ret"][nuc] * 100).abs() < 15
    move = move.where(daymove_ok)
    print("MAIN: our 10 names, location at 3:30 PM, buy that close. avg % vs SPY after 0.2% cost, per signal day")
    for h in (1, 3, 5):
        out = fwd(f, h, "close")[nuc]
        base = stat(trades(ok, out, h))
        res["main"][f"baseline_h{h}"] = base
        line(f"baseline: every tradeable day, hold {h}", base)
        for name, sig in (("low<=0.10", ok & (loc[nuc] <= 0.10)), ("low<=0.20", ok & (loc[nuc] <= 0.20)),
                          ("low<=0.20 & down 3%+ at 3:30", ok & (loc[nuc] <= 0.20) & (move <= -3)),
                          ("CONTROL down 3%+ at 3:30, NOT low (>0.20)", ok & (loc[nuc] > 0.20) & (move <= -3)),
                          ("high>=0.90", ok & (loc[nuc] >= 0.90))):
            if (name == "high>=0.90" and h == 3) or (name.startswith("CONTROL") and h != 5):
                continue
            tr = trades(sig, out, h)
            s = stat(tr)
            res["main"][f"{name}_h{h}"] = s
            line(f"  {name}, hold {h}", s, base)
            if name == "low<=0.20 & down 3%+ at 3:30" and h == 5:  # the one cell that looks alive: year by year
                yr = tr.groupby("day")["ret"].mean()
                res["main"]["weak_close_down3_h5_by_year"] = {str(y): [round(float(v.mean()), 2), int(len(v))] for y, v in yr.groupby(yr.index.year)}
                print("      by year (avg %, days):", res["main"]["weak_close_down3_h5_by_year"])
    # how often the 3:30 reading agrees with the full-day one (context for the daily check)
    full = (f["close"] - f["low"]) / (f["high"] - f["low"])
    both = pd.concat([loc[nuc].stack(), full[nuc].stack()], axis=1).dropna()
    res["agree_low20"] = round(float(((both[0] <= 0.2) & (both[1] <= 0.2)).sum() / max(1, (both[0] <= 0.2).sum()) * 100), 0)
    print(f"3:30 reading <=0.20 that is still <=0.20 at the close: {res['agree_low20']:.0f}%")
    print("\nINDEPENDENT: daily bars, full-day location, buy the NEXT open")
    drng = (f["high"] - f["low"]) / f["close"] * 100
    okd = f["ok"] & (drng >= 1)
    for grp, names in (("related", [t for t in REL if t in full]), ("nuclear", nuc)):
        for h in (1, 3, 5):
            out = fwd(f, h, "open")[names]
            base = stat(trades(okd[names], out, h))
            s = stat(trades(okd[names] & (full[names] <= 0.20), out, h))
            res["independent"][f"{grp}_low<=0.20_h{h}"] = s
            res["independent"][f"{grp}_baseline_h{h}"] = base
            line(f"  {grp} low<=0.20, next open, hold {h}", s, base)
    json.dump(res, open(os.path.join(ROOT, "research", "round150_close_location.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
