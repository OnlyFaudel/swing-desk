"""Free sources that need a free key (Faudel is getting them; deploy/add-key.sh puts each in /etc/swingdesk.env).
Each one stays silent until its key is there, then lights up on its own; st["keyed_health"] says which work.

  EIA_API_KEY          EIA's hourly grid data (Form EIA-930): demand, the day-ahead demand forecast, generation and
                       nuclear output for PJM and ERCOT; and EIA's official daily gas and oil prices (Henry Hub, WTI,
                       Brent, NYMEX front months), which the macro events use. U.S. government data: public, free to share.
  ERCOT_USERNAME, ERCOT_PASSWORD, ERCOT_SUBSCRIPTION_KEY
                       ERCOT's Public API (Texas grid): actual load by weather zone and outage capacity. An ID token from
                       ERCOT's login service lasts an hour; at most 30 requests a minute.
  COURTLISTENER_TOKEN  CourtListener (Free Law Project): new federal court dockets naming our companies.
  PJM_API_KEY          PJM Data Miner: its terms forbid sharing the data or anything derived from it without a PJM
                       license, and our repo and page are public, so PJM data stays on the VM disk (bigdata/pjm), never
                       in saves or posts, and only runs when config keyed.pjm_enabled is true (Faudel's call).
"""
import datetime as dt
import json
import os
import time
import urllib.parse

import ratekeeper

ROOT = os.path.dirname(os.path.abspath(__file__))
GRID = os.path.join(ROOT, "memory", "intel", "grid.json")
UA = {"User-Agent": "SwingDesk personal research"}
_TOK = {}


def _health(st, name, ok, err="", items=None):
    import secrets_guard  # error texts can carry the request URL, and EIA's key travels in the URL (Nov 30 leak)
    h = st.setdefault("keyed_health", {})
    h[name] = {"key": True, "ok": bool(ok), "at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "error": secrets_guard.scrub(str(err))[:200],
               **({"items": items} if items is not None else {})}


def _eia_kind(e):
    """Why EIA failed: 'key' (refused: revoked or wrong key), 'limit' (over its request limit), 'network' (no answer)."""
    import re
    code = getattr(e, "code", None)
    txt = re.sub(r"api_key=[^&\s'\"]*", "", f"{type(e).__name__} {e}", flags=re.I).upper()  # the request URL isn't a reason
    if code in (401, 403) or re.search(r"API_KEY_(INVALID|MISSING|DISABLED|UNAUTHORI[SZ]ED)|INVALID.{0,20}KEY", txt):
        return "key"
    if code == 429 or "OVER_RATE_LIMIT" in txt or ("RATE" in txt and "LIMIT" in txt) or "TOO MANY REQUESTS" in txt:
        return "limit"
    if isinstance(e, ratekeeper.Cooling):
        return "cooling"
    return "network"


def _eia_result(st, ok, e=None):
    """The EIA key's track record (st["eia_key"]): reset on success, counted on failure (Faudel, Nov 30: "If the EIA
    key ever starts failing or hits its limit, alert me so I can swap it")."""
    import secrets_guard
    k = st.setdefault("eia_key", {"fails": 0})
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    if ok:
        k.update(fails=0, ok_at=now, kind="", error="", since="")
        return
    kind = _eia_kind(e)
    if kind == "cooling":  # waiting after an earlier refusal: same reason as that one
        kind = k.get("kind") or "network"
    k.update(fails=k.get("fails", 0) + 1, kind=kind, at=now, error=secrets_guard.scrub(f"{type(e).__name__}: {e}")[:160])
    if not k.get("since"):
        k["since"] = now


def eia_alert(st):
    """(key, title, text) when the EIA key needs Faudel: refused or over its limit at once; no answer for 4+ checks in
    a row (about 4 hours) as well. None while it works."""
    k = st.get("eia_key") or {}
    if not k.get("fails") or not os.environ.get("EIA_API_KEY"):
        return None
    swap = "Grid data and gas/oil prices stop until it works again: get a new key at eia.gov/opendata and add it with deploy/add-key.sh EIA_API_KEY."
    if k.get("kind") == "key":
        return ("eia_key", "EIA key refused", f"EIA turned the key down since {k.get('since')} ({k.get('error')}). {swap}")
    if k.get("kind") == "limit":
        return ("eia_limit", "EIA key hit its limit", f"EIA says the key is over its request limit since {k.get('since')}. "
                f"It usually resets within an hour; if this alert comes back, someone else may be using the key. {swap}")
    if k.get("fails", 0) >= 4:
        return ("eia_down", "EIA not answering", f"{k['fails']} EIA checks in a row failed since {k.get('since')} ({k.get('error')}). "
                f"If EIA's site is up, the key may be the problem. {swap}")
    return None


def missing():
    names = {"EIA": ["EIA_API_KEY"], "ERCOT": ["ERCOT_USERNAME", "ERCOT_PASSWORD", "ERCOT_SUBSCRIPTION_KEY"],
             "CourtListener": ["COURTLISTENER_TOKEN"], "PJM": ["PJM_API_KEY"]}
    return {k: [v for v in vs if not os.environ.get(v)] for k, vs in names.items() if any(not os.environ.get(v) for v in vs)}


# ------------------------------------------------------------------ EIA (public data)
def _eia(route, params):
    key = os.environ.get("EIA_API_KEY")
    q = [("api_key", key), ("frequency", "hourly"), ("data[0]", "value"), ("sort[0][column]", "period"),
         ("sort[0][direction]", "desc"), ("length", "5000")] + params
    raw = ratekeeper.fetch(f"https://api.eia.gov/v2/{route}/data/?" + urllib.parse.urlencode(q), UA, timeout=30)
    d = json.loads(raw)
    if d.get("error"):  # EIA answers some refusals (bad key, over the limit) with an error body
        raise RuntimeError(f"EIA error: {str(d.get('error'))[:200]}")
    return (d.get("response") or {}).get("data") or []


def eia(st):
    if not os.environ.get("EIA_API_KEY"):
        return None
    try:
        start = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=9)).strftime("%Y-%m-%dT%H")
        rows = _eia("electricity/rto/region-data", [("facets[respondent][]", "PJM"), ("facets[respondent][]", "ERCO"),
                                                    ("facets[type][]", "D"), ("facets[type][]", "DF"), ("start", start)])
        nuc = _eia("electricity/rto/fuel-type-data", [("facets[respondent][]", "PJM"), ("facets[respondent][]", "ERCO"),
                                                      ("facets[fueltype][]", "NUC"), ("start", start)])
        out = {}
        for ba, name in (("PJM", "PJM"), ("ERCO", "ERCOT")):
            d = {r["period"]: float(r["value"]) for r in rows if r.get("respondent") == ba and r.get("type") == "D" and r.get("value") is not None}
            f = {r["period"]: float(r["value"]) for r in rows if r.get("respondent") == ba and r.get("type") == "DF" and r.get("value") is not None}
            n = {r["period"]: float(r["value"]) for r in nuc if r.get("respondent") == ba and r.get("value") is not None}
            if not d:
                continue
            last = max(d)
            wk = (dt.datetime.strptime(last, "%Y-%m-%dT%H") - dt.timedelta(days=7)).strftime("%Y-%m-%dT%H")
            day = sorted(d)[-24:]
            copies = sum(1 for h in day if h in f and f[h] == d[h])  # some hours EIA's "forecast" is just the actual again
            fc_ok = last in f and f[last] != d[last] and copies < 12
            out[name] = {"hour_utc": last, "demand_mw": round(d[last]), "forecast_mw": round(f[last]) if fc_ok else None,
                         "vs_forecast_pct": round((d[last] / f[last] - 1) * 100, 1) if fc_ok and f.get(last) else None,
                         "forecast_copies_actual_hours": copies,
                         "vs_week_ago_pct": round((d[last] / d[wk] - 1) * 100, 1) if d.get(wk) else None,
                         "peak_24h_mw": round(max(d[h] for h in day)),
                         "nuclear_mw": round(n[max(n)]) if n else None}
        prev = {}
        try:
            prev = json.load(open(GRID))
        except Exception:
            pass
        prev.update({"eia": out, "eia_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
                     "eia_note": "EIA-930 hourly grid data (public): demand, day-ahead forecast and nuclear output"})
        os.makedirs(os.path.dirname(GRID), exist_ok=True)
        json.dump(prev, open(GRID, "w"), indent=1)
        _health(st, "EIA", bool(out), "" if out else "no rows", len(rows) + len(nuc))
        _eia_result(st, True)
        return out
    except Exception as e:
        _health(st, "EIA", False, f"{type(e).__name__}: {e}")
        _eia_result(st, False, e)
        return None


# ------------------------------------------------------------------ EIA official energy prices (public)
# Faudel, Nov 30 2026: "switch gas and oil to EIA's official prices". Daily prices from EIA's API (same key, public data).
# The macro events (price_events.py) use the NYMEX front months, as before with Yahoo's NG=F/CL=F, but without their
# expiry jumps: on the first trading day of a new front month the move is measured against that contract's own price the
# day before (contract 2). EIA posts these daily prices about once a week, so the last few days come from the UNG and USO
# stand-ins on Alpaca until EIA catches up (Faudel, Nov 30: "use the USO and UNG stand-ins from Alpaca, not Yahoo").
EIA_PRICES = {
    "RNGWHHD": ("natural-gas/pri/fut", "Henry Hub natural gas spot", "$/MMBtu"),
    "RNGC1": ("natural-gas/pri/fut", "NYMEX natural gas futures, front month", "$/MMBtu"),
    "RNGC2": ("natural-gas/pri/fut", "NYMEX natural gas futures, second month", "$/MMBtu"),
    "RWTC": ("petroleum/pri/spt", "WTI crude oil spot (Cushing)", "$/barrel"),
    "RBRTE": ("petroleum/pri/spt", "Brent crude oil spot", "$/barrel"),
    "RCLC1": ("petroleum/pri/fut", "NYMEX WTI crude futures, front month", "$/barrel"),
    "RCLC2": ("petroleum/pri/fut", "NYMEX WTI crude futures, second month", "$/barrel"),
}
EVENT_SERIES = {"gas": ("RNGC1", "RNGC2", "ng"), "oil": ("RCLC1", "RCLC2", "cl")}
PRICES_SUMMARY = os.path.join(ROOT, "memory", "intel", "energy_prices.json")
_PR = {}


def _prices_path():
    if "p" not in _PR:
        import bigdata
        _PR["p"] = bigdata.path("eia", "prices.json")  # the full daily history (VM disk; public data, just big)
    return _PR["p"]


def _eia_daily(route, series, start, offset=0):
    q = [("api_key", os.environ.get("EIA_API_KEY")), ("frequency", "daily"), ("data[0]", "value"), ("facets[series][]", series),
         ("sort[0][column]", "period"), ("sort[0][direction]", "asc"), ("start", start), ("offset", offset), ("length", 5000)]
    raw = ratekeeper.fetch(f"https://api.eia.gov/v2/{route}/data/?" + urllib.parse.urlencode(q), UA, timeout=40)
    d = json.loads(raw)
    if d.get("error"):
        raise RuntimeError(f"EIA error: {str(d.get('error'))[:200]}")
    resp = d.get("response") or {}
    return resp.get("data") or [], int(resp.get("total") or 0)


def prices_history():
    try:
        return json.load(open(_prices_path())).get("series") or {}
    except Exception:
        return {}


def series(sid):
    """One EIA daily price series as a pandas Series (date index), or None."""
    h = prices_history().get(sid)
    if not h:
        return None
    import pandas as pd
    s = pd.Series({pd.Timestamp(d): v for d, v in h.items()}).sort_index()
    return s[~s.index.duplicated()]


def _exchange_holidays(year):
    """US exchange holidays (for the days after EIA's last published day, whose trading calendar isn't in the data yet)."""
    def obs(d):
        return d - dt.timedelta(days=1) if d.weekday() == 5 else d + dt.timedelta(days=1) if d.weekday() == 6 else d

    def nth(month, weekday, n):  # n-th weekday of the month (n=-1: the last one)
        if n > 0:
            d = dt.date(year, month, 1)
            d += dt.timedelta(days=(weekday - d.weekday()) % 7)
            return d + dt.timedelta(weeks=n - 1)
        d = dt.date(year, month + 1, 1) - dt.timedelta(days=1)
        return d - dt.timedelta(days=(d.weekday() - weekday) % 7)
    a, b, c = year % 19, year // 100, year % 100  # Easter (Gregorian), for Good Friday
    d_, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d_ - g + 15) % 30
    i, k = divmod(c, 4)
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    month, day = divmod(h + l_ - 7 * m + 114, 31)
    easter = dt.date(year, month, day + 1)
    out = {nth(1, 0, 3), nth(2, 0, 3), easter - dt.timedelta(days=2), nth(5, 0, -1), obs(dt.date(year, 7, 4)), nth(9, 0, 1),
           nth(11, 3, 4), obs(dt.date(year, 12, 25))}
    ny = dt.date(year, 1, 1)
    if ny.weekday() != 5:
        out.add(obs(ny))
    if year >= 2022:
        out.add(obs(dt.date(year, 6, 19)))
    return out


def _calendar(idx, days_ahead=70):
    """The series' own trading days, plus the expected ones after its last day (weekdays that aren't holidays)."""
    import pandas as pd
    last = idx[-1].date()
    hol = _exchange_holidays(last.year) | _exchange_holidays(last.year + 1)
    future = [pd.Timestamp(last + dt.timedelta(days=i)) for i in range(1, days_ahead)
              if (last + dt.timedelta(days=i)).weekday() < 5 and (last + dt.timedelta(days=i)) not in hol]
    return idx.append(pd.DatetimeIndex(future))


def front_month_returns(c1, c2, rule):
    """Daily % change of a NYMEX front month without the expiry jumps. Expiry days come from the series' own trading
    days (so exchange holidays are handled; after its last day, the expected calendar): natural gas ("ng") expires 3
    trading days before the delivery month; WTI ("cl") 3 trading days before the 25th of the month before delivery, or 4
    if the 25th isn't a trading day. On the first trading day after an expiry the new front month is compared with its
    own price the day before (contract 2). Returns (returns, roll days). No % move from or to a price at or below zero
    (WTI, Apr 20 2020)."""
    import pandas as pd
    idx = c1.index
    prev = c1.shift(1)
    ret = c1 / prev - 1
    ret[(c1 <= 0) | (prev <= 0)] = float("nan")
    rolls = []
    if len(idx) < 3:
        return ret, rolls
    cal = _calendar(idx)
    for first in pd.date_range(idx[0].replace(day=1), idx[-1] + pd.offsets.MonthBegin(1), freq="MS"):
        if rule == "ng":
            before = cal[cal < first]
            if len(before) < 3:
                continue
            exp = before[-3]
        else:
            d25 = (first - pd.offsets.MonthBegin(1)) + pd.Timedelta(days=24)
            before = cal[cal < d25]
            n = 3 if d25 in cal else 4
            if len(before) < n:
                continue
            exp = before[-n]
        after = idx[idx > exp]
        if exp not in idx or len(after) == 0:  # the expiry is after EIA's last day: nothing to adjust yet
            continue
        roll = after[0]
        rolls.append(roll)
        old = c2.get(exp)
        ret[roll] = (c1[roll] / old - 1) if old is not None and old > 0 and c1[roll] > 0 else float("nan")
    return ret, rolls


def eia_prices(st, every_hours=6, force=False):
    """Every 6 hours: new days for each series (the first run reads the whole history, 5,000 days a request)."""
    if not os.environ.get("EIA_API_KEY"):
        return None
    if not force and time.time() - st.get("eia_prices_at", 0) < every_hours * 3600:
        return None
    st["eia_prices_at"] = time.time()
    try:
        doc = json.load(open(_prices_path()))
    except Exception:
        doc = {"series": {}}
    got, errors, last_err = {}, [], None
    for sid, (route, name, unit) in EIA_PRICES.items():
        have = doc["series"].get(sid) or {}
        start = str(dt.date.fromisoformat(max(have)) - dt.timedelta(days=21)) if have else "1986-01-01"
        offset, n = 0, 0
        try:
            while True:
                rows, total = _eia_daily(route, sid, start, offset)
                for r in rows:
                    try:
                        have[str(r["period"])[:10]] = float(r["value"])
                    except (TypeError, ValueError, KeyError):
                        pass
                offset += len(rows)
                n += len(rows)
                if not rows or offset >= total or offset > 60000:
                    break
        except Exception as e:
            import secrets_guard
            errors.append(secrets_guard.scrub(f"{sid}: {type(e).__name__} {str(e)[:100]}"))
            last_err = e
        if have:
            doc["series"][sid] = have
        got[sid] = n
    doc["updated"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    doc["source"] = "EIA API v2 (public U.S. government data): " + ", ".join(f"{k} {v[1]}" for k, v in EIA_PRICES.items())
    json.dump(doc, open(_prices_path() + ".tmp", "w"), separators=(",", ":"))
    os.replace(_prices_path() + ".tmp", _prices_path())
    summ = prices_summary(doc["series"])
    os.makedirs(os.path.dirname(PRICES_SUMMARY), exist_ok=True)
    json.dump(summ, open(PRICES_SUMMARY, "w"), indent=1)
    ok = all(doc["series"].get(c1) and doc["series"].get(c2) for c1, c2, _ in EVENT_SERIES.values())
    if last_err is not None and not any(got.values()):
        _eia_result(st, False, last_err)
    elif any(got.values()):
        _eia_result(st, True)
    _health(st, "EIA prices", ok, "; ".join(errors) if errors else ("" if ok else "no rows for gas or oil"), sum(got.values()))
    return {"rows": got, "errors": errors, "ok": ok, "latest": {k: v.get("date") for k, v in summ.get("series", {}).items()}}


def prices_summary(hist=None):
    """The latest official price of each series, with its change over a day, a week and a year (for the team)."""
    hist = hist if hist is not None else prices_history()
    out = {}
    for sid, (route, name, unit) in EIA_PRICES.items():
        h = hist.get(sid) or {}
        if not h:
            continue
        days = sorted(h)
        last = days[-1]

        def back(n):
            target = str(dt.date.fromisoformat(last) - dt.timedelta(days=n))
            prior = [d for d in days if d <= target]
            return h[prior[-1]] if prior else None
        prev = h[days[-2]] if len(days) > 1 else None
        wk, yr = back(7), back(365)
        out[sid] = {"name": name, "unit": unit, "date": last, "price": h[last],
                    "day_pct": round((h[last] / prev - 1) * 100, 1) if prev and prev > 0 and h[last] > 0 else None,
                    "week_pct": round((h[last] / wk - 1) * 100, 1) if wk and wk > 0 and h[last] > 0 else None,
                    "year_pct": round((h[last] / yr - 1) * 100, 1) if yr and yr > 0 and h[last] > 0 else None}
    return {"series": out, "at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "note": "EIA's official daily prices (public). EIA posts them about once a week, so the latest day can be several days old."}


def prices_context():
    """For the agents: gas and oil at EIA's latest official prices."""
    try:
        s = json.load(open(PRICES_SUMMARY)).get("series") or {}
    except Exception:
        return None
    out = {}
    for sid in ("RNGWHHD", "RNGC1", "RWTC", "RBRTE"):
        x = s.get(sid)
        if x:
            out[x["name"]] = (f"{x['price']:,.2f} {x['unit']} on {x['date']}" + (f", {x['week_pct']:+.1f}% on the week" if x.get("week_pct") is not None else "")
                              + (f", {x['year_pct']:+.1f}% on the year" if x.get("year_pct") is not None else ""))
    return (out | {"source": "EIA official daily prices (posted about weekly)"}) if out else None


# ------------------------------------------------------------------ ERCOT public API
def _ercot_token():
    if _TOK.get("ercot") and time.time() < _TOK["ercot"][1]:
        return _TOK["ercot"][0]
    body = urllib.parse.urlencode({"username": os.environ["ERCOT_USERNAME"], "password": os.environ["ERCOT_PASSWORD"],
                                   "grant_type": "password", "scope": "openid fec253ea-0d06-4272-a5e6-b478baeecd70 offline_access",
                                   "client_id": "fec253ea-0d06-4272-a5e6-b478baeecd70", "response_type": "id_token"}).encode()
    raw = ratekeeper.fetch("https://ercotb2c.b2clogin.com/ercotb2c.onmicrosoft.com/B2C_1_PUBAPI-ROPC-FLOW/oauth2/v2.0/token",
                           {**UA, "Content-Type": "application/x-www-form-urlencoded"}, data=body, timeout=30)
    tok = json.loads(raw).get("id_token")
    _TOK["ercot"] = (tok, time.time() + 50 * 60)  # tokens last an hour
    return tok


def _ercot(path, params=None):
    h = {**UA, "Ocp-Apim-Subscription-Key": os.environ["ERCOT_SUBSCRIPTION_KEY"], "Authorization": f"Bearer {_ercot_token()}"}
    url = f"https://api.ercot.com/api/public-reports/{path}" + ("?" + urllib.parse.urlencode(params) if params else "")
    return json.loads(ratekeeper.fetch(url, h, timeout=30))


def ercot(st):
    if not all(os.environ.get(k) for k in ("ERCOT_USERNAME", "ERCOT_PASSWORD", "ERCOT_SUBSCRIPTION_KEY")):
        return None
    try:
        today = dt.date.today()
        load = _ercot("np6-345-cd/act_sys_load_by_wzn", {"operatingDayFrom": str(today - dt.timedelta(days=1)), "operatingDayTo": str(today), "size": 100})
        out = {"actual_load_rows": len(load.get("data") or []), "fields": [f.get("name") for f in (load.get("fields") or [])][:12],
               "latest": (load.get("data") or [None])[-1]}
        try:
            oc = _ercot("np3-233-cd/hourly_res_outage_cap", {"size": 50})
            out["outage_capacity_latest"] = (oc.get("data") or [None])[-1]
        except Exception as e:
            out["outage_capacity_error"] = str(e)[:120]
        prev = {}
        try:
            prev = json.load(open(GRID))
        except Exception:
            pass
        prev.update({"ercot": out, "ercot_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M")})
        json.dump(prev, open(GRID, "w"), indent=1)
        _health(st, "ERCOT", out["actual_load_rows"] > 0, "" if out["actual_load_rows"] else "no rows", out["actual_load_rows"])
        return out
    except Exception as e:
        _health(st, "ERCOT", False, f"{type(e).__name__}: {e}")
        return None


# ------------------------------------------------------------------ CourtListener (new dockets naming our companies)
COURT_NAMES = {"Cameco": ["CCJ"], "NexGen Energy": ["NXE"], "Uranium Energy Corp": ["UEC"], "Denison Mines": ["DNN"],
               "Energy Fuels": ["UUUU"], "Centrus Energy": ["LEU"], "BWX Technologies": ["BWXT"], "Constellation Energy": ["CEG"],
               "Vistra": ["VST"], "Talen Energy": ["TLN"], "Oklo": ["OKLO"], "NuScale": ["SMR"], "Nano Nuclear": ["NNE"]}


def courtlistener(every_minutes=60):
    """New federal dockets (RECAP) filed in the last 14 days that name our companies; news-shaped items. [] without a token."""
    tok = os.environ.get("COURTLISTENER_TOKEN")
    if not tok or time.time() - _TOK.get("court_at", 0) < every_minutes * 60:
        return []
    _TOK["court_at"] = time.time()
    out = []
    since = str(dt.date.today() - dt.timedelta(days=14))
    for name, tks in COURT_NAMES.items():
        try:
            raw = ratekeeper.fetch("https://www.courtlistener.com/api/rest/v4/search/?" + urllib.parse.urlencode(
                {"q": f'"{name}"', "type": "r", "order_by": "dateFiled desc", "filed_after": since}),
                {**UA, "Authorization": f"Token {tok}"}, timeout=25)
            for r in (json.loads(raw).get("results") or [])[:10]:
                title = f"Court docket: {r.get('caseName') or r.get('case_name') or '?'} ({r.get('court') or r.get('court_id') or ''})"
                url = r.get("absolute_url") or r.get("docket_absolute_url") or ""
                filed = r.get("dateFiled") or r.get("date_filed") or since
                try:
                    ts = time.mktime(time.strptime(str(filed)[:10], "%Y-%m-%d")) + 12 * 3600
                except Exception:
                    ts = time.time()
                out.append({"title": title[:220], "summary": f"Docket {r.get('docketNumber') or r.get('docket_number') or ''} filed {filed}; names {name}.",
                            "link": ("https://www.courtlistener.com" + url) if url.startswith("/") else url, "ts": ts,
                            "outlet": "CourtListener", "place": f"Courts: {name}", "base": tks})
        except ratekeeper.Cooling:
            break
        except Exception as e:
            import secrets_guard
            print("courtlistener", name, type(e).__name__, secrets_guard.scrub(str(e))[:80])
        time.sleep(1)
    seen, uniq = set(), []
    for x in out:  # one docket can name several of our companies
        if x["link"] not in seen:
            seen.add(x["link"]); uniq.append(x)
    return uniq


# ------------------------------------------------------------------ PJM (VM only, never published)
def pjm(st, cfg):
    if not os.environ.get("PJM_API_KEY") or not (cfg.get("keyed") or {}).get("pjm_enabled"):
        return None
    try:
        import bigdata
        h = {**UA, "Ocp-Apim-Subscription-Key": os.environ["PJM_API_KEY"]}
        start = (dt.datetime.now() - dt.timedelta(hours=26)).strftime("%m/%d/%Y %H:%M")
        end = dt.datetime.now().strftime("%m/%d/%Y %H:%M")
        q = urllib.parse.urlencode({"datetime_beginning_ept": f"{start}to{end}", "rowCount": 5000, "startRow": 1})
        gen = json.loads(ratekeeper.fetch(f"https://api.pjm.com/api/v1/gen_by_fuel?{q}", h, timeout=30))
        rows = gen.get("items") or gen if isinstance(gen, (dict, list)) else []
        p = bigdata.path("pjm", f"{dt.date.today()}_gen_by_fuel.json")
        json.dump(rows, open(p, "w"))
        st.setdefault("keyed_health", {})["PJM"] = {"key": True, "ok": bool(rows), "at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
                                                   "error": "", "note": "kept on the VM only (PJM terms)"}
        return True
    except Exception as e:
        import secrets_guard
        st.setdefault("keyed_health", {})["PJM"] = {"key": True, "ok": False, "at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
                                                   "error": secrets_guard.scrub(f"{type(e).__name__}: {str(e)}")[:160]}
        return None


def grid(st, cfg):
    """Hourly: EIA, ERCOT and (if allowed) PJM. The keys that are still missing are listed for the page."""
    st["keyed_missing"] = missing()
    eia(st)
    eia_prices(st)
    ercot(st)
    pjm(st, cfg)
    try:
        return json.load(open(GRID))
    except Exception:
        return {}


def grid_context():
    """For the agents: the latest public grid numbers (never PJM's own data)."""
    try:
        g = json.load(open(GRID))
    except Exception:
        return None
    e = g.get("eia")
    if not e:
        return None
    return {f"{k} grid": (f"demand {v['demand_mw']:,} MW at {v['hour_utc']} UTC"
                          + (f", {v['vs_forecast_pct']:+.1f}% vs the day-ahead forecast" if v.get("vs_forecast_pct") is not None else "")
                          + (f", {v['vs_week_ago_pct']:+.1f}% vs a week ago" if v.get("vs_week_ago_pct") is not None else "")
                          + (f"; nuclear {v['nuclear_mw']:,} MW" if v.get("nuclear_mw") else ""))
            for k, v in e.items()} | {"source": f"EIA hourly grid data, {g.get('eia_at')}"}
