"""The aggressive twin (Faudel, Dec 1 2026): "Run a second paper book that takes every trade at the size the bot itself
thinks is best, without my caps. Score it against the careful book every week, bad weeks included. Whichever proves
better over time earns the right to trade real money later."

The twin makes the same trades as our book, at the same prices and times, with three differences:
- Size: each rule's own size, before earned sizing (tiers and hard caps) and the PM's daily stance. That is the size the
  research found best for each rule (research/earned_sizing.py, 2019-26 on official prices: 39%/yr with a -33% worst
  drop at these sizes, vs 17%/yr and -18% with the caps). Buys a rule didn't size (core, re-buys) keep our book's
  proportion of the account.
- No caps: no 20% per idea, no 30% per rebound week, no 60% in single stocks, no 80% overnight. It still can't borrow:
  its own money only, and sale proceeds can be used the next session (a cash account).
- Every trade: when our book takes nothing (its caps or its cash left no room), the twin takes the trade alone and runs
  it by the rule's own exits (stop, target, sell date, days held), checked on official daily bars each evening.
Idle money: parked in the S&P fund whenever our book parks there (all of it, no 80% cap). Both books start with the
same money. The weekly score (Saturday report) shows both books week by week, bad weeks included. Paper only: real
money needs the promotion gate and Faudel.
"""
import datetime as dt

KEEP_TRADES = 400


def kind_of(tag):
    """The book's lot kind for an order tag (account.apply_fill's mapping)."""
    tag = tag or ""
    if tag.startswith("core"):
        return "core"
    if tag in ("pr", "prx", "prg", "prr"):
        return "panic"
    if tag in ("au", "aux"):
        return "auto"
    if tag in ("pk", "pkx"):
        return "park"
    return "trade"


def init(st, careful_eq, today):
    tw = st.get("twin")
    if tw is None or not tw.get("since"):
        tw = st["twin"] = {"since": str(today), "start": round(float(careful_eq), 2), "careful_start": round(float(careful_eq), 2),
                           "cash": round(float(careful_eq), 2), "unsettled": [], "lots": {}, "solo": {}, "trades": [],
                           "marks": [], "parked": 0.0}
    return tw


def _settle(tw, today):
    tw["unsettled"] = [u for u in tw.get("unsettled") or [] if u[1] > str(today)]


def free(tw, today):
    _settle(tw, today)
    return max(0.0, tw["cash"] - sum(u[0] for u in tw["unsettled"]))


def value(tw, prices):
    v = tw["cash"]
    for L in list(tw["lots"].values()) + [s for s in tw["solo"].values() if s.get("status") == "open"]:
        px = prices.get(L["t"]) or (L["cost"] / L["qty"] if L.get("qty") else 0)
        v += L.get("qty", 0) * px
    return round(v, 2)


def _buy(tw, L, usd, px, today):
    usd = min(usd, free(tw, today))
    if usd < 1 or not px:
        return 0.0
    q = usd / px
    tw["cash"] -= usd
    L["qty"] = round(L.get("qty", 0) + q, 6)
    L["cost"] = round(L.get("cost", 0) + usd, 4)
    L.setdefault("opened", str(today))
    return usd


def _sell(tw, L, frac, px, today, how, solo=False):
    q = round(L.get("qty", 0) * min(1.0, max(0.0, frac)), 6)
    if q <= 1e-9 or not px:
        return None
    avg = L["cost"] / L["qty"]
    proceeds = q * px
    tw["cash"] += proceeds
    tw["unsettled"].append([round(proceeds, 2), str(today + dt.timedelta(days=1 if today.weekday() < 4 else 7 - today.weekday()))])
    rec = {"t": L["t"], "setup": L.get("setup", "?"), "kind": L.get("kind"), "opened": L.get("opened"), "closed": str(today),
           "entry": round(avg, 4), "exit": round(px, 4), "usd": round(avg * q, 2), "pnl": round(proceeds - avg * q, 2),
           "ret": round((px / avg - 1) * 100, 2), "how": how, "solo": solo}
    tw["trades"].append(rec)
    del tw["trades"][:-KEEP_TRADES]
    L["qty"] = round(L["qty"] - q, 6)
    L["cost"] = round(max(0.0, L["cost"] - avg * q), 4)
    return rec


def on_fill(st, f, meta, tag, qty_before, today, careful_eq=None):
    """Mirror one of our book's fills (tag: account.tag_of). Buys: the rule's size (meta twin_usd), else our book's share
    of the account. Sells: the same fraction of the twin's lot that our book sold, at the same price."""
    tw = st.get("twin")
    if not tw:
        return None
    kind = kind_of(tag)
    if kind == "park":
        return None
    t, side, q, px = f["symbol"], f["side"], float(f["qty"]), float(f["fill_price"])
    key = f"{t}|{kind}"
    L = tw["lots"].setdefault(key, {"t": t, "kind": kind, "qty": 0.0, "cost": 0.0})
    if side == "buy":
        usd = (meta or {}).get("twin_usd")
        if not usd:
            ratio = (value(tw, st.get("last_prices") or {}) / careful_eq) if careful_eq else 1.0
            usd = q * px * ratio
        L["setup"] = (meta or {}).get("setup") or L.get("setup")
        return _buy(tw, L, float(usd), px, today)
    if qty_before <= 1e-9 or L.get("qty", 0) <= 1e-9:
        return None
    rec = _sell(tw, L, q / qty_before, px, today, tag)
    if L["qty"] <= 1e-6:
        tw["lots"].pop(key, None)
    return rec


def solo_buy(st, t, usd, price, meta, tag, today, limit=None, key=None):
    """A trade our book didn't take at all: the twin takes it alone (market now, or a resting limit checked each evening)."""
    tw = st.get("twin")
    if not tw or not usd or usd < 5 or not (limit or price):
        return None
    meta = meta or {}
    key = key or f"{t}|{meta.get('setup')}|{today}|{limit or ''}"
    if key in tw["solo"]:
        return None
    s = {"t": t, "kind": "solo", "setup": meta.get("setup"), "usd": round(float(usd), 2), "placed": str(today), "qty": 0.0, "cost": 0.0,
         "stop": meta.get("stop"), "target": meta.get("target"), "exit_on": meta.get("exit_on"),
         "max_days": int(meta.get("max_days") or meta.get("hold_days") or 5), "tag": tag}
    if limit:
        s.update(status="pending", entry=float(limit), valid_until=str(meta.get("valid_until") or (today + dt.timedelta(days=7))))
    else:
        if _buy(tw, s, float(usd), float(price), today) <= 0:
            return None
        s.update(status="open", entry=float(price))
    tw["solo"][key] = s
    return s


def _sessions(a, b):
    """Trading days after `a` up to and including `b` (weekdays; close enough for a hold count)."""
    a, b = dt.date.fromisoformat(str(a)[:10]), dt.date.fromisoformat(str(b)[:10])
    n, d = 0, a
    while d < b:
        d += dt.timedelta(days=1)
        n += d.weekday() < 5
    return n


def evening(st, today, bars, careful_eq, park_on, park_ret):
    """Once a day after the close: resting solo buys fill or expire, solo trades exit by their own rules (stop before
    target, then the sell date and days held), idle money earns the S&P fund's day when our book is parked there, and
    both books are marked. bars: {t: {"low", "high", "close"}} for today (official daily bars)."""
    tw = st.get("twin")
    if not tw:
        return None
    _settle(tw, today)
    if tw.get("parked") and park_ret is not None:
        tw["cash"] += min(tw["parked"], tw["cash"]) * park_ret
    closed = []
    for k, s in list(tw["solo"].items()):
        b = bars.get(s["t"])
        if s["status"] == "pending":
            if b and b.get("low") is not None and b["low"] <= s["entry"]:
                if _buy(tw, s, s["usd"], s["entry"], today) > 0:
                    s["status"] = "open"
                    if s.get("stop") and b["low"] <= s["stop"]:  # the fill day: only the stop counts
                        closed.append(_sell(tw, s, 1.0, s["stop"], today, "stop", True))
                        s["status"] = "closed"
                    continue
            if str(today) > s["valid_until"]:
                s["status"] = "expired"
            continue
        if s["status"] != "open" or not b:
            continue
        how, px = None, None
        if s.get("stop") and b["low"] <= s["stop"]:
            how, px = "stop", s["stop"]
        elif s.get("target") and b["high"] >= s["target"]:
            how, px = "target", s["target"]
        elif (s.get("exit_on") and str(today) >= str(s["exit_on"])) or (not s.get("exit_on") and _sessions(s["opened"], today) >= s["max_days"]):
            how, px = "time", b["close"]
        if how:
            closed.append(_sell(tw, s, 1.0, px, today, how, True))
            s["status"] = "closed"
    for k in [k for k, s in tw["solo"].items() if s["status"] in ("closed", "expired") and s["placed"] < str(today - dt.timedelta(days=30))]:
        tw["solo"].pop(k)
    prices = {**(st.get("last_prices") or {}), **{t: b["close"] for t, b in bars.items() if b.get("close")}}
    tw["parked"] = free(tw, today) if park_on else 0.0
    mark = {"d": str(today), "twin": value(tw, prices), "careful": round(float(careful_eq), 2)}
    tw["marks"] = [m for m in tw["marks"] if m["d"] != mark["d"]] + [mark]
    tw["marks"] = tw["marks"][-800:]
    return {"closed": [c for c in closed if c], "mark": mark}


def worst_drop(xs):
    peak, worst = None, 0.0
    for x in xs:
        peak = x if peak is None or x > peak else peak
        worst = min(worst, x / peak - 1) if peak else worst
    return round(worst * 100, 1)


def weeks(tw):
    """Per ISO week: each book's return (last mark of the week vs the last mark before it), bad weeks included."""
    out, prev, cur = [], None, None
    base = {"twin": tw["start"], "careful": tw.get("careful_start", tw["start"])}
    for m in tw.get("marks") or []:
        wk = "%d-W%02d" % dt.date.fromisoformat(m["d"]).isocalendar()[:2]
        if cur and cur["week"] != wk:
            out.append(cur)
            base = {"twin": cur["twin_end"], "careful": cur["careful_end"]}
        if not cur or cur["week"] != wk:
            cur = {"week": wk, "from": m["d"], "twin_base": base["twin"], "careful_base": base["careful"]}
        cur.update(to=m["d"], twin_end=m["twin"], careful_end=m["careful"])
        cur["twin_pct"] = round((m["twin"] / cur["twin_base"] - 1) * 100, 2) if cur["twin_base"] else None
        cur["careful_pct"] = round((m["careful"] / cur["careful_base"] - 1) * 100, 2) if cur["careful_base"] else None
    if cur:
        out.append(cur)
    return out


def score(tw):
    """Totals since the start: return, worst drop, weeks each book won, the twin's trades."""
    ms = tw.get("marks") or []
    if not ms:
        return None
    ws = weeks(tw)
    tr = tw.get("trades") or []
    won = [w for w in ws if (w.get("twin_pct") or 0) > (w.get("careful_pct") or 0)]
    return {"since": tw["since"], "days": len(ms),
            "twin_pct": round((ms[-1]["twin"] / tw["start"] - 1) * 100, 2),
            "careful_pct": round((ms[-1]["careful"] / tw.get("careful_start", tw["start"]) - 1) * 100, 2),
            "twin_worst": worst_drop([tw["start"]] + [m["twin"] for m in ms]),
            "careful_worst": worst_drop([tw.get("careful_start", tw["start"])] + [m["careful"] for m in ms]),
            "weeks": len(ws), "twin_won_weeks": len(won), "trades": len(tr), "solo_trades": sum(1 for x in tr if x.get("solo")),
            "twin_pnl": round(sum(x["pnl"] for x in tr), 2), "win_rate": round(100 * sum(1 for x in tr if x["pnl"] > 0) / len(tr)) if tr else None}


def lines(tw):
    """The Saturday report's section."""
    sc = score(tw or {}) if tw else None
    if not sc:
        return ["The twin started its book; its first week is scored next Saturday."]
    out = [f"Since {sc['since']} ({sc['days']} trading days): the aggressive twin {sc['twin_pct']:+.1f}% (worst drop {sc['twin_worst']:.1f}%), "
           f"our careful book {sc['careful_pct']:+.1f}% (worst drop {sc['careful_worst']:.1f}%). The twin beat us in {sc['twin_won_weeks']} "
           f"of {sc['weeks']} week{'s' if sc['weeks'] != 1 else ''}.",
           f"The twin closed {sc['trades']} trades ({sc['solo_trades']} our book didn't take at all), "
           + (f"won {sc['win_rate']}%, ${sc['twin_pnl']:+.2f} in total." if sc["trades"] else "none closed yet.")]
    for w in weeks(tw)[-8:][::-1]:
        out.append(f"{w['week']} ({w['from']} to {w['to']}): twin {w['twin_pct']:+.2f}%, careful {w['careful_pct']:+.2f}%"
                   + (" (bad week for the twin)" if (w["twin_pct"] or 0) < 0 else ""))
    out.append("Who earns real money later: the book with the better return for its worst drop over at least 12 weeks, and only "
               "after the promotion gate passes. Too early to call before then.")
    return out
