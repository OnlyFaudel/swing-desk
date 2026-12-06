"""Radar: the news net that grows itself.

Faudel, Nov 29 2026: "we should be catching every kind of data ... I shouldn't have to come here and do research for us to
get more data; I need this to grow and evolve." Built after the bot missed the Texas data-center moratorium story that cut
VST about 16% in November, because its only Vistra search was "Vistra nuclear".

1. Blind spots (free, every weekday evening): a big move in one of our stocks, or several at once, that nothing in our news
   explained.
2. Radar Scout (AI + 3 web searches, about 4 cents each, at most 3 a day): finds the cause on the web and proposes new
   searches and keywords. The bot starts watching them at once (a "trial"), and the team hears what was missed and why;
   the Portfolio Manager decides if it's worth a watch or a research question.
3. Darwin for searches (free): every learned search keeps a record (headlines caught, how many the News Scout rated
   material). After 21 days a trial search with 2+ material headlines is kept and one with none is retired; a kept search
   with nothing material for 60 days is retired too.
4. News calls scored (free): every headline the News Scout rated material (7+) with a direction is checked 3 sessions later
   against the S&P. The record (overall, by kind of news and by source) goes back to the News Scout in its prompt and into
   a weekly post, so the team sees how good its news reading is.
5. Web sweep (AI + 3 web searches, about 4 cents each): once an hour in market hours, a web search for anything big on our
   stocks and their drivers that the feeds missed. Off until there is credit for it (config radar.web_sweep.enabled).
6. Live (Nov 29, Faudel: "When one of our stocks moves and nothing explains it, the Radar Scout looks it up right away, any
   time prices are moving"): around the clock on trading days, pre-market, in the session, after hours and overnight
   (8 PM-4 AM ET, Blue Ocean ATS, prices from Alpaca's free overnight feed), a big move against the S&P since the last
   close that nothing in our news explains after 5 minutes (15 overnight) is looked up at once: 3 a day normally, up to
   10 on a busy day when the radar's monthly budget can spare it (ledger.allowance), never more.
7. Speed: every important headline (6+) records how long it took from publication to reaching the team (st
   ["news_latency"]); the Radar Scout dates the causes it finds, so a blind spot's delay is measured too. latency()
   summarises it by source for the weekly post and the page.

State: st["news_radar"] = {topics, spots, calls, record, inbox, backfilled} (st["radar"] is the older options radar). Searches live in the state (not config.json), so
the bot can grow them without anyone editing files.
"""
import datetime as dt, hashlib, re, time
from zoneinfo import ZoneInfo

import feed

NY = ZoneInfo("America/New_York")
NAMES = {"CCJ": "Cameco", "NXE": "NexGen Energy", "UEC": "Uranium Energy Corp", "DNN": "Denison Mines", "UUUU": "Energy Fuels",
         "LEU": "Centrus Energy", "BWXT": "BWX Technologies", "CEG": "Constellation Energy", "VST": "Vistra", "TLN": "Talen Energy",
         "OKLO": "Oklo", "SMR": "NuScale Power", "NNE": "Nano Nuclear Energy", "LTBR": "Lightbridge", "ASPI": "ASP Isotopes"}
# a learned keyword must be specific: these alone would route half the internet to our stocks
TOO_BROAD = {"stock", "stocks", "shares", "nuclear", "uranium", "power", "energy", "market", "markets", "data center", "data centers",
             "texas", "ai", "electricity", "utility", "utilities", "grid", "reactor", "reactors", "price", "prices", "deal", "deals",
             "report", "earnings", "analyst", "news", "company", "government", "policy", "election", "fund", "funds"}


def _r(st):
    r = st.setdefault("news_radar", {})
    for k, v in (("topics", {}), ("spots", []), ("calls", []), ("record", {}), ("inbox", [])):
        r.setdefault(k, v)
    return r


HANDED = "handed over by the misses review"


def hand_over(st, ticker, day, move_pct, vs_spy_pct):
    """The misses review found a surprise (2x the stock's usual move, nobody saw it coming) that the radar never looked at
    because it was under the radar's own bar. It goes in the blind-spot log as a waiting spot; the next evening sweep looks it
    up once (daily(), inside the daily cap). Returns True when it was added (False: the radar already has that day and stock)."""
    r = _r(st)
    if any(str(x.get("date")) == str(day) and ticker in (x.get("tickers") or [x.get("ticker")]) for x in r["spots"]):
        return False
    r["spots"].append({"ticker": ticker, "date": str(day), "move_pct": round(float(move_pct), 1), "vs_spy_pct": round(float(vs_spy_pct), 1),
                       "status": HANDED})
    return True


def _all_topics(r):
    return [x for lst in r["topics"].values() for x in lst]


# ---------------------------------------------------------------- 1. the live net: learned searches join the news config
def merge(cfg, st):
    """The news config plus the searches the radar learned (trial and kept). Copies, never edits the global config."""
    learned = [x for x in _all_topics(_r(st)) if x.get("status") not in ("retired", "bench")]
    if not learned:
        return cfg
    ns = dict(cfg.get("news_sources") or {})
    topics = {k: list(v) for k, v in (ns.get("topics") or {}).items()}
    kws = {k: list(v) for k, v in (ns.get("keywords") or {}).items()}
    for x in learned:
        tk = [t for t in (x.get("tickers") or []) if t in cfg.get("tickers", [])]
        if not tk:
            continue
        if x["q"] not in topics.setdefault(tk[0], []):
            topics[tk[0]].append(x["q"])
        for t in tk:
            for k in x.get("keywords") or []:
                if k not in kws.setdefault(t, []):
                    kws[t].append(k)
    ns["topics"], ns["keywords"] = topics, kws
    return dict(cfg, news_sources=ns)


def credit(st, fresh, scored, today):
    """After the News Scout scored a batch: credit each learned search with what it caught, and keep every material call
    (7+, up or down) so it can be checked 3 sessions later."""
    r = _r(st)
    by_q = {x["q"]: x for x in _all_topics(r)}
    for it in fresh:
        s = scored.get(it.get("id"), {}) or {}
        src = str(it.get("source", ""))
        mat = s.get("materiality") or 0
        x = by_q.get(src[len("Google News: "):]) if src.startswith("Google News: ") else None
        if x:
            x["hits"] = x.get("hits", 0) + 1
            x["last_hit"] = str(today)
            if mat >= 7:
                x["material"] = x.get("material", 0) + 1
                x["last_material"] = str(today)
                x.setdefault("examples", []).append(str(it.get("title", ""))[:120])
                del x["examples"][:-3]
        if mat >= 7 and s.get("direction") in ("up", "down"):
            r["calls"].append({"ticker": it.get("ticker"), "ts": it.get("ts") or time.time(), "title": str(it.get("title", ""))[:160],
                               "source": ("learned: " if x else "") + src[:60], "direction": s["direction"], "materiality": mat,
                               "event_type": s.get("event_type") or "other", "result": None})
    del r["calls"][:-600]


def take_inbox(st):
    """Web-sweep finds waiting for the news pipeline (they get scored like any other headline)."""
    r = _r(st)
    out, r["inbox"] = r["inbox"], []
    return out


# ---------------------------------------------------------------- 4. how good is our news reading?
def _close_on(series, day):
    s = series[[i.date() <= day for i in series.index]]
    return float(s.iloc[-1]) if len(s) else None


def score(st, data, today):
    r = _r(st)
    spy = data.get("SPY")
    if spy is None:
        return
    sc = spy["Close"].dropna()
    for c in r["calls"]:
        if c.get("result") is not None or c.get("ticker") not in data:
            continue
        cl = data[c["ticker"]]["Close"].dropna()
        idx = [i.date() for i in cl.index]
        when = dt.datetime.fromtimestamp(float(c["ts"]), NY)
        cutoff = when.date() if when.time() >= dt.time(16, 0) else when.date() - dt.timedelta(days=1)
        base = max((i for i, d in enumerate(idx) if d <= cutoff), default=None)  # the last close BEFORE the news
        if base is None or base + 3 >= len(idx):
            continue
        sb, se = _close_on(sc, idx[base]), _close_on(sc, idx[base + 3])
        if not sb or not se:
            continue
        ex = (float(cl.iloc[base + 3]) / float(cl.iloc[base]) - 1 - (se / sb - 1)) * 100
        c["result"], c["right"] = round(ex, 2), (ex > 0) == (c["direction"] == "up")
    done = [c for c in r["calls"] if c.get("result") is not None]

    def agg(xs):
        if not xs:
            return None
        gain = [x["result"] if x["direction"] == "up" else -x["result"] for x in xs]
        return {"n": len(xs), "right": sum(1 for x in xs if x["right"]), "avg_pct_in_called_direction": round(sum(gain) / len(gain), 2)}
    groups = lambda key: {k: agg([x for x in done if key(x) == k]) for k in sorted({key(x) for x in done})}
    by_type = {k: v for k, v in groups(lambda x: x.get("event_type") or "other").items() if v}
    by_src = sorted(((k, v) for k, v in groups(lambda x: re.sub(r"^learned: ", "", x.get("source", ""))[:40]).items() if v),
                    key=lambda kv: -kv[1]["n"])[:8]
    rec = {"all": agg(done), "by_kind_of_news": by_type, "by_source": dict(by_src),
           "learned_searches": agg([x for x in done if str(x.get("source", "")).startswith("learned: ")]), "updated": str(today)}
    a = rec["all"]
    if a:
        best = max(((k, v) for k, v in by_type.items() if v["n"] >= 3), key=lambda kv: kv[1]["right"] / kv[1]["n"], default=None)
        worst = min(((k, v) for k, v in by_type.items() if v["n"] >= 3), key=lambda kv: kv[1]["right"] / kv[1]["n"], default=None)
        rec["summary"] = (f"right {a['right']} of {a['n']} material calls ({a['avg_pct_in_called_direction']:+.1f}% vs the S&P in the "
                          "called direction, 3 sessions later)" + (f"; best on {best[0]} ({best[1]['right']} of {best[1]['n']})" if best else "")
                          + (f", worst on {worst[0]} ({worst[1]['right']} of {worst[1]['n']})" if worst and worst != best else ""))
    r["record"] = rec


# ---------------------------------------------------------------- 3. Darwin for searches
def darwin(st, today, trial_days=21, stale_days=60):
    out = []
    for x in _all_topics(_r(st)):
        age = (today - dt.date.fromisoformat(x["added"])).days
        if x.get("status") == "trial" and age >= trial_days:
            x["status"] = "kept" if x.get("material", 0) >= 2 else "bench"  # Nov 29: nothing gets deleted; the bench keeps it on paper
            x["decided"] = str(today); out.append(x)
        elif x.get("status") == "kept":
            last = dt.date.fromisoformat(x.get("last_material") or x["added"])
            if (today - last).days >= stale_days:
                x["status"], x["decided"] = "bench", str(today); out.append(x)
    return out


# ---------------------------------------------------------------- 1. blind spots
def _usual_gaps(data, t, sc):
    """A stock's daily gap vs the S&P (in %), used to scale what counts as a big move for it."""
    cl = data[t]["Close"].dropna()
    try:
        return ((cl.pct_change() - sc.reindex(cl.index).ffill().pct_change()) * 100).dropna()
    except Exception:
        return None


def _group(raw):
    """3+ stocks moving the same way on the same day become ONE group spot (the cause is usually sector news)."""
    out = []
    for day in sorted({x["date"] for x in raw}):
        for sign in (1, -1):
            g = [x for x in raw if x["date"] == day and (x["vs_spy_pct"] > 0) == (sign > 0)]
            if len(g) >= 3:
                out.append({**{k: v for k, v in g[0].items() if k not in ("ticker", "move_pct", "vs_spy_pct")},
                            "ticker": g[0]["ticker"], "tickers": [x["ticker"] for x in g], "date": day, "group": True,
                            "move_pct": round(sum(x["move_pct"] for x in g) / len(g), 1),
                            "vs_spy_pct": round(sum(x["vs_spy_pct"] for x in g) / len(g), 1),
                            "detail": {x["ticker"]: x["move_pct"] for x in g}})
            else:
                out += g
    return out


def find_spots(data, tickers, days, move=6.0, k=2.5):
    """Days where a stock beat or lagged the S&P by `move`% or by k times its own usual daily gap, whichever is bigger (so a
    jumpy uranium junior needs a bigger move than a utility). 3+ stocks moving the same way on the same day become ONE
    group spot (the cause is usually sector news)."""
    spy = data.get("SPY")
    if spy is None:
        return []
    sc = spy["Close"].dropna()
    raw = []
    for t in tickers:
        d = data.get(t)
        if d is None or len(d) < 10:
            continue
        cl = d["Close"].dropna()
        gap = _usual_gaps(data, t, sc)
        for i in range(max(1, len(cl) - days), len(cl)):
            day, prev = cl.index[i].date(), cl.index[i - 1].date()
            s0, s1 = _close_on(sc, prev), _close_on(sc, day)
            if not s0 or not s1:
                continue
            r1 = (float(cl.iloc[i]) / float(cl.iloc[i - 1]) - 1) * 100
            ex = r1 - (s1 / s0 - 1) * 100
            usual = float(gap.iloc[max(0, i - 61):i - 1].std()) if gap is not None and i > 21 else 0.0
            if abs(ex) >= max(move, k * (usual if usual == usual else 0.0)):
                raw.append({"ticker": t, "date": str(day), "move_pct": round(r1, 1), "vs_spy_pct": round(ex, 1)})
    return _group(raw)


def live_spots(data, ext, tickers, today, session, move=6.0, k=2.5):
    """Right now: each stock's move since its last regular close against the S&P's, using `ext` (latest price per ticker,
    pre-market or after hours) or, in the session, today's bar in `data`. Same bar as find_spots."""
    spy = data.get("SPY")
    if spy is None:
        return []
    sc = spy["Close"].dropna()
    if not len(sc):
        return []

    def base_now(t):
        cl = data[t]["Close"].dropna()
        if session == "regular":  # data carries today's bar, rebuilt from 5-minute prices
            if len(cl) < 2 or cl.index[-1].date() != today:
                return None
            return float(cl.iloc[-2]), float(cl.iloc[-1]), len(cl) - 1
        px = (ext or {}).get(t)
        if not px or not len(cl):
            return None
        return float(cl.iloc[-1]), float(px), len(cl)
    sp = base_now("SPY")
    if not sp:
        return []
    spy_r = sp[1] / sp[0] - 1
    raw = []
    for t in tickers:
        if data.get(t) is None or len(data[t]) < 10:
            continue
        b = base_now(t)
        if not b or not b[0]:
            continue
        r1 = (b[1] / b[0] - 1) * 100
        ex = r1 - spy_r * 100
        gap = _usual_gaps(data, t, sc)
        usual = float(gap.iloc[max(0, b[2] - 61):b[2] - 1].std()) if gap is not None and b[2] > 21 else 0.0
        if abs(ex) >= max(move, k * (usual if usual == usual else 0.0)):
            raw.append({"ticker": t, "date": str(today), "move_pct": round(r1, 1), "vs_spy_pct": round(ex, 1), "session": session})
    return _group(raw)


def explained(st, spot):
    """A headline the News Scout rated 6+ for that stock (or group) on the day of the move or the day before."""
    tk = spot.get("tickers") or [spot["ticker"]]
    day = dt.date.fromisoformat(spot["date"])
    lo = day - dt.timedelta(days=3 if day.weekday() == 0 else 1)  # a Monday move can come from weekend news
    for f in st.get("news_feed", []):
        if f.get("ticker") in tk and (f.get("materiality") or 0) >= 6 and f.get("ts"):
            if lo <= dt.datetime.fromtimestamp(float(f["ts"]), NY).date() <= day:
                return f.get("title")
    try:
        import desk_memory
        for e in desk_memory.events():
            if e.get("ticker") in tk and (e.get("materiality") or 0) >= 6:
                d = str(e.get("date", ""))[:10]
                if d and lo <= dt.date.fromisoformat(d) <= day:
                    return e.get("title")
    except Exception as e:
        print("radar explained", e)
    return None


def _clean_kws(kws):
    out = []
    for k in kws or []:
        k = re.sub(r"\s+", " ", str(k).lower().strip())
        if 4 <= len(k) <= 60 and k not in TOO_BROAD and (" " in k or len(k) >= 6):
            out.append(k)
    return out[:6]


def learn(st, spot, out, today, tickers, max_live_per_stock=10):
    """Add the Radar Scout's proposed searches as trials. Returns the searches added."""
    r = _r(st)
    if not isinstance(out, dict) or not out.get("found"):
        return []
    tk = [t for t in (out.get("tickers") or []) if t in tickers] or [t for t in (spot.get("tickers") or [spot["ticker"]]) if t in tickers]
    if not tk:
        return []
    kws = _clean_kws(out.get("keywords"))
    if not kws:
        return []
    have = {x["q"].lower() for x in _all_topics(r)}
    added = []
    for q in (out.get("searches") or [])[:3]:
        q = re.sub(r"\s+", " ", str(q)).strip()[:80]
        if len(q) < 6 or q.lower() in have or q.lower() in {n.lower() for n in NAMES.values()}:
            continue
        live = [x for x in r["topics"].setdefault(tk[0], []) if x.get("status") not in ("retired", "bench")]
        if len(live) >= max_live_per_stock:
            break
        r["topics"][tk[0]].append({"q": q, "keywords": kws, "tickers": tk, "status": "trial", "added": str(today), "hits": 0,
                                   "material": 0, "why": str(out.get("cause") or "")[:220],
                                   "from": f"blind spot: {'+'.join(spot.get('tickers') or [spot['ticker']])} {spot['vs_spy_pct']:+.1f}% vs S&P on {spot['date']}"})
        have.add(q.lower()); added.append(q)
    return added


def investigate(st, desk, spot, watching):
    tk = spot.get("tickers") or [spot["ticker"]]
    who = ", ".join(f"{t} ({NAMES.get(t, t)}) {spot.get('detail', {}).get(t, spot['move_pct']):+.1f}%" for t in tk)
    what = (f"{who} on {spot['date']} ({spot['vs_spy_pct']:+.1f}% vs the S&P 500)" if len(tk) == 1 else
            f"{len(tk)} of our stocks moved together on {spot['date']}: {who} (about {spot['vs_spy_pct']:+.1f}% vs the S&P 500)")
    when = (f" ({spot['session']}, as of {spot.get('live_at', '')} ET, still under way)" if spot.get("session") else "")
    return desk.ask("radar", "fast",
                    "Radar Scout. A big move in our stocks that NOTHING in our news feed explained (a blind spot in our net): "
                    f"{what}{when}. 1) Find the real cause: OUR_DATA first (our vault keeps every headline, filing and post we saw, "
                    "routed or not); if it isn't there, name what to look up in need_web (e.g. 'why LEU jumped on 2026-11-06') and "
                    "it is searched on the web next, using news from the day before and the day of the move (earnings, a policy or "
                    "political decision, a deal, an analyst call, a sector story...). 2) Our news radar "
                    "watches Google News searches and routes a headline to a stock by keywords. Propose how it should catch THIS "
                    "KIND of story next time, ideally before the move: 1-3 short Google News searches about the driver behind it, "
                    "not just the company name (e.g. 'Texas data center moratorium'), and 3-6 lowercase keyword phrases such "
                    "headlines contain, specific enough not to match unrelated news. Skip anything in already_watching. 3) Say "
                    "whether this kind of driver can move our stocks again. If the web doesn't show a cause, say found false; "
                    "never invent one. "
                    'Give the time the cause first became public as "published" (New York time, YYYY-MM-DD HH:MM, or just the '
                    'date if that is all the source shows). '
                    '{"found":true,"cause":"1-2 plain sentences","source":"outlet and date","published":"YYYY-MM-DD HH:MM",'
                    '"searches":[""],"keywords":[""],"tickers":["which of OUR stocks this driver moves"],"recurring":true,'
                    '"say":"one plain sentence for the team"}',
                    {"blind_spot": spot, "already_watching": watching, "our_stocks": {t: NAMES.get(t, t) for t in watching}},
                    web_search=3, max_tokens=900, focus=f"{' '.join(tk)} {spot.get('date', '')} {what}")


def weigh(st, desk, spot, found, added):
    """The Portfolio Manager decides if what the radar found is worth a watch or a research question."""
    return desk.ask("pm", "fast",
                    "Portfolio Manager. The Radar Scout found what moved our stocks when our news missed it (radar_finding). Decide "
                    "if it's worth noting: 'watch' a stock for 5 days if the driver is still live (a vote, a deadline, a policy "
                    "fight), 'research' if it needs testing (say exactly what), or 'none' if it's done and priced in. One or two "
                    "plain sentences for the team on why. "
                    '{"say":"","to":"team","actions":[{"type":"watch|research|none","ticker":"","text":""}]}',
                    {"radar_finding": {"spot": spot, **{k: found.get(k) for k in ("cause", "source", "recurring")}, "now_watching": added},
                     "how_good_our_news_reading_is": _r(st)["record"].get("summary")}, max_tokens=400)


def _published(txt):
    """The Radar Scout's 'published' (New York time) as epoch seconds, or None."""
    m = re.search(r"(\d{4}-\d\d-\d\d)(?:[ T](\d\d?):(\d\d))?", str(txt or ""))
    if not m:
        return None
    try:
        d = dt.datetime.fromisoformat(m.group(1))
        if m.group(2):
            d = d.replace(hour=int(m.group(2)), minute=int(m.group(3)))
        else:
            d = d.replace(hour=12)  # a date alone: count from midday
        return d.replace(tzinfo=NY).timestamp()
    except Exception:
        return None


def handle(st, desk, s, today, tickers, watching, sessions_after=None, research_queue=None):
    """Look one blind spot up (Radar Scout), learn searches from it, let the PM weigh it, record it. Returns the feed line."""
    r = _r(st)
    tk = s.get("tickers") or [s["ticker"]]
    live = bool(s.get("session"))
    title = f"Blind spot: {'+'.join(tk)} {s['vs_spy_pct']:+.1f}% vs the S&P " + (f"right now ({s['session']})" if live else f"on {s['date']}")
    out, added = {}, []
    with feed.thread(title, tk, kind="research"):
        feed.say("chief", f"{title}, and nothing in our news explains it. Radar Scout, find out why"
                 + (" now, while it's still moving," if live else "") + " and teach the radar to catch it next time.", to="team")
        try:
            out = investigate(st, desk, s, watching) or {}
        except Exception as e:
            print("radar investigate", e); out = {}
            if type(e).__name__ == "Budget":  # the radar's part of the budget is used up: say so, don't pretend we looked
                feed.say("chief", f"Not looked up: {str(e)[:160]}", to="team")
                r["spots"].append({**s, "status": "not investigated (budget)"})
                return f"{'+'.join(tk)} {s['vs_spy_pct']:+.1f}% vs the S&P: not looked up ({str(e)[:100]})"
        added = learn(st, s, out, today, tickers)
        for t in tk:
            watching.setdefault(t, []).extend(added)
        if added:
            feed.say("chief", "Now watching (trial, 21 days): " + "; ".join(f'"{q}"' for q in added), to="team")
        verdict = {}
        if out.get("found"):
            try:
                verdict = weigh(st, desk, s, out, added) or {}
            except Exception as e:
                print("radar weigh", e)
        for a in verdict.get("actions") or []:
            if not isinstance(a, dict):
                continue
            typ, t, txt = str(a.get("type", "")).lower(), str(a.get("ticker") or "").upper(), str(a.get("text") or "")[:300]
            if typ == "watch" and t in tickers and sessions_after:
                st.setdefault("boss_watch", {})[t] = sessions_after(str(today), 5)
            elif typ == "research" and txt and research_queue is not None:
                research_queue.append({"q": f"Radar: {txt}", "date": str(today), "from": "radar"})
    try:
        import vault
        if out.get("found"):
            vault.save("web", "Radar Scout", [{"title": str(out.get("cause") or "")[:300], "link": f"radar:{'+'.join(tk)}:{s['date']}:{s.get('live_at', '')}",
                                               "ts": time.time(), "source_named": out.get("source"), "published": out.get("published"),
                                               "searches": out.get("searches"), "tk": tk}])
    except Exception as e:
        print("vault radar", e)
    pub = _published(out.get("published")) if out.get("found") else None
    rec = {**s, "status": "found" if out.get("found") else "cause not found", "cause": str(out.get("cause") or "")[:300],
           "source": str(out.get("source") or "")[:80], "added": added, "found_at": int(time.time())}
    if pub and pub <= time.time():
        rec["cause_published"] = int(pub)
        rec["lag_h"] = round((time.time() - pub) / 3600, 1)  # how late we learned it (for the speed record)
        lat = st.setdefault("news_latency", [])
        lat.append({"ticker": tk[0], "title": f"Blind spot cause: {str(out.get('cause') or '')[:120]}", "source": "missed by our feeds",
                    "published": int(pub), "seen": int(time.time()), "lag_min": round((time.time() - pub) / 60), "materiality": 7, "kind": "blind spot"})
        del lat[:-500]
    r["spots"].append(rec)
    return (f"{'+'.join(tk)} {s['vs_spy_pct']:+.1f}% vs the S&P " + (f"({s['session']}, {s.get('live_at', '')} ET)" if live else f"on {s['date']}") + ": "
            + (f"{str(out.get('cause'))[:200]}" if out.get("found") else "cause not found on the web")
            + (f" (public since {dt.datetime.fromtimestamp(pub, NY):%b %d %H:%M}, {rec['lag_h']:.0f} h before we knew)" if rec.get("lag_h") is not None and rec["lag_h"] >= 1 else "")
            + (f" Now watching: {', '.join(chr(34) + q + chr(34) for q in added)}." if added else ""))


def _watching(st, tickers, cfg):
    r = _r(st)
    return {t: ((cfg.get("_topics") or {}).get(t, []) + [x["q"] for x in r["topics"].get(t, []) if x.get("status") not in ("retired", "bench")])
            for t in tickers}


def _known(r):
    return {(x["date"], tuple(x.get("tickers") or [x["ticker"]])) for x in r["spots"]}


def daily(st, desk, data, today, tickers, cfg, sessions_after=None, research_queue=None):
    """Run once a weekday evening (and once as a 20-session backfill). Returns lines for the feed."""
    r = _r(st)
    score(st, data, today)
    decided = darwin(st, today, cfg.get("trial_days", 21), cfg.get("stale_days", 60))
    backfill = not r.get("backfilled")
    days = cfg.get("backfill_days", 20) if backfill else 1
    cap = cfg.get("max_investigations_backfill", 5) if backfill else cfg.get("_cap_today", cfg.get("max_investigations_per_day", 3))
    r["backfilled"] = str(today)
    known = _known(r)
    live_today = {t for x in r["spots"] if x.get("session") and x["date"] == str(today) for t in (x.get("tickers") or [x["ticker"]])}
    # Dec 5 2026 (wake test): the evening sweep also covers the related nuclear names we don't trade by news (config radar
    # "also"): ASPI's +19%, +20% and +52% days and NNE's -14% (Nov 25-Dec 4) were looked up by nobody. Same bar, same daily
    # cap; our own stocks' spots are looked up first, and searches are only ever learned for the lineup (learn()).
    own = set(tickers)
    wide = list(tickers) + [t for t in (cfg.get("also") or []) if t not in own]
    spots = [s for s in find_spots(data, wide, days, cfg.get("move_pct", 6.0))
             if (s["date"], tuple(s.get("tickers") or [s["ticker"]])) not in known
             and not (s["date"] == str(today) and set(s.get("tickers") or [s["ticker"]]) <= live_today)]  # already looked up live
    spots.sort(key=lambda s: (not (set(s.get("tickers") or [s["ticker"]]) & own), -abs(s["vs_spy_pct"]) * (1.5 if s.get("group") else 1)))
    watching = _watching(st, tickers, cfg)
    lines, done = [], 0
    for s in spots:
        why = explained(st, s)
        s["explained_by"] = why
        if why:
            r["spots"].append({**s, "status": "explained"})
            continue
        if done >= cap or not getattr(desk, "available", False):
            r["spots"].append({**s, "status": "not investigated"})
            continue
        done += 1
        lines.append(handle(st, desk, s, today, tickers, watching, sessions_after, research_queue))
    # a second look at recent blind spots whose cause wasn't found (on Nov 29 every web search failed), once each
    # and a first look at the surprises the misses review handed over (HANDED: big for the stock, under the radar's own bar)
    again = sorted([x for x in r["spots"] if x.get("status") in ("cause not found", HANDED) and not x.get("retried")
                    and x.get("date", "") >= str(today - dt.timedelta(days=35))],
                   key=lambda x: (x.get("status") != HANDED, -abs(x.get("vs_spy_pct") or 0)))
    for x in again:
        if done >= cap or not getattr(desk, "available", False):
            break
        x["retried"] = str(today)
        done += 1
        s = {k: x[k] for k in ("ticker", "tickers", "date", "group", "move_pct", "vs_spy_pct", "detail", "session", "live_at") if k in x}
        lines.append(handle(st, desk, s, today, tickers, watching, sessions_after, research_queue)
                     + (" (from the misses review)" if x.get("status") == HANDED else " (second look)"))
        r["spots"][-1].setdefault("retried", str(today))  # the second look's own record is never looked at a third time
    del r["spots"][:-300]
    for x in decided:
        lines.append(f"Search \"{x['q']}\" {'kept' if x['status'] == 'kept' else 'benched (it keeps running on paper)'} after {x.get('hits', 0)} headlines, "
                     f"{x.get('material', 0)} of them material.")
    return lines, backfill


def live(st, desk, data, ext, now, tickers, cfg, session, sessions_after=None, research_queue=None):
    """Any time prices are moving: a big move since the last close that nothing in our news explains is looked up at once.
    A move must still be unexplained 5 minutes after we first see it (our feeds get a chance to catch the story), and a
    stock is looked up at most once a day. Returns feed lines (each look-up also posts its own thread)."""
    r = _r(st)
    today = now.date()
    L = r.setdefault("live", {})
    if L.get("day") != str(today):
        L.clear(); L.update(day=str(today), seen={}, done=0)
    lc = cfg.get("live") or {}
    cap = cfg.get("_cap_today", lc.get("max_per_day", 3))  # run.py raises it on busy days, inside the radar's monthly budget
    known = _known(r)
    handled = {t for x in r["spots"] if x["date"] == str(today) for t in (x.get("tickers") or [x["ticker"]])}
    spots = live_spots(data, ext, tickers, today, session, cfg.get("move_pct", 6.0))
    spots.sort(key=lambda s: -abs(s["vs_spy_pct"]) * (1.5 if s.get("group") else 1))
    watching, lines = None, []
    for s in spots:
        tk = s.get("tickers") or [s["ticker"]]
        key = "+".join(tk)
        if (s["date"], tuple(tk)) in known or set(tk) <= handled:
            continue
        s["live_at"] = now.strftime("%H:%M")
        why = explained(st, s)
        if why:
            r["spots"].append({**s, "status": "explained", "explained_by": why}); handled |= set(tk)
            continue
        first = L["seen"].get(key)
        if not first:
            L["seen"][key] = time.time()
            continue
        grace = lc.get("overnight_grace_minutes", 15) if session == "overnight" else lc.get("grace_minutes", 5)
        if time.time() - first < grace * 60:  # overnight news is scored in 10-minute batches: give it time to land
            continue
        if L["done"] >= cap or not getattr(desk, "available", False):
            if not L.get(f"capped:{key}"):
                L[f"capped:{key}"] = True
                r["spots"].append({**s, "status": "not investigated (daily cap)" if L["done"] >= cap else "not investigated"}); handled |= set(tk)
            continue
        L["done"] += 1
        watching = watching or _watching(st, tickers, cfg)
        lines.append(handle(st, desk, s, today, tickers, watching, sessions_after, research_queue))
        handled |= set(tk)
    del r["spots"][:-300]
    return lines


def latency(st, days=7):
    """How long important news took to reach the team: median and slowest, overall and by kind of source."""
    cut = time.time() - days * 86400
    xs = [x for x in st.get("news_latency", []) if x.get("seen", 0) >= cut and x.get("lag_min") is not None]
    if not xs:
        return None

    def med(v):
        v = sorted(v)
        return v[len(v) // 2] if v else None

    def kind(src):
        src = str(src or "")
        for k in ("Google News", "Yahoo", "SEC", "Local intel", "GDELT", "Web sweep", "StockTwits", "missed by our feeds"):
            if k.lower() in src.lower():
                return k
        return src[:30] or "?"
    by = {}
    for x in xs:
        by.setdefault(kind(x.get("source")), []).append(x["lag_min"])
    slow = sorted(xs, key=lambda x: -x["lag_min"])[:3]
    return {"n": len(xs), "median_min": med([x["lag_min"] for x in xs]),
            "by_source": {k: {"n": len(v), "median_min": med(v)} for k, v in sorted(by.items(), key=lambda kv: -len(kv[1]))},
            "slowest": [{k: x.get(k) for k in ("ticker", "title", "source", "lag_min")} for x in slow], "days": days}


def summary(st):
    """For the dashboard and the weekly post."""
    r = _r(st)
    tops = _all_topics(r)
    return {"searches_learned": {k: sum(1 for x in tops if x.get("status") == k) for k in ("trial", "kept", "bench", "retired")},
            "searches": [{k: x.get(k) for k in ("q", "tickers", "status", "hits", "material", "added", "from")} for x in tops][-30:],
            "blind_spots": [{k: s.get(k) for k in ("date", "ticker", "tickers", "vs_spy_pct", "status", "cause", "explained_by", "added",
                                                   "session", "live_at", "lag_h")} for s in r["spots"]][-15:],
            "news_record": r["record"], "speed": latency(st)}


# ---------------------------------------------------------------- 5. the web sweep
def sweep(st, desk, now, tickers, recent_titles, searches=3):
    """One hourly web search for anything big the feeds missed. Finds go to the inbox; the News Scout scores them."""
    r = _r(st)
    out = desk.ask("sweep", "fast",
                   "Radar sweep. Search the web for news from the last 3 hours that could move any of our stocks or their drivers: "
                   + ", ".join(f"{t} ({NAMES.get(t, t)})" for t in tickers) + "; uranium and nuclear fuel; nuclear policy and the NRC/DOE; "
                   "data-center power demand and politics (Texas/ERCOT, PJM, state moratoriums, hyperscaler power deals); natural gas "
                   "and power prices. Skip anything in already_have. Return at most 5 genuinely new, specific items (no recaps or "
                   'opinion pieces). {"items":[{"ticker":"","title":"","source":"","url":"","why":"<15 words"}]}',
                   {"already_have": recent_titles[-60:], "time_now_et": now.strftime("%Y-%m-%d %H:%M")}, web_search=searches, max_tokens=900,
                   post=False, focus=" ".join(tickers) + " uranium nuclear ERCOT data center")  # off; if turned on it goes data-first too  # quiet: what it finds reaches the team through the News Scout, not as a raw list
    try:
        import vault
        vault.save("web", "Web sweep", [dict(it, link=it.get("url")) for it in (out or {}).get("items") or [] if isinstance(it, dict)])
    except Exception as e:
        print("vault sweep", e)
    n = 0
    for it in (out or {}).get("items") or []:
        if not isinstance(it, dict):
            continue
        t = str(it.get("ticker") or "").upper()
        title = str(it.get("title") or "").strip()
        if t not in tickers or len(title) < 12:
            continue
        link = str(it.get("url") or "")
        r["inbox"].append({"id": "sweep-" + hashlib.md5((link or title).encode()).hexdigest()[:12], "ticker": t,
                           "source": f"Web sweep: {str(it.get('source') or '')[:30]}", "title": title[:200],
                           "summary": str(it.get("why") or "")[:300], "link": link, "ts": time.time(), "dated": False})
        n += 1
    del r["inbox"][:-20]
    return n
