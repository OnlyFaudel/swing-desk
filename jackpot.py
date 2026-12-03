"""Jackpot desk, paper only (Faudel, Dec 1 2026: "Go on the Jackpot desk, paper only", with the plan in the doc "Jackpot desk
and earned sizing: plan and math", and "Feed it [the licensing calendar] to the Jackpot desk. Known dates are usually priced
in, so the edge is a slip or an early approval the market isn't expecting. Options don't reach 2030, so for those dates,
find the earlier checkpoints.").

The desk bets only when the team writes down a big, checkable claim the market has wrong, plays it with long-dated options
whose worst case is the price paid, and grades it like every other trade.

A thesis fills in: the claim; what has to happen (licensing-calendar milestones that must turn done by a date, or a close
above/below a level by a date: things the bot checks itself); the deadline; at least 3 pieces of evidence from at least 2
kinds (calendar, playbook card, sector map, players, history, filings), each linked, plus the history check (how often
similar dates moved, from the calendar's base rates); prove-it-wrong triggers the bot checks every day (a close past a
level, a calendar date moving past a day); the case against, written by a separate agent (the Questioner), and the
thesis's answer to it; the bet: calls for up, puts for down, or spreads of either; never stock. Expiry at least 3 months
past the deadline and at least 6 months out; strikes picked so the bet pays at least 3x its cost if the claim comes true.

Size comes from the ladder, never from conviction: 2% of the account at most to lose per thesis to start ($21 on $1,054),
up to 3 open; 3% after 5 graded theses with 2+ Right and a net gain; 4% after 10 graded, net gain and t >= 2 on the return
per thesis; 5% (cap) after 20 graded and t >= 2, at most 12% of the account in total. Four Wrong or Early grades in a row
drop the desk one step. Theses driven by the same thing share one budget and count as one bet.

Prices: Alpaca's own option quotes (the free "indicative" feed; the $99/month exchange feed is Faudel's call before real
money), saved every trading day for every thesis contract. Buy at the ask, value at the bid each night, sell at the bid
(spreads: long legs at the bid, short legs at the ask). On paper the desk sizes in dollars, a fraction of a contract.

Exits: a prove-it-wrong trigger hits -> sell the next day. Worth 3x its cost -> sell half. 60 days before expiry with the
claim still open -> sell (buying again is a new thesis). The claim comes true -> sell.
Grades (kept apart from money): Right = the claim came true by the deadline (a win); Wrong = a trigger hit or the deadline
passed (a loss); Early = graded Wrong, then the claim came true within 12 months (a loss; when Early keeps happening the
expiries get longer); Lucky = the bet made money but the claim didn't come true (not a win).

memory/jackpot.json; daily quotes in data/options/jackpot/ (the private data repo: Alpaca's quotes can't be shared).
Weekly: one new thesis at most (strategist, smart model) and a review of the open ones (cheap model), inside the monthly
AI cap.
"""
import datetime as dt
import json
import math
import os
import re
import urllib.parse

ROOT = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(ROOT, "memory", "jackpot.json")
QUOTES = os.path.join(ROOT, "data", "options", "jackpot")  # inside a private folder (datarepo.DIRS), never a public save
FAMILY = "jackpot_theses"
LADDER = [("Start", 0.02, 3), ("Step 2", 0.03, 3), ("Step 3", 0.04, 3), ("Cap", 0.05, None)]
TOTAL_CAP = 0.12
MIN_PAYOFF = 3.0
MIN_DTE = 180
CUSHION = 90
LONG_CUSHION = 180  # when Early keeps happening
EXIT_BEFORE_EXPIRY = 60
EARLY_WINDOW = 365
MAX_SPREAD = 0.5
STRUCTURES = ("call", "put", "call_spread", "put_spread")
EVIDENCE_KINDS = ("calendar", "card", "map", "players", "history", "filing", "data", "news")
FINAL = ("Right", "Wrong", "Early", "Lucky")


# ---------------------------------------------------------------------------------------------------- storage
def load():
    try:
        d = json.load(open(PATH))
    except Exception:
        d = {}
    d.setdefault("theses", [])
    d.setdefault("log", [])
    return d


def save(d):
    import secrets_guard
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    d["updated"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    d["log"] = d["log"][-500:]
    json.dump(secrets_guard.scrub_obj(d), open(PATH + ".tmp", "w"), indent=1, default=str)
    os.replace(PATH + ".tmp", PATH)


def _d(s):
    try:
        return dt.date.fromisoformat(str(s)[:10]) if s else None
    except ValueError:
        return None


def _note(d, today, text):
    d["log"].append({"date": str(today), "text": str(text)[:300]})


# ---------------------------------------------------------------------------------------------------- record and ladder
def graded(d):
    return [t for t in d["theses"] if t.get("grade") in FINAL]


def record(d):
    g = graded(d)
    rets = [t["money"]["ret"] for t in g if (t.get("money") or {}).get("ret") is not None]
    n = len(g)
    mean = sum(rets) / len(rets) if rets else 0.0
    sd = math.sqrt(sum((r - mean) ** 2 for r in rets) / (len(rets) - 1)) if len(rets) > 1 else 0.0
    tstat = mean / sd * math.sqrt(len(rets)) if sd > 0 else 0.0
    order = sorted(g, key=lambda t: t.get("graded_on") or "")
    streak = 0
    for t in reversed(order):
        if t["grade"] in ("Wrong", "Early"):
            streak += 1
        else:
            break
    return {"graded": n, "right": sum(1 for t in g if t["grade"] == "Right"), "wrong": sum(1 for t in g if t["grade"] == "Wrong"),
            "early": sum(1 for t in g if t["grade"] == "Early"), "lucky": sum(1 for t in g if t["grade"] == "Lucky"),
            "net_usd": round(sum((t.get("money") or {}).get("pnl") or 0 for t in g), 2), "mean_ret": round(mean, 3),
            "t": round(tstat, 2), "wrong_or_early_streak": streak,
            "early_recent": sum(1 for t in order[-5:] if t["grade"] == "Early")}


def step(d):
    """The ladder step the record has earned, then one step down after four Wrong or Early grades in a row."""
    r = record(d)
    s = 0
    if r["graded"] >= 5 and r["right"] >= 2 and r["net_usd"] > 0:
        s = 1
    if s == 1 and r["graded"] >= 10 and r["net_usd"] > 0 and r["t"] >= 2:
        s = 2
    if s == 2 and r["graded"] >= 20 and r["t"] >= 2:
        s = 3
    if r["wrong_or_early_streak"] >= 4:
        s = max(0, s - 1)
    return s


def cushion(d):
    """Expiry cushion past the deadline: 3 months, 6 when Early keeps happening (2 of the last 5 graded)."""
    return LONG_CUSHION if record(d)["early_recent"] >= 2 else CUSHION


def _open(d):
    return [t for t in d["theses"] if t.get("status") == "open"]


def budget(d, eq, driver=None):
    """Dollars this thesis may lose at most, given the ladder, the open slots (same driver = one slot, one budget) and
    the 12% total cap. Returns (usd, why_not)."""
    s = step(d)
    name, pct, max_open = LADDER[s]
    per = eq * pct
    opn = _open(d)
    drivers = {t.get("driver") for t in opn}
    used_total = sum((t.get("position") or {}).get("cost", 0) for t in opn)
    room_total = eq * TOTAL_CAP - used_total
    if driver and driver in drivers:
        used = sum((t.get("position") or {}).get("cost", 0) for t in opn if t.get("driver") == driver)
        usd = min(per - used, room_total)
        return (round(usd, 2), None) if usd >= 1 else (0.0, f"the budget for '{driver}' is used ({used:.0f} of {per:.0f})")
    if max_open is not None and len(drivers) >= max_open:
        return 0.0, f"{len(drivers)} theses open, the most at {name}"
    usd = min(per, room_total)
    return (round(usd, 2), None) if usd >= 1 else (0.0, "the 12% total cap is used")


# ---------------------------------------------------------------------------------------------------- validation
def _link_ok(e):
    link = str(e.get("link") or "")
    return bool(re.match(r"https?://\S+$", link) or re.match(r"(calendar|card|map|players|history|filing|data):\S+$", link))


def validate(th, today, cal_ids=None, universe=None):
    """The template, checked by code. Returns the problems (empty = valid)."""
    import licenses
    cal_ids = cal_ids if cal_ids is not None else {m["id"] for m in licenses.milestones()}
    p = []
    claim = str(th.get("claim") or "").strip()
    if not 20 <= len(claim) <= 400:
        p.append("claim: one sentence, 20-400 characters")
    dl = _d(th.get("deadline"))
    if not dl or dl < today + dt.timedelta(days=30):
        p.append("deadline: a date at least 30 days out")
    ms = th.get("milestones") or []
    if not ms:
        p.append("what has to happen: at least one milestone the bot can check")
    for m in ms:
        k = m.get("kind")
        by = _d(m.get("by"))
        if k == "milestone_done":
            if m.get("milestone") not in cal_ids:
                p.append(f"milestone {m.get('milestone')!r} is not in the licensing calendar")
            elif not licenses.auto_checked(licenses.get(m["milestone"])):
                p.append(f"milestone {m['milestone']!r} isn't checked on an official page by the bot; use one that is, or a price milestone")
        elif k in ("close_above", "close_below"):
            if not m.get("ticker") or not isinstance(m.get("level"), (int, float)) or m["level"] <= 0:
                p.append(f"price milestone needs a ticker and a level: {m}")
        else:
            p.append(f"milestone kind {k!r}: use milestone_done, close_above or close_below")
        if not by or (dl and by > dl):
            p.append(f"milestone {m.get('milestone') or m.get('ticker')}: 'by' must be a date on or before the deadline")
    ev = th.get("evidence") or []
    good = [e for e in ev if _link_ok(e) and e.get("kind") in EVIDENCE_KINDS]
    if len(good) < 3:
        p.append(f"evidence: at least 3 linked items (have {len(good)})")
    if len({e.get('kind') for e in good}) < 2:
        p.append("evidence: from at least 2 different kinds (calendar, card, map, players, history, filing)")
    hc = th.get("history_check") or {}
    if not isinstance(hc.get("similar"), int) or hc["similar"] < 1 or not isinstance(hc.get("paid"), int) or not hc.get("source"):
        p.append("history check: how many similar cases and how many paid, with the source")
    kills = th.get("kill") or []
    if not kills:
        p.append("prove-it-wrong: at least one trigger the bot checks every day")
    for k in kills:
        if k.get("kind") in ("close_below", "close_above"):
            if not k.get("ticker") or not isinstance(k.get("level"), (int, float)) or k["level"] <= 0:
                p.append(f"trigger needs a ticker and a level: {k}")
        elif k.get("kind") == "milestone_later_than":
            if k.get("milestone") not in cal_ids or not _d(k.get("after")):
                p.append(f"trigger needs a calendar milestone and a date: {k}")
        else:
            p.append(f"trigger kind {k.get('kind')!r}: use close_below, close_above or milestone_later_than")
    if not str(th.get("case_against") or "").strip():
        p.append("the case against is missing (written by a separate agent)")
    if not str(th.get("answer") or "").strip():
        p.append("the thesis has not answered the case against")
    b = th.get("bet") or {}
    if b.get("structure") not in STRUCTURES:
        p.append("bet: calls, puts or spreads of either; never stock")
    if b.get("direction") not in ("up", "down") or (b.get("structure", "").startswith("call") and b.get("direction") != "up") \
            or (b.get("structure", "").startswith("put") and b.get("direction") != "down"):
        p.append("bet: calls for up, puts for down")
    if not b.get("ticker") or (universe and b.get("ticker") not in universe):
        p.append(f"bet: ticker {b.get('ticker')!r} is not one we follow")
    if not isinstance(b.get("target"), (int, float)) or b["target"] <= 0:
        p.append("bet: the price if the claim comes true ('target') is needed to pick strikes")
    if not str(th.get("driver") or "").strip():
        p.append("driver: what moves this thesis (theses with the same driver share one budget)")
    return p


# ---------------------------------------------------------------------------------------------------- official option data (Alpaca)
def _alpaca(url):
    import putbook
    return putbook._alpaca(url)


def spot(t):
    import putbook
    return putbook.spot(t)


def contracts(t, kind, exp_gte, exp_lte):
    """Active contracts of one type expiring in a window: [{symbol, strike, expiry}]."""
    import putbook
    q = {"underlying_symbols": t, "type": kind, "status": "active", "limit": 1000,
         "expiration_date_gte": str(exp_gte), "expiration_date_lte": str(exp_lte)}
    out, tok = [], None
    while True:
        if tok:
            q["page_token"] = tok
        d = _alpaca(f"{putbook._trading_base()}/v2/options/contracts?" + urllib.parse.urlencode(q))
        for c in d.get("option_contracts") or []:
            try:
                out.append({"symbol": c["symbol"], "strike": float(c["strike_price"]), "expiry": c["expiration_date"]})
            except Exception:
                continue
        tok = d.get("next_page_token")
        if not tok:
            break
    return out


def quotes(symbols):
    """{symbol: {bid, ask, iv, at}} from Alpaca's option snapshots (indicative feed)."""
    out = {}
    symbols = sorted(set(symbols))
    for i in range(0, len(symbols), 100):
        d = _alpaca("https://data.alpaca.markets/v1beta1/options/snapshots?"
                    + urllib.parse.urlencode({"symbols": ",".join(symbols[i:i + 100]), "feed": "indicative"}))
        for sym, s in (d.get("snapshots") or {}).items():
            q = s.get("latestQuote") or {}
            out[sym] = {"bid": float(q.get("bp") or 0), "ask": float(q.get("ap") or 0), "at": q.get("t"), "iv": s.get("impliedVolatility")}
    return out


def _sane(q, need_bid=False):
    if not q or q["ask"] <= 0 or (need_bid and q["bid"] <= 0):
        return False
    mid = (q["ask"] + q["bid"]) / 2
    return mid > 0 and (q["ask"] - q["bid"]) / mid <= MAX_SPREAD


def price(th, today, cush=CUSHION):
    """Pick the expiry and strikes. Expiry: the first listed one at least `cush` days past the deadline and at least
    MIN_DTE days out. Strikes: the most likely structure that still pays MIN_PAYOFF x its cost at the target price (the
    lowest long call strike / highest long put strike that clears it). Tries the asked structure, then its spread.
    Returns (bet, problem)."""
    b = th["bet"]
    t, up, target = b["ticker"], b["direction"] == "up", float(b["target"])
    kind = "call" if up else "put"
    first = max(_d(th["deadline"]) + dt.timedelta(days=cush), today + dt.timedelta(days=MIN_DTE))
    cons = contracts(t, kind, first, first + dt.timedelta(days=400))
    if not cons:
        return None, f"no {kind}s listed on {t} expiring on or after {first} (longest options may not reach that far)"
    exp = min(c["expiry"] for c in cons)
    chain = sorted([c for c in cons if c["expiry"] == exp], key=lambda c: c["strike"])
    s0 = spot(t)
    qs = quotes([c["symbol"] for c in chain])
    tries = [b["structure"]] + ([f"{kind}_spread"] if b["structure"] == kind else [])
    for st_ in tries:
        best = None
        if st_ == kind:  # single option: value at target = intrinsic
            for c in chain:
                q = qs.get(c["symbol"])
                if not _sane(q):
                    continue
                val = (target - c["strike"]) if up else (c["strike"] - target)
                if val <= 0:
                    continue
                x = val / q["ask"]
                if x >= MIN_PAYOFF:
                    key = c["strike"] if up else -c["strike"]
                    if best is None or key < best[0]:
                        best = (key, {"structure": kind, "legs": [{"symbol": c["symbol"], "strike": c["strike"], "side": "long",
                                                                   "ask": q["ask"], "bid": q["bid"]}],
                                      "debit": round(q["ask"], 4), "max_value": round(val, 4), "payoff_x": round(x, 2)})
        else:  # debit spread: long K1, short K2, K2 at or inside the target so the claim coming true pays in full
            for i, c1 in enumerate(chain):
                q1 = qs.get(c1["symbol"])
                if not _sane(q1):
                    continue
                for c2 in chain:
                    if (up and not (c1["strike"] < c2["strike"] <= target)) or (not up and not (target <= c2["strike"] < c1["strike"])):
                        continue
                    q2 = qs.get(c2["symbol"])
                    if not _sane(q2, need_bid=True):
                        continue
                    debit = q1["ask"] - q2["bid"]
                    width = abs(c2["strike"] - c1["strike"])
                    if debit <= 0.01 or debit >= width:
                        continue
                    x = width / debit
                    if x < MIN_PAYOFF:
                        continue
                    key = (c1["strike"] if up else -c1["strike"], -x)
                    if best is None or key < best[0]:
                        best = (key, {"structure": f"{kind}_spread",
                                      "legs": [{"symbol": c1["symbol"], "strike": c1["strike"], "side": "long", "ask": q1["ask"], "bid": q1["bid"]},
                                               {"symbol": c2["symbol"], "strike": c2["strike"], "side": "short", "ask": q2["ask"], "bid": q2["bid"]}],
                                      "debit": round(debit, 4), "max_value": round(width, 4), "payoff_x": round(x, 2)})
        if best:
            bet = best[1]
            bet.update(ticker=t, expiry=exp, spot=s0, target=target, direction=b["direction"])
            return bet, None
    return None, f"no {kind} or {kind} spread on {t} {exp} pays {MIN_PAYOFF:g}x at ${target:g} with clean quotes"


def value(pos, qs):
    """What the position would sell for now: long legs at the bid, short legs at the ask, per contract; times quantity."""
    per = 0.0
    for leg in pos["legs"]:
        q = qs.get(leg["symbol"])
        if q is None:
            return None
        per += q["bid"] if leg["side"] == "long" else -q["ask"]
    return round(max(per, 0.0) * 100 * pos["qty"], 2)


# ---------------------------------------------------------------------------------------------------- the book
def open_bet(d, th, today, eq, post=None):
    usd, why = budget(d, eq, th.get("driver"))
    if not usd:
        th["status"], th["problems"] = "rejected", [why]
        _note(d, today, f"{th['id']} not opened: {why}")
        return None
    bet, prob = price(th, today, cushion(d))
    if not bet:
        th["status"], th["problems"] = "rejected", [prob]
        _note(d, today, f"{th['id']} not opened: {prob}")
        return None
    qty = usd / (bet["debit"] * 100)
    th["position"] = {**bet, "qty": round(qty, 6), "cost": round(usd, 2), "opened": str(today), "marks": [[str(today), round(usd, 2)]],
                      "halved": False, "exit_due": None, "closed": False}
    th["status"] = "open"
    legs = " / ".join(f"{'+' if l['side'] == 'long' else '-'}{l['strike']:g}" for l in bet["legs"])
    msg = (f"Jackpot desk (paper): opened {th['id']} on {bet['ticker']}: {bet['structure'].replace('_', ' ')} {legs} {bet['expiry']} "
           f"for ${usd:.2f} at the ask ({qty:.3f} contracts at ${bet['debit']:.2f}). Pays {bet['payoff_x']:.1f}x if {bet['ticker']} "
           f"reaches ${bet['target']:g}. Claim: {th['claim']} Deadline {th['deadline']}.")
    _note(d, today, msg)
    if post:
        post(msg, [bet["ticker"]])
    return th["position"]


def close_bet(d, th, today, why, qs, frac=1.0, post=None):
    pos = th["position"]
    v = value(pos, qs)
    v = 0.0 if v is None else v  # no quote: counted as worthless (the worse case)
    part = round(v * frac, 2)
    pos["qty"] = round(pos["qty"] * (1 - frac), 6)
    th.setdefault("exits", []).append({"date": str(today), "why": why, "frac": frac, "proceeds": part})
    if frac >= 0.999 or pos["qty"] <= 1e-9:
        pos["closed"], pos["exit_due"] = True, None
        th["status"] = "closed"
        proceeds = round(sum(x["proceeds"] for x in th["exits"]), 2)
        th["money"] = {"cost": pos["cost"], "proceeds": proceeds, "pnl": round(proceeds - pos["cost"], 2),
                       "ret": round(proceeds / pos["cost"] - 1, 4) if pos["cost"] else None}
        if th.get("grade") == "Wrong" and th["money"]["pnl"] > 0:
            th["grade"], th["grade_why"] = "Lucky", (th.get("grade_why") or "") + "; the bet still made money"
    msg = (f"Jackpot desk (paper): sold {'half of ' if frac < 0.999 else ''}{th['id']} ({th['position']['ticker']}) at the bid for "
           f"${part:.2f}: {why}." + (f" Money: ${th['money']['pnl']:+.2f} on ${th['money']['cost']:.2f}." if th.get("money") else ""))
    _note(d, today, msg)
    if post:
        post(msg, [pos["ticker"]])


def _ms_true(m, today, closes):
    import licenses
    by = _d(m.get("by"))
    if m["kind"] == "milestone_done":
        x = licenses.get(m["milestone"]) or {}
        return x.get("status") == "done" and (_d(x.get("done_on")) or today) <= by
    c = closes.get(m.get("ticker"))
    if c is None or today > by:
        return False
    return c >= m["level"] if m["kind"] == "close_above" else c <= m["level"]


def claim_true(th, today, closes):
    """All milestones met (price milestones are remembered once hit)."""
    hit = th.setdefault("hit", {})
    for i, m in enumerate(th.get("milestones") or []):
        if not hit.get(str(i)) and _ms_true(m, today, closes):
            hit[str(i)] = str(today)
    return all(hit.get(str(i)) for i in range(len(th.get("milestones") or [])))


def killed(th, today, closes):
    import licenses
    for k in th.get("kill") or []:
        if k["kind"] == "close_below" and closes.get(k["ticker"]) is not None and closes[k["ticker"]] < k["level"]:
            return f"{k['ticker']} closed at ${closes[k['ticker']]:.2f}, below ${k['level']:g}"
        if k["kind"] == "close_above" and closes.get(k["ticker"]) is not None and closes[k["ticker"]] > k["level"]:
            return f"{k['ticker']} closed at ${closes[k['ticker']]:.2f}, above ${k['level']:g}"
        if k["kind"] == "milestone_later_than":
            x = licenses.get(k["milestone"]) or {}
            if x.get("status") != "done" and _d(x.get("date")) and _d(x["date"]) > _d(k["after"]):
                return f"the official date for {k['milestone']} moved to {x['date']}, past {k['after']}"
    return None


def _next_trading_day(day):
    import putbook
    return putbook._add_trading_days(day, 1)


def evening(d, today, closes, post=None, notify=None):
    """After the close: claims, prove-it-wrong triggers and deadlines, on today's closes and the calendar. Grades are
    set here; sales happen at the next trading day's quote check."""
    out = []
    for th in d["theses"]:
        if th.get("status") not in ("open", "closed") or th.get("grade") in ("Right", "Early", "Lucky"):
            continue
        g0 = th.get("grade")
        if g0 == "Wrong":  # Early: wrong, then the claim came true within 12 months
            if _d(th.get("graded_on")) and today <= _d(th["graded_on"]) + dt.timedelta(days=EARLY_WINDOW) and claim_true(th, today, closes):
                th["grade"], th["grade_why"] = "Early", f"graded Wrong on {th['graded_on']}, the claim came true on {today}"
                out.append((th, "Early"))
            continue
        pos = th.get("position") or {}
        if claim_true(th, today, closes):
            th["grade"], th["graded_on"], th["grade_why"] = "Right", str(today), "the claim came true by the deadline"
            if pos and not pos.get("closed"):
                pos["exit_due"] = str(_next_trading_day(today))
            out.append((th, "Right"))
            continue
        k = killed(th, today, closes)
        if k or today > _d(th["deadline"]):
            why = f"prove-it-wrong trigger: {k}" if k else f"the deadline {th['deadline']} passed"
            lucky = pos.get("closed") and (th.get("money") or {}).get("pnl", 0) > 0
            th["grade"], th["graded_on"], th["grade_why"] = ("Lucky" if lucky else "Wrong"), str(today), why
            if pos and not pos.get("closed"):
                pos["exit_due"] = str(_next_trading_day(today))
            out.append((th, th["grade"]))
    for th, g in out:
        msg = f"Jackpot desk: {th['id']} graded {g}: {th['grade_why']}. Claim: {th['claim']}"
        _note(d, today, msg)
        if post:
            post(msg, [(th.get("bet") or {}).get("ticker")])
        if notify and g in ("Right", "Wrong"):
            notify(f"Jackpot {g}: {th['id']}", msg[:240])
    return out


def trade(d, today, eq, post=None):
    """At the afternoon quote check: due sales, then marks and the 3x / 60-days / claim-true exits, then new approved
    theses. Saves every thesis contract's quote for the day."""
    live = [t for t in d["theses"] if t.get("status") == "open"]
    syms = sorted({l["symbol"] for t in live for l in t["position"]["legs"]})
    qs = quotes(syms) if syms else {}
    if qs:
        os.makedirs(QUOTES, exist_ok=True)
        json.dump(qs, open(os.path.join(QUOTES, f"{today}.json"), "w"), indent=0)
    done = []
    for th in live:
        pos = th["position"]
        if pos.get("exit_due") and pos["exit_due"] <= str(today):
            close_bet(d, th, today, th.get("grade_why") or "exit due", qs, post=post)
            done.append(th["id"])
            continue
        v = value(pos, qs)
        if v is not None:
            pos["marks"].append([str(today), v])
            pos["marks"] = pos["marks"][-400:]
        if th.get("grade") == "Right":
            close_bet(d, th, today, "the claim came true", qs, post=post)
            done.append(th["id"])
        elif _d(pos["expiry"]) - dt.timedelta(days=EXIT_BEFORE_EXPIRY) <= today:
            close_bet(d, th, today, f"{EXIT_BEFORE_EXPIRY} days before expiry with the claim still open", qs, post=post)
            done.append(th["id"])
        elif v is not None and not pos.get("halved") and v >= 3 * pos["cost"]:
            pos["halved"] = True
            close_bet(d, th, today, "worth 3x its cost: selling half, the rest runs to the deadline", qs, frac=0.5, post=post)
    for th in [t for t in d["theses"] if t.get("status") == "approved"]:
        open_bet(d, th, today, eq, post=post)
    return done


# ---------------------------------------------------------------------------------------------------- new theses (weekly)
PROMPT = (
    "Jackpot desk (PAPER ONLY). Write at most ONE thesis: a big, checkable claim the market has wrong, played with long-dated "
    "options whose worst case is the price paid. Known dates are usually priced in; the edge is a slip or an early approval the "
    "market is not expecting. Use the licensing calendar you are given: each candidate has its official date, how often "
    "similar dates moved (base_rate) and, for dates past the options' reach, the earlier checkpoints. The licensing card says "
    "what our stocks did around past approvals, delays and denials (approvals tended to be priced in before the date; read it). "
    "Rules the code enforces: milestones are licensing-calendar ids that must turn done by a date (kind milestone_done; only ids "
    "with bot_can_check_done true), or a "
    "close above/below a level by a date (close_above/close_below); kill triggers are close_below/close_above a level or "
    "milestone_later_than (a calendar date moving past a day); at least 3 evidence items from at least 2 kinds (calendar, card, "
    "map, players, history, filing), each with a link (a URL, or calendar:<id>, card:<id>, map:<ticker>, players:<ticker>); a "
    "history check (similar cases, how many paid, source); calls for up, puts for down, or spreads; never stock; give the "
    "price if the claim comes true (target) so strikes can be picked; the driver (theses on the same driver share one budget). "
    "Size is set by the ladder, never by you. Say no thesis when nothing clears the bar: an empty list is a fine answer. "
    '{"theses":[{"claim":"","milestones":[{"kind":"milestone_done","milestone":"","by":"YYYY-MM-DD"}],"deadline":"YYYY-MM-DD",'
    '"evidence":[{"kind":"calendar","link":"calendar:<id>","what":""}],"history_check":{"similar":0,"paid":0,"source":""},'
    '"kill":[{"kind":"close_below","ticker":"","level":0}],"bet":{"ticker":"","direction":"up|down",'
    '"structure":"call|put|call_spread|put_spread","target":0},"driver":""}],"summary":""}')
AGAINST = ("The Questioner, for the Jackpot desk: write the strongest case AGAINST this thesis in 2-4 plain sentences: what the "
           "market already knows, why the date may not move the way it says, what would make the bet lose even if the claim "
           "comes true. Be specific; use the calendar's base rates and the licensing card. "
           '{"case_against":""}')
ANSWER = ("Strategist, Jackpot desk: answer the case against your thesis in 1-3 plain sentences, or withdraw it if the case "
          'against is right. {"answer":"","withdraw":false}')


def _universe():
    try:
        import json as _j
        return set(_j.load(open(os.path.join(ROOT, "research", "official_universe.json"))).get("tickers") or [])
    except Exception:
        return set()


def propose(st, desk, today, eq, post=None, max_new=1):
    """Weekly: ask the Strategist for at most one thesis built on the licensing calendar, have the Questioner write the
    case against, get the answer, check the template in code, and queue it to open at the next quote check."""
    import licenses
    import playbook
    d = load()
    usd, why = budget(d, eq)
    if not usd:
        _note(d, today, f"no new thesis this week: {why}")
        save(d)
        return []
    reach = today + dt.timedelta(days=760 - cushion(d))  # the longest listed options run roughly 2 years out
    cands = [c for c in licenses.for_jackpot(today, reach) if c.get("playable")][:24]
    tks = sorted({t for c in cands for t in c["tickers"] + c["readthrough"]})[:8]
    try:  # the nightly card file, or the card straight from the event study before tonight's rebuild
        card = playbook.card_text("licensing", tks) or playbook.card_text("licensing", tks, {"licensing": playbook.licensing_card()})
    except Exception:
        card = None
    maps = {}
    try:  # the sector map: who else a milestone hits (sector_map.py)
        import sector_map
        for c in cands[:12]:
            r = sector_map.ripple_text(f"{c['project']} {c['what']}") or {}
            hits = [h for h in (r.get("who_else_gets_hit") or []) if "named directly" not in h]
            if hits:
                maps[c["id"]] = hits[:4]
    except Exception as e:
        print("jackpot map", type(e).__name__)
    pl = {}
    try:  # the players: who calls these stocks and how their calls have scored (players.py)
        import players
        recs = players.records() or {}
        for t in sorted({t for c in cands for t in c["tickers"]})[:6]:
            rows = sorted(((n, r) for n, r in recs.items() if ((r.get("by_stock") or {}).get(t) or {}).get("n")),
                          key=lambda nr: -nr[1]["by_stock"][t]["n"])[:3]
            if rows:
                pl[t] = [players.record_line(n, r, t) for n, r in rows]
    except Exception as e:
        print("jackpot players", type(e).__name__)
    payload = {"date": str(today), "licensing_calendar": cands, "licensing_card": card, "sector_map": maps, "players": pl,
               "base_rate_rule": licenses.NRC_RULE, "ladder": {"step": LADDER[step(d)][0], "max_loss_per_thesis_usd": usd},
               "record": record(d), "open_theses": [{k: t.get(k) for k in ("id", "claim", "deadline", "driver")} for t in _open(d)],
               "prices": {t: round(p, 2) for t, p in (st.get("last_prices") or {}).items()}}
    out = desk.ask("strategist", "smart", PROMPT, payload, max_tokens=1600, post=False) or {}
    made = []
    uni = _universe() or None
    for th in (out.get("theses") or [])[:max_new]:
        th = {k: th.get(k) for k in ("claim", "milestones", "deadline", "evidence", "history_check", "kill", "bet", "driver")}
        th["id"] = f"J-{today.strftime('%Y%m%d')}-{len(d['theses']) + 1}"
        th["created"], th["author"] = str(today), "strategist"
        try:
            ca = desk.ask("questioner", "fast", AGAINST, {"thesis": th, "licensing_card": card,
                                                          "calendar": [c for c in cands if c["id"] in json.dumps(th)]}, max_tokens=400, post=False) or {}
            th["case_against"] = str(ca.get("case_against") or "").strip()
            an = desk.ask("strategist", "fast", ANSWER, {"thesis": th, "case_against": th["case_against"]}, max_tokens=300, post=False) or {}
            th["answer"] = str(an.get("answer") or "").strip()
            if an.get("withdraw"):
                th["status"] = "withdrawn"
        except Exception as e:
            import secrets_guard
            th["status"], th["problems"] = "rejected", [f"case against failed: {secrets_guard.scrub(str(e))[:120]}"]
        if th.get("status") not in ("withdrawn", "rejected"):
            probs = validate(th, today, universe=uni)
            th["status"], th["problems"] = ("approved", []) if not probs else ("rejected", probs)
        d["theses"].append(th)
        made.append(th)
        if th["status"] == "approved":
            try:
                import hunt
                hunt.add("jackpot_history", th["id"], f"Jackpot thesis {th['id']}: find past cases like it and whether they paid",
                         {"claim": th["claim"], "driver": th.get("driver"), "milestones": th.get("milestones")}, priority=3)
            except Exception as e:
                print("jackpot hunt", e)
        msg = (f"Jackpot desk: new thesis {th['id']} ({th['status']}): {th.get('claim')}"
               + (f" Case against: {th.get('case_against')} Answer: {th.get('answer')}" if th.get("case_against") else "")
               + (f" Problems: {'; '.join(th.get('problems') or [])}" if th.get("problems") else "")
               + (" It opens on paper at the next quote check." if th["status"] == "approved" else ""))
        _note(d, today, msg)
        if post:
            post(msg, [(th.get("bet") or {}).get("ticker")])
    if not made:
        _note(d, today, f"no new thesis this week: {str(out.get('summary') or 'nothing cleared the bar')[:200]}")
    save(d)
    return made


REVIEW = ("Jackpot desk weekly review (paper). For each open thesis say in one plain line where it stands: the claim's "
          "milestones vs the licensing calendar (did any official date move?), how far the prove-it-wrong triggers are, "
          "and the bet's value vs its cost. Then one line on the desk's record and ladder step. No new ideas here. "
          '{"review":""}')


def review(st, desk, today, post=None):
    import licenses
    d = load()
    opn = _open(d)
    if not opn:
        return None
    rows = []
    for th in opn:
        pos = th["position"]
        rows.append({"id": th["id"], "claim": th["claim"], "deadline": th["deadline"], "kill": th.get("kill"),
                     "milestones": [{**m, "calendar_now": {k: (licenses.get(m["milestone"]) or {}).get(k) for k in ("date", "status", "label")}}
                                    if m.get("kind") == "milestone_done" else m for m in th.get("milestones") or []],
                     "cost": pos["cost"], "value_now": (pos["marks"][-1][1] if pos.get("marks") else None), "expiry": pos["expiry"]})
    r = desk.ask("strategist", "fast", REVIEW, {"open": rows, "record": record(d), "step": LADDER[step(d)][0],
                                               "licensing_moves_30d": licenses.recent_log(30)[-10:]}, max_tokens=500, post=False) or {}
    txt = str(r.get("review") or "").strip()
    if txt:
        _note(d, today, "weekly review: " + txt)
        save(d)
        if post:
            post("Jackpot desk weekly review (paper): " + txt, sorted({t["position"]["ticker"] for t in opn}))
    return txt


# ---------------------------------------------------------------------------------------------------- view
def view(d=None, eq=None):
    d = d or load()
    s = step(d)
    name, pct, max_open = LADDER[s]
    opn = _open(d)
    return {"step": name, "max_loss_pct": pct * 100, "max_loss_usd": round((eq or 0) * pct, 2) if eq else None,
            "open_max": max_open, "record": record(d),
            "open": [{"id": t["id"], "ticker": t["position"]["ticker"], "structure": t["position"]["structure"], "expiry": t["position"]["expiry"],
                      "cost": t["position"]["cost"], "value": t["position"]["marks"][-1][1] if t["position"].get("marks") else None,
                      "deadline": t["deadline"], "claim": t["claim"][:160], "grade": t.get("grade")} for t in opn],
            "recent": d["log"][-5:]}


def tick(st, today, now, eq, closes, post=None, notify=None):
    """Trading days: the quote check at 15:45-15:58 ET (sales, marks, new bets), the evening check after 16:30 (claims,
    triggers, deadlines, grades). Paper only: nothing here touches the broker."""
    import market
    if today.weekday() >= 5 or market.is_holiday(today):
        return None
    out = {}
    fl = st.setdefault("flags", {})
    if dt.time(15, 45) <= now.time() <= dt.time(15, 58) and not fl.get(f"jackpot_trade:{today}"):
        fl[f"jackpot_trade:{today}"] = True
        d = load()
        out["sold"] = trade(d, today, eq, post)
        save(d)
    if now.time() >= dt.time(16, 30) and not fl.get(f"jackpot_eve:{today}"):
        fl[f"jackpot_eve:{today}"] = True
        d = load()
        closes = dict(closes or {})
        need = {x.get("ticker") for t in d["theses"] if t.get("status") in ("open", "closed") and t.get("grade") in (None, "Wrong")
                for x in (t.get("kill") or []) + (t.get("milestones") or []) if x.get("ticker")}
        for t in sorted(x for x in need if x and x not in closes):
            try:
                p = spot(t)
                if p:
                    closes[t] = p
            except Exception as e:
                print("jackpot spot", t, type(e).__name__)
        out["graded"] = [(t["id"], g) for t, g in evening(d, today, closes, post, notify)]
        save(d)
        st["jackpot_view"] = view(d, eq)
    return out
