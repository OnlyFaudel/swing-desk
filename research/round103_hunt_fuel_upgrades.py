"""Round 103 (Hunter, for unanswered-fd4918a971): do analyst UPGRADES on our fuel names (LEU, CCJ, NXE, UEC) give a
multi-day edge after costs?  Official data only (officialdaily.load, Alpaca 2016 on; no Yahoo reads here).

Events: broker rating upgrades (rating moved up; no price-target-only moves, no initiations, no quant screens such as
Zacks / Wall Street Zen / StockNews), 2016-2026.  From memory/analyst_grades.json (rating change, dir +1; stored
earlier, read from the file only) and memory/analyst_actions.json (Benzinga via Alpaca), plus web-verified upgrades
the Hunter found on Dec 1 2026 (WEB below).  Several upgrades of one stock on one day count once.
Entry: close of the action day (most upgrades come out before the open; the first-day jump is not counted, as nobody
can trade it reliably), hold 5 / 10 / 20 sessions, measured against SPY and against URA (the uranium group),
0.2% round-trip cost.  Halves 2016-20 / 2021-26.  Events on the same day are averaged first (clustered by day).
Independent check: the same rule on upgrades of our other core names (UUUU, BWXT, CEG, VST, TLN, OKLO, SMR, NNE).
"""
import json, math, os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import officialdaily

FUEL = ["LEU", "CCJ", "NXE", "UEC"]
OTHER = ["UUUU", "DNN", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE"]
COST = 0.002
HOLDS = [5, 10, 20]
# Web-verified true broker upgrades not in our files (date stated on the page)
WEB = [
    ("NXE", "2022-04-11", "RBC Capital Markets", "Sector Perform->Outperform, 09:01 ET",
     "https://quantisnow.com/insight/nexgen-energy-upgraded-by-rbc-capital-mkts-2703340"),
    ("CCJ", "2026-07-27", "UBS", "Neutral->Buy (TSX: CCO)",
     "https://www.marketbeat.com/instant-alerts/cameco-tsecco-upgraded-to-buy-at-ubs-group-2026-07-27/"),
]


def events():
    ev = {}
    g = json.load(open(os.path.join(ROOT, "memory/analyst_grades.json")))["grades"]
    for v in g.values():
        if v["kind"] == "rating change" and v["dir"] == 1 and v["date"] >= "2016-01-01":
            ev.setdefault((v["ticker"], v["date"]), []).append(v["firm"])
    a = json.load(open(os.path.join(ROOT, "memory/analyst_actions.json")))["actions"]
    for x in a:
        if x["action"] == "up":
            # Benzinga time is UTC; an action stamped after 20:00 UTC (4 PM ET) counts from the next session
            ts = pd.Timestamp(x["time"], tz="UTC").tz_convert("America/New_York")
            d = ts.date() if ts.hour < 16 else (ts + pd.Timedelta(days=1)).date()
            ev.setdefault((x["ticker"], str(d)), []).append(x["firm"])
    for t, d, f, _, _ in WEB:
        ev.setdefault((t, d), []).append(f)
    return ev


def run():
    ev = events()
    tick = sorted({t for t, _ in ev} | {"SPY", "URA"})
    px = officialdaily.load(tick, "2016-01-01", None, "ret").fillna(0.0)
    days = px.index
    cum = (1 + px).cumprod()
    rows = []
    for (t, d), firms in sorted(ev.items()):
        if t not in cum.columns:
            continue
        i = days.searchsorted(pd.Timestamp(d))   # first session on/after the action day
        if i >= len(days):
            continue
        r0 = px[t].iloc[i] - px["SPY"].iloc[i]
        row = {"ticker": t, "date": str(days[i].date()), "firms": sorted(set(firms)), "d0_vs_spy": round(100 * r0, 2)}
        for h in HOLDS:
            if i + h < len(days):
                for b in ("SPY", "URA"):
                    s = cum[t].iloc[i + h] / cum[t].iloc[i] - 1
                    m = cum[b].iloc[i + h] / cum[b].iloc[i] - 1
                    row[f"{h}d_vs_{b}"] = round(100 * (s - m - COST), 2)
        rows.append(row)
    return pd.DataFrame(rows)


def summ(df, col):
    d = df.dropna(subset=[col]).groupby("date")[col].mean()   # cluster by day
    n = len(d)
    if n == 0:
        return {"n": 0}
    m = d.mean()
    t = m / (d.std(ddof=1) / math.sqrt(n)) if n > 2 and d.std(ddof=1) > 0 else None
    return {"n_days": n, "avg": round(m, 2), "t": None if t is None else round(t, 2), "hit": round(float((d > 0).mean()), 2)}


if __name__ == "__main__":
    df = run()
    out = {"events": df.to_dict("records"), "results": {}}
    for name, sel in (("fuel", df.ticker.isin(FUEL)), ("other_core", df.ticker.isin(OTHER))):
        for half, lo, hi in (("2016-20", "2016", "2020-12-31"), ("2021-26", "2021", "2027")):
            sub = df[sel & (df.date >= lo) & (df.date <= hi)]
            res = {"d0_vs_spy (not tradeable)": summ(sub, "d0_vs_spy")}
            for h in HOLDS:
                for b in ("SPY", "URA"):
                    res[f"{h}d_vs_{b}"] = summ(sub, f"{h}d_vs_{b}")
            out["results"][f"{name} {half}"] = res
    N = 12
    out["luck_bar"] = round(max(2, math.sqrt(2 * math.log(N))), 2)
    print(df[df.ticker.isin(FUEL)].to_string())
    print(json.dumps(out["results"], indent=1))
    print("luck bar", out["luck_bar"])
    json.dump(out, open(os.path.join(ROOT, "research/round103_hunt_fuel_upgrades.json"), "w"), indent=1, default=str)
