"""Tiingo end-of-day prices before 2016, for the 2011-2020 core test (Faudel, Dec 1 2026: "Prices before 2016: yes.
Read Tiingo's terms, and if they allow our use, send me the sign-up steps and the key name and I'll add it.").

Tiingo's free plan is for personal, internal use only: "you may not display or share the data with another person or
organization" (tiingo.com pricing page), and the API documentation adds "You may not redistribute the data in any form".
Our repo and page are public, so:
  - the prices live only on the VM's disk (bigdata/tiingo/, git-ignored), never in a GitHub save, the page, the feed or a
    report; research that uses them runs on the VM;
  - only Faudel sees results computed from them, by private push or in his private plan doc;
  - the key travels in the Authorization header, never in a URL, so no URL in a log or an error can carry it, and every
    error is scrubbed before it is stored.
Free limits: 50 requests an hour, 1,000 a day, 500 unique symbols a month. One request per ticker returns its whole
history, so the one-time download below takes one evening. This file keeps itself to 40 requests an hour.

Our official prices (Alpaca, officialdaily.py) start in 2016; these cover 2010-2017 so the two can be checked against
each other on 2016-2017 before any test splices them (splice_check)."""
import datetime as dt
import gzip
import json
import os
import time
import urllib.error
import urllib.request

import bigdata

TICKERS = ["CCJ", "UEC", "DNN", "UUUU", "URA", "NLR", "LEU", "BWXT", "EXC", "SPY", "SSO", "SHY", "BIL"]
START, END = "2010-01-01", "2017-12-31"
HOURLY = 40
UA = "SwingDesk personal research"


def key():
    return (os.environ.get("TIINGO_API_KEY") or "").strip()


def _clean(text, n=200):
    import secrets_guard
    return secrets_guard.scrub(str(text or ""))[:n]


def _file(t):
    return bigdata.path("tiingo", f"{t.upper()}.json.gz")


def _budget():
    p = bigdata.path("tiingo", "_budget.json")
    try:
        b = json.load(open(p))
    except Exception:
        b = {}
    now = time.time()
    b["calls"] = [t for t in b.get("calls", []) if now - t < 3600]
    return p, b


def _spend():
    p, b = _budget()
    if len(b["calls"]) >= HOURLY:
        return False
    b["calls"].append(time.time())
    json.dump(b, open(p, "w"))
    return True


class LimitHit(RuntimeError):
    pass


def fetch(ticker, start=START, end=END, timeout=40):
    """[{date, close, adjClose, ...}] for one ticker. Raises LimitHit at Tiingo's limits, RuntimeError otherwise."""
    k = key()
    if not k:
        raise RuntimeError("TIINGO_API_KEY is not set")
    if not _spend():
        raise LimitHit("our own budget of 40 requests an hour is used up; the rest waits for the next run")
    url = f"https://api.tiingo.com/tiingo/daily/{ticker.lower()}/prices?startDate={start}&endDate={end}&format=json"
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json",
                                               "Authorization": f"Token {k}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read().decode("utf-8", "replace")
            status = r.status
    except urllib.error.HTTPError as e:
        try:
            body = e.read().decode("utf-8", "replace")
        except Exception:
            body = ""
        status = e.code
    except Exception as e:
        raise RuntimeError(_clean(f"{type(e).__name__}: {e}"))
    try:
        d = json.loads(body)
    except Exception:
        d = None
    detail = str(d.get("detail") or "") if isinstance(d, dict) else ""
    if status == 429 or any(w in detail.lower() for w in ("allocation", "limit")):
        raise LimitHit(_clean(detail or f"Tiingo answered {status}"))
    if status in (401, 403) or "token" in detail.lower():
        raise RuntimeError("Tiingo refused the key (a typo, or the key was reset)")
    if status != 200 or not isinstance(d, list):
        raise RuntimeError(_clean(f"Tiingo answered {status}: {detail or body[:120]}"))
    return d


def have():
    out = {}
    for t in TICKERS:
        p = _file(t)
        if os.path.exists(p):
            try:
                rows = json.load(gzip.open(p, "rt"))
                out[t] = {"rows": len(rows), "first": rows[0]["date"][:10] if rows else None,
                          "last": rows[-1]["date"][:10] if rows else None}
            except Exception:
                pass
    return out


def download(tickers=None, force=False):
    """Fetch every ticker not on disk yet. {"got": [...], "failed": {t: why}, "limit": bool}."""
    got, failed, limit = [], {}, False
    on_disk = have()
    for t in tickers or TICKERS:
        if t in on_disk and not force:
            continue
        try:
            rows = fetch(t)
        except LimitHit as e:
            limit = True
            failed[t] = str(e)
            break
        except Exception as e:
            failed[t] = _clean(e)
            continue
        if not rows:
            failed[t] = "no rows (Tiingo may not cover this ticker for 2010-2017)"
            continue
        keep = [{k: r.get(k) for k in ("date", "close", "adjClose", "adjOpen", "adjHigh", "adjLow", "adjVolume",
                                       "divCash", "splitFactor")} for r in rows]
        with gzip.open(_file(t), "wt") as f:
            json.dump(keep, f)
        got.append(t)
        time.sleep(1)
    return {"got": got, "failed": failed, "limit": limit}


def load(tickers, start=None, end=None, field="adjClose"):
    """VM-only research: a DataFrame of one field (adjusted close by default), dates as the index."""
    import pandas as pd
    cols = {}
    for t in tickers:
        p = _file(t)
        if not os.path.exists(p):
            continue
        rows = json.load(gzip.open(p, "rt"))
        s = pd.Series({pd.Timestamp(r["date"][:10]): r.get(field) for r in rows}, dtype="float64")
        cols[t] = s
    df = pd.DataFrame(cols).sort_index()
    if start:
        df = df[df.index >= pd.Timestamp(start)]
    if end:
        df = df[df.index <= pd.Timestamp(end)]
    return df


def splice_check(tickers=None, start="2016-01-04", end="2017-12-29", tol=0.002):
    """Do Tiingo's and our official (Alpaca) daily returns agree where both exist? {t: share of days within tol}."""
    import officialdaily
    tickers = tickers or [t for t in TICKERS if t in have()]
    ti = load(tickers, start, end).pct_change()
    try:
        al = officialdaily.load(tickers, start, end, "ret")
    except Exception as e:
        return {"error": _clean(e)}
    out = {}
    for t in tickers:
        if t not in ti or t not in al:
            continue
        both = ti[t].dropna().to_frame("ti").join(al[t].dropna().to_frame("al"), how="inner")
        if len(both) < 100:
            out[t] = {"days": len(both), "agree": None}
            continue
        out[t] = {"days": len(both), "agree": round(float(((both["ti"] - both["al"]).abs() <= tol).mean()), 3)}
    return out


def tick(st, now, alert=None, cfg=None):
    """Evenings from 7:30 PM, once a day, while some ticker is still missing. Records names and counts only."""
    if not key() or not ((cfg or {}).get("tiingo") or {}).get("enabled", True):
        return None
    tg = st.setdefault("tiingo", {})
    today = str(now.date())
    if now.time() < dt.time(19, 30) or tg.get("tried") == today:
        return None
    missing = [t for t in TICKERS if t not in have()]
    if not missing:
        if not tg.get("complete"):
            tg["complete"] = today
            try:
                tg["splice"] = splice_check()
            except Exception as e:
                tg["splice"] = {"error": _clean(e)}
        return None
    tg["tried"] = today
    try:
        res = download(missing)
    except Exception as e:
        res = {"got": [], "failed": {"all": _clean(e)}, "limit": False}
    tg.update(at=now.strftime("%Y-%m-%d %H:%M"), got=res["got"], failed=res["failed"], have=sorted(have()))
    if alert and res["limit"]:
        alert("tiingo:limit", "Tiingo limit hit",
              "Tiingo says the key hit its limit (50 an hour, 1,000 a day, 500 symbols a month). The download waits for "
              "tomorrow evening; if it keeps happening, the key may need a look.")
    elif alert and res["failed"] and not res["got"]:
        why = next(iter(res["failed"].values()))
        alert(f"tiingo:fail:{why[:30]}", "Tiingo download failed", f"Tiingo: {why}")
    return res
