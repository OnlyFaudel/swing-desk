"""Public records read once a day after the close (Faudel, Nov 29-30 2026: the players layer; the Hunter cleared these
sources as free and allowed on Nov 30): FINRA short interest (shortint.py), lobbying reports from LDA.gov (lobbying.py),
federal awards from USAspending.gov (contracts.py) and House members' trade reports (house_trades.py). Each runs on its
own; one failing never stops the others. The daemon (run.py) starts this as a separate process and posts the lines it
leaves in the status file, once each.

python records.py evening            the daily run (2-4 minutes; run.py starts it after 5:40 PM ET on weekdays)
python records.py house_backfill N   older House trade reports, N a run (hourly at night until 2024 onward is read)

memory/records_status.json   when each feed last ran, what it found, errors, and lines waiting to be posted
"""
import datetime as dt
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
STATUS = os.path.join(ROOT, "memory", "records_status.json")
CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE"]
WHO = {"short_interest": "whale", "house_trades": "whale", "lobbying": "filings", "contracts": "filings"}


def _load():
    try:
        return json.load(open(STATUS))
    except Exception:
        return {"feeds": {}, "to_post": []}


def _save(doc):
    os.makedirs(os.path.dirname(STATUS), exist_ok=True)
    json.dump(doc, open(STATUS + ".tmp", "w"), indent=1)
    os.replace(STATUS + ".tmp", STATUS)


def _shares():
    try:
        import fundamentals
        return {t: (r or {}).get("shares") for t, r in json.load(open(fundamentals.OUT)).items()}
    except Exception:
        return {}


def _short_post(sh):
    """When a new settlement is out: the biggest changes and the most shorted of our names, in one line."""
    import shortint
    rows = []
    for t in CORE:
        x = shortint.latest(t, sh.get(t))
        if x and x.get("short"):
            rows.append((t, x))
    if not rows:
        return None, []
    day = max(x["date"] for _, x in rows)
    rows = [(t, x) for t, x in rows if x["date"] == day]
    moves = sorted([(t, x) for t, x in rows if x.get("prev")], key=lambda r: -abs(r[1]["short"] / r[1]["prev"] - 1))[:4]
    most = sorted([(t, x) for t, x in rows if x.get("pct_of_shares_out") is not None], key=lambda r: -r[1]["pct_of_shares_out"])[:3]
    txt = (f"Short interest at the {day} settlement (FINRA, just published): biggest changes "
           + ", ".join(f"{t} {x['short'] / x['prev'] - 1:+.0%} to {x['short'] / 1e6:,.1f}M shares" for t, x in moves)
           + ("; most shorted " + ", ".join(f"{t} {x['pct_of_shares_out']}% of shares ({x['days_to_cover']} days to cover)" for t, x in most)
              if most else "")
           + ". CCJ, NXE and DNN count US positions only. Context, not a signal: short interest was tested and rejected as one.")
    return txt, [t for t, _ in moves]


def _short_interest():
    import shortint
    r = shortint.update()
    post, tks = (_short_post(_shares()) if r.get("new") else (None, []))
    return {k: v for k, v in r.items()}, post, tks


def _lobbying():
    import lobbying
    r = lobbying.update()
    post = lobbying.post_text(r["new"])
    tks = sorted({t for f in r["new"] for t in f.get("tickers", []) if t in CORE})[:6] if post else []
    return {"new": len(r["new"]), "filings": r["filings"], "errors": r["errors"]}, post, tks


def _contracts():
    import contracts
    r = contracts.update()
    post = contracts.post_text(r["new"], r["grew"])
    tks = sorted({x["ticker"] for x in r["new"] + r["grew"]})[:6] if post else []
    return {"new": len(r["new"]), "grew": len(r["grew"]), "rows": r["rows"], "awards": r["awards"], "errors": r["errors"],
            "first_run": r["first_run"]}, post, tks


def _house(max_pdfs=80):
    import house_trades
    r = house_trades.update(max_pdfs=max_pdfs)
    post = house_trades.post_text(r["new"])
    tks = sorted({x["ticker"] for x in r["new"]})[:6] if post else []
    return {"new_in_our_names": len(r["new"]), "read": r["processed"], "left": r["left"], "errors": r["errors"]}, post, tks


FEEDS = (("short_interest", _short_interest), ("lobbying", _lobbying), ("contracts", _contracts), ("house_trades", _house))


def evening(only=None):
    doc = _load()
    today = str(dt.date.today())
    for name, fn in FEEDS:
        if only and name not in only:
            continue
        t0 = time.time()
        try:
            summary, post, tks = fn()
            doc["feeds"][name] = {"at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "ok": not summary.get("errors"),
                                  "seconds": round(time.time() - t0), "summary": summary}
            if post:
                doc["to_post"].append({"id": f"{name}:{today}", "who": WHO[name], "text": post, "tickers": tks})
        except Exception as e:
            doc["feeds"][name] = {"at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "ok": False, "seconds": round(time.time() - t0),
                                  "error": f"{type(e).__name__}: {str(e)[:200]}"}
        _save(doc)  # after each feed, so a restart mid-run keeps what is done
    doc["to_post"] = doc["to_post"][-30:]
    doc["evening_done"] = today
    _save(doc)
    return doc


def house_backfill(n=150):
    import house_trades
    ys = house_trades.backfill_years()
    doc = _load()
    if not ys:
        doc["house_backfill"] = {"done": True, "at": dt.datetime.now().strftime("%Y-%m-%d %H:%M")}
    else:
        r = house_trades.update(max_pdfs=n, years=ys)
        doc["house_backfill"] = {"done": r.get("left") == 0, "years": ys, "read": r["processed"], "left": r["left"],
                                 "found_in_our_names": len(r["new"]), "errors": r["errors"], "at": dt.datetime.now().strftime("%Y-%m-%d %H:%M")}
    _save(doc)
    return doc["house_backfill"]


def for_ticker(t):
    """The dossier's 'Public records' section: one plain line per source, empty ones left out."""
    out = {}
    try:
        import shortint
        out["short_interest"] = shortint.line(t, _shares().get(t))
    except Exception as e:
        print("records short", t, e)
    for key, mod in (("lobbying", "lobbying"), ("federal_awards", "contracts"), ("house_members_trades", "house_trades")):
        try:
            out[key] = __import__(mod).line(t)
        except Exception as e:
            print("records", mod, t, e)
    out = {k: v for k, v in out.items() if v}
    if out:
        out["how_to_read"] = ("Official public records. Short interest is FINRA's twice-monthly count (context; tested and rejected "
                              "as a trading signal). Lobbying shows what the company is fighting for in Washington and how hard. "
                              "Federal awards post weeks late (DoD 90 days), so they confirm news rather than break it. House "
                              "members file trades up to 45 days late: count them from the filing date.")
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "evening"
    if cmd == "house_backfill":
        print(json.dumps(house_backfill(int(sys.argv[2]) if len(sys.argv) > 2 else 150), indent=1))
    else:
        d = evening(sys.argv[2:] or None)
        print(json.dumps(d["feeds"], indent=1)[:3000])
