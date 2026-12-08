"""Round 159 (Dec 7 2026): the Fear Relief Buyer with the VIX close it could really have had.

Faudel, Dec 3: "VIX: the delay is our file's, not the market's. The islands decide in the evening and buy at the next
open, and the VIX close is public that afternoon. ... Get the same-day close in the evening run from an official Cboe
source, then re-test the Fear Relief Buyer with same-day VIX, still buying at the next open. If it clears both halves
and the luck bar, it's our first island with skill; if not, it stays in fog."

Until now islandrun.frames() gave every evening (and the history test) YESTERDAY's VIX close, because Cboe's history
file doesn't carry today's close when the evening run starts. So the rule as traded reads: "the VIX fell 8%+ yesterday
from 17 or higher, the stock is 3%+ under its 20-day average today: buy at tomorrow's open". With the same-day close it
reads: "the VIX fell 8%+ TODAY ...: buy at tomorrow's open", one day sooner. Same rule, same costs, same simulator
(islandrun.simulate), official prices 2016 on. One more variant of c-001, so one more trial for the lab.

Run:  python3 research/round159_vix_sameday.py      (needs the private price files linked)
Writes research/round159_vix_sameday.json.
"""
import datetime as dt
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import islands  # noqa: E402
import islandrun  # noqa: E402


def day_t(trades):
    """t of the average return with trades entered on the same day averaged first (the house rule)."""
    by = {}
    for t in trades:
        by.setdefault(t["in"], []).append(t["ret_pct"])
    x = [sum(v) / len(v) for v in by.values()]
    if len(x) < 3:
        return None, len(x)
    m = sum(x) / len(x)
    sd = (sum((v - m) ** 2 for v in x) / (len(x) - 1)) ** 0.5
    return (round(m / (sd / math.sqrt(len(x))), 2) if sd else None), len(x)


def run(spec, data, raw, cfg, end):
    F = islandrun.features_for(data)
    book, curve = islandrun.simulate(spec, data, raw, F, "2016-01-01", end, cfg)
    h = islandrun.halves(book, curve)
    for name, a, b in (("2016-20", "2016-01-01", "2020-12-31"), ("2021-26", "2021-01-01", "2026-12-31"), ("all", "2016-01-01", "2026-12-31")):
        tr = [t for t in book["trades"] if a <= t["in"] <= b]
        h[name]["day_t"], h[name]["buy_days"] = day_t(tr)
    cv = [v for _, v in curve]
    h["all"]["ret_pct"] = round((cv[-1] / cv[0] - 1) * 100, 2)
    h["all"]["worst_pct"] = islands.worst_drop(cv)
    return h, book


def checks(spec, same, raw, cfg, end, v):
    """The independent checks (not variants to pick from): the same rule on two separate sets of stocks, and the S&P
    itself over the 10 sessions from the next open after such a VIX day against any day."""
    import officialdaily as od
    out = {}
    allt = islandrun.universe(cfg, "all")
    nuc = set(islandrun.universe(cfg, "nuclear"))
    for label, ticks in (("nuclear and uranium names only", sorted(nuc)), ("every other name in the field", [t for t in allt if t not in nuc])):
        s2 = json.loads(json.dumps({k: x for k, x in spec.items() if k != "_table"}))
        s2["rule"]["tickers"] = ticks
        s2["rule"].pop("universe", None)
        h, _ = run(s2, same, raw, cfg, end)
        out[label] = {k: {"trades": h[k]["trades"], "buy_days": h[k]["buy_days"], "avg_pct": h[k]["avg_pct"], "t": h[k]["day_t"]}
                      for k in ("2016-20", "2021-26", "all")}
    W = {f: od.load(["SPY"], "2016-01-01", end, f)["SPY"] for f in ("open", "ret", "ron")}
    o = W["open"].dropna()
    ret, ron = W["ret"].reindex(o.index), W["ron"].reindex(o.index)
    oo = ((1 + ret) / (1 + ron)) * (1 + ron.shift(-1)) - 1  # this open to the next open, adjusted
    fwd = ((1 + oo).rolling(10).apply(lambda x: x.prod(), raw=True).shift(-10) - 1).shift(-1) * 100  # from the next open
    vv = v.reindex(o.index)
    sig = (vv.pct_change() * 100 <= -8) & (vv >= 17)
    a, b = fwd[sig].dropna(), fwd.dropna()
    out["the S&P itself (SPY), 10 sessions from the next open"] = {
        name: {"vix_days": int(len(a[lo:hi])), "after_pct": round(float(a[lo:hi].mean()), 2), "any_day_pct": round(float(b[lo:hi].mean()), 2)}
        for name, lo, hi in (("2016-20", "2016", "2020"), ("2021-26", "2021", "2026"), ("all", "2016", "2026"))}
    return out


def main():
    import officialdaily as od
    import pandas as pd
    cfg = json.load(open(os.path.join(ROOT, "config.json")))
    sp = json.load(open(os.path.join(ROOT, "research", "galapagos", "species.json")))
    spec = next(x for x in sp["species"] if x["id"] == "c-001")
    end = str(dt.date.today())
    for w in ("nuclear", "related", "all"):
        islandrun.universe_cache[w] = islandrun.universe(cfg, w)
    tickers = islandrun.universe(cfg, "all")
    data, raw = islandrun.frames(tickers, "2016-01-01", end)  # the VIX one day late, as every evening until now (round 131's setup)
    lag, book_lag = run(spec, data, raw, cfg, end)
    vix = od.load(["^VIX"], "2016-01-01", end, "close")["^VIX"]
    v = vix.reindex(data["SPY"].index).ffill()  # the day's own close (a day with no VIX print keeps the last one)
    same = dict(data)
    same["^VIX"] = pd.DataFrame({"Open": v, "High": v, "Low": v, "Close": v, "Volume": 0.0}).dropna(subset=["Close"])
    sd, book_same = run(spec, same, raw, cfg, end)
    reg_n = None
    try:
        reg_n = islands.lab_trials(islands.load("registry.json", {"species": {}}))
    except Exception:
        pass
    n = max(int(reg_n or 0), len(sp["species"]) + 11) + 1  # the lab's trials (19 on Dec 6) plus this variant
    bar = islands.bar(n)
    def verdict(h):
        ok = all((h[k].get("day_t") or -9) >= bar for k in ("2016-20", "2021-26", "all"))
        return ok
    out = {"about": "c-001 (Fear Relief Buyer) with yesterday's VIX (as traded until now) against the same day's VIX close; "
                    "buys at the next open either way; costs included; islandrun.simulate on official prices 2016 on",
           "run": end, "trials": n, "bar": bar, "lagged": lag, "same_day": sd,
           "clears_bar_in_both_halves": {"lagged": verdict(lag), "same_day": verdict(sd)}}
    a, b = {t["in"] for t in book_lag["trades"]}, {t["in"] for t in book_same["trades"]}
    out["buy_days"] = {"lagged": len(a), "same_day": len(b), "shared": len(a & b)}
    out["checks"] = checks(spec, same, raw, cfg, end, v)
    json.dump(out, open(os.path.join(ROOT, "research", "round159_vix_sameday.json"), "w"), indent=1)
    for name, h in (("yesterday's VIX (as traded)", lag), ("same-day VIX", sd)):
        print(name)
        for k in ("2016-20", "2021-26", "all"):
            x = h[k]
            print(f"  {k:8s} trades {x['trades']:4d}  buy days {x['buy_days']:4d}  avg {x['avg_pct'] or 0:+.2f}%  won {x.get('won_pct')}%  "
                  f"t per trade {x['t']}  t by day {x['day_t']}  slice {x.get('ret_pct')}%  worst {x.get('worst_pct')}%")
    print(f"luck bar for {n} trials: {bar} | clears in both halves: {out['clears_bar_in_both_halves']} | buy days {out['buy_days']}")
    print("checks:", json.dumps(out["checks"]))


if __name__ == "__main__":
    main()
