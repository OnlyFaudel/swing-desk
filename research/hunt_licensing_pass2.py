"""Hunter, Dec 2 2026 (03:10 ET run): licensing card pass 2, aimed at delays and denials (pass 1 left 4 delays and 4 denial dates).
Same mechanics as research/hunt_licensing_pass1.py: appends sourced, dated events to research/licensing/events.json (the file
research/licensing_events.py scores) and one README-format row per direct stock to research/hunt/events.json. No returns typed;
dates are first public trading days. Re-runnable: skips events already present (same date + title)."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIC = os.path.join(ROOT, "research", "licensing", "events.json")
HUNT = os.path.join(ROOT, "research", "hunt", "events.json")
FOUND = "2026-12-02 03:45"
NEW = [
 {"date": "2023-03-17", "kind": "delay", "title": "NRC will not docket NuScale's US460 design-approval application until it answers a Request for Supplemental Information on density wave oscillations ('tendered but not docketed')",
  "direct": ["SMR"], "readthrough": [], "timing": "late", "needs_date_check": True,
  "note": "NRC letter ML23058A160 dated Fri Mar 17 2023 (deadline for the answer Sep 15 2023); the same day's Federal Register notice (88 FR 16463) only records receipt. The day the letter became public (ADAMS release, or NuScale saying so) was not found: NuScale's Q1 2023 10-Q text read does not mention it. Left out of the study until the first public day is confirmed. NuScale answered Jul 14 2023 and the NRC docketed on Jul 31 2023 (next event).",
  "source": {"title": "NRC letter to NuScale, Mar 17 2023 (ML23058A160)", "url": "https://www.nrc.gov/docs/ML2305/ML23058A160.pdf"}},
 {"date": "2023-08-01", "kind": "approval", "title": "NRC dockets NuScale's US460 (77 MWe) standard design approval application with a 24-month review (final SER by Jul 31 2025)",
  "direct": ["SMR"], "readthrough": [], "timing": "late",
  "note": "NRC letter ML23198A163 dated Mon Jul 31 2023; NuScale's release is dated Aug 1 2023 (clock time not shown) and ANS reported it Aug 2 ('announced yesterday'), so Aug 1 is the first public session. 'late': docketing came 4.5 months after the March 17 'not docketed' letter. Same kind of event as the KRONOS docketing already in this file.",
  "source": {"title": "NuScale release, Aug 1 2023; NRC letter ML23198A163, Jul 31 2023", "url": "https://www.nuscalepower.com/press-releases/2023/u.s.-nuclear-regulatory-commission-accepts-nuscale-powers-standard-design-approval-application"}},
 {"date": "2023-10-25", "kind": "approval", "title": "CNSC renews Cameco's McArthur River and Key Lake licences for 20 years (to Oct 2043) and Rabbit Lake for 15",
  "direct": ["CCJ"], "readthrough": [], "timing": "on_time",
  "note": "CNSC news release, Ottawa, Oct 25 2023; hearing was Jun 7-8 2023 and the old licences ran to Oct 31 2023, so the decision came just before expiry. Clock time not shown.",
  "source": {"title": "CNSC news release, Oct 25 2023", "url": "https://www.canada.ca/en/nuclear-safety-commission/news/2023/10/commission-renews-cameco-corporations-licences-for-the-key-lake-operation-mcarthur-river-operation-and-rabbit-lake-operation.html"}},
 {"date": "2024-11-29", "kind": "approval", "title": "Madagascar's Council of Ministers lifts the 2019 suspension of Energy Fuels' Toliara project",
  "direct": ["UUUU"], "readthrough": [], "timing": "unscheduled",
  "note": "Energy Fuels release 'LAKEWOOD, Colo., Nov. 28, 2024' (Thanksgiving, US market closed), decision 'today'; first session Fri Nov 29 2024 (half day). Zacks (Dec 2 2024) has the stock +7% to $7.26 'on Friday'. Suspension dated from Nov 2019 (previous owner Base Resources). A foreign-government permit decision, not NRC.",
  "source": {"title": "Energy Fuels release, Nov 28 2024", "url": "https://investors.energyfuels.com/2024-11-28-Madagascar-Government-Lifts-Suspension-on-Energy-Fuels-Toliara-Critical-Minerals-Project"}},
 {"date": "2026-01-07", "kind": "delay", "title": "Palisades restart slips again: Holtec now aims for February or March 2026 (was October, then December 2025)",
  "direct": [], "readthrough": ["CEG", "NEE"], "timing": "late",
  "note": "E&E News, Jan 7 2026 06:46 AM EST (before the open); Holtec's statement may have been a day earlier, so Jan 7 is the latest possible first session (no look-ahead, may miss part of the reaction). ENR Jan 20 2026: 'possibly late March', citing component upgrades. Follows the Dec 17 2025 slip already in this file. Holtec is not in data/daily, so read-through only.",
  "source": {"title": "E&E News, Jan 7 2026; ENR, Jan 20 2026", "url": "https://www.eenews.net/articles/michigan-nuclear-plant-operator-delays-restart/"}},
 {"date": "2026-05-06", "kind": "approval", "title": "NRC approves Oklo's Principal Design Criteria topical report for the Aurora powerhouse in Idaho ('in less than half the traditional review timeline')",
  "direct": ["OKLO"], "readthrough": ["SMR", "NNE"], "timing": "early",
  "note": "Business Wire id 20260506124210 and Oklo newsroom dateline 05.06.26 (May 6 2026); clock time not shown. 'early' rests on Oklo's own comparison with the traditional timeline, not on an NRC schedule date. A topical report, not a licence: smaller than a permit.",
  "source": {"title": "Oklo release, May 6 2026", "url": "https://oklo.com/newsroom/news-details/2026/Oklos-NRC-Principal-Design-Criteria-Topical-Report-Approved-for-Aurora-Powerhouse-in-Idaho/default.aspx"}},
 {"date": "2026-09-21", "kind": "delay", "title": "Palisades fuel-loading incident (a tilted fuel assembly, Aug 30) becomes public; restart progress halted until it is resolved",
  "direct": [], "readthrough": ["CEG", "NEE"], "timing": "late", "needs_date_check": True,
  "note": "The National, Mon Sep 21 2026: NRC confirms an assembly 'tipped' during fuel loading; Holtec posted a statement shortly after. A Reddit post had alleged it 'more than two weeks' earlier, so the first public day is unclear. ANS Sep 25 2026: Mode 5 'subject to resolving the fuel assembly incident'; NEI Sep 28 2026: restart 'delayed indefinitely'. Left out of the study until the first public day is settled.",
  "source": {"title": "The National, Sep 21 2026; ANS, Sep 25 2026", "url": "https://thenationalnews.com/future/technology/2026/09/21/palisades-nuclear-incident-restart-nrc"}},
]
for e in NEW:
    e["added_by"] = "hunter 2026-12-02 03:10 run (thin_card-licensing, pass 2)"
doc = json.load(open(LIC))
have = {(e["date"], e["title"]) for e in doc["events"]}
add = [e for e in NEW if (e["date"], e["title"]) not in have]
doc["events"].extend(add)
json.dump(doc, open(LIC, "w"), indent=1)
hunt = json.load(open(HUNT))
hk = {(h.get("ticker"), h.get("date"), h.get("card")) for h in hunt}
rows = 0
for e in add:
    for t in e["direct"]:
        if (t, e["date"], "licensing") in hk:
            continue
        hunt.append({"for": "thin_card-licensing", "card": "licensing", "ticker": t, "date": e["date"], "title": e["title"],
                     "url": e["source"]["url"], "source": e["source"]["title"], "published": e["date"], "found_at": FOUND,
                     "note": f"{e['kind']}, timing {e['timing']}. Also in research/licensing/events.json (the file the licensing card is built from)."
                             + (" Date not confirmed yet (needs_date_check)." if e.get("needs_date_check") else "")})
        rows += 1
json.dump(hunt, open(HUNT, "w"), indent=1)
print("licensing events added", len(add), "hunt rows", rows)
