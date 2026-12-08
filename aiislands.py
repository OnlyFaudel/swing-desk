"""The Galápagos' five AI islands (phase 3, built Dec 2 2026 and running in shadow from the start): one AI trader each
for news, macro, bottom-fishing, options and jackpots, and momentum.

Each decides 4 times a trading day on the fast model (config galapagos.ai_schedule), reading a read-only copy of the main
book (galapagos.main_book_view; the bottom-fisher and momentum islands are blind to the team's opinions), its own book,
today's prices the bot already has (islands never fetch prices) and our own data first (the data-first gate in
agents.Desk.ask; a web look-up only for a fact our data lacks, logged as a data gap). On Saturdays it reviews its week
on the smart model. It names itself after its first 10 trades, from what it actually did (galapagos naming rules, fixed
for life; Faudel, Dec 3: the old first-call instruction carried an example name, and all five islands took it).

Money: its own share of the islands' $10 a month ($2 each, config galapagos.ai_share_usd): an island that used its
share goes quiet until the 1st, and never touches the team's budget (roles starting "island" are counted apart).
Shadow until the AI islands' gate opens (phase 2 ran cleanly): its decisions fill in its own book at the bot's price plus
half the spread, nothing goes to Alpaca. Live: market orders on the lab's paper account (labbroker.py), fills applied
each evening. Every buy is also a signal for the Kraken, which decides on it at once (shadow until its own gate).
AI islands are judged from their first live day only (the AI may know how past years turned out).
The hand-over (Dec 6 2026): a position bought on paper before the gate opened stays on paper to its exit; only a
position whose buy came back as a fill ("real") is sold at the broker, never more than the account holds, one sell
order a day, and a stock ordered today isn't ordered again before the evening's fills are in the book.
"""
import datetime as dt
import json
import os

import islands
import pricepublic

ROOT = os.path.dirname(os.path.abspath(__file__))
STYLES = {
    "news": "You trade the day's news on our sector: what just happened and how the stock hasn't priced it yet. Read the "
            "vault and the feed first.",
    "macro": "You trade our stocks off rates, the dollar, power prices, gas and oil, and the economy's calendar.",
    "bottom_fisher": "You buy hard drops in solid companies: forced selling, panics, over-reactions. Never a falling "
                     "company with a broken story.",
    "options_jackpot": "You look for big, checkable moves the market isn't pricing: dated catalysts, licensing dates, "
                       "contracts. Small bets, a fixed maximum loss (you buy shares here; your size is your maximum loss).",
    "momentum": "You ride stocks already moving on heavy volume and cut what stops moving.",
}
MAX_HOLD = 15  # sessions; anything older is sold at the next decision
NAME_AFTER = 10  # trades before an island names itself, from what it did (Faudel, Dec 3: after-reset item 12.5)
NAME_TRIES = 3  # a name another island already holds is refused twice; the third time it gets a numeral


def trades_made(book):
    return len(book.get("trades") or []) + len(book.get("pos") or {})


def _trade_view(book, day):
    """What the island actually did, for naming itself: its last trades (no prices: percentages, sessions held, its own reasons)."""
    out = []
    for tr in (book.get("trades") or [])[-15:]:
        out.append({"t": tr.get("t"), "sessions_held": max(0, len(_sessions(tr.get("in"), tr.get("out"))) - 1),
                    "ret_pct": tr.get("ret_pct"), "why_in": tr.get("why_in"), "why_out": tr.get("why_out")})
    for t, pos in (book.get("pos") or {}).items():
        out.append({"t": t, "still_held": True, "sessions_held": max(0, len(_sessions(pos.get("opened"), day)) - 1), "why_in": pos.get("why")})
    return out


def drop_early_name(r):
    """A name given at the first call, before the island had traded (the Dec 2 rule), is dropped once: the island names
    itself again from what it did. The record keeps the old name in "was"."""
    if r.get("kind", "ai") == "ai" and r.get("name") and "named_after" not in r:
        r["was"] = r["name"]
        r["name"] = r["nick"] = r["family"] = None
        return True
    return False


def _names_taken(reg, sid):
    return sorted({str(x["nick"]).strip() for k, x in (reg.get("species") or {}).items() if k != sid and x.get("nick")})


def role(key):
    return f"island_{key}"


def spent_this_month(st, key):
    sp = st.get("spend") or {}
    month = dt.date.today().strftime("%Y-%m")
    return float((((sp.get("month_by_role") or {}).get(month) or {}).get(role(key)) or [0])[0])


def load_books():
    return islands.load("ai_books.json", {"books": {}})


def _prices_for(universe, prices):
    return {t: round(float(prices[t]), 2) for t in universe if prices.get(t)}


def _book_view(book, prices):
    pos = []
    for t, p in (book.get("pos") or {}).items():
        px = prices.get(t)
        pos.append({"ticker": t, "since": p["opened"], "cost_usd": round(p["cost"], 2),
                    "now_pct": round((p["qty"] * px / p["cost"] - 1) * 100, 2) if px else None, "why": p.get("why", "")})
    return {"cash_usd": round(book["cash"], 2), "positions": pos,
            "last_trades": [{k: t.get(k) for k in ("t", "in", "out", "ret_pct", "why_in", "why_out")} for t in (book.get("trades") or [])[-8:]]}


def _schedule(cfg):
    return [dt.time(*map(int, x.split(":"))) for x in (islands.cfg_lab(cfg).get("ai_schedule") or ["10:05", "11:35", "13:35", "15:20"])]


def tick(st, desk, now, prices, cfg, open_now, post=None, broker=None):
    """Called every loop in market hours. Each island decides at its scheduled times (once per slot per day)."""
    if not open_now or desk is None:
        return []
    reg = islands.load("registry.json", {"species": {}})
    slots = [s for s in _schedule(cfg) if now.time() >= s]
    if not slots:
        return []
    slot = f"{now.date()} {slots[-1].strftime('%H:%M')}"
    gp = st.setdefault("galapagos", {})
    done = gp.setdefault("ai_slots", {})
    live = islands.is_open(st, "ai")
    universe = sorted({*cfg.get("tickers", []), *((cfg.get("panic_rebound") or {}).get("related_universe") or [])})
    px = _prices_for(universe, prices)
    if not px:
        return []
    bk = load_books()
    out = []
    share = float(islands.cfg_lab(cfg).get("ai_share_usd", 2.0))
    for sid, r in (reg.get("species") or {}).items():
        if r.get("kind") != "ai":
            continue
        drop_early_name(r)
        if r.get("status") == "benched" or done.get(sid) == slot:
            continue
        key = r.get("style") or sid[2:]
        done[sid] = slot
        if spent_this_month(st, key) >= share:
            out.append({"island": sid, "skipped": f"used its ${share:.2f} share this month"})
            continue
        book = bk["books"].setdefault(sid, islands.new_book(float(islands.cfg_lab(cfg).get("slice_usd", 5000)), now.date()))
        try:
            res = decide(st, desk, sid, r, key, book, px, now, cfg, reg, live, broker)
            out.append(res)
        except Exception as e:
            out.append({"island": sid, "error": islands.err(e)})
        islands.mark(book, {}, now.date())
    gp["ai_last"] = {"slot": slot, "results": out[-10:], "mode": "live" if live else "shadow"}
    islands.save("ai_books.json", bk)
    islands.save("registry.json", reg)
    return out


def decide(st, desk, sid, r, key, book, px, now, cfg, reg, live, broker=None):
    import galapagos as G
    blind = G.is_blind(key, cfg)
    # A name given at the first call, before the island had traded (the Dec 2 rule), is dropped: it names itself again
    # from what it did. The record keeps the old one in "was".
    drop_early_name(r)
    made = trades_made(book)
    naming = not r.get("name") and made >= NAME_AFTER
    taken = _names_taken(reg, sid) if naming else []
    name_ask = "" if not naming else (
        f' You have now made {made} trades (your_trades). Name yourself in "nick": 1-3 plain words for how you actually '
        "traded, judged from those trades and not from your instructions. No ticker or company name, and different from "
        "every name in names_taken. It is fixed for life.")
    system = (f"You are an AI island in the Galápagos, the bot's paper-trading lab: a separate paper book of "
              f"${book['start']:,.0f}, apart from the main book. {STYLES.get(key, '')} Trade only stocks in prices_now, "
              "long only, no borrowing. Each buy: the ticker, how much of your book (usd_pct, at most 25), why in one "
              "sentence, and how many sessions you plan to hold (1-15). Sell what no longer fits. Doing nothing is fine "
              "when nothing is clearly worth it. You never see or change the main book's orders." + name_ask +
              ' Answer JSON: {' + ('"nick":"",' if naming else "") + '"buys":[{"t":"","usd_pct":10,"why":"","hold":5}],"sells":[{"t":"","why":""}],"say":""}')
    pack = {"main_book": G.main_book_view(st, blind=blind, now=now), "your_book": _book_view(book, px), "prices_now": px,
            "your_style": key, "time": now.strftime("%Y-%m-%d %H:%M"), "your_lessons": book.get("lessons")}
    if naming:
        pack["your_trades"], pack["names_taken"] = _trade_view(book, str(now.date())), taken
    first_today = not (book.get("web_day") == str(now.date()))
    web = 1 if (key == "news" and first_today) or (first_today and now.weekday() == 0) else 0
    o = desk.ask(role(key), "fast", system, pack, web_search=web, max_tokens=700, post=False) or {}
    if web:
        book["web_day"] = str(now.date())
    if naming and o.get("nick") and G.nickname_ok(o["nick"], cfg):
        nick = " ".join(str(o["nick"]).split())
        r["name_tries"] = int(r.get("name_tries") or 0) + 1
        same = next((x for x in taken if x.lower() == nick.lower()), None)
        if same and r["name_tries"] >= NAME_TRIES:
            nick = same  # the third time it insists on a taken name it gets that name with a numeral
        if not same or r["name_tries"] >= NAME_TRIES:
            sp = reg.get("species") or {}
            parents = [x for x in (r.get("parents") or []) if (sp.get(x) or {}).get("nick")]  # "of" its parent, once the parent has a name
            r["name"] = islands._name(reg, nick, parents, ["ai_lab"])
            r["nick"] = nick
            r["family"] = (sp[parents[0]].get("family") if parents else None) or nick
            r["named_after"] = made
    res = {"island": sid, "buys": 0, "sells": 0, "mode": "live" if live else "shadow",
           "say": pricepublic.strip_prices(str(o.get("say") or "")[:200])}  # no prices in the islands' words (Dec 3)
    day = str(now.date())
    sells = {str(s.get("t")).upper(): pricepublic.strip_prices(str(s.get("why") or "")[:160])
             for s in o.get("sells") or [] if isinstance(s, dict)}
    for t, p in list(book["pos"].items()):  # its own sells, and anything held past its plan
        held = len([d for d in _sessions(p["opened"], day)]) - 1
        if held >= int(p.get("hold") or MAX_HOLD) and t not in sells:
            sells[t] = f"held {held} sessions (its plan was {p.get('hold')})"
    for t, why in sells.items():
        if t in book["pos"] and px.get(t):
            hs = islands.half_spread_pct(t, cfg)
            p = book["pos"][t]
            if live and broker is not None and p.get("real"):  # shares the lab account really holds
                if p.get("sell_sent") == day:
                    continue  # one sell order a day: its fill reaches the book in the evening
                try:
                    broker.sell_held(t, p["qty"], sid)  # never more than the account holds (no accidental short)
                    p["exit_why"], p["sell_sent"] = why, day
                    res["sells"] += 1
                except Exception as e:
                    res.setdefault("errors", []).append(f"sell {t}: {type(e).__name__}")
                continue
            # a paper position (all of them in shadow; live, the ones bought before the AI gate opened) leaves on paper
            if islands.sell(book, t, p["qty"] * px[t], day, hs, cfg, why):
                res["sells"] += 1
    signals = []
    for b in (o.get("buys") or [])[:3]:
        if not isinstance(b, dict):
            continue
        t = str(b.get("t") or "").upper()
        if t not in px or t in book["pos"]:
            continue
        try:
            pct = max(1.0, min(25.0, float(b.get("usd_pct") or 10)))
            hold = max(1, min(MAX_HOLD, int(b.get("hold") or 5)))
        except (TypeError, ValueError):
            continue
        usd = islands.equity(book) * pct / 100
        why = pricepublic.strip_prices(str(b.get("why") or "")[:200])
        sig_id = f"{sid}:{t}:{now.strftime('%Y-%m-%d %H:%M')}"
        if live and broker is not None:
            if any(x.get("t") == t and x.get("day") == day for x in book.get("sent") or []):
                continue  # already ordered today: the fill reaches the book in the evening, so it isn't bought twice
            try:
                o_ = broker.market_buy(t, usd, sid)
                book.setdefault("sent", []).append({"t": t, "usd": round(usd, 2), "why": why, "hold": hold, "signal": sig_id,
                                                    "client_id": o_.get("client_id"), "day": day})
                book["sent"] = book["sent"][-200:]
                res["buys"] += 1
            except Exception as e:
                res.setdefault("errors", []).append(f"buy {t}: {type(e).__name__}")
                continue
        else:
            p = islands.buy(book, t, usd, px[t], day, islands.half_spread_pct(t, cfg),
                            {"why": why, "hold": hold, "signal": sig_id})
            if not p:
                continue
            p["val"], p["last"] = round(p["qty"] * px[t], 4), day
            res["buys"] += 1
        signals.append({"id": sig_id, "island": sid, "t": t, "day": day, "horizon": hold, "kind": "ai", "why": why})
    if signals:
        islands.append_jsonl("ai_signals.jsonl", signals)
        try:
            import kraken
            n_live = live_signals(sid)
            for s in signals:
                kraken.decide_ai(st, s, cfg, n_live)
        except Exception as e:
            res.setdefault("errors", []).append(f"kraken: {type(e).__name__}")
    for t, p in book["pos"].items():  # marks at the bot's latest prices
        if px.get(t):
            p["val"], p["last"] = round(p["qty"] * px[t], 4), day
    return res


def _sessions(a, b):
    """Trading sessions from a to b inclusive (weekdays; holidays are rare enough not to matter for a hold count)."""
    import numpy as np
    try:
        n = int(np.busday_count(a, b)) + 1
    except Exception:
        n = 1
    return range(max(1, n))


def live_signals(sid):
    """Signals an AI island made since its first live day (only those count for the Kraken and graduation)."""
    first = (islands.load("ai_books.json", {}).get("live_since") or {}).get(sid)
    if not first:
        return 0
    return sum(1 for s in islands.read_jsonl("ai_signals.jsonl") if s["island"] == sid and s["day"] >= first)


def weekly_review(st, desk, now, cfg):
    """Saturdays: each AI island reviews its week on the smart model; the lessons go into its next week's decisions."""
    if now.weekday() != 5 or now.hour < 10 or desk is None:
        return []
    gp = st.setdefault("galapagos", {})
    if gp.get("ai_review") == str(now.date()):
        return []
    gp["ai_review"] = str(now.date())
    bk = load_books()
    reg = islands.load("registry.json", {"species": {}})
    out = []
    for sid, r in (reg.get("species") or {}).items():
        if r.get("kind") != "ai" or sid not in bk["books"]:
            continue
        key = r.get("style") or sid[2:]
        if spent_this_month(st, key) >= float(islands.cfg_lab(cfg).get("ai_share_usd", 2.0)):
            continue
        book = bk["books"][sid]
        try:
            o = desk.ask(role(key), "smart", f"You are {islands.label(r)}, an AI island. Review your week's trades: what worked, "
                         "what didn't, and one change for next week. JSON: {\"lessons\":\"\",\"change\":\"\"}",
                         {"your_book": _book_view(book, {}), "trades": (book.get("trades") or [])[-20:]}, max_tokens=600, post=False) or {}
            book["lessons"] = {"week": str(now.date()), "lessons": str(o.get("lessons") or "")[:400], "change": str(o.get("change") or "")[:200]}
            out.append(sid)
        except Exception as e:
            out.append(f"{sid}: {type(e).__name__}")
    islands.save("ai_books.json", bk)
    return out
