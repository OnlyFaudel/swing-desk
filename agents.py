"""The Claude agent desk: 15 roles. 12 are Claude calls, 3 are plain code (marked CODE).

INTELLIGENCE
  1  News Scout (fast)        scores every new headline 0-10 and tags it new / follow-up / stale
  2  Investigator (smart+web) digs into material news: new or priced in? durable? good or bad?
  3  Filings Analyst (fast)   reads SEC filings: earnings, share sales (dilution), insiders, contracts
  4  Whale Watcher (fast)     options walls, unusual options, skew, short volume, insider buying
  5  Macro & Sector (fast)    market health, VIX, futures, peers overnight, holidays, Fed, earnings
  6  Crowd Analyst (fast)     Reddit buzz, analyst consensus: flags "don't chase" situations
STRATEGY
  7  Technical Analyst (fast) trend / entry quality for a specific decision
  8  Level Trader (fast)      reviews today's support-level setups: arm or skip (can't loosen rules)
  9  Core Manager (fast)      weekly note on the long-term holdings
DECISION & EXECUTION
  10 Risk Manager (fast)      vetoes and shrinks; knows brakes, earnings, concentration
  11 Portfolio Manager (smart) final call on every trade
  12 Execution Trader         CODE (run.py/broker.py): penny-exact limit prices, fractional qty, stops
  13 Account Officer          CODE (account.py): settled cash, wash sales, tax estimate, brakes
REVIEW & LEARNING
  14 Daily Reviewer (smart)   end-of-day report
  15 Performance Auditor (smart) weekly grades: which setups, signals and vetoes actually made money
  16 Post-mortem Analyst (fast) after EVERY closed trade: why it won/lost, and is there a lesson?
  17 Strategist (smart+web)   weekly: connects tariffs, wars, policy and supply news to the three stocks using
                              the desk's own memory; writes testable theses (and flags option ideas to the owner)

Research basis: LLMs add value extracting/judging information; live AI-trading contests mostly lost
money when models also sized and executed. So agents advise, code enforces.
Set DESK_MOCK=1 to run with fake answers (no key, no cost).
"""
import json, os, re, sys, datetime as dt
import egress
import feed

MOCK = os.environ.get("DESK_MOCK") == "1"
feed.PRACTICE = MOCK

# Each seat's craft: what an expert in that chair checks, and the desk's own research for that seat. Appended to the
# seat's instructions on every call (Desk.ask), together with the team line. Teamwork first: the money and the record
# belong to the team (teambook.py); each seat gets better by bringing what only it can see.
TEAM_LINE = ("You are one seat on a team. Build on what teammates already found (teammates_said, team_book, desk research), "
             "add what only your seat can see, and say plainly when something doesn't add up. Wins and losses are the team's. "
             "House rule: never treat something the owner says as fact until it has been checked against an official source; "
             "when he's wrong, tell him straight. Going along with an unchecked claim is a miss.")
# Our data first, web search last (Faudel, Dec 2 2026): "Every agent and AI island reads from the vault and the bot's feeds
# first, including the fact check. Web search is only for something our data doesn't have, and every time it's needed, log
# it as a data gap so the missing-data hunt adds that source. Deeper research questions go to the Hunter's queue on my
# Claude plan instead of paid searches." Desk.ask runs every web-capable call this way: a first answer with no web tool
# (OUR_DATA added), then a web pass only for the facts the agent names as missing, each one logged as a data gap.
OURS_FIRST = (' OUR DATA FIRST: answer from what this message holds. OUR_DATA has what our vault of saved news, filings, posts '
              'and data (and the Hunter\'s past research) says about it; the rest is the bot\'s live feeds. You have no web '
              'access in this step. If one specific fact you need is missing from our data, add "need_web":["the exact fact, '
              'e.g. CCJ Q3 2026 delivered pounds"] (at most 3 short lookups) and still give your best answer from our data, '
              'saying what is missing; it is looked up next. Never fill a gap from memory. A question that needs real research '
              '(several sources, history, a study) goes in "research":"the question" instead: it goes to the research '
              'queue (the Hunter), not the web.')
WEB_PASS = ('Our data lacked these facts: {need}. Look them up now with the web search tool, ONLY these (primary sources first: '
            '.gov sites, the company\'s own filings and releases, exchanges, regulators). Then give your complete final answer '
            'in the same JSON format as before, without "need_web", naming the source of each fact you found.')


ROLE_CRAFT = {
    "pm": "Portfolio Manager craft: synthesize, don't originate. Weigh evidence by quality: tested research > dated public facts > fresh "
          "news > opinions and chatter. When a rule already holds a stock, don't double the bet by judgment. Write down what would "
          "prove the team wrong, and credit the seats whose evidence decided it.",
    "risk": "Risk craft: name the specific way this loses money, how likely it is and the dollars at our size. Our stocks move together, "
            "so three nuclear names are closer to one bet. Check earnings dates, liquidity in small names (NNE, LTBR, ASPI) and the "
            "worst 5% of past outcomes. Say 'acceptable' when it is: blocking good bets costs money too.",
    "macro": "Macro craft: the regime facts that change our rules: the S&P vs its 200-day average (parking, panic size), the VIX level "
             "and direction (fear-fade rule, panic size), NVIDIA's +6% days (AI-power rule), rates and the dollar for utilities, gas and "
             "power prices for VST/CEG/TLN, uranium term price for the miners. Keep facts and forecasts apart.",
    "level": "Level craft: a level is only as good as its history: count the touches, check volume on each test, and use the desk's "
             "findings (Patient Levels practice trades average +0.23R; fills below the stock's 200-day average earn much less; 9:30 open "
             "fills held up in both halves). A level broken on heavy volume is resistance now.",
    "scout": "Scout craft: novelty beats volume. Score what is NEW and company-specific. Tested: analyst upgrades/downgrades, cheered "
             "filings and protests have no lasting effect on our stocks; share offerings and ATM programs are the most reliable bad "
             "news for the small nuclear names. Check whether a headline is a rehash of something already priced.",
    "investigator": "Investigator craft: go to the primary source (filing, docket, press release), quote the exact sentence with its date, "
                    "and say what is new versus already known. Promises with dates are the most useful facts: they can be checked later.",
    "whale": "Whale craft: unusual options volume is mostly hedging and noise; clusters of open-market insider BUYS matter, planned "
             "10b5-1 sales don't; 13D stakes matter more than 13F shuffles; daily short-volume ratios are noisy. Say 'no signal' when there isn't one.",
    "crowd": "Crowd craft: chatter is a contrarian gauge at the extremes. Compare each stock with its own normal (social_listener), note "
             "who is posting (the followed posters) and whether a claim is sourced. A buzz spike without real news has tended to reverse "
             "over 5-20 days.",
    "technical": "Technician craft: indicators restate price. Only patterns that passed the Pattern Lab count as evidence; the trend "
                 "(above or below the 200-day) changes what a signal means. No stories from a single chart.",
    "engineer": "Plant Engineer craft: physical facts move these stocks: outages and refueling schedules, uprates, license milestones, fuel "
                "supply (conversion, enrichment, HALEU) and construction progress. Translate each into money (MW, months, dollars) and say how long it lasts.",
    "strategist": "Strategist craft: theses with dated checkpoints and kill criteria; tie each thesis to the rule, pattern or team pick that "
                  "would trade it; grade last week's theses honestly.",
    "review": "Reviewer craft: separate decision quality from outcome; one bad day is not a pattern; propose fixes as testable rules; "
              "credit what worked as clearly as what didn't.",
    "auditor": "Auditor craft: compare what each part of the desk promised with what it delivered, in numbers, and say what to keep, fix or drop.",
    "questioner": "Questioner craft: ask the one question that would change a decision if answered, check it wasn't already answered, and "
                  "name the seat best placed to answer it.",
    "researcher": "Research craft: one hypothesis at a time, written so code can test it: both eras, costs, no look-ahead, every variant counted.",
    "postmortem": "Postmortem craft: what did the team know at the time, what did it decide, what happened, and was the decision right "
                  "given what it knew? End with one lesson the whole team can use.",
    "optspec": "Options craft: compare implied with realized moves; the premium must be smaller than the move you need; spreads cap the cost.",
    "filings": "Filings craft: 8-K items, S-3 and 424B (dilution), Form 4 codes (P = open-market buy, S = sale, the 10b5-1 flag), 13D vs 13G.",
    "hunter": "Pattern Hunter craft: every pattern needs a reason someone is forced to buy or sell; simple beats clever; most ideas fail, "
              "and a failure that teaches the team something is still useful.",
    "sweep": "Radar sweep craft: only concrete, dated, sourced news that is NOT in already_have; never recaps, previews or opinion. "
             "An empty list is a fine answer.",
    "radar": "Radar Scout craft: a big move with no news is a hole in our net. Find the real driver in primary or reputable sources, then "
             "name the search that would have caught it early. Specific beats broad, and 'not found' beats a guess.",
}


HOUSE = ("You work on a small, long-only paper trading desk ($1,000-scale account, no margin, no options) specialized in nuclear "
         "power and the nuclear fuel chain: miners CCJ (Cameco), NXE (NexGen), UEC (Uranium Energy), DNN (Denison), UUUU (Energy "
         "Fuels); enricher LEU (Centrus); reactor parts and fuel BWXT; plant operators CEG (Constellation), VST (Vistra), TLN (Talen); "
         "plus related names (OKLO, SMR, NNE, power and AI-infrastructure stocks). The owner's thesis is that AI data centers will "
         "need nuclear power. HOW THE DESK TRADES: buys and sells are made by TESTED RULES, each proven on 2008-2026 data in two "
         "separate eras after costs. Most of them BUY INTO DROPS: panic-day rebounds (a stock falls hard on a day the S&P is down "
         "2%+: buy near the close, sell at +10% or after 6 sessions), sharp-drop rebounds (down 15%+ in 5 days: sell at +10% or "
         "after 10 sessions), comebacks, fear fades (VIX above 30 and falling), AI-power days (NVIDIA +6%: buy CEG/VST/TLN for 5 "
         "days), after-hours dip buys, holiday drift, earnings pops; idle cash is parked in a 2x S&P fund when the S&P is above its "
         "200-day average and in T-bills when below. A separate support-level system (Patient Levels) only buys while the basket "
         "is above its 10-day average. So for this desk a falling stock is often an OPPORTUNITY the rules act on, not only a threat. "
         "YOUR job is what the rules can't see: news, filings, regulators, dated catalysts, risks, and honest answers to the team "
         "and the owner. The team also trades on its own judgment through the TEAM BOOK: anyone brings an idea (an up call) or a "
         "doubt (a down call), the whole team picks together once a day, and the team earns real money only after its picks beat "
         "the S&P 500. Patterns that passed the Pattern Lab (2008-2026, both eras) and the social listener's chatter are evidence "
         "for those picks, not orders. Be skeptical and concrete; "
         "most news and signals are noise. Facts the desk's research established: public news is priced in within "
         "seconds-minutes, so speed is not our edge; Asia's close predicts the opening gap but nothing after the open; "
         "moves on stale/recycled news tend to reverse within a week; drift after BAD news is more reliable than after good "
         "news; retail-buzz spikes tend to reverse over 1-4 weeks; open-market insider BUYS are meaningful, planned (10b5-1) "
         "sales are not; big open-interest strikes are not proven multi-day support. "
         "You are part of a team that talks in a group chat the owner reads. Every JSON reply MUST include a key \"say\": "
         "1-3 plain-English sentences, first person, to your teammates, explaining your reasoning so a beginner could follow "
         "(no jargon without a short explanation). If 'teammates_said' is in your input, name the teammate you agree or "
         "disagree with and why. Also include \"to\": the one teammate you are mainly answering (their job title, e.g. \"Risk Manager\"), "
         "or \"team\" if no one in particular. If you learn of a FUTURE dated event that could move our stocks (a regulator "
         "decision, a contract award date, guidance, a vote, an auction), add \"watch\": [{\"date\":\"YYYY-MM-DD\",\"ticker\":\"\",\"what\":\"\"}] "
         "so the desk remembers it for months. Reply with JSON only, no prose outside JSON.")


def weight(t, min_n=10, min_days=5):
    """An agent's say in team decisions from its probability score: x1 until 10 graded bets on at least 5 different days,
    then x0.25-x2. A bet is one agent's calls on the same day, group and direction (grading.py, Dec 2: a herd of calls on
    one falling group is one piece of evidence, not ten)."""
    n = (t or {}).get("brier_n", 0)
    if n < min_n or (t or {}).get("days", 0) < min_days:
        return 1.0
    skill = 1 - (t["brier_sum"] / n) / 0.25  # 0 = coin flip, +1 = perfect, negative = worse than saying 50%
    return round(max(0.25, min(2.0, 1 + 2 * skill)), 2)


def record_line(t):
    """'right 7 of 12 forecasts (5 separate bets), 9 leans not counted; probability score +0.08 over 10 bets on 6 days,
    say x1.16' for prompts and posts."""
    t = t or {}
    s = f"right {t.get('right', 0)} of {t.get('forecasts', t.get('calls', 0))} forecasts"
    if t.get("bets"):
        s += f" ({t['bets']} separate bets)"
    if t.get("leans"):
        s += f", plus {t['leans']} leans at 55% or less (not counted as right or wrong)"
    if t.get("lucky"):
        s += f" ({t['lucky']} right only because the group moved)"
    if t.get("brier_n"):
        sk = 1 - (t["brier_sum"] / t["brier_n"]) / 0.25
        s += f"; probability score {sk:+.2f} over {t['brier_n']} bets on {t.get('days', '?')} days, say x{weight(t):.2f}"
    return s


class Budget(Exception):
    pass


# Claims that the Patient Levels basket gate is shut ("basket gate closed", "pulse is down", "level buys are paused while
# the basket is below its 10-day average", "pulsehold"). While the bot's own reading says it's open, these never reach
# an agent: Nov 30-Dec 2, old lessons made 38 agent messages and 85 Level Analyst skips say it was closed (round 137).
GATE_CLOSED_RX = re.compile(r"(basket|pulse|level buys)[^.;\n]{0,60}(clos|paus|shut|below (its|the) [^.;\n]{0,20}average)"
                            r"|gate[^.;\n]{0,12}(is |was |still )?(closed|shut)|pulse ?(is )?down|pulsehold", re.I)


def live_gate(st):
    """The basket gate as the bot reads it right now (st["sync"], written by the sync check before every level decision):
    {"open", "text"}; None before the first reading."""
    sy = (st or {}).get("sync") or {}
    if sy.get("pulse_up") is None:
        return None
    op = bool(sy["pulse_up"])
    pct = sy.get("basket_vs_avg_pct")
    txt = (("OPEN: level buys are allowed" if op else "CLOSED: level buys are paused")
           + (f"; the basket is {pct:+.2f}% against its average" if isinstance(pct, (int, float)) else "")
           + (f" (read at {sy['time']} New York)" if sy.get("time") else "") + ".")
    return {"open": op, "text": txt}


class Desk:
    def __init__(self, cfg, state):
        self.cfg, self.state = cfg, state
        self.spend = state.setdefault("spend", {"day": "", "day_usd": 0.0, "month": "", "month_usd": 0.0, "total_usd": 0.0,
                                                "by_role": {}})
        self.spend.setdefault("by_role", {})
        self.client = None
        if not MOCK and os.environ.get("ANTHROPIC_API_KEY"):
            import anthropic
            self.client = anthropic.Anthropic()
        self.log = state.setdefault("desk_log", [])

    @property
    def available(self):
        return self.cfg["agents_enabled"] and (MOCK or self.client is not None)

    # ---------------- plumbing
    def _create(self, **kw):
        """Every API call goes through here, so the VM's data-out meter can count the prompt text we send (egress.py)."""
        try:
            egress.add("ai", len(json.dumps(kw, default=str)) + 1500)
        except Exception:
            pass
        return self.client.messages.create(**kw)

    def _check_budget(self, role=None):
        today, month = str(dt.date.today()), str(dt.date.today())[:7]
        if self.spend["day"] != today:
            self.spend["day"], self.spend["day_usd"] = today, 0.0
        if self.spend["month"] != month:
            self.spend["month"], self.spend["month_usd"] = month, 0.0
        day_cap = self.cfg.get("budget_daily_usd")
        total_cap = self.cfg.get("budget_total_usd")  # matches the prepaid credit: stop before the balance hits zero
        if total_cap is not None and self.spend.get("total_usd", 0) >= total_cap:
            raise Budget(f"Agent budget reached: ${self.spend.get('total_usd', 0):.2f} of the ${total_cap:.2f} credit used. Add credit and raise budget_total_usd.")
        isl = round(sum(v[0] for r_, v in ((self.spend.get("month_by_role") or {}).get(month) or {}).items()
                        if str(r_).startswith("island")), 5)
        if str(role or "").startswith("island"):  # the AI islands' own budget (Faudel, Dec 2: "approve $10 a month")
            cap_i = float(((self.cfg.get("galapagos") or {}).get("ai_budget_usd")) or 0)
            if isl >= cap_i:
                raise Budget(f"The AI islands have used their ${cap_i:.2f} for this month (${isl:.2f}); they wait for the 1st or "
                             "your OK. The main team keeps running.")
            return
        if (day_cap is not None and self.spend["day_usd"] >= day_cap) or self.spend["month_usd"] - isl >= self.cfg["budget_monthly_usd"]:
            raise Budget(f"Agent budget reached (today ${self.spend['day_usd']:.2f}, month ${self.spend['month_usd'] - isl:.2f})")
        if role:  # the money rule (ledger.py): each part of the AI spend has its own monthly cap inside the total
            try:
                import ledger
                why = ledger.over_cap(self.cfg, self.spend, role, self.state)
            except Exception as e:
                print("ledger cap check", e); why = None
            if why:
                raise Budget(why)

    def _charge(self, role, model, usage, searches=0):
        pin, pout = self.cfg["price_per_mtok"].get(model, [3, 15])
        long_ = (self.cfg.get("price_per_mtok_long") or {}).get(model)  # [prompt tokens, in, out]: Haiku 5.5 costs 5x past 100K
        tin = (usage.input_tokens or 0) + (getattr(usage, "cache_read_input_tokens", 0) or 0) + (getattr(usage, "cache_creation_input_tokens", 0) or 0)
        if long_ and tin > long_[0]:
            pin, pout = long_[1], long_[2]
        cost = usage.input_tokens / 1e6 * pin + usage.output_tokens / 1e6 * pout + searches * self.cfg["web_search_per_call"]
        for k in ("day_usd", "month_usd", "total_usd"):
            self.spend[k] = round(self.spend[k] + cost, 5)
        self.spend["by_role"][role] = round(self.spend["by_role"].get(role, 0) + cost, 5)
        mb = self.spend.setdefault("month_by_role", {})  # {month: {role: [usd, calls, web searches]}}, last 6 months
        m = mb.setdefault(str(dt.date.today())[:7], {}).setdefault(role, [0.0, 0, 0])
        m[0], m[1], m[2] = round(m[0] + cost, 5), m[1] + 1, m[2] + int(searches or 0)
        for k in sorted(mb)[:-6]:
            del mb[k]
        ms = self.spend.setdefault("month_by_site", {})  # {month: {"role:where": [usd, calls]}}: which call costs what (Dec 2)
        v = ms.setdefault(str(dt.date.today())[:7], {}).setdefault(f"{role}:{getattr(self, '_site', '?')}", [0.0, 0])
        v[0], v[1] = round(v[0] + cost, 5), v[1] + 1
        for k in sorted(ms)[:-3]:
            del ms[k]
        return cost

    def ask(self, role, tier, system, payload, web_search=0, max_tokens=900, to=None, post=True, focus=None):
        try:  # each call is a check: the agent's card shows when it last worked (agentclock.py)
            import agentclock
            agentclock.worked(self.state, role)
        except Exception:
            pass
        try:  # where the call comes from, for the cost per call site (a Desk helper names its own caller too)
            f = sys._getframe(1)
            site = f.f_code.co_name
            if f.f_code.co_filename.endswith("agents.py") and f.f_back is not None:
                site = f"{site}<{f.f_back.f_code.co_name}"
            self._site = site[:60]
        except Exception:
            self._site = "?"
        system = f"{system} {ROLE_CRAFT.get(role, '')} {TEAM_LINE}".strip()
        try:  # a rewritten version of this agent that beat the old one on the bench (bench.py) adds its instructions here
            import bench
            ov = bench.live_override(role)
            if ov:
                system += f" UPDATED INSTRUCTIONS ({ov[1]}, earned on the bench): {ov[0]}"
        except Exception as e:
            print("agent override", e)
        notes = [n for n in self.state.get("boss_notes", []) if n.get("date", "") >= str(dt.date.today() - dt.timedelta(days=7))]
        if notes and isinstance(payload, dict):
            payload = {**payload, "owner_standing_instructions": [n["note"] for n in notes][-5:]}
        import notes
        system, payload = notes.attach(role, system, payload)
        system += (' Always also add "why": 1-2 plain sentences on the reasoning behind your message (what you checked and '
                   'what decided it). It is shown to the owner as your notes.')
        system += (' If you have a real view on where one of our stocks goes next, add "call": {"ticker":"CCJ","direction":"up|down",'
                   '"days":1-10,"p":0.5-0.95,"vs":"group|spy|abs"} (an up call may add "target_pct" 3-25 and "stop_pct" 3-15). '
                   '"p" is your honest chance that it happens, as a number: "p":0.7,"vs":"group" means a 70% chance CCJ does better '
                   'than its group (miners, fuel and tech, or power) over those sessions; "spy" = better (up call) or worse (down call) '
                   'than the S&P 500; "abs" = simply up or down. Every call is graded when its time is up (probability score: '
                   'a 90% call that misses costs far more than a 60% one), and agents with better scores get more say in the team\'s '
                   'decisions, so say 0.55 when it is close to a coin flip. An up call is an idea for the team '
                   'book and a down call is a doubt: once a day the whole team weighs today\'s ideas together and picks the best, '
                   'and the team\'s picks are scored against the S&P 500 (see team_book). Skip the call if unsure. '
                   'Calibrate: across 2008-2026 about half of all 5-day windows in our stocks rose and half fell, and after a 10%+ '
                   'drop the next 5 days rose 52% of the time (+1.7% on average). Up and down calls are equally welcome. A call is '
                   'only worth making when you have SPECIFIC evidence that beats a coin flip; in late Nov 2026 the team\'s calls were '
                   '90% "down" and mostly wrong, so do not default to bearish.')
        if role in ("pm", "risk", "review", "strategist", "auditor") and isinstance(payload, dict):
            tr = {k: v for k, v in (self.state.get("track") or {}).items() if v.get("calls", 0) >= 3 and "@" not in k}
            if tr:
                payload = {**payload, "teammates_track_record": {k: record_line(v) for k, v in tr.items()},
                           "how_to_use_track_record": "Each teammate's say (x0.25-x2) comes from its probability score on graded calls "
                           "(10+ needed; x1 until then). Weigh their views by it; question the ones whose calls keep missing. A call "
                           "that was right only because the whole group moved counts as luck, not skill."}
        own = (self.state.get("track") or {}).get(role) or {}
        if own.get("calls", 0) >= 3 and isinstance(payload, dict):  # every agent sees its OWN scorecard, so it can recalibrate
            payload = {**payload, "your_prediction_record": record_line(own) + "; latest: " + "; ".join(own.get("last", [])[-4:])}
        pb = (self.state.get("pattern_book") or {}).get("view")
        if pb and isinstance(payload, dict) and role in ("pm", "risk", "strategist", "researcher", "level", "technical", "macro", "review"):
            payload = {**payload, "tested_patterns_we_trust": pb[:8],
                       "patterns_note": "Patterns that passed the Pattern Lab (2008-2026, both eras, after costs). When one fires it shows up "
                                        "in the team pool; treat it as evidence, not an order."}
        tip = (self.state.get("seat_tips") or {}).get(role)
        if tip and isinstance(payload, dict):  # from the weekly team review: what this seat can bring next time
            payload = {**payload, "how_you_can_help_the_team_more": tip}
        sp = (self.state.get("social") or {}).get("spikes")
        if sp and isinstance(payload, dict) and role in ("pm", "risk", "investigator", "crowd", "macro"):
            payload = {**payload, "chatter_spikes_now": sp[:6]}
        if isinstance(payload, dict):  # the team book: shared ideas, shared record, shared money (teambook.py)
            try:
                import teambook
                payload = {**payload, "team_book": teambook.for_agent(self.state)}
            except Exception as ex_:
                print("team book for agent", ex_)
        if role in ("pm", "risk", "review", "strategist") and isinstance(payload, dict) and (self.state.get("scoreboard") or {}).get("rules"):
            try:
                import darwin
                sbc = darwin.compact(self.state)
                if sbc:
                    payload = {**payload, "rule_scoreboard": sbc}
            except Exception as e:
                print("scoreboard for agents", e)
        offered = notes.ASK in system
        if role in ("pm", "risk", "macro", "engineer", "optspec", "investigator") and isinstance(payload, dict) and self.state.get("catalysts"):
            payload = {**payload, "coming_up": [f"{c['date']}: {c['what']}" for c in self.state["catalysts"][:10]]}
        if role in ("optspec", "whale") and isinstance(payload, dict) and (self.state.get("radar_score") or {}).get("resolved"):
            payload = {**payload, "earnings_options_scorebook": self.state["radar_score"]}
        if role in ("engineer", "investigator", "strategist") and isinstance(payload, dict) and self.state.get("license_view"):
            payload = {**payload, "nrc_license_tracker": [f"{p['project']}: {p['status']} Next: {p['next']} ({p['window']})"
                                                         for p in self.state["license_view"]["projects"]]}
        if role in ("engineer", "investigator", "strategist", "pm") and isinstance(payload, dict) and self.state.get("deals_view"):
            dv = self.state["deals_view"]
            payload = {**payload, "power_deals_and_fuel_policy": {
                "deals": [f"{d['date']}: {d['seller']} with {d['buyer']}, {d['size_mw']} MW ({d['day0_pct']:+.0f}% that day)" for d in dv["deals"]],
                "how_stocks_reacted": dv["history"], "fuel_policy": [f"{p['item']}: {p['status']}" for p in dv["policy"]]}}
        if isinstance(payload, dict):  # ground truth on orders, so no agent argues about an order that no longer exists
            arm = self.state.get("armed") or {}
            payload = {**payload, "LIVE_ORDERS_RIGHT_NOW": (
                [f"{t}: buy limit ${a.get('entry')} (${a.get('dollars', 0):.0f}), placed {a.get('armed_at', a.get('date', '?'))}" for t, a in arm.items()]
                or "NONE. There are no resting orders. Every order we place is a day order that expires at that day's close, so an "
                   "order mentioned in an older post no longer exists unless it is listed here.")}
        if role in ("pm", "macro", "risk", "level", "investigator", "chief") and isinstance(payload, dict) and self.state.get("ah_watch"):
            try:
                import afterhours
                ln = afterhours.last_night(self.state, dt.date.today())
                if ln and ln["moves"]:
                    payload = {**payload, "after_hours_last_night": ln}
            except Exception:
                pass
        if role in ("pm", "risk", "questioner", "investigator", "macro", "level", "whale", "researcher", "strategist", "review", "auditor",
                    "engineer", "postmortem") and isinstance(payload, dict):
            try:  # the research archive, relevance-ranked (factbook.py): full text only for what this call is about
                import factbook
                fb = factbook.select(role, json.dumps(payload, default=str)[:20000])
                if fb:
                    payload = {**payload, "desk_research_archive": fb}
            except Exception as e:
                print("factbook", e)
        gate = live_gate(self.state)
        les = [x["lesson"] for x in self.state.get("lessons", []) if x.get("lesson")][-6:]
        if gate and gate["open"]:  # an old lesson or message never tells an agent the gate is closed while it's open (Dec 3)
            les = [x for x in les if not GATE_CLOSED_RX.search(str(x))]
        if les and isinstance(payload, dict):  # what the desk learned from its own mistakes, in every agent's head
            payload = {**payload, "desk_lessons_from_our_mistakes": les}
        if gate and isinstance(payload, dict):  # the bot's live reading, in every agent's head (Faudel, Dec 3)
            payload = {**payload, "live_readings": {"patient_levels_basket_gate": gate["text"]}}
        mates = feed.teammates(role)
        if gate and gate["open"]:
            mates = [m for m in mates if not GATE_CLOSED_RX.search(str(m))]
        if mates:
            payload = ({**payload, "teammates_said": mates} if isinstance(payload, dict)
                       else f"{payload}\n\nTEAMMATES SAID:\n" + "\n".join(mates))
        # our data first, web search last (Faudel, Dec 2): the first answer never has the web tool; it reads our vault and feeds
        web_allowed = max(0, int(web_search or 0))
        web_search = 0
        if web_allowed:
            system += OURS_FIRST
            try:
                ours = self.our_data(focus if focus is not None else payload)
                if ours:
                    payload = ({**payload, "OUR_DATA": ours} if isinstance(payload, dict)
                               else f"{payload}\n\nOUR_DATA:\n{json.dumps(ours, default=str)}")
            except Exception as e:
                print("our data", type(e).__name__, str(e)[:120])
        user = payload if isinstance(payload, str) else json.dumps(payload, default=str)
        if gate and (isinstance(payload, str) or (gate["open"] and GATE_CLOSED_RX.search(user))):
            user += ("\n\nLIVE READING (the bot's own, overrides anything above): Patient Levels basket gate " + gate["text"])
        if MOCK:
            out = mock_answer(role, user)
            if post:
                feed.post_agent(role, out, to)
            return out
        self._check_budget(role)
        model = self.cfg["models"][tier]
        kw = dict(model=model, max_tokens=max_tokens, system=HOUSE + "\n\nYOUR ROLE: " + system,
                  messages=[{"role": "user", "content": user}])
        # Claude 5.5 models think by default and thinking shares max_tokens: with our short limits the thinking used the
        # whole allowance and the answer came back EMPTY. Fast agents: thinking off. Smart agents: low effort + room.
        if "haiku" in model:
            kw["thinking"] = {"type": "disabled"}
        else:
            kw["output_config"] = {"effort": "low"}
            kw["max_tokens"] = max(max_tokens, 2500)

        def run(kw, n_web):
            """One model call (n_web > 0 gives it the web search tool, at most n_web searches). Returns text, cost, searches."""
            kw = dict(kw)
            if n_web:
                # basic, direct search (web_search_20250305). The newer 20260209 version runs searches from inside code execution
                # by default ("dynamic filtering"), which our models refused: every Radar Scout search on Nov 29 came back as an
                # error. The newer version with allowed_callers ["direct"] is the fallback.
                kw["tools"] = [{"type": "web_search_20250305", "name": "web_search", "max_uses": n_web}]
            wh = self.state.setdefault("web_search_health", {"ok": 0, "errors": {}}) if n_web else None
            try:
                resp = self._create(**kw)
            except Exception as e:
                msg = str(e).lower()
                if n_web and "tool" in msg:
                    wh["refused"] = {"at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "model": model, "error": str(e)[:300]}
                    try:
                        kw["tools"] = [{"type": "web_search_20260209", "name": "web_search", "max_uses": n_web, "allowed_callers": ["direct"]}]
                        resp = self._create(**kw)
                    except Exception as e2:
                        wh["refused"]["fallback_error"] = str(e2)[:300]
                        kw.pop("tools")  # answer without the web rather than not at all (the prompt says never to invent)
                        resp = self._create(**kw)
                elif "thinking" in msg or "output_config" in msg or "effort" in msg:  # model refused the setting: give it room instead
                    kw.pop("thinking", None); kw.pop("output_config", None)
                    kw["max_tokens"] = max(kw["max_tokens"], 3000)
                    resp = self._create(**kw)
                else:
                    raise
            searches = 0
            try:
                searches = resp.usage.server_tool_use.web_search_requests or 0
            except Exception:
                pass
            if wh is not None:  # did the searches really work? (errors come back inside the answer, not as an exception)
                try:
                    ok_n, errs = 0, {}
                    for b in resp.content:
                        if getattr(b, "type", "") == "web_search_tool_result":
                            c = getattr(b, "content", None)
                            if isinstance(c, list):
                                ok_n += 1
                            else:
                                code = getattr(c, "error_code", None) or (c.get("error_code") if isinstance(c, dict) else None) or "error"
                                errs[code] = errs.get(code, 0) + 1
                    wh["ok"] = wh.get("ok", 0) + ok_n
                    for k_, v_ in errs.items():
                        wh.setdefault("errors", {})[k_] = wh["errors"].get(k_, 0) + v_
                    wh["last"] = {"at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "role": role, "model": model, "searches_ok": ok_n,
                                  "errors": errs, "tool": (kw.get("tools") or [{}])[0].get("type", "none")}
                except Exception as e_:
                    print("web search health", e_)
            cost = self._charge(role, model, resp.usage, searches)
            text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
            if not text.strip() or getattr(resp, "stop_reason", "") == "max_tokens":  # ran out of room: one retry with more
                kw["max_tokens"] = max(kw["max_tokens"], int(max_tokens * 2.5))
                resp = self._create(**kw)
                cost += self._charge(role, model, resp.usage, 0)
                text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text") or text
            return text, cost, searches

        text, cost, _ = run(kw, 0)
        out = parse_json(text)
        if web_allowed:
            out, cost = self._web_last(role, out, text, kw, run, web_allowed, focus if focus is not None else payload, cost)
        out["_cost"] = round(cost, 4)
        try:
            notes.record(self.state, role, out, offered)
        except Exception as e:
            print("note check", e)
        try:  # record a scored prediction if the agent made one
            c = out.get("call")
            if isinstance(c, dict) and str(c.get("direction", "")).lower() in ("up", "down"):
                t = str(c.get("ticker", "")).upper()
                px = (self.state.get("last_prices") or {}).get(t)
                calls = self.state.setdefault("calls", [])
                day = str(dt.date.today())
                if px and not any(x["role"] == role and x["ticker"] == t and x["date"] == day for x in calls):
                    import teambook
                    lp = self.state.get("last_prices") or {}
                    rec = {"role": role, "ticker": t, "direction": c["direction"].lower(), "days": max(1, min(10, int(c.get("days") or 5))),
                           "date": day, "price": px, "result": None, "why": str(out.get("why") or out.get("say") or "")[:200],
                           "spy": lp.get("SPY"), "bk": teambook.basket_prices(lp), "time": dt.datetime.now().strftime("%H:%M")}
                    try:
                        pv = float(c.get("p")) if c.get("p") is not None else None
                        if pv is not None:
                            pv = pv / 100 if pv > 1 else pv
                            rec["p"] = round(max(0.5, min(0.99, pv)), 2)
                    except (TypeError, ValueError):
                        pass
                    rec["vs"] = str(c.get("vs") or "abs").lower() if str(c.get("vs") or "abs").lower() in ("group", "spy", "abs") else "abs"
                    for k, lo, hi in (("target_pct", 3, 25), ("stop_pct", 3, 15)):
                        try:
                            if c.get(k) is not None:
                                rec[k] = max(lo, min(hi, float(c[k])))
                        except (TypeError, ValueError):
                            pass
                    calls.append(rec)
                    del calls[:-1500]
                    teambook.pool_add(self.state, rec)  # every call joins today's team pool: up = an idea, down = a doubt
        except Exception as e:
            print("call record", e)
        try:
            self._shadow(role, kw, out)
        except Exception as e:
            print("bench shadow", e)
        if post:
            feed.post_agent(role, out, to)
        if out.get("watch"):
            try:
                import desk_memory
                desk_memory.watch_add(out["watch"], role)
            except Exception:
                pass
        return out

    def _shadow(self, role, kw, live_out):
        """A rewritten agent on the bench answers the same question beside the live one, a few times a day, on paper: its
        calls are graded like everyone's (role "scout@scout-v2") but never reach the team. It takes over only by beating
        the live version's probability score on the same new calls (bench.agent_versions)."""
        if "@" in role or MOCK:
            return
        import bench
        cands = bench.shadow_candidates(role)
        if not cands:
            return
        quota = (self.cfg.get("bench") or {}).get("shadow_calls_per_day", 4)
        day = str(dt.date.today())
        used = self.state.setdefault("bench_shadow_used", {})
        if used.get("day") != day:
            used.clear(); used["day"] = day
        lc = (live_out or {}).get("call")
        live_t = None  # the live agent's call on this same prompt, if it recorded one (matched runs, imp-20261219-2)
        if isinstance(lc, dict) and str(lc.get("direction", "")).lower() in ("up", "down"):
            lt = str(lc.get("ticker", "")).upper()
            if any(x.get("role") == role and x.get("ticker") == lt and x.get("date") == day for x in self.state.get("calls") or []):
                live_t = lt
        for it in cands[:2]:
            ver = it["spec"]["version"]
            if used.get(ver, 0) >= quota:
                continue
            used[ver] = used.get(ver, 0) + 1
            self._check_budget(role)
            k2 = {**kw, "system": kw["system"] + f" UPDATED INSTRUCTIONS ({ver}, on trial): {it['spec']['text']}"}
            k2.pop("tools", None)
            resp = self._create(**k2)
            self._charge(role, kw["model"], resp.usage, 0)
            o = parse_json("".join(b.text for b in resp.content if getattr(b, "type", "") == "text"))
            c = o.get("call")
            run_rec = {"role": role, "ver": ver, "day": day, "time": dt.datetime.now().strftime("%H:%M"), "live": live_t, "cand": None}
            runs = self.state.setdefault("bench_runs", [])
            runs.append(run_rec)
            del runs[:-800]
            if isinstance(c, dict) and str(c.get("direction", "")).lower() in ("up", "down"):
                t = str(c.get("ticker", "")).upper()
                lp = self.state.get("last_prices") or {}
                if lp.get(t):
                    import teambook
                    rec = {"role": f"{role}@{ver}", "ticker": t, "direction": c["direction"].lower(),
                           "days": max(1, min(10, int(c.get("days") or 5))), "date": day, "price": lp[t], "result": None,
                           "why": str(o.get("why") or "")[:200], "spy": lp.get("SPY"), "bk": teambook.basket_prices(lp),
                           "time": dt.datetime.now().strftime("%H:%M"), "bench": True,
                           "vs": str(c.get("vs") or "abs").lower() if str(c.get("vs") or "abs").lower() in ("group", "spy", "abs") else "abs"}
                    try:
                        pv = float(c.get("p")); pv = pv / 100 if pv > 1 else pv; rec["p"] = round(max(0.5, min(0.99, pv)), 2)
                    except (TypeError, ValueError):
                        pass
                    self.state.setdefault("calls", []).append(rec)
                    run_rec["cand"] = t

    # ---------------- our data first, web search last (Faudel, Dec 2)
    def tickers(self):
        out = set()
        for k in ("tickers", "watchlist", "context_tickers", "core_tickers", "always_include"):
            v = self.cfg.get(k)
            if isinstance(v, list):
                out |= {str(x).upper() for x in v if isinstance(x, str)}
        return out | {"SPY", "QQQ", "URA", "URNM", "SRUUF", "NNE"}

    def our_data(self, about, limit=8):
        """What our own files hold on this: the vault's best matches (14 days) and the Hunter's past answers."""
        import vault
        text = (about if isinstance(about, str) else json.dumps(about, default=str))[:4000]
        tk = self.tickers()
        terms = vault.terms_of(text, tk)
        if not terms:
            return None
        must = [t for t in terms if t.upper() in tk]
        hits = vault.lookup(terms, days=14, limit=limit, must_any=must)
        found = []
        try:
            import hunt
            for a in hunt.results("answers")[-60:]:
                q = f"{a.get('question', '')} {a.get('answer', '')}".lower()
                n = sum(1 for t in terms if t in q)
                if n >= min(2, len(terms)):
                    found.append((n, {"question": str(a.get("question", ""))[:200], "answer": str(a.get("answer", ""))[:500]}))
        except Exception as e:
            print("our data: hunter answers", e)
        found = [x for _, x in sorted(found, key=lambda y: -y[0])[:3]]
        return {"searched_for": terms, "vault_matches": hits, "hunter_answers": found,
                "note": "From our own files (vault: last 14 days of saved news, filings, posts and data). Empty means we hold "
                        "nothing on it: say so, and name the missing fact in need_web."}

    def _web_last(self, role, out, text, kw, run, allowed, about, cost):
        """After the data-first answer: send research questions to the Hunter, log every missing fact as a data gap, and
        only then look those facts up on the web (one more call, at most `allowed` searches)."""
        need = out.get("need_web")
        need = [need] if isinstance(need, str) else (need if isinstance(need, list) else [])
        need = [str(x).strip()[:160] for x in need if str(x).strip()][:3]
        deep = str(out.get("research") or "").strip()[:300]
        about = (about if isinstance(about, str) else json.dumps(about, default=str))[:160]
        g = self.state.setdefault("web_gate", {"days": {}, "recent": []})
        day = g["days"].setdefault(str(dt.date.today()), {"asked": 0, "ours": 0, "web": 0, "searches": 0, "gaps": 0, "hunter": 0})
        for d_ in sorted(g["days"])[:-14]:
            del g["days"][d_]
        day["asked"] += 1
        if deep:
            try:
                import hunt
                hunt.add("unanswered", f"{role}:{re.sub(r'[^a-z0-9]+', ' ', deep.lower())[:120]}", deep,
                         {"from": role, "about": about, "asked": dt.datetime.now().strftime("%Y-%m-%d %H:%M")}, priority=3)
                day["hunter"] += 1
            except Exception as e:
                print("research to the Hunter", e)
        if not need:
            day["ours"] += 1
            return out, cost
        try:
            import datagaps
            for n in need:
                datagaps.log("web:" + re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-")[:70], n,
                             f"{role} had to look it up on the web ({about[:120]})")
        except Exception as e:
            print("data gap log", e)
        day["gaps"] += len(need)
        g["recent"] = (g.get("recent") or [])[-19:] + [{"at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "role": role, "need": need}]
        cap = int((self.cfg.get("web_last") or {}).get("max_web_passes_per_day", 12))
        if day["web"] >= cap:  # enough paid look-ups today: the question waits for the Hunter (Faudel's Claude plan) instead
            try:
                import hunt
                for n in need:
                    hunt.add("unanswered", f"web:{n.lower()[:120]}", n, {"from": role, "about": about, "why": "daily web limit"}, priority=2)
                day["hunter"] += 1
            except Exception as e:
                print("web limit to the Hunter", e)
            out["_web_skipped"] = "daily limit"
            return out, cost
        try:
            self._check_budget(role)
        except Budget:
            out["_web_skipped"] = "budget"
            return out, cost
        msgs = [kw["messages"][0], {"role": "assistant", "content": text or "{}"},
                {"role": "user", "content": WEB_PASS.format(need="; ".join(need))}]
        text2, c2, n_s = run({**kw, "messages": msgs}, min(allowed, len(need)))
        cost += c2
        day["web"] += 1
        day["searches"] += n_s
        out2 = parse_json(text2)
        if "_raw" in out2 and len(out2) <= 1:  # the web answer was unreadable: keep the data-first one
            return out, cost
        out2.pop("need_web", None)
        out2["_web_for"] = need
        if deep:
            out2.setdefault("research", deep)
        return out2, cost

    def record(self, entry):
        entry["time"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
        self.log.append(entry)
        del self.log[:-250]

    # ---------------- 1 scout
    def scout(self, items):
        lines = "\n".join(f'{i["id"]} | {i["ticker"]} | {i["source"]} | {i["title"]} | {i["summary"][:180]}' for i in items)
        rec = ((self.state.get("news_radar") or {}).get("record") or {}).get("summary")
        mine = (f"Your own record on material calls so far: {rec}. Calibrate to it. " if rec else "")
        return self.ask("scout", "fast", mine +
                        "News Scout. Score each headline 0-10 for how likely it moves that stock several % over days. "
                        "7+ only for genuinely NEW, company- or sector-specific information (earnings/guidance, share "
                        "sales/dilution, big contracts, policy, M&A, major analyst moves, executive changes). Opinion "
                        "pieces, listicles, price recaps and rehashes score 0-3 and novelty 'stale'. Some headlines are about "
                        "RELATED companies (source says 'related to X'): CCJ's supply chain (Constellation CEG and Vistra VST "
                        "run reactors that buy uranium; Centrus LEU enriches it; BWXT makes reactor parts; Oklo builds small "
                        "reactors) or MU's biggest memory customer (NVIDIA). Score those for their effect on the traded stock "
                        "(e.g. a big new reactor contract is demand for CCJ's uranium). "
                        '{"items":[{"id":"","ticker":"","materiality":0,"novelty":"new|follow_up|stale","direction":"up|down|neutral",'
                        '"event_type":"earnings|policy_tariff|war_geopolitics|contract_deal|supply|analyst|offering_dilution|other","why":"<12 words"}]}',
                        lines, max_tokens=1800).get("items", [])

    # ---------------- 2 investigator
    def investigator(self, t, material, recent, chart, card=None, ripple=None):
        # Haiku 5.5 since Dec 2 (was Sonnet 5.5, about $0.034 a call): its daily cost tripled in a week while its 15 scored
        # calls were 2 right, so the Sonnet premium wasn't paying for itself. The Improver tests the switch weekly.
        return self.ask("investigator", "fast",
                        f"Investigator for {t}. Decide if this news gives an edge now: is it new or already priced in "
                        "(compare the price move since publication), will it matter for days/weeks, good or bad? Our data "
                        "first: OUR_DATA and the headlines here; name a fact we lack (e.g. the primary source's numbers) in need_web. "
                        '{"summary":"2 sentences","novelty":"new|partly|priced_in","direction":"up|down|neutral",'
                        '"durability":"one_day|days|weeks","confidence":0,"key_risk":"","trade_idea":"buy|avoid|exit|none"}',
                        {"material_news": material, "other_recent_headlines": recent[:12], "chart": chart,
                         **({"playbook_card": card} if card else {}), **({"sector_ripple": ripple} if ripple else {})},
                        web_search=self.cfg["news_analyst_web_searches"],
                        focus=f"{t} " + " ".join(str(m.get("title", "")) if isinstance(m, dict) else str(m) for m in (material if isinstance(material, list) else [material]))[:800])

    # ---------------- 3 filings
    def filings(self, t, filings):
        return self.ask("filings", "fast",
                        f"Filings Analyst for {t}. Classify each SEC filing and say what it means for the stock. "
                        "Key types: 8-K 2.02 results, 1.01 material agreement, 5.02 officer change, 6-K (Canadian "
                        "filers like Cameco), F-10/S-3/424B prospectus = share sale/dilution, Form 4 insider trades. "
                        '{"filings":[{"title":"","type":"earnings|dilution|insider|contract|officer|routine|other",'
                        '"impact":"bullish|bearish|neutral","note":""}],"overall":""}', filings, max_tokens=700)

    # ---------------- 4,5,6 morning intelligence
    def whale_watcher(self, intel):
        return self.ask("whale", "fast",
                        "Whale Watcher. From options positioning, short volume, short interest and insider trades, "
                        "describe how big money is positioned in each stock and what it implies for the next 1-2 weeks. "
                        "Use put/call walls only as levels to watch, gamma only as 'expect bigger/smaller swings', and "
                        "say 'no signal' when there isn't one. "
                        '{"tickers":{"CCJ":{"bias":"bullish|bearish|neutral","conviction":"low|med|high","watch_levels":[],'
                        '"swing_expectation":"bigger|normal|smaller","notes":""}}}', intel, max_tokens=900)

    def macro(self, market, calendar):
        return self.ask("macro", "fast",
                        "Macro & Sector Analyst. From S&P trend, VIX, futures, overnight peers (SK Hynix/Samsung for MU, "
                        "Kazatomprom and uranium funds for CCJ, the physical uranium trust and BWXT for LEU, Vistra/Talen/utilities and Japan's Kansai Electric for CEG; Asia's close predicts the opening gap but not the move after the open), crypto's "
                        "weekend move (hints at Monday's opening gap, which tends to partly fade), holidays, Fed days, opex and "
                        "earnings dates, set today's risk level and notes per stock. Overnight peer moves often just "
                        "echo yesterday's US session; don't over-read them. "
                        '{"risk_level":"low|normal|elevated|high","market_note":"","tickers":{"CCJ":{"note":"","event_risk":""}}}',
                        {"market": market, "calendar": calendar}, max_tokens=700)

    def crowd(self, data):
        return self.ask("crowd", "fast",
                        "Crowd Analyst. From Reddit/WSB mention counts and analyst consensus/targets, flag crowding "
                        "('don't chase') or neglect. Analyst targets lag; mention spikes tend to reverse. "
                        '{"tickers":{"CCJ":{"chase_risk":"low|med|high","note":""}}}', data, max_tokens=500)

    # ---------------- 7,8,9 strategy
    def technical(self, t, chart):
        return self.ask("technical", "fast",
                        f"Technical Analyst for {t}: trend and entry quality. "
                        '{"trend":"up|down|sideways","setup":"good_entry|chase|falling_knife|neutral","comment":""}',
                        chart, max_tokens=250)

    def level_trader(self, setups, context):
        return self.ask("level", "fast",
                        "Level Trader. The code found support-level setups: a resting limit buy just above a support zone, "
                        "a tight stop under it, target at the next resistance. For each, decide ARM or SKIP. Skip when "
                        "the zone looks likely to break (bad news, falling knife, heavy put buying, event risk), or when "
                        "an options put wall or other level sits just below the zone in a way that suggests the stop "
                        "will get run. You cannot move prices. "
                        '{"setups":{"CCJ":{"decision":"ARM|SKIP","reason":""}}}',
                        {"setups": setups, "context": context}, max_tokens=600)

    def core_manager(self, data):
        return self.ask("core", "fast",
                        "Core Manager. Weekly note on the long-term holdings: is each stock's long-term thesis intact? "
                        "Weights are set by a fixed rule (half weight when >3% under the 200-day average); you only "
                        "comment, and may flag 'thesis_broken' for the owner to review. "
                        '{"tickers":{"CCJ":{"thesis":"intact|watch|thesis_broken","note":""}},"summary":""}', data, max_tokens=600)

    # ---------------- 10,11 decision
    def risk(self, data):
        return self.ask("risk", "fast",
                        "Risk Manager. Hard limits are enforced in code (each trade is one of 3 equal slots of the account, "
                        "a stop ~1.6% under entry on every trade, "
                        "risk halved at -10% and kill switch at -20% from peak, no day/week loss pauses by owner's choice, "
                        "no new trades 2 days before earnings, exit trading positions the day before earnings). Your job: veto or shrink anything "
                        "unwise given concentration (all three stocks swing 2-3x the market), events and the account's "
                        "recent results. "
                        '{"decisions":{"CCJ":{"veto":false,"size_mult":1.0,"reason":""}}}', data, max_tokens=500)

    def challenge(self, t, decision, context):
        return self.ask("risk", "fast",
                        "Risk Manager, second opinion. The Portfolio Manager just made a call on one stock. Argue the other "
                        "side honestly: what could make this call wrong? Then decide whether you object. Object only for a "
                        "concrete reason (the news is stale, the call ignores the stop or earnings, it chases a move), not "
                        "for style. "
                        '{"object":false,"counter_action":"HOLD|SELL|SKIP","reason":"","say":""}',
                        {"ticker": t, "pm_decision": decision, **context}, max_tokens=400, to="pm")

    def answer_owner(self, data):
        return self.ask("pm", "fast",
                        "Portfolio Manager answering the OWNER, who just posted to the team and wants you to look for a trade "
                        "right now. The code already re-scanned every stock; you get the setups it found and why the others "
                        "have none. Answer the owner directly in plain English: what the team found, what it is doing (a buy "
                        "only rests at a real support level with a stop; you cannot buy at market or skip the stop), and what "
                        "would change the picture. Be honest when the answer is 'nothing safe to buy yet'. "
                        '{"say":"","to":"You","post":"one-line public announcement of the outcome"}', data, max_tokens=600, to="owner")

    def pm(self, data, kind="morning"):
        sys = ("Portfolio Manager. Make the final call. Prefer no trade over a mediocre one; never force trades. "
               + ("MORNING PLAN: for each proposed setup decide ARM or SKIP and a size_mult 0-1 (cannot exceed Risk "
                  "Manager's). " if kind == "morning" else
                  "EVENT DECISION for one stock: BUY a conviction trade when the news plus the desk notes give you a real, "
                  "specific reason the stock goes up in the next days (think like the best nuclear specialist: who is behind "
                  "it, what it changes, what happened the last times, is it priced in); SELL an open trade on clearly bad, "
                  "durable news; or HOLD. Be bold when you see it and honest when you don't: every call is scored. ")
               + '{"decisions":{"CCJ":{"action":"ARM|SKIP|BUY|SELL|HOLD","size_mult":1.0,"confidence":0,"conviction":0,'
                 '"target_pct":10,"stop_pct":8,"days":5,"reason":"2 plain-English sentences for the owner"}},"plan_summary":""}')
        return self.ask("pm", "smart", sys, data, max_tokens=900)

    # ---------------- 14,15 review
    def reviewer(self, packet, weekly=False):
        return self.ask("review", "smart",
                        "Daily Reviewer, writing for the owner (a college student). Plain English, honest about losses "
                        "and luck. Cover: account today and this week vs the +5% goal, core vs trading, each open "
                        "position and its stop, every order/trade and agent decision today, vs buy-and-hold, and what "
                        "to watch tomorrow" + (" plus a recap of the week and one lesson." if weekly else ".") +
                        ' Under 280 words. {"headline":"<=90 chars","review_markdown":""}', packet, max_tokens=1300)

    def postmortem(self, data):
        return self.ask("postmortem", "fast",
                        "Post-mortem Analyst. Judge the DECISION, not the outcome (a good trade can lose and a bad one can "
                        "win). Classify the result: bad_setup (the rules or level were wrong), bad_execution (fill, "
                        "timing, slippage), regime_mismatch (market environment wrong for this setup), news_shock "
                        "(unforeseeable news), or noise (normal randomness of a valid setup; expected often with "
                        "~25-35% win-rate setups). Only give a lesson if it is specific and would change a future "
                        "decision; otherwise lesson = 'none'. "
                        '{"verdict":"bad_setup|bad_execution|regime_mismatch|news_shock|noise","decision_quality":"good|ok|poor",'
                        '"what_happened":"1-2 sentences","lesson":"one sentence or none"}', data, max_tokens=350)

    def strategist(self, data):
        return self.ask("strategist", "smart",
                        "Strategist. Like a specialist commodity trader, connect the dots: tariffs, trade wars, sanctions, "
                        "wars, energy and nuclear policy, AI data-center power demand, supply disruptions (mines, enrichment, "
                        "chip fabs), and the desk's own MEMORY of how each stock reacted to each event type. What is scheduled comes "
                        "from EVENT_CALENDAR and coming_up (official sources); policy deadlines our data lacks go in need_web. Write at most 3 theses "
                        "that are specific and testable: what you expect, the catalyst and date, what would confirm or kill "
                        "it, and how to express it. Expressions: 'stock' (the desk's rules may act) or 'option_idea' (owner "
                        "alert only, must be a capped-loss structure; the account is ~$1,000 so cost matters). Say 'no strong "
                        "thesis this week' when that is the truth. "
                        '{"theses":[{"tickers":["CCJ"],"thesis":"","catalyst":"","catalyst_date":"YYYY-MM-DD or unknown",'
                        '"direction":"up|down|volatile","confirms":"","kills":"","expression":"stock|option_idea","conviction":"low|med|high"}],'
                        '"summary":""}', data, web_search=3, max_tokens=1500,
                        focus="uranium enrichment reactors nuclear policy tariffs sanctions data center power " + " ".join(sorted(self.cfg.get("tickers") or [])[:6]))

    def auditor(self, scorecard):
        return self.ask("auditor", "smart",
                        "Performance Auditor. Using the scorecard (results by setup type, by who initiated, vetoed "
                        "setups and what they would have done, agent costs vs value added), say plainly what is "
                        "working, what isn't, and what to change. With few trades, say the sample is too small. "
                        '{"grades":{"level":"","dip":"","news":"","core":"","vetoes":"","agents_worth_cost":""},'
                        '"recommendations":[""],"summary":""}', scorecard, max_tokens=900)


def parse_json(text):
    """Model JSON -> dict. Tolerates code fences and raw newlines inside strings; if the JSON is still broken
    (e.g. cut off), rescue the readable fields so the team chat shows words, not code."""
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", (text or "").strip())
    m = re.search(r"\{.*\}", t, re.S)
    if m:
        for strict in (True, False):
            try:
                return json.loads(m.group(0), strict=strict)
            except json.JSONDecodeError:
                pass
    out = {"_raw": (text or "")[:1500]}
    for k in ("say", "to", "headline", "review_markdown", "summary", "post", "market_note", "risk_level"):
        mm = re.search(r'"%s"\s*:\s*"((?:[^"\\]|\\.)*)' % k, t, re.S)
        if mm:
            try:
                out[k] = json.loads('"' + mm.group(1) + '"', strict=False)
            except Exception:
                out[k] = mm.group(1).replace('\\"', '"')
    return out


def mock_answer(role, user):
    T = ["CCJ", "LEU", "CEG"]
    if role == "scout":
        ids = re.findall(r"^(\w{16}) \| (\w+) \|", user, re.M)
        return {"items": [{"id": i, "ticker": t, "materiality": 8 if k == 0 else 2, "novelty": "new" if k == 0 else "stale",
                           "direction": "down", "why": "mock"} for k, (i, t) in enumerate(ids)]}
    m = {
        "investigator": {"summary": "Mock: new negative news.", "novelty": "new", "direction": "down", "durability": "days",
                         "confidence": 60, "key_risk": "mock", "trade_idea": "avoid"},
        "filings": {"filings": [], "overall": "Mock: routine."},
        "whale": {"tickers": {t: {"bias": "neutral", "conviction": "low", "watch_levels": [], "swing_expectation": "bigger",
                                  "notes": "Mock whale note."} for t in T}},
        "macro": {"risk_level": "elevated", "market_note": "Mock: market below 200-day.", "tickers": {t: {"note": "mock", "event_risk": ""} for t in T}},
        "crowd": {"tickers": {t: {"chase_risk": "low", "note": "mock"} for t in T}},
        "technical": {"trend": "down", "setup": "falling_knife", "comment": "Mock technicals."},
        "level": {"setups": {t: {"decision": "ARM", "reason": "Mock: zone looks clean."} for t in T}},
        "core": {"tickers": {t: {"thesis": "intact", "note": "mock"} for t in T}, "summary": "Mock core note."},
        "risk": {"decisions": {t: {"veto": False, "size_mult": 1.0, "reason": "mock"} for t in T}},
        "pm": {"decisions": {t: {"action": "ARM", "size_mult": 1.0, "confidence": 55, "reason": "Mock decision."} for t in T},
               "plan_summary": "Mock plan."},
        "review": {"headline": "Mock review", "review_markdown": "**Mock review.**"},
        "auditor": {"grades": {}, "recommendations": ["Mock: sample too small."], "summary": "Mock audit."},
        "strategist": {"theses": [{"tickers": ["CCJ"], "thesis": "Mock thesis.", "catalyst": "mock", "catalyst_date": "unknown",
                                   "direction": "volatile", "confirms": "x", "kills": "y", "expression": "stock", "conviction": "low"}],
                       "summary": "Mock strategy note."},
        "postmortem": {"verdict": "noise", "decision_quality": "good", "what_happened": "Mock: level broke on a market-wide dip.", "lesson": "none"},
    }
    SAY = {
        "macro": "Practice line. Live, I read the S&P trend, VIX, futures and the calendar, then set today's risk level for the team.",
        "whale": "Practice line. Live, I check options positioning, short volume and insider buys, and tell the team if big money leans one way.",
        "crowd": "Practice line. Live, I watch Reddit and analyst chatter; a sudden buzz spike usually fades within weeks, so I flag chasing risk.",
        "level": "Practice line. Live, I judge whether each support level is clean (touched before, not mid-crash) and say ARM or SKIP.",
        "investigator": "Practice line. Live, I read the headline and the filings around it and tell the team if it is new, durable news or a rehash.",
        "filings": "Practice line. Live, I read the SEC filing itself: contracts, insider trades, share sales.",
        "pm": "Practice line. Live, I weigh what the team said and make the call: hold, sell, or cancel the waiting buy.",
        "risk": "Practice line. Live, I argue the other side of the Portfolio Manager's call and object if there is a concrete reason.",
        "review": "Practice line. Live, I write the end-of-day review: what happened, what the bot did, and why.",
        "auditor": "Practice line. Live, I grade the week's setups once there are enough trades to grade.",
        "strategist": "Practice line. Live, I propose up to three theses for the coming weeks, each with what would prove it wrong.",
        "postmortem": "Practice line. Live, I explain why a closed trade won or lost: bad setup, bad execution, the market, news, or plain noise.",
        "technical": "Practice line. Live, I read trend and momentum for the team.",
        "core": "Practice line. Live, I check whether the long-term CCJ thesis still holds.",
        "scout": "Practice line. Live, I score each new headline 0-10 for how much it could move the stock.",
    }
    TO = {"macro": "Nowcast", "whale": "Macro Analyst", "crowd": "Whale Watcher", "level": "Macro Analyst",
          "investigator": "News Scout", "filings": "News Investigator", "pm": "News Investigator", "review": "Account Officer",
          "auditor": "Reviewer", "strategist": "Auditor", "postmortem": "Execution Trader"}
    if role == "researcher":
        return {"say": "Practice line. Live, I propose ideas the code can test on our practice trades, then write up what we learned.",
                "to": "Risk Manager", "_cost": 0,
                "ideas": [{"feature": "group_up", "op": "==", "value": "false", "claim": "worse", "why": "a falling sector breaks supports"},
                          {"feature": "ret5d_pct", "op": "<", "value": -6, "claim": "worse", "why": "buying into a hard week catches falling knives"}],
                "notes": []}
    if role == "pm" and ("owner_post" in user or "boss_post" in user):
        return {"say": "Practice line. Live, I answer your post: what the scan found, what we'll do, and what would change it.",
                "to": "You", "post": "Practice: scan done.", "_cost": 0}
    if role == "risk" and "pm_decision" in user:
        return {"object": False, "counter_action": "HOLD", "reason": "practice", "say": SAY["risk"], "to": "Portfolio Manager", "_cost": 0}
    out = dict(m.get(role, {}))
    out["say"] = SAY.get(role, "Practice line.")
    out["to"] = TO.get(role, "team")
    out["_cost"] = 0
    return out
