"""Hunter, 2026-12-01 16:xx ET: day-dated uranium spot price jumps and drops for the uranium_price playbook card.

The card's own examples come from uprice._events(): Cameco's MONTHLY spot/term averages, dated the month's last day,
2019 on. That puts the whole month's move on one day the market didn't learn it on. This pass adds days on which a
public report first showed a big spot (or futures) move, dated by the report's publication time:
  - published before 16:00 ET on a session -> that session; after the close, a weekend or a holiday -> next session.
One row per stock and date, only for stocks that really traded that day (official volume > 0; TLN is filler before
Jul 2024). Returns are left to the VM. No rule variants tested.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import officialdaily as o

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "research", "hunt", "events.json")
FOR = "thin_card-uranium_price"
TICKERS = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
FOUND = "2026-12-01 16:40"

# date = first session the report was public (see the rule above); published = as printed / page metadata
EV = [
 ("2017-01-11", "uranium_spot_jump", "Spot uranium +10% in a day to $24.25 (UxC) as Kazatomprom plans a 10% output cut",
  "https://www.engineeringnews.co.za/article/uranium-gains-10-as-top-producer-plans-output-cut-amid-glut-2017-01-11",
  "Bloomberg via Engineering News", "2017-01-11 (date only, URL)",
  "Move was Tue Jan 10 (UxC close). The Kazatomprom cut itself was public Jan 10 and is a supply_cut example; this row is the first public report of the price move. Mixed with supply_cut."),
 ("2021-09-08", "uranium_spot_jump", "Uranium surges to six-year high as Sprott trust buys physical supply; Nymex futures +15% in a week, best week in a decade",
  "https://www.bnnbloomberg.ca/uranium-surges-to-six-year-high-as-fund-buys-up-physical-supply-1.1649297",
  "Bloomberg via BNN", "2021-09-08 (date only)",
  "Weekly move, reported intraday or later on Sep 8 (time not shown). Overlaps the sprott_buying card (Sprott ATM buying Aug-Sep 2021)."),
 ("2021-09-16", "uranium_spot_jump", "Spot U3O8 reaches nine-year high at $48 (+$5, +11.6% since Sep 13) as Sprott resumes purchases",
  "https://www.spglobal.com/energy/en/news-research/latest-news/electric-power/091521-uranium-spot-price-reaches-nine-year-high-as-sprott-resumes-purchases",
  "S&P Global Platts", "2021-09-15 17:26 ET (after the close)",
  "Platts' 1 pm ET assessments were visible to subscribers on Sep 14-15, so part of the move was tradable before this date. Overlaps sprott_buying."),
 ("2022-01-06", "uranium_spot_jump", "Spot U3O8 jumps $3.25 in a day to $45.50 on investor buying and Kazakh unrest",
  "https://www.spglobal.com/energy/en/news-research/latest-news/electric-power/010522-uranium-spot-price-jumps-on-investor-activity-kazakh-unrest",
  "S&P Global Platts", "2022-01-05 18:14 ET (after the close)",
  "Move was Jan 5 (+7.7%). Mixed with geopolitics (Kazakhstan unrest, Jan 2022)."),
 ("2022-03-10", "uranium_spot_jump", "Ux U3O8 +11% in a day to $59.75, highest since Fukushima, on Russia sanction fears",
  "https://www.miningweekly.com/article/uranium-soars-to-highest-since-fukushima-disaster-on-russian-war-2022-03-11",
  "Bloomberg via Mining Weekly (BNN Bloomberg dated Mar 10)", "2022-03-10 (date only; article says 'on Thursday')",
  "Move was Thu Mar 10; publication hour unknown. Mixed with geopolitics (Russia/Rosatom)."),
 ("2022-04-26", "uranium_spot_drop", "Uranium spot slumps 13.8% week on week to $55.17 (Apr 22) as the Sprott trust slows purchases",
  "https://www.spglobal.com/market-intelligence/en/news-insights/articles/2022/4/uranium-prices-slump-14-on-slowdown-in-purchases-by-canadian-trust-69966241",
  "S&P Global Market Intelligence (Platts prices)", "2022-04-26 07:55 ET",
  "Drop happened over Apr 14-22 (high $64 on Apr 14); this is the first dated report found, so the stocks may already have moved."),
 ("2023-09-19", "uranium_spot_jump", "TradeTech weekly spot +$3.50 to $65.50 (second weekly gain) on Cameco guidance cut, Niger halt and Sprott buying",
  "https://fnarena.com/index.php/2023/09/19/uranium-week-price-surging/",
  "FNArena Uranium Week (TradeTech prices)", "2023-09-18 20:00 ET (Sep 19 10:00 AEST)",
  "Weekly move to Sep 15 (+5.6%); smaller than the others. Weekly report, so the move was partly public before."),
 ("2024-01-10", "uranium_spot_jump", "Uranium price hits $92.50, highest since 2007",
  "https://www.semafor.com/article/01/10/2024/uranium-prices-hit-highest-level-since-2007",
  "Semafor", "2024-01-10 (date from the URL only)",
  "New-high report, no move size given; low confidence on the day. Spot passed $100 a few days later (mid-Jan 2024); no dated report of that crossing was read this pass."),
 ("2025-06-17", "uranium_spot_jump", "Spot U3O8 jumps ~9% in a day ($69.25 -> $75.45) as Sprott trust announces a $100M raise",
  "https://www.spglobal.com/energy/en/news-research/latest-news/electric-power/061625-spot-uranium-jumps-almost-9-as-physical-fund-announces-100-million-fund-raise",
  "S&P Global Platts", "2025-06-16 17:37 ET (after the close)",
  "Move was Jun 16 and the Sprott raise was public that day, so Jun 16 is the sprott_buying example; this row is the next session. TradeTech's weekly +12% to $77.50 (Jun 20) was reported Jun 23 (EIN Presswire / Kalkine) and is the same move, so not added again."),
 ("2025-11-11", "uranium_spot_drop", "TradeTech spot -$5.87 on the week to $76.63, 'biggest spot fall since March' (risk-off)",
  "https://fnarena.com/index.php/2025/11/11/uranium-week-biggest-spot-fall-since-march/",
  "FNArena Uranium Week (TradeTech prices)", "2025-11-10 18:00 ET (Nov 11 10:00 AEDT)",
  "Weekly move (-7.1%), partly public before. The article's other figure (-$1.37 vs Nov 6) doesn't reconcile; read as medium-low confidence."),
 ("2026-01-27", "uranium_spot_jump", "Uranium futures rise to $100/lb, a 20-month high, on physical-fund buying and US policy news",
  "https://tradingeconomics.com/commodity/uranium/news/520412",
  "Trading Economics (US futures); INN/Nasdaq Jan 30: spot +$7.75 on the week to $101 as Sprott bought 500k lb and raised $214M",
  "2026-01-27 13:11 (time zone not shown)",
  "Second source: https://www.nasdaq.com/articles/spot-uranium-passes-us-100-extends-year-long-rally (2026-01-30 11:41 EST). Overlaps sprott_buying (Jan 2026 raise). Cameco month: spot +15.6% to $94.28."),
 ("2026-02-04", "uranium_spot_drop", "Uranium futures fall to $92 from a near two-year high of $101.5 (~-9%) on Uzbek supply news",
  "https://tradingeconomics.com/commodity/uranium/news/523023",
  "Trading Economics (US futures)", "2026-02-04 13:29 (time zone not shown)",
  "Drop happened over the days before; exact day not stated. Cameco month: spot -7.8% in Feb 2026."),
]


def main():
    vol = o.load(TICKERS, "2016-12-01", "2026-11-30", "volume")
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
    json.dump(ev, open(PATH, "w"), indent=1)
    print("added", added, "rows on", len(EV), "days; events.json now", len(ev))


if __name__ == "__main__":
    main()
