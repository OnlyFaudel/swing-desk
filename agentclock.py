"""Every agent's schedule, on its card (Faudel, Dec 2 2026: "several agents look dead on the agent list (Radar Scout since
Nov 30, Postmortem since Dec 1). Make schedules visible").

1. Each agent's card shows when it runs next, or what wakes it, and the last time it checked, even when it had nothing to
   post. A check is seen from the job's own marks (the daily flag it sets, the timestamp of its last look), the agent's
   AI calls and its posts; scan() notes the minute each new mark appears.
2. An agent that misses its schedule alerts Faudel and the Improver (once per miss). Jobs the watchdog already covers
   (watchdog.py: it alerts and retries) aren't alerted twice; the watchdog now tells the Improver too.
3. Trigger-only agents (Radar Scout, Postmortem) log how often they checked and how often they woke, day by day, for the
   Improver's test of whether they wake often enough (state "agent_clock" "days").
"""
import datetime as dt
import re
import time

# when: "trading" (weekdays the market is open), "weekdays", "all", or a list of weekdays (0 = Monday).
# A daily entry is late once "due" passes without its mark; a periodic one when its last look is older than every + grace.
AGENTS = {
    "chief": {"runs": "trading days: the 7 AM check-in, the 9:00 meeting and the lineup; a huddle when the market moves",
              "entries": [{"key": "premarket:{d}", "at": "07:00", "due": "07:30", "days": "trading", "label": "the 7 AM check-in"},
                          {"key": "@morning_prep", "at": "09:00", "due": "09:20", "days": "trading", "label": "the 9:00 meeting"}],
              "wakes": "a big market move (huddle) or your post"},
    "exec": {"runs": "every minute in the session: places, fills and stops orders",
             "entries": [{"stamp": "last_cycle", "every": 5, "grace": 25, "window": ("09:35", "16:00"), "days": "trading",
                          "label": "the order checks in the session", "watch": True}]},
    "officer": {"runs": "trading days after the close: books vs the broker (4:10 PM) and the evening review",
                "entries": [{"key": "reconcile:{d}", "at": "16:10", "due": "17:10", "days": "trading", "label": "the 4:10 PM books check"}]},
    "nowcast": {"runs": "trading days at 7 AM: what Asia's close says about our open",
                "entries": [{"key": "premarket:{d}", "at": "07:00", "due": "07:30", "days": "trading", "label": "the 7 AM read of Asia"}]},
    "drift": {"runs": "Fridays at 4:45 PM: live results against the research",
              "entries": [{"key": "@weekly_review", "at": "16:45", "due": "16:45", "days": [4], "label": "the Friday drift check"}]},
    "watchdog": {"runs": "every cycle: checks that every scheduled job and agent ran",
                 "entries": [{"stamp": "last_cycle", "every": 30, "grace": 40, "window": ("00:00", "23:59"), "days": "all", "label": "its cycle",
                              "watch": True}]},
    "nightwatch": {"runs": "trading days 4:20-8 PM, every 20 minutes: after-hours moves",
                   "entries": [{"prefix": "nightwatch", "every": 20, "grace": 30, "window": ("16:40", "20:00"), "days": "trading",
                                "label": "the after-hours checks"}]},
    "gate": {"runs": "trading days at 5:40 PM: the records and the promotion gate",
             "entries": [{"key": "records:{d}", "at": "17:40", "due": "19:00", "days": "trading", "label": "the 5:40 PM records check"}]},
    "shadow": {"runs": "trading days after the close: practice trades on 52 stocks, in the evening review",
               "entries": [{"key": "@review_done", "at": "16:05", "due": "16:40", "days": "trading", "label": "the evening review"}]},
    "options": {"runs": "trading days 3:45-6 PM: saves every option price",
                "entries": [{"key": "options_full_rest:{d}", "at": "16:10", "due": "18:30", "days": "trading", "label": "the after-close option chains"}]},
    "scout": {"runs": "every cycle: scores each new headline as it arrives",
              "entries": [{"stamp": "last_cycle", "every": 30, "grace": 40, "window": ("00:00", "23:59"), "days": "all", "label": "the news check",
                           "watch": True}],
              "wakes": "a new headline about our stocks"},
    "investigator": {"runs": "daily at 6 PM: the results reader; and whenever the scout rates a headline important",
                     "entries": [{"key": "earnread:{d}", "at": "18:00", "due": "18:00", "days": "all", "label": "the 6 PM results reader"}],
                     "wakes": "an important headline or a results release"},
    "filings": {"runs": "with the news, every cycle", "wakes": "a new SEC filing from one of our companies"},
    "level": {"runs": "through the session: judges each support level", "wakes": "a stock reaching a support zone"},
    "technical": {"runs": "trading days at the 9:00 meeting",
                  "entries": [{"key": "@morning_prep", "at": "09:00", "due": "09:20", "days": "trading", "label": "the 9:00 meeting"}]},
    "pm": {"runs": "trading days: the 9:30 orders, the 2 PM team session, the 3 PM stance; any material news",
           "entries": [{"key": "@morning_done", "at": "09:31", "due": "09:50", "days": "trading", "label": "the orders at the open"},
                       {"key": "team_session:{d}:14:00", "at": "14:00", "due": "14:45", "days": "trading", "label": "the 2 PM team session"}],
           "wakes": "material news or your post"},
    "core": {"runs": "off while the core holding is 0% (until the 2011-2020 test runs on Tiingo prices)"},
    "review": {"runs": "trading days after the close; Fridays the mistakes review (5 PM) and the Nuclear Weekly (5:30 PM)",
               "entries": [{"key": "@review_done", "at": "16:05", "due": "16:40", "days": "trading", "label": "the evening review"},
                           {"key": "mistakes:{d}", "at": "17:00", "due": "17:00", "days": [4], "label": "the Friday mistakes review"}],
               "wakes": "a mistake as it happens (instant review)"},
    "macro": {"runs": "trading days at the 7 AM check-in and the 9:00 meeting",
              "entries": [{"key": "@morning_prep", "at": "09:00", "due": "09:20", "days": "trading", "label": "the 9:00 meeting"}]},
    "questioner": {"runs": "every 2 hours, 7 AM-9 PM, every day: asks what nobody noticed; and checks your claims before the team answers",
                   "entries": [{"prefix": "questioner", "every": 120, "grace": 45, "window": ("07:30", "21:30"), "days": "all",
                                "label": "the 2-hourly question"}],
                   "wakes": "your post (fact check)"},
    "optspec": {"runs": "trading days at 3:45 PM: marks the option ideas",
                "entries": [{"key": "optmark:{d}", "at": "15:45", "due": "16:30", "days": "trading", "label": "the 3:45 PM option marks"}]},
    "engineer": {"runs": "weekday evenings at 5:30 PM: the licensing calendar; plant and licensing news as it comes",
                 "entries": [{"key": "lic_track:{d}", "at": "17:30", "due": "18:30", "days": "weekdays", "label": "the 5:30 PM licensing check"}],
                 "wakes": "plant, fuel or licensing news"},
    "whale": {"runs": "trading days at the 9:00 meeting: options flow, short volume, insiders",
              "entries": [{"key": "@morning_prep", "at": "09:00", "due": "09:20", "days": "trading", "label": "the 9:00 meeting"}]},
    "crowd": {"runs": "trading days at the 9:00 meeting: what retail and analysts say",
              "entries": [{"key": "@morning_prep", "at": "09:00", "due": "09:20", "days": "trading", "label": "the 9:00 meeting"}]},
    "risk": {"runs": "before every buy; trading days at 9:30; Sundays at 5 PM the red team",
             "entries": [{"key": "redteam:{d}", "at": "17:00", "due": "17:30", "days": [6], "label": "the Sunday red team"}],
             "wakes": "every buy before it's placed"},
    "auditor": {"runs": "Saturdays at 9 AM: the scorecard and the Saturday report",
                "entries": [{"key": "saturday_report:{d}", "at": "09:00", "due": "10:30", "days": [5], "label": "the Saturday report"}]},
    "strategist": {"runs": "Fridays at 4:45 PM: the weekly theses",
                   "entries": [{"key": "@weekly_review", "at": "16:45", "due": "16:45", "days": [4], "label": "the Friday weekly review"}]},
    "jackpot": {"runs": "trading days at 4:30 PM: the thesis bets",
                "entries": [{"key": "jackpot_eve:{d}", "at": "16:30", "due": "17:30", "days": "trading", "label": "the 4:30 PM thesis check"}]},
    "postmortem": {"runs": "only when a trade closes; it watches for closed trades every cycle",
                   "entries": [{"stamp": "last_cycle", "every": 30, "grace": 40, "window": ("00:00", "23:59"), "days": "all",
                                "label": "the closed-trade watch", "watch": True}],
                   "wakes": "a closed trade", "trigger_only": True},
    "researcher": {"runs": "Saturdays at 10 AM the research session; every evening the notebook; your questions as they come",
                   "entries": [{"key": "research:{d}", "at": "10:00", "due": "11:00", "days": [5], "label": "the Saturday research session"}],
                   "wakes": "a question for the research team"},
    "hunter": {"runs": "trading days at 5:05 PM and Saturdays at 11 AM: the Pattern Lab",
               "entries": [{"key": "pattern_lab:{d}", "at": "17:05", "due": "18:30", "days": "trading", "label": "the 5:05 PM Pattern Lab"}]},
    "social": {"runs": "every 15 minutes, around the clock",
               "entries": [{"stamp": "social.last_run", "every": 15, "grace": 45, "window": ("00:00", "23:59"), "days": "all",
                            "label": "the 15-minute listen"}]},
    "radar": {"runs": "trading days at 4:20 PM: big moves our news didn't explain; and a live check every 5-10 minutes, 4 AM-8 PM",
              "entries": [{"key": "radar:{d}", "at": "16:20", "due": "17:20", "days": "trading", "label": "the 4:20 PM sweep"},
                          {"stamp": "radar_live_at", "every": 10, "grace": 30, "window": ("04:30", "19:50"), "days": "trading",
                           "label": "the live check", "watch": True}],
              "wakes": ("a big move nothing in our news explains (6% or 2.5x its usual gap to the S&P): our 10 stocks live, plus OKLO, SMR, "
                        "NNE, LTBR and ASPI at the 4:20 PM sweep; and any surprise the misses review hands over"), "trigger_only": True},
    "misses": {"runs": "trading days at 4:30 PM: what we missed today",
               "entries": [{"key": "@misses", "at": "16:30", "due": "17:30", "days": "trading", "label": "the 4:30 PM misses review"}]},
    "improver": {"runs": "every evening: the Improver's run at 7:07 PM (cloud) and the changelog at 9 PM",
                 "entries": [{"key": "changelog:{d}", "at": "21:00", "due": "21:30", "days": "all", "label": "the 9 PM changelog"}]},
    "twin": {"runs": "trading days at 6:30 PM: marks the aggressive twin",
             "entries": [{"key": "twin:{d}", "at": "18:30", "due": "20:45", "days": "trading", "label": "the 6:30 PM mark"}]},
    "conditions": {"runs": "8:45 PM before each trading day: the Before the open post",
                   "entries": [{"key": "preopen:{d}", "at": "20:45", "due": "21:15", "days": "eve", "label": "the 8:45 PM pre-open post"}]},
    "events": {"runs": "every evening at 8:15 PM: the official calendar, its cards and graded odds",
               "entries": [{"key": "events:{d}", "at": "20:15", "due": "21:20", "days": "all", "label": "the 8:15 PM event run"}],
               "wakes": "your question about an event"},
    "sweep": {"runs": "off: switched on only when the blind-spot log shows a story our feeds missed (config radar.web_sweep)"},
}
SKIP = {"owner", "system"}
WATCHED = ("morning_done", "close_done", "review_done", "weekly_review_done")  # flags whose value changes daily


def _p(hhmm):
    h, m = map(int, hhmm.split(":"))
    return dt.time(h, m)


def _fmt(t):
    if not t:
        return None
    if isinstance(t, (int, float)):
        return dt.datetime.fromtimestamp(t, _ny()).strftime("%Y-%m-%d %H:%M")
    return str(t).replace(" ET", "")[:16]


def _ny():
    from zoneinfo import ZoneInfo
    return ZoneInfo("America/New_York")


def _days_ok(spec, d, is_holiday):
    hol = bool(is_holiday and is_holiday(d))
    if spec == "all":
        return True
    if spec == "weekdays":
        return d.weekday() < 5
    if spec == "trading":
        return d.weekday() < 5 and not hol
    if spec == "eve":  # the evening before a trading day
        n = d + dt.timedelta(days=1)
        return n.weekday() < 5 and not (is_holiday and is_holiday(n))
    return d.weekday() in spec


def _misses_done(st, d):
    """The misses review ran on day d: misses.tick's own done mark (st["misses"]["day"]) or the card's date. Until Dec 3
    this read misses_view["day"], a key nothing writes, so a review that ran still alerted as missed."""
    return (st.get("misses") or {}).get("day") == d or (st.get("misses_view") or {}).get("date") == d


def _done(st, key, d):
    if key == "@misses":
        return _misses_done(st, d)
    import watchdog
    return watchdog._done(st, key, d)


_SEEN = {}


def _flag_counts(flags):
    """How many flags each job prefix has (questioner:2026-12-02:10 -> questioner), kept in the state across restarts."""
    n = {}
    for k in flags:
        p = re.sub(r"\d+$", "", str(k).split(":")[0])
        n[p] = n.get(p, 0) + 1
    return n


def scan(st, now):
    """Call every loop: notes the minute each new job mark appears (a daily flag, a changed 'done' date, a fresh timestamp)."""
    c = st.setdefault("agent_clock", {})
    at = c.setdefault("flag_at", {})
    stamp = now.strftime("%Y-%m-%d %H:%M")
    flags = st.get("flags") or {}
    if not _SEEN:  # first look after a start: remember what's there. A run whose mark landed after the last look before
        # the restart (a code update right after the Questioner's 8:06 PM run, Dec 2) still counts, at the restart's minute:
        # the per-prefix flag counts kept in the state show which prefixes grew. Nothing counted before: nothing recorded.
        _SEEN["keys"] = set(flags)
        _SEEN["vals"] = {k: flags.get(k) for k in WATCHED}
        _SEEN["prep"] = (st.get("morning") or {}).get("prepped")
        _SEEN["stamps"] = {f"{r}|{e['stamp']}": _stamp(st, e["stamp"]) for r, a in AGENTS.items() for e in a.get("entries") or [] if e.get("stamp")}
        was, n_now = c.get("flag_n") or {}, _flag_counts(flags)
        for p, n in n_now.items():
            if n > was.get(p, n):
                at[p] = stamp
        c["flag_n"] = n_now
        c.setdefault("since", stamp)
        return
    for k in set(flags) - _SEEN["keys"]:
        p = re.sub(r"\d+$", "", str(k).split(":")[0])
        at[p] = stamp
        day = c.setdefault("days", {}).setdefault(now.strftime("%Y-%m-%d"), {})
        for role, a in AGENTS.items():
            if any(e.get("prefix") == p or str(e.get("key", "")).split(":")[0] == p for e in a.get("entries") or []):
                day.setdefault(role, {"checks": 0, "woke": 0})["checks"] += 1
    _SEEN["keys"] = set(flags)
    c["flag_n"] = _flag_counts(flags)
    day = c.setdefault("days", {}).setdefault(now.strftime("%Y-%m-%d"), {})
    for role, a in AGENTS.items():  # a periodic look (its timestamp moved) is a check too
        for e in a.get("entries") or []:
            if e.get("stamp"):
                v = _stamp(st, e["stamp"])
                k = f"{role}|{e['stamp']}"
                if v and v != _SEEN.setdefault("stamps", {}).get(k):
                    if k in _SEEN["stamps"]:
                        day.setdefault(role, {"checks": 0, "woke": 0})["checks"] += 1
                    _SEEN["stamps"][k] = v
    for k in WATCHED:
        if flags.get(k) != _SEEN["vals"].get(k):
            at[k] = stamp
            _SEEN["vals"][k] = flags.get(k)
    prep = (st.get("morning") or {}).get("prepped")
    if prep and prep != _SEEN.get("prep"):
        at["morning_prep"] = stamp
    _SEEN["prep"] = prep
    if _misses_done(st, str(now.date())) and not str(at.get("misses", "")).startswith(str(now.date())):
        at["misses"] = stamp
    days = c.get("days") or {}
    for k in sorted(days)[:-60]:
        days.pop(k, None)


def worked(st, role):
    """An agent's AI call (agents.Desk.ask): it ran. Counted per day for the wake-frequency test."""
    try:
        c = st.setdefault("agent_clock", {})
        now = dt.datetime.now(_ny())
        c.setdefault("worked", {})[role] = now.strftime("%Y-%m-%d %H:%M")
        day = c.setdefault("days", {}).setdefault(now.strftime("%Y-%m-%d"), {})
        day.setdefault(role, {"checks": 0, "woke": 0})["woke"] += 1
    except Exception:
        pass


def _stamp(st, key):
    v = st
    for part in key.split("."):
        v = (v or {}).get(part) if isinstance(v, dict) else None
    return _fmt(v)


def _entry_last(st, e):
    at = (st.get("agent_clock") or {}).get("flag_at") or {}
    if e.get("stamp"):
        return _stamp(st, e["stamp"])
    if e.get("prefix"):
        return at.get(e["prefix"])
    k = e.get("key", "")
    name = {"@morning_prep": "morning_prep", "@morning_done": "morning_done", "@close_done": "close_done",
            "@review_done": "review_done", "@weekly_review": "weekly_review_done", "@misses": "misses"}.get(k) or k.split(":")[0]
    return at.get(name)


def _next(e, now, is_holiday):
    """The next time a scheduled entry runs."""
    d = now.date()
    for i in range(0, 9):
        day = d + dt.timedelta(days=i)
        if not _days_ok(e.get("days", "all"), day, is_holiday):
            continue
        if e.get("at"):
            t = dt.datetime.combine(day, _p(e["at"]), now.tzinfo)
            if t > now:
                return t
        elif e.get("every"):
            a, b = _p(e["window"][0]), _p(e["window"][1])
            if i == 0 and a <= now.time() <= b:
                return now + dt.timedelta(minutes=e["every"])
            if i > 0 or now.time() < a:
                return dt.datetime.combine(day, a, now.tzinfo)
    return None


def _late(st, e, now, is_holiday):
    d = now.date()
    if not _days_ok(e.get("days", "all"), d, is_holiday):
        return None
    since = (st.get("agent_clock") or {}).get("since") or ""
    if e.get("at"):
        due = _p(e.get("due") or e["at"])
        if now.time() < due or _done(st, e["key"], str(d)) or f"{d} {due:%H:%M}" <= since:
            return None
        return f"missed {e['label']} (due {due.strftime('%-I:%M %p')})"
    a, b = _p(e["window"][0]), _p(e["window"][1])
    if not (a <= now.time() <= b):
        return None
    last = _entry_last(st, e)
    start = max(f"{d} {a:%H:%M}", since)
    ref = max(last or "", start)
    try:
        age = (now.replace(tzinfo=None) - dt.datetime.strptime(ref, "%Y-%m-%d %H:%M")).total_seconds() / 60
    except ValueError:
        return None
    if age > e["every"] + e.get("grace", 30):
        return f"{e['label']} hasn't run for {int(age)} minutes (every {e['every']} min)"
    return None


def view(st, now, is_holiday=None, posts=None):
    """{role: {"runs", "next", "wakes", "checked", "result", "posted", "late"}} for the agent cards."""
    c = st.get("agent_clock") or {}
    posts = posts if posts is not None else _last_posts(st)
    out = {}
    for role, a in AGENTS.items():
        ents = a.get("entries") or []
        runs_ = [e for e in ents if not e.get("watch")]  # a watch (for closed trades, unexplained moves) isn't a run
        nx = [n for n in (_next(e, now, is_holiday) for e in runs_) if n]
        nx_e = min(((n, e) for n, e in ((_next(e, now, is_holiday), e) for e in runs_) if n), default=(None, None), key=lambda x: x[0])
        lasts = [x for x in [_entry_last(st, e) for e in ents] + [(c.get("worked") or {}).get(role), posts.get(role)] if x]
        checked = max(lasts) if lasts else None
        late = [l for l in (_late(st, e, now, is_holiday) for e in ents) if l]
        posted = posts.get(role)
        out[role] = {"runs": a["runs"], "wakes": a.get("wakes"), "trigger_only": bool(a.get("trigger_only")),
                     "next": (f"{nx_e[0]:%a} {nx_e[0].strftime('%-I:%M %p')}" + (f" ({nx_e[1]['label']})" if nx_e[1] else "")) if nx else None,
                     "checked": checked, "posted": posted,
                     "result": ("posted" if posted and checked and posted >= checked[:16] else "nothing to post") if checked else None,
                     "late": "; ".join(late) or None}
    return out


def _last_posts(st):
    out = {}
    for p in st.get("feed") or []:
        w, t = p.get("who"), str(p.get("t") or "")
        if w and t > out.get(w, ""):
            out[w] = t
    for ch in st.get("chats") or []:
        day = str(ch.get("start") or "")[:11]
        for m in ch.get("msgs") or []:
            t = day + str(m.get("t") or "")
            if m.get("who") and t > out.get(m["who"], ""):
                out[m["who"]] = t
    return out


def tick(st, now, is_holiday, alert, improver, covered=()):
    """Every loop: the cards' view, and an alert to Faudel and the Improver for each agent that missed its schedule (once per
    entry per day). covered: flag keys the watchdog already alerts on."""
    scan(st, now)
    v = view(st, now, is_holiday)
    st["agent_schedule"] = v
    sent = st.setdefault("agent_clock", {}).setdefault("alerted", {})
    out = []
    for role, a in AGENTS.items():
        for e in a.get("entries") or []:
            msg = _late(st, e, now, is_holiday)
            if not msg or e.get("key") in covered:
                continue
            k = f"{role}|{e['label']}|{now.date()}"
            if sent.get(k):
                continue
            sent[k] = time.time()
            import feed
            name = feed.PEOPLE.get(role, (role,))[0]
            body = f"{name} {msg}. Last checked {v[role]['checked'] or 'never'}. Its schedule: {a['runs']}."
            alert(f"Agent missed its schedule: {name}", body)
            improver(f"agent missed its schedule: {name}", body, role)
            out.append(body)
    for k in [k for k in sent if k.rsplit("|", 1)[-1] < str(now.date() - dt.timedelta(days=7))]:
        sent.pop(k, None)
    return out
