"""Hunter, Dec 2 2026: insider open-market buys for the Canadian SEDI filers (CCJ, NXE, DNN), which the bot's SEC Form 4
backfill (insiders.py) can't see, so card insider_open_market_buy had 0 examples for all three.
Source rows: SEDI code 10 ("acquisition or disposition in the public market") buys as republished by WealthAwesome
(source: SEDI) and InsiderTrades/MarketBeat tables. None of these pages shows the SEDI filing time, so each row is dated
at the LATEST possible first-public session: SEDI requires a filing within 5 calendar days of the trade, so the row is
dated to the first official session after trade + 5 days (no look-ahead; the early part of any reaction is lost).
Never types returns. Re-runnable: skips rows already in research/hunt/events.json. Run: python3 research/hunt_canada_insider_buys.py
"""
import json, os, sys, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import officialdaily

P = os.path.join(ROOT, 'research', 'hunt', 'events.json')
F, C, AT = 'thin_card-insider_open_market_buy', 'insider_open_market_buy', '2026-12-02 17:20'
WA_CCO = 'https://wealthawesome.com/insiders/cco-to'
WA_NXE = 'https://wealthawesome.com/insiders/nxe-to'
IT_CCO = 'https://www.insidertrades.com/cameco-co-ccoto-stock'
IT_DML = 'https://www.insidertrades.com/denison-mines-corp-dmlto-stock/'
IT_NXE = 'https://www.insidertrades.com/nexgen-energy-ltd-stock-1/'
MB_DML = 'https://www.marketbeat.com/stocks/TSE/DML/insider-trades/'

# (ticker, trade date, title, url, source, note)
rows = [
 ('CCJ', '2016-11-04', 'Cameco SVP and Chief Legal Officer Sean Quinn buys 5,000 shares at C$11.42 (C$57,100), SEDI code 10',
  WA_CCO, 'SEDI via WealthAwesome', 'Small officer buy. Quinn bought in the same early-March week in 2017, 2018 and 2019 (after the year-end results), so his buys look routine rather than timed; weak signal.'),
 ('CCJ', '2017-03-03', 'Cameco SVP Sean Quinn buys 1,667 shares at C$14.61 (C$24,359), SEDI code 10',
  WA_CCO, 'SEDI via WealthAwesome', 'Small, routine-looking annual early-March buy.'),
 ('CCJ', '2018-03-02', 'Cameco SVP Sean Quinn buys 6,681 shares at C$11.37 (C$75,968), SEDI code 10',
  WA_CCO, 'SEDI via WealthAwesome', 'Small, routine-looking annual early-March buy.'),
 ('CCJ', '2019-03-01', 'Cameco SVP Sean Quinn buys 10,104 shares at C$15.29 (C$154,499), SEDI code 10',
  WA_CCO, 'SEDI via WealthAwesome', 'Routine-looking annual early-March buy (largest of the four).'),
 ('CCJ', '2019-08-09', 'Cameco SVP Sean Quinn buys 860 shares at C$11.36-11.37 (C$9,772, two fills), SEDI code 10',
  WA_CCO, 'SEDI via WealthAwesome', 'Tiny; two fills the same day merged into one row.'),
 ('CCJ', '2024-08-02', 'Cameco director Catherine Gignac buys 5,500 shares at C$52.99 (C$291,418)',
  IT_CCO, 'SEDI via InsiderTrades/MarketBeat', 'Director buy during the Aug 2024 market sell-off; the only sizeable discretionary Cameco insider buy found 2016-2026. Code not shown on the page; MarketBeat\'s CCO FAQ counts it in "insiders have purchased 6,000 CCO shares in the last 24 months".'),
 ('CCJ', '2024-08-19', 'Cameco senior officer Cory Kos buys 500 shares at C$56.23 (C$28,115)',
  IT_CCO, 'SEDI via InsiderTrades/MarketBeat', 'Tiny; code not shown.'),
 ('NXE', '2020-01-31', 'NexGen director Richard Patricio buys 100,000 shares at C$1.38-1.39 (C$138,207, two fills), SEDI code 10',
  WA_NXE, 'SEDI via WealthAwesome', 'Director (and 10% holder per SEDI) buying near the stock\'s low; two fills merged.'),
 ('NXE', '2024-07-26', 'NexGen director Brad Wall buys 1,800 shares at C$8.87 (C$15,966)',
  IT_NXE, 'SEDI via InsiderTrades/MarketBeat', 'Tiny; code not shown (page has only Buy/Sell).'),
 ('DNN', '2024-08-12', 'Denison director David Cates buys 10,000 shares at C$2.10 (C$21,000)',
  IT_DML, 'SEDI via InsiderTrades/MarketBeat', 'Small director buy (Cates was then also president and CEO); code not shown.'),
 ('DNN', '2024-09-06', 'Denison director David Cates buys 10,000 shares at C$1.92 (C$19,200)',
  MB_DML, 'SEDI via MarketBeat/InsiderTrades', 'Small director buy; second in 4 weeks, so a two-buy cluster with Aug 12.'),
]

closes = officialdaily.load(['CCJ'], '2016-01-01', '2026-12-31', 'close')
sessions = [d.date() for d in closes.index]


def public_session(trade):
    deadline = dt.date.fromisoformat(trade) + dt.timedelta(days=5)
    for s in sessions:
        if s > deadline:
            return s.isoformat(), deadline.isoformat()
    raise SystemExit(f'no session after {deadline}')


ev = json.load(open(P))
have = {(e['ticker'], e['date'], e.get('card')) for e in ev}
added = 0
for t, trade, title, url, src, note in rows:
    day, deadline = public_session(trade)
    if (t, day, C) in have:
        continue
    ev.append({'for': F, 'card': C, 'ticker': t, 'date': day, 'type': 'insider_open_market_buy', 'title': title,
               'url': url, 'source': src, 'trade_date': trade,
               'published': f'SEDI filing time not shown; trade {trade}, filing deadline {deadline} (5 calendar days), '
                            f'so dated to the first session after the deadline ({day}), the latest possible first-public day',
               'note': note, 'found_at': AT})
    have.add((t, day, C))
    added += 1
json.dump(ev, open(P, 'w'), indent=1)
print('added', added, 'rows; events.json now', len(ev))
