"""Earned sizing (Faudel, Dec 1 2026; approved 3:32 AM with one change).

"I want the bot to bet bigger when it has proven it should, never just because a trade feels certain. Each setup's
position size grows with its graded record. More trades, a higher hit rate and passing the luck check earn it bigger
bets. New or unproven setups stay small. Count trades on the same idea as one bet. Our stocks move together, so rebound
trades bought the same week count as one position when sizing. Keep hard caps even for the best setups, and never put
the whole account in overnight." Change on approval: "Tie every tier above New to the same luck bar we use for analysts
and new patterns, the one that rises with how many ideas we've tried." And: "Count the S&P fund, and switch it to the
1x fund" (parking side: run.py park_check, config parking.max_total_pct).

Every buy goes through allow() (Exec.buy_market, and the Patient Levels arming code), which returns the dollars the
setup has earned:
  * Tier from the setup's graded record: one bet = one setup's buys in one ISO week, graded once every lot has closed.
    History = every signal the setup gave on official prices 2016-Nov 2026 (research/earned_records.json, written by
    research/earned_sizing.py), then every live paper trade from CUTOVER on. A tier above New needs t >= the luck bar of
    the family the setup was found in (trialbox.bar(family): max(2, sqrt(2 ln trials)), rising as the family grows):
      New      ¼ of the tested size (team calls: 5% of the account per idea)
      Earning  ½ (10%)   8+ bets, average > 0, at least half won, t >= bar
      Proven   ¾ (15%)   20+ bets, t >= bar
      Best     full (20%) 40+ bets, t >= max(3, bar)
    A bad run (last 10 bets losing on average with fewer than 4 winners) drops one tier until it clears.
  * Hard caps, even for Best: one idea (setup + week) at most idea_pct of the account; rebound buys made within 5
    sessions at most rebound_week_pct together (they are one position); single stocks at most stocks_overnight_pct.
Research: research/earned_sizing.py / .json (2019-26, official prices: 17.0%/yr, worst drop -18.0% with the 1x fund
counted at 80%, vs 39.0% / -33.0% with the old sizes; caps lose if the backtest edges are real, win once edges are
~1.6 points a trade weaker)."""
import datetime as dt
import json
import math
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
HIST = os.path.join(ROOT, "research", "earned_records.json")
TIERS = ["New", "Earning", "Proven", "Best"]
FRAC = {0.25: "¼", 0.5: "½", 0.75: "¾", 1.0: "all"}
DEFAULTS = {"enabled": True, "idea_pct": 20, "rebound_week_pct": 30, "stocks_overnight_pct": 60,
            "mult": [0.25, 0.5, 0.75, 1.0], "team_pct": [5, 10, 15, 20], "min_bets": [8, 20, 40], "best_t": 3.0,
            "bad_run": [10, 4], "cutover": "2026-12-01"}

# setup (meta["setup"]) -> the trial-ledger family it was found in (its luck bar), whether it is a rebound buy (same-week
# cap), and whether it is a team call (absolute tier sizes, no tested size). Unknown setups are treated as untested team calls.
SETUPS = {
    "panic_rebound": {"family": "panic_day_rebound", "rebound": True, "name": "Panic rebound"},
    "sharp_drop": {"family": "strategy_sweep_2026_11", "rebound": True, "name": "Sharp drop"},
    "comeback": {"family": "intraday_comeback", "rebound": True, "name": "Comeback"},
    "fear_fade": {"family": "cross_market_signals", "rebound": True, "name": "Fear fading"},
    "ai_power": {"family": "cross_market_signals", "name": "AI power day"},
    "year_end": {"family": "year_end_bounce", "rebound": True, "name": "Year-end"},
    "thanksgiving": {"family": "thanksgiving_trades", "name": "Thanksgiving"},
    "earnings_pop": {"family": "earnings_pop_drift", "name": "Earnings pop"},
    "ah_dip": {"family": "after_hours_dip", "rebound": True, "name": "After-hours dip"},
    "uranium_momentum": {"family": "uranium_spot_momentum", "name": "Uranium momentum"},
    "patient_level": {"family": "patient_levels", "name": "Patient levels"},
    "discovery": {"family": "auto_discovery", "name": "Discovery patterns"},
    "conviction": {"team": True, "name": "Conviction calls"},
    "team_idea": {"team": True, "name": "Team picks"},
}


def cfg_of(cfg):
    return {**DEFAULTS, **((cfg or {}).get("earned_sizing") or {})}


def _week(d):
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def _date(s):
    return dt.date.fromisoformat(str(s)[:10])


_HIST_CACHE = {}


def history():
    """{setup: [{"week", "closed", "ret"}]} from the official 2016-26 run (cached per file change)."""
    try:
        m = os.path.getmtime(HIST)
    except OSError:
        return {}
    if _HIST_CACHE.get("m") != m:
        try:
            _HIST_CACHE.update(m=m, d=json.load(open(HIST)).get("bets") or {})
        except Exception:
            _HIST_CACHE.update(m=m, d={})
    return _HIST_CACHE["d"]


def live_bets(st, setup, cutover, today):
    """Live paper trades of this setup entered on/after the cutover, one bet per ISO week of entry, graded once the week is
    over and nothing bought that week is still open. Return = realistic P&L / dollars (after the real-market cost)."""
    book = st.get("book") or {}
    weeks = {}
    for tr in book.get("trades") or []:
        if tr.get("setup") != setup or not tr.get("entry_time") or str(tr["entry_time"])[:10] < cutover:
            continue
        w = _week(_date(tr["entry_time"]))
        b = weeks.setdefault(w, {"pnl": 0.0, "usd": 0.0, "closed": ""})
        b["pnl"] += float(tr.get("realistic_pnl", tr.get("pnl")) or 0)
        b["usd"] += float(tr.get("dollars") or 0)
        b["closed"] = max(b["closed"], str(tr.get("exit_time") or "")[:10])
    open_weeks = set()
    for lots in (book.get("lots") or {}).values():
        for kind, L in lots.items():
            if kind != "park" and isinstance(L, dict) and L.get("qty", 0) > 1e-6 and L.get("setup") == setup and L.get("opened"):
                open_weeks.add(_week(_date(L["opened"])))
    this = _week(today)
    return [{"week": w, "closed": b["closed"], "ret": b["pnl"] / b["usd"], "live": True}
            for w, b in sorted(weeks.items()) if b["usd"] > 0 and w != this and w not in open_weeks]


def bar(family):
    try:
        import trialbox
        return float(trialbox.bar(family))
    except Exception:
        return 2.0


def grade(rets, c, bar_):
    """Tier index from a list of bet returns (oldest first)."""
    n = len(rets)
    if n < c["min_bets"][0]:
        return 0, n, None, None
    m = sum(rets) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in rets) / (n - 1)) if n > 1 else 0.0
    t = m / (sd / math.sqrt(n)) if sd > 0 else 0.0
    won = sum(1 for x in rets if x > 0) / n
    tr = 0
    if m > 0 and won >= 0.5 and t >= bar_:
        tr = 1
        if n >= c["min_bets"][1]:
            tr = 2
            if n >= c["min_bets"][2] and t >= max(c["best_t"], bar_):
                tr = 3
    k, wins = c["bad_run"]
    last = rets[-k:]
    if len(last) >= k and sum(last) / len(last) < 0 and sum(1 for x in last if x > 0) < wins:
        tr = max(0, tr - 1)
    return tr, n, round(t, 2), round(won, 3)


def tier(st, setup, today, cfg=None):
    """(tier index, info) for a setup, cached once a day in st["sizing"]["tiers"]."""
    c = cfg_of(cfg)
    S = st.setdefault("sizing", {})
    cache = S.setdefault("tiers", {})
    hit = cache.get(setup)
    if hit and hit.get("date") == str(today):
        return hit["tier"], hit
    spec = SETUPS.get(setup) or {"team": True, "name": setup or "?"}
    fam = spec.get("family")
    bar_ = bar(fam) if fam else 2.0
    hist = [b for b in (history().get(setup) or []) if b.get("closed", "") < c["cutover"]]
    bets = hist + live_bets(st, setup, c["cutover"], today)
    tr, n, t, won = grade([b["ret"] for b in bets], c, bar_)
    adj, adj_why = 0, None
    if not spec.get("team"):  # conditions like now: one tier up or down in a deep sector drawdown, once proven (moment.py)
        try:
            import moment
            adj, adj_why = moment.adjust(st, setup, today, cfg)
        except Exception as e:
            adj_why = f"conditions check failed ({type(e).__name__})"
    earned_tr, tr = tr, min(3, max(0, tr + adj))
    info = {"date": str(today), "tier": tr, "tier_name": TIERS[tr], "bets": n, "history_bets": len(hist), "t": t, "won": won,
            "earned_tier": TIERS[earned_tr], "moment": adj, "moment_why": adj_why,
            "bar": round(bar_, 2), "family": fam, "team": bool(spec.get("team")),
            "size": (f"{c['team_pct'][tr]}% per idea" if spec.get("team") else f"{FRAC.get(c['mult'][tr], c['mult'][tr])} of its tested size")}
    old = cache.get(setup)
    if old and old.get("tier") != tr:
        S.setdefault("changes", []).append({"date": str(today), "setup": setup, "from": old.get("tier_name"), "to": TIERS[tr],
                                            "bets": n, "t": t, "bar": info["bar"]})
        del S["changes"][:-50]
    cache[setup] = info
    return tr, info


def _px(t, prices, L):
    p = (prices or {}).get(t)
    return float(p) if p else (L["cost"] / L["qty"] if L.get("qty") else 0.0)


def stock_exposure(st, prices):
    """Dollars in single stocks now: every non-parking lot, plus buys sent but not booked yet, plus resting limit buys."""
    book = st.get("book") or {}
    v = 0.0
    for t, lots in (book.get("lots") or {}).items():
        for kind, L in lots.items():
            if kind != "park" and isinstance(L, dict) and L.get("qty", 0) > 1e-6:
                v += L["qty"] * _px(t, prices, L)
    v += sum(float(p.get("usd", 0)) for p in (st.get("pending_buys") or {}).values())
    v += sum(float(a.get("dollars", 0)) for a in (st.get("armed") or {}).values())
    return v


def _pending(st):
    """[(setup, dollars)] for buys sent to the broker but not booked yet."""
    pm = st.get("pending_meta") or {}
    return [((pm.get(cid) or {}).get("setup"), float(v.get("usd", 0))) for cid, v in (st.get("pending_buys") or {}).items()]


def rebound_week(st, prices, today):
    """The same-week rebound position: open rebound lots opened in the last 5 sessions (7 calendar days), at today's
    price, plus rebound buys sent but not booked yet."""
    book = st.get("book") or {}
    lo = str(today - dt.timedelta(days=7))
    v = 0.0
    for t, lots in (book.get("lots") or {}).items():
        for kind, L in lots.items():
            if (kind != "park" and isinstance(L, dict) and L.get("qty", 0) > 1e-6 and (SETUPS.get(L.get("setup")) or {}).get("rebound")
                    and str(L.get("opened", "")) >= lo):
                v += L["qty"] * _px(t, prices, L)
    v += sum(u for s_, u in _pending(st) if (SETUPS.get(s_) or {}).get("rebound"))
    return v


def idea_used(st, setup, today):
    """Dollars this setup has already put in this ISO week: lots opened this week (at cost), trades bought and already
    closed this week, buys sent but not booked, and resting Patient Levels limit buys."""
    wk = _week(today)
    book = st.get("book") or {}
    v = 0.0
    for lots in (book.get("lots") or {}).values():
        for kind, L in lots.items():
            if (kind != "park" and isinstance(L, dict) and L.get("qty", 0) > 1e-6 and L.get("setup") == setup and L.get("opened")
                    and _week(_date(L["opened"])) == wk):
                v += float(L.get("cost") or 0)
    for tr in book.get("trades") or []:
        if tr.get("setup") == setup and tr.get("entry_time") and _week(_date(tr["entry_time"])) == wk:
            v += float(tr.get("dollars") or 0)
    v += sum(u for s_, u in _pending(st) if s_ == setup)
    if setup == "patient_level":
        v += sum(float(a.get("dollars", 0)) for a in (st.get("armed") or {}).values())
    return v


def allow(st, setup, t, usd, eq, prices, today, cfg=None):
    """Dollars this buy may use after the setup's tier and the hard caps, and a short note of what cut it."""
    c = cfg_of(cfg)
    if not c.get("enabled") or usd <= 0 or eq <= 0:
        return usd, None
    tr, info = tier(st, setup, today, cfg)
    want = usd
    cuts = []
    if info["team"]:
        lim = eq * c["team_pct"][tr] / 100
        if want > lim:
            want, _ = lim, cuts.append(f"{info['tier_name']} team calls get {c['team_pct'][tr]}% of the account")
    elif c["mult"][tr] < 1:
        want *= c["mult"][tr]
        cuts.append(f"{info['tier_name']}: {FRAC.get(c['mult'][tr], c['mult'][tr])} of the tested size")
    room = eq * c["idea_pct"] / 100 - idea_used(st, setup, today)
    if want > room:
        want = max(0.0, room)
        cuts.append(f"one idea at most {c['idea_pct']}% a week")
    if (SETUPS.get(setup) or {}).get("rebound"):
        room = eq * c["rebound_week_pct"] / 100 - rebound_week(st, prices, today)
        if want > room:
            want = max(0.0, room)
            cuts.append(f"same-week rebound buys at most {c['rebound_week_pct']}% together")
    room = eq * c["stocks_overnight_pct"] / 100 - stock_exposure(st, prices)
    if want > room:
        want = max(0.0, room)
        cuts.append(f"single stocks at most {c['stocks_overnight_pct']}% of the account")
    note = {"tier": info["tier_name"], "bets": info["bets"], "t": info["t"], "bar": info["bar"], "rule_usd": round(usd, 2),
            "usd": round(want, 2), "cuts": cuts}
    return want, note


def fund_excess(st, prices, eq, extra, park_value, cfg):
    """How much of the parked S&P fund to sell so that single stocks + the fund stay within parking.max_total_pct once
    `extra` dollars of stock are bought (0 when the cap is off or the money sits in T-bills)."""
    p = (cfg or {}).get("parking") or {}
    cap = p.get("max_total_pct")
    if not cap or park_value <= 0:
        return 0.0
    return max(0.0, stock_exposure(st, prices) + extra + park_value - eq * cap / 100)


def table(st, today, cfg=None):
    """Every known setup's tier, for the feed and the page."""
    rows = []
    for s, spec in SETUPS.items():
        tr, info = tier(st, s, today, cfg)
        rows.append({"setup": s, "name": spec["name"], **{k: info[k] for k in ("tier_name", "bets", "t", "bar", "size", "family")}})
    return rows
