"""Hunter, req-calendar-history run 3 (2026-11-30 20:xx ET): NLR rule confirmed, URNM history 2020-24,
PJM 2029/30 window-open day, Texas primaries confirmed. Writes research/hunt/calendar.json (append/update)."""
import json, re
P = "research/hunt/calendar.json"
c = json.load(open(P))
NOW = "2026-11-30 20:40"
FOR = "req-calendar-history"
GUIDE = "https://redesign.marketvector.com/rulebooks/download/mv_equity_guide.pdf"
n_new = n_upd = 0

# 1) NLR: confirm the third-Friday entries from MarketVector's index guide (v6.61, 05.2024) s.4.81 + s.3.4.1
nlr_note = ("MarketVector Index Guide v6.61 (05.2024) s.4.81: MVNLR 'reviewed on a quarterly basis, and it follows review "
            "schedule 1'; s.3.4.1: 'Changes will be implemented and based on the closing prices of the third Friday of every "
            "quarter-end month ... Changes become effective on the next business day.' s.3.4: data cut-off = last business day "
            "of Feb/May/Aug/Nov; results announced the second Friday of Mar/Jun/Sep/Dec. If the third Friday is not a "
            "(Frankfurt) business day, the review uses the last business day before it.")
for e in c:
    if "NLR index quarterly review" in e.get("what", "") and e["date"] >= "2025-01-01":
        e["confirmed"] = True
        e["source"] = GUIDE
        e["note"] = nlr_note + (" " + e["note"] if e.get("note") else "")
        e["found_at"] = e.get("found_at", NOW)
        if e["date"] == "2026-06-19":
            e["note"] = "US market holiday (Juneteenth): US closes are from Thu Jun 18 2026, so NLR's trade happens at that close. " + e["note"]
        if e["date"] == "2027-06-18":
            e["note"] = "US market holiday (Juneteenth observed): US closes are from Thu Jun 17 2027, so NLR's trade happens at that close. " + e["note"]
        n_upd += 1
have = {(e["date"], e["what"][:20]) for e in c}
if ("2024-12-20", "NLR index quarterly ") not in have:
    c.append({"for": FOR, "date": "2024-12-20",
              "what": "NLR index quarterly review (MVIS Global Uranium & Nuclear Energy) implemented after the close; results announced after the US close 2024-12-13",
              "players": ["NLR", "VanEck", "MarketVector"], "tickers": ["CEG", "CCJ"], "source": GUIDE, "confirmed": True,
              "note": "Third Friday of December 2024 (Schedule 1). MarketVector's review table showed the Dec 13 2024 announcement (second Friday). " + nlr_note,
              "found_at": NOW}); n_new += 1

# 2) URNM history: quarterly until Oct 27 2021, then semi-annual last trading day of March and September
SP2021 = "https://www.sec.gov/Archives/edgar/data/1452937/000121390020044086/s129251_497k.htm"
SUP = "https://www.sec.gov/Archives/edgar/data/1452937/000121390021054897/s134118_497.htm"
METH = "https://index-docs.vettafi.com/Documents/eaffcee7-63d3-4251-a840-e3e3b1d3247f/North%20Shore%20Sprott%20Uranium%20Mining%20Index%20March%202022.pdf"
semi = ["2022-03-31", "2022-09-30", "2023-03-31", "2023-09-29", "2024-03-28", "2024-09-30"]
quarterly = ["2020-03-31", "2020-06-30", "2020-09-30", "2020-12-31", "2021-03-31", "2021-06-30", "2021-09-30"]
urnm_dates = {e["date"] for e in c if "URNM" in e.get("what", "")}
for d in semi:
    if d in urnm_dates: continue
    c.append({"for": FOR, "date": d,
              "what": "URNM index reconstitution and rebalance effective after the close (North Shore Global Uranium Mining Index, semi-annual: last trading day of March and September)",
              "players": ["URNM", "Sprott Asset Management", "Indxx"], "tickers": ["CCJ", "NXE", "UEC", "DNN", "UUUU"],
              "source": METH, "confirmed": True,
              "note": ("Index methodology (Indxx, March 2022) s.1.7: 'The new portfolio becomes effective at the close of last trading day of March and September "
                       "each year'; Selection Day = nearest Friday at least one month before; weights fixed ten days before. Semi-annual since the ETF "
                       "supplement of Oct 27 2021 (" + SUP + "). Date = last NYSE trading day of the month"
                       + (" (Mar 29 2024 was Good Friday)" if d == "2024-03-28" else "") + "."),
              "found_at": NOW}); n_new += 1
for d in quarterly:
    if d in urnm_dates: continue
    c.append({"for": FOR, "date": d,
              "what": "URNM index quarterly reconstitution and rebalance (North Shore Global Uranium Mining Index), day assumed last trading day of the month",
              "players": ["URNM", "Exchange Traded Concepts", "Indxx"], "tickers": ["CCJ", "NXE", "UEC", "DNN", "UUUU"],
              "source": SP2021, "confirmed": False,
              "note": ("URNM summary prospectus dated Jan 1 2021: 'The Index is reconstituted and rebalanced on a quarterly basis in March, June, September, "
                       "and December.' The day is not stated there; last trading day assumed from the later (2022) methodology. Keep unconfirmed until an "
                       "index notice or methodology from 2020-21 names the day. Quarterly ended with the Oct 27 2021 supplement (" + SUP + ")."),
              "found_at": NOW}); n_new += 1

# 3) PJM 2029/30 BRA: window opens Dec 9 2026, from PJM's own schedule table (and ESAI)
LL = "https://www.pjm.com/-/media/DotCom/markets-ops/large-load/large-load-registry-and-byonc-schedule.pdf"
if not any(e["date"] == "2026-12-09" and "PJM" in e["what"] for e in c):
    c.append({"for": FOR, "date": "2026-12-09",
              "what": "PJM capacity auction (Base Residual Auction) for delivery year 2029/2030: bidding window opens",
              "players": ["PJM", "FERC"], "tickers": ["CEG", "VST", "TLN"], "source": LL, "confirmed": True,
              "note": ("PJM's 'Large Load Registry and BYONC RPM Auction Planning Parameters' table, 2029/30 row: '2029/30 BRA Dec. 9, 2026' in the "
                       "auction column (headers 'RPM Auction', 'Auction Opens', 'Initial Posting', 'Final Posting'; the text extraction flattens the "
                       "table, so the cell is read as the open day by position). ESAI Power's calendar gives the same open day (Dec 9) and a close of Dec 15. "
                       "PJM Inside Lines Jul 14 2026: 'scheduled for December'. The RESULTS day (ESAI: Dec 22) is still not stated by PJM: see the 2026-12-22 entry. "
                       "The table also lists the 2030/31 BRA on May 12, 2027 (that row is still subject to Exelon's FERC complaint EL27-11)."),
              "found_at": NOW}); n_new += 1
for e in c:
    if e["date"] == "2026-12-22" and "PJM" in e["what"]:
        e["note"] += (" | Run 3 (Nov 30 20:40): PJM's MRC minutes (Jul 28, Aug 19 2026), the 2029/30 planning-parameters report (Sep 3 2026), the 2028/29 "
                      "results report and the Jul 14 2026 Inside Lines release were read: none gives a results day. PJM's 'RPM Auction Schedule (XLS)' "
                      "linked from the large-load schedule is the likeliest source (not reachable from search). Keep unconfirmed; PJM normally posts "
                      "results about a week after the window closes, after the close.")
        n_upd += 1
    if e["date"] == "2027-05-12" and "PJM" in e["what"]:
        e["note"] += " | Also in PJM's own large-load schedule table: '2030/31 BRA May 12, 2027' (" + LL + "). Left unconfirmed because EL27-11 may move or replace it."
        n_upd += 1

# 4) Texas primaries confirmed from Texas SOS calendars
TX = {"2016-03-01": ("https://www.sos.state.tx.us/elections/laws/primary-election-calendar-2016.shtml",
                     "Texas SOS page titled 'March 1, 2016 Calendar Table' (title seen in search results; page not opened)."),
      "2018-03-06": ("https://www.sos.texas.gov/elections/laws/march-6-primary-calendar-2018.shtml",
                     "Texas SOS 'March 6 primary calendar 2018' (date in the SOS page's name; page not opened)."),
      "2020-03-03": ("https://www.sos.texas.gov/elections/forms/2020-march-primary-calendar.pdf",
                     "Texas SOS 'March 3, 2020 Primary Calendar': 'For the Tuesday, March 3, 2020 Primary Election ...' (read)."),
      "2022-03-01": ("https://www.sos.texas.gov/elections/forms/march-1-2022-primary-election-law-calendar.pdf",
                     "Texas SOS Advisory 2021-18, 'March 1, 2022 Primary Election Law Calendar': 'For the Tuesday, March 1, 2022 Primary Election ...' (read)."),
      "2024-03-05": ("https://www.sos.state.tx.us/elections/laws/advisory2023-21-march-5-2024-primary-calendar-2.shtml",
                     "Texas SOS Election Advisory 2023-21, 'March 5, 2024 Primary Election Law Calendar': 'For the Tuesday, March 5, 2024 Primary Election ...' (read).")}
for e in c:
    if "Texas primary" in e.get("what", "") and e["date"] in TX:
        e["source"], e["note"] = TX[e["date"]]
        e["confirmed"] = True
        n_upd += 1

json.dump(c, open(P, "w"), indent=1)
print("new", n_new, "updated", n_upd, "total", len(c))
