"""Builds the Control Center (docs/index.html), and the Lab's hourly prices in the private data folder."""
import json, os

ROOT = os.path.dirname(os.path.abspath(__file__))


def slim(state):
    """Only what the page shows: the full record (2.5 MB of practice trades, caches, seen-lists) stays in state.json."""
    s = {k: v for k, v in state.items() if k not in ("cache", "seen_news", "intel_handed", "alpaca_seen_fills", "audits", "learning_log",
                                                     "setup_log", "research_candidates", "stocktwits", "intel_history", "event_memory",
                                                     "agent_clock")}  # the page shows agent_schedule, not the clock's raw counts
    sh = state.get("shadow_desk") or {}
    try:
        import shadow
        recent = shadow.trades(state)[-50:] if not sh.get("trades") else sh["trades"][-50:]
    except Exception:
        recent = (sh.get("trades") or [])[-50:]
    s["shadow_desk"] = {"trades": recent, "last_run": sh.get("last_run"), "count": sh.get("count")}
    s["news_feed"] = (state.get("news_feed") or [])[-30:]
    s["desk_log"] = (state.get("desk_log") or [])[-15:]
    s["orders_log"] = (state.get("orders_log") or [])[-60:]
    s["chats"] = (state.get("chats") or [])[-80:]
    s["feed"] = (state.get("feed") or [])[-200:]
    s["calls"] = (state.get("calls") or [])[-150:]
    try:  # the team book, the Pattern Lab and the social pulse, trimmed to what the page shows
        import teambook
        s["team_board"] = teambook.board(state)
    except Exception as e:
        print("team board", e)
    s.pop("team_pools", None)
    s["team_picks"] = (state.get("team_picks") or [])[-20:]
    pb = state.get("pattern_book") or {}
    s["pattern_book"] = {k: pb.get(k) for k in ("view", "latest", "trials", "hurdle")}
    so = state.get("social") or {}
    if so:
        s["social"] = {"at": so.get("at"), "spikes": so.get("spikes"), "sources": so.get("sources"),
                       "pulse": {t: {"st": ((p.get("stocktwits") or {}).get("per_hour")), "x": p.get("vs_normal"),
                                     "bull": (p.get("stocktwits") or {}).get("bull"), "bear": (p.get("stocktwits") or {}).get("bear"),
                                     "posts": sum((p.get(k) or {}).get("posts", 0) for k in ("reddit", "bluesky", "youtube"))}
                                 for t, p in (so.get("pulse") or {}).items()},
                       "follow": {src: sorted(f, key=lambda a: -(f[a]["eng"] + 5 * f[a]["posts"]))[:5] for src, f in (so.get("follow") or {}).items()}}
    gp = state.get("galapagos") or {}  # the Galápagos page: its view only (percentages and trades, no price series)
    s["galapagos"] = gp.get("view") or {"islands": [], "gates": gp.get("gates") or {}}
    try:  # no raw prices on the public page (Dec 3): percentages, our own positions' marks and the benchmark's value
        import pricepublic
        for k in pricepublic.PRIVATE_KEYS:
            s.pop(k, None)
        s.update(pricepublic.view(state))
    except Exception as e:
        for k in ("last_prices", "spark"):
            s.pop(k, None)
        print("price view", type(e).__name__, str(e)[:120])
    s.pop("news_radar", None)
    s.pop("news_latency", None)  # summarised in news_radar.speed
    try:  # the news radar: blind spots, learned searches and how well the team reads news (st["radar"] is the options radar)
        import radar
        if state.get("news_radar"):
            s["news_radar"] = radar.summary(state)
    except Exception as e:
        print("radar summary", e)
    return s


def build(state, cfg, embed_lab=None, out=None, banner=None):
    full_feed = (state.get("feed") or [])[:-200]  # the page embeds the newest 200; the rest go to the archive file
    state = slim(state)
    html = open(os.path.join(ROOT, "web", "app.html")).read()
    engine = open(os.path.join(ROOT, "web", "engine.js")).read()
    try:
        gp_js = open(os.path.join(ROOT, "web", "galapagos.js")).read()
    except FileNotFoundError:
        gp_js = ""
    html = (html.replace("__ENGINE__", engine)
            .replace("__STATE__", json.dumps(state, default=str).replace("</", "<\\/"))
            .replace("__CFG__", json.dumps(cfg))
            .replace("__LAB__", json.dumps(embed_lab, separators=(",", ":")) if embed_lab else "null")
            .replace("__GALAPAGOS__", gp_js.replace("</", "<\\/"))
            .replace("__BANNER__", f'<div class="verdict warn" style="margin:0 0 14px">{banner}</div>' if banner else ""))
    out = out or os.path.join(ROOT, "docs", "index.html")
    try:  # every post ever kept (up to the state cap), loaded only when the owner scrolls past the newest 200
        json.dump(full_feed, open(os.path.join(os.path.dirname(out), "feed_archive.json"), "w"), default=str, separators=(",", ":"))
    except Exception as e:
        print("feed archive", e)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w").write(html)
    return out


def write_lab(hourly, path=None):
    """Compact hourly OHLC for the in-browser Lab (written by the Monday ranking run). Raw prices never go on the public
    page (Dec 2: the data's terms don't allow sharing it), so the file lives in the private data folder data/intraday/
    (a link into swing-desk-data on the VM, ignored by the public repo)."""
    d = {}
    for t, h in hourly.items():
        if h is None or len(h) < 400:
            continue
        r = lambda s: [round(float(v), 2) for v in s]
        d[t] = {"t": [int(x.timestamp()) for x in h.index], "o": r(h.Open), "h": r(h.High), "l": r(h.Low), "c": r(h.Close)}
    path = path or os.path.join(ROOT, "data", "intraday", "lab_hourly.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(d, open(path, "w"), separators=(",", ":"))
    return d
