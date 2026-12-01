"""What the big power buyers say about power when they report (Faudel, Nov 29 2026: "Truth Social and big-tech
earnings calls: build them, with the same rule as X. Official feeds, published transcripts, or news that relays the
posts. No scraping.")

Why: on SpaceX's Oct 20 2026 call Musk said AI is limited by power and cooling, not chips; the next day BE rose 7.1%,
CEG 4.6%, VST 3.9%, TLN 2.9%, and our sources had it a day or two late (the Hunter's X test, research/hunt/x_test.md).

Three routes, all official or relayed:
1. The results release itself: the company's SEC 8-K (item 2.02) and its exhibit 99.1, read as soon as EDGAR has it.
   Sentences about power, electricity, energy, nuclear, gigawatts, cooling or data-center capacity become a news item.
2. Published transcripts: when the Hunter's calendar gives a company's own transcript page for a call (research/hunt/
   calendar.json, "transcript_url"; Microsoft and Meta post theirs), it is read once, the same way.
3. News that relays the call: for two days after each results day the collector adds Google News searches for
   '<company> earnings call' with power words (relay_places()).

memory/bigtech_calls.json   {"seen": [accession or url], "items": [the last 60 items], "days": {ticker: last results day}}
"""
import datetime as dt
import json
import os
import re
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "memory", "bigtech_calls.json")
COMPANIES = {"MSFT": ("Microsoft", 789019), "GOOGL": ("Alphabet", 1652044), "AMZN": ("Amazon", 1018724), "META": ("Meta", 1326801),
             "TSLA": ("Tesla", 1318605), "NVDA": ("Nvidia", 1045810), "ORCL": ("Oracle", 1341439), "SPCX": ("SpaceX", 1181412)}
POWER_NAMES = ["CEG", "VST", "TLN"]
POWER = re.compile(r"\b(power|electricity|energy|nuclear|gigawatts?|GW|megawatts?|MW|grid|cooling|data[- ]cent(?:er|re)s?|"
                   r"utilit(?:y|ies)|reactors?|uranium|natural gas|turbines?)\b", re.I)
CONTEXT = re.compile(r"\b(AI|artificial intelligence|capacity|capital expenditure|capex|infrastructure|build|supply|constrain|"
                     r"shortage|limit|bottleneck|demand|contract|agreement|purchase)\w*", re.I)


def _load():
    try:
        return json.load(open(OUT))
    except Exception:
        return {"seen": [], "items": [], "days": {}}


def _save(doc):
    doc["seen"] = doc["seen"][-400:]
    doc["items"] = doc["items"][-60:]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(doc, open(OUT + ".tmp", "w"), indent=0)
    os.replace(OUT + ".tmp", OUT)


BOILER = re.compile(r"forward-looking|materially affected|risks? and uncertaint|risk factors|safe harbor|could cause actual|"
                    r"undue reliance|no obligation to update|non-GAAP|reconciliation", re.I)


def power_sentences(text, top=3):
    """Sentences that talk about power AND something that matters (AI, capacity, spending, supply, deals); legal
    boilerplate (forward-looking statements, risk factors) left out."""
    import html
    t = re.sub(r"\s+", " ", html.unescape(str(text or "")))
    sents = re.split(r"(?<=[.!?])\s+(?=[A-Z\"'(])|\s*[\u2022\u00b7\u25aa]\s*", t)
    hits = []
    for s in sents:
        if 30 <= len(s) <= 600 and POWER.search(s) and CONTEXT.search(s) and not BOILER.search(s):
            score = len(POWER.findall(s)) + 0.5 * len(CONTEXT.findall(s))
            hits.append((score, s.strip()))
    hits.sort(key=lambda x: -x[0])
    return [s for _, s in hits[:top]]


def _short(s, words=30):
    w = s.split()
    return " ".join(w[:words]) + ("..." if len(w) > words else "")


def due(today=None, window=4):
    """Companies whose results are probably out within a few days: 52 weeks after a past release (mechanics' 8-K list)."""
    today = today or dt.date.today()
    out = set()
    try:
        import mechanics
        for r in mechanics.bigtech_days():
            d = dt.date.fromisoformat(r["filed"][:10]) + dt.timedelta(days=364)
            if abs((d - today).days) <= window:
                out.add(r["ticker"])
    except Exception:
        pass
    return out


def check_filings(days=3, only=None):
    """New results releases (8-K item 2.02) from the big power buyers: their power sentences, as news items."""
    import earnings
    doc = _load()
    seen = set(doc["seen"])
    out = []
    cut = str(dt.date.today() - dt.timedelta(days=days))
    for sym, (name, cik) in COMPANIES.items():
        if only is not None and sym not in only:
            continue
        try:
            r = earnings._get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")["filings"]["recent"]
        except Exception as e:
            print("bigtech filings", sym, e)
            continue
        for f, d, items, acc, prim, at in zip(r["form"], r["filingDate"], r.get("items") or [""] * len(r["form"]), r["accessionNumber"],
                                              r["primaryDocument"], r.get("acceptanceDateTime") or [""] * len(r["form"])):
            if d < cut:
                break
            if f != "8-K" or "2.02" not in str(items) or acc in seen:
                continue
            doc["days"][sym] = max(doc["days"].get(sym, ""), d)
            try:
                text = earnings._text(str(cik).zfill(10), acc, prim)
            except Exception as e:
                print("bigtech exhibit", sym, e)
                continue
            seen.add(acc)
            doc["seen"].append(acc)
            ps = power_sentences(text)
            if not ps:
                continue
            ts = time.time()
            try:
                ts = dt.datetime.fromisoformat(str(at).replace("Z", "+00:00")).timestamp()
            except Exception:
                pass
            link = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/{prim}"
            it = {"title": f"{name} results release on power: {_short(ps[0], 28)}", "summary": " ".join(_short(x, 40) for x in ps[1:])[:400],
                  "link": link, "ts": ts, "place": "Big power buyers' results", "outlet": f"{name} 8-K (SEC)", "base": POWER_NAMES, "company": sym}
            out.append(it)
            doc["items"].append({k: it[k] for k in ("title", "link", "ts", "company")})
        time.sleep(0.2)
    _save(doc)
    return out


def check_transcripts():
    """The companies' own transcript pages the Hunter put on the calendar: read once each, power sentences as news."""
    try:
        import hunt
        rows = hunt.results("calendar")
    except Exception:
        rows = []
    doc = _load()
    seen = set(doc["seen"])
    out = []
    today = str(dt.date.today())
    for r in rows:
        u, sym = r.get("transcript_url"), str(r.get("ticker") or (r.get("tickers") or [""])[0]).upper()
        if not u or not str(u).startswith("https://") or u in seen or sym not in COMPANIES or str(r.get("date", ""))[:10] > today:
            continue
        if not r.get("confirmed"):
            continue
        try:
            import contact
            import ratekeeper
            raw = ratekeeper.fetch(u, {"User-Agent": contact.ua(url=u)}, timeout=40)
            text = raw.decode("utf-8", "ignore") if isinstance(raw, bytes) else str(raw)
            text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", text, flags=re.S | re.I)
            text = re.sub(r"<[^>]+>", " ", text)
        except Exception as e:
            print("transcript", sym, e)
            continue
        seen.add(u)
        doc["seen"].append(u)
        ps = power_sentences(text, top=4)
        if ps:
            name = COMPANIES[sym][0]
            it = {"title": f"{name} earnings call on power: {_short(ps[0], 28)}", "summary": " ".join(_short(x, 40) for x in ps[1:])[:450],
                  "link": u, "ts": time.time(), "place": "Big power buyers' calls", "outlet": f"{name} transcript", "base": POWER_NAMES, "company": sym}
            out.append(it)
            doc["items"].append({k: it[k] for k in ("title", "link", "ts", "company")})
    _save(doc)
    return out


def relay_places(today=None):
    """Google News searches for the two days after each big power buyer's results: (place, query, base, must)."""
    today = today or dt.date.today()
    days = _load().get("days") or {}
    try:  # results days the calendar cards know (8-K 2.02 history)
        import mechanics
        for r in mechanics.bigtech_days():
            days[r["ticker"]] = max(days.get(r["ticker"], ""), r["filed"])
    except Exception:
        pass
    out = []
    for sym, d in days.items():
        if sym not in COMPANIES or not d:
            continue
        age = (today - dt.date.fromisoformat(d[:10])).days
        if 0 <= age <= 2:
            name = COMPANIES[sym][0]
            q = f'"{name}" ("earnings call" OR results OR CEO) (power OR electricity OR energy OR nuclear OR gigawatt OR "data center" OR grid)'
            must = [(name.lower(), "power"), (name.lower(), "electric"), (name.lower(), "@nuke"), (name.lower(), "gigawatt"),
                    (name.lower(), "energy"), (name.lower(), "grid")]
            out.append((f"{name} results: power remarks", q, POWER_NAMES, must))
    return out
