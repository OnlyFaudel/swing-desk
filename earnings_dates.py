"""Next earnings dates from official sources (replaces Yahoo's calendar, which market.next_earnings read; Faudel Nov 29
2026: move off Yahoo). The trading rules use this date to avoid holding a trade through results, so it says how sure it is.

1. Announced: each company announces its results date in a press release some weeks ahead ("Cameco to report fourth
   quarter results on February 12"). Those reach us through Alpaca's Benzinga news (official, analyst_news.py reads the
   same feed every evening) and are saved here with the article.
2. Estimated, when nothing is announced yet: the same quarter's release a year earlier, moved 52 weeks (same weekday),
   from the company's own filings (SEC 8-K item 2.02 for U.S. filers) and the results days in our event history (Canadian
   filers' results come as 6-Ks). Marked "estimate".

memory/earnings_dates.json   {"announced": {ticker: [{"date", "seen", "headline"}]}, "past": {ticker: [dates]}, "built": ...}
"""
import datetime as dt
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "memory", "earnings_dates.json")
TICKERS = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE"]
ANNOUNCE = re.compile(r"\b(to (report|announce|release|host|hold|present)|will (report|announce|release|host|hold)|sets? (the )?date|"
                      r"schedules?|announces? (the )?(date|timing)|conference call (date|and webcast))\b.{0,90}?"
                      r"\b(results|earnings|conference call|webcast)\b|\b(results|earnings)\b.{0,40}\b(date|on (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec))", re.I)
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
DATE = re.compile(r"\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|"
                  r"Nov(?:ember)?|Dec(?:ember)?)\.? (\d{1,2})(?:st|nd|rd|th)?(?:,? (20\d\d))?", re.I)


def names_company(ticker, headline):
    """True when the headline itself is about this company and no other of ours: it carries its name or its ticker, and
    no other tracked company's name. A results preview of a peer that shows up in this stock's news feed is not its
    announcement, and neither is a round-up naming several. (Dec 4 2026: "UEC Gears Up to Report Q1 Earnings:
    What's in Store for the Stock?" was saved as Centrus's date, Dec 10. Centrus had announced nothing, the event calendar
    listed "LEU earnings", the team told Faudel so, and the no-trade-through-earnings rules would have followed it.)"""
    try:
        from analyst_news import NAMES
    except Exception:
        NAMES = {}
    h = str(headline or "")
    pat = NAMES.get(ticker)
    mine = bool((pat and re.search(pat, h, re.I)) or re.search(rf"(?<![A-Za-z]){re.escape(str(ticker))}(?![A-Za-z])", h))
    # a company's own announcement names no other company of ours; a round-up that does is nobody's announcement
    return mine and not any(re.search(p, h, re.I) for t, p in NAMES.items() if t != ticker)


def _load():
    try:
        doc = json.load(open(OUT))
    except Exception:
        return {"announced": {}, "past": {}}
    ann = doc.setdefault("announced", {})
    for t in list(ann):  # a date read from another company's headline is dropped wherever it is read (and at the next save)
        ann[t] = [r for r in ann[t] or [] if names_company(t, r.get("headline"))]
    doc.setdefault("past", {})
    return doc


def _save(doc):
    doc["built"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(doc, open(OUT + ".tmp", "w"), indent=0)
    os.replace(OUT + ".tmp", OUT)


def parse_announcement(text, seen):
    """'... to report fourth quarter results on February 12, 2027' -> '2027-02-12' (the first date after the article)."""
    t = re.sub(r"\s+", " ", str(text or ""))
    if not ANNOUNCE.search(t):
        return None
    try:
        base = dt.date.fromisoformat(str(seen)[:10])
    except Exception:
        base = dt.date.today()
    for m in DATE.finditer(t):
        mon = MONTHS[m.group(1)[:3].lower()]
        day = int(m.group(2))
        years = [int(m.group(3))] if m.group(3) else [base.year, base.year + 1]
        for y in years:
            try:
                d = dt.date(y, mon, day)
            except ValueError:
                continue
            if base - dt.timedelta(days=1) <= d <= base + dt.timedelta(days=120):
                return str(d)
    return None


def add_news(ticker, items):
    """Benzinga items for one stock (from analyst_news): keep any that announce a results date."""
    doc = _load()
    n = 0
    cut = str(dt.datetime.utcnow() - dt.timedelta(days=200))
    for it in items or []:
        if str(it.get("created_at") or "") < cut:
            continue
        if not names_company(ticker, it.get("headline")):
            continue  # about another company (a peer's preview in this stock's feed)
        text = f"{it.get('headline') or ''}. {it.get('summary') or ''}"
        d = parse_announcement(text, it.get("created_at"))
        if not d:
            continue
        rows = doc["announced"].setdefault(ticker, [])
        if not any(r["date"] == d for r in rows):
            rows.append({"date": d, "seen": str(it.get("created_at"))[:16], "headline": str(it.get("headline") or "")[:200]})
            n += 1
    if n:
        _save(doc)
    return n


CANADA = ("CCJ", "NXE", "DNN")  # results come as 6-Ks: each new 6-K's text is checked once for a results release


def refresh_past(tickers=TICKERS, max_6k=40):
    """Past results days: SEC 8-K item 2.02 filings (U.S.), results 6-Ks (Canadian filers), and 'earnings' events in our
    history."""
    import time
    import earnings
    doc = _load()
    checked = set(doc.setdefault("checked_6k", []))
    reads = 0
    for t in tickers:
        days = set(doc["past"].get(t) or [])
        try:
            c = earnings.cik(t)
            if c:
                r = earnings._get(f"https://data.sec.gov/submissions/CIK{c}.json")["filings"]["recent"]
                cut = str(dt.date.today() - dt.timedelta(days=800))
                for f, d, items, acc, prim in zip(r["form"], r["filingDate"], r.get("items") or [""] * len(r["form"]),
                                                  r["accessionNumber"], r["primaryDocument"]):
                    if f == "8-K" and "2.02" in str(items):
                        days.add(d)
                    elif f in ("10-Q", "10-K") and d >= cut:  # filers that release results without an 8-K 2.02 (Dec 3:
                        days.add(d)                           # UUUU and OKLO had none since 2016 and 2025); same-week repeats merge
                    elif f == "6-K" and t in CANADA and d >= cut and acc not in checked and reads < max_6k:
                        try:
                            head = earnings._text(c, acc, prim)[:5000].lower()
                            reads += 1
                            checked.add(acc)
                            if re.search(r"(first|second|third|fourth|q[1-4]|quarter|annual|year[- ]end).{0,60}(results|financial statements|earnings)", head):
                                days.add(d)
                        except Exception as e:
                            print("6-K", t, acc, e)
                        time.sleep(0.15)
        except Exception as e:
            print("earnings past", t, e)
        doc["past"][t] = sorted(days)[-24:]
    doc["checked_6k"] = sorted(checked)[-600:]
    try:  # results days in our own event history (Canadian filers' 6-Ks, news of results)
        hist = json.load(open(os.path.join(ROOT, "memory", "history_events.json")))
        for e in hist if isinstance(hist, list) else []:
            if e.get("type") == "earnings" and e.get("ticker") in tickers and re.match(r"\d{4}-\d{2}-\d{2}", str(e.get("date", ""))):
                doc["past"].setdefault(e["ticker"], [])
                if e["date"][:10] not in doc["past"][e["ticker"]]:
                    doc["past"][e["ticker"]] = sorted(set(doc["past"][e["ticker"]]) | {e["date"][:10]})[-24:]
    except Exception as e:
        print("earnings history", e)
    _save(doc)
    return {t: len(v) for t, v in doc["past"].items()}


def _weekday(d):
    """Results come out on business days: a date on a weekend moves to the Monday after."""
    while d.weekday() >= 5:
        d += dt.timedelta(days=1)
    return d


def next_date(t, today=None, doc=None):
    """{"date", "how": "announced" | "estimate", "detail"} or None.

    The company's announced date first. Otherwise an estimate from its own past releases (8-K 2.02s, results 6-Ks and the
    dates it announced earlier): 52 weeks after the same quarter last year, else about a quarter after the last release.
    Never a date that moves with today (Dec 3 2026 fix: an "overdue" rule put UUUU's at today + 3 days, so it slid from
    Dec 4 to Dec 5 to Dec 6, a Sunday, and DNN's at Dec 6). When the last release we know of is over 100 days old, our
    record is missing newer ones, so there's no estimate (None) until the record is fixed."""
    today = today or dt.date.today()
    doc = doc or _load()
    ann = [r for r in (doc["announced"].get(t) or []) if r.get("date") and r["date"] >= str(today)]
    if ann:
        r = min(ann, key=lambda r: r["date"])
        return {"date": r["date"], "how": "announced", "detail": r["headline"]}
    days = set(doc["past"].get(t) or []) | {r["date"] for r in (doc["announced"].get(t) or [])
                                             if r.get("date") and r["date"] < str(today)}
    past = sorted(dt.date.fromisoformat(d) for d in days if re.match(r"\d{4}-\d{2}-\d{2}$", str(d)))
    # one release per ~quarter: drop same-week repeats (an 8-K and a news story of the same results)
    uniq = []
    for d in past:
        if not uniq or (d - uniq[-1]).days > 20:
            uniq.append(d)
    if not uniq or (today - uniq[-1]).days > 100:
        return None
    cands = [d + dt.timedelta(days=364) for d in uniq if today <= d + dt.timedelta(days=364) <= today + dt.timedelta(days=200)]
    if cands:
        d = min(cands)
        return {"date": str(_weekday(d)), "how": "estimate", "detail": f"52 weeks after {d - dt.timedelta(days=364)}"}
    d = uniq[-1] + dt.timedelta(days=91)
    if d < today:
        return None
    return {"date": str(_weekday(d)), "how": "estimate", "detail": f"about a quarter after {uniq[-1]}"}


if __name__ == "__main__":
    print(refresh_past())
    for t in TICKERS:
        print(t, next_date(t))
