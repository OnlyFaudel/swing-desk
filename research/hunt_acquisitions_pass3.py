"""Hunter, thin_card-d20661c549 (acquisitions), pass 3: UEC's own deals and Denison's 2022 bids for UEX.
Before this pass the Hunter had 0 UEC rows on this card, and the bot's own files hold one UEC acquisition row since 2016
(2018-05-04, an 8-K filed at a closing). Dates are the first session the deal was public; session checks used the repo's
official 15-min bars (data/candles15). No returns are typed: the VM computes them."""
import json, os
P = os.path.join(os.path.dirname(__file__), "hunt", "events.json")
FOR, CARD, FOUND = "thin_card-d20661c549", "acquisition", "2026-12-04 03:25"
rows = [
 ("UEC", "2017-05-09", "Uranium Energy Corp to acquire the fully licensed Reno Creek ISR project (Wyoming) from Pacific Road funds for 14.0M shares + 11.0M warrants",
  "https://www.sec.gov/Archives/edgar/data/0001334933/000118374017000082/ex99-1.htm", "UEC news release (SEC 8-K Ex.99.1)",
  "2017-05-09 (dateline; time not printed)",
  "Paid in shares (14.0M, about 9% of UEC) and 11.0M warrants at $2.30, plus a 0.5% net profits interest capped at $2.5M. "
  "Session not confirmed: 15-min bars show an ordinary open on May 9 and the day's heaviest bar at 15:45, so the release may have come during the day. "
  "VM: read the EDGAR acceptance time of accession 0001183740-17-000082. Expected close about Jul 31 2017."),
 ("UEC", "2017-11-02", "Uranium Energy Corp to acquire the North Reno Creek project from Energy Fuels' Uranerz for $2.94M cash + $2.45M in shares",
  "https://www.sec.gov/Archives/edgar/data/0001334933/000127956917002110/tv478787_ex99-1.htm", "UEC news release (SEC 8-K Ex.99.1)",
  "2017-11-02 (dateline; time not printed)",
  "Tiny deal (about $5.4M): a weak example. Seller is Uranerz Energy, a subsidiary of Energy Fuels (UUUU), so it is also a small asset sale for UUUU. "
  "15-min bars show no break on Nov 2; UEC's heavy volume was the day before the dateline (Nov 1), cause not checked. The bot's 2018-05-04 UEC row is this deal's closing 8-K."),
 ("UEC", "2021-11-09", "Uranium Energy Corp to acquire Uranium One Americas (Rosatom's US ISR assets) for $112M cash + replacement of $19M reclamation bonding",
  "https://www.sec.gov/Archives/edgar/data/1334933/000110465921135996/tm2132375d1_ex99-1.htm", "UEC news release (SEC 8-K Ex.99.1)",
  "2021-11-09 (dateline; time not printed), before the open per the bars",
  "All cash from the balance sheet, no financing with it. 15-min bars: UEC gapped up at the Nov 9 open and the 09:30 bar was the day's heaviest (2.1M shares), so the release was out before the open (medium-high confidence). "
  "UEC had already risen sharply the session before (Nov 8), cause not checked. WNN same day: https://world-nuclear-news.org/Articles/UEC-to-buy-Uranium-One-US-uranium-assets. Closed 2021-12-17."),
 ("UEC", "2022-06-13", "Uranium Energy Corp to acquire UEX Corporation in an all-share deal (0.0831 UEC share per UEX share, about C$0.43, ~50% premium)",
  "https://sec.gov/Archives/edgar/data/1334933/000143774922014884/ex_386486.htm", "UEC/UEX news release (SEC 8-K Ex.99.1); StreetInsider copy timestamped",
  "2022-06-13 06:32 EDT (StreetInsider copy), before the open",
  "All-share deal (UEX holders to own 13.7%), so dilutive. Confounded day: the market and the uranium names checked (CCJ, DNN, URA) all fell hard on Jun 13 2022, so read UEC against its peers, not alone. "
  "Copy with the time: https://www.streetinsider.com/Corporate+News/Uranium+Energy+%28UEC%29+to+Acquire+UEX+Corporation/20204786.html. "
  "Later steps (not separate rows): Denison's rival bids (see the DNN rows 2022-07-29 and 2022-08-09), UEC's amended agreement dated Aug 5 2022 (Financial Post says UEC countered Aug 8; final ratio 0.090), "
  "UEX holders voted for UEC Aug 15, court approval Aug 18, completion announced Aug 22 2022 (https://ca.finance.yahoo.com/news/texass-uranium-energy-wins-bidding-202020972.html)."),
 ("UEC", "2022-10-12", "Uranium Energy Corp to acquire the Roughrider uranium project (Athabasca Basin) from Rio Tinto for $150M: $80M cash + 17.8M shares",
  "https://www.sec.gov/Archives/edgar/data/1334933/000143774922024025/ex_431062.htm", "UEC news release (SEC 8-K Ex.99.1)",
  "2022-10-12 (dateline; time not printed), before the open per the bars; Kitco's story ran 12:17 EDT",
  "$70M of the price paid in 17,805,815 shares at $3.93. 15-min bars: the Oct 12 09:30 bar was the day's heaviest (1.9M shares vs 0.8M the day before), so the release was out before the open (medium confidence). "
  "Same session as Cameco's Westinghouse announcement and bought deal (CCJ row 2022-10-12), so the sector tape that day is confounded. "
  "Kitco: https://www.kitco.com/news/article/2022-10-12/uranium-energy-acquire-roughrider-uranium-project-rio-tinto-150-million. Closing expected before month end."),
 ("UEC", "2024-09-23", "Uranium Energy Corp to acquire Rio Tinto's Sweetwater plant and Wyoming uranium assets (~175M lb historic resources) for $175M cash",
  "https://www.prnewswire.com/news-releases/uranium-energy-corp-expands-us-production-capacity-with-acquisition-of-rio-tintos-sweetwater-plant-and-wyoming-uranium-assets-302255092.html",
  "UEC news release (PR Newswire)", "2024-09-23 06:00 EDT (PR Newswire page metadata), before the open",
  "All cash from available liquidity, no financing with it. Kitco the same afternoon (16:03 EDT) reported the stock up on the day: "
  "https://www.kitco.com/news/article/2024-09-23/uranium-energy-trades-after-announcing-175-million-purchase-rio-tintos. Closed 2024-12-06."),
 ("DNN", "2022-07-29", "Denison confirms an unsolicited, non-binding proposal to acquire UEX Corporation, topping UEC's agreed deal (terms not disclosed; offer dated Jul 22)",
  "https://www.sec.gov/Archives/edgar/data/1063259/000165495422010247/a220728dmlresponsenrvfina.htm", "Denison news release (SEC 6-K Ex.99.1)",
  "2022-07-29 (dateline; time not printed). Denison's release answers a UEC release dated Jul 28 whose time is not known",
  "A BID THAT FAILED: Denison never signed a deal (its offer expired Aug 8 after UEC matched; UEX holders voted for UEC on Aug 15). Keep it apart from completed deals if the card splits. "
  "Session: UEX's board called the offer a Superior Proposal and told UEC on Jul 28; UEC disclosed that the same day. 15-min bars show no break in DNN on Jul 28 and a heavy, lower open on Jul 29 "
  "(1.4M shares in the first bar; day volume about double), so Jul 29 is the first session (medium confidence). "
  "Kitco, Jul 29 15:51 EDT: https://www.kitco.com/news/article/2022-07-29/uranium-firm-uex-receives-superior-acquisition-proposal-denison-mines."),
 ("DNN", "2022-08-09", "Denison delivers a further proposal for UEX: 0.32 Denison share per UEX share ($0.51 as printed, 7% above UEC's amended offer)",
  "https://denisonmines.com/news/denison-delivers-further-acquisition-proposal-to-u-122771/", "Denison news release (CNW)",
  "2022-08-09 (dateline; time not printed), out before 08:54 EDT, when UEC's reply went on the wire: before the open",
  "A BID THAT FAILED (see the 2022-07-29 row): all-share, so dilutive for Denison. First day the terms were public. "
  "Denison's Aug 8 release said its Jul 22 offer had expired after UEC's amended agreement of Aug 5: https://denisonmines.com/news/denison-announces-expiry-of-offer-to-acquire-uex-122769/. "
  "UEC's reply: https://newswire.ca/news-releases/uranium-energy-corp-announces-receipt-of-new-denison-proposal-to-acquire-uex-corporation-838032644.html. "
  "UEX called it superior on Aug 10 (https://www.kitco.com/news/article/2022-08-10/uex-announces-superior-bid); UEC's final ratio was 0.090 and UEX holders voted for UEC on Aug 15."),
]
ev = json.load(open(P))
have = {(e["ticker"], e["date"], e["card"]) for e in ev}
added = 0
for t, d, title, url, src, pub, note in rows:
    if (t, d, CARD) in have:
        continue
    ev.append({"for": FOR, "card": CARD, "ticker": t, "date": d, "title": title, "url": url, "source": src,
               "published": pub, "found_at": FOUND, "note": note})
    added += 1
json.dump(ev, open(P, "w"), indent=1)
print("added", added, "total", len(ev))
