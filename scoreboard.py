"""The honest scoreboard and the Saturday report (Faudel, Dec 1 2026, #8): "In the Saturday report, show our account vs. just
holding the 1x S&P fund the whole time, and how much of our return came from nuclear trades vs. the parking fund. Show it
for the backtest and for live paper."  (#2: "The Saturday report shows how each agent developed that week.")

live(st): the paper account since its first day against $1,000 put in the 1x S&P fund (SPY) that day and held (the bot's own
benchmark record), and where the gain came from:
  stock trades      realized P&L of every closed trade (after the fills we got) plus open lots marked at the last price,
                    split into nuclear and uranium names vs other stocks
  parking fund      realized gains and losses of the S&P fund lots (the book's realized total minus the trades) plus the
                    open fund lot
  T-bills and cash  what's left (T-bill fund income, interest, rounding)
backtest(): research/scoreboard_backtest.json (research/round113_scoreboard.py, today's rules on official prices).

saturday(): Saturdays from 9 AM, once: a code-computed page (docs/weekly/desk-YYYY-MM-DD.html, not in the research-notes
list) with the scoreboard first, then the week's misses (misses.py), whether the skips were right (skip grades), the
exit test, and (from Dec 12) each agent's week. Nothing on it is written by a model, so no agent can reword the score.
Prices from Tiingo (before 2016) never appear on it: they stay on the VM and go to Faudel privately."""
import datetime as dt
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
NUCLEAR = {"CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE", "LTBR", "ASPI",
           "URNM", "URA", "NLR", "URG"}
PARK = {"park"}


def _f(x, d=0.0):
    try:
        return float(x)
    except Exception:
        return d


def worst_drop(values):
    peak, worst = None, 0.0
    for v in values:
        peak = v if peak is None else max(peak, v)
        if peak:
            worst = min(worst, v / peak - 1)
    return round(worst * 100, 1)


def live(st, prices=None):
    b = st.get("book") or {}
    prices = prices or st.get("last_prices") or {}
    eq = [(d, _f(v)) for d, v, *_ in (b.get("equity") or []) if v is not None]
    if not eq:
        return None
    start_day, start = eq[0]
    try:
        import account
        now_eq = float(account.equity(b, prices))
    except Exception:
        now_eq = eq[-1][1]
    trades = b.get("trades") or []
    realized = {"nuclear": 0.0, "other": 0.0}
    by_setup = {}
    for x in trades:
        p = _f(x.get("pnl"))
        realized["nuclear" if x.get("ticker") in NUCLEAR else "other"] += p
        by_setup[x.get("setup") or "?"] = by_setup.get(x.get("setup") or "?", 0.0) + p
    unreal = {"nuclear": 0.0, "other": 0.0}
    park_open = 0.0
    for t, slots in (b.get("lots") or {}).items():
        for slot, lot in (slots or {}).items():
            q, c = _f((lot or {}).get("qty")), _f((lot or {}).get("cost"))
            if q <= 1e-6 or t not in prices:
                continue
            v = q * _f(prices[t]) - c
            if slot in PARK:
                park_open += v
            else:
                unreal["nuclear" if t in NUCLEAR else "other"] += v
                by_setup[lot.get("setup") or slot] = by_setup.get(lot.get("setup") or slot, 0.0) + v
    park_realized = _f(b.get("realized_st")) - sum(realized.values())
    gain = now_eq - start
    stocks = sum(realized.values()) + sum(unreal.values())
    park = park_realized + park_open
    bench = st.get("benchmark") or {}
    sh = _f((bench.get("shares") or {}).get("SPY"))
    hold_now = sh * _f(prices.get("SPY")) if sh and prices.get("SPY") else (_f((bench.get("equity") or [[0, start]])[-1][1]))
    hold_series = [_f(v) for _, v in bench.get("equity") or []] + ([hold_now] if hold_now else [])
    days = len(eq)
    return {"since": start_day, "days": days, "start_usd": round(start, 2),
            "account": {"now_usd": round(now_eq, 2), "total_pct": round((now_eq / start - 1) * 100, 2),
                        "worst_drop_pct": worst_drop([v for _, v in eq] + [now_eq])},
            "hold_1x_sp500": {"now_usd": round(hold_now, 2), "total_pct": round((hold_now / start - 1) * 100, 2) if hold_now else None,
                              "worst_drop_pct": worst_drop(hold_series) if hold_series else None},
            "gain_usd": round(gain, 2),
            "from": {"nuclear_and_uranium_trades": round(realized["nuclear"] + unreal["nuclear"], 2),
                     "other_stock_trades": round(realized["other"] + unreal["other"], 2),
                     "parking_fund": round(park, 2), "tbills_cash_and_rest": round(gain - stocks - park, 2),
                     "costs_estimated": round(_f(b.get("realistic_costs")), 2)},
            "by_setup": {k: round(v, 2) for k, v in sorted(by_setup.items(), key=lambda kv: -abs(kv[1]))},
            "trades": len(trades),
            "too_early": days < 60}


def backtest():
    try:
        return json.load(open(os.path.join(ROOT, "research", "scoreboard_backtest.json")))
    except Exception:
        return None


def _money(x):
    return f"-${abs(x):,.0f}" if x < 0 else f"${x:,.0f}"


def lines_backtest(bt):
    out = []
    for start, b in (bt or {}).get("boards", {}).items():
        a, h, fr = b["account"], b["hold_1x_sp500"], b["from"]
        g = fr.get("trades_by_group") or {}
        out.append(f"From {start} with $1,000: our account {_money(a['end_usd'])} ({a['growth_pct_yr']}%/yr, worst drop {a['worst_drop_pct']}%) "
                   f"vs just holding the 1x S&P fund {_money(h['end_usd'])} ({h['growth_pct_yr']}%/yr, worst drop {h['worst_drop_pct']}%).")
        out.append(f"The {_money(b['gain_usd'])} gain: nuclear and uranium trades {_money(g.get('nuclear and uranium stocks', 0))}, "
                   f"other stock trades {_money(g.get('other stocks (power, AI, big stocks)', 0))}, parking fund {_money(fr['parking_fund'])}, "
                   f"T-bills and cash {_money(fr['tbills_and_cash'])} (costs paid, already inside the trades: {_money(fr['costs_paid_inside_trades'])}).")
    return out


def lines_live(lv):
    if not lv:
        return ["Live paper has no daily record yet."]
    a, h, fr = lv["account"], lv["hold_1x_sp500"], lv["from"]
    out = [f"Since {lv['since']} ({lv['days']} trading days, {lv['trades']} trades): our account {_money(a['now_usd'])} ({a['total_pct']:+.1f}%, "
           f"worst drop {a['worst_drop_pct']}%) vs just holding the 1x S&P fund {_money(h['now_usd'])} ({(h['total_pct'] or 0):+.1f}%).",
           f"The {_money(lv['gain_usd'])} gain: nuclear and uranium trades {_money(fr['nuclear_and_uranium_trades'])}, other stock trades "
           f"{_money(fr['other_stock_trades'])}, parking fund {_money(fr['parking_fund'])}, T-bills, cash and the rest {_money(fr['tbills_cash_and_rest'])}."]
    if lv["too_early"]:
        out.append(f"{lv['days']} trading days is far too short to call a trend; this line is a record, not a verdict.")
    return out


def week_misses(today):
    try:
        import failures
        items = [x for x in failures.recent(7, today) if x["kind"] in ("missed_mover", "sold_early", "missed_winner", "page_broken", "surprise")]
    except Exception:
        items = []
    by = {}
    for x in items:
        by[x["kind"]] = by.get(x["kind"], 0) + 1
    names = {"missed_mover": "big moves we didn't own", "sold_early": "sales that came too early", "missed_winner": "costly skips",
             "page_broken": "page problems", "surprise": "moves nobody saw coming"}
    lines = [", ".join(f"{n} {names[k]}" for k, n in sorted(by.items(), key=lambda kv: -kv[1]))] if by else ["No misses logged this week."]
    for x in items[-5:]:
        lines.append(f"{x['day']}: {x['expected'][:90]} -> {x['happened'][:90]}")
    return lines


def lines_skips(sg):
    if not sg:
        return ["No skip grades yet."]
    out = []
    for name, g in (sg.get("groups") or {}).items():
        if name.startswith("taken"):
            continue
        avg = f"{g['avg_pct']:+.2f}%" if g.get("avg_pct") is not None else "n/a"
        out.append(f"{name}: {g['would_fill']} skipped setups that would have filled, {g['days']} days, average {avg} after 8 sessions, "
                   f"t {g.get('t')}: {g.get('verdict')} (bar {sg.get('bar')}, family {sg.get('family')}).")
    return out


def lines_exits():
    try:
        d = json.load(open(os.path.join(ROOT, "research", "round114_rebound_exits.json")))
    except Exception:
        return ["The exit test hasn't run yet."]
    passed = d.get("passed") or []
    out = [f"{d['trials']} exits tested (family {d['family']}, luck bar {d['bar']}): "
           + ("passed: " + ", ".join(f"{p['setup']} {p['exit']} (t {p['t']})" for p in passed) if passed else "none passed, so today's exits stay.")]
    best = []
    for k, s in (d.get("setups") or {}).items():
        vs = [(v.get("paired", {}).get("diff_pct"), name) for name, v in (s.get("variants") or {}).items() if v.get("paired", {}).get("diff_pct") is not None]
        if vs:
            dv, nm = max(vs)
            best.append(f"{s['name']}: best was {nm} ({dv:+.2f}% a bet vs today's exit)")
    return out + best


def lines_funds(pl):
    """Big money (13F funds): would copying them have paid? From st["players"]["fund_copy"] (players.copy_summary)."""
    fc = (pl or {}).get("fund_copy") or {}
    q = (pl or {}).get("quarters_13f") or {}
    po = fc.get("pooled") or {}
    if not po.get("bets"):
        return ["No 13F copy record yet" + (f" ({q.get('n')} quarters loaded so far, back to {q.get('oldest')})" if q.get("n") else "") + "."]
    out = [f"Copying every fund's adds in our stocks from the day after each 13F went public (45+ days after the quarter), 3 months "
           f"each: {po['avg_vs_spy_3m_pct']:+.2f}% a bet vs the S&P (median {po['median_vs_spy_3m_pct']:+.2f}%), beat the S&P "
           f"{po['beat_spy_pct']}% of the time, t {po.get('t')}, {po['bets']} bets from {po['from']} to {po['to']}"
           + (f"; {q.get('n')} quarters of 13F data so far, back to {q.get('oldest')}" if q.get("n") else "") + "."]
    if fc.get("pass"):
        out.append("Funds whose copy record passes the luck check: " + "; ".join(
            f"{x['fund']} ({x['avg_vs_spy_3m_pct']:+.1f}% a bet, t {x['t']}, spread {x['risk_sd_pct']}%, worst {x['worst_bet_pct']:+.1f}%)" for x in fc["pass"]) + ".")
    else:
        out.append(f"No fund's copy record passes the luck check yet (bar {fc.get('bar')}, {fc.get('funds_with_copy_record', 0)} funds with "
                   "8+ bets): the best-looking ones below could be luck.")
    for x in (fc.get("top") or [])[:3]:
        out.append(f"{x['fund']}: {x['avg_vs_spy_3m_pct']:+.1f}% a bet vs the S&P over {x['bets']} bets, t {x['t']}, spread {x['risk_sd_pct']}%, "
                   f"worst bet {x['worst_bet_pct']:+.1f}%: {x['verdict']}.")
    return out


def lines_concepts():
    """The day-trader concepts lab (daytrade_concepts.py): how far the history is, what passes, the best so far."""
    try:
        d = json.load(open(os.path.join(ROOT, "memory", "daytrade_concepts.json")))
    except Exception:
        return ["The day-trader concepts start their nightly runs this week; no results yet."]
    out = [f"{d['trials']} rules tested (family {d['family']}, luck bar {d['bar']}), {d.get('days_cached', 0)} days of 1-minute history "
           f"replayed so far ({d.get('first_day')} to {d.get('last_day')}). "
           + (f"Passing: {', '.join(d['passes'])}; they go to the paper desk, never straight to money." if d.get("passes")
              else "None passes yet.")]
    for b_ in (d.get("best") or [])[:3]:
        out.append(f"{b_['rule']}: {b_['avg_pct_per_day']:+.3f}% a day after costs over {b_['days']} days, t {b_['t']} "
                   f"(halves {b_['older_half']:+.3f} / {b_['newer_half']:+.3f}).")
    return out


def lines_improvements(now):
    """The change log, week by week: is the team improving itself (changelog.py)."""
    try:
        import changelog
        ws = changelog.weeks(now, 6)
    except Exception as e:
        return [f"Change log unreadable ({type(e).__name__})."]
    if not any(sum(w[k] for k in ("tried", "passed", "shipped", "failed", "rolled_back")) for w in ws):
        return ["No improvements logged yet. The Improver runs every evening and on weekends from Dec 2."]
    out = ["Week of: tried / passed / shipped / failed / rolled back."]
    for w in ws:
        out.append(f"{w['week']}: {w['tried']} / {w['passed']} / {w['shipped']} / {w['failed']} / {w['rolled_back']}"
                   + (f". Shipped: {'; '.join(w['shipped_what'][:3])}" if w["shipped_what"] else ""))
    return out


def _world_lines():
    try:
        import worldbrief
        return worldbrief.lines(json.load(open(worldbrief.OUT)))
    except FileNotFoundError:
        return ["The first world brief lands this weekend; its expectations get graded as they come due."]
    except Exception as e:
        return [f"World brief grades unreadable ({type(e).__name__})."]


def _thesis_lines(now, root=None, ret=None, term=None, grades=None):
    """The cycle-bottom thesis (research/thesis/thesis.json, Dec 2 2026), graded like a trade: its milestone and price
    trigger on official prices (a share of the high, no prices), its term-price trigger on Cameco's month-end series, its
    dated tests from the World Brief's grades. ret (daily returns from the high date on), term ({month: $/lb}) and grades
    ({id: right}) are for tests; the report reads them itself."""
    import pandas as pd
    root = root or ROOT
    try:
        th = json.load(open(os.path.join(root, "research", "thesis", "thesis.json")))
    except FileNotFoundError:
        return ["No thesis on file."]
    except Exception as e:
        return [f"Thesis unreadable ({type(e).__name__})."]
    today = now.date() if isinstance(now, dt.datetime) else now
    made, deadline = pd.Timestamp(th["made"]), pd.Timestamp(th["deadline"])
    m, kills = th["milestone"], th.get("kill") or []
    out = [f"The claim (made {th['made']}, odds about {round(100 * float(th.get('odds') or 0.5))}%): {th['claim']}"]
    events = []  # (date, "hit" | "kill", what)
    try:
        if ret is None:
            import officialdaily
            ret = officialdaily.load([m["ticker"]], m["high_date"], None, "ret")[m["ticker"]]
        p = (1 + ret.dropna()).cumprod()
        p = p / p.iloc[0]  # the first session is the high date: shares of that close
        since = p[(p.index > made) & (p.index <= deadline)]
        line = (f"Where it stands: {m['ticker']} at {p.iloc[-1]:.0%} of its {m['high_date']} high (the claim needs "
                f"{m['at_least']:.0%} by {th['deadline']}")
        k = next((x for x in kills if x.get("kind") == "below_share_of_high"), None)
        line += f"; the kill line is {k['share']:.1%})." if k else ")."
        if len(since):
            line += f" Since the thesis was made: best {since.max():.0%}, lowest {since.min():.0%}."
            hit = since[since >= m["at_least"]]
            if len(hit):
                events.append((hit.index[0], "hit", f"{m['ticker']} reached {m['at_least']:.0%} of its high on {hit.index[0].date()}"))
            if k:
                low = since[since < k["share"]]
                if len(low):
                    events.append((low.index[0], "kill", f"{k['what']} on {low.index[0].date()}"))
        else:
            line += " No session since the thesis was made yet."
        out.append(line)
    except Exception as e:
        out.append(f"Prices unreadable ({type(e).__name__}).")
    k = next((x for x in kills if x.get("kind") == "term_below"), None)
    try:
        if term is None:
            term = (json.load(open(os.path.join(root, "memory", "intel", "uranium_price.json"))).get("long_term") or {})
        if term:
            last = max(term)
            out.append(f"Uranium term price (Cameco, month-end): ${term[last]:.2f}/lb for {last}"
                       + (f" (kill line ${k['usd_lb']:.0f})." if k else "."))
            if k:
                for mo in sorted(x for x in term if x >= th["made"][:7]):
                    if term[mo] < k["usd_lb"]:
                        events.append(((pd.Timestamp(mo + "-01") + pd.offsets.MonthEnd(0)), "kill", f"{k['what']} ({mo})"))
                        break
    except Exception as e:
        out.append(f"Term price unreadable ({type(e).__name__}).")
    try:
        if grades is None:
            g = json.load(open(os.path.join(root, "research", "world", "grades.json")))
            g = g.get("items") if isinstance(g, dict) else g
            grades = {x["id"]: x for x in (g or []) if isinstance(x, dict) and x.get("id")}
        exp = json.load(open(os.path.join(root, "research", "world", "expectations.json")))
        due = {x["id"]: (x.get("fact") or {}).get("deadline") for x in (exp.get("items") if isinstance(exp, dict) else exp) or []
               if isinstance(x, dict) and x.get("id")}
    except Exception:
        grades, due = grades or {}, {}
    parts = []
    for t in th.get("tests") or []:
        gr = grades.get(t["id"])
        r = gr.get("right") if isinstance(gr, dict) else gr
        parts.append(f"{t['name']}: " + ("right" if r is True else "wrong" if r is False else f"pending (due {due.get(t['id'], '?')})"))
        if r is False:
            for k in kills:
                if k.get("kind") == "test_wrong" and k.get("test") == t["id"]:
                    when = pd.Timestamp((gr.get("graded") if isinstance(gr, dict) else None) or str(today))
                    events.append((when, "kill", k["what"]))
    if parts:
        out.append("Dated tests: " + "; ".join(parts) + ".")
    h = th.get("history_check") or {}
    if h:
        out.append(f"History check: {h.get('paid')} of {h.get('similar')} similar falls since 2016 ({h.get('episodes_paid')} of "
                   f"{h.get('episodes')} names) got back to 75% of their high within 7 months with the term price rising; the "
                   "2011-2015 bust years aren't in it yet.")
    if th.get("core"):
        out.append(f"Core holding: {th['core']}.")
    events.sort(key=lambda x: x[0])
    first = events[0] if events else None
    if first and first[1] == "hit":
        status = f"Status: Right. {first[2]}."
    elif first:
        status = f"Status: Wrong. {first[2]}."
    elif pd.Timestamp(today) > deadline:
        status = f"Status: Wrong. The deadline ({th['deadline']}) passed without the milestone."
    else:
        status = "Status: open."
    return out + [status]


def _galapagos_lines(st, now):
    """The Galápagos, computed by code: the gates, births this week, the islands' records (shadow until phase 2), the AI
    islands' cost against what they made, crowding, the Kraken, and the lab's trial count and luck bar."""
    try:
        import islands
        v = (st.get("galapagos") or {}).get("view") or {}
        if not v.get("islands"):
            return ["The lab's first evening hasn't run yet."]
        out = []
        g = v.get("gates") or {}
        names = {"phase2": "Phase 2 (code islands on the lab account)", "ai": "the AI islands", "kraken": "the Kraken's first live pick"}
        out.append("Gates: " + "; ".join(f"{names[k]}: " + (f"started {x.get('since')}" if x.get("open") else f"in shadow, waiting on: {x.get('waiting_on') or 'its first check'}")
                                          for k, x in g.items() if k in names) + ".")
        wk = str((now.date() - __import__("datetime").timedelta(days=7)))
        born = [x for x in v["islands"] if (x.get("born") or "") >= wk and x.get("kind") != "founder"]
        if born:
            out.append(f"Born this week: {len(born)}: " + ", ".join(x["name"] for x in born[:10]) + ".")
        live = sorted([x for x in v["islands"] if x.get("trades") and x.get("ret_pct") is not None], key=lambda x: -x["ret_pct"])
        if live:
            out.append("Best records after costs: " + "; ".join(f"{x['name']} {x.get('ret_pct'):+.1f}% over {x['trades']} trades"
                                                          f"{' (fog)' if x.get('fog') else ''}" for x in live[:5] if x.get("ret_pct") is not None) + ".")
        ai = [x for x in v["islands"] if x.get("kind") == "ai"]
        if ai:
            out.append("AI islands, cost against value: " + "; ".join(f"{x['name']}: {x.get('ret_pct') if x.get('ret_pct') is not None else 0:+.1f}%, "
                                                                     f"AI cost ${x.get('cost_usd') or 0:.2f}" for x in ai) + ".")
        if v.get("crowding"):
            out.append("Crowding (counted once): " + "; ".join(f"{t}: {len(ids)} holders" for t, ids in v["crowding"].items()) + ".")
        k = v.get("kraken") or {}
        out.append(f"The Kraken: {k.get('labels') or 0} labeled signals (its model needs {k.get('min_labels', 60)}), "
                   f"{k.get('shadow_sessions') or 0} sessions in shadow, {k.get('live_bets') or 0} live picks. History test: "
                   f"{(k.get('history') or {}).get('why') or 'not run yet'}.")
        out.append(f"The lab's trial count: {v.get('trials')}; today's luck bar: {v.get('bar')}.")
        try:  # against the S&P 500: the same table as the page (vsmarket.py)
            f = lambda x, u="": "n/a" if x is None else f"{x:+.2f}{u}"
            rows = [r for r in (v.get("vs") or {}).get("rows") or [] if r.get("ret_pct") is not None]
            rows += [{"name": i["name"].split(" of ")[0] if i["kind"] != "ai" else f"{str(i.get('slot')).replace('_', ' ')} AI", **i["vs"]}
                     for i in v["islands"] if i.get("vs")]
            if rows:
                out.append("Against the S&P 500 (lead in percentage points; today, this month, since it started; weeks it beat the S&P):")
                for r in rows[:1] + sorted(rows[1:], key=lambda r: -(r.get("vs_since") or 0))[:12]:
                    out.append(f"  {r['name']}: return {f(r.get('ret_pct'), '%')}; {f(r.get('vs_today'))}, {f(r.get('vs_month'))}, "
                               f"{f(r.get('vs_since'))}; {str(r['weeks_beat']) + ' of ' + str(r['weeks']) if r.get('weeks') else 'no full week yet'}")
            rec = (v.get("vs") or {}).get("records") or {}
            held = [r for r in rec.get("rows") or [] if r.get("record")]
            if held:
                out.append("Records to beat: " + "; ".join(f"{r['label']} {r['record']['value']} ({r['record']['holder']}, {r['record']['set']})" for r in held) + ".")
            elif rec.get("first_set"):
                out.append(f"Records to beat: the first ones are set on {rec['first_set']}, at the month's end.")
        except Exception as e:
            out.append(f"S&P comparison unreadable ({type(e).__name__}).")
        return out
    except Exception as e:
        return [f"Galápagos unreadable ({type(e).__name__})."]


def _econ_lines():
    try:
        import econ
        return econ.lines(json.load(open(econ.OUT)))
    except FileNotFoundError:
        return ["The econometrics run Saturdays at 6 AM; the first results land here next week."]
    except Exception as e:
        return [f"Econometrics unreadable ({type(e).__name__})."]


def _claim_lines(now):
    try:
        import factcheck
        return factcheck.lines(now.date())
    except Exception as e:
        return [f"Claim checks unreadable ({type(e).__name__})."]


def _event_lines():
    try:
        import events
        return events.score_lines()
    except Exception as e:
        return [f"Event grades unreadable ({type(e).__name__})."]


def _web_lines(st, now):
    """Our data first, web search last (Dec 2): how often the team answered from our own data, how often it needed the
    web (each one a data gap for the missing-data hunt), and how many questions went to the Hunter instead."""
    try:
        days = ((st.get("web_gate") or {}).get("days") or {})
        week = [d for k, d in days.items() if k >= str(now.date() - __import__("datetime").timedelta(days=6))]
        if not week:
            return ["No web-capable questions yet this week (the data-first rule started Dec 2)."]
        tot = {k: sum(d.get(k, 0) for d in week) for k in ("asked", "ours", "web", "searches", "gaps", "hunter")}
        lines = [f"{tot['asked']} questions could have used the web; {tot['ours']} were answered from our own data, {tot['web']} "
                 f"needed a web look-up ({tot['searches']} searches, about ${tot['searches'] * 0.01:.2f}), and {tot['hunter']} "
                 f"research question{'' if tot['hunter'] == 1 else 's'} went to the Hunter instead of paid searches. Each fact we lacked is a data gap "
                 f"({tot['gaps']} this week) that the missing-data hunt tries to source, so next time it's in our data."]
        rec = (st.get("web_gate") or {}).get("recent") or []
        if rec:
            lines.append("Latest facts we had to look up: " + "; ".join(f"{r['role']}: {', '.join(r['need'])[:90]}" for r in rec[-4:]) + ".")
        g = (st.get("data_gaps") or {})
        if isinstance(g, dict) and g:
            lines.append("Data gaps now: " + ", ".join(f"{v} {k}" for k, v in list(g.items())[:5] if isinstance(v, (int, float))) + ".")
        return lines
    except Exception as e:
        return [f"Data-first record unreadable ({type(e).__name__})."]


def _twin_lines(st):
    try:
        import twin
        return twin.lines(st.get("twin"))
    except Exception as e:
        return [f"Twin unreadable ({type(e).__name__})."]


def saturday(st, cfg, now, post=None, notify=None, docs=None):
    """Saturdays from 9 AM, once. Returns the page path."""
    if now.weekday() != 5 or now.time() < dt.time(9, 0) or (st.get("flags") or {}).get(f"saturday_report:{now.date()}"):
        return None
    st.setdefault("flags", {})[f"saturday_report:{now.date()}"] = True
    bt, lv = backtest(), live(st)
    st["scoreboard_live"] = lv
    sections = [
        {"title": "The scoreboard: live paper", "paragraphs": lines_live(lv)},
        {"title": "The scoreboard: backtest (today's rules, official prices)", "paragraphs": lines_backtest(bt) or ["Not computed yet."]},
        {"title": "What we missed this week", "paragraphs": week_misses(now.date())},
        {"title": "Were the skips right?", "paragraphs": lines_skips(st.get("skip_grades"))},
        {"title": "Exit test (rebound setups)", "paragraphs": lines_exits()},
        {"title": "Big money (13F funds): would copying them have paid?", "paragraphs": lines_funds(st.get("players"))},
        {"title": "Day-trader concepts as tested rules", "paragraphs": lines_concepts()},
        {"title": "Getting better: what the team changed, week by week", "paragraphs": lines_improvements(now)},
        {"title": "The aggressive twin vs our careful book", "paragraphs": _twin_lines(st)},
        {"title": "What moved our stocks, and what leads what", "paragraphs": _econ_lines()},
        {"title": "The world brief: did the team's common sense hold up?", "paragraphs": _world_lines()},
        {"title": "The cycle-bottom thesis: a view, graded like a trade", "paragraphs": _thesis_lines(now)},
        {"title": "The Galápagos: the lab, its gates and the Kraken", "paragraphs": _galapagos_lines(st, now)},
        {"title": "Event cards: did the team's odds hold up?", "paragraphs": _event_lines()},
        {"title": "Your claims, checked: how often the team corrected you", "paragraphs": _claim_lines(now)},
        {"title": "Our data first: what we had to look up", "paragraphs": _web_lines(st, now)},
        {"title": "How each agent developed", "paragraphs": ["Agent notebooks, weekly grades and version history start the week of "
                                                             "Dec 7; the first development report is Saturday, Dec 12."]},
    ]
    stats = []
    if lv:
        stats = [{"value": f"{lv['account']['total_pct']:+.1f}%", "label": f"our paper account since {lv['since']}",
                  "tone": "pos" if lv["account"]["total_pct"] >= 0 else "neg"},
                 {"value": f"{(lv['hold_1x_sp500']['total_pct'] or 0):+.1f}%", "label": "just holding the 1x S&P fund"}]
    note = {"headline": "The desk's Saturday report",
            "summary": "Computed by code, not written by an agent: our account against just holding the S&P, where the money came from, "
                       "and what we missed.", "stats": stats, "sections": sections}
    import weekly
    out_dir = docs or os.path.join(ROOT, "docs", "weekly")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"desk-{now.date()}.html")
    open(path, "w").write(weekly.render(note, now.date()))
    st["saturday_report"] = {"date": str(now.date()), "page": f"weekly/desk-{now.date()}.html"}
    head = lines_live(lv)[0] if lv else "Saturday report is up."
    if post:
        post(head + f" Full report: weekly/desk-{now.date()}.html", [])
    if notify:
        notify("Saturday report", head)
    return path
