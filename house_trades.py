"""Stock trades by members of the US House in our names, from their Periodic Transaction Reports (STOCK Act), read from
the House Clerk's official disclosure site (disclosures-clerk.house.gov): one small index file per year, then one PDF per
report. Free, no key, no robots rules; the yearly index files are offered for download.

The law (5 U.S.C. 13107(c)) makes it unlawful to obtain or use these reports for a commercial purpose (news media
excepted), for credit ratings or to raise money. A personal research bot is none of those, so: the reports are read
for the team's own research, the parsed data stays on the VM's disk (never in the GitHub saves, never sold or offered
as a service), and Faudel is asked before this ever feeds a real-money account run for anyone else.

What it tells the team: a member of Congress (or their spouse, in the member's report) bought or sold one of our stocks.
Members file up to 45 days after the trade, so the price has usually moved on: it counts from the day the report was
filed, never the trade date. Trades in our names are rare and small; it is context, not a signal.

Daily after the close (records.py): the year's index; every new trade report (filing type P) is read, newest first, up
to 80 a run (the first nights work back through 2024, hourly at night until done). Reports filed on paper are scans with
no text: they are noted and skipped.

bigdata/house/state.json    every report read (id, filed, status)
bigdata/house/trades.json   the trades in our names, with member, district, owner, amount range, trade and filing dates
"""
import datetime as dt
import io
import json
import os
import re
import time
import xml.etree.ElementTree as ET
import zipfile

INDEX = "https://disclosures-clerk.house.gov/public_disc/financial-pdfs/{y}FD.zip"
PDF = "https://disclosures-clerk.house.gov/public_disc/ptr-pdfs/{y}/{doc}.pdf"
FIRST_YEAR = 2024
# the sector map's listed stocks (holders13f.UNIVERSE without the ETFs)
NAMES = {"CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE", "LTBR", "ASPI",
         "EU", "UROY", "URG", "FRMI", "IMSR"}
ROW = re.compile(r"\((?P<tk>[A-Za-z][A-Za-z.\-]{0,7})\)\s*\[(?P<at>[A-Z]{2})\]\s*(?P<tx>S \(partial\)|P|S|E)\s+"
                 r"(?P<d>\d{1,2}/\d{1,2}/\d{4})\s+(?P<n>\d{1,2}/\d{1,2}/\d{4})\s+"
                 r"(?P<amt>\$[\d,]+\s*-\s*\$[\d,]+|Over \$[\d,]+|\$[\d,]+)")
OWNER = {"SP": "spouse", "JT": "joint", "DC": "dependent child"}
# shown as the member's report says, without pointing at family members (private people): "family account"
SHOW_OWNER = {"member": "own account", "joint": "joint account", "spouse": "family account", "dependent child": "family account"}
TX = {"P": "buy", "S": "sell", "S (partial)": "partial sale", "E": "exchange"}
_P = {}


def _paths():
    if not _P:
        import bigdata
        _P["state"] = bigdata.path("house", "state.json")
        _P["trades"] = bigdata.path("house", "trades.json")
    return _P


def _load(k, d):
    try:
        return json.load(open(_paths()[k]))
    except Exception:
        return d


def _save(k, doc):
    p = _paths()[k]
    json.dump(doc, open(p + ".tmp", "w"), separators=(",", ":"))
    os.replace(p + ".tmp", p)


def _fetch(url, timeout=60):
    import contact
    import ratekeeper
    return ratekeeper.fetch(url, {"User-Agent": contact.ua(url=url)}, timeout=timeout)


def _date(s):
    try:
        return dt.datetime.strptime(s.strip(), "%m/%d/%Y").date()
    except Exception:
        return None


def index(year):
    """The year's filings: member, district, filing type, filing date and document id (trade reports are type P)."""
    z = zipfile.ZipFile(io.BytesIO(_fetch(INDEX.format(y=year))))
    name = next(n for n in z.namelist() if n.lower().endswith(".xml"))
    root = ET.fromstring(z.read(name))
    out = []
    for m in root:
        r = {c.tag: (c.text or "").strip() for c in m}
        if r.get("FilingType") != "P" or not r.get("DocID"):
            continue
        d = _date(r.get("FilingDate", ""))
        out.append({"doc": r["DocID"], "year": int(r.get("Year") or year), "filed": str(d) if d else None,
                    "member": " ".join(x for x in (r.get("First"), r.get("Last"), r.get("Suffix")) if x),
                    "district": r.get("StateDst")})
    return out


def text_of(pdf_bytes):
    from pypdf import PdfReader
    r = PdfReader(io.BytesIO(pdf_bytes))
    return "\n".join((p.extract_text() or "") for p in r.pages)


def _amount(s):
    nums = [int(x.replace(",", "")) for x in re.findall(r"\$([\d,]+)", s)]
    if s.startswith("Over"):
        return nums[0] if nums else None, None
    return (nums[0], nums[1]) if len(nums) >= 2 else (nums[0], nums[0]) if nums else (None, None)


def parse(text):
    """Rows of a trade report: ticker, asset type, buy/sell, trade date, notification date, amount range, owner."""
    flat = re.sub(r"\s+", " ", text or "")
    rows, prev = [], 0
    for m in ROW.finditer(flat):
        seg = flat[prev:m.start()]
        tags = list(re.finditer(r"\[[A-Z]{2}\]", seg))  # a row with no ticker (a bond) ends where its asset tag is
        if tags:
            seg = seg[tags[-1].end():]
        own = re.findall(r"(?:^|\s)(SP|JT|DC)\s(?!\d)", seg)  # the row's owner code ("DC 20515" is the Clerk's address)
        lo, hi = _amount(m.group("amt"))
        d, n = _date(m.group("d")), _date(m.group("n"))
        rows.append({"ticker": m.group("tk").upper(), "asset_type": m.group("at"), "tx": TX.get(m.group("tx"), m.group("tx")),
                     "traded": str(d) if d else None, "notified": str(n) if n else None, "amount_low": lo, "amount_high": hi,
                     "amount": m.group("amt"), "owner": OWNER.get(own[-1], "member") if own else "member"})
        prev = m.end()
    return rows


def _lock():
    """One reader at a time (the evening run and the night backfill share the files)."""
    p = os.path.join(os.path.dirname(_paths()["state"]), ".lock")
    try:
        if time.time() - os.path.getmtime(p) < 2 * 3600:
            return None
    except OSError:
        pass
    open(p, "w").write(str(os.getpid()))
    return p


def update(max_pdfs=80, years=None, pause=1.0):
    """Read new trade reports (newest first). Returns the new trades in our names and how many reports are left."""
    lk = _lock()
    if not lk:
        return {"new": [], "processed": 0, "left": None, "errors": ["another House reader is running"]}
    try:
        return _update(max_pdfs, years, pause)
    finally:
        try:
            os.remove(lk)
        except OSError:
            pass


def _update(max_pdfs, years, pause):
    st = _load("state", {"seen": {}, "years_done": []})
    trades = _load("trades", [])
    today = dt.date.today()
    years = years or ([today.year - 1, today.year] if today.month <= 2 else [today.year])
    todo, errors = [], []
    for y in years:
        try:
            todo += [r for r in index(y) if r["doc"] not in st["seen"]]
        except Exception as e:
            errors.append(f"index {y}: {type(e).__name__} {str(e)[:100]}")
    todo.sort(key=lambda r: r.get("filed") or "", reverse=True)
    new, done = [], 0
    try:
        import pypdf  # noqa: F401  (installed from requirements.txt at the bot's next start)
    except ImportError:
        return {"new": [], "processed": 0, "left": len(todo), "errors": errors + ["pypdf not installed yet"]}
    for r in todo[:max_pdfs]:
        try:
            txt = text_of(_fetch(PDF.format(y=r["year"], doc=r["doc"])))
        except Exception as e:
            if "Cooling" in type(e).__name__:
                errors.append("the House site asked us to slow down; the rest waits for the next run")
                break
            st["seen"][r["doc"]] = {"filed": r["filed"], "status": f"error {type(e).__name__}"[:40]}
            errors.append(f"{r['doc']}: {type(e).__name__} {str(e)[:80]}")
            time.sleep(pause)
            continue
        done += 1
        if len(txt.strip()) < 80:
            st["seen"][r["doc"]] = {"filed": r["filed"], "status": "scanned (no text)"}
        else:
            rows = parse(txt)
            ours = [x for x in rows if x["ticker"] in NAMES]
            for x in ours:
                x.update({"member": r["member"], "district": r["district"], "doc": r["doc"], "filed": r["filed"],
                          "url": PDF.format(y=r["year"], doc=r["doc"])})
                trades.append(x)
                new.append(x)
            st["seen"][r["doc"]] = {"filed": r["filed"], "status": "ok", "rows": len(rows), "ours": len(ours)}
        time.sleep(pause)
    left = len(todo) - done
    for y in years:
        if left == 0 and y not in st["years_done"]:
            st["years_done"].append(y)
    st["checked"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    trades.sort(key=lambda x: (x.get("filed") or "", x.get("traded") or ""))
    _save("state", st)
    _save("trades", trades)
    return {"new": new, "processed": done, "left": left, "errors": errors[:8]}


def backfill_years():
    """Years from FIRST_YEAR not yet read to the end (the night job runs until this is empty)."""
    st = _load("state", {"years_done": []})
    return [y for y in range(FIRST_YEAR, dt.date.today().year + 1) if y not in st.get("years_done", [])]


def for_ticker(t, days=365):
    cut = str(dt.date.today() - dt.timedelta(days=days))
    return [x for x in _load("trades", []) if x["ticker"] == t and (x.get("filed") or "") >= cut]


def _who(x):
    d = x.get("district") or ""
    where = f"{d[:2]}-{int(d[2:])}" if len(d) >= 4 and d[2:].isdigit() else d
    name = re.sub(r"^(Hon\.?|Rep\.?)\s+", "", x.get("member") or "")
    return f"Rep. {name} ({where})" if name else "A House member"


def line(t, days=365):
    rows = for_ticker(t, days)
    if not rows:
        return ""
    parts = [f"{_who(x)} {x['tx']} {x['amount']} ({SHOW_OWNER.get(x['owner'], x['owner'])}, traded {x['traded']}, filed {x['filed']})"
             for x in rows[-4:]]
    return f"{t}, House members' trade reports in the last year: " + "; ".join(parts) + "."


def post_text(new, days=10):
    """One line for reports filed in the last few days (backfill finds are never posted)."""
    cut = str(dt.date.today() - dt.timedelta(days=days))
    rows = [x for x in new if (x.get("filed") or "") >= cut]
    if not rows:
        return None
    parts = [f"{_who(x)} reported a {x['tx']} of {x['ticker']}, {x['amount']} ({SHOW_OWNER.get(x['owner'], x['owner'])})"
             f", traded {x['traded']}, filed {x['filed']}" for x in rows[:5]]
    return ("House trade reports in our names: " + "; ".join(parts)
            + ". Members file up to 45 days after trading, so the price has usually moved already.")


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "backfill":
        ys = backfill_years()
        r = update(max_pdfs=int(sys.argv[2]) if len(sys.argv) > 2 else 150, years=ys) if ys else {"new": [], "left": 0}
    else:
        r = update()
    print(json.dumps({k: (len(v) if k == "new" else v) for k, v in r.items()}, indent=1))
