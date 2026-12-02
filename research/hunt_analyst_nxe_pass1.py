"""Hunter 2026-12-02 ~11:50 ET: analyst_rating card, NXE (thin: 1 example). Appends dated NexGen rating actions
(initiations, upgrades, downgrades) from 2021-2026 to research/hunt/events.json, each dated by first-public session.
Re-runnable: skips (card, ticker, date) rows already present. No prices typed; the VM computes moves."""
import json, os
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hunt", "events.json")
FOR, CARD, FOUND = "thin_card-analyst_rating", "analyst_rating", "2026-12-02 11:50"
ROWS = [
 ("2021-06-23", "RBC Capital Markets (Andrew Wong) downgrades NexGen to Sector Perform from Outperform, US$6 target; says social media is pushing uranium equities ahead of fundamentals",
  "https://ca.marketscreener.com/quote/stock/NEXGEN-ENERGY-LTD-13057202/news/NexGen-Energy-Downgraded-at-RBC-Analyst-Says-Social-Media-Pushing-Uranium-Equites-Ahead-of-Fundam-35680506/",
  "MarketScreener (Dow Jones/MT Newswires copy); also StreetInsider 18590287 and Quantisnow ratings table 'Jun 23 ... Downgrade Sector Perform'",
  "2021-06-23 08:10 ET", "high: before the open. kind=downgrade"),
 ("2022-04-11", "RBC Capital Markets upgrades NexGen to Outperform from Sector Perform",
  "https://quantisnow.com/insight/nexgen-energy-upgraded-by-rbc-capital-mkts-2703340",
  "Quantisnow (Briefing.com feed)", "2022-04-11 09:01 ET", "high: before the open. kind=upgrade"),
 ("2024-04-01", "Scotiabank (Orest Wowkodaw) initiates NexGen at Sector Outperform, C$13.50 target",
  "https://www.tipranks.com/news/the-fly/nexgen-energy-initiated-with-an-outperform-at-scotiabank",
  "The Fly via TipRanks; Quantisnow ratings table 'Apr 1 Scotiabank Initiate'", "2024-04-01 ~07:00 ET (The Fly stamp 11:00 UTC)",
  "high: before the open. kind=new_coverage"),
 ("2024-09-04", "National Bank Financial (Mohamed Sidibe) initiates NexGen at Outperform, C$11 target",
  "https://arc-dev.theglobeandmail.com/investing/markets/inside-the-market/article-wednesdays-analyst-upgrades-and-downgrades-for-september-4",
  "Globe and Mail 'Wednesday's analyst upgrades and downgrades for September 4' (report 'released Wednesday'); The Fly via TipRanks stamped 2024-09-03 20:55 UTC",
  "2024-09-04 before the open (The Fly item 2024-09-03 16:55 ET, after the close)",
  "medium: either way the first session is Sep 4 2024. kind=new_coverage. Globe URL is its arc-dev mirror"),
 ("2025-03-12", "Stifel (Ralph Profiti) initiates NexGen at Buy, C$16 target",
  "https://ng.investing.com/news/analyst-ratings/stifel-analysts-initiate-nexgen-energy-with-a-buy-rating-93CH-1809999",
  "Investing.com ('Published Mar 12, 2025, 06:30', zone not printed); The Fly via TipRanks stamped 11:36 UTC", "2025-03-12 06:30-07:36 ET",
  "high: before the open. kind=new_coverage"),
 ("2025-06-10", "Desjardins (Bryce Adams) initiates NexGen at Buy, C$13.50 target",
  "https://allmind.ai/news/723235277392d188725c5a12b1e7e1614d238fb2fd4cf00519ead1379ad45618",
  "allmind.ai (undated) for rating and target; Quantisnow ratings table 'Jun 10 Desjardins Initiate Buy' (year by table order); MarketBeat says Desjardins' estimates note was issued Monday June 9",
  "2025-06-10 (time not printed)",
  "medium: the report may be dated Jun 9 (Monday) and public that evening; Jun 10 is the first session either way unless it was out before Jun 9's close. kind=new_coverage"),
 ("2026-03-05", "UBS (George Eadie) initiates NexGen at Buy, C$20 target",
  "https://quantisnow.com/insight/ubs-initiated-coverage-on-nexgen-energy-6431690",
  "Quantisnow ('Mar 5, 2026 08:32:16 ET'); MarketBeat ('research note issued to investors on Thursday'); goldesel.de for the C$20 target",
  "2026-03-05 08:32 ET", "high: before the open. kind=new_coverage. MISSING from memory/analyst_actions.json (its Benzinga feed starts Jun 2026)"),
]
ev = json.load(open(P))
have = {(e.get("card"), e.get("ticker"), e.get("date")) for e in ev}
added = 0
for d, title, url, src, pub, note in ROWS:
    if (CARD, "NXE", d) in have:
        continue
    ev.append({"for": FOR, "card": CARD, "ticker": "NXE", "date": d, "title": title, "url": url, "source": src,
               "published": pub, "found_at": FOUND, "note": note})
    added += 1
json.dump(ev, open(P, "w"), indent=1)
print("added", added)
