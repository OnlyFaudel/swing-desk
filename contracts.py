"""Federal contracts and grants to our companies, from USAspending.gov (the Treasury's official spending database, API v2;
free, no key, public data under the DATA Act; cite USAspending.gov).

What it tells the team: a new DOE, NNSA or DoD award (Centrus enrichment task orders, BWXT naval and fuel work, Oklo and
NuScale DOE agreements, power supply contracts for Constellation), or an existing award that grew. It is a SLOW source:
agencies post contract actions days to weeks after signing, and DoD contracts are held back 90 days, so the companies'
press releases and DoD's daily contract list usually come first. Here it confirms and sizes what was announced and
catches awards that were never announced.

Daily after the close (records.py): three searches (contracts, IDVs, grants) for every company's names, covering awards
with any action in the last 60 days (the first run covers two years, stored quietly). New awards and awards that grew by
at least $5M and 10% become one feed line.

memory/contracts.json             per company: the biggest awards active in the last year, and the changes seen
bigdata/contracts/awards.json     every award seen (VM disk only: too big for the GitHub saves)
"""
import datetime as dt
import json
import os
import re
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "memory", "contracts.json")
FULL = None  # bigdata/contracts/awards.json, set on first use
API = "https://api.usaspending.gov/api/v2/search/spending_by_award/"
# ticker -> (search texts, recipient names that are really the company: subsidiaries and joint ventures included)
COMPANIES = {
    "BWXT": (["BWX"], r"\bBWX"),
    "LEU": (["Centrus Energy", "American Centrifuge"], r"^CENTRUS ENERGY|^AMERICAN CENTRIFUGE"),
    "OKLO": (["Oklo"], r"^OKLO\b"),
    "SMR": (["NuScale"], r"^NUSCALE"),
    "UUUU": (["Energy Fuels"], r"^ENERGY FUELS"),
    "UEC": (["Uranium Energy"], r"^URANIUM ENERGY CORP"),
    "CCJ": (["Cameco", "Westinghouse Electric"], r"^CAMECO|^WESTINGHOUSE ELECTRIC"),  # Cameco owns 49% of Westinghouse
    "CEG": (["Constellation Energy", "Constellation NewEnergy"], r"^CONSTELLATION (ENERGY|NEWENERGY|NUCLEAR)"),
    "VST": (["Vistra", "Energy Harbor", "Luminant"], r"^VISTRA (CORP|ENERGY|OPERATIONS|RETAIL|ZERO)|^ENERGY HARBOR|^LUMINANT"),
    "TLN": (["Talen Energy", "Susquehanna Nuclear"], r"^TALEN ENERGY|^SUSQUEHANNA NUCLEAR"),
    "NNE": (["Nano Nuclear"], r"^NANO NUCLEAR"),
    "LTBR": (["Lightbridge"], r"^LIGHTBRIDGE"),
    "ASPI": (["ASP Isotopes"], r"^ASP ISOTOPES"),
}
GROUPS = {"contract": ["A", "B", "C", "D"], "idv": ["IDV_A", "IDV_B", "IDV_B_A", "IDV_B_B", "IDV_B_C", "IDV_C", "IDV_D", "IDV_E"],
          "grant": ["02", "03", "04", "05"]}
FIELDS = ["Award ID", "Recipient Name", "Start Date", "End Date", "Award Amount", "Awarding Agency", "Awarding Sub Agency",
          "Award Type", "Description", "generated_internal_id", "Last Modified Date", "Base Obligation Date"]
# the power companies sell electricity, gas and energy-savings work to federal buildings all the time: only big ones count
MIN_POST = {"CEG": 25_000_000, "VST": 25_000_000, "TLN": 25_000_000}
GREW = (5_000_000, 0.10)  # an award "grew" when it rose by at least $5M and 10%
NEW_DAYS = 120            # an award first seen here counts as new if it started within this many days


def _full():
    global FULL
    if FULL is None:
        import bigdata
        FULL = bigdata.path("contracts", "awards.json")
    return FULL


def _load():
    try:
        return json.load(open(_full()))
    except Exception:
        return {"awards": {}, "changes": []}


def _save(doc):
    json.dump(doc, open(_full() + ".tmp", "w"), separators=(",", ":"))
    os.replace(_full() + ".tmp", _full())
    cut = str(dt.date.today() - dt.timedelta(days=365))
    top = {}
    for a in sorted(doc["awards"].values(), key=lambda a: -(a.get("amount") or 0)):
        if (a.get("modified") or "") >= cut and len(top.setdefault(a["ticker"], [])) < 6:
            top[a["ticker"]].append({k: a.get(k) for k in ("award", "recipient", "office", "agency", "what", "amount", "signed",
                                                           "start", "end", "modified", "url")})
    small = {"updated": doc.get("updated"), "source": doc.get("source"), "biggest_active": top, "changes": doc["changes"][-60:],
             "counts": {t: sum(1 for a in doc["awards"].values() if a["ticker"] == t and (a.get("modified") or "") >= cut) for t in top}}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(small, open(OUT + ".tmp", "w"), separators=(",", ":"))
    os.replace(OUT + ".tmp", OUT)


def _post(body):
    import contact
    import ratekeeper
    raw = ratekeeper.fetch(API, {"User-Agent": contact.ua(url=API), "Accept": "application/json", "Content-Type": "application/json"},
                           data=json.dumps(body).encode(), timeout=60)
    return json.loads(raw)


def _ticker(name):
    n = (name or "").upper().strip()
    for t, (_, pat) in COMPANIES.items():
        if re.search(pat, n):
            return t
    return None


def search(start, end, group, max_pages=10):
    terms = sorted({x for v in COMPANIES.values() for x in v[0]})
    out = []
    for page in range(1, max_pages + 1):
        d = _post({"filters": {"award_type_codes": GROUPS[group], "recipient_search_text": terms,
                               "time_period": [{"start_date": str(start), "end_date": str(end)}]},
                   "fields": FIELDS, "sort": "Award Amount", "order": "desc", "limit": 100, "page": page})
        out += d.get("results") or []
        if not (d.get("page_metadata") or {}).get("hasNext"):
            break
        time.sleep(1)
    return out


def update(days=60):
    """New and grown awards since the last run. The first run reads two years and reports nothing as new."""
    doc = _load()
    first = not doc["awards"]
    today = dt.date.today()
    start = today - dt.timedelta(days=730 if first else days)
    new, grew, errors, seen = [], [], [], 0
    for group in GROUPS:
        try:
            rows = search(start, today, group)
        except Exception as e:
            errors.append(f"{group}: {type(e).__name__} {str(e)[:100]}")
            continue
        for r in rows:
            t = _ticker(r.get("Recipient Name"))
            key = r.get("generated_internal_id") or r.get("Award ID")
            if not t or not key:
                continue
            seen += 1
            amt = float(r.get("Award Amount") or 0)
            rec = {"ticker": t, "group": group, "award": r.get("Award ID"), "recipient": r.get("Recipient Name"),
                   "agency": r.get("Awarding Agency"), "office": r.get("Awarding Sub Agency"), "type": r.get("Award Type"),
                   "what": (r.get("Description") or "")[:240], "amount": amt, "start": r.get("Start Date"), "end": r.get("End Date"),
                   "signed": r.get("Base Obligation Date"), "modified": r.get("Last Modified Date"),
                   "url": f"https://www.usaspending.gov/award/{key}"}
            old = doc["awards"].get(key)
            if old is None:
                rec["first_seen"] = str(today)
                begun = rec.get("signed") or rec.get("start") or ""
                if not first and begun >= str(today - dt.timedelta(days=NEW_DAYS)):
                    new.append(rec)
            else:
                rec["first_seen"] = old.get("first_seen")
                was = old.get("amount") or 0
                if amt - was >= GREW[0] and (was <= 0 or amt / was - 1 >= GREW[1]):
                    grew.append({**rec, "was": was})
                    doc["changes"].append({"key": key, "ticker": t, "date": str(today), "from": was, "to": amt})
            doc["awards"][key] = rec
        time.sleep(1)
    doc["changes"] = doc["changes"][-300:]
    cut = str(today - dt.timedelta(days=3 * 366))
    doc["awards"] = {k: v for k, v in doc["awards"].items() if (v.get("modified") or v.get("first_seen") or "") >= cut}
    doc["updated"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    doc["source"] = "USAspending.gov API v2 (awards with any action in the window; posted with a lag, DoD 90 days)"
    _save(doc)
    return {"new": new, "grew": grew, "errors": errors, "rows": seen, "awards": len(doc["awards"]), "first_run": first}


def _usd(x):
    return f"${x / 1e9:,.2f}B" if x >= 1e9 else f"${x / 1e6:,.1f}M" if x >= 1e6 else f"${x / 1e3:,.0f}k"


def post_text(new, grew, min_amount=1_000_000):
    rows = [r for r in new if (r.get("amount") or 0) >= MIN_POST.get(r["ticker"], min_amount)]
    grew = [r for r in grew if (r.get("amount") or 0) >= MIN_POST.get(r["ticker"], min_amount)]
    parts = [f"{r['ticker']} {_usd(r['amount'])} from {r.get('office') or r.get('agency')}: {r['what'][:90].strip().capitalize()} "
             f"(signed {r.get('signed') or r.get('start')})" for r in sorted(rows, key=lambda r: -r["amount"])[:4]]
    parts += [f"{r['ticker']} award grew {_usd(r['was'])} to {_usd(r['amount'])} ({r.get('office') or r.get('agency')}: "
              f"{r['what'][:70].strip().capitalize()})" for r in sorted(grew, key=lambda r: -(r["amount"] - r["was"]))[:3]]
    if not parts:
        return None
    return ("Federal awards (USAspending.gov, which posts with a lag): " + "; ".join(parts)
            + ". Check whether the company already announced it before treating it as news.")


def for_ticker(t, days=365):
    cut = str(dt.date.today() - dt.timedelta(days=days))
    rows = [a for a in _load()["awards"].values() if a["ticker"] == t and (a.get("modified") or "") >= cut]
    return sorted(rows, key=lambda a: -(a.get("amount") or 0))


def line(t):
    try:
        small = json.load(open(OUT))
    except Exception:
        return ""
    rows = (small.get("biggest_active") or {}).get(t) or []
    if not rows:
        return ""
    n = (small.get("counts") or {}).get(t, len(rows))
    return (f"{t} federal awards active in the last year (USAspending.gov): " + "; ".join(
        f"{_usd(a['amount'])} {a.get('office') or a.get('agency')} ({a['what'][:60].strip().lower()}, signed {a.get('signed') or a.get('start')})"
        for a in rows[:3]) + (f"; {n - 3} more" if n > 3 else "") + ".")


if __name__ == "__main__":
    r = update()
    print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in r.items()}, indent=1))
    print(post_text(r["new"], r["grew"]))
