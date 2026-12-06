"""The Hunter's queue: what the bot couldn't answer, find or explain, waiting for the Playbook & Data Hunter.

Faudel, Nov 29 2026: "When data is missing, go get it", "'Couldn't find it' isn't an answer", "Cards with few examples get
marked thin, and the bot hunts for more history", "Agents that keep missing get their instructions rewritten".

The VM writes research/hunt/queue.json (only the VM writes it). The Hunter, a scheduled research chat on Faudel's Claude
plan (not API credit), picks the most valuable open item at each run (every 4 hours since Dec 3 2026; every research
chat's times are in research/budget/schedule.json, which the "Research chats look paused" watch below reads), works it
deep, and writes its results into its own files next to it (only the Hunter writes those):
  events.json            past examples of an event type, dated and sourced (thin playbook cards)
  answers.json           answers to questions the bot couldn't settle (blind spots, "can't explain" moves)
  sources.json           where missing data lives, what it costs, how to plug it in, and whether it was built
  agent_candidates.json  rewritten instructions for an agent that keeps missing (tested on the bench before use)
  map_additions.json     new links for the sector map
  heartbeat.json         every run: when, what it worked on, and how the other research chats' last runs went
  log.md                 one entry per run
The VM reads them back after each pull: matching queue items are marked done, events feed the playbook, sources and
candidates feed the bench. Queue item kinds: unanswered, thin_card, data_gap, agent_rewrite, failure_pattern,
bench_recheck, inbox_test."""
import datetime as dt
import hashlib
import json
import os
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(ROOT, "research", "hunt")
QUEUE = os.path.join(DIR, "queue.json")
KINDS = ("unanswered", "thin_card", "data_gap", "agent_rewrite", "failure_pattern", "bench_recheck", "inbox_test")
RESULT_FILES = {"events": "events.json", "answers": "answers.json", "sources": "sources.json",
                "agent_candidates": "agent_candidates.json", "map_additions": "map_additions.json",
                "players": "players.json", "calendar": "calendar.json", "claims": "claims.json"}


def _load(p, default):
    try:
        return json.load(open(p))
    except Exception:
        return default


def _q():
    q = _load(QUEUE, {})
    q.setdefault("items", [])
    return q


def _save(q):
    os.makedirs(DIR, exist_ok=True)
    q["updated"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    q["open"] = sum(1 for x in q["items"] if x.get("status") == "open")
    done = [x for x in q["items"] if x.get("status") != "open"]
    q["items"] = [x for x in q["items"] if x.get("status") == "open"] + done[-300:]  # keep the open ones and the last 300 closed
    json.dump(q, open(QUEUE + ".tmp", "w"), indent=1)
    os.replace(QUEUE + ".tmp", QUEUE)


def item_id(kind, key):
    return f"{kind}-" + hashlib.sha1(f"{kind}|{key}".encode()).hexdigest()[:10]


def add(kind, key, title, detail=None, priority=3, q=None):
    """Queue one question (deduped by kind + key). priority 1-5, 5 = most valuable. Returns the item id."""
    own = q is None
    q = q or _q()
    iid = item_id(kind, key)
    for x in q["items"]:
        if x["id"] == iid:
            if x.get("status") == "open":
                x["priority"] = max(x.get("priority", 3), priority)
                if detail:
                    x["detail"] = detail
            if own:
                _save(q)
            return iid
    q["items"].append({"id": iid, "kind": kind, "key": str(key)[:200], "title": str(title)[:300], "detail": detail or {},
                       "priority": priority, "added": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "status": "open"})
    if own:
        _save(q)
    return iid


def results(name):
    """A Hunter result file as a list of dicts ([] if missing or broken)."""
    d = _load(os.path.join(DIR, RESULT_FILES.get(name, name)), [])
    if isinstance(d, dict):
        d = d.get("items") or d.get(name) or []
    return [x for x in d if isinstance(x, dict)]


def close_done(q=None):
    """Mark queue items done when the Hunter has written a result that names them (by "for": item id)."""
    own = q is None
    q = q or _q()
    done = {}
    for name in RESULT_FILES:
        for r in results(name):
            for iid in ([r.get("for")] if isinstance(r.get("for"), str) else r.get("for") or []):
                done.setdefault(iid, []).append(name)
    inbox = os.path.join(DIR, "inbox_test.md")
    n = 0
    for x in q["items"]:
        if x.get("status") != "open":
            continue
        if x["id"] in done:
            x["status"], x["closed"], x["by"] = "done", dt.datetime.now().strftime("%Y-%m-%d %H:%M"), done[x["id"]]
            n += 1
        elif x["kind"] == "inbox_test" and os.path.exists(inbox) and "VERDICT" in open(inbox).read().upper():
            x["status"], x["closed"], x["by"] = "done", dt.datetime.now().strftime("%Y-%m-%d %H:%M"), ["inbox_test.md"]
            n += 1
    if own:
        _save(q)
    return n


def sync(st, today=None):
    """Fill the queue from the bot's own open questions, close the answered ones, and watch the Hunter's heartbeat."""
    today = today or dt.date.today()
    q = _q()
    nr = st.get("news_radar") or {}
    for s in nr.get("spots") or []:
        if s.get("status") == "found" or not s.get("date"):
            continue
        if (today - dt.date.fromisoformat(s["date"])).days > 60:
            continue
        who = ", ".join(s.get("tickers") or [s.get("ticker", "?")])
        add("unanswered", f"spot|{s['date']}|{who}", f"Why did {who} move {s.get('move_pct', '?')}% ({s.get('vs_spy_pct', '?')}% vs the S&P) on {s['date']}?",
            {"radar": {k: s.get(k) for k in ("status", "cause", "source", "note") if s.get(k)},
             "ladder": "original sources first (regulators, dockets, courts, SEC full text, contracts, press rooms, foreign regulators), "
                       "then industry channels (trade press, newsletters, podcasts, talks), then non-news causes (fund/ETF flows, "
                       "options expiry, index changes, big holder selling, the whole group moving). Never make up a cause; if "
                       "there is no story, say so and list what you checked."}, priority=4, q=q)
    for r in st.get("research_queue") or []:
        if r.get("from") in ("radar", "team") and not r.get("answered"):
            add("unanswered", f"rq|{r.get('asked') or r.get('q')}", str(r.get("q") or r.get("asked"))[:280], {"from": r.get("from")}, priority=3, q=q)
    if not any(x["kind"] == "inbox_test" for x in q["items"]):
        add("inbox_test", "bot-inbox-v1", "Prove a bot inbox is worth it before Faudel makes one (free sources only)",
            {"ask": "List the free newsletters, regulator mailing lists and company email alerts worth signing up for. Check which post "
                    "their past issues online. Test those past issues against what our sources had (data/vault, state.json news_feed, "
                    "news_radar spots): which stories did we miss entirely, which did we get later and by how long. Write "
                    "research/hunt/inbox_test.md with a table and a line starting VERDICT: worth it / not worth it, with the sign-up list "
                    "if worth it. Free only; anything paid goes in sources.json with its price, never signed up."}, priority=5, q=q)
    n_closed = close_done(q)
    _save(q)
    hb = heartbeat()
    st["hunt"] = {"open": q.get("open"), "closed_now": n_closed, "heartbeat": hb,
                  "by_kind": {k: sum(1 for x in q["items"] if x["kind"] == k and x.get("status") == "open") for k in KINDS}}
    return st["hunt"]


def heartbeat():
    """When the Hunter last ran, and what it saw of the other research chats (a stand-in for Claude plan limits)."""
    hb = _load(os.path.join(DIR, "heartbeat.json"), {})
    out = {"at": hb.get("at"), "item": hb.get("item"), "trouble": hb.get("trouble")}
    try:
        at = dt.datetime.fromisoformat(str(hb.get("at"))[:16])
        out["hours_since"] = round((dt.datetime.now() - at).total_seconds() / 3600, 1)
    except Exception:
        out["hours_since"] = None
    sib = hb.get("siblings") or []
    out["siblings_failed"] = [s.get("name") for s in sib if "FAIL" in str(s.get("status", "")).upper()]
    out["research_minutes_today"] = hb.get("research_minutes_today")
    return out


SCHEDULE = os.path.join(ROOT, "research", "budget", "schedule.json")
RUNS = os.path.join(ROOT, "research", "budget", "runs.jsonl")
SYNC_MIN = 90  # a run's log line reaches the VM at its next save (hourly outside market hours), plus a margin


def _field(spec, lo, hi):
    """One cron field ('*', '*/4', '1,3,5', '9-17', '7') as the sorted values it allows."""
    out = set()
    for part in str(spec).split(","):
        step = 1
        if "/" in part:
            part, st_ = part.split("/", 1)
            step = max(1, int(st_))
        if part in ("*", ""):
            a, b = lo, hi
        elif "-" in part:
            a, b = (int(x) for x in part.split("-", 1))
        else:
            a = b = int(part)
        out.update(range(a, b + 1, step))
    return sorted(v for v in out if lo <= v <= hi)


def last_fire(cron, tz, now):
    """The latest time at or before `now` that a 5-field cron line fires in time zone `tz`, as a New York clock time
    without a zone (the run log's clock). Day of week: 0 or 7 is Sunday. None when it didn't fire in the last 35 days."""
    from zoneinfo import ZoneInfo
    ny = ZoneInfo("America/New_York")
    if now.tzinfo is None:
        now = now.replace(tzinfo=ny)
    local = now.astimezone(ZoneInfo(tz or "UTC"))
    mi, hr, dom, mon, dow = str(cron).split()[:5]
    mins, hrs = _field(mi, 0, 59), _field(hr, 0, 23)
    doms, mons = _field(dom, 1, 31), _field(mon, 1, 12)
    dows = {d % 7 for d in _field(dow, 0, 7)}
    for back in range(36):
        day = (local - dt.timedelta(days=back)).date()
        if day.day not in doms or day.month not in mons or (day.weekday() + 1) % 7 not in dows:
            continue
        for h in reversed(hrs):
            for m in reversed(mins):
                t = dt.datetime(day.year, day.month, day.day, h, m, tzinfo=local.tzinfo)
                if t <= local:
                    return t.astimezone(ny).replace(tzinfo=None)
    return None


def _runs(path=None):
    out = []
    try:
        for line in open(path or RUNS):
            try:
                r = json.loads(line)
            except ValueError:
                continue  # (a push conflict can leave a marker line)
            if isinstance(r, dict) and r.get("task"):
                out.append(r)
    except OSError:
        pass
    return out


def _clock(s):
    try:
        return dt.datetime.fromisoformat(str(s)[:16])
    except (TypeError, ValueError):
        return None


def overdue(now, schedule=None, runs=None):
    """The research chats whose latest scheduled run left no line in the run log (research/budget/runs.jsonl) although its
    time cap and the VM's sync time have passed: [{task, due, by, last}], New York clock times. Each task is checked
    against its own schedule (research/budget/schedule.json, kept next to the scheduled tasks by whoever changes them), so
    the Hunter running every 4 hours is not 'paused' three hours after a run (Faudel, Dec 5 2026)."""
    if schedule is None:
        schedule = _load(SCHEDULE, {})
    runs = _runs() if runs is None else runs
    out = []
    for t in schedule.get("tasks") or []:
        try:  # the latest run that should have reported by now: its time cap has passed and its line had time to reach the VM
            grace = dt.timedelta(minutes=int(t.get("cap_min") or 15) + SYNC_MIN)
            due = last_fire(t["cron"], t.get("tz") or "UTC", now - grace)
        except (KeyError, ValueError, TypeError):
            continue
        since = _clock(t.get("since") or schedule.get("since"))
        if not due or (since and due < since):
            continue  # (no run was expected yet under this schedule)
        by = due + grace
        keys = [k.lower() for k in t.get("match") or [t["task"]]]
        mine = [r for r in runs if any(k in str(r.get("task")).lower() for k in keys)]
        clocks = [c for c in (_clock(r.get("end")) or _clock(r.get("start")) for r in mine) if c]
        if any(c >= due - dt.timedelta(minutes=10) for c in clocks):
            continue
        out.append({"task": t["task"], "due": due.strftime("%Y-%m-%d %H:%M"), "by": by.strftime("%Y-%m-%d %H:%M"),
                    "last": max(clocks).strftime("%Y-%m-%d %H:%M") if clocks else None})
    return out


def _nice(clock, today):
    t = _clock(clock)
    if not t:
        return "never"
    day = "" if t.date() == today else (" yesterday" if t.date() == today - dt.timedelta(days=1) else f" on {t:%b} {t.day}")
    return f"{t.hour % 12 or 12}:{t:%M} {'AM' if t.hour < 12 else 'PM'}{day}"


def alerts(st, notify_once, today=None, now=None):
    """Tell Faudel when the research chats are stuck: a run really overdue on its own schedule (overdue() above), or a
    research run that failed. One alert a day at most, naming the runs that are late."""
    today = today or dt.date.today()
    hb = (st.get("hunt") or {}).get("heartbeat") or {}
    try:
        late = overdue(now or dt.datetime.now())
    except Exception as e:
        print("research schedule watch", type(e).__name__, str(e)[:120])
        late = []
    st.setdefault("hunt", {})["overdue"] = late
    if late:
        lines = "; ".join(f"{x['task']} (due {_nice(x['due'], today)}, last ran {_nice(x['last'], today)})" for x in late[:5])
        notify_once(st, f"hunt_quiet:{today}", "Research chats look paused",
                    f"No log line from: {lines}. Each run is checked against its own schedule, with time for it to finish and reach "
                    "the VM. The research chats run on your Claude plan; if Claude says you've hit a usage limit, they pick up "
                    "again when it resets. Nothing in trading depends on them.")
    if hb.get("siblings_failed"):
        notify_once(st, f"hunt_failed:{today}", "A research chat run failed",
                    f"Last run failed for: {', '.join(hb['siblings_failed'])}. If Claude shows a usage limit, that's the cause.")
    if hb.get("trouble"):
        notify_once(st, f"hunt_trouble:{today}", "The Hunter reports trouble", str(hb["trouble"])[:300])


def top(n=5):
    q = _q()
    return sorted([x for x in q["items"] if x.get("status") == "open"], key=lambda x: (-x.get("priority", 3), x.get("added", "")))[:n]
