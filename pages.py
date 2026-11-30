"""Public pages with no feed, watched for new links (the Hunter's inbox test, Nov 29 2026: "ERCOT market notices ... are on
public pages the VM can poll directly"). Each page: a link pattern, the words that make an item matter, and which of our
stocks it goes to. The first read of a page only learns what is already there (saved to the vault, not sent to the team);
after that every NEW link is an item. health: rows found on the page (0 means the page changed and the pattern needs a fix)."""
import html
import re
import time

import ratekeeper
import vault

UA = "Mozilla/5.0 (X11; Linux x86_64) SwingDesk personal research"
PAGES = [
    {"name": "ERCOT market notices", "url": "https://www.ercot.com/services/comm/mkt_notices/archives", "base": "https://www.ercot.com",
     "link": r'href="((?:https://www\.ercot\.com)?/services/comm/mkt_notices/[A-Za-z0-9_\-]+)"[^>]*>(.*?)</a>',
     "keep": r"large load|data cent|RFI|25\.58|SB ?6|emergenc|EEA|load shed|conservation|batch|interconnection|outage|weather watch",
     "tickers": ["VST"], "every_minutes": 60},
]


def run(st):
    """New items from the watched pages (news-shaped, for the collector) and a health line per page."""
    seen = st.setdefault("pages_seen", {})
    items, health = [], {}
    for p in PAGES:
        last = seen.setdefault(p["name"], {"at": 0, "links": []})
        if time.time() - last["at"] < p["every_minutes"] * 60:
            continue
        last["at"] = time.time()
        try:
            raw = ratekeeper.fetch(p["url"], {"User-Agent": UA, "Accept": "text/html"}, timeout=25).decode("utf-8", "ignore")
        except ratekeeper.Cooling:
            health[p["name"]] = None
            continue
        except Exception as e:
            print("page watch", p["name"], type(e).__name__, str(e)[:80])
            health[p["name"]] = None
            continue
        rows = []
        for href, text in re.findall(p["link"], raw, re.S | re.I):
            t = html.unescape(re.sub(r"<[^>]+>|\s+", " ", text)).strip()
            if len(t) >= 6:
                rows.append((href if href.startswith("http") else p["base"] + href, t[:220]))
        health[p["name"]] = len(rows)
        known = set(last["links"])
        new = [(u, t) for u, t in rows if u not in known]
        first = not known
        if new:
            vault.save("page", p["name"], [{"title": t, "link": u, "ts": time.time()} for u, t in new], p["tickers"])
        if not first:
            for u, t in new:
                if re.search(p["keep"], t, re.I):
                    items.append({"title": f"{p['name']}: {t}", "summary": "", "link": u, "ts": time.time(), "outlet": p["name"],
                                  "place": p["name"], "base": list(p["tickers"])})
        last["links"] = (last["links"] + [u for u, _ in new])[-600:]
    return items, health
