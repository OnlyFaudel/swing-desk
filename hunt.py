"""The Hunter's queue: what the bot couldn't answer, find or explain, waiting for the hourly Playbook & Data Hunter.

Faudel, Nov 29 2026: "When data is missing, go get it", "'Couldn't find it' isn't an answer", "Cards with few examples get
marked thin, and the bot hunts for more history", "Agents that keep missing get their instructions rewritten".

The VM writes research/hunt/queue.json (only the VM writes it). The Hunter, a scheduled research chat on Faudel's Claude
plan (not API credit), picks the most valuable open item every hour, works it deep, and writes its results into its own
files next to it (only the Hunter writes those):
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


def alerts(st, notify_once, today=None):
    """Tell Faudel when the research chats seem stuck: no Hunter run for 3+ hours, or a research run failed."""
    today = today or dt.date.today()
    hb = (st.get("hunt") or {}).get("heartbeat") or {}
    started = (st.get("flags") or {}).get("hunt_started")
    if not started:
        st.setdefault("flags", {})["hunt_started"] = time.time()
        return
    if time.time() - started < 4 * 3600:
        return
    h = hb.get("hours_since")
    if h is None or h >= 3:
        notify_once(st, f"hunt_quiet:{today}", "Research chats look paused",
                    f"The hourly Hunter last ran {('%.0f hours ago' % h) if h is not None else 'never'}. The research chats run on your Claude "
                    "plan; if Claude says you've hit a usage limit, they pick up again when it resets. Nothing in trading depends on them.")
    if hb.get("siblings_failed"):
        notify_once(st, f"hunt_failed:{today}", "A research chat run failed",
                    f"Last run failed for: {', '.join(hb['siblings_failed'])}. If Claude shows a usage limit, that's the cause.")
    if hb.get("trouble"):
        notify_once(st, f"hunt_trouble:{today}", "The Hunter reports trouble", str(hb["trouble"])[:300])


def top(n=5):
    q = _q()
    return sorted([x for x in q["items"] if x.get("status") == "open"], key=lambda x: (-x.get("priority", 3), x.get("added", "")))[:n]
