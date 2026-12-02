"""Hunter, Dec 2 2026: licensing card pass 1 (card thin: 20 dated events, 3 delays, 2 denials).
Appends sourced, dated licensing events to research/licensing/events.json (the file research/licensing_events.py scores)
and one row per direct stock to research/hunt/events.json (README format). No returns typed; dates are first public
trading days. Run once: skips events already present (same date + title)."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIC = os.path.join(ROOT, "research", "licensing", "events.json")
HUNT = os.path.join(ROOT, "research", "hunt", "events.json")
FOUND = "2026-12-01 23:40"
NEW = [
 {"date": "2022-02-24", "kind": "denial", "title": "NRC Commission cuts Peach Bottom (and Turkey Point) 80-year licences back to 60 years pending a new environmental review (CLI-22-04)",
  "direct": ["CEG", "NEE"], "readthrough": [], "timing": "unscheduled",
  "note": "Order dated Feb 24 2022 (certificate of service); Turkey Point's CLI-22-03 issued the same day ('today's related decision'). CEG had listed on Feb 2 2022, so it has too little history for the 20-day run-up and will be skipped by the study.",
  "source": {"title": "NRC Commission order CLI-22-04, Feb 24 2022", "url": "https://www.nrc.gov/docs/ML2205/ML22055A557.pdf"}},
 {"date": "2023-11-09", "kind": "approval", "title": "Saskatchewan grants provincial environmental assessment approval for NexGen's Rook I",
  "direct": ["NXE"], "readthrough": ["DNN"], "timing": "unknown",
  "note": "CNW release 'VANCOUVER, Nov. 9, 2023'; clock time not shown. If it came after the close, the first session is Nov 10.",
  "source": {"title": "NexGen release via Globe and Mail, Nov 9 2023; WNN Nov 9 2023", "url": "https://www.theglobeandmail.com/investing/markets/stocks/NXE/pressreleases/21861375/nexgen-receives-provincial-environmental-assessment-approval-for-the-rook-i-project/"}},
 {"date": "2023-12-12", "kind": "approval", "title": "NRC Commission directs staff to issue Kairos Hermes construction permit (first non-light-water test reactor)",
  "direct": [], "readthrough": ["SMR", "LEU"], "timing": "unknown",
  "note": "NRC release 23-078, Dec 12 2023; permit itself issued later in December. OKLO and NNE were not listed yet.",
  "source": {"title": "NRC News Release 23-078, Dec 12 2023", "url": "https://www.nrc.gov/cdn/doc-collection-news/2023/23-078.pdf"}},
 {"date": "2024-07-30", "kind": "approval", "title": "NRC renews Comanche Peak Units 1 and 2 licences for 20 years (Vistra)",
  "direct": ["VST"], "readthrough": [], "timing": "unknown",
  "source": {"title": "NRC News Release 24-062, Jul 30 2024", "url": "https://www.nrc.gov/cdn/doc-collection-news/2024/24-062.pdf"}},
 {"date": "2024-09-16", "kind": "approval", "title": "NRC issues construction permit for Abilene Christian University's molten salt research reactor (Natura Resources)",
  "direct": [], "readthrough": ["SMR", "OKLO", "NNE"], "timing": "unknown",
  "source": {"title": "NRC News Release 24-071, Sep 16 2024", "url": "https://www.nrc.gov/cdn/doc-collection-news/2024/24-071.pdf"}},
 {"date": "2024-11-04", "kind": "denial", "title": "FERC rejects the amended Susquehanna-Amazon interconnection service agreement (2-1 vote)",
  "direct": ["TLN"], "readthrough": ["CEG", "VST"], "timing": "unscheduled",
  "note": "FERC issued the order on Fri Nov 1 2024 (Utility Dive caption; Talen's Nov 3 release says 'Friday'). The clock time of the order was not found; Utility Dive reports the stocks fell on Monday morning Nov 4 and called the decision 'a surprise to investors', so Nov 4 is used as the first session. Re-check the order's posting time if a source shows it.",
  "source": {"title": "Utility Dive, Nov 4 2024; Talen 8-K exhibit, Nov 3 2024", "url": "https://www.utilitydive.com/news/ferc-interconnection-isa-talen-amazon-data-center-susquehanna-exelon/731841/"}},
 {"date": "2024-11-20", "kind": "approval", "title": "NRC Commission directs staff to issue Kairos Hermes 2 construction permits ('in less than 18 months')",
  "direct": [], "readthrough": ["SMR", "OKLO", "NNE", "LEU"], "timing": "unknown",
  "source": {"title": "NRC News Release 24-081, Nov 20 2024", "url": "https://www.nrc.gov/cdn/doc-collection-news/2024/24-081.pdf"}},
 {"date": "2025-03-12", "kind": "delay", "title": "CNSC proposes Rook I hearing dates of Nov 19 2025 and Feb 9-13 2026; NexGen 'considering the implications of the timing'",
  "direct": ["NXE"], "readthrough": ["DNN"], "timing": "late",
  "note": "PR Newswire Mar 11 2025 9:31 PM PDT, so the first session is Mar 12. The release does not state an earlier expected date; 'late' rests on NexGen's own wording about the timing.",
  "source": {"title": "NexGen release, Mar 11 2025 (published Mar 12)", "url": "https://www.nexgenenergy.ca/news-releases/nexgen-receives-cnsc-commission-hearing-dates-for-the-rook-i-project"}},
 {"date": "2025-04-10", "kind": "denial", "title": "FERC denies rehearing of its Susquehanna ISA rejection",
  "direct": ["TLN"], "readthrough": ["CEG", "VST"], "timing": "unscheduled", "needs_date_check": True,
  "note": "Date inferred from the FERC eLibrary accession 20250410-3081 linked by ANS (Apr 16 2025); the order's issue date and time are not stated on a page read. Left out of the study until confirmed.",
  "source": {"title": "ANS, Apr 16 2025", "url": "https://ans.org/news/article-6937/ferc-denies-talen-amazon-agreementagain"}},
 {"date": "2025-07-07", "kind": "approval", "title": "NRC renews Perry licence for 20 years, to 2046 (Vistra release)",
  "direct": ["VST"], "readthrough": [], "timing": "unknown",
  "source": {"title": "Vistra release, Jul 7 2025", "url": "https://investor.vistracorp.com/2025-07-07-Vistra-Receives-Approval-to-Extend-Operation-of-Perry-Nuclear-Plant-Through-2046"}},
 {"date": "2025-08-05", "kind": "approval", "title": "Saskatchewan grants provincial environmental assessment approval for Denison's Wheeler River (Phoenix ISR)",
  "direct": ["DNN"], "readthrough": ["NXE"], "timing": "late",
  "note": "CNW 'TORONTO, Aug. 5, 2025'; clock time not shown. The release says the EA was 'submitted for final approval in late 2024'.",
  "source": {"title": "Denison release, Aug 5 2025", "url": "https://denisonmines.com/news/denison-receives-provincial-environmental-assessme-122827/"}},
 {"date": "2025-09-30", "kind": "approval", "title": "NRC restores Peach Bottom's 80-year licence end dates (2053/2054) after the new environmental review",
  "direct": ["CEG"], "readthrough": [], "timing": "unknown",
  "note": "Staff decision Sep 30 2025 (ML25209A020), per the Federal Register of Dec 31 2025; no news release was read, so the first public day may be later.",
  "source": {"title": "Federal Register 2025-24101, Dec 31 2025 (cites the Sep 30 2025 decision)", "url": "https://www.govinfo.gov/content/pkg/FR-2025-12-31/html/2025-24101.htm"}},
 {"date": "2025-12-16", "kind": "approval", "title": "NRC renews Clinton (initial, to 2047) and Dresden (subsequent, to 2049/2051) licences (Constellation release)",
  "direct": ["CEG"], "readthrough": [], "timing": "unknown",
  "note": "Constellation release dated Dec 16 2025 (Business Wire id 20251215...).",
  "source": {"title": "Constellation release, Dec 16 2025", "url": "https://www.constellationenergy.com/newsroom/2025/12/nrc-renews-operating-licenses-for-clinton-and-dresden.html"}},
]
for e in NEW:
    e["added_by"] = "hunter 2026-12-02 (thin_card-licensing)"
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
