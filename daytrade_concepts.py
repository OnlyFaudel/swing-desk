"""What popular day traders teach, turned into exact rules and tested (Faudel, Dec 1 2026, #6): "Take the concepts popular
day traders like TJR teach (market structure, liquidity sweeps, fair value gaps, opening-range moves and the rest), turn
each into an exact rule, and test it on our 1-minute history with real costs and settled-cash rules. Count every trial and
use the luck bar. Free sources only."

Our account trades as a cash account (settled cash only, no borrowing), and a cash account can't sell short, so every rule
is tested on the LONG side only (the bearish mirror of each concept can't be traded here). One trade per stock per day per
rule; a day's result is the average of that day's trades (each dollar of settled cash is used once a day). Costs per side:
0.03% for big liquid names and 0.10% for the rest, plus half the quoted spread we measured (data/labs/spreads.json,
spreadlab.py; 0.02% / 0.10% until it is filled). Prices: Alpaca 1-minute bars on the VM disk (bigdata/candles1, 2016 on)
and official daily bars (officialdaily) for yesterday's high and low, average volume and the usual daily move.

The rules (entries 9:35 AM to 3:30 PM, or only before 11:00 in the "am" version of each; out by 3:59 PM at the latest):
  or{5,15,30}       opening range of 5/15/30 minutes that closed up; buy the first 1-minute close above its high; stop at
                    its low
  sweep_{prev,pre}_{5,15}  price trades 0.1%+ under yesterday's low (prev) or the premarket low (pre), then closes back above
                    it within 5/15 minutes: buy that close; stop under the sweep's low; target the session VWAP at entry
  fvg_{1,5}m_{10,25}       a bullish fair value gap on 1- or 5-minute candles (candle 1's high under candle 3's low by 0.10%
                    or 0.25%+ of the price): buy the first return to the gap's top; stop under its bottom; target 2x risk
  bos_k{2,3}_{2r,close}    5-minute swing points (k bars each side): after a lower high, a close above the last swing high;
                    buy the first pullback to that level; stop under the last swing low; target 2x risk or the close
  ob_{2,3}x         the last down 5-minute candle before an up candle 2x/3x the day's average candle: buy the first return
                    to its high; stop under its low; target 2x risk
  yhl_{2,3}v        a 1-minute close above yesterday's high on 2x/3x the average minute's volume (20-day average daily
                    volume / 390): buy it; stop half a usual daily move below
19 rules x 2 timings = 38 trials in the family daytrader_concepts (luck bar sqrt(2 ln 38) = 2.70).
House rules: the average per day (not per trade), both halves of the history positive, t at or above the bar after costs,
200+ days with trades; results by market condition. A rule that passes goes to the paper desk, never straight to money.

Nightly on the VM (from daytrade.py nightly), a couple of hundred days a night, cached per day in
bigdata/daytrade_concepts/; results in memory/daytrade_concepts.json."""
import datetime as dt
import glob
import json
import math
import os

import numpy as np

import bigdata

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "memory", "daytrade_concepts.json")
CACHE = os.path.join(bigdata.BIG, "daytrade_concepts")
LIQUID = {"SPY", "QQQ", "AAPL", "MSFT", "NVDA", "AMD", "TSLA", "META", "GOOGL", "AMZN", "AVGO", "CCJ", "CEG", "VST", "BWXT", "MU", "PLTR"}
FAMILY, MIN_DAYS = "daytrader_concepts", 200
RULES = (["or5", "or15", "or30"] + [f"sweep_{l}_{w}" for l in ("prev", "pre") for w in (5, 15)]
         + [f"fvg_{tf}m_{g}" for tf in (1, 5) for g in (10, 25)] + [f"bos_k{k}_{t}" for k in (2, 3) for t in ("2r", "close")]
         + ["ob_2x", "ob_3x", "yhl_2v", "yhl_3v"])
VARIANTS = [f"{r}|{tm}" for r in RULES for tm in ("all", "am")]
N_TRIALS = len(VARIANTS)
BAR = round(max(2.0, math.sqrt(2 * math.log(N_TRIALS))), 2)
_SPREADS = None


def half_spread(t):
    """Half the quoted spread we measured (fraction of price), or a cautious default."""
    global _SPREADS
    if _SPREADS is None:
        _SPREADS = {}
        try:
            d = json.load(open(os.path.join(ROOT, "data", "labs", "spreads.json")))
            for tk, v in (d.get("tickers") or d).items():
                vals = []
                for x in (v.values() if isinstance(v, dict) else []):
                    if isinstance(x, dict):
                        vals += [float(y) for y in x.values() if isinstance(y, (int, float))]
                    elif isinstance(x, (int, float)):
                        vals.append(float(x))
                if vals:
                    _SPREADS[tk] = float(np.median(vals)) / 100 / 2  # stored as % of price
        except Exception:
            pass
    return _SPREADS.get(t, 0.0002 if t in LIQUID else 0.0010)


def cost(t):
    return (0.0003 if t in LIQUID else 0.0010) + half_spread(t)


class Bars:
    """One day's regular-session 1-minute bars as numpy arrays (fast loops on the small VM)."""
    def __init__(self, hm, o, h, l, c, v):
        self.hm, self.o, self.h, self.l, self.c, self.v = hm, o, h, l, c, v
        self.n = len(hm)


def bars5(b):
    """5-minute candles from the 1-minute bars: arrays plus each candle's last minute index."""
    k = np.arange(b.n) // 5
    starts = np.r_[0, np.flatnonzero(np.diff(k)) + 1]
    ends = np.r_[starts[1:], b.n] - 1
    return {"o": b.o[starts], "h": np.maximum.reduceat(b.h, starts), "l": np.minimum.reduceat(b.l, starts),
            "c": b.c[ends], "hm": b.hm[starts], "end": ends}


def _exit(b, i0, entry, stop, target=None):
    """Walk the 1-minute bars from index i0: the stop first, then the target; else the last close (3:59 PM)."""
    for i in range(i0, b.n):
        if stop is not None and b.l[i] <= stop:
            return stop
        if target is not None and b.h[i] >= target:
            return target
    return float(b.c[-1]) if b.n else entry


def _ret(t, entry, ex):
    return round((ex / entry - 1 - 2 * cost(t)) * 100, 3)


def _ok(b, i, tm):
    return "09:35" <= b.hm[i] <= ("10:59" if tm == "am" else "15:30")


def _fill(b, i0, level, tm):
    """The first 1-minute bar from i0 that trades down to `level` (a resting limit buy): its index, or None if it never
    does or does so outside the entry window."""
    for i in range(i0, b.n):
        if b.l[i] <= level:
            return i if _ok(b, i, tm) else None
    return None


def _limit_trade(b, t, i0, entry, stop, target, tm):
    """A resting buy at `entry` from bar i0, stop and target; stopped out in the fill bar if it trades through the stop."""
    if stop is None or stop >= entry:
        return None
    j = _fill(b, i0, entry, tm)
    if j is None:
        return None
    if b.l[j] <= stop:
        return _ret(t, entry, stop)
    return _ret(t, entry, _exit(b, j + 1, entry, stop, target))


def rule_or(b, t, n, tm):
    end = "10:00" if n == 30 else f"09:{30 + n:02d}"
    r = np.flatnonzero(b.hm < end)
    if len(r) < n * 0.6:
        return None
    last = r[-1]
    if b.c[last] <= b.o[0]:
        return None
    hi, lo = float(b.h[:last + 1].max()), float(b.l[:last + 1].min())
    for i in range(last + 1, b.n):
        if b.hm[i] > "15:30":
            break
        if _ok(b, i, tm) and b.c[i] > hi:
            entry = float(b.c[i])
            return _ret(t, entry, _exit(b, i + 1, entry, lo))
    return None


def rule_sweep(b, t, level, w, tm):
    if not level or level <= 0:
        return None
    swept, low = None, None
    for i in range(b.n):
        if swept is None:
            if b.l[i] <= level * 0.999:
                swept, low = i, b.l[i]
            continue
        low = min(low, b.l[i])
        if i - swept > w:
            swept, low = (i, b.l[i]) if b.l[i] <= level * 0.999 else (None, None)
            continue
        if b.c[i] > level and _ok(b, i, tm):
            vv = b.v[:i + 1].sum()
            vwap = float((b.c[:i + 1] * b.v[:i + 1]).sum() / vv) if vv > 0 else None
            entry, stop = float(b.c[i]), float(low) * 0.9995
            if vwap is None or vwap <= entry or stop >= entry:
                return None
            return _ret(t, entry, _exit(b, i + 1, entry, stop, vwap))
    return None


def rule_fvg(b, t, tf, g_bp, tm):
    c = {"o": b.o, "h": b.h, "l": b.l, "c": b.c, "hm": b.hm, "end": np.arange(b.n)} if tf == 1 else bars5(b)
    gmin = g_bp / 10000
    for i in range(2, len(c["hm"])):
        if c["hm"][i] < "09:35" or c["hm"][i] > "14:30":
            continue
        top, bot = float(c["l"][i]), float(c["h"][i - 2])
        if top <= bot or (top - bot) / top < gmin or c["c"][i - 1] <= c["o"][i - 1]:
            continue
        stop = bot * 0.9995
        return _limit_trade(b, t, int(c["end"][i]) + 1, top, stop, top + 2 * (top - stop), tm)
    return None


def _swings(c, k):
    hs, ls = [], []
    n = len(c["h"])
    for i in range(k, n - k):
        if c["h"][i] == c["h"][i - k:i + k + 1].max():
            hs.append((i, float(c["h"][i])))
        if c["l"][i] == c["l"][i - k:i + k + 1].min():
            ls.append((i, float(c["l"][i])))
    return hs, ls


def rule_bos(b, t, k, tgt, tm):
    c = bars5(b)
    hs, ls = _swings(c, k)
    for i in range(1, len(c["h"])):
        ch = [h for h in hs if h[0] + k <= i - 1]
        cl = [l for l in ls if l[0] + k <= i - 1]
        if len(ch) < 2 or not cl:
            continue
        h1, h2 = ch[-2][1], ch[-1][1]
        if not (h2 < h1 and c["c"][i] > h2 and c["c"][i - 1] <= h2):
            continue
        stop = cl[-1][1] * 0.9995
        return _limit_trade(b, t, int(c["end"][i]) + 1, h2, stop, h2 + 2 * (h2 - stop) if tgt == "2r" else None, tm)
    return None


def rule_ob(b, t, m, tm):
    c = bars5(b)
    rng = c["h"] - c["l"]
    for i in range(6, len(c["h"])):
        avg = float(rng[:i].mean())
        if avg <= 0 or c["c"][i] <= c["o"][i] or rng[i] < m * avg:
            continue
        j = next((j for j in range(i - 1, max(i - 4, -1), -1) if c["c"][j] < c["o"][j]), None)
        if j is None:
            continue
        entry, stop = float(c["h"][j]), float(c["l"][j]) * 0.9995
        return _limit_trade(b, t, int(c["end"][i]) + 1, entry, stop, entry + 2 * (entry - stop), tm)
    return None


def rule_yhl(b, t, ctx, v, tm):
    yh, adv, usual = ctx.get("y_high"), ctx.get("adv20"), ctx.get("usual")
    if not (yh and adv and usual):
        return None
    vmin = v * adv / 390
    for i in range(b.n):
        if b.c[i] > yh and b.v[i] >= vmin and _ok(b, i, tm):
            entry = float(b.c[i])
            return _ret(t, entry, _exit(b, i + 1, entry, entry * (1 - 0.5 * usual)))
    return None


def stock_day(g, t, ctx):
    """{variant: pct} for one stock on one day. g: that day's 1-minute bars (ts, open, high, low, close, volume)."""
    g = g.sort_values("ts")
    hm_all = g.ts.str[11:16].values
    reg = (hm_all >= "09:30") & (hm_all < "16:00")
    if reg.sum() < 200:
        return {}
    b = Bars(hm_all[reg], g.open.values[reg].astype(float), g.high.values[reg].astype(float), g.low.values[reg].astype(float),
             g.close.values[reg].astype(float), g.volume.values[reg].astype(float))
    pre = (hm_all >= "04:00") & (hm_all < "09:30")
    pre_low = float(g.low.values[pre].min()) if pre.sum() >= 10 else None
    out = {}
    for tm in ("all", "am"):
        calls = {f"or{n}": (rule_or, (n,)) for n in (5, 15, 30)}
        calls.update({f"sweep_prev_{w}": (rule_sweep, (ctx.get("y_low"), w)) for w in (5, 15)})
        calls.update({f"sweep_pre_{w}": (rule_sweep, (pre_low, w)) for w in (5, 15)})
        calls.update({f"fvg_{tf}m_{gb}": (rule_fvg, (tf, gb)) for tf in (1, 5) for gb in (10, 25)})
        calls.update({f"bos_k{k}_{tg}": (rule_bos, (k, tg)) for k in (2, 3) for tg in ("2r", "close")})
        calls.update({f"ob_{m}x": (rule_ob, (m,)) for m in (2, 3)})
        calls.update({f"yhl_{v}v": (rule_yhl, (ctx, v)) for v in (2, 3)})
        for name, (f, args) in calls.items():
            try:
                r = f(b, t, *args, tm)
            except Exception:
                r = None
            if r is not None and math.isfinite(r):
                out[f"{name}|{tm}"] = r
    return out


def contexts(tickers, days):
    """{(t, day): {y_high, y_low, adv20, usual}} from official daily bars (the day BEFORE each day)."""
    import pandas as pd
    import officialdaily
    a = (pd.Timestamp(min(days)) - pd.Timedelta(days=45)).date()
    b = max(days)
    hi, lo = officialdaily.load(tickers, a, b, "high"), officialdaily.load(tickers, a, b, "low")
    vol, ret = officialdaily.load(tickers, a, b, "volume"), officialdaily.load(tickers, a, b, "ret")
    adv = vol.rolling(20, min_periods=10).mean().shift(1)
    usual = ret.abs().rolling(20, min_periods=10).median().shift(1)
    out = {}
    for d in days:
        ts = pd.Timestamp(d)
        i = hi.index.searchsorted(ts)
        if i == 0 or i > len(hi.index):
            continue
        prev = hi.index[i - 1]
        here = hi.index[i] if i < len(hi.index) and hi.index[i] == ts else None
        for t in tickers:
            if t not in hi:
                continue
            c = {"y_high": _num(hi.at[prev, t]), "y_low": _num(lo.at[prev, t])}
            if here is not None:
                c.update(adv20=_num(adv.at[here, t]), usual=_num(usual.at[here, t]))
            out[(t, d)] = c
    return out


def _num(x):
    try:
        x = float(x)
        return x if math.isfinite(x) and x > 0 else None
    except Exception:
        return None


def day_results(path, ctx_for):
    import pandas as pd
    d = pd.read_csv(path)
    if d.empty:
        return {}
    day = os.path.basename(path)[:10]
    out = {}
    for t, g in d.groupby("t"):
        for v, r in stock_day(g, t, ctx_for.get((t, day), {})).items():
            out.setdefault(v, {})[t] = r
    return out


def update(max_days=200, ctx_fn=None):
    """Replay days not cached yet, newest first. Returns days added."""
    os.makedirs(CACHE, exist_ok=True)
    have = {os.path.basename(p)[:10] for p in glob.glob(os.path.join(CACHE, "*.json"))}
    today = str(dt.date.today())
    files = [p for p in sorted(glob.glob(os.path.join(bigdata.BIG, "candles1", "*", "*.csv.gz")), reverse=True)
             if os.path.basename(p)[:10] not in have and os.path.basename(p)[:10] < today][:max_days]
    if not files:
        return 0
    import pandas as pd
    days = [os.path.basename(p)[:10] for p in files]
    tickers = sorted(set(pd.concat([pd.read_csv(p, usecols=["t"]) for p in files[:3]]).t))
    try:
        ctx = (ctx_fn or contexts)(tickers, days)
    except Exception as e:
        print("daytrade concepts: daily context", type(e).__name__, str(e)[:120], flush=True)
        ctx = {}
    for p in files:
        json.dump(day_results(p, ctx), open(os.path.join(CACHE, f"{os.path.basename(p)[:10]}.json"), "w"))
    return len(files)


def evaluate(cache=None, out_path=None):
    """The house rules on everything cached, per variant; the family's luck bar."""
    import conditions
    days = {}
    for p in sorted(glob.glob(os.path.join(cache or CACHE, "*.json"))):
        try:
            days[os.path.basename(p)[:10]] = json.load(open(p))
        except Exception:
            pass
    res = {}
    for v in VARIANTS:
        per_day = [(d, float(np.mean(list(x[v].values())))) for d, x in sorted(days.items()) if x.get(v)]
        trades = sum(len(x.get(v) or {}) for x in days.values())
        if len(per_day) < 20:
            res[v] = {"status": "collecting", "days": len(per_day), "trades": trades}
            continue
        x = np.array([y for _, y in per_day])
        h = len(x) // 2
        sd = x.std(ddof=1)
        t = float(x.mean() / (sd / np.sqrt(len(x)))) if sd > 0 else 0.0
        passed = len(per_day) >= MIN_DAYS and x[:h].mean() > 0 and x[h:].mean() > 0 and t >= BAR
        res[v] = {"status": "passes" if passed else ("tested" if len(per_day) >= MIN_DAYS else "collecting"),
                  "days": len(per_day), "trades": trades, "avg_pct_per_day": round(float(x.mean()), 3),
                  "older_half": round(float(x[:h].mean()), 3), "newer_half": round(float(x[h:].mean()), 3), "t": round(t, 2),
                  "first": per_day[0][0], "last": per_day[-1][0],
                  "by_conditions": conditions.split(per_day, lambda r: r[1], lambda r: r[0])}
    ranked = sorted((r.get("t") or -99, v) for v, r in res.items() if r.get("t") is not None)
    doc = {"updated": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "family": FAMILY, "trials": N_TRIALS, "bar": BAR,
           "days_cached": len(days), "first_day": min(days) if days else None, "last_day": max(days) if days else None,
           "passes": [v for v, r in res.items() if r.get("status") == "passes"],
           "best": [{"rule": v, **{k: res[v].get(k) for k in ("t", "avg_pct_per_day", "days", "older_half", "newer_half")}} for _, v in ranked[::-1][:5]],
           "variants": res, "rules": __doc__.split("\n\n")[1]}
    p = out_path or OUT
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(doc, open(p + ".tmp", "w"), indent=1)
    os.replace(p + ".tmp", p)
    return doc


def nightly(max_days=200):
    n = update(max_days)
    doc = evaluate()
    print("daytrade concepts:", n, "new days;", doc["days_cached"], "cached; passes:", doc["passes"], flush=True)
    return doc
