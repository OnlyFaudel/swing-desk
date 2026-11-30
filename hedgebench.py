"""The hedges on the bench, re-tested every quarter (Faudel, Nov 30 2026: "Don't keep widening the search for an opposite
fund, because with enough tries something will look opposite by luck. Instead: put the hedges you found (anti-S&P,
volatility, bonds, the dollar, trend following, cash) on the bench and re-test them every quarter, since bonds worked
before 2019 and could again.")

No new searching: the list is fixed. On official data only (officialdaily.py, Alpaca since 2016):
  - once: each hedge goes on the bench (bench.py) with its starting numbers for 2016 to the bench date: its average on the
    nuclear basket's worst 5% of days and how often it rose then, its correlation, its own return per year, and a 50/50
    blend with the basket (rebalanced monthly) against the basket alone and against basket + T-bills;
  - every evening: on a day the basket falls as hard as its worst 5% (the threshold set at benching), each hedge's return
    that day is logged on paper, tagged with the market conditions (bench.record);
  - every quarter (first trading day of March, June, September, December, once 60+ trading days of new data exist): the
    same numbers on new data only. A hedge comes back for a closer look only if, since it was benched, it averaged +0.5% or
    more on the basket's worst days, rose on 60%+ of them, its t-stat clears the luck bar of the safety_nets family
    (about 3.1), and the blend beat basket + T-bills on return per unit of worst drop. Every re-test counts as an attempt
    in the trial ledger (bench_returns); a hedge that passes goes to the Hunter for an independent check, never straight
    into trading.
"""
import datetime as dt
import json
import math
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
HEDGES = {
    "SH": "anti-S&P 500 (inverse fund)",
    "PSQ": "anti-Nasdaq 100 (inverse fund)",
    "VIXY": "volatility (VIX futures)",
    "TLT": "long Treasury bonds",
    "IEF": "7-10 year Treasury bonds",
    "UUP": "the US dollar",
    "DBMF": "trend following (managed futures)",
    "KMLM": "trend following (KFA managed futures)",
    "BIL": "cash (1-3 month T-bills)",
}
CASH = "BIL"
STATE = os.path.join(ROOT, "memory", "hedge_bench.json")
QUARTER_MONTHS = (3, 6, 9, 12)
MIN_NEW_DAYS = 60
PASS = {"avg_pct": 0.5, "up_share": 0.60}


def _load():
    try:
        return json.load(open(STATE))
    except Exception:
        return {}


def _save(d):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    d["updated"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    json.dump(d, open(STATE + ".tmp", "w"), indent=1)
    os.replace(STATE + ".tmp", STATE)


def returns(start=None, end=None):
    """(basket daily return, hedge returns table) from the official store; the basket is the equal-weight average of the
    core names that traded each day."""
    import officialdaily
    r = officialdaily.load(CORE + list(HEDGES), start, end, "ret")
    if r.empty:
        return None, None
    r = r.where(r.abs() < 0.8)  # a bad print, not a move
    basket = r[[c for c in CORE if c in r]].mean(axis=1, skipna=True).dropna()
    return basket, r[[h for h in HEDGES if h in r]].reindex(basket.index)


def _cagr(x):
    x = x.dropna()
    if len(x) < 60:
        return None
    return (float((1 + x).prod()) ** (252 / len(x)) - 1) * 100


def _maxdd(x):
    eq = (1 + x.fillna(0)).cumprod()
    return float((eq / eq.cummax() - 1).min() * 100)


def _blend(b, h, w=0.5):
    """Monthly-rebalanced w in h, 1-w in b (days h has no price: basket only)."""
    import pandas as pd
    df = pd.DataFrame({"b": b, "h": h}).dropna(subset=["b"])
    df["h"] = df["h"].fillna(df["b"])
    out, vb, vh, month = [], 1 - w, w, None
    for d, row in df.iterrows():
        if month is not None and d.month != month:
            tot = vb + vh
            vb, vh = tot * (1 - w), tot * w
        month = d.month
        before = vb + vh
        vb *= 1 + row.b
        vh *= 1 + row.h
        out.append((vb + vh) / before - 1)
    return pd.Series(out, index=df.index)


def _num(v, nd=2):
    try:
        v = float(v)
    except Exception:
        return None
    return round(v, nd) if v == v and abs(v) != float("inf") else None


def metrics(basket, hed, thresh=None):
    """Per hedge: worst-day average and up share, t on those days, correlation, own return per year, blend vs basket+cash."""
    import numpy as np
    if thresh is None:
        thresh = float(basket.quantile(0.05))
    worst = basket.index[basket <= thresh]
    cash_blend = _blend(basket, hed[CASH]) if CASH in hed else None
    out = {"_basket": {"days": int(len(basket)), "worst_days": int(len(worst)), "threshold_pct": round(thresh * 100, 2),
                       "avg_on_worst_pct": round(float(basket.loc[worst].mean()) * 100, 2) if len(worst) else None,
                       "per_year_pct": _cagr(basket), "worst_drop_pct": round(_maxdd(basket), 1)}}
    for h in hed.columns:
        x = hed[h]
        w = x.reindex(worst).dropna()
        n = len(w)
        sd = float(w.std(ddof=1)) if n > 1 else None
        t = float(w.mean()) / (sd / math.sqrt(n)) if n > 1 and sd else None
        bl = _blend(basket, x)
        ratio = lambda s: (_cagr(s) or 0) / abs(_maxdd(s)) if _maxdd(s) else None
        out[h] = {"what": HEDGES.get(h), "worst_days": n, "avg_on_worst_pct": round(float(w.mean()) * 100, 2) if n else None,
                  "up_share_on_worst": round(float((w > 0).mean()), 2) if n else None, "t_on_worst": round(t, 2) if t is not None else None,
                  "corr": _num(x.corr(basket)) if x.notna().sum() > 60 and x.std() > 0 else None,
                  "per_year_pct": round(_cagr(x), 1) if _cagr(x) is not None else None,
                  "blend_per_year_pct": round(_cagr(bl), 1) if _cagr(bl) is not None else None, "blend_worst_drop_pct": round(_maxdd(bl), 1),
                  "blend_return_per_drop": round(ratio(bl), 3) if ratio(bl) is not None else None,
                  "cash_blend_return_per_drop": round(ratio(cash_blend), 3) if cash_blend is not None and ratio(cash_blend) is not None else None}
    return out


def bench_them(st, today, post=None):
    """Once: starting numbers for 2016 to today (and each half), and each hedge on the bench."""
    import bench
    d = _load()
    if d.get("benched"):
        return None
    basket, hed = returns(None, today)
    if basket is None or len(basket) < 500:
        return None
    thresh = float(basket.quantile(0.05))
    base = {"all": metrics(basket, hed, thresh)}
    for name, (a, b) in {"2016-20": ("2016-01-01", "2020-12-31"), "2021-26": ("2021-01-01", str(today))}.items():
        m = (basket.index >= a) & (basket.index <= b)
        base[name] = metrics(basket[m], hed[m], thresh)
    items = {}
    for h, what in HEDGES.items():
        if h not in hed.columns:
            continue
        i = bench.add("strategy", f"hedge {h}: {what}",
                      "round 86 and Nov 20: hedges fall short as a cure (none rises on uranium's worst days AND pays to hold); "
                      "benched for quarterly re-tests on new data (Faudel, Nov 30)",
                      {"ticker": h, "family": "safety_nets", "retest": "quarterly", "threshold_pct": round(thresh * 100, 2),
                       "pass": {**PASS, "t": "luck bar of safety_nets", "blend": "beats basket + T-bills on return per worst drop"},
                       "baseline": {k: v.get(h) for k, v in base.items()}, "data": "officialdaily (Alpaca SIP) since 2016"}, today)
        items[h] = i
    d.update(benched=str(today), threshold=thresh, items=items, baseline=base, last_day=str(basket.index[-1].date()), retests=[])
    _save(d)
    if post:
        b0 = base["all"]
        best = sorted([h for h in items if b0[h].get("avg_on_worst_pct") is not None], key=lambda h: -b0[h]["avg_on_worst_pct"])[:3]
        post(f"Hedges on the bench (official data, 2016 on): {len(items)} funds ({', '.join(items)}). On the basket's worst 5% of days "
             f"({b0['_basket']['worst_days']} days, basket avg {b0['_basket']['avg_on_worst_pct']:+.1f}%) the best were "
             + ", ".join(f"{h} {b0[h]['avg_on_worst_pct']:+.2f}% (rose {b0[h]['up_share_on_worst']:.0%})" for h in best)
             + ". No new searching: they get re-tested each quarter on new data only, first in March.")
    return items


def daily(st, today):
    """Each evening: on a basket day as bad as its worst 5%, log each hedge's return on paper (tagged with conditions)."""
    import bench
    d = _load()
    if not d.get("benched"):
        return 0
    basket, hed = returns(d.get("last_day"), today)
    if basket is None:
        return 0
    n = 0
    for day, b in basket.items():
        ds = str(day.date())
        if ds <= d["last_day"]:
            continue
        if b <= d["threshold"]:
            for h, i in d["items"].items():
                v = hed.at[day, h] if h in hed.columns else None
                if v is not None and not math.isnan(v):
                    bench.record(i, round(float(v) * 100, 3), ds, f"basket {b * 100:+.1f}% that day")
                    n += 1
        d["last_day"] = ds
    _save(d)
    return n


def _first_trading_day(today):
    import market
    d = today.replace(day=1)
    while d.weekday() >= 5 or market.is_holiday(d):
        d += dt.timedelta(days=1)
    return d


def quarterly(st, today, post=None, hunt_add=None):
    """The quarterly re-test on data since benching. Returns the results, or None when not due."""
    import bench
    import trialbox
    d = _load()
    if not d.get("benched") or today.month not in QUARTER_MONTHS or today != _first_trading_day(today):
        return None
    if any(r.get("date") == str(today) for r in d.get("retests") or []):
        return None
    basket, hed = returns(dt.date.fromisoformat(d["benched"]) + dt.timedelta(days=1), today)
    if basket is None or len(basket) < MIN_NEW_DAYS:
        return None
    m = metrics(basket, hed, d["threshold"])
    bar = trialbox.bar("safety_nets")
    B = bench._load()
    res = {}
    for h, i in d["items"].items():
        x = m.get(h) or {}
        ok = (x.get("worst_days", 0) >= 5 and (x.get("avg_on_worst_pct") or -1) >= PASS["avg_pct"]
              and (x.get("up_share_on_worst") or 0) >= PASS["up_share"] and (x.get("t_on_worst") or 0) >= bar
              and (x.get("blend_return_per_drop") or -9) > (x.get("cash_blend_return_per_drop") or 9))
        why = (f"new data {d['benched']} to {today}: {x.get('worst_days')} worst days, avg {x.get('avg_on_worst_pct')}%, rose "
               f"{x.get('up_share_on_worst')}, t {x.get('t_on_worst')} vs bar {bar}")
        it = B["items"].get(i)
        if it:
            bench._attempt(B, it, ok, why, today)
            if ok:
                it["status"] = "retrial"
                it["history"].append(f"{today}: quarterly re-test passed on new data; independent check queued")
                if hunt_add:
                    hunt_add("bench_recheck", f"{i}|{today}", f"Quarterly hedge re-test passed: {h} ({HEDGES[h]}). Check it independently "
                             "on new data (other uranium names, another measure) before anything changes.",
                             {"item": {k: it.get(k) for k in ("id", "kind", "name", "spec", "benched")}, "new_data": x}, 4)
        res[h] = {"passed": ok, **x}
    bench._save(B)
    d.setdefault("retests", []).append({"date": str(today), "new_days": int(len(basket)), "bar": bar, "basket": m["_basket"], "results": res})
    _save(d)
    if post:
        back = [h for h, r in res.items() if r["passed"]]
        post(f"Quarterly hedge re-test ({len(basket)} new trading days since {d['benched']}): "
             + (f"{', '.join(back)} passed on new data and go to the Hunter for an independent check." if back else
                "none came back. ")
             + " Best on the basket's worst days: " + ", ".join(
                 f"{h} {r['avg_on_worst_pct']:+.2f}%" for h, r in sorted(res.items(), key=lambda kv: -(kv[1].get("avg_on_worst_pct") or -99))[:3]
                 if r.get("avg_on_worst_pct") is not None))
    return res


def tick(st, today, now, post=None, hunt_add=None):
    """Called every cycle; works once a day after 6:40 PM once the official store is complete."""
    import officialdaily
    if now.time() < dt.time(18, 40) or st["flags"].get(f"hedgebench:{today}") or not officialdaily.complete():
        return None
    st["flags"][f"hedgebench:{today}"] = True
    out = {"benched": bench_them(st, today, post)}
    out["logged"] = daily(st, today)
    out["quarterly"] = quarterly(st, today, post, hunt_add)
    return out
