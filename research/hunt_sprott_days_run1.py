"""Hunter, thin_card-d35afdcdc5 (sprott_purchase calendar card): add dated SPUT buying days to research/hunt/calendar.json.
Entries with an exact buying day are confirmed: true; week-only reports are confirmed: false (mechanics ignores them)."""
import json, datetime as dt, re, sys
sys.path.insert(0, ".")
P = "research/hunt/calendar.json"
FOR = "thin_card-d35afdcdc5"
NOW = sys.argv[1] if len(sys.argv) > 1 else dt.datetime.now().strftime("%Y-%m-%d %H:%M")
PL = ["Sprott Physical Uranium Trust", "Sprott Asset Management"]
TK = ["CCJ", "NXE", "UEC", "DNN", "UUUU"]
NM = "https://secure.northernminer.com/company/sprott-physical-uranium-trust/"
FN25 = "https://fnarena.com/index.php/2025/12/16/uranium-week-sprott-buying-asx-upgrades/"
FN26a = "https://fnarena.com/index.php/2026/01/20/uranium-week-2026-off-to-the-races/"
FN26b = "https://fnarena.com/2026/02/03/uranium-week-back-above-us100lb/"
FN26c = "https://fnarena.com/index.php/2026/01/27/uranium-week-no-shortage-of-bullish-sentiment/"
new = [
 ("2025-10-01", True, "Sprott trust (SPUT) bought 400,000 lb of U3O8 on Wednesday Oct 1 2025; holdings about 72.4M lb",
  "https://www.mining.com/?p=1189732",
  "mining.com 'Sprott adds again to physical uranium trust holdings': 'after buying 400,000 lb. of uranium oxide (U3O8) Wednesday'. Story dated Oct 2 2025 in the Northern Miner archive (" + NM + "), so Wednesday = Oct 1. Q3 2025 buying 'more than 2.3 million lb' (BMO)."),
 ("2025-12-09", True, "Sprott trust (SPUT) bought 100,000 lb at US$77/lb, back in the spot market (Tuesday Dec 9 2025)",
  FN25, "FNArena Uranium Week, Dec 16 2025 10:00 AEDT: SPUT 'stepped back into the U308 spot market on Tuesday last week, acquiring 100klbs at US$77/lb' (TradeTech-sourced). Tuesday last week = Dec 9."),
 ("2025-12-19", True, "Sprott trust (SPUT) bought 100,000 lb at US$81/lb after more capital raising (Friday Dec 19 2025)",
  FN26a, "FNArena, Jan 20 2026: 'purchasing 100klbs on December 19 at US$81/lb following additional capital raising'. The same page says SPUT 're-entered the market at year end', which ignores the Dec 9 buy reported by FNArena on Dec 16."),
 ("2025-12-30", True, "Sprott trust (SPUT) bought 50,000 lb (Tuesday Dec 30 2025); year-end holdings 74.8M lb",
  FN26a, "FNArena, Jan 20 2026: 'In the final trading week of 2025, SPUT acquired a further 100klbs at US$81.70, followed by another 50klbs on December 30.' Year end: 74.8M lb and US$58.9M cash."),
 ("2026-01-02", True, "Sprott trust (SPUT) bought 100,000 lb on Friday Jan 2 2026; holdings about 74.9M lb",
  "https://www.mining.com/sprott-kicks-off-year-with-100000-lb-uranium-buy/",
  "mining.com 'Sprott kicks off new year with 100,000-lb uranium buy': 'after it bought 100,000 lb. of the energy metal on Friday'. Story dated Jan 5 2026 (Northern Miner archive " + NM + "; IndexBox copy dated Jan 5 2026). 2025 purchases 8.67M lb, Q4 2025 2.86M lb (BMO)."),
 ("2026-01-22", True, "Sprott trust (SPUT) filed its final prospectus to sell up to US$2B of units over 25 months, proceeds to buy uranium",
  FN26c, "FNArena, Jan 27 2026: 'up to US$2bn ... with the final prospectus filed on January 22.' A financing day, not a purchase day. This fits the existing Jan 26 2026 entry (req-etf-mechanics): base shelf Jan 22 2026, ATM of US$1.0B drawn from it by the Jan 26 prospectus supplement."),
 ("2026-01-27", True, "Sprott trust (SPUT) bought 500,000-750,000 lb on Tuesday Jan 27 2026, its biggest first-quarter buy in three years",
  "https://www.northernminer.com/news/sprott-soars-on-500000-lb-uranium-buy/1003886971/",
  "Northern Miner, Jan 28 2026: 'purchased 500,000 lb. of uranium oxide (U3O8) on Tuesday'. FNArena (Feb 3 2026, TradeTech): 'acquire 750klbs in eight separate transactions' on Tuesday at US$89-91.37/lb. Amount disputed, day agrees."),
 ("2026-01-29", True, "Sprott trust (SPUT) bought about 1.4M lb at US$101-101.50/lb on Thursday Jan 29 2026 (2.5M lb that week)",
  FN26b, "FNArena, Feb 3 2026 (TradeTech section): 'Sprott re-entered the market on Thursday, acquiring 200klbs at US$101/lb and 1.2mlbs at US$101.50/lb'; 'purchase of 2.5mlbs last week'. Spot back above US$100. 2026 so far: US$435.1M raised, 3.3M lb bought."),
 # week-level only: not counted by mechanics (confirmed false)
 ("2022-02-25", False, "Sprott trust (SPUT) bought more than 1.5M lb in the week ended Feb 25 2022 (exact days not given)",
  "https://www.spglobal.com/market-intelligence/en/news-insights/articles/2022/4/uranium-prices-slump-14-on-slowdown-in-purchases-by-canadian-trust-69966241",
  "S&P Global, Apr 26 2022 (read from a page summary): 'more than 1.5 million pounds acquired in the week ended Feb. 25'. Week only, so confirmed false."),
 ("2022-04-22", False, "Sprott trust (SPUT) bought only 500,000 lb in the week ended Apr 22 2022 as cash ran short (trust at a discount since Apr 5)",
  "https://www.spglobal.com/market-intelligence/en/news-insights/articles/2022/4/uranium-prices-slump-14-on-slowdown-in-purchases-by-canadian-trust-69966241",
  "S&P Global, Apr 26 2022 (page summary): 500,000 lb in the week ended Apr 22; holdings 55.4M lb; spot down 14% as buying slowed. Week only."),
 ("2024-04-12", False, "Sprott trust (SPUT) bought 100,000 lb at US$88/lb in the week of Apr 8-12 2024 after moving to a premium",
  "https://fnarena.com/index.php/2024/04/16/uranium-week-much-to-discuss/",
  "FNArena, Apr 16 2024: purchase of 100,000lbs at US$88.00/lb 'later in the week'. Exact day not given; dated to the Friday. In 2024 SPUT had agreed with its regulator to buy no more than 9M lb a year in the spot market (Ciampaglia, sprott.com/insights/sprott-uranium-update-2024/)."),
 ("2024-10-18", False, "Sprott trust (SPUT) bought 200,000 lb in the week of Oct 14-18 2024 after raising funds (400,000 lb in the month before)",
  "https://fnarena.com/2024/10/22/uranium-week-battle-royal-shorts-versus-sprott/",
  "FNArena, Oct 22 2024: 'buying another 200,000lbs last week' on top of '400,000lbs acquired in the last month'. Week only."),
 ("2025-08-28", False, "Sprott trust (SPUT) bought 50,000 lb in the week of Aug 25 2025; Q3 purchases 1.2M lb so far",
  "https://www.mining.com/sprott-buys-50000-lb-for-5b-uranium-trust",
  "mining.com 'Sprott buys 50,000 lb for $5B uranium trust' (Aug 28 2025 per the Northern Miner archive): 'bought 50,000 lb. of the energy metal this week'. Day not given; dated to the report."),
 ("2025-12-31", False, "Sprott trust (SPUT) bought 100,000 lb at US$81.70 in the final trading week of 2025 (day not given)",
  FN26a, "FNArena, Jan 20 2026. Day not given; dated to the last session of the week."),
 ("2026-02-04", False, "Sprott trust (SPUT) bought 250,000 lb in the week of Feb 2 2026; holdings 78.4M lb, Q1 buying 3.65M lb",
  "https://www.mining.com/sprott-uranium-buying-hits-milestone-but-spot-price-falls",
  "mining.com 'Sprott uranium buying hits milestone but spot price falls' (Feb 4 2026 per the Northern Miner archive): 'this week bought 250,000 lb.'. Day not given; dated to the report. Spot fell to US$91.80 that Wednesday."),
]
c = json.load(open(P))
have = {(r.get("date"), r.get("what")) for r in c}
olddays = {r["date"] for r in c if r.get("confirmed") and re.search(r"Sprott.*(bought|purchas|buy)|SPUT.*(bought|purchas|buy)", r.get("what", ""), re.I)}
added = 0
for d, conf, what, src, note in new:
    if (d, what) in have:
        continue
    if conf and d in olddays:
        print("already a Sprott day:", d); continue
    c.append({"for": FOR, "date": d, "what": what, "players": PL, "tickers": TK, "source": src, "confirmed": conf, "note": note, "found_at": NOW})
    added += 1
json.dump(c, open(P, "w"), indent=1)
print("added", added)
