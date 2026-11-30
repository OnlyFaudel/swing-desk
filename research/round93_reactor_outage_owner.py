"""Round 93 (Night Shift, 2026-11-30): do reactor outages - and refueling outages that run LONG - move the owner's stock?

Question (Questioner, Nov 28): Salem 1 has been down since Oct 4 2026; PSEG's Q3 10-Q says a visual inspection found the
thermal shield inside the reactor vessel degraded and the refueling outage will be extended. Does a unit running past its
normal outage length (or any outage) predict the owner's stock (CEG owns 42.6% of Salem)?

Data: memory/intel/reactors.csv (NRC daily power status, our 33 owner units, 2019-01-01 .. latest). Prices: yfinance.
Owner stock by date (no look-ahead on ownership):
  Exelon fleet units -> EXC until 2022-02-01, CEG from 2022-02-02 (spin-off);
  South Texas 1/2   -> NRG until 2023-10-31, CEG from 2023-11-01 (CEG bought NRG's 44%);
  Salem 1/2         -> also PEG (57% owner, operator) as an independent check;
  Beaver Valley, Davis-Besse, Perry -> VST from 2024-03-01 (Energy Harbor deal), none before;
  Comanche Peak     -> VST;  Susquehanna -> TLN (whenever Yahoo has TLN prices).
Events (each NRC day D is the status reported that morning; entry is the close of the first session AFTER D, so a trader
reading the report that day could act):
  START  : power falls from >= 80% to <= 30%.  Split by season: Mar-May / Sep-Nov (refuelling season) vs other months
           (mostly trips). "react" = close before D to entry close (not tradable); "drift" = entry close to +h sessions.
  LONG_r : a refuelling-length outage (already >= 18 days, so known) reaches r x the unit's own median prior outage length
           (prior outages >= 18 days only), r = 1.25 / 1.5; also fixed day 45 and day 60.
  BACK   : unit back to >= 80% after an outage >= 18 days.
Returns: stock minus XLU (and minus SPY as a check), h = 5 / 20 sessions; one number per (stock, entry day), t over those.
Baseline: the same stock's average h-session excess over all days it is an owner. 0.2% round-trip cost noted, not
subtracted (sign of a tradable rule would be short the owner).
Limit: reactors.csv starts 2019, so there is no 2008-18 era; split 2019-22 / 2023-26 instead.
Run: python3 research/round93_reactor_outage_owner.py
"""
import csv, os, statistics as st
from collections import defaultdict
import datetime as dt

import pandas as pd
import yfinance as yf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(ROOT, "memory", "intel", "reactors.csv")
EXELON = ["Braidwood 1", "Braidwood 2", "Byron 1", "Byron 2", "Calvert Cliffs 1", "Calvert Cliffs 2", "Clinton",
          "Dresden 2", "Dresden 3", "FitzPatrick", "Ginna", "LaSalle 1", "LaSalle 2", "Limerick 1", "Limerick 2",
          "Nine Mile Point 1", "Nine Mile Point 2", "Peach Bottom 2", "Peach Bottom 3", "Quad Cities 1", "Quad Cities 2",
          "Salem 1", "Salem 2"]


def owners(unit, d):
    o = []
    if unit in EXELON:
        o.append("EXC" if d <= "2022-02-01" else "CEG")
    if unit.startswith("South Texas"):
        o.append("NRG" if d <= "2023-10-31" else "CEG")
    if unit.startswith("Salem"):
        o.append("PEG")
    if unit.startswith("Comanche Peak"):
        o.append("VST")
    if unit.split(" ")[0] in ("Beaver", "Davis-Besse", "Perry") and d >= "2024-03-01":
        o.append("VST")
    if unit.startswith("Susquehanna"):
        o.append("TLN")
    return o


def load_units():
    s = defaultdict(list)
    for r in csv.DictReader(open(CSV)):
        s[r["unit"]].append((r["date"], int(r["power"])))
    for u in s:
        s[u].sort()
    return s


def outages(ser):
    out, cur = [], None
    prev = None
    for d, p in ser:
        if cur is None and prev is not None and prev >= 80 and p <= 30:
            cur = {"start": d}
        elif cur is not None and p >= 80:
            cur["end"] = d
            out.append(cur)
            cur = None
        prev = p
    if cur is not None:
        cur["end"] = None
        out.append(cur)
    for o in out:
        a = dt.date.fromisoformat(o["start"])
        b = dt.date.fromisoformat(o["end"]) if o["end"] else dt.date.fromisoformat(ser[-1][0])
        o["days"] = (b - a).days
    return out


def main():
    units = load_units()
    tick = ["EXC", "CEG", "NRG", "PEG", "VST", "TLN", "XLU", "SPY"]
    px = yf.download(tick, start="2018-12-01", end="2026-12-01", auto_adjust=True, progress=False)["Close"]
    px = px.dropna(how="all")
    days = list(px.index)
    pos = {d: i for i, d in enumerate(days)}

    def entry_idx(d):  # first session strictly after NRC day d
        t = pd.Timestamp(d)
        for i in range(len(days)):
            if days[i] > t:
                return i
        return None

    def ex(tk, i0, i1, bench="XLU"):
        if i1 >= len(days) or i0 < 0:
            return None
        a, b = px[tk].iloc[i0], px[tk].iloc[i1]
        c, e = px[bench].iloc[i0], px[bench].iloc[i1]
        if any(pd.isna(x) for x in (a, b, c, e)):
            return None
        return (b / a - 1) - (e / c - 1)

    events = defaultdict(list)  # kind -> list of (tk, entry_i, unit, date)
    log = []
    for u, ser in units.items():
        outs = outages(ser)
        hist = []
        for o in outs:
            d0 = o["start"]
            m = int(d0[5:7])
            season = "season" if m in (3, 4, 5, 9, 10, 11) else "offseason"
            for tk in owners(u, d0):
                i = entry_idx(d0)
                if i is not None:
                    events["START_" + season].append((tk, i, u, d0))
            prior = [h for h in hist if h >= 18]
            med = st.median(prior) if prior else None
            a = dt.date.fromisoformat(d0)
            trig = {}
            if med:
                for r in (1.25, 1.5):
                    trig["LONG_x%.2f" % r] = max(18, round(med * r))
            trig["LONG_day45"], trig["LONG_day60"] = 45, 60
            for k, n in trig.items():
                if o["days"] >= n and (o["end"] is not None or o["days"] > n):
                    dd = str(a + dt.timedelta(days=n))
                    for tk in owners(u, dd):
                        i = entry_idx(dd)
                        if i is not None:
                            events[k].append((tk, i, u, dd))
            if o["end"] and o["days"] >= 18:
                for tk in owners(u, o["end"]):
                    i = entry_idx(o["end"])
                    if i is not None:
                        events["BACK"].append((tk, i, u, o["end"]))
            log.append((u, o["start"], o["end"], o["days"], med))
            if o["end"]:
                hist.append(o["days"])

    # baseline: any-day excess per stock, over the days it owns something
    bcache = {}

    def baseline(tk, h, era):
        if (tk, h, era) in bcache:
            return bcache[(tk, h, era)]
        vals = []
        for i in range(1, len(days) - h):
            y = days[i].year
            if era == "2019-22" and y > 2022 or era == "2023-26" and y < 2023:
                continue
            v = ex(tk, i, i + h)
            if v is not None:
                vals.append(v)
        bcache[(tk, h, era)] = st.mean(vals) if vals else float("nan")
        return bcache[(tk, h, era)]

    def summarize(kind, h, era, bench="XLU", react=False):
        grp = defaultdict(list)
        for tk, i, u, d in events[kind]:
            y = days[i].year
            if era == "2019-22" and y > 2022 or era == "2023-26" and y < 2023:
                continue
            v = ex(tk, i - 2, i, bench) if react else ex(tk, i, i + h, bench)
            if v is None:
                continue
            base = 0.0 if react else baseline(tk, h, era) if bench == "XLU" else 0.0
            grp[(tk, i)].append(v - base)
        xs = [st.mean(v) for v in grp.values()]
        if len(xs) < 2:
            return len(xs), float("nan"), float("nan")
        m = st.mean(xs)
        t = m / (st.stdev(xs) / len(xs) ** 0.5) if st.stdev(xs) > 0 else float("nan")
        return len(xs), m * 100, t

    print("Outage list for Salem 1 (start, end, days, prior median):")
    for row in log:
        if row[0] == "Salem 1":
            print("  ", row)
    print("\nOpen / long outages (>= 45 days) across our units:")
    for row in log:
        if row[3] >= 45:
            print("  ", row)
    nvar = 0
    print("\nkind | era | n | react(2d) % t | 5d excess-vs-baseline % t | 20d % t   (vs XLU)")
    for kind in sorted(events):
        for era in ("all", "2019-22", "2023-26"):
            r = summarize(kind, 0, era, react=True)
            a = summarize(kind, 5, era)
            b = summarize(kind, 20, era)
            nvar += 3
            print(f"{kind:16s} {era:8s} n={b[0]:3d} | {r[1]:6.2f} {r[2]:5.2f} | {a[1]:6.2f} {a[2]:5.2f} | {b[1]:6.2f} {b[2]:5.2f}")
    print("\nSPY check, 20d, all years:")
    for kind in sorted(events):
        b = summarize(kind, 20, "all", bench="SPY")
        nvar += 1
        print(f"{kind:16s} n={b[0]:3d} 20d vs SPY (raw) {b[1]:6.2f} t {b[2]:5.2f}")
    print("\nCEG-only (2022-02 on), 20d vs XLU minus baseline:")
    for kind in sorted(events):
        ev = [e for e in events[kind] if e[0] == "CEG"]
        xs = []
        seen = set()
        for tk, i, u, d in ev:
            if (tk, i) in seen:
                continue
            seen.add((tk, i))
            v = ex(tk, i, i + 20)
            if v is not None:
                xs.append(v - baseline("CEG", 20, "all"))
        if len(xs) > 1:
            print(f"{kind:16s} n={len(xs):3d} {st.mean(xs)*100:6.2f}% t {st.mean(xs)/(st.stdev(xs)/len(xs)**0.5):5.2f}")
        nvar += 1
    print("\nvariants:", nvar)


if __name__ == "__main__":
    main()
