"""Hunter, earnings card (self-picked thin-card pass; "for": "thin_card-earnings"), pass 1: Cameco's and Energy Fuels' OWN
results days, 2016-2026. The card's CCJ/NXE/DNN columns held 11 rows each with identical stats (peer-results rows), not
the companies' own results days. Dates come from research/hunt_results_calendar.json (company releases, SEC 6-K/8-K
indexes, newswire copies; gathered 2026-12-01). Each row is dated by the FIRST SESSION the results were public:
 - time known from the release (bmo / amc): same session / next session;
 - time unknown (CCJ only): settled from the repo's official 15-min bars (data/candles15): the opening bar's volume vs its
   20-session median and the opening gap, on the release date and on the next session. Confidence is in each note.
No returns are typed: the VM computes them."""
import json, os
P = os.path.join(os.path.dirname(__file__), "hunt", "events.json")
FOR, CARD, FOUND = "thin_card-earnings", "earnings", "2026-12-04 07:20"
AQ = {"CCJ": "https://www.alphaquery.com/stock/CCJ/earnings-history", "UUUU": "https://www.prnewswire.com/news-releases/energy-fuels-announces-q2-2025-results-302523909.html"}
CCJ_URL = {"2019-11-01": "https://www.sec.gov/Archives/edgar/data/1009001/000119312519281162/d815943dex991.htm",
           "2016-04-29": "https://www.sec.gov/Archives/edgar/data/0001009001/000119312516568367/d186902dex991.htm",
           "2017-02-09": "https://cameco.com/sites/default/files/2024-03/2017_02_09_Cameco_reports_fourth_quarter_and_2016_financial_results_0.pdf",
           "2018-04-27": "https://www.sec.gov/Archives/edgar/data/0001009001/000119312518137628/d553910dex991.htm",
           "2020-05-01": "https://www.stocktitan.net/news/CCJ/cameco-reports-first-quarter-results-well-positioned-in-a-avmn4lke1t2e.html",
           "2024-11-07": "https://www.sec.gov/Archives/edgar/data/1009001/000119312524252580/d814682dex991.htm",
           "2026-02-13": "https://www.sec.gov/Archives/edgar/data/1009001/000119312526049832/d34107dex991.htm",
           "2026-07-31": "https://www.cameco.com/media/news/cameco-reports-2026-second-quarter-results"}
UU_URL = {"2016-03-15": "https://prnewswire.com/news-releases/energy-fuels-announces-2015-results-572161391.html",
          "2019-03-12": "https://prnewswire.com/news-releases/energy-fuels-announces-2018-results-300810794.html",
          "2025-08-06": "https://www.prnewswire.com/news-releases/energy-fuels-announces-q2-2025-results-302523909.html",
          "2026-08-05": "https://www.stocktitan.net/news/UUUU/energy-fuels-announces-q2-2026-x3bbs0kuukus.html"}
CALFILE = "https://github.com/OnlyFaudel/swing-desk/blob/main/research/hunt_results_calendar.json"
Q = {"02": "Q4 and full-year", "03": "Q4 and full-year", "04": "Q1", "05": "Q1", "07": "Q2", "08": "Q2", "10": "Q3", "11": "Q3"}
# CCJ: release date, first public session, how the session was settled, confidence
CCJ = [
 ("2016-02-05", "2016-02-08", "bars: quiet open Feb 5 (0.7x), heavy open Feb 8 (2.6x) with a 5% gap down: out after the Friday close", "medium-high"),
 ("2016-04-29", "2016-04-29", "release dated Apr 29 with its call at 1:00 pm ET the same day (SEC 6-K Ex.99.1), and bars show the opening bar 2.1x, day volume 2.2x: out before or early in the session", "medium-high"),
 ("2016-07-28", "2016-07-28", "bars: opening bar 3.4x, day volume 5.5x, gap down", "high"),
 ("2016-11-02", "2016-11-02", "bars: opening bar 4.7x, 3% gap up", "high"),
 ("2017-02-09", "2017-02-10", "bars: quiet open Feb 9 (0.5x), busier open Feb 10 (1.6x): likely out after the Feb 9 close. Global News posted its story Feb 9 at 8:06 pm (no zone printed), which fits but does not prove it; no release time found", "medium"),
 ("2017-04-28", "2017-04-28", "bars: opening bar 8.1x", "high"),
 ("2017-07-27", "2017-07-27", "bars: opening bar 3.3x", "medium"),
 ("2017-10-27", "2017-10-27", "release time: before the open", "high"),
 ("2018-02-09", "2018-02-09", "release time: before the open", "high"),
 ("2018-04-27", "2018-04-27", "release dated Apr 27 with its call at 1:00 pm ET the same day (SEC 6-K Ex.99.1); CBC's story is stamped Apr 27 11:32 AM EDT; bars: opening bar 1.5x with a 2% gap up", "medium-high"),
 ("2018-07-25", "2018-07-26", "bars: ordinary open Jul 25 (1.2x), opening bar 12.3x on Jul 26: out after the Jul 25 close", "high"),
 ("2018-11-02", "2018-11-02", "release time: before the open (Nov 5 was also heavy, cause not checked)", "high"),
 ("2019-02-08", "2019-02-11", "release time: after the Friday close", "high"),
 ("2019-05-01", "2019-05-01", "bars: opening bar 5.8x on May 1 (May 2 also heavy, 4.6x)", "medium"),
 ("2019-07-25", "2019-07-25", "bars: opening bar 3.7x, day volume 3.8x", "high"),
 ("2019-11-01", "2019-11-01", "release time: before the open", "high"),
 ("2020-02-07", "2020-02-07", "release time: before the open", "high"),
 ("2020-05-01", "2020-05-01", "release time: 07:00 AM EDT May 1 (Stock Titan copy of the GlobeNewswire release), before the open. The bars alone would not have settled it (opening bar 0.8x)", "high"),
 ("2020-07-29", "2020-07-29", "bars: opening bar 8.6x, day volume 5.5x", "high"),
 ("2020-11-04", "2020-11-04", "release time: before the open", "high"),
 ("2021-02-10", "2021-02-10", "bars: opening bar 5.0x, 6% gap up", "high"),
 ("2021-05-07", "2021-05-07", "release time: before the open", "high"),
 ("2021-07-28", "2021-07-28", "bars: opening bar 1.9x", "medium"),
 ("2021-10-29", "2021-10-29", "bars: opening bar 3.2x, 3% gap down", "high"),
 ("2022-02-09", "2022-02-09", "release time: before the open", "high"),
 ("2022-05-05", "2022-05-05", "release time: before the open", "high"),
 ("2022-07-27", "2022-07-27", "bars: opening bar 3.5x, 3% gap up", "high"),
 ("2022-10-27", "2022-10-27", "release time: before the open", "high"),
 ("2023-02-09", "2023-02-09", "bars: opening bar 3.4x, 6% gap up", "high"),
 ("2023-04-28", "2023-04-28", "bars: opening bar 3.9x", "medium-high"),
 ("2023-08-02", "2023-08-02", "release time: before the open", "high"),
 ("2023-10-31", "2023-10-31", "release time: before the open", "high"),
 ("2024-02-08", "2024-02-08", "bars: opening bar 3.2x, day volume 2.7x", "high"),
 ("2024-04-30", "2024-04-30", "release time: before the open", "high"),
 ("2024-07-31", "2024-07-31", "release time: before the open", "high"),
 ("2024-11-07", "2024-11-07", "bars: opening bar 1.8x, 1% gap up; next session ordinary", "medium"),
 ("2025-02-20", "2025-02-20", "release time: before the open", "high"),
 ("2025-05-01", "2025-05-01", "bars: opening bar 2.1x, 2% gap up", "medium"),
 ("2025-07-31", "2025-07-31", "bars: opening bar 1.6x, 3% gap up", "medium"),
 ("2025-11-05", "2025-11-05", "bars: opening bar 1.6x, 2% gap down", "medium"),
 ("2026-02-13", "2026-02-13", "bars: opening bar 1.3x, 3% gap down; next session (Feb 17) quiet", "medium"),
 ("2026-05-05", "2026-05-05", "release time: before the open", "high"),
 ("2026-07-31", "2026-07-31", "bars: opening bar 2.8x, 2% gap up", "medium-high"),
 ("2026-10-30", "2026-10-30", "release time: before the open", "high"),
]
rows = []
for rel, sess, how, conf in CCJ:
    fy = int(rel[:4]) - (1 if rel[5:7] in ("02", "03") else 0)
    url = CCJ_URL.get(rel, AQ["CCJ"])
    src = "Cameco news release (SEC 6-K Ex.99.1, cameco.com or a newswire copy)" if rel in CCJ_URL else "Hunter results calendar (company release / SEC 6-K index, 2026-12-01); date cross-listed on alphaquery"
    rows.append(("CCJ", sess, f"Cameco reports {fy} {Q[rel[5:7]]} results (own results day)", url, src,
                 f"{rel} " + ("07:00 EDT, " if rel == "2020-05-01" else "") + ("after the close" if sess != rel else "before the open") + (" (per bars)" if how.startswith("bars") else ""),
                 f"Own results day, not a peer row. Release dated {rel}; first public session {sess}. Session: {how}. Confidence {conf}."))
# UUUU: only the days whose release time the calendar has from the release itself (5 'unk' days left for a later pass)
cal = json.load(open(os.path.join(os.path.dirname(__file__), "hunt_results_calendar.json")))
import gzip, csv, glob
days = sorted({r["ts"][:10] for f in glob.glob(os.path.join(os.path.dirname(__file__), "..", "data", "candles15", "*.csv.gz"))
               for r in csv.DictReader(gzip.open(f, "rt")) if r["t"] == "UUUU"})
import bisect
for rel, tm in cal["UUUU"]:
    if tm not in ("bmo", "amc") or not days:
        continue
    i = bisect.bisect_left(days, rel) if tm == "bmo" else bisect.bisect_right(days, rel)
    sess = days[i]
    fy = int(rel[:4]) - (1 if rel[5:7] in ("02", "03") else 0)
    rows.append(("UUUU", sess, f"Energy Fuels announces {fy} {Q[rel[5:7]]} results (own results day)", UU_URL.get(rel, CALFILE),
                 "Energy Fuels news release (newswire copy)" if rel in UU_URL else "Hunter results calendar (company release / SEC 8-K item 2.02 index, read 2026-12-01; no per-day link saved)",
                 f"{rel} " + ("before the open" if tm == "bmo" else "after the close"),
                 f"Own results day. Release dated {rel} ({tm}, from the release); first public session {sess}. Confidence high on the date, medium on the session where the release time was read from a newswire copy."))
# UEC, DNN, NXE: only the days whose release time the calendar read from the release (bmo / amc). The 'unk' days
# (most of them, and the aggregator-only dates that may be a day off) are left for a later pass.
OTHER = {
 "UEC": ("Uranium Energy Corp", {"09": "fiscal year", "10": "fiscal year", "12": "fiscal Q1", "03": "fiscal Q2", "06": "fiscal Q3", "05": "fiscal Q3"},
         "https://www.alphaquery.com/stock/UEC/earnings-history", "Hunter results calendar (company release / SEC 10-K, 10-Q index, 2026-12-01); date cross-listed on alphaquery"),
 "DNN": ("Denison Mines", {"02": "Q4 and full-year", "03": "Q4 and full-year", "05": "Q1", "08": "Q2", "10": "Q3", "11": "Q3"},
         CALFILE, "Hunter results calendar (Denison news releases by year / SEC 6-K, read 2026-12-01; no per-day link saved)"),
 "NXE": ("NexGen Energy", {"02": "Q4 and full-year", "03": "Q4 and full-year", "05": "Q1", "08": "Q2", "11": "Q3"},
         CALFILE, "Hunter results calendar (NexGen call notices and releases, read 2026-12-01; no per-day link saved)"),
}
DNN_YEAR = {y: f"https://denisonmines.com/news/{y}" for y in ("2019", "2020", "2021", "2022", "2023", "2024", "2026")}
DNN_ONE = {"2018-11-12": "https://prnewswire.com/news-releases/denison-reports-results-from-q3-2018-300748141.html"}
for t, (name, q, url0, src) in OTHER.items():
    tdays = sorted({r["ts"][:10] for f in glob.glob(os.path.join(os.path.dirname(__file__), "..", "data", "candles15", "*.csv.gz"))
                    for r in csv.DictReader(gzip.open(f, "rt")) if r["t"] == t})
    for rel, tm in cal[t]:
        if tm not in ("bmo", "amc") or not tdays:
            continue
        i = bisect.bisect_left(tdays, rel) if tm == "bmo" else bisect.bisect_right(tdays, rel)
        if i >= len(tdays):
            continue
        sess = tdays[i]
        url = url0
        if t == "DNN":
            url = DNN_ONE.get(rel) or DNN_YEAR.get(rel[:4], CALFILE)
        rows.append((t, sess, f"{name} reports {q.get(rel[5:7], 'quarterly')} results (release dated {rel}; own results day)", url, src,
                     f"{rel} " + ("before the open" if tm == "bmo" else "after the close"),
                     f"Own results day. Release dated {rel} ({tm}, read from the release or its newswire copy); first public session {sess}."
                     + (" UEC has little revenue, so its results day is mostly a filing day (10-K/10-Q) with an operations update." if t == "UEC" else "")
                     + (" Developer with no revenue: the Dec 1 study found its results days rarely move the stock; kept for completeness." if t in ("DNN", "NXE") else "")))
if __name__ == "__main__":
    ev = json.load(open(P))
    have = {(e["ticker"], e["date"], e["card"]) for e in ev}
    added = 0
    for t, d, title, url, src, pub, note in rows:
        if (t, d, CARD) in have:
            continue
        ev.append({"for": FOR, "card": CARD, "ticker": t, "date": d, "title": title, "url": url, "source": src,
                   "published": pub, "found_at": FOUND, "note": note})
        have.add((t, d, CARD)); added += 1
    json.dump(ev, open(P, "w"), indent=1)
    print("added", added, "total", len(ev))
