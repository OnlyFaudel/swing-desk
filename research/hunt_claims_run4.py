"""Hunter, req-claims-log run 4 (2026-12-02 23:10 ET): new claims from confirmed players (DOE, John Ciampaglia), interim notes.
Re-runnable: skips claims already present (same who+when+said) and notes already added (marker text)."""
import json
NOW = "2026-12-02 23:10"
F = "research/hunt/claims.json"
c = json.load(open(F))
have = {(x["who"], x["when"], x["said"]) for x in c}
new = [
 {"for": "req-claims-log", "who": "U.S. Department of Energy (Secretary Chris Wright)", "when": "2026-11-10", "ticker": None,
  "said": "DOE will name the states picked for its 'nuclear lifecycle innovation campuses' later this year or in early 2027.",
  "direction": "none", "kind": "forecast", "due": "2027-03-31",
  "source": "Louisiana Illuminator, 'Congress has to act first before nuclear campuses take shape, US Energy secretary says' (Wright's visit to Luling, LA, Tue Nov 10 2026)",
  "url": "https://lailluminator.com/2026/11/11/congress-nuclear/",
  "outcome": None, "outcome_source": None,
  "note": "The timing is the paper's paraphrase of Wright, not a direct quote. Finalists per the article: Idaho, Louisiana, Oklahoma, Tennessee, Utah (West Virginia withdrew); 26 states applied after DOE's January 2026 call. 'Early 2027' read as by Mar 31 2027. Grade true if DOE publicly names the campus states (or a first set) by then. Matters for OKLO, SMR, NNE, BWXT and LEU (campus sites would host reactors and fuel work), but Wright also said the plans need Congress to change the waste law first (next claim), so a named site is not a start date.",
  "found_at": NOW},
 {"for": "req-claims-log", "who": "U.S. Department of Energy (Secretary Chris Wright)", "when": "2026-11-10", "ticker": None,
  "said": "The nuclear campuses need an act of Congress (a second permanent waste site, not only Yucca Mountain) before they can move forward, and DOE expects no trouble getting bipartisan support for it.",
  "direction": "up", "kind": "statement", "due": None,
  "source": "Louisiana Illuminator, Nov 11 2026 (Wright in Luling, LA, Nov 10)",
  "url": "https://lailluminator.com/2026/11/11/congress-nuclear/",
  "outcome": None, "outcome_source": None,
  "note": "Quotes: 'We do need to have a statutory change to make it so it's not exclusively tied to Yucca Mountain'; 'we don't expect trouble getting that done'. No horizon, so not gradable on a date. The article notes no member of Congress has carried the bill yet and that control of both chambers changes on Jan 3 2027 (article's statement, unsourced). Watch for a Nuclear Waste Policy Act amendment in the new Congress; if one passes, grade this 'true' in a note.",
  "found_at": NOW},
 {"for": "req-claims-log", "who": "John Ciampaglia", "when": "2026-08-21", "ticker": None,
  "said": "Term contracting was 'extremely weak' (about 37M lb booked so far this year), but like last year it could accelerate toward year-end, making the second half increasingly important.",
  "direction": "up", "kind": "forecast", "due": "2026-12-31",
  "source": "Triangle Investor interview (recorded Aug 21 2026, posted Aug 22; write-up Aug 29)",
  "url": "https://triangle-investor.com/articles/uraniums-next-phase-tightening-market-could-push-prices-higher/",
  "outcome": None, "outcome_source": None,
  "note": "Older than the 8-week window; logged because it comes due Dec 31, like the other year-end contracting calls (Sprott's Jacob White Sep 24, Yellow Cake Jul 27). Hedged ('could'), so grade it as: true if UxC's full-year 2026 term volume shows clearly faster booking in Sep-Dec than in Jan-Aug (37-38M lb in about 8 months, i.e. about 4.6M lb a month). Interim: 42.2M lb by Sep 15 (TD Cowen on UxC data, see Jacob White's Aug 18 claim). Excludes India's two big deals (volumes not disclosed). Same interview: at about $88 spot, SPUT holders would not sell to a bidder at $100 or $120; 'at $150, some investors begin to consider the possibility' (not a forecast). Interview page itself has chapters only, no transcript: https://triangle-investor.com/interviews/uranium-market-critical-phase/",
  "found_at": NOW},
]
added = 0
for x in new:
    if (x["who"], x["when"], x["said"]) not in have:
        c.append(x); added += 1
MARK = "Interim 2026-12-02 (run 4):"
for x in c:
    if x["who"].startswith("Yellow Cake plc") and x["when"] == "2026-07-27" and MARK not in x["note"]:
        x["note"] += (" " + MARK + " price half looks on track so far: TradeTech long-term US$99/lb on Nov 17 (a nominal record; mid-term $95), "
            "spot $90.02 on Nov 20, vs $94.00 / $84.85 at Jun 30 (Discovery Alert Nov 29, citing TradeTech via FNArena: "
            "https://discoveryalert.com/analysis/uranium-market-outlook-term-price-november-2026/). The contracting half still needs UxC's full-year volume.")
    if x["who"] == "Sprott Asset Management (Jacob White)" and x["when"] == "2026-09-24" and MARK not in x["note"]:
        x["note"] += (" " + MARK + " KHNP (Korea) tendered for 13.2M lb U3O8 for 2028-2037 delivery with its price floor and ceiling removed "
            "(Discovery Alert Nov 29, secondary; one report says 15.6M lb). A large utility RFP in Q4 fits the seasonal pickup, but it is an RFP, not a booked contract.")
json.dump(c, open(F, "w"), indent=1)
print("claims added", added, "total", len(c))
