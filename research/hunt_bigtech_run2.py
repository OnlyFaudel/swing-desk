"""Hunter, req-bigtech-transcripts run 2 (2026-12-02): terms checks, Tesla, NVIDIA's SEC copy of its CFO commentary.
Re-runnable: skips rows already written (same for + need, or same date + ticker)."""
import json

FOR = "req-bigtech-transcripts"
NOW = "2026-12-02 07:15"
P_SRC, P_CAL = "research/hunt/sources.json", "research/hunt/calendar.json"

src = json.load(open(P_SRC))
have = {(e.get("for"), e.get("need")) for e in src}
new_src = [
 {"for": FOR, "need": "Nvidia (NVDA) CFO commentary, terms-safe copy", "source": "SEC EDGAR, NVIDIA 8-K item 2.02",
  "url": "https://www.sec.gov/Archives/edgar/data/0001045810/000104581026000088/q3fy27cfocommentary.htm", "cost": "free",
  "how": "NVIDIA files its CFO commentary as an HTML exhibit to the results 8-K (same filing as q3fy27pr.htm), next to the PDF on its IR host.",
  "terms_ok": True,
  "plug_in": "Read it through EDGAR, not NVIDIA's site. bigtech.check_filings() already opens the 2.02 8-K, but earnings._text() reads only ONE exhibit: the first name matching ex99/exhibit99, else the biggest .htm. NVIDIA's names (q3fy27pr.htm, q3fy27cfocommentary.htm) match neither pattern, so only the biggest file is read and the commentary is probably skipped. Fix (code session): in bigtech, read every non-primary .htm exhibit of a 2.02 filing (cap 3) and run power_sentences() on each.",
  "status": "proposed", "found_at": NOW,
  "note": "NVIDIA's website terms (nvidia.com legal-info, published 2026-09-09) bar 'any robot, spider, scraper, crawler...' per a fetch summary, not checked word for word. Either way the SEC copy avoids the question."},
 {"for": FOR, "need": "Tesla (TSLA) quarterly update deck and call", "source": "Tesla investor relations + SEC EDGAR",
  "url": "https://assets-ir.tesla.com/tesla-contents/IR/TSLA-Q3-2026-Update.pdf", "cost": "free",
  "how": "No transcript and no prepared remarks. Tesla posts a PDF update deck (assets-ir.tesla.com/tesla-contents/IR/TSLA-Q<n>-<YYYY>-Update.pdf, linked by Not a Tesla App and TeslaNorth on Oct 21 2026, before the call) and a live Q&A webcast at 4:30 PM CT / 5:30 PM ET, archived on ir.tesla.com. The results release itself only says 'Please visit https://ir.tesla.com to view the update'.",
  "terms_ok": None,
  "plug_in": "Nothing new to wire: Tesla files the update as exhibit 99.1 of its 8-K (Q3 2026: tsla-20261021.htm with exhibit9914.htm, name matches the ex99 pattern), so bigtech.check_filings() already reads it from EDGAR. The PDF on assets-ir.tesla.com is the same deck; use it only after the PDF fix.",
  "status": "proposed", "found_at": NOW},
 {"for": FOR, "need": "Terms of the big buyers' IR sites (update of the Nov 30 entries, which had terms_ok null)", "source": "each company's own terms pages",
  "url": "https://www.microsoft.com/legal/terms-of-use", "cost": "free",
  "how": "Microsoft (terms of use, updated 2022-02-07): 'the Services are for your personal and non-commercial use'; Documents such as press releases may be used 'for informational and non-commercial or personal use'; no robots or scraping clause outside the AI services. -> terms_ok true for reading the transcript page once per quarter for our own paper desk; never republish it. "
         "Alphabet/Google (Google Terms of Service, the 2024-05-22 version found by search): forbids 'using automated means to access content from any of our services in violation of the machine-readable instructions on our web pages' -> allowed where robots.txt allows; the bot should check robots.txt on blog.google and s206.q4cdn.com before its first read. "
         "NVIDIA: terms bar robots and scrapers (fetch summary, unverified) -> use the SEC copy of the CFO commentary (separate entry). "
         "Meta: investor.atmeta.com/Legal-Notices has no legal text (only navigation, '© Meta 2025'); its 'Terms' link goes to meta.com/help. Not settled, terms_ok stays null. "
         "SpaceX: no terms of use on its IR site (Nov 30). Tesla, Amazon, Oracle: no transcript, nothing to read.",
  "terms_ok": None,
  "plug_in": "Per company: MSFT true; GOOGL true if robots.txt allows; NVDA via SEC only; META and SPCX unsettled (one read per quarter with the identified User-Agent at most, never republish); TSLA/AMZN/ORCL nothing to read beyond the 8-K. The bot fetches no page today without checking robots.txt (no robots check in ratekeeper.py or contact.py): suggest ratekeeper honour robots.txt for non-SEC hosts.",
  "status": "proposed", "found_at": NOW,
  "sources": ["https://www.microsoft.com/legal/terms-of-use", "https://policies.google.com/terms/archive/20240522?gl=au",
              "https://www.nvidia.com/en-us/about-nvidia/legal-info/", "https://investor.atmeta.com/Legal-Notices/default.aspx"]},
]
added_s = 0
for e in new_src:
    if (e["for"], e["need"]) not in have:
        src.append(e); added_s += 1
json.dump(src, open(P_SRC, "w"), indent=1)

cal = json.load(open(P_CAL))
for e in cal:
    if e.get("for") == FOR and e.get("ticker") == "NVDA" and e.get("date") == "2026-11-17":
        e["cfo_commentary_sec"] = "https://www.sec.gov/Archives/edgar/data/0001045810/000104581026000088/q3fy27cfocommentary.htm"
        e["note2"] = ("Dec 2: the same CFO commentary is on EDGAR as HTML (cfo_commentary_sec). Not put in transcript_url on purpose: "
                      "check_transcripts() would post a 2-week-old call as fresh news. From the Feb 2027 call on, the SEC HTML can go in transcript_url.")
keys = {(e.get("date"), e.get("ticker")) for e in cal if e.get("for") == FOR}
added_c = 0
if ("2026-10-21", "TSLA") not in keys:
    cal.append({"date": "2026-10-21", "ticker": "TSLA", "what": "Tesla Q3 2026 results (update deck) and Q&A webcast 5:30 PM ET",
                "source": "https://investingnews.com/tesla-releases-third-quarter-2026-financial-results/",
                "sec_8k": "https://www.sec.gov/Archives/edgar/data/0001318605/000162828026066738/tsla-20261021.htm",
                "transcript_url": None, "update_pdf": "https://assets-ir.tesla.com/tesla-contents/IR/TSLA-Q3-2026-Update.pdf",
                "note": "Tesla posts no transcript, only the update deck (also its 8-K exhibit 99.1, which bigtech already reads) and a webcast archived on ir.tesla.com. Release (Business Wire copy) dated Oct 21 2026; Q&A webcast 4:30 PM CT.",
                "for": FOR, "tickers": ["CEG", "VST", "TLN"], "players": ["TSLA"], "confirmed": True, "kind": "results day", "found_at": NOW})
    added_c += 1
json.dump(cal, open(P_CAL, "w"), indent=1)
print("sources +", added_s, "calendar +", added_c)
