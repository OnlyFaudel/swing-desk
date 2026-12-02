"""Hunter, req-claims-log run 3 (2026-12-02): add new claims, one grade, interim notes, two new players.
Re-runnable: skips claims already present (same who+when+said) and players already present (same name)."""
import json
NOW = "2026-12-02 05:55"
F = "research/hunt/claims.json"
c = json.load(open(F))
have = {(x["who"], x["when"], x["said"]) for x in c}
new = [
 {"for": "req-claims-log", "who": "Yellow Cake plc (CEO Andre Liebenberg)", "when": "2026-07-27", "ticker": None,
  "said": "Utility term contracting will increase during the rest of 2026, with firmer uranium prices as future supply gets tighter.",
  "direction": "up", "kind": "forecast", "due": "2026-12-31",
  "source": "Yellow Cake quarterly operating update (27 Jul 2026), via Alliance News / AJ Bell",
  "url": "https://www.ajbell.co.uk/news/articles/yellow-cake-market-outlook-cautiously-positive-demand-grows",
  "outcome": None, "outcome_source": None,
  "note": "Older than the 8-week window; logged because it comes due Dec 31. Wording is Alliance News's paraphrase ('expects uranium term contracting to increase during the rest of 2026'; 'increasingly constrained future supply' quoted); the LSE copy of the RNS could not be read. Liebenberg: 'demand growth is outpacing mine development timelines'. Baselines at Jun 30: spot $84.85, long-term $94.00. Grade with UxC's full-year 2026 term volume vs its H1 pace and the Dec 31 long-term price. Yellow Cake's Oct 27 update outlook was still not readable (LSE gate; Investegate AI summary only).",
  "found_at": NOW},
 {"for": "req-claims-log", "who": "Kazatomprom / Kazakhstan government (Deputy PM Serik Zhumangarin; Atomic Energy Agency chair Almassadam Satkaliyev)", "when": "2026-11-03", "ticker": None,
  "said": "Kazakhstan will set up a state strategic uranium reserve by the end of 2027 (target at least 150,000 t by 2050), partly as deposits left in the ground; Kazatomprom is working on it.",
  "direction": "up", "kind": "statement", "due": "2027-12-31",
  "source": "Kazakhstan Today (government meeting, Nov 3 2026 10:31 Almaty); Times of Central Asia Nov 4; Mining.com.au Nov 6 and Nov 25; Kursiv Nov 16",
  "url": "https://www.kt.kz/eng/government/kazakhstan_to_create_strategic_uranium_reserve_for_its_1378003564.html",
  "outcome": None, "outcome_source": None,
  "note": "A government plan, not a Kazatomprom forecast; Kazatomprom (confirmed player) is the one executing it (Mining.com.au Nov 6: 'working on' it). Mining.com.au Nov 25 says Tokayev backed it in late October 2026 (no exact date found); Satkaliyev spoke Nov 2. The reserve may mix deposits left in the ground, natural-uranium stocks and finished fuel; the split and the financing are not set ('The proposal does not involve placing the entire amount in a physical stockpile'). Only the stock and fuel parts would take mined pounds off the market (Benchmark's Tony Alderson: setting aside deposits 'costs the market nothing today'). Satkaliyev (Kursiv Nov 16): some deposits 'will be mothballed and reserved for future generations'. Grade true if a decree or law creating the reserve is adopted by Dec 31 2027; note separately whether any part is a physical stockpile from Kazatomprom output (that is what would matter for CCJ, NXE, DNN, UEC, UUUU).",
  "found_at": NOW},
 {"for": "req-claims-log", "who": "Scott Melbye (EVP, Uranium Energy Corp; CEO, Uranium Royalty Corp)", "when": "2026-11-04", "ticker": "UEC",
  "said": "There is no chance the U.S. ban on Russian uranium is waived once it takes full effect in 2028; the uranium supply deficit does not depend on data-center demand.",
  "direction": "up", "kind": "forecast", "due": "2028-01-31",
  "source": "Kitco News video interview, New Orleans Investment Conference (Nov 4 2026, 8:00 AM)",
  "url": "https://www.kitco.com/news/video/2026-11-04/uranium-stocks-fell-with-ai-but-uranium-doesn-t-need-ai-scott-melbye",
  "outcome": None, "outcome_source": None,
  "note": "Player added this run (research/hunt/players.json, kind insider); counts once the bot confirms it. Not neutral: he is a UEC officer (open-market buyer of UEC stock, see events.json). Grade true if DOE's waiver authority under the Prohibiting Russian Uranium Imports Act ends on schedule (no new waivers or extension of waivers past Jan 1 2028). Kitco paraphrase, not a transcript. Other lines (no horizon): '1.7 billion pound deficit over the next 20 years'; US defense planners want '4 million pounds a year of American-origin uranium starting in 2030'.",
  "found_at": NOW},
 {"for": "req-claims-log", "who": "Sprott Asset Management (Kenny Zhu)", "when": "2026-11-09", "ticker": None,
  "said": "October's sell-off in uranium and critical-materials miners did not materially change the sector's long-term investment thesis.",
  "direction": "up", "kind": "statement", "due": None,
  "source": "Sprott 'Critical Materials & Mining Monthly: October 2026'",
  "url": "https://sprott.com/uranium-watch/",
  "outcome": None, "outcome_source": None,
  "note": "No horizon, so not gradable on a date; same view as Paul Wong's Oct 28 'liquidity shock' piece. Sprott's uranium hub had nothing newer than a Nov 17 podcast (guest Ben Finegold, not a listed player) when read on Dec 2. URL is the Uranium Watch hub where the piece is listed with its date.",
  "found_at": NOW},
]
added = 0
for x in new:
    if (x["who"], x["when"], x["said"]) not in have:
        c.append(x); added += 1
for x in c:
    if x["who"] == "Sprott Asset Management (Jacob White)" and x["when"] == "2026-08-18" and x["outcome"] is None:
        x["outcome"] = True
        x["outcome_source"] = ("TD Cowen on UxC data, relayed by Unbiased Headlines (Oct 1 2026): 2026 term volume 'just over 38 million pounds' "
            "and 'down roughly 15% year-over-year as of late August', then 42.2M lb by Sep 15, 'about 3% below last year's pace' "
            "(about 4M lb in two weeks; the gap to 2025 closed from -15% to -3%). Cameco Q3 call Oct 30 (mining.com): 'building momentum "
            "in long-term contracting'. https://unbiasedheadlines.com/article/uranium-hits-all-time-high-of-96-a-pound-while-cameco-and-nuclear-stocks-keep-falling ; "
            "https://www.mining.com/cameco-reports-q3-uranium-contracting-gains-touts-scooping-russian-market-share/")
        x["note"] += (" GRADED 2026-12-02: true, on early-September data (Sep 1-15) from a secondary source; no full-month UxC figure was found. "
            "Momentum improved but the year was still behind 2025 and below replacement (Cameco's Isaac: utilities 'continuing to purchase below replacement requirements').")
    if x["who"] == "Sprott Asset Management (Jacob White)" and x["when"] == "2026-09-24" and "Interim 2026-12-02" not in x["note"]:
        x["note"] += (" Interim 2026-12-02: 42.2M lb by Sep 15 (TD Cowen/UxC via Unbiased Headlines Oct 1); Cameco's own book grew from 45M lb (July) to 50M lb added since January by early October, with ~27M lb more in 'advanced' talks (mining.com, Q3 call Oct 30). "
            "Historical note from the same TD Cowen piece: November and December have brought 26-30M lb in a single month.")
json.dump(c, open(F, "w"), indent=1)
print("claims added", added, "total", len(c))

P = "research/hunt/players.json"
p = json.load(open(P))
names = {x["name"] for x in p}
newp = [
 {"for": "req-claims-log", "name": "Scott Melbye", "kind": "insider",
  "role": "Executive Vice President of Uranium Energy Corp and CEO of Uranium Royalty Corp; long-time uranium marketer, frequent conference speaker",
  "tickers": ["UEC"], "makes_money_from": "salary and UEC/URC stock (he buys UEC shares in the open market)",
  "forced_moves": "none fixed; speaks at the New Orleans Investment Conference (early Nov) and similar events",
  "publishes": [{"where": "Kitco News interviews", "url": "https://www.kitco.com/news/video/2026-11-04/uranium-stocks-fell-with-ai-but-uranium-doesn-t-need-ai-scott-melbye", "rss": None}],
  "sources": ["https://www.kitco.com/news/video/2026-11-04/uranium-stocks-fell-with-ai-but-uranium-doesn-t-need-ai-scott-melbye",
              "https://www.kitco.com/news/article/2026-03-06/exploration-reality-melbye-sees-epic-multi-year-uranium-cycle-us-decouples"],
  "confirmed": True, "note": "Public corporate role confirmed by Kitco (Nov 4 2026). His claims are talking his own book (UEC, URC).", "found_at": NOW},
 {"for": "req-claims-log", "name": "Kazakhstan Agency for Atomic Energy (chair Almassadam Satkaliyev)", "kind": "regulator",
  "role": "Kazakhstan's state nuclear agency: nuclear power plants, uranium policy and the planned strategic uranium reserve",
  "tickers": ["CCJ", "NXE", "DNN", "UEC", "UUUU"], "makes_money_from": "state budget",
  "forced_moves": "government deadline: strategic uranium reserve set up by end-2027 (target at least 150,000 t by 2050)",
  "publishes": [{"where": "statements reported by Kazakh press (Kursiv, Kazakhstan Today, Times of Central Asia)", "url": "https://kz.kursiv.media/en/2026-11-16/engk-yeri-kazakhstan-to-mothball-uranium-deposits-for-future-nuclear-plants/", "rss": None}],
  "sources": ["https://kz.kursiv.media/en/2026-11-16/engk-yeri-kazakhstan-to-mothball-uranium-deposits-for-future-nuclear-plants/",
              "https://timesca.com/kazakhstan-uranium-reserve-planned-2027/"],
  "confirmed": True, "note": "Public institution; chair named in Kursiv (Nov 16 2026) and Times of Central Asia (Nov 4 2026). Its reserve plan decides how many Kazakh pounds reach the market after 2027.", "found_at": NOW},
]
pa = 0
for x in newp:
    if x["name"] not in names:
        p.append(x); pa += 1
json.dump(p, open(P, "w"), indent=1)
print("players added", pa, "total", len(p))
