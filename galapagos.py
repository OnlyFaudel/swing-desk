"""The Galapagos: the lab's islands (plan: https://claude.ai/artifact/SuzK4WvpLxBK9JDs1CZ9RU). This file holds the rules
every island lives by; the islands themselves arrive in phases (phase 1 by Sun Dec 6).

Faudel, Dec 2 2026 (18:15): "It exists to feed Patient levels. Every graduate should add good trades to the main book,
either new setups or improvements to the level rules (better levels, entries and exits)." "Islands that haven't cleared
the luck bar sit in fog until they do." He approved $10 a month for the AI islands (config galapagos.ai_budget_usd).

Faudel, Dec 2 2026 (18:19): "Connect the islands to Patient levels, read-only. Every island can see what's happening in
the main book: current levels, setups, positions, conditions and the cards, so it understands how things are going. They
can't change anything there. Keep a few islands from seeing the main team's opinions so they don't all start thinking
like it, and keep the variety check in place."

- main_book_view(st, blind): a COPY of the main book's facts for an island (levels and resting buys, open positions,
  recent trades, market conditions and brakes, the playbook and event cards). Islands get this copy, never the state,
  the broker or the config, so nothing they do can reach the main book. Blind islands get the same facts without the
  team's opinions (the agents' reasons, the day's stance, theses, morning notes, teammates' calls).
- is_blind(island): which islands are kept blind (config galapagos.blind; at least BLIND_MIN of the AI islands).
- variety(...): the variety check. Islands that trade the same tickers on the same days as each other, or as the main
  book, are one bet, not several: counted once and flagged, so a crowd of copies never looks like independent proof.
Paper only: islands trade the lab account (ALPACA_LAB_KEY), which keycheck.alpaca_lab() confirms is a paper key that
Alpaca's live endpoint refuses; keycheck.lab_ok() is checked before any island order.
"""
import datetime as dt
import json

BLIND_MIN = 2           # at least this many AI islands never see the team's opinions
COPY_FLAG = 0.6         # an island whose trades overlap another's (or the main book's) this much is flagged as a copy
LEVEL_FIELDS = ("setup", "zone", "entry", "stop", "target", "reward_risk", "dist_to_entry_pct", "max_days", "valid_sessions",
                "created", "valid_until", "volume")


def _copy(x):
    return json.loads(json.dumps(x, default=str))


def _levels(d):
    return {t: {k: c.get(k) for k in LEVEL_FIELDS if k in c} for t, c in (d or {}).items() if isinstance(c, dict)}


def _positions(book):
    out = []
    for t, lots in ((book or {}).get("lots") or {}).items():
        for setup, lot in (lots or {}).items():
            q = float((lot or {}).get("qty") or 0)
            if q > 1e-9:
                out.append({"ticker": t, "setup": setup, "qty": round(q, 4), "avg_cost": round(float(lot.get("cost") or 0) / q, 4),
                            **{k: lot.get(k) for k in ("stop", "target", "opened", "entry_time") if lot.get(k) is not None}})
    return out


def _trades(book, n=12):
    keep = ("ticker", "setup", "by", "entry_time", "entry", "exit_time", "exit", "ret", "realistic_pnl", "why_out")
    return [{k: t.get(k) for k in keep if k in t} for t in ((book or {}).get("trades") or [])[-n:]]


def _cards(st, tickers, now):
    """The playbook cards (what each kind of news did to our stocks before), for the stocks the main book is working on
    now, and the event cards for what's coming (the test's numbers and verdict: code, not anyone's opinion)."""
    out = {"playbook": [], "events_coming": []}
    try:
        import playbook
        for cid, c in playbook.load().items():
            per = {}
            for t, s in (c.get("stocks") or {}).items():
                if t not in tickers or s.get("thin"):
                    continue
                m = s.get("moves") or {}
                per[t] = {"n": s.get("n"), "next_day_avg": (m.get("r1") or {}).get("avg"), "5d_avg": (m.get("r5") or {}).get("avg"),
                          "5d_up_share": (m.get("r5") or {}).get("up_share"), "strongest_after": s.get("strongest_after")}
            if per:
                out["playbook"].append({"card": cid, "name": c.get("name"), "examples": c.get("examples_total"), "by_stock": per})
    except Exception as e:
        out["playbook_note"] = f"unreadable ({type(e).__name__})"
    try:
        import events
        cards = (json.load(open(events.CARDS)).get("cards") or {}).values()
        soon = sorted((c for c in cards if isinstance(c, dict) and str(c.get("when") or "") >= now.strftime("%Y-%m-%d")),
                      key=lambda c: str(c.get("when")))[:8]
        out["events_coming"] = [{k: c.get(k) for k in ("id", "event", "kind", "when", "expected", "options", "verdict", "expectation")
                                 if k in c} for c in soon]
    except Exception:
        pass
    return out


def main_book_view(st, blind=False, now=None):
    """What an island may see of the main book: facts always; the team's opinions only when the island isn't blind."""
    now = now or dt.datetime.now()
    book = st.get("book") or {}
    br = st.get("brakes") or {}
    view = {
        "as_of": now.strftime("%Y-%m-%d %H:%M"),
        "read_only": "A copy of the main book. Islands can't place, change or cancel anything there.",
        "levels_today": _levels(st.get("candidates")),
        "resting_buys": _levels(st.get("armed")),
        "positions": _positions(book),
        "recent_trades": _trades(book),
        "conditions": {**((st.get("conditions") or {}).get("today") or {}),
                       "brakes": {k: br.get(k) for k in ("day_pct", "week_pct", "drawdown_pct", "no_new_today", "no_new_week",
                                                         "risk_mult", "killed") if k in br}},
    }
    view["cards"] = _cards(st, {*view["levels_today"], *view["resting_buys"], *(p["ticker"] for p in view["positions"])}, now)
    if not blind:
        j = (st.get("judgment") or {}).get("stance") or {}
        view["team_views"] = {
            "level_analyst": dict(st.get("setup_status") or {}),
            "why_armed": {t: str(c.get("reason") or "")[:200] for t, c in (st.get("armed") or {}).items() if isinstance(c, dict)},
            "todays_stance": {k: (v.get("reason") if isinstance(v, dict) else v) for k, v in (j.get("setups") or {}).items()},
            "theses": [{k: x.get(k) for k in ("tickers", "thesis", "direction", "conviction") if k in x}
                       for x in (st.get("theses") or [])[-5:] if isinstance(x, dict)],
        }
    else:
        view["blind"] = "You don't see the main team's opinions, on purpose: form your own view from the facts."
    return _copy(view)


def is_blind(island, cfg):
    """Blind islands: the ones named in config galapagos.blind, topped up to BLIND_MIN from the AI islands in order."""
    g = (cfg or {}).get("galapagos") or {}
    named = list(g.get("blind") or [])
    ai = [i for i in (g.get("ai_islands") or []) if isinstance(i, str)]
    for i in ai:
        if sum(1 for x in named if x in ai) >= BLIND_MIN:
            break
        if i not in named:
            named.append(i)
    return island in named


def _overlap(a, b):
    """Share of the smaller set of (ticker, day) trades that the other also made."""
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))


def variety(islands, main_trades=()):
    """islands: {name: [trade dicts with ticker and entry_time]}. Returns copies (pairs over COPY_FLAG), the islands that
    copy the main book, and the number of truly independent bets (copies counted once)."""
    keys = {n: {(t.get("ticker"), str(t.get("entry_time") or t.get("date") or "")[:10]) for t in ts if t.get("ticker")}
            for n, ts in (islands or {}).items()}
    main = {(t.get("ticker"), str(t.get("entry_time") or t.get("date") or "")[:10]) for t in main_trades or [] if t.get("ticker")}
    names = sorted(keys)
    pairs, group = [], {n: n for n in names}

    def root(n):
        while group[n] != n:
            n = group[n]
        return n

    for i, a in enumerate(names):
        for b in names[i + 1:]:
            o = _overlap(keys[a], keys[b])
            if o >= COPY_FLAG:
                pairs.append({"islands": [a, b], "overlap": round(o, 2)})
                group[root(b)] = root(a)
    copies_main = {n: round(_overlap(keys[n], main), 2) for n in names if _overlap(keys[n], main) >= COPY_FLAG}
    independent = len({root(n) for n in names if keys[n] and n not in copies_main})
    return {"copies": pairs, "copies_main_book": copies_main, "independent_bets": independent,
            "note": "Islands that trade the same stocks on the same days count as one bet; islands that mostly repeat the "
                    "main book add nothing new to it."}
