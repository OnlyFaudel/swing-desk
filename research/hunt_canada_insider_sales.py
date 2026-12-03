"""Hunter, Dec 2 2026 (19:10 ET run): insider SALES outside a plan for the Canadian SEDI filers (CCJ, NXE, DNN).
The bot's SEC Form 4 backfill (insiders.py) can't see SEDI, so card insider_sale_no_plan had 0 examples for all three.
Window: trades from 2023-04-01 on, the same window insiders.events() uses for US sales (when the 10b5-1 box began).
Source rows: SEDI code 10 dispositions ("public market") as republished by WealthAwesome (source: SEDI), and Sell rows on
InsiderTrades/MarketBeat and insiderscreener. Canada has no 10b5-1 box; automatic disposition plans (ASDPs) are rare and
none of these pages flags one, so every sale is treated as the insider's own timing (stated in each note).
Dating (no look-ahead):
 - where insiderscreener shows the SEDI notification (filing) date, the event is the first session AFTER that date
   (filing time of day unknown, so an after-close filing can't leak);
 - otherwise SEDI's 5-calendar-day filing deadline: first session after trade + 5 days (latest possible public day).
Sales by different insiders a few days apart are one cluster (all trades within 5 calendar days of the cluster's first
trade): one event per cluster, dated from its earliest public day, the rest listed in the note. Sales under C$10k
standing alone are left out as noise. Never types returns. Re-runnable: skips rows already in research/hunt/events.json.
Also adds one DNN open-market buy (Volker, 2026-06-11) to insider_open_market_buy, dated by its notification date.
Run: python3 research/hunt_canada_insider_sales.py
"""
import json, os, sys, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import officialdaily

P = os.path.join(ROOT, 'research', 'hunt', 'events.json')
AT = '2026-12-02 19:40'
WA_CCO = 'https://wealthawesome.com/insiders/cco-to'
WA_NXE = 'https://wealthawesome.com/insiders/nxe-to'
WA_CUR = 'https://wealthawesome.com/insiders/people/leigh-robert-curyer-3307'
IT_CCO = 'https://www.insidertrades.com/cameco-co-ccoto-stock'
IT_CCO_A = 'https://www.insidertrades.com/alerts/tse-cco-insider-buying-and-selling-2024-04-05/'
IT_NXE = 'https://www.insidertrades.com/nexgen-energy-ltd-stock-1/'
IT_DML = 'https://www.insidertrades.com/denison-mines-corp-dmlto-stock/'
IT_DML_A = 'https://www.insidertrades.com/alerts/tse-dml-insider-buying-and-selling-2026-08-26/'
IS_DML = 'https://www.insiderscreener.com/en/company/denison-mines-corp'

# (ticker, trade date, notification date or None, insider and role, shares, price C$, value C$, url, extra)
S = [
 # Cameco (CCJ). IT table is cut at 2023-11-14; WA shows only Quinn's rows. MarketBeat's 12-month selling to 2025-09-05
 # (C$7.04M) equals the six Oct-Dec 2024 rows, and IT's 12 months to 2026-11-13 (C$44,559) is Aubin's sale alone.
 ('CCJ', '2023-06-02', None, 'SVP and CLO Sean Quinn', 50000, 40.35, 2017500, WA_CCO, 'exercise and sale: same-day 50,000 acquired at C$16.38 (options)'),
 ('CCJ', '2023-11-09', None, 'SVP and CLO Sean Quinn', 45550, 58.32, 2656476, WA_CCO, ''),
 ('CCJ', '2023-11-14', None, 'senior officer Dale Clark', 10000, 60.36, 603600, IT_CCO, ''),
 ('CCJ', '2023-11-17', None, 'senior officer Cherise Grychowski', 3536, 61.00, 215696, IT_CCO, ''),
 ('CCJ', '2023-11-20', None, 'senior officer Ronald Liam Mooney', 1000, 61.37, 61370, IT_CCO, ''),
 ('CCJ', '2023-11-30', None, 'senior officer Brian Reilly', 22500, 62.43, 1404675, IT_CCO, ''),
 ('CCJ', '2023-12-04', None, 'senior officer Leah Hipperson', 364, 62.74, 22837, IT_CCO, ''),
 ('CCJ', '2023-12-11', None, 'senior officer Scott McHardy', 23880, 61.50, 1468620, IT_CCO, ''),
 ('CCJ', '2024-02-20', None, 'senior officer Jonathan Huntington', 12333, 54.77, 675478, IT_CCO, ''),
 ('CCJ', '2024-02-28', None, 'CEO Tim Gitzel', 14815, 55.14, 816899, IT_CCO_A, ''),
 ('CCJ', '2024-04-01', None, 'SVP and CLO Sean Quinn', 50000, 63.25, 3162500, WA_CCO, ''),
 ('CCJ', '2024-04-03', None, 'CEO Tim Gitzel', 21546, 66.85, 1440350, IT_CCO_A, ''),
 ('CCJ', '2024-05-07', None, 'CEO Tim Gitzel', 50000, 71.16, 3558000, IT_CCO, ''),
 ('CCJ', '2024-05-07', None, 'SVP and CLO Sean Quinn', 52700, 71.20, 3752240, WA_CCO, ''),
 ('CCJ', '2024-05-09', None, 'CEO Tim Gitzel', 50000, 70.89, 3544500, IT_CCO, ''),
 ('CCJ', '2024-05-17', None, 'SVP and CLO Sean Quinn', 40000, 71.99, 2879600, WA_CCO, ''),
 ('CCJ', '2024-05-21', None, 'senior officer Dale Clark', 10000, 74.25, 742500, IT_CCO, ''),
 ('CCJ', '2024-05-28', None, 'senior officer Ronald Liam Mooney', 4000, 73.21, 292840, IT_CCO, ''),
 ('CCJ', '2024-05-30', None, 'SVP and deputy CFO Heidi Shockey', 20000, 73.92, 1478400, IT_CCO, ''),
 ('CCJ', '2024-05-30', None, 'director Jill Johnson', 1876, 76.00, 142576, IT_CCO, ''),
 ('CCJ', '2024-05-31', None, 'SVP and CLO Sean Quinn', 30000, 74.85, 2245500, WA_CCO, ''),
 ('CCJ', '2024-06-20', None, 'senior officer Brian Reilly', 28125, 71.27, 2004469, IT_CCO, ''),
 ('CCJ', '2024-10-04', None, 'senior officer Ronald Liam Mooney', 3400, 70.49, 239666, IT_CCO, ''),
 ('CCJ', '2024-11-15', None, 'senior officer Lisa Aitken', 2000, 75.19, 150380, IT_CCO, ''),
 ('CCJ', '2024-11-19', None, 'senior officer Brian Reilly', 14062, 79.98, 1124679, IT_CCO, ''),
 ('CCJ', '2024-11-21', None, 'SVP and CLO Sean Quinn', 13400, 83.63, 1120642, WA_CCO, ''),
 ('CCJ', '2024-11-25', None, 'senior officer Lisa Aitken', 1500, 81.17, 121755, IT_CCO, ''),
 ('CCJ', '2024-12-05', None, 'CEO Tim Gitzel', 50000, 85.66, 4283000, IT_CCO, ''),
 ('CCJ', '2026-06-25', None, 'insider Alexandre Aubin', 300, 148.53, 44559, IT_CCO, 'tiny; the only Cameco insider sale in the 12 months to 2026-11-13 per InsiderTrades'),
 # NexGen (NXE). Same-price rows across insiders on one day look like a dealer block sale, not separate market orders.
 ('NXE', '2023-05-30', None, 'CEO Leigh Curyer', 1350000, 5.33, 7195500, WA_NXE, 'exercise and sale: same-day exercise of 1,500,000 options at C$2.85 (WA Curyer page)'),
 ('NXE', '2023-05-30', None, 'director Richard Patricio', 375000, 5.33, 1998750, WA_NXE, ''),
 ('NXE', '2023-05-30', None, 'director Trevor Thiele', 450000, 5.33, 2398500, WA_NXE, ''),
 ('NXE', '2023-06-01', None, 'director Christopher McFadden', 230000, 5.33, 1225900, WA_NXE, ''),
 ('NXE', '2023-12-08', None, 'CEO Leigh Curyer', 300000, 8.92, 2676420, WA_NXE, 'exercise and sale: same-day exercise of 500,000 options at C$2.41'),
 ('NXE', '2023-12-08', None, 'director Richard Patricio', 150000, 8.92, 1338000, WA_NXE, ''),
 ('NXE', '2023-12-08', None, 'director Trevor Thiele', 200000, 8.92, 1784000, WA_NXE, ''),
 ('NXE', '2023-12-08', None, 'director Christopher McFadden', 120000, 8.92, 1070400, WA_NXE, ''),
 ('NXE', '2024-01-24', None, 'director Brad Wall', 500000, 10.20, 5099500, IT_NXE, 'InsiderTrades only; not in the WA table'),
 ('NXE', '2024-06-13', None, 'CEO Leigh Curyer', 650000, 9.65, 6272500, WA_NXE, 'options exercised 2024-06-05'),
 ('NXE', '2024-06-13', None, 'director Richard Patricio', 175000, 9.67, 1692285, WA_NXE, ''),
 ('NXE', '2024-06-13', None, 'director Christopher McFadden', 225000, 9.62, 2164500, WA_NXE, ''),
 ('NXE', '2024-06-13', None, 'director Trevor Thiele', 250000, 9.61, 2402500, WA_NXE, ''),
 ('NXE', '2024-07-12', None, 'director Brad Wall', 188000, 7.42, 1395336, IT_NXE, 'InsiderTrades only'),
 ('NXE', '2024-12-12', None, 'CEO Leigh Curyer', 1250000, 11.55, 14442875, WA_NXE, 'options exercised 2024-12-06'),
 ('NXE', '2024-12-12', None, 'director Christopher McFadden', 100000, 11.53, 1153000, WA_NXE, ''),
 ('NXE', '2024-12-12', None, 'director Richard Patricio', 70000, 11.57, 809774, WA_NXE, ''),
 ('NXE', '2024-12-12', None, 'director Trevor Thiele', 100000, 11.53, 1153000, WA_NXE, ''),
 ('NXE', '2025-08-12', None, 'CEO Leigh Curyer', 900000, 9.40, 8460000, WA_NXE, 'exercise and sale: same-day exercise of 1,100,000 options at C$1.80'),
 ('NXE', '2025-08-12', None, 'director Christopher McFadden', 220000, 9.40, 2068000, WA_NXE, ''),
 ('NXE', '2025-08-12', None, 'director Richard Patricio', 125000, 9.40, 1175000, WA_NXE, ''),
 ('NXE', '2025-12-02', None, 'CEO Leigh Curyer', 1500000, 12.83, 19245000, WA_NXE, 'exercise and sale: same-day exercise of 2,000,000 options at C$3.24'),
 ('NXE', '2025-12-02', None, 'director Christopher McFadden', 240000, 12.88, 3091200, WA_NXE, ''),
 ('NXE', '2025-12-03', None, 'director Richard Patricio', 113900, 12.63, 1438896, WA_NXE, 'two fills (73,000 at 12.53 and 40,900 at 12.81)'),
 ('NXE', '2025-12-05', None, 'director Richard Patricio', 36100, 13.27, 479076, WA_NXE, ''),
 ('NXE', '2026-05-28', None, 'CEO Leigh Curyer', 3000000, 16.19, 48570000, WA_NXE, 'options exercised 2026-05-12 and 05-14; biggest NXE insider sale found'),
 ('NXE', '2026-05-28', None, 'director Christopher McFadden', 270000, 16.19, 4371300, WA_NXE, ''),
 ('NXE', '2026-05-29', None, 'director Richard Patricio', 200000, 16.17, 3234000, WA_NXE, ''),
 # Denison (DNN). insiderscreener shows SEDI notification dates for 2026; earlier rows use the 5-day rule.
 ('DNN', '2023-11-10', None, 'then-CEO David Cates', 1600000, 2.17, 3472000, IT_DML, ''),
 ('DNN', '2024-11-11', None, 'senior officer Andrew Yackulic', 45500, 2.84, 129124, IT_DML, ''),
 ('DNN', '2026-01-02', '2026-02-05', 'director Laurie Sterritt', 96000, 4.10, 393274, IS_DML, 'filed late (notified 2026-02-05)'),
 ('DNN', '2026-01-14', '2026-01-18', 'director and executive David Cates', 315000, 4.82, 1518300, IS_DML, ''),
 ('DNN', '2026-01-14', '2026-01-16', 'senior officer Mary Joanne Smith', 21667, 4.86, 105243, IS_DML, ''),
 ('DNN', '2026-01-16', '2026-01-19', 'senior officer Elizabeth Sidle', 65000, 4.86, 315965, IS_DML, ''),
 ('DNN', '2026-01-19', '2026-01-21', 'senior officer Amanda Willett', 56667, 5.07, 287290, IS_DML, ''),
 ('DNN', '2026-01-19', '2026-01-22', 'senior officer Chad Sorba', 59666, 5.19, 309667, IS_DML, ''),
 ('DNN', '2026-01-19', '2026-01-22', 'senior officer Janna Switzer', 30000, 5.15, 154527, IS_DML, ''),
 ('DNN', '2026-01-19', '2026-01-20', 'senior officer Elizabeth Sidle', 747, 5.19, 3877, IS_DML, ''),
 ('DNN', '2026-01-22', '2026-01-26', 'senior officer Elizabeth Sidle', 32334, 5.37, 173672, IS_DML, ''),
 ('DNN', '2026-01-22', '2026-01-27', 'director David Neuburger', 4000, 5.40, 21600, IS_DML, ''),
 ('DNN', '2026-01-26', '2026-01-27', 'director David Neuburger', 69500, 5.43, 377385, IS_DML, ''),
 ('DNN', '2026-01-28', '2026-02-01', 'director and executive David Cates', 360000, 5.82, 2095200, IS_DML, ''),
 ('DNN', '2026-01-28', '2026-01-29', 'senior officer Mary Joanne Smith', 5000, 5.67, 28350, IS_DML, ''),
 ('DNN', '2026-01-29', '2026-01-29', 'senior officer Mary Joanne Smith', 10000, 5.86, 58641, IS_DML, ''),
 ('DNN', '2026-03-24', '2026-03-24', 'director Jennifer Traub', 76281, 4.72, 360046, IS_DML, ''),
 ('DNN', '2026-06-25', '2026-06-26', 'director Laurie Sterritt', 19800, 4.39, 86922, IT_DML, 'shares/price from InsiderTrades; insiderscreener price cell garbled; notification date from insiderscreener'),
 ('DNN', '2026-08-25', '2026-08-25', 'director Laurie Sterritt', 23000, 5.22, 120060, IT_DML_A, 'shares/price from the InsiderTrades alert; insiderscreener price cell garbled; notification date from insiderscreener'),
]

closes = officialdaily.load(['CCJ'], '2016-01-01', '2026-12-31', 'close')
sessions = [d.date() for d in closes.index]


def after(day):
    for s in sessions:
        if s > day:
            return s
    raise SystemExit(f'no session after {day}')


def public_day(trade, notif):
    if notif:
        return after(dt.date.fromisoformat(notif)), f'SEDI notification {notif} (insiderscreener)'
    dl = dt.date.fromisoformat(trade) + dt.timedelta(days=5)
    return after(dl), f'SEDI filing time not shown; 5-day filing deadline {dl.isoformat()}'


def money(v):
    return f'C${v/1e6:.1f}M' if v >= 1e6 else f'C${v/1e3:.0f}k'


events = []
for t in ('CCJ', 'NXE', 'DNN'):
    rows = sorted([r for r in S if r[0] == t], key=lambda r: r[1])
    clusters = []
    for r in rows:
        if clusters and dt.date.fromisoformat(r[1]) <= dt.date.fromisoformat(clusters[-1][0][1]) + dt.timedelta(days=5):
            clusters[-1].append(r)
        else:
            clusters.append([r])
    for c in clusters:
        total = sum(r[6] for r in c)
        if total < 10000:
            continue
        pubs = [public_day(r[1], r[2]) for r in c]
        day, why = min(pubs, key=lambda p: p[0])
        big = max(c, key=lambda r: r[6])
        names = sorted({r[3] for r in c})
        title = (f'{ {"CCJ": "Cameco", "NXE": "NexGen", "DNN": "Denison"}[t]} insider sale'
                 + (f's: {len(names)} insiders sell {money(total)}' if len(names) > 1 or len(c) > 1 else f': {big[3]} sells {big[4]:,} shares at C${big[5]:.2f} ({money(total)})')
                 + f', trades {c[0][1]}' + (f' to {c[-1][1]}' if c[-1][1] != c[0][1] else ''))
        detail = '; '.join(f'{r[1]} {r[3]} {r[4]:,} at C${r[5]:.2f} ({money(r[6])})' + (f' [{r[8]}]' if r[8] else '') for r in c)
        events.append({'for': 'thin_card-insider_sale_no_plan', 'card': 'insider_sale_no_plan', 'ticker': t,
                       'date': day.isoformat(), 'type': 'insider_sale_no_plan', 'title': title, 'url': big[7],
                       'source': 'SEDI code 10 via WealthAwesome/InsiderTrades/insiderscreener', 'trade_date': c[0][1],
                       'value_cad': total,
                       'published': f'{why}; dated to the first session after it ({day.isoformat()}), the latest possible first-public day',
                       'note': 'SEDI sale; Canada has no 10b5-1 box and no automatic plan is flagged, so treated as the insider\'s own timing. ' + detail,
                       'found_at': AT})

events.append({'for': 'thin_card-insider_open_market_buy', 'card': 'insider_open_market_buy', 'ticker': 'DNN',
               'date': after(dt.date(2026, 6, 15)).isoformat(), 'type': 'insider_open_market_buy',
               'title': 'Denison director Patricia Volker buys 20,000 shares at C$4.13 (C$82,600)', 'url': IS_DML,
               'source': 'SEDI via insiderscreener', 'trade_date': '2026-06-11',
               'published': 'SEDI notification 2026-06-15 (insiderscreener); dated to the first session after it',
               'note': 'Director open-market purchase. A second Volker buy (2026-11-23, notified 2026-11-27, 95,733 shares, value shown C$4,689,187) is NOT added: its price cell (245.22) contradicts its value, so the size is unverified.',
               'found_at': AT})

ev = json.load(open(P))
have = {(e['ticker'], e['date'], e.get('card')) for e in ev}
added = [e for e in events if (e['ticker'], e['date'], e['card']) not in have]
ev += added
json.dump(ev, open(P, 'w'), indent=1)
from collections import Counter
print('added', len(added), Counter((e['card'], e['ticker']) for e in added), 'events.json now', len(ev))
for e in added:
    print(e['ticker'], e['date'], e['card'][:14], e['title'][:110])
