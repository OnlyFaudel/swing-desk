"""The official event calendar, a card for every upcoming event, and pre-registered, graded expectations (Faudel, Dec 2
2026: "A known event is a research question, not a shrug." Missed: asked "you guys are taking into account the gdp tmr
right?", the team agreed there was a GDP release on Dec 3 and promised to "watch SPY closely for 5 days". BEA's schedule
had no GDP release that day; the next one is Dec 23, 8:30 AM.)

1. Calendar, from official sources only, with the exact date and time (New York), never a guess:
   GDP and personal income/PCE (BEA's own calendar file), jobs, CPI, PPI and JOLTS (BLS dates as published on the St. Louis
   Fed's FRED calendar, since bls.gov refuses scripts), the Fed's meetings and minutes (federalreserve.gov), EIA's weekly
   gas storage and petroleum reports (EIA's schedules with their holiday exceptions), Treasury auctions (TreasuryDirect),
   weekly jobless claims (Labor Department, Thursdays 8:30 AM), plus our earnings dates, licensing milestones and index
   dates (monthly options expiry, S&P quarterly rebalances). Rebuilt every evening; a source that returns nothing is
   flagged, not filled in.
2. A card for every upcoming event: what our stocks did on past releases of that kind (the uranium miners, the
   power producers, the S&P), split by surprise where a free official estimate exists (GDP: the Atlanta Fed's GDPNow,
   final nowcast vs BEA's advance estimate), what the options market prices for the day (the bot adds it on the VM), and
   a verdict from a test with the luck bar: trade, hedge or nothing. "Nothing" comes from the test, never from "no rule".
3. Pre-registered: every event tomorrow gets the team's expectations as probabilities in the 8:45 PM post (the miners up
   on the day; a bigger day than normal), graded by code the next evening (Brier score in the Saturday report).
"""
import datetime as dt
import html as _html
import json
import math
import os
import re
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "memory", "events.json")
CARDS = os.path.join(ROOT, "memory", "event_cards.json")
EXPECT = os.path.join(ROOT, "memory", "event_expectations.json")
GDPNOW_CACHE = os.path.join(ROOT, "memory", "gdpnow_track.json")
NOWCAST_LOG = os.path.join(ROOT, "memory", "cleveland_nowcast.json")  # each day's reading, kept: the surprise split needs them
# The Cleveland Fed's inflation nowcast: CPI, core CPI, PCE and core PCE for the months not yet released, updated each
# business day. The page shows only the open months, no history, so the desk keeps its own record from Dec 3 2026.
NOWCAST_PAGE = "https://www.clevelandfed.org/indicators-and-data/inflation-nowcasting"
# The chart data files the page references (nowcast_month.json: every day's nowcast for every month since 2013-07, with
# the actual at its release): raw copies on the VM's disk only (bigdata/ is not committed; ~7 MB a copy), the parsed
# record of final nowcast vs actual in NOWCAST_LOG "history".
NOWCAST_CHARTS = os.path.join(ROOT, "bigdata", "cleveland_nowcast_charts")

BEA_ICS = "https://www.bea.gov/news/schedule/ics/online-calendar-subscription.ics"
BEA_PAGE = "https://www.bea.gov/news/schedule"
FOMC = "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"
TD_UPCOMING = "https://www.treasurydirect.gov/TA_WS/securities/upcoming?format=json"
NGS = "https://ir.eia.gov/ngs/schedule.html"
WPSR = "https://www.eia.gov/petroleum/supply/weekly/schedule.php"
FRED_CAL = "https://fred.stlouisfed.org/releases/calendar?rid={rid}&y={y}"
FRED_RIDS = {50: ("jobs", "Jobs report (BLS Employment Situation)"), 10: ("cpi", "CPI inflation (BLS)"),
             46: ("ppi", "PPI producer prices (BLS)"), 192: ("jolts", "Job openings, JOLTS (BLS)")}
GDPNOW_XLSX = ("https://www.atlantafed.org/-/media/Project/Atlanta/FRBA/Documents/research-and-data/data/gdpnow/"
               "GDPTrackingModelDataAndForecasts.xlsx")
GDPNOW_PAGE = "https://www.atlantafed.org/research-and-data/data/gdpnow"
CLAIMS_SRC = "https://www.dol.gov/ui/data.pdf"
STEO = "https://www.eia.gov/outlooks/steo/release_schedule.php"
EPM = "https://www.eia.gov/electricity/monthly/"
FRED_GDP = "https://fred.stlouisfed.org/series/A191RL1Q225SBEA"
ALFRED = "https://alfred.stlouisfed.org/series/downloaddata?seid={sid}"
TD_PAST = "https://www.treasurydirect.gov/TA_WS/securities/auctioned?format=json&type={type}&pagesize=250"
SEED = os.path.join(ROOT, "research", "events", "history_seed.json")
REQUESTS = os.path.join(ROOT, "research", "events", "requests.json")  # written by the agents (through git)
VM_REQUESTS = os.path.join(ROOT, "memory", "event_requests.json")  # written by the bot when Faudel asks about an event
IMPROVER_REQ = os.path.join(ROOT, "memory", "improver_requests.json")  # misses and queued tests, read by the Improver

GROUPS = {"uranium miners": ["CCJ", "UEC", "DNN", "UUUU", "NXE"], "power producers": ["VST", "CEG", "TLN"], "S&P 500": ["SPY"]}
IMPORTANT = {"gdp", "pce", "jobs", "cpi", "ppi", "fomc", "fomc_minutes", "eia_gas", "eia_steo", "eia_power", "auction_long",
             "earnings", "license", "index"}
MIN_N = 8  # past releases needed before a card's test counts
RUN_AT = dt.time(20, 15)  # after the evening data jobs and the Improver's 7:07 PM run, before the 8:45 PM pre-open post
DONE = os.path.join(ROOT, "research", "improver", "events_done.json")  # the Improver marks queue items done here
FAMILY = "event_cards"
MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august", "september",
                                      "october", "november", "december"], 1)}


# ---------------------------------------------------------------------------------------------------- time helpers
def _ny():
    from zoneinfo import ZoneInfo
    return ZoneInfo("America/New_York")


def et(y, m, d, hh=None, mm=0):
    """An ISO New York time ("2026-12-04T08:30") or a date alone when the time isn't published."""
    return f"{y:04d}-{m:02d}-{d:02d}" + (f"T{hh:02d}:{mm:02d}" if hh is not None else "")


def _clock(s):
    """'10:30 a.m.' / '1:00 PM' / '7:30 am' -> (h, m)."""
    m = re.search(r"(\d{1,2}):(\d{2})\s*([ap])\.?\s*m", s, re.I)
    if not m:
        return None
    h, mi = int(m.group(1)) % 12, int(m.group(2))
    return h + (12 if m.group(3).lower() == "p" else 0), mi


def _text(page):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", page or "", flags=re.S | re.I)
    t = _html.unescape(re.sub(r"<[^>]+>", " | ", t))
    return re.sub(r"(\s*\|\s*)+", " | ", t)


def _date(s):
    m = re.search(r"([A-Za-z]+)\.?\s+(\d{1,2}),\s*(\d{4})", s)
    if not m or m.group(1).lower() not in MONTHS:
        return None
    return dt.date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2)))


def _get(url, binary=False, timeout=40):
    contact = (os.environ.get("SEC_CONTACT_EMAIL") or "").strip() or "OnlyFaudel@users.noreply.github.com"
    req = urllib.request.Request(url, headers={"User-Agent": f"swing-desk research ({contact})", "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        b = r.read()
    return b if binary else b.decode("utf-8", "ignore")


# ---------------------------------------------------------------------------------------------------- official sources
def parse_ics(text):
    """[{"title", "when": ISO New York time}] from an iCalendar file (BEA's)."""
    lines, out, cur = [], [], None
    for ln in (text or "").replace("\r\n", "\n").split("\n"):
        if ln.startswith((" ", "\t")) and lines:
            lines[-1] += ln[1:]
        else:
            lines.append(ln)
    for ln in lines:
        if ln.startswith("BEGIN:VEVENT"):
            cur = {}
        elif ln.startswith("END:VEVENT") and cur is not None:
            if cur.get("title") and cur.get("when"):
                out.append(cur)
            cur = None
        elif cur is not None and ln.startswith("SUMMARY"):
            cur["title"] = ln.split(":", 1)[1].replace("\\,", ",").strip()
        elif cur is not None and ln.startswith("DTSTART"):
            v = ln.split(":", 1)[1].strip()
            try:
                if v.endswith("Z"):
                    u = dt.datetime.strptime(v, "%Y%m%dT%H%M%SZ").replace(tzinfo=dt.timezone.utc).astimezone(_ny())
                    cur["when"] = u.strftime("%Y-%m-%dT%H:%M")
                else:
                    cur["when"] = dt.datetime.strptime(v[:15], "%Y%m%dT%H%M%S").strftime("%Y-%m-%dT%H:%M")
            except ValueError:
                pass
    return out


def bea(text):
    """GDP (every estimate) and personal income and outlays (PCE inflation) from BEA's calendar file."""
    out = []
    for e in parse_ics(text):
        t = e["title"]
        low = t.lower()
        if re.match(r"(gdp|gross domestic product)\b", low) and not re.match(r"(gdp|gross domestic product) (by|for) ", low):
            stage = next((s for s in ("advance", "second", "third", "initial", "updated") if s in low), "")
            q = re.search(r"(\d)(?:st|nd|rd|th) quarter(?: and year)? (\d{4})", low)
            name = f"GDP, {stage + ' estimate' if stage else 'release'}" + (f" for Q{q.group(1)} {q.group(2)}" if q else f": {t[:90]}")
            out.append({"kind": "gdp", "stage": stage, "title": name + " (BEA)", "when": e["when"], "source": BEA_ICS, "bea_title": t[:160]})
        elif low.startswith("personal income and outlays"):
            out.append({"kind": "pce", "title": f"PCE inflation and spending, {t.split(',', 1)[-1].strip()[:40]} (BEA)", "when": e["when"],
                        "source": BEA_ICS, "bea_title": t[:160]})
    return out


def fomc(page):
    """Each meeting's decision (2:00 PM statement, 2:30 PM press conference) and its minutes: the published release date
    when the Fed has given it, otherwise three weeks after the decision at 2:00 PM (the Fed's practice), marked so."""
    t = _text(page)
    out = []
    for ym in re.finditer(r"(\d{4}) FOMC Meetings", t):
        y = int(ym.group(1))
        nxt = re.search(r"\d{4} FOMC Meetings", t[ym.end():])
        sect = t[ym.end(): ym.end() + nxt.start()] if nxt else t[ym.end():]
        for m in re.finditer(r"\| ([A-Z][a-z]+)(?:/([A-Z][a-z]+))? \| (\d{1,2})-(\d{1,2})(\*?)", sect):
            mon = (m.group(2) or m.group(1)).lower()  # "December", or "Jan/Feb" for a meeting that spans two months
            mon = next((k for k in MONTHS if k.startswith(mon[:3])), None)
            if not mon:
                continue
            try:
                last = dt.date(y, MONTHS[mon], int(m.group(4)))
            except ValueError:
                continue
            sep = bool(m.group(5))
            out.append({"kind": "fomc", "title": f"Fed decision ({'with projections, ' if sep else ''}statement 2:00 PM, press conference 2:30 PM)",
                        "when": et(last.year, last.month, last.day, 14, 0), "source": FOMC})
            tail = sect[m.end(): m.end() + 400]
            rel = re.search(r"Released ([A-Za-z]+ \d{1,2}, \d{4})", tail)
            stop = re.search(r"\| [A-Z][a-z]+(?:/[A-Z][a-z]+)? \| \d{1,2}-\d{1,2}", tail)
            if rel and (not stop or rel.start() < stop.start()):
                d = _date(rel.group(1))
                out.append({"kind": "fomc_minutes", "title": "Fed minutes (2:00 PM)", "when": et(d.year, d.month, d.day, 14, 0), "source": FOMC})
            else:
                d = last + dt.timedelta(days=21)
                out.append({"kind": "fomc_minutes", "title": "Fed minutes (2:00 PM; date by the Fed's three-week practice, not yet posted)",
                            "when": et(d.year, d.month, d.day, 14, 0), "source": FOMC, "time_rule": True})
    return out


def fred_calendar(page, kind, title):
    """BLS releases as listed on FRED's calendar (Central time on the page, shown here in New York time)."""
    out = []
    for m in re.finditer(r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday) ([A-Za-z]+ \d{2}, \d{4}) \| (?:Updated \| )?"
                         r"(\d{1,2}:\d{2} [ap]m)", _text(page)):
        d, c = _date(m.group(1)), _clock(m.group(2))
        if d and c:
            out.append({"kind": kind, "title": title, "when": et(d.year, d.month, d.day, c[0] + 1, c[1]), "source": "FRED release calendar (BLS dates)"})
    return out


def eia_weekly(page, kind, title, weekday, start, end):
    """EIA's weekly reports: the standard day at 10:30 AM, moved where EIA's schedule lists a holiday exception."""
    t = _text(page)
    moved = {}
    for m in re.finditer(r"([A-Z][a-z]+ \d{1,2}, \d{4})(?: \| ([A-Z][a-z]+ \d{1,2}, \d{4}))?(?: - \| \(Updated\))? \| "
                         r"(Monday|Tuesday|Wednesday|Thursday|Friday) \| (\d{1,2}:\d{2} [ap]\.m\.)", t):
        alt = _date(m.group(2) or m.group(1))
        c = _clock(m.group(4))
        if not alt or not c:
            continue
        std = alt - dt.timedelta(days=alt.weekday() - weekday)  # the standard day of that week
        moved[std] = (alt, c)
    out = []
    d = start + dt.timedelta(days=(weekday - start.weekday()) % 7)
    while d <= end:
        alt, c = moved.get(d, (d, (10, 30)))
        out.append({"kind": kind, "title": title, "when": et(alt.year, alt.month, alt.day, *c), "source": NGS if kind == "eia_gas" else WPSR})
        d += dt.timedelta(days=7)
    return out


def eia_steo(page):
    """EIA's Short-Term Energy Outlook (power and gas demand and prices): the dates on EIA's release schedule; EIA releases it
    between 12:00 and 12:15 PM."""
    t = _text(page)
    i = t.find("Release date | Notes")
    seg = t[i:] if i >= 0 else ""
    j = seg.find("About the")
    seg = seg[:j] if j > 0 else seg
    return [{"kind": "eia_steo", "title": "EIA Short-Term Energy Outlook (power and gas forecasts, noon to 12:15 PM)",
             "when": et(int(m.group(3)), int(m.group(1)), int(m.group(2)), 12, 0), "source": STEO}
            for m in re.finditer(r"(\d{2})/(\d{2})/(\d{4})", seg)]


def eia_power(page):
    """EIA's Electric Power Monthly: this issue's and the next issue's dates as EIA's page lists them (EIA publishes no time)."""
    t = _text(page)
    out = []
    for lab in (r"(?<!Next )Release Date", r"Next Release Date"):
        m = re.search(lab + r": \| ([A-Z][a-z]+ \d{1,2}, \d{4})", t)
        d = _date(m.group(1)) if m else None
        if d:
            out.append({"kind": "eia_power", "title": "EIA Electric Power Monthly (power generation, sales and prices; time not published)",
                        "when": et(d.year, d.month, d.day), "source": EPM})
    return out


def treasury(rows):
    """Upcoming auctions: the competitive bids close at the listed time (11:30 AM for bills, 1:00 PM for notes and bonds)."""
    out = []
    for r in rows or []:
        d, c = str(r.get("competitiveAuctionCloseDate") or r.get("auctionDate") or "")[:10], _clock(str(r.get("competitiveAuctionCloseTime") or ""))
        if not d:
            continue
        y, mo, da = (int(x) for x in d.split("-"))
        typ, term = str(r.get("securityType") or ""), str(r.get("securityTerm") or "")
        long_ = typ in ("Note", "Bond") or "TIPS" in typ
        out.append({"kind": "auction_long" if long_ else "auction_bill", "title": f"Treasury {term} {typ.lower()} auction",
                    "when": et(y, mo, da, *(c or (13, 0) if long_ else c or (11, 30))), "source": "https://www.treasurydirect.gov/auctions/upcoming/"})
    return out


def claims(start, end, is_holiday=None):
    """Weekly jobless claims: Thursdays 8:30 AM; the Labor Department moves them a day earlier when Thursday is a holiday."""
    out = []
    d = start + dt.timedelta(days=(3 - start.weekday()) % 7)
    while d <= end:
        r = d - dt.timedelta(days=1) if is_holiday and is_holiday(d) else d
        out.append({"kind": "claims", "title": "Weekly jobless claims (Labor Department)", "when": et(r.year, r.month, r.day, 8, 30),
                    "source": CLAIMS_SRC, "time_rule": True})
        d += dt.timedelta(days=7)
    return out


def third_friday(y, m):
    d = dt.date(y, m, 1)
    return d + dt.timedelta(days=(4 - d.weekday()) % 7 + 14)


def index_dates(start, end):
    out = []
    y, m = start.year, start.month
    while dt.date(y, m, 1) <= end:
        f = third_friday(y, m)
        if start <= f <= end:
            if m in (3, 6, 9, 12):
                out.append({"kind": "index", "title": "S&P quarterly rebalance and quarterly options expiry (effective after the close)",
                            "when": et(f.year, f.month, f.day, 16, 0), "source": "S&P Dow Jones Indices rules: third Friday of Mar/Jun/Sep/Dec"})
            else:
                out.append({"kind": "opex", "title": "Monthly options expiry", "when": et(f.year, f.month, f.day, 16, 0),
                            "source": "Options Clearing Corp: third Friday"})
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def ours(today, days=45):
    """Our own: announced or estimated earnings dates and dated licensing milestones."""
    out = []
    try:
        import earnings_dates
        doc = earnings_dates._load()
        for t in sorted(set(earnings_dates.TICKERS)):
            n = earnings_dates.next_date(t, today, doc)
            if n and n["how"] == "announced" and str(today) <= n["date"] <= str(today + dt.timedelta(days=days)):
                out.append({"kind": "earnings", "title": f"{t} earnings (date announced by the company)", "when": n["date"],
                            "source": n["detail"][:120], "tickers": [t]})
    except Exception as e:
        out.append({"kind": "error", "title": f"earnings dates unreadable ({type(e).__name__})", "when": str(today), "source": ""})
    try:
        import licenses
        for m in licenses.dated(days, today):
            out.append({"kind": "license", "title": m["what"][:140], "when": m["date"], "source": "research/licensing/calendar.json",
                        "tickers": [m["ticker"]] if m.get("ticker") else [], "lkind": m.get("lkind")})
    except Exception as e:
        out.append({"kind": "error", "title": f"licensing calendar unreadable ({type(e).__name__})", "when": str(today), "source": ""})
    return out


def build(today=None, days=60, fetch=_get, is_holiday=None):
    """The calendar from every source; each source's count in health (zero = flagged, never guessed)."""
    today = today or dt.date.today()
    end = today + dt.timedelta(days=days)
    ev, health = [], {}

    def take(name, fn):
        try:
            got = fn()
            health[name] = {"ok": bool(got), "n": len(got)}
            ev.extend(got)
        except Exception as e:
            health[name] = {"ok": False, "n": 0, "error": f"{type(e).__name__}: {str(e)[:100]}"}

    take("BEA (GDP, PCE)", lambda: bea(fetch(BEA_ICS)))
    take("Fed (meetings, minutes)", lambda: fomc(fetch(FOMC)))
    for rid, (kind, title) in FRED_RIDS.items():
        take(f"BLS via FRED: {kind}", lambda rid=rid, kind=kind, title=title: sum(
            (fred_calendar(fetch(FRED_CAL.format(rid=rid, y=y)), kind, title) for y in range(today.year, end.year + 1)), []))
    take("EIA gas storage", lambda: eia_weekly(fetch(NGS), "eia_gas", "EIA natural gas storage report", 3, today - dt.timedelta(days=7), end))
    take("EIA petroleum status", lambda: eia_weekly(fetch(WPSR), "eia_oil", "EIA weekly petroleum status report", 2, today - dt.timedelta(days=7), end))
    take("EIA energy outlook", lambda: eia_steo(fetch(STEO)))
    take("EIA power monthly", lambda: eia_power(fetch(EPM)))
    take("Treasury auctions", lambda: treasury(json.loads(fetch(TD_UPCOMING))))
    take("Jobless claims", lambda: claims(today, end, is_holiday))
    take("Index and options dates", lambda: index_dates(today, end))
    take("Our earnings and licensing", lambda: ours(today, days))
    seen, out, past = set(), [], []
    for e in sorted(ev, key=lambda e: e["when"]):
        if e.get("kind") == "error":
            continue
        k = (e["kind"], e["when"], e["title"][:60])
        if k in seen:
            continue
        seen.add(k)
        tag = f"-{e['title']}" if e["kind"] in ("auction_bill", "auction_long", "earnings", "license") else ""  # several a day
        e["id"] = re.sub(r"[^a-z0-9]+", "-", f"{e['kind']}-{e['when']}{tag}".lower()).strip("-")[:90]
        e["time_known"] = "T" in e["when"]
        e["important"] = e["kind"] in IMPORTANT
        (out if e["when"][:10] >= str(today) else past).append(e)
    out = [e for e in out if e["when"][:10] <= str(end)]
    return {"built": str(today), "events": out, "past": past, "health": health}


def read_calendar(path=None):
    """The saved calendar as the team may use it: without an 'earnings date announced by the company' whose source is a
    headline about another company (Dec 5 2026: "LEU earnings Dec 10" came from "UEC Gears Up to Report Q1 Earnings";
    earnings_dates.names_company). The next evening build no longer writes such a row; this covers the file until then."""
    cal = json.load(open(path or OUT))
    try:
        import earnings_dates
        cal["events"] = [e for e in cal.get("events") or []
                         if not (e.get("kind") == "earnings" and e.get("tickers")
                                 and not earnings_dates.names_company(e["tickers"][0], e.get("source")))]
    except Exception as e:
        print("calendar earnings check", type(e).__name__, str(e)[:120])
    return cal


def upcoming(cal, start, days=7, important_only=False):
    a, b = str(start), str(start + dt.timedelta(days=days))
    return [e for e in (cal or {}).get("events") or [] if a <= e["when"][:10] < b and (e.get("important") or not important_only)]


# ---------------------------------------------------------------------------------------------------- history and cards
def gdpnow_track(fetch=_get):
    """[{"release", "quarter", "gdpnow", "actual", "surprise"}]: the Atlanta Fed's final nowcast before each advance
    estimate vs BEA's advance estimate (their TrackRecord sheet). Releases whose date isn't a real release day are dropped."""
    import io
    import pandas as pd
    tr = pd.read_excel(io.BytesIO(fetch(GDPNOW_XLSX, binary=True)), sheet_name="TrackRecord")
    cols = {str(c).lower(): c for c in tr.columns}
    q = next(cols[c] for c in cols if c.startswith("quarter"))
    f = next(cols[c] for c in cols if c.startswith("model forecast"))
    a = next(cols[c] for c in cols if c.startswith("bea") and "advance" in c)
    r = next(cols[c] for c in cols if c.startswith("release date"))
    out = []
    for _, row in tr.iterrows():
        if pd.isna(row[q]) or pd.isna(row[r]) or pd.isna(row[f]) or pd.isna(row[a]):
            continue
        rel, qq = pd.Timestamp(row[r]).date(), pd.Timestamp(row[q]).date()
        if rel <= qq:  # a release date on or before the quarter's end is a typo in the sheet: skip it
            continue
        out.append({"release": str(rel), "quarter": str(qq), "gdpnow": round(float(row[f]), 2), "actual": round(float(row[a]), 2),
                    "surprise": round(float(row[a]) - float(row[f]), 2)})
    return sorted(out, key=lambda x: x["release"])


def gdpnow_latest(fetch=_get):
    """(date, nowcast %) of the latest GDPNow nowcast (CurrentQtrEvolution sheet)."""
    import io
    import pandas as pd
    ce = pd.read_excel(io.BytesIO(fetch(GDPNOW_XLSX, binary=True)), sheet_name="CurrentQtrEvolution")
    ce = ce[["Date", "GDP*"]].dropna()
    if not len(ce):
        return None
    return str(pd.Timestamp(ce.iloc[-1]["Date"]).date()), round(float(ce.iloc[-1]["GDP*"]), 2)


def parse_inflation_nowcast(text, today):
    """{"mom": {"2026-11": {"cpi", "core_cpi", "pce", "core_pce", "updated"}}, "yoy": {...}} from the Cleveland Fed's page.
    Works on the page's HTML tables and on the same tables as text with | between cells. A blank cell (the page: "the
    actual data ... have already been released") is None. Raises ValueError when no month row is found."""
    import html as _html
    t = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", text or "")
    if re.search(r"(?i)</t[dh]\s*>", t):  # HTML: a row usually runs over several lines, so only tags end a line
        t = re.sub(r"\s+", " ", t)
    t = re.sub(r"(?i)</t[dh]\s*>", "|", t)
    t = re.sub(r"(?i)</(tr|h[1-6]|p|caption|div|table)\s*>|<br\s*/?>", "\n", t)
    t = _html.unescape(re.sub(r"<[^>]+>", " ", t)).replace("\u2212", "-").replace("\xa0", " ")
    out, sec = {"mom": {}, "yoy": {}}, None
    num = lambda c: float(c) if re.fullmatch(r"-?\d+(\.\d+)?", c) else None
    for ln in t.split("\n"):
        low = ln.lower()
        if "percent change" in low:  # a table's title (on its own line, or run into the header row)
            sec = "mom" if "month-over-month" in low else "yoy" if "year-over-year" in low else None
            continue
        cells = [c.strip() for c in ln.split("|")]
        while cells and not cells[0]:
            cells.pop(0)
        m = re.fullmatch(r"([A-Za-z]+) (\d{4})", cells[0]) if cells else None
        if not (sec and m and m.group(1).lower() in MONTHS and len(cells) >= 6):
            continue
        up = re.fullmatch(r"(\d{1,2})/(\d{1,2})", cells[5])
        if not up or any(c and num(c) is None for c in cells[1:5]):
            continue
        d = dt.date(today.year, int(up.group(1)), int(up.group(2)))
        if d > today + dt.timedelta(days=2):  # a December reading seen in January
            d = d.replace(year=today.year - 1)
        vals = [num(c) for c in cells[1:5]]
        if any(v is not None and abs(v) > 25 for v in vals):
            continue
        out[sec][f"{m.group(2)}-{MONTHS[m.group(1).lower()]:02d}"] = dict(zip(("cpi", "core_cpi", "pce", "core_pce"), vals), updated=str(d))
    if not out["mom"]:
        raise ValueError("no month rows in the Cleveland Fed nowcast page")
    return out


def page_data_links(text, base="https://www.clevelandfed.org"):
    """The data and chart-script addresses a page itself references (src, href, data-* and quoted strings): files ending
    in .json, .csv, .xls, .xlsx or .txt, and any address naming a nowcast or a chart, on the page's own site. The
    nowcast page's chart holds the history (each day's nowcast for every past month), but the page links no download:
    these are the addresses the chart loads from, so the history's address is read off the page, never guessed."""
    host = re.sub(r"^https?://", "", base).split("/")[0]
    out = set()
    for u in re.findall(r"""["'(]((?:https?://[^\s"'()<>]+)|(?:/[^\s"'()<>]+))["')]""", text or ""):
        u = u.replace("&amp;", "&")
        if u.startswith("//"):
            u = "https:" + u
        elif u.startswith("/"):
            u = base.rstrip("/") + u
        if re.sub(r"^https?://", "", u).split("/")[0] != host or u.split("?")[0].rstrip("/") == NOWCAST_PAGE:
            continue
        path_ = u.split("?")[0].lower()
        if re.search(r"\.(json|csv|xlsx?|txt)$", path_) or re.search(r"nowcast|webchart|chart", path_) and not re.search(
                r"\.(png|jpe?g|gif|svg|css|woff2?|ico|pdf)$", path_):
            out.add(u)
    return sorted(out)


NOWCAST_SERIES = {"CPI Inflation": "cpi", "Core CPI Inflation": "core_cpi", "PCE Inflation": "pce", "Core PCE Inflation": "core_pce"}


def parse_nowcast_chart(text):
    """{"YYYY-MM": {"cpi"|"core_cpi"|"pce"|"core_pce": {"nowcast", "nowcast_day", "actual", "released"}}} from the
    Cleveland Fed's nowcast_month.json (a list of charts, one per target month, "subcaption" "2013-7"; "categories" hold a
    label MM/DD per business day plus release markers (vline, no data point); each series has one point per day, and its
    "Actual ..." twin has the actual only at the release day). nowcast = the last nowcast published before the release
    day (what was known before 8:30 AM), released = the day the actual first shows. Months not yet released have actual
    None and the latest nowcast. Month-over-month percent, unrounded (BLS and BEA publish to one decimal)."""
    out = {}
    for ch in json.loads(text):
        sub = str((ch.get("chart") or {}).get("subcaption") or "")
        m_ = re.match(r"^(\d{4})-(\d{1,2})$", sub)
        if not m_:
            continue
        y, mo = int(m_.group(1)), int(m_.group(2))
        labels = [c.get("label", "") for c in ((ch.get("categories") or [{}])[0].get("category") or []) if not c.get("vline")]
        days = []
        for lb in labels:
            mm = re.match(r"^(\d{2})/(\d{2})$", lb)
            if not mm:
                days.append(None)
                continue
            lm = int(mm.group(1))
            days.append(f"{y + (1 if lm < mo - 6 else 0)}-{lm:02d}-{int(mm.group(2)):02d}")
        ser = {d.get("seriesname"): d.get("data") or [] for d in ch.get("dataset") or []}
        row = {}
        for name, key in NOWCAST_SERIES.items():
            nc, ac = ser.get(name) or [], ser.get("Actual " + name) or []
            num = lambda pts, i: (float(pts[i]["value"]) if i < len(pts) and str(pts[i].get("value", "")).strip() not in ("", "None")
                                  else None)
            rel = next((i for i in range(min(len(ac), len(days))) if num(ac, i) is not None), None)
            upto = rel if rel is not None else min(len(nc), len(days))
            last = next((i for i in range(upto - 1, -1, -1) if num(nc, i) is not None), None)
            if last is None and rel is None:
                continue
            row[key] = {"nowcast": None if last is None else round(num(nc, last), 4), "nowcast_day": None if last is None else days[last],
                        "actual": None if rel is None else round(num(ac, rel), 4), "released": None if rel is None else days[rel]}
        if row:
            out[f"{y}-{mo:02d}"] = row
    return out


def nowcast_surprises(kind, log=None, measure=None):
    """[{"release", "month", "nowcast", "actual", "surprise"}] for CPI or PCE releases: actual minus the Cleveland Fed's
    last nowcast before the release (core by default: the number the market reads first), from NOWCAST_LOG "history"."""
    if log is None:
        try:
            log = json.load(open(NOWCAST_LOG))
        except Exception:
            return []
    measure = measure or {"cpi": "core_cpi", "pce": "core_pce"}.get(kind)
    out = []
    for m, row in sorted((log.get("history") or {}).items()):
        v = row.get(measure) or {}
        if v.get("actual") is not None and v.get("nowcast") is not None and v.get("released"):
            out.append({"release": v["released"], "month": m, "nowcast": v["nowcast"], "actual": v["actual"],
                        "surprise": round(v["actual"] - v["nowcast"], 4)})
    return out


CHART_MAX_BYTES = 40_000_000


def save_nowcast_charts(log, links, today, fetch, folder):
    """The chart data files the nowcast page itself references (a .json, .csv or .txt address on its site naming the
    nowcast, e.g. .../webcharts/inflationnowcasting/nowcast_month.json, read off the page Dec 14): fetched with the same
    evening read and kept gzipped in memory/cleveland_nowcast_charts/, a new dated copy only when the file changed (nothing
    collected overwrites itself). They hold each day's nowcast for past months, the history the CPI and PCE surprise split
    needs; the parser is written from the saved copy. A failed fetch is noted and never stops the day's reading."""
    import gzip, hashlib
    charts = log.setdefault("charts", {})
    for u in links:
        path_ = u.split("?")[0].lower()
        if not (re.search(r"\.(json|csv|txt)$", path_) and "nowcast" in path_):
            continue
        rec = charts.setdefault(u, {"saved": []})
        rec["last_check"] = str(today)
        try:
            body = fetch(u)
            body = body.decode("utf-8", "ignore") if isinstance(body, bytes) else (body or "")
            if not body.strip() or len(body) > CHART_MAX_BYTES:
                raise ValueError(f"empty or too large ({len(body)} chars)")
            if path_.endswith(".json"):
                json.loads(body)  # a chart file that isn't JSON (an error page) is not kept
            sha = hashlib.sha256(body.encode()).hexdigest()[:16]
            rec.pop("error", None)
            if rec["saved"] and rec["saved"][-1]["sha"] == sha:
                continue
            os.makedirs(folder, exist_ok=True)
            name = re.sub(r"[^a-z0-9_.-]", "_", path_.rsplit("/", 1)[-1]) + f".{today}.gz"
            with gzip.open(os.path.join(folder, name), "wt") as f:
                f.write(body)
            rec["saved"].append({"day": str(today), "file": name, "chars": len(body), "sha": sha})
            if path_.endswith("nowcast_month.json"):
                hist = log.setdefault("history", {})
                for m, row in parse_nowcast_chart(body).items():
                    for meas, v in row.items():
                        old = hist.setdefault(m, {}).get(meas)
                        if not (old and old.get("actual") is not None):  # a released month's record is kept as first read
                            hist[m][meas] = v
        except Exception as e:
            rec["error"] = f"{type(e).__name__}: {e}"[:200]


def inflation_nowcast(today, fetch=_get, path=None):
    """Today's reading of the nowcast (read once a day, every reading kept in memory/cleveland_nowcast.json). Also keeps,
    in "links", every data or chart address the page references, with the day first seen (page_data_links)."""
    path = path or NOWCAST_LOG
    try:
        log = json.load(open(path))
    except Exception:
        log = {"about": "The Cleveland Fed's inflation nowcast as read each evening (percent; null = already released). "
                        "Kept because the page has no history: nowcast vs actual is the surprise split for CPI and PCE cards.",
               "source": NOWCAST_PAGE, "days": {}}
    if str(today) not in log["days"]:
        page = fetch(NOWCAST_PAGE)
        log["days"][str(today)] = parse_inflation_nowcast(page, today)
        for u in page_data_links(page):
            log.setdefault("links", {}).setdefault(u, str(today))
        save_nowcast_charts(log, page_data_links(page), today, fetch, NOWCAST_CHARTS)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        json.dump(log, open(path + ".tmp", "w"), indent=1)
        os.replace(path + ".tmp", path)
    return log["days"][str(today)]


def nowcast_expected(kind, when, nc):
    """The 'Expected' line of a CPI or PCE card from the nowcast, or None when it has no open number for that release.
    A release covers the month before its date."""
    d = dt.date.fromisoformat(when[:10]).replace(day=1) - dt.timedelta(days=1)
    key, name = f"{d.year}-{d.month:02d}", d.strftime("%B")
    mom, yoy = ((nc or {}).get("mom") or {}).get(key) or {}, ((nc or {}).get("yoy") or {}).get(key) or {}
    a, b = ("cpi", "core_cpi") if kind == "cpi" else ("pce", "core_pce")
    if mom.get(a) is None:
        return None
    lab = kind.upper()
    line = f"Cleveland Fed nowcast (free and official) for {name}: {lab} {mom[a]:+.2f}% on the month"
    if yoy.get(a) is not None:
        line += f" ({yoy[a]:.2f}% on the year)"
    if mom.get(b) is not None:
        line += f", core {mom[b]:+.2f}%"
    n = len(nowcast_surprises(kind))
    return line + f", as of {mom['updated'][5:]}; " + (
        f"past days are split by the nowcast's miss on core ({n} releases since 2013, the Cleveland Fed's chart record)" if n
        else "no surprise split yet (the nowcast chart's record isn't saved yet)")


def _seed(path=None):
    try:
        return json.load(open(path or SEED))
    except Exception:
        return {}


def build_seed(fetch=_get, ics_text=None, start="2016-01-01"):
    """Past release days for the card tests, from official archives (run by hand, saved to research/events/): BLS and BEA
    release days are the vintage dates of their series on the St. Louis Fed's ALFRED (each vintage is a release day);
    GDP estimates are labeled advance/second/third from BEA's own calendar where it lists them (2025 on) and otherwise by
    the month after the quarter (1st month advance, 2nd second, 3rd third; Feb 28 2019 was the shutdown's initial
    estimate); Treasury's long auctions are TreasuryDirect's own record of past note and bond auctions."""
    import time as _time
    series = {"jobs": "PAYEMS", "cpi": "CPIAUCSL", "ppi": "PPIFIS", "jolts": "JTSJOL", "pce": "PCEPI", "gdp": "GDPC1"}
    kinds = {}
    for kind, sid in series.items():
        page = fetch(ALFRED.format(sid=sid))
        kinds[kind] = sorted(d for d in set(re.findall(r'<option value="(\d{4}-\d{2}-\d{2})">', page)) if d >= start)
        _time.sleep(1.0)
    ics = {e["when"][:10]: e.get("stage") or "" for e in bea(ics_text or fetch(BEA_ICS)) if e["kind"] == "gdp"}
    gdp = {}
    for d in kinds.pop("gdp"):
        if ics.get(d):
            gdp[d] = ics[d]
        elif d == "2019-02-28":
            gdp[d] = "initial"
        else:
            gdp[d] = {1: "advance", 2: "second", 0: "third"}[int(d[5:7]) % 3]
    for kind, types in (("auction_long", ("Note", "Bond")), ("auction_bill", ("Bill",))):
        days = set()
        for typ in types:
            for r in json.loads(fetch(TD_PAST.format(type=typ))):
                d = str(r.get("competitiveAuctionCloseDate") or "")[:10]
                if d >= start:
                    days.add(d)
        kinds[kind] = sorted(days)
    return {"built": str(dt.date.today()), "start": start, "kinds": kinds, "gdp": gdp,
            "sources": {"release days": "ALFRED vintage dates (St. Louis Fed): " + ", ".join(f"{k} {v}" for k, v in series.items()),
                        "gdp stages": "BEA calendar file where listed, else the month after the quarter",
                        "auction_long": "TreasuryDirect's past note and bond auctions (its record starts mid-2021 for notes)",
                        "auction_bill": "TreasuryDirect's past bill auctions (the last 250 it lists)"}}


def _rule_days(kind, start, today):
    """Release days set by a published rule, for reports whose past dates aren't archived: weekly ones on their standard
    day, EIA's outlook on the first Tuesday after the first Thursday, options expiry and index dates on the third Friday."""
    d0, out = dt.date.fromisoformat(start), []
    if kind in ("eia_gas", "eia_oil", "claims"):
        wd = {"eia_gas": 3, "eia_oil": 2, "claims": 3}[kind]
        d = d0 + dt.timedelta(days=(wd - d0.weekday()) % 7)
        while d < today:
            out.append(str(d))
            d += dt.timedelta(days=7)
    elif kind in ("eia_steo", "opex", "index"):
        y, m = d0.year, d0.month
        while dt.date(y, m, 1) < today:
            if kind == "eia_steo":
                first = dt.date(y, m, 1)
                thu = first + dt.timedelta(days=(3 - first.weekday()) % 7)
                day = thu + dt.timedelta(days=5)
            else:
                day = third_friday(y, m)
            if d0 <= day < today and (kind != "index" or m in (3, 6, 9, 12)) and (kind != "opex" or m not in (3, 6, 9, 12)):
                out.append(str(day))
            m += 1
            if m == 13:
                y, m = y + 1, 1
    return out


RULE_NOTE = {"eia_gas": "every Thursday since 2016 (EIA's standard day; holiday moves not applied)",
             "claims": "every Thursday since 2016 (holiday moves not applied)", "eia_oil": "every Wednesday since 2016 (holiday moves not applied)",
             "eia_steo": "the first Tuesday after the first Thursday since 2016 (EIA's published rule; holiday moves not applied)",
             "opex": "every third Friday since 2016", "index": "every quarterly third Friday since 2016"}


def past_days(kind, cal_history, gdp_track=None, start="2016-01-01", today=None, stage="", seed=None):
    """Past release days of this kind we can stand behind, since 2016: the official archives (seed file), the calendars'
    own past entries (kept by the bot as they roll off), and for reports without an archive their published day rule
    (marked approx). GDP comes by estimate (advance and initial together), with the GDPNow surprise where it exists."""
    today = today or dt.date.today()
    seed = _seed() if seed is None else seed
    end = str(today)
    hist = {e["when"][:10] for e in cal_history or [] if e.get("kind") == kind
            and (kind != "gdp" or (e.get("stage") or "") in ({"advance", "initial"} if stage in ("advance", "initial", "") else {stage}))}
    if kind == "gdp":
        want = {"advance", "initial"} if stage in ("advance", "initial", "") else {stage}
        days = {d for d, s_ in (seed.get("gdp") or {}).items() if s_ in want} | hist
        sur = {x["release"]: x["surprise"] for x in gdp_track or []}
        return [dict(day=d, **({"surprise": sur[d]} if d in sur else {})) for d in sorted(days) if start <= d < end]
    if kind in RULE_NOTE:
        return [{"day": d, "approx": True} for d in sorted(set(_rule_days(kind, start, today)) | hist) if start <= d < end]
    sdays = (seed.get("kinds") or {}).get(kind) or []
    if kind == "cpi":
        # Dec 17: ALFRED's CPIAUCSL also has a vintage on the day BLS publishes revised seasonal factors (early February,
        # a few days before January's CPI). CPI comes out at most once a month, so the last vintage of a month is the
        # release: this drops exactly the 7 February revision days 2017-24, and every release in the Cleveland Fed's record stays.
        last = {}
        for d in sorted(sdays):
            last[d[:7]] = d
        sdays = list(last.values())
    days = set(sdays) | hist
    if kind in ("cpi", "pce"):  # Dec 15: the Cleveland Fed's final nowcast vs the actual (core), from the chart's record
        sur = {x["release"]: x["surprise"] for x in nowcast_surprises(kind)}
        return [dict(day=d, **({"surprise": sur[d]} if d in sur else {})) for d in sorted(days) if start <= d < end]
    return [{"day": d} for d in sorted(days) if start <= d < end]


def earnings_days(ticker, today=None, doc=None):
    """A company's past results days we can stand behind: SEC 8-K item 2.02 filings, 10-Q/10-K filings and results 6-Ks
    (earnings_dates.refresh_past, run on the VM), plus the dates it announced earlier. Filings of the same results a few
    days apart (a press release, then the 10-Q) count once, at the first. Dec 8 2026: the earnings card read the shared
    seed file, which has no per-company days, so every earnings card said "only 0 past releases"."""
    import earnings_dates
    today = today or dt.date.today()
    doc = doc or earnings_dates._load()
    raw = set(doc.get("past", {}).get(ticker) or []) | {r["date"] for r in (doc.get("announced", {}).get(ticker) or []) if r.get("date")}
    days = sorted(d for d in raw if re.match(r"\d{4}-\d{2}-\d{2}$", str(d)) and "2016-01-01" <= d < str(today))
    out = []
    for d in days:
        if not out or (dt.date.fromisoformat(d) - dt.date.fromisoformat(out[-1]["day"])).days > 20:
            out.append({"day": d})
    return out


EARN_SPAN = 2  # sessions: the filing day and the next (release times aren't on file; an after-close release's 8-K filed
               # after 5:30 PM is dated the next day by EDGAR), so the close before to the close after covers either timing


def _t(x):
    n = len(x)
    if n < 3:
        return None
    m = sum(x) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1))
    return m / (sd / math.sqrt(n)) if sd > 0 else None


def _welch(a, b):
    if len(a) < 3 or len(b) < 3:
        return None
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    va = sum((v - ma) ** 2 for v in a) / (len(a) - 1)
    vb = sum((v - mb) ** 2 for v in b) / (len(b) - 1)
    se = math.sqrt(va / len(a) + vb / len(b))
    return (ma - mb) / se if se > 0 else None


def _t_size(on, off, usual):
    """Event days' moves against other days', each move divided by its trailing usual size (so a busier era isn't an event effect)."""
    sa = [abs(float(x)) / float(usual[i]) for i, x in on.items() if usual.get(i) == usual.get(i) and usual[i] > 0]
    sb = [abs(float(x)) / float(usual[i]) for i, x in off.items() if usual.get(i) == usual.get(i) and usual[i] > 0]
    w = _welch(sa, sb)
    return None if w is None else round(w, 2)


def reactions(days, R, span=1, own=None):
    """Per group: the event days' returns against every other day: mean, share up, typical size, and the tests.
    span: sessions from the day on (2 = the day and the next, compounded; other days are measured the same way).
    own: a ticker measured as its own group first (an earnings card's company)."""
    import pandas as pd
    out = {}
    dset = {d["day"] for d in days}
    sur = {d["day"]: d.get("surprise") for d in days if d.get("surprise") is not None}
    groups = ({own: [own]} if own else {})
    groups.update(GROUPS)
    for g, tk in groups.items():
        cols = [t for t in tk if t in R]
        if not cols:
            continue
        r = R[cols].mean(axis=1, skipna=True).dropna()
        if span > 1:
            g1 = 1 + r
            r = (g1.rolling(span).apply(lambda x: x.prod(), raw=True) - 1).shift(-(span - 1)).dropna()
        usual = r.abs().rolling(260, min_periods=60).median().shift(1)
        on = r[[str(i.date()) in dset for i in r.index]]
        # other days: windows that hold none of the event days (with span 2, the day before an event is not "other")
        near = {str(r.index[j - k].date()) for j, i in enumerate(r.index) if str(i.date()) in dset for k in range(span) if j - k >= 0}
        # Dec 19: other days come from the event days' own span, and the size test compares each day's move with its
        # trailing usual size. TreasuryDirect lists only the last 250 bill auctions (a year) and the note record starts in
        # 2021, so against 2016-26 every quiet early year counted as "other days": power producers' bill-auction days
        # moved 2.03% vs 1.16% (t 3.23, a hedge) only because 2026 is busier than 2016; same span, scaled: t 0.27.
        if len(on) < 3:
            out[g] = {"n": int(len(on))}
            continue
        lo, hi = min(on.index), max(on.index)
        off = r[[str(i.date()) not in near and lo <= i <= hi for i in r.index]]
        a, b = [float(x) for x in on], [float(x) for x in off]
        half = [float(x) for i, x in on.items() if i.year <= 2020], [float(x) for i, x in on.items() if i.year > 2020]
        res = {"n": len(a), "mean_pct": round(100 * sum(a) / len(a), 2), "up_pct": round(100 * sum(1 for x in a if x > 0) / len(a)),
               "typical_event_pct": round(100 * float(pd.Series([abs(x) for x in a]).median()), 2),
               "typical_other_pct": round(100 * float(pd.Series([abs(x) for x in b]).median()), 2),
               "big_pct": round(100 * sum(1 for i, x in on.items() if usual.get(i) == usual.get(i) and abs(x) > 1.5 * usual[i])
                                / max(1, sum(1 for i in on.index if usual.get(i) == usual.get(i)))),
               "t_direction": None if _t(a) is None else round(_t(a), 2),
               "t_size": _t_size(on, off, usual),
               "t_2016_20": None if _t(half[0]) is None else round(_t(half[0]), 2),
               "t_2021_26": None if _t(half[1]) is None else round(_t(half[1]), 2),
               "first": str(on.index[0].date()), "last": str(on.index[-1].date())}
        if sur:
            beat = [float(x) for i, x in on.items() if sur.get(str(i.date()), 0) > 0]
            miss = [float(x) for i, x in on.items() if sur.get(str(i.date()), 0) < 0]
            res["surprise"] = {"beat_n": len(beat), "beat_mean_pct": round(100 * sum(beat) / len(beat), 2) if beat else None,
                               "miss_n": len(miss), "miss_mean_pct": round(100 * sum(miss) / len(miss), 2) if miss else None,
                               "t_beat_vs_miss": None if _welch(beat, miss) is None else round(_welch(beat, miss), 2)}
        out[g] = res
    return out


def verdict(rx, bar, held_groups=(), implied=None):
    """trade (a direction or surprise effect that clears the bar and holds in both halves), hedge (event days move more
    than other days by more than the bar, we hold that group, and the options price less than the usual event move), or
    nothing, with the numbers either way."""
    most = max([r.get("n") or 0 for r in rx.values()] or [0])
    if most < MIN_N:
        return {"call": "no test yet", "why": f"only {most} past releases on file; the test runs when {MIN_N} are (queued with the Improver)"}
    for g, r in rx.items():
        td = r.get("t_direction")
        if td is not None and abs(td) >= bar and all(h is not None and h * td > 0 for h in (r.get("t_2016_20"), r.get("t_2021_26"))):
            return {"call": "trade", "why": f"{g} {'rise' if td > 0 else 'fall'} on these days: t {td} vs bar {bar:.2f}, same way in 2016-20 and 2021-26"}
        s = r.get("surprise") or {}
        if s.get("t_beat_vs_miss") is not None and abs(s["t_beat_vs_miss"]) >= bar:
            return {"call": "trade", "why": f"{g} after a beat vs a miss: t {s['t_beat_vs_miss']} vs bar {bar:.2f} (trade the open once the number is out)"}
    for g, r in rx.items():
        ts = r.get("t_size")
        if ts is not None and ts >= bar and g in held_groups:
            # the options' 1-standard-deviation day move x 0.6745 is their median move, comparable with the median event move
            cheap = implied is None or 0.6745 * ((implied.get(g) or {}).get("day_move_pct") or 99) < (r.get("typical_event_pct") or 0)
            if cheap:
                return {"call": "hedge", "why": f"{g} move {r['typical_event_pct']}% on a typical release day vs {r['typical_other_pct']}% "
                                                 f"otherwise (t {ts} vs bar {bar:.2f}) and we hold them"}
    best = max(((abs(r.get("t_direction") or 0), g, r) for g, r in rx.items() if r.get("n", 0) >= 3), default=(0, None, {}))
    if not best[1]:
        return {"call": "no test yet", "why": "no price history for these days (queued with the Improver)"}
    r = best[2]
    return {"call": "nothing", "why": f"The test says so: strongest is {best[1]} (mean {r.get('mean_pct')}% on {r.get('n')} past releases, "
                                      f"t {r.get('t_direction')}; size t {r.get('t_size')}), all under the bar {bar:.2f}"}


def expectation(rx, n_min=8):
    """Pre-registered probabilities from the history (smoothed toward 50% by the number of releases): the miners close up
    on the day, and the miners move more than 1.5x their typical day."""
    r = rx.get("uranium miners") or {}
    n = r.get("n") or 0
    if n < 3:
        return {"p_up": 0.5, "p_big": 0.3, "n": n, "basis": "no history yet: coin flip and the base rate of a big day"}
    ups = round((r.get("up_pct") or 50) / 100 * n)
    bigs = round((r.get("big_pct") or 0) / 100 * n)
    return {"p_up": round((ups + 1) / (n + 2), 2), "p_big": round((bigs + 1) / (n + 2), 2), "n": n,
            "basis": f"{n} past releases ({r.get('first')} to {r.get('last')})"}


def trials(cal_kinds, earn_tickers=()):
    """Tests run per event kind: direction and size for each group, plus the surprise split where one exists. Earnings
    are tested per company (its own group plus the shared ones), so each company with a card adds its own tests."""
    n = sum(len(GROUPS) * (3 if k == "gdp" else 2) for k in set(cal_kinds) if k != "earnings")
    if "earnings" in set(cal_kinds):
        n += (len(GROUPS) + 1) * 2 * max(1, len(set(earn_tickers)))
    return n


def bar_for(n):
    return max(2.0, math.sqrt(2 * math.log(n))) if n > 1 else 2.0


def card(e, rx, bar, extra=None, held_groups=(), implied=None, rx_odds=None):
    """The card for one upcoming event. rx_odds: one-day reactions for the registered odds (graded on the day), when
    the card's own test is measured over more than one session."""
    v = verdict(rx, bar, held_groups, implied)
    x = expectation(rx_odds or rx)
    return {"id": e["id"], "event": e["title"], "kind": e["kind"], "when": e["when"], "source": e["source"],
            "expected": (extra or {}).get("expected"), "reactions": rx, "options": implied, "verdict": v, "expectation": x,
            "bar": round(bar, 2), "note": (extra or {}).get("note")}


SRC_NAME = {BEA_ICS: "BEA's release calendar", FOMC: "the Fed's calendar", NGS: "EIA's schedule", WPSR: "EIA's schedule",
            STEO: "EIA's schedule", EPM: "EIA's power page", CLAIMS_SRC: "the Labor Department",
            "https://www.treasurydirect.gov/auctions/upcoming/": "TreasuryDirect"}
SHORT = {"uranium miners": "miners", "power producers": "power", "S&P 500": "S&P"}


def _src(s):
    return SRC_NAME.get(s) or ("BLS dates via the St. Louis Fed" if "FRED" in str(s) else str(s)[:60])


def card_text(c):
    """The card in under 1,100 characters (the feed's limit is 1,200): when (and from where), what's expected, what our
    stocks did on past releases, what the options price, the verdict with its test, the registered odds."""
    when = c["when"].replace("T", " ") + (" ET" if "T" in c["when"] else " (time not published)")
    lines = [f"{c['event'][:110]}: {when}, per {_src(c['source'])}."]
    if c.get("expected"):
        lines.append(f"Expected: {c['expected'][:230]}.")
    rx = {g: r for g, r in (c.get("reactions") or {}).items() if r.get("n", 0) >= 3}
    if rx:
        r0 = max(rx.values(), key=lambda r: r["n"])
        parts = []
        for g, r in rx.items():
            sp = r.get("surprise") or {}
            parts.append(f"{SHORT.get(g, g)} {r['mean_pct']:+.2f}% avg, up {r['up_pct']}%, typical move {r['typical_event_pct']}% ({r['typical_other_pct']}% other days)"
                         + (f", beat {sp['beat_mean_pct']:+.2f}% / miss {sp['miss_mean_pct']:+.2f}%" if sp.get("beat_n") and sp.get("miss_n") else ""))
        lines.append(f"Past releases ({r0['n']}, {r0['first'][:4]}-{r0['last'][:4]}): " + "; ".join(parts) + ".")
    if c.get("options"):
        lines.append("Options: " + "; ".join(
            f"{SHORT.get(g, g)} ±{v['day_move_pct']}% a day to {v['expiry'][5:]}"
            + (f" ({'event premium' if (v['premium_pts'] or 0) >= 2 else 'no event premium'}, {v['premium_pts']:+.1f} pts)" if v.get("premium_pts") is not None else "")
            for g, v in c["options"].items()) + ".")
    else:
        lines.append("Options: no expiry within 10 days of the event on file.")
    v, x = c["verdict"], c["expectation"]
    lines.append(f"Verdict: {v['call'].upper()}. {v['why'][:200]}.")
    lines.append(f"Odds registered: miners up {round(100 * x['p_up'])}%, a big day {round(100 * x['p_big'])}%; graded the next evening.")
    if c["kind"] in ("claims", "eia_gas"):
        lines.append("Claims (8:30) and gas storage (10:30) share every Thursday, so a whole-day test can't tell them apart.")
    if c["kind"] in RULE_NOTE:
        lines.append(f"Past days: {RULE_NOTE[c['kind']]}.")
    if c.get("note"):
        lines.append(c["note"][:300])
    return "\n".join(lines)


def implied(event_day, today, summary_dir=None):
    """What the options price for the event: per group, the average at-the-money implied move from today's close to the
    first expiry on or after the event day (from the bot's after-close option summary), and whether that expiry costs
    more than the next one (a premium for the event). {group: {"move_pct", "expiry", "days", "premium_pts"}}"""
    import glob
    summary_dir = summary_dir or os.path.join(ROOT, "data", "options_summary")
    files = sorted(f for f in glob.glob(os.path.join(summary_dir, "*.json")) if os.path.basename(f)[:10] <= str(today))
    if not files:
        return None
    d = json.load(open(files[-1]))
    out = {}
    for g, tk in GROUPS.items():
        moves, prem, names, exps = [], [], [], []
        for t in tk:
            iv = [(e, v) for e, v in (d.get(t) or {}).get("atm_iv") or [] if v]
            first = next(((e, v) for e, v in iv if e >= str(event_day)), None)
            if not first or (dt.date.fromisoformat(first[0]) - event_day).days > 10:
                continue  # only an expiry close to the event says anything about the event
            moves.append(first[1] / math.sqrt(252) * 100)
            later = [v for e, v in iv if e > first[0]]
            if later:
                prem.append((first[1] - later[0]) * 100)
            names.append(t)
            exps.append(first[0])
        if moves:
            out[g] = {"day_move_pct": round(sum(moves) / len(moves), 1), "names": names, "expiry": min(exps),
                      "premium_pts": round(sum(prem) / len(prem), 1) if prem else None, "quotes": os.path.basename(files[-1])[:10]}
    return out or None


# ---------------------------------------------------------------------------------------------------- expectations, graded
def register(cards_, path=None):
    path = path or EXPECT
    try:
        d = json.load(open(path))
    except Exception:
        d = {"items": []}
    have = {x["id"] for x in d["items"]}
    for c in cards_:
        if c["id"] in have or not c.get("expectation"):
            continue
        d["items"].append({"id": c["id"], "event": c["event"], "day": c["when"][:10], "p_up": c["expectation"]["p_up"],
                           "p_big": c["expectation"]["p_big"], "basis": c["expectation"]["basis"]})
    d["items"] = d["items"][-2000:]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(d, open(path + ".tmp", "w"), indent=1)
    os.replace(path + ".tmp", path)
    return d


def grade(R, today, path=None):
    """Grade every registered expectation whose day has a close: miners up? a bigger day than usual (1.5x their median)?"""
    path = path or EXPECT
    try:
        d = json.load(open(path))
    except Exception:
        return None
    cols = [t for t in GROUPS["uranium miners"] if t in R]
    if not cols:
        return d
    r = R[cols].mean(axis=1, skipna=True).dropna()
    usual = r.abs().rolling(260, min_periods=60).median().shift(1)
    by = {str(i.date()): float(x) for i, x in r.items()}
    usual_by = {str(i.date()): float(v) for i, v in usual.items() if v == v}
    for x in d["items"]:
        if x.get("graded") or x["day"] >= str(today + dt.timedelta(days=1)) or x["day"] not in by:
            continue
        ret = by[x["day"]]
        x.update(graded=str(today), ret_pct=round(100 * ret, 2), up=ret > 0, big=abs(ret) > 1.5 * usual_by.get(x["day"], 0.03))
    g = [x for x in d["items"] if x.get("graded")]
    if g:
        terms = [(x["p_up"] - (1 if x["up"] else 0)) ** 2 for x in g] + [(x["p_big"] - (1 if x["big"] else 0)) ** 2 for x in g
                                                                          if x.get("p_big") is not None]
        br = sum(terms) / len(terms)
        d["score"] = {"graded": len(g), "brier": round(br, 3), "up_right": sum(1 for x in g if (x["p_up"] >= 0.5) == x["up"])}
    json.dump(d, open(path + ".tmp", "w"), indent=1)
    os.replace(path + ".tmp", path)
    return d


# ---------------------------------------------------------------------------------------------------- the evening run
HISTORY = os.path.join(ROOT, "memory", "events_history.json")
KIND_WORDS = [("gdp", r"\bgdp\b|gross domestic|economic growth"), ("pce", r"\bpce\b|personal income|personal consumption"),
              ("jobs", r"\bjobs? (report|number|data)|payrolls?|\bnfp\b|employment situation|unemployment rate"),
              ("cpi", r"\bcpi\b|consumer price|\binflation\b"), ("ppi", r"\bppi\b|producer price"),
              ("jolts", r"\bjolts\b|job openings"), ("fomc_minutes", r"(fed|fomc)('s)? minutes|minutes (of|from) the (fed|fomc)"),
              ("fomc", r"\bfomc\b|\bthe fed\b|\bfed (meeting|decision|chair)|powell|rate (cut|hike|decision)|interest rates?"),
              ("eia_gas", r"gas storage|natural gas report|\beia\b.*\bgas\b|\bgas\b.*\beia\b"),
              ("eia_steo", r"\bsteo\b|short.term energy outlook|energy outlook"),
              ("eia_power", r"electric power monthly|\beia\b.*\b(power|electric)|(power|electricity) (report|data)"),
              ("claims", r"jobless claims|initial claims|unemployment claims"),
              ("auction_long", r"treasury auctions?|bond auctions?|note auctions?|\d+.year auction"),
              ("index", r"rebalanc|index (add|change|inclusion)|quad witching"), ("opex", r"options? expir|\bopex\b"),
              ("earnings", r"\bearnings\b|reports? (its )?results")]


def kinds_in(text):
    """Event kinds a question is about (GDP, CPI, the Fed...), in the order they appear."""
    t = (text or "").lower()
    return [k for k, pat in KIND_WORDS if re.search(pat, t)]


def save_history(cal, path=None):
    """Every dated past event the sources list, kept as they roll off the sources' pages (the card history grows)."""
    path = path or HISTORY
    try:
        h = json.load(open(path))
    except Exception:
        h = {"events": []}
    have = {e["id"] for e in h["events"]}
    for e in (cal.get("past") or []):
        if e["id"] not in have:
            h["events"].append({k: e.get(k) for k in ("id", "kind", "stage", "title", "when", "source")})
            have.add(e["id"])
    h["events"] = sorted(h["events"], key=lambda e: e["when"])[-5000:]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(h, open(path + ".tmp", "w"), indent=1)
    os.replace(path + ".tmp", path)
    return h["events"]


def gdp_latest(fetch=_get):
    """BEA's latest published growth rate for the latest quarter, from FRED's copy of BEA's series: ("Q3 2026", 4.3, "Nov 25, 2026")."""
    t = _text(fetch(FRED_GDP))
    m = re.search(r"(Q[1-4] \d{4}): \| (-?[\d.]+)", t)
    u = re.search(r"Updated: \| ([A-Z][a-z]{2} \d{1,2}, \d{4})", t)
    return (m.group(1), float(m.group(2)), u.group(1) if u else "") if m else None


def _line(g, r):
    return (f"{SHORT.get(g, g)} {r['mean_pct']:+.2f}%, up {r['up_pct']}% (t {r['t_direction']}, {r['n']} days)"
            if r.get("n", 0) >= 3 else f"{SHORT.get(g, g)}: too few days")


def make_cards(cal, hist, track, R, today, events_, held_groups=(), latest_gdp=None, gdp_now=None, seed=None, nowcast=None,
               earn_doc=None):
    """Cards for these events. latest_gdp: GDPNow (date, %); gdp_now: BEA's latest estimate (quarter, %, updated);
    nowcast: the Cleveland Fed's inflation nowcast as read today (inflation_nowcast)."""
    evs = (cal.get("events") or []) + (cal.get("past") or []) + list(events_)
    n = trials([e["kind"] for e in evs], {(e.get("tickers") or [""])[0] for e in evs if e["kind"] == "earnings" and e.get("tickers")})
    bar = bar_for(n)
    out = []
    for e in events_:
        rx_odds = None
        own = (e.get("tickers") or [None])[0] if e["kind"] == "earnings" else None
        if own:
            days = earnings_days(own, today, earn_doc)
            rx, rx_odds = reactions(days, R, span=EARN_SPAN, own=own), reactions(days, R)
        elif e["kind"] == "license" and e.get("lkind"):
            import licenses  # Dec 18: past actions of the same licensing kind (NRC's own records), close before to close after
            days = licenses.past_action_days(e["lkind"], today)
            rx, rx_odds = reactions(days, R, span=EARN_SPAN), reactions(days, R)
        else:
            days = past_days(e["kind"], hist, track, today=today, stage=e.get("stage", ""), seed=seed)
            rx = reactions(days, R)
        extra = {}
        if own:
            extra["expected"] = ("no free official estimate of a company's results exists (analyst consensus is paid), so the "
                                 "card shows the size and direction of its own past results days")
            r0 = rx.get(own) or {}
            extra["note"] = (f"Past days: {own}'s results filings on EDGAR, close before to close after (times not on file)"
                             + ("; none before 2021, so 2016-20 can't confirm a trade" if (r0.get("first") or "2021") >= "2021" else "")
                             + ".")
        elif e["kind"] == "license" and e.get("lkind"):
            extra["expected"] = "a licensing action has no number to beat; the card shows past actions of the same kind"
            extra["note"] = (f"Past days: the agency's finished {e['lkind'].replace('_', ' ')} actions on file "
                             f"(research/licensing/past_actions.json, from the NRC's own records), close before to close after; "
                             f"other companies' plants, so this measures the sector's reaction, not the company's"
                             + ("; under 3 before 2021, so 2016-20 can't confirm a trade" if sum(1 for d in days if d["day"] < "2021") < 3 else "")
                             + ".")
        elif e["kind"] == "gdp":
            adv = e.get("stage") in ("advance", "initial", "")
            if adv and latest_gdp:
                extra["expected"] = f"GDPNow (Atlanta Fed, free and official) {latest_gdp[1]}% as of {latest_gdp[0]}"
            elif not adv:
                extra["expected"] = ("a revision of a quarter BEA has already estimated"
                                     + (f": {gdp_now[0]} stands at {gdp_now[1]}% (BEA, {gdp_now[2]}), so only the revision is news; "
                                        f"GDPNow ({latest_gdp[1]}%, {latest_gdp[0]}) tracks the next quarter" if gdp_now and latest_gdp else ""))
                ctx = reactions(past_days("gdp", hist, track, today=today, stage="advance", seed=seed), R)
                if ctx:
                    extra["note"] = ("For scale, first estimates of a new quarter: "
                                     + "; ".join(_line(g, r) for g, r in ctx.items()) + ".")
        elif e["kind"] in ("cpi", "pce"):
            extra["expected"] = nowcast_expected(e["kind"], e["when"], nowcast) or (
                "the Cleveland Fed's inflation nowcast is the free official estimate, and it has no open number for this "
                "release tonight (not read, or already released), so the card shows past days without the surprise split")
        elif e["kind"] in ("jobs", "claims", "jolts", "auction_long", "auction_bill"):
            extra["expected"] = "no free official estimate exists for this number, so the card shows the size and direction of past days only"
        out.append(card(e, rx, bar, extra, held_groups, implied(dt.date.fromisoformat(e["when"][:10]), today), rx_odds))
    return out, n, bar


def traded_only(od, tickers, end, start="2016-01-01"):
    """Returns with the days a stock didn't trade left out (volume 0). Dec 8 2026: TLN's file carries a $14 close with
    volume 0 every day from Dec 2016 (taken private) to its July 2024 relisting, 1,902 days of a 0% return that pulled
    the power producers' typical day toward zero on every card."""
    R = od.load(tickers, start, end, "ret")
    try:
        V = od.load(tickers, start, end, "volume").reindex(index=R.index, columns=R.columns)
        R = R.mask(V == 0)
    except Exception as e:
        print("events volume", type(e).__name__, str(e)[:80])
    return R


def _load_ctx(today, fetch=_get, load_returns=None):
    """What a card needs: the GDPNow record (refreshed every 3 days), BEA's latest estimate, the event history, the returns."""
    track, latest, gnow = [], None, None
    try:
        fresh = os.path.exists(GDPNOW_CACHE) and (dt.date.today() - dt.date.fromtimestamp(os.path.getmtime(GDPNOW_CACHE))).days < 3
        g = json.load(open(GDPNOW_CACHE)) if fresh else None
        if not g:
            g = {"track": gdpnow_track(fetch), "latest": gdpnow_latest(fetch), "source": GDPNOW_PAGE}
            try:
                g["bea_latest"] = gdp_latest(fetch)
            except Exception:
                g["bea_latest"] = None
            json.dump(g, open(GDPNOW_CACHE, "w"), indent=1)
        track, latest, gnow = g.get("track") or [], g.get("latest"), g.get("bea_latest")
        err = None
    except Exception as e:
        err = f"{type(e).__name__}: {str(e)[:100]}"
    try:
        hist = json.load(open(HISTORY))["events"]
    except Exception:
        hist = []
    if load_returns is None:
        import officialdaily as od
        try:
            import earnings_dates
            earn = set(earnings_dates.TICKERS)
        except Exception:
            earn = set()
        load_returns = lambda: traded_only(od, sorted({t for g in GROUPS.values() for t in g} | earn), str(today))
    try:
        nc, nc_err = inflation_nowcast(today, fetch), None
    except Exception as e:
        nc, nc_err = None, f"{type(e).__name__}: {str(e)[:100]}"
    return {"track": track, "latest": latest, "gdp_now": gnow, "hist": hist, "R": load_returns(), "gdpnow_error": err,
            "nowcast": nc, "nowcast_error": nc_err}


def _save_cards(cards_):
    try:
        allc = json.load(open(CARDS))
    except Exception:
        allc = {"cards": {}}
    for c in cards_:
        allc["cards"][c["id"]] = c
    allc["cards"] = dict(sorted(allc["cards"].items(), key=lambda kv: kv[1]["when"])[-400:])
    os.makedirs(os.path.dirname(CARDS), exist_ok=True)
    json.dump(allc, open(CARDS + ".tmp", "w"), indent=1, default=str)
    os.replace(CARDS + ".tmp", CARDS)
    return allc["cards"]


def improver_request(what, why, ref="", path=None, today=None):
    """A miss or a queued test for the Improver (it reads this file every evening and builds, tests and posts)."""
    path = path or IMPROVER_REQ
    try:
        d = json.load(open(path))
    except Exception:
        d = {"items": []}
    key = f"{what}|{ref}"
    if any(x.get("key") == key and not x.get("done") for x in d["items"]):
        return False
    try:
        if key in {x.get("key") for x in json.load(open(DONE)).get("items") or []}:
            return False  # the Improver already built it
    except Exception:
        pass
    d["items"].append({"key": key, "what": what, "why": why, "ref": ref, "day": str(today or dt.date.today())})
    d["items"] = d["items"][-300:]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(d, open(path + ".tmp", "w"), indent=1)
    os.replace(path + ".tmp", path)
    return True


def _queue_from(c, today):
    v = c["verdict"]["call"]
    if v == "no test yet":
        improver_request(f"build the test for {c['kind']} cards", c["verdict"]["why"], c["id"], today=today)
    elif v in ("trade", "hedge"):
        improver_request(f"walk-forward test of the {v} on {c['event'][:60]}", c["verdict"]["why"], c["id"], today=today)


def card_for(kind, today, post=None, fetch=_get, held_groups=(), load_returns=None, ctx=None, why=""):
    """The card for the next event of this kind on the calendar (built now if it doesn't exist; posted if post is given).
    Returns (card, text) or (None, reason)."""
    try:
        cal = read_calendar()
    except Exception:
        return None, "the event calendar hasn't been built yet"
    nxt = [e for e in cal.get("events") or [] if e["kind"] == kind and e["when"][:10] >= str(today)]
    if not nxt:
        return None, f"no {kind} event on the official calendar in the next 60 days"
    e = nxt[0]
    ctx = ctx or _load_ctx(today, fetch, load_returns)
    cards_, n, bar = make_cards(cal, ctx["hist"], ctx["track"], ctx["R"], today, [e], held_groups, ctx["latest"], ctx["gdp_now"],
                                nowcast=ctx.get("nowcast"))
    c = cards_[0]
    _save_cards([c])
    _queue_from(c, today)
    text = card_text(c)
    if post:
        post((f"Card ({why}). " if why else "") + text, c)
    return c, text


def requests_due(st, path=None, vm_path=None):
    """Card requests not yet answered: the agents' (research/events/requests.json) and the bot's own (Faudel's questions)."""
    done = set(st.setdefault("event_requests_done", []))
    out = []
    for pth in (path or REQUESTS, vm_path or VM_REQUESTS):
        try:
            items = json.load(open(pth)).get("items") or []
        except Exception:
            continue
        for x in items:
            rid = x.get("id") or f"{x.get('kind')}-{x.get('asked')}"
            if rid not in done and x.get("kind"):
                out.append(dict(x, id=rid))
    return out


def ask(kind, question, today, path=None):
    """The bot logs Faudel's event question so the evening run (and the Improver) answer it with a card."""
    path = path or VM_REQUESTS
    try:
        d = json.load(open(path))
    except Exception:
        d = {"items": []}
    rid = f"{kind}-{today}"
    if not any(x.get("id") == rid for x in d["items"]):
        d["items"].append({"id": rid, "kind": kind, "asked": str(today), "why": f"Faudel asked: {question[:160]}"})
        d["items"] = d["items"][-200:]
        os.makedirs(os.path.dirname(path), exist_ok=True)
        json.dump(d, open(path + ".tmp", "w"), indent=1)
        os.replace(path + ".tmp", path)
    return rid


def evening(st, now, post, fetch=_get, is_holiday=None, held_groups=(), load_returns=None, force=False):
    """Once a day from 8:15 PM New York, after the Improver's run (and on demand): rebuild the calendar from the official sources, grade the
    expectations whose day has closed, post a card for every event in the next 3 days not yet carded (important ones one
    by one, routine ones in one post), answer card requests (Faudel's questions, the agents'), register the next
    session's expectations. Returns the cards made."""
    today = now.date()
    if not force and (now.time() < RUN_AT or st["flags"].get(f"events:{today}")):
        return None
    cal = build(today, 60, fetch, is_holiday)
    save_history(cal)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump({k: cal[k] for k in ("built", "events", "health")}, open(OUT + ".tmp", "w"), indent=1)
    os.replace(OUT + ".tmp", OUT)
    ctx = _load_ctx(today, fetch, load_returns)
    if ctx["gdpnow_error"]:
        cal["health"]["GDPNow (Atlanta Fed)"] = {"ok": False, "n": 0, "error": ctx["gdpnow_error"]}
    cal["health"]["Cleveland Fed inflation nowcast"] = ({"ok": False, "n": 0, "error": ctx["nowcast_error"]} if ctx.get("nowcast_error")
                                                        else {"ok": True, "n": len((ctx.get("nowcast") or {}).get("mom") or {})})
    grade(ctx["R"], today)
    posted = set(st.setdefault("event_cards_posted", []))
    due = [e for e in cal["events"] if str(today) < e["when"][:10] <= str(today + dt.timedelta(days=3)) and e["id"] not in posted]
    asked = []
    for rq in requests_due(st):
        nxt = [e for e in cal["events"] if e["kind"] == rq["kind"] and e["when"][:10] >= str(today)]
        if nxt and nxt[0]["id"] not in {e["id"] for e in due}:
            asked.append((nxt[0], rq))
        elif not nxt:
            post(f"Card request ({rq.get('why', '')[:120]}): the official calendar has no {rq['kind']} event in the next 60 days, "
                 "so there's nothing to card; checked again every evening.", None)
        st["event_requests_done"] = (st.get("event_requests_done") or []) + [rq["id"]]
    cards_, n, bar = make_cards(cal, ctx["hist"], ctx["track"], ctx["R"], today, due + [e for e, _ in asked], held_groups,
                                ctx["latest"], ctx["gdp_now"], nowcast=ctx.get("nowcast"))
    allc = _save_cards(cards_)
    nxt_day = next_session(today, is_holiday)
    register([c for c in allc.values() if c["when"][:10] == str(nxt_day)])
    why = {e["id"]: rq.get("why", "") for e, rq in asked}
    routine = []
    for c in sorted(cards_, key=lambda c: (c["id"] not in why, c["when"])):
        _queue_from(c, today)
        if c["id"] in why:
            post(f"Card, as asked ({why[c['id']][:140]}). " + card_text(c), c)
        elif c["kind"] in IMPORTANT:
            post(card_text(c), c)
        else:
            routine.append(c)
    if routine:
        post("Routine events next (each has a card on file): " + "; ".join(
            f"{c['when'][5:].replace('T', ' ')} {c['event'][:48]}: {c['verdict']['call']}" + (f" (strongest t {_tmax(c)} vs bar {c['bar']})" if _tmax(c) is not None else "")
            for c in routine)[:1100] + ".", None)
    # a card posted early because Faudel asked is posted again 3 days before the event, with the options' price then
    st["event_cards_posted"] = (list(posted) + [c["id"] for c in cards_ if c["id"] not in why])[-600:]
    bad = {k: v for k, v in cal["health"].items() if not v.get("ok")}
    st["events_view"] = {"built": str(today), "next": [{"when": e["when"], "title": e["title"][:90], "kind": e["kind"]} for e in cal["events"][:25]],
                         "sources_down": bad, "trials": n, "bar": round(bar, 2)}
    if bad:
        post("Event calendar: " + "; ".join(f"{k} returned nothing ({v.get('error', 'no rows')[:80]})" for k, v in bad.items())
             + ". Those events are missing until it's fixed (never guessed).", None)
    try:
        import trialbox
        trialbox.add(FAMILY, 0, f"{n} event tests (direction, size, surprise) per kind and group", "events.py", set_total=n)
    except Exception:
        pass
    st["flags"][f"events:{today}"] = True  # only once it all ran: a failed run is retried by the caller
    return cards_


def register_claim(text, day, p_up, who="pm", path=None, today=None):
    """A team member's own graded expectation: the uranium miners close up on that day, with a probability. Graded by
    code with the cards' expectations (Brier score in the Saturday report)."""
    path = path or EXPECT
    try:
        d = json.load(open(path))
    except Exception:
        d = {"items": []}
    try:
        day = str(dt.date.fromisoformat(str(day)[:10]))
        p = min(0.99, max(0.01, float(p_up)))
    except Exception:
        return None
    if day < str(today or dt.date.today()):
        return None
    rid = f"{who}-{day}-{len(d['items'])}"
    d["items"].append({"id": rid, "event": f"{who}: {str(text)[:140]}", "day": day, "p_up": round(p, 2), "p_big": None,
                       "basis": f"{who}'s call, registered {today or dt.date.today()}"})
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(d, open(path + ".tmp", "w"), indent=1)
    os.replace(path + ".tmp", path)
    return rid


def _tmax(c):
    ts = [r.get("t_direction") for r in (c.get("reactions") or {}).values() if r.get("t_direction") is not None]
    return max(ts, key=abs) if ts else None


def calendar_view(today, days=10):
    """For the team's prompts: the next days' events with exact times and each card's verdict."""
    try:
        cal = read_calendar()
    except Exception:
        return {"note": "the event calendar hasn't been built yet"}
    try:
        cards_ = json.load(open(CARDS))["cards"]
    except Exception:
        cards_ = {}
    out = []
    for e in upcoming(cal, today, days):
        c = cards_.get(e["id"])
        out.append({"when": e["when"].replace("T", " ") + (" ET" if "T" in e["when"] else " (time not published)"), "event": e["title"][:110],
                    "kind": e["kind"], "source": e["source"][:80],
                    "card": ({"verdict": c["verdict"]["call"], "why": c["verdict"]["why"][:160], "p_miners_up": c["expectation"]["p_up"],
                              "p_big_day": c["expectation"]["p_big"]} if c else "no card yet (the 8:15 PM run makes one 3 days ahead)")})
    nxt = {}
    for e in cal.get("events") or []:  # the next of each kind, however far (the calendar runs 60 days ahead)
        if e["kind"] not in nxt and e["when"][:10] >= str(today):
            nxt[e["kind"]] = {"when": e["when"].replace("T", " ") + (" ET" if "T" in e["when"] else " (time not published)"),
                              "event": e["title"][:110]}
    return {"built": cal.get("built"), "events": out, "next_by_kind": nxt,
            "note": f"events in the next {days} days with their cards; next_by_kind has the next one of every kind up to 60 days out"}


def next_session(today, is_holiday=None):
    d = today + dt.timedelta(days=1)
    while d.weekday() >= 5 or (is_holiday and is_holiday(d)):
        d += dt.timedelta(days=1)
    return d


def tomorrow_lines(st, today, is_holiday=None):
    """For the 8:45 PM post: tomorrow's events with their verdicts and registered probabilities."""
    nxt = next_session(today, is_holiday)
    try:
        cal = read_calendar()
        cards_ = json.load(open(CARDS))["cards"]
    except Exception:
        return []
    out = []
    for e in cal.get("events") or []:
        if e["when"][:10] != str(nxt):
            continue
        c = cards_.get(e["id"])
        t = e["when"][11:16] or "time not published"
        if c:
            x = c["expectation"]
            out.append(f"{t} {e['title'][:70]}: {c['verdict']['call']}; miners up {round(100 * x['p_up'])}%, a big day {round(100 * x['p_big'])}%")
        else:
            out.append(f"{t} {e['title'][:70]}: no card yet")
    return out


def score_lines():
    try:
        d = json.load(open(EXPECT))
    except Exception:
        return ["No event expectations graded yet."]
    s = d.get("score")
    if not s:
        return [f"{len(d.get('items') or [])} event expectations registered, none graded yet."]
    return [f"Event expectations: {s['graded']} graded; the miners-up calls were right {s['up_right']} times; Brier score {s['brier']} "
            f"(0.25 is a coin flip{', better' if s['brier'] < 0.25 else ', no better yet'})."]
