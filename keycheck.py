"""Every key tested on a real request (Faudel, Dec 1 2026: "Test each one on real requests, turn on the sources that were
waiting on them, and confirm the SEC requests now use my email. Make sure none of these values can show up in any save,
log or post. Tell me if anything fails.").

When: once after every start of the bot (keys only change through deploy/add-key.sh, which restarts it), when
st["flags"]["keytest_now"] is set, and every hour for a test that failed (6 tries, then once a day). The page gets the
results once a day, and again when a key is refused or a refused key works again. Each test is one small real request:
  SEC_CONTACT_EMAIL       the SEC's User-Agent carries it (and no other site's does), and the SEC answers with it
                          (Cameco's filing list)
  YOUTUBE_API_KEY         YouTube's Data API answers a 1-unit request (of 10,000 a day)
  COURTLISTENER_TOKEN     CourtListener's search answers with the token (dockets naming Cameco)
  ERCOT_USERNAME / ERCOT_PASSWORD   ERCOT's login service gives an ID token
  ERCOT_SUBSCRIPTION_KEY  ERCOT's public API answers with it (yesterday's load by weather zone)
  EIA_API_KEY             from the bot's own hourly EIA calls (st["eia_key"])
  TIINGO_API_KEY          Tiingo answers a 1-request ask for SPY's listing details (key in the header, never the URL)
  ALPACA_LAB_KEY / ALPACA_LAB_SECRET   the Galapagos lab's account (Dec 2): Alpaca's PAPER endpoint answers it, its LIVE
                          endpoint refuses it, and it isn't the main account. A key that the live endpoint accepts is
                          refused: the islands never get near real money.
st["key_tests"] keeps names, answers (HTTP status, items) and scrubbed reasons: never a value. A failure alerts Faudel.
"""
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

UA_PLAIN = "SwingDesk personal research"
RETRY_S, MAX_RETRIES = 3600, 6


def _get(url, headers, data=None, timeout=25):
    """(status, body text); never raises for an HTTP error."""
    req = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        try:
            body = e.read().decode("utf-8", "replace")
        except Exception:
            body = ""
        return e.code, body
    except Exception as e:
        return 0, f"{type(e).__name__}: {e}"


def _paced_get(url, headers, timeout=25):
    """A key test inside the service's free limits (ratekeeper.LIMITS): counted with the bot's own requests, and not sent
    while the budget for now is used up or the site asked us to wait: (None, 'paced: ...'), nothing failed."""
    import ratekeeper
    if not ratekeeper.ok(url):
        return None, "paced: the site asked us to wait"
    try:
        ratekeeper._pace(url)
    except ratekeeper.Cooling as e:
        return None, f"paced: {e}"
    status, body = _get(url, headers, timeout=timeout)
    try:
        ratekeeper.report(url, status or None, error=None if status else "no answer")
    except Exception:
        pass
    return status, body


def _clean(text, n=400):
    import secrets_guard
    return secrets_guard.scrub(str(text or ""))[:n]


def _res(ok, asked, status=None, items=None, why="", **extra):
    return {"ok": bool(ok), "asked": asked, "status": status, **({"items": items} if items is not None else {}),
            "why": _clean(why), "at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), **extra}


def sec():
    import contact
    e = (os.environ.get("SEC_CONTACT_EMAIL") or "").strip()
    if not e:
        return _res(False, "the SEC contact email", why="SEC_CONTACT_EMAIL is not set: the SEC gets the placeholder address")
    url = "https://data.sec.gov/submissions/CIK0001009001.json"  # Cameco's filing list
    sec_ua, other_ua = contact.ua(url=url), contact.ua(url="https://apewisdom.io/api/v1.0/filter/all-stocks")
    in_sec, in_other = e in sec_ua, e in other_ua
    status, body = _get(url, {"User-Agent": sec_ua, "Accept": "application/json"})
    n = None
    try:
        n = len(json.loads(body)["filings"]["recent"]["form"])
    except Exception:
        pass
    why = ("" if status == 200 and in_sec and not in_other else
           "the SEC's User-Agent doesn't carry the email" if not in_sec else
           "other sites would get the email too" if in_other else f"the SEC answered {status}: {body[:100]}")
    return _res(status == 200 and in_sec and not in_other, "Cameco's filing list from the SEC, with the contact email",
                status, n, why, email_in_sec_requests=in_sec, email_to_other_sites=in_other, real_email=contact.real())


def youtube():
    k = os.environ.get("YOUTUBE_API_KEY")
    if not k:
        return None
    url = "https://www.googleapis.com/youtube/v3/videos?" + urllib.parse.urlencode(
        {"part": "id", "chart": "mostPopular", "maxResults": 1, "key": k})
    status, body = _get(url, {"User-Agent": UA_PLAIN, "Accept": "application/json"})
    if status == 200:
        try:
            n = len(json.loads(body).get("items") or [])
        except Exception:
            n = None
        return _res(bool(n), "one most-popular video (1 quota unit of 10,000 a day)", status, n, "" if n else "no items")
    reason = ""
    try:
        errs = (json.loads(body).get("error") or {}).get("errors") or []
        reason = (errs[0].get("reason") if errs else "") or ""
    except Exception:
        pass
    hint = {"keyInvalid": "Google says the key isn't valid (a typo, or the key was deleted)",
            "badRequest": "Google says the key isn't valid",
            "accessNotConfigured": "the YouTube Data API v3 isn't turned on in the key's Google Cloud project (APIs & Services, Library)",
            "SERVICE_DISABLED": "the YouTube Data API v3 isn't turned on in the key's Google Cloud project",
            "quotaExceeded": "today's YouTube quota is used up (it resets at midnight Pacific)",
            "ipRefererBlocked": "the key is restricted to other websites or IP addresses",
            "forbidden": "the key isn't allowed to call the YouTube API (check its API restrictions)"}.get(reason, "")
    return _res(False, "one most-popular video (1 quota unit)", status, None, hint or f"{reason or 'no answer'}: {body[:120]}", reason=reason)


def courtlistener():
    tok = os.environ.get("COURTLISTENER_TOKEN")
    if not tok:
        return None
    url = "https://www.courtlistener.com/api/rest/v4/search/?" + urllib.parse.urlencode({"q": '"Cameco"', "type": "r"})
    status, body = _paced_get(url, {"User-Agent": UA_PLAIN, "Authorization": f"Token {tok}", "Accept": "application/json"})
    if status is None:
        return _res(False, "federal dockets naming Cameco (CourtListener search)", None, None,
                    f"not tried: {body} (its free limit, not the key)", kind="limit")
    n = None
    try:
        d = json.loads(body)
        n = d.get("count") if isinstance(d.get("count"), int) else len(d.get("results") or [])
    except Exception:
        pass
    why = ("" if status == 200 else "CourtListener refused the token" if status in (401, 403) else
           "CourtListener says slow down" if status == 429 else f"CourtListener answered {status}: {body[:100]}")
    return _res(status == 200, "federal dockets naming Cameco (CourtListener search)", status, n, why)


def ercot():
    names = ("ERCOT_USERNAME", "ERCOT_PASSWORD", "ERCOT_SUBSCRIPTION_KEY")
    if not all(os.environ.get(k) for k in names):
        return None
    body = urllib.parse.urlencode({"username": os.environ["ERCOT_USERNAME"], "password": os.environ["ERCOT_PASSWORD"],
                                   "grant_type": "password", "scope": "openid fec253ea-0d06-4272-a5e6-b478baeecd70 offline_access",
                                   "client_id": "fec253ea-0d06-4272-a5e6-b478baeecd70", "response_type": "id_token"}).encode()
    status, txt = _get("https://ercotb2c.b2clogin.com/ercotb2c.onmicrosoft.com/B2C_1_PUBAPI-ROPC-FLOW/oauth2/v2.0/token",
                       {"User-Agent": UA_PLAIN, "Content-Type": "application/x-www-form-urlencoded"}, data=body)
    tok = None
    try:
        tok = json.loads(txt).get("id_token")
    except Exception:
        pass
    if not tok:
        why = "ERCOT's login refused the username or password" if status in (400, 401) else f"ERCOT's login answered {status}"
        try:
            desc = json.loads(txt).get("error_description") or ""
            why += ": " + desc.split("\n")[0][:100] if desc else ""
        except Exception:
            pass
        login = _res(False, "an ID token from ERCOT's login service", status, None, why)
        return {"ERCOT_USERNAME": login, "ERCOT_PASSWORD": login,
                "ERCOT_SUBSCRIPTION_KEY": _res(False, "ERCOT's public API", None, None, "not tried: the login failed first")}
    login = _res(True, "an ID token from ERCOT's login service", status)
    day = dt.date.today() - dt.timedelta(days=1)
    url = "https://api.ercot.com/api/public-reports/np6-345-cd/act_sys_load_by_wzn?" + urllib.parse.urlencode(
        {"operatingDayFrom": str(day), "operatingDayTo": str(day), "size": 50})
    s2, t2 = _get(url, {"User-Agent": UA_PLAIN, "Ocp-Apim-Subscription-Key": os.environ["ERCOT_SUBSCRIPTION_KEY"],
                        "Authorization": f"Bearer {tok}", "Accept": "application/json"})
    n, diag = None, {}
    try:
        d2 = json.loads(t2)
        n = len(d2.get("data") or [])
        diag = {"keys": sorted(d2)[:8], "meta": {k: v for k, v in (d2.get("_meta") or {}).items() if isinstance(v, (int, str))}}
    except Exception:
        pass
    if s2 == 200 and not n:  # no rows for the date filter: the newest rows without it (Dec 1: the filter came back empty)
        s3, t3 = _get("https://api.ercot.com/api/public-reports/np6-345-cd/act_sys_load_by_wzn?" + urllib.parse.urlencode(
            {"size": 5, "sort": "operatingDay", "dir": "desc"}), {"User-Agent": UA_PLAIN, "Accept": "application/json",
                                                                  "Ocp-Apim-Subscription-Key": os.environ["ERCOT_SUBSCRIPTION_KEY"], "Authorization": f"Bearer {tok}"})
        try:
            d3 = json.loads(t3)
            diag["unfiltered"] = {"status": s3, "rows": len(d3.get("data") or []), "first": (d3.get("data") or [None])[0],
                                  "fields": [f.get("name") for f in (d3.get("fields") or [])][:6]}
        except Exception:
            diag["unfiltered"] = {"status": s3}
    why = ("" if s2 == 200 and n else "ERCOT refused the subscription key" if s2 in (401, 403) else
           f"ERCOT answered but sent no rows for {day} ({json.dumps(diag)[:300]})" if s2 == 200 else
           "ERCOT says slow down" if s2 == 429 else f"ERCOT answered {s2}: {t2[:100]}")
    data = _res(s2 == 200 and bool(n), "yesterday's actual load by weather zone (ERCOT public API)", s2, n, why, diag=diag)
    return {"ERCOT_USERNAME": login, "ERCOT_PASSWORD": login, "ERCOT_SUBSCRIPTION_KEY": data}


def tiingo():
    """One small real request: SPY's listing details (1 of 50 requests an hour). The key goes in the header, never the URL."""
    k = (os.environ.get("TIINGO_API_KEY") or "").strip()
    if not k:
        return None
    status, body = _paced_get("https://api.tiingo.com/tiingo/daily/spy",
                        {"User-Agent": UA_PLAIN, "Accept": "application/json", "Authorization": f"Token {k}"})
    if status is None:
        return _res(False, "SPY's listing details from Tiingo", None, None, f"not tried: {body} (its free limit, not the key)",
                    kind="limit")
    try:
        d = json.loads(body)
    except Exception:
        d = None
    detail = str(d.get("detail") or "") if isinstance(d, dict) else ""
    if status == 200 and isinstance(d, dict) and d.get("ticker") and not detail:
        return _res(True, "SPY's listing details from Tiingo (1 request of 50 an hour)", status, 1, "",
                    history_from=str(d.get("startDate") or "")[:10])
    limit = status == 429 or any(w in detail.lower() for w in ("allocation", "limit"))
    why = ("Tiingo says the key hit its limit (50 requests an hour, 1,000 a day, 500 symbols a month)" if limit else
           "Tiingo refused the key (a typo, or the key was reset)" if status in (401, 403) or "token" in detail.lower() else
           f"Tiingo answered {status}: {detail or body[:100]}")
    return _res(False, "SPY's listing details from Tiingo", status, None, why, kind="limit" if limit else "refused")


LAB_PAPER = "https://paper-api.alpaca.markets/v2/account"
LAB_LIVE = "https://api.alpaca.markets/v2/account"


def alpaca_lab():
    """The Galapagos lab (Faudel, Dec 2: "The second paper account is open at $100,000"; "Islands use paper keys only, can
    never touch a real-money account"). Read-only account requests; the key goes in headers only."""
    k, s = (os.environ.get("ALPACA_LAB_KEY") or "").strip(), (os.environ.get("ALPACA_LAB_SECRET") or "").strip()
    if not k and not s:
        return None
    asked = "the lab's paper account (Alpaca)"
    if not (k and s):
        return _res(False, asked, why="only one of ALPACA_LAB_KEY and ALPACA_LAB_SECRET is set: add both", kind="refused")
    if k == (os.environ.get("ALPACA_KEY") or "").strip():
        return _res(False, asked, why="the lab key is the main account's key; the lab needs the second paper account's own "
                                      "keys (refused)", kind="refused")
    if k.upper().startswith("AK"):  # Alpaca's live keys start with AK, paper keys with PK
        return _res(False, asked, why="this looks like a LIVE (real-money) key; the lab takes paper keys only, so the bot "
                                      "won't use it (refused)", kind="refused", live=True)
    h = {"APCA-API-KEY-ID": k, "APCA-API-SECRET-KEY": s, "User-Agent": UA_PLAIN, "Accept": "application/json"}
    live, _ = _get(LAB_LIVE, h)
    if live == 200:
        return _res(False, asked, 200, why="Alpaca's LIVE endpoint accepted this key, so it can reach real money; the lab "
                                           "takes paper keys only and the bot won't use it (refused)", kind="refused", live=True)
    status, body = _get(LAB_PAPER, h)
    try:
        d = json.loads(body)
    except Exception:
        d = None
    if status == 200 and isinstance(d, dict) and d.get("status"):
        main_id = ""
        mk, ms = (os.environ.get("ALPACA_KEY") or "").strip(), (os.environ.get("ALPACA_SECRET") or "").strip()
        if mk and ms:
            s2, b2 = _get(LAB_PAPER, {"APCA-API-KEY-ID": mk, "APCA-API-SECRET-KEY": ms, "User-Agent": UA_PLAIN})
            try:
                main_id = json.loads(b2).get("id") if s2 == 200 else ""
            except Exception:
                main_id = ""
        if main_id and main_id == d.get("id"):
            return _res(False, asked, 200, why="these keys open the MAIN paper account; the lab needs the second one "
                                               "(refused)", kind="refused")
        try:
            eq = round(float(d.get("equity") or 0))
        except (TypeError, ValueError):
            eq = None
        return _res(True, asked, 200, None, "", equity=eq, live_refused=live in (401, 403),
                    live_check="refused by the live endpoint" if live in (401, 403) else f"live endpoint answered {live}")
    why = ("Alpaca's paper endpoint refused the lab key (a typo, or the secret doesn't match)" if status in (401, 403) else
           f"Alpaca's paper endpoint answered {status}")
    return _res(False, asked, status, None, why, kind="refused" if status in (401, 403) else "")


def lab_ok(st):
    """True only when the last key test passed for the lab: the islands' broker checks this before any order."""
    r = ((st.get("key_tests") or {}).get("results") or {}).get("ALPACA_LAB_KEY") or {}
    return bool(r.get("ok")) and not r.get("live")


def eia(st):
    if not os.environ.get("EIA_API_KEY"):
        return None
    k = st.get("eia_key") or {}
    h = (st.get("keyed_health") or {}).get("EIA prices") or {}
    ok = not k.get("fails") and (h.get("ok") or k.get("ok_at"))
    return _res(ok, "the bot's own hourly EIA calls", None, h.get("items"),
                "" if ok else (k.get("error") or h.get("error") or "no successful EIA call yet"), last_ok=k.get("ok_at"))


def run_all(st):
    out = {}
    for name, fn in (("SEC_CONTACT_EMAIL", sec), ("YOUTUBE_API_KEY", youtube), ("COURTLISTENER_TOKEN", courtlistener),
                     ("TIINGO_API_KEY", tiingo), ("ALPACA_LAB_KEY", alpaca_lab)):
        try:
            r = fn()
        except Exception as e:
            r = _res(False, name, None, None, f"{type(e).__name__}: {e}")
        if r is not None:
            out[name] = r
    try:
        e = ercot()
        if e:
            out.update(e)
    except Exception as ex:
        out["ERCOT_SUBSCRIPTION_KEY"] = _res(False, "ERCOT", None, None, f"{type(ex).__name__}: {ex}")
    e = eia(st)
    if e:
        out["EIA_API_KEY"] = e
    return out


def _label(name):
    return {"SEC_CONTACT_EMAIL": "SEC contact email", "YOUTUBE_API_KEY": "YouTube", "COURTLISTENER_TOKEN": "CourtListener",
            "ERCOT_USERNAME": "ERCOT login", "ERCOT_SUBSCRIPTION_KEY": "ERCOT data", "EIA_API_KEY": "EIA",
            "TIINGO_API_KEY": "Tiingo", "ALPACA_LAB_KEY": "Lab paper account (Galapagos)"}.get(name, name)


def _line(name, r):
    label = _label(name)
    if not r["ok"] and r.get("kind") == "network":
        return f"{label} didn't answer ({r['why'][:90]}); the key wasn't refused, retrying hourly"
    if not r["ok"] and r.get("kind") == "limit":
        return f"{label} asked us to slow down (its free limit, not the key); paced and retried"
    if r["ok"]:
        extra = {"SEC_CONTACT_EMAIL": " (in the SEC's requests only)", "COURTLISTENER_TOKEN": f" ({r.get('items')} dockets found)",
                 "ERCOT_SUBSCRIPTION_KEY": f" ({r.get('items')} load rows)",
                 "ALPACA_LAB_KEY": f" (paper, ${r.get('equity'):,}; {r.get('live_check')})" if r.get("equity") is not None else ""}.get(name, "")
        return f"{label} works{extra}"
    return f"{label} FAILED: {r['why']}"


NET_ALERT_H = 12  # a service that doesn't answer (network trouble or its own outage) alerts only after this many hours


def kind_of(name, r, st=None):
    """Why a test failed: 'key' (refused: a wrong, revoked or restricted key, or a setting), 'limit' (over its quota),
    'network' (no answer, a timeout or the service's own error: nothing to swap), or None when it worked."""
    if r.get("ok"):
        return None
    if name == "EIA_API_KEY":
        return ((st or {}).get("eia_key") or {}).get("kind") or "network"
    k = str(r.get("kind") or "")
    if k == "limit":
        return "limit"  # paced (its free limit) or told to slow down: never a key problem
    if str(r.get("why") or "").startswith("not tried"):
        return "skipped"  # e.g. ERCOT's data key when the login failed first: the login's alert covers it
    if k in ("limit", "refused"):
        return "limit" if k == "limit" else "key"
    reason = str(r.get("reason") or "")
    if reason == "quotaExceeded":
        return "limit"
    if reason:
        return "key"
    s = r.get("status")
    why = str(r.get("why") or "").lower()
    if s == 429 or "slow down" in why or "limit" in why:
        return "limit"
    if s in (400, 401, 403) or "refused" in why or "doesn't carry" in why or "other sites" in why or "not set" in why:
        return "key"
    return "network"


def tick(st, now, post=None, alert=None, force=False):
    """Run when due (see the docstring). Returns the results when it ran."""
    kt = st.setdefault("key_tests", {})
    started = st.get("online_at") or 0
    failed = [n for n, r in (kt.get("results") or {}).items() if not r.get("ok")]
    retry = failed and time.time() - (kt.get("t") or 0) > (RETRY_S if (kt.get("retries") or 0) < MAX_RETRIES else 86400)
    if not (force or st["flags"].pop("keytest_now", None) or kt.get("started") != started or retry):
        return None
    res = run_all(st)
    kt.update(results=res, at=now.strftime("%Y-%m-%d %H:%M"), t=time.time(), started=started,
              retries=((kt.get("retries") or 0) + 1) if retry and kt.get("started") == started else 0)
    try:
        import keyed
        st["keyed_missing"] = keyed.missing()  # the sources waiting on keys light up with them
    except Exception:
        pass
    bad = {n: r for n, r in res.items() if not r["ok"]}
    down = kt.setdefault("down_since", {})
    for n, r in res.items():
        r["kind"] = kind_of(n, r, st)
        if r["kind"] == "network":
            down.setdefault(n, time.time())
        else:
            down.pop(n, None)
    shown = [n for n in ("SEC_CONTACT_EMAIL", "YOUTUBE_API_KEY", "COURTLISTENER_TOKEN", "ERCOT_USERNAME", "ERCOT_SUBSCRIPTION_KEY",
                         "EIA_API_KEY", "TIINGO_API_KEY") if n in res]
    # One "Key tests" post a day, and one more whenever the set of REFUSED keys changes (Faudel, Dec 5: a service that
    # merely didn't answer was retried every hour, and each retry posted the whole list again). A refused key still posts
    # and alerts at once; a restart or an hourly retry with nothing new to say doesn't.
    day = now.strftime("%Y-%m-%d")
    refused = sorted(n for n, r in bad.items() if r["kind"] == "key")
    if post and (kt.get("posted_day") != day or refused != (kt.get("posted_refused") or [])):
        kt.update(posted_day=day, posted_refused=refused, posted_started=started)
        post("Key tests: " + "; ".join(_line(n, res[n]) for n in shown) + ".")
    if alert:
        for n, r in bad.items():
            if n == "ERCOT_PASSWORD" or n == "EIA_API_KEY" or r["kind"] == "skipped":
                continue  # one alert for the ERCOT login; EIA's alerts come from its own hourly calls (keyed.eia_alert)
            if r["kind"] == "limit":  # "slow down" or a used-up quota is not a key problem (Faudel, Dec 2): ratekeeper.py paces
                continue           # the service and alerts only when we keep hitting its daily limit
            if r["kind"] == "network":  # no answer is not a refused key: only a long outage is worth a phone alert
                hours = (time.time() - down.get(n, time.time())) / 3600
                if hours >= NET_ALERT_H:
                    alert(f"keytest_down:{n}", f"{_label(n)} not answering",
                          f"{_label(n)} hasn't answered for {hours:.0f} hours ({r['why'][:120]}). It hasn't refused the key, so "
                          "there's nothing to swap yet: it looks like their outage or the network.")
                continue
            alert(f"keytest:{n}:{r['why'][:40]}", f"Key test failed: {n}", f"{r['asked']}: {r['why']}")
    return res
