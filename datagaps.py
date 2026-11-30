"""When data is missing, go get it (Faudel, Nov 29 2026, #5): "Whenever the team can't explain something or a card is thin,
log what's missing. Then find where to get it, what it costs and how to plug it in. Build the free ones. Paid ones go
through the money rule. Track which new data actually made our calls better."

memory/data_gaps.json {"gaps": {key: gap}}. A gap: need, why, first, last, count, status (open -> sourced -> built, or
waiting: needs a key / paid, waiting for Faudel's OK). The Hunter finds the sources (research/hunt/sources.json); a source
counts as built once the bot is reading its site (it shows up in the site-health record with successful requests).

value(st): per source, what its items did for us: first to report important news (news_latency), and the news calls the
team made from its items, right or wrong (the radar's record by source). New sources are compared on the same terms."""
import datetime as dt
import json
import os
import re
import urllib.parse

ROOT = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(ROOT, "memory", "data_gaps.json")


def _load():
    try:
        d = json.load(open(PATH))
    except Exception:
        d = {}
    d.setdefault("gaps", {})
    return d


def _save(d):
    d["updated"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    json.dump(d, open(PATH + ".tmp", "w"), indent=1)
    os.replace(PATH + ".tmp", PATH)


def log(key, need, why, d=None):
    own = d is None
    d = d or _load()
    g = d["gaps"].get(key)
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    if g:
        g["count"] += 1; g["last"] = now
    else:
        d["gaps"][key] = {"need": str(need)[:200], "why": str(why)[:300], "first": now, "last": now, "count": 1, "status": "open"}
    if own:
        _save(d)


def _host(u):
    try:
        return urllib.parse.urlsplit(u).hostname or ""
    except Exception:
        return ""


def sync(st):
    """Log gaps from thin cards and unexplained moves, send open ones to the Hunter, and mark sourced/built ones."""
    import hunt
    d = _load()
    try:
        import playbook
        for cid, c in playbook.load().items():
            if c.get("thin"):
                log(f"card:{cid}", f"more past examples of '{c['name']}' for {', '.join(c.get('thin_for', [])[:6])}",
                    f"the card has {c['examples_total']} examples", d)
    except Exception as e:
        print("gaps: cards", e)
    for s in (st.get("news_radar") or {}).get("spots") or []:
        if s.get("status") != "found" and s.get("date"):
            who = s.get("ticker") or ",".join(s.get("tickers") or [])
            log(f"spot:{s['date']}:{who}", f"a source that would have explained {who}'s {s.get('move_pct')}% move on {s['date']}",
                "the move had no cause in our news", d)
    # what the Hunter found: a gap is sourced when a source names it; built once we read that site successfully
    found = hunt.results("sources")
    sites = (st.get("source_health") or {}).get("sites") or {}
    for f in found:
        k = None
        if isinstance(f.get("for"), str):
            k = next((key for key in d["gaps"] if hunt.item_id("data_gap", key) == f["for"]), None)
        k = k or f"source:{f.get('need') or f.get('source')}"
        g = d["gaps"].setdefault(k, {"need": str(f.get("need") or f.get("source"))[:200], "why": "found by the Hunter",
                                     "first": f.get("found_at") or dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "count": 1})
        g.setdefault("last", g["first"])
        g["source"] = {x: f.get(x) for x in ("source", "url", "cost", "how", "plug_in", "status", "terms_ok")}
        h = _host(f.get("url") or "")
        cost = str(f.get("cost", "")).strip().lower()
        paid = "paid" in str(f.get("status", "")).lower() or not (cost in ("", "0", "$0") or cost.startswith("free"))
        email = "email" in str(f.get("how", "")).lower() or "account" in cost
        if h and (sites.get(h) or {}).get("calls_24h", 0) > (sites.get(h) or {}).get("failed_24h", 0):
            g["status"] = "built"
        elif paid:
            g["status"] = "waiting: paid (the money rule asks Faudel first)"
        elif email:
            g["status"] = "waiting: email-only (needs the bot inbox, if the re-test says it's worth it)"
        elif "key" in str(f.get("status", "")).lower():
            g["status"] = "waiting: needs a free key"
        else:
            g["status"] = "sourced"
    for k, g in d["gaps"].items():
        if g.get("status") == "open" and g.get("count", 0) >= 1 and not k.startswith(("card:", "spot:")):
            hunt.add("data_gap", k, f"Find where to get: {g['need']}", {"why": g["why"], "seen": g["count"]}, priority=3)
    _save(d)
    st["data_gaps"] = summary(d)
    return st["data_gaps"]


def summary(d=None):
    d = d or _load()
    by = {}
    for g in d["gaps"].values():
        s = g.get("status", "open").split(":")[0]
        by[s] = by.get(s, 0) + 1
    return {"gaps": len(d["gaps"]), "by_status": by,
            "waiting_on_faudel": [f"{g['need'][:80]} ({g['status']})" for g in d["gaps"].values() if str(g.get("status", "")).startswith("waiting")][:8]}


def value(st, days=30):
    """Which data made our calls better: per source, how often it was first to important news and how its news calls did."""
    out = {}
    cut = dt.datetime.now().timestamp() - days * 86400
    for x in st.get("news_latency") or []:
        if (x.get("seen") or 0) < cut:
            continue
        s = re.sub(r"\s+", " ", str(x.get("source") or "?"))[:40]
        o = out.setdefault(s, {"important_items": 0, "median_lag_min": None, "_lags": [], "calls": 0, "right": 0})
        o["important_items"] += 1
        if x.get("lag_min") is not None:
            o["_lags"].append(x["lag_min"])
    rec = ((st.get("news_radar") or {}).get("record") or {}).get("by_source") or {}
    for s, v in rec.items():
        o = out.setdefault(str(s)[:40], {"important_items": 0, "median_lag_min": None, "_lags": [], "calls": 0, "right": 0})
        o["calls"], o["right"] = v.get("n", 0), v.get("right", 0)
    for o in out.values():
        lags = sorted(o.pop("_lags"))
        o["median_lag_min"] = lags[len(lags) // 2] if lags else None
    return dict(sorted(out.items(), key=lambda kv: -(kv[1]["important_items"] + kv[1]["calls"]))[:15])
