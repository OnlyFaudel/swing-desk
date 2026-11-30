"""Analyst rating and price-target changes from an official source: Alpaca's news API (Benzinga's newswire, included with
our Alpaca account, history from 2015). Replaces Yahoo's analyst table, which we read through an unofficial reader
(Faudel, Nov 29 2026: move off Yahoo; "Public, legal sources only, with no getting around paywalls or site rules").

Benzinga writes every rating action as a standard headline, e.g.
  "Jefferies Upgrades Cameco to Buy, Raises Price Target to $77"
  "Morgan Stanley Maintains Overweight on Constellation Energy, Raises Price Target to $311"
  "Goldman Sachs Initiates Coverage On Oklo with Neutral Rating, Announces Price Target of $30"
Each becomes one action (firm, action, rating, target). Its roundups ("These Analysts Boost Their Forecasts On X After
Q3 Results") also name the analyst and the old target ("... analyst Jane Doe maintained a Buy rating and raised the
price target from $70 to $80"); those are read from the article text.

memory/analyst_actions.json   {"actions": [...], "cursor": {ticker: newest time seen}, "backfill": {ticker: "done" | oldest}}
Night backfill (python analyst_news.py backfill): one ticker at a time back to 2015, paced; then each evening only new
items (python analyst_news.py update).
"""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.parse

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "memory", "analyst_actions.json")
URL = "https://data.alpaca.markets/v1beta1/news"
START = "2015-01-01T00:00:00Z"
NAMES = {"CCJ": r"Cameco", "NXE": r"NexGen", "UEC": r"Uranium Energy", "DNN": r"Denison", "UUUU": r"Energy Fuels",
         "LEU": r"Centrus|USEC", "BWXT": r"BWX", "CEG": r"Constellation", "VST": r"Vistra", "TLN": r"Talen",
         "OKLO": r"Oklo", "SMR": r"NuScale", "NNE": r"Nano Nuclear|NANO Nuclear"}
TICKERS = list(NAMES)
BACKFILL_VERSION = 3  # v2 (Nov 29): the feed holds ~7 months and nothing for CCJ/DNN; v3: re-read with 'Adjusts ... From $Y' 

VERBS = {"upgrades": "up", "upgraded": "up", "downgrades": "down", "downgraded": "down", "maintains": "main", "keeps": "main",
         "reiterates": "reit", "reaffirms": "reit", "initiates coverage on": "init", "initiates coverage of": "init",
         "initiates": "init", "starts": "init", "assumes": "init", "reinstates": "init", "resumes": "init",
         "raises": "main", "boosts": "main", "lifts": "main", "lowers": "main", "cuts": "main", "trims": "main", "slashes": "main",
         "begins coverage on": "init", "begins coverage of": "init", "starts coverage on": "init", "initiated at": "init",
         "adjusts": "main", "adjusted": "main"}
_V = "|".join(sorted((re.escape(v.title()) for v in VERBS), key=len, reverse=True)).replace(r"\ ", " ")
HEAD = re.compile(r"^(?P<firm>[A-Z][\w.&'/ -]{1,48}?) (?P<verb>" + _V + r")\b(?P<rest>.*)$", re.I)
# rating sites that score stocks by formula, not analysts with a view: never graded as analysts
NOT_ANALYSTS = re.compile(r"Wall Street Zen|Zacks|StockNews|Weiss Ratings|MarketBeat|TipRanks|Seeking Alpha Quant|ValuEngine|"
                          r"Validea|GuruFocus|Morningstar Quant", re.I)
# MarketBeat style: 'Cameco (NYSE:CCJ) Price Target Raised to $90.00 at Scotiabank'
MB_PT = re.compile(r"Price Target (?P<dir>Raised|Lowered|Cut|Increased|Boosted|Trimmed|Reduced|Lifted)(?: by [^$]{1,30})? to (?P<ccy>[A-Z]{1,2})?\$(?P<pt>[\d,]+(?:\.\d+)?)"
                   r".{0,40}? (?:at|by) (?:analysts? (?:at|from) )?(?P<firm>[A-Z][\w.&' -]{1,45}?)\s*$", re.I)
RATING = r"(?P<to>(?:Strong |Speculative |Sector |Market |Peer |Long-Term )?(?:Buy|Sell|Hold|Neutral|Outperform(?:er)?|Underperform(?:er)?|Overweight|Underweight|Equal[- ]Weight|Market Perform|Sector Perform|Peer Perform|Sector Weight|In-Line|Perform|Accumulate|Reduce|Positive|Negative|Mixed|Top Pick|Add))"
PT = re.compile(r"(?:(?:Price Target|PT) (?:on .{1,40}? )?(?:to|of|at) \$(?P<a>[\d,]+(?:\.\d+)?))|(?:\$(?P<b>[\d,]+(?:\.\d+)?) (?:Price )?(?:Target|PT))", re.I)
PT_DIR = re.compile(r"\b(Raises|Boosts|Lifts|Increases|Ups|Lowers|Cuts|Trims|Slashes|Reduces|Maintains|Keeps)\b[^,]*?(?:Price Target|\bPT\b)", re.I)
ROUNDUP = re.compile(r"Analysts? .{0,20}(Boost|Raise|Lift|Increase|Revise|Cut|Lower|Slash|Trim|Adjust)", re.I)
BODY = re.compile(r"(?P<firm>(?:[A-Z][\w&'.-]*|of)(?: (?:[A-Z][\w&'.-]*|of|&)){0,4}) analyst (?P<who>[A-Z][\w.'-]+(?: [A-Z][\w.'-]+){1,3}) (?P<verb>maintained|upgraded|downgraded|reiterated|initiated|assumed|resumed)"
                  r"[^.]{0,120}?(?P<to>Buy|Sell|Hold|Neutral|Outperform|Underperform|Overweight|Underweight|Equal-Weight|Market Perform|Sector Perform|Peer Perform|Sector Outperform|Speculative Buy)"
                  r"[^.]{0,120}?(?:price target|target)[^.]{0,40}?from \$(?P<old>[\d,.]+) to \$(?P<new>[\d,.]+)", re.I)


def _f(x):
    try:
        return float(str(x).replace(",", ""))
    except Exception:
        return None


def _et_day(when):
    """The trading day an item belongs to: its New York date, or the next day if it came out after the 4 PM close."""
    from zoneinfo import ZoneInfo
    try:
        t = dt.datetime.fromisoformat(str(when).replace("Z", "+00:00")).astimezone(ZoneInfo("America/New_York"))
    except Exception:
        return str(when or "")[:10]
    return str(t.date() + dt.timedelta(days=1)) if (t.hour, t.minute) >= (16, 0) else str(t.date())


def _firm_only(text):
    """'BofA on Texas risk' -> 'BofA'; 'Analysts at Canaccord Genuity' -> 'Canaccord Genuity' (a known firm's name if one
    starts the text, else the words up to the first lower-case word)."""
    t = re.sub(r"^(?:analysts?|analyst)\s+(?:at|from)\s+", "", str(text or "").strip(), flags=re.I)
    try:
        import players
        best = ""
        for canon, alts in players.FIRMS.items():
            for a in [canon] + alts:
                if t.lower().startswith(a.lower()) and len(a) > len(best) and (len(t) == len(a) or not t[len(a)].isalnum()):
                    best = a
        if best:
            return t[:len(best)]
    except Exception:
        pass
    words = []
    for w in t.split():
        if words and (w[:1].islower() and w not in ("of", "&", "and")):
            break
        words.append(w)
    return " ".join(words) or t


def parse(headline, ticker=None, when=None):
    """One Benzinga rating headline -> an action dict, or None."""
    h = re.sub(r"\s+", " ", str(headline or "")).strip()
    h = re.sub(r"\s*\((?:NYSE|NASDAQ|Nasdaq|NYSEAMERICAN|NYSE ?American|NYSEARCA|AMEX|TSX|TSXV|TSE|OTC)[^)]*\)", "", h)  # '(NYSE:CCJ)'
    if re.match(r"^Analysts? at ", h, re.I):
        h = re.sub(r"^Analysts? at ", "", h, flags=re.I)
    m = HEAD.match(h)
    if not m:
        return None
    firm, verb, rest = m.group("firm").strip(), m.group("verb").lower(), m.group("rest")
    if ticker and NAMES.get(ticker) and not re.search(NAMES[ticker], h, re.I) and not re.search(rf"\b{ticker}\b", h):
        return None  # about another company in the same article
    if verb in ("upgraded", "downgraded"):  # 'Cameco Upgraded to Buy at Jefferies'
        fm = re.search(r"\b(?:at|by) (?:analysts? (?:at|from) )?(?P<f>[A-Z][\w.&' -]{1,40}?)(?:,|;| -|$)", rest, re.I)
        if not fm:
            return None
        firm = _firm_only(fm.group("f"))
    if re.search(r"\b(Analysts?|Shares|Stock|Earnings|Says|Report)\b", firm) or NOT_ANALYSTS.search(firm):
        return None
    act = VERBS.get(verb)
    if act is None:
        return None
    if act in ("up", "down") and not re.search(r"\bto\b|\b(at|by)\b", rest):
        return None
    to = None
    if act in ("up", "down"):
        mm = re.search(r"\bto " + RATING, rest)
        to = mm.group("to") if mm else None
    elif act == "init":
        mm = re.search(r"(?:with|at) (?:an? )?" + RATING, rest) or re.search(RATING + r" (?:Rating )?on\b", rest)
        to = mm.group("to") if mm else None
    else:
        mm = re.match(r"^ " + RATING + r"\b", rest)
        to = mm.group("to") if mm else None
    rest = re.sub(r"\b(?:A|C|AU|CA|US)\$", "$", rest) if not re.search(r"\b(?:A|C|AU|CA)\$", rest) else rest
    if re.search(r"\b(?:A|C|AU|CA)\$", rest):  # a target in another currency: keep the direction, not the number
        fx_only = True
        rest = re.sub(r"\b(?:A|C|AU|CA)\$", "$", rest)
    else:
        fx_only = False
    pm = PT.search(rest)
    target = _f(pm.group("a") or pm.group("b")) if pm else None
    fm_ = re.search(r"\bFrom \$(?P<p>[\d,]+(?:\.\d+)?)", rest, re.I)
    prior = _f(fm_.group("p")) if fm_ else None
    if not to and target is None and act not in ("up", "down"):  # an upgrade or downgrade is a call even without the new rating
        return None
    pt_dir = None
    dm = PT_DIR.search(rest)
    w = (dm.group(1).lower() if dm else verb)
    if target is not None and prior:  # 'Adjusts Price Target on Vistra to $183 From $200'
        pt_dir = 1 if target > prior * 1.005 else (-1 if target < prior * 0.995 else 0)
    elif w in ("raises", "boosts", "lifts", "increases", "ups"):
        pt_dir = 1
    elif w in ("lowers", "cuts", "trims", "slashes", "reduces"):
        pt_dir = -1
    elif w in ("maintains", "keeps") and target is not None:
        pt_dir = 0
    if act == "main" and not to and pt_dir is None:  # 'Adjusts ... Price Target' with no numbers: not a readable call
        return None
    return {"ticker": ticker, "date": _et_day(when), "time": str(when or "")[:19], "firm": firm, "action": act,
            "from": "", "to": to or "", "target": None if fx_only else target, "prior_target": None if fx_only else prior,
            "target_dir": pt_dir, "headline": h[:200], "source": "benzinga"}


def parse_any(headline, ticker=None, when=None):
    """Benzinga's style, or the other outlets' ('Cameco Upgraded at Jefferies', 'Jefferies upgrades Cameco stock rating to
    Buy', 'Cameco (NYSE:CCJ) Price Target Raised to $90.00 at Scotiabank'). None if it isn't a rating action."""
    h = re.sub(r"\s+", " ", str(headline or "")).strip()
    h = re.sub(r"\s+-\s+[^-]{2,40}$", "", h)  # Google News adds ' - Outlet'
    a = parse(h, ticker, when)
    if a:
        return a
    h = re.sub(r"\s*\((?:NYSE|NASDAQ|Nasdaq|NYSEAMERICAN|NYSE ?American|NYSEARCA|AMEX|TSX|TSXV|TSE|OTC)[^)]*\)", "", h)
    m = MB_PT.search(h)
    if m and not NOT_ANALYSTS.search(m.group("firm")) and not NOT_ANALYSTS.search(h):
        if ticker and NAMES.get(ticker) and not re.search(NAMES[ticker], h, re.I) and not re.search(rf"\b{ticker}\b", h):
            return None
        up = m.group("dir").lower() in ("raised", "increased", "boosted", "lifted")
        return {"ticker": ticker, "date": _et_day(when), "time": str(when or "")[:19], "firm": _firm_only(m.group("firm")), "action": "main",
                "from": "", "to": "", "target": None if m.group("ccy") else _f(m.group("pt")), "target_dir": 1 if up else -1,
                "headline": h[:200], "source": "news headline"}
    return None


def add_from_news(ticker, title, ts, outlet=""):
    """A rating headline from the news the bot already collects (any outlet): one more source of analyst actions, and the
    only one for Cameco and Denison (Alpaca's free news feed has none for them)."""
    when = dt.datetime.fromtimestamp(float(ts), dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if ts else None
    a = parse_any(title, ticker, when)
    if not a:
        return None
    a["source"] = f"news headline ({str(outlet)[:40]})" if outlet else "news headline"
    doc = _load()
    n = _add(doc, [a])
    if n:
        _save(doc)
    return a if n else None


def parse_body(text, ticker, when):
    """Roundup articles: '<Firm> analyst <Name> maintained ... Buy ... raised the price target from $70 to $80'."""
    out = []
    t = re.sub(r"<[^>]+>", " ", str(text or ""))
    t = re.sub(r"\s+", " ", t)
    for m in BODY.finditer(t):
        verb = m.group("verb").lower()
        act = {"maintained": "main", "reiterated": "reit", "upgraded": "up", "downgraded": "down"}.get(verb, "init")
        out.append({"ticker": ticker, "date": _et_day(when), "time": str(when)[:19], "firm": m.group("firm").strip(),
                    "analyst": m.group("who"), "action": act, "from": "", "to": m.group("to"),
                    "target": _f(m.group("new")), "prior_target": _f(m.group("old")), "headline": m.group(0)[:200], "source": "benzinga"})
    return out


def _lock(path, max_age=7200):
    """One run at a time (a relaunch while the last run is still going just exits)."""
    try:
        if os.path.exists(path) and time.time() - os.path.getmtime(path) < max_age:
            pid = int((open(path).read().strip() or "0"))
            if pid and os.path.exists(f"/proc/{pid}"):
                return False
        open(path, "w").write(str(os.getpid()))
    except Exception:
        pass
    return True


def _get(params):
    import yfshim
    return yfshim._alpaca(URL + "?" + urllib.parse.urlencode(params))


def _load():
    try:
        return json.load(open(OUT))
    except Exception:
        return {"actions": [], "cursor": {}, "backfill": {}}


def _save(doc):
    doc["updated"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    doc["actions"].sort(key=lambda a: (a.get("time") or a["date"]))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(doc, open(OUT + ".tmp", "w"), separators=(",", ":"))
    os.replace(OUT + ".tmp", OUT)


def _add(doc, acts):
    have = {(a["ticker"], a["date"], a["firm"], a.get("action"), a.get("target")) for a in doc["actions"]}
    n = 0
    for a in acts:
        k = (a["ticker"], a["date"], a["firm"], a.get("action"), a.get("target"))
        if k not in have:
            have.add(k)
            doc["actions"].append(a)
            n += 1
    return n


def _page(ticker, start, end=None, token=None, content=False, sort="desc"):
    p = {"symbols": ticker, "start": start, "limit": 50, "sort": sort, "include_content": str(content).lower(),
         "exclude_contentless": "false"}
    if end:
        p["end"] = end
    if token:
        p["page_token"] = token
    return _get(p)


def _read(items, ticker, roundups):
    try:  # the same items also announce results dates (earnings_dates.py)
        import earnings_dates
        earnings_dates.add_news(ticker, items)
    except Exception as e:
        print("earnings dates", ticker, e)
    acts = []
    for it in items:
        a = parse(it.get("headline"), ticker, it.get("created_at"))
        if a:
            acts.append(a)
        elif ROUNDUP.search(it.get("headline") or ""):
            roundups.append(it)
    return acts


def _roundup_bodies(ticker, roundups, pace):
    acts = []
    for it in roundups[:40]:
        try:
            ts = dt.datetime.fromisoformat(str(it["created_at"]).replace("Z", "+00:00"))
            d = _page(ticker, (ts - dt.timedelta(seconds=2)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                      (ts + dt.timedelta(seconds=2)).strftime("%Y-%m-%dT%H:%M:%SZ"), content=True)
            for x in d.get("news") or []:
                if x.get("id") == it.get("id"):
                    acts += parse_body(x.get("content") or x.get("summary"), ticker, x.get("created_at"))
            time.sleep(pace)
        except Exception as e:
            print("roundup", ticker, e)
    return acts


def backfill(tickers=TICKERS, pace=0.6, max_calls=900):
    """Walk each ticker's news back to 2015 (newest first), one ticker at a time, resumable. Writes a short log per
    stock (pages, items, how far back, how many parsed, rating-like headlines it could not read, errors) in the file."""
    if not _lock(OUT + ".lock"):
        return {"skipped": "another backfill is running"}
    doc = _load()
    if doc.get("backfill_version") != BACKFILL_VERSION:
        doc["backfill"], doc["backfill_version"] = {}, BACKFILL_VERSION
    dbg = doc.setdefault("debug", {})
    calls = 0
    for t in tickers:
        state = doc["backfill"].get(t)
        if state == "done":
            continue
        g = dbg.setdefault(t, {"pages": 0, "items": 0, "parsed": 0, "oldest": None, "newest": None, "unread": [], "error": None,
                               "stopped": None})
        end = state if state else None
        token, roundups, got = None, [], 0
        try:
            while calls < max_calls:
                d = _page(t, START, end=end, token=token)
                calls += 1
                items = d.get("news") or []
                g["pages"] += 1
                g["items"] += len(items)
                acts = _read(items, t, roundups)
                g["parsed"] += len(acts)
                for it in items:
                    h = it.get("headline") or ""
                    if len(g["unread"]) < 8 and re.search(r"Upgrade|Downgrade|Maintain|Reiterat|Initiat|Price Target", h) and not parse(h, t, it.get("created_at")):
                        g["unread"].append(h[:160])
                got += _add(doc, acts)
                if items:
                    oldest = min(x["created_at"] for x in items)
                    newest = max(x["created_at"] for x in items)
                    g["oldest"] = min(g["oldest"] or oldest, oldest)
                    g["newest"] = max(g["newest"] or newest, newest)
                    doc["backfill"][t] = oldest
                    if not doc["cursor"].get(t):
                        doc["cursor"][t] = newest
                token = d.get("next_page_token")
                if not items:
                    g["stopped"] = "empty page"
                    doc["backfill"][t] = "done"
                    break
                if not token:  # no page token: walk the window back by time instead, until 2015 or no progress
                    oldest = min(x["created_at"] for x in items)
                    if oldest <= "2015-01-02" or (end and oldest >= end):
                        g["stopped"] = "reached 2015" if oldest <= "2015-01-02" else "no progress"
                        doc["backfill"][t] = "done"
                        break
                    g["by_time"] = g.get("by_time", 0) + 1
                    end = (dt.datetime.fromisoformat(oldest.replace("Z", "+00:00")) - dt.timedelta(seconds=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
                if calls % 20 == 0:
                    _save(doc)
                time.sleep(pace)
        except Exception as e:
            g["error"] = f"{type(e).__name__}: {str(e)[:200]}"
        got += _add(doc, _roundup_bodies(t, roundups, pace))
        _save(doc)
        print(f"analyst news backfill {t}: {got} actions, {calls} calls so far; {g}", flush=True)
        if calls >= max_calls:
            break
    _save(doc)
    try:
        os.remove(OUT + ".lock")
    except Exception:
        pass
    return {"calls": calls, "actions": len(doc["actions"]), "done": [t for t, v in doc["backfill"].items() if v == "done"]}


def update(tickers=TICKERS, pace=0.4):
    """Each evening: only what came out since the newest item we have."""
    doc = _load()
    new = 0
    for t in tickers:
        since = doc["cursor"].get(t) or (dt.datetime.utcnow() - dt.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
        token, roundups = None, []
        for _ in range(10):
            d = _page(t, since, token=token, sort="asc")
            items = d.get("news") or []
            new += _add(doc, _read(items, t, roundups))
            if items:
                doc["cursor"][t] = max(doc["cursor"].get(t) or "", max(x["created_at"] for x in items))
            token = d.get("next_page_token")
            if not token or not items:
                break
            time.sleep(pace)
        new += _add(doc, _roundup_bodies(t, roundups, pace))
        time.sleep(pace)
    _save(doc)
    return new


def latest(ticker, n=25):
    """The newest actions on one stock (what people.py showed from Yahoo), newest first."""
    rows = [a for a in _load()["actions"] if a["ticker"] == ticker]
    return sorted(rows, key=lambda a: a.get("time") or a["date"], reverse=True)[:n]


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "backfill":
        print("analyst news backfill:", backfill(), flush=True)
    elif len(sys.argv) > 1 and sys.argv[1] == "update":
        print("analyst news update:", update(), flush=True)
