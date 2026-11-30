"""Who owns the whole nuclear group, and who shares owners with whom (Faudel, Nov 29 2026: "put shared owners on the
sector map. For each of our stocks, show which other nuclear names share its biggest holders and ETFs, including names
we don't trade, so the team knows what could get dragged along when one of those holders buys or sells.")

Source: the SEC's quarterly Form 13F data sets (official, free; every institution with $100M+ reports its U.S. holdings
within 45 days of each quarter's end). One zip per quarter (~100 MB, kept on the VM disk), streamed row by row, so the
small VM never loads the 4 million rows at once. Holdings, not trades: good for who owns what, never for timing.

Shared ownership between two stocks A and B ("common ownership", the measure behind Anton and Polk's 2014 study
"Connected Stocks"): the sum, over every manager that holds both, of the smaller of its share of A's 13F-reported
shares and its share of B's. Computed twice: with everyone, and without the index giants (BlackRock, Vanguard, State
Street, Geode, Northern Trust...), whose buying follows index money rather than a view on the group. ETFs count through
their managers (Mirae Asset for Global X's URA, VanEck for NLR, Sprott for URNM); the ETFs themselves are in the universe
too, so we also see who owns the ETFs.

memory/shared_owners.json    the latest quarter: top holders per name, overlap with every other name, the top shared holders
memory/holders13f/<period>.json  each quarter's holdings per name (for adds and cuts between quarters)"""
import csv
import datetime as dt
import time
import io
import json
import os
import re
import zipfile

import bigdata
import contact
import ratekeeper

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "memory", "shared_owners.json")
HIST = os.path.join(ROOT, "memory", "holders13f")
PAGE = "https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets"
# common shares (CUSIP) of every listed name in the group, ours and not; ETFs too. Read off the 13F data itself (Nov 29).
UNIVERSE = {"CCJ": "13321L108", "NXE": "65340P106", "UEC": "916896103", "DNN": "248356107", "UUUU": "292671708",
            "LEU": "15643U104", "BWXT": "05605H100", "CEG": "21037T109", "VST": "92840M102", "TLN": "87422Q109",
            "OKLO": "02156V109", "SMR": "67079K100", "NNE": "63010H108", "LTBR": "53224K302", "ASPI": "00218A105",
            "EU": "29259W700", "UROY": "91702V101", "URG": "91688R108", "FRMI": "314911108", "IMSR": "881454102",
            "URA": "37954Y871", "NLR": "92189F601", "URNM": "85208P303"}
ETFS = {"URA", "NLR", "URNM"}
OURS = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE"]
INDEX = re.compile(r"BLACKROCK|VANGUARD|STATE STREET|GEODE|NORTHERN TRUST|CHARLES SCHWAB|DIMENSIONAL|INVESCO|"
                   r"NORGES|LEGAL & GENERAL|UBS ASSET|NUVEEN|TIAA|PARAMETRIC|SSGA|DEUTSCHE BANK AG|BNY MELLON|MELLON", re.I)
_CUS = {v: k for k, v in UNIVERSE.items()}


def _date(s):
    try:
        return dt.datetime.strptime(s, "%d-%b-%Y").date()
    except Exception:
        return None


def parse(path):
    """One quarterly zip -> {"period", "holders": {ticker: {cik: [manager, shares, value]}}, "aum": {cik: total value}}."""
    z = zipfile.ZipFile(path)
    sub, cover, summ = {}, {}, {}
    with z.open("SUBMISSION.tsv") as fh:
        for r in csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8", errors="ignore"), delimiter="\t"):
            if r["SUBMISSIONTYPE"].startswith("13F-HR"):
                sub[r["ACCESSION_NUMBER"]] = (r["CIK"], r["PERIODOFREPORT"], r["FILING_DATE"], r["SUBMISSIONTYPE"])
    with z.open("COVERPAGE.tsv") as fh:
        for r in csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8", errors="ignore"), delimiter="\t"):
            cover[r["ACCESSION_NUMBER"]] = (r["FILINGMANAGER_NAME"], r["ISAMENDMENT"], r["AMENDMENTTYPE"])
    with z.open("SUMMARYPAGE.tsv") as fh:
        for r in csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8", errors="ignore"), delimiter="\t"):
            try:
                summ[r["ACCESSION_NUMBER"]] = float(r["TABLEVALUETOTAL"] or 0)
            except ValueError:
                pass
    periods = {}
    for a, (cik, per, fd, st) in sub.items():
        periods[per] = periods.get(per, 0) + 1
    period = max(periods, key=periods.get)
    # which filings count for each manager: the original plus "new holdings" amendments; a restatement replaces them
    by_cik = {}
    for a, (cik, per, fd, st) in sub.items():
        if per != period:
            continue
        by_cik.setdefault(cik, []).append((dt.datetime.strptime(fd, "%d-%b-%Y"), a))
    use = set()
    for cik, lst in by_cik.items():
        lst.sort()
        keep = []
        for when, a in lst:
            amend, atype = (cover.get(a) or ("", "", ""))[1:]
            if amend == "Y" and str(atype).upper().startswith("RESTATEMENT"):
                keep = [a]
            else:
                keep.append(a)
        use.update(keep)
    holders, opts = {}, {}
    with z.open("INFOTABLE.tsv") as fh:
        rd = csv.reader(io.TextIOWrapper(fh, encoding="utf-8", errors="ignore"), delimiter="\t")
        ix = {h: i for i, h in enumerate(next(rd))}
        ic, ia, iv, isa, ipc, ist = ix["CUSIP"], ix["ACCESSION_NUMBER"], ix["VALUE"], ix["SSHPRNAMT"], ix["PUTCALL"], ix["SSHPRNAMTTYPE"]
        for row in rd:
            t = _CUS.get(row[ic].upper())
            if not t or row[ia] not in use:
                continue
            cik = sub[row[ia]][0]
            try:
                val, sh = float(row[iv] or 0), float(row[isa] or 0)
            except ValueError:
                continue
            if row[ipc]:
                o = opts.setdefault(t, {}).setdefault(cik, [0.0, 0.0])
                o[0 if row[ipc].lower() == "call" else 1] += val
                continue
            if row[ist] and row[ist].upper() != "SH":
                continue
            h = holders.setdefault(t, {}).setdefault(cik, [cover.get(row[ia], ("?",))[0], 0.0, 0.0])
            h[1] += sh; h[2] += val
    aum, filed = {}, {}
    for a in use:
        cik = sub[a][0]
        aum[cik] = aum.get(cik, 0.0) + summ.get(a, 0.0)
        d = _date(sub[a][2])
        if d and (cik not in filed or str(d) < filed[cik]):
            filed[cik] = str(d)  # the day its holdings went public (the original filing; amendments come later)
    return {"period": str(_date(period) or period), "holders": holders, "options": opts, "aum": aum,
            "filings": len(use), "filed": filed}


def overlap(holders, exclude_index=False):
    """Shared ownership between every pair: sum over shared managers of min(share of A, share of B)."""
    share = {}
    for t, hs in holders.items():
        tot = sum(h[1] for h in hs.values()) or 1.0
        share[t] = {c: h[1] / tot for c, h in hs.items() if not (exclude_index and INDEX.search(h[0] or ""))}
    out = {}
    for a in share:
        out[a] = {}
        for b in share:
            if a == b:
                continue
            common = set(share[a]) & set(share[b])
            out[a][b] = round(sum(min(share[a][c], share[b][c]) for c in common), 4)
    return out


def summarize(q, prev=None, top=12):
    """The file the team reads: top holders, overlaps (all and without index giants), the biggest shared holders, and
    adds/cuts against the previous quarter."""
    hold = q["holders"]
    ov_all, ov_act = overlap(hold), overlap(hold, exclude_index=True)
    names = {}
    for t, hs in hold.items():
        tot = sum(h[1] for h in hs.values()) or 1.0
        rows = sorted(hs.items(), key=lambda kv: -kv[1][2])
        names[t] = {"holders_13f": len(hs), "shares_13f": round(tot), "value_13f_usd": round(sum(h[2] for h in hs.values())),
                    "top": [{"manager": h[0], "cik": c, "share_of_13f": round(h[1] / tot, 4), "value_usd": round(h[2]),
                             "index": bool(INDEX.search(h[0] or ""))} for c, h in rows[:top]]}
    shared = {}
    for a in OURS:
        if a not in hold:
            continue
        drag = sorted(((b, ov_act[a].get(b, 0), ov_all[a].get(b, 0)) for b in hold if b != a), key=lambda x: -x[1])[:8]
        mates = []
        tot_a = sum(h[1] for h in hold[a].values()) or 1.0
        for c, h in sorted(hold[a].items(), key=lambda kv: -kv[1][1])[:40]:
            if INDEX.search(h[0] or ""):
                continue
            also = sorted((b for b in hold if b != a and c in hold[b]),
                          key=lambda b: -(hold[b][c][1] / (sum(x[1] for x in hold[b].values()) or 1.0)))
            if len(also) >= 2:
                mates.append({"manager": h[0], "share_of_" + a: round(h[1] / tot_a, 4), "also_holds": also[:12]})
        shared[a] = {"dragged_along": [{"ticker": b, "shared_active": s, "shared_all": s2} for b, s, s2 in drag],
                     "shared_holders": mates[:6]}
    changes = {}
    if prev:
        for t in OURS:
            now_h, old_h = hold.get(t) or {}, (prev["holders"].get(t) or {})
            ch = []
            for c in set(now_h) | set(old_h):
                n, o = (now_h.get(c) or [None, 0, 0]), (old_h.get(c) or [None, 0, 0])
                d = n[1] - o[1]
                if abs(d) > 0:
                    ch.append({"manager": n[0] or o[0], "cik": c, "shares_change": round(d), "was": round(o[1]), "now": round(n[1]),
                               "new": o[1] == 0, "sold_out": n[1] == 0})
            ch.sort(key=lambda x: -abs(x["shares_change"]))
            changes[t] = ch[:15]
    return {"period": q["period"], "built": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "filings": q["filings"],
            "names": names, "shared": shared, "overlap_active": ov_act, "overlap_all": ov_all, "changes_vs_prev": changes,
            "prev_period": prev["period"] if prev else None, "method": __doc__.split("\n\n")[2]}


def _list_zips():
    raw = ratekeeper.fetch(PAGE, {"User-Agent": contact.ua(), "Accept": "text/html"}, timeout=30).decode("utf-8", "ignore")
    return ["https://www.sec.gov" + h for h in re.findall(r'href="(/files/[^"]+form13f\.zip)"', raw)]


def update(max_new=2):
    """Weekly: fetch any quarter we don't have yet (newest first), rebuild the shared-owner file. Returns the period."""
    os.makedirs(HIST, exist_ok=True)
    zips = _list_zips()[:4]
    done = {f[:-5] for f in os.listdir(HIST) if f.endswith(".json")}
    got = 0
    parsed = []
    for u in zips[:2]:  # the newest two quarters: now and the one before (for adds and cuts)
        local = bigdata.path("sec13f", u.rsplit("/", 1)[-1])
        if not os.path.exists(local):
            if got >= max_new or not bigdata.room(0.3):
                continue
            import shutil, urllib.request  # ~100 MB: streamed to disk, never held in memory
            req = urllib.request.Request(u, headers={"User-Agent": contact.ua()})
            with urllib.request.urlopen(req, timeout=300) as r, open(local + ".tmp", "wb") as out:
                shutil.copyfileobj(r, out, 1 << 20)
            os.replace(local + ".tmp", local)
            got += 1
        q = parse(local)
        parsed.append(q)
        p_ = os.path.join(HIST, f"{q['period']}.json")
        if q["period"] not in done or "filed" not in (_load_json(p_) or {}):
            slim = {"period": q["period"], "holders": q["holders"], "options": q["options"], "filed": q.get("filed", {})}
            json.dump(slim, open(p_, "w"), separators=(",", ":"))
    if not parsed:
        return None
    parsed.sort(key=lambda q: q["period"])
    doc = summarize(parsed[-1], parsed[-2] if len(parsed) > 1 else None)
    json.dump(doc, open(OUT + ".tmp", "w"), indent=0)
    os.replace(OUT + ".tmp", OUT)
    return doc["period"]


def _load_json(p):
    try:
        return json.load(open(p))
    except Exception:
        return None


def _lock(path, max_age=7200):
    """One run at a time (a relaunch while the last run is still going just exits)."""
    try:
        if os.path.exists(path) and time.time() - os.path.getmtime(path) < max_age:
            pid = int((open(path).read().strip() or "0"))
            if pid and os.path.exists(f"/proc/{pid}"):
                return False
        open(path, "w").write(str(os.getpid()))
    except Exception:
        pass
    return True


SLIM = "slim"  # bigdata/sec13f/slim/<period>.json: older quarters, our names only (VM disk; never saved to GitHub)


def backfill(max_new=3, oldest_year=2016):
    """A few older quarters per night, newest first, back to 2016: download, keep only our names' rows and each
    manager's filing day, delete the zip (100 MB each). For grading the funds' adds and cuts (players.py)."""
    d = bigdata.path("sec13f", SLIM)
    os.makedirs(d, exist_ok=True)
    if not _lock(os.path.join(d, ".lock")):
        return ["another backfill is running"]
    idx_p = os.path.join(d, "_zips.json")
    idx = _load_json(idx_p) or {}
    zips = _list_zips()
    newest = set(zips[:2])  # update() keeps these two zips for the shared-owner file
    got = []
    for u in zips:
        name = u.rsplit("/", 1)[-1]
        y = re.findall(r"(20\d\d)", name)
        if u in newest or name in idx or (y and int(y[-1]) < oldest_year):
            continue  # the newest two are update()'s (memory/holders13f), and quarters() reads them from there
        if len(got) >= max_new or not bigdata.room(0.5):
            break
        local = bigdata.path("sec13f", name)
        fresh_dl = not os.path.exists(local)
        if fresh_dl:
            import shutil, urllib.request
            req = urllib.request.Request(u, headers={"User-Agent": contact.ua()})
            with urllib.request.urlopen(req, timeout=600) as r, open(local + ".tmp", "wb") as out:
                shutil.copyfileobj(r, out, 1 << 20)
            os.replace(local + ".tmp", local)
        q = parse(local)
        json.dump({"period": q["period"], "holders": q["holders"], "options": q["options"], "filed": q.get("filed", {}),
                   "zip": name}, open(os.path.join(d, f"{q['period']}.json"), "w"), separators=(",", ":"))
        idx[name] = q["period"]
        json.dump(idx, open(idx_p, "w"), indent=0)
        os.remove(local)
        got.append(q["period"])
    try:
        os.remove(os.path.join(d, ".lock"))
    except Exception:
        pass
    return got


def quarters():
    """Every quarter we have (memory/holders13f and the VM-disk backfill), oldest first: [(period, doc)]."""
    out = {}
    for f in sorted(os.listdir(HIST)) if os.path.isdir(HIST) else []:
        if f.endswith(".json"):
            q = _load_json(os.path.join(HIST, f))
            if q and q.get("period"):
                out[q["period"]] = q
    d = bigdata.path("sec13f", SLIM)
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if f.endswith(".json") and not f.startswith("_"):
            q = _load_json(os.path.join(d, f))
            if q and q.get("period") and (q["period"] not in out or "filed" not in out[q["period"]]):
                out[q["period"]] = q
    return sorted(out.items())


def load():
    try:
        return json.load(open(OUT))
    except Exception:
        return {}


def dragged_text(ticker, d=None):
    """For the team: what could move with this stock when a shared holder buys or sells."""
    d = d or load()
    s = (d.get("shared") or {}).get(ticker)
    if not s:
        return None
    lines = [f"Shared owners (13F, {d.get('period')}): names whose holders also hold most of {ticker}'s institutional shares, "
             "not counting index giants: " + ", ".join(f"{x['ticker']} {x['shared_active']:.0%}" for x in s["dragged_along"][:5])]
    for m in s["shared_holders"][:3]:
        k = next(k for k in m if k.startswith("share_of_"))
        lines.append(f"{m['manager']} holds {m[k]:.1%} of {ticker}'s 13F shares and also {', '.join(m['also_holds'][:6])}")
    return lines


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "update":
        print("13F shared owners:", update(), flush=True)
        print("13F history backfill:", backfill(), flush=True)
    elif len(sys.argv) > 1 and sys.argv[1] == "backfill":
        print("13F history backfill:", backfill(int(sys.argv[2]) if len(sys.argv) > 2 else 3), flush=True)
