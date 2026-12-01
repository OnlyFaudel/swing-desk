"""Hunter, 2026-12-01 (queue item unanswered-bf1566fd05, from the Radar): would per-name quarterly earnings and guidance
headlines catch the stock-specific moves our company-name searches miss? 2016-2026, halves 2016-20 and 2021-26.

1. Spots: radar.find_spots' rule on official prices (data/candles15 daily closes, Alpaca): |move vs SPY| >= max(6%,
   2.5 x the name's trailing 60-session sd of that gap); 3+ names the same way on one day = a group move, dropped (the
   question is about stock-specific moves). Core 10 names only (OKLO, SMR, NNE have no company-name archive).
   Listing starts: CEG 2022-02-02, TLN (new Talen) 2023-07-01; old Talen (2016) kept.
2. Caught by company-name searches: any headline for that ticker in memory/history/headlines/co_*.json (2008-18
   backfill) or memory/archive/headlines/co_*.json (2019-26), or a 6+ News Scout headline in memory/events.json, on the
   spot day or the day before (Mon: from Fri) = radar.explained()'s window.
3. Results days: research/hunt_results_calendar.json (miners + LEU 2019-20, gathered this run with sources) plus
   memory/earnings_dates.json "past" and SEC 8-K item 2.02 days in memory/history_events.json (LEU, BWXT, VST, CEG, TLN).
   A spot is a results spot if it falls on the release day or the next session (release times are often unknown;
   the d-1..d+1 window is the sensitivity check). A spot counts as "calendar unknown" when its name has no results day
   within 100 days on either side.
Not a trading rule: no variants tested, nothing for the trial inbox.
Run: python3 research/hunt_earnings_blindspots.py  -> research/hunt_earnings_blindspots.json
"""
import collections, datetime as dt, glob, json, os, re
import numpy as np, pandas as pd

CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
START = {"CEG": "2022-02-02", "TLN": "2023-07-01"}
OLD_TLN_END = "2016-12-31"


def closes():
    out = []
    for f in sorted(glob.glob("data/candles15/20*.csv.gz")):
        d = pd.read_csv(f, usecols=["t", "ts", "close"])
        d = d[d.t.isin(CORE + ["SPY"])]
        d["day"] = d.ts.str[:10]
        out.append(d.sort_values("ts").groupby(["t", "day"]).close.last().reset_index())
    C = pd.concat(out).pivot(index="day", columns="t", values="close")
    C.index = pd.to_datetime(C.index)
    return C


def spots(C):
    R = C.pct_change(fill_method=None) * 100
    ex = R.sub(R["SPY"], axis=0)
    raw = []
    for t in CORE:
        e = ex[t].copy()
        if t in START:
            keep = e.index >= START[t]
            if t == "TLN":
                keep |= e.index <= OLD_TLN_END
            e[~keep] = np.nan
        sd = e.rolling(60, min_periods=20).std().shift(2)
        for day, v in e.dropna().items():
            u = sd[day] if sd[day] == sd[day] else 0.0
            if abs(v) >= max(6.0, 2.5 * u):
                raw.append(dict(t=t, date=day.strftime("%Y-%m-%d"), move=round(float(R[t][day]), 1), ex=round(float(v), 1)))
    by = collections.defaultdict(list)
    for x in raw:
        by[(x["date"], x["ex"] > 0)].append(x)
    return [x for g in by.values() if len(g) < 3 for x in g], sum(len(g) >= 3 for g in by.values())


def headlines():
    H = collections.defaultdict(list)
    for f in glob.glob("memory/history/headlines/co_*.json") + glob.glob("memory/archive/headlines/co_*.json"):
        t = os.path.basename(f)[3:-5]
        H[t] += [(x["d"][:10], x["t"]) for x in json.load(open(f))]
    for x in json.load(open("memory/events.json")):
        if (x.get("materiality") or 0) >= 6:
            H[x["ticker"]].append((x["date"][:10], x["title"]))
    return H


def results_days():
    D = collections.defaultdict(dict)
    cal = json.load(open("research/hunt_results_calendar.json"))
    for t, v in cal.items():
        if t != "about":
            for d, tm in v:
                D[t][d] = tm
    for x in json.load(open("memory/history_events.json")):
        if x["type"] == "earnings":
            D[x["ticker"]].setdefault(x["date"][:10], "unk")
    for t, v in json.load(open("memory/earnings_dates.json"))["past"].items():
        for d in v:
            D[t].setdefault(d, "unk")
    return D


EK = re.compile(r"\b(earnings|results|quarter(ly)?|Q[1-4]|guidance|outlook|revenue|profit|loss|EPS|beats?|miss(es|ed)?|forecast|fiscal)\b", re.I)


def main():
    C = closes()
    days = C.index
    S, ngroup = spots(C)
    H, RD = headlines(), results_days()

    def nxt(d, k):
        i = days.searchsorted(pd.Timestamp(d))
        j = i + k
        return days[j].strftime("%Y-%m-%d") if 0 <= j < len(days) else None

    win, wide, known_span = {}, {}, {}
    for t, dd in RD.items():
        w, ww = set(), set()
        for d, tm in dd.items():
            d0 = days[min(days.searchsorted(pd.Timestamp(d)), len(days) - 1)].strftime("%Y-%m-%d")  # weekend -> next session
            w |= {d0, nxt(d0, 1)}
            ww |= {nxt(d0, -1), d0, nxt(d0, 1)}
        win[t], wide[t] = w, ww
        known_span[t] = sorted(dt.date.fromisoformat(d) for d in dd)
    rows = []
    for s in S:
        d = dt.date.fromisoformat(s["date"])
        lo = d - dt.timedelta(days=3 if d.weekday() == 0 else 1)
        hl = [h for hd, h in H.get(s["t"], []) if lo <= dt.date.fromisoformat(hd[:10]) <= d]
        ks = known_span.get(s["t"], [])
        covered = any(k <= d for k in ks if (d - k).days <= 100) and any(k >= d - dt.timedelta(days=3) for k in ks if (k - d).days <= 100)
        rows.append(dict(**s, era="2016-20" if s["date"] < "2021" else "2021-26", caught=bool(hl),
                         earn_words=any(EK.search(h) for h in hl), cal=covered,
                         results=s["date"] in win.get(s["t"], set()), results_wide=s["date"] in wide.get(s["t"], set()),
                         headlines=hl[:3]))
    # base rate: share of name-days that are results-window days (calendar-covered name-days only)
    base = {}
    for era, (a, b) in {"2016-20": ("2016", "2021"), "2021-26": ("2021", "2027")}.items():
        n = k = 0
        for t in CORE:
            ks = known_span.get(t, [])
            for day in C[t].dropna().index:
                ds = day.strftime("%Y-%m-%d")
                if not (a <= ds < b):
                    continue
                dd = day.date()
                if any(0 <= (dd - x).days <= 100 for x in ks) and any(-3 <= (x - dd).days <= 100 for x in ks):
                    n += 1
                    k += ds in win.get(t, set())
        base[era] = round(k / n, 3) if n else None

    def summ(rr):
        cov = [r for r in rr if r["cal"]]
        miss = [r for r in cov if not r["caught"]]
        caught = [r for r in cov if r["caught"]]
        return dict(spots=len(rr), calendar_known=len(cov), caught=len(caught), missed=len(miss),
                    missed_on_results=sum(r["results"] for r in miss),
                    missed_on_results_wide=sum(r["results_wide"] for r in miss),
                    share_missed_on_results=round(sum(r["results"] for r in miss) / len(miss), 3) if miss else None,
                    caught_on_results=sum(r["results"] for r in caught),
                    caught_with_earnings_words=sum(r["earn_words"] for r in caught),
                    mean_abs_ex_missed_results=round(float(np.mean([abs(r["ex"]) for r in miss if r["results"]])), 1) if any(r["results"] for r in miss) else None,
                    mean_abs_ex_missed_other=round(float(np.mean([abs(r["ex"]) for r in miss if not r["results"]])), 1) if any(not r["results"] for r in miss) else None)

    out = {"for": "unanswered-bf1566fd05", "group_days_dropped": ngroup, "base_rate_results_window": base,
           "by_era": {e: summ([r for r in rows if r["era"] == e]) for e in ("2016-20", "2021-26")},
           "by_name": {t: summ([r for r in rows if r["t"] == t]) for t in CORE},
           "by_name_era": {f"{t} {e}": summ([r for r in rows if r["t"] == t and r["era"] == e]) for t in CORE for e in ("2016-20", "2021-26")},
           "missed_results_spots": [{k: r[k] for k in ("t", "date", "move", "ex")} for r in rows if r["cal"] and not r["caught"] and r["results"]],
           "calendar_unknown_spots": [{k: r[k] for k in ("t", "date", "ex", "caught")} for r in rows if not r["cal"]]}
    json.dump(out, open("research/hunt_earnings_blindspots.json", "w"), indent=1)
    print(json.dumps({k: out[k] for k in ("group_days_dropped", "base_rate_results_window", "by_era")}, indent=1))
    for t in CORE:
        print(t, out["by_name"][t])
    print("calendar unknown:", len(out["calendar_unknown_spots"]), collections.Counter(r["t"] for r in out["calendar_unknown_spots"]))


if __name__ == "__main__":
    main()
