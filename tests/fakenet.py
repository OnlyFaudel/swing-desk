"""Fake network for offline tests: canned RSS for any feed URL, canned SEC/GDELT/StockTwits JSON, chosen failures."""
import io, json, time, urllib.error, urllib.request, urllib.parse, hashlib, socket
import feedparser

NOW = time.time()
POOL = ["Cameco shares fall after Key Lake mill shutdown", "Oklo signs new power deal", "Uranium price climbs to 19-year high",
        "Vistra wins Texas data center power contract", "Texas governor-elect vows data center moratorium", "Centrus HALEU cascade milestone",
        "Constellation Energy restarts Crane Clean Energy Center", "Talen Energy and Amazon expand Susquehanna deal", "BWX Technologies naval reactor award",
        "NexGen Energy Rook I approval", "Denison Mines Phoenix ISR construction", "Energy Fuels rare earths output", "Uranium Energy Corp buys mine",
        "ERCOT large load interconnection queue swells", "PJM capacity auction prices", "Kazakhstan Kazatomprom cuts output", "Generic market recap",
        "Best stocks to buy now", "Nuclear fuel supply tightens says WNA"]
CALLS = []
FAIL = {}   # substring -> "429" | "404" | "timeout" | "403"


def _rss(url, n=6):
    h = int(hashlib.md5(url.encode()).hexdigest(), 16)
    items = []
    for k in range(n):
        t = POOL[(h + k * 7) % len(POOL)]
        ts = NOW - ((h >> k) % 5000) - k * 600
        pub = time.strftime("%a, %d %b %Y %H:%M:%S +0000", time.gmtime(ts))
        items.append(f"<item><title>{t} #{(h + k) % 97}</title><link>https://ex.com/{h % 10000}/{k}</link>"
                     f"<description>about {t.lower()}</description><pubDate>{pub}</pubDate></item>")
    return ("<?xml version='1.0'?><rss version='2.0'><channel><title>x</title>" + "".join(items) + "</channel></rss>").encode()


def _sec(url):
    forms = ["8-K", "4", "10-Q", "4", "6-K"]
    return json.dumps({"filings": {"recent": {"form": forms, "accessionNumber": [f"0000-{i}-{abs(hash(url)) % 999}" for i in range(5)],
                                              "primaryDocument": [f"d{i}.htm" for i in range(5)],
                                              "acceptanceDateTime": [time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(NOW - i * 3600)) for i in range(5)],
                                              "filingDate": [time.strftime("%Y-%m-%d", time.gmtime(NOW - i * 3600)) for i in range(5)],
                                              "primaryDocDescription": ["8-K", "FORM 4", "10-Q", "FORM 4", "6-K"],
                                              "items": ["2.02,9.01", "", "", "", ""]}}}).encode()


def _gdelt(url):
    q = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)["query"][0]
    arts = [{"url": f"https://gd.example/{abs(hash(q)) % 999}/{i}", "title": POOL[(abs(hash(q)) + i) % len(POOL)],
             "seendate": time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(NOW - i * 300)), "domain": "gd.example", "sourcecountry": "US"} for i in range(8)]
    return json.dumps({"articles": arts}).encode()


def _st(url):
    msgs = [{"id": i, "body": f"$CCJ to the moon {i}", "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(NOW - i * 120)),
             "user": {"username": f"u{i}", "followers": 10 * i}, "likes": {"total": i}, "entities": {"sentiment": {"basic": "Bullish" if i % 2 else None}}}
            for i in range(10)]
    return json.dumps({"messages": msgs, "symbol": {"watchlist_count": 1234}}).encode()


class R(io.BytesIO):
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _efts(url):
    q = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)["q"][0]
    hits = [{"_id": f"0000950170-26-0{i}1234:d{i}.htm", "_source": {"ciks": ["0001009001", "0009999999"] if i % 2 else ["0001009001"],
             "display_names": ["CAMECO CORP  (CCJ)  (CIK 0001009001)", "SOME UTILITY INC  (SUI)  (CIK 0009999999)"] if i % 2 else ["CAMECO CORP  (CCJ)  (CIK 0001009001)"],
             "adsh": f"0000950170-26-0{i}1234", "form": "8-K", "file_date": time.strftime("%Y-%m-%d"), "file_description": f"{q} supply deal"}} for i in range(4)]
    return json.dumps({"hits": {"total": {"value": 4}, "hits": hits}}).encode()


def body(url):
    if "efts.sec.gov" in url:
        return _efts(url)
    if "data.sec.gov/submissions" in url:
        return _sec(url)
    if "gdeltproject" in url:
        return _gdelt(url)
    if "stocktwits" in url:
        return _st(url)
    if "bsky" in url:
        return json.dumps({"posts": []}).encode()
    if "apewisdom" in url:
        return json.dumps({"results": []}).encode()
    return _rss(url)


def urlopen(req, timeout=None, **k):
    url = req.full_url if hasattr(req, "full_url") else str(req)
    CALLS.append(url)
    for sub, how in FAIL.items():
        if sub in url:
            if how == "timeout":
                raise socket.timeout("timed out")
            raise urllib.error.HTTPError(url, int(how), "fake", {}, None)
    return R(body(url))


_real_parse = feedparser.parse


def parse(x, agent=None, **k):
    if isinstance(x, str) and x.startswith("http"):
        CALLS.append(x)
        return _real_parse(body(x))
    return _real_parse(x, **k)


def install():
    urllib.request.urlopen = urlopen
    feedparser.parse = parse
