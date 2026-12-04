"""Against the S&P 500 (Faudel, Dec 3 2026: "more green days and a bigger lead over the S&P 500 every month than the
month before"; "show it on the Galápagos page for every island, the Kraken's picks and the main book: return vs the S&P
today, this month and since it started, the share of weeks it beat the S&P, and the current records and who's chasing
them"). Everything is in percent and percentage points; no prices.

compare(marks, start, spx): one book's daily values against the S&P's over the same days.
rows(st, books, reg): the main book, the Kraken's picks, the twin and every island with a book.
records(rows, today): the best month-end numbers so far (memory/galapagos/records.json). A record only moves up, at a
month's end, when someone beats it; until the first month ends the page shows who leads so far.
"""
import datetime as dt

WINDOWS = (("vs_1m", 21, "1 month vs the S&P"), ("vs_3m", 63, "3 months vs the S&P"), ("vs_6m", 126, "6 months vs the S&P"),
           ("vs_12m", 252, "12 months vs the S&P"))
METRICS = (("green_days_pct", "Share of green days", 10, "days"), ("green_weeks_pct", "Share of green weeks", 4, "weeks"),
           *((k, lab, n, "days") for k, n, lab in WINDOWS), ("worst_pct", "Smallest worst drop", 21, "days"))


def _pct(a, b):
    return (a / b - 1) * 100 if a and b else None


def _week(d):
    y, w, _ = dt.date.fromisoformat(d).isocalendar()
    return (y, w)


def compare(marks, start, spx):
    """marks: [[day, value]] (the book after each day), start: its value before the first day; spx: [[day, value]].
    None when there is no day in common."""
    sp = {d: v for d, v in spx or [] if v}
    days = sorted(sp)
    ms = [(d, float(v)) for d, v in marks or [] if d in sp and v]
    if not ms or not start:
        return None
    first = ms[0][0]
    prev = [d for d in days if d < first]
    # the base is the session before the first mark (the book's start value); with no earlier session, the first day
    book = [(prev[-1], float(start))] + ms if prev else [(first, float(start))] + ms[1:]
    val = dict(book)
    seq = [d for d in days if d in val]
    out = {"days": len(seq) - 1, "since": first, "day": seq[-1]}
    if len(seq) < 2:
        return {**out, "ret_pct": 0.0, "vs_since": 0.0}
    r = lambda a, b: (_pct(val[b], val[a]), _pct(sp[b], sp[a]))
    b, s = r(seq[0], seq[-1])
    out.update(ret_pct=round(b, 2), spx_pct=round(s, 2), vs_since=round(b - s, 2))
    b, s = r(seq[-2], seq[-1])
    out.update(today_pct=round(b, 2), vs_today=round(b - s, 2))
    month = seq[-1][:7]
    m0 = [d for d in seq if d[:7] < month]
    b, s = r(m0[-1] if m0 else seq[0], seq[-1])
    out.update(month_pct=round(b, 2), vs_month=round(b - s, 2))
    # days and weeks: green ones, and weeks that beat the S&P (finished weeks only)
    chg = [val[seq[i]] - val[seq[i - 1]] for i in range(1, len(seq))]
    moved = [c for c in chg if abs(c) > 1e-9]
    out["green_days_pct"] = round(100 * sum(c > 0 for c in moved) / len(moved), 1) if moved else None
    wk_last = {}
    for d in seq:
        wk_last[_week(d)] = d
    wks = sorted(wk_last)
    done = [w for w in wks if w < _week(days[-1])]
    beat = green = n = 0
    for w in done:
        i = wks.index(w)
        a = wk_last[wks[i - 1]] if i else seq[0]
        if a == wk_last[w]:
            continue
        bb, ss = r(a, wk_last[w])
        n += 1; beat += bb > ss; green += bb > 0
    out.update(weeks=n, weeks_beat=beat, weeks_beat_pct=round(100 * beat / n, 1) if n else None,
               green_weeks_pct=round(100 * green / n, 1) if n else None)
    peak, worst = val[seq[0]], 0.0
    for d in seq:
        peak = max(peak, val[d]); worst = min(worst, (val[d] / peak - 1) * 100)
    out["worst_pct"] = round(worst, 2)
    for k, n_, _ in WINDOWS:
        if len(seq) > n_:
            b, s = r(seq[-1 - n_], seq[-1])
            out[k] = round(b - s, 2)
    return out


def rows(st, books, reg):
    """[{"id", "name", "kind", ...compare()}]: the main book, the Kraken's picks, then every island with a daily record."""
    spx = (st.get("benchmark") or {}).get("equity") or []
    tw = st.get("twin") or {}
    tm = tw.get("marks") or []
    out = []
    main = compare([[m["d"], m.get("careful")] for m in tm], tw.get("careful_start") or tw.get("start"), spx)
    out.append({"id": "main", "name": "Patient Levels (main book)", "kind": "main", **(main or {})})
    picks = [t for t in ((st.get("book") or {}).get("trades") or []) if t.get("kraken_id")]
    out.append({"id": "kraken", "name": "The Kraken's picks", "kind": "kraken", "picks": len(picks),
                "note": "no live picks yet" if not picks else f"{len(picks)} closed picks (in the main book's numbers)"})
    for sid, r in (reg.get("species") or {}).items():
        if sid == "f-twin":
            c = compare([[m["d"], m.get("twin")] for m in tm], tw.get("start"), spx)
        elif sid in books:
            c = compare(books[sid].get("marks"), books[sid].get("start"), spx)
        else:
            c = None
        if c:
            out.append({"id": sid, "kind": r.get("kind"), **c})
    return out


def _candidates(rs):
    best = {}
    for key, label, need, unit in METRICS:
        ok = [r for r in rs if r.get(key) is not None and (r.get(unit) or 0) >= need]
        ok.sort(key=lambda r: -r[key])
        best[key] = [{"id": r["id"], "value": r[key]} for r in ok[:3]]
    return best


def records(rs, today, doc=None, save=None):
    """The page's records table. doc: memory/galapagos/records.json ({"records", "latest", "latest_day"})."""
    import islands
    doc = doc if doc is not None else islands.load("records.json", {})
    recs = doc.setdefault("records", {})
    today = str(today)
    if doc.get("latest_day") and doc["latest_day"][:7] < today[:7]:  # a month ended: its last numbers can set records
        for key, c in (doc.get("latest") or {}).items():
            if c and (key not in recs or c[0]["value"] > recs[key]["value"]):
                recs[key] = {"value": c[0]["value"], "holder": c[0]["id"], "set": doc["latest_day"][:7]}
        doc.setdefault("months", []).append(doc["latest_day"][:7])
    cand = _candidates(rs)
    doc["latest"], doc["latest_day"] = cand, today
    (save or (lambda d: islands.save("records.json", d)))(doc)
    out = []
    for key, label, need, unit in METRICS:
        rec, c = recs.get(key), cand.get(key) or []
        chase = next((x for x in c if not rec or x["id"] != rec["holder"]), None)
        out.append({"key": key, "label": label, "record": rec, "leader": c[0] if c else None, "chaser": chase,
                    "needs": f"{need} {unit}"})
    return {"rows": out, "months": doc.get("months") or [], "first_set": None if recs else (dt.date.fromisoformat(today).replace(day=28) + dt.timedelta(days=4)).replace(day=1).strftime("%B 1")}
