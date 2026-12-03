"""How the agents' calls are graded and counted (Faudel, Dec 2 2026: "all the learning (earned say, rewrites, notebooks,
the bench) runs on these grades, so make sure they're right. Check the grading for a bug.").

The Dec 2 audit (research/improver/calls_audit_2026-12-02.md) re-graded every call from the official daily prices. The
price math and the up/down sign were right; five things were not, and are fixed here:
  1. Calls were graded at the first minute after the open on their last day (score_calls runs in market hours), so a
     5-day call covered 4 sessions and a gap. Now: the official close of the due day (data/daily, Alpaca), graded the
     next session.
  2. The group move was never computed: teambook.score_move() removes the call's saved basket prices before the group
     check read them, so every "vs group" claim fell back to the absolute up/down. Now the group move comes from the
     saved prices at the call and the official closes on the due day.
  3. "right" counted the absolute direction even for calls that claimed "vs group" or "vs the S&P". Now the claim as made.
  4. A herd of calls counted as many independent pieces of evidence: the 123 graded calls of Nov 23-27 were 49 distinct
     stock-day bets and 9 day-direction bets. Now each agent's calls on the same day, same group and same direction are
     one bet: earned say, the rewrite trigger and the bench count bets, and a verdict needs bets on several days.
  5. Calls at 55% or less are leans ("close to a coin flip"): they keep their probability score, which already gives them
     little weight, but they no longer count as right or wrong in the record or in the money rule's value.
The 16% itself was real: the prices really rose. See the audit for the pattern.
"""
import datetime as dt

LEAN_P = 0.55        # p at or under this is a lean, not a forecast
MIN_BET_DAYS = 5     # earned say needs bets on at least this many different days
REWRITE_DAYS = 8     # and a rewrite needs this many
LATE_SESSIONS = 3    # no official close this many sessions after the due day: grade with the live price


def group_of(t):
    try:
        import discovery
        for name, tks in discovery.GROUPS.items():
            if t in tks:
                return name
    except Exception:
        pass
    return t


def members(t):
    try:
        import discovery
        for tks in discovery.GROUPS.values():
            if t in tks:
                return list(tks)
    except Exception:
        pass
    return []


def is_lean(c):
    p = c.get("p")
    return p is not None and float(p) <= LEAN_P + 1e-9


def bet_key(c):
    return f"{c.get('role')}|{c.get('date')}|{group_of(c.get('ticker'))}|{c.get('direction')}"


_CACHE = {"key": None, "df": None}


def official_closes(tickers, start, end):
    """{(ticker, 'YYYY-MM-DD'): close} from the official daily prices (data/daily, Alpaca), cached per day and request."""
    key = (tuple(sorted(tickers)), str(start), str(end), str(dt.date.today()))
    if _CACHE["key"] != key:
        out = {}
        try:
            import officialdaily
            df = officialdaily.load(sorted(tickers), start=start, end=end, field="close")
            for d, row in df.iterrows():
                for t, v in row.items():
                    if v == v and v:  # not NaN
                        out[(t, str(d.date()))] = float(v)
        except Exception as e:
            print("official closes", type(e).__name__, str(e)[:120])
        _CACHE.update(key=key, df=out)
    return _CACHE["df"]


def grade(c, end_px, mate_px=None, spy_px=None):
    """Grade one call. end_px: the stock's close on the due day; mate_px: {group mate: close on the due day}; spy_px: the
    S&P fund's close on the due day. Fills move, group move, excess, the claim's result and its probability score."""
    move = end_px / c["price"] - 1
    up = c["direction"] == "up"
    c["move_pct"] = round(move * 100, 2)
    c["abs_result"] = "right" if (move > 0) == up and abs(move) > 0.002 else "wrong"
    if c.get("spy") and spy_px:
        c["spy_move_pct"] = round((spy_px / c["spy"] - 1) * 100, 2)
        c["excess_pct"] = round(c["move_pct"] - c["spy_move_pct"], 2)
    bk = c.get("bk") or {}
    gm = [mate_px[g] / bk[g] - 1 for g in (mate_px or {}) if g != c["ticker"] and bk.get(g) and mate_px.get(g)]
    gmove = sum(gm) / len(gm) if gm else None
    c["group_move_pct"] = round(gmove * 100, 2) if gmove is not None else None
    vs = c.get("vs") or "abs"
    if vs == "group" and gmove is not None:
        hit = (move - gmove > 0) == up
    elif vs == "spy" and c.get("excess_pct") is not None:
        hit = (c["excess_pct"] > 0) == up
    else:
        if vs in ("group", "spy"):
            c["graded_as"] = "abs (no group or S&P price for the claim)"
        hit = c["abs_result"] == "right"
    c["claim_true"] = bool(hit)
    c["result"] = "right" if hit else "wrong"  # the claim as made (before Dec 2 this was always the absolute direction)
    if c.get("p") is not None:
        c["brier"] = round((float(c["p"]) - (1.0 if hit else 0.0)) ** 2, 4)
    if c["abs_result"] == "right" and vs == "abs" and gmove is not None and (move - gmove > 0) != up:
        c["lucky"] = True  # it went the called way only because its whole group did
    c.pop("bk", None)
    return c


def bets(calls):
    """Graded calls with a probability score, grouped into bets (one agent, one day, one group, one direction):
    [{key, role, date, n, brier (mean), hit (share)}]."""
    out = {}
    for c in calls:
        if c.get("result") is None or c.get("brier") is None:
            continue
        b = out.setdefault(bet_key(c), {"key": bet_key(c), "role": c.get("role"), "date": c.get("date"), "n": 0, "brier_sum": 0.0, "hits": 0})
        b["n"] += 1
        b["brier_sum"] += c["brier"]
        b["hits"] += bool(c.get("claim_true"))
    for b in out.values():
        b["brier"] = round(b["brier_sum"] / b["n"], 4)
        b["hit"] = round(b["hits"] / b["n"], 3)
    return list(out.values())


def track(calls):
    """Every agent's record, rebuilt from its graded calls: forecasts right/wrong (leans apart), bets, probability score
    over bets, lucky calls, the last few results."""
    tr = {}
    for c in calls:
        if c.get("result") is None:
            continue
        t = tr.setdefault(c["role"], {"calls": 0, "right": 0, "forecasts": 0, "leans": 0, "lucky": 0, "last": []})
        t["calls"] += 1
        if is_lean(c):
            t["leans"] += 1
        else:
            t["forecasts"] += 1
            t["right"] += c.get("result") == "right"
        t["lucky"] += bool(c.get("lucky"))
        t["last"] = (t["last"] + [f"{c['ticker']} {c['direction']} {c['days']}d{' vs ' + c['vs'] if c.get('vs') in ('group', 'spy') else ''}: "
                                  f"{c.get('move_pct', 0):+.1f}% ({c['result']}{', lean' if is_lean(c) else ''})"])[-8:]
    by = {}
    for b in bets(calls):
        by.setdefault(b["role"], []).append(b)
    for role, bs in by.items():
        t = tr.setdefault(role, {"calls": 0, "right": 0, "forecasts": 0, "leans": 0, "lucky": 0, "last": []})
        t["bets"] = len(bs)
        t["brier_n"] = len(bs)
        t["brier_sum"] = round(sum(b["brier"] for b in bs), 4)
        t["days"] = len({b["date"] for b in bs})
    for t in tr.values():
        if not t.get("lucky"):
            t.pop("lucky", None)
    return tr


def skill(t):
    n = (t or {}).get("brier_n", 0)
    return 1 - (t["brier_sum"] / n) / 0.25 if n else None


def needs_rewrite(t, min_bets=20):
    """Worse than a coin flip over enough independent bets, on enough different days."""
    s = skill(t)
    return s is not None and t.get("brier_n", 0) >= min_bets and t.get("days", 0) >= REWRITE_DAYS and s < -0.05
