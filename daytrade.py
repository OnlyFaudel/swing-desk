"""The day-trading desk, on paper (Faudel, Nov 29 2026, #6): "Run a day-trading desk on paper once there's enough data, with
no money until it passes the gate."

Every evening (after the 1-minute top-up) it replays each new trading day on the 1-minute prices kept on the VM disk
(bigdata/candles1, back to 2016 as the night backfill fills in) for two well-known intraday setups, one result per stock
per day, cached so each night only new days are read:
  orb5   five-minute opening-range breakout in the direction of the first five-minute candle (Zarattini, Barbon & Aziz
         2024; our orbsip.py replays their full "stocks in play" version), stop at the far side of the range, out at 15:59
  vwap   a stock down 2%+ from its open that climbs back above the session VWAP after 10:00 and stays under it for 30+
         minutes first; stop at the day's low so far, out at 15:59
Costs: 0.03% a side for big liquid names, 0.10% for the rest. The house rules decide: average per DAY (not per trade),
both halves of the history positive, t-stat 2+ and the cost-included edge above zero; results by market condition.

Status ladder: collecting (not enough history: 500+ stock-days per setup) -> testing -> paper (passed: its trades are
recorded every evening as practice trades) -> money only after the promotion gate (gate.py) passes on the PAPER record.
Account note: the account is under $2,000, so it trades as a cash account (FINRA's 2026 rule change removed the old
$25,000 pattern-day-trader minimum; margin needs $2,000): only settled cash can be used, and sales settle the next day."""
import datetime as dt
import glob
import json
import os

import numpy as np

import bigdata
import conditions

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "memory", "daytrade_lab.json")
CACHE = os.path.join(bigdata.BIG, "daytrade_cache")
LIQUID = {"SPY", "QQQ", "AAPL", "MSFT", "NVDA", "AMD", "TSLA", "META", "GOOGL", "AMZN", "AVGO", "CCJ", "CEG", "VST", "BWXT", "MU", "PLTR"}
MIN_DAYS = 500


def _cost(t):
    return 0.0003 if t in LIQUID else 0.0010


def _orb5(g, t):
    s = g[(g.hm >= "09:30") & (g.hm < "16:00")]
    if len(s) < 120:
        return None
    first = s[s.hm < "09:35"]
    if len(first) < 3:
        return None
    hi, lo, o, c = first.high.max(), first.low.min(), first.open.iloc[0], first.close.iloc[-1]
    if c == o or hi <= lo:
        return None
    rest = s[s.hm >= "09:35"]
    long_ = c > o
    trig = rest[rest.high > hi] if long_ else rest[rest.low < lo]
    if trig.empty:
        return None
    i = trig.index[0]
    entry = hi if long_ else lo
    stop = lo if long_ else hi
    after = rest.loc[i:]
    hit = after[after.low <= stop] if long_ else after[after.high >= stop]
    exit_ = stop if not hit.empty else float(after.close.iloc[-1])
    ret = (exit_ / entry - 1) if long_ else (entry / exit_ - 1)
    return round((ret - 2 * _cost(t)) * 100, 3)


def _vwap(g, t):
    s = g[(g.hm >= "09:30") & (g.hm < "16:00")].copy()
    if len(s) < 200:
        return None
    pv = (s.close * s.volume).cumsum(); vv = s.volume.cumsum().replace(0, np.nan)
    s["vw"] = pv / vv
    o = float(s.open.iloc[0])
    below = (s.close < s.vw).astype(int)
    run = below.groupby((below != below.shift()).cumsum()).cumsum() * below  # minutes in a row under VWAP
    cand = s[(s.hm >= "10:00") & (s.hm < "15:00") & (s.close > s.vw) & (run.shift(1) >= 30) & (s.close / o - 1 <= -0.02)]
    if cand.empty:
        return None
    i = cand.index[0]
    entry = float(s.loc[i, "close"])
    stop = float(s.loc[:i, "low"].min())
    after = s.loc[i:].iloc[1:]
    if after.empty or stop >= entry:
        return None
    hit = after[after.low <= stop]
    exit_ = stop if not hit.empty else float(after.close.iloc[-1])
    return round((exit_ / entry - 1 - 2 * _cost(t)) * 100, 3)


SETUPS = {"orb5": _orb5, "vwap": _vwap}


def _day_results(path):
    import pandas as pd
    d = pd.read_csv(path)
    if d.empty:
        return {}
    d["hm"] = d.ts.str[11:16]
    out = {}
    for t, g in d.groupby("t"):
        g = g.reset_index(drop=True)
        for k, f in SETUPS.items():
            try:
                r = f(g, t)
            except Exception:
                r = None
            if r is not None:
                out.setdefault(k, {})[t] = r
    return out


def update(max_days=400):
    """Replay new days into the cache (newest first, a few hundred a night on the small VM). Returns days added."""
    os.makedirs(CACHE, exist_ok=True)
    have = {os.path.basename(p)[:10] for p in glob.glob(os.path.join(CACHE, "*.json"))}
    files = sorted(glob.glob(os.path.join(bigdata.BIG, "candles1", "*", "*.csv.gz")), reverse=True)
    today = str(dt.date.today())
    n = 0
    for p in files:
        day = os.path.basename(p)[:10]
        if day in have or day >= today:
            continue
        json.dump(_day_results(p), open(os.path.join(CACHE, f"{day}.json"), "w"))
        n += 1
        if n >= max_days:
            break
    return n


def evaluate():
    """The house rules on everything cached: per-day averages, both halves, t-stat, by condition."""
    days = {}
    for p in sorted(glob.glob(os.path.join(CACHE, "*.json"))):
        try:
            days[os.path.basename(p)[:10]] = json.load(open(p))
        except Exception:
            pass
    res = {}
    for k in SETUPS:
        per_day = [(d, float(np.mean(list(v[k].values())))) for d, v in sorted(days.items()) if v.get(k)]
        trades = sum(len(v.get(k) or {}) for v in days.values())
        if len(per_day) < 20:
            res[k] = {"status": "collecting", "days": len(per_day), "trades": trades}
            continue
        x = np.array([v for _, v in per_day])
        half = len(x) // 2
        a, b = x[:half], x[half:]
        t = float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if x.std(ddof=1) > 0 else 0.0
        passed = trades >= MIN_DAYS and a.mean() > 0 and b.mean() > 0 and t >= 2
        res[k] = {"status": "paper" if passed else ("testing" if trades >= MIN_DAYS else "collecting"),
                  "days": len(per_day), "trades": trades, "avg_pct_per_day": round(float(x.mean()), 3),
                  "older_half": round(float(a.mean()), 3), "newer_half": round(float(b.mean()), 3), "t_stat": round(t, 2),
                  "first": per_day[0][0], "last": per_day[-1][0],
                  "by_conditions": conditions.split(per_day, lambda r: r[1], lambda r: r[0])}
    doc = {"updated": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "setups": res, "rules": __doc__.split("\n\n")[2],
           "account_note": __doc__.split("\n\n")[-1]}
    json.dump(doc, open(OUT + ".tmp", "w"), indent=1)
    os.replace(OUT + ".tmp", OUT)
    return doc


def paper_today(st, day=None):
    """Setups that passed: record today's replayed trades as practice trades (no money). Needs today's 1-minute file."""
    day = str(day or dt.date.today())
    try:
        doc = json.load(open(OUT))
    except Exception:
        return []
    live = [k for k, v in (doc.get("setups") or {}).items() if v.get("status") == "paper"]
    p = os.path.join(bigdata.BIG, "candles1", day[:4], f"{day}.csv.gz")
    if not live or not os.path.exists(p):
        return []
    r = _day_results(p)
    book = st.setdefault("daytrade_paper", {"trades": []})
    if any(x["day"] == day for x in book["trades"]):
        return []
    new = [{"day": day, "setup": k, "ticker": t, "pct": v, "cond": conditions.key(conditions.tag(day))}
           for k in live for t, v in (r.get(k) or {}).items()]
    book["trades"] = (book["trades"] + new)[-3000:]
    return new


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "nightly":
        n = update(int(sys.argv[2]) if len(sys.argv) > 2 else 400)
        doc = evaluate()
        print("daytrade lab:", n, "new days;", {k: (v.get("status"), v.get("days"), v.get("avg_pct_per_day")) for k, v in doc["setups"].items()}, flush=True)
        try:  # the day-trader concepts as exact rules, 200 days a night until the history is in (daytrade_concepts.py, Dec 1)
            import daytrade_concepts
            daytrade_concepts.nightly(200)
        except Exception as e:
            print("daytrade concepts", type(e).__name__, str(e)[:160], flush=True)
