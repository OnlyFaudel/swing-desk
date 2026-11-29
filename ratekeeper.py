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

ROOT = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(ROOT, ".ratekeeper.json")  # VM-local (gitignored): cooldowns survive a restart
PUSHBACK = {403, 429, 502, 503, 504}
GONE = {404, 410}
MAX_COOL = 3600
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


def ok(url):
    """May we call this page right now?"""
    now = time.time()
    with _L:
        h = _h(url)
        return now >= h.get("until", 0) and now >= h.get("gone", {}).get(url, 0)


def _count(h, now, bad):
    hr = str(int(now // 3600))
    c = h.setdefault("hours", {}).setdefault(hr, [0, 0])
    c[0] += 1
    c[1] += 1 if bad else 0
    if len(h["hours"]) > 26:
        for k in sorted(h["hours"])[:-25]:
            del h["hours"][k]


def report(url, status=None, error=None):
    """status: HTTP code (200 = fine). error: text when there was no answer at all."""
    now = time.time()
    with _L:
        h = _h(url)
        good = error is None and (status is None or 200 <= int(status) < 400)
        _count(h, now, not good)
        if good:
            changed = h.get("fails") or h.get("until") or url in h.get("gone", {})
            h.update(fails=0, until=0, last_ok=round(now))
            h.get("gone", {}).pop(url, None)
            if changed:
                _save()
            return
        h["err"] = (f"HTTP {status}" if status else str(error or "no answer"))[:80]
        if status in GONE:
            g = h.setdefault("gone", {})
            g[url] = now + 6 * 3600
            if len(g) > 50:
                for k in sorted(g, key=g.get)[:-50]:
                    del g[k]
        elif status in PUSHBACK or error is not None or (status and int(status) >= 500):
            h["fails"] = h.get("fails", 0) + 1
            h["until"] = now + min(MAX_COOL, 120 * 2 ** (h["fails"] - 1))
        _save()


def fetch(url, headers=None, data=None, timeout=15):
    """urllib with the site's cooldown and a real timeout. Raises Cooling while the site (or this page) waits."""
    if not ok(url):
        raise Cooling(host(url))
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with _L:
        sem = _SEM.setdefault(host(url), threading.BoundedSemaphore(3))
    try:
        with sem, urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
    except urllib.error.HTTPError as e:
        report(url, e.code)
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
            gone = [u for u, t in (h.get("gone") or {}).items() if t > now]
            cooling = h.get("until", 0) > now
            out[k] = {"calls_24h": n, "failed_24h": bad,
                      "status": "cooling" if cooling else ("some pages gone" if gone else ("ok" if n else "idle")),
                      "cool_min_left": round((h["until"] - now) / 60) if cooling else 0,
                      "last_error": h.get("err", "") if bad else "", "gone": gone[:5], "last_ok": h.get("last_ok", 0)}
    return dict(sorted(out.items(), key=lambda kv: -kv[1]["calls_24h"]))


def problems():
    """Sites cooling down right now, with dead pages, or failing more than a third of the time today."""
    return {k: v for k, v in view().items()
            if v["status"] in ("cooling", "some pages gone") or (v["calls_24h"] >= 6 and v["failed_24h"] > v["calls_24h"] / 3)}
