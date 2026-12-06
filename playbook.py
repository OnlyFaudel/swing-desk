"""A playbook card for every kind of event in the sector (Faudel, Nov 29 2026, #2).

"For each type of event in the sector, keep a card. Each card shows what usually happened next to each of our stocks,
how often, over how many days, how many past examples there are, and when the pattern broke. Build the cards from the
history file and the vault. When something happens, the team pulls the card before it discusses, and the card updates
after the event plays out. Cards with few examples get marked thin, and the bot hunts for more history."

Built every night from the desk's event history (discovery._events(): SEC filings since each company's first, the news
archive, price events, people events, news the desk saw, plus past examples the Hunter found) and daily prices since
2006. Sector-wide news (ticker "_basket") is scored on each of our stocks from their own prices, and only on days the
basket itself moved 1.5x its normal daily swing (almost every week has some policy headline; the average week says
nothing). Same card, same stock,
same week = one example (news comes in clusters). Moves are measured AFTER the first day (r0 is the reaction day; r1, r5,
r20 are what you could still trade), in %, and vs the basket for single-stock news (x5, x20).

memory/playbook_cards.json. for_news(item, ticker) gives the team the card in a few lines before it discusses; check()
compares each event's outcome with what its card said once the 5 days are up (a card that breaks is logged as a failure).
"""
import datetime as dt
import json
import os
import re

import numpy as np

import conditions

ROOT = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(ROOT, "memory", "playbook_cards.json")
HUNTED = os.path.join(ROOT, "memory", "hunted_events.json")
CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
THIN = 8

# card id: (name, event types, title pattern that also qualifies an event of ANY type, pattern required for listed types)
CARDS = {
    "reactor_approval": ("Reactor approvals and licences", ("intel_regulation", "news_regulation"), None,
                         r"approv|licen[cs]|permit|authori[sz]|NRC (grants|issues|accepts)|construction permit|combined licen"),
    "restart": ("Reactor restarts", ("news_restart",), r"\brestart|recommission|return(s|ed)? to service|reopen", None),
    "supply_cut": ("Supply cuts", ("news_disruption", "news_production", "supply"),
                   r"(cut|halt|suspend|lower|reduc)\w* (output|production|guidance)|production (cut|halt)|mine (flood|halt)|force majeure", None),
    "enrichment": ("Enrichment news", (), r"enrich|HALEU|centrifuge|\bSWU\b|Urenco|Orano|Tenex|Rosatom|conversion plant|Piketon", None),
    "sprott_buying": ("Sprott buying", (), r"Sprott|SPUT|physical uranium trust", None),
    "gov_contract": ("Government contracts", ("news_contract", "news_defense", "intel_contract", "intel_defense", "contract_deal", "peer_contract_deal"),
                     None, r"DOE|Department of Energy|Navy|Army|Air Force|DoD|Defense|NNSA|federal|government|award|task order|grant"),
    "laws_elections": ("Laws and elections", ("news_politics", "intel_politics", "policy_tariff", "news_regulation"),
                       r"\bbill\b|\bact\b|legislat|congress|senate|house passes|election|governor|ballot|executive order|tariff|moratorium|\bban\b", None),
    "datacenter_power": ("Data-center power deals", ("contract_deal", "news_contract", "peer_contract_deal"),
                         r"data cent|hyperscal|Amazon|AWS|Microsoft|Google|Meta|Oracle|power purchase|\bPPA\b|co-locat", None),
    "plant_outage": ("Plant outages", ("reactor_outage",), r"outage|scram|shut ?down|trip(ped)?|offline", None),
    "earnings": ("Earnings", ("earnings", "peer_earnings"), None, None),
    "ceo_change": ("CEO and leadership changes", ("leadership_change", "peer_leadership_change"), None, None),
    "share_offering": ("Share offerings", ("offering_dilution", "peer_offering_dilution"), r"offering|private placement|at-the-market|bought deal|dilut", None),
    "lawsuit": ("Lawsuits and court rulings", ("news_legal", "intel_legal"), r"lawsuit|\bsues?\b|court|judge|ruling|litigation|class action", None),
    "geopolitics": ("Geopolitics (Russia, Kazakhstan, Niger, sanctions)", ("news_geopolitics", "intel_geopolitics", "war_geopolitics"), r"sanction|Kazakh|Niger|Russia|coup", None),
    "analyst_rating": ("Analyst upgrades, downgrades and new coverage", ("analyst_upgrade", "analyst_downgrade", "analyst_new_coverage"), None, None),
    "insider_trades": ("Insider buying and selling", ("insider_buy", "insider_sell"), None, None),
    "uranium_price": ("Uranium price jumps and drops", ("uranium_spot_jump", "uranium_spot_drop", "uranium_long_term_jump", "uranium_long_term_new_high"), None, None),
    "acquisition": ("Acquisitions", ("acquisition", "peer_acquisition"), None, None),
    "opposition": ("Opposition and protests against projects", ("news_opposition", "intel_opposition"), None, None),
    # the players layer (Nov 29): what forces the big money's hand, from headlines (calendar cards are in mechanics.py)
    "yellow_cake": ("Yellow Cake raises and purchases", (), r"Yellow ?Cake", None),
    "index_change": ("Index additions and removals", (),
                     r"(join|added to|to replace|replac\w+ .{0,30} in|removed from|deleted from|dropped from|promot\w+ to|move\w* (up )?to)"
                     r".{0,50}(S&P 500|S&P MidCap|S&P SmallCap|S&P/TSX|TSX 60|Russell (1000|2000|3000)|Nasdaq-100|MSCI)"
                     r"|(S&P 500|S&P MidCap 400|Russell 2000|Russell 1000|Nasdaq-100|S&P/TSX).{0,30}(addition|inclusion|deletion|reconstitution)", None),
    "stake_disclosed": ("5% stakes disclosed (13D/13G) and activists", (),
                        r"\b13D\b|\b13G\b|(takes|discloses|reports|acquires|builds|raises|boosts|cuts) (an? )?\d+(\.\d+)?% stake|"
                        r"stake (of|to) \d+(\.\d+)?%|activist|beneficial owner", None),
    "coverage_after_offering": ("New analyst coverage after a share offering", (), None, None),
    # SEC Form 4 (insiders.py): the pre-set plan flag splits sales the insider timed from sales set up months before
    "insider_sale_no_plan": ("Insider sales outside a pre-set plan (the insider chose the moment)", ("insider_sale_no_plan",), None, None),
    "insider_sale_planned": ("Insider sales under a pre-set 10b5-1 plan", ("insider_sale_planned",), None, None),
    "insider_open_market_buy": ("Insider open-market buys (SEC Form 4)", ("insider_open_market_buy",), None, None),
}


def _cards_for(e):
    """Which cards an event belongs to (an event can fit more than one)."""
    ty, title = e.get("type", ""), e.get("title") or ""
    out = []
    for cid, (_, types, pat_any, pat_types) in CARDS.items():
        if ty in types and (not pat_types or re.search(pat_types, title, re.I)):
            out.append(cid)
        elif pat_any and re.search(pat_any, title, re.I) and not ty.startswith(("price_", "macro_")):
            out.append(cid)
    if e.get("card") in CARDS and e["card"] not in out:  # past examples the Hunter found name their card
        out.append(e["card"])
    return out


def classify(title, etype=None):
    out = _cards_for({"title": title, "type": etype or ""})
    try:  # licensing headlines also get the licensing card (approvals, delays, denials; research/licensing/event_study.json)
        import licenses
        if licenses.is_license_news(title) and "licensing" not in out:
            out.append("licensing")
    except Exception:
        pass
    return out


def licensing_card():
    """The licensing card: what our stocks did around past approvals, delays and denials (Faudel, Dec 1 2026), from
    research/licensing/event_study.json (research/licensing_events.py, official prices). Run-up before, the day, 5 and 20
    days after, vs the S&P and vs our sector basket, split by the company itself vs read-through names and by timing."""
    try:
        d = json.load(open(os.path.join(ROOT, "research", "licensing", "event_study.json")))
    except Exception:
        return None
    groups = [g for g in d.get("groups") or [] if g.get("pairs")]
    n_events = len({r["date"] for r in d.get("rows") or []})
    return {"name": "Licensing: approvals, delays and denials", "kind": "study", "examples_total": len(d.get("rows") or []),
            "events": n_events, "groups": groups, "per_stock": d.get("per_stock") or {}, "line": d.get("line"),
            "thin": n_events < 3 * THIN, "built_from": d.get("built"), "skipped": len(d.get("skipped") or [])}


def _hunted():
    """Past examples from the Hunter (research/hunt/events.json), in the event-file shape; returns filled nightly."""
    try:
        import hunt
        found = hunt.results("events")
    except Exception:
        found = []
    try:
        have = {(e["ticker"], e["date"], e.get("card")): e for e in json.load(open(HUNTED))}
    except Exception:
        have = {}
    changed = False
    for f in found:
        t, d, c = str(f.get("ticker", "")).upper(), str(f.get("date", ""))[:10], f.get("card")
        if not t or not re.match(r"\d{4}-\d{2}-\d{2}$", d) or c not in CARDS:
            continue
        if (t, d, c) not in have:
            have[(t, d, c)] = {"ticker": t, "date": d, "card": c, "type": f"hunted_{c}", "title": str(f.get("title", ""))[:200],
                               "source": f"Hunter: {str(f.get('source', ''))[:60]}", "url": f.get("url"),
                               "r0": None, "r1": None, "r5": None, "r20": None, "r60": None, "x5": None, "x20": None}
            changed = True
    if changed:
        json.dump(list(have.values()), open(HUNTED, "w"), indent=0)
    return list(have.values())


def _stock_moves(px, t, day):
    """r0 (reaction day vs the last close before), r1/r5/r20 after the first day, from a closes table."""
    if px is None or t not in px:
        return None
    c = px[t].dropna()
    d = np.datetime64(day)
    idx = c.index.values
    i = int(np.searchsorted(idx, d))  # first trading day on or after the event
    if i == 0 or i >= len(c):
        return None
    base, first = float(c.iloc[i - 1]), float(c.iloc[i])
    out = {"r0": round((first / base - 1) * 100, 2)}
    for k, n in (("r1", 1), ("r5", 5), ("r20", 20)):
        if i + n < len(c):
            out[k] = round((float(c.iloc[i + n]) / first - 1) * 100, 2)
    return out


def _stats(vals):
    v = np.array([x for x in vals if x is not None], float)
    if not len(v):
        return None
    return {"n": int(len(v)), "avg": round(float(v.mean()), 2), "median": round(float(np.median(v)), 2),
            "up_share": round(float((v > 0).mean()), 2)}


def _broke(rows, key="r5"):
    """When the pattern went the other way: years (3+ examples) whose average had the opposite sign, and whether the
    latest five examples ran against the long-run average."""
    allv = [r[key] for r in rows if r.get(key) is not None]
    if len(allv) < 6:
        return {}
    sign = np.sign(np.mean(allv))
    by = {}
    for r in rows:
        if r.get(key) is not None:
            by.setdefault(r["date"][:4], []).append(r[key])
    years = sorted(y for y, v in by.items() if len(v) >= 3 and np.sign(np.mean(v)) == -sign and sign != 0)
    last5 = [r[key] for r in sorted(rows, key=lambda r: r["date"]) if r.get(key) is not None][-5:]
    out = {"years_it_went_the_other_way": years}
    if len(last5) == 5 and np.sign(np.mean(last5)) == -sign and sign != 0:
        out["latest_5_went_the_other_way"] = round(float(np.mean(last5)), 2)
    return out


def build(px=None, events=None, tickers=CORE):
    """Rebuild every card. px: daily closes (columns = tickers) for scoring sector news on each stock."""
    if events is None:
        import discovery
        events = discovery._events()
    events = list(events) + _hunted()
    cards = {cid: {"name": CARDS[cid][0], "rows": []} for cid in CARDS}
    seen = set()
    big_cache = {}
    bret = bsd = None
    if px is not None:
        cols = [t for t in tickers if t in px]
        bret = px[cols].pct_change().mean(axis=1) * 100
        bsd = bret.rolling(60).std().shift(1)

    def big_day(day):
        """Sector news counts only on days the basket itself moved unusually (1.5x its normal daily swing): most weeks
        have some policy headline, and the average week tells us nothing."""
        if day not in big_cache:
            big_cache[day] = (False, None)
            if bret is not None:
                i = int(np.searchsorted(bret.index.values, np.datetime64(day)))
                if 0 < i < len(bret):
                    b, sd = float(bret.iloc[i]), float(bsd.iloc[i])
                    if sd == sd and sd > 0:
                        big_cache[day] = (abs(b) >= 1.5 * sd, round(b, 2))
        return big_cache[day]

    offers = {}
    for e in events:  # share offerings by company, for 'new coverage after an offering'
        if e.get("type") in ("offering_dilution",) or (e.get("type", "").startswith("news_financing") and re.search(r"offering|placement|bought deal", e.get("title") or "", re.I)):
            offers.setdefault(e.get("ticker"), []).append(str(e.get("date", ""))[:10])

    def _after_offering(e):
        if e.get("type") != "analyst_new_coverage" or not e.get("date"):
            return False
        d = dt.date.fromisoformat(e["date"][:10])
        return any(0 <= (d - dt.date.fromisoformat(o)).days <= 45 for o in offers.get(e.get("ticker"), []) if re.match(r"\d{4}-\d{2}-\d{2}$", o))

    for e in events:
        if not e.get("date"):
            continue
        for cid in _cards_for(e) + (["coverage_after_offering"] if _after_offering(e) else []):
            wk = dt.date.fromisoformat(e["date"][:10]).isocalendar()[:2]
            if e["ticker"] == "_basket":  # sector-wide news: what each of our stocks did, from its own prices
                big, b0 = big_day(e["date"][:10])
                if not big:
                    continue
                for t in tickers:
                    k = (cid, t, wk)
                    if k in seen:
                        continue
                    m = _stock_moves(px, t, e["date"])
                    if m:
                        seen.add(k)
                        cards[cid]["rows"].append({"ticker": t, "date": e["date"][:10], "title": e.get("title", "")[:140],
                                                   "sector_news": True, "basket_r0": round(b0, 2), **m})
            elif e["ticker"] in tickers or e["ticker"] in (px.columns if px is not None else []):
                k = (cid, e["ticker"], wk)
                if k in seen:
                    continue
                seen.add(k)
                row = {"ticker": e["ticker"], "date": e["date"][:10], "title": (e.get("title") or "")[:140]}
                for f in ("r0", "r1", "r5", "r20", "x5", "x20"):
                    row[f] = e.get(f)
                if row.get("r5") is None and px is not None:
                    row.update({k2: v for k2, v in (_stock_moves(px, e["ticker"], e["date"]) or {}).items() if row.get(k2) is None})
                cards[cid]["rows"].append(row)
    out = {}
    for cid, c in cards.items():
        rows = c["rows"]
        per = {}
        for t in sorted({r["ticker"] for r in rows}):
            rr = [r for r in rows if r["ticker"] == t]
            s = {f: _stats([r.get(f) for r in rr]) for f in ("r0", "r1", "r5", "r20", "x5", "x20")}
            s = {k: v for k, v in s.items() if v}
            n = max((v["n"] for v in s.values()), default=0)
            best = max((f for f in ("r1", "r5", "r20") if s.get(f)), key=lambda f: abs(s[f]["median"]) if s[f]["n"] >= 3 else -1, default=None)
            per[t] = {"n": n, "thin": n < THIN, "moves": s, "strongest_after": {"r1": "1 day", "r5": "5 days", "r20": "20 days"}.get(best),
                      "broke": _broke(rr), "last": max(r["date"] for r in rr)}
        pooled = {f: _stats([r.get(f) for r in rows]) for f in ("r0", "r1", "r5", "r20")}
        cond = conditions.split(rows, lambda r: r.get("r5"), lambda r: r["date"]) if rows else {}
        thin_core = [t for t in tickers if (per.get(t) or {}).get("n", 0) < THIN]
        out[cid] = {"name": c["name"], "examples_total": len(rows), "stocks": per, "pooled": {k: v for k, v in pooled.items() if v},
                    "by_conditions_r5": cond, "thin": len(rows) < 3 * THIN or len(thin_core) > len(tickers) // 2,
                    "thin_for": thin_core, "broke": _broke(rows),
                    "latest": sorted(({k: r.get(k) for k in ("date", "ticker", "title", "r0", "r5")} for r in rows),
                                     key=lambda r: r["date"])[-5:]}
    try:  # licensing: approvals, delays and denials, with the run-up before and the timing (research/licensing/event_study.json)
        lc = licensing_card()
        if lc:
            out["licensing"] = lc
    except Exception as e:
        print("licensing card", e)
    if px is not None:
        try:  # the calendar cards: days rules force the big money to trade (mechanics.py)
            import mechanics
            out.update(mechanics.build(px, [t for t in tickers if t in px]))
        except Exception as e:
            print("calendar cards", e)
    doc = {"built": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "method": __doc__.split("\n\n")[1], "cards": out}
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    json.dump(doc, open(PATH + ".tmp", "w"), indent=0)
    os.replace(PATH + ".tmp", PATH)
    return doc


def load():
    try:
        return json.load(open(PATH)).get("cards") or {}
    except Exception:
        return {}


def card_text(cid, tickers=None, cards=None):
    """A card in a few plain lines for the team."""
    cards = cards or load()
    c = cards.get(cid)
    if not c:
        return None
    if c.get("kind") == "study":
        f = lambda s_: f"{s_['median']:+.1f}%" if s_ else "n/a"
        lines = [f"{c['name']}: {c['events']} dated events, {c['examples_total']} stock-events" + (" (THIN: few examples, treat as a hint)" if c.get("thin") else "")]
        for g in c.get("groups") or []:
            lines.append(f"  {g['name']} ({g['events']} events): 20 days before {f(g.get('pre20_x'))} vs S&P; day {f(g.get('r0_x'))}; "
                         f"next 5 days {f(g.get('r5_x'))}; next 20 days {f(g.get('r20_x'))} ({f(g.get('r20_b'))} vs our sector)")
        for t in (tickers or []):
            p = (c.get("per_stock") or {}).get(t)
            if p:
                lines.append(f"  {t} ({p['pairs']} events): day {f(p.get('r0_x'))}, next 20 days {f(p.get('r20_x'))} vs S&P "
                             f"({f(p.get('r20_b'))} vs our sector)")
        return "\n".join(lines)
    if c.get("kind") == "calendar":
        import mechanics
        lines = [f"{c['name']} ({c.get('dates_from')}): {c['examples_total']} past dates" + (" (THIN)" if c.get("thin") else "")]
        lines += ["  " + x for x in (mechanics.card_line(c, t) for t in (tickers or CORE)) if x]
        return "\n".join(lines)
    lines = [f"{c['name']}: {c['examples_total']} past examples" + (" (THIN: few examples, treat as a hint)" if c.get("thin") else "")]
    for t in (tickers or CORE):
        s = (c.get("stocks") or {}).get(t)
        if not s:
            continue
        m5, m1, m20 = (s["moves"].get(k) for k in ("r5", "r1", "r20"))
        bits = []
        if s["moves"].get("r0"):
            bits.append(f"day 1 {s['moves']['r0']['median']:+.1f}%")
        if m1:
            bits.append(f"next day {m1['median']:+.1f}%")
        if m5:
            bits.append(f"next 5 days {m5['median']:+.1f}% (up {m5['up_share']:.0%})")
        if m20:
            bits.append(f"20 days {m20['median']:+.1f}%")
        br = s.get("broke") or {}
        tail = ""
        if br.get("latest_5_went_the_other_way") is not None:
            tail = f"; the latest 5 went the other way ({br['latest_5_went_the_other_way']:+.1f}%)"
        elif br.get("years_it_went_the_other_way"):
            tail = f"; went the other way in {', '.join(br['years_it_went_the_other_way'][-3:])}"
        lines.append(f"  {t} (n={s['n']}{', thin' if s['thin'] else ''}): " + ", ".join(bits) + tail)
    bc = c.get("by_conditions_r5") or {}
    if bc:
        lines.append("  next 5 days by conditions (uranium/market): "
                     + "; ".join(f"{k} {v['avg']:+.1f}% (n={v['n']})" for k, v in sorted(bc.items(), key=lambda kv: -kv[1]["n"])[:4]))
    return "\n".join(lines)


def for_news(item, ticker=None, cards=None):
    """The card(s) for a headline, for the team to read before it discusses. {} if none fit."""
    cards = cards or load()
    ids = classify(item.get("title") or "", item.get("event_type") or item.get("type"))
    out = {}
    import discovery
    mates = next((g for g in discovery.GROUPS.values() if ticker in g), [])
    show = ([ticker] if ticker else []) + [t for t in mates if t != ticker][:3]
    for cid in ids[:2]:
        txt = card_text(cid, show or None, cards)
        if txt:
            out[cid] = txt
    if out:
        out["how_to_use"] = ("Playbook card: what this kind of event did before, per stock, after the first day. It is history, not "
                             "a rule: say if today is different, and the card is graded against what happens.")
    return out


def check(events, cards=None, today=None):
    """Grade each event whose 5 days are up against its card's median for that stock; a miss beyond the card's usual
    range is logged as a failure ("card broke"). Returns [(card, ticker, date, expected, actual, ok)].
    Dec 5 2026: graded on the stock's move vs the group (x5: its 5 days minus the basket's) whenever the event has it,
    against the card's own vs-the-group median when that has 5+ examples. Graded on raw moves, 93 of the 95 breaks logged
    Nov 8-27 pointed the way the whole group went (two weeks down, then the rebound): the log was measuring the sector's
    swing, not broken cards. Events with no group reading are graded on the raw move, as before."""
    import failures
    cards = cards or load()
    out = []
    today = today or dt.date.today()
    cut = str(today - dt.timedelta(days=21))
    for e in events:
        if e.get("r5") is None or e.get("date", "") < cut or e["ticker"] == "_basket":
            continue
        for cid in _cards_for(e):
            s = ((cards.get(cid) or {}).get("stocks") or {}).get(e["ticker"])
            if not s or not s["moves"].get("r5") or s["n"] < 5:
                continue
            exp, act, vs, n_ = s["moves"]["r5"]["median"], e["r5"], "", s["n"]
            if e.get("x5") is not None:  # the stock's own part of the move: what the card is about
                act, vs = e["x5"], " vs the group"
                x = s["moves"].get("x5")
                if x and x.get("n", 0) >= 5 and x.get("median") is not None:
                    exp, n_ = x["median"], x["n"]
            ok = np.sign(exp) == np.sign(act) or abs(act - exp) < 3
            out.append((cid, e["ticker"], e["date"], exp, act, bool(ok)))
            if not ok:
                failures.log("card_broke", f"{CARDS[cid][0]} card: {e['ticker']} {exp:+.1f}%{vs} over 5 days (median of {n_})",
                             f"{act:+.1f}%{vs} after \"{(e.get('title') or '')[:90]}\"", tickers=[e["ticker"]], tags=[cid],
                             key=f"card|{cid}|{e['ticker']}|{e['date']}", day=e["date"])
    return out


def thin_to_hunt(cards=None, max_items=6):
    """Thin cards go to the Hunter: find more dated, sourced past examples (it never types returns)."""
    import hunt
    cards = cards or load()
    n = 0
    self_filling = {"insider_sale_no_plan", "insider_sale_planned", "insider_open_market_buy", "coverage_after_offering"}  # data backfills fill these
    for cid, c in sorted(cards.items(), key=lambda kv: kv[1]["examples_total"]):
        if (not c.get("thin") or n >= max_items or cid in self_filling
                or (c.get("kind") == "calendar" and cid not in ("sprott_purchase", "agency_day", "political_day"))):
            continue
        if c.get("kind") == "calendar":
            hunt.add("thin_card", cid, f"Thin calendar card: {c['name']} ({c['examples_total']} dated days)",
                     {"card": cid, "name": c["name"], "have": c["examples_total"],
                      "where": "Write research/hunt/calendar.json entries (format in README) for past days since 2016, each with a "
                               "source URL and confirmed: true: for sprott_purchase the days or weeks the Sprott Physical Uranium "
                               "Trust bought uranium (its news releases); for agency_day FERC open meetings and PJM capacity auction "
                               "result days; for political_day election nights, inaugurations and Texas/Pennsylvania session starts."},
                     priority=3)
            n += 1
            continue
        hunt.add("thin_card", cid, f"Thin playbook card: {c['name']} ({c['examples_total']} examples; thin for {', '.join(c['thin_for'][:8])})",
                 {"card": cid, "name": c["name"], "needs_examples_for": c["thin_for"], "have": c["examples_total"],
                  "where": "SEC EDGAR full-text search (site:sec.gov), company press-release archives, NRC/DOE archives, World Nuclear "
                           "News archive. One events.json entry per stock and first-public date, with the URL."}, priority=3)
        n += 1
    return n
