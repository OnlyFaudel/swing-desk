"""Hunter, thin_card-d20661c549 (acquisitions), pass 2: append more announcement-day examples to research/hunt/events.json.
Dates are the first session the deal was public (after-close or weekend releases count from the next session).
Session checks used the repo's official 15-min bars (data/candles15)."""
import json, os
P = os.path.join(os.path.dirname(__file__), "hunt", "events.json")
FOR, CARD, FOUND = "thin_card-d20661c549", "acquisition", "2026-12-01 13:35"
rows = [
 ("BWXT", "2024-11-05", "BWXT signs purchase agreement to acquire L3Harris' Aerojet Ordnance Tennessee (A.O.T.) for ~$100M",
  "https://www.businesswire.com/news/home/20241104665047/en/BWXT-to-acquire-L3Harris%E2%80%99-A.O.T.-business-to-expand-special-materials-portfolio",
  "BWXT/L3Harris news release (Business Wire)",
  "2024-11-04 with the Q3 results release, 16:10 ET (after the close), first session Nov 5",
  "Announced in the same after-close release as BWXT's Q3 2024 results (https://markets.financialcontent.com/talkmarkets/article/bizwire-2024-11-4-bwx-technologies-reports-third-quarter-2024-results "
  "says 'the A.O.T. acquisition we announced today'), so the reaction is confounded with earnings. L3Harris copy: https://l3harris.com/newsroom/press-release/2024/11/bwxt-acquire-l3harris-aot-business-expand-special-materials. Closed 2025-01-03."),
 ("BWXT", "2026-04-20", "BWXT signs definitive agreement to acquire Precision Components Group (PCC and DC Fabricators; ~$125M 2025 revenue; price not disclosed)",
  "https://www.bwxt.com/bwxt-bolsters-american-nuclear-manufacturing-capability-with-strategic-acquisition/", "BWXT news release",
  "2026-04-20 about 07:43 ET (page metadata 11:43 UTC; time not printed), before the open",
  "NEI Magazine follow-up 2026-04-27: https://www.neimagazine.com/news/bwxt-expands-heavy-manufacturing-footprint/. Close expected H2 2026."),
 ("CEG", "2026-09-10", "Constellation agrees to acquire Rhode Island State Energy Center (RISEC, 609 MW gas) from Shell for $715M",
  "https://www.constellationenergy.com/news/2026/09/constellation-to-acquire-rhode-island-state-energy-center-from-shell.html",
  "Constellation news release (Business Wire)",
  "2026-09-10 15:10 EDT (Business Wire copy on financialcontent and Finviz), during the session",
  "Intraday release 20 minutes before the close: the day-0 move is mostly pre-news; read r1 as the first full reaction. "
  "Copies: https://www.financialcontent.com/article/bizwire-2026-9-10-constellation-to-acquire-rhode-island-state-energy-center-risec-from-shell, "
  "https://finviz.com/news/390976/constellation-to-acquire-rhode-island-state-energy-center-risec-from-shell; Utility Dive (Sep 14) confirms announced Thu Sep 10. Small for CEG."),
 ("CEG", "2026-05-14", "Constellation and Pine Creek RNG sign equity purchase agreement: minority stake in five RNG facilities (price not disclosed)",
  "https://investors.constellationenergy.com/news-releases/news-release-details/constellation-and-pine-creek-rng-announce-equity-purchase",
  "Constellation news release", "2026-05-14 09:00 EDT (printed), before the open",
  "Minority equity stake, undisclosed price: a weak example; keep it out of any per-stock average if the card weights by deal size."),
 ("DNN", "2018-09-04", "Denison agrees to buy Cameco's ~24% of the Wheeler River JV for 24.6M Denison shares (~C$16M)",
  "https://www.sec.gov/Archives/edgar/data/0001063259/000165495418009893/dmcannouncement2018-0904.htm", "Denison news release (SEC 6-K Ex.99.1)",
  "2018-09-04 (time not printed)",
  "WNN report 2018-09-05: https://wnn.world-nuclear.org/articles/denison-to-increase-wheeler-river-ownership. Official 15-min bars show no break at the Sep 4 open "
  "(first bar 120k shares, ordinary), so the session is not confirmed; low-medium confidence on Sep 4 vs Sep 5. Paid in shares (dilutive)."),
 ("DNN", "2025-11-17", "Denison agrees with Skyharbour to acquire 20-70% interests in Russell Lake claims around Wheeler River for C$18M (up to C$61.5M with earn-ins)",
  "https://www.nasdaq.com/press-release/denison-announces-agreements-skyharbour-resources-increasing-denisons-strategic",
  "Denison news release (PRNewswire)", "2025-11-17, out by 07:56 EST (Canadian Press story time), before the open",
  "CP/BNN: https://www.bnnbloomberg.ca/business/2025/11/17/denison-mines-signs-jv-deal-with-skyharbour-resources-valued-at-up-to-615-million/. Small deal."),
]
ev = json.load(open(P))
have = {(e["ticker"], e["date"], e["card"]) for e in ev}
added = 0
for t, d, title, url, src, pub, note in rows:
    if (t, d, CARD) in have:
        continue
    ev.append({"for": FOR, "card": CARD, "ticker": t, "date": d, "title": title, "url": url, "source": src,
               "published": pub, "found_at": FOUND, "note": note or "announcement (definitive agreement), not closing"})
    added += 1
json.dump(ev, open(P, "w"), indent=1)
print("added", added, "total", len(ev))
