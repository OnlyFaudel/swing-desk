"""The Galápagos lab: every island's registry, book, record and start gate.

Faudel, Dec 2 2026 (9:30 PM): "Don't wait on phases to start building. Build everything now: the full Galápagos map, the
phase 2 code islands, the AI islands and the Kraken. Run each piece in shadow mode from the day it's built, running and
logging but not affecting anything, so bugs show up early. Give every piece an automatic start gate: phase 2 starts itself
when the memory meter shows room, the AI islands when phase 2 has run cleanly, and the Kraken's first live pick when its
tests pass. When a gate opens, the piece starts on its own and posts a note saying what started and why. Paper only. Real
money still waits for me."

What lives here (the heavy evening work runs in islandrun.py, a separate low-priority process):
- the registry: founders (the experiments we already run, generation 0), code species (bred and history-tested in the
  Improver's and Hunter's cloud sessions, research/galapagos/species.json) and the five AI islands (aiislands.py). Names
  follow galapagos.py: what it does, then "of" its first parent or its source; fixed for life.
- each island's book on its slice of the lab's $100,000 paper account: cash that settles the next session, positions,
  trades and daily marks, with real costs on every fill (buys pay half the spread above the price, sells get half below,
  plus the SEC fee and FINRA's TAF on sells). An island can only sell what its own book holds.
- its record: return and worst drop on its slice, the same trades replayed at our real size ($1,000, settled cash, the
  20% idea cap), trade count, t against the luck bar for the lab's trial count (fog until it clears), and crowding (the
  same stock held by several islands, or by the main book, counts once).
- the three start gates (phase 2, the AI islands, the Kraken's first live pick): checked every loop, opened by code only,
  each opening posted once with its numbers. Until a gate opens its piece runs in shadow: decisions and books are real,
  orders aren't sent.
Paper only: the lab trades the second Alpaca paper account (labbroker.py) and never the main book's money; real money
waits for Faudel and the promotion gate.
"""
import datetime as dt
import json
import math
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(ROOT, "memory", "galapagos")
SPECIES_FILE = os.path.join(ROOT, "research", "galapagos", "species.json")
BREED_LOG = os.path.join(os.path.dirname(SPECIES_FILE), "breeding_log.json")  # every child tested, born or not (research/galapagos/breed.py)
GATES = ("phase2", "ai", "kraken")
GATE_WHAT = {"phase2": "the code islands trading the lab's paper account",
             "ai": "the AI islands trading the lab's paper account",
             "kraken": "the Kraken's first live pick for Patient levels"}
GATE_ALSO = {"phase2": " Positions an island already holds on paper stay on paper until their exits; the orders planned from the next evening run on go to the lab account.",
             "ai": " Positions an AI island already holds on paper stay on paper until it sells them; its new orders go to the lab account."}
LAB_START = "2026-12-02"  # the lab's first day: every lab book's record counts from here


# ---------------------------------------------------------------------------------------------------- files
def path(name):
    return os.path.join(DIR, name)


def err(e, n=160):
    """An error as text for the islands' records and logs, with every key and private value hidden first (Faudel, Nov 30:
    "Strip keys and private values out of every error message and log before they're stored")."""
    txt = str(e)
    try:
        import secrets_guard
        txt = secrets_guard.scrub(txt)
    except Exception:
        txt = "(error text withheld: the scrub didn't run)"
    return f"{type(e).__name__}: {txt[:n]}"


def tb():
    """The current traceback, scrubbed the same way (for the runner's own log)."""
    import traceback
    txt = traceback.format_exc()
    try:
        import secrets_guard
        return secrets_guard.scrub(txt)
    except Exception:
        return txt.splitlines()[-1][:200] if txt else ""


def load(name, default=None):
    try:
        return json.load(open(path(name)))
    except Exception:
        return {} if default is None else default


def save(name, obj):
    os.makedirs(DIR, exist_ok=True)
    tmp = path(name) + ".tmp"
    json.dump(obj, open(tmp, "w"), indent=0, separators=(",", ":"), default=str)
    os.replace(tmp, path(name))


def append_jsonl(name, rows):
    os.makedirs(DIR, exist_ok=True)
    with open(path(name), "a") as fh:
        for r in rows:
            fh.write(json.dumps(r, separators=(",", ":"), default=str) + "\n")


def trim_jsonl(name, keep):
    """Keep the newest `keep` lines (the public repo carries these files, so they stay small)."""
    rows = read_jsonl(name)
    if len(rows) > keep:
        tmp = path(name) + ".tmp"
        with open(tmp, "w") as fh:
            for r in rows[-keep:]:
                fh.write(json.dumps(r, separators=(",", ":"), default=str) + "\n")
        os.replace(tmp, path(name))


def read_jsonl(name, last=None):
    try:
        with open(path(name)) as fh:
            rows = [json.loads(x) for x in fh if x.strip()]
    except FileNotFoundError:
        return []
    return rows[-last:] if last else rows


def cfg_lab(cfg):
    return (cfg or {}).get("galapagos") or {}


# ---------------------------------------------------------------------------------------------------- calendar
def sessions_after(d0, n):
    """n trading sessions after d0 (weekends and market holidays skipped)."""
    try:
        import exchange_calendars as xc
        import pandas as pd
        cal = xc.get_calendar("XNYS")
        start = cal.date_to_session(pd.Timestamp(str(d0)[:10]), direction="next")
        if str(start.date()) == str(d0)[:10]:
            return str(cal.sessions_window(start, n + 1)[-1].date())
        return str(cal.sessions_window(start, n)[-1].date()) if n > 0 else str(start.date())
    except Exception:
        import numpy as np
        return str(np.busday_offset(str(d0)[:10], n, roll="forward"))


# ---------------------------------------------------------------------------------------------------- names and registry
def _name(reg, nick, parents, sources):
    import galapagos as G
    sp = reg.setdefault("species", {})
    origin = sp[parents[0]]["nick"] if parents and parents[0] in sp else G.SOURCES.get(sources[0], str(sources[0]))
    base = f"{nick.strip()} of {origin}"
    taken = {r.get("name") for r in sp.values()}
    return next(base + r for r in G._ROMAN if base + r not in taken)


def register(reg, sid, nick, does, kind, parents=(), sources=(), now=None, cfg=None, extra=None):
    """Add a species under a fixed id (founders f-..., code c-..., AI a-...). Its name is fixed for life."""
    import galapagos as G
    sp = reg.setdefault("species", {})
    if sid in sp:
        return sp[sid]
    if not G.nickname_ok(nick, cfg):
        raise ValueError(f"not a valid name: {nick!r} (1-3 plain words on what it does, no ticker or company)")
    parents = [p for p in parents if p in sp][:2]
    if not parents and not sources:
        raise ValueError("a species comes from somewhere: its parent islands or its source")
    gen = (max(sp[p].get("generation", 0) for p in parents) + 1) if parents else (0 if kind == "founder" else 1)
    rec = {"id": sid, "kind": kind, "name": _name(reg, nick, parents, sources), "nick": nick.strip(), "does": str(does)[:200],
           "parents": parents, "sources": [G.SOURCES.get(s, s) for s in sources], "generation": gen,
           "family": sp[parents[0]]["family"] if parents else nick.strip(),
           "born": (now or dt.datetime.now()).strftime("%Y-%m-%d"), "status": "alive"}
    rec.update(extra or {})
    sp[sid] = rec
    return rec


FOUNDER_IDS = {"shadow_desk": "f-practice", "twin": "f-twin", "pattern_lab": "f-pattern", "daytrade": "f-daytrade",
               "jackpot": "f-jackpot", "bench": "f-bench"}


def code_species():
    """The code species bred in the cloud sessions (research/galapagos/species.json): {id: spec}."""
    try:
        d = json.load(open(SPECIES_FILE))
    except Exception:
        return {}
    return {s["id"]: s for s in (d.get("species") or []) if isinstance(s, dict) and s.get("id") and s.get("rule")}


def turned_away():
    """Children that were history-tested and not born (the breeding log). Each was a trial all the same, so each
    raises the luck bar like a living island does."""
    try:
        return sum(1 for c in (json.load(open(BREED_LOG)).get("children") or []) if c.get("verdict") != "born")
    except Exception:
        return 0


def sync(reg, cfg, now=None):
    """Founders (once), every code species from the species file (kept as bred: name, family, rule, history), and a place
    for each AI island (it names itself after its first 10 trades, aiislands.py)."""
    import galapagos as G
    now = now or dt.datetime.now()
    sp = reg.setdefault("species", {})
    for key, nick in G.FOUNDERS.items():
        sid = FOUNDER_IDS[key]
        if sid not in sp:
            register(reg, sid, nick, f"the existing {key.replace('_', ' ')} experiment", "founder", sources=[key], now=now,
                     cfg=cfg, extra={"founder_of": key, "mode": "own book"})
    for sid, s in code_species().items():
        if sid not in sp:
            r = dict(s)
            r.setdefault("kind", "code")
            r.setdefault("status", "alive")
            r.setdefault("generation", 1)
            sp[sid] = r
        else:  # the rule and history can be updated by the breeders; the name and family never change
            for k in ("rule", "history", "does", "trials", "retests"):
                if k in s:
                    sp[sid][k] = s[k]
            if s.get("status") in ("benched", "graduated", "alive") and sp[sid].get("status") != s["status"]:
                sp[sid]["status"] = s["status"]
    for key in cfg_lab(cfg).get("ai_islands") or []:
        sid = f"a-{key}"
        if sid not in sp:
            sp[sid] = {"id": sid, "kind": "ai", "style": key, "name": None, "nick": None, "parents": [],
                       "sources": [G.SOURCES.get("ai_lab", "the AI Lab")], "generation": 1, "family": None,
                       "born": now.strftime("%Y-%m-%d"), "status": "alive", "blind": key in (cfg_lab(cfg).get("blind") or [])}
    reg["turned_away"] = turned_away()
    reg["updated"] = now.strftime("%Y-%m-%d %H:%M")
    return reg


def label(r):
    return r.get("name") or f"AI {str(r.get('style') or r.get('id')).replace('_', ' ')} (names itself after 10 trades)"


# ---------------------------------------------------------------------------------------------------- costs
SMALL = {"UEC", "DNN", "UUUU", "NXE", "LEU", "OKLO", "SMR", "NNE", "LTBR", "ASPI", "URG", "UROY", "EU"}


def half_spread_pct(t, cfg, spreads=None):
    """Half the bid-ask spread, in %: measured spreads (spreadlab, private data) when we have them, else 0.10% for big
    names and 0.20% for small ones (config galapagos.costs)."""
    c = cfg_lab(cfg).get("costs") or {}
    if spreads and t in spreads:
        try:
            v = float(spreads[t])
            if 0 < v < 5:
                return v / 2
        except (TypeError, ValueError):
            pass
    return float(c.get("half_spread_small_pct", 0.20) if t in SMALL else c.get("half_spread_pct", 0.10))


def sell_fees(qty, px, cfg):
    """SEC fee ($ per million sold) and FINRA's TAF ($ per share, capped per trade) on a sale."""
    c = cfg_lab(cfg).get("costs") or {}
    sec = float(c.get("sec_fee_per_million", 20.60)) * qty * px / 1e6
    taf = min(float(c.get("taf_per_share", 0.000195)) * qty, float(c.get("taf_max", 9.79)))
    return round(sec + taf, 4)


# ---------------------------------------------------------------------------------------------------- books
def new_book(start_usd, day):
    return {"start": round(float(start_usd), 2), "cash": round(float(start_usd), 2), "unsettled": [], "pos": {},
            "trades": [], "marks": [], "costs": 0.0, "since": str(day)}


def free_cash(book, day):
    book["unsettled"] = [u for u in book.get("unsettled") or [] if str(u[1]) > str(day)]
    return max(0.0, book["cash"] - sum(u[0] for u in book["unsettled"]))


def buy(book, t, usd, px, day, hs_pct, meta=None):
    """A buy at px (the real price) plus half the spread. The position's value then moves with the stock's adjusted
    returns (revalue), so splits and dividends can't distort it. Returns the position, or None (no settled cash or price)."""
    usd = min(float(usd), free_cash(book, day))
    if usd < 5 or not px or px <= 0 or t in book["pos"]:
        return None
    paid = float(px) * (1 + hs_pct / 100)
    qty = round(usd / paid, 6)
    book["cash"] = round(book["cash"] - usd, 4)
    book["costs"] = round(book.get("costs", 0) + usd - qty * float(px), 4)
    p = {"qty": qty, "cost": round(usd, 4), "px": round(paid, 4), "val": round(qty * float(px), 4), "opened": str(day),
         "last": None}
    p.update(meta or {})
    book["pos"][t] = p
    return p


def revalue(book, day_data, day):
    """Each evening: a position bought today is worth its shares at today's close; an older one moves by today's
    adjusted close-to-close return. day_data: {ticker: {"close", "ret"}}."""
    for t, p in book["pos"].items():
        d = day_data.get(t) or {}
        if p.get("last") == str(day):
            continue
        if p["opened"] == str(day) and d.get("close"):
            p["val"] = round(p["qty"] * float(d["close"]), 4)
        elif d.get("ret") is not None and p.get("last"):
            p["val"] = round(p["val"] * (1 + float(d["ret"])), 4)
        else:
            continue
        p["last"] = str(day)


def sell(book, t, gross, day, hs_pct, cfg, why, settle_day=None):
    """Sell the whole position for `gross` (its value at the sale: last close times the overnight move in shadow, the
    real fill in live) less half the spread, the SEC fee and the TAF. Proceeds settle the next session."""
    p = book["pos"].get(t)
    if not p or not gross or gross <= 0:
        return None
    px = gross / p["qty"]
    fees = sell_fees(p["qty"], px, cfg)
    proceeds = round(gross * (1 - hs_pct / 100) - fees, 4)
    book["cash"] = round(book["cash"] + proceeds, 4)
    book["unsettled"] = (book.get("unsettled") or []) + [[proceeds, settle_day or sessions_after(day, 1)]]
    book["costs"] = round(book.get("costs", 0) + gross - proceeds, 4)
    tr = {"t": t, "in": p["opened"], "out": str(day), "cost": p["cost"], "proceeds": proceeds,
          "ret_pct": round((proceeds / p["cost"] - 1) * 100, 3), "why_in": p.get("why", ""), "why_out": why}
    if p.get("signal"):
        tr["signal"] = p["signal"]
    book["trades"].append(tr)
    del book["trades"][:-500]
    del book["pos"][t]
    return tr


def equity(book, closes=None):
    return round(book["cash"] + sum(p.get("val", p["cost"]) for p in book["pos"].values()), 2)


def mark(book, closes, day):
    e = equity(book)
    m = book.setdefault("marks", [])
    if m and m[-1][0] == str(day):
        m[-1][1] = e
    else:
        m.append([str(day), e])
    del m[:-800]
    return e


# ---------------------------------------------------------------------------------------------------- records
def bar(n_trials):
    return round(max(2.0, math.sqrt(2 * math.log(max(int(n_trials or 0), 2)))), 2)


def tstat(x):
    x = [float(v) for v in x]
    n = len(x)
    if n < 2:
        return 0.0
    m = sum(x) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1))
    return round(m / (sd / math.sqrt(n)), 2) if sd > 0 else 0.0


def worst_drop(curve):
    peak, worst = None, 0.0
    for v in curve:
        peak = v if peak is None or v > peak else peak
        if peak and peak > 0:
            worst = min(worst, v / peak - 1)
    return round(worst * 100, 2)


def view_1000(trades, start=1000.0, cap=0.20):
    """The trades replayed at our size: $1,000, settled cash only (proceeds usable the next session), each trade at most
    20% of the account (the idea cap). Returns {ret_pct, worst_pct, taken, skipped}."""
    cash, unsettled, opened, curve, taken, skipped = start, [], {}, [start], 0, 0
    evs = []
    for i, t in enumerate(trades):
        evs.append((t["in"], 1, i))
        evs.append((t["out"], 0, i))
    for day, kind, i in sorted(evs):
        unsettled = [u for u in unsettled if u[1] > day]
        if kind == 1:
            free = cash - sum(u[0] for u in unsettled)
            eq = cash + sum(opened.values())
            usd = min(eq * cap, free)
            if usd >= 5:
                cash -= usd
                opened[i] = usd
                taken += 1
            else:
                skipped += 1
        elif i in opened:
            usd = opened.pop(i)
            back = usd * (1 + trades[i]["ret_pct"] / 100)
            cash += back
            unsettled.append((back, day + "~"))  # usable from the next session
            curve.append(cash + sum(opened.values()))
    end = cash + sum(opened.values())
    return {"ret_pct": round((end / start - 1) * 100, 2), "worst_pct": worst_drop(curve), "taken": taken, "skipped": skipped}


def record(book, n_trials, closes=None):
    """An island's numbers: return and worst drop on its slice, trades, average, t vs the luck bar, fog, $1,000 view."""
    tr = book.get("trades") or []
    rets = [t["ret_pct"] for t in tr]
    marks = [m[1] for m in book.get("marks") or []]
    eq = equity(book, closes) if closes is not None else (marks[-1] if marks else book["start"])
    b, t = bar(n_trials), tstat(rets)
    pos = book.get("pos") or {}
    ret = (eq / book["start"] - 1) * 100
    in_open = sum(p.get("val", p["cost"]) - p["cost"] for p in pos.values()) / book["start"] * 100 if pos else 0.0
    return {"ret_pct": round(ret, 2), "worst_pct": worst_drop([book["start"]] + marks),
            "open_pct": round(in_open, 2) + 0.0, "closed_pct": round(ret - in_open, 2) + 0.0,  # open positions at their last value; closed trades after costs
            "open_paper": sum(1 for p in pos.values() if not p.get("real")),  # held on paper, not in the lab account
            "trades": len(tr), "open": len(pos), "avg_pct": round(sum(rets) / len(rets), 3) if rets else None,
            "won_pct": round(100 * sum(1 for r in rets if r > 0) / len(rets)) if rets else None, "t": t, "bar": b,
            "fog": not (len(rets) >= 10 and t >= b), "costs_usd": round(book.get("costs", 0), 2),
            "view_1000": view_1000(tr) if tr else None}


def crowding(books, main_tickers=()):
    """Stocks held by two or more islands (or an island and the main book) right now: one bet. {ticker: [ids]}."""
    held = {}
    for sid, b in books.items():
        for t in (b.get("pos") or {}):
            held.setdefault(t, []).append(sid)
    for t in main_tickers or ():
        if t in held:
            held[t].append("main book")
    return {t: ids for t, ids in held.items() if len(ids) >= 2}


def lab_trials(reg):
    """The lab's trial count: every species, every variant tested at its birth, and every child that was tested and
    turned away (bar = max(2, sqrt(2 ln N)))."""
    n = 0
    for r in (reg.get("species") or {}).values():
        n += 1 + int(((r.get("history") or {}).get("variants") or 0))
    n += int(reg.get("turned_away") or 0)  # children tested and not born
    return max(n, 2)


# ---------------------------------------------------------------------------------------------------- start gates
def gates(st):
    g = st.setdefault("galapagos", {}).setdefault("gates", {})
    for k in GATES:
        g.setdefault(k, {"open": False, "since": None, "why": None, "checked": None, "waiting_on": None})
    return g


def is_open(st, k):
    return bool(gates(st).get(k, {}).get("open"))


def runner_history():
    """The evening runs of islandrun.py, oldest first: [{date, mode, ok, errors, peak_mb, recon_gap_pct, ...}]."""
    return load("runs.json", {}).get("runs") or []


def _clean_runs(runs, mode, n):
    """The last n runs in this mode all ran without errors (and, live, reconciled within the tolerance)."""
    rs = [r for r in runs if r.get("mode") == mode]
    if len(rs) < n:
        return False, f"{len(rs)} of {n} {mode} evenings so far"
    last = rs[-n:]
    bad = [r for r in last if not r.get("ok") or r.get("errors")]
    if bad:
        return False, f"{len(bad)} of the last {n} {mode} evenings had errors (latest {bad[-1].get('date')})"
    if mode == "live":
        gap = max(float(r.get("recon_gap_pct") or 0) for r in last)
        if gap > 0.5:
            return False, f"the lab's books and Alpaca's positions differ by {gap:.2f}% (needs 0.5% or less)"
    return True, f"{n} clean {mode} evenings in a row"


def check_gates(st, now, cfg, post=None):
    """Open each gate whose test passes, in order (phase 2, then the AI islands, then the Kraken). Opened by code only;
    the note says what started and why. Returns the gates that opened now."""
    import memmeter
    g = gates(st)
    gc = cfg_lab(cfg).get("gates") or {}
    opened = []
    stamp = now.strftime("%Y-%m-%d %H:%M")
    runs = runner_history()
    for k in GATES:
        x = g[k]
        x["checked"] = stamp
        if x.get("open"):
            continue
        ok, why = False, ""
        if k == "phase2":
            clean, cwhy = _clean_runs(runs, "shadow", int((gc.get("phase2") or {}).get("shadow_evenings", 2)))
            room, rwhy = memmeter.room(st, cfg)
            ok, why = clean and room, f"{rwhy}; {cwhy}"
        elif k == "ai":
            if not g["phase2"].get("open"):
                ok, why = False, "phase 2 hasn't started yet"
            else:
                ok, why = _clean_runs(runs, "live", int((gc.get("ai") or {}).get("clean_sessions", 5)))
        elif k == "kraken":
            import kraken
            ok, why = kraken.ready(st, cfg, now)
        x["waiting_on"] = None if ok else why
        if ok:
            x.update(open=True, since=stamp, why=why)
            opened.append(k)
            if post:
                post(f"Started: {GATE_WHAT[k]}. Its gate opened by itself: {why}.{GATE_ALSO.get(k, '')} Paper only; real money still waits for Faudel.")
    save("gates.json", {"gates": g, "updated": stamp})  # the evening runner reads which pieces are live
    return opened


def run_problems(gp, runs=None, mornings=None):
    """Island runs that had a problem and haven't been reported yet: [(title, text)], each once (gp["run_told"] keeps
    what was told). An evening run with errors (in shadow they hold phase 2's gate), a live evening whose books don't
    match the lab account, and a live morning whose orders had errors. No prices in the text."""
    import pricepublic
    told = gp.setdefault("run_told", [])
    out = []
    last = ((runs if runs is not None else runner_history()) or [{}])[-1]
    gap = float(last.get("recon_gap_pct") or 0)
    key = f"evening:{last.get('at')}"
    if last.get("at") and key not in told and (last.get("errors") or (last.get("mode") == "live" and gap > 0.5)):
        what = "; ".join(str(e) for e in last.get("errors") or [])[:400]
        if last.get("mode") == "live" and gap > 0.5:
            what = (what + "; " if what else "") + f"the islands' books and the lab account differ by {gap:.2f}% (0.5% or less is clean)"
        told.append(key)
        out.append(("Galápagos: the islands' evening run had a problem",
                    pricepublic.strip_prices(f"The islands' {last.get('mode')} evening run for {last.get('date')} had a problem: {what}. "
                                             "Paper only. An evening like this doesn't count as clean for the gates.")))
    mo = ((mornings if mornings is not None else load("mornings.json", {}).get("runs")) or [{}])[-1]
    key = f"morning:{mo.get('at')}"
    if mo.get("at") and key not in told and mo.get("errors"):
        told.append(key)
        out.append(("Galápagos: this morning's island orders had a problem",
                    pricepublic.strip_prices(f"The islands' morning orders ({mo.get('at')}): {mo.get('sent', 0)} sent, "
                                             f"{len(mo['errors'])} with a problem: " + "; ".join(str(e) for e in mo["errors"])[:400] + ". Paper only.")))
    del told[:-40]
    return out


# ---------------------------------------------------------------------------------------------------- the page
def _md(day):
    """'2026-12-02' -> 'Dec 2'."""
    try:
        d = dt.date.fromisoformat(str(day)[:10])
        return f"{d.strftime('%b')} {d.day}"
    except ValueError:
        return str(day)


def founder_records(st, n_trials):
    """The founders are the experiments that ran before the lab opened. They keep their own records and hold no slice
    of the lab's paper account, so they have no lab return and no lab trades (Faudel, Dec 6 2026: every card shows the
    same thing, its lab record; "keep the founders' old experiment stats inside their cards"). {id: {"lab_book": False,
    "own": {"lines": [...]}}}: sentences with percentages and counts only, shown inside the founder's card."""
    b = bar(n_trials)
    own = {}
    try:  # Practice Trader: the shadow desk's practice trades (no money, no book): average per trade after a 0.2% round
        import shadow  # trip; no return %, since thousands of overlapping practice trades don't make one account
        tr = shadow.trades(st)
        rets = [float(t.get("ret_pct") or 0) - 0.2 for t in tr]
        new = [float(t.get("ret_pct") or 0) - 0.2 for t in tr if str(t.get("exit") or "") >= LAB_START]
        first = min((str(t.get("exit"))[:10] for t in tr if t.get("exit")), default=None)
        L = [f"{len(rets):,} practice trades on 52 stocks" + (f" since {dt.date.fromisoformat(first).strftime('%B %Y')}" if first else "") +
             " (no money)" + (f": {sum(rets) / len(rets):+.2f}% a trade after a 0.2% round trip, t {tstat(rets):.2f} against the luck bar of {b}." if rets else ".")]
        if new:
            L.append(f"Since {_md(LAB_START)}: {len(new)} closed, {sum(1 for r in new if r > 0)} won, {sum(new) / len(new):+.2f}% a trade.")
        own["f-practice"] = L
    except Exception as ex:
        own["f-practice"] = [f"Its record couldn't be read ({type(ex).__name__})."]
    tw = st.get("twin") or {}
    mk = [m.get("twin") for m in tw.get("marks") or [] if m.get("twin")]
    if mk:
        base = tw.get("start") or mk[0]
        n = len(tw.get("trades") or [])
        own["f-twin"] = [f"Its own paper book{' since ' + _md(tw['since']) if tw.get('since') else ''}: {(mk[-1] / base - 1) * 100:+.2f}%, worst drop "
                         f"{worst_drop([base] + mk):.2f}%, {n} closed trade{'' if n == 1 else 's'}. It takes the main book's trades at the rule's own size."]
    else:
        own["f-twin"] = ["Its own paper book has no daily record yet."]
    try:
        dl = json.load(open(os.path.join(ROOT, "memory", "daytrade_lab.json")))
        sets = dl.get("setups") or {}
        best = max(sets.items(), key=lambda kv: kv[1].get("t_stat") or -99) if sets else None
        total = sum(int(v.get("trades") or 0) for v in sets.values())
        paper = sum(1 for v in sets.values() if v.get("status") == "paper")
        own["f-daytrade"] = ([f"{len(sets)} day-trading setups tested on history ({total:,} history trades). The best, {best[0]}, has t "
                              f"{best[1].get('t_stat')} (it takes {b} or more to count). "
                              + (f"{paper} trade on paper." if paper else "None has passed to paper trading.")] if best else ["No setups tested yet."])
    except Exception:
        own["f-daytrade"] = ["Its history tests aren't on file yet."]
    try:
        th = json.load(open(os.path.join(ROOT, "memory", "jackpot.json"))).get("theses") or []
        own["f-jackpot"] = [f"{len(th)} thesis bet{'' if len(th) == 1 else 's'} so far, {sum(1 for t in th if t.get('status') == 'open')} open."]
    except Exception:
        own["f-jackpot"] = ["No thesis bets on file yet."]
    try:
        n = len(json.load(open(os.path.join(ROOT, "memory", "bench.json"))).get("items") or {})
        own["f-bench"] = [f"{n} benched idea{'' if n == 1 else 's'}, each still graded on paper so one that starts working again is noticed."]
    except Exception:
        own["f-bench"] = ["No benched ideas on file yet."]
    pb = st.get("pattern_book") or {}
    n = len(pb.get("signals") or [])
    own["f-pattern"] = [f"{pb.get('trials', 0)} patterns tested against a luck bar of {pb.get('hurdle')}; {n} signal{'' if n == 1 else 's'} so far."]
    return {sid: {"lab_book": False, "ret_pct": None, "trades": None, "open": None, "t": None, "fog": True, "own": {"lines": L}}
            for sid, L in own.items()}


def gate_bars(st, cfg, now, mv, kv):
    """How far each gate is, as progress bars for the page: {"phase2": [{"label", "have", "need"}], ...}."""
    g = ((cfg.get("galapagos") or {}).get("gates") or {})
    out = {"phase2": [], "ai": [], "kraken": []}
    try:
        runs = runner_history()

        def streak(mode):
            n = 0
            for r in reversed([r for r in runs if r.get("mode") == mode]):
                if not r.get("ok") or r.get("errors"):
                    break
                n += 1
            return n
        since = (mv or {}).get("since")
        days = (now.replace(tzinfo=None) - dt.datetime.strptime(since, "%Y-%m-%d %H:%M")).total_seconds() / 86400 if since else 0  # (the bot's clock carries a time zone)
        p2 = g.get("phase2") or {}
        out["phase2"] = [{"label": "Days of memory readings", "have": round(days, 1), "need": p2.get("min_days_measured", 3)},
                         {"label": "Clean evening runs in a row", "have": streak("shadow"), "need": p2.get("shadow_evenings", 2)}]
        if (mv or {}).get("spare_mb") is not None:  # the number the memory test compares (memmeter.measure): the real blocker
            need = float(mv.get("need_mb") or 0)
            out["phase2"].append({"label": "Memory to spare", "have": round(float(mv["spare_mb"]), 1),
                                  "need": int(need) if need == int(need) else need, "unit": "MB"})
        out["ai"] = [{"label": "Clean live sessions of phase 2", "have": streak("live"), "need": (g.get("ai") or {}).get("clean_sessions", 5)}]
        out["kraken"] = [{"label": "Sessions in shadow", "have": (kv or {}).get("shadow_sessions") or 0,
                          "need": (g.get("kraken") or {}).get("shadow_sessions", 10)},
                         {"label": "Graded signals to train on", "have": (kv or {}).get("labels") or 0, "need": (kv or {}).get("min_labels") or 60}]
    except Exception as e:
        out["error"] = err(e, 80)
    return out


def page_view(st, cfg, now=None):
    """What the Galápagos page shows: percentages and trades only (no price series). Built every loop from the files."""
    now = now or dt.datetime.now()
    reg = load("registry.json", {"species": {}})
    books = dict(load("books.json", {}).get("books") or {})
    books.update(load("ai_books.json", {}).get("books") or {})  # the AI islands keep their books apart (written in market hours)
    marks = load("books.json", {}).get("closes_day")
    n = lab_trials(reg)
    founders = founder_records(st, n)
    crowd = crowding(books, [t for t, L in ((st.get("book") or {}).get("lots") or {}).items()
                             if any((v or {}).get("qty", 0) > 1e-6 for v in (L or {}).values())])
    ring = {sid: t for t, ids in crowd.items() for sid in ids}
    import galapagos as G
    out = []
    spent = ((st.get("spend") or {}).get("month_by_role") or {})
    for sid, r in (reg.get("species") or {}).items():
        if r.get("kind") == "ai":  # its AI cost so far (all months), from the bot's own spend record
            r = {**r, "cost_usd": round(sum(((m or {}).get(f"island_{r.get('style')}") or [0])[0] for m in spent.values()), 2)}
        if r.get("kind") == "founder":  # no lab book: its own experiment's numbers go inside its card
            rec = founders.get(sid) or {"lab_book": False, "ret_pct": None, "trades": None, "open": None, "fog": True, "own": {"lines": []}}
        else:
            b = books.get(sid)
            rec = {**(record(b, n) if b else {"fog": True, "trades": 0, "open": 0}), "lab_book": True}
        born = r.get("born") or ""
        try:
            young = (now.date() - dt.date.fromisoformat(born)).days < 14
        except ValueError:
            young = False
        mode = r.get("mode") or ("live" if (r.get("kind") == "code" and is_open(st, "phase2")) or
                                 (r.get("kind") == "ai" and is_open(st, "ai")) else "shadow")
        best = worst = None
        if sid in books and books[sid].get("trades"):
            tr = sorted(books[sid]["trades"], key=lambda t: t["ret_pct"])
            worst, best = tr[0], tr[-1]
        out.append({"id": sid, "name": label(r), "kind": r.get("kind"), "family": r.get("family"), "gen": r.get("generation"),
                    "status": r.get("status"), "born": born, "new": young, "mode": mode, "does": r.get("does"),
                    "blind": r.get("blind"), "history": r.get("history"), "retests": r.get("retests"), "parents": r.get("parents") or [], "children": G.children(reg, sid),
                    "ring": ring.get(sid), "cost_usd": r.get("cost_usd"), "best": best, "worst": worst, **rec})
    try:
        import kraken
        kv = kraken.view(st, cfg)
    except Exception as e:
        kv = {"error": type(e).__name__}
    try:
        import memmeter
        mv = memmeter.view(st, cfg)
    except Exception as e:
        mv = {"error": type(e).__name__}
    try:  # against the S&P 500, and the records to beat (vsmarket.py)
        import vsmarket
        vs_rows = vsmarket.rows(st, books, reg)
        byid = {r["id"]: r for r in vs_rows}
        for x in out:
            x["vs"] = {k: v for k, v in (byid.get(x["id"]) or {}).items() if k not in ("id", "kind")} or None
            if x.get("lab_book") is False and x["vs"]:  # a founder's own book against the S&P belongs with its own numbers
                c = x["vs"]
                if c.get("vs_since") is not None:
                    x["own"]["lines"].append(f"Against the S&P{' since ' + _md(c['since']) if c.get('since') else ''}: {c['vs_since']:+.2f} points "
                                             f"(it made {c.get('ret_pct', 0):+.2f}%, the S&P {c.get('spx_pct', 0):+.2f}%).")
                x["vs"] = None
        vs = {"rows": [r for r in vs_rows if r["id"] in ("main", "kraken")], "records": vsmarket.records(vs_rows, now.date())}
    except Exception as e:
        vs = {"error": err(e, 80)}
    sigs = {}
    for s_ in read_jsonl("ai_signals.jsonl")[-400:]:
        sigs[s_.get("island")] = s_
    for x in out:
        if x["kind"] == "ai":
            r = reg["species"][x["id"]]
            last = sigs.get(x["id"])
            x.update(slot=r.get("slot") or r.get("style"), ended=r.get("ended"), changed=r.get("changed"),
                     last={"t": last.get("t"), "at": str(last.get("id", "")).split(":", 2)[-1], "why": last.get("why")} if last else None)
    gens = {}
    for x in sorted((x for x in out if x["kind"] == "ai"), key=lambda x: (x.get("gen") or 1, x.get("born") or "")):
        gens.setdefault(x["slot"], []).append(x["id"])
    slots = (cfg.get("galapagos") or {}).get("ai_slots") or {}
    generations = {"slots": [{"slot": k, "chain": v} for k, v in gens.items()], "total": slots.get("total", len(gens)),
                   "queued": slots.get("queued") or [], "queued_note": slots.get("queued_note")}
    fams = G.lineages({"species": {k: {**v, "family": v.get("family") or label(v)} for k, v in (reg.get("species") or {}).items()}})
    import pricepublic  # no prices in the AI islands' words or the Kraken's reasons (the code rules' own descriptions stay)
    out = [pricepublic.strip_all(x) if x["kind"] == "ai" else x for x in out]
    kv = pricepublic.strip_all(kv)
    return {"islands": out, "trials": n, "bar": bar(n), "crowding": crowd, "kraken": kv, "lineages": fams, "mem": mv,
            "lab_since": LAB_START,
            "vs": vs, "generations": generations, "gate_bars": gate_bars(st, cfg, now, mv, kv),
            "gates": {k: {kk: vv for kk, vv in v.items()} for k, v in gates(st).items()}, "closes_day": marks,
            "boats": [{"from": p, "to": x["id"]} for x in out for p in x["parents"] if x.get("new")],
            "updated": now.strftime("%Y-%m-%d %H:%M")}
