"""Hunter, coverage_after_offering card (filed under thin_card-27100a970e), pass 3: the Lake Street initiation of
Centrus on 2020-09-15, 25 days after Centrus priced the Aug 2020 offering on which Lake Street was lead manager.
The same morning Centrus and TerraPower announced their HALEU plan (8-K Item 7.01), so the day's move cannot be
credited to the initiation alone; the row says so. No returns are typed: the VM computes them. Re-runnable."""
import json, os
P = os.path.join(os.path.dirname(__file__), "hunt", "events.json")
row = {
 "for": "thin_card-27100a970e", "card": "coverage_after_offering", "ticker": "LEU", "date": "2020-09-15",
 "title": "Lake Street initiates Centrus Energy at Buy, 25 days after Centrus priced the Aug 2020 share offering on which Lake Street was LEAD MANAGER; same morning as the TerraPower-Centrus HALEU announcement",
 "url": "https://www.sec.gov/Archives/edgar/data/1065059/000110465920095740/tm2027781-1_424b5.htm",
 "source": "Initiation date: the bot's own analyst record (memory/analyst_grades.json LEU|2020-09-15|Lake Street, new coverage, Buy). Underwriter role: SEC 424B5 cover. Same-day news: SEC 8-K Ex.99.1",
 "published": "2020-09-15 before the open per the bars (time not printed anywhere I could read)",
 "found_at": "2026-12-04 23:15",
 "underwriter_initiation": True,
 "same_day_news": "https://www.sec.gov/Archives/edgar/data/1065059/000106505920000036/ex99-1_20200915.htm",
 "note": "An underwriter initiation, but NOT a clean example. Offering: launched Aug 17 2020, priced Aug 21 at $10.00, closed Aug 25 "
         "(Roth sole book-runner, Lake Street lead manager; see the 2020-08-17 share_offering row). Lake Street's start came 25 days after pricing, the usual end of the quiet period. "
         "CONFOUND: on the same day Centrus furnished an 8-K (Item 7.01) with the release 'TerraPower announces plan to invest in domestic advanced nuclear fuel production... "
         "Will team with Centrus Energy to create domestic, commercial-scale HALEU production', dated Sept. 15 2020, no time printed "
         "(https://www.sec.gov/Archives/edgar/data/1065059/000106505920000036/form8-k_20200915.htm). Official 15-min bars: LEU opened about 9% above the prior close "
         "on about 8x the prior day's opening-bar volume and peaked in the first hours, so both items were public by the open and the move cannot be split between them. "
         "If the card splits out the deal's own bank, keep this row flagged as confounded rather than counting its move as the initiation's. "
         "The initiation date was not re-checked on the web (two searches found no dated public copy); confidence in the date is medium, in the underwriter role high."}
ev = json.load(open(P))
if not any(e.get("card") == row["card"] and e.get("ticker") == row["ticker"] and e.get("date") == row["date"] for e in ev):
    ev.append(row)
    json.dump(ev, open(P, "w"), indent=1)
    print("added 1")
else:
    print("already there")
