"""Hunter, Dec 2 2026 (21:09 ET run): Cameco (CCJ) insider SALES from 2025 on, found through SEC Form 144 notices and
FactSet/TipRanks SEDI mirrors, plus the Nov 23 2026 Denison director buy (Volker) now that a second source shows it.

Why: the 19:40 run's CCJ rows stopped in Dec 2024 (the only 2025-26 row was Aubin, Jun 25 2026), and it concluded that
Cameco insiders "stopped selling for about 18 months". That was wrong: the InsiderTrades/MarketBeat tables it read are
stale. CEO Tim Gitzel alone sold about C$36M between Dec 19 2025 and Mar 2 2026 (HL/FactSet director deals).
New source: Cameco insiders who sell on the NYSE (Solium Financial, the company's option/LTI broker) file SEC Form 144
under the issuer's CIK 1009001, with an EDGAR acceptance time. That is an official, timestamped first-public time.
NexGen and Denison: no Form 144 found (site:sec.gov search), so those stay on the SEDI mirrors.

Dating (no look-ahead):
 - a Form 144 accepted during market hours counts that session; after 16:00 ET, the next session;
 - otherwise SEDI's 5-calendar-day filing deadline: first session after trade + 5 days (latest possible public day),
   the same rule as research/hunt_canada_insider_sales.py; where both exist, the earlier.
One event per cluster (all trades within 5 calendar days of the cluster's first trade). Sell-to-cover ("tax related")
rows are left out: they are withholding on vesting, not a choice of moment. Exercise-and-sell rows are kept as sales,
as in the earlier passes. Never types returns.
Sessions: research sessions can't link the private price repo yet (Dec 2 2026), so this uses the NYSE holiday list
below; when data/daily is linked it uses officialdaily's CCJ sessions instead.
Run: python3 research/hunt_ccj_form144_sales.py   (re-runnable: skips rows already in research/hunt/events.json)
"""
import json, os, sys, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

P = os.path.join(ROOT, 'research', 'hunt', 'events.json')
AT = '2026-12-02 21:20'
HL = 'https://www.hl.co.uk/shares/shares-search-results/c/cameco-com-npv/director-deals'
TR = 'https://www.tipranks.com/stocks/ccj/insider-trading'
F144_SHOCKEY_MAY = 'https://www.sec.gov/Archives/edgar/data/1009001/000197974725000001/0001979747-25-000001-index.htm'
F144_GITZEL_JUN = 'https://www.sec.gov/Archives/edgar/data/1009001/000158838625000003/0001588386-25-000003-index.htm'
F144_VLA_JUN = 'https://www.sec.gov/Archives/edgar/data/1009001/000207388625000001/0002073886-25-000001-index.htm'
ST_GIRARD = 'https://www.stocktitan.net/sec-filings/CCJ/144-cameco-corporation-sec-filing-a5ce0fbec97b.html'
ST_SHOCKEY_SEP = 'https://www.stocktitan.net/sec-filings/CCJ/144-cameco-corp-sec-filing-a32a4a3ae01d.html'
ST_GITZEL_DEC = 'https://www.stocktitan.net/sec-filings/CCJ/144-cameco-corp-sec-filing-65f74eb9fb97.html'
ST_MOONEY_MAR = 'https://www.stocktitan.net/sec-filings/CCJ/144-cameco-corp-sec-filing-48ac3f7c5776.html'
SWS_DML = 'https://simplywall.st/stocks/ca/energy/tsx-dml/denison-mines-shares/ownership'
IS_DML = 'https://www.insiderscreener.com/en/company/denison-mines-corp'

NYSE_CLOSED = {'2025-01-01', '2025-01-09', '2025-01-20', '2025-02-17', '2025-04-18', '2025-05-26', '2025-06-19',
               '2025-07-04', '2025-09-01', '2025-11-27', '2025-12-25', '2026-01-01', '2026-01-19', '2026-02-16',
               '2026-04-03', '2026-05-25', '2026-06-19', '2026-07-03', '2026-09-07', '2026-11-26', '2026-12-25'}


def _sessions():
    try:
        import officialdaily
        c = officialdaily.load(['CCJ'], '2025-01-01', '2026-12-31', 'close')
        if c is not None and len(c) > 300:
            return [d.date() for d in c.index], 'officialdaily CCJ sessions'
    except Exception:
        pass
    d, out = dt.date(2025, 1, 1), []
    while d <= dt.date(2026, 12, 31):
        if d.weekday() < 5 and d.isoformat() not in NYSE_CLOSED:
            out.append(d)
        d += dt.timedelta(days=1)
    return out, 'NYSE holiday list (price files not linked in this session)'


SESSIONS, CAL = _sessions()


def on_or_after(day):
    return next(s for s in SESSIONS if s >= day)


def after(day):
    return next(s for s in SESSIONS if s > day)


def from_144(accepted):
    """EDGAR acceptance 'YYYY-MM-DD HH:MM' ET -> first session the notice could move the stock."""
    d, t = accepted.split()
    day = dt.date.fromisoformat(d)
    if t < '16:00' and day in SESSIONS:
        return day
    return after(day)


def money(v):
    return f'C${v/1e6:.1f}M' if v >= 1e6 else f'C${v/1e3:.0f}k'


# Each cluster: trades (date, who, shares, price C$ or None, value C$ or None, extra), Form 144 acceptance or None, urls
CLUSTERS = [
 {'trades': [('2025-05-27', 'SVP Heidi Shockey', 10030, None, None, 'option exercise and sale on the NYSE; Form 144 aggregate value US$835,900')],
  'f144': '2025-05-27 18:41', 'urls': [F144_SHOCKEY_MAY], 'extra': 'Form 144/A filed 2025-05-29 09:45.'},
 {'trades': [('2025-06-17', 'CEO Tim Gitzel', None, None, None, 'Form 144 proposed sale; size not read (the index page has no table; primary_doc.xml holds it)')],
  'f144': '2025-06-17 14:04', 'urls': [F144_GITZEL_JUN], 'extra': ''},
 {'trades': [('2025-06-20', 'reporting person Leontine van Leeuwen-Atkins', None, None, None, 'Form 144 proposed sale; size and relationship not read')],
  'f144': '2025-06-20 20:34', 'urls': [F144_VLA_JUN], 'extra': ''},
 {'trades': [('2025-09-10', 'officer Rachelle Girard', 500, None, None, 'LTI shares vested 2018-2019; Form 144 aggregate value US$39,735')],
  'f144': '2025-09-10 18:42', 'urls': [ST_GIRARD], 'extra': ''},
 {'trades': [('2025-09-15', 'SVP Heidi Shockey', 19460, None, None, 'option exercise and sale on the NYSE; Form 144 aggregate value US$1,680,000')],
  'f144': '2025-09-17 16:59', 'urls': [ST_SHOCKEY_SEP], 'extra': 'The Form 144 came 2 days after the approximate sale date.'},
 {'trades': [('2025-12-19', 'CEO Tim Gitzel', 50000, 125.54, 6277000, 'option/award related (HL); Form 144 aggregate value US$4,499,500')],
  'f144': '2025-12-19 19:00', 'urls': [ST_GITZEL_DEC, HL], 'extra': ''},
 {'trades': [('2026-01-02', 'CEO Tim Gitzel', 50000, 134.72, 6736000, 'option/award related'),
             ('2026-01-05', 'officer Ronald Liam Mooney', 4000, None, None, 'gross US$400,680, from the "sold in the past 3 months" box of his Mar 24 2026 Form 144'),
             ('2026-01-07', 'CEO Tim Gitzel', 25000, 142.11, 3552750, 'option/award related')],
  'f144': None, 'urls': [HL, ST_MOONEY_MAR], 'extra': 'No Form 144 seen for these; if EDGAR has one for Jan 2 (Gitzel filed his Dec 19 notice the same evening), the VM should redate to the session after it.'},
 {'trades': [('2026-03-02', 'CEO Tim Gitzel', 59423, 170.08, 10106696, 'two option/award-related lots, 34,919 and 24,504'),
             ('2026-03-03', 'President Markus Bopp', 792, 161.49, 127902, 'option/award related'),
             ('2026-03-03', 'VP Lloyd Rowson', 400, 161.50, 64600, 'regular market sale'),
             ('2026-03-04', 'VP Kevin Nagy', 836, 164.85, 137815, 'regular market sale')],
  'f144': None, 'urls': [HL], 'extra': 'Left out as sell-to-cover (tax related) on Mar 3: Candice Murray 170, Jill Johnson 229, Tim Shirkey 170 shares.'},
 {'trades': [('2026-03-09', 'SVP and CFO Grant Isaac', 15528, None, 2449542, 'options exercised and partly sold'),
             ('2026-03-09', 'senior officer Mark Leach', 6554, None, 1086252, 'two lots, 2,308 (partly sold) and 4,246 (fully sold) after option exercise'),
             ('2026-03-09', 'senior officer Cherise Grychowski', 1837, None, 289787, 'options exercised and partly sold'),
             ('2026-03-09', 'treasury director Leah Hipperson', 1761, None, 277798, 'options exercised and partly sold')],
  'f144': None, 'urls': [TR], 'extra': 'TipRanks shows the date without saying whether it is the trade or the filing date; dated as a trade date (latest possible). HL\'s FactSet list does not show these rows.'},
 {'trades': [('2026-03-24', 'Chief Legal Officer Ronald Liam Mooney', 2000, 149.00, 298000, 'LTI shares vested 2023-2024; Form 144 aggregate value US$216,080')],
  'f144': '2026-03-24 19:48', 'urls': [ST_MOONEY_MAR, HL], 'extra': 'TipRanks\' masked "SVP & Chief Legal Officer, Sell, 03/28/2026" row is probably the SEDI report of this sale.'},
 {'trades': [('2026-04-06', 'VP Tim Shirkey', 618, 152.64, 94332, 'regular market sale')],
  'f144': None, 'urls': [HL], 'extra': 'TipRanks shows a masked senior-officer sale dated 04/08/2026, probably this one.'},
]

events = []
for c in CLUSTERS:
    first = c['trades'][0][0]
    dl = dt.date.fromisoformat(first) + dt.timedelta(days=5)
    cands = [(after(dl), f'SEDI filing time not shown; 5-day deadline {dl.isoformat()}')]
    if c['f144']:
        cands.append((from_144(c['f144']), f'SEC Form 144 accepted {c["f144"]} ET'))
    day, why = min(cands, key=lambda p: p[0])
    vals = [t[4] for t in c['trades'] if t[4]]
    total = sum(vals) if len(vals) == len(c['trades']) else None
    names = sorted({t[1] for t in c['trades']})
    if len(c['trades']) == 1:
        t = c['trades'][0]
        size = (f' {t[2]:,} shares' if t[2] else ' (size not read)') + (f' at C${t[3]:.2f}' if t[3] else '') + (f' ({money(t[4])})' if t[4] else '')
        title = f'Cameco insider sale: {t[1]} sells{size}'
    else:
        title = f'Cameco insider sales: {len(names)} insiders sell ' + (money(total) if total else 'several lots') + \
                (f', trades {first} to {c["trades"][-1][0]}' if c['trades'][-1][0] != first else f', trades {first}')
    detail = '; '.join(f'{t[0]} {t[1]}' + (f' {t[2]:,}' if t[2] else '') + (f' at C${t[3]:.2f}' if t[3] else '') +
                       (f' ({money(t[4])})' if t[4] else '') + (f' [{t[5]}]' if t[5] else '') for t in c['trades'])
    ev = {'for': 'thin_card-insider_sale_no_plan', 'card': 'insider_sale_no_plan', 'ticker': 'CCJ', 'date': day.isoformat(),
          'type': 'insider_sale_no_plan', 'title': title[:200], 'url': c['urls'][0],
          'source': 'SEC Form 144 (EDGAR)' if c['f144'] else ('SEDI via HL/FactSet director deals' if c['urls'][0] == HL else 'SEDI via TipRanks'),
          'trade_date': first, 'published': f'{why}; dated {day.isoformat()} ({CAL})',
          'note': ('Canadian insider (SEDI); no 10b5-1 box and no automatic plan flagged, so treated as the insider\'s own timing. '
                   + detail + ('. ' + c['extra'] if c['extra'] else '') + ' Other sources: ' + ', '.join(c['urls'][1:]) if len(c['urls']) > 1 else
                   'Canadian insider (SEDI); no 10b5-1 box and no automatic plan flagged, so treated as the insider\'s own timing. '
                   + detail + ('. ' + c['extra'] if c['extra'] else '')),
          'found_at': AT}
    if total:
        ev['value_cad'] = total
    events.append(ev)

events.append({'for': 'thin_card-insider_open_market_buy', 'card': 'insider_open_market_buy', 'ticker': 'DNN',
               'date': after(dt.date(2026, 11, 27)).isoformat(), 'type': 'insider_open_market_buy',
               'title': 'Denison director Patricia Volker buys 56,000 shares at up to C$2.58 (C$144.5k) on 2026-11-23 (size conflicts between sources)',
               'url': SWS_DML, 'source': 'SEDI via Simply Wall St and insiderscreener', 'trade_date': '2026-11-23',
               'published': 'SEDI notification 2026-11-27 (insiderscreener); dated to the first session after it',
               'note': ('Two SEDI mirrors call it a purchase: Simply Wall St (Buy, 56,000 shares, max price C$2.58, C$144.5k) and '
                        'insiderscreener (B Purchase, 95,733 shares, notified 2026-11-27, but its price 245.22 and value C$4,689,187 are garbled). '
                        'TipRanks lists her last DNN transaction as Nov 28 2026 "Uninformative Sell" with no size. Direction 2 of 3, size unverified; '
                        'the C$2.58 price fits DML\'s late-Nov range (last close C$2.93 on Dec 2 per Simply Wall St). Her earlier buy: 20,000 at C$4.13 on 2026-06-11. '
                        'A SEDI read (VM) would settle it.'),
               'found_at': AT})

data = json.load(open(P))
have = {(e['ticker'], e['date'], e.get('card')) for e in data}
added = [e for e in events if (e['ticker'], e['date'], e['card']) not in have]
data += added
json.dump(data, open(P, 'w'), indent=1)
print('calendar:', CAL)
print('added', len(added), 'events.json now', len(data))
for e in added:
    print(e['ticker'], e['date'], e['trade_date'], e['card'][:14], '|', e['title'][:120])
