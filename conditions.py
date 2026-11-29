"""Market conditions on any day since 1990, so every result can be tagged with the weather it happened in.

Faudel, Nov 29 2026: "Tag every result with the market conditions at the time (uranium rising or falling, calm or panicky
market), so we learn when an idea works, not just whether it does."

  uranium: rising / flat / falling   monthly spot (UxC/TradeTech averages, memory/intel/uranium_price.json): the last
                                     FINISHED month vs three months before it (+/-5%), so nothing from the future leaks in
  market:  calm / nervous / panicky   VIX close the day before: under 18 / 18-28 / over 28
  trend:   up / down                  S&P 500 (SPY) above or below its 200-day average the day before

memory/conditions.json holds every trading day's tags (rebuilt nightly, about 200 KB). tag(date) reads it; regime_change()
says when today's tags differ from the last 10 sessions' usual tags (the bench re-checks ideas that fit the new weather)."""
import datetime as dt
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(ROOT, "memory", "conditions.json")
UPRICE = os.path.join(ROOT, "memory", "intel", "uranium_price.json")
_CACHE = {}


def _uranium(spot, day):
    """Uranium trend for a day from month-end spot prices published before it."""
    y, m = day.year, day.month
    last = (y, m - 1) if m > 1 else (y - 1, 12)        # last finished month
    back = (last[0], last[1] - 3) if last[1] > 3 else (last[0] - 1, last[1] + 9)
    a, b = spot.get(f"{last[0]}-{last[1]:02d}"), spot.get(f"{back[0]}-{back[1]:02d}")
    if not a or not b:
        return None
    ch = a / b - 1
    return "rising" if ch >= 0.05 else "falling" if ch <= -0.05 else "flat"


def build(start="1995-01-01"):
    """Every trading day's tags from free data (yfinance VIX and SPY, the uranium file). Returns the number of days."""
    import yfinance as yf
    px = yf.download(["^VIX", "SPY"], start=start, auto_adjust=True, progress=False)["Close"]
    try:
        spot = json.load(open(UPRICE)).get("spot") or {}
    except Exception:
        spot = {}
    vix = px["^VIX"].shift(1)
    spy = px["SPY"]
    up = (spy > spy.rolling(200).mean()).shift(1)
    out = {}
    for d in px.index:
        day = d.date()
        v = vix.get(d)
        tags = {}
        u = _uranium(spot, day)
        if u:
            tags["uranium"] = u
        if v == v and v is not None:
            tags["market"] = "calm" if v < 18 else "nervous" if v <= 28 else "panicky"
            tags["vix"] = round(float(v), 1)
        t = up.get(d)
        if t == t and t is not None and spy.index.get_loc(d) >= 200:
            tags["trend"] = "up" if bool(t) else "down"
        if tags:
            out[str(day)] = tags
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    json.dump({"built": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "days": out,
               "rules": __doc__.split("\n\n")[1]}, open(PATH + ".tmp", "w"), separators=(",", ":"))
    os.replace(PATH + ".tmp", PATH)
    _CACHE.clear()
    return len(out)


def _days():
    if "days" not in _CACHE:
        try:
            _CACHE["days"] = json.load(open(PATH)).get("days") or {}
        except Exception:
            _CACHE["days"] = {}
        _CACHE["keys"] = sorted(_CACHE["days"])
    return _CACHE["days"]


def tag(day):
    """Tags for a date (str or date): the nearest trading day on or before it. {} when unknown."""
    import bisect
    days = _days()
    if not days:
        return {}
    k = str(day)[:10]
    if k in days:
        return dict(days[k])
    keys = _CACHE["keys"]
    i = bisect.bisect_right(keys, k) - 1
    return dict(days[keys[i]]) if i >= 0 else {}


def label(t):
    """'uranium rising, calm market, S&P uptrend' from tags."""
    if not t:
        return "conditions unknown"
    bits = []
    if t.get("uranium"):
        bits.append(f"uranium {t['uranium']}")
    if t.get("market"):
        bits.append(f"{t['market']} market")
    if t.get("trend"):
        bits.append(f"S&P {'uptrend' if t['trend'] == 'up' else 'downtrend'}")
    return ", ".join(bits)


def key(t, fields=("uranium", "market")):
    """A short bucket name for grouping results, e.g. 'rising/calm'."""
    return "/".join(str((t or {}).get(f) or "?") for f in fields)


def regime_change(today=None, look=10):
    """(old, new) when today's uranium or market tag differs from what most of the previous `look` sessions had; else None."""
    days = _days()
    if not days:
        return None
    keys = [k for k in _CACHE["keys"] if k <= str(today or dt.date.today())]
    if len(keys) < look + 1:
        return None
    now = days[keys[-1]]
    prev = [days[k] for k in keys[-look - 1:-1]]
    out_old, out_new = {}, {}
    for f in ("uranium", "market"):
        vals = [p.get(f) for p in prev if p.get(f)]
        if not vals or not now.get(f):
            continue
        usual = max(set(vals), key=vals.count)
        if usual != now[f]:
            out_old[f], out_new[f] = usual, now[f]
    return (out_old, out_new) if out_new else None


def split(rows, value, when, fields=("uranium", "market"), min_n=3):
    """Group results by conditions: rows -> {bucket: {n, avg, win_share}} using value(row) and when(row) (a date)."""
    out = {}
    for r in rows:
        v = value(r)
        if v is None:
            continue
        b = key(tag(when(r)), fields)
        o = out.setdefault(b, [])
        o.append(float(v))
    res = {}
    for b, vs in out.items():
        if len(vs) >= min_n:
            res[b] = {"n": len(vs), "avg": round(sum(vs) / len(vs), 2), "win_share": round(sum(1 for v in vs if v > 0) / len(vs), 2)}
    return res
