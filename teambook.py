"""Team book: the AIs bring ideas all day, decide together once a day, and earn trading money as one team.

- Pool: every agent's call goes into today's pool for that stock. Up calls are ideas (who brought them and why), down
  calls are doubts, and Pattern Lab signals join as data. Nobody trades alone.
- Team session (2:00 PM ET on trading days, only when the pool has ideas): the whole team debates the pool
  (team_debate in run.py: every seat gives its view, challenges the others, then the Portfolio Manager writes the
  team's picks: 0-2 stocks, each with the team's conviction, days, target, stop and the evidence behind it).
- Team record: every pick is scored against the S&P 500 over its days (picks on the same day count as one). Until the
  team's picks beat the S&P steadily they are practice (no money). Then the TEAM earns money to trade its picks:
  Rookie 4% of the account per pick (2 open), Trader 7% (3 open), Senior 10% (4 open); a bad run takes it back. The
  money is the team's, the record is the team's, and a lost pick is the team's lesson, never one agent's fault.
- Learning: the weekly team review reads every scored pick and writes shared lessons that every agent sees.

Nothing here is a tested rule: it is a live experiment in whether the team's judgment is worth paying for.
Paper only unless config team_book.live is true.
"""
import datetime as dt, math

NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
TIERS = [  # picks needed, distinct days, avg lead over the S&P (% per pick), t (picks averaged per day first), % of picks beating it
    {"tier": 0, "name": "Practice", "size_pct": 0, "max_open": 0},
    {"tier": 1, "name": "Rookie", "n": 10, "days": 8, "avg": 0.5, "t": 1.0, "hit": 55, "size_pct": 4, "max_open": 2},
    {"tier": 2, "name": "Trader", "n": 25, "days": 18, "avg": 0.75, "t": 1.5, "hit": 55, "basket": 0.0, "real": 0.0,
     "size_pct": 7, "max_open": 3},
    {"tier": 3, "name": "Senior", "n": 50, "days": 35, "avg": 1.0, "t": 2.0, "hit": 55, "basket": 0.25, "real": 0.0,
     "size_pct": 10, "max_open": 4},
]
HOW = ("The team book: any of us can bring an idea (a call with direction up) or a doubt (down) any time; once a day the "
       "whole team debates today's ideas and picks 0-2 together. Every pick is scored against the S&P 500 over its days. "
       "Until our picks beat the S&P steadily they are practice; then the TEAM earns money to trade them (Rookie 4% of the "
       "account per pick, Trader 7%, Senior 10%) and a bad run takes it back. Wins and losses are the team's: bring specific "
       "evidence from your own seat, build on what teammates found, and say plainly when something doesn't add up.")


def tiers(cfg=None):
    t = [dict(x) for x in TIERS]
    for x in t:
        x.update(((cfg or {}).get("tiers") or {}).get(x["name"], {}))
    return t


def basket_prices(prices):
    return {t: round(float(prices[t]), 4) for t in NUC if prices.get(t)}


def score_move(rec, prices):
    """Fill move/excess fields on a call or pick whose time is up: excess_pct = stock minus the S&P, basket_excess_pct =
    stock minus our nuclear basket (both in % over the same days)."""
    px = prices.get(rec["ticker"])
    if not px or not rec.get("price"):
        return False
    move = px / rec["price"] - 1
    rec["move_pct"] = round(move * 100, 2)
    if rec.get("spy") and prices.get("SPY"):
        rec["spy_move_pct"] = round((prices["SPY"] / rec["spy"] - 1) * 100, 2)
        rec["excess_pct"] = round(move * 100 - rec["spy_move_pct"], 2)
    mv = [prices[t] / p - 1 for t, p in (rec.get("bk") or {}).items() if prices.get(t) and p]
    if mv:
        rec["basket_move_pct"] = round(sum(mv) / len(mv) * 100, 2)
        rec["basket_excess_pct"] = round(move * 100 - rec["basket_move_pct"], 2)
    rec.pop("bk", None)
    return True


# ------------------------------------------------------------------ the pool
def pool(st, today=None, create=False):
    """The pool for one day (pattern signals found at tonight's close are added to the NEXT session's pool)."""
    today = str(today or dt.date.today())
    pools = st.setdefault("team_pools", {})
    if today not in pools:
        if not create:
            return {"date": today, "ideas": {}}
        pools[today] = {"date": today, "ideas": {}}
        for d in sorted(pools)[:-4]:  # keep the last few days
            pools.pop(d, None)
    return pools[today]


def pool_add(st, rec):
    """An agent's call joins today's pool: up = an idea, down = a doubt."""
    p = pool(st, rec.get("date"), create=True)
    slot = p["ideas"].setdefault(rec["ticker"], {"up": [], "down": [], "data": []})
    side = "up" if rec["direction"] == "up" else "down"
    if any(x["role"] == rec["role"] for x in slot[side]):
        return
    slot[side] = (slot[side] + [{k: rec.get(k) for k in ("role", "why", "days", "target_pct", "stop_pct", "time", "price", "p", "vs") if rec.get(k) is not None}])[-8:]


def pool_add_data(st, ticker, what, today=None):
    """A tested pattern firing today joins the pool as data, so the team weighs it with everything else."""
    p = pool(st, today, create=True)
    slot = p["ideas"].setdefault(ticker, {"up": [], "down": [], "data": []})
    if what not in slot["data"]:
        slot["data"] = (slot["data"] + [what])[-5:]


def pool_view(st, today=None):
    """Today's ideas, ranked. Each teammate's idea or doubt counts by its earned say (agents.weight: x0.25-x2 from its
    graded probability calls; x1 until it has 10), so the agents with better records get more say (Nov 29, #3)."""
    import agents
    tr = st.get("track") or {}
    w = lambda role: agents.weight(tr.get(role))
    p = pool(st, today)
    out = []
    for t, s in p["ideas"].items():
        if not (s["up"] or s["data"]):
            continue
        out.append({"ticker": t, "brought_by": [f"{x['role']} (say x{w(x['role']):.2f}"
                                                + (f", {x['p']:.0%} sure" if x.get("p") else "") + f"): {str(x.get('why', ''))[:160]}" for x in s["up"]],
                    "doubts": [f"{x['role']} (say x{w(x['role']):.2f}): {str(x.get('why', ''))[:120]}" for x in s["down"]],
                    "tested_patterns_firing": s["data"], "days_suggested": sorted({x.get("days") for x in s["up"] if x.get("days")}),
                    "_score": sum(w(x["role"]) for x in s["up"]) + len(s["data"]) - 0.5 * sum(w(x["role"]) for x in s["down"])})
    out.sort(key=lambda x: -x["_score"])
    for x in out:
        x["weighted_support"] = round(x.pop("_score"), 2)
    return out


# ------------------------------------------------------------------ picks and the record
def record_pick(st, pick, prices, today, real=False, dollars=0.0):
    t = pick["ticker"]
    rec = {"date": str(today), "time": dt.datetime.now().strftime("%H:%M"), "ticker": t, "days": pick["days"],
           "price": round(float(prices[t]), 4), "spy": prices.get("SPY"), "bk": basket_prices(prices),
           "conviction": pick.get("conviction"), "thesis": str(pick.get("thesis", ""))[:300], "credit": pick.get("credit") or [],
           "real": bool(real), "dollars": round(dollars, 2), "result": None}
    st.setdefault("team_picks", []).append(rec)
    del st["team_picks"][:-400]
    return rec


def score_picks(st, prices, today, due):
    """due(date, days) -> True when the pick's days are up. Returns the picks scored now."""
    done = []
    for p in st.get("team_picks", []):
        if p.get("result") is not None or not due(p["date"], p["days"]):
            continue
        if score_move(p, prices):
            p["result"] = "beat" if (p.get("excess_pct") or 0) > 0 else "lagged"
            done.append(p)
    return done


def stats(picks, last=None):
    xs = [p for p in picks if p.get("result") and p.get("excess_pct") is not None]
    if last:
        xs = xs[-last:]
    if not xs:
        return {"n": 0, "days": 0}
    by = {}
    for p in xs:
        by.setdefault(p["date"], []).append(p["excess_pct"])
    days = [sum(v) / len(v) for v in by.values()]
    n_d, avg = len(days), sum(days) / len(days)
    sd = math.sqrt(sum((d - avg) ** 2 for d in days) / (n_d - 1)) if n_d > 1 else 0.0
    t = avg / (sd / math.sqrt(n_d)) if sd > 0 else 0.0
    bx = [p["basket_excess_pct"] for p in xs if p.get("basket_excess_pct") is not None]
    return {"n": len(xs), "days": n_d, "avg": round(avg, 2), "t": round(t, 2),
            "hit": round(100 * sum(1 for p in xs if p["excess_pct"] > 0) / len(xs)), "basket": round(sum(bx) / len(bx), 2) if bx else None}


def real_stats(trades):
    xs = [x for x in trades if x.get("setup") == "team_idea"]
    if not xs:
        return {"n": 0}
    r = [x.get("realistic_pnl", x.get("pnl", 0)) / x["dollars"] * 100 if x.get("dollars") else x.get("ret", 0) for x in xs]
    return {"n": len(xs), "avg": round(sum(r) / len(r), 2), "pnl": round(sum(x.get("realistic_pnl", x.get("pnl", 0)) for x in xs), 2),
            "won": sum(1 for v in r if v > 0), "last10": round(sum(r[-10:]) / len(r[-10:]), 2)}


def qualifies(s, real, T):
    if T["tier"] == 0:
        return True
    if s.get("n", 0) < T["n"] or s.get("days", 0) < T["days"] or s.get("avg", -99) < T["avg"] or s.get("t", -99) < T["t"] \
            or s.get("hit", 0) < T["hit"]:
        return False
    if T.get("basket") is not None and (s.get("basket") is None or s["basket"] < T["basket"]):
        return False
    if T.get("real") is not None and real.get("n", 0) >= 5 and real.get("avg", 0) < T["real"]:
        return False
    return True


def keeps(s, real, T):
    """Keeping a level takes a little less than earning it, so a record sitting on the line doesn't flip every day."""
    if T["tier"] == 0:
        return True
    return qualifies(s, real, {**T, "avg": T["avg"] - 0.5, "t": T["t"] - 0.75, "hit": T["hit"] - 5,
                               "basket": None if T.get("basket") is None else T["basket"] - 0.5})


def need_text(s, T):
    if not T:
        return "the team holds the top level"
    bits = []
    if s.get("n", 0) < T["n"]:
        bits.append(f"{T['n'] - s.get('n', 0)} more scored picks")
    if s.get("days", 0) < T["days"]:
        bits.append(f"picks on {T['days'] - s.get('days', 0)} more days")
    if s.get("avg", -99) < T["avg"]:
        bits.append(f"an average lead over the S&P of +{T['avg']}% (now {s.get('avg', 0):+.2f}%)")
    if s.get("t", -99) < T["t"]:
        bits.append(f"steadier results (t {s.get('t', 0):.1f} of {T['t']})")
    if s.get("hit", 0) < T["hit"]:
        bits.append(f"{T['hit']}% of picks beating the S&P (now {s.get('hit', 0)}%)")
    if T.get("basket") is not None and (s.get("basket") is None or s["basket"] < T["basket"]):
        bits.append("picks that also beat our nuclear basket")
    return f"To reach {T['name']}: " + "; ".join(bits) if bits else f"meets {T['name']}"


def evaluate(st, cfg=None, today=None):
    """Re-rank the team. Returns (old, new, why) when the level changed, else None."""
    T = tiers(cfg)
    today = str(today or dt.date.today())
    team = st.setdefault("team_seat", {"tier": 0, "since": today, "history": []})
    picks = st.get("team_picks", [])
    s, recent = stats(picks), stats(picks, last=12)
    real = real_stats((st.get("book") or {}).get("trades", []))
    earned = max(x["tier"] for x in T if qualifies(s, real, x))
    new, why = team["tier"], None
    if earned > team["tier"]:
        new, why = team["tier"] + 1, f"{s['n']} picks on {s['days']} days beat the S&P by {s['avg']:+.2f}% on average ({s['hit']}% won, t {s['t']:.1f})"
    elif earned < team["tier"] and not keeps(s, real, T[team["tier"]]):
        new = max([x["tier"] for x in T if x["tier"] < team["tier"] and keeps(s, real, x)] or [0])
        why = f"the record no longer meets {T[team['tier']]['name']} ({s.get('avg', 0):+.2f}% vs the S&P, t {s.get('t', 0):.1f})"
    elif team["tier"] > 0 and recent.get("n", 0) >= 8 and recent.get("avg", 0) < 0 and recent.get("t", 0) < -1:
        new, why = team["tier"] - 1, f"the last {recent['n']} picks lagged the S&P by {recent['avg']:+.2f}% (t {recent['t']:.1f})"
    elif team["tier"] > 0 and real.get("n", 0) >= 10 and real.get("last10", 0) < -2:
        new, why = team["tier"] - 1, f"the last 10 real team trades lost {real['last10']:+.2f}% on average"
    change = None
    if new != team["tier"]:
        change = (team["tier"], new, why)
        team["history"] = (team.get("history", []) + [{"date": today, "from": team["tier"], "to": new, "why": why}])[-20:]
        team["tier"], team["since"] = new, today
    nxt = T[team["tier"] + 1] if team["tier"] + 1 < len(T) else None
    team.update({"name": T[team["tier"]]["name"], "size_pct": T[team["tier"]]["size_pct"], "max_open": T[team["tier"]]["max_open"],
                 "record": s, "recent": recent, "real": real, "next": need_text(s, nxt), "updated": today})
    return change


def for_agent(st, today=None):
    """What every agent sees about the team book."""
    team = st.get("team_seat") or {"name": "Practice"}
    s = team.get("record") or {}
    out = {"team_level": team.get("name", "Practice") + (f": the team trades its picks with {team['size_pct']}% of the account each, "
                                                         f"{team['max_open']} at a time" if team.get("size_pct") else ": picks are practice, no money yet"),
           "team_record": (f"{s['n']} scored picks on {s['days']} days, {s['avg']:+.2f}% vs the S&P on average, {s['hit']}% beat it, t {s['t']:.1f}"
                           if s.get("n") else "no scored picks yet"),
           "next_step": team.get("next") or need_text({}, TIERS[1]), "how_it_works": HOW}
    if (team.get("real") or {}).get("n"):
        r = team["real"]
        out["team_real_trades"] = f"{r['n']} closed, {r['avg']:+.2f}% each on average, ${r['pnl']:+.2f} in total"
    view = pool_view(st, today)
    if view:
        out["todays_ideas_so_far"] = [f"{v['ticker']}: {len(v['brought_by'])} idea(s), {len(v['doubts'])} doubt(s)"
                                      + (", tested pattern firing" if v["tested_patterns_firing"] else "") for v in view[:6]]
    lessons = st.get("team_lessons") or []
    if lessons:
        out["team_lessons"] = [x["lesson"] for x in lessons[-6:]]
    return out


def board(st):
    team = st.get("team_seat") or {}
    picks = st.get("team_picks", [])
    return {"level": team.get("name", "Practice"), "tier": team.get("tier", 0), "record": team.get("record") or {},
            "real": team.get("real") or {}, "next": team.get("next"),
            "recent_picks": [{k: p.get(k) for k in ("date", "ticker", "days", "real", "dollars", "excess_pct", "result", "credit", "thesis")}
                             for p in picks[-8:]][::-1],
            "pool": pool_view(st)[:6]}
