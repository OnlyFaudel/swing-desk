"""The bench: nothing gets deleted (Faudel, Nov 29 2026, #1).

"Strategies, searches, sources and agent versions that stop working go to a bench instead of being retired or switched
off. That includes searches the radar retires after 21 days and any agent that costs more than it brings. Bench ideas
keep running on paper with no money wherever that's cheap, and their results keep getting logged. Tag every result with
the market conditions at the time, so we learn when an idea works, not just whether it does. When conditions change,
re-check the bench ideas that fit, and keep testing refined versions. A benched idea only gets money again by passing the
gate on new data, and every attempt counts in the trial ledger."

memory/bench.json {"items": {id: item}, "attempts": n}. An item: kind (search | source | agent_part | agent_version |
signal | strategy), name, benched (date), why, spec, paper (results with condition tags), good_conditions, status
(bench | retrial | returned), history. Items are never removed.

What runs on paper, and how it can come back (all on data from AFTER it was benched):
  search         every 6 hours a Google News read, saved to the vault only; back on trial when 2+ of its headlines match
                 stories the team rated material, or were first to a story
  source         retried by the fetchers; back when it answers 3 checks in a row
  agent_part     an AI part whose cost beat its value (the money rule moves its budget to its floor); its scored calls
                 keep counting and it comes back when its value beats its cost again
  agent_version  a rewritten agent (from the Hunter) runs beside the live one on a few calls a day; it takes over only by
                 beating the live version's probability score on the same prompts (15+ matched runs, a side with
                 no call scores 0.25, day-clustered paired t of -2 or better; Dec 20, imp-20261219-2)
  signal/strategy  tracked by the code that owns it (signals registry, practice book, Shadow Desk), tagged here
"""
import datetime as dt
import hashlib
import json
import os
import re
import time

import conditions

ROOT = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(ROOT, "memory", "bench.json")
LEDGER = os.path.join(ROOT, "research", "trial_ledger.json")


def _load():
    try:
        d = json.load(open(PATH))
    except Exception:
        d = {}
    d.setdefault("items", {}); d.setdefault("attempts", 0)
    return d


def _save(d):
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    d["updated"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    json.dump(d, open(PATH + ".tmp", "w"), indent=1)
    os.replace(PATH + ".tmp", PATH)


def bid(kind, name):
    return f"{kind}-" + hashlib.sha1(f"{kind}|{name}".encode()).hexdigest()[:10]


def add(kind, name, why, spec=None, day=None, d=None):
    """Put something on the bench (idempotent). A returned item that fails again comes back to the bench."""
    own = d is None
    d = d or _load()
    i = bid(kind, name)
    day = str(day or dt.date.today())
    it = d["items"].get(i)
    if it is None:
        first = f"{day}: on trial beside the live version: {str(why)[:150]}" if kind == "agent_version" else f"{day}: benched: {str(why)[:160]}"
        d["items"][i] = it = {"id": i, "kind": kind, "name": str(name)[:200], "benched": day, "why": str(why)[:300],
                              "spec": spec or {}, "paper": [], "status": "bench", "history": [first],
                              "cond_at_bench": conditions.tag(day)}
    elif it.get("status") != "bench":
        it["status"], it["benched"] = "bench", day
        it["history"].append(f"{day}: back to the bench: {str(why)[:160]}")
    if own:
        _save(d)
    return i


def record(i, value, day=None, note="", d=None):
    """One paper result for a bench item (value: a number, e.g. a return or 1/0), tagged with that day's conditions."""
    own = d is None
    d = d or _load()
    it = d["items"].get(i)
    if not it:
        return
    day = str(day or dt.date.today())
    it["paper"].append({"day": day, "v": value, "cond": conditions.key(conditions.tag(day)), "note": str(note)[:120]})
    it["paper"] = it["paper"][-400:]
    if own:
        _save(d)


def good_conditions(it, min_n=3):
    """Where the bench item's paper results were positive: {bucket: {n, avg, win_share}}."""
    by = {}
    for p in it.get("paper") or []:
        if isinstance(p.get("v"), (int, float)):
            by.setdefault(p.get("cond", "?"), []).append(float(p["v"]))
    return {b: {"n": len(v), "avg": round(sum(v) / len(v), 3), "win_share": round(sum(1 for x in v if x > 0) / len(v), 2)}
            for b, v in by.items() if len(v) >= min_n}


def _attempt(d, it, passed, why, today):
    """Every try at bringing something back counts in the trial ledger (research/trial_ledger.json, strategy 'bench')."""
    d["attempts"] = d.get("attempts", 0) + 1
    it.setdefault("attempts", []).append({"day": str(today), "passed": bool(passed), "why": str(why)[:200]})
    import trialbox  # the ledger's one safe writer: an unreadable ledger is never written back (Dec 5 2026)
    was, trialbox.LEDGER = trialbox.LEDGER, LEDGER
    try:
        trialbox.set_family("bench_returns", {
            "trials": d["attempts"],
            "verdict": (f"{today}: {d['attempts']} attempts to bring benched ideas back; "
                        f"{sum(1 for x in d['items'].values() if x.get('status') == 'returned')} returned. Latest: {it['name'][:80]}: "
                        + ("passed" if passed else "failed") + f" ({str(why)[:120]})")})
    finally:
        trialbox.LEDGER = was


def _words(s):
    return set(re.findall(r"[a-z0-9]{3,}", str(s).lower())) - {"the", "and", "for", "with", "from", "that", "this", "says", "will"}


def run_searches(st, now=None, every_hours=6, limit=40):
    """Benched searches keep reading the news on paper: one Google News read each, every 6 hours, into the vault only."""
    import news, ratekeeper, vault
    now = now or time.time()
    d = _load()
    done = 0
    for it in d["items"].values():
        if it["kind"] != "search" or it.get("status") != "bench":
            continue
        if now - it.get("_last_run", 0) < every_hours * 3600:
            continue
        if done >= limit:
            break
        it["_last_run"] = now
        q = it["spec"].get("q") or it["name"]
        ents = ratekeeper.parse(news._gnews(q, days=1), "Mozilla/5.0 SwingDesk bench")
        if ents is None:
            continue
        rows = [{"title": getattr(e, "title", "") or e.get("title", ""), "link": e.get("link", ""), "ts": time.mktime(e.published_parsed)
                 if e.get("published_parsed") else now, "summary": str(e.get("summary", ""))[:300]} for e in ents]
        vault.save("bench_search", f"bench: {q}", rows, it["spec"].get("tickers"))
        it.setdefault("seen", [])
        known = {s["t"] for s in it["seen"]}
        for r in rows:
            if r["title"] and r["title"] not in known:
                it["seen"].append({"t": r["title"][:200], "ts": r["ts"]})
        it["seen"] = it["seen"][-200:]
        done += 1
    _save(d)
    return done


def sync(st, today=None, cfg=None):
    """Daily: put newly retired things on the bench, score the bench on paper, and bring back what passes on new data."""
    today = today or dt.date.today()
    d = _load()
    out = {"benched": [], "returned": [], "rechecks": []}
    nr = st.get("news_radar") or {}
    # 1) the radar's retired searches -> bench (the radar marks them "bench" from now on)
    for tk, lst in (nr.get("topics") or {}).items():
        for x in lst:
            if x.get("status") in ("retired", "bench"):
                i = bid("search", x["q"])
                if i not in d["items"] or d["items"][i].get("status") == "returned" and x.get("status") in ("retired", "bench"):
                    add("search", x["q"], f"radar: {x.get('hits', 0)} headlines, {x.get('material', 0)} material after "
                        f"{'21 days on trial' if x.get('material', 0) < 2 else '60 days with nothing material'}",
                        {"q": x["q"], "tickers": x.get("tickers") or [tk]}, x.get("decided") or today, d)
                    out["benched"].append(x["q"])
                x["status"] = "bench"
    # 2) score benched searches: headlines that match a material news call (made after it was benched)
    material = [c for c in (nr.get("calls") or []) if (c.get("materiality") or 0) >= 7]
    for it in d["items"].values():
        if it["kind"] != "search" or it.get("status") != "bench":
            continue
        since = dt.datetime.fromisoformat(it["benched"]).timestamp()
        hits = []
        for s in it.get("seen") or []:
            if s["ts"] < since:
                continue
            w = _words(s["t"])
            for c in material:
                if abs((c.get("ts") or 0) - s["ts"]) < 3 * 86400 and len(w & _words(c.get("title"))) >= max(3, len(w) // 3):
                    hits.append((s, c)); break
        if hits and len(hits) != it.get("_hits_logged"):
            it["_hits_logged"] = len(hits)
            record(it["id"], len(hits), today, f"{len(hits)} material matches since benched", d)
        if len(hits) >= 2:
            it["status"] = "retrial"
            it["history"].append(f"{today}: back on trial: {len(hits)} of its headlines matched material stories since it was benched")
            _attempt(d, it, True, f"{len(hits)} material matches on new data", today)
            for tk, lst in (nr.get("topics") or {}).items():
                for x in lst:
                    if x["q"] == it["spec"].get("q"):
                        x.update(status="trial", added=str(today), hits=0, material=0, decided=None)
            out["returned"].append(it["name"])
    # 3) dead sources -> bench; back after 3 good checks in a row
    sites = (st.get("source_health") or {}).get("sites") or {}
    for h, v in sites.items():
        for u in v.get("gone") or []:
            add("source", u, f"{h}: page gone (404/410)", {"url": u, "host": h}, today, d)
    for it in d["items"].values():
        if it["kind"] != "source" or it.get("status") != "bench":
            continue
        v = sites.get(it["spec"].get("host")) or {}
        back = it["spec"].get("url") not in (v.get("gone") or []) and v.get("status") == "ok"
        if it.get("_last_check") != str(today):
            it["_last_check"] = str(today)
            record(it["id"], 1 if back else 0, today, "answers" if back else "still gone", d)
        streak = 0
        for p in reversed(it["paper"]):
            if p["v"] != 1:
                break
            streak += 1
        if streak >= 3:
            it["status"] = "returned"; it["history"].append(f"{today}: answering again 3 checks in a row")
            _attempt(d, it, True, "answered 3 checks in a row", today)
            out["returned"].append(it["name"])
    # 4) AI parts that cost more than they bring (the money rule's evidence: 10+ scored calls)
    rep = st.get("ledger_report") or {}
    for p, v in (rep.get("parts") or {}).items():
        if not isinstance(v, dict):
            continue
        n, val, cost = v.get("scored", 0), v.get("value_30d_usd"), v.get("cost_30d_usd")
        if n and n >= 10 and val is not None and cost and val < cost:
            i = add("agent_part", p, f"cost ${cost:.2f} vs value ${val:.2f} over {n} scored calls (the money rule)", {"part": p}, today, d)
            record(i, round(val - cost, 2), today, "value minus cost this month", d)
        elif bid("agent_part", p) in d["items"] and d["items"][bid("agent_part", p)].get("status") == "bench" and n and n >= 10 and val is not None and cost and val >= cost:
            it = d["items"][bid("agent_part", p)]
            it["status"] = "returned"; it["history"].append(f"{today}: value ${val:.2f} beat cost ${cost:.2f} again")
            _attempt(d, it, True, f"value {val:.2f} >= cost {cost:.2f} on new calls", today)
            out["returned"].append(p)
    # 5) rewritten agents: candidates from the Hunter go on the bench; promotion is decided in agent_versions()
    try:
        import hunt
        for c in hunt.results("agent_candidates"):
            if c.get("role") and c.get("text"):
                name = c.get("version") or f"{c['role']}-{hashlib.sha1(c['text'].encode()).hexdigest()[:6]}"
                i = bid("agent_version", name)
                if i not in d["items"]:
                    add("agent_version", name, f"rewrite of {c['role']}: {str(c.get('why', ''))[:200]}",
                        {"role": c["role"], "text": str(c["text"])[:3000], "version": name, "from": c.get("for")}, today, d)
                    d["items"][i]["status"] = "shadow"
    except Exception as e:
        print("bench: agent candidates", e)
    # 5b) rules that failed the long test and trade on paper only (the practice book, recent.py) and retired signals
    try:
        book = json.load(open(os.path.join(ROOT, "memory", "recent_book.json")))
        for r in book.get("closed") or []:
            i = add("strategy", f"practice rule {r['rule']}", "made money 2019-2026 but failed 2008-2018: paper only (recent.py)",
                    {"rule": r["rule"], "where": "memory/recent_book.json"}, r.get("date"), d)
            it = d["items"][i]
            k = f"{r['t']}|{r['date']}"
            if k not in it.setdefault("_seen", []):
                it["_seen"] = (it["_seen"] + [k])[-500:]
                record(i, r.get("vs_spy", r.get("ret")), r.get("exit_date") or r.get("date"), f"{r['t']} {r.get('ret', 0):+.1f}%", d)
    except Exception as e:
        print("bench: practice book", e)
    try:
        import signals
        for name, sg in (signals.registry().get("signals") or {}).items():
            if sg.get("status") == "retired":
                add("signal", name, f"retired by its drift rule: {str(sg.get('retired_why') or sg.get('evidence') or '')[:150]}",
                    {"signal": name, "where": "research/signals_registry.json"}, sg.get("retired_on") or today, d)
    except Exception as e:
        print("bench: signals", e)
    # 6) when the weather changes, re-check the bench ideas that did well in the new weather
    ch = conditions.regime_change(today)
    if ch and d.get("_last_regime") != json.dumps(ch[1], sort_keys=True):
        d["_last_regime"] = json.dumps(ch[1], sort_keys=True)
        new_bucket = conditions.key({**conditions.tag(today), **ch[1]})
        try:
            import hunt
            for it in d["items"].values():
                g = good_conditions(it).get(new_bucket)
                if it.get("status") == "bench" and g and g["avg"] > 0:
                    hunt.add("bench_recheck", f"{it['id']}|{today}", f"Conditions changed to {new_bucket}: re-test benched {it['kind']} '{it['name'][:80]}'",
                             {"item": {k: it.get(k) for k in ("id", "kind", "name", "why", "spec", "benched")}, "in_these_conditions": g,
                              "change": {"from": ch[0], "to": ch[1]}}, priority=3)
                    _attempt(d, it, False, f"re-check queued after conditions changed to {new_bucket}", today)
                    out["rechecks"].append(it["name"])
        except Exception as e:
            print("bench: re-checks", e)
    for it in d["items"].values():
        it["good_conditions"] = good_conditions(it)
    _save(d)
    st["bench_view"] = view(d)
    return out


def shadow_candidates(role):
    """Active rewritten versions of an agent (on the bench, running beside the live one)."""
    d = _load()
    return [it for it in d["items"].values() if it["kind"] == "agent_version" and it.get("status") == "shadow"
            and it["spec"].get("role") == role]


def live_override(role):
    """Instructions added to an agent's role after a rewritten version beat the old one (None if none)."""
    d = _load()
    for it in d["items"].values():
        if it["kind"] == "agent_version" and it.get("status") == "live" and it["spec"].get("role") == role:
            return it["spec"].get("text"), it["spec"].get("version")
    return None


ABSTAIN = 0.25  # no call scores like a call at 50%: p is floored at 0.5, so a 50/50 call and no call are the same forecast


def matched(st, role, ver):
    """The rewrite and the live agent on the same prompts (imp-20261219-2): each shadow run in state "bench_runs" holds the
    ticker each side called (or None). A run where neither called says nothing and is skipped; a side with no call scores
    0.25; a run whose call isn't graded yet waits. Returns [{day, live, cand}] in Brier, lower is better."""
    calls = st.get("calls") or []
    out = []
    for r in st.get("bench_runs") or []:
        if r.get("role") != role or r.get("ver") != ver or not (r.get("live") or r.get("cand")):
            continue
        sc = {}
        for side, who in (("live", role), ("cand", f"{role}@{ver}")):
            t = r.get(side)
            if not t:
                sc[side] = ABSTAIN
                continue
            c = next((x for x in calls if x.get("role") == who and x.get("ticker") == t and x.get("date") == r.get("day")), None)
            if c is None:
                sc[side] = ABSTAIN  # the call was never recorded (no price): the team never saw it
            elif c.get("result") is None or c.get("brier") is None:
                sc = None
                break
            else:
                sc[side] = float(c["brier"])
        if sc is not None:
            out.append({"day": r.get("day"), "live": sc["live"], "cand": sc["cand"]})
    return out


def paired(rows):
    """Candidate minus live, one mean per day (runs on one day share the market), with the t across days."""
    by = {}
    for x in rows:
        by.setdefault(x["day"], []).append(x["cand"] - x["live"])
    m = [sum(v) / len(v) for v in by.values()]
    k = len(m)
    if k < 2:
        return {"runs": len(rows), "days": k, "diff": round(m[0], 4) if m else None, "t": None}
    mu = sum(m) / k
    sd = (sum((v - mu) ** 2 for v in m) / (k - 1)) ** 0.5
    t = mu / (sd / k ** 0.5) if sd > 0 else (-99.0 if mu < 0 else 99.0 if mu > 0 else 0.0)
    return {"runs": len(rows), "days": k, "diff": round(mu, 4), "t": round(t, 2)}


def agent_versions(st, today=None, min_n=15, margin=0.01, min_days=5, bar=2.0):
    """A rewritten agent takes over only by beating the live version's probability score on the same prompts: 15+ matched
    runs over 5+ days, at least 0.01 better per day on average, and a day-clustered paired t of -2 or better (stricter
    than the old 0.01 margin alone). 45 matched runs without that and it goes back to the bench."""
    today = today or dt.date.today()
    d = _load()
    calls = st.get("calls") or []
    changed = []
    for it in d["items"].values():
        if it["kind"] != "agent_version" or it.get("status") != "shadow":
            continue
        role, ver = it["spec"]["role"], it["spec"]["version"]
        since = it["benched"]
        import grading  # bets, not calls: one agent's calls on the same day, group and direction count once (Dec 2 audit)
        live = grading.bets([c for c in calls if c.get("role") == role and c.get("date", "") >= since])
        cand = grading.bets([c for c in calls if c.get("role") == f"{role}@{ver}"])
        rows = matched(st, role, ver)
        pr = paired(rows)
        it["score"] = {"live": {"n": len(live), "brier": round(sum(b["brier"] for b in live) / len(live), 4) if live else None},
                       "candidate": {"n": len(cand), "brier": round(sum(b["brier"] for b in cand) / len(cand), 4) if cand else None},
                       "counts": "bets", "matched": pr}
        if pr["runs"] >= min_n and pr["days"] >= min_days:
            lb = sum(x["live"] for x in rows) / len(rows)
            cb = sum(x["cand"] for x in rows) / len(rows)
            passed = pr["diff"] < -margin and pr["t"] is not None and pr["t"] <= -bar
            _attempt(d, it, passed, f"candidate {cb:.3f} vs live {lb:.3f} probability score on {pr['runs']} matched runs over "
                                    f"{pr['days']} days (no call = 0.25), t {pr['t']} vs bar {bar}", today)
            if passed:
                for other in d["items"].values():  # the old live version goes to the bench
                    if other["kind"] == "agent_version" and other.get("status") == "live" and other["spec"].get("role") == role:
                        other["status"] = "bench"; other["history"].append(f"{today}: replaced by {ver}")
                it["status"] = "live"; it["history"].append(f"{today}: took over ({cb:.3f} vs {lb:.3f})")
                changed.append((role, ver, "took over"))
            elif pr["runs"] >= 3 * min_n:
                it["status"] = "bench"; it["history"].append(f"{today}: did not beat the live version after {pr['runs']} matched runs")
                changed.append((role, ver, "benched"))
    _save(d)
    return changed


def view(d=None):
    d = d or _load()
    items = list(d["items"].values())
    by = {}
    for it in items:
        by.setdefault(it["kind"], {}).setdefault(it.get("status", "bench"), 0)
        by[it["kind"]][it.get("status", "bench")] += 1
    return {"items": len(items), "attempts": d.get("attempts", 0), "by_kind": by,
            "recent": [{k: it.get(k) for k in ("kind", "name", "status", "benched", "why")} for it in
                       sorted(items, key=lambda x: x.get("benched", ""))[-8:]]}


def week(today=None, days=7):
    """What was benched, came back or started shadowing this week (for the Saturday evolution report)."""
    today = today or dt.date.today()
    cut = str(today - dt.timedelta(days=days))
    d = _load()
    benched, back, shadow = [], [], []
    for it in d["items"].values():
        for h in it.get("history") or []:
            if h[:10] >= cut:
                if "back on trial" in h or "took over" in h or "answering again" in h or "beat cost" in h:
                    back.append(f"{it['kind']}: {it['name'][:70]}")
                elif "benched" in h or "back to the bench" in h or "replaced by" in h:
                    benched.append(f"{it['kind']}: {it['name'][:70]}")
        if it["kind"] == "agent_version" and it.get("status") == "shadow" and it.get("benched", "") >= cut:
            shadow.append(it["name"])
    return {"benched": benched, "returned": back, "new_agent_versions": shadow, "attempts_total": d.get("attempts", 0)}
