"""Data requests: the agents ask, the VM fetches (Improver, Dec 16 2026, imp-20261214-1).

Scheduled research runs can't call most official servers (their network allows little) and the web reader declines
anything it didn't see in a rendered page, so data the team needs from a direct call was written as a "data request" in
research/improver/next.json, which nothing on the VM ever read: the Cleveland Fed page (Dec 4), ERCOT's history (econ.py)
and FINRA's short-interest files (Dec 5) sat there for days.

Now an agent appends a request to research/data_requests.json (through git):
    {"id", "url", "found_on", "why", "by", "added"}
and the VM works the open ones each evening after the event calendar (run.py events_tick), with its own network:
  - only https, and only official hosts (OFFICIAL: government, the Federal Reserve banks, the grid operators, FINRA);
  - only an address that appears on the official page named in "found_on" (fetched first; the address, or its path for a
    relative link, must be in that page), so nobody types or guesses an address;
  - at most MAX_PER_RUN fetches an evening, MAX_BYTES a file, MAX_TRIES failed evenings a request;
  - the file is saved on the VM's disk only (bigdata/requests/<id>/, not committed), and memory/data_requests.json gets
    the outcome: saved / refused / failed, bytes, sha256, path and, for text, the first HEAD characters (scrubbed), so a
    research run sees the format and writes the parser that runs on the VM.
Nothing here trades, and nothing calls a paid service."""
import datetime as dt
import hashlib
import json
import os
import re
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
REQUESTS = os.path.join(ROOT, "research", "data_requests.json")
DONE = os.path.join(ROOT, "memory", "data_requests.json")
SAVE_DIR = os.path.join(ROOT, "bigdata", "requests")
OFFICIAL = (".gov", ".mil", "clevelandfed.org", "atlantafed.org", "stlouisfed.org", "newyorkfed.org", "philadelphiafed.org",
            "kansascityfed.org", "dallasfed.org", "chicagofed.org", "richmondfed.org", "frbsf.org", "minneapolisfed.org",
            "bostonfed.org", "finra.org", "ercot.com", "pjm.com", "misoenergy.org", "caiso.com", "nyiso.com", "iso-ne.com",
            "spp.org", "canada.ca", "cnsc-ccsn.gc.ca", "bankofcanada.ca")
MAX_PER_RUN = 5
MAX_BYTES = 60 * 1024 * 1024
MAX_TRIES = 3
HEAD = 1500


def official(url):
    """True for an https address on an official host (the host itself or a subdomain of one listed)."""
    try:
        u = urllib.parse.urlsplit(url)
    except ValueError:
        return False
    host = (u.hostname or "").lower().rstrip(".")
    if u.scheme != "https" or not host or u.username or u.password or (u.port not in (None, 443)):
        return False
    return any(host == s.lstrip(".") or host.endswith(s if s.startswith(".") else "." + s) for s in OFFICIAL)


def appears_on(url, page):
    """The address appears on the page: in full, or its path (and query) for a relative link, HTML entities undone."""
    import html as _html
    text = _html.unescape(page or "").replace("\\/", "/")
    u = urllib.parse.urlsplit(url)
    path = u.path + (("?" + u.query) if u.query else "")
    return url in text or (len(path) > 1 and path in text)


def _get(url, timeout=60, max_bytes=MAX_BYTES):
    contact = (os.environ.get("SEC_CONTACT_EMAIL") or "").strip() or "OnlyFaudel@users.noreply.github.com"
    req = urllib.request.Request(url, headers={"User-Agent": f"swing-desk research ({contact})", "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        if not official(r.geturl()):  # a redirect off the official hosts is refused too
            raise ValueError(f"redirected off the official hosts: {urllib.parse.urlsplit(r.geturl()).hostname}")
        b = r.read(max_bytes + 1)
    if len(b) > max_bytes:
        raise ValueError(f"larger than {max_bytes // (1024 * 1024)} MB")
    return b


def _load(path, empty):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return empty


def _scrub(s):
    try:
        import secrets_guard
        return secrets_guard.scrub(s)
    except Exception:
        return s


def _name(rq, url):
    base = os.path.basename(urllib.parse.urlsplit(url).path) or "page.html"
    base = re.sub(r"[^A-Za-z0-9._-]", "_", base)[:80]
    return re.sub(r"[^A-Za-z0-9._-]", "_", str(rq["id"]))[:60], base


def work(today=None, fetch=_get, path=None, done_path=None, save_dir=None, post=None):
    """Work the open requests (oldest first). Returns {id: outcome} for the ones touched this evening."""
    today = str(today or dt.date.today())
    reqs = (_load(path or REQUESTS, {}).get("items") or [])
    done_path = done_path or DONE
    done = _load(done_path, {"about": "Outcome of each data request (datareq.py); raw files on the VM's disk only.", "items": {}})
    out, n = {}, 0
    for rq in reqs:
        rid = str(rq.get("id") or "")
        if not rid or rq.get("status", "open") != "open":
            continue
        rec = done["items"].get(rid) or {}
        if rec.get("status") in ("saved", "refused") or rec.get("tries", 0) >= MAX_TRIES or rec.get("last_try") == today:
            continue
        if n >= MAX_PER_RUN:
            break
        url, src = str(rq.get("url") or ""), str(rq.get("found_on") or "")
        rec = {**rec, "url": url, "found_on": src, "last_try": today}
        if not official(url) or not official(src):
            rec.update(status="refused", why="not an https address on an official host (url or found_on)")
        else:
            n += 1
            try:
                page = fetch(src)
                page = page.decode("utf-8", "ignore") if isinstance(page, bytes) else page
                if not appears_on(url, page):
                    rec.update(status="refused", why="the address doesn't appear on the found_on page")
                else:
                    b = fetch(url)
                    b = b if isinstance(b, bytes) else str(b).encode()
                    if len(b) > MAX_BYTES:
                        raise ValueError(f"larger than {MAX_BYTES // (1024 * 1024)} MB")
                    folder, base = _name(rq, url)
                    dest = os.path.join(save_dir or SAVE_DIR, folder, f"{today}-{base}")
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    open(dest + ".tmp", "wb").write(b)
                    os.replace(dest + ".tmp", dest)
                    head = ""
                    if b[:4096].count(b"\x00") == 0:
                        head = _scrub(b[:HEAD * 2].decode("utf-8", "ignore")[:HEAD])
                    rec.update(status="saved", at=today, bytes=len(b), sha256=hashlib.sha256(b).hexdigest(),
                               path=os.path.relpath(dest, ROOT), head=head, why=None)
            except Exception as e:
                rec.update(status="failed", tries=rec.get("tries", 0) + 1,
                           why=_scrub(f"{type(e).__name__}: {e}")[:200])
        rec = {k: v for k, v in rec.items() if v is not None}
        done["items"][rid] = out[rid] = rec
    if out:
        os.makedirs(os.path.dirname(done_path), exist_ok=True)
        json.dump(done, open(done_path + ".tmp", "w"), indent=1)
        os.replace(done_path + ".tmp", done_path)
        if post:
            post("Data requests: " + "; ".join(
                f"{k} {v['status']}" + (f" ({v['bytes']:,} bytes)" if v["status"] == "saved" else f" ({v.get('why', '')[:80]})")
                for k, v in out.items())[:900] + ".")
    return out
