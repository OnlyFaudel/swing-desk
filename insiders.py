"""Insider trades from the official source: SEC Form 4 filings (replaces Yahoo's insider table, Faudel Nov 29 2026:
move off Yahoo; public, legal sources only).

Every Form 4 a company's insiders file lists the company as issuer, so the company's own filing list on EDGAR has them
all. Each one is read from its XML: who (name, role), what (open-market buy P, sale S, option exercise M, tax
withholding F, grant A, gift G), shares, price, what they hold after, and since April 2023 whether the trade was under
a pre-set Rule 10b5-1 plan (the box on the form; older forms only say so in a footnote). A sale under a plan was set up
months earlier and says little; a sale outside a plan, or any open-market buy, is the insider choosing the moment.

U.S. filers only: Cameco, NexGen and Denison file in Canada (their insiders report on SEDI, pending the Hunter's check
of its terms).

bigdata/insiders/form4.json  everything since 2016 (VM disk): {"trades": {ticker: [...]}, "seen": {...}, "backfill": {...}}
memory/insider_trades.json   the last 400 days, for the team and the dossiers (saved to GitHub)
python insiders.py update     new filings for every stock (evening)
python insiders.py backfill   older filings back to 2016, paced (nights, resumable)
"""
import datetime as dt
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.abspath(__file__))
RECENT = os.path.join(ROOT, "memory", "insider_trades.json")
OUT = None  # bigdata/insiders/form4.json, set on first use (DESK_BIG may move it)
US = ["UEC", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE"]
OLDEST = "2016-01-01"
CODES = {"P": "buy", "S": "sell", "M": "option exercise", "F": "tax withholding", "A": "grant", "G": "gift", "D": "returned to company",
         "C": "conversion", "X": "option exercise", "J": "other", "I": "discretionary", "W": "will or inheritance", "K": "swap"}


def _get(url):
    import contact
    import ratekeeper
    return ratekeeper.fetch(url, {"User-Agent": contact.ua(url=url)}, timeout=30)


def _out():
    global OUT
    if OUT is None:
        import bigdata
        OUT = bigdata.path("insiders", "form4.json")
    return OUT


def _load():
    try:
        return json.load(open(_out()))
    except Exception:
        return {"trades": {}, "seen": {}, "backfill": {}}


def _save(doc):
    doc["updated"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    for t in doc["trades"]:
        doc["trades"][t].sort(key=lambda x: (x["date"], x.get("filed", "")), reverse=True)
    json.dump(doc, open(_out() + ".tmp", "w"), separators=(",", ":"))
    os.replace(_out() + ".tmp", _out())
    cut = str(dt.date.today() - dt.timedelta(days=400))  # the recent part for the team (GitHub)
    rec = {"updated": doc["updated"], "source": "SEC Form 4 (insiders.py)",
           "trades": {t: [{k: v for k, v in r.items() if k not in ("url", "footnotes")} for r in rows if r["date"] >= cut]
                      for t, rows in doc["trades"].items()}}
    os.makedirs(os.path.dirname(RECENT), exist_ok=True)
    json.dump(rec, open(RECENT + ".tmp", "w"), separators=(",", ":"))
    os.replace(RECENT + ".tmp", RECENT)


def _txt(el, path):
    x = el.find(path)
    return (x.text or "").strip() if x is not None and x.text else ""


def parse(xml_bytes):
    """One Form 4 XML -> [trade dicts] (non-derivative table: the shares themselves)."""
    root = ET.fromstring(xml_bytes)
    owners = []
    for ro in root.findall("reportingOwner"):
        rel = ro.find("reportingOwnerRelationship")
        role = []
        if rel is not None:
            if _txt(rel, "isDirector") in ("1", "true"):
                role.append("director")
            if _txt(rel, "isOfficer") in ("1", "true"):
                role.append(_txt(rel, "officerTitle") or "officer")
            if _txt(rel, "isTenPercentOwner") in ("1", "true"):
                role.append("10% owner")
            if _txt(rel, "isOther") in ("1", "true"):
                role.append(_txt(rel, "otherText") or "other")
        owners.append({"who": _txt(ro, "reportingOwnerId/rptOwnerName"), "role": ", ".join(role)})
    plan_box = _txt(root, "aff10b5One") in ("1", "true")
    notes = " ".join((f.text or "") for f in root.findall("footnotes/footnote"))
    plan_note = bool(re.search(r"10b5-1", notes, re.I))
    out = []
    for tr in root.findall("nonDerivativeTable/nonDerivativeTransaction"):
        code = _txt(tr, "transactionCoding/transactionCode")
        try:
            sh = float(_txt(tr, "transactionAmounts/transactionShares/value") or 0)
            px = float(_txt(tr, "transactionAmounts/transactionPricePerShare/value") or 0)
            after = float(_txt(tr, "postTransactionAmounts/sharesOwnedFollowingTransaction/value") or 0)
        except ValueError:
            continue
        fn = " ".join(x.get("id", "") for x in tr.iter("footnoteId"))
        out.append({"date": _txt(tr, "transactionDate/value")[:10], "code": code, "kind": CODES.get(code, code),
                    "shares": sh, "price": px, "value_usd": round(sh * px, 2) if px else None,
                    "acq_disp": _txt(tr, "transactionAmounts/transactionAcquiredDisposedCode/value"), "owned_after": after,
                    "plan_10b5_1": plan_box or (plan_note and code == "S"), "plan_from": "form box" if plan_box else ("footnote" if plan_note else None),
                    "who": owners[0]["who"] if owners else "", "role": owners[0]["role"] if owners else "", "footnotes": fn or None})
    return out


def _filings(cik, oldest=OLDEST, older=False):
    """Form 4 accessions for an issuer: (accession, filed date, primary XML name). older=True also reads EDGAR's older pages."""
    sub = json.loads(_get(f"https://data.sec.gov/submissions/CIK{cik}.json"))
    blocks = [sub["filings"]["recent"]]
    if older:
        for f in sub["filings"].get("files") or []:
            if f.get("filingTo", "9999") >= oldest:
                blocks.append(json.loads(_get("https://data.sec.gov/submissions/" + f["name"])))
                time.sleep(0.2)
    out = []
    for b in blocks:
        for form, acc, fdate, doc in zip(b["form"], b["accessionNumber"], b["filingDate"], b["primaryDocument"]):
            if form in ("4", "4/A") and fdate >= oldest:
                out.append((acc, fdate, re.sub(r"^xsl[^/]+/", "", doc)))
    return out


def _read(doc, t, cik, items, pace=0.25, limit=400):
    seen = set(doc["seen"].setdefault(t, []))
    n = 0
    for acc, fdate, xmlname in items:
        if acc in seen or n >= limit:
            continue
        url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc.replace('-', '')}/{xmlname}"
        try:
            rows = parse(_get(url)) if xmlname.lower().endswith(".xml") else []
        except Exception as e:
            print("form 4", t, acc, e)
            rows = None
        if rows is not None:
            for r in rows:
                r.update({"filed": fdate, "accession": acc, "url": url})
            doc["trades"].setdefault(t, []).extend(rows)
            doc["seen"][t].append(acc)
            seen.add(acc)
            n += 1
        time.sleep(pace)
    return n


def update(tickers=US):
    """New Form 4s since last time (the 'recent' list covers months to years)."""
    import earnings
    doc = _load()
    new = 0
    for t in tickers:
        cik = earnings.cik(t)
        if not cik:
            continue
        try:
            new += _read(doc, t, cik, _filings(cik))
        except Exception as e:
            print("insiders update", t, e)
        _save(doc)
    return new


def _lock(path, max_age=7200):
    try:
        if os.path.exists(path) and time.time() - os.path.getmtime(path) < max_age:
            pid = int((open(path).read().strip() or "0"))
            if pid and os.path.exists(f"/proc/{pid}"):
                return False
        open(path, "w").write(str(os.getpid()))
    except Exception:
        pass
    return True


def backfill(tickers=US, max_reads=1500):
    """Older Form 4s back to 2016 (EDGAR's older filing pages), resumable; one stock at a time."""
    import earnings
    if not _lock(_out() + ".lock"):
        return {"skipped": "another backfill is running"}
    doc = _load()
    reads = 0
    for t in tickers:
        if doc["backfill"].get(t) == "done" or reads >= max_reads:
            continue
        cik = earnings.cik(t)
        if not cik:
            doc["backfill"][t] = "done"
            continue
        items = _filings(cik, older=True)
        reads += _read(doc, t, cik, items, limit=max_reads - reads)
        if all(a in set(doc["seen"].get(t, [])) for a, _, _ in items):
            doc["backfill"][t] = "done"
        _save(doc)
        print(f"insiders backfill {t}: {len(doc['trades'].get(t, []))} trades, {reads} reads so far", flush=True)
    try:
        os.remove(_out() + ".lock")
    except Exception:
        pass
    return {"reads": reads, "done": [t for t, v in doc["backfill"].items() if v == "done"]}


def trades(t, since=None):
    """One stock's trades (the VM's full file, or the recent file where that's all there is)."""
    doc = _load()
    if not doc.get("trades"):
        try:
            doc = json.load(open(RECENT))
        except Exception:
            doc = {"trades": {}}
    rows = (doc["trades"].get(t) or [])
    return [r for r in rows if not since or r["date"] >= since]


def summary(t, days=365):
    """What people.py showed from Yahoo: sold/bought in the last year, sellers; plus the planned/unplanned split."""
    cut = str(dt.date.today() - dt.timedelta(days=days))
    rows = trades(t, cut)
    sells = [r for r in rows if r["code"] == "S"]
    buys = [r for r in rows if r["code"] == "P"]
    return {"sold_usd": round(sum(r["value_usd"] or 0 for r in sells)), "bought_usd": round(sum(r["value_usd"] or 0 for r in buys)),
            "net_usd": round(sum(r["value_usd"] or 0 for r in buys) - sum(r["value_usd"] or 0 for r in sells)),
            "sellers": sorted({r["who"] for r in sells}),
            "sold_outside_a_plan_usd": round(sum(r["value_usd"] or 0 for r in sells if not r.get("plan_10b5_1"))),
            "open_market_buyers": sorted({r["who"] for r in buys}), "source": "SEC Form 4"}


def events():
    """Dated events for the playbook: open-market buys, and sales outside a 10b5-1 plan (one per stock and day)."""
    out = {}
    for t, rows in (_load().get("trades") or {}).items():
        for r in rows:
            if r["code"] == "P":
                k, ty = (t, r["date"], "insider_open_market_buy"), "insider_open_market_buy"
            elif r["code"] == "S" and not r.get("plan_10b5_1") and r.get("plan_from") is None and r["filed"] >= "2023-04-01":
                k, ty = (t, r["date"], "insider_sale_no_plan"), "insider_sale_no_plan"
            elif r["code"] == "S" and r.get("plan_10b5_1"):
                k, ty = (t, r["date"], "insider_sale_planned"), "insider_sale_planned"
            else:
                continue
            e = out.setdefault(k, {"ticker": t, "date": r["date"], "type": ty, "title": "", "source": "SEC Form 4", "value_usd": 0,
                                   "r0": None, "r1": None, "r5": None, "r20": None, "r60": None, "x5": None, "x20": None, "who": set()})
            e["value_usd"] += r["value_usd"] or 0
            e["who"].add(r["who"])
    for e in out.values():
        e["who"] = sorted(e["who"])
        e["title"] = (f"{', '.join(e['who'][:3])}: {e['type'].replace('insider_', '').replace('_', ' ')} "
                      f"${e['value_usd']:,.0f}")[:160]
    return list(out.values())


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "update":
        print("insiders update:", update(), flush=True)
    elif len(sys.argv) > 1 and sys.argv[1] == "backfill":
        print("insiders backfill:", backfill(), flush=True)
