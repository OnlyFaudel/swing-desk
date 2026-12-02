"""Hunter, req-calendar-history run 4 (2026-12-02): Texas PUC (PUCT) open-meeting days for the agency_day card.

Re-runnable: skips dates already in research/hunt/calendar.json with the same "for" and agency PUCT.
Sources (read 2026-12-02):
  ERCOT's PUCT committee page lists every scheduled 2026-27 meeting: https://www.ercot.com/committees/puct
  ERCOT calendar pages per meeting (09:30 AM CT, William B. Travis Building, Austin), e.g.
    https://www.ercot.com/calendar/11052026-PUCT-Meeting , https://www.ercot.com/calendar/12172026-PUCT-Meeting
  PUCT's own open-meetings list (May 2024 - May 2025): https://www.puc.texas.gov/agency/calendar/openmeetings
  Jun-Dec 2025: ERCOT calendar pages found in search (slug = date), plus PUCT final agendas on ftp.puc.texas.gov.
"""
import datetime as dt
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAL = os.path.join(ROOT, "research", "hunt", "calendar.json")
FOR = "req-calendar-history"
NOW = "2026-12-02 13:15"
ERCOT_LIST = "https://www.ercot.com/committees/puct"
PUCT_LIST = "https://www.puc.texas.gov/agency/calendar/openmeetings"

# PUCT's own list, May 2024 - May 2025 (cancelled meetings and same-day "Hearing on the Merits" rows left out)
puct_2024_25 = ["2024-05-23", "2024-06-13", "2024-07-11", "2024-07-25", "2024-08-15", "2024-08-29", "2024-09-12",
                "2024-09-26", "2024-10-03", "2024-10-24", "2024-11-14", "2024-11-21", "2024-12-12", "2024-12-19",
                "2025-01-16", "2025-01-31", "2025-02-13", "2025-02-20", "2025-03-13", "2025-04-03", "2025-04-24",
                "2025-05-08", "2025-05-15"]
# Jun-Dec 2025: official pages found by search (ERCOT calendar slug or PUCT final agenda file name)
later_2025 = {
    "2025-06-05": "https://ercot.com/calendar/06052025-PUCT-Meeting",
    "2025-06-20": "https://ftp.puc.texas.gov/public/puct-info/agency/om/062025Final.pdf",
    "2025-07-10": "https://www.ercot.com/calendar/07102025-PUCT-Meeting",
    "2025-07-31": "https://www.ercot.com/calendar/07312025-PUCT-Meeting",
    "2025-08-21": "https://www.ercot.com/calendar/08212025-PUCT-Meeting",
    "2025-09-11": "https://ftp.puc.texas.gov/public/puct-info/agency/om/091125Final.pdf",
    "2025-09-18": "https://www.ercot.com/calendar/09182025-PUCT-Meeting",
    "2025-11-14": "https://www.ercot.com/calendar/11142025-PUCT-Meeting",
    "2025-12-12": "https://www.ercot.com/calendar/12122025-PUCT-Meeting",
    "2025-12-18": "https://www.ercot.com/calendar/12182025-PUCT-Meeting",
}
# ERCOT's committee page, 2026 through Jul 2027
ercot_2026_27 = ["2026-01-15", "2026-01-29", "2026-02-06", "2026-02-20", "2026-03-12", "2026-03-26", "2026-04-02",
                 "2026-04-17", "2026-05-07", "2026-05-29", "2026-06-18", "2026-07-09", "2026-07-30", "2026-08-14",
                 "2026-08-20", "2026-09-11", "2026-09-18", "2026-10-01", "2026-10-15", "2026-11-05", "2026-11-19",
                 "2026-12-03", "2026-12-17", "2027-01-14", "2027-01-29", "2027-02-18", "2027-02-25", "2027-03-11",
                 "2027-03-25", "2027-04-01", "2027-04-22", "2027-05-13", "2027-05-20", "2027-06-03", "2027-06-17",
                 "2027-07-08", "2027-07-29"]

rows = []
for d in puct_2024_25:
    rows.append((d, PUCT_LIST, "Listed as a held meeting on PUCT's own open-meetings page (May 2024 - May 2025)."))
for d, u in later_2025.items():
    rows.append((d, u, "Official page for this meeting found by search (ERCOT calendar entry or PUCT final agenda)."))
for d in ercot_2026_27:
    past = d <= "2026-12-02"
    rows.append((d, ERCOT_LIST, ("Held" if past else "Scheduled") + " PUCT meeting on ERCOT's PUCT committee calendar; "
                 "meetings start 09:30 AM CT (ERCOT calendar pages)." + ("" if past else " Upcoming: dates can move; re-check the week before.")))

cal = json.load(open(CAL))
have = {e["date"] for e in cal if e.get("for") == FOR and e.get("agency") == "PUCT"}
added = 0
for d, src, note in sorted(rows):
    if d in have:
        continue
    dt.date.fromisoformat(d)
    what = "Texas PUCT open meeting (Public Utility Commission of Texas votes on dockets and rules, 09:30 CT)"
    e = {"for": FOR, "date": d, "what": what, "agency": "PUCT", "players": ["PUCT", "ERCOT"],
         "tickers": ["VST"], "source": src, "confirmed": True, "note": note, "found_at": NOW}
    if d == "2026-12-03":
        e["what"] = ("Texas PUCT open meeting: vote on Docket 59399, Vistra Comanche Peak - Amazon 1.2 GW net metering "
                     "arrangement (agenda item 10, 09:30 CT)")
        e["source"] = "https://ftp.puc.texas.gov/public/puct-info/agency/om/120326Final2.pdf"
        e["also"] = [ERCOT_LIST, "https://interchange.puc.texas.gov/Search/Filings?ControlNumber=59399"]
        e["note"] = ("Final agenda item 10 (see desk fact 'Texas PUC vote on the Comanche Peak - Amazon direct power deal'). "
                     "Statutory deadline Dec 12 2026 (60 days after ERCOT's Oct 13 study, PURA 39.169). ERCOT's PUCT calendar "
                     "shows no meeting between Dec 3 and Dec 17, so a vote not taken Dec 3 runs past the deadline.")
    rows_added = cal.append(e)
    added += 1
json.dump(cal, open(CAL, "w"), indent=1)
print("added", added, "total", len(cal))
