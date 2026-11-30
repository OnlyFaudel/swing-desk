"""Free sources that need a free key (Faudel is getting them; deploy/add-key.sh puts each in /etc/swingdesk.env).
Each one stays silent until its key is there, then lights up on its own; st["keyed_health"] says which work.

  EIA_API_KEY          EIA's hourly grid data (Form EIA-930): demand, the day-ahead demand forecast, generation and
                       nuclear output for PJM and ERCOT. U.S. government data: public, free to share.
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
    h = st.setdefault("keyed_health", {})
    h[name] = {"key": True, "ok": bool(ok), "at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "error": str(err)[:200],
               **({"items": items} if items is not None else {})}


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
    return (json.loads(raw).get("response") or {}).get("data") or []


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
            out[name] = {"hour_utc": last, "demand_mw": round(d[last]), "forecast_mw": round(f[last]) if last in f else None,
                         "vs_forecast_pct": round((d[last] / f[last] - 1) * 100, 1) if f.get(last) else None,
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
        return out
    except Exception as e:
        _health(st, "EIA", False, f"{type(e).__name__}: {e}")
        return None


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
            print("courtlistener", name, type(e).__name__, str(e)[:80])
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
        st.setdefault("keyed_health", {})["PJM"] = {"key": True, "ok": False, "at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
                                                   "error": f"{type(e).__name__}: {str(e)[:160]}"}
        return None


def grid(st, cfg):
    """Hourly: EIA, ERCOT and (if allowed) PJM. The keys that are still missing are listed for the page."""
    st["keyed_missing"] = missing()
    eia(st)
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
