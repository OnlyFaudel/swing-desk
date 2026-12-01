"""Hunter, 2026-12-01 10:15 ET: past Sprott Physical Uranium Trust (SPUT) buying and buy-funding days for the
playbook card sprott_buying (queue item thin_card-68564f12c8). Appends one events.json row per core stock and date.
No returns are typed here; the VM computes them from its own prices."""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "research", "hunt", "events.json")
FOR = "thin_card-68564f12c8"
FOUND = "2026-12-01 10:15"
CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
FUEL = {"CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU"}
START = {"CEG": "2022-02-02", "TLN": "2024-07-01"}  # CEG spun off Feb 2022; TLN's official history is filler before Jul 2024

# (date, kind, title, source, url, published, confidence/note)
DAYS = [
    ("2021-07-19", "launch + first buy", "SPUT begins trading (UPC conversion) and buys 100,000 lb on its first day",
     "World Nuclear News", "https://www.world-nuclear-news.org/Articles/New-uranium-fund-begins-trading?feed=feed",
     "2021-07-20 (WNN)", "medium: WNN (Jul 20) says it bought 100,000 lb 'on its first day of trading'; launch day Jul 19"),
    ("2021-08-17", "funding", "SPUT launches US$300M at-the-market program to buy uranium",
     "GlobeNewswire via Globe and Mail", "https://www.theglobeandmail.com/investing/markets/stocks/U-UN-T/pressreleases/6218697/sprott-physical-uranium-trust-launches-at-the-market-equity-program/",
     "2021-08-17 (dateline)", "high: press release dated Aug 17 2021; buying under the ATM started Aug 18 (S&P Global, Sep 15 2021)"),
    ("2021-09-08", "buying", "SPUT buying spree lifts uranium to highest since 2014 (over 24M lb held)",
     "Bloomberg via BNN", "https://www.bnnbloomberg.ca/uranium-surges-to-six-year-high-as-fund-buys-up-physical-supply-1.1649297",
     "2021-09-08", "high (calendar.json req-etf-mechanics)"),
    ("2021-09-15", "buying", "SPUT resumes purchases after ATM expansion; spot at nine-year high",
     "S&P Global", "https://www.spglobal.com/energy/en/news-research/latest-news/electric-power/091521-uranium-spot-price-reaches-nine-year-high-as-sprott-resumes-purchases",
     "2021-09-15 21:26 UTC", "high; the US$1B ATM expansion was filed Sep 10 (S&P, 091021) and announced Sep 14"),
    ("2021-10-04", "buying", "SPUT buys about 400,000 lb",
     "S&P Global Market Intelligence", "https://www.spglobal.com/market-intelligence/en/news-insights/articles/2021/10/sprott-fund-transforms-uranium-spot-market-67100457",
     "2021-10-19 07:34 UTC", "medium: day read from the article body through a page summary, not verbatim"),
    ("2021-10-13", "buying", "SPUT buys about 1.15M lb",
     "S&P Global Market Intelligence", "https://www.spglobal.com/market-intelligence/en/news-insights/articles/2021/10/sprott-fund-transforms-uranium-spot-market-67100457",
     "2021-10-19 07:34 UTC", "medium: day read from the article body through a page summary, not verbatim; first public date may be the day itself (SPUT posts holdings daily)"),
    ("2022-01-05", "funding", "Spot uranium up US$3+ as SPUT is again raising funds for purchases",
     "S&P Global", "https://www.spglobal.com/energy/en/news-research/latest-news/electric-power/010522-uranium-spot-price-jumps-on-investor-activity-kazakh-unrest",
     "2022-01-05 23:14 UTC", "medium: the article ties the Jan 5 price jump to news that SPUT was raising funds; the raise day itself is not stated"),
    ("2022-02-10", "buying", "SPUT buys 500,000 lb",
     "Nasdaq (ETF Trends)", "https://www.nasdaq.com/articles/uranium-etfs-remain-strong-with-growing-energy-crisis",
     "undated page (late Feb/Mar 2022)", "medium: 'adding 500,000 lbs. on February 10'"),
    ("2022-02-25", "buying", "SPUT buys 1.4M lb, its biggest buying day of 2022 so far",
     "S&P Global Market Intelligence", "https://www.spglobal.com/market-intelligence/en/news-insights/articles/2022/3/uranium-buyers-ukraine-conflict-drive-spot-price-to-10-year-high-69251651",
     "2022-03-11 06:02 UTC", "medium: S&P says Feb 25 (a Friday); the Nasdaq/ETF Trends page says Feb 26 (a Saturday, so likely the report date). If it only became public after the close, the first session is 2022-02-28"),
    ("2023-09-08", "funding", "SPUT updates its ATM: up to US$125M more units to buy uranium",
     "GlobeNewswire", "https://www.globenewswire.com/news-release/2023/09/08/2740302/0/en/sprott-physical-uranium-trust-announces-updated-at-the-market-equity-program.html",
     "2023-09-08 14:59 ET", "high (during the session)"),
    ("2023-11-20", "funding", "SPUT updates its ATM: up to US$125M more units to buy uranium",
     "Sprott press release", "https://sprott.com/investment-strategies/exchange-listed-products/physical-commodity-funds/uranium/press-releases/sprott-physical-uranium-trust-announces-updated-at-the-market-equity-program/",
     "2023-11-20 (no time shown)", "high on the day, time unknown"),
    ("2024-01-04", "funding", "SPUT updates its ATM: up to US$1.0B more units to buy uranium",
     "GlobeNewswire", "https://www.globenewswire.com/news-release/2024/01/04/2803677/0/en/Sprott-Physical-Uranium-Trust-Announces-Updated-At-the-Market-Equity-Program.html",
     "2024-01-03 19:51 ET", "high: released after the Jan 3 close, so the first session is Jan 4"),
    ("2025-06-16", "funding", "SPUT announces US$100M bought deal, upsized the same morning to US$200M, to buy uranium",
     "Sprott press release", "https://sprott.com/investor-relations/press-releases/sprott-physical-uranium-trust-announces-us-100-million-bought-deal-financing/",
     "2025-06-16 (Monday morning)", "high; closed Jun 20 (same week)"),
    ("2025-09-19", "buying", "SPUT buys 450,000-500,000 lb on Friday, 950,000 lb that week",
     "The Deep Dive", "https://thedeepdive.ca/sprott-ramps-up-uranium-buying-to-highest-level-since-2023/",
     "2025-09", "high (calendar.json req-calendar-history)"),
    ("2025-10-01", "buying", "SPUT buys 400,000 lb on Wednesday; holdings ~72.4M lb",
     "MINING.COM", "https://www.mining.com/?p=1189732", "2025-10-02", "high (calendar.json thin_card-d35afdcdc5)"),
    ("2025-10-07", "buying", "SPUT buys 160,000 lb at US$80/lb on Tuesday",
     "FNArena", "https://fnarena.com/2025/10/14/uranium-week-price-frenzy-fades/", "2025-10-14", "high"),
    ("2025-12-09", "buying", "SPUT buys 100,000 lb at US$77/lb, back in the spot market",
     "FNArena", "https://fnarena.com/index.php/2025/12/16/uranium-week-sprott-buying-asx-upgrades/", "2025-12-16", "high"),
    ("2025-12-19", "buying", "SPUT buys 100,000 lb at US$81/lb after more capital raising",
     "FNArena", "https://fnarena.com/index.php/2026/01/20/uranium-week-2026-off-to-the-races/", "2026-01-20", "high"),
    ("2026-01-02", "buying", "SPUT buys 100,000 lb on Friday; Dec 30 buy of 50,000 lb falls in the same week",
     "MINING.COM", "https://www.mining.com/sprott-kicks-off-year-with-100000-lb-uranium-buy/", "2026-01-05", "high"),
    ("2026-01-08", "buying", "SPUT buys another 200,000 lb on Thursday; holdings ~75.2M lb",
     "MINING.COM", "https://www.mining.com/facebook-parent-sprott-continue-to-power-nuclear-revival",
     "2026-01-10 15:35", "medium-high: 'the trust on Thursday bought another 200,000 lb.' in an article dated Sat Jan 10 2026"),
    ("2026-01-22", "funding", "SPUT files final prospectus for up to US$2B of units over 25 months",
     "FNArena", "https://fnarena.com/index.php/2026/01/27/uranium-week-no-shortage-of-bullish-sentiment/", "2026-01-27", "high"),
    ("2026-01-26", "funding", "SPUT updates its ATM program to US$1.0B to buy uranium (500,000-1.4M lb buys on Jan 27 and Jan 29 the same week)",
     "Sprott press release", "https://sprott.com/investment-strategies/exchange-listed-products/physical-commodity-funds/uranium/press-releases/sprott-physical-uranium-trust-updates-its-at-the-market-equity-program/",
     "2026-01-26", "high"),
]


def main():
    ev = json.load(open(PATH))
    have = {(e.get("card"), e.get("ticker"), e.get("date")) for e in ev}
    add = 0
    for d, kind, title, src, url, pub, note in DAYS:
        for t in CORE:
            if d < START.get(t, "0000"):
                continue
            if ("sprott_buying", t, d) in have:
                continue
            ch = "" if t in FUEL else "; power name kept as a control (no direct channel from Sprott buying)"
            ev.append({"for": FOR, "card": "sprott_buying", "ticker": t, "date": d, "title": title, "url": url,
                       "source": src, "published": pub, "found_at": FOUND, "note": f"{kind}. {note}{ch}"})
            add += 1
    json.dump(ev, open(PATH, "w"), indent=1)
    print("added", add, "rows,", len(DAYS), "dates")


if __name__ == "__main__":
    main()
