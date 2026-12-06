"""Catch our own misses every day (Faudel, Dec 1 2026, #1): "Catch your own misses every day. After the close, review the
biggest moves in our stocks that we didn't own, sold too early or skipped (UUUU: sold Nov 27 around $5.50, now $6.33 and up
21% this week, and skipped today after the run). Also review anything on the page that's broken or empty, and anything the
team didn't see coming. Log each one in the failure log, turn the patterns into tests, and post a short 'what we missed
today' note. There are downs, but there are lots of greens to catch too."  And: "a Darwin AI should catch these on its own
... I shouldn't be the one spotting them."

When: the review runs once at 4:30 PM ET on trading days (tick); the page check runs every 30 minutes from 9:30 AM to
4:30 PM (page_tick), so a file that broke at noon is in the evening note even if it was fixed by 4.

What counts as a miss (each one is logged in memory/failures.json under its own kind, deduped):
  missed_mover   a stock in our lineup or practice field rose at least twice its usual daily move today, or 15%+ over
                 five sessions, and we didn't own it (falls are not misses when we didn't own them)
  sold_early     we sold in the last 10 sessions and the stock now trades 10%+ above our exit
  missed_winner  (existing kind) a setup fired, an agent or rule said no, the resting order would have filled today, and
                 the stock closed above that fill: who said no and why are kept
  page_broken    a page file a browser can't read, a stock file without its snapshot, or the bot's page not rebuilt for
                 2 hours in market hours
  surprise       a big move (either way) in a lineup stock that no call, alert or note from the team mentioned in the
                 two sessions before, or that the team had called the other way
Every miss is routed in code (never by the note writer): a test (and which), a fix, or nothing (one-off). The weekly
clustering (failures.weekly) sends repeating kinds to the Hunter as questions to test, counted in a trial family, so the
luck bar counts them. Hindsight is free, so a miss never changes trading by itself.

The note: three biggest misses, one green we caught, and where each one goes. The fast model writes it from the facts here
(about a cent a day); without the model, a plain template says the same.

Prices: Alpaca's official daily bars (SIP, 15+ minutes old) fetched at review time; no Yahoo."""
import datetime as dt
import json
import math
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
EXTRAS = ["OKLO", "SMR", "NNE", "LTBR", "URG", "URNM", "ASPI"]
BIG_X, WEEK_PCT, SOLD_EARLY_PCT, SOLD_WINDOW = 2.0, 15.0, 10.0, 10
USUAL_DAYS, MIN_DAYS = 60, 20
REVIEW_AT, PAGE_EVERY_MIN = dt.time(16, 30), 30
SELF_POSTERS = {"exec", "officer", "system", "watchdog", "options", "misses", "gate", "shadow"}  # posting a fill isn't foresight


def universe(cfg, st=None):
    lineup = list((st or {}).get("active") or cfg.get("tickers") or [])
    rel = list((cfg.get("panic_rebound") or {}).get("related_universe") or [])
    return lineup, list(dict.fromkeys(lineup + EXTRAS + rel))


def owned(st):
    """Tickers with shares in any slot of the book right now."""
    out = set()
    for t, slots in ((st.get("book") or {}).get("lots") or {}).items():
        if any((v or {}).get("qty", 0) > 1e-6 for v in (slots or {}).values()):
            out.add(t)
    return out


def _f(x):
    try:
        x = float(x)
        return x if math.isfinite(x) else None
    except Exception:
        return None


def stats(closes, today):
    """closes: DataFrame (dates x tickers) of adjusted closes ending today. {t: {day_pct, usual_pct, x, week_pct, close}}."""
    out = {}
    if closes is None or not len(closes):
        return out
    rets = closes.pct_change()
    last = closes.index[-1]
    last_day = last.date() if hasattr(last, "date") else last
    if str(last_day) != str(today):
        return out  # no bar for today yet: nothing to judge
    for t in closes.columns:
        r = rets[t].dropna()
        if len(r) < MIN_DAYS + 1:
            continue
        hist = r.iloc[:-1].tail(USUAL_DAYS)
        usual = float(hist.abs().median())
        day = float(r.iloc[-1])
        c = closes[t].dropna()
        week = float(c.iloc[-1] / c.iloc[-6] - 1) if len(c) >= 6 else None
        if usual <= 0:
            continue
        out[t] = {"day_pct": round(day * 100, 2), "usual_pct": round(usual * 100, 2), "x": round(abs(day) / usual, 1),
                  "week_pct": round(week * 100, 1) if week is not None else None, "close": round(float(c.iloc[-1]), 4)}
    return out


def movers(s, own, field):
    """Big up-moves in stocks we didn't own (the greens we missed), biggest first."""
    out = []
    for t in field:
        v = s.get(t)
        if not v or t in own:
            continue
        big_day = v["day_pct"] > 0 and v["x"] >= BIG_X
        big_week = (v.get("week_pct") or 0) >= WEEK_PCT
        if big_day or big_week:
            out.append({"ticker": t, **v, "why_big": "day" if big_day else "week"})
    return sorted(out, key=lambda m: -(max(m["x"] if m["day_pct"] > 0 else 0, (m.get("week_pct") or 0) / WEEK_PCT * BIG_X)))


def sessions_between(a, b):
    """Weekdays after a up to and including b (holidays counted as sessions: close enough for a 10-session window)."""
    a, b = dt.date.fromisoformat(str(a)[:10]), dt.date.fromisoformat(str(b)[:10])
    n, d = 0, a
    while d < b:
        d += dt.timedelta(days=1)
        n += d.weekday() < 5
    return n


def sold_early(trades, prices, today):
    """[{ticker, setup, exit, exit_day, now, after_pct, sessions}] for sales in the last SOLD_WINDOW sessions now 10%+ above."""
    out, seen = [], set()
    for x in trades or []:
        t, ex, when = x.get("ticker"), _f(x.get("exit")), str(x.get("exit_time") or "")[:10]
        px = _f(prices.get(t)) if t else None
        if not (t and ex and when and px) or when > str(today):
            continue
        n = sessions_between(when, today)
        if n > SOLD_WINDOW or n < 1:
            continue
        after = (px / ex - 1) * 100
        key = (t, when, round(ex, 4))
        if after >= SOLD_EARLY_PCT and key not in seen:
            seen.add(key)
            out.append({"ticker": t, "setup": x.get("setup"), "exit": ex, "exit_day": when, "now": px,
                        "after_pct": round(after, 1), "sessions": n, "why_out": str(x.get("why_out") or "")[:120],
                        "pnl": x.get("pnl")})
    return sorted(out, key=lambda m: -m["after_pct"])


def simulate(path, first, entry, stop, target):
    """A resting limit buy placed at `first` (HH:MM) on today's 5-minute bars [(HH:MM, low, high, close)]: filled at the
    entry when a bar trades at or under it; then the stop is checked before the target inside each bar (the cautious
    order). {filled, at, exit, how ('stop'|'target'|'close'), gain_pct} or {filled: False}."""
    filled = None
    for hm, lo, hi, close in path:
        if hm < first:
            continue
        if filled is None:
            if lo is not None and lo <= entry:
                filled = hm
                if stop is not None and lo <= stop:  # the fill bar: only the stop counts (we can't tell the order inside it)
                    return {"filled": True, "at": hm, "exit": stop, "how": "stop", "gain_pct": round((stop / entry - 1) * 100, 1)}
            continue
        if stop is not None and lo is not None and lo <= stop:
            return {"filled": True, "at": filled, "exit": stop, "how": "stop", "gain_pct": round((stop / entry - 1) * 100, 1)}
        if target is not None and hi is not None and hi >= target:
            return {"filled": True, "at": filled, "exit": target, "how": "target", "gain_pct": round((target / entry - 1) * 100, 1)}
    if filled is None or not path:
        return {"filled": False}
    last = path[-1][3]
    return {"filled": True, "at": filled, "exit": last, "how": "close", "gain_pct": round((last / entry - 1) * 100, 1)}


def skipped(setup_log, bars, today, paths=None):
    """Setups that fired today and were turned down, grouped by stock. A skip is a miss only when the resting buy, placed
    at the first skip, would have filled and then made money by the close (or hit its target first). With no intraday path
    the day's low and close stand in, and the verdict says so.
    bars: {t: {"low", "high", "close"}} for today; paths: {t: [(HH:MM, low, high, close), ...]} 5-minute bars."""
    groups = {}
    for e in setup_log or []:
        if str(e.get("date")) != str(today) or e.get("decision") in (None, "ARM"):
            continue
        g = groups.setdefault(e.get("ticker"), {"ticker": e.get("ticker"), "n": 0, "entries": [], "reasons": [],
                                                "decisions": set(), "times": []})
        g["n"] += 1
        g["entries"].append({k: e.get(k) for k in ("zone", "entry", "stop", "target")})
        g["reasons"].append(str(e.get("reason") or "")[:160])
        g["decisions"].add(e.get("decision"))
        if e.get("time"):
            g["times"].append(str(e["time"])[:5])
    out = []
    for t, g in groups.items():
        b = bars.get(t) or {}
        lo, hi, close = _f(b.get("low")), _f(b.get("high")), _f(b.get("close"))
        e = g["entries"][0]  # the first skip: that is when a resting order would have gone in
        entry, stop, target = _f(e.get("entry")), _f(e.get("stop")), _f(e.get("target"))
        who = "rule: level buys paused (basket under its 10-day average)" if g["decisions"] == {"PAUSED"} else "Level Analyst"
        rec = {"ticker": t, "times": g["n"], "who": who, "why": g["reasons"][-1], "entry": entry, "stop": stop, "target": target,
               "low": lo, "high": hi, "close": close, "first_skip": min(g["times"]) if g["times"] else None}
        path = (paths or {}).get(t)
        caveat = "" if rec["first_skip"] else " (the first skip's time wasn't recorded: assumed the order rested from the open)"
        if entry is not None and path:
            sim = simulate(path, rec["first_skip"] or "09:30", entry, stop, target)
            rec["sim"] = sim
            if not sim["filled"]:
                rec["verdict"] = (f"wouldn't have filled: after the first skip at {rec['first_skip']} it never traded down to ${entry:g}"
                                  if rec["first_skip"] else f"wouldn't have filled: it never traded down to ${entry:g} today")
            elif sim["how"] == "stop":
                rec["verdict"] = f"would have filled at ${entry:g} and hit the ${stop:g} stop: the skip saved money" + caveat
                rec["saved"] = True
            else:
                rec["gain_pct"] = sim["gain_pct"]
                rec["hit_target"] = sim["how"] == "target"
                if sim["gain_pct"] > 0:
                    rec["miss"] = True
                    rec["verdict"] = (f"would have filled at ${entry:g} ({sim['at']}) and "
                                      + (f"hit its ${target:g} target ({sim['gain_pct']:+.1f}%)" if rec["hit_target"]
                                         else f"closed {sim['gain_pct']:+.1f}%") + caveat)
                else:
                    rec["verdict"] = f"would have filled at ${entry:g} and closed {sim['gain_pct']:+.1f}%: the skip was right today" + caveat
        elif None in (lo, close, entry):
            rec["verdict"] = "no price to judge"
        elif lo > entry:
            rec["verdict"] = f"wouldn't have filled: today's low ${lo:g} stayed above the ${entry:g} entry"
        elif stop is not None and lo <= stop:
            rec["verdict"] = f"could have filled at ${entry:g} but traded through the ${stop:g} stop: the skip likely saved money"
            rec["saved"] = True
        else:
            gain = (close / entry - 1) * 100
            rec["gain_pct"] = round(gain, 1)
            rec["hit_target"] = bool(target and hi and hi >= target)
            note_ = " (if its low came after the first skip; no intraday prices to check)"
            if gain > 0:
                rec["miss"] = True
                rec["verdict"] = (f"could have filled at ${entry:g} and closed {gain:+.1f}%" + note_)
            else:
                rec["verdict"] = f"could have filled at ${entry:g} and closed {gain:+.1f}%: the skip was right today"
        out.append(rec)
    return sorted(out, key=lambda r: -(r.get("gain_pct") or -99))


def page_problems(st, docs, now, lineup, market_hours):
    """What a browser would trip on right now. [{what, detail, key}]"""
    probs = []
    for k, v in (st.get("page_problems") or {}).items():  # the writer's own record (dossier.py page_json)
        probs.append({"what": "a page file couldn't be written cleanly", "detail": f"{k}: {str(v)[:120]}", "key": f"writer|{k}"})
    dd = os.path.join(docs, "dossiers")
    for t in lineup:
        p = os.path.join(dd, f"{t}.json")
        if not os.path.exists(p):
            probs.append({"what": f"{t}'s stock file is missing", "detail": p, "key": f"missing|{t}"})
            continue
        try:
            d = json.loads(open(p).read(), parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))
        except Exception as e:
            probs.append({"what": f"{t}'s stock file can't be read by a browser", "detail": f"{type(e).__name__}: {str(e)[:80]}",
                          "key": f"parse|{t}"})
            continue
        snap = ((d.get("sections") or {}).get("Snapshot") or {}) if isinstance(d, dict) else {}
        if not snap:
            probs.append({"what": f"{t}'s page has no snapshot", "detail": "the Snapshot section is empty", "key": f"snapshot|{t}"})
    for name in ("lab.json", "feed_archive.json"):
        p = os.path.join(docs, name)
        if os.path.exists(p):
            try:
                json.loads(open(p).read(), parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))
            except Exception as e:
                probs.append({"what": f"{name} can't be read by a browser", "detail": f"{type(e).__name__}: {str(e)[:80]}",
                              "key": f"parse|{name}"})
    if market_hours:
        at = _f(st.get("dossier_at"))
        if at and now.timestamp() - at > 2 * 3600:
            probs.append({"what": "the stock pages haven't been rebuilt for 2+ hours", "detail": f"last build {dt.datetime.fromtimestamp(at):%H:%M}",
                          "key": "stale|dossiers"})
        gf = st.get("git_fail_since")  # the page is published by the bot's GitHub saves: failing saves = a stale page
        try:
            gft = dt.datetime.fromtimestamp(float(gf)) if isinstance(gf, (int, float)) else dt.datetime.strptime(str(gf)[:16], "%Y-%m-%d %H:%M")
            if gf and (now.replace(tzinfo=None) - gft).total_seconds() > 2 * 3600:
                probs.append({"what": "the page hasn't been published for 2+ hours (the GitHub saves are failing)",
                              "detail": f"failing since {gft:%H:%M}", "key": "stale|page"})
        except Exception:
            pass
    return probs


def page_tick(st, now, docs=None, cfg=None, alert=None):
    """Every 30 minutes from 9:30 AM to 4:30 PM on trading days: record today's page problems (deduped). A problem still
    there at two checks in a row (30+ minutes) alerts Faudel once that day; one that clears by itself only goes in the note."""
    pc = st.setdefault("page_check", {})
    today = str(now.date())
    if pc.get("day") != today:
        pc.clear()
        pc.update(day=today, problems=[])
    if pc.get("t") and now.timestamp() - pc["t"] < PAGE_EVERY_MIN * 60:
        return None
    if not (dt.time(9, 30) <= now.time() <= dt.time(16, 30)):
        return None
    pc["t"] = now.timestamp()
    lineup, _ = universe(cfg or {}, st)
    probs = page_problems(st, docs or os.path.join(ROOT, "docs"), now, lineup, dt.time(9, 30) <= now.time() < dt.time(16, 0))
    have = {p["key"] for p in pc["problems"]}
    for p in probs:
        if p["key"] not in have:
            pc["problems"].append({**p, "first_seen": now.strftime("%H:%M")})
    streak = pc.setdefault("streak", {})
    for k in list(streak):
        if k not in {p["key"] for p in probs}:
            del streak[k]
    for p in probs:
        streak[p["key"]] = streak.get(p["key"], 0) + 1
        if streak[p["key"]] == 2 and alert:
            alert(f"page:{p['key']}", "Page problem", f"{p['what']} (since {next((x['first_seen'] for x in pc['problems'] if x['key'] == p['key']), '?')}; "
                  f"{p.get('detail', '')[:100]})")
    pc["now"] = [p["key"] for p in probs]
    return probs


def _mentions(feed, t, since):
    return [f for f in feed or [] if t in (f.get("tickers") or []) and str(f.get("t") or "") >= since
            and f.get("who") not in SELF_POSTERS]


def surprises(s, lineup, calls, feed, radar_spots, today, prev_day):
    """Big moves in lineup stocks the team didn't see coming. [{ticker, day_pct, x, why}]"""
    out = []
    since = f"{prev_day} 00:00"
    for t in lineup:
        v = s.get(t)
        if not v or v["x"] < BIG_X:
            continue
        up = v["day_pct"] > 0
        recent = [c for c in calls or [] if c.get("ticker") == t and str(c.get("date", "")) >= str(prev_day)]
        same = [c for c in recent if (c.get("direction") == "up") == up]
        other = [c for c in recent if (c.get("direction") == "up") != up]
        said = _mentions(feed, t, since)
        spot = next((sp for sp in radar_spots or [] if str(sp.get("date")) == str(today)
                     and t in (sp.get("tickers") or [sp.get("ticker")])), None)
        if same:
            continue
        if other:
            why = f"the team called it {'down' if up else 'up'} ({', '.join(sorted({c.get('role', '?') for c in other}))})"
        elif not said:
            why = "no call, alert or note mentioned it in the two sessions before"
        else:
            continue
        out.append({"ticker": t, "day_pct": v["day_pct"], "x": v["x"], "why": why,
                    "radar": (spot or {}).get("cause") or ((spot or {}).get("status") if spot else None)})
    return sorted(out, key=lambda m: -m["x"])


def caught(st, s, own, trades, today):
    """The best green we caught today: a trade closed today in profit, else a held stock's best up-day."""
    best = None
    for x in trades or []:
        if str(x.get("exit_time") or "")[:10] == str(today) and (_f(x.get("pnl")) or 0) > 0:
            if best is None or (_f(x.get("ret")) or 0) > best["pct"]:
                best = {"ticker": x.get("ticker"), "pct": _f(x.get("ret")) or 0, "what": f"sold for {(_f(x.get('ret')) or 0):+.1f}% ({x.get('setup')})"}
    if best:
        return best
    for t in own:
        v = s.get(t)
        if v and v["day_pct"] > 0 and (best is None or v["day_pct"] > best["pct"]):
            best = {"ticker": t, "pct": v["day_pct"], "what": f"held it on a {v['day_pct']:+.1f}% day"}
    return best


def exit_test():
    """The rebound-exit test's verdict, if it has run (research/round114_rebound_exits.json)."""
    try:
        d = json.load(open(os.path.join(ROOT, "research", "round114_rebound_exits.json")))
        return {"date": str(d.get("written", ""))[:10], "trials": d.get("trials"),
                "passed": ", ".join(f"{p['setup']} {p['exit']}" for p in d.get("passed") or [])}
    except Exception:
        return None


def route(kind, rec, history_n=0):
    """Where a miss goes, decided in code: (destination, plain words)."""
    if kind == "sold_early":
        done = exit_test()
        if done:
            if done["passed"]:
                return "test", f"the exit test found a better exit ({done['passed']}); it goes through the usual gates"
            return "nothing", (f"already tested {done['date']}: none of {done['trials']} trailing or split exits beat today's; "
                               "a re-test comes if early sales keep piling up")
        return "test", "the exit test (trailing stop and split vs the +10% target)"
    if kind == "missed_winner":
        return "test", f"grading the {rec.get('who', 'skipper')}'s skips on its whole history"
    if kind == "page_broken":
        return "fix", "page fix (alerted to the engineer)"
    if kind == "surprise":
        seen = str(rec.get("radar") or "").lower()
        if rec.get("handed") or seen.startswith("handed over"):  # under the Radar's own bar, so it never looked (Dec 5 2026)
            return "radar", "no cause found and under the Radar's own bar: handed to the Radar Scout, which looks it up at its next 4:20 PM sweep"
        if seen.startswith("not investigated"):
            return "nothing", "no cause found: the Radar's look-ups for the day were used up, so it wasn't looked up"
        if seen and seen not in ("not found", "cause not found"):
            return "test", "source check: did one of our sources carry the cause before the move?"
        return "nothing", "the Radar looked it up and found no cause; it takes one second look, then it stays logged as unexplained"
    if kind == "missed_mover":
        if history_n >= 2:
            return "test", "third time in 4 weeks: the Hunter tests whether a rule would have caught moves like it"
        return "nothing", "a one-off so far; it becomes a test if it repeats"
    return "nothing", ""


def review(st, cfg, today, now, closes, bars, docs=None, paths=None):
    """The day's misses, routed. closes: adjusted closes (dates x tickers) ending today; bars: {t: {low, high, close}};
    paths: today's 5-minute bars for the stocks whose setups were skipped."""
    lineup, field = universe(cfg, st)
    own = owned(st)
    s = stats(closes, today)
    prices = {t: v["close"] for t, v in s.items()}
    for t, b in (bars or {}).items():
        if _f(b.get("close")):
            prices[t] = _f(b["close"])
    trades = (st.get("book") or {}).get("trades") or []
    prev_day = str(closes.index[-2].date()) if closes is not None and len(closes) >= 2 else str(today - dt.timedelta(days=1))
    import failures
    hist = {}
    for x in failures.recent(28, today):
        if x["kind"] == "missed_mover":
            for t in x.get("tickers") or []:
                hist[t] = hist.get(t, 0) + (x.get("day") != str(today))
    rev = {"date": str(today), "at": now.strftime("%H:%M"), "lineup": lineup,
           "movers": movers(s, own, field)[:12],
           "sold_early": sold_early(trades, prices, today),
           "skipped": skipped(st.get("setup_log"), bars or {}, today, paths),
           "page": list((st.get("page_check") or {}).get("problems") or []) if (st.get("page_check") or {}).get("day") == str(today)
           else page_problems(st, docs or os.path.join(ROOT, "docs"), now, lineup, False),
           "surprises": surprises(s, lineup, st.get("calls"), st.get("feed"), (st.get("news_radar") or {}).get("spots"), today, prev_day),
           "caught": caught(st, s, own, trades, today), "priced": len(s)}
    for m in rev["movers"]:
        m["route"] = route("missed_mover", m, hist.get(m["ticker"], 0))
    for m in rev["sold_early"]:
        m["route"] = route("sold_early", m)
    for m in rev["skipped"]:
        if m.get("miss"):
            m["route"] = route("missed_winner", m)
    for m in rev["page"]:
        m["route"] = route("page_broken", m)
    for m in rev["surprises"]:
        if m.get("radar") is None:  # the radar has no spot for it (under its own bar): hand it over, so the route is true (Dec 5 2026)
            try:
                import radar
                spy_pct = (s.get("SPY") or {}).get("day_pct") or 0.0
                radar.hand_over(st, m["ticker"], today, m["day_pct"], m["day_pct"] - spy_pct)
                m["handed"] = True
            except Exception as e:
                print("misses: hand to radar", type(e).__name__, str(e)[:120])
        m["route"] = route("surprise", m)
    return rev


def biggest(rev, n=3):
    """The n biggest misses across kinds, one line each, by the money-ish size of the miss."""
    items = []
    for m in rev["sold_early"]:
        items.append((m["after_pct"] + 5, "sold_early", m["ticker"],
                      f"{m['ticker']}: sold {m['exit_day'][5:]} at ${m['exit']:g} ({str(m.get('setup') or '').replace('_', ' ')}), now ${m['now']:g} ({m['after_pct']:+.1f}%)", m["route"]))
    for m in rev["skipped"]:
        if m.get("miss"):
            items.append((m["gain_pct"] + 4, "missed_winner", m["ticker"],
                          f"{m['ticker']}: {m['who']} skipped its ${m['entry']:g} setup {m['times']}x; it {m['verdict']}", m["route"]))
    for m in rev["movers"]:
        size = m["day_pct"] if m["why_big"] == "day" else (m.get("week_pct") or 0) / 2
        line = (f"{m['ticker']}: {m['day_pct']:+.1f}% today ({m['x']}x its usual move" + (f", {m['week_pct']:+.1f}% this week" if m.get("week_pct") else "") + "), not owned"
                if m["why_big"] == "day" else
                f"{m['ticker']}: {m['week_pct']:+.1f}% over 5 sessions ({m['day_pct']:+.1f}% today), not owned")
        items.append((size, "missed_mover", m["ticker"], line, m["route"]))
    for m in rev["surprises"]:
        items.append((abs(m["day_pct"]), "surprise", m["ticker"], f"{m['ticker']} {m['day_pct']:+.1f}% surprise: {m['why']}", m["route"]))
    items.sort(key=lambda i: -i[0])
    out, seen = [], set()
    for size, kind, t, line, r in items:
        if t and (t, kind) in seen:
            continue
        seen.add((t, kind))
        out.append({"kind": kind, "ticker": t, "line": line, "goes_to": r[0], "how": r[1]})
        if len(out) == n:
            break
    return out


def log_failures(rev, today):
    """Every miss into the failure log (deduped by kind + key). Returns {kind: new count}."""
    import failures
    d = failures._load()
    new = {}

    def add(kind, *a, **k):
        if failures.log(kind, *a, d=d, **k):
            new[kind] = new.get(kind, 0) + 1
    for m in rev["movers"]:
        add("missed_mover", f"own {m['ticker']} or have a rule that catches moves like this",
            f"{m['day_pct']:+.1f}% today ({m['x']}x usual)" + (f", {m['week_pct']:+.1f}% in 5 sessions" if m.get("week_pct") else ""),
            m["route"][1], tickers=[m["ticker"]], tags=[m["why_big"]], key=f"mm|{m['ticker']}|{today}", day=today)
    for m in rev["sold_early"]:
        add("sold_early", f"{m['ticker']} {m.get('setup')} exit at ${m['exit']:g} on {m['exit_day']} catches most of the move",
            f"now ${m['now']:g}, {m['after_pct']:+.1f}% above the exit after {m['sessions']} sessions", m.get("why_out", ""),
            tickers=[m["ticker"]], tags=[m.get("setup")], key=f"se|{m['ticker']}|{m['exit_day']}|{m['exit']}", day=today)
    for m in rev["skipped"]:
        if m.get("miss"):
            add("missed_winner", f"{m['who']} skipping the {m['ticker']} ${m['entry']:g} setup ({m['times']}x) was right",
                m["verdict"], m["why"], tickers=[m["ticker"]], tags=["level_skip", m["who"]], key=f"sk|{m['ticker']}|{today}", day=today)
    for m in rev["page"]:
        add("page_broken", "every page file opens in a browser and shows its data", m["what"], m.get("detail", ""),
            tags=["page"], key=f"pg|{m['key']}|{today}", day=today)
    for m in rev["surprises"]:
        add("surprise", f"the team sees {m['ticker']}'s move coming", f"{m['day_pct']:+.1f}% ({m['x']}x usual)", m["why"],
            tickers=[m["ticker"]], tags=["surprise"], key=f"su|{m['ticker']}|{today}", day=today)
    failures._save(d)
    return new


def page_lines(rev, n=3):
    return [f"Page: {m['what']}. Goes to: fix." for m in rev.get("page") or []][:n]


def template(rev, top):
    lines = [f"What we missed today ({rev['date']})"]
    if not top and not rev.get("page"):
        lines.append("Nothing worth flagging: no big unowned up-moves, no early sales, no costly skips, the page was clean.")
    for i, m in enumerate(top, 1):
        lines.append(f"{i}. {m['line']}. Goes to: {m['goes_to']} ({m['how']}).")
    lines += page_lines(rev)
    c = rev.get("caught")
    if c:
        lines.append(f"Green we caught: {c['ticker']} {c['what']}.")
    return "\n".join(lines)


def note(rev, desk=None):
    """(text, tickers). The fast model rewrites the template in plain words; the facts and routes stay as given."""
    top = biggest(rev)
    base = template(rev, top)
    tickers = sorted({m["ticker"] for m in top if m.get("ticker")} | ({rev["caught"]["ticker"]} if rev.get("caught") else set()))
    if desk is None or not getattr(desk, "available", False):
        return base, tickers
    try:
        out = desk.ask("misses", "fast",
                       "Misses Review. Write the owner's short evening note 'What we missed today' from the facts given. "
                       "Keep every number, ticker and destination exactly as given; add nothing that isn't in the facts. "
                       "Three numbered misses (or fewer if fewer are given), each ending with where it goes (a test, a fix, "
                       "or nothing), then any page problems (each goes to a fix), then one line on a green we caught. "
                       "Plain words, under 120 words, no hype. "
                       'Do not add a "call". {"say":"the note"}',
                       {"draft": base, "misses": top, "page_problems": page_lines(rev), "green_caught": rev.get("caught")},
                       max_tokens=450, post=False)
        say = str((out or {}).get("say") or "").strip()
        if say and all(m["ticker"] in say for m in top if m.get("ticker")) and (not rev.get("page") or "page" in say.lower()):
            return say[:1100], tickers
    except Exception as e:
        print("misses note", type(e).__name__, str(e)[:120])
    return base, tickers


def fetch_closes(tickers, days=130):
    """(adjusted closes DataFrame, today's raw bars {t: {low, high, close}}) from Alpaca's official daily bars."""
    import pandas as pd
    import officialdaily
    cl = officialdaily._client()
    end = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=16)
    start = end - dt.timedelta(days=days)
    adj = officialdaily._bars(cl, sorted(set(tickers)), start, end, True)
    raw = officialdaily._bars(cl, sorted(set(tickers)), end - dt.timedelta(days=6), end, False)
    closes = pd.DataFrame({t: df["close"] for t, df in adj.items()}).sort_index()
    closes.index = pd.to_datetime(closes.index)
    bars = {}
    for t, df in raw.items():
        if len(df):
            r = df.iloc[-1]
            bars[t] = {"day": str(df.index[-1]), "low": float(r["low"]), "high": float(r["high"]), "close": float(r["close"])}
    return closes, bars


SKIPS = os.path.join(ROOT, "memory", "skip_grades.json")


def _tstat(xs):
    n = len(xs)
    if n < 2:
        return None
    m = sum(xs) / n
    sd = (sum((x - m) ** 2 for x in xs) / (n - 1)) ** 0.5
    return round(m / (sd / n ** 0.5), 2) if sd > 0 else None


def _eval_daily(items, today, load=None):
    """Grade decisions 8 sessions on from official daily bars, like run.py's evaluator: the resting buy fills when a day's
    low reaches the entry, then the stop is checked before the target each day; otherwise the 8th close."""
    todo = [x for x in items if x.get("ret") is None and not x.get("graded") and x.get("entry")
            and str(x["date"]) <= str(today - dt.timedelta(days=12))]
    if not todo:
        return 0
    if load is None:
        import officialdaily
        load = officialdaily.load
    tks = sorted({x["t"] for x in todo})
    a = min(x["date"] for x in todo)
    lo, hi, cl = load(tks, a, today, "low"), load(tks, a, today, "high"), load(tks, a, today, "close")
    n = 0
    for x in todo:
        if x["t"] not in cl:
            continue
        after = cl[x["t"]].dropna()
        after = after[after.index > str(x["date"])]
        if len(after) < 8:
            continue
        filled, res = False, None
        for day in after.index[:8]:
            l_, h_ = lo[x["t"]].get(day), hi[x["t"]].get(day)
            if not filled:
                if l_ is not None and l_ <= x["entry"]:
                    filled = True
                    if x.get("stop") and l_ <= x["stop"]:
                        res = x["stop"] / x["entry"] - 1
                        break
                continue
            if x.get("stop") and l_ is not None and l_ <= x["stop"]:
                res = x["stop"] / x["entry"] - 1
                break
            if x.get("target") and h_ is not None and h_ >= x["target"]:
                res = x["target"] / x["entry"] - 1
                break
        x["graded"], x["fill"] = True, filled
        if filled:
            x["ret"] = round((res if res is not None else after.iloc[7] / x["entry"] - 1) * 100, 2)
        n += 1
    return n


FALSE_GATE_FROM = "2026-11-29"  # from Nov 29 the code pauses level buys itself while the basket gate is shut and asks no
# agent (decision "PAUSED"), so an agent's skip that blames a closed gate was made while the gate was open: a skip on a
# false premise (Night Shift round 137: 85 of them Nov 30-Dec 2, from old lessons). Re-graded as process misses.


def false_gate_premise(x):
    import agents
    return (x.get("decision") not in ("ARM", "PAUSED") and str(x.get("date") or "") >= FALSE_GATE_FROM
            and bool(agents.GATE_CLOSED_RX.search(str(x.get("reason") or ""))))


def grade_skips(st, today, load=None):
    """Were the skips right? Every setup decision is kept in memory/skip_grades.json, one per stock, day and entry (the
    hourly repeats of one setup are one bet), so the record isn't limited by the state's 500-line log. Each is graded 8
    sessions on from official daily bars (stop first). Per decider: how the skipped setups that would have filled did,
    averaged per day first, in both halves of the record, against the luck bar of the agent_skips family. A skipper whose
    skips made money (t at or above the bar, both halves positive) is costing us: that is reported (Saturday report,
    rewrite queue). Returns the grades."""
    try:
        d = json.load(open(SKIPS))
    except Exception:
        d = {"items": {}}
    for s in st.get("setup_log") or []:
        k = f"{s.get('ticker')}|{s.get('date')}|{s.get('entry')}"
        if k in d["items"] or not s.get("ticker") or not s.get("date"):
            continue
        d["items"][k] = {"t": s.get("ticker"), "date": s.get("date"), "time": s.get("time"), "decision": s.get("decision"),
                         "entry": _f(s.get("entry")), "stop": _f(s.get("stop")), "target": _f(s.get("target")),
                         "fill": bool(s.get("would_fill")) if s.get("evaluated") else None,
                         "ret": s.get("would_ret_pct") if s.get("evaluated") else None,
                         "graded": bool(s.get("evaluated")), "reason": str(s.get("reason") or "")[:100]}
    for x in d["items"].values():
        if false_gate_premise(x):
            x["premise"] = "false: the gate was open"
    try:
        _eval_daily(list(d["items"].values()), today, load)
    except Exception as e:
        print("skip grades: daily evaluation", type(e).__name__, str(e)[:120])
    os.makedirs(os.path.dirname(SKIPS), exist_ok=True)
    json.dump(d, open(SKIPS + ".tmp", "w"), indent=0)
    os.replace(SKIPS + ".tmp", SKIPS)
    groups = {"Level Analyst (SKIP)": lambda x: x["decision"] not in ("ARM", "PAUSED"),
              "Level Analyst skips on a false premise (gate was open)": lambda x: str(x.get("premise", "")).startswith("false"),
              "basket rule (PAUSED)": lambda x: x["decision"] == "PAUSED", "taken (ARM)": lambda x: x["decision"] == "ARM"}
    n_trials = 2  # two deciders graded: the agent and the rule (the false-premise group is a slice of the agent's skips)
    bar = round(max(2.0, (2 * math.log(n_trials)) ** 0.5), 2)
    out = {"at": str(today), "bar": bar, "family": "agent_skips", "decisions": len(d["items"]), "groups": {}}
    for name, keep in groups.items():
        xs = [x for x in d["items"].values() if keep(x) and x.get("fill") and x.get("ret") is not None]
        days = {}
        for x in xs:
            days.setdefault(x["date"], []).append(x["ret"])
        per_day = [sum(v) / len(v) for _, v in sorted(days.items())]
        half = len(per_day) // 2
        g = {"would_fill": len(xs), "days": len(per_day), "waiting": sum(1 for x in d["items"].values() if keep(x) and not x.get("graded")),
             "avg_pct": round(sum(per_day) / len(per_day), 2) if per_day else None, "t": _tstat(per_day),
             "first_half_pct": round(sum(per_day[:half]) / half, 2) if half else None,
             "second_half_pct": round(sum(per_day[half:]) / (len(per_day) - half), 2) if per_day[half:] else None}
        if name != "taken (ARM)" and g["days"] >= 20 and g["t"] is not None:
            both_up = (g["first_half_pct"] or 0) > 0 and (g["second_half_pct"] or 0) > 0
            both_down = (g["first_half_pct"] or 0) < 0 and (g["second_half_pct"] or 0) < 0
            g["verdict"] = ("its skips made money: it is costing us" if g["t"] >= bar and both_up else
                            "its skips lost money: it is saving us" if g["t"] <= -bar and both_down else "not clear yet")
        else:
            g["verdict"] = f"too few graded days ({g['days']} of 20)" if name != "taken (ARM)" else ""
        out["groups"][name] = g
    fp = [x for x in d["items"].values() if str(x.get("premise", "")).startswith("false")]
    out["false_premise"] = {"skips": len(fp), "would_fill": sum(1 for x in fp if x.get("fill")),
                            "waiting": sum(1 for x in fp if not x.get("graded")), "by_day": {}}
    for x in fp:
        out["false_premise"]["by_day"][x["date"]] = out["false_premise"]["by_day"].get(x["date"], 0) + 1
    st["skip_grades"] = out
    return out


def fetch_paths(tickers, day):
    """{t: [(HH:MM, low, high, close)]} today's regular-session 5-minute bars from Alpaca (SIP, 15+ minutes old)."""
    if not tickers:
        return {}
    from zoneinfo import ZoneInfo
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame, TimeFrameUnit
    from alpaca.data.enums import DataFeed
    import officialdaily
    et = ZoneInfo("America/New_York")
    start = dt.datetime.combine(day, dt.time(9, 30), tzinfo=et)
    end = min(dt.datetime.combine(day, dt.time(16, 0), tzinfo=et), dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=16))
    req = StockBarsRequest(symbol_or_symbols=sorted(set(tickers)), timeframe=TimeFrame(5, TimeFrameUnit.Minute),
                           start=start, end=end, feed=DataFeed.SIP)
    df = officialdaily._client().get_stock_bars(req).df
    out = {}
    if df is None or df.empty:
        return out
    df = df.reset_index()
    for s, g in df.groupby("symbol"):
        rows = []
        for _, r in g.sort_values("timestamp").iterrows():
            ts = r["timestamp"].tz_convert(et) if hasattr(r["timestamp"], "tz_convert") else r["timestamp"]
            hm = ts.strftime("%H:%M")
            if "09:30" <= hm < "16:00":
                rows.append((hm, float(r["low"]), float(r["high"]), float(r["close"])))
        out[s] = rows
    return out


def tick(st, cfg, now, trading_day, desk=None, post=None, alert=None, fetch=None, docs=None, fetch_path=None):
    """Once a day at/after 4:30 PM on trading days. Returns the review when it ran."""
    mv = st.setdefault("misses", {})
    today = now.date()
    if not trading_day or now.time() < REVIEW_AT or mv.get("day") == str(today) or not (cfg.get("misses") or {}).get("enabled", True):
        return None
    tries = mv.get("tries") if mv.get("tries_day") == str(today) else 0
    if mv.get("tries_day") == str(today) and now.timestamp() - (mv.get("tried_t") or 0) < 1800:
        return None  # a failed or too-early try waits 30 minutes
    mv.update(tries_day=str(today), tries=(tries or 0) + 1, tried_t=now.timestamp())
    lineup, field = universe(cfg, st)
    try:
        closes, bars = (fetch or fetch_closes)(field + ["SPY"])
        bars = {t: b for t, b in bars.items() if str(b.get("day", today))[:10] == str(today)}
    except Exception as e:
        import secrets_guard
        mv["error"] = secrets_guard.scrub(f"{type(e).__name__}: {e}")[:200]
        if mv["tries"] >= 4 and alert:
            alert("misses:prices", "Misses review couldn't get prices", mv["error"])
        return None
    have_today = closes is not None and len(closes) and str(closes.index[-1].date()) == str(today)
    if not have_today and mv["tries"] < 4:
        return None  # today's bars aren't out yet: try again in 30 minutes
    mv["day"] = str(today)
    skip_t = sorted({e.get("ticker") for e in st.get("setup_log") or [] if str(e.get("date")) == str(today)
                     and e.get("decision") not in (None, "ARM") and e.get("ticker")})
    try:
        paths = (fetch_path or fetch_paths)(skip_t, today)
    except Exception as e:
        print("misses: intraday path", type(e).__name__, str(e)[:120])
        paths = {}
    rev = review(st, cfg, today, now, closes, bars, docs, paths)
    rev["logged"] = log_failures(rev, today)
    try:
        grade_skips(st, today)
    except Exception as e:
        print("misses: skip grades", type(e).__name__, str(e)[:120])
    text, tickers = note(rev, desk)
    rev["note"] = text
    mv["last"] = {k: rev[k] for k in ("date", "at", "logged", "note", "priced")}
    mv["last"]["counts"] = {k: len(rev[k]) for k in ("movers", "sold_early", "skipped", "page", "surprises")}
    hist = mv.setdefault("history", [])
    hist.append({"date": rev["date"], **mv["last"]["counts"], "costly_skips": sum(1 for m in rev["skipped"] if m.get("miss"))})
    del hist[:-60]
    if post:
        top = biggest(rev, 1)
        post(text, tickers, {"big": "WHAT WE MISSED", "sub": top[0]["line"][:80] if top else "nothing worth flagging today"})
    st["misses_view"] = {"date": rev["date"], "note": text, "top": biggest(rev), "caught": rev.get("caught"),
                         "skipped": [{k: m.get(k) for k in ("ticker", "times", "who", "verdict")} for m in rev["skipped"]][:10],
                         "sold_early": [{k: m.get(k) for k in ("ticker", "exit", "exit_day", "now", "after_pct", "setup")} for m in rev["sold_early"]][:10],
                         "movers": [{k: m.get(k) for k in ("ticker", "day_pct", "x", "week_pct")} for m in rev["movers"]][:10]}
    return rev
