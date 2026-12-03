"""The money rule: spend only where it pays.

Faudel, Nov 29 2026: "Before anything new costs money, work out what it costs per month, what it would have caught in the
last 20-30 days and what those moves were worth, and how much extra profit it has to make to cover its cost on our account
size. Then keep track. For every paid source, search and agent, compare what it costs with what it brings in. Propose a
monthly research budget for me to approve. Inside that budget, you move money toward what pays and away from what doesn't.
Ask me before anything would take us over it."

How it works (all free, no AI):
- Every AI call is charged to its role (agents.py, spend.month_by_role) and every role belongs to one part of the spend:
  the trading team, news reading (News Scout, News Investigator), the radar (Radar Scout) and the web sweep.
- Each part has a monthly cap inside the approved total (config research_budget). When a part uses its cap, only that part
  pauses until the 1st; the others keep running. Nothing ever goes over the approved total, and nothing new is switched
  on without Faudel's OK (the caps only bind once he approves the budget; until then the older limits stand:
  budget_monthly_usd and the prepaid credit, budget_total_usd).
- What each part brings in is measured from scored calls (the same scoring the team already lives by), at a standard
  stake of 10% of the account: the trading team's and news readers' up/down calls, the material news calls the News
  Scout makes (checked 3 sessions later against the S&P), the catches of the searches the radar learned, and the web
  sweep's finds. It is "what following its calls with $100 would have made", an upper bound on what it is worth, never
  counted as real profit.
- Weekly (Saturday): cost against value for every part and role. A part with enough evidence (10+ scored calls) that
  brings in less than it costs gives up to 10% of the total to the parts that pay. Roles that cost more than they bring
  after 20+ calls are named for Faudel; switching an agent off is his call.
- Alerts: at 80% of the month's budget, and before anything would need more, Faudel gets a message. The bot never raises
  its own budget.
"""
import datetime as dt

DEFAULT_PARTS = {"news_reading": ["scout", "investigator"], "radar": ["radar"], "sweep": ["sweep"]}
PART_NAMES = {"team": "the trading team", "news_reading": "news reading", "radar": "the radar", "sweep": "the web sweep",
              "islands": "the AI islands"}


def part(role, cfg=None):
    if str(role).startswith("island"):  # the Galapagos' AI islands: their own $10 a month (Dec 2), never the team's money
        return "islands"
    parts = ((cfg or {}).get("research_budget") or {}).get("parts") or DEFAULT_PARTS
    for p, roles in parts.items():
        if role in roles:
            return p
    return "team"


def islands_usd(spend, month=None):
    """This month's AI-island spend: their own budget (config galapagos.ai_budget_usd), kept out of the team's totals."""
    month = month or str(dt.date.today())[:7]
    return round(sum(v[0] for r, v in ((spend.get("month_by_role") or {}).get(month) or {}).items() if str(r).startswith("island")), 4)


def month_spend(spend, cfg=None, month=None):
    """{part: {"usd", "calls", "searches", "roles": {role: usd}}} for one month (default: this month)."""
    month = month or str(dt.date.today())[:7]
    out = {}
    for role, (usd, n, srch) in ((spend.get("month_by_role") or {}).get(month) or {}).items():
        p = out.setdefault(part(role, cfg), {"usd": 0.0, "calls": 0, "searches": 0, "roles": {}})
        p["usd"] = round(p["usd"] + usd, 4)
        p["calls"] += n
        p["searches"] += srch
        p["roles"][role] = round(usd, 4)
    return out


def caps(cfg, state):
    """The live caps: the approved ones, as moved by the weekly rebalance (state ledger.caps)."""
    rb = cfg.get("research_budget") or {}
    if not rb.get("approved"):
        return None
    base = dict(rb.get("caps") or {})
    moved = ((state or {}).get("ledger") or {}).get("caps") or {}
    if ((state or {}).get("ledger") or {}).get("caps_for") == rb.get("monthly_usd"):
        base.update(moved)
    return base


def over_cap(cfg, spend, role, state=None):
    """A reason string when this role's part has used its monthly cap, else None."""
    c = caps(cfg, state)
    if not c:
        return None
    p = part(role, cfg)
    cap = c.get(p)
    if cap is None:
        return None
    used = (month_spend(spend, cfg).get(p) or {}).get("usd", 0.0)
    if used >= cap:
        return (f"{PART_NAMES.get(p, p).capitalize()} has used its ${cap:.2f} for this month (${used:.2f}); it waits for the 1st "
                "or your OK. The rest of the desk keeps running.")
    return None


def room(cfg, spend, p, state=None, month=None):
    """Dollars left in part p's cap this month (None when no caps are in force)."""
    c = caps(cfg, state)
    if not c or c.get(p) is None:
        return None
    return round(c[p] - (month_spend(spend, cfg, month).get(p) or {}).get("usd", 0.0), 4)


def allowance(cfg, state, p, base, big, today=None, est_cost=None):
    """How many look-ups part p may make today: `base` normally, up to `big` on a busy day, paid for only from what its
    monthly cap can spare after keeping one look-up a day in reserve for the rest of the month. No caps in force: base."""
    today = today or dt.date.today()
    spend = (state or {}).get("spend") or {}
    left = room(cfg, spend, p, state, str(today)[:7])
    if left is None or big <= base:
        return base
    if est_cost is None:  # this month's real average cost per call, or 4 cents before there is one
        usd, n = 0.0, 0
        for role, (u, k, _s) in ((spend.get("month_by_role") or {}).get(str(today)[:7]) or {}).items():
            if part(role, cfg) == p:
                usd, n = usd + u, n + k
        est_cost = usd / n if n >= 3 else 0.04
    last = (today.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)
    days_left = sum(1 for i in range((last - today).days + 1) if (today + dt.timedelta(days=i)).weekday() < 5)
    spare = left - est_cost * max(0, days_left - 1)  # keep one look-up a day for the other trading days
    extra = int(spare // est_cost) if est_cost > 0 and spare > 0 else 0
    return max(0, min(big, base + max(0, extra)))


def _stake(state, cfg):
    rb = cfg.get("research_budget") or {}
    eq = ((state.get("brakes") or {}).get("equity") or (state.get("equity_intraday") or [[0, 1000]])[-1][1] or 1000)
    return float(rb.get("stake_usd") or round(eq * rb.get("stake_pct", 10) / 100, 2))


def value(state, cfg, days=30, today=None):
    """What each part's scored calls would have made at the standard stake over the last `days`."""
    today = today or dt.date.today()
    cut = str(today - dt.timedelta(days=days))
    stake = _stake(state, cfg)
    out = {}

    def add(p, role, pct):
        v = out.setdefault(p, {"n": 0, "right": 0, "usd": 0.0, "roles": {}})
        v["n"] += 1
        v["right"] += pct > 0
        v["usd"] = round(v["usd"] + pct / 100 * stake, 2)
        r = v["roles"].setdefault(role, {"n": 0, "usd": 0.0})
        r["n"] += 1
        r["usd"] = round(r["usd"] + pct / 100 * stake, 2)
    import grading
    bets = {}
    for c in state.get("calls", []):  # agents' up/down calls, scored when their days are up
        if c.get("result") is None or c.get("date", "") < cut or c.get("move_pct") is None or c.get("bench"):
            continue  # bench (shadow) calls are paper: they never count as a part's value
        if grading.is_lean(c):
            continue  # 55% or less: a lean, not a forecast, so it carries no stake (Dec 2 audit)
        mv = c.get("excess_pct") if c.get("excess_pct") is not None else c["move_pct"]  # vs the S&P when we have it
        b = bets.setdefault(grading.bet_key(c), [part(c["role"], cfg), c["role"], []])
        b[2].append(mv if c["direction"] == "up" else -mv)
    for p_, role, mvs in bets.values():  # one stake per bet: an agent's calls on the same day, group and direction
        add(p_, role, sum(mvs) / len(mvs))
    for c in ((state.get("news_radar") or {}).get("calls") or []):  # material news calls, checked 3 sessions later vs the S&P
        if c.get("result") is None:
            continue
        when = dt.datetime.fromtimestamp(float(c.get("ts") or 0)).date()
        if str(when) < cut:
            continue
        src = str(c.get("source", ""))
        p, role = (("radar", "learned searches") if src.startswith("learned: ") else
                   ("sweep", "web sweep") if src.startswith("Web sweep") else ("news_reading", "news calls"))
        add(p, role, c["result"] if c["direction"] == "up" else -c["result"])
    return out, stake


def report(state, cfg, today=None):
    """Cost against value, per part and per role, this month and over the last 30 days."""
    today = today or dt.date.today()
    rb = cfg.get("research_budget") or {}
    spend = state.get("spend") or {}
    ms = month_spend(spend, cfg)
    prev = month_spend(spend, cfg, (today.replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m"))
    val, stake = value(state, cfg, 30, today)
    live = caps(cfg, state)
    parts = {}
    for p in sorted(set(ms) | set(val) | set((rb.get("caps") or {}))):
        cost30 = (ms.get(p) or {}).get("usd", 0.0) + ((prev.get(p) or {}).get("usd", 0.0) * max(0, 30 - today.day) / 30)
        v = val.get(p) or {"n": 0, "right": 0, "usd": 0.0, "roles": {}}
        verdict = ("too early to judge" if v["n"] < rb.get("min_evidence", 10) else
                   "pays" if v["usd"] >= cost30 else "costs more than it brings in")
        parts[p] = {"name": PART_NAMES.get(p, p), "month_usd": round((ms.get(p) or {}).get("usd", 0.0), 2), "cost_30d_usd": round(cost30, 2),
                    "calls_this_month": (ms.get(p) or {}).get("calls", 0), "searches_this_month": (ms.get(p) or {}).get("searches", 0),
                    "scored": v["n"], "right": v["right"], "value_30d_usd": v["usd"], "verdict": verdict,
                    "cap": (live or {}).get(p), "proposed_cap": (rb.get("caps") or {}).get(p)}
    roles = {}
    for p, d in ms.items():
        for role, usd in d["roles"].items():
            rv = ((val.get(p) or {}).get("roles") or {}).get(role) or {"n": 0, "usd": 0.0}
            roles[role] = {"part": p, "month_usd": round(usd, 3), "scored_30d": rv["n"], "value_30d_usd": rv["usd"],
                           "flag": rv["n"] >= 20 and rv["usd"] < usd}
    total = sum(d["usd"] for p, d in ms.items() if p != "islands")
    eq = _stake(state, cfg) * 100 / (rb.get("stake_pct", 10) or 10)
    return {"month": str(today)[:7], "spent_usd": round(total, 2), "approved": bool(rb.get("approved")),
            "budget_usd": rb.get("monthly_usd") if rb.get("approved") else cfg.get("budget_monthly_usd"),
            "proposed_usd": rb.get("monthly_usd"), "credit_left_usd": round((cfg.get("budget_total_usd") or 0) - spend.get("total_usd", 0), 2),
            "stake_usd": stake, "hurdle_pct_of_account": round(total / eq * 100, 2) if eq else None,
            "parts": parts, "roles_costing_more_than_they_bring": sorted(r for r, x in roles.items() if x["flag"]), "roles": roles,
            "islands": {"spent_usd": round((ms.get("islands") or {}).get("usd", 0.0), 2),
                        "budget_usd": (cfg.get("galapagos") or {}).get("ai_budget_usd")}}


def breakeven(cost_month, equity, avg_move_pct=6.0, stake_pct=10):
    """What a new paid thing must earn: the monthly return it costs the account, and how many right calls on a typical
    big move (at the standard stake) pay for it."""
    stake = equity * stake_pct / 100
    per_catch = stake * avg_move_pct / 100
    return {"monthly_cost_usd": cost_month, "return_needed_pct_per_month": round(cost_month / equity * 100, 2),
            "per_year_pct": round(cost_month * 12 / equity * 100, 1), "right_calls_needed_per_month": round(cost_month / per_catch, 1) if per_catch else None,
            "assumes": f"${stake:.0f} stake (10% of the account), {avg_move_pct:.0f}% move caught per right call"}


def rebalance(state, cfg, today=None):
    """Weekly: move up to max_shift_pct of the total from parts that cost more than they bring (with evidence) to parts that
    pay, inside floors and ceilings. Returns plain lines describing the moves ([] if nothing changed or not approved)."""
    rb = cfg.get("research_budget") or {}
    live = caps(cfg, state)
    if not live:
        return []
    rep = report(state, cfg, today)
    total = float(rb.get("monthly_usd") or sum(live.values()))
    step = total * rb.get("max_shift_pct", 10) / 100
    floors, ceil = rb.get("floors") or {}, rb.get("ceilings") or {}
    losers = [p for p, d in rep["parts"].items() if p in live and d["verdict"] == "costs more than it brings in"]
    winners = [p for p, d in rep["parts"].items() if p in live and d["verdict"] == "pays"]
    lines = []
    if not losers or not winners:
        return lines
    freed = 0.0
    for p in losers:
        cut = min(step / len(losers), max(0.0, live[p] - floors.get(p, 0.0)))
        if cut > 0.005:
            live[p] = round(live[p] - cut, 2); freed += cut
            lines.append(f"{PART_NAMES.get(p, p)}: cap down ${cut:.2f} to ${live[p]:.2f} (brought in ${rep['parts'][p]['value_30d_usd']:.2f} "
                         f"on {rep['parts'][p]['scored']} scored calls for ${rep['parts'][p]['cost_30d_usd']:.2f})")
    for p in winners:
        give = min(freed / len(winners), max(0.0, ceil.get(p, total) - live[p]))
        if give > 0.005:
            live[p] = round(live[p] + give, 2)
            lines.append(f"{PART_NAMES.get(p, p)}: cap up ${give:.2f} to ${live[p]:.2f} (brought in ${rep['parts'][p]['value_30d_usd']:.2f} "
                         f"for ${rep['parts'][p]['cost_30d_usd']:.2f})")
    led = state.setdefault("ledger", {})
    led["caps"], led["caps_for"], led["moved_at"] = live, rb.get("monthly_usd"), str(today or dt.date.today())
    return lines


def alerts(state, cfg, notify):
    """Tell Faudel at 80% of the month's budget and of the prepaid credit; never raise anything ourselves."""
    rb = cfg.get("research_budget") or {}
    sp = state.get("spend") or {}
    led = state.setdefault("ledger", {})
    month = str(dt.date.today())[:7]
    budget = rb.get("monthly_usd") if rb.get("approved") else cfg.get("budget_monthly_usd")
    used = (sp.get("month_usd", 0.0) - islands_usd(sp, month)) if sp.get("month") == month else 0.0
    pct = rb.get("alert_pct", 80)
    if budget and used >= budget * pct / 100 and led.get("alert_month") != month:
        led["alert_month"] = month
        notify("AI budget at {:.0f}%".format(used / budget * 100),
               f"${used:.2f} of this month's ${budget:.2f} AI budget is used. Nothing goes over it: when it's used up the agents "
               "pause until the 1st (rules and stops keep running) unless you approve more.")
    credit = cfg.get("budget_total_usd")
    tot = sp.get("total_usd", 0.0)
    if credit and tot >= credit * pct / 100 and led.get("alert_credit") != credit:
        led["alert_credit"] = credit
        notify("Prepaid AI credit at {:.0f}%".format(tot / credit * 100),
               f"${tot:.2f} of the ${credit:.2f} prepaid credit is used, about ${max(0.0, credit - tot):.2f} left. This is the alert "
               "you asked for (Dec 2): add credit in the Claude Console, then tell me in chat how much you added so I raise the "
               "bot's credit limit (budget_total_usd). When it runs out the agents stop and the rules keep trading.")


def weekly_post(rep):
    """Plain lines for the Saturday post."""
    lines = [f"AI spend {rep['month']}: ${rep['spent_usd']:.2f} of ${rep['budget_usd'] or 0:.2f}"
             + (" (your approved budget)." if rep["approved"] else " (current limit; the proposed budget is waiting for your OK).")
             + f" That's {rep['hurdle_pct_of_account']}% of the account so far this month: the bar our trading has to clear to pay for it."]
    for p, d in rep["parts"].items():
        if not (d["month_usd"] or d["scored"]):
            continue
        lines.append(f"{d['name'].capitalize()}: cost ${d['cost_30d_usd']:.2f} over 30 days; its {d['scored']} scored calls "
                     f"({d['right']} right) would have made ${d['value_30d_usd']:+.2f} at ${rep['stake_usd']:.0f} a call: {d['verdict']}.")
    if rep["roles_costing_more_than_they_bring"]:
        lines.append("Costing more than they bring after 20+ scored calls: " + ", ".join(rep["roles_costing_more_than_they_bring"])
                     + ". Switching an agent off is your call.")
    return lines
