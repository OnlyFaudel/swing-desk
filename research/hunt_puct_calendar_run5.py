"""Hunter, req-calendar-history run 5 (2026-12-03): Texas PUC (PUCT) open-meeting days Aug 2021 - May 2024 and
Oct-Nov 2025, for the agency_day card (follows research/hunt_puct_calendar.py, run 4).

Re-runnable: skips dates already in research/hunt/calendar.json with the same "for" and agency PUCT.
Source: ERCOT's own calendar page for each meeting ("MMDDYYYY PUCT Meeting", ercot.com/calendar/...), each one taken
exactly as it appeared in a web-search result on 2026-12-03 (the slug is the meeting date). ERCOT's PUCT calendar pages
start in Aug 2021; nothing earlier exists on ercot.com (searched 2016-2020: only Board/TAC pages come back).
ERCOT's year pages (ercot.com/committees/puct/2022 ... /2024) asked for an approval, so they were skipped, not retried.
Not included: the Oct 20 2023 'PUCT Winter Preparedness Work[shop]' page (a workshop, not an open meeting).
"""
import datetime as dt
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAL = os.path.join(ROOT, "research", "hunt", "calendar.json")
FOR = "req-calendar-history"
NOW = "2026-12-03 09:19"

URLS = """
https://www.ercot.com/calendar/08192021-PUCT-Meeting
https://www.ercot.com/calendar/10072021-PUCT-Meeting
https://www.ercot.com/calendar/10282021-PUCT-Meeting
https://www.ercot.com/calendar/11182021-PUCT-meeting
https://www.ercot.com/calendar/12022021-PUCT-Meeting
https://ercot.com/calendar/12162021-PUCT-Meeting
https://www.ercot.com/calendar/01132022-PUCT-Meeting
https://www.ercot.com/calendar/01272022-PUCT-Meeting
https://www.ercot.com/calendar/02102022-PUCT-Meeting
https://www.ercot.com/calendar/02252022-PUCT-Meeting
https://www.ercot.com/calendar/03102022-PUCT-Meeting
https://www.ercot.com/calendar/03312022-PUCT-Meeting
https://www.ercot.com/calendar/04212022-PUCT-Meeting
https://www.ercot.com/calendar/05122022-PUCT-Meeting
https://www.ercot.com/calendar/05262022-PUCT-Meeting
https://www.ercot.com/calendar/06162022-PUCT-Meeting
https://www.ercot.com/calendar/06302022-PUCT-Meeting
https://www.ercot.com/calendar/07142022-PUCT-Meeting
https://www.ercot.com/calendar/08042022-PUCT-Meeting
https://www.ercot.com/calendar/08252022-PUCT-Meeting
https://www.ercot.com/calendar/09152022-PUCT-Meeting
https://www.ercot.com/calendar/09292022-PUCT-Meeting
https://www.ercot.com/calendar/10062022-PUCT-Meeting
https://www.ercot.com/calendar/10202022-PUCT-Meeting
https://www.ercot.com/calendar/11032022-PUCT-Meeting
https://www.ercot.com/calendar/11102022-PUCT-Meeting
https://www.ercot.com/calendar/11302022-PUCT-Meeting
https://ercot.com/calendar/12152022-PUCT-Meeting
https://www.ercot.com/calendar/01262023-PUCT-Meeting
https://www.ercot.com/calendar/02162023-PUCT-Meeting
https://www.ercot.com/calendar/03232023-PUCT-Meeting
https://ercot.com/calendar/04062023-PUCT-Meeting
https://www.ercot.com/calendar/04272023-PUCT-Meeting
https://www.ercot.com/calendar/05112023-PUCT-Meeting
https://www.ercot.com/calendar/06152023-PUCT-Meeting
https://www.ercot.com/calendar/06292023-PUCT-Meeting
https://ercot.com/calendar/07202023-PUCT-Meeting
https://www.ercot.com/calendar/08032023-PUCT-Meeting
https://www.ercot.com/calendar/08242023-PUCT-Meeting
https://www.ercot.com/calendar/09142023-PUCT-Meeting
https://www.ercot.com/calendar/09282023-PUCT-Meeting
https://www.ercot.com/calendar/10122023-PUCT-Meeting
https://ercot.com/calendar/11022023-PUCT-Meeting
https://www.ercot.com/calendar/11302023-PUCT-Meeting
https://www.ercot.com/calendar/12142023-PUCT-Meeting
https://www.ercot.com/calendar/01182024-PUCT-Meeting
https://www.ercot.com/calendar/02012024-PUCT-Meeting
https://www.ercot.com/calendar/02152024-PUCT-Meeting
https://www.ercot.com/calendar/03072024-PUCT-Meeting
https://www.ercot.com/calendar/03212024-PUCT-Meeting
https://www.ercot.com/calendar/04112024-PUCT-Meeting
https://www.ercot.com/calendar/04252024-PUCT-Meeting
https://www.ercot.com/calendar/05022024-PUCT-Meeting
https://www.ercot.com/calendar/05162024-PUCT-Meeting
https://www.ercot.com/calendar/05232024-PUCT-Meeting
https://www.ercot.com/calendar/06132024-PUCT-Meeting
https://www.ercot.com/calendar/07112024-PUCT-Meeting
https://www.ercot.com/calendar/07252024-PUCT-Meeting
https://www.ercot.com/calendar/09122024-PUCT-Meeting
https://www.ercot.com/calendar/09262024-PUCT-Meeting
https://www.ercot.com/calendar/10242024-PUCT-Meeting
https://www.ercot.com/calendar/11142024-PUCT-Meeting
https://www.ercot.com/calendar/12122024-PUCT-Meeting
https://www.ercot.com/calendar/12192024-PUCT-Meeting
https://www.ercot.com/calendar/02202025-PUCT-Meeting
https://www.ercot.com/calendar/10022025-PUCT-Meeting
https://www.ercot.com/calendar/10232025-PUCT-Meeting
https://www.ercot.com/calendar/11062025-PUCT-Meeting
""".split()

cal = json.load(open(CAL))
have = {e["date"]: e for e in cal if e.get("for") == FOR and e.get("agency") == "PUCT"}
added = also = 0
for u in URLS:
    m = re.search(r"/(\d{2})(\d{2})(\d{4})-PUCT-[Mm]eeting$", u)
    d = f"{m.group(3)}-{m.group(1)}-{m.group(2)}"
    dt.date.fromisoformat(d)
    if d in have:
        e = have[d]  # already on the card from PUCT's own list: add ERCOT's page as a second source
        if u != e["source"] and u not in e.get("also", []):
            e.setdefault("also", []).append(u)
            also += 1
        continue
    e = {"for": FOR, "date": d,
         "what": "Texas PUCT open meeting (Public Utility Commission of Texas votes on dockets and rules, 09:30 CT)",
         "agency": "PUCT", "players": ["PUCT", "ERCOT"], "tickers": ["VST"], "source": u, "confirmed": True,
         "note": ("ERCOT's calendar page for this PUCT meeting (slug = date), found by search. Held/cancelled status not "
                  "checked page by page; PUCT's own list (May 2024 on) left out cancelled ones."),
         "found_at": NOW}
    cal.append(e)
    have[d] = e
    added += 1
json.dump(cal, open(CAL, "w"), indent=1)
print("added", added, "second sources", also, "total", len(cal), "PUCT rows", len(have))
