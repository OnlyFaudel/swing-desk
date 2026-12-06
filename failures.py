"""Every failure, saved and built on (Faudel, Nov 29 2026, #8): "Every losing trade, wrong prediction, empty search, dead
source and error gets saved with what we expected, what happened and why. So does every trade we passed on that would
have won. Each week, look for patterns across the failures and turn them into new ideas, data requests or fixes. Lessons
get tested like any other idea before they change how we trade."

memory/failures.json  {"items": [...newest last, capped], "counts": {kind: all-time count}, "weekly": [...]}
Each item: id, at, kind, expected, happened, why, tickers, tags, cond (market conditions that day), ref.
Kinds: losing_trade, paper_loss, wrong_call, wrong_news_call, empty_search, dead_source, error, missed_winner, card_broke,
from the daily misses review (misses.py): missed_mover, sold_early, page_broken, surprise, and from Faudel's posts:
no_card, vague_answer, owner_unanswered.

sync(st) runs nightly and collects them from what the bot already records (postmortems, calls, the radar, the site
health, skipped setups), so nothing in the trading code had to change. weekly(st) clusters the last four weeks and sends
the biggest clusters to the Hunter (research/hunt/queue.json) as questions to test; nothing changes how we trade until a
test passes."""
import datetime as dt
import hashlib
import json
import os

import conditions

ROOT = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(ROOT, "memory", "failures.json")
CAP = 4000
KINDS = {"losing_trade": "losing trade", "paper_loss": "losing practice trade", "wrong_call": "wrong prediction",
         "wrong_news_call": "wrong news call", "empty_search": "empty search", "dead_source": "dead source", "error": "error",
         "missed_winner": "passed on a winner", "card_broke": "playbook card broke",
         # from the daily misses review (misses.py, Dec 1 2026)
         "missed_mover": "big move we didn't own", "sold_early": "sold too early", "page_broken": "page broken",
         "surprise": "move nobody saw coming",
         # Faudel's questions (events.py and run.py owner_scan, Dec 2 2026)
         "no_card": "asked about something with no card or test", "vague_answer": "answer without a concrete action",
         # a post of his that hit an error before the team could answer (run.py handle_owner_posts, Dec 5 2026)
         "owner_unanswered": "post of Faudel's that hit an error"}


def _load():
    try:
        d = json.load(open(PATH))
        d.setdefault("items", []); d.setdefault("counts", {}); d.setdefault("weekly", [])
        return d
    except Exception:
        return {"items": [], "counts": {}, "weekly": []}


def _save(d):
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    d["items"] = d["items"][-CAP:]
    d["weekly"] = d["weekly"][-26:]
    json.dump(d, open(PATH + ".tmp", "w"), indent=0)
    os.replace(PATH + ".tmp", PATH)


def _id(kind, key):
    return hashlib.sha1(f"{kind}|{key}".encode()).hexdigest()[:12]


def log(kind, expected, happened, why="", tickers=(), tags=(), key=None, day=None, ref=None, d=None):
    """Save one failure (deduped by kind + key). Returns True if it was new. Pass d to batch many writes."""
    own = d is None
    d = d or _load()
    fid = _id(kind, key or f"{expected}|{happened}|{day}")
    if any(x["id"] == fid for x in d["items"][-CAP:]):
        return False
    day = str(day or dt.date.today())
    import secrets_guard  # error texts can carry a request URL with a key in it
    d["items"].append({"id": fid, "at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "day": day, "kind": kind,
                       "expected": secrets_guard.scrub(str(expected))[:300], "happened": secrets_guard.scrub(str(happened))[:300],
                       "why": secrets_guard.scrub(str(why))[:300],
                       "tickers": [t for t in tickers if t][:8], "tags": [t for t in tags if t][:8],
                       "cond": conditions.tag(day), "ref": ref or {}})
    d["counts"][kind] = d["counts"].get(kind, 0) + 1
    if own:
        _save(d)
    return True


def sync(st, today=None, closes=None):
    """Collect the day's failures from the bot's own records. closes: DataFrame of daily closes/highs for skipped setups
    (optional). Returns {kind: new count}."""
    today = today or dt.date.today()
    d = _load()
    new = {}

    def add(kind, *a, **k):
        if log(kind, *a, d=d, **k):
            new[kind] = new.get(kind, 0) + 1

    for p in st.get("postmortems") or []:  # closed trades the post-mortem agent reviewed
        if (p.get("pnl") or 0) < 0:
            add("losing_trade", f"{p.get('setup')} trade in {p.get('ticker')} to make money",
                f"lost ${abs(p['pnl']):.2f} ({p.get('ret', 0):+.1f}%): {p.get('what_happened', '')}", p.get("lesson", ""),
                tickers=[p.get("ticker")], tags=[p.get("setup"), p.get("verdict")], key=f"pm|{p.get('date')}|{p.get('ticker')}|{p.get('setup')}",
                day=p.get("date"))
    try:  # the Shadow Desk's practice trades (paper): the losers, last 60 days
        import shadow
        cut = str(today - dt.timedelta(days=60))
        for t in shadow.trades(st)[-3000:]:
            ex = str(t.get("exit") or "")[:10]
            if ex >= cut and (t.get("ret_pct") or 0) < 0:
                add("paper_loss", f"practice support-level buy in {t.get('tk')} ({t.get('group')}) at {t.get('entry')}",
                    f"{t['ret_pct']:+.1f}% by {t.get('exit')}", tickers=[t.get("tk")], tags=["practice", t.get("group")],
                    key=f"sh|{t.get('tk')}|{t.get('entry')}", day=ex)
    except Exception as e:
        print("failures: practice trades", e)
    for c in st.get("calls") or []:  # agents' predictions, once graded
        if c.get("result") == "wrong":
            exp = f"{c['role']}: {c['ticker']} {c['direction']} over {c['days']} sessions" + (f" (p={c['p']:.2f})" if c.get("p") else "")
            add("wrong_call", exp, f"moved {c.get('move_pct', 0):+.1f}%" + (f", {c['excess_pct']:+.1f}% vs the S&P" if c.get("excess_pct") is not None else ""),
                c.get("why", ""), tickers=[c["ticker"]], tags=[c["role"], c.get("vs")], key=f"call|{c['role']}|{c['ticker']}|{c['date']}|{c.get('time')}",
                day=c["date"])
    nr = st.get("news_radar") or {}
    for c in nr.get("calls") or []:
        if c.get("result") == "wrong":
            add("wrong_news_call", f"News Scout: '{c.get('title', '')[:90]}' moves {c.get('ticker')} {c.get('direction')}",
                f"{c.get('move_pct', c.get('excess_pct', 0)):+.1f}% vs the S&P after 3 sessions", tickers=[c.get("ticker")],
                tags=["news", c.get("type"), c.get("source")], key=f"nc|{c.get('ticker')}|{c.get('ts')}", day=dt.date.fromtimestamp(c.get("ts") or 0))
    for s in nr.get("spots") or []:
        cause = str(s.get("cause") or "")
        if s.get("status") not in ("found", "explained") and (s.get("status") in ("not found", "cause not found", "not investigated (budget)")
                                                               or cause.lower().startswith(("cause not found", "not found", "no cause"))):
            add("empty_search", f"find why {', '.join(s.get('tickers') or [s.get('ticker', '?')])} moved {s.get('move_pct', s.get('move', 0))}% on {s.get('date')}",
                cause or "cause not found", s.get("note", ""), tickers=s.get("tickers") or [s.get("ticker")], tags=["blind spot"],
                key=f"spot|{s.get('date')}|{s.get('ticker') or ','.join(s.get('tickers') or [])}", day=s.get("date"))
    for x in [x for v in (nr.get("topics") or {}).values() for x in v]:
        if x.get("status") in ("retired", "bench") and x.get("decided") and x.get("material", 0) == 0:
            add("empty_search", f"learned search \"{x.get('q')}\" catches material news", f"{x.get('hits', 0)} headlines, none material in {21 if x.get('status') else 60} days",
                tags=["learned search"], key=f"topic|{x.get('q')}|{x.get('decided')}", day=x.get("decided"))
    sites = (st.get("source_health") or {}).get("sites") or {}
    for h, v in sites.items():
        if v.get("gone"):
            for u in v["gone"][:5]:
                add("dead_source", f"{h} page answers", "page gone (404/410)", v.get("last_error", ""), tags=["source"],
                    key=f"gone|{u}|{today.isocalendar()[1]}", day=today, ref={"url": u})
        elif v.get("status") == "cooling" and (v.get("failed_24h") or 0) >= 10:
            add("dead_source", f"{h} answers our requests", f"{v['failed_24h']} failures in 24 h, cooling down", v.get("last_error", ""),
                tags=["source"], key=f"cool|{h}|{today}", day=today)
    for s in (st.get("intel_health") or {}).get("sources", {}).items() if isinstance((st.get("intel_health") or {}).get("sources"), dict) else []:
        name, v = s
        if isinstance(v, dict) and v.get("error"):
            add("dead_source", f"{name} returns items", str(v.get("error"))[:160], tags=["intel source"], key=f"intel|{name}|{today}", day=today)
    # setups we skipped (value-profile filter) that would have hit their target before their stop
    if closes is not None:
        for v in (st.get("vp_skipped") or [])[-200:]:
            t, day = v.get("ticker"), v.get("date")
            if not t or not day or t not in closes.get("high", {}) or v.get("_checked"):
                continue
            hi, lo = closes["high"][t], closes["low"][t]
            after_hi, after_lo = hi[hi.index > day], lo[lo.index > day]
            if len(after_hi) < 10:
                continue
            v["_checked"] = True
            hit_t = after_hi[after_hi >= v.get("target", 1e9)].index.min() if v.get("target") else None
            hit_s = after_lo[after_lo <= v.get("stop", -1)].index.min() if v.get("stop") else None
            if hit_t is not None and hit_t == hit_t and (hit_s is None or hit_s != hit_s or hit_t < hit_s):
                add("missed_winner", f"skip the {t} support setup (entry {v.get('entry')}, target {v.get('target')}) because of the volume profile",
                    f"it reached the target on {str(hit_t)[:10]} before the stop", "value-profile skip", tickers=[t], tags=["vp_skip"],
                    key=f"vp|{t}|{day}", day=day)
    _save(d)
    return new


def recent(days=28, today=None):
    today = today or dt.date.today()
    cut = str(today - dt.timedelta(days=days))
    return [x for x in _load()["items"] if x.get("day", "") >= cut]


def weekly(st, today=None, min_count=3):
    """Cluster the last four weeks of failures; the big clusters become questions for the Hunter (and a weekly note)."""
    today = today or dt.date.today()
    items = recent(28, today)
    clusters = {}
    for x in items:
        keys = [("kind", x["kind"])]
        keys += [("kind+ticker", f"{x['kind']}|{t}") for t in x.get("tickers") or []]
        keys += [("kind+tag", f"{x['kind']}|{t}") for t in x.get("tags") or [] if t]
        keys += [("kind+conditions", f"{x['kind']}|{conditions.key(x.get('cond'))}")]
        for k in keys:
            clusters.setdefault(k, []).append(x)
    generic = {"practice", "learned search", "blind spot", "source", "intel source", "news", None, "None"}
    def useful(k, v):
        if k[0] == "kind" or len(v) < min_count:
            return False
        if k[0] == "kind+tag" and k[1].split("|", 1)[1] in generic:
            return False
        if k[0] == "kind+conditions" and "?" in k[1]:
            return False
        if k[1].startswith("paper_loss|"):  # practice losses only matter where they beat the normal loss rate
            return k in hot
        return True
    hot = set()
    try:
        import shadow
        cut = str(today - dt.timedelta(days=28))
        tr = [t for t in shadow.trades(st)[-4000:] if str(t.get("exit") or "")[:10] >= cut]
        for field, ktype in (("tk", "kind+ticker"), ("group", "kind+tag")):
            g = {}
            for t in tr:
                g.setdefault(t.get(field), []).append((t.get("ret_pct") or 0) < 0)
            for name, losses in g.items():
                if len(losses) >= 10 and sum(losses) / len(losses) >= 0.6:
                    hot.add((ktype, f"paper_loss|{name}"))
    except Exception as e:
        print("failures: practice loss rates", e)
    big = sorted(((k, v) for k, v in clusters.items() if useful(k, v)), key=lambda kv: -len(kv[1]))[:8]
    out = {"week": str(today), "failures_28d": len(items),
           "by_kind": {k: sum(1 for x in items if x["kind"] == k) for k in KINDS if any(x["kind"] == k for x in items)},
           "clusters": [{"what": k[1], "type": k[0], "n": len(v), "examples": [f"{x['day']}: {x['expected'][:80]} -> {x['happened'][:80]}" for x in v[-3:]]}
                        for k, v in big]}
    d = _load()
    d["weekly"] = [w for w in d["weekly"] if w.get("week") != out["week"]] + [out]
    _save(d)
    try:
        import hunt
        for c in out["clusters"][:5]:
            hunt.add("failure_pattern", c["what"], f"{c['n']} failures in 4 weeks: {c['what']}",
                     {"examples": c["examples"], "ask": "Find the common cause. Turn it into one of: a testable idea (pattern queue), a data "
                      "request (research/hunt/sources.json) or a fix proposal (research/hunt/log.md). Test before anything changes how we trade."},
                     priority=2 + min(3, c["n"] // 3))
    except Exception as e:
        print("failure clusters to hunt", e)
    return out


def summary(today=None):
    d = _load()
    w = d["weekly"][-1] if d["weekly"] else {}
    return {"all_time": d["counts"], "last_28d": w.get("by_kind", {}), "top_clusters": w.get("clusters", [])[:5]}
