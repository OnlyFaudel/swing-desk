"""Hunter, share_offering card (filed under thin_card-27100a970e like the earlier offering rows), pass 4:
announcement days of older marketed raises the bot only knew by their 424B5 filing day (UEC Jan 2017 and Oct 2018,
UUUU Sep 2016), Denison's Mar 2020 overnight deal and NexGen's Aug 2023 convertible placement.
Dates are the first session the raise was public; sessions were settled with the repo's official 15-min bars
(data/candles15: opening gap and opening-bar volume against its 20-session median). No returns are typed: the VM computes them."""
import json, os
P = os.path.join(os.path.dirname(__file__), "hunt", "events.json")
FOR, CARD, FOUND = "thin_card-27100a970e", "share_offering", "2026-12-05 07:16"
rows = [
 ("UEC", "2017-01-17", "Uranium Energy Corp underwritten public offering of units at $1.50 (share + half a warrant at $2.00): announced at 'up to $10M' on Jan 13, raised to $26M (17,330,836 units) on Jan 17",
  "https://www.sec.gov/Archives/edgar/data/0001334933/000118374017000009/ex99-1.htm", "UEC news release (SEC 8-K Ex.99.1)",
  "2017-01-13 (Friday dateline; no time printed, the release sets an investor call for 5:00 PM that day), after the close per the bars: counts from Tue 2017-01-17 (Jan 16 was a market holiday)",
  "Equity with warrants (3-year, exercisable six months after closing). Rodman & Renshaw (H.C. Wainwright) and Haywood joint book-runners; Dundee and Sprott Private Wealth co-managers on the upsized deal. "
  "Bars: Fri Jan 13 opened a little lower and rose all day with no heavy open, then Tue Jan 17 opened sharply lower on about 5.5x the normal opening bar, so the first release came after the Jan 13 close (high confidence on the session). "
  "The upsizing release is dated Jan 17, time not printed (https://www.sec.gov/Archives/edgar/data/0001334933/000106299317000222/exhibit99-1.htm): same session, one row. "
  "Context the card should know: the days before were heavy too (Jan 11-12 traded 3-4x normal volume in a sector rally), so the deal was sold into strength. "
  "Closed Jan 20 2017 (https://www.sec.gov/Archives/edgar/data/0001334933/000118374017000012/ex99-1.htm). The bot's own 2017-01-13 and 2017-01-17 rows are the 424B5 filings of this deal."),
 ("UEC", "2018-10-01", "Uranium Energy Corp underwritten public offering of units at $1.60 (share + half a warrant at $2.05): announced at 'up to $10M' on Sep 28, raised to $20M (12,613,049 units) on Oct 1",
  "https://www.sec.gov/Archives/edgar/data/0001334933/000106299318003898/exhibit99-1.htm", "UEC news release (SEC 8-K Ex.99.1)",
  "2018-09-28 (Friday dateline; no time printed, the release sets an investor call for 5:00 PM that day), after the close per the bars: counts from Mon 2018-10-01",
  "Equity with warrants (30 months, exercisable at once). H.C. Wainwright and Haywood joint book-runners; TD Securities, Eight Capital, Roth and Sprott Private Wealth co-managers. "
  "Bars: Fri Sep 28 was an ordinary session, Mon Oct 1 opened sharply lower on about 14x the normal opening bar (high confidence on the session). "
  "The upsizing release went out Oct 1 at about 09:26 ET (PR Newswire page metadata 13:26 UTC, read through a page summary: "
  "https://prnewswire.com/news-releases/uranium-energy-corp-increases-previously-announced-underwritten-public-offering-to-20-million-300721800.html; SEC copy "
  "https://www.sec.gov/Archives/edgar/data/0001334933/000106299318003915/exhibit99-1.htm): same session, one row. "
  "Closed about Oct 3-4 2018 (https://www.sec.gov/Archives/edgar/data/0001334933/000106299318003972/exhibit99-1.htm). The bot's own 2018-09-28 and 2018-10-01 rows are the 424B5 filings of this deal; "
  "its Sep 28 row sits one session early for the reaction."),
 ("UUUU", "2016-09-15", "Energy Fuels US$10.0M bought deal of units at US$1.80 (share + half a warrant at US$2.45, five years), Cantor Fitzgerald Canada and Rodman & Renshaw co-leads; closed at US$15.0M with the over-allotment",
  "https://investors.energyfuels.com/2016-09-14-Energy-Fuels-Announces-US-10-0-Million-Bought-Deal-Offering-of-Units", "Energy Fuels news release (CNW)",
  "2016-09-14 (dateline; time not printed), after the close per the bars: counts from 2016-09-15",
  "Equity with warrants. Announced as 5,555,556 units; the closing release shows 8,337,500 units including a fully exercised 1,087,500-unit over-allotment, so the base deal was raised to 7.25M units between launch and close "
  "(my arithmetic; the release does not say so; the underwriting agreement was amended and restated on Sep 15). "
  "Bars: Sep 14 was a quiet session, Sep 15 opened far below the Sep 14 close on more than 50x the normal opening bar (high confidence on the session). "
  "Closed Sep 20 2016 (https://www.sec.gov/Archives/edgar/data/0001385849/000106299316011518/exhibit99-1.htm). The bot's own 2016-09-15 row is this deal's 424B5 filing (same session)."),
 ("DNN", "2020-03-26", "Denison US$5M overnight-marketed public offering: 25,000,000 shares at US$0.20 (Cantor Fitzgerald Canada sole book-runner, Haywood co-lead); closed at US$5.75M with the over-allotment",
  "https://www.sec.gov/Archives/edgar/data/1063259/000165495420003307/march262020-finalpricingp.htm", "Denison news release (SEC 6-K exhibit)",
  "2020-03-26 (dateline of the pricing release; time not printed), before the open per the bars. The launch release ('previously announced over-night marketed public offering') was not read; it would be the evening of Mar 25",
  "Equity, no warrants; 6% commission; over-allotment 3.75M shares. Bars: Mar 26 opened sharply below the Mar 25 close on about 8x the normal opening bar, after three strong days (high confidence on the session). "
  "Context: this was the week of the March 2020 market crash and of Cameco's Cigar Lake suspension (Mar 23), so the days around it are not clean. "
  "Closed Apr 9 2020, 28.75M shares (https://www.sec.gov/Archives/edgar/data/1063259/000165495420003932/denison_-closingpressrele.htm)."),
 ("NXE", "2023-08-31", "NexGen US$110M unsecured convertible debentures to Queen's Road Capital and Washington H. Soul Pattinson (9.0% coupon, five years, conversion US$6.76), plus Soul Pattinson buying 8.7M NexGen shares from Queen's Road",
  "https://www.newswire.ca/news-releases/nexgen-announces-us-110-million-convertible-debenture-financing-and-strategic-purchase-of-common-shares-880487292.html", "NexGen news release (CNW)",
  "2023-08-31 08:30 ET (CNW page metadata 2023-08-31T08:30:00-04:00), before the open",
  "A STRATEGIC PLACEMENT of convertible debt to two named investors, converting at a 30% premium: no shares were sold at a discount and none were marketed. Keep it apart from bought deals if the card splits "
  "(same kind as the 2017-06-30 and 2020-05-11 NexGen rows). The coupon, term and conversion price were read through a page summary (the page was cut short). "
  "Share count on conversion is not settled: US$110M / US$6.76 is about 16.3M shares by my arithmetic, while mining.com says about 22M 'depending on the exchange rate' (https://www.mining.com/?p=1125944). "
  "Bars: an ordinary open and a quiet session on Aug 31, which fits a negotiated placement. Closed Sep 22 2023 "
  "(https://www.newswire.ca/news-releases/nexgen-closes-us-110-million-strategic-convertible-debenture-financing-852090500.html, search listing only)."),
]
ev = json.load(open(P))
have = {(e["ticker"], e["date"], e.get("card")) for e in ev}
added = 0
for t, d, title, url, src, pub, note in rows:
    if (t, d, CARD) in have:
        continue
    ev.append({"for": FOR, "card": CARD, "ticker": t, "date": d, "title": title, "url": url, "source": src,
               "published": pub, "found_at": FOUND, "note": note})
    added += 1
json.dump(ev, open(P, "w"), indent=1)
print("added", added, "total", len(ev))
