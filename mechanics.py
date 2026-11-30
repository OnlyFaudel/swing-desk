"""Calendar cards: the days rules and calendars force the big money to trade (Faudel's players layer, Nov 29 2026:
"Most of the big money moves on rules and calendars, not opinions, and each of those rules becomes a playbook card").

Built every night like the playbook cards, from daily prices since 2006: what each of our stocks did on the day (r0),
after it (r1, r5, r20) and in the days running into it (pre5, pre21), and the same moves against the stock's normal
move over as many days that year (x_..., so a rising year doesn't look like a calendar effect). Calendar effects are
mostly noise, so every card says how sure it is (t = average x-move / its standard error). We test about 9 cards x 10
stocks x 4 windows, so 1 in 20 looks real at t 2 by luck alone: a pattern counts only at |t| >= 3.

Dates: fixed rules (exact), SEC filings (exact), or the Hunter's calendar with a source (research/hunt/calendar.json,
confirmed entries only). Each card names where its dates come from.

f13_deadline      13F deadline: 45 days after each quarter end (next business day if it falls on a weekend). Funds'
                  holdings go public in the days before; 'who owns what' headlines follow.
quarter_end       last trading day of each quarter: window dressing on the way in, the new quarter's first days after.
index_rebalance   third Friday of March, June, September and December: S&P and Nasdaq rebalances and the quarterly
                  options and futures expiry, the index funds' biggest trading days; plus Russell reconstitution and ETF
                  rebalances from the Hunter's calendar.
doe_year_end      DOE's fiscal year ends Sept 30 and its awards cluster in September (the run-in, pre21).
tax_loss          December tax-loss selling: the last trading day of the year (run-in = December), split by whether the
                  stock was down on the year on Dec 1; after = early January.
bigtech_capex_day the first trading day after a big power buyer reports (Microsoft, Alphabet, Amazon, Meta, Tesla,
                  Nvidia, Oracle, SpaceX: data-center spending and power remarks), from their SEC 8-K item 2.02 filings.
sprott_purchase   days the Sprott Physical Uranium Trust's pounds held rose (its daily page, from Nov 2026) and the buying
                  periods the Hunter dates.
agency_day        FERC meetings, PJM auction results, NRC and DOE milestones (Hunter's calendar).
political_day     election nights, inaugurations, legislative sessions (Hunter's calendar).
"""
import datetime as dt
import json
import os
import re

import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
BIGTECH = {"MSFT": 789019, "GOOGL": 1652044, "AMZN": 1018724, "META": 1326801,  # the big power buyers (bigtech.py)
           "TSLA": 1318605, "NVDA": 1045810, "ORCL": 1341439, "SPCX": 1181412}
EIGHTK = os.path.join(ROOT, "memory", "bigtech_8k.json")
THIN = 8
SURE_T = 3.0
KEYS = ("pre5", "pre21", "r0", "r1", "r5", "r20")
NAMES = {
    "f13_deadline": ("13F deadline week (funds' holdings go public)", "rule: 45 days after quarter end"),
    "quarter_end": ("Quarter end (window dressing, then the new quarter)", "rule: last trading day of the quarter"),
    "index_rebalance": ("Index rebalance and quarterly expiry (third Friday of Mar/Jun/Sep/Dec)", "rule; Russell and ETF dates from the Hunter"),
    "doe_year_end": ("DOE fiscal year end (September awards)", "rule: Sept 30"),
    "tax_loss": ("December tax-loss selling", "rule: last trading day of the year"),
    "bigtech_capex_day": ("Big power buyers' results days (data-center spending, power remarks)",
                          "SEC 8-K item 2.02 filings of MSFT, GOOGL, AMZN, META, TSLA, NVDA, ORCL, SPCX"),
    "sprott_purchase": ("Sprott trust buying uranium", "the trust's daily pounds held; the Hunter's dated buying periods"),
    "agency_day": ("Agency calendar days (FERC, PJM, NRC, DOE)", "the Hunter's calendar (confirmed entries)"),
    "political_day": ("Political calendar days (elections, inaugurations, sessions)", "the Hunter's calendar (confirmed entries)"),
}
CAL_MAP = [("index_rebalance", r"Russell|reconstitut|rebalanc|MSCI|index (review|change)|S&P (500|MidCap|SmallCap)|URNM|\bURA\b|\bNLR\b|NUKZ"),
           ("sprott_purchase", r"Sprott.*(bought|purchas|buy)|SPUT.*(bought|purchas|buy)"),
           ("agency_day", r"FERC|PJM|\bNRC\b|ERCOT|PUCT|\bDOE\b|Department of Energy|capacity auction|open meeting|commission meeting"),
           ("political_day", r"election|inaugurat|legislat|session (start|begin|open)|primary|ballot")]


def _load(p, d):
    try:
        return json.load(open(p))
    except Exception:
        return d


# ------------------------------------------------------------------ dates
def _trading_on_or_after(days, d):
    i = int(np.searchsorted(days, np.datetime64(d)))
    return days[i] if i < len(days) else None


def _trading_on_or_before(days, d):
    i = int(np.searchsorted(days, np.datetime64(d), side="right")) - 1
    return days[i] if i >= 0 else None


def _third_friday(y, m):
    d = dt.date(y, m, 15)
    return d + dt.timedelta(days=(4 - d.weekday()) % 7)


def rule_dates(card, years):
    """Calendar dates (not yet trading-day adjusted) a rule card fires on."""
    out = []
    for y in years:
        if card == "f13_deadline":
            out += [dt.date(y, 2, 14), dt.date(y, 5, 15), dt.date(y, 8, 14), dt.date(y, 11, 14)]
        elif card == "quarter_end":
            out += [dt.date(y, 3, 31), dt.date(y, 6, 30), dt.date(y, 9, 30), dt.date(y, 12, 31)]
        elif card == "index_rebalance":
            out += [_third_friday(y, m) for m in (3, 6, 9, 12)]
        elif card == "doe_year_end":
            out.append(dt.date(y, 9, 30))
        elif card == "tax_loss":
            out.append(dt.date(y, 12, 31))
    return out


def _adjust(card, days, d):
    """The trading day a rule date lands on: deadlines move forward to the next business day, period ends back."""
    if card == "f13_deadline":
        return _trading_on_or_after(days, d)
    return _trading_on_or_before(days, d)


def bigtech_days(refresh=False):
    """Earnings release days of MSFT, GOOGL, AMZN, META from their 8-K item 2.02 filings (data.sec.gov, monthly)."""
    doc = _load(EIGHTK, {})
    if (refresh or not doc.get("fetched") or doc["fetched"] < str(dt.date.today() - dt.timedelta(days=30))
            or set(doc.get("companies") or []) != set(BIGTECH)):
        try:
            import contact
            import ratekeeper
            rows = []
            for sym, cik in BIGTECH.items():
                base = f"https://data.sec.gov/submissions/CIK{cik:010d}.json"
                sub = json.loads(ratekeeper.fetch(base, {"User-Agent": contact.ua()}, timeout=30))
                blocks = [sub["filings"]["recent"]]
                for f in (sub["filings"].get("files") or [])[:4]:
                    if f.get("filingTo", "9999") >= "2006-01-01":
                        blocks.append(json.loads(ratekeeper.fetch("https://data.sec.gov/submissions/" + f["name"],
                                                                  {"User-Agent": contact.ua()}, timeout=30)))
                for b in blocks:
                    for form, fdate, acc, items in zip(b["form"], b["filingDate"], b.get("acceptanceDateTime") or [""] * len(b["form"]),
                                                       b.get("items") or [""] * len(b["form"])):
                        if form == "8-K" and "2.02" in str(items):
                            rows.append({"ticker": sym, "filed": fdate, "accepted": acc})
            if rows:
                doc = {"fetched": str(dt.date.today()), "companies": sorted(BIGTECH),
                       "rows": sorted({(r["ticker"], r["filed"]): r for r in rows}.values(), key=lambda r: r["filed"])}
                json.dump(doc, open(EIGHTK, "w"), indent=0)
        except Exception as e:
            print("bigtech 8-K", e)
    return doc.get("rows") or []


def _reaction_day(days, r):
    """After-close releases trade the next day; pre-open and intraday ones the same day. EDGAR's acceptance time is UTC
    (MSFT's Oct 28 2026 release: 20:04Z = 4:04 PM in New York)."""
    from zoneinfo import ZoneInfo
    try:
        t = dt.datetime.fromisoformat(str(r["accepted"]).replace("Z", "+00:00")).astimezone(ZoneInfo("America/New_York"))
        d, after = t.date(), (t.hour, t.minute) >= (16, 0)
    except Exception:
        d, after = dt.date.fromisoformat(r["filed"]), True  # no time: assume after the close (most results are)
    return _trading_on_or_after(days, d + dt.timedelta(days=1)) if after else _trading_on_or_after(days, d)


def hunter_dates():
    """Confirmed, sourced entries from the Hunter's calendar, mapped to cards."""
    try:
        import hunt
        rows = hunt.results("calendar")
    except Exception:
        rows = []
    out = []
    for r in rows:
        if not r.get("confirmed") or not r.get("source") or not re.match(r"\d{4}-\d{2}-\d{2}$", str(r.get("date", ""))[:10]):
            continue
        what = str(r.get("what") or "")
        cid = next((c for c, pat in CAL_MAP if re.search(pat, what, re.I)), None)
        if cid:
            out.append({"card": cid, "date": str(r["date"])[:10], "what": what[:120], "tickers": r.get("tickers") or [], "source": r["source"]})
    return out


def sprott_days():
    """Days the trust's pounds held went up (daily page history) -> buying days."""
    h = [x for x in _load(os.path.join(ROOT, "memory", "intel", "sput.json"), []) if x.get("lbs")]
    out = []
    for a, b in zip(h, h[1:]):
        if b["lbs"] > a["lbs"] * 1.0005:
            out.append({"date": b["date"], "what": f"pounds held +{b['lbs'] - a['lbs']:,.0f}"})
    return out


def events(days, card):
    """[(trading day, label)] for a card, over the price history in `days` (np datetime64 array)."""
    y0, y1 = int(str(days[0])[:4]), int(str(days[-1])[:4])
    out = []
    if card in ("f13_deadline", "quarter_end", "index_rebalance", "doe_year_end", "tax_loss"):
        for d in rule_dates(card, range(y0, y1 + 1)):
            td = _adjust(card, days, d)
            if td is not None and str(td)[:10] <= str(days[-1])[:10] and abs((np.datetime64(d) - td).astype("timedelta64[D]").astype(int)) <= 6:
                out.append((td, str(d)))
    elif card == "bigtech_capex_day":
        for r in bigtech_days():
            td = _reaction_day(days, r)
            if td is not None:
                out.append((td, f"{r['ticker']} results ({r['filed']})"))
    elif card == "sprott_purchase":
        for r in sprott_days():
            td = _trading_on_or_after(days, dt.date.fromisoformat(r["date"]))
            if td is not None:
                out.append((td, r["what"]))
    for r in hunter_dates():
        if r["card"] == card:
            td = _trading_on_or_after(days, dt.date.fromisoformat(r["date"]))
            if td is not None and str(td)[:10] <= str(days[-1])[:10]:
                out.append((td, r["what"]))
    seen, uniq = set(), []
    for td, lab in sorted(out, key=lambda x: x[0]):
        if td not in seen:
            seen.add(td)
            uniq.append((td, lab))
    return uniq


# ------------------------------------------------------------------ moves
def _moves(c, i):
    """Moves around trading-day position i of closes c, in %."""
    out = {}
    if i - 1 >= 0:
        out["r0"] = (c[i] / c[i - 1] - 1) * 100
    for k, n in (("pre5", 5), ("pre21", 21)):
        if i - n >= 0:
            out[k] = (c[i] / c[i - n] - 1) * 100
    for k, n in (("r1", 1), ("r5", 5), ("r20", 20)):
        if i + n < len(c):
            out[k] = (c[i + n] / c[i] - 1) * 100
    return out


def _normal(c, i, n, half=250):
    """The stock's average n-day move over the year around i (for 'vs normal')."""
    lo, hi = max(n, i - half), min(len(c) - 1, i + half)
    if hi - lo < 60:
        return None
    seg = c[lo - n:hi + 1]
    r = seg[n:] / seg[:-n] - 1
    return float(np.nanmean(r)) * 100


def _stats(v):
    v = np.array([x for x in v if x is not None and x == x], float)
    if not len(v):
        return None
    out = {"n": int(len(v)), "avg": round(float(v.mean()), 2), "median": round(float(np.median(v)), 2), "up_share": round(float((v > 0).mean()), 2)}
    if len(v) >= 3 and v.std(ddof=1) > 0:
        out["t"] = round(float(v.mean() / (v.std(ddof=1) / np.sqrt(len(v)))), 1)
    return out


def _broke(rows, key="x_r5"):
    allv = [r[key] for r in rows if r.get(key) is not None]
    if len(allv) < 6:
        return {}
    sign = np.sign(np.mean(allv))
    by = {}
    for r in rows:
        if r.get(key) is not None:
            by.setdefault(r["date"][:4], []).append(r[key])
    years = sorted(y for y, v in by.items() if len(v) >= 2 and np.sign(np.mean(v)) == -sign and sign != 0)
    last5 = [r[key] for r in sorted(rows, key=lambda r: r["date"]) if r.get(key) is not None][-5:]
    out = {"years_it_went_the_other_way": years[-6:]}
    if len(last5) == 5 and np.sign(np.mean(last5)) == -sign and sign != 0:
        out["latest_5_went_the_other_way"] = round(float(np.mean(last5)), 2)
    return out


def build(px, tickers=CORE, today=None):
    """Every calendar card, in the playbook card layout (plus pre5/pre21, vs-normal moves and a reliability t)."""
    today = today or dt.date.today()
    cols = [t for t in tickers if t in px]
    days = px.index.values
    cards = {}
    for cid, (name, where) in NAMES.items():
        evs = events(days, cid)
        rows = []
        for td, lab in evs:
            i = int(np.searchsorted(days, td))
            for t in cols:
                c = px[t].values.astype(float)
                if i >= len(c) or not (c[i] == c[i]) or i < 22 or not (c[i - 21] == c[i - 21]):
                    continue
                m = _moves(c, i)
                row = {"ticker": t, "date": str(td)[:10], "title": lab}
                for k, v in m.items():
                    if v == v:
                        row[k] = round(v, 2)
                        base = _normal(c, i, {"r0": 1, "r1": 1, "pre5": 5, "r5": 5, "pre21": 21, "r20": 20}[k])
                        if base is not None:
                            row["x_" + k] = round(v - base, 2)
                if cid == "tax_loss":  # down on the year by Dec 1?
                    y = str(td)[:4]
                    s = px[t].loc[f"{y}-01-01":f"{y}-12-01"].dropna()
                    if len(s) > 100:
                        row["down_on_year_dec1"] = bool(s.iloc[-1] < s.iloc[0])
                rows.append(row)
        per = {}
        for t in cols:
            rr = [r for r in rows if r["ticker"] == t]
            if not rr:
                continue
            s = {k: _stats([r.get(k) for r in rr]) for k in KEYS}
            s.update({"x_" + k: _stats([r.get("x_" + k) for r in rr]) for k in KEYS})
            s = {k: v for k, v in s.items() if v}
            n = max((v["n"] for v in s.values()), default=0)
            per[t] = {"n": n, "thin": n < THIN, "moves": s, "broke": _broke(rr), "last": max(r["date"] for r in rr)}
            if cid == "tax_loss":
                per[t]["by_year_so_far"] = {lab: _stats([r.get("x_pre21") for r in rr if r.get("down_on_year_dec1") is flag])
                                            for lab, flag in (("down on the year by Dec 1", True), ("up on the year by Dec 1", False))}
        pooled = {k: _stats([r.get(k) for r in rows]) for k in KEYS + tuple("x_" + k for k in KEYS)}
        dates = sorted({r["date"] for r in rows})
        # our basket: one number per date (the average over our stocks), so a date counts once, not ten times
        basket = {}
        for k in ("x_pre5", "x_r0", "x_r5", "x_pre21", "x_r20"):
            per_date = [np.mean(v) for v in ({d: [r[k] for r in rows if r["date"] == d and r.get(k) is not None] for d in dates}).values() if v]
            st_ = _stats(per_date)
            if st_:
                basket[k] = st_
        cards[cid] = {"name": name, "kind": "calendar", "dates_from": where, "examples_total": len(dates), "stock_days": len(rows),
                      "stocks": per, "pooled": {k: v for k, v in pooled.items() if v}, "basket_by_date": basket, "broke": _broke(rows),
                      "thin": len(dates) < THIN, "thin_for": [t for t in cols if (per.get(t) or {}).get("n", 0) < THIN],
                      "latest": sorted(({k: r.get(k) for k in ("date", "ticker", "title", "r0", "x_r5")} for r in rows), key=lambda r: r["date"])[-5:],
                      "next": upcoming_for(cid, today)}
    return cards


# ------------------------------------------------------------------ upcoming days and text for the team
def _is_open(d):
    try:
        import market
        return d.weekday() < 5 and not market.is_holiday(d)
    except Exception:
        return d.weekday() < 5


def _next_open(d, fwd=True):
    for _ in range(10):
        if _is_open(d):
            return d
        d += dt.timedelta(days=1 if fwd else -1)
    return d


def upcoming_for(cid, today=None, horizon=45):
    today = today or dt.date.today()
    out = []
    if cid in ("f13_deadline", "quarter_end", "index_rebalance", "doe_year_end", "tax_loss"):
        for d in rule_dates(cid, (today.year, today.year + 1)):
            td = _next_open(d, fwd=(cid == "f13_deadline"))
            if today <= td <= today + dt.timedelta(days=horizon):
                out.append({"date": str(td), "what": NAMES[cid][0], "how_sure": "exact (rule)"})
    elif cid == "bigtech_capex_day":
        for r in bigtech_days():
            d = dt.date.fromisoformat(r["filed"]) + dt.timedelta(days=364)  # about a year after the same quarter's release
            if today <= d <= today + dt.timedelta(days=horizon):
                out.append({"date": str(d), "what": f"{r['ticker']} results (estimated from last year's date; the company announces the day)",
                            "how_sure": "estimate"})
    try:
        import hunt
        for r in hunt.results("calendar"):
            if not r.get("confirmed") or not r.get("source"):
                continue
            ds = str(r.get("date", ""))[:10]
            if not re.match(r"\d{4}-\d{2}-\d{2}$", ds):
                continue
            c = next((c for c, pat in CAL_MAP if re.search(pat, str(r.get("what")), re.I)), None)
            if c == cid and str(today) <= ds <= str(today + dt.timedelta(days=horizon)):
                out.append({"date": ds, "what": str(r.get("what"))[:120], "how_sure": "Hunter, sourced", "source": r["source"]})
    except Exception:
        pass
    return sorted(out, key=lambda x: x["date"])[:6]


def card_line(c, t):
    """One stock on one calendar card, in plain words, with how sure we are."""
    s = (c.get("stocks") or {}).get(t)
    if not s:
        return None
    m = s["moves"]
    bits = []
    for k, lab in (("x_pre5", "into the day (5 days)"), ("x_r0", "on the day"), ("x_r5", "next 5 days"), ("x_pre21", "the month into it")):
        v = m.get(k)
        if v and v["n"] >= 3:
            sure = f" (t {v['t']:+.1f}, real)" if abs(v.get("t") or 0) >= SURE_T else " (noise)"
            bits.append(f"{lab} {v['avg']:+.1f} pts vs normal{sure}")
    br = s.get("broke") or {}
    tail = f"; latest 5 went the other way" if br.get("latest_5_went_the_other_way") is not None else ""
    return f"{t} (n={s['n']}{', thin' if s['thin'] else ''}): " + ", ".join(bits[:3]) + tail


def real_patterns(c, tickers=None):
    """Only the stock/window pairs that held up (|t| >= 3, 12+ dates), and our basket's (one number per date)."""
    out = []
    for k, lab in (("x_pre5", "into the day"), ("x_r0", "on the day"), ("x_r5", "next 5 days"), ("x_pre21", "the month into it"), ("x_r20", "next 20 days")):
        v = (c.get("basket_by_date") or {}).get(k)
        if v and v["n"] >= 12 and abs(v.get("t") or 0) >= SURE_T:
            out.append(f"our basket {lab} {v['avg']:+.1f} pts vs normal (t {v['t']:+.1f}, {v['n']} dates)")
    for t in (tickers or CORE):
        m = ((c.get("stocks") or {}).get(t) or {}).get("moves") or {}
        for k, lab in (("x_pre5", "into the day"), ("x_r0", "on the day"), ("x_r5", "next 5 days"), ("x_pre21", "the month into it"), ("x_r20", "next 20 days")):
            v = m.get(k)
            if v and v["n"] >= 12 and abs(v.get("t") or 0) >= SURE_T:
                out.append(f"{t} {lab} {v['avg']:+.1f} pts vs normal (t {v['t']:+.1f}, {v['n']} dates)")
    return out


def week_lines(cards=None, tickers=None, today=None, days=7):
    """Calendar days in the next week that force big money to trade, with what our stocks usually did."""
    if cards is None:
        try:
            import playbook
            cards = {k: v for k, v in playbook.load().items() if v.get("kind") == "calendar"}
        except Exception:
            cards = {}
    today = today or dt.date.today()
    out = []
    for cid, c in cards.items():
        for nx in (c.get("next") or []):
            if str(today) <= nx["date"] <= str(today + dt.timedelta(days=days)):
                real = real_patterns(c, tickers)
                out.append(f"{nx['date']}: {nx['what']} [{nx['how_sure']}]. "
                           + (("Held up in the past: " + "; ".join(real[:4]) + ".") if real else
                              (f"No reliable pattern for our stocks in {c.get('examples_total', 0)} past dates: don't trade on the date alone."
                               if c.get("examples_total") else "No history yet.")))
    return sorted(out)
