"""Hunter, share_offering card (filed under thin_card-27100a970e like the Dec 1 offering rows), pass 3:
announcement days of UEC, UUUU, LEU and NXE share sales in 2020-2024. Before this pass the Hunter had one offering row
each for UEC, UUUU and NXE (all Sep-Oct 2025) and the bot's own files had no UEC or UUUU offering between 2018 and 2025.
Dates are the first session the raise was public; sessions were settled with the repo's official 15-min bars
(data/candles15: opening gap and opening-bar volume against its 20-session median). No returns are typed: the VM computes them."""
import json, os
P = os.path.join(os.path.dirname(__file__), "hunt", "events.json")
FOR, CARD, FOUND = "thin_card-27100a970e", "share_offering", "2026-12-04 15:15"
rows = [
 ("UEC", "2020-09-21", "Uranium Energy Corp underwritten public offering, upsized to $15M: 12.5M units at $1.20 (one share + half a warrant at $1.80)",
  "https://www.sec.gov/Archives/edgar/data/1334933/000110465920106786/tm2031370d3_ex99-1.htm", "UEC news release (SEC 8-K Ex.99.1)",
  "2020-09-21 (dateline of the upsizing release; time not printed), before the open per the bars",
  "Equity with warrants. Underwriters: H.C. Wainwright and Haywood (joint book-runners); TD Securities, Eight Capital, Roth (co-managers). "
  "The release upsizes a 'previously announced' offering whose first release I did not read (same morning or the evening of Fri Sep 18). "
  "Either way Sep 21 is the first session: 15-min bars show a heavy lower open (opening bar about 7x its 20-session median). High confidence on the session. "
  "Closed Sep 23-24 2020 (8-K: https://www.sec.gov/Archives/edgar/data/1334933/000118374020000204/f8k-20200924uec.htm)."),
 ("UEC", "2021-03-17", "Uranium Energy Corp $30.5M registered direct offering: 10.0M shares at $3.05, announced with more physical uranium purchases",
  "https://www.sec.gov/Archives/edgar/data/1334933/000118374021000057/ex991-20210317uec.htm", "UEC news release (SEC 8-K Ex.99.1)",
  "2021-03-17 (dateline; time not printed), before the open per the bars",
  "Equity, no warrants mentioned. Placement agents: H.C. Wainwright, Haywood, TD Securities (Roth added at closing). The raise funded UEC's physical uranium buying, announced in the same release. "
  "Bars: heavy lower open on Mar 17 (opening bar about 4x normal) after a very strong Mar 16, so the deal was priced into strength. High confidence on the session. "
  "The two releases disagree on the purchase agreement's date (Mar 16 vs Mar 17). Closed Mar 22 2021 "
  "(https://www.sec.gov/Archives/edgar/data/1334933/000118374021000059/ex991-20210322uec.htm)."),
 ("UEC", "2021-04-06", "Uranium Energy Corp $12M registered direct offering: 3,636,364 shares at $3.30, announced with a larger physical uranium purchase (2.1M lb)",
  "https://www.sec.gov/Archives/edgar/data/1334933/000118374021000075/ex991-20210406uec.htm", "UEC news release (SEC 8-K Ex.99.1)",
  "2021-04-06 (dateline; time not printed), before the open per the bars",
  "Equity, no warrants mentioned. H.C. Wainwright sole placement agent; purchase agreement dated Apr 5. Second raise in three weeks (see 2021-03-17). "
  "Bars: heavy lower open on Apr 6 (opening bar about 4x normal) after a strong Apr 5. High confidence on the session. Closed Apr 9 2021 "
  "(https://www.sec.gov/Archives/edgar/data/1334933/000118374021000078/ex991-20210409uec.htm)."),
 ("UUUU", "2020-02-14", "Energy Fuels US$16.6M common share bought deal at US$1.47 (Cantor Fitzgerald sole book-runner)",
  "https://www.newswire.ca/news-releases/energy-fuels-announces-us-16-6-million-common-share-bought-deal-886591551.html", "Energy Fuels news release (CNW)",
  "2020-02-13 16:36 ET (CNW stamp, read through a page summary), after the close: counts from 2020-02-14",
  "Equity, no warrants mentioned; underwriter option of about US$2.5M. Bars agree with the stamp: Feb 13 was quiet and Feb 14 opened sharply lower on about 4x opening volume. High confidence on the session. "
  "Company copy: https://investors.energyfuels.com/2020-02-13-Energy-Fuels-Announces-US-16-6-Million-Common-Share-Bought-Deal. Closed Feb 20 2020."),
 ("LEU", "2020-08-17", "Centrus launches an underwritten public offering of 3.0M Class A shares (Roth sole book-runner, Lake Street lead manager); cut and priced Aug 21 at $10.00 for 2.35M shares",
  "https://www.sec.gov/Archives/edgar/data/1065059/000110465920095740/tm2027781-1_424b5.htm", "SEC 424B5 (preliminary prospectus supplement)",
  "2020-08-17 (cover date; it quotes the Aug 14 close of $17.20), before the open per the bars",
  "Equity, no warrants. An unusually slow deal: launched Mon Aug 17 for 3.0M shares, relaunched Aug 20 for 2.0M shares (cover quotes $10.90: "
  "https://www.sec.gov/Archives/edgar/data/1065059/000110465920097318/tm2029133-1_424b5.htm), priced Aug 21 at $10.00 for 2,350,000 shares, net about $21.5M, closed Aug 25 "
  "(8-K: https://www.sec.gov/Archives/edgar/data/1065059/000110465920098416/tm2029400d1_8k.htm). "
  "Bars: Aug 17 opened sharply lower on about 8x opening volume, so the launch was public before that open (high confidence). The pricing day Aug 21 is the same deal, same week: not a separate row. "
  "Lake Street was lead manager, which answers the Dec 2 open question (its later Centrus initiation would be an underwriter initiation; the initiation date itself was not re-checked here)."),
 ("NXE", "2021-02-26", "NexGen C$150M bought deal: 33.4M shares at C$4.50 (BMO and Canaccord lead)",
  "https://www.nexgenenergy.ca/news-releases/nexgen-announces-c-150-million-bought-deal-financing", "NexGen news release (GlobeNewswire)",
  "2021-02-25 (dateline; time not printed), after the close per the bars: counts from 2021-02-26",
  "Equity, no warrants; over-allotment up to 5.01M shares. Bars: Feb 25 was a quiet up day, Feb 26 opened sharply lower on about 3.5x opening volume, so the release came after the Feb 25 close (high confidence). "
  "Mining Weekly's story is dated Feb 26: https://www.miningweekly.com/article/uranium-firm-nexgen-raises-c150m-2021-02-26. Closed about Mar 11 2021 (the bot's 2021-03-11 row is that closing)."),
 ("NXE", "2024-04-30", "NexGen CDI offering in Australia: C$180M at C$11.11 (16.1M shares), upsized the same day to C$224M (20.2M shares); proceeds to buy uranium",
  "https://www.prnewswire.com/news-releases/nexgen-announces-c180-million-cdi-offering-in-australia-302131468.html", "NexGen news release (PR Newswire)",
  "2024-04-30 06:45 ET (PR Newswire stamp and page metadata), before the open",
  "Equity placed on the ASX (Aitken Mount lead manager, Canaccord co-manager), priced at C$11.11. Upsize release, same date (time not read): "
  "https://theglobeandmail.com/investing/markets/stocks/NXE-T/pressreleases/25845508/nexgen-announces-upsized-c224-million-cdi-offering-in-australia/. "
  "Session is firm (06:45 ET). The tape is not simple: mining.com reported the shares up about 6% before the Toronto open (https://mining.com/?p=1149059), "
  "but the official 15-min bars show NXE opening a little lower in New York and sliding all session on about 2.4x volume. I did not look for another cause of that slide, so none is claimed. "
  "The bot's 2024-05-14 row is the closing."),
 ("NXE", "2020-05-11", "NexGen US$30M financing with Queen's Road Capital: US$15M of shares at C$1.80 (about 11.6M) plus US$15M of 7.5% convertible debentures (conversion C$2.34)",
  "https://www.newswire.ca/news-releases/nexgen-announces-us-30-million-financing-with-queen-s-road-capital-832412297.html", "NexGen news release (CNW)",
  "2020-05-11 06:30 ET (CNW stamp, read through a page summary; page metadata agrees), before the open",
  "A STRATEGIC PLACEMENT, not a marketed deal: one investor (Queen's Road Capital), half shares and half convertible debentures converting at a 30% premium. "
  "Keep it apart from discounted bought deals if the card splits. Bars: a quiet session (no heavy open), which fits a small negotiated placement. Closed later in May 2020 "
  "(https://www.newswire.ca/news-releases/nexgen-closes-us-30-million-financing-with-queen-s-road-capital-885577927.html)."),
 ("NXE", "2017-06-30", "NexGen additional US$110M financing with CEF Holdings and a Li Ka Shing vehicle: US$50M of shares at C$2.70 (about 24.1M, the 20-day average price) plus US$60M of 7.5% convertible debentures (conversion C$3.52)",
  "https://prnewswire.com/news-releases/nexgen-announces-additional-us110-million-financing-with-cef-holdings-631726463.html", "NexGen news release (PR Newswire)",
  "2017-06-30 06:30 ET (PR Newswire stamp, read through a page summary; page metadata agrees), before the open",
  "A STRATEGIC PLACEMENT at the market price, not a discounted deal: shares at the 20-day VWAP, debentures converting at a 30% premium, existing US$60M debentures extended. "
  "Bars: NXE opened higher on about 13x its normal opening volume, so the market read it as backing rather than dilution. Keep it apart from bought deals if the card splits. "
  "This is the financing behind the Li Ka Shing 13G already on the stake_disclosed card (2017-07-31). Closed Jul 21 2017 "
  "(https://www.nexgenenergy.ca/news-releases/nexgen-closes-us-110-million-financing-with-cef-holdings-and-appoints-warren-gilman-to-board-of-directors)."),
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
