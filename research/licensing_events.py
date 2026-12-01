"""Licensing playbook card: what our stocks did around past approvals, delays and denials (Faudel, Dec 1 2026: "Add a
playbook card for licensing: what our stocks did around past approvals, delays and denials").

Events: research/licensing/events.json (each dated, sourced, with the company named and the listed stocks in the same line
of business). Prices: official daily closes (data/daily, Alpaca bars), never Yahoo. For each event and stock: the 20
trading days before (did it run up into the date?), the reaction day, and the 5 and 20 days after the reaction day, each
minus SPY over the same days and minus our sector basket (equal weight of every stock in the event file), because 2026's
54% sector slide would otherwise make every 20-day number look bad. Events whose public date isn't confirmed are left out until it is. Grouped by kind, by
direct vs read-through, and by timing (approvals that came early vs the rest). Context for the team and the Jackpot desk,
not a trading rule: no trials are logged.

  python3 research/licensing_events.py   -> research/licensing/event_study.json
"""
import datetime as dt
import glob
import json
import os

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVENTS = os.path.join(ROOT, "research", "licensing", "events.json")
OUT = os.path.join(ROOT, "research", "licensing", "event_study.json")


def closes(tickers, start="2021-10"):
    files = sorted(f for f in glob.glob(os.path.join(ROOT, "data", "daily", "*.csv.gz")) if os.path.basename(f)[:7] >= start)
    d = pd.concat([pd.read_csv(f, usecols=["t", "date", "close"]) for f in files])
    d = d[d.t.isin(set(tickers) | {"SPY"})]
    px = d.pivot_table(index="date", columns="t", values="close")
    px.index = pd.to_datetime(px.index)
    px = px.sort_index()
    names = [t for t in tickers if t in px]
    px["_BASKET"] = (1 + px[names].pct_change(fill_method=None).mean(axis=1).fillna(0)).cumprod()
    return px


def moves(px, t, day):
    if t not in px:
        return None
    p = px[[t, "SPY", "_BASKET"]].dropna()
    i = int(np.searchsorted(p.index.values, np.datetime64(day)))  # first trading day on or after the public date
    if i < 21 or i >= len(p):
        return None
    c, s, b = p[t].values, p["SPY"].values, p["_BASKET"].values

    def r(a, b, x):
        return float(x[b] / x[a] - 1) * 100

    out = {"day": str(p.index[i].date()), "pre20": r(i - 21, i - 1, c), "r0": r(i - 1, i, c),
           "pre20_x": r(i - 21, i - 1, c) - r(i - 21, i - 1, s), "r0_x": r(i - 1, i, c) - r(i - 1, i, s),
           "pre20_b": r(i - 21, i - 1, c) - r(i - 21, i - 1, b), "r0_b": r(i - 1, i, c) - r(i - 1, i, b)}
    for k, n in (("r5", 5), ("r20", 20)):
        if i + n < len(p):
            out[k] = r(i, i + n, c)
            out[k + "_x"] = out[k] - r(i, i + n, s)
            out[k + "_b"] = out[k] - r(i, i + n, b)
    return {k: (round(v, 2) if isinstance(v, float) else v) for k, v in out.items()}


def stats(vals):
    v = np.array([x for x in vals if x is not None], float)
    if not len(v):
        return None
    return {"n": int(len(v)), "mean": round(float(v.mean()), 2), "median": round(float(np.median(v)), 2),
            "up_share": round(float((v > 0).mean()), 2)}


def group(rows, name, pred):
    rr = [r for r in rows if pred(r)]
    return {"name": name, "pairs": len(rr), "events": len({r["date"] for r in rr}),
            **{k: stats([r.get(k) for r in rr]) for k in ("pre20_x", "r0_x", "r5_x", "r20_x", "pre20_b", "r0_b", "r5_b", "r20_b")}}


def build():
    ev = json.load(open(EVENTS))["events"]
    tick = sorted({t for e in ev for t in e.get("direct", []) + e.get("readthrough", [])})
    px = closes(tick)
    rows, skipped = [], []
    for e in ev:
        if e.get("needs_date_check"):
            skipped.append({"date": e["date"], "title": e["title"], "why": "public date not confirmed yet"})
            continue
        for rel in ("direct", "readthrough"):
            for t in e.get(rel, []):
                m = moves(px, t, e["date"])
                if not m:
                    skipped.append({"date": e["date"], "title": e["title"], "ticker": t, "why": "not listed or no prices then"})
                    continue
                rows.append({"date": e["date"], "kind": e["kind"], "timing": e.get("timing"), "relation": rel, "ticker": t,
                             "title": e["title"], "weak_link": bool(e.get("weak_link")), "source": (e.get("source") or {}).get("url"), **m})
    groups = [
        group(rows, "Approvals, the company itself", lambda r: r["kind"] == "approval" and r["relation"] == "direct"),
        group(rows, "Approvals, read-through names", lambda r: r["kind"] == "approval" and r["relation"] == "readthrough"),
        group(rows, "Approvals that came early (all names)", lambda r: r["kind"] == "approval" and r["timing"] == "early"),
        group(rows, "Approvals on time or with no schedule (all names)", lambda r: r["kind"] == "approval" and r["timing"] != "early"),
        group(rows, "Delays and slips (all names)", lambda r: r["kind"] == "delay"),
        group(rows, "Denials (all names)", lambda r: r["kind"] == "denial"),
    ]
    per = {}
    for t in sorted({r["ticker"] for r in rows}):
        rr = [r for r in rows if r["ticker"] == t]
        per[t] = {"pairs": len(rr), **{k: stats([r.get(k) for r in rr]) for k in ("pre20_x", "r0_x", "r5_x", "r20_x", "r0_b", "r20_b")},
                  "events": [{k: r.get(k) for k in ("date", "kind", "relation", "title", "r0_x", "r5_x", "r20_x", "r20_b")} for r in rr]}

    def g(name):
        return next(x for x in groups if x["name"] == name)

    def fmt(x, k):
        s = x.get(k)
        return f"{s['median']:+.1f}%" if s else "n/a"

    a_d, a_r, a_e, dl, dn = (g("Approvals, the company itself"), g("Approvals, read-through names"),
                             g("Approvals that came early (all names)"), g("Delays and slips (all names)"), g("Denials (all names)"))
    line = (f"Licensing history 2022-26 (medians vs the S&P, then vs our sector basket; official prices): approvals for the company "
            f"itself ({a_d['events']} events) {fmt(a_d, 'r0_x')} on the day after {fmt(a_d, 'pre20_x')} in the 20 days before, "
            f"{fmt(a_d, 'r20_x')} over the next 20 ({fmt(a_d, 'r20_b')} vs the sector); read-through names ({a_r['pairs']} stock-events) "
            f"{fmt(a_r, 'r0_x')} on the day, {fmt(a_r, 'r20_x')} over 20 ({fmt(a_r, 'r20_b')} vs the sector); early approvals "
            f"({a_e['events']} events) {fmt(a_e, 'r0_x')} on the day, {fmt(a_e, 'r20_x')} over 20 ({fmt(a_e, 'r20_b')} vs the sector); "
            f"delays ({dl['events']}) {fmt(dl, 'r0_x')} on the day, {fmt(dl, 'r20_x')} over 20 ({fmt(dl, 'r20_b')} vs the sector); "
            f"denials: {dn['pairs']} stock-events, too few to read. Small samples: context, not a rule.")
    doc = {"built": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "method": __doc__.split("\n\n")[1].replace("\n", " "),
           "line": line, "groups": groups, "per_stock": per, "rows": rows, "skipped": skipped}
    json.dump(doc, open(OUT, "w"), indent=1)
    return doc


if __name__ == "__main__":
    d = build()
    print(d["line"])
    for x in d["groups"]:
        print(x["name"], x["pairs"], x["events"], {k: (v["median"], v["n"]) if v else None for k, v in x.items() if k.endswith(("_x", "_b"))})
    print("skipped", len(d["skipped"]), [s.get("ticker") or s["why"] for s in d["skipped"]])
