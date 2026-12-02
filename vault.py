"""The vault: every headline, filing, post and data point the bot collects is saved, even what nobody uses yet.

Faudel, Nov 29 2026: "Store every headline, filing and data point we collect, even what we don't use yet ... collect and
save everything, and only spend AI money where the record says it pays."

Until now a headline that didn't match one of our stocks' keywords was thrown away the moment it was read, and the local
news collector kept only 120 days. That is why the Nov 3-7 Texas data-center stories could not be found afterwards. Now:

- Every entry from every feed, search, filing list and social source is written once (de-duplicated by link or title) to
  .vault_raw/YYYY-MM-DD.jsonl on the VM as it arrives, with where it came from, when it was published, when we saw it and
  which of our stocks it was routed to (if any). Saving costs nothing: no AI reads it unless a test says it's worth it.
- Once a day the finished day is compressed to data/vault/YYYY-MM-DD.jsonl.gz, which the VM's normal save pushes to
  GitHub (a few hundred KB a day, far inside the VM's free 1 GB a month of outgoing data).
- A daily "data" record keeps the day's numbers too (uranium price, Sprott trust, reactors, jobs, options and short
  volume, chatter pulse...), next to the prices the candle files already keep.
- search() lets any test or agent look back through everything: "what did anyone write about ERCOT on Nov 3?"

Line format (short keys keep the files small): k kind (news|intel|social|filing|web|data), src, t title, s summary,
u link, ts published (epoch), seen (epoch), tk routed tickers, x extra fields.
"""
import datetime as dt, glob, gzip, hashlib, json, os, re, threading, time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(ROOT, ".vault_raw")
OUT = os.path.join(ROOT, "data", "vault")
NY = ZoneInfo("America/New_York")
_L = threading.Lock()
_SEEN = {}  # id -> day it was first saved (last 8 days)
_state = {"loaded": False, "rolled": ""}


def _id(link, title):
    return hashlib.sha1(((link or "").strip() or (title or "").strip().lower()).encode("utf-8", "ignore")).hexdigest()[:14]


def _day(ts=None):
    return dt.datetime.fromtimestamp(ts or time.time(), NY).strftime("%Y-%m-%d")


def _load_seen():
    if _state["loaded"]:
        return
    _state["loaded"] = True
    cut = (dt.datetime.now(NY) - dt.timedelta(days=8)).strftime("%Y-%m-%d")
    files = sorted(glob.glob(os.path.join(RAW, "*.jsonl"))) + sorted(glob.glob(os.path.join(OUT, "*.jsonl.gz")))
    for f in files:
        day = os.path.basename(f)[:10]
        if day < cut:
            continue
        try:
            op = gzip.open if f.endswith(".gz") else open
            with op(f, "rt", encoding="utf-8") as fh:
                for line in fh:
                    try:
                        _SEEN[json.loads(line)["id"]] = day
                    except Exception:
                        continue
        except Exception as e:
            print("vault load", f, e)


def save(kind, src, items, tickers=None):
    """items: dicts with title/summary/link/ts (any extra keys go to x). Returns how many were new. Never raises."""
    try:
        now = time.time()
        day = _day(now)
        lines = []
        with _L:
            _load_seen()
            for it in items or []:
                if not isinstance(it, dict):
                    continue
                title = str(it.get("title") or "")[:300]
                link = str(it.get("link") or it.get("url") or "")[:400]
                if not (title or link):
                    continue
                i = _id(link, title)
                if i in _SEEN:
                    continue
                _SEEN[i] = day
                try:
                    ts = int(float(it.get("ts"))) if it.get("ts") else None
                except (TypeError, ValueError):
                    ts = None
                tk = it.get("tk") if it.get("tk") is not None else ([it["ticker"]] + list(it.get("also") or []) if it.get("ticker") else tickers)
                x = {k: v for k, v in it.items() if k not in ("title", "summary", "link", "url", "ts", "ticker", "also", "tk", "id")
                     and v not in (None, "", [], {})}
                rec = {"id": i, "k": kind, "src": str(src or it.get("source") or "")[:80], "t": title,
                       "s": str(it.get("summary") or "")[:500], "u": link, "ts": ts, "seen": int(now), "tk": tk or []}
                if x:
                    rec["x"] = x
                lines.append(json.dumps(rec, ensure_ascii=False, default=str))
            if len(_SEEN) > 150000:  # keep 8 days of ids in memory
                cut = (dt.datetime.now(NY) - dt.timedelta(days=8)).strftime("%Y-%m-%d")
                for k in [k for k, d in _SEEN.items() if d < cut]:
                    del _SEEN[k]
            if lines:
                os.makedirs(RAW, exist_ok=True)
                with open(os.path.join(RAW, f"{day}.jsonl"), "a", encoding="utf-8") as fh:
                    fh.write("\n".join(lines) + "\n")
        return len(lines)
    except Exception as e:
        print("vault save", kind, src, e)
        return 0


def snapshot(name, obj):
    """One data record a day per name (the day's numbers), e.g. snapshot("uranium_price", st["uranium_price"])."""
    if obj in (None, {}, []):
        return 0
    return save("data", name, [{"title": f"{name} {_day()}", "link": f"data:{name}:{_day()}", "ts": time.time(), "data": obj}])


def roll(force=False):
    """Compress every finished day (before today, New York time) into data/vault/. Cheap to call every cycle."""
    today = _day()
    if _state["rolled"] == today and not force:
        return []
    done = []
    with _L:
        for f in sorted(glob.glob(os.path.join(RAW, "*.jsonl"))):
            day = os.path.basename(f)[:10]
            if day >= today:
                continue
            try:
                os.makedirs(OUT, exist_ok=True)
                dest = os.path.join(OUT, f"{day}.jsonl.gz")
                with open(f, "rb") as src, gzip.open(dest, "ab") as gz:  # append: a late line for that day joins the same file
                    gz.write(src.read())
                os.remove(f)
                done.append(day)
            except Exception as e:
                print("vault roll", f, e)
        _state["rolled"] = today
    return done


def stats(days=7):
    """Lines saved per day and kind, for the page and the source table."""
    out = {}
    for f in sorted(glob.glob(os.path.join(OUT, "*.jsonl.gz")))[-days:] + sorted(glob.glob(os.path.join(RAW, "*.jsonl"))):
        day = os.path.basename(f)[:10]
        c = out.setdefault(day, {})
        try:
            op = gzip.open if f.endswith(".gz") else open
            with op(f, "rt", encoding="utf-8") as fh:
                for line in fh:
                    k = line[line.find('"k": "') + 6:].split('"', 1)[0] if '"k": "' in line else "?"
                    c[k] = c.get(k, 0) + 1
        except Exception as e:
            print("vault stats", f, e)
    return dict(sorted(out.items())[-days:])


def search(words, days=30, kinds=None, limit=200):
    """Every saved line whose title or summary has ALL the words (case-insensitive), newest first."""
    words = [w.lower() for w in (words.split() if isinstance(words, str) else words)]
    cut = (dt.datetime.now(NY) - dt.timedelta(days=days)).strftime("%Y-%m-%d")
    hits = []
    for f in sorted(glob.glob(os.path.join(OUT, "*.jsonl.gz")) + glob.glob(os.path.join(RAW, "*.jsonl")), reverse=True):
        if os.path.basename(f)[:10] < cut:
            continue
        op = gzip.open if f.endswith(".gz") else open
        try:
            with op(f, "rt", encoding="utf-8") as fh:
                for line in fh:
                    low = line.lower()
                    if all(w in low for w in words):
                        r = json.loads(line)
                        if (not kinds or r.get("k") in kinds) and all(w in (r.get("t", "") + " " + r.get("s", "")).lower() for w in words):
                            hits.append(r)
        except Exception as e:
            print("vault search", f, e)
    hits.sort(key=lambda r: -(r.get("ts") or r.get("seen") or 0))
    return hits[:limit]


_STOP = set("""about above after again against along also among another because before being below between could
doing during either every going having however maybe might other ought rather really right seems shall should since
still their there these thing think those though through today tomorrow under until where which while whose would
yesterday stock stocks share shares price market markets team boss please thoughts tell guys what's that's there's
happened happen anything something everything people friend heard someone getting gonna wanna looks looking check
whats thats news latest update""".split())


def terms_of(text, tickers=(), most=7):
    """The words worth looking up in a question: our tickers first, then the longest distinct words (5+ letters)."""
    text = str(text or "")
    tk = []
    for w in re.findall(r"\b[A-Z]{1,5}\b", text):
        if w in tickers and w not in tk:
            tk.append(w)
    words = []
    for w in re.findall(r"[A-Za-z][A-Za-z\-]{4,}", text):
        lw = w.lower().strip("-")
        if lw not in _STOP and lw.upper() not in tickers and lw not in words:
            words.append(lw)
    words.sort(key=len, reverse=True)
    return [t.lower() for t in tk[:3]] + words[:max(0, most - len(tk[:3]))]


_WEIGHT = {"filing": 3, "news": 2, "intel": 2, "data": 2, "web": 1, "page": 1, "social": 0}


def lookup(terms, days=14, limit=8, min_hits=2, kinds=None, must_any=()):
    """Our data first (Faudel, Dec 2): the saved lines that match the most of these terms; ties go to filings and news
    over chatter, then the newest. Short terms (tickers like MU) must match as whole words, so "MU" doesn't match "much".
    must_any: at least one of these must match (the question's tickers, when it names any)."""
    terms = [str(t).lower() for t in terms if str(t).strip()][:12]
    must = [str(t).lower() for t in must_any if str(t).strip()]
    if not terms:
        return []
    need = max(1, min(min_hits, len(terms)))
    short = {t: re.compile(r"\b%s\b" % re.escape(t)) for t in terms if len(t) <= 4}
    cut = (dt.datetime.now(NY) - dt.timedelta(days=days)).strftime("%Y-%m-%d")

    def has(t, s, tk):
        return t.upper() in tk or (short[t].search(s) if t in short else t in s)  # a ticker also matches the line's routing

    def score(s, tk):
        return sum(1 for t in terms if has(t, s, tk))

    best = []
    for f in sorted(glob.glob(os.path.join(OUT, "*.jsonl.gz")) + glob.glob(os.path.join(RAW, "*.jsonl")), reverse=True):
        if os.path.basename(f)[:10] < cut:
            continue
        op = gzip.open if f.endswith(".gz") else open
        try:
            with op(f, "rt", encoding="utf-8") as fh:
                for line in fh:
                    low = line.lower()
                    if sum(1 for t in terms if t in low) < need:  # quick pass on the raw line (it holds the routing too)
                        continue
                    r = json.loads(line)
                    if kinds and r.get("k") not in kinds:
                        continue
                    txt = (str(r.get("t", "")) + " " + str(r.get("s", ""))).lower()
                    tk = {str(x).upper() for x in (r.get("tk") or [])}
                    n = score(txt, tk)
                    if n >= need and (not must or any(has(m, txt, tk) for m in must)):
                        best.append((n, _WEIGHT.get(r.get("k"), 1), r.get("ts") or r.get("seen") or 0, r))
        except Exception as e:
            print("vault lookup", f, e)
    best.sort(key=lambda x: (-x[0], -x[1], -x[2]))
    out, seen = [], set()
    for n, _w, ts, r in best:
        key = str(r.get("t", ""))[:70].lower()
        if key in seen:
            continue
        seen.add(key)
        out.append({"date": _day(ts) if ts else "", "kind": r.get("k"), "src": r.get("src"), "title": str(r.get("t", ""))[:160],
                    "summary": str(r.get("s") or "")[:240], "link": r.get("u") or "", "matched": n})
        if len(out) >= limit:
            break
    return out
