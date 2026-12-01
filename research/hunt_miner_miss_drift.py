"""Hunter, 2026-12-01 (queue item unanswered-9cba67478c): do earnings-miss and guidance-cut days in the uranium
miners drift lower afterwards, worse than the 'company_update (miners)' baseline (~ -0.9% over 20 sessions, 44% up)?

Events: every miss / guidance cut this run could DATE from a public source (URLs in research/hunt/answers.json,
"for": "unanswered-9cba67478c"). Labels: M = EPS (or EBITDA/revenue) below consensus per the article,
G = production/cost guidance cut (incl. standalone production updates), S = "lower end of guidance" (soft).
Undated misses (UEC Q3 FY24, UEC Q1 FY25) are left out rather than guessed.

Prices: official only. Daily closes from data/candles15 (Alpaca 15-minute bars, last bar of each day). Raw closes:
no splits in CCJ/UEC/UUUU/DNN over 2016-26; dividends ignored (CCJ < 0.5%/yr).
Window: event day d = first session the news was public (a weekend/holiday release -> next session).
  rx      = close(d-1) -> close(d+1), excess vs SPY (the reaction, covers before-open and after-close releases)
  entry A = close of d   (the alert fires that day)
  entry B = close of d+1 (after the reaction window)
  hold 5/10/20 sessions, excess vs SPY, minus 0.2% cost. Same-day entries averaged before the t-stat.
Baselines (same prices, same method, entry B):
  company_update: memory/history_events.json type company_update for CCJ/UEC/UUUU/DNN (SEC 6-K / 8-K 7.01/8.01 days)
  all days: every session for those four names.

Run: python3 research/hunt_miner_miss_drift.py
"""
import glob, json
import numpy as np, pandas as pd

EVENTS = [  # ticker, first public session, label, what
    ("CCJ", "2017-10-27", "G", "Q3 2017: 2017 production cut to 24.0M lb from 25.2M; capex cut"),
    ("CCJ", "2021-10-29", "MG", "Q3 2021: revenue ~29% below estimates; fuel-services production guidance cut"),
    ("CCJ", "2023-09-05", "G", "Sep 3 2023 (Sun, Labor Day Mon) update: Cigar Lake and McArthur 2023 output cut"),
    ("CCJ", "2024-02-08", "M", "Q4 2023: adj. EPS US$0.21 vs 0.22 LSEG; 2023 output below expectations"),
    ("CCJ", "2024-04-30", "M", "Q1 2024: adj. EBITDA ~20% under BMO; no guidance change"),
    ("CCJ", "2025-08-29", "G", "McArthur River/Key Lake 2025 output cut to 14-15M lb from 18M"),
    ("CCJ", "2026-07-31", "M", "Q2 2026: adj. EPS 0.13 vs 0.26 Zacks"),
    ("CCJ", "2026-10-30", "MG", "Q3 2026: adj. loss; Key Lake outage; production narrowed, unit cost guidance up"),
    ("UUUU", "2024-11-04", "S", "Q3 2024: 2024 output seen at lower end of guidance"),
    ("UUUU", "2025-11-04", "M", "Q3 2025: EPS -0.07 vs -0.05/-0.06"),
    ("UUUU", "2026-11-04", "M", "Q3 2026: EPS -0.20 vs -0.10 Zacks; lower Pinyon Plain grades"),
    ("UEC", "2025-03-17", "M", "Q2 FY25: adj. EPS -0.01 vs 0.00 (dated by the Zacks article, Mar 17 2025)"),
    ("UEC", "2025-12-10", "M", "Q1 FY26: EPS -0.02 vs -0.01"),
    ("UEC", "2026-06-09", "M", "Q3 FY26: EPS -0.11 vs -0.03"),
    ("UEC", "2026-09-29", "M", "Q4 FY26: EPS -0.07 vs -0.04; no FY27 production guidance"),
]
NAMES = ["CCJ", "UEC", "UUUU", "DNN"]
COST = 0.002


def closes():
    out = []
    for f in sorted(glob.glob("data/candles15/20*.csv.gz")):
        d = pd.read_csv(f, usecols=["t", "ts", "close"])
        d = d[d.t.isin(NAMES + ["SPY"])]
        d["day"] = d.ts.str[:10]
        out.append(d.sort_values("ts").groupby(["t", "day"]).close.last().reset_index())
    C = pd.concat(out).pivot(index="day", columns="t", values="close")
    C.index = pd.to_datetime(C.index)
    return C


def row(C, t, ds, entry_off):
    idx = C[t].dropna().index
    d = pd.Timestamp(ds)
    i0 = idx.searchsorted(d)
    if i0 < 1 or i0 + 1 >= len(idx):
        return None
    s, p = C["SPY"], C[t]
    r = dict(t=t, d=idx[i0].strftime("%Y-%m-%d"),
             rx=(p[idx[i0 + 1]] / p[idx[i0 - 1]] - 1) - (s[idx[i0 + 1]] / s[idx[i0 - 1]] - 1))
    k0 = i0 + entry_off
    r["entry"] = idx[k0]
    for h in (5, 10, 20):
        r[f"x{h}"] = ((p[idx[k0 + h]] / p[idx[k0]] - 1) - (s[idx[k0 + h]] / s[idx[k0]] - 1) - COST
                      if k0 + h < len(idx) else np.nan)
    return r


def st(S, col):
    S = S.dropna(subset=[col])
    g = S.groupby("entry")[col].mean()
    n = len(g)
    if n == 0:
        return dict(n=0)
    t = g.mean() / g.std() * np.sqrt(n) if n > 2 and g.std() > 0 else float("nan")
    return dict(n=n, mean=round(float(g.mean()) * 100, 2), t=round(float(t), 2), up=int(round((g > 0).mean() * 100)))


def main():
    C = closes()
    pd.set_option("display.width", 220)
    res = {}
    for off, nm in ((0, "A close of d"), (1, "B close of d+1")):
        E = pd.DataFrame([dict(row(C, t, d, off), lab=l) for t, d, l, _ in EVENTS])
        if off == 1:
            print(E.drop(columns="entry").round(4).to_string(index=False))
        for gname, m in (("all bad news", E.lab == E.lab), ("misses (M, MG)", E.lab.str.contains("M")),
                         ("guidance cuts (G, MG)", E.lab.str.contains("G"))):
            for h in (5, 10, 20):
                r = st(E[m], f"x{h}")
                res[(nm, gname, h)] = r
                print(f"entry {nm:15s} {gname:22s} {h:2d}d  {r}")
        if off == 1:
            print("reaction (rx) all:", st(E.assign(entry=E.entry), "rx"))
    # baselines
    H = json.load(open("memory/history_events.json"))
    cu = sorted({(e["ticker"], e["date"]) for e in H if e.get("type") == "company_update"
                 and e.get("ticker") in NAMES and e["date"] >= "2016-01-05"})
    B = pd.DataFrame([r for r in (row(C, t, d, 1) for t, d in cu) if r])
    for h in (5, 10, 20):
        print(f"baseline company_update (miners, official) {h:2d}d {st(B, f'x{h}')}  "
              f"[2016-20 {st(B[B.entry < '2021'], f'x{h}')}  2021-26 {st(B[B.entry >= '2021'], f'x{h}')}]")
    rows = []
    for t in NAMES:
        idx = C[t].dropna().index
        for k in range(1, len(idx) - 21, 5):  # every 5th session to keep it light
            rows.append(row(C, t, idx[k].strftime("%Y-%m-%d"), 1))
    A = pd.DataFrame([r for r in rows if r])
    for h in (5, 10, 20):
        print(f"baseline all days (every 5th session)     {h:2d}d {st(A, f'x{h}')}")
    print("variants counted as trials: 18 (3 groups x 3 horizons x 2 entries)")


if __name__ == "__main__":
    main()
