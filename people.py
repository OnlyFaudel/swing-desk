"""The people and the money behind each stock: every boss on file (title, pay, age), what insiders do with their own
shares, who owns the company, what analysts did (upgrades/downgrades over the years), governance risk scores and the
financial basics. Weekly refresh. Insider trades and analyst actions also become dated events, so the discovery engine
tests them ("a CFO sold $3M: what did the stock do next?").

memory/people/<TICKER>.json   the full file per company
memory/people_events.json     insider buys/sells and analyst upgrades/downgrades as events
"""
import datetime as dt, json, os

ROOT = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(ROOT, "memory", "people")
EVENTS = os.path.join(ROOT, "memory", "people_events.json")
FIN = ["marketCap", "enterpriseValue", "totalRevenue", "revenueGrowth", "grossMargins", "operatingMargins", "profitMargins", "ebitda",
       "totalCash", "totalDebt", "debtToEquity", "freeCashflow", "operatingCashflow", "trailingPE", "forwardPE", "priceToBook",
       "sharesOutstanding", "floatShares", "shortPercentOfFloat", "shortRatio", "heldPercentInsiders", "heldPercentInstitutions",
       "targetMeanPrice", "targetHighPrice", "targetLowPrice", "recommendationKey", "numberOfAnalystOpinions", "beta",
       "fullTimeEmployees", "dividendYield", "earningsTimestamp"]
RISK = {"auditRisk": "audit", "boardRisk": "board", "compensationRisk": "pay", "shareHolderRightsRisk": "shareholder rights", "overallRisk": "overall"}


def _rows(df, n=200):
    if df is None or not hasattr(df, "to_dict") or not len(df):
        return []
    df = df.reset_index().head(n)
    return json.loads(df.to_json(orient="records", date_format="iso"))


def _short(info):
    """How heavily the stock is bet against. High short interest + good news can force short sellers to buy back fast (a squeeze)."""
    pct = info.get("shortPercentOfFloat"); dtc = info.get("shortRatio"); now, prev = info.get("sharesShort"), info.get("sharesShortPriorMonth")
    pct = round(pct * 100, 1) if isinstance(pct, (int, float)) else None
    level = None if pct is None else ("very high" if pct >= 20 else "high" if pct >= 12 else "normal" if pct >= 4 else "low")
    out = {"pct_of_float": pct, "days_to_cover": dtc, "level": level,
           "change_vs_last_month_pct": round((now / prev - 1) * 100, 1) if now and prev else None,
           "squeeze_watch": bool((pct is not None and pct >= 12) or (dtc or 0) >= 5)}
    if info.get("shortSource"):  # FINRA (after the switch): a % of shares outstanding, dated by its settlement
        out.update({"source": info["shortSource"], "as_of": info.get("shortInterestDate"), "basis": info.get("shortBasis")})
    return out


CANADA = {"CCJ": "CCO.TO", "NXE": "NXE.TO", "DNN": "DML.TO"}


def one(t):
    import yfshim as yf
    tk = yf.Ticker(t)
    info = tk.info or {}
    officers = [{k: o.get(k) for k in ("name", "title", "age", "totalPay", "yearBorn")} for o in info.get("companyOfficers", [])]
    ins = _rows(getattr(tk, "insider_transactions", None), 300)
    source, fx = "SEC Form 4", 1.0
    if not ins and t in CANADA:  # Canadian companies: insiders file in Canada (SEDI); read them through the Toronto listing
        try:
            ins = _rows(getattr(yf.Ticker(CANADA[t]), "insider_transactions", None), 300)
            source = "SEDI (Canada), via the Toronto listing"
            fx = float(yf.Ticker("CADUSD=X").history(period="5d").Close.iloc[-1])  # values are in Canadian dollars
        except Exception as e:
            print("sedi", t, e)
    if t in CANADA and source == "SEC Form 4" and any("public market" in (r.get("Text") or "").lower() for r in ins):
        source = "SEDI (Canada)"  # Yahoo serves the Canadian filings here too; their values are in Canadian dollars
        try:
            fx = float(yf.Ticker("CADUSD=X").history(period="5d").Close.iloc[-1])
        except Exception:
            fx = 0.72
    trades = []
    for r in ins:
        text = (r.get("Text") or "").lower()
        kind = ("buy" if "purchase" in text or "buy" in text or "acquisition in the public market" in text
                else "sell" if "sale" in text or "disposition in the public market" in text else "award/other")
        val = r.get("Value")
        trades.append({"date": (r.get("Start Date") or "")[:10], "who": r.get("Insider"), "role": r.get("Position"), "kind": kind,
                       "shares": r.get("Shares"), "value_usd": round(val * fx, 2) if isinstance(val, (int, float)) and val == val else None,
                       "what": r.get("Text"), "source": source})
    official = []
    try:  # analyst actions from Alpaca's Benzinga news (official, analyst_news.py); Yahoo's table only until the switch
        import analyst_news
        official = [{"date": a["date"], "firm": a["firm"], "action": a.get("action"), "from": a.get("from") or "", "to": a.get("to") or "",
                     "target": a.get("target"), "analyst": a.get("analyst")} for a in analyst_news.latest(t, 400)]
    except Exception as e:
        print("analyst news", t, e)
    if yf.mode("analyst_actions") == "official" and official:
        analysts = official
    else:
        ana = _rows(getattr(tk, "upgrades_downgrades", None), 400)
        analysts = [{"date": (r.get("GradeDate") or r.get("index") or "")[:10], "firm": r.get("Firm"), "action": r.get("Action"),
                     "from": r.get("FromGrade"), "to": r.get("ToGrade"), "target": r.get("currentPriceTarget")} for r in ana]
        if official and analysts:  # side by side: does the official feed have Yahoo's last 90 days of actions?
            try:
                import players as _pl
                cut = str(dt.date.today() - dt.timedelta(days=90))
                mine = {(a["date"], _pl.canon_firm(a["firm"])) for a in official}
                near = lambda a: any((str(dt.date.fromisoformat(a["date"]) + dt.timedelta(days=k)), _pl.canon_firm(a["firm"])) in mine for k in (-1, 0, 1))
                recent = [a for a in analysts if a["date"] >= cut and a.get("firm")]
                hit = sum(1 for a in recent if near(a))
                yf._note("analyst_actions", not recent or hit >= 0.9 * len(recent),
                         f"{t}: official feed has {hit} of Yahoo's {len(recent)} actions in 90 days")
            except Exception as e:
                print("analyst compare", t, e)
    if yf.mode("holders") == "official":  # the SEC's 13F data sets (holders13f.py) instead of Yahoo's holder table
        holders = []
        try:
            import holders13f
            so = holders13f.load()
            for h in ((so.get("names") or {}).get(t) or {}).get("top", [])[:15]:
                holders.append({"Date Reported": so.get("period"), "Holder": h["manager"], "pctHeld": None,
                                "share_of_13f": h["share_of_13f"], "Value": h["value_usd"], "source": "SEC 13F data sets"})
        except Exception as e:
            print("13F holders", t, e)
    else:
        holders = _rows(getattr(tk, "institutional_holders", None), 15)
    consensus = {"target_mean": info.get("targetMeanPrice"), "rating": info.get("recommendationKey"), "count": info.get("numberOfAnalystOpinions")}
    if yf.mode("analyst_actions") == "official" and official:  # from the Benzinga actions: each firm's latest target and rating in 12 months
        last = {}
        for a in sorted(official, key=lambda a: a["date"]):
            if a["date"] >= str(dt.date.today() - dt.timedelta(days=365)):
                last[a["firm"]] = a
        tg = [a["target"] for a in last.values() if a.get("target")]
        import players as _pl
        b = [_pl.bucket(a.get("to")) for a in last.values() if a.get("to")]
        b = [x for x in b if x is not None]
        mean_b = (sum(b) / len(b)) if b else None
        consensus = {"target_mean": round(sum(tg) / len(tg), 2) if tg else None,
                     "rating": None if mean_b is None else ("buy" if mean_b > 0.33 else "sell" if mean_b < -0.33 else "hold"),
                     "count": len(last), "source": "Benzinga via Alpaca: each firm's latest call in 12 months"}
    year_ago = str(dt.date.today() - dt.timedelta(days=365))
    try:  # U.S. filers: the SEC's own Form 4s (insiders.py) replace Yahoo's table after the switch; compared until then
        import insiders
        if t in insiders.US:
            sec = insiders.trades(t)
            sec_tr = [{"date": r["date"], "who": r["who"], "role": r["role"], "kind": {"P": "buy", "S": "sell"}.get(r["code"], "award/other"),
                       "shares": r["shares"], "value_usd": r.get("value_usd"), "what": r["kind"] + (" (pre-set 10b5-1 plan)" if r.get("plan_10b5_1") else ""),
                       "plan_10b5_1": r.get("plan_10b5_1"), "source": "SEC Form 4"} for r in sec]
            if yf.mode("insider_trades") == "official" and sec:
                trades = sec_tr
            elif sec and trades:
                cut = str(dt.date.today() - dt.timedelta(days=90))
                ys = sorted(x["date"] for x in trades if x["kind"] == "sell" and x["date"] >= cut)
                ss = sorted(x["date"] for x in sec_tr if x["kind"] == "sell" and x["date"] >= cut)
                yf._note("insider_trades", len(ss) >= len(ys) - max(1, len(ys) // 10),  # the SEC's own filings may list more than Yahoo
                         f"{t}: Yahoo {len(ys)} sales in 90 days, SEC Form 4 {len(ss)}")
    except Exception as e:
        print("insiders", t, e)
    sold = sum((x["value_usd"] or 0) for x in trades if x["kind"] == "sell" and x["date"] >= year_ago)
    bought = sum((x["value_usd"] or 0) for x in trades if x["kind"] == "buy" and x["date"] >= year_ago)
    def _is_ceo(o):
        ti = (o.get("title") or "").lower()
        return "ceo" in ti.replace("ceo,", "ceo ").split() or "ceo" in ti or "chief executive" in ti
    ceo = next((o for o in officers if _is_ceo(o)), None) or next(
        (o for o in officers if "president" in (o.get("title") or "").lower() and "vice" not in (o.get("title") or "").lower()
         and "vp" not in (o.get("title") or "").lower() and " of " not in (o.get("title") or "").lower()), None)
    if ceo is None:
        ceo = {"name": None, "note": "The data source doesn't list this company's chief executive right now; check the latest filings."}
    return {"ticker": t, "updated": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "name": info.get("longName"),
            "about": (info.get("longBusinessSummary") or "")[:1500], "website": info.get("website"), "hq": ", ".join(x for x in (info.get("city"), info.get("state"), info.get("country")) if x),
            "bosses": officers, "ceo": ceo,
            "governance_risk_1_low_10_high": {lab: info.get(k) for k, lab in RISK.items() if info.get(k) is not None},
            "insiders_last_12m": {"sold_usd": round(sold), "bought_usd": round(bought), "net_usd": round(bought - sold),
                                  "sellers": sorted({x["who"] for x in trades if x["kind"] == "sell" and x["date"] >= year_ago})},
            "insider_trades": trades[:80], "top_holders": holders,
            "analysts": {"latest": analysts[:25], "upgrades_12m": sum(1 for a in analysts if a["date"] >= year_ago and (a["action"] or "").lower() == "up"),
                         "downgrades_12m": sum(1 for a in analysts if a["date"] >= year_ago and (a["action"] or "").lower() == "down"),
                         **consensus},
            "financials": {k: info.get(k) for k in FIN if info.get(k) is not None},
            "short_interest": _short(info)}, trades, analysts


def run(tickers):
    os.makedirs(DIR, exist_ok=True)
    ev, seen, out = [], set(), {}
    for t in tickers:
        try:
            d, trades, analysts = one(t)
        except Exception as e:
            print("people", t, e); continue
        json.dump(d, open(os.path.join(DIR, f"{t}.json"), "w"), indent=0, default=str)
        out[t] = {"ceo": (d["ceo"] or {}).get("name"), "net_insider_usd_12m": d["insiders_last_12m"]["net_usd"]}
        for x in trades:
            if x["kind"] in ("buy", "sell") and x["date"] and (x["value_usd"] or 0) >= 50_000:  # real money, not small grants
                key = (t, x["date"], x["kind"])
                if key not in seen:
                    seen.add(key)
                    ev.append({"ticker": t, "date": x["date"], "title": f"{x['who']} ({x['role']}) {x['kind']}s ${x['value_usd']:,.0f} of {t}",
                               "type": f"insider_{x['kind']}", "source": "insider filings",
                               "r0": None, "r1": None, "r5": None, "r20": None, "r60": None, "x5": None, "x20": None})
        for a in analysts:
            act = (a["action"] or "").lower()
            if act in ("up", "down", "init") and a["date"]:
                typ = {"up": "analyst_upgrade", "down": "analyst_downgrade", "init": "analyst_new_coverage"}[act]
                key = (t, a["date"], typ)
                if key not in seen:
                    seen.add(key)
                    ev.append({"ticker": t, "date": a["date"], "title": f"{a['firm']}: {a['action']} {a['from'] or ''} -> {a['to'] or ''}".strip(),
                               "type": typ, "source": "analysts", "r0": None, "r1": None, "r5": None, "r20": None, "r60": None, "x5": None, "x20": None})
    json.dump(ev, open(EVENTS, "w"), separators=(",", ":"))
    _scorecards(list(out))
    return out, len(ev)


def _scorecards(tickers):
    """Are the bosses doing their job? Stock vs the rest of the group over 1 and 3 years, pay, and their own buying/selling."""
    try:
        import yfshim as yf
        px = yf.download(tickers, period="3y", auto_adjust=True, progress=False)["Close"]
    except Exception as e:
        print("scorecard prices", e); return
    def ret(s, days):
        s = s.dropna()
        return None if len(s) < days else round((s.iloc[-1] / s.iloc[-days] - 1) * 100, 1)
    r1 = {t: ret(px[t], 252) for t in tickers if t in px}
    r3 = {t: ret(px[t], 740) for t in tickers if t in px}
    for t in tickers:
        path = os.path.join(DIR, f"{t}.json")
        try:
            d = json.load(open(path))
        except Exception:
            continue
        others1 = [v for k, v in r1.items() if k != t and v is not None]
        others3 = [v for k, v in r3.items() if k != t and v is not None]
        ceo = d.get("ceo") or {}
        pay = sum((o.get("totalPay") or o.get("pay") or 0) for o in d.get("bosses") or [])
        ins = d.get("insiders_last_12m") or {}
        med = lambda v: sorted(v)[len(v) // 2] if len(v) % 2 else sum(sorted(v)[len(v) // 2 - 1:len(v) // 2 + 1]) / 2
        g1 = None if r1.get(t) is None or not others1 else round(r1[t] - med(others1), 1)
        g3 = None if r3.get(t) is None or not others3 else round(r3[t] - med(others3), 1)
        verdict = ("ahead of the group" if (g1 or 0) > 10 else "behind the group" if (g1 or 0) < -10 else "in line with the group")
        d["scorecard"] = {"ceo": ceo.get("name"), "ceo_pay_usd": ceo.get("totalPay") or ceo.get("pay"), "top_team_pay_usd": pay or None,
                          "stock_1y_pct": r1.get(t), "group_1y_pct": round(med(others1), 1) if others1 else None, "group_3y_pct": round(med(others3), 1) if others3 else None,
                          "vs_group_1y_pts": g1, "stock_3y_pct": r3.get(t), "vs_group_3y_pts": g3,
                          "insiders_net_usd_12m": ins.get("net_usd"), "verdict_1y": verdict,
                          "how_to_read": "Positive 'vs group' means the stock beat the typical (middle) nuclear name we follow. Heavy insider selling while the stock lags is the warning sign."}
        json.dump(d, open(path, "w"), indent=0, default=str)


def load(t):
    try:
        return json.load(open(os.path.join(DIR, f"{t}.json")))
    except Exception:
        return {}


if __name__ == "__main__":
    print(run(["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]))
