"""Ratekeeper: every free source as fast as it lets us, and never blocked for long.

Faudel, Nov 29 2026: "Every free source runs around the clock, nights and weekends included, as fast as it can without
getting blocked."

Each website (host) is asked as often as the bot wants until it pushes back: HTTP 429 (too many requests), 403 (refused),
503 (busy) or no answer in 15 seconds. Then that host alone waits, 2 minutes the first time, then 4, 8, 16... up to an
hour, while every other source keeps running; one clean answer resets it. A page that is gone (404/410) is tried again
every 6 hours and shows as "broken" on the source table, so a dead feed is never silent (only that page waits: the rest of
the site keeps running).

Every request also gets a real timeout. feedparser on its own waits forever on a stuck server, which can freeze the whole
loop until the 90-minute hang guard restarts the bot; here the bytes are fetched with a 15-second limit and then parsed.

view() is the live source table for the page and the morning meeting: per host, requests and failures in the last 24
hours, the last error, and whether it is cooling down right now.
"""
import json, os, socket, threading, time, urllib.error, urllib.parse, urllib.request
import egress

ROOT = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(ROOT, ".ratekeeper.json")  # VM-local (gitignored): cooldowns survive a restart
PUSHBACK = {403, 429, 502, 503, 504}
GONE = {404, 410}
MAX_COOL = 3600
# Published free limits, paced BEFORE asking (Faudel, Dec 2 2026: "Pace CourtListener to its free limits (5 requests a
# minute, 50 an hour, 125 a day), back off automatically when it says slow down, and only alert me if we keep hitting the
# daily limit. Do the same for every other service that limits how often we can ask."). A request over a minute, hour or
# day budget isn't sent: the caller gets Cooling and skips it, as when a site pushes back. "gap" = seconds between two
# requests (waited, not refused). Days count in UTC, as the services reset theirs. Kept under each published number.
LIMITS = {
    "www.courtlistener.com": {"minute": 5, "hour": 50, "day": 125, "src": "CourtListener's free limits (Faudel, Dec 2)"},
    "api.tiingo.com": {"hour": 50, "day": 1000, "src": "Tiingo free plan: 50 an hour, 1,000 a day"},
    "api.gdeltproject.org": {"gap": 5.5, "src": "GDELT DOC API: one request every 5 seconds"},
    "api.eia.gov": {"gap": 0.25, "hour": 8000, "src": "EIA: under about 9,000 an hour, bursts under 5 a second"},
    "api.ercot.com": {"minute": 28, "src": "ERCOT Public Data API: 30 requests a minute"},
    "data.sec.gov": {"gap": 0.12, "src": "SEC: at most 10 requests a second"},
    "efts.sec.gov": {"gap": 0.12, "src": "SEC: at most 10 requests a second"},
    "www.sec.gov": {"gap": 0.12, "src": "SEC: at most 10 requests a second"},
    "data.alpaca.markets": {"minute": 180, "src": "Alpaca free market data: 200 a minute"},
    "paper-api.alpaca.markets": {"minute": 180, "src": "Alpaca trading API: 200 a minute per account"},
    "www.googleapis.com": {"day": 90, "src": "YouTube Data API: 10,000 units a day (a search costs 100)"},
}
DAILY_ALERT = (3, 5)  # the daily budget ran out on 3 of the last 5 days: tell Faudel (once a week)
_L = threading.Lock()
_SEM = {}  # at most 3 requests at a time to any one site (the news feeds are read 8 at a time)
S = {}
_loaded = {"t": 0}


class Cooling(Exception):
    """The site asked us to slow down (or this page is gone): skip it until its wait ends."""


def host(url):
    try:
        return urllib.parse.urlsplit(url).netloc.lower() or "?"
    except Exception:
        return "?"


def _load():
    if _loaded["t"]:
        return
    _loaded["t"] = time.time()
    try:
        S.update(json.load(open(PATH)))
    except Exception:
        pass


def _save():
    try:
        tmp = PATH + ".tmp"
        json.dump(S, open(tmp, "w"))
        os.replace(tmp, PATH)
    except Exception:
        pass


def _h(url):
    _load()
    return S.setdefault(host(url), {"fails": 0, "until": 0, "hours": {}, "err": "", "last_ok": 0, "gone": {}})


def _key(url):
    """A page's address as stored (dead-page list, the public view): any key or private value in it hidden."""
    try:
        import secrets_guard
        return secrets_guard.scrub(url)
    except Exception:
        return url.split("?")[0]


def ok(url):
    """May we call this page right now?"""
    now = time.time()
    with _L:
        h = _h(url)
        return now >= h.get("until", 0) and now >= h.get("gone", {}).get(_key(url), 0)


def _count(h, now, bad):
    hr = str(int(now // 3600))
    c = h.setdefault("hours", {}).setdefault(hr, [0, 0])
    c[0] += 1
    c[1] += 1 if bad else 0
    if len(h["hours"]) > 26:
        for k in sorted(h["hours"])[:-25]:
            del h["hours"][k]


def report(url, status=None, error=None, retry_after=None):
    """status: HTTP code (200 = fine). error: text when there was no answer at all. retry_after: the site's own wait
    (seconds), honoured when it asks for longer than our back-off."""
    now = time.time()
    with _L:
        h = _h(url)
        good = error is None and (status is None or 200 <= int(status) < 400)
        _count(h, now, not good)
        if good:
            changed = h.get("fails") or h.get("until") or _key(url) in h.get("gone", {})
            h.update(fails=0, until=0, last_ok=round(now))
            h.get("gone", {}).pop(_key(url), None)
            if changed:
                _save()
            return
        h["err"] = (f"HTTP {status}" if status else str(error or "no answer"))[:80]
        if status in GONE:
            g = h.setdefault("gone", {})
            g[_key(url)] = now + 6 * 3600
            if len(g) > 50:
                for k in sorted(g, key=g.get)[:-50]:
                    del g[k]
        elif status in PUSHBACK or error is not None or (status and int(status) >= 500):
            h["fails"] = h.get("fails", 0) + 1
            h["until"] = now + min(MAX_COOL, 120 * 2 ** (h["fails"] - 1))
            try:
                ra = float(retry_after) if retry_after not in (None, "") else 0
            except (TypeError, ValueError):
                ra = 0
            if ra:
                h["until"] = max(h["until"], now + min(ra, 6 * 3600))
        _save()


_POOL = None
_CONNS = {}


def _pool():
    """One keep-alive connection pool for the whole bot: a site we read every minute reuses its open connection instead of
    a new TCP + TLS handshake each time (faster, and a few KB less data out per request on the free VM)."""
    global _POOL
    with _L:
        if _POOL is None:
            import urllib3
            _POOL = urllib3.PoolManager(num_pools=80, maxsize=3, block=False,
                                        retries=urllib3.Retry(total=5, connect=0, read=0, status=0, redirect=5,
                                                              raise_on_redirect=True, raise_on_status=False))
    return _POOL


def _direct():
    """Tests (fake network) and proxied machines use plain urllib; the VM uses the pool."""
    return os.environ.get("DESK_MOCK") == "1" or os.environ.get("DESK_NO_POOL") == "1" or bool(
        os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy"))


STAMPS = {}  # {url: the server's Last-Modified text} for the last answer of each page (when a file was really updated)


def _stamp(url, headers):
    try:
        v = headers.get("Last-Modified") if headers is not None else None
        if v:
            if len(STAMPS) > 200:
                STAMPS.clear()
            STAMPS[url] = str(v)[:60]
    except Exception:
        pass


def stamp(url):
    """The Last-Modified time the site gave with this page's last answer, or None."""
    return STAMPS.get(url)


def _get(url, headers, data, timeout):
    h = dict(headers or {})
    out_bytes = len(url) + sum(len(k) + len(str(v)) + 4 for k, v in h.items()) + len(data or b"") + 120
    if _direct():
        req = urllib.request.Request(url, data=data, headers=h)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            _stamp(url, getattr(r, "headers", None))
        new = 1
    else:
        import urllib3
        h.setdefault("Accept-Encoding", "gzip, deflate")
        p = _pool()
        cp = p.connection_from_url(url)
        before = cp.num_connections
        try:
            r = p.request("POST" if data is not None else "GET", url, body=data, headers=h, preload_content=True,
                          decode_content=True, timeout=urllib3.Timeout(connect=min(10, timeout), read=timeout))
        except urllib3.exceptions.TimeoutError as e:
            raise socket.timeout(str(e)[:120])
        except urllib3.exceptions.HTTPError as e:
            raise urllib.error.URLError(str(e)[:160])
        new = max(0, cp.num_connections - before)
        if r.status >= 400:
            egress.add("fetch", out_bytes + 1500 * new)
            raise urllib.error.HTTPError(url, r.status, r.reason, r.headers, None)
        raw = r.data
        _stamp(url, getattr(r, "headers", None))
        enc = str(r.headers.get("Content-Encoding") or "").lower()
        try:
            wire = int(r.headers.get("Content-Length") or 0) or (len(raw) // 4 if enc in ("gzip", "deflate", "br") else len(raw))
        except ValueError:
            wire = len(raw)
        egress.add("fetch", out_bytes + 80 + 1500 * new + int(wire * 0.018))
        egress.add("fetch_new_connections", 0, new)
        return raw
    # urllib path (tests, proxies): a new connection each time, no compression
    egress.add("fetch", out_bytes + 80 + 1500 * new + int(len(raw) * 0.018))
    egress.add("fetch_new_connections", 0, new)
    return raw


def _utc_day(t):
    return time.strftime("%Y-%m-%d", time.gmtime(t))


def room(url, now=None):
    """None when a request may go now under the site's published limits, else why not ('5 a minute', 'daily limit')."""
    lim = LIMITS.get(host(url))
    if not lim:
        return None
    now = now or time.time()
    with _L:
        h = _h(url)
        ts = [t for t in h.get("q", []) if now - t < 3600]
        if lim.get("day") and (h.get("qd") or {}).get(_utc_day(now), 0) >= lim["day"]:
            return f"daily limit ({lim['day']} a day)"
        if lim.get("hour") and len(ts) >= lim["hour"]:
            return f"{lim['hour']} an hour"
        if lim.get("minute") and sum(1 for t in ts if now - t < 60) >= lim["minute"]:
            return f"{lim['minute']} a minute"
    return None


def _pace(url):
    """Count this request against the site's published limits, or refuse it (Cooling). Waits out a 'gap' limit."""
    lim = LIMITS.get(host(url))
    if not lim:
        return
    now = time.time()
    why = room(url, now)
    with _L:
        h = _h(url)
        day = _utc_day(now)
        if why:
            if why.startswith("daily"):
                full = h.setdefault("full_days", [])
                if day not in full:
                    full.append(day)
                    del full[:-10]
                    _save()
            raise Cooling(f"{host(url)}: {why}")
        ts = [t for t in h.get("q", []) if now - t < 3600]
        wait = max(0.0, ts[-1] + lim["gap"] - now) if lim.get("gap") and ts else 0.0
        ts.append(now + wait)
        h["q"] = ts[-max(lim.get("hour") or 0, lim.get("minute") or 0, 60):]
        qd = h.setdefault("qd", {})
        qd[day] = qd.get(day, 0) + 1
        for k in sorted(qd)[:-3]:
            del qd[k]
    if wait:
        time.sleep(min(wait, 20))


def daily_limit_problems(now=None):
    """Sites whose daily budget ran out on DAILY_ALERT[0] of the last DAILY_ALERT[1] days (UTC): worth telling Faudel."""
    now = now or time.time()
    days = {_utc_day(now - 86400 * i) for i in range(DAILY_ALERT[1])}
    out = {}
    with _L:
        _load()
        for k, h in S.items():
            n = len(days & set(h.get("full_days") or []))
            if n >= DAILY_ALERT[0] and (LIMITS.get(k) or {}).get("day"):
                out[k] = {"days": n, "of": DAILY_ALERT[1], "limit": LIMITS[k]["day"], "src": LIMITS[k].get("src", "")}
    return out


def fetch(url, headers=None, data=None, timeout=15):
    """A web request with the site's cooldown, a real timeout and a reused connection. Raises Cooling while the site (or
    this page) waits; HTTP errors come back as urllib.error.HTTPError, network trouble as URLError/timeout."""
    if not ok(url):
        raise Cooling(host(url))
    _pace(url)
    with _L:
        sem = _SEM.setdefault(host(url), threading.BoundedSemaphore(3))
    try:
        with sem:
            raw = _get(url, headers, data, timeout)
    except urllib.error.HTTPError as e:
        report(url, e.code, retry_after=(e.headers or {}).get("Retry-After") if hasattr(e, "headers") else None)
        raise
    except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, OSError) as e:
        report(url, error=type(e).__name__)
        raise
    report(url, 200)
    return raw


def parse(url, agent, timeout=15):
    """An RSS/Atom feed through the ratekeeper. Returns the entries: [] on any trouble, None while the site waits."""
    import feedparser
    try:
        raw = fetch(url, {"User-Agent": agent, "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*"},
                    timeout=timeout)
    except Cooling:
        return None
    except Exception as e:
        print("feed", host(url), type(e).__name__, str(e)[:80])
        return []
    try:
        return feedparser.parse(raw).entries
    except Exception as e:
        print("feed parse", host(url), e)
        return []


def view():
    """Per site: requests and failures in the last 24 h, last error, cooling down right now, pages that are gone."""
    now = time.time()
    cut = str(int((now - 86400) // 3600))
    out = {}
    with _L:
        _load()
        for k, h in S.items():
            hrs = [v for hr, v in (h.get("hours") or {}).items() if hr > cut]
            n, bad = sum(v[0] for v in hrs), sum(v[1] for v in hrs)
            gone = [_key(u) for u, t in (h.get("gone") or {}).items() if t > now]
            cooling = h.get("until", 0) > now
            lim = LIMITS.get(k)
            paced = ({"today": (h.get("qd") or {}).get(_utc_day(now), 0), "day": lim.get("day"), "hour": lim.get("hour"),
                      "minute": lim.get("minute"), "limit": lim.get("src", "")} if lim else None)
            out[k] = {"calls_24h": n, "failed_24h": bad, **({"paced": paced} if paced else {}),
                      "status": "cooling" if cooling else ("some pages gone" if gone else ("ok" if n else "idle")),
                      "cool_min_left": round((h["until"] - now) / 60) if cooling else 0,
                      "last_error": h.get("err", "") if bad else "", "gone": gone[:5], "last_ok": h.get("last_ok", 0)}
    return dict(sorted(out.items(), key=lambda kv: -kv[1]["calls_24h"]))


def problems():
    """Sites cooling down right now, with dead pages, or failing more than a third of the time today."""
    return {k: v for k, v in view().items()
            if v["status"] in ("cooling", "some pages gone") or (v["calls_24h"] >= 6 and v["failed_24h"] > v["calls_24h"] / 3)}
