"""Darwin scoreboard: every live rule's real trades next to what its backtest says to expect.

Trades a rule opened on the same day rise and fall together, so together they count as one
"buy day". Each rule's buy days are compared with the same rule's buy days in the 2019-2026
whole-stack simulation (research/round64_rule_scoreboard_expectations.py), after costs.

Honest limits: the rules' edges are small next to their swings, so live results can't prove a
rule works for years (each rule's years_to_prove says how long). What this CAN do quickly is
catch a rule that is broken: one doing so badly that a rule as good as its backtest would do
that badly less than 2.5% of the time. It flags; it never switches anything off.
"""
import json, math, os
from statistics import NormalDist, mean, stdev

ROOT = os.path.dirname(os.path.abspath(__file__))
REG = os.path.join(ROOT, "research", "signals_registry.json")
COST_PCT = 0.2  # the backtests charge 0.2% a round trip
NAMES = {"panic_rebound": "Panic rebound", "sharp_drop": "Sharp-drop rebound", "comeback": "Intraday comeback",
         "fear_fade": "Fear fading", "ai_power": "AI power day", "year_end": "Year-end bounce",
         "thanksgiving": "Thanksgiving run-up", "ah_dip": "After-hours dip", "earnings_pop": "Earnings-pop drift",
         "patient_level": "Patient Levels", "uranium_momentum": "Uranium momentum", "discovery": "Discovery trade",
         "conviction": "Team conviction trade", "team_idea": "Team picks (judgment)"}
SAY = {"waiting": "no trades yet", "collecting": "too early to judge", "healthy": "in line with its backtest",
       "ahead": "ahead of its backtest (likely luck)", "weakening": "running below its backtest",
       "broken": "BEHIND its backtest", "no_backtest": "no backtest to compare"}


def expectations():
    try:
        return json.load(open(REG)).get("live_rules", {})
    except Exception:
        return {}


def _net_pct(t):
    d = float(t.get("dollars") or 0)
    if t.get("realistic_pnl") is not None and d > 0:
        return float(t["realistic_pnl"]) / d * 100
    return float(t.get("ret") or 0) - COST_PCT


def _day(s):
    return str(s or "")[:10]


def _spy_move(spy, a, b):
    """S&P % move between two dates, from {YYYY-MM-DD: close}; None when either day is missing."""
    if not spy or not a or not b:
        return None
    days = sorted(spy)
    pa = next((spy[d] for d in reversed(days) if d <= a), None)
    pb = next((spy[d] for d in reversed(days) if d <= b), None)
    return (pb / pa - 1) * 100 if pa and pb else None


def _judge(vals, e):
    n = len(vals)
    if not n:
        return {"status": "waiting"}
    avg = mean(vals)
    out = {"avg_pct": round(avg, 2)}
    mu, sd = e.get("avg"), e.get("sd")
    if mu is None:
        return {**out, "status": "no_backtest"}
    if sd is None:  # no spread on file: use the live buy days' own spread once there are enough of them
        if n < 10:
            return {**out, "status": "collecting"}
        sd = stdev(vals)
    se = sd / math.sqrt(n) if sd else 0
    z = (avg - mu) / se if se else 0.0
    p = NormalDist().cdf(z)
    out.update({"z": round(z, 2), "chance_this_bad_pct": round(p * 100, 1)})
    if n < 3:
        return {**out, "status": "collecting"}
    if n >= 10 and p < 0.025:
        return {**out, "status": "broken"}
    if n >= 5 and p < 0.10:
        return {**out, "status": "weakening"}
    if n >= 5 and p > 0.975:
        return {**out, "status": "ahead"}
    return {**out, "status": "healthy"}


def build(st, spy=None):
    """The scoreboard for state.json. spy: optional {YYYY-MM-DD: close} for rules whose research is measured against the S&P."""
    exp = expectations()
    trades = [t for t in (st.get("book") or {}).get("trades", []) if t.get("setup") and t["setup"] != "parking"]
    by = {}
    for t in trades:
        by.setdefault(t["setup"], {}).setdefault(_day(t.get("entry_time")) or _day(t.get("exit_time")), []).append(t)
    drift = ((st.get("drift") or [{}])[-1].get("signals") or {}).get("patient_levels") or {}
    open_now = {}
    for tk, kinds in ((st.get("book") or {}).get("lots") or {}).items():
        for L in (kinds or {}).values():
            if isinstance(L, dict) and L.get("setup") and float(L.get("qty") or 0) > 1e-6:
                open_now.setdefault(L["setup"], []).append(tk)
    rows, slip = [], []
    for setup in list(exp) + sorted(s for s in by if s not in exp):
        e = exp.get(setup) or {}
        days = by.get(setup, {})
        vals, wins, n_tr, pnl, vs_spy_missing = [], 0, 0, 0.0, 0
        for day, ts in sorted(days.items()):
            num = den = 0.0
            for t in ts:
                r = _net_pct(t)
                if e.get("vs") == "spy":
                    m = _spy_move(spy, _day(t.get("entry_time")), _day(t.get("exit_time")))
                    if m is None:
                        vs_spy_missing += 1
                    else:
                        r -= m
                w = float(t.get("dollars") or 0) or 1.0
                num, den = num + r * w, den + w
                wins += r > 0
                n_tr += 1
                pnl += float(t.get("realistic_pnl", t.get("pnl")) or 0)
                if t.get("signal_px") and t.get("entry"):
                    slip.append((float(t["entry"]) / float(t["signal_px"]) - 1) * 1e4)
            vals.append(num / den)
        row = {"rule": setup, "name": NAMES.get(setup, setup), "trades": n_tr, "buy_days": len(vals), "open_now": open_now.get(setup, []),
               "win_pct": round(100 * wins / n_tr) if n_tr else None, "pnl": round(pnl, 2),
               "expected_avg_pct": e.get("avg"), "expected_win_pct": e.get("win"), "measured": "vs the S&P" if e.get("vs") == "spy" else "raw, after costs",
               **_judge(vals, e)}
        if setup == "patient_level" and n_tr:  # Patient Levels is judged in R multiples by the weekly drift check
            row["status"] = drift["status"] if drift.get("status") in ("healthy", "weakening", "broken") else "collecting"
        if e.get("avg") and e.get("sd") and e.get("per_year") and e["avg"] > 0:
            row["years_to_prove"] = round((2.8 * e["sd"] / e["avg"]) ** 2 / e["per_year"], 1)
        if vs_spy_missing:
            row["note_vs_spy"] = f"{vs_spy_missing} trade(s) measured raw (no S&P price on file for their dates)"
        row["status_text"] = SAY.get(row["status"], row["status"])
        row["note"] = _note(row, e)
        rows.append(row)
    broken = [r["name"] for r in rows if r["status"] == "broken"]
    weak = [r["name"] for r in rows if r["status"] == "weakening"]
    board = {"rules": rows, "broken": broken, "weakening": weak,
             "line": ("Behind their backtest: " + ", ".join(broken) + ". It may be broken or the market may have changed; the team should test it." if broken else
                      "No rule is behind its backtest. Live results can't prove these edges for years; this card is here to catch a broken rule early."),
             "slippage_bps": {"n": len(slip), "avg": round(mean(slip), 1)} if slip else None}
    return board


def _note(row, e):
    if row["status"] == "waiting":
        return (f"Open now: {', '.join(row['open_now'])}. " if row.get("open_now") else "") + (f"Backtest: {e['avg']:+.2f}% per buy day" + (f", {e['win']}% of buy days won." if e.get("win") else ".")) if e.get("avg") is not None else "No trades yet."
    bits = [f"{row['trades']} trade(s) on {row['buy_days']} buy day(s), {row['avg_pct']:+.2f}% per buy day {row['measured']}"]
    if row["rule"] == "patient_level":
        bits.append("judged in R by the weekly drift check (backtest +0.27R a trade, needs 20 trades)")
    if e.get("avg") is not None:
        bits.append(f"backtest {e['avg']:+.2f}%")
    if row.get("chance_this_bad_pct") is not None and row["status"] in ("weakening", "broken"):
        bits.append(f"a rule as good as its backtest would do this badly {row['chance_this_bad_pct']}% of the time")
    if row.get("years_to_prove"):
        bits.append(f"about {row['years_to_prove']:g} years of live trades to prove the edge")
    return "; ".join(bits) + "."


def compact(st):
    """A short version for the agents: rules with trades, plus any flag."""
    sb = st.get("scoreboard") or {}
    rows = [f"{r['name']}: {r['note']} Status: {r['status_text']}." for r in sb.get("rules", []) if r.get("trades")]
    if not rows:
        return None
    return {"rules_live_vs_backtest": rows, "summary": sb.get("line"),
            "how_to_use": "A rule flagged BEHIND its backtest may be broken or the market may have changed: say so and suggest a test. "
                          "Otherwise trust the rule over a handful of trades; small samples are mostly luck."}


def post_text(sb):
    rows = [r for r in sb.get("rules", []) if r.get("trades")]
    body = "; ".join(f"{r['name']} {r['buy_days']} buy day{'s' if r['buy_days'] != 1 else ''}, {r['avg_pct']:+.1f}% vs {r['expected_avg_pct']:+.1f}% expected: {r['status_text']}"
                     if r.get("expected_avg_pct") is not None else f"{r['name']} {r['buy_days']} buy day(s), {r['avg_pct']:+.1f}%: {r['status_text']}"
                     for r in rows)
    waiting = [r["name"] for r in sb.get("rules", []) if not r.get("trades")]
    return ("Rule scoreboard (each rule's live trades vs its backtest, after costs): " + (body + ". " if body else "no closed trades yet. ")
            + (f"No trades yet: {', '.join(waiting)}. " if waiting else "") + sb.get("line", ""))
