"""Social Listener: who is talking about our stocks, how fast, and which posters are worth following.

Only official or openly offered routes, so nothing here can get the desk banned or sued:
  StockTwits  public symbol streams (no key)
  Reddit      the official Data API (REDDIT_CLIENT_ID / REDDIT_SECRET, a free "script" app at reddit.com/prefs/apps), plus
              the ApeWisdom mention counts the desk already uses (no key)
  Bluesky     the open AT Protocol search (no key; BSKY_HANDLE / BSKY_APP_PASSWORD if Bluesky asks for a login)
  YouTube     the official Data API (YOUTUBE_API_KEY from the desk's Google Cloud project; ~6 searches a day of 100 free)
X (Twitter) needs a paid API and Instagram/TikTok have no search API for this, so they are covered by the scheduled
Explorer researcher through what search engines surface, never by scraping.

Each run: sift every source for our tickers and names, count posts and engagement, compare with the stock's own normal
(a 5x jump in chatter is the signal, not the raw count), keep the most-engaged posts, and FOLLOW the authors who keep
posting about our names with real engagement (their next posts are checked first). Everything is saved to data/social/
so the Pattern Lab can test chatter-based patterns once there is history. Research so far (intel.py): retail buzz
surges tend to reverse over 5-20 days, so a spike is a don't-chase flag, not a buy signal.
"""
import base64, datetime as dt, json, os, re, statistics, time, urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(ROOT, "data", "social")
UA = "SwingDesk/1.0 personal research (paper trading bot)"
NAMES = {"CCJ": "Cameco", "NXE": "NexGen Energy", "UEC": "Uranium Energy Corp", "DNN": "Denison Mines", "UUUU": "Energy Fuels",
         "LEU": "Centrus", "BWXT": "BWX Technologies", "CEG": "Constellation Energy", "VST": "Vistra", "TLN": "Talen Energy",
         "OKLO": "Oklo Inc|Oklo stock|Oklo shares|Oklo's Aurora|Oklo Aurora", "SMR": "NuScale", "NNE": "Nano Nuclear",
         "LTBR": "Lightbridge Corp", "ASPI": "ASP Isotopes", "GEV": "GE Vernova"}  # | = alternatives ('Oklo' alone is also the 2-billion-year-old natural reactor)
NUCLEAR_SUBS = {"UraniumSqueeze", "uraniumstocks", "nuclear", "NuclearPower"}  # bare tickers are safe to count only here
AMBIGUOUS = {"SMR", "LEU"}  # also plain words in nuclear talk (small modular reactor, low-enriched uranium): need the $
SUBREDDITS = ["UraniumSqueeze", "uraniumstocks", "nuclear", "NuclearPower", "wallstreetbets", "stocks", "investing", "energy"]
TOPICS = ["uranium stocks", "nuclear stocks", "SMR stocks", "uranium price"]


def _get(url, headers=None, data=None, timeout=20):
    """JSON through the ratekeeper (timeout; the site alone waits when it pushes back)."""
    import ratekeeper
    return json.loads(ratekeeper.fetch(url, {"User-Agent": UA, **(headers or {})}, data=data, timeout=timeout))


def _clean(s, n=200):
    return re.sub(r"\s+", " ", str(s or "")).strip()[:n]


def tickers_in(text, universe, strict=False):
    """Tickers a post is about. strict (any general feed or search): only $CASHTAGS and company names count, because bare
    tickers collide with other words across languages (on Bluesky 'CCJ' is mostly Brazil's Senate justice committee)."""
    up = text or ""
    hits = {t for t in universe if re.search(r"(?<![A-Za-z])" + (r"\$" if (strict or t in AMBIGUOUS) else r"\$?") + t + r"(?![A-Za-z])", up)}
    low = up.lower()
    hits |= {t for t, n in NAMES.items() if t in universe and any(x.lower() in low for x in n.split("|"))}
    return hits


# ------------------------------------------------------------------ sources
def stocktwits(t):
    d = _get(f"https://api.stocktwits.com/api/2/streams/symbol/{t}.json")
    msgs = d.get("messages", [])
    times = [dt.datetime.fromisoformat(m["created_at"].replace("Z", "+00:00")) for m in msgs if m.get("created_at")]
    span_h = max((max(times) - min(times)).total_seconds() / 3600, 0.05) if len(times) > 1 else None
    tags = [((m.get("entities") or {}).get("sentiment") or {}).get("basic") for m in msgs]
    try:  # every message to the vault (vault.py): who, what, their bull/bear tag, likes
        import vault
        vault.save("social", "StockTwits", [{"title": _clean(m.get("body"), 300), "link": f"https://stocktwits.com/message/{m.get('id')}",
                                             "ts": dt.datetime.fromisoformat(m["created_at"].replace("Z", "+00:00")).timestamp() if m.get("created_at") else None,
                                             "who": (m.get("user") or {}).get("username"), "tag": tg, "likes": (m.get("likes") or {}).get("total", 0)}
                                            for m, tg in zip(msgs, tags)], [t])
    except Exception as e:
        print("vault stocktwits", e)
    top = sorted(msgs, key=lambda m: -((m.get("likes") or {}).get("total", 0)))[:3]
    return {"per_hour": round(len(msgs) / span_h, 2) if span_h else None, "bull": tags.count("Bullish"), "bear": tags.count("Bearish"),
            "watchers": (d.get("symbol") or {}).get("watchlist_count"),
            "top": [{"who": (m.get("user") or {}).get("username"), "text": _clean(m.get("body"), 160),
                     "likes": (m.get("likes") or {}).get("total", 0), "followers": (m.get("user") or {}).get("followers", 0)} for m in top],
            "authors": [((m.get("user") or {}).get("username"), (m.get("user") or {}).get("followers", 0), (m.get("likes") or {}).get("total", 0))
                        for m in msgs]}


def _reddit_token():
    cid, sec = os.environ.get("REDDIT_CLIENT_ID"), os.environ.get("REDDIT_SECRET")
    if not (cid and sec):
        return None
    d = _get("https://www.reddit.com/api/v1/access_token", data=b"grant_type=client_credentials",
             headers={"Authorization": "Basic " + base64.b64encode(f"{cid}:{sec}".encode()).decode()})
    return d.get("access_token")


def reddit_search(tok, universe, follow):
    """New posts in our subreddits plus an all-Reddit search for our names, and the latest posts of followed authors."""
    H = {"Authorization": f"bearer {tok}"}
    posts = []
    q = " OR ".join(f'"{NAMES[t].split("|")[0]}"' for t in list(NAMES)[:12]) + " OR uranium OR \"nuclear stocks\""
    urls = [f"https://oauth.reddit.com/r/{s}/new?limit=50" for s in SUBREDDITS]
    urls.append("https://oauth.reddit.com/search?" + urllib.parse.urlencode({"q": q, "sort": "new", "t": "day", "limit": 100}))
    urls += [f"https://oauth.reddit.com/user/{a}/submitted?limit=10" for a in list(follow)[:15]]
    for u in urls:
        try:
            for c in _get(u, headers=H)["data"]["children"]:
                d = c["data"]
                text = f"{d.get('title', '')} {d.get('selftext', '')}"
                tk = tickers_in(text, universe, strict=str(d.get("subreddit")) not in NUCLEAR_SUBS)
                if tk:
                    posts.append({"src": "reddit", "who": d.get("author"), "where": "r/" + str(d.get("subreddit")), "tickers": sorted(tk),
                                  "text": _clean(d.get("title"), 200), "eng": int(d.get("score", 0)) + int(d.get("num_comments", 0)),
                                  "ts": int(d.get("created_utc", 0)), "link": "https://reddit.com" + d.get("permalink", ""), "id": d.get("id")})
        except Exception as e:
            print("reddit", u[:60], e)
    return posts


def _bsky_token():
    h, p = os.environ.get("BSKY_HANDLE"), os.environ.get("BSKY_APP_PASSWORD")
    if not (h and p):
        return None
    d = _get("https://bsky.social/xrpc/com.atproto.server.createSession", data=json.dumps({"identifier": h, "password": p}).encode(),
             headers={"Content-Type": "application/json"})
    return d.get("accessJwt")


def bluesky_search(universe, follow, since_h=24):
    posts, tok = [], None
    queries = [f"${t}" for t in ("CCJ", "OKLO", "SMR", "NNE", "LEU", "CEG", "VST", "UEC")] + ["uranium", "Cameco", "Oklo", "NuScale"]
    for q in queries:
        url = "https://api.bsky.app/xrpc/app.bsky.feed.searchPosts?" + urllib.parse.urlencode({"q": q, "limit": 50, "sort": "latest", "lang": "en"})
        try:
            try:
                d = _get(url, headers={"Authorization": f"Bearer {tok}"} if tok else None)
            except urllib.error.HTTPError as e:
                if e.code not in (401, 403) or tok is not None:
                    raise
                tok = _bsky_token()
                if not tok:
                    return posts
                d = _get("https://bsky.social/xrpc/app.bsky.feed.searchPosts?" + urllib.parse.urlencode({"q": q, "limit": 50, "sort": "latest", "lang": "en"}),
                         headers={"Authorization": f"Bearer {tok}"})
            for p in d.get("posts", []):
                text = (p.get("record") or {}).get("text", "")
                tk = tickers_in(text, universe, strict=True)
                if not tk:
                    continue
                ts = (p.get("record") or {}).get("createdAt", "")
                posts.append({"src": "bluesky", "who": (p.get("author") or {}).get("handle"), "tickers": sorted(tk), "text": _clean(text, 200),
                              "eng": int(p.get("likeCount", 0)) + 2 * int(p.get("repostCount", 0)) + int(p.get("replyCount", 0)),
                              "ts": int(dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()) if ts else 0,
                              "link": f"https://bsky.app/profile/{(p.get('author') or {}).get('handle')}/post/{p.get('uri', '').split('/')[-1]}",
                              "id": p.get("uri")})
        except Exception as e:
            print("bluesky", q, e)
    return posts


def youtube_search(universe, follow):
    key = os.environ.get("YOUTUBE_API_KEY")
    if not key:
        return []
    after = (dt.datetime.utcnow() - dt.timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    posts, errors = [], []
    for q in TOPICS + ["Cameco stock", "Oklo stock"]:
        try:
            d = _get("https://www.googleapis.com/youtube/v3/search?" + urllib.parse.urlencode(
                {"part": "snippet", "q": q, "type": "video", "order": "date", "publishedAfter": after, "maxResults": 25, "key": key}))
            for it in d.get("items", []):
                sn = it.get("snippet") or {}
                text = f"{sn.get('title', '')} {sn.get('description', '')}"
                tk = tickers_in(text, universe, strict=True) or {"SECTOR"}
                posts.append({"src": "youtube", "who": sn.get("channelTitle"), "tickers": sorted(tk), "text": _clean(sn.get("title"), 160),
                              "eng": 0, "ts": int(dt.datetime.fromisoformat(sn.get("publishedAt", "1970-01-01T00:00:00Z").replace("Z", "+00:00")).timestamp()),
                              "link": f"https://youtube.com/watch?v={(it.get('id') or {}).get('videoId')}", "id": (it.get("id") or {}).get("videoId"),
                              "topic": q})
        except Exception as e:
            import secrets_guard  # the key travels in YouTube's URL
            errors.append(secrets_guard.scrub(f"{type(e).__name__}: {e}")[:120])
            print("youtube", q, errors[-1])
    if errors and not posts:  # every search failed: say so instead of looking healthy
        raise RuntimeError(f"all {len(errors)} YouTube searches failed: {errors[0]}")
    return posts


# ------------------------------------------------------------------ one listening pass
def run(st, tickers, apewisdom=None):
    """One pass over every source. Updates st['social'] and appends to data/social/. Returns the pulse per ticker."""
    universe = sorted(set(tickers) | set(NAMES))
    S = st.setdefault("social", {"follow": {}, "hist": {}})
    now = int(time.time())
    pulse = {t: {} for t in universe}
    sources = {"stocktwits": "ok"}
    fails = 0
    for t in universe:
        if fails >= 3:  # the service is down or limiting us: try again next pass
            break
        try:
            s = stocktwits(t)
            fails = 0
            pulse[t]["stocktwits"] = {k: s[k] for k in ("per_hour", "bull", "bear", "watchers", "top")}
            for who, fol, likes in s["authors"]:
                if who and (likes >= 3 or fol >= 2000):
                    _follow(S, "stocktwits", who, t, likes)
        except Exception as e:
            fails += 1
            sources["stocktwits"] = f"error: {str(e)[:80]}"
        time.sleep(0.4)
    posts = []
    try:
        tok = _reddit_token()
        sources["reddit"] = "ok" if tok else "no key (REDDIT_CLIENT_ID / REDDIT_SECRET)"
        if tok:
            posts += reddit_search(tok, universe, S["follow"].get("reddit", {}))
    except Exception as e:
        sources["reddit"] = f"error: {str(e)[:80]}"
    try:
        b = bluesky_search(universe, S["follow"].get("bluesky", {}))
        posts += b
        sources["bluesky"] = "ok" if b or not os.environ.get("BSKY_HANDLE") else "ok (no posts)"
    except Exception as e:
        sources["bluesky"] = f"error: {str(e)[:80]}"
    if os.environ.get("YOUTUBE_API_KEY") and S.get("yt_day") != str(dt.date.today()) and dt.datetime.now().hour >= 17:
        S["yt_day"] = str(dt.date.today())  # ~6 searches once a day keeps well inside the free quota
        try:
            posts += youtube_search(universe, S["follow"].get("youtube", {}))
            sources["youtube"] = "ok"
        except Exception as e:
            sources["youtube"] = f"error: {str(e)[:100]}"
    else:
        sources["youtube"] = "ok (daily)" if os.environ.get("YOUTUBE_API_KEY") else "no key (YOUTUBE_API_KEY)"
    seen_path = os.path.join(DIR, "_seen.json")  # ids of posts already counted (kept out of state.json and out of git)
    try:
        seen_list = json.load(open(seen_path))
    except Exception:
        seen_list = []
    seen = set(seen_list)
    fresh = [p for p in posts if p.get("id") and p["id"] not in seen and now - p.get("ts", now) < 3 * 86400]
    try:  # every post to the vault (vault.py)
        import vault
        for src in sorted({p.get("src") for p in fresh}):
            vault.save("social", src, [{"title": p.get("text"), "link": p.get("link") or f"{src}:{p['id']}", "ts": p.get("ts"),
                                        "who": p.get("who"), "eng": p.get("eng"), "tk": p.get("tickers")} for p in fresh if p.get("src") == src])
    except Exception as e:
        print("vault social", e)
    os.makedirs(DIR, exist_ok=True)
    json.dump((seen_list + [p["id"] for p in fresh])[-5000:], open(seen_path, "w"))
    S.pop("seen", None)
    for p in fresh:
        for t in p["tickers"]:
            d = pulse.setdefault(t, {}).setdefault(p["src"], {"posts": 0, "eng": 0, "top": []})
            d["posts"] += 1
            d["eng"] += p["eng"]
            d["top"] = sorted(d["top"] + [{k: p.get(k) for k in ("who", "text", "eng", "link")}], key=lambda x: -x["eng"])[:3]
        if p.get("who") and (p["eng"] >= 20 or p["src"] == "youtube"):
            for t in p["tickers"][:3]:
                _follow(S, p["src"], p["who"], t, p["eng"])
    if apewisdom:
        for t, r in apewisdom.items():
            if t in pulse and isinstance(r, dict):
                pulse[t]["reddit_mentions"] = {"rank": r.get("rank"), "mentions_24h": r.get("mentions_24h"), "prev_24h": r.get("mentions_prev_24h")}
        if isinstance(apewisdom.get("_by_forum"), dict):
            _save_forums(apewisdom, universe, now)
    # each stock against its own normal: StockTwits messages per hour vs the median of the last ~3 weeks of passes
    spikes = []
    for t, p in pulse.items():
        h = S["hist"].setdefault(t, [])
        v = (p.get("stocktwits") or {}).get("per_hour")
        base = statistics.median(h) if len(h) >= 8 else None
        if v is not None:
            p["vs_normal"] = round(v / base, 1) if base else None
            if base and v >= 4 * base and v >= 2:
                spikes.append(f"{t} StockTwits chatter {p['vs_normal']}x its normal")
            S["hist"][t] = (h + [v])[-200:]
        m = p.get("reddit_mentions") or {}
        if m.get("mentions_24h") and m.get("prev_24h") and m["mentions_24h"] >= 3 * max(1, m["prev_24h"]) and m["mentions_24h"] >= 10:
            spikes.append(f"{t} Reddit mentions {m['mentions_24h']} vs {m['prev_24h']} the day before")
    _trim_follow(S)
    S.update({"at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "sources": sources, "spikes": spikes,
              "pulse": {t: p for t, p in pulse.items() if p}})
    if now - S.get("saved_at", 0) >= 3300:  # history for the Pattern Lab: one row per stock per hour
        S["saved_at"] = now
        _save(pulse, now)
    return S


def _follow(S, src, who, t, eng):
    f = S["follow"].setdefault(src, {})
    a = f.setdefault(who, {"since": str(dt.date.today()), "posts": 0, "eng": 0, "tickers": []})
    a["posts"] += 1
    a["eng"] += int(eng or 0)
    a["last"] = str(dt.date.today())
    if t not in a["tickers"]:
        a["tickers"] = (a["tickers"] + [t])[-6:]


def _trim_follow(S, keep=60):
    """Darwin for posters: keep the ones who post about our names often and get engagement; drop the rest."""
    for src, f in S["follow"].items():
        if len(f) > keep:
            best = sorted(f.items(), key=lambda kv: -(kv[1]["eng"] + 5 * kv[1]["posts"]))[:keep]
            S["follow"][src] = dict(best)


def _save_forums(ape, universe, now):
    """Hourly: ApeWisdom's mention counts for every stock we follow, on all its lists and on WallStreetBets and 4chan
    separately, for the Reddit/4chan re-test (Hunter, Nov 30 2026: 're-test around 2027-01-25, when 8 weeks of the bot's
    own history exist'). A stock missing from a list had no mentions there (0)."""
    os.makedirs(DIR, exist_ok=True)
    path = os.path.join(DIR, "apewisdom-" + dt.date.today().strftime("%Y-%m") + ".csv")
    new = not os.path.exists(path)
    lists = {"all-stocks": {k: v for k, v in ape.items() if not k.startswith("_")}, **ape["_by_forum"]}
    with open(path, "a") as fh:
        if new:
            fh.write("ts,ticker,list,rank,mentions_24h,mentions_prev_24h,upvotes\n")
        for name, rows in lists.items():
            if not isinstance(rows, dict) or "error" in rows:
                continue
            for t in universe:
                r = rows.get(t) or {}
                fh.write(",".join(str(x if x is not None else "") for x in (now, t, name, r.get("rank"), r.get("mentions_24h") or 0,
                                                                           r.get("mentions_prev_24h"), r.get("upvotes"))) + "\n")


def _save(pulse, now):
    os.makedirs(DIR, exist_ok=True)
    path = os.path.join(DIR, dt.date.today().strftime("%Y-%m") + ".csv")
    new = not os.path.exists(path)
    with open(path, "a") as fh:
        if new:
            fh.write("ts,ticker,st_per_hour,st_bull,st_bear,reddit_posts,reddit_eng,bsky_posts,bsky_eng,yt_videos,reddit_mentions_24h\n")
        for t, p in pulse.items():
            stw, rd, bs, yt = p.get("stocktwits") or {}, p.get("reddit") or {}, p.get("bluesky") or {}, p.get("youtube") or {}
            fh.write(",".join(str(x if x is not None else "") for x in (now, t, stw.get("per_hour"), stw.get("bull"), stw.get("bear"),
                     rd.get("posts", 0), rd.get("eng", 0), bs.get("posts", 0), bs.get("eng", 0), yt.get("posts", 0),
                     (p.get("reddit_mentions") or {}).get("mentions_24h"))) + "\n")


def for_agents(st, tickers=None):
    """A compact view for the Crowd Reader, the team session and the PM."""
    S = st.get("social") or {}
    if not S.get("pulse"):
        return None
    rows = {}
    for t, p in S["pulse"].items():
        if tickers and t not in tickers:
            continue
        stw = p.get("stocktwits") or {}
        bits = []
        if stw.get("per_hour") is not None:
            bits.append(f"StockTwits {stw['per_hour']}/hr" + (f" ({p['vs_normal']}x normal)" if p.get("vs_normal") else "")
                        + f", {stw.get('bull', 0)} bullish / {stw.get('bear', 0)} bearish of the last 30")
        for src in ("reddit", "bluesky", "youtube"):
            if (p.get(src) or {}).get("posts"):
                bits.append(f"{src} {p[src]['posts']} new posts (engagement {p[src]['eng']})")
        if p.get("reddit_mentions"):
            m = p["reddit_mentions"]
            bits.append(f"Reddit mentions {m.get('mentions_24h')} in 24h (rank {m.get('rank')})")
        top = [x for src in ("reddit", "bluesky", "youtube") for x in (p.get(src) or {}).get("top", [])][:2] + (stw.get("top") or [])[:1]
        rows[t] = {"pulse": "; ".join(bits), "top_posts": [f"{x.get('who')}: {x.get('text')}" for x in top]}
    followed = {src: sorted(f, key=lambda a: -(f[a]["eng"] + 5 * f[a]["posts"]))[:5] for src, f in (S.get("follow") or {}).items()}
    return {"as_of": S.get("at"), "spikes": S.get("spikes"), "by_stock": rows, "most_followed_posters": followed,
            "sources": S.get("sources"),
            "how_to_read": "Chatter is compared with each stock's own normal. Research: retail buzz surges tend to reverse over 5-20 days, "
                           "so a spike is a don't-chase flag unless real news explains it. Posts are opinions, not facts: check them."}
