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

State: st["news_radar"] = {topics, spots, calls, record, inbox, backfilled} (st["radar"] is the older options radar). Searches live in the state (not config.json), so
the bot can grow them without anyone editing files.
"""
import datetime as dt, hashlib, re, time
from zoneinfo import ZoneInfo

import feed

NY = ZoneInfo("America/New_York")
NAMES = {"CCJ": "Cameco", "NXE": "NexGen Energy", "UEC": "Uranium Energy Corp", "DNN": "Denison Mines", "UUUU": "Energy Fuels",
         "LEU": "Centrus Energy", "BWXT": "BWX Technologies", "CEG": "Constellation Energy", "VST": "Vistra", "TLN": "Talen Energy",
         "OKLO": "Oklo", "SMR": "NuScale Power", "NNE": "Nano Nuclear Energy", "LTBR": "Lightbridge"}
# a learned keyword must be specific: these alone would route half the internet to our stocks
TOO_BROAD = {"stock", "stocks", "shares", "nuclear", "uranium", "power", "energy", "market", "markets", "data center", "data centers",
             "texas", "ai", "electricity", "utility", "utilities", "grid", "reactor", "reactors", "price", "prices", "deal", "deals",
             "report", "earnings", "analyst", "news", "company", "government", "policy", "election", "fund", "funds"}


def _r(st):
    r = st.setdefault("news_radar", {})
    for k, v in (("topics", {}), ("spots", []), ("calls", []), ("record", {}), ("inbox", [])):
        r.setdefault(k, v)
    return r


def _all_topics(r):
    return [x for lst in r["topics"].values() for x in lst]


# ---------------------------------------------------------------- 1. the live net: learned searches join the news config
def merge(cfg, st):
    """The news config plus the searches the radar learned (trial and kept). Copies, never edits the global config."""
    learned = [x for x in _all_topics(_r(st)) if x.get("status") != "retired"]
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
            x["status"] = "kept" if x.get("material", 0) >= 2 else "retired"
            x["decided"] = str(today); out.append(x)
        elif x.get("status") == "kept":
            last = dt.date.fromisoformat(x.get("last_material") or x["added"])
            if (today - last).days >= stale_days:
                x["status"], x["decided"] = "retired", str(today); out.append(x)
    return out


# ---------------------------------------------------------------- 1. blind spots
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
        try:
            spy_al = sc.reindex(cl.index).ffill()
            gap = ((cl.pct_change() - spy_al.pct_change()) * 100).dropna()
        except Exception:
            gap = None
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
    out = []
    for day in sorted({x["date"] for x in raw}):
        for sign in (1, -1):
            g = [x for x in raw if x["date"] == day and (x["vs_spy_pct"] > 0) == (sign > 0)]
            if len(g) >= 3:
                out.append({"ticker": g[0]["ticker"], "tickers": [x["ticker"] for x in g], "date": day, "group": True,
                            "move_pct": round(sum(x["move_pct"] for x in g) / len(g), 1),
                            "vs_spy_pct": round(sum(x["vs_spy_pct"] for x in g) / len(g), 1),
                            "detail": {x["ticker"]: x["move_pct"] for x in g}})
            else:
                out += g
    return out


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
        live = [x for x in r["topics"].setdefault(tk[0], []) if x.get("status") != "retired"]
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
    return desk.ask("radar", "fast",
                    "Radar Scout. A big move in our stocks that NOTHING in our news feed explained (a blind spot in our net): "
                    f"{what}. 1) Search the web for the real cause, using news from the day before and the day of the move "
                    "(earnings, a policy or political decision, a deal, an analyst call, a sector story...). 2) Our news radar "
                    "watches Google News searches and routes a headline to a stock by keywords. Propose how it should catch THIS "
                    "KIND of story next time, ideally before the move: 1-3 short Google News searches about the driver behind it, "
                    "not just the company name (e.g. 'Texas data center moratorium'), and 3-6 lowercase keyword phrases such "
                    "headlines contain, specific enough not to match unrelated news. Skip anything in already_watching. 3) Say "
                    "whether this kind of driver can move our stocks again. If the web doesn't show a cause, say found false; "
                    "never invent one. "
                    '{"found":true,"cause":"1-2 plain sentences","source":"outlet and date","searches":[""],"keywords":[""],'
                    '"tickers":["which of OUR stocks this driver moves"],"recurring":true,"say":"one plain sentence for the team"}',
                    {"blind_spot": spot, "already_watching": watching, "our_stocks": {t: NAMES.get(t, t) for t in watching}},
                    web_search=3, max_tokens=900)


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


def daily(st, desk, data, today, tickers, cfg, sessions_after=None, research_queue=None):
    """Run once a weekday evening (and once as a 20-session backfill). Returns lines for the feed."""
    r = _r(st)
    score(st, data, today)
    decided = darwin(st, today, cfg.get("trial_days", 21), cfg.get("stale_days", 60))
    backfill = not r.get("backfilled")
    days = cfg.get("backfill_days", 20) if backfill else 1
    cap = cfg.get("max_investigations_backfill", 5) if backfill else cfg.get("max_investigations_per_day", 3)
    r["backfilled"] = str(today)
    known = {(s["date"], tuple(s.get("tickers") or [s["ticker"]])) for s in r["spots"]}
    spots = [s for s in find_spots(data, tickers, days, cfg.get("move_pct", 6.0))
             if (s["date"], tuple(s.get("tickers") or [s["ticker"]])) not in known]
    spots.sort(key=lambda s: -abs(s["vs_spy_pct"]) * (1.5 if s.get("group") else 1))
    watching = {t: ((cfg.get("_topics") or {}).get(t, []) + [x["q"] for x in r["topics"].get(t, []) if x.get("status") != "retired"])
                for t in tickers}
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
        tk = s.get("tickers") or [s["ticker"]]
        title = f"Blind spot: {'+'.join(tk)} {s['vs_spy_pct']:+.1f}% vs the S&P on {s['date']}"
        with feed.thread(title, tk, kind="research"):
            feed.say("chief", f"{title}, and nothing in our news explained it. Radar Scout, find out why and teach the radar "
                     "to catch it next time.", to="team")
            try:
                out = investigate(st, desk, s, watching)
            except Exception as e:
                print("radar investigate", e); out = {}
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
        r["spots"].append({**s, "status": "found" if out.get("found") else "cause not found", "cause": str(out.get("cause") or "")[:300],
                           "source": str(out.get("source") or "")[:80], "added": added})
        lines.append(f"{'+'.join(tk)} {s['vs_spy_pct']:+.1f}% vs the S&P on {s['date']}: "
                     + (f"{str(out.get('cause'))[:200]}" if out.get("found") else "cause not found on the web")
                     + (f" Now watching: {', '.join(chr(34) + q + chr(34) for q in added)}." if added else ""))
    del r["spots"][:-300]
    for x in decided:
        lines.append(f"Search \"{x['q']}\" {'kept' if x['status'] == 'kept' else 'retired'} after {x.get('hits', 0)} headlines, "
                     f"{x.get('material', 0)} of them material.")
    return lines, backfill


def summary(st):
    """For the dashboard and the weekly post."""
    r = _r(st)
    tops = _all_topics(r)
    return {"searches_learned": {k: sum(1 for x in tops if x.get("status") == k) for k in ("trial", "kept", "retired")},
            "searches": [{k: x.get(k) for k in ("q", "tickers", "status", "hits", "material", "added", "from")} for x in tops][-30:],
            "blind_spots": [{k: s.get(k) for k in ("date", "ticker", "tickers", "vs_spy_pct", "status", "cause", "explained_by", "added")}
                            for s in r["spots"]][-15:],
            "news_record": r["record"]}


# ---------------------------------------------------------------- 5. the web sweep
def sweep(st, desk, now, tickers, recent_titles, searches=3):
    """One hourly web search for anything big the feeds missed. Finds go to the inbox; the News Scout scores them."""
    r = _r(st)
    out = desk.ask("radar", "fast",
                   "Radar sweep. Search the web for news from the last 3 hours that could move any of our stocks or their drivers: "
                   + ", ".join(f"{t} ({NAMES.get(t, t)})" for t in tickers) + "; uranium and nuclear fuel; nuclear policy and the NRC/DOE; "
                   "data-center power demand and politics (Texas/ERCOT, PJM, state moratoriums, hyperscaler power deals); natural gas "
                   "and power prices. Skip anything in already_have. Return at most 5 genuinely new, specific items (no recaps or "
                   'opinion pieces). {"items":[{"ticker":"","title":"","source":"","url":"","why":"<15 words"}]}',
                   {"already_have": recent_titles[-60:], "time_now_et": now.strftime("%Y-%m-%d %H:%M")}, web_search=searches, max_tokens=900)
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
                           "summary": str(it.get("why") or "")[:300], "link": link, "ts": time.time()})
        n += 1
    del r["inbox"][:-20]
    return n
