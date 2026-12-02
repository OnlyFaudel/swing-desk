"""Hunter, 2026-12-01 21:xx ET: uranium_price card pass 2 (day-dated spot jumps and drops), plus the December 2026
Russell reconstitution rows for the index_change card.
Same dating rule as pass 1 (research/hunt_uranium_price_pass1.py): the first session a public report showed the move,
dated by its publication time (before 16:00 ET on a session -> that session; after the close, a weekend or a holiday
-> next session). One row per stock and date, only for stocks that really traded that day (official volume > 0).
Returns are left to the VM. No rule variants tested.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import officialdaily as o
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "research", "hunt", "events.json")
FOR = "thin_card-uranium_price"
TICKERS = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
FOUND = "2026-12-01 21:40"
EV = [
 ("2017-11-14", "uranium_spot_jump",
  "TradeTech weekly spot +$2.90 (+14%) to $23.15, biggest weekly jump in three years, after Cameco suspends McArthur River/Key Lake",
  "https://fnarena.com/2017/11/14/uranium-week-break-out/",
  "FNArena Uranium Week (TradeTech prices)", "2017-11-14 (AEDT date only; FNArena posts ~10-11 AM Sydney = evening of Nov 13 ET)",
  "Weekly move to ~Nov 10; prices 'rose with each transaction throughout the week'. The cause (Cameco's suspension, "
  "public in the Nov 9 session; stocks CCJ +7%, DNN +8% that Thursday per National Post) is a supply_cut example, not this row. "
  "Weekly report, so most of the move was public before this date."),
 ("2020-03-31", "uranium_spot_jump",
  "TradeTech weekly spot leaps $3.05 (+13%) to $27.00 as Cameco shuts Cigar Lake (COVID) and must buy spot to fill contracts",
  "https://fnarena.com/2020/03/31/uranium-week-prices-surge-on-mine-shutdowns/",
  "FNArena / ShareCafe Uranium Week (TradeTech prices)", "2020-03-30 21:21 ET (Mar 31 12:21 AEDT, page metadata)",
  "Weekly move, week of Mar 23-27. Cigar Lake suspension was public Mar 23 (supply_cut example). A same-week report "
  "(MiningNews 'Uranium spikes on supply interruptions': spot 'overnight' to $26, a 2020 high) has no visible date, so not used. "
  "Second copy: https://www.sharecafe.com.au/2020/03/31/uranium-week-prices-surge-on-mine-shutdowns/"),
 ("2024-01-12", "uranium_spot_jump",
  "Spot U3O8 spikes +8.3% in a day to an almost 15-year high as Kazatomprom warns of 2024-25 production shortfalls (sulphuric acid, construction delays)",
  "https://www.kitco.com/opinion/2024-02-21/uranium-price-returns-triple-digits",
  "Sprott commentary via Kitco (spot = composite of UxC, Platts, Numerco); Kazatomprom RNS 2024-01-12 07:04 London (02:04 ET)",
  "2024-01-12, Kazatomprom notice before the US open; same-day reports (mining.com / Republic of Mining: 'Uranium prices jumped on Friday to an almost 15-year high')",
  "Day-dated: cause and move both in the Jan 12 session. Also a supply_cut example (same day). TradeTech's weekly +$12 to $104 "
  "(FNArena Jan 16) is the same move, not added again. Sources: https://www.lse.co.uk/rns/kap-expects-adjustments-to-its-2024-production-qnq3f49fsy7ftkg.html, "
  "https://republicofmining.com/2024/01/12/uranium-jumps-to-15-year-high-as-top-miner-flags-shortfall-by-cecilia-jamasmie-mining-com-january-12-2024"),
 ("2024-02-01", "uranium_spot_jump",
  "Spot U3O8 spikes +5.4% to $106.51 after Kazatomprom's operational update (2024 output only ~80% of permitted levels)",
  "https://www.kitco.com/opinion/2024-02-21/uranium-price-returns-triple-digits",
  "Sprott commentary via Kitco (UxC/Platts/Numerco composite); S&P Global 2024-02-01 10:25 UTC on the Kazatomprom update",
  "2024-02-01 (Kazatomprom update before the US open; S&P 05:25 ET)",
  "Smaller move (+5.4%). Also a supply_cut / Kazakhstan example. S&P: https://www.spglobal.com/energy/en/news-research/latest-news/electric-power/020124-kazakh-uranium-miner-kazatomprom-says-will-produce-only-80-of-permitted-levels-in-2024"),
 ("2024-03-19", "uranium_spot_drop",
  "TradeTech weekly spot falls $7.00 (-7.5%) to $86.00, -19% from the $107 peak, as utilities stop buying above $100 ('buyers strike')",
  "https://fnarena.com/index.php/2024/03/19/uranium-week-buyers-strike/",
  "FNArena Uranium Week (TradeTech prices)", "2024-03-18 20:00 ET (Mar 19 11:00 AEDT, page metadata)",
  "Weekly move to ~Mar 15, partly public before. No single news cause: profit-taking and utilities stepping back."),
 ("2025-07-15", "uranium_spot_drop",
  "TradeTech weekly spot falls $4.00 (-5.3%) to $72.00 as the Sprott-trust bump fades and sellers cut offers",
  "https://fnarena.com/index.php/2025/07/15/uranium-week-sprott-bump-no-more/",
  "FNArena Uranium Week (TradeTech prices)", "2025-07-14 20:00 ET (Jul 15 10:00 AEST, page metadata)",
  "Smaller weekly move (trades Jul 7-9: $75.25 -> $71.50). Insider Monkey (Jul 10 09:00) already had US futures -6% from the "
  "late-June $79 high, so the stocks may have moved before: https://finviz.com/news/100129/uranium-energy-uec-falls-amid-a-drop-in-uranium-prices"),
]
# December 2026 Russell semi-annual reconstitution, preliminary lists posted after the close Fri Nov 13 -> first session Mon Nov 16.
RUSSELL = [
 ("URG", "index_removal", "Ur-Energy on FTSE Russell's preliminary Russell 3000 (and Microcap) DELETIONS list, December 2026 reconstitution (effective after the close Dec 11)",
  "https://www.lseg.com/content/dam/ftse-russell/en_us/documents/other/ru3000-deletions-20261113.pdf",
  "Listed as 'UR ENERGY URG Basic Materials'; also on https://www.lseg.com/content/dam/ftse-russell/en_us/documents/other/rmicro-deletions-20261113.pdf. "
  "Practice-field name; price ~$0.51-0.61 in Nov 2026. Update lists (Nov 20, Nov 27, Dec 4) not found by search; lock-down began Nov 30. "
  "Was re-added in June 2026 (row 2026-05-26)."),
 ("EU", "index_removal", "enCore Energy on FTSE Russell's preliminary Russell 3000 (and Microcap) DELETIONS list, December 2026 reconstitution (effective after the close Dec 11)",
  "https://www.lseg.com/content/dam/ftse-russell/en_us/documents/other/ru3000-deletions-20261113.pdf",
  "Listed as 'ENCORE ENERGY SYSTEM EU Basic Materials'; also on the Microcap deletions list. Practice-field name; price ~$0.45-0.60 in Nov 2026. "
  "Update lists not found by search."),
 ("UROY", "index_addition", "Uranium Royalty on FTSE Russell's preliminary Russell 3000 ADDITIONS list, December 2026 reconstitution (effective after the close Dec 11)",
  "https://www.lseg.com/content/dam/ftse-russell/en_us/documents/other/ru3000-additions-20261113.pdf",
  "Listed as 'URANIUM ROYALTY CORP UROY Basic Materials'; StockTitan's Nov 13 summary also names it: "
  "https://www.stocktitan.net/articles/russell-reconstitution-2026-december-preliminary-list. Practice-field name."),
]
def main():
    vol = o.load(TICKERS, "2016-12-01", "2026-12-01", "volume")
    days = set(vol.index.strftime("%Y-%m-%d"))
    ev = json.load(open(PATH))
    have = {(e.get("card"), e["ticker"], e["date"]) for e in ev}
    added = 0
    for date, typ, title, url, source, published, note in EV:
        assert date in days, f"{date} is not a session"
        for t in TICKERS:
            v = vol.loc[date, t]
            if not (v == v and v > 0) or ("uranium_price", t, date) in have:
                continue
            ev.append({"for": FOR, "card": "uranium_price", "type": typ, "ticker": t, "date": date, "title": title,
                       "url": url, "source": source, "published": published, "found_at": FOUND, "note": note})
            added += 1
    rv = o.load([r[0] for r in RUSSELL], "2026-11-10", "2026-11-20", "volume")
    for t, typ, title, url, note in RUSSELL:
        assert rv.loc["2026-11-16", t] > 0
        if ("index_change", t, "2026-11-16") in have:
            continue
        ev.append({"for": "thin_card-02c729a484", "card": "index_change", "type": typ, "ticker": t, "date": "2026-11-16",
                   "title": title, "url": url, "source": "FTSE Russell preliminary reconstitution list",
                   "published": "2026-11-13 (Fri), posted after the US close (LSEG release of Nov 13 2026)",
                   "found_at": FOUND, "note": note})
        added += 1
    json.dump(ev, open(PATH, "w"), indent=1)
    print("added", added, "rows; events.json now", len(ev))
if __name__ == "__main__":
    main()
