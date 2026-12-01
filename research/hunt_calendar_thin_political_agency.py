"""Hunter 2026-12-01 11:20 ET: political_day (thin_card-d114cdd533) and agency_day (thin_card-766464331d) entries.
Adds Texas called sessions (inaugurations were already in; their notes get a second source) 2017-2025 and FERC Jan 2020; confirms/updates 2017-01-19, 2017-11-16,
2020-02-20, 2020-03-19 (cancelled), 2020-07-16, 2020-09-17. Dates only; the VM computes moves."""
import json, datetime as dt
P = "research/hunt/calendar.json"
cal = json.load(open(P))
NOW = "2026-12-01 11:20"
CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
TX = ["VST", "TLN", "CEG"]
POWER = ["CEG", "VST", "TLN"]
POL = "thin_card-d114cdd533"
AG = "thin_card-766464331d"
INAUG = "https://www.inaugural.senate.gov/past-inaugural-ceremonies"
LRL = "https://lrl.texas.gov/sessions/specialsessions/"
have = {(e["date"], e["what"][:40]) for e in cal}
new = []
def add(e):
    if (e["date"], e["what"][:40]) in have or any(x["date"] == e["date"] and x["what"].split("(")[0] == e["what"].split("(")[0] for x in cal):
        print("skip dup", e["date"]); return
    e.setdefault("found_at", NOW); new.append(e)

for d, n, who, where, note in [
    ("2017-01-20", "58th", "Donald J. Trump", "West Front", "Friday; market open."),
    ("2021-01-20", "59th", "Joseph R. Biden", "West Front", "Wednesday; market open."),
    ("2025-01-20", "60th", "Donald J. Trump", "Rotunda", "Monday Jan 20 2025 was MLK Day (NYSE closed), so the first session is Tue Jan 21; mechanics._trading_on_or_after does that."),
]:
    add({"for": POL, "date": d, "what": f"US presidential inauguration ({n} Inaugural Ceremonies, {who}; new administration's day-one executive orders)",
         "players": ["President", "Congress"], "tickers": CORE, "source": INAUG, "confirmed": True,
         "note": f"Joint Congressional Committee on Inaugural Ceremonies, past ceremonies: '{n} Inaugural Ceremonies ... {dt.date.fromisoformat(d):%B %-d, %Y} / {where}, U.S. Capitol'. {note}"})

for d, end, leg in [
    ("2017-07-18", "Aug 15, 2017", "85th Legislature, 1st called"),
    ("2021-07-08", "Aug 06, 2021", "87th Legislature, 1st called"),
    ("2021-08-07", "Sep 02, 2021", "87th Legislature, 2nd called"),
    ("2021-09-20", "Oct 19, 2021", "87th Legislature, 3rd called"),
    ("2023-05-29", "Jun 27, 2023", "88th Legislature, 1st called"),
    ("2023-06-27", "Jul 13, 2023", "88th Legislature, 2nd called"),
    ("2023-10-09", "Nov 07, 2023", "88th Legislature, 3rd called"),
    ("2023-11-07", "Dec 05, 2023", "88th Legislature, 4th called"),
    ("2025-07-21", "Aug 15, 2025", "89th Legislature, 1st called"),
]:
    wd = dt.date.fromisoformat(d)
    extra = ""
    if d == "2021-08-07": extra = " Saturday, so the first session is Mon Aug 9."
    if d == "2023-05-29": extra = " Memorial Day (NYSE closed), so the first session is Tue May 30; it was called the night the regular session ended."
    add({"for": POL, "date": d, "what": f"Texas Legislature {leg} (special) session starts",
         "players": ["Texas Legislature", "Governor of Texas"], "tickers": TX, "source": LRL, "confirmed": True,
         "note": f"Texas Legislative Reference Library, Special Sessions table: '{wd:%b %d, %Y} - {end}'.{extra} The session's topic list was not read (LRL topic pages asked for an approval and were skipped), so this run does not say whether power-market items were on the call; the card should not assume they were."})

# FERC January 2020: the 1064th open meeting on Jan 30 (not the third Thursday)
add({"for": AG, "date": "2020-01-30", "what": "FERC monthly open meeting (Commission votes on orders, 10:00 ET)",
     "players": ["FERC"], "tickers": POWER, "source": "https://www.govinfo.gov/content/pkg/FR-2020-01-28/pdf/2020-01601.pdf",
     "confirmed": True,
     "note": "Federal Register Jan 28 2020 Sunshine Act notice: '1064TH MEETING-OPEN MEETING ... DATE AND TIME: January 30, 2020, 10:00 a.m.' FERC's January 2020 Insight newsletter (https://www.ferc.gov/sites/default/files/2020-04/january.pdf) says the same: 'a Commission meeting for 10 a.m. January 30, 2020'. Not the usual third Thursday."})
add({"for": AG, "date": "2020-01-23", "what": "FERC open meeting notice, 1063rd meeting (status unclear)",
     "players": ["FERC"], "tickers": POWER, "source": "https://www.govinfo.gov/content/pkg/FR-2020-01-22/html/2020-01126.htm",
     "confirmed": False,
     "note": "A Federal Register Sunshine notice published Jan 22 2020 lists a '1063rd' open meeting on 'January 23, 2020, 10:00 a.m.', but FERC's own January 2020 newsletter names only the Jan 30 meeting (the 1064th). Not confirmed as held; kept out of the card until a transcript or order list for Jan 23 turns up."})

upd = {
    "2017-01-19": ("https://www.ferc.gov/news-events/news/ferc-announces-plan-january-19th-open-commission-meeting", True,
                   "FERC news item posted Jan 18 2017: 'FERC Announces Plan for January 19th Open Commission Meeting' (title read; body not extracted). Last open meeting before FERC lost its quorum (Feb-Aug 2017, no open meetings)."),
    "2017-11-16": ("https://regulations.justia.com/regulations/fedreg/2017/11/15/2017-24794.html", True,
                   "Federal Register Nov 15 2017 Sunshine notice (82 FR 52896): '1037th Regular Meeting ... DATE AND TIME: November 16, 2017, 10:00 a.m.'"),
    "2020-02-20": ("https://www.govinfo.gov/content/pkg/FR-2020-02-19/html/2020-03385.htm", True,
                   "Federal Register Feb 19 2020 Sunshine notice: '1065th' open meeting, 'DATE AND TIME: February 20, 2020, 10:00 a.m.'"),
    "2020-03-19": ("https://ferc.gov/news-events/news/ferc-coronavirus-update-march-meeting-canceled-staff-telework-encouraged-building", False,
                   "CANCELLED. FERC release Mar 13 2020: 'The Commission voted today to cancel the March Commission meeting scheduled for Thursday, March 19'; matters were voted notationally. Stays confirmed false so the card does not count a meeting that did not happen."),
    "2020-07-16": ("https://www.govinfo.gov/content/pkg/FR-2020-07-14/pdf/2020-15265.pdf", True,
                   "Federal Register Jul 14 2020 Sunshine notice: '1069TH MEETING-OPEN MEETING ... TIME AND DATE: July 16, 2020, 10:00 a.m.'"),
    "2020-09-17": ("https://www.govinfo.gov/content/pkg/FR-2020-09-15/html/2020-20393.htm", True,
                   "Federal Register Sep 15 2020 Sunshine notice: '1070th' open meeting, 'DATE AND TIME: September 17, 2020, 10:00 a.m.', audio webcast only."),
}
nu = 0
for e in cal:
    if e["date"] in upd and e["what"].startswith("FERC monthly open meeting"):
        src, conf, note = upd[e["date"]]
        e["source"], e["confirmed"] = src, conf
        e["note"] = note
        e["updated_for"] = AG
        e["updated_at"] = NOW
        nu += 1
cal.extend(new)
json.dump(cal, open(P, "w"), indent=1, ensure_ascii=False)
print("added", len(new), "updated", nu)
