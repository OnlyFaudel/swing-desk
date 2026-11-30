"""Company numbers from official sources, in the shape the bot read from Yahoo's 'info' (Faudel, Nov 29 2026: move off
Yahoo). Used after the switch by yfshim's Ticker(t).info.

- Financials: the SEC's XBRL company facts (every number in every 10-K/10-Q/40-F/6-K the company filed): revenue, profit,
  operating income, cash, debt, equity, operating cash flow and capital spending, trailing 12 months from the last four
  quarters (or the last fiscal year). Canadian filers report under IFRS, in their own currency (financialCurrency says which).
- Market numbers from Alpaca's prices: market cap (price x shares outstanding from the filings), 52-week high and low,
  beta vs the S&P 500 over two years, P/E and price/book from the filings.
- Analysts: each firm's latest Benzinga call in 12 months (analyst_news.py): mean, low and high target, rating mix, count.
- Holders: 13F-reported shares / shares outstanding (holders13f.py); insiders' latest reported holdings (Form 4).
- The company profile (name, description, website, head office, officers) doesn't come from a feed: the last one Yahoo
  gave during the side-by-side is kept (memory/profiles.json, with its date); leadership changes reach the team as news.
- Short interest: FINRA's twice-monthly settlement figures (shortint.py), as % of shares outstanding (FINRA has no float).
- The governance scores have no official free feed: the last known values are kept with their date.

memory/fundamentals.json   per ticker: the numbers above with as-of dates (refreshed weekly at night)
"""
import datetime as dt
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "memory", "fundamentals.json")
PROFILES = os.path.join(ROOT, "memory", "profiles.json")
STATIC = ["longName", "shortName", "longBusinessSummary", "website", "city", "state", "country", "industry", "sector",
          "companyOfficers", "fullTimeEmployees", "auditRisk", "boardRisk", "compensationRisk", "shareHolderRightsRisk", "overallRisk",
          "shortPercentOfFloat", "shortRatio", "sharesShort", "sharesShortPriorMonth", "dividendYield"]
GAAP = {  # first tag found wins
    "revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet", "Revenue"],
    "net_income": ["NetIncomeLoss", "ProfitLossAttributableToOwnersOfParent", "ProfitLoss"],
    "operating_income": ["OperatingIncomeLoss", "ProfitLossFromOperatingActivities"],
    "gross_profit": ["GrossProfit"],
    "ocf": ["NetCashProvidedByUsedInOperatingActivities", "CashFlowsFromUsedInOperatingActivities"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities",
              "PaymentsToAcquireProductiveAssets"],
    "cash": ["CashAndCashEquivalentsAtCarryingValue", "CashAndCashEquivalents", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"],
    "debt_long": ["LongTermDebtNoncurrent", "LongTermDebt", "NoncurrentPortionOfNoncurrentBorrowings", "LongtermBorrowings", "Borrowings"],
    "debt_short": ["LongTermDebtCurrent", "DebtCurrent", "CurrentPortionOfLongtermBorrowings", "ShorttermBorrowings", "CurrentBorrowings"],
    "equity": ["StockholdersEquity", "EquityAttributableToOwnersOfParent", "Equity"],
}
FLOWS = ("revenue", "net_income", "operating_income", "gross_profit", "ocf", "capex")


def _load(p, d):
    try:
        return json.load(open(p))
    except Exception:
        return d


def keep_profile(t, info):
    """During the side-by-side: keep the static part of Yahoo's answer, dated, for after the switch."""
    if not info:
        return
    doc = _load(PROFILES, {})
    doc[t] = {"as_of": str(dt.date.today()), **{k: info.get(k) for k in STATIC if info.get(k) is not None}}
    os.makedirs(os.path.dirname(PROFILES), exist_ok=True)
    json.dump(doc, open(PROFILES + ".tmp", "w"), indent=0)
    os.replace(PROFILES + ".tmp", PROFILES)


def _facts(cik):
    import contact
    import ratekeeper
    return json.loads(ratekeeper.fetch(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json", {"User-Agent": contact.ua()}, timeout=60))


def _series(facts, names):
    """Of the tags that mean this number, the one with the most recent data (companies switch tags over the years):
    [(start, end, value, form, filed, unit)] in the reporting currency."""
    best, best_end = [], ""
    for tax in ("us-gaap", "ifrs-full"):
        for n in names:
            f = ((facts.get("facts") or {}).get(tax) or {}).get(n)
            if not f:
                continue
            for unit, rows in (f.get("units") or {}).items():
                if "/" in unit or unit == "shares":
                    continue
                out = [(r.get("start"), r["end"], float(r["val"]), r.get("form"), r.get("filed"), unit) for r in rows if "val" in r]
                end = max((r[1] for r in out), default="")
                if out and end > best_end:
                    best, best_end = out, end
    return best


def _ttm(rows):
    """Trailing 12 months from 3-month periods (last four, back to back), else the last ~12-month period."""
    q, y = {}, {}
    for s, e, v, form, filed, unit in rows:
        if not s:
            continue
        days = (dt.date.fromisoformat(e) - dt.date.fromisoformat(s)).days
        if 80 <= days <= 100:
            q[e] = (s, v, unit)
        elif 350 <= days <= 380:
            y[e] = (s, v, unit)
    ends = sorted(q)
    if len(ends) >= 4:
        last4 = ends[-4:]
        if (dt.date.fromisoformat(last4[-1]) - dt.date.fromisoformat(last4[0])).days <= 300:
            return sum(q[e][1] for e in last4), last4[-1], q[last4[-1]][2]
    if y:
        e = max(y)
        if not ends or e >= ends[-1]:
            return y[e][1], e, y[e][2]
        # the year plus the quarters after it, minus the same quarters a year before (when every piece is there)
        later = [x for x in ends if x > e]
        prior = [str(dt.date.fromisoformat(x) - dt.timedelta(days=365)) for x in later]
        pq = {x: q[x][1] for x in ends}
        near = lambda d: next((k for k in pq if abs((dt.date.fromisoformat(k) - dt.date.fromisoformat(d)).days) <= 10), None)
        if all(near(p) for p in prior):
            return y[e][1] + sum(q[x][1] for x in later) - sum(pq[near(p)] for p in prior), later[-1], y[e][2]
        return y[e][1], e, y[e][2]
    return None, None, None


def _instant(rows):
    best = max(rows, key=lambda r: (r[1], r[4] or ""), default=None)
    return (best[2], best[1], best[5]) if best else (None, None, None)


def _prior_ttm(rows, end):
    """The 12 months to a year before `end` (for growth)."""
    if not end:
        return None
    cut = str(dt.date.fromisoformat(end) - dt.timedelta(days=360))
    v, e, _ = _ttm([r for r in rows if r[1] <= cut])
    return v


def refresh(tickers, px=None):
    """Weekly at night: company facts for each stock, plus market numbers from prices (px: daily closes incl. SPY)."""
    import earnings
    import numpy as np
    doc = _load(OUT, {})
    for t in tickers:
        try:
            c = earnings.cik(t)
            if not c:
                continue
            facts = _facts(c)
            rec = {"as_of": str(dt.date.today()), "source": "SEC XBRL company facts"}
            for k in FLOWS:
                rows = _series(facts, GAAP[k])
                v, e, unit = _ttm(rows)
                rec[k] = v
                rec[k + "_to"] = e
                if k == "revenue":
                    rec["currency"] = unit
                    pv = _prior_ttm(rows, e)
                    rec["revenue_growth"] = round(v / pv - 1, 4) if v and pv else None
            for k in ("cash", "debt_long", "debt_short", "equity"):
                v, e, unit = _instant(_series(facts, GAAP[k]))
                rec[k], rec[k + "_at"] = v, e
                if not rec.get("currency") and unit:
                    rec["currency"] = unit
            sh = (((facts.get("facts") or {}).get("dei") or {}).get("EntityCommonStockSharesOutstanding") or {}).get("units", {}).get("shares") or []
            if sh:
                last = max(sh, key=lambda r: (r["end"], r.get("filed", "")))
                rec["shares"], rec["shares_at"] = float(last["val"]), last["end"]
            doc[t] = rec
        except Exception as e:
            print("fundamentals", t, e)
    if px is not None and "SPY" not in px:
        try:
            import yfshim
            px = px.copy()
            px["SPY"] = yfshim.download("SPY", period="3y", auto_adjust=True, progress=False)["Close"].squeeze()
        except Exception as e:
            print("fundamentals SPY", e)
    if px is not None:
        for t in tickers:
            if t not in px or t not in doc:
                continue
            cl = px[t].dropna()
            if len(cl) < 260:
                continue
            r = doc[t]
            r["price"] = round(float(cl.iloc[-1]), 4)
            r["high_52w"], r["low_52w"] = round(float(cl.iloc[-252:].max()), 4), round(float(cl.iloc[-252:].min()), 4)
            if "SPY" in px:
                a = cl.pct_change().iloc[-504:]
                b = px["SPY"].reindex(a.index).pct_change()
                ok = a.notna() & b.notna()
                if ok.sum() > 200:
                    r["beta"] = round(float(np.cov(a[ok], b[ok])[0, 1] / np.var(b[ok])), 2)
    json.dump(doc, open(OUT + ".tmp", "w"), indent=0)
    os.replace(OUT + ".tmp", OUT)
    return {t: bool(doc.get(t)) for t in tickers}


def info(t, price=None):
    """Yahoo's 'info' keys the bot uses, from the sources above (None where there is no official source yet)."""
    f = _load(OUT, {}).get(t) or {}
    prof = _load(PROFILES, {}).get(t) or {}
    out = {k: v for k, v in prof.items() if k != "as_of"}
    out["profile_as_of"] = prof.get("as_of")
    p = price or f.get("price")
    sh = f.get("shares")
    debt = (f.get("debt_long") or 0) + (f.get("debt_short") or 0) if (f.get("debt_long") or f.get("debt_short")) else None
    rev, ni = f.get("revenue"), f.get("net_income")
    out.update({"financialCurrency": f.get("currency"), "totalRevenue": rev, "revenueGrowth": f.get("revenue_growth"),
                "grossMargins": round(f["gross_profit"] / rev, 4) if f.get("gross_profit") and rev else None,
                "operatingMargins": round(f["operating_income"] / rev, 4) if f.get("operating_income") is not None and rev else None,
                "profitMargins": round(ni / rev, 4) if ni is not None and rev else None,
                "totalCash": f.get("cash"), "totalDebt": debt,
                "debtToEquity": round(debt / f["equity"] * 100, 2) if debt and f.get("equity") else None,
                "operatingCashflow": f.get("ocf"),
                "freeCashflow": (f["ocf"] - abs(f["capex"])) if f.get("ocf") is not None and f.get("capex") is not None else None,
                "sharesOutstanding": sh, "floatShares": sh, "beta": f.get("beta"),
                "fiftyTwoWeekHigh": f.get("high_52w"), "fiftyTwoWeekLow": f.get("low_52w"),
                "fundamentals_as_of": f.get("as_of"), "fundamentals_source": f.get("source")})
    same_ccy = (f.get("currency") or "USD") == "USD"  # Canadian filers report in CAD: price-based ratios only when it matches
    if p and sh:
        out["marketCap"] = round(p * sh)
        if same_ccy and ni and ni > 0:
            out["trailingPE"] = round(p * sh / ni, 2)
        if same_ccy and f.get("equity") and f["equity"] > 0:
            out["priceToBook"] = round(p * sh / f["equity"], 2)
    try:  # analysts: each firm's latest call in 12 months
        import analyst_news
        import players
        cut = str(dt.date.today() - dt.timedelta(days=365))
        last = {}
        for a in sorted(analyst_news.latest(t, 400), key=lambda a: a["date"]):
            if a["date"] >= cut:
                last[players.canon_firm(a["firm"])] = a
        tg = [a["target"] for a in last.values() if a.get("target")]
        bs = [players.bucket(a.get("to")) for a in last.values()]
        bs = [b for b in bs if b is not None]
        mb = sum(bs) / len(bs) if bs else None
        out.update({"targetMeanPrice": round(sum(tg) / len(tg), 2) if tg else None, "targetLowPrice": min(tg) if tg else None,
                    "targetHighPrice": max(tg) if tg else None, "numberOfAnalystOpinions": len(last) or None,
                    "recommendationMean": None if mb is None else round(3 - 2 * mb, 2),  # Yahoo's 1 (strong buy) .. 5 (sell) scale, roughly
                    "recommendationKey": None if mb is None else ("buy" if mb > 0.33 else "sell" if mb < -0.33 else "hold")})
    except Exception as e:
        print("consensus", t, e)
    try:  # short interest: FINRA's last settlement (shortint.py) replaces the kept Yahoo values, all four keys together
        import shortint
        si = shortint.info_fields(t, sh)
        if si:
            out.update(si)
    except Exception as e:
        print("short interest", t, e)
    try:  # holders: 13F-reported shares vs shares outstanding
        import holders13f
        n = ((holders13f.load().get("names") or {}).get(t) or {})
        if sh and n.get("shares_13f"):
            out["heldPercentInstitutions"] = round(min(1.0, n["shares_13f"] / sh), 4)
    except Exception:
        pass
    return out
