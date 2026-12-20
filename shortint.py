"""Short interest from FINRA, the official source: how many shares of each stock were sold short at the last settlement
date, twice a month (Faudel, Nov 30 2026: "Keep looking for official sources for short interest"). It replaces Yahoo's
short numbers once the bot switches off Yahoo (fundamentals.info), and is checked against Yahoo during the side-by-side.

- Source: FINRA Query API, dataset otcMarket / consolidatedShortInterest. Free, no key; FINRA's equity data terms allow
  non-commercial personal use, and the API is the channel they want used (no scraping). Responsible use: one request
  fetches every stock we follow, and it is only made when a new settlement can be out (18+ days after the last one we
  have), at most once a day, after the close. FINRA publishes about 7 business days after each mid-month and month-end
  settlement (next: Dec 9 and Dec 24, 2026).
- Days to cover comes straight from FINRA (short shares / average daily volume).
- "% short" is short shares / shares outstanding from the SEC filings (fundamentals.json), labelled as such: FINRA has no
  float figure, so it reads a little lower than Yahoo's "% of float".
- CCJ, NXE and DNN also trade in Toronto: FINRA's figure is the US short position only.
- Short interest was already tested as a trading signal and rejected (desk fact, round 73): this feeds the dossiers, the
  squeeze watch and the risk notes, not a rule.

memory/short_interest.json   per ticker: every settlement since FINRA's five-year window (newest last)
"""
import datetime as dt
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "memory", "short_interest.json")
URL = "https://api.finra.org/data/group/otcMarket/name/consolidatedShortInterest"
# the sector map's listed stocks (holders13f.UNIVERSE without the ETFs), plus the rest of the watchlist's power names
NAMES = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE", "LTBR", "ASPI",
         "EU", "UROY", "URG", "FRMI", "IMSR", "GEV", "NRG", "PEG", "EXC", "ETN", "VRT", "PWR"]
US_ONLY = {"CCJ", "NXE", "DNN", "UROY", "EU", "URG", "FRMI"}  # also listed in Toronto (or London): FINRA counts US short positions only
# Dec 19 2026: every settlement is kept ("collect everything", Dec 8), and the first update asks for FINRA's whole
# window once: its API and grid hold five rolling years for listed stocks; the archive files before that are OTC only
# (finra.org's Equity Short Interest Files page), so 2016-20 can't come from FINRA. Was: the last 30 settlements.
BACKFILL_DAYS = 1830
WAIT_DAYS = 18    # a new settlement can be out this long after the last one we have


def _load():
    try:
        return json.load(open(OUT))
    except Exception:
        return {"by_ticker": {}}


def _save(doc):
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(doc, open(OUT + ".tmp", "w"), separators=(",", ":"))
    os.replace(OUT + ".tmp", OUT)


def _post(body):
    import contact
    import ratekeeper
    raw = ratekeeper.fetch(URL, {"User-Agent": contact.ua(url=URL), "Accept": "application/json", "Content-Type": "application/json"},
                           data=json.dumps(body).encode(), timeout=40)
    rows = json.loads(raw or b"[]")
    if not isinstance(rows, list):
        raise ValueError(f"FINRA answered {str(rows)[:160]}")
    return rows


def _slim(r):
    return {"date": r.get("settlementDate"), "short": r.get("currentShortPositionQuantity"),
            "prev": r.get("previousShortPositionQuantity"), "change_pct": r.get("changePercent"),
            "avg_volume": r.get("averageDailyVolumeQuantity"), "days_to_cover": r.get("daysToCoverQuantity"),
            "revised": bool(r.get("revisionFlag")), "split": bool(r.get("stockSplitFlag")), "market": r.get("marketClassCode")}


def due(doc=None, today=None):
    """True when a new settlement can be out and we haven't asked today."""
    doc = doc if doc is not None else _load()
    today = today or dt.date.today()
    if doc.get("checked") == str(today):
        return False
    last = doc.get("latest_settlement")
    if not doc.get("by_ticker") or not last:
        return True
    try:
        return (today - dt.date.fromisoformat(last)).days >= WAIT_DAYS
    except ValueError:
        return True


def update(force=False, names=None, days=400):
    """One request for every stock we follow; merges the answer into memory/short_interest.json."""
    doc = _load()
    today = dt.date.today()
    if not force and not due(doc, today):
        return {"skipped": "not due", "latest_settlement": doc.get("latest_settlement")}
    names = list(names or NAMES)
    backfill = not doc.get("backfilled")
    if backfill:
        days = max(days, BACKFILL_DAYS)
    rows = _post({"limit": 5000, "domainFilters": [{"fieldName": "symbolCode", "values": names}],
                  "dateRangeFilters": [{"fieldName": "settlementDate", "startDate": str(today - dt.timedelta(days=days)),
                                        "endDate": str(today)}]})
    old_latest = doc.get("latest_settlement")
    by = doc.setdefault("by_ticker", {})
    for r in rows:
        t = r.get("symbolCode")
        if t not in names or not r.get("settlementDate"):
            continue
        cur = {x["date"]: x for x in by.get(t, [])}
        cur[r["settlementDate"]] = _slim(r)  # a revised record replaces the old one for the same date
        by[t] = sorted(cur.values(), key=lambda x: x["date"])
    dates = [x[-1]["date"] for x in by.values() if x]
    doc["latest_settlement"] = max(dates) if dates else old_latest
    if backfill and rows:
        doc["backfilled"] = {"on": str(today), "from": min(r["settlementDate"] for r in rows if r.get("settlementDate")),
                             "rows": len(rows)}
    doc["checked"] = str(today)
    doc["updated"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    doc["source"] = "FINRA consolidated short interest (api.finra.org); % short uses SEC shares outstanding"
    _save(doc)
    return {"rows": len(rows), "stocks": sum(1 for t in names if by.get(t)), "latest_settlement": doc["latest_settlement"],
            "new": doc["latest_settlement"] != old_latest}


def history(t):
    return (_load().get("by_ticker") or {}).get(t) or []


def latest(t, shares=None):
    """The last settlement for t, with the one about a month before and % of shares outstanding when shares is given."""
    h = history(t)
    if not h:
        return None
    x = dict(h[-1])
    if len(h) >= 3:
        x["month_before"] = h[-3]["short"]
        x["month_before_date"] = h[-3]["date"]
    if shares and x.get("short"):
        x["pct_of_shares_out"] = round(x["short"] / shares * 100, 2)
    x["us_only"] = t in US_ONLY
    return x


def info_fields(t, shares=None):
    """Yahoo's short-interest keys, from FINRA (fundamentals.info uses them after the switch)."""
    x = latest(t, shares)
    if not x:
        return {}
    try:
        stamp = int(dt.datetime.combine(dt.date.fromisoformat(x["date"]), dt.time(), dt.timezone.utc).timestamp())
    except Exception:
        stamp = None
    return {"sharesShort": x.get("short"), "sharesShortPriorMonth": x.get("month_before"),
            "shortRatio": x.get("days_to_cover"),
            "shortPercentOfFloat": round(x["short"] / shares, 4) if shares and x.get("short") else None,
            "dateShortInterest": stamp, "shortInterestDate": x["date"],
            "shortBasis": "shares outstanding (FINRA has no float)" + ("; US short positions only" if x["us_only"] else ""),
            "shortSource": "FINRA"}


def compare_yahoo(t, y):
    """Side-by-side: Yahoo's short shares vs FINRA's for the same settlement date. Returns (ok, detail) or None."""
    ys, yd = y.get("sharesShort"), y.get("dateShortInterest")
    if not ys or not yd:
        return None
    try:
        day = dt.datetime.fromtimestamp(int(yd), dt.timezone.utc).date()
    except Exception:
        return None
    for x in reversed(history(t)):
        try:
            gap = abs((dt.date.fromisoformat(x["date"]) - day).days)
        except ValueError:
            continue
        if gap <= 1 and x.get("short"):
            return abs(x["short"] / ys - 1) <= 0.02, f"{t} {x['date']}: Yahoo {ys:,.0f} short, FINRA {x['short']:,.0f}"
    return None


def line(t, shares=None):
    """One plain sentence for the dossiers and the team."""
    x = latest(t, shares)
    if not x:
        return ""
    s = f"{t}: {x['short']:,.0f} shares sold short at the {x['date']} settlement"
    if x.get("pct_of_shares_out") is not None:
        s += f" ({x['pct_of_shares_out']}% of shares outstanding)"
    if x.get("days_to_cover") is not None:
        s += f", {x['days_to_cover']} days to cover"
    if x.get("month_before"):
        s += f", {x['short'] / x['month_before'] - 1:+.0%} vs a month before"
    if x["us_only"]:
        s += "; US positions only (it also trades outside the US)"
    return s + " (FINRA)."


if __name__ == "__main__":
    import sys
    print(json.dumps(update(force="--force" in sys.argv), indent=1))
