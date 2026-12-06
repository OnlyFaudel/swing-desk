"""Round 154 (Improver, weekend data-use audit, Dec 5 2026): two collected datasets no trade rule reads.

A. Analyst actions (memory/analyst_grades.json, players.py: rating changes, new coverage, target changes since 2012).
   Today they rank news and fill a report; nothing trades on them. Question: after an action, does the stock beat (or lag)
   the rest of our 10 names over the next 1, 5 or 20 sessions?
B. Headline bursts (the vault's question, asked of the news archive since the vault itself only starts Nov 29 2026:
   memory/history_events.json 2016-18 and memory/archive_events.json 2019-26, company headlines only). Question: after a
   day with an unusual number of headlines about one stock, does it beat the others over the next 1 or 5 sessions?

House rules: official adjusted prices only (officialdaily.load ret / ron); no look-ahead (an action or headline dated D
is traded at the OPEN of the first session after D, since its time of day isn't kept); excess over the equal-weight
average of our other 9 names held over the same sessions; 0.2% round trip on the long variants (bearish variants are
vetoes: no cost, they pass only if the stock lags); events on one entry day are one observation (clustered by day);
2016-20 and 2021-26 separately; fixed variant counts (A 8, B 6), luck bar max(2, sqrt(2 ln N)).
Independent check: the same variants against SPY with the entry one session later at the close.
Output: research/round154_data_audit_analyst_and_bursts.json (statistics only, no prices).
Run: python3 datarepo.py link ../swing-desk-data && python3 research/round154_data_audit_analyst_and_bursts.py
"""
import collections
import json
import math
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
import officialdaily  # noqa: E402

NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
START, END, SPLIT = "2016-01-01", "2026-12-04", "2021-01-01"
COST = 0.002

RET = officialdaily.load(NUC + ["SPY"], START, END, "ret")
RON = officialdaily.load(NUC + ["SPY"], START, END, "ron")
DAY = (1 + RET) / (1 + RON) - 1          # open to close
IDX = RET.index
LOGR, LOGD = np.log1p(RET), np.log1p(DAY)


def hold(t, i, h, entry="open"):
    """Return of ticker t bought at session i's open (or close) and sold at the close h sessions in (open: i+h-1)."""
    if entry == "open":
        j = i + h - 1
        if j >= len(IDX) or pd.isna(DAY[t].iloc[i]):
            return None
        seg = LOGR[t].iloc[i + 1:j + 1]
        if seg.isna().any():
            return None
        return math.expm1(LOGD[t].iloc[i] + seg.sum())
    j = i + h
    if j >= len(IDX):
        return None
    seg = LOGR[t].iloc[i + 1:j + 1]
    if seg.isna().any() or pd.isna(RET[t].iloc[i]):
        return None
    return math.expm1(seg.sum())


def excess(t, i, h, bench="basket", entry="open"):
    r = hold(t, i, h, entry)
    if r is None:
        return None
    if bench == "spy":
        b = hold("SPY", i, h, entry)
        return None if b is None else r - b
    others = [x for x in (hold(o, i, h, entry) for o in NUC if o != t) if x is not None]
    return r - sum(others) / len(others) if len(others) >= 3 else None


def first_after(date):
    """Index of the first session strictly after the date (the action is public by then whatever its time of day)."""
    i = IDX.searchsorted(pd.Timestamp(date), side="right")
    return int(i) if i < len(IDX) else None


def tstat(xs):
    n = len(xs)
    if n < 3:
        return None
    m, sd = float(np.mean(xs)), float(np.std(xs, ddof=1))
    return round(m / (sd / n ** 0.5), 2) if sd > 0 else None


def study(events, h, cost, bench="basket", entry="open", lag=0):
    """events: [(ticker, 'YYYY-MM-DD')]. One observation per entry day (mean of that day's events)."""
    days = collections.defaultdict(list)
    for t, d in events:
        i = first_after(d)
        if i is None:
            continue
        i += lag
        if i >= len(IDX):
            continue
        x = excess(t, i, h, bench, entry)
        if x is not None:
            days[IDX[i]].append(x - cost)
    ser = pd.Series({k: float(np.mean(v)) for k, v in days.items()}).sort_index()
    a, b = ser[ser.index < SPLIT], ser[ser.index >= SPLIT]
    return {"events": int(sum(len(v) for v in days.values())), "days": int(len(ser)),
            "mean_pct": round(ser.mean() * 100, 2) if len(ser) else None, "t": tstat(ser.values),
            "h1_days": int(len(a)), "h1_pct": round(a.mean() * 100, 2) if len(a) else None, "h1_t": tstat(a.values),
            "h2_days": int(len(b)), "h2_pct": round(b.mean() * 100, 2) if len(b) else None, "h2_t": tstat(b.values)}


def verdict(r, bar, veto=False):
    if r["t"] is None or r["h1_pct"] is None or r["h2_pct"] is None:
        return "too few"
    same = (r["h1_pct"] > 0) == (r["h2_pct"] > 0) == (r["mean_pct"] > 0)
    if veto:
        return "pass (veto)" if r["t"] <= -bar and same and r["mean_pct"] < 0 else "fail"
    return "pass" if r["t"] >= bar and same and r["mean_pct"] > 0 else "fail"


def run_family(name, variants, n):
    bar = round(max(2.0, math.sqrt(2 * math.log(n))), 2)
    out = {"family": "data_audit", "dataset": name, "variants": n, "bar": bar, "rows": {}}
    for label, ev, h, veto in variants:
        cost = 0.0 if veto else COST
        main = study(ev, h, cost)
        chk = study(ev, h, cost, bench="spy", entry="close", lag=0)   # bought at the first close after D, vs SPY
        out["rows"][label] = {"main": main, "verdict": verdict(main, bar, veto),
                              "check_vs_spy_next_close": {k: chk[k] for k in ("days", "mean_pct", "t", "h1_pct", "h2_pct")}}
    out["passed"] = [k for k, v in out["rows"].items() if v["verdict"].startswith("pass")]
    return out


def analyst_events():
    g = json.load(open(os.path.join(ROOT, "memory", "analyst_grades.json")))["grades"]
    ev = collections.defaultdict(list)
    src = collections.Counter()
    for v in g.values():
        if v.get("ticker") not in NUC or str(v.get("date")) < START:
            continue
        ev[(v.get("kind"), v.get("dir"))].append((v["ticker"], v["date"]))
        src["official (Benzinga via Alpaca)" if "benzinga" in str(v.get("source")) else "other (Yahoo's ratings history, news)"] += 1
    return ev, dict(src)


def burst_events():
    rows = []
    for f in ("history_events.json", "archive_events.json"):
        for x in json.load(open(os.path.join(ROOT, "memory", f))):
            if x.get("ticker") in NUC and str(x.get("date")) >= START and str(x.get("type", "")).startswith("news_"):
                rows.append((x["ticker"], x["date"][:10], str(x.get("title"))[:60].lower()))
    rows = sorted(set(rows))
    cnt = collections.Counter((t, d) for t, d, _ in rows)
    per = collections.defaultdict(dict)
    for (t, d), n in cnt.items():
        per[t][pd.Timestamp(d)] = n
    ev = {"all": [], "up": [], "down": []}
    for t, m in per.items():
        s = pd.Series(m).sort_index()
        for d, n in s.items():
            if n < 2:
                continue
            prior = s[(s.index < d) & (s.index >= d - pd.Timedelta(days=60))].sum() / 60.0   # headlines per day, 60 days before
            if n < 3 * max(prior, 1 / 60.0):
                continue
            ds = str(d.date())
            ev["all"].append((t, ds))
            if d in RET.index and not pd.isna(RET[t].get(d)):
                ev["up" if RET[t][d] > 0 else "down"].append((t, ds))
    return ev, len(rows)


if __name__ == "__main__":
    ae, src = analyst_events()
    up, down = ae[("rating change", 1)], ae[("rating change", -1)]
    A = run_family("analyst actions (memory/analyst_grades.json)", [
        ("upgrade, hold 1", up, 1, False), ("upgrade, hold 5", up, 5, False), ("upgrade, hold 20", up, 20, False),
        ("downgrade, hold 1 (veto)", down, 1, True), ("downgrade, hold 5 (veto)", down, 5, True),
        ("downgrade, hold 20 (veto)", down, 20, True),
        ("new bullish coverage, hold 20", ae[("new coverage", 1)], 20, False),
        ("target raised, hold 5", ae[("target change", 1)], 5, False)], 8)
    A["action_sources"] = src
    be, nrows = burst_events()
    B = run_family("headline bursts (news archive 2016-26, stand-in for the vault)", [
        ("burst, hold 1", be["all"], 1, False), ("burst, hold 5", be["all"], 5, False),
        ("burst on an up day, hold 1", be["up"], 1, False), ("burst on an up day, hold 5", be["up"], 5, False),
        ("burst on a down day, hold 1", be["down"], 1, False), ("burst on a down day, hold 5", be["down"], 5, False)], 6)
    B["company_headlines"] = nrows
    B["burst_rule"] = "2+ headlines about the stock that day and at least 3x its daily average over the 60 days before"
    out = {"round": 154, "by": "improver", "at": "2026-12-05", "period": [START, END], "halves": ["2016-20", "2021-26"],
           "cost_round_trip": COST, "benchmark": "equal-weight average of our other 9 names, same sessions",
           "entry": "open of the first session after the action or headline date",
           "analyst": A, "bursts": B}
    json.dump(out, open(os.path.join(ROOT, "research", "round154_data_audit_analyst_and_bursts.json"), "w"), indent=1)
    for fam in (A, B):
        print(fam["dataset"], "| bar", fam["bar"], "| passed:", fam["passed"])
        for k, v in fam["rows"].items():
            m, c = v["main"], v["check_vs_spy_next_close"]
            print(f"  {k:34s} days {m['days']:4d}  mean {m['mean_pct']}%  t {m['t']}  2016-20 {m['h1_pct']}% ({m['h1_days']}d)  "
                  f"2021-26 {m['h2_pct']}% ({m['h2_days']}d)  {v['verdict']} | check {c['mean_pct']}% t {c['t']} "
                  f"({c['h1_pct']} / {c['h2_pct']})")
