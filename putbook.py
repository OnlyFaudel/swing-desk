"""Puts when we expect a drop: a forward paper book (Faudel, Nov 30 2026: "Test the opposite inside our sector: buying puts
on our stocks or URA only when the playbook and the team expect a drop. Paper only, with real prices").

The signal needs both, checked once at 3:40-3:56 PM on trading days:
  playbook  a material headline today (materiality 6+) maps to a playbook card that, for this stock, is not thin (10+ past
            examples) and whose 5-day move after the reaction day had a median of -1.5% or worse and fell 60%+ of the time
  team      at least 2 teammates put a down call on the stock in today's team pool, and more down calls than up calls
  URA       when 3+ of our core stocks have the team's down calls today and at least one of them also has the playbook's
Each signal opens four paper puts, one per variant (each counts as a trial, family puts_on_expected_drops): strike at the
money or about 5% below the price, held 5 or 10 trading days, the nearest expiry at least 14 days out.

Prices are official and free, with a catch: Alpaca's option quotes on the free plan are "indicative" (estimates derived
from the real feed, not the real quotes; the real ones need the $99/month plan). So a put is bought at the quoted ask and
sold at the quoted bid, and each evening the real trades (Alpaca's free OPRA bars, 15 minutes late) around each entry and
exit are read: the book counts whichever price is worse for us. The chains the bot saved since Nov 23 came from Yahoo
(the side-by-side week), so they aren't used. No yfinance anywhere.

One paper contract per trade; results in % of the premium paid. memory/putbook.json.
"""
import datetime as dt
import json
import math
import os
import urllib.parse

ROOT = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(ROOT, "memory", "putbook.json")
FAMILY = "puts_on_expected_drops"
CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
VARIANTS = {"atm_5d": (0.0, 5), "otm5_5d": (0.05, 5), "atm_10d": (0.0, 10), "otm5_10d": (0.05, 10)}
MIN_MATERIALITY = 6
CARD_MIN_N, CARD_MAX_MEDIAN, CARD_MAX_UP = 10, -1.5, 0.40
TEAM_MIN_DOWN = 2
MIN_DTE = 14
MAX_SPREAD = 0.5  # skip a quote whose spread is over half its mid (no real price there)


# ---------------------------------------------------------------- storage
def load():
    try:
        d = json.load(open(PATH))
    except Exception:
        d = {}
    for k in ("open", "closed", "signals"):
        d.setdefault(k, [])
    return d


def save(d):
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    d["updated"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    d["closed"] = d["closed"][-2000:]
    d["signals"] = d["signals"][-500:]
    json.dump(d, open(PATH + ".tmp", "w"), indent=1)
    os.replace(PATH + ".tmp", PATH)


# ---------------------------------------------------------------- official data (Alpaca)
def _alpaca(url):
    import ratekeeper
    k, s = os.environ.get("ALPACA_KEY"), os.environ.get("ALPACA_SECRET")
    if not k or not s:
        raise RuntimeError("no Alpaca keys")
    return json.loads(ratekeeper.fetch(url, {"APCA-API-KEY-ID": k, "APCA-API-SECRET-KEY": s, "Accept": "application/json"}, timeout=30))


def _trading_base():
    return "https://paper-api.alpaca.markets" if os.environ.get("ALPACA_PAPER", "true").lower() != "false" else "https://api.alpaca.markets"


def spot(t):
    d = _alpaca("https://data.alpaca.markets/v2/stocks/snapshots?" + urllib.parse.urlencode({"symbols": t, "feed": "iex"}))
    s = (d or {}).get(t) or {}
    p = ((s.get("latestTrade") or {}).get("p")) or ((s.get("minuteBar") or {}).get("c"))
    return float(p) if p else None


def puts(t, today):
    """Active put contracts expiring 14-75 days out: [{symbol, strike, expiry}]."""
    q = {"underlying_symbols": t, "type": "put", "status": "active", "limit": 1000,
         "expiration_date_gte": str(today + dt.timedelta(days=MIN_DTE)), "expiration_date_lte": str(today + dt.timedelta(days=75))}
    out, tok = [], None
    while True:
        if tok:
            q["page_token"] = tok
        d = _alpaca(f"{_trading_base()}/v2/options/contracts?" + urllib.parse.urlencode(q))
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
    """{symbol: {bid, ask, iv, at}} from Alpaca's option snapshots (free 'indicative' feed)."""
    out = {}
    for i in range(0, len(symbols), 100):
        d = _alpaca("https://data.alpaca.markets/v1beta1/options/snapshots?"
                    + urllib.parse.urlencode({"symbols": ",".join(symbols[i:i + 100]), "feed": "indicative"}))
        for sym, s in (d.get("snapshots") or {}).items():
            q = s.get("latestQuote") or {}
            out[sym] = {"bid": float(q.get("bp") or 0), "ask": float(q.get("ap") or 0), "at": q.get("t"),
                        "iv": s.get("impliedVolatility")}
    return out


def trades(symbol, start, end):
    """The real trades (OPRA 1-minute bars, free 15+ minutes later) in a window: (volume-weighted price, contracts)."""
    q = {"symbols": symbol, "timeframe": "1Min", "start": start.isoformat(), "end": end.isoformat(), "limit": 1000}
    d = _alpaca("https://data.alpaca.markets/v1beta1/options/bars?" + urllib.parse.urlencode(q))
    bars = (d.get("bars") or {}).get(symbol) or []
    vol = sum(float(b.get("v") or 0) for b in bars)
    if not vol:
        return None, 0
    return sum(float(b.get("vw") or b.get("c") or 0) * float(b.get("v") or 0) for b in bars) / vol, int(vol)


# ---------------------------------------------------------------- the signal
def _cards():
    try:
        return (json.load(open(os.path.join(ROOT, "memory", "playbook_cards.json"))).get("cards")) or {}
    except Exception:
        return {}


def _today_news(st, t, today):
    out = []
    for f in st.get("news_feed") or []:
        if f.get("ticker") != t or (f.get("materiality") or 0) < MIN_MATERIALITY:
            continue
        try:
            from zoneinfo import ZoneInfo
            d = dt.datetime.fromtimestamp(float(f.get("ts") or 0), ZoneInfo("America/New_York")).date()
        except Exception:
            continue
        if d == today:
            out.append(f)
    return out


def playbook_drop(st, t, today, cards=None):
    """[(card id, n, median 5-day move, up share)] for today's material headlines whose card expects a drop for t."""
    import playbook
    cards = cards if cards is not None else _cards()
    hits = []
    for f in _today_news(st, t, today):
        for cid in playbook.classify(f.get("title") or "", f.get("event_type") or f.get("type")):
            s = ((cards.get(cid) or {}).get("stocks") or {}).get(t) or {}
            r5 = (s.get("moves") or {}).get("r5") or {}
            if (not s.get("thin") and (r5.get("n") or 0) >= CARD_MIN_N and r5.get("median") is not None
                    and r5["median"] <= CARD_MAX_MEDIAN and (r5.get("up_share") if r5.get("up_share") is not None else 1) <= CARD_MAX_UP):
                hit = (cid, r5["n"], r5["median"], r5["up_share"])
                if hit not in hits:
                    hits.append(hit)
    return hits


def team_drop(st, t, today):
    """(down roles, up roles) in today's team pool for t; a drop call needs 2+ down and more down than up."""
    p = ((st.get("team_pools") or {}).get(str(today)) or {}).get("ideas", {}).get(t) or {}
    down = sorted({x.get("role") for x in p.get("down") or [] if x.get("role")})
    up = sorted({x.get("role") for x in p.get("up") or [] if x.get("role")})
    return down, up


def signals(st, today, cards=None):
    cards = cards if cards is not None else _cards()
    out, team_core, pb_core = [], [], []
    for t in CORE:
        down, up = team_drop(st, t, today)
        team = len(down) >= TEAM_MIN_DOWN and len(down) > len(up)
        pb = playbook_drop(st, t, today, cards)
        if team:
            team_core.append(t)
        if pb:
            pb_core.append(t)
        if team and pb:
            out.append({"ticker": t, "cards": pb, "down": down, "up": up})
    if len(team_core) >= 3 and set(team_core) & set(pb_core):
        out.append({"ticker": "URA", "cards": [c for t in pb_core for c in playbook_drop(st, t, today, cards)][:4],
                    "down": team_core, "up": [], "why": "3+ core stocks with the team's down calls"})
    return out


# ---------------------------------------------------------------- the book
def _choose(contracts, price, below):
    if not contracts or not price:
        return None
    first = min(c["expiry"] for c in contracts)
    near = [c for c in contracts if c["expiry"] == first]
    target = price * (1 - below)
    return min(near, key=lambda c: (abs(c["strike"] - target), -c["strike"]))


def _add_trading_days(day, n):
    import market
    d = day
    while n > 0:
        d += dt.timedelta(days=1)
        if d.weekday() < 5 and not market.is_holiday(d):
            n -= 1
    return d


def open_puts(d, sig, today, now, post=None):
    t = sig["ticker"]
    price = spot(t)
    cons = puts(t, today)
    picks = {v: _choose(cons, price, below) for v, (below, _) in VARIANTS.items()}
    syms = sorted({p["symbol"] for p in picks.values() if p})
    qs = quotes(syms) if syms else {}
    opened = []
    for v, c in picks.items():
        q = qs.get(c["symbol"]) if c else None
        if not c or not q or q["ask"] <= 0 or q["bid"] < 0:
            d["signals"].append({"date": str(today), "ticker": t, "variant": v, "skipped": "no quote"})
            continue
        mid = (q["ask"] + q["bid"]) / 2
        if mid <= 0 or (q["ask"] - q["bid"]) / mid > MAX_SPREAD:
            d["signals"].append({"date": str(today), "ticker": t, "variant": v, "skipped": f"spread {q['bid']}/{q['ask']}"})
            continue
        hold = VARIANTS[v][1]
        pos = {"id": f"{today}-{t}-{v}", "date": str(today), "at": now.strftime("%H:%M"), "ticker": t, "variant": v,
               "contract": c["symbol"], "strike": c["strike"], "expiry": c["expiry"], "spot": price, "ask": q["ask"],
               "bid": q["bid"], "iv": q.get("iv"), "exit_on": str(min(_add_trading_days(today, hold),
                                                                      dt.date.fromisoformat(c["expiry"]) - dt.timedelta(days=2))),
               "why": {"cards": sig.get("cards"), "down": sig.get("down"), "up": sig.get("up")}}
        d["open"].append(pos)
        opened.append(pos)
    if opened and post:
        c0 = (sig.get("cards") or [("?", 0, 0, 0)])[0]
        post(f"Paper puts on {t}: the playbook ({c0[0]}: 5 days after, median {c0[2]:+.1f}%, rose only {c0[3]:.0%} of {c0[1]} "
             f"times) and the team ({len(sig.get('down') or [])} down calls) both expect a drop. Bought "
             + ", ".join(f"{p['variant']} {p['expiry']} ${p['strike']:g} at ${p['ask']:.2f}" for p in opened)
             + ". Paper only; Alpaca's free quotes, checked tonight against real trades.", [t])
    return opened


def close_due(d, today, now, post=None):
    due = [p for p in d["open"] if p["exit_on"] <= str(today)]
    if not due:
        return []
    qs = quotes(sorted({p["contract"] for p in due}))
    done = []
    for p in due:
        q = qs.get(p["contract"])
        bid = q["bid"] if q else 0.0  # no quote on the last day: count it as worthless (the worse case)
        p.update(closed=str(today), closed_at=now.strftime("%H:%M"), exit_bid=bid, exit_ask=q["ask"] if q else None,
                 ret=round(bid / p["ask"] - 1, 4) if p["ask"] else None)
        d["open"].remove(p)
        d["closed"].append(p)
        done.append(p)
    if done and post:
        post("Paper puts closed: " + ", ".join(f"{p['ticker']} {p['variant']} ${p['ask']:.2f} -> ${p['exit_bid']:.2f} "
                                                f"({p['ret'] * 100:+.0f}%)" for p in done if p.get("ret") is not None)
             + ". Real-trade check tonight.", sorted({p["ticker"] for p in done}))
    return done


def crosscheck(d, today):
    """The real trades around each of today's entries and exits; the worse price of the two counts."""
    import zoneinfo
    et = zoneinfo.ZoneInfo("America/New_York")
    n = 0
    for p in d["open"] + d["closed"]:
        for leg, day, at, quoted in (("entry", p["date"], p["at"], p["ask"]), ("exit", p.get("closed"), p.get("closed_at"), p.get("exit_bid"))):
            if not day or day != str(today) or p.get(f"{leg}_real_checked"):
                continue
            t0 = dt.datetime.combine(dt.date.fromisoformat(day), dt.datetime.strptime(at, "%H:%M").time(), et)
            try:
                vw, vol = trades(p["contract"], t0 - dt.timedelta(minutes=20), t0 + dt.timedelta(minutes=20))
            except Exception as e:
                p[f"{leg}_real_error"] = str(e)[:120]
                continue
            p[f"{leg}_real_checked"] = True
            p[f"{leg}_real"] = {"vwap": round(vw, 4) if vw else None, "contracts": vol}
            if leg == "entry":
                p["entry_counted"] = max(quoted, vw) if vw else quoted
            elif quoted is not None:
                p["exit_counted"] = min(quoted, vw) if vw else quoted
            n += 1
    for p in d["closed"]:
        if p.get("exit_counted") is not None or p.get("exit_real_checked"):
            e = p.get("entry_counted") or p["ask"]
            x = p.get("exit_counted") if p.get("exit_counted") is not None else p.get("exit_bid")
            if e and x is not None:
                p["ret_counted"] = round(x / e - 1, 4)
    return n


def stats(d=None):
    """Per variant: trades, average and median return (worse-price basis), win share, t on days, the luck bar."""
    import trialbox
    d = d or load()
    out = {}
    bar = trialbox.bar(FAMILY)
    for v in VARIANTS:
        rows = [p for p in d["closed"] if p["variant"] == v and (p.get("ret_counted") if p.get("ret_counted") is not None else p.get("ret")) is not None]
        by_day = {}
        for p in rows:
            by_day.setdefault(p["date"], []).append(p.get("ret_counted") if p.get("ret_counted") is not None else p["ret"])
        days = [sum(x) / len(x) for x in by_day.values()]
        rets = sorted(x for xs in by_day.values() for x in xs)
        n = len(days)
        avg = sum(days) / n if n else None
        sd = math.sqrt(sum((x - avg) ** 2 for x in days) / (n - 1)) if n > 1 else None
        tstat = avg / (sd / math.sqrt(n)) if n > 1 and sd else None
        out[v] = {"trades": len(rows), "days": n, "avg_pct": round(avg * 100, 1) if avg is not None else None,
                  "median_pct": round(rets[len(rets) // 2] * 100, 1) if rets else None,
                  "win_share": round(sum(1 for x in rets if x > 0) / len(rets), 2) if rets else None,
                  "t": round(tstat, 2) if tstat is not None else None, "bar": bar,
                  "verdict": ("too few trades yet (30 needed)" if len(rows) < 30 else
                              ("clears the luck bar" if tstat is not None and tstat >= bar and avg > 0 else "does not clear the luck bar"))}
    return out


def tick(st, today, now, post=None):
    """Called every cycle. 3:40-3:56 PM on trading days: close what's due, then open on today's signals; after 4:30 PM:
    the real-trade check. Registers its four variants in the trial ledger once."""
    import market
    if not st["flags"].get("putbook_registered"):
        try:
            import trialbox
            trialbox.add(FAMILY, 0, f"forward paper book from {today}: puts on our stocks or URA when the playbook and the team "
                                    "expect a drop; 4 variants (ATM or 5% below, 5 or 10 days); Alpaca's free quotes, worse of quote "
                                    "and real trades counts", "putbook.py", set_total=len(VARIANTS))
            st["flags"]["putbook_registered"] = str(today)
        except Exception as e:
            print("putbook ledger", e)
    trading = now.weekday() < 5 and not market.is_holiday(today)
    if not trading:
        return None
    clock = market.cclock(now)
    out = None
    if dt.time(15, 40) <= clock <= dt.time(15, 56) and not st["flags"].get(f"putbook:{today}"):
        st["flags"][f"putbook:{today}"] = True
        d = load()
        closed = close_due(d, today, now, post)
        sigs = signals(st, today)
        held = {p["ticker"] for p in d["open"]}
        opened = []
        for s in sigs:
            if s["ticker"] in held:  # one set of puts per stock at a time
                d["signals"].append({"date": str(today), "ticker": s["ticker"], "skipped": "already holding its puts"})
                continue
            try:
                opened += open_puts(d, s, today, now, post)
            except Exception as e:
                d["signals"].append({"date": str(today), "ticker": s["ticker"], "skipped": f"error {str(e)[:100]}"})
        d["signals"] += [{"date": str(today), "ticker": s["ticker"], "cards": s.get("cards"), "down": s.get("down")} for s in sigs]
        d["stats"] = stats(d)
        save(d)
        out = {"signals": len(sigs), "opened": len(opened), "closed": len(closed)}
    if now.time() >= dt.time(16, 30) and not st["flags"].get(f"putbook_check:{today}"):
        st["flags"][f"putbook_check:{today}"] = True
        d = load()
        if any(p.get("date") == str(today) or p.get("closed") == str(today) for p in d["open"] + d["closed"]):
            crosscheck(d, today)
            d["stats"] = stats(d)
            save(d)
    if out is not None or "putbook_view" not in st or now.minute % 30 == 0:
        d = load()
        st["putbook_view"] = {"open": len(d["open"]), "closed": len(d["closed"]), "stats": d.get("stats") or {}}
    return out
