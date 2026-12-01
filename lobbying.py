"""Federal lobbying reports for our companies and their trade group, from the official Lobbying Disclosure Act database
(LDA.gov, run by the Senate Office of Public Records and the House Clerk). Free, no key needed at 15 requests a minute;
the terms allow automated reading, ask that the data be cited with the date it was retrieved and not altered.

What it tells the team: who each company pays to lobby, how much per quarter (outside firms report the fee as income,
in-house teams report their own spending as expenses), which issues (ENG energy, FUE fuel, UTI utilities, DEF defense...),
which bills by number, and which parts of government they lobbied. A company that suddenly doubles its lobbying, or
starts lobbying on a specific bill, is telling us what it is fighting for. Reports are due 20 days after each quarter
(Jan 20, Apr 20, Jul 20, Oct 20) and become public the moment they are posted (dt_posted).

Daily after the close (records.py): one query per company for reports posted since the last check; the first run reads
back to 2023. Every report is kept with its posting time.

memory/lobbying.json              the per-company summary (last four quarters, change vs a year before, issues, bills) and
                                  the reports posted in the last 60 days
bigdata/lobbying/filings.json     every report since 2023 (VM disk only: too big for the GitHub saves)
"""
import datetime as dt
import json
import os
import re
import time
import urllib.parse

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "memory", "lobbying.json")
FULL = None  # bigdata/lobbying/filings.json, set on first use
API = "https://lda.gov/api/v1/filings/"
SINCE = "2023-01-01"
PAUSE = 4.5  # 15 requests a minute without a key
# query text (the API matches client names that contain it) -> the client names that are really ours, and our tickers
CLIENTS = {
    "Constellation Energy": (r"^CONSTELLATION ENERGY|^EXELON GENERATION", ["CEG"]),
    "Vistra": (r"^VISTRA|ENERGY HARBOR", ["VST"]),
    "Talen Energy": (r"^TALEN ENERGY", ["TLN"]),
    "Cameco": (r"^CAMECO", ["CCJ"]),
    "Westinghouse Electric": (r"^WESTINGHOUSE ELECTRIC", ["CCJ"]),  # Cameco owns 49%
    "Centrus": (r"^CENTRUS|AMERICAN CENTRIFUGE", ["LEU"]),
    "Oklo": (r"^OKLO\b", ["OKLO"]),
    "NuScale": (r"^NUSCALE", ["SMR"]),
    "BWX": (r"^BWX", ["BWXT"]),
    "Energy Fuels": (r"^ENERGY FUELS", ["UUUU"]),
    "Uranium Energy": (r"^URANIUM ENERGY CORP", ["UEC"]),
    "Nano Nuclear": (r"^NANO NUCLEAR", ["NNE"]),
    "Lightbridge": (r"^LIGHTBRIDGE CORP", ["LTBR"]),
    "Ur-Energy": (r"^UR-ENERGY", ["URG"]),
    "enCore Energy": (r"^ENCORE ENERGY", ["EU"]),
    "Uranium Producers of America": (r"^URANIUM PRODUCERS OF AMERICA", ["UEC", "UUUU", "URG", "EU", "CCJ"]),
    "Nuclear Energy Institute": (r"^NUCLEAR ENERGY INSTITUTE", ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST",
                                                               "TLN", "OKLO", "SMR", "NNE"]),
}
SHORT = {"Constellation Energy": "Constellation", "Talen Energy": "Talen", "Westinghouse Electric": "Westinghouse",
         "BWX": "BWXT", "Uranium Energy": "Uranium Energy Corp", "Nano Nuclear": "NANO Nuclear", "enCore Energy": "enCore"}
ISSUES = {"ENG": "energy", "FUE": "fuel", "UTI": "utilities", "DEF": "defense", "TAX": "taxes", "ENV": "environment",
          "SCI": "science and technology", "BUD": "budget", "TRD": "trade", "GOV": "government issues", "HOM": "homeland security",
          "NAT": "natural resources", "WAS": "waste", "FOR": "foreign relations", "CPI": "computers and IT", "LBR": "labor",
          "TRA": "transportation", "MAN": "manufacturing", "IND": "Indian affairs", "AER": "aerospace", "CAW": "clean air and water"}
BILL = re.compile(r"(?<![A-Za-z.])(H\.?\s?R\.?|S\.|H\.?\s?Res\.?|S\.?\s?Res\.?)\s?(\d{1,5})\b", re.I)
PERIOD = {"first_quarter": "Q1", "second_quarter": "Q2", "third_quarter": "Q3", "fourth_quarter": "Q4", "mid_year": "H1", "year_end": "H2"}


def _full():
    global FULL
    if FULL is None:
        import bigdata
        FULL = bigdata.path("lobbying", "filings.json")
    return FULL


def _load():
    try:
        return json.load(open(_full()))
    except Exception:
        return {"filings": {}, "checked": {}}


def _save(doc):
    json.dump(doc, open(_full() + ".tmp", "w"), separators=(",", ":"))
    os.replace(_full() + ".tmp", _full())
    cut = str(dt.date.today() - dt.timedelta(days=60))
    recent = sorted((dict({k: v for k, v in f.items() if k not in ("about", "entities")}, about=(f.get("about") or "")[:160])
                     for f in doc["filings"].values() if (f.get("posted") or "") >= cut), key=lambda f: f.get("posted") or "", reverse=True)
    small = {"updated": doc.get("updated"), "source": doc.get("source"), "summary": doc.get("summary") or {}, "recent": recent[:120]}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(small, open(OUT + ".tmp", "w"), separators=(",", ":"))
    os.replace(OUT + ".tmp", OUT)


def _get(url):
    import contact
    import ratekeeper
    return json.loads(ratekeeper.fetch(url, {"User-Agent": contact.ua(url=url), "Accept": "application/json"}, timeout=40))


def _bills(text):
    out = []
    for pre, n in BILL.findall(text or ""):
        k = re.sub(r"[\s.]", "", pre).upper()
        name = {"HR": "H.R.", "S": "S.", "HRES": "H.Res.", "SRES": "S.Res."}.get(k)
        if name and f"{name} {n}" not in out:
            out.append(f"{name} {n}")
    return out[:12]


def _slim(f, tickers, who=None):
    acts = f.get("lobbying_activities") or []
    amt = f.get("income") or f.get("expenses")
    try:
        amt = float(amt) if amt is not None else None
    except ValueError:
        amt = None
    text = " ".join(a.get("description") or "" for a in acts)
    return {"id": f.get("filing_uuid"), "tickers": tickers, "who": who, "client": (f.get("client") or {}).get("name"),
            "registrant": (f.get("registrant") or {}).get("name"),
            "in_house": ((f.get("client") or {}).get("name") or "").upper()[:20] == ((f.get("registrant") or {}).get("name") or "").upper()[:20],
            "type": f.get("filing_type"), "year": f.get("filing_year"), "period": PERIOD.get(f.get("filing_period"), f.get("filing_period")),
            "amount": amt, "posted": f.get("dt_posted"),
            "issues": sorted({a.get("general_issue_code") for a in acts if a.get("general_issue_code")}),
            "bills": _bills(text), "about": text[:400],
            "entities": sorted({g.get("name") for a in acts for g in (a.get("government_entities") or []) if g.get("name")})[:12],
            "lobbyists": len({(lb.get("lobbyist") or {}).get("id") for a in acts for lb in (a.get("lobbyists") or [])}),
            "url": f.get("filing_document_url")}


def update(max_pages=8):
    """New reports for every client since its last check (first run: back to 2023). Returns the new ones."""
    doc = _load()
    new = []
    errors = []
    for q, (pat, tickers) in CLIENTS.items():
        since = doc["checked"].get(q)
        after = str(dt.date.fromisoformat(since) - dt.timedelta(days=2)) if since else SINCE
        url = API + "?" + urllib.parse.urlencode({"client_name": q, "filing_dt_posted_after": after, "ordering": "-dt_posted",
                                                   "page_size": 25})
        ok = True
        for _ in range(max_pages):
            try:
                d = _get(url)
            except Exception as e:
                errors.append(f"{q}: {type(e).__name__} {str(e)[:80]}")
                ok = False
                break
            for f in d.get("results") or []:
                name = (f.get("client") or {}).get("name") or ""
                if not re.search(pat, name.upper().strip()):
                    continue
                fid = f.get("filing_uuid")
                if fid and fid not in doc["filings"]:
                    doc["filings"][fid] = _slim(f, tickers, SHORT.get(q, q))
                    new.append(doc["filings"][fid])
            url = d.get("next")
            time.sleep(PAUSE)
            if not url:
                break
        if ok:
            doc["checked"][q] = str(dt.date.today())
        json.dump(doc, open(_full() + ".tmp", "w"), separators=(",", ":"))  # keep each company's progress if a restart cuts the run
        os.replace(_full() + ".tmp", _full())
    cut = str(dt.date.today() - dt.timedelta(days=3 * 366))
    doc["filings"] = {k: v for k, v in doc["filings"].items() if (v.get("posted") or "") >= cut}
    doc["summary"] = summary(doc)
    doc["updated"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    doc["source"] = f"LDA.gov lobbying disclosure API, retrieved {dt.date.today()}"
    _save(doc)
    return {"new": new, "errors": errors, "filings": len(doc["filings"])}


def _quarter_key(f):
    return f"{f.get('year')}-{f.get('period')}"


GROUPS = {"NUCLEAR ENERGY INSTITUTE": "Nuclear Energy Institute", "URANIUM PRODUCERS OF AMERICA": "Uranium Producers of America"}


def _who(f):
    """The company tickers a report counts for, or the trade group's own name (a group's spend isn't added to members)."""
    c = (f.get("client") or "").upper()
    for k, v in GROUPS.items():
        if c.startswith(k):
            return [v]
    return f.get("tickers") or []


def summary(doc=None):
    """Per ticker (and per trade group): spend in each of the last four reported quarters (outside firms' fees plus the
    in-house team's own spending; an amendment replaces the report it corrects), the issues and the bills named."""
    doc = doc or _load()
    rows = [f for f in doc["filings"].values() if f.get("type") not in ("RR", "RA") and str(f.get("period") or "").startswith("Q")]
    by = {}
    for f in _dedupe_amendments(rows):
        for t in _who(f):
            s = by.setdefault(t, {"quarters": {}, "issues": {}, "bills": {}, "firms": set()})
            q = _quarter_key(f)
            s["quarters"][q] = s["quarters"].get(q, 0) + (f.get("amount") or 0)
            for i in f.get("issues") or []:
                s["issues"][i] = s["issues"].get(i, 0) + 1
            for b in f.get("bills") or []:
                s["bills"][b] = s["bills"].get(b, 0) + 1
            if not f.get("in_house"):
                s["firms"].add(f.get("registrant"))
    out = {}
    for t, s in by.items():
        qs = sorted(s["quarters"])[-4:]
        last = qs[-1] if qs else None
        ago = f"{int(last[:4]) - 1}{last[4:]}" if last else None
        before = s["quarters"].get(ago)
        out[t] = {"spend_by_quarter": {q: round(s["quarters"][q]) for q in qs},
                  "change_vs_year_before": round(s["quarters"][last] / before - 1, 2) if last and before else None,
                  "top_issues": [ISSUES.get(i, i) for i, _ in sorted(s["issues"].items(), key=lambda x: -x[1])[:5]],
                  "bills": [b for b, _ in sorted(s["bills"].items(), key=lambda x: -x[1])[:6]],
                  "outside_firms": len({x for x in s["firms"] if x})}
    return out


def _dedupe_amendments(rows):
    """Amended reports (types ending in A, e.g. Q3A) restate a quarter: keep the latest per firm and quarter."""
    best = {}
    for f in sorted(rows, key=lambda f: f.get("posted") or ""):
        best[(f.get("registrant"), f.get("client"), _quarter_key(f))] = f
    return list(best.values())


def for_ticker(t, days=400):
    doc = _load()
    cut = str(dt.date.today() - dt.timedelta(days=days))
    rows = [f for f in doc["filings"].values() if t in _who(f) and (f.get("posted") or "") >= cut]  # trade groups by their own name
    return sorted(_dedupe_amendments(rows), key=lambda f: f.get("posted") or "", reverse=True)


def _small():
    try:
        return json.load(open(OUT))
    except Exception:
        return {}


def line(t):
    s = (_small().get("summary") or {}).get(t)
    if not s or not s.get("spend_by_quarter"):
        return ""
    q = s["spend_by_quarter"]
    txt = f"{t} lobbying (LDA.gov): " + ", ".join(f"{k.split('-')[1]} {k.split('-')[0]} ${v / 1000:,.0f}k" for k, v in q.items())
    if s.get("change_vs_year_before") is not None:
        txt += f" ({s['change_vs_year_before']:+.0%} vs the same quarter a year before)"
    if s.get("top_issues"):
        txt += f"; issues: {', '.join(s['top_issues'][:3])}"
    if s.get("bills"):
        txt += f"; bills named: {', '.join(s['bills'][:4])}"
    return txt + "."


def post_text(new, days=4):
    """One short line for the feed about reports posted in the last few days (None when there are none; the first run's
    backfill is never posted)."""
    cut = str(dt.date.today() - dt.timedelta(days=days))
    rows = [f for f in _dedupe_amendments(new) if f.get("type") not in ("RR", "RA") and (f.get("posted") or "") >= cut]
    if not rows:
        return None
    by = {}
    for f in rows:
        by.setdefault(f.get("who") or f["client"], []).append(f)
    parts = []
    for c, fs in sorted(by.items(), key=lambda x: -sum(f.get("amount") or 0 for f in x[1]))[:6]:
        amt = sum(f.get("amount") or 0 for f in fs)
        bills = sorted({b for f in fs for b in f.get("bills") or []})[:3]
        iss = sorted({ISSUES.get(i, i) for f in fs for i in f.get("issues") or []})[:3]
        parts.append(f"{c} {len(fs)} report{'s' if len(fs) > 1 else ''}" + (f", ${amt / 1000:,.0f}k" if amt else "")
                     + (f" ({', '.join(iss)}" + (f"; {', '.join(bills)}" if bills else "") + ")" if iss else ""))
    more = len(by) - len(parts)
    return "New lobbying reports posted (LDA.gov): " + "; ".join(parts) + (f"; and {more} more" if more > 0 else "") + "."


if __name__ == "__main__":
    r = update()
    print(json.dumps({"new": len(r["new"]), "errors": r["errors"], "filings": r["filings"]}, indent=1))
    print(post_text(r["new"][:30]))
