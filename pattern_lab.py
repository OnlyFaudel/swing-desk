"""Pattern Lab: any pattern an agent or researcher sees gets tested on 2008-2026 data before anyone trusts it.

A pattern is up to 4 conditions on a fixed list of features (FEATURES below), a holding period and a stock group, e.g.
  {"name": "oversold in a calm market", "conditions": [{"f": "ret_5d", "op": "<=", "v": -12}, {"f": "vix", "op": "<", "v": 20}],
   "horizon": 5, "universe": "nuclear", "claim": "beats", "why": "forced selling without market panic tends to reverse"}
The lab finds every day a stock met the conditions (at the close, no look-ahead), buys at the NEXT session's close (the
team decides the day after a signal), holds `horizon` sessions (no overlapping trades in the same stock), and measures
the return minus the S&P's over the same days, after 0.2% costs.
Trades on the same day move together, so they are averaged per day first. Verdict:
  promising  both eras (2008-18 and 2019-26) agree with the claim, each era t >= 1, overall t >= the hurdle, where the
             hurdle rises with the number of patterns ever tested (sqrt(2 ln N), never below 2) so luck can't win by volume
  flipped    the eras disagree (the classic sign of a fluke)
  too rare   fewer than 15 signal days in an era
  weak       anything else
Promising patterns go into the pattern book: each day the lab checks which stocks match them, posts those to the team's
idea pool as data, and scores every match live. Nothing here trades on its own.

Researchers outside the bot (the scheduled Creator/Explorer) can queue patterns in research/pattern_queue.json; the
lab tests each queued pattern once (it never edits that file). The record of every test lives in data/pattern_lab/.
"""
import json, math, os, time

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(ROOT, "data", "pattern_lab")
LEDGER = os.path.join(DIR, "ledger.json")
CACHE = os.path.join(DIR, "daily.pkl")  # not committed (.gitignore): rebuilt from yfinance when older than 2 days
QUEUE = os.path.join(ROOT, "research", "pattern_queue.json")
NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
COST = 0.2  # % round trip
LAG = 1  # sessions between the signal close and the entry
ERAS = (("2008-18", "2008-01-01", "2018-12-31"), ("2019-26", "2019-01-01", "2099-12-31"))

FEATURES = {
    "ret_1d": "% change today (close vs yesterday's close)",
    "ret_5d": "% change over the last 5 sessions",
    "ret_20d": "% change over the last 20 sessions",
    "gap": "% gap at today's open vs yesterday's close",
    "intraday": "% from today's open to today's close",
    "dist_20d": "% above (+) or below (-) the 20-day average close",
    "dist_50d": "% above (+) or below (-) the 50-day average close",
    "dist_200d": "% above (+) or below (-) the 200-day average close",
    "off_high_20d": "% below the highest close of the last 20 sessions (0 = at the high, always <= 0)",
    "off_high_252d": "% below the 52-week high close (always <= 0)",
    "off_low_252d": "% above the 52-week low close (always >= 0)",
    "vol_ratio": "today's volume / its 20-day average (2 = double volume)",
    "range": "today's high-low range as % of the close",
    "range_ratio": "today's range / its 20-day average range",
    "rsi14": "14-day RSI, 0-100",
    "up_days_5": "number of up closes in the last 5 sessions, 0-5",
    "spy_ret_1d": "S&P 500 % change today",
    "spy_ret_5d": "S&P 500 % change over 5 sessions",
    "spy_dist_200d": "S&P 500 % above (+) or below (-) its 200-day average",
    "vix": "VIX close",
    "vix_chg_1d": "VIX % change today",
    "basket_ret_1d": "our 10 nuclear stocks' average % change today",
    "basket_ret_5d": "our 10 nuclear stocks' average % change over 5 sessions",
    "rel_5d": "the stock's 5-day % change minus the nuclear basket's",
    "weekday": "0 = Monday ... 4 = Friday",
    "month": "1-12",
    "day_of_month": "1-31",
}
OPS = {"<": np.less, "<=": np.less_equal, ">": np.greater, ">=": np.greater_equal}
HORIZONS = (1, 2, 3, 5, 10, 20)


# ------------------------------------------------------------------ data
def universe(cfg):
    rel = [t for t in (cfg.get("panic_rebound") or {}).get("related_universe", []) if t not in NUC]
    return {"nuclear": NUC, "related": rel, "all": NUC + rel}


def load(cfg, max_age_days=2, need_date=None):
    """{ticker: DataFrame(Open, High, Low, Close, Volume)}, plus SPY and ^VIX closes. Rebuilt from yfinance when stale or
    when it doesn't reach need_date yet (the evening run wants today's close)."""
    os.makedirs(DIR, exist_ok=True)
    if os.path.exists(CACHE) and time.time() - os.path.getmtime(CACHE) < max_age_days * 86400:
        cached = pd.read_pickle(CACHE)
        if not need_date or ("SPY" in cached and str(cached["SPY"].index[-1].date()) >= str(need_date)):
            return cached
        del cached
    import yfinance as yf
    names = sorted(set(universe(cfg)["all"]) | {"SPY", "^VIX"})
    raw = yf.download(names, start="2007-01-01", auto_adjust=True, progress=False, threads=True)
    data = {}
    for t in names:
        try:
            d = pd.DataFrame({k: raw[k][t] for k in ("Open", "High", "Low", "Close", "Volume")}).dropna(subset=["Close"])
        except KeyError:
            continue
        if len(d) > 300:
            data[t] = d.astype("float32")
    del raw
    pd.to_pickle(data, CACHE)
    return data


def _basket(data):
    rets = pd.concat([data[t]["Close"].pct_change() for t in NUC if t in data], axis=1)
    b = rets.mean(axis=1, skipna=True)
    idx = (1 + b.fillna(0)).cumprod()
    return b * 100, idx.pct_change(5) * 100


def features(d, ctx):
    c, o, h, l, v = (d[k].astype("float64") for k in ("Close", "Open", "High", "Low", "Volume"))
    f = pd.DataFrame(index=d.index)
    f["ret_1d"], f["ret_5d"], f["ret_20d"] = c.pct_change() * 100, c.pct_change(5) * 100, c.pct_change(20) * 100
    f["gap"], f["intraday"] = (o / c.shift(1) - 1) * 100, (c / o - 1) * 100
    for n in (20, 50, 200):
        f[f"dist_{n}d"] = (c / c.rolling(n).mean() - 1) * 100
    f["off_high_20d"] = (c / c.rolling(20).max() - 1) * 100
    f["off_high_252d"] = (c / c.rolling(252, min_periods=120).max() - 1) * 100
    f["off_low_252d"] = (c / c.rolling(252, min_periods=120).min() - 1) * 100
    f["vol_ratio"] = v / v.rolling(20).mean()
    rng = (h - l) / c * 100
    f["range"], f["range_ratio"] = rng, rng / rng.rolling(20).mean()
    dl = c.diff()
    up, dn = dl.clip(lower=0).rolling(14).mean(), (-dl.clip(upper=0)).rolling(14).mean()
    f["rsi14"] = 100 - 100 / (1 + up / dn.replace(0, np.nan))
    f["up_days_5"] = (dl > 0).astype(float).rolling(5).sum()
    for k in ("spy_ret_1d", "spy_ret_5d", "spy_dist_200d", "vix", "vix_chg_1d", "basket_ret_1d", "basket_ret_5d"):
        f[k] = ctx[k].reindex(f.index)
    f["rel_5d"] = f["ret_5d"] - f["basket_ret_5d"]
    f["weekday"], f["month"], f["day_of_month"] = f.index.weekday, f.index.month, f.index.day
    f["_tradeable"] = (c >= 3) & ((c * v).rolling(20).mean() >= 5e6)
    return f


def context(data):
    spy, vix = data["SPY"]["Close"].astype("float64"), data["^VIX"]["Close"].astype("float64")
    b1, b5 = _basket(data)
    return {"spy": spy, "spy_ret_1d": spy.pct_change() * 100, "spy_ret_5d": spy.pct_change(5) * 100,
            "spy_dist_200d": (spy / spy.rolling(200).mean() - 1) * 100, "vix": vix, "vix_chg_1d": vix.pct_change() * 100,
            "basket_ret_1d": b1, "basket_ret_5d": b5}


# ------------------------------------------------------------------ patterns
def clean(p):
    """Validate a proposed pattern. Returns (pattern, None) or (None, reason)."""
    if not isinstance(p, dict):
        return None, "not a pattern"
    conds = p.get("conditions") or []
    if not isinstance(conds, list) or not 1 <= len(conds) <= 4:
        return None, "needs 1-4 conditions"
    out = []
    for c in conds:
        if not isinstance(c, dict):
            return None, "bad condition"
        f, op, v = c.get("f") or c.get("feature"), c.get("op"), c.get("v", c.get("value"))
        if f not in FEATURES:
            return None, f"unknown feature {f!r}"
        if op == "between":
            try:
                lo, hi = sorted(float(x) for x in v)
            except Exception:
                return None, f"'between' needs [low, high] for {f}"
            out.append({"f": f, "op": "between", "v": [lo, hi]})
        elif op in OPS:
            try:
                out.append({"f": f, "op": op, "v": float(v)})
            except (TypeError, ValueError):
                return None, f"value for {f} must be a number"
        else:
            return None, f"unknown operator {op!r}"
    h = int(p.get("horizon") or 5)
    if h not in HORIZONS:
        h = min(HORIZONS, key=lambda x: abs(x - h))
    uni = p.get("universe") if p.get("universe") in ("nuclear", "related", "all") else "all"
    claim = "lags" if str(p.get("claim", "beats")).lower().startswith("lag") else "beats"
    return {"name": str(p.get("name") or "unnamed")[:80], "conditions": out, "horizon": h, "universe": uni, "claim": claim,
            "why": str(p.get("why") or "")[:300], "by": str(p.get("by") or "")[:40]}, None


def key(p):
    cs = sorted(f"{c['f']}{c['op']}{c['v']}" for c in p["conditions"])
    return f"{p['universe']}|{p['horizon']}|{p['claim']}|" + "&".join(cs)


def mask(f, conds):
    m = f["_tradeable"].to_numpy(copy=True)
    for c in conds:
        x = f[c["f"]].to_numpy()
        if c["op"] == "between":
            m &= (x >= c["v"][0]) & (x <= c["v"][1])
        else:
            m &= OPS[c["op"]](x, c["v"])
    return m & ~np.isnan(f[[c["f"] for c in conds]].to_numpy()).any(axis=1)


def _t(x):
    x = np.asarray(x, float)
    if len(x) < 2 or x.std(ddof=1) == 0:
        return 0.0
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x))))


def hurdle(n_trials):
    return round(max(2.0, math.sqrt(2 * math.log(max(n_trials, 2)))), 2)


def run_tests(patterns, data, cfg, n_trials):
    """Test several patterns in one pass over the stocks. Returns one result dict per pattern."""
    ctx, uni = context(data), universe(cfg)
    spy = ctx["spy"]
    hits = {i: [] for i in range(len(patterns))}
    for t in uni["all"]:
        if t not in data:
            continue
        users = [i for i, p in enumerate(patterns) if t in uni[p["universe"]]]
        if not users:
            continue
        f = features(data[t], ctx)
        c = data[t]["Close"].astype("float64")
        s = spy.reindex(f.index)
        idx = f.index
        for i in users:
            p = patterns[i]
            h = p["horizon"]
            # enter at the NEXT close (the team picks at 2 PM the day after a signal), hold h sessions
            fwd = ((c.shift(-h - LAG) / c.shift(-LAG) - 1) - (s.shift(-h - LAG) / s.shift(-LAG) - 1)).to_numpy() * 100 - COST
            m = mask(f, p["conditions"]) & ~np.isnan(fwd)
            last = -10 ** 9
            for j in np.flatnonzero(m):
                if j >= last + h:
                    hits[i].append((idx[j], t, float(fwd[j])))
                    last = j
    out = []
    for i, p in enumerate(patterns):
        df = pd.DataFrame(hits[i], columns=["date", "t", "x"])
        res = {"trades": int(len(df))}
        sign = 1 if p["claim"] == "beats" else -1
        if df.empty:
            out.append({**res, "verdict": "too rare"})
            continue
        day = df.groupby("date").x.mean()
        res["all"] = {"days": int(len(day)), "avg": round(float(day.mean()), 2), "t": round(_t(day), 2), "won": round(float((day > 0).mean() * 100))}
        eras = {}
        for name, a, b in ERAS:
            d = day[(day.index >= a) & (day.index <= b)]
            eras[name] = {"days": int(len(d)), "avg": round(float(d.mean()), 2) if len(d) else None, "t": round(_t(d), 2)}
        res["eras"] = eras
        e1, e2 = eras["2008-18"], eras["2019-26"]
        hu = hurdle(n_trials)
        res["hurdle_t"] = hu
        if min(e1["days"], e2["days"]) < 15:
            res["verdict"] = "too rare"
        elif e1["avg"] is not None and e2["avg"] is not None and np.sign(e1["avg"]) != np.sign(e2["avg"]):
            res["verdict"] = "flipped"
        elif sign * e1["t"] >= 1 and sign * e2["t"] >= 1 and sign * res["all"]["t"] >= hu:
            res["verdict"] = "promising"
        else:
            res["verdict"] = "weak"
        out.append(res)
    return out


# ------------------------------------------------------------------ ledger and book
def ledger():
    try:
        return json.load(open(LEDGER))
    except Exception:
        return {"trials": 0, "tests": []}


def save_ledger(L):
    os.makedirs(DIR, exist_ok=True)
    json.dump(L, open(LEDGER, "w"), indent=0, default=str)


def queued(L):
    try:
        q = json.load(open(QUEUE))
    except Exception:
        return []
    seen = {x.get("queue_id") for x in L["tests"] if x.get("queue_id")}
    return [x for x in (q.get("patterns") if isinstance(q, dict) else q) or [] if isinstance(x, dict) and x.get("id") and x["id"] not in seen]


def test_and_record(proposals, data, cfg, today, by=""):
    """Validate, dedupe, test and record. Returns [(pattern, result or reason)]."""
    L = ledger()
    done_keys = {x["key"] for x in L["tests"]}
    ok, report = [], []
    for raw in proposals:
        p, why = clean({**raw, "by": raw.get("by") or by})
        if not p:
            report.append((raw, {"verdict": "invalid", "why": why}))
            continue
        k = key(p)
        if k in done_keys:
            prev = next(x for x in L["tests"] if x["key"] == k)
            report.append((p, {"verdict": "already tested", "why": f"tested {prev['date']}: {prev['result'].get('verdict')}"}))
            continue
        done_keys.add(k)
        ok.append((p, k, raw.get("id")))
    if ok:
        L["trials"] += len(ok)
        results = run_tests([p for p, _, _ in ok], data, cfg, L["trials"])
        for (p, k, qid), r in zip(ok, results):
            entry = {"date": str(today), "key": k, "pattern": p, "result": r}
            if qid:
                entry["queue_id"] = qid
            L["tests"].append(entry)
            report.append((p, r))
        save_ledger(L)
    return report


def promising(L=None):
    L = L or ledger()
    return [x for x in L["tests"] if x["result"].get("verdict") == "promising" and not x.get("retired")]


def matches_today(data, cfg, book):
    """Which stocks meet a promising pattern at the latest close. Returns [(test entry, ticker, date, close)]."""
    ctx, uni = context(data), universe(cfg)
    out = []
    for t in uni["all"]:
        if t not in data:
            continue
        f = None
        for e in book:
            p = e["pattern"]
            if t not in uni[p["universe"]]:
                continue
            if f is None:
                f = features(data[t], ctx).iloc[-1:]
            if bool(mask(f, p["conditions"])[-1]):
                out.append((e, t, str(f.index[-1].date()), float(data[t]["Close"].iloc[-1])))
    return out


def score_live(st, data):
    """Score the pattern book's live matches whose holding period is over (stock minus the S&P, after costs)."""
    spy = data["SPY"]["Close"]
    for s in (st.get("pattern_book") or {}).get("signals", []):
        if s.get("x") is not None or s["t"] not in data:
            continue
        c = data[s["t"]]["Close"]
        after = c[c.index > pd.Timestamp(s["date"])]
        if len(after) < s["h"]:
            continue
        end = after.index[s["h"] - 1]
        s["x"] = round(float((after.iloc[s["h"] - 1] / s["px"] - 1 - (spy.loc[end] / spy.loc[pd.Timestamp(s["date"])] - 1)) * 100 - COST), 2)


def book_view(st, L=None):
    """The promising patterns with their backtest and their live record, for agents and the page."""
    sig = (st.get("pattern_book") or {}).get("signals", [])
    out = []
    for e in promising(L):
        p, r = e["pattern"], e["result"]
        live = [s["x"] for s in sig if s["key"] == e["key"] and s.get("x") is not None]
        out.append({"name": p["name"], "horizon": p["horizon"], "universe": p["universe"], "claim": p["claim"], "by": p.get("by"),
                    "rule": " and ".join(f"{c['f']} {c['op']} {c['v']}" for c in p["conditions"]),
                    "backtest": f"{r['all']['avg']:+.2f}% vs the S&P per day of signals (t {r['all']['t']}), 2008-18 {r['eras']['2008-18']['avg']:+.2f}%, "
                                f"2019-26 {r['eras']['2019-26']['avg']:+.2f}%",
                    "live": f"{len(live)} scored, {np.mean(live):+.2f}% avg" if live else "no live matches scored yet"})
    return out
