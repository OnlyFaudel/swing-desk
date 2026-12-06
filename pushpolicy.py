"""When a phone push goes out, and how loud (Faudel, Dec 5 2026: "Don't push news the desk already has, group same-topic
news into one push, and keep high priority for things I need to act on." A 5:44 AM "NRC licensing news" push and three
"Power deal news" pushes within an hour were noise, and every one of them was sent at high priority).

- High priority is only for what Faudel has to act on: the caller says so with act=True (a failed exit, the kill switch,
  a halted or crashed bot, a refused key, AI credit running out, a save that stays blocked, the promotion gate).
  Everything else goes out at "default", whatever the caller asked for.
- At night (config notify.quiet_from / quiet_to, New York time; 11 PM to 8 AM) only what he must act on, and the answer
  to a post he just sent (direct=True), reaches the phone. The rest is kept in memory/push_held.json and goes out as ONE
  push when the night ends; the reminders he asked for (solo=True) follow as their own push, whole. Everything is on the
  page at once either way.

The second half is for news alerts (run.event_watch): one push per topic, none for a story the desk already has.
news_verdict() decides; the reasons are plain sentences because they go on the page next to the headline.
"""
import datetime as dt
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
HELD = os.path.join(ROOT, "memory", "push_held.json")
QUIET = ("23:00", "08:00")


# Once-a-day alerts (run.notify_once keys) that Faudel has to act on: a refused key or one over its limit (he swaps it), a
# save that is blocked or failing (the page and the price files stop updating until it is fixed), a crashing cycle, a full
# disk, cash below zero. Everything else that comes through notify_once is information.
ACT_KEYS = ("keytest:", "eia_key", "eia_limit", "secrets_", "price_check", "price_block", "sync_blocked", "git_push",
            "data_repo", "cycle_error", "disk:", "cover_none")


def needs_act(key):
    return str(key or "").startswith(ACT_KEYS)


def level(priority, act=False):
    """The priority a push really gets."""
    p = str(priority or "default").lower()
    if act:
        return "urgent" if p in ("urgent", "max") else "high"
    return p if p in ("low", "min") else "default"


def _t(s, default):
    try:
        h, m = str(s).split(":")
        return dt.time(int(h), int(m))
    except Exception:
        return default


def quiet(now, cfg=None):
    """True during the night hours (they may run past midnight)."""
    cfg = cfg or {}
    if cfg.get("quiet_hours") is False:
        return False
    a, b = _t(cfg.get("quiet_from"), _t(QUIET[0], None)), _t(cfg.get("quiet_to"), _t(QUIET[1], None))
    t = now.time().replace(tzinfo=None)
    return (a <= t or t < b) if a > b else (a <= t < b)


def _load(path=None):
    try:
        d = json.load(open(path or HELD))
        return d if isinstance(d, list) else []
    except Exception:
        return []


def _save(items, path=None):
    path = path or HELD
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w") as fh:
        json.dump(items[-200:], fh)
    os.replace(path + ".tmp", path)


def hold(title, body, now, path=None, solo=False):
    """Keep a push for the morning. solo: it goes out as its own push then, whole, instead of as a line of the morning
    push (the reminders Faudel asked for)."""
    items = _load(path)
    it = {"at": now.strftime("%Y-%m-%d %H:%M"), "title": str(title)[:120], "body": str(body)[:1500 if solo else 300]}
    if solo:
        it["solo"] = True
    items.append(it)
    _save(items, path)


def digest(items):
    """(title, body) of the one morning push: each held push on a line, the same title once with a count."""
    seen, lines = {}, []
    for x in items:
        k = x["title"]
        if k in seen:
            seen[k]["n"] += 1
            continue
        seen[k] = {"n": 1, "x": x}
        lines.append(k)
    out = []
    for k in lines[:12]:
        e = seen[k]
        h, m = e["x"]["at"][11:16].split(":")
        hh = int(h)
        when = f"{hh % 12 or 12}:{m} {'AM' if hh < 12 else 'PM'}"
        out.append(f"{when} {k}" + (f" (x{e['n']})" if e["n"] > 1 else "") + (f": {e['x']['body'][:140]}" if e["x"]["body"] else ""))
    if len(lines) > 12:
        out.append(f"and {len(lines) - 12} more on the page")
    n = len(items)
    return f"Overnight: {n} update{'s' if n != 1 else ''}", "\n".join(out)[:1500]


def flush(now, cfg, send, path=None):
    """When the night is over: send what was kept as one push, then each solo push on its own. Returns the (title, body)
    of the first push sent, else None."""
    if quiet(now, cfg):
        return None
    items = _load(path)
    if not items:
        return None
    _save([], path)
    rest, solo = [x for x in items if not x.get("solo")], [x for x in items if x.get("solo")]
    out = [digest(rest)] if rest else []
    out += [(x["title"], x["body"]) for x in solo]
    for t, b in out:
        send(t, b)
    return out[0]


# ------------------------------------------------------------------ news alerts: one push per topic
GENERIC = set("""nrc nuclear power energy deal deals news stock stocks shares company companies plant plants facility project
license licence licenses licences licensing licensed permit permits approval approves approved issues issued secures signs signed
agreement agreements supply data center centre centers centres says said report reports new first with from that this
for and the its into over amid after will what why how has have are was were long term year years inc corp corporation""".split())
STORY_DAYS = 21   # a headline telling a story we alerted on in the last three weeks is the same story
TOPIC_HOURS = 72  # one push per topic (a seller's deals, a tracked project, a mine) in three days, unless something new is named
OLD_DAYS = 3      # a headline published this long ago is not news any more
BUYER_ALIAS = {"aws": "amazon", "alphabet": "google"}


def words(text):
    """The distinctive words of a headline (spelling evened out, source tail dropped)."""
    t = (text or "").lower()
    t = re.sub(r"\s[-|]\s[^-|]{2,40}$", "", t)  # " - Simply Wall St"
    t = t.replace("licence", "license").replace("centre", "center").replace("\u2019", "'")
    return {w for w in re.findall(r"[a-z0-9]+", t) if len(w) > 2 and w not in GENERIC}


def same_story(a, b):
    """Two word sets tell one story: they share at least a third of their distinctive words, or three of them."""
    a, b = set(a), set(b)
    if not a or not b:
        return False
    both = a & b
    return len(both) >= 3 or len(both) / len(a | b) >= 0.34


def deal_pairs(title):
    """The (seller ticker, buyer) pairs a headline names, e.g. [("VST", "amazon"), ("VST", "meta")]."""
    import deals
    t = (title or "").lower()
    sellers = [v for k, v in deals.SELLERS.items() if k in t]
    buyers = sorted({BUYER_ALIAS.get(b, b) for b in deals.BUYERS if re.search(rf"\b{re.escape(b)}\b", t)})
    return [(s_, b) for s_ in sellers for b in buyers]


def _deal_on_file(pair, before=None):
    import deals
    for d in deals.DEALS:
        if d["seller"] == pair[0] and pair[1] in d["buyer"].lower() and (before is None or d["date"] <= before):
            return d
    return None


def topic(kind, title, text="", site=None):
    """What a news alert is about, for grouping: a seller's power deals, a tracked licensing project, a mine. None when
    only the story's own words can say (Russian-fuel policy news, licence news about a project we don't track)."""
    if kind == "supply":
        return f"supply:{str(site or '').lower()}" if site else None
    if kind == "deal":
        import deals
        t = (title or "").lower()
        who = sorted({v for k, v in deals.SELLERS.items() if k in t}) or sorted({v for k, v in deals.SELLERS.items() if k in (text or "").lower()})
        return "deal:" + "+".join(who) if who else None
    if kind == "license":
        import licenses
        pr = licenses.projects_in(title)
        if not pr:
            allp = licenses.projects_in(text)
            pr = allp if len(allp) == 1 else {}
        return "license:" + sorted(pr)[0][:60] if pr else None
    return None


def _when(e):
    """A log entry's time (entries from before Dec 5 carry a date only)."""
    try:
        return dt.datetime.fromisoformat(f"{e.get('date')} {e.get('at') or '12:00'}")
    except (TypeError, ValueError):
        return None


def sizes(title):
    """The megawatts a headline names, as whole MW: {486} for '486 MW' or '486MW', {1200} for '1.2 GW'."""
    out = set()
    for num, unit in re.findall(r"(\d[\d,]*(?:\.\d+)?)\s?-?\s?(mwe?|gwe?|megawatts?|gigawatts?)\b", (title or "").lower()):
        try:
            v = float(num.replace(",", ""))
        except ValueError:
            continue
        out.add(int(round(v * (1000 if unit[0] == "g" else 1))))
    return out


def _lic_type(title):
    """What a licence headline reports: a slip, something still ahead, a decision made, or commentary."""
    import licenses
    t = title or ""
    if licenses.SLIP.search(t):
        return "slip"
    if licenses.NOT_YET.search(t):
        return "ahead"
    return "done" if licenses.DONE_WORDS.search(t) and licenses.DONE_OBJ.search(t) else "other"


def _topic_of(e):
    return e.get("topic") or topic(e.get("kind"), e.get("title"), e.get("title"))


def news_verdict(kind, it, now, log, site=None):
    """What to do with a news alert. Returns {"push", "code", "why", "topic", "words"}; push is False, with the reason in
    plain words (and code old | done | on_file | story | topic), when the desk already has the story:
      - old: the headline was published more than OLD_DAYS ago;
      - done: it repeats a licence or permit our licensing calendar has had marked done for two days or more;
      - on_file: every seller-buyer pair it names is a deal on the desk's list already;
      - story: it tells the same story as an alert of the last STORY_DAYS days (pushed or not): mostly the same words, or
        the same topic and the same megawatts;
      - topic: its topic had a push in the last TOPIC_HOURS hours and it brings nothing new to it.
    Something new always goes out, whatever the last two say: a deal partner or a size in megawatts that no earlier alert
    on the topic named and that isn't on our deal list, or a kind of licence news the project hasn't had yet (a lawsuit or
    a delay after the licence itself). `log` is st["event_watch"]: [{date, at, kind, title, topic, push}], oldest first;
    `now` is New York time."""
    title = it.get("title") or ""
    text = f"{title} {it.get('summary') or ''}"
    try:  # (before the time zone is dropped: the publication time is a UTC timestamp)
        age = (now.timestamp() - float(it.get("ts"))) / 86400 if it.get("ts") else 0
    except (TypeError, ValueError, OverflowError):
        age = 0
    now = now.replace(tzinfo=None)
    today = now.date()
    w, tp = words(title), topic(kind, title, text, site)
    out = {"push": True, "code": None, "why": "", "topic": tp, "words": w}

    def no(code, why):
        out.update(push=False, code=code, why=why)
        return out
    if OLD_DAYS < age < 3650:
        return no("old", f"it was published {age:.0f} days ago")
    if kind == "license":
        import licenses
        m = licenses.already_done(title, text, today)
        if m:
            return no("done", f"our licensing calendar has had it marked done since {m.get('done_on')} "
                      f"({m['project'].split(' (')[0]}: {m.get('what')})")
    pairs = deal_pairs(title) if kind == "deal" else []
    cut = str(today - dt.timedelta(days=2))
    on_file = [_deal_on_file(p, cut) for p in pairs]
    if pairs and all(on_file):
        return no("on_file", "on our deal list already: "
                  + ", ".join(sorted({f"{d['seller']} with {d['buyer']} ({d['date']})" for d in on_file})))
    # (an alert that was only held back by the daily cap never reached him: it doesn't make a later headline "known")
    recent = [e for e in log if (e.get("date") or "") >= str(today - dt.timedelta(days=STORY_DAYS)) and e.get("code") != "cap"]
    mine = [e for e in recent if tp and _topic_of(e) == tp]  # earlier alerts on this topic
    mw = sizes(title) if kind == "deal" else set()
    # Something new always goes out: a deal partner or a size in megawatts that no alert on this topic has named and that
    # isn't on our deal list, or a kind of licence news (a lawsuit, a delay, a decision) this project hasn't had yet.
    fresh = False
    if kind == "deal":
        import deals
        seen_pairs = {p for e in mine for p in deal_pairs(e.get("title"))}
        known_mw = {d["size_mw"] for d in deals.DEALS} | {n for e in mine for n in sizes(e.get("title"))}
        fresh = any(not _deal_on_file(p) and p not in seen_pairs for p in pairs) or bool(mw - known_mw)
    elif kind == "license" and mine:
        ty = _lic_type(title)
        fresh = ty != "other" and ty not in {_lic_type(e.get("title")) for e in mine}
    if fresh:
        return out
    for e in reversed(recent):
        if w and same_story(w, words(e.get("title"))):
            return no("story", f"same story as the {e.get('date')} alert ({str(e.get('title'))[:70]})")
    for e in reversed(mine):
        both = mw & sizes(e.get("title"))
        if both:
            return no("story", f"same story as the {e.get('date')} alert, the same {max(both):,} MW ({str(e.get('title'))[:70]})")
    last = next((e for e in reversed(mine) if e.get("push") is not False and _when(e)
                 and (now - _when(e)).total_seconds() <= TOPIC_HOURS * 3600), None)
    if last is not None:
        return no("topic", f"more on a topic we alerted on {last.get('date')} ({str(last.get('title'))[:70]})")
    return out
