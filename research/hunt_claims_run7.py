"""Hunter, req-claims-log run 7 (2026-12-03 07:15 ET): two claims, one already settled. Re-runnable (skips rows already
present by who+when+said prefix)."""
import json
import os

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hunt", "claims.json")
FOUND = "2026-12-03 07:15"

NEW = [
    {"for": "req-claims-log", "who": "Guy Keller (Tribeca Investment Partners)", "when": "2026-01-30", "ticker": None,
     "said": "US$100/lb is the new floor for spot uranium and should hold for the next 12 months (spot had just passed "
             "US$101).",
     "direction": "up", "kind": "forecast", "due": "2027-01-30",
     "source": "Investing News Network, 'Spot Uranium Passes US$100, Extends Year-Long Rally' (Giann Liguid), "
               "republished on Nasdaq Jan 30 2026 11:41 ET",
     "url": "https://www.nasdaq.com/articles/spot-uranium-passes-us-100-extends-year-long-rally",
     "outcome": False,
     "outcome_source": "Settled early: the floor broke before the due date. Sprott Uranium Report 'Record Term Prices "
                       "Mark a New Phase for Uranium' (Jacob White, Sep 24 2026) gives spot US$89.54/lb at Aug 31 "
                       "2026. https://sprott.com/uranium-watch/record-term-prices-mark-a-new-phase-for-uranium/ ; "
                       "TradeTech spot $84.85 at Jun 30 2026 and $90.02 on Nov 20 2026 (Discovery Alert Nov 29, "
                       "secondary, already cited in the Ciampaglia rows).",
     "note": "His words: 'US$100 a pound is a new floor which should hold for the next 12 months'. Outside the 8-week "
             "window; logged because Tribeca is a confirmed player and the call is already decided, so it counts in "
             "his record. 'when' is the article's publication day (the interview may be a day or two earlier). The "
             "same article quotes Cameco's Grant Isaac (demand forecasts 'understating demand', no horizon) and "
             "Argonaut's David Franklyn (not a listed player); neither logged.",
     "found_at": FOUND},
    {"for": "req-claims-log", "who": "Sprott Asset Management (Jacob White)", "when": "2025-12-15", "ticker": None,
     "said": "With policy uncertainty fading for utilities, an improvement in long-term contracting volumes will drive "
             "uranium in 2026.",
     "direction": "up", "kind": "forecast", "due": "2026-12-31",
     "source": "Sprott Uranium Report 'Uranium's Tale of Two Markets' (Dec 15 2025)",
     "url": "https://sprott.com/uranium-watch/sprott-uranium-report-uranium-s-tale-of-two-markets/",
     "outcome": None, "outcome_source": None,
     "note": "His words: 'we believe an improvement in long-term contracting volumes will drive 2026'. Outside the "
             "8-week window; logged because it comes due this month, like the other year-end contracting calls. "
             "Grade: true if UxC's full-year 2026 term volume is above 2025's (116M lb per UxC, as quoted in SPUT's "
             "Q3 2026 investor deck). Interim: about 80.4M lb by late October 2026 (Yellow Cake's Oct CEO's View, "
             "citing UxC), so Nov-Dec need about 36M lb more; TD Cowen says Nov-Dec have brought 26-30M lb in a "
             "single month before. Same piece: 'The uranium spot price appears well-supported at current levels, "
             "with potential for a catch-up trade in 2026' (hedged, not logged).",
     "found_at": FOUND},
]


def main():
    rows = json.load(open(PATH))
    have = {(r.get("who"), r.get("when"), (r.get("said") or "")[:40]) for r in rows}
    added = 0
    for r in NEW:
        k = (r["who"], r["when"], r["said"][:40])
        if k not in have:
            rows.append(r)
            added += 1
    with open(PATH, "w") as f:
        json.dump(rows, f, indent=1)
        f.write("\n")
    print("added", added, "rows; total", len(rows))


if __name__ == "__main__":
    main()
