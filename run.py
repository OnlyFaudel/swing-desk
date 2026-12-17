"""Swing Desk v7: PATIENT LEVELS. One simple rule, everything else is preparation around it.

THE RULE: put a buy order just above the nearest support level, leave it there up to 5 sessions, sell at the
next resistance, at the stop just under the support, or after 3 days. (2.8 years of hourly data: positive
in BOTH halves on 19 of 20 stocks; t > 3 out of sample. See research/.)

THE PREPARATION:
  weekly   rank a 20-stock watchlist by how the rule has worked on each lately; trade the top 4 + CCJ
  morning  intel brief, agents' read, options radar, re-place resting orders and stops
  all day  scan for new levels, keep the closest-to-filling setups armed, take profits, guards
  close    time exits, shadow setups
  evening  review, memory, post-mortems; Fridays: strategist, auditor, learning loop

  python run.py loop --minutes 13 | daemon | once [--force-morning --force-close --force-review --force-rank]
  python run.py test-notify | test-agents | test-broker
"""
import sys, json, math, os, re, time, traceback, datetime as dt
import urllib.request

import bootguard  # first: new code that keeps crashing at start, or whose first cycles all fail, is rolled back (Dec 1)
bootguard.boot()
import secrets_guard  # keys and private values never reach a log, the feed, the saves or the page (Nov 30)
secrets_guard.install()
import pricepublic  # raw prices never reach the public repo or the page (Dec 3)
import pushpolicy  # high priority only for what Faudel must act on; the night's pushes wait for one morning push (Dec 5)
os.environ["PYTHONPATH"] = os.pathsep.join(  # the bot's own Python jobs load sitecustomize.py, which does the same for them
    [os.path.dirname(os.path.abspath(__file__))] + [x for x in os.environ.get("PYTHONPATH", "").split(os.pathsep) if x])

import jobguard  # no restart while data jobs run (Nov 30)
import keycheck  # every key tested on a real request after each start (Dec 1)
import sizing  # earned sizing: tiers from the graded record and the luck bar, hard caps (Dec 1)
import jackpot  # thesis bets with a fixed maximum loss, paper only, fed by the licensing calendar (Dec 1)
import tiingo  # prices before 2016 for the 2011-2020 core test; VM-only storage, never the repo or the page (Dec 1)
import misses  # the daily misses review and the page check: what we missed, and where each miss goes (Dec 1)
import callskill  # every graded call against its field and the base rate, in shadow (Dec 8: Blueprint item 1)
import scoreboard  # the honest scoreboard (account vs just holding the S&P, where the money came from) and the Saturday report (Dec 1)
import changelog  # every improvement tried, shipped, failed or rolled back; a short post every evening (Dec 1)
import twin  # the aggressive twin: every trade at the rule's own size, no caps, scored against our book weekly (Dec 1)
import preopen  # the evening post before each trading day: conditions, press or back off, what we improve next (Dec 1)
import econ  # Saturdays: each stock's moves split by factor, what leads what, broken relationships (Dec 1)
import worldbrief  # the weekly world brief's expectations, graded as they come due (Dec 1)
import events  # the official event calendar, a tested card for every event, odds registered and graded (Dec 2)
import factcheck  # house rule: every claim of Faudel's checked against official sources before the team answers (Dec 2)
import agentclock  # every agent's schedule and last check on its card; a missed schedule alerts Faudel and the Improver (Dec 2)
import syncguard  # saves that survive a history rewrite: never rebase or merge onto a rewritten history (Dec 2)
import datarepo  # the price files live in the private repo swing-desk-data (Dec 2)
import gate, signals, feed, shadow, options_rec, inbox, research_lab, desk_memory, collector, reactors, archive, discovery, dossier, jobs, peers, world, uprice, congress, price_events, people, notes, plant, optspec, sput, catalysts, redteam, earnings, weekly, weather, shocks, licenses, deals, radarlog, watchdog, recent, judgment, afterhours, market, news, intel, account, learning, ops, memory, patient, broker as brk, dashboard, darwin, teambook, pattern_lab, social, radar, ratekeeper, vault, ledger, bigdata, egress, hunt, failures, conditions, bench, playbook, sector_map, nonnews, datagaps, evolution, holders13f, players, mechanics
from agents import Desk, Budget, MOCK

ROOT = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(ROOT, "config.json")))
STATE_PATH = os.path.join(ROOT, "state.json")
T = []          # this week's lineup (set every cycle from state["active"])
BROKER, DESK = {}, {}
LAST = {}        # the last full cycle's price history, for the news ticks between cycles at night


# ======================================================================= plumbing
def unleashed():
    """Paper-only freedom: true unless the broker is a LIVE account (then every limit is back on)."""
    b = BROKER.get("b")
    return bool(CFG.get("paper_unleashed", {}).get("enabled")) and not (b and b.name.upper().endswith("LIVE"))


def ntfy_topic():
    """Accepts the bare name or a pasted link like https://ntfy.sh/name; strips spaces."""
    t = (os.environ.get("NTFY_TOPIC") or "").strip()
    for pre in ("https://", "http://", "ntfy.sh/"):
        if t.startswith(pre):
            t = t[len(pre):]
    return t.strip("/ ") or None


NOTIFY_ERR = []


def _push(title, body, tags="chart_with_upwards_trend", priority="default"):
    """One phone push through ntfy. Nothing in mock runs or without a topic. True when it went out."""
    topic = ntfy_topic()
    if not topic or MOCK:
        return False
    try:
        h = {"Title": title.encode("ascii", "ignore").decode(), "Tags": tags, "Priority": priority}
        if os.environ.get("NTFY_TOKEN", "").strip():  # your own ntfy account: limits are yours, not the shared GitHub machine's
            h["Authorization"] = "Bearer " + os.environ["NTFY_TOKEN"].strip()
        req = urllib.request.Request(f"https://ntfy.sh/{topic}", data=body.encode(), headers=h)
        urllib.request.urlopen(req, timeout=15)
        return True
    except Exception as e:
        print("notify failed", e)
        NOTIFY_ERR.append(str(e))
        return False


def notify(title, body, tags="chart_with_upwards_trend", priority="default", who=None, act=False, direct=False, solo=False):
    """A post on the page, and a phone push under the push policy (pushpolicy.py, Dec 5): high priority only with act=True
    (Faudel has to do something); at night everything else waits for ONE morning push, except the answer to a post he just
    sent (direct=True). solo=True: when it waits, it goes out in the morning as its own push (his own reminders)."""
    title, body = secrets_guard.scrub(str(title)), secrets_guard.scrub(str(body))
    print(f"[notify] {title} | {body}")
    w = who or feed.who_for_title(title)
    feed.post(w, body, [t for t in T if t in f"{title} {body}"], kind="alert", title=title)
    feed.say(w, f"{title}. {body}", outcome=True)
    if not ntfy_topic() or MOCK:
        return
    if not (act or direct):
        try:
            now = market.now_et()
            if pushpolicy.quiet(now, CFG.get("notify")):
                pushpolicy.hold(title, body, now, solo=solo)
                return
        except Exception as e:  # can't keep it for the morning: send it now rather than lose it
            print("push hold failed", type(e).__name__, str(e)[:120])
    _push(title, body, tags, pushpolicy.level(priority, act))


def push_flush(now):
    """When the night is over: everything that waited goes out as one push (pushpolicy.flush)."""
    return pushpolicy.flush(now, CFG.get("notify"), lambda t, b: _push(t, b, tags="sunrise", priority="default"))


def notify_once(st, key, title, body, act=False):
    k = f"{key}:{dt.date.today()}"
    if not st["flags"].get(k):
        st["flags"][k] = True
        notify(title, body, tags="warning", act=act or pushpolicy.needs_act(key))


def load_state():
    if os.path.exists(STATE_PATH):  # raw prices live in the private repo since Dec 3 (pricepublic.py)
        return pricepublic.load_private(json.load(open(STATE_PATH)))
    return {"created": str(dt.date.today()), "book": account.new_book(CFG["capital_cap"]), "flags": {},
            "benchmark": {"shares": None, "equity": []}, "pending_meta": {}, "armed": {}, "candidates": {},
            "setup_log": [], "cooldown": {}, "news_feed": [], "reviews": [], "audits": [], "brief": {}, "morning": {},
            "orders_log": [], "active": list(CFG["always_include"]), "ranking": {}}


def save_state(st):
    feed.flush(st)
    tmp = STATE_PATH + ".tmp"
    import secrets_guard  # the repo and the page are public: no key or private value is ever written (Nov 30 EIA leak)
    pub, priv = pricepublic.split(st)  # and no raw prices (Dec 3): last_prices and spark go to the private repo
    pub.update(pricepublic.view(st))   # what the page shows instead: percentages and our own positions' marks
    pricepublic.save_private(priv)
    with open(tmp, "w") as fh:
        fh.write(secrets_guard.scrub(json.dumps(pub, indent=1, default=str)))
    os.replace(tmp, STATE_PATH)


def log_order(st, o, note):
    st["orders_log"].append({"time": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "symbol": o.get("symbol"),
                             "side": o.get("side"), "kind": o.get("kind"), "qty": o.get("qty"), "price": o.get("price"),
                             "status": o.get("status"), "note": note})
    del st["orders_log"][:-300]


def tcfg(st):
    c = news.ticker_cfg(CFG, T, st.setdefault("cache", {}))
    try:  # plus the searches the radar learned from its blind spots (radar.py)
        return radar.merge(c, st)
    except Exception as e:
        print("radar merge", e)
        return c


def traded(st):
    """Tickers the bot must manage: this week's lineup plus anything still held or armed."""
    held = [t for t, l in st["book"]["lots"].items() if any(l.get(k, {}).get("qty", 0) > 1e-6 for k in ("trade", "panic", "auto"))]
    return list(dict.fromkeys(T + held + list(st["armed"])))


def park_ticker(st):
    """The fund idle cash sits in right now (whatever holds a 'park' lot), else today's target."""
    for t, l in st["book"]["lots"].items():
        if (l.get("park") or {}).get("qty", 0) > 1e-6:
            return t
    return park_target(st)


def park_target(st):
    """Smart parking (research 2026-11-24, park_trend_leverage, real SSO prices 2007-2026): 2x S&P fund (SSO) while the
    S&P is above its 200-day average, T-bill fund (SGOV) while below. 13.0%/yr vs 10.5% for plain SPY, worst drop -40% vs -55%,
    better in both 2007-18 and 2019-26. mode 'spy' keeps the old behaviour."""
    cfg = CFG.get("parking", {})
    if cfg.get("mode") != "trend_2x":
        return cfg.get("ticker", "SPY")
    tr = st.get("park_trend") or {}
    return cfg.get("up_ticker", "SSO") if tr.get("above", True) else cfg.get("down_ticker", "SGOV")


def spy_px(st, t=None):
    t = t or park_ticker(st)
    live = market.LIVE.get(t)
    return (live[0] if live and time.time() - live[1] < 600 else None) or (st.get("last_prices") or {}).get(t)


def free_cash(st, today):
    pend = st.get("pending_buys") or {}
    for k in [k for k, v in pend.items() if v.get("t", "") < str(today)]:  # never-filled orders stop counting the next day
        pend.pop(k, None)
    book = st["book"]
    account.settled_cash(book, today)  # drops settled entries
    settled = book["cash"] - sum(a for a, d in book["unsettled"] if d > str(today))  # NOT floored at $0: an overdraft must show
    return settled - sum(a.get("dollars", 0) for a in st["armed"].values()) \
        - sum(v.get("usd", 0) for v in pend.values())


def spendable(st, today):
    """Cash we can put into a trade right now: free cash plus the parked S&P shares (sold on demand)."""
    pt = park_ticker(st)
    px = spy_px(st, pt)
    return free_cash(st, today) + (account.park_value(st["book"], {pt: px}) if px else 0)


# ======================================================================= execution trader (code)
class Exec:
    def __init__(self, st, br):
        self.st, self.br = st, br

    def ensure_cash(self, need):
        """Idle money sits in the S&P (SPY). When a trade needs it, sell just enough SPY first."""
        today = market.now_et().date()
        short = need - free_cash(self.st, today)
        pt = park_ticker(self.st)
        L = self.st["book"]["lots"].get(pt, {}).get("park", {})
        px = spy_px(self.st, pt)
        if short <= 0 or not L.get("qty") or not px:
            return
        qty = min(L["qty"], round(short * 1.01 / px, 6))
        try:
            log_order(self.st, self.br.market_sell(pt, qty, px, "pkx"), f"sold ${qty * px:.0f} of parked {pt} to fund a trade")
            time.sleep(0 if self.br.name == "sim" else 2)
            process_fills(self.st, self.br, self, today)
        except Exception as e:
            ops.note_reject(self.st, CFG, notify, f"SPY parking sale: {e}")

    def earned(self, t, notional, price, meta):
        """Earned sizing (sizing.py): the setup's tier and the hard caps decide what this buy may use."""
        today_ = market.now_et().date()
        lp = {**(self.st.get("last_prices") or {}), **({t: price} if price else {})}
        eq_ = account.equity(self.st["book"], lp)
        setup = meta.get("setup")
        want, sz = sizing.allow(self.st, setup, t, notional, eq_, lp, today_, CFG)
        if not sz:
            return notional, meta
        meta = {**meta, "sizing": sz}
        if sz["cuts"] and not self.st["flags"].get(f"sizecut:{setup}:{today_}"):  # once per setup a day (baskets buy 3-10 names)
            self.st["flags"][f"sizecut:{setup}:{today_}"] = True
            name = (sizing.SETUPS.get(setup) or {}).get("name", setup)
            feed.post("risk", f"{t} {name}: the rule wanted ${notional:.0f}; it has earned ${want:.0f} "
                      f"({'; '.join(sz['cuts'])}). Record: {sz['bets']} graded bets, t {sz['t']} vs its luck bar {sz['bar']}.",
                      [t], kind="decision")
        return want, meta

    def keep_total(self, t, notional, price):
        """Single stocks + the parked S&P fund stay within parking.max_total_pct overnight: sell fund shares first."""
        pc = CFG.get("parking") or {}
        pt = park_ticker(self.st)
        if not pc.get("max_total_pct") or pt != pc.get("up_ticker", "SPY"):
            return  # T-bills (below the S&P 200-day) are cash, not market risk
        L = self.st["book"]["lots"].get(pt, {}).get("park", {})
        px = spy_px(self.st, pt)
        if not L.get("qty") or not px:
            return
        lp = {**(self.st.get("last_prices") or {}), **({t: price} if price else {}), pt: px}
        eq_ = account.equity(self.st["book"], lp)
        over = sizing.fund_excess(self.st, lp, eq_, notional, L["qty"] * px, CFG)
        if over < 1:
            return
        qty = min(L["qty"], round(over * 1.01 / px, 6))
        try:
            log_order(self.st, self.br.market_sell(pt, qty, px, "pkx"),
                      f"sold ${qty * px:.0f} of parked {pt}: stocks + the S&P fund stay within {pc['max_total_pct']}% overnight")
            time.sleep(0 if self.br.name == "sim" else 2)
            process_fills(self.st, self.br, self, market.now_et().date())
        except Exception as e:
            ops.note_reject(self.st, CFG, notify, f"parking trim {pt}: {e}")

    def buy_limit(self, t, qty, limit, tag, meta, note):
        self.ensure_cash(qty * limit)
        # same hard rule as market buys (2026-11-29 audit): never spend more than our own free cash. The paper broker
        # lends money, so on Nov 24 the book went $353 negative; a live cash account would just reject the order.
        have = free_cash(self.st, market.now_et().date())
        if qty * limit > have + 0.5:
            if have >= 5 and limit > 0:
                feed.post("exec", f"{t}: limit buy wanted ${qty * limit:.0f}, only ${have:.0f} of our own money is free, so it's "
                          f"${have:.0f}.", [t], kind="alert")
                qty = round(have / limit, 6)
            else:
                feed.post("exec", f"{t}: limit buy skipped ({note}); no free cash of our own (${have:.0f}).", [t], kind="alert")
                return None
        try:
            o = self.br.limit_buy(t, qty, limit, tag)
        except Exception as e:
            ops.note_reject(self.st, CFG, notify, f"{t} {tag}: {e}")
            return None
        ops.note_order(self.st, CFG, notify)
        self.st["pending_meta"][o["client_id"]] = meta
        log_order(self.st, o, note)
        return o

    def _twin_alone(self, t, usd, price, tag, meta):
        """Our book takes nothing (caps, the PM's stance, no free cash): the aggressive twin takes the trade alone."""
        if usd and tag not in ("pk", "pkx", "prr"):
            try:
                twin.solo_buy(self.st, t, usd, price, meta, tag, market.now_et().date())
            except Exception as e:
                print("twin alone", type(e).__name__, str(e)[:100])

    def buy_market(self, t, notional, price, tag, meta, note):
        if tag not in ("pk", "pkx", "prr") and meta is not None and "twin_usd" not in meta:  # the twin's size: the rule's own (twin.py)
            meta = {**meta, "twin_usd": round(float(notional), 2)}
        rule_usd_ = (meta or {}).get("twin_usd")
        if tag in ("au", "pr") and (meta or {}).get("setup") in judgment.JUDGED:  # the PM's daily stance on this strategy
            today_ = market.now_et().date()
            rule_usd = notional
            notional, why = judgment.apply(self.st, meta["setup"], t, notional, price, today_)
            if abs(notional - rule_usd) > 0.01:
                meta = {**meta, "rule_usd": round(rule_usd, 2), "judged": round(notional / rule_usd, 2), "judged_why": why}
                feed.post("pm", f"{t} {judgment.NOTES[meta['setup']]['name']}: the rule says ${rule_usd:.0f}; I'm doing "
                          + (f"${notional:.0f}" if notional >= 5 else "nothing today") + f". Why: {why or 'today stance'}. "
                          "This override gets scored against the plain rule.", [t], kind="decision")
            if notional < 5:
                self._twin_alone(t, rule_usd_, price, tag, meta)
                return None
        if tag not in ("pk", "prr") and not (meta or {}).get("anchor") and not (meta or {}).get("sized"):
            notional, meta = self.earned(t, notional, price, meta or {})
            if notional < 5:
                self._twin_alone(t, rule_usd_, price, tag, meta)
                return None
        if price and meta and tag != "pk":  # the price the rule saw, so the scoreboard can measure slippage
            meta = {**meta, "signal_px": round(float(price), 4)}
        if tag != "pk":
            self.keep_total(t, notional, price)
            self.ensure_cash(notional)
        # hard $1,000 rule: the broker paper account holds $100k, so it would happily lend us money. Our own books decide.
        have = free_cash(self.st, market.now_et().date())
        if notional > have + 0.5:
            if have >= 5:
                feed.post("exec", f"{t}: wanted ${notional:.0f}, only ${have:.0f} of our own money is free, so buying ${have:.0f}.", [t], kind="alert")
                notional = have
            else:
                feed.post("exec", f"{t}: skipped ({note}); no free cash of our own (${have:.0f}) and nothing left to sell from parking.", [t], kind="alert")
                self._twin_alone(t, rule_usd_, price, tag, meta)
                return None
        try:
            o = self.br.market_buy(t, notional, price, tag)
        except Exception as e:
            ops.note_reject(self.st, CFG, notify, f"{t} {tag}: {e}")
            return None
        ops.note_order(self.st, CFG, notify)
        self.st["pending_meta"][o["client_id"]] = meta
        if tag != "pk":  # hold the money until the fill shows up in our books (process_fills releases it)
            self.st.setdefault("pending_buys", {})[o["client_id"]] = {"usd": float(notional), "t": str(market.now_et().date())}
        log_order(self.st, o, note)
        return o

    def exit_panic(self, t, price, reason, kind="panic", tag="prx"):
        L = account.lot(self.st["book"], t, kind)
        if L["qty"] <= 1e-6 or L.get("selling") == str(dt.date.today()):
            return
        L["exit_reason"], L["selling"] = reason, str(dt.date.today())
        try:
            log_order(self.st, self.br.market_sell(t, L["qty"], price, tag), reason)
        except Exception as e:
            notify(f"EXIT FAILED {t}", f"{reason}: {str(e)[:150]}", tags="rotating_light", priority="high", act=True)

    def place_stop(self, t, stop):
        L = account.lot(self.st["book"], t, "trade")
        if L["qty"] <= 1e-6:
            return
        for _ in (1, 2):
            try:
                o = self.br.stop_sell(t, L["qty"], stop, "stop")
                L["stop_order"] = o["id"]
                log_order(self.st, o, f"protective stop ${stop:.2f}")
                ops.note_order(self.st, CFG, notify)
                return
            except Exception as e:
                ops.note_reject(self.st, CFG, notify, f"{t} stop: {e}")
                time.sleep(0 if self.br.name == "sim" else 2)
        px_now = market.INTRADAY[t].Close.iloc[-1] if market.INTRADAY.get(t) is not None else None
        if px_now and stop >= px_now * 0.999 and not L.get("stop_moved"):
            L["stop_moved"] = True  # the fill came in at/under the planned stop: honor the risk plan by exiting only if it keeps falling
            new_stop = round(px_now * (1 - CFG.get("min_stop_room_pct", 0.75) / 100), 2)
            notify(f"STOP MOVED {t}", f"Filled below the planned stop ${stop:.2f}; stop set at ${new_stop:.2f} instead of dumping at the market.", tags="warning")
            L["stop"] = new_stop
            return self.place_stop(t, new_stop)
        notify(f"STOP FAILED {t}: exiting", f"Could not place a stop at ${stop:.2f} twice, so the trade is being closed.",
               tags="rotating_light")
        px = market.INTRADAY[t].Close.iloc[-1] if market.INTRADAY.get(t) is not None else L["stop"]
        self.exit_trade(t, px, "no stop could be placed")

    def exit_trade(self, t, price, reason, tag="exit"):
        L = account.lot(self.st["book"], t, "trade")
        if L["qty"] <= 1e-6:
            return
        if L.get("stop_order"):
            self.br.cancel(L["stop_order"])
            time.sleep(0 if self.br.name == "sim" else 1.5)
        L["exit_reason"] = reason
        try:
            o = self.br.market_sell(t, L["qty"], price, tag)
            log_order(self.st, o, reason)
        except Exception as e:
            notify(f"EXIT FAILED {t}", f"{reason}: {str(e)[:150]}", tags="rotating_light", priority="high", act=True)


# ======================================================================= fills + learning
def process_fills(st, br, ex, today):
    fills = br.sync(market.INTRADAY) if br.name == "sim" else br.sync()
    book = st["book"]
    for f in fills:
        meta = st["pending_meta"].pop(f.get("client_id"), None)
        (st.get("pending_buys") or {}).pop(f.get("client_id"), None)
        tag = account.tag_of(f.get("client_id"))
        qty_before_ = account.lot(book, f["symbol"], twin.kind_of(tag))["qty"]
        rec = account.apply_fill(book, f, today, meta)
        try:  # the aggressive twin makes the same trade at the rule's own size (twin.py)
            twin.on_fill(st, f, meta, tag, qty_before_, today, account.equity(book, st.get("last_prices") or {}))
        except Exception as e:
            print("twin fill", type(e).__name__, str(e)[:100])
        if tag == "pl" and f["side"] == "buy":
            st["armed"].pop(f["symbol"], None)
            st["candidates"].pop(f["symbol"], None)
            L = account.lot(book, f["symbol"], "trade")
            ex.place_stop(f["symbol"], L["stop"])
            if CFG["notify"]["trades"]:
                notify(f"BOUGHT {f['symbol']} at support",
                       f"{f['qty']:.4f} sh @ ${f['fill_price']:.2f} = ${f['qty'] * f['fill_price']:.2f} | stop ${L['stop']:.2f} | "
                       f"target ${L['target']:.2f} | {L.get('why', '')[:90]}", tags="large_blue_circle")
        elif tag == "pr" and f["side"] == "buy" and CFG["notify"]["trades"]:
            L = account.lot(book, f["symbol"], "panic")
            notify(f"BOUGHT {f['symbol']} (panic-day rebound)", f"{f['qty']:.4f} sh @ ${f['fill_price']:.2f} = ${f['qty'] * f['fill_price']:.2f} | "
                   f"sell near the close on {L.get('exit_on')} | {L.get('why', '')[:90]}", tags="zap")
        elif tag.startswith("core") and CFG["notify"]["trades"]:
            notify(f"CORE {f['side'].upper()} {f['symbol']}", f"{f['qty']:.4f} sh @ ${f['fill_price']:.2f}", tags="moneybag")
        if rec and tag == "prg":
            ahb = (st.get("ah_banked") or {}).get(rec["ticker"])
            gb = st.setdefault("gap_banked", {}).get(rec["ticker"])
            if ahb and ahb.get("date") == str(today) and not ahb.get("done"):  # after-hours bank: buy back after tomorrow's open
                ahb["proceeds"], ahb["sold_at"] = round(rec["dollars"] + rec["pnl"], 2), rec["exit"]
                notify(f"BANKED AFTER HOURS {rec['ticker']}", f"Sold at ${rec['exit']:.2f} ({rec['ret']:+.1f}% on this piece). "
                       "Buying back right after tomorrow's open unless the trade is done.", tags="moneybag")
            else:
                if gb:
                    gb["proceeds"] = round(rec["dollars"] + rec["pnl"], 2)
                    gb["sold_at"] = rec["exit"]
                notify(f"BANKED THE JUMP {rec['ticker']}", f"Opened up big, sold at ${rec['exit']:.2f} ({rec['ret']:+.1f}% on this piece). "
                       "Buying back near the close unless the trade is done.", tags="moneybag")
            rec = None
        if tag == "prr" and f["side"] == "buy":
            notify(f"BOUGHT BACK {f['symbol']}", f"{f['qty']:.4f} sh @ ${f['fill_price']:.2f} after banking this morning's jump", tags="repeat")
        if rec:
            if CFG["notify"]["trades"]:
                notify(f"SOLD {rec['ticker']} {'+' if rec['pnl'] >= 0 else ''}{rec['ret']:.1f}%",
                       f"P&L {'+' if rec['pnl'] >= 0 else '-'}${abs(rec['pnl']):.2f} | {rec['why_out']}",
                       tags="green_circle" if rec["pnl"] >= 0 else "red_circle")
            postmortem(st, rec)
            st.setdefault("after_sale", []).append({"ticker": rec["ticker"], "exit": rec["exit"], "date": str(today),
                                                   "pnl": rec["pnl"], "why_out": rec.get("why_out"), "setup": rec.get("setup")})


def postmortem(st, rec):
    desk = DESK.get("d")
    if not (desk and desk.available and CFG["learning"]["postmortems"]):
        return
    try:
        with feed.thread(f"Postmortem {rec['ticker']}: {rec.get('pnl', 0):+.2f} on the trade", [rec["ticker"]], kind="postmortem"):
            feed.say("exec", f"Closing note on {rec['ticker']}: bought ${rec.get('entry', rec.get('entry_price', 0))}, "
                     f"sold ${rec.get('exit', rec.get('exit_price', 0))}, result ${rec.get('pnl', 0):+.2f}. Why did it go this way?")
            pm = desk.postmortem({"trade": rec, "headlines_during_trade": [f["title"] for f in st["news_feed"] if f["ticker"] == rec["ticker"]][-8:],
                              "market_brief": (st.get("morning") or {}).get("macro"), "memory_playbook": memory.playbook(st, rec["ticker"])})
    except Exception as e:
        print("postmortem failed", e)
        return
    entry = {"date": str(dt.date.today()), "ticker": rec["ticker"], "setup": rec["setup"], "pnl": rec["pnl"], "ret": rec["ret"],
             **{k: pm.get(k) for k in ("verdict", "decision_quality", "what_happened", "lesson")}}
    st.setdefault("postmortems", []).append(entry)
    del st["postmortems"][:-150]
    if pm.get("lesson") and str(pm["lesson"]).lower() != "none":
        st.setdefault("lessons", []).append({"date": entry["date"], "kind": "closed_trade", "title": f"{rec['ticker']} trade {rec['pnl']:+.2f}",
                                             "lesson": pm["lesson"], "cause": pm.get("verdict")})
    if CFG["notify"].get("postmortems") and rec["pnl"] < 0:
        notify(f"Why {rec['ticker']} lost: {pm.get('verdict', '?')}", f"{pm.get('what_happened', '')[:180]} Lesson: {pm.get('lesson', 'none')}", tags="mag")


def lessons(st, n=8):
    return [f"{p['ticker']} ({p['verdict']}): {p['lesson']}" for p in st.get("postmortems", [])
            if p.get("lesson") and str(p["lesson"]).lower() != "none"][-n:]


def active_theses(st, t=None):
    out = [th for th in st.get("theses", []) if th.get("status") == "open" and (not t or t in th.get("tickers", []))]
    return [{k: th.get(k) for k in ("tickers", "thesis", "catalyst", "catalyst_date", "direction", "kills", "conviction", "created")} for th in out][-6:]


# ======================================================================= weekly lineup (self-selection)
def weekly_rank(st, force=False):
    wk = "%d-W%02d" % dt.date.today().isocalendar()[:2]
    if st.get("ranking", {}).get("week") == wk and not force:
        return
    import yfshim as yf
    hourly = {}
    for t in CFG["watchlist"]:
        try:
            h = yf.download(t, period="729d", interval="1h", auto_adjust=True, progress=False)
            h.columns = h.columns.get_level_values(0)
            h = h.dropna()
            h.index = h.index.tz_convert("America/New_York")
            hourly[t] = h
        except Exception as e:
            print("rank fetch failed", t, e)
    r = patient.rank_universe(hourly, weeks=CFG["rank_weeks"])
    try:
        dashboard.write_lab(hourly)
    except Exception as e:
        print("lab data failed", e)
    picks = [t for t in r if t not in CFG["always_include"]][:CFG["picks_n"]]
    old = st.get("active", [])
    if CFG.get("lineup_mode") == "fixed":   # the synchronized trio: same three stocks every week
        st["active"] = list(CFG["tickers"])
        st["ranking"] = {"week": wk, "date": str(dt.date.today()), "scores": r, "active": st["active"], "mode": "fixed"}
        if old != st["active"]:
            notify("Lineup", f"The nuclear fuel chain{' (paper: as many trades as setups and cash allow)' if unleashed() else ', 3 trades at a time'}: {', '.join(st['active'])}. "
                   "Practice trades keep running on 52 stocks.", tags="trophy")
        return
    st["active"] = list(CFG["always_include"]) + picks
    st["ranking"] = {"week": wk, "date": str(dt.date.today()), "scores": r, "active": st["active"]}
    notify("This week's lineup", f"{', '.join(st['active'])} (was {', '.join(old) or 'none'}). Top by how Patient Levels "
           f"worked on each over the last {CFG['rank_weeks']} weeks: " +
           ", ".join(f"{t} {v['score']:+.2f}%" for t, v in list(r.items())[:5]), tags="trophy")


# ======================================================================= candidates + arming (the one strategy)
def sessions_after(d0, n):
    """n trading sessions after d0, skipping weekends AND market holidays (Thanksgiving, Christmas...)."""
    try:
        import exchange_calendars as xc
        import pandas as pd
        cal = xc.get_calendar("XNYS")
        start = cal.date_to_session(pd.Timestamp(d0), direction="next")
        return str(cal.sessions_window(start, n + 1)[-1].date())
    except Exception:
        import numpy as np
        return str(np.busday_offset(d0, n, roll="forward"))


def level_memo(st, t, s, today):
    """The same setup, the same day, the price within 2 points of where it was and no new headline on the stock: the Level
    Analyst already judged it, and asking again changed nothing but the bill (Dec 2: about 100 calls a day, mostly
    repeats). Returns (key, news mark, the earlier judgment if it still holds, else {})."""
    try:
        dist_b = round(float(s.get("dist_to_entry_pct") or 0) / 2)
    except (TypeError, ValueError):
        dist_b = 0
    key = f"{s.get('zone')}|{s.get('entry')}|{s.get('stop')}|{s.get('target')}|{dist_b}"
    news = max([f.get("seen") or f.get("ts") or 0 for f in st.get("news_feed") or [] if f.get("ticker") == t] or [0])
    old = (st.get("level_seen") or {}).get(t) or {}
    same = old.get("key") == key and old.get("date") == str(today) and old.get("news") == news and old.get("decision")
    return key, news, (old if same else {})


UNJUDGED = "rules (agents off)"  # the reason on a setup armed by the rules alone, with no Level Analyst


def level_failed(st, t, e, today):
    """The Level Analyst is on but its call failed: the setup waits, it is never armed on the rules alone. Dec 3-4 2026: the
    call crashed on every setup for two sessions (a file mix-up in its context, see desk_memory.OLD), each one was armed as
    "rules (agents off)" (63 setups; on Dec 1-2 the analyst had skipped 178 of 180), 3 filled and all 3 hit their stops,
    and nothing said so but a printed line. Now the failure is logged (once per day and error kind), and the setup is
    asked again at the next scan (no line in the setup log: it was neither taken nor skipped). Returns the reason."""
    why = f"{type(e).__name__}: {e}"[:160]
    try:
        failures.log("error", "the Level Analyst judges every Patient Level setup before it is armed", why,
                     why="level trader failed: no setup is armed without its judgment; asked again at the next scan",
                     tickers=[t], tags=["level"], key=f"level_failed|{today}|{type(e).__name__}", day=today)
    except Exception as e2:
        print("level failure log", e2)
    return f"a support setup is ready, but the Level Analyst's call failed ({type(e).__name__}); not armed without its judgment, asking again at the next scan"


def refresh_candidates(st, desk, data, prices, today, brk_state, force=False):
    """Find a support setup for each lineup stock without a trade; keep it (fixed zone) for up to 5 sessions."""
    P = CFG["patient"]
    now = market.now_et()
    if now.time() > dt.time(*map(int, P["last_entry_time"].split(":"))) and not force:
        return
    book = st["book"]
    hourly = market.fetch_hourly(T)
    paused, b_pct = False, None
    if CFG["sync"].get("pulse_filter"):  # the falling-basket rule (tested 2026-11-23) blocks every level buy while it's on
        try:
            syn = sync_state(st, hourly)
            paused, b_pct = syn.get("pulse_up") is False, syn.get("basket_vs_avg_pct")
        except Exception as e:
            print("pulse check", e)
    for t, c in list(st["candidates"].items()):
        broke = prices.get(t) is not None and prices[t] <= c["stop"]  # price fell through the level: that setup is dead
        rejudge = bool(desk.available and c.get("reason") == UNJUDGED and not broke)  # armed while the analyst was off or failing
        if str(today) > c["valid_until"] or t not in T or broke or rejudge:
            st["candidates"].pop(t)
            if t in st["armed"]:
                ex_cancel(st, t, "expired")
            if rejudge:
                st.setdefault("last_scan", {}).pop(t, None)  # looked at again in this pass, by the analyst this time
            if broke:
                st.setdefault("setup_status", {})[t] = (f"its support at ${c['zone']} broke (now ${prices[t]:.2f}, under the "
                                                        f"${c['stop']} stop), so that setup was dropped; waiting for a new level")
                st.setdefault("last_scan", {}).pop(t, None)
    scans = st.setdefault("last_scan", {})
    for t in T:
        if account.lot(book, t, "trade")["qty"] > 1e-6 or t in st["candidates"]:
            continue
        if time.time() - scans.get(t, 0) < P["scan_minutes"] * 60 and not force:
            continue
        scans[t] = time.time()
        d = market.trading_days_until(market.next_earnings(t))
        why = st.setdefault("setup_status", {})
        if d is not None and 0 <= d <= CFG["no_entry_days_before_earnings"]:
            why[t] = f"earnings in {d} trading day(s), so no new trades until after"
            continue
        if skew_veto(st, t):
            why[t] = "options traders are paying up for crash protection (skew veto), so it sits out"
            continue
        h = hourly.get(t)
        if h is not None and len(h) and h.index[-1].date() == today and now.time() < dt.time(15, 59):
            h = h.iloc[:-1]  # use completed hourly bars only
        s = patient.setup_now(h, {"front": P["front_run_pct"], "pad": P["stop_below_zone_pct"], "rr": P["min_reward_risk"]})
        if not s:
            why[t] = patient.why_no_setup(h)
            continue
        vp = patient.volume_profile(h, s["entry"])
        if vp:
            s["volume"] = vp
            if vp["skip"] and P.get("volume_filter", True):
                why[t] = (f"a level at ${s['zone']} but it sits {'below where most shares traded' if vp['position'] == 'below value' else 'in a thin, low-volume zone'} "
                          "over the last 20 sessions; levels like that averaged nothing in 9,877 practice trades, so it sits out")
                st.setdefault("vp_skipped", []).append({"date": str(today), "ticker": t, **{k: s[k] for k in ("zone", "entry", "stop", "target")}, "vp": vp})
                del st["vp_skipped"][:-200]
                continue
        why[t] = "setup found"
        if paused:  # one plain line instead of an AI call per stock that can only say the same thing (Nov 29: 7 near-identical skips)
            reason = "level buys are paused while the basket is below its 10-day average" + (f" ({b_pct:+.1f}%)" if b_pct is not None else "")
            why[t] = f"a support setup at ${s['zone']} is ready, but {reason}"
            st["setup_log"].append({"date": str(today), "time": market.now_et().strftime("%H:%M"), "ticker": t, **s, "decision": "PAUSED", "reason": reason[:200], "evaluated": False})
            del st["setup_log"][:-500]
            continue
        decision, reason = "ARM", "rules (agents off)"
        lkey, lnews, seen_ = level_memo(st, t, s, today)
        reused = bool(desk.available and seen_)
        asked_ok = False
        if reused:
            decision, reason = seen_["decision"], seen_["reason"]
        elif desk.available:
            try:
                lv = desk.level_trader({t: s}, {"strategy": "Patient Levels: order rests up to 5 sessions, max hold 3 days",
                                                "morning_intel": {k: (st.get("morning") or {}).get(k) for k in ("whale", "crowd", "macro")},
                                                "chart": market.snapshot(data[t], prices[t]), "lessons_from_past_trades": lessons(st),
                                                "research_notebook": research_lab.highlights(st),
                                                "this_stock_recent_events": [e for e in desk_memory.events() if e["ticker"] == t
                                                                             and e["date"] >= str(today - dt.timedelta(days=45))][-6:],
                                                "what_share_offerings_did_before": desk_memory.playbook("offering_dilution", list(T)),
                                                "desk_memory_playbook": memory.playbook(st, t), "active_theses": active_theses(st, t),
                                                "everything_we_know": dossier.for_agent(t), "discoveries": discovery.brief(5),
                                                "recent_headlines": [f["title"] for f in st["news_feed"] if f["ticker"] == t][-8:]})
                v = (lv.get("setups") or {}).get(t, {})
                said = str(lv.get("say") or "")
                d0 = v.get("decision") or lv.get("decision") or ("SKIP" if re.search(r"\bskip", said, re.I) else None)
                if not d0:  # an answer with no decision in it (cut off, unreadable) is a failed call, never an ARM (Dec 5 2026)
                    raise ValueError("no decision in the Level Analyst's answer")
                decision, reason = str(d0).upper(), v.get("reason") or lv.get("reason") or said[:200]
                asked_ok = True
            except Exception as e:
                print("level trader failed", e)
                why[t] = level_failed(st, t, e, today)
                continue
        if asked_ok:  # only a real judgment is kept (a failed call is asked again next scan)
            st.setdefault("level_seen", {})[t] = {"key": lkey, "date": str(today), "news": lnews, "decision": decision, "reason": reason[:200]}
        st["setup_log"].append({"date": str(today), "time": market.now_et().strftime("%H:%M"), "ticker": t, **s, "decision": decision, "reason": reason[:200], "evaluated": False,
                                **({"reused": True} if reused else {})})
        del st["setup_log"][:-500]
        if decision != "ARM":
            why[t] = f"the Level Analyst skipped the setup: {reason}"[:200]
        if decision == "ARM":
            st["candidates"][t] = {**s, "created": str(today), "valid_until": sessions_after(str(today), P["valid_sessions"] - 1),
                                   "reason": reason}


def sync_state(st, hourly):
    """One shared pulse for the trio + each stock's partners. Research (train year 1, test year 2, two trios):
    level trades did better when the trio basket was above its 10-day average (4 of 4 tests) and when a stock
    dipped while its partners rose; sizing tilts toward those, never to zero (the bot keeps trading)."""
    c = CFG["sync"]
    tk = [t for t in T if t in hourly and len(hourly[t]) > c["pulse_hours"] + 2]
    if not c["enabled"] or len(tk) < 2:
        return {"mult": {t: 1.0 for t in T}}
    import pandas as pd
    C = pd.DataFrame({t: hourly[t].Close for t in tk}).ffill().dropna()
    basket = (C / C.iloc[0]).mean(axis=1)
    avg = basket.rolling(c["pulse_hours"]).mean()
    pulse_up = bool(basket.iloc[-1] > avg.iloc[-1])
    r = C.pct_change(c["partner_hours"]).iloc[-1]
    out = {"pulse_up": pulse_up, "basket_vs_avg_pct": round(float((basket.iloc[-1] / avg.iloc[-1] - 1) * 100), 2),
           "partners_pct": {}, "mult": {}, "own_pct": {t: round(float(r[t] * 100), 2) for t in tk}}
    for t in tk:
        peers = float(r[[p for p in tk if p != t]].mean() * 100)
        m = c["pulse_up_mult"] if pulse_up else c["pulse_down_mult"]
        m *= c["partners_up_mult"] if peers > 0 else c["partners_selloff_mult"] if peers < c["partners_selloff_pct"] else 1.0
        out["partners_pct"][t] = round(peers, 2)
        out["mult"][t] = round(max(c["min_mult"], min(c["max_mult"], m)), 2)
    tail = C.iloc[-140:]
    out["series"] = {t: [round(float(v), 4) for v in (tail[t] / tail[t].iloc[0])] for t in tk}
    out["series"]["basket"] = [round(float(v), 4) for v in (basket.iloc[-140:] / basket.iloc[-140])]
    out["series"]["avg"] = [round(float(v), 4) if v == v else None for v in (avg.iloc[-140:] / basket.iloc[-140])]
    out["time"] = market.now_et().strftime("%Y-%m-%d %H:%M")
    return out


def ex_cancel(st, t, why="rule"):
    a = st["armed"].pop(t, None)
    if a and why != "expired":  # a buy a rule or the team canceled: watched to see if it would have won
        st.setdefault("cancels", []).append({"ticker": t, "entry": a.get("entry"), "stop": a.get("stop"), "target": a.get("target"),
                                             "date": str(market.now_et().date()), "valid_until": a.get("valid_until") or str(market.now_et().date()),
                                             "why": why})
    if a:
        BROKER["b"].cancel(a["order_id"])


def sizing_tick(st, now):
    """Once a day: every setup's earned tier (sizing.py). The first time it posts the whole table; after that only the
    setups that moved, with why (a tier above New needs t at or above the luck bar of the family it was found in)."""
    today = now.date()
    S = st.setdefault("sizing", {})
    if S.get("ticked") == str(today):
        return
    S["ticked"] = str(today)
    n_before = len(S.get("changes", []))
    rows = sizing.table(st, today, CFG)
    if not st["flags"].get("sizing_live_v1"):
        st["flags"]["sizing_live_v1"] = True
        c = sizing.cfg_of(CFG)
        lines = [f"{r['name']}: {r['tier_name']} ({r['size']}; {r['bets']} bets, t {r['t'] if r['t'] is not None else '-'} vs bar {r['bar']})"
                 for r in rows]
        feed.post("risk", "Earned sizing is live (approved Dec 1). A setup bets more only when its graded record clears the luck bar "
                  "of the family it was found in. Caps for everyone, the best included: one idea at most "
                  f"{c['idea_pct']}% a week, same-week rebound buys {c['rebound_week_pct']}% together, single stocks "
                  f"{c['stocks_overnight_pct']}% overnight, stocks plus the 1x S&P fund {CFG.get('parking', {}).get('max_total_pct', 80)}%. "
                  + " | ".join(lines), [], kind="decision", title="Earned sizing")
        return
    for ch in S.get("changes", [])[n_before:]:
        name = (sizing.SETUPS.get(ch["setup"]) or {}).get("name", ch["setup"])
        feed.post("risk", f"{name} moved from {ch['from']} to {ch['to']}: {ch['bets']} graded bets, t {ch['t']} vs its luck bar "
                  f"{ch['bar']}. New size: {next((r['size'] for r in rows if r['setup'] == ch['setup']), '?')}.", [], kind="decision")


def licensing_tick(st, now):
    """Every weekday evening: read the official schedule pages in the licensing calendar (licenses.py). A date that moves
    or a milestone that gets done is news: posted to the team, logged, and a phone alert when it hits one of our stocks, a
    holding or an open Jackpot thesis. Other changes on those pages go to the page quietly."""
    today = now.date()
    if not (CFG.get("licensing_calendar") or {}).get("enabled", True):
        return
    if today.weekday() >= 5 or now.time() < dt.time(17, 30) or st["flags"].get(f"lic_track:{today}"):
        return
    st["flags"][f"lic_track:{today}"] = True
    license_changes(st, today, licenses.track(today))
    st["license_view"] = licenses.summary()


def held_groups(st):
    """The event-card groups we hold a position in (a hedge only makes sense for those)."""
    held = {t for t, lots in (st.get("book") or {}).get("lots", {}).items() if any((L or {}).get("qty", 0) > 1e-6 for L in lots.values())}
    return tuple(g for g, tk in events.GROUPS.items() if held & set(tk)) + tuple(sorted(held))  # + the companies (earnings cards)


def events_tick(st, now):
    """The official event calendar (events.py, Dec 2): from 8:15 PM every evening, weekends too: calendar rebuilt from the
    official sources, yesterday's odds graded, a card for every event in the next 3 days and for every event Faudel asked
    about, the next session's odds registered. Retried up to 3 times, 15 minutes apart."""
    today = now.date()
    if now.time() < events.RUN_AT or st["flags"].get(f"events:{today}"):
        return None
    tries = st["flags"].get(f"events_try:{today}", 0)
    if tries >= 3 or time.time() - st.get("events_try_at", 0) < 900:
        return None
    st["flags"][f"events_try:{today}"], st["events_try_at"] = tries + 1, time.time()

    def post(txt, c):
        tk = [t for t in T if c and t in (c.get("event") or "")]
        feed.post("events", txt, tk, kind="learn", title="Event card" if c else "Event calendar")
    res = events.evening(st, now, post, is_holiday=market.is_holiday, held_groups=held_groups(st), force=True)
    try:  # the agents' data requests (datareq.py, Dec 16): fetched with the VM's network, saved on its disk only
        import datareq
        datareq.work(today, post=lambda txt: feed.post("events", txt, [], kind="learn", title="Data requests"))
    except Exception as e:
        print("datareq", type(e).__name__, secrets_guard.scrub(str(e))[:160])
    return res


def _bg(args, log):
    """A low-priority background job in its own session (a restart of the bot never kills it mid-write), its output
    appended to a VM-only log. The log handle is closed here; the job keeps its own copy."""
    import subprocess
    with open(log, "a") as fh:
        return subprocess.Popen(args, cwd=ROOT, start_new_session=True, stdout=fh, stderr=subprocess.STDOUT)


def galapagos_tick(st, now):
    """The Galápagos (islands.py, Dec 2 2026: "Build everything now ... in shadow mode ... with an automatic start gate"):
    the memory meter every 10 minutes, the registry hourly, the three start gates every 5 minutes (each opening posts a
    note and alerts Faudel), the code islands' evening run (islandrun.py, a low-priority process, from 7:15 PM on trading
    days once the official prices are in, never beside a data job), the live morning orders at 9:35 once phase 2's gate
    is open, the AI islands' Saturday review, and the page's view every 10 minutes. Paper only."""
    import islands, memmeter, aiislands
    gp = st.setdefault("galapagos", {})
    today = now.date()
    trading = now.weekday() < 5 and not market.is_holiday(today)
    memmeter.sample(now)
    if time.time() - gp.get("sync_t", 0) >= 3600:
        reg = islands.sync(islands.load("registry.json", {"species": {}}), CFG, now)
        islands.save("registry.json", reg)
        gp["sync_t"] = time.time()
    if time.time() - gp.get("gate_t", 0) >= 300:
        gp["gate_t"] = time.time()

        def note(txt):
            feed.post("galapagos", txt, [], kind="learn", title="Galápagos")
            notify("Galápagos: a gate opened", txt, tags="desert_island", who="galapagos")
        opened = islands.check_gates(st, now, CFG, note)
        if "ai" in opened:  # AI islands are judged from their first live day only
            ab = islands.load("ai_books.json", {"books": {}})
            ab.setdefault("live_since", {}).update({sid: str(today) for sid in ab.get("books", {}) if sid.startswith("a-")})
            islands.save("ai_books.json", ab)
        try:  # "Tell me if anything fails": one alert for an island run that had a problem (Dec 6: nothing reported them)
            for title, txt in islands.run_problems(gp):
                feed.post("galapagos", txt, [], kind="learn", title="Galápagos")
                notify(title, txt, tags="warning", who="galapagos")
        except Exception as e:
            print("galapagos run check", type(e).__name__, secrets_guard.scrub(str(e))[:120])
    busy = [j for j in jobguard.running() if any(k in str(j.get("job")) for k in ("officialdaily", "candles", "intraday", "islandrun"))]
    bk_day = islands.load("books.json", {}).get("day")
    tries = gp.get("run_tries") if (gp.get("run_tries") or {}).get("day") == str(today) else {"day": str(today), "n": 0}
    if (trading and dt.time(19, 15) <= now.time() <= dt.time(23, 30) and bk_day != str(today) and not busy
            and time.time() - gp.get("run_try", 0) >= 1800 and tries["n"] < 4):
        tries["n"] += 1
        gp["run_try"], gp["run_tries"] = time.time(), tries
        _bg(["nice", "-n", "15", sys.executable, "islandrun.py", "evening"], "/tmp/islandrun.log")
    if (trading and islands.is_open(st, "phase2") and dt.time(9, 35) <= now.time() <= dt.time(10, 30)
            and gp.get("morning") != str(today)):
        gp["morning"] = str(today)
        _bg(["nice", "-n", "10", sys.executable, "islandrun.py", "morning"], "/tmp/islandrun.log")
    if (now.weekday() == 6 and now.day <= 7 and dt.time(4, 0) <= now.time() <= dt.time(5, 0)
            and gp.get("kraken_retest") != str(today) and not busy):  # the Kraken's history test, rerun the first Sunday monthly
        gp["kraken_retest"] = str(today)
        _bg(["nice", "-n", "15", sys.executable, "research/kraken_history.py", "--vm"], "/tmp/kraken_history.log")
    try:
        aiislands.weekly_review(st, DESK.get("d"), now, CFG)
    except Exception as e:
        print("ai islands review", type(e).__name__, secrets_guard.scrub(str(e))[:120])
    age = time.time() - gp.get("view_t", 0)
    if age >= 600 or (age >= 60 and "lab_since" not in (gp.get("view") or {})):  # (sooner for a view an older build made)
        gp["view_t"] = time.time()
        gp["view"] = islands.page_view(st, CFG, now)  # (it takes the prices out of the AI islands' words itself)


def galapagos_market(st, desk, ex, prices, now, is_open):
    """Market hours: the AI islands decide at their scheduled times (shadow until their gate opens), and once the Kraken's
    gate is open its pending picks go to Patient levels through the main book's own rules and caps (rules first, one open
    Kraken trade to start, sized by its ladder). Paper only."""
    import islands, aiislands, kraken
    if not is_open:
        return None
    broker = None
    if islands.is_open(st, "ai"):
        try:
            import labbroker
            broker = labbroker.LabBroker(st)
        except Exception as e:
            print("lab broker", type(e).__name__, secrets_guard.scrub(str(e))[:120])
            return None  # live AI islands never fall back to shadow fills silently: they wait for the broker
    have = dict(st.get("last_prices") or {})
    have.update({t: v for t, v in (prices or {}).items() if v})
    aiislands.tick(st, desk, now, have, CFG, market.market_open(), broker=broker)
    if islands.is_open(st, "kraken"):
        kraken_execute(st, ex, have, now)


def kraken_execute(st, ex, prices, now):
    """The Kraken's live picks (its gate is open): each through Patient levels' guards (no entry close to earnings, the
    pop guard, the cash the rules leave free) at its ladder's size, with Patient levels' exits (a stop one ATR below, a
    target 1.5 ATRs above, out after 3 sessions). Closed Kraken trades go back into its record."""
    import islands, kraken
    q = islands.load("kraken_picks.json", {"picks": []})
    today = now.date()
    book = st["book"]
    for tr in book.get("trades") or []:  # results back to the Kraken's record
        pid = tr.get("kraken_id")
        if pid:
            for p in q["picks"]:
                if p["id"] == pid and p.get("status") == "bought":
                    p.update(status="closed", ret_pct=tr.get("ret"), closed=str(tr.get("exit_time"))[:10])
    kc = CFG.get("kraken") or {}
    step, mult = kraken.ladder_from_log(CFG)
    open_k = sum(1 for p in q["picks"] if p.get("status") == "bought")
    room = int(kc.get("start_open_trades", 1)) + step - open_k
    eq = account.equity(book, prices)
    for p in q["picks"]:
        if p.get("status") != "pending":
            continue
        t = p["t"]
        if p.get("made", "") < str(today - dt.timedelta(days=4)):
            p.update(status="expired", why_not="not taken within 2 sessions")
            continue
        why_not = None
        if room <= 0:
            why_not = "its open-trade limit is used"
        elif not prices.get(t):
            why_not = "no live price"
        else:
            try:
                d = market.trading_days_until(market.next_earnings(t))
                if d is not None and 0 <= d <= CFG["no_entry_days_before_earnings"]:
                    why_not = f"{t} reports earnings in {d} trading day(s)"
            except Exception:
                pass
            why_not = why_not or pop_guard(st, t, prices.get(t), today)
        if why_not:
            if room <= 0:
                continue  # waits for a free slot (or expires)
            p.update(status="skipped", why_not=why_not)
            continue
        size_pct = float((CFG.get("earned_sizing") or {}).get("idea_pct", 20)) * float(p.get("size") or 0)
        dollars = min(eq * size_pct / 100 * dd_mult(st), spendable(st, today))
        if dollars < 5:
            p.update(status="skipped", why_not="no cash left after the rules' own trades")
            continue
        px = prices[t]
        a = float(p.get("atr_pct") or 3.0)
        meta = {"setup": "kraken", "by": "kraken", "kraken_id": p["id"], "sized": True, "days": 3,
                "exit_on": sessions_after(str(today), 3), "stop": round(px * (1 - a / 100), 2),
                "target": round(px * (1 + 1.5 * a / 100), 2), "why": f"Kraken pick: {'; '.join(p.get('why') or [])[:180]}"}
        if ex.buy_market(t, dollars, px, "au", meta, "Kraken pick"):
            p.update(status="bought", dollars=round(dollars, 2), at=now.strftime("%Y-%m-%d %H:%M"))
            room -= 1
            feed.post("galapagos", f"Kraken pick for Patient levels: ${dollars:.0f} of {t} at about ${px:.2f} "
                      f"({mult:g} of a normal size, its ladder step). Why: {'; '.join(p.get('why') or [])[:220]}. Stop "
                      f"-{a:.1f}%, target +{1.5 * a:.1f}%, out after 3 sessions.", [t], kind="trade",
                      art={"big": f"Kraken takes {t}", "sub": "an island's signal, through Patient levels' rules"})
    islands.save("kraken_picks.json", q)


def twin_tick(st, now):
    """The aggressive twin's evening (twin.py): resting solo buys, solo exits, parking, and both books marked, on official
    daily bars once today's bar is out (from 6:30 PM, retried every 30 minutes up to 4 times)."""
    today = now.date()
    lp = st.get("last_prices") or {}
    eq = account.equity(st["book"], lp)
    tw = twin.init(st, eq, today)
    if now.weekday() >= 5 or market.is_holiday(today) or now.time() < dt.time(18, 30) or st["flags"].get(f"twin:{today}"):
        return None
    tries = st["flags"].get(f"twin_try:{today}", 0)
    if tries >= 4 or time.time() - st.get("twin_try_at", 0) < 1800:
        return None
    st["flags"][f"twin_try:{today}"], st["twin_try_at"] = tries + 1, time.time()
    pt = park_ticker(st)
    parked = any((l.get("park") or {}).get("qty", 0) > 1e-6 for l in st["book"]["lots"].values())
    names = sorted({s_["t"] for s_ in tw["solo"].values() if s_.get("status") in ("pending", "open")} | {L["t"] for L in tw["lots"].values()} | {pt, "SPY"})
    closes, bars = misses.fetch_closes(names, 20)
    if not bars.get("SPY") or str(bars["SPY"].get("day", ""))[:10] != str(today):
        return None  # today's official bar isn't out yet
    pr = None
    if pt in closes and closes[pt].dropna().size >= 2:
        c_ = closes[pt].dropna()
        pr = float(c_.iloc[-1] / c_.iloc[-2] - 1) if str(c_.index[-1].date()) == str(today) else None
    out = twin.evening(st, today, bars, eq, parked, pr)
    st["flags"][f"twin:{today}"] = True
    st["twin_view"] = twin.score(tw)
    for c in (out or {}).get("closed") or []:
        feed.post("twin", f"Twin closed {c['t']} ({c.get('setup') or 'trade'}, taken alone: our book had no room): {c['ret']:+.1f}%, "
                  f"${c['pnl']:+.2f} ({c['how']}).", [c["t"]], kind="note")
    return out


def license_changes(st, today, ch):
    """Post licensing-calendar changes (from the official pages, or a licence the news confirmed issued): a moved date or a
    done milestone is an alert and a phone buzz; other changes on those pages go to the page quietly."""
    held = {t for t, l in st["book"]["lots"].items() if any((x or {}).get("qty", 0) > 1e-6 for x in l.values())}
    try:
        jt = {t["position"]["ticker"] for t in jackpot.load()["theses"] if t.get("status") == "open"}
    except Exception:
        jt = set()
    quiet = 0
    for c in ch:
        txt = licenses.change_text(c)
        tk = [t for t in (c.get("tickers") or []) if t][:5]
        if c["type"] == "unreadable":
            feed.post("engineer", txt, [], kind="learn")
        elif licenses.is_big(c):
            big = "DATE MOVED" if c["type"] == "moved" else ("MILESTONE DONE" if c["type"] == "done" else "SCHEDULE PAGE")
            feed.post("engineer", txt, tk, kind="alert", art={"big": big, "sub": str(c.get("project"))[:90]})
            ew = st.setdefault("event_watch", [])  # the page's licensing alerts card, and what later headlines are checked against
            ew.append({"date": str(today), "at": market.now_et().strftime("%H:%M"), "kind": "license", "title": txt[:160], "tickers": tk,
                       "topic": ("license:" + str(c["project"])[:60]) if c.get("project") else None})
            del ew[:-250]
            if set(tk) & (set(licenses.CORE) | held | jt) or c["type"] in ("moved", "done"):
                notify(f"Licensing: {big.lower()}", _trim(txt, 300), tags="calendar", who="engineer")
        elif quiet < 5:
            quiet += 1
            feed.post("engineer", txt, tk, kind="news")


def dd_mult(st):
    """Account brake (research 2026-11-24, account_drawdown_brake): when the account is 25%+ below its peak, every new trade
    is half size until it recovers. Whole-bot backtest 2008-2026: 23.2%/yr vs 23.9% without it, worst drop -40.7% vs -51.3%
    (2019-26: -34.6% vs -43.8%)."""
    cfg = CFG.get("account_brake", {})
    if not cfg.get("enabled", True):
        return 1.0
    eqs = [e[1] for e in st["book"].get("equity", []) if isinstance(e, (list, tuple)) and len(e) > 1]
    if not eqs:
        return 1.0
    peak, now = max(eqs), eqs[-1]
    return cfg.get("mult", 0.5) if now < peak * (1 - cfg.get("drawdown_pct", 25) / 100) else 1.0


def arm(st, ex, prices, today, brk_state):
    """Keep resting buy orders on the candidates most likely to fill, as many as free slots and settled cash allow."""
    book = st["book"]
    if brk_state["killed"] or brk_state.get("ops_halt") or brk_state["no_new_today"] or brk_state["no_new_week"]:
        for t in list(st["armed"]):
            ex_cancel(st, t, "loss brakes")
        return
    open_trades = [t for t in traded(st) if account.lot(book, t, "trade")["qty"] > 1e-6]
    eq = brk_state["equity"]
    if unleashed():  # no fixed number of trades: every setup gets an order while settled cash lasts
        free = len(T)
        slot_usd = eq * CFG["paper_unleashed"]["trade_size_pct"] / 100 * learning.mult(st, "patient_level") * brk_state["risk_mult"]
    else:
        free = CFG["slots"] - len(open_trades)
        slot_usd = min(eq / CFG["slots"], eq * CFG["max_position_pct"] / 100) * learning.mult(st, "patient_level") * brk_state["risk_mult"]
    try:
        st["sync"] = sync_state(st, market.fetch_hourly(T))
    except Exception as e:
        st["sync"] = {"mult": {}, "error": str(e)[:120]}
    if CFG["sync"].get("pulse_filter") and st["sync"].get("pulse_up") is False:  # applies on paper too: tested 2026-11-23, buys in a falling sector lose
        for t in list(st["armed"]):
            ex_cancel(st, t, "falling-sector rule")
        if not st["flags"].get(f"pulsehold:{today}"):
            st["flags"][f"pulsehold:{today}"] = True
            b_ = st["sync"].get("basket_vs_avg_pct")
            feed.post("risk", f"The whole nuclear basket is falling ({b_:+.1f}% vs its 10-day average), so no new buys until it turns up. "
                      "Open trades and their stops are unchanged. Research: this cut the worst drops roughly in half, at the cost of fewer trades.",
                      kind="alert", art={"big": "Sector falling: holding off", "sub": "No new buys until the basket turns up"})
            feed.say("risk", "Pausing new buys: the basket is below its 10-day average.", to="team")
        return
    cands = sorted(((c, t) for t, c in st["candidates"].items() if t in prices),
                   key=lambda x: prices[x[1]] / x[0]["entry"] - 1)  # closest to filling first
    # a price already at/below the stop means the level broke: a fill there is an instant stop-out, so don't rest it
    # Live leak 2026-11-20 (CEG): price $244.16 was already under the $247.99 buy and only 0.05% above the $244.04 stop. The limit
    # filled instantly, the broker rejected a stop above the market price, and the bot dumped the shares. Need real room to the stop.
    cands = [(c, t) for c, t in cands if prices[t] > c["stop"] * (1 + CFG.get("min_stop_room_pct", 0.75) / 100)]
    av = st.get("avoid", {})  # a discovery says this kind of news hurts this stock: no support-level buys until the date
    cands = [(c, t) for c, t in cands if av.get(t, {}).get("until", "") < str(today)]
    want = [t for c, t in cands][:max(free, 0)]
    for t in list(st["armed"]):
        if t not in want:
            ex_cancel(st, t, "ranking (a better setup took the slot)")
    cash = spendable(st, today)
    for c, t in cands:
        if t not in want or t in st["armed"]:
            continue
        sm = st["sync"].get("mult", {}).get(t, 1.0)
        fv = st.get("favor", {}).get(t, {})
        if fv.get("until", "") >= str(today):
            sm *= fv.get("mult", 1.0)  # a discovery favors this stock for a few days
        dollars = min(slot_usd * sm * dd_mult(st), eq * CFG["max_position_pct"] / 100, cash)
        dollars, sz = sizing.allow(st, "patient_level", t, dollars, eq, prices, today, CFG)  # earned sizing (Dec 1)
        if dollars < CFG["min_trade_usd"]:
            try:  # capped to nothing: the aggressive twin rests the buy alone at the rule's own size (twin.py)
                twin.solo_buy(st, t, slot_usd * sm, None, {"setup": "patient_level", "stop": c["stop"], "target": c["target"],
                              "max_days": c["max_days"], "valid_until": c.get("valid_until")}, "pl", today, limit=c["entry"],
                              key=f"{t}|pl|{c.get('created')}|{c['entry']}")
            except Exception as e:
                print("twin alone", type(e).__name__, str(e)[:100])
            continue
        qty = dollars / c["entry"]
        o = ex.buy_limit(t, qty, c["entry"], "pl",
                         {"setup": "patient_level", "sized": True, "sizing": sz, "twin_usd": round(slot_usd * sm, 2),
                          "stop": c["stop"], "target": c["target"], "zone": c["zone"],
                          "max_days": c["max_days"], "by": "agents" if DESK["d"].available else "rules",
                          "why": f"support ${c['zone']} (R:R {c['reward_risk']}). {c.get('reason', '')}"[:200]},
                         f"Patient Levels buy above ${c['zone']}")
        if o:
            cash -= dollars
            st["armed"][t] = {**c, "qty": round(qty, 6), "dollars": round(dollars, 2), "order_id": o["id"]}
            if CFG["notify"]["orders_armed"] and not st["flags"].get(f"armednote:{t}:{c['created']}"):
                st["flags"][f"armednote:{t}:{c['created']}"] = True
                notify(f"ARMED {t}: buy ${c['entry']:.2f}",
                       f"${dollars:.0f} resting above support ${c['zone']:.2f} (now ${prices[t]:.2f}, {(prices[t] / c['entry'] - 1) * 100:+.1f}% vs the buy price). "
                       f"Stop ${c['stop']:.2f}, target ${c['target']:.2f}, {c['reward_risk']}x. Valid to {c['valid_until']}. "
                       f"Trio sync size {sm:.2f}x ({'pulse up' if st['sync'].get('pulse_up') else 'pulse down'}).", tags="dart")


# ======================================================================= intel helpers
def skew_veto(st, t):
    c = CFG["skew_veto"]
    hist = [d[t]["skew"] for d in st.get("intel_history", {}).values() if t in d and d[t].get("skew") is not None]
    if not c["enabled"] or len(hist) < c["min_history"]:
        return False
    rank = sum(1 for x in hist if x <= hist[-1]) / len(hist) * 100
    return rank >= c["percentile"]


def record_intel(st, b, today):
    h = st.setdefault("intel_history", {})
    row = {}
    for t, x in (b.get("tickers") or {}).items():
        o = x.get("options") or {}
        row[t] = {"skew": o.get("put_skew_pts"), "gex": o.get("net_dealer_gamma_musd_per_1pct"), "iv": o.get("atm_iv_pct"),
                  "pc_oi": o.get("put_call_oi"), "short_z": (x.get("short_volume") or {}).get("zscore"),
                  "reddit": (x.get("reddit") or {}).get("mentions_24h")}
    h[str(today)] = row
    for k in sorted(h)[:-400]:
        del h[k]


def run_radar(st, prices, earnings):
    if not CFG["options_radar"]["enabled"]:
        return
    memory.bootstrap_earnings(T)
    res = {}
    for t in T:
        try:
            r = memory.options_radar(t, prices[t], earnings.get(t), CFG)
        except Exception as e:
            r = {"error": str(e)[:120]}
        if r:
            res[t] = r
            key = f"radar:{t}:{r.get('earnings')}"
            if r.get("looks_cheap") and r.get("affordable") and not st["flags"].get(key):
                st["flags"][key] = True
                notify(f"OPTIONS RADAR {t}: options look cheap into earnings",
                       f"Options imply ±{r['implied_move_pct']}% by {r['expiry']}; {t}'s history says ±{r['history_expected_move_pct']}%. "
                       f"Capped-loss call spread {r['call_spread']} ${r['call_spread_cost_usd']}. Alert only; max loss = what you pay.",
                       tags="crystal_ball")
    st["radar"] = {"date": str(dt.date.today()), "results": res}
    try:
        radarlog.log(res, prices)
    except Exception as e:
        print("radar log", e)


# ======================================================================= morning
def morning_prep(st, desk, data, prices, today, brk_state):
    """9:00 ET: the full morning meeting BEFORE the bell. Nowcast, brief, options radar, macro/whales/crowd and the
    Level Analyst's setups are all done here, so at 9:31 the bot only has to check the real opening prices and place orders."""
    book = st["book"]
    with feed.thread(f"Morning meeting {today:%a %b %d}", T, kind="morning"):
        held_now = [t for t in traded(st) if account.lot(book, t, "trade")["qty"] > 1e-6]
        feed.say("chief", f"Morning, team. The bell is at 9:30; let's be ready before it. Lineup {', '.join(T)}. Account ${brk_state['equity']:,.2f}, "
                 f"{brk_state['week_pct']:+.2f}% this week. Open trades: {', '.join(held_now) or 'none'}. "
                 "Nowcast first, then macro, whales and the crowd; the Level Analyst picks the buys. Orders go in once the open prints.")
        try:  # Nov 29: anything that broke overnight is waiting for the team here
            ov = overnight_pack(st, market.now_et())
        except Exception as e:
            print("overnight pack", e); ov = {}
        if ov.get("stories") or ov.get("pre_market_blind_spots") or ov.get("sources_down"):
            feed.say("chief", f"While we were closed (since {ov['since']}): "
                     + ("; ".join(f"{x['ticker']} {x['materiality']}/10 {x['title'][:90]} ({x['published']}"
                                  + (f", reached us in {x['reached_us_after_min']} min" if x.get("reached_us_after_min") is not None else "") + ")"
                                  for x in ov.get("stories", [])[:6]) or "no story rated 6+")
                     + ("; radar looked up before the bell: " + "; ".join(f"{'+'.join(x.get('tickers') or [x['ticker']])} {x['vs_spy_pct']:+.1f}%: "
                                                                          f"{(x.get('cause') or x.get('status') or '')[:80]}" for x in ov["pre_market_blind_spots"])
                        if ov.get("pre_market_blind_spots") else "")
                     + (f". Sources down right now: {', '.join(ov['sources_down'])[:160]}" if ov.get("sources_down") else "") + ".")
        nc_line = ""
        try:  # Asia's close -> expected opening gap (information only; research/ccj_leadlag.py)
            if st.get("nowcast_date") != str(today) or not any(isinstance(v, dict) and v.get("expected_gap_pct") is not None
                                                                for v in (st.get("nowcast") or {}).values()):
                st["nowcast"] = signals.nowcast(T)
                st["nowcast_date"] = str(today)
            g = [f"{t} {v['expected_gap_pct']:+.1f}%" for t, v in st["nowcast"].items() if isinstance(v, dict) and v.get("expected_gap_pct") is not None]
            nc_line = (" | Asia says open: " + ", ".join(g)) if g else ""
            feed.say("nowcast", ("Asia's close points to these opens: " + ", ".join(g) + ". That's priced in at 9:30, so treat it as context, not a trade.") if g else "No fresh Asia close yet.")
            if g:
                feed.post("nowcast", "Asia's close points to these opens: " + ", ".join(g) + ". Information only: the open prices this in, "
                          "so it never places a trade.", T, kind="data", art={"big": "Asia says: " + ", ".join(g), "sub": "Expected opening moves. Background only."})
        except Exception as e:
            st["nowcast"] = {"error": str(e)[:120]}
        try:  # calendar cards (mechanics.py): 13F deadline, quarter end, index rebalance, big-tech results, agency days
            wk = mechanics.week_lines(today=today)
            st["calendar_week"] = wk
            if wk:
                feed.say("chief", "Days this week when rules force big money to trade: " + " | ".join(x[:220] for x in wk[:4]))
        except Exception as e:
            print("calendar week", e)
        earnings = {t: market.next_earnings(t) for t in T}
        b = intel.morning_brief(tcfg(st), st.setdefault("cache", {}), prices, earnings)
        st["brief"] = b
        record_intel(st, b, today)
        run_radar(st, prices, earnings)
        mo = {"date": str(today), "prepped": True, "nc_line": nc_line, "overnight": ov}
        if desk.available:
            try:
                mo["macro"] = desk.macro({**(b.get("market") or {}), "research_notebook": research_lab.highlights(st),
                                          "overnight_news": ov, "forced_trading_days_this_week": st.get("calendar_week") or None}, b.get("calendar"))
                mo["whale"] = desk.whale_watcher({t: {k: b["tickers"][t].get(k) for k in ("price", "options", "short_volume", "insiders", "fundamentals")} for t in T})
                twits = {}
                if CFG.get("news_sources", {}).get("stocktwits"):
                    for t in T:
                        try:
                            twits[t] = news.stocktwits(t)
                        except Exception:
                            pass
                st["stocktwits"] = twits
                mo["crowd"] = desk.crowd({**{t: {"reddit": b["tickers"][t].get("reddit"), "stocktwits": twits.get(t),
                                                 "analysts": b["tickers"][t].get("fundamentals")} for t in T},
                                          "social_listener": social.for_agents(st, list(T))})
            except Exception as e:
                mo["agent_error"] = str(e)[:200]
                notify_once(st, "agent_error", "Agent desk error", f"{e}"[:200] + " Rules keep running.")
        st["morning"] = mo
        refresh_candidates(st, desk, data, prices, today, brk_state, force=True)
        waiting = {t: c["entry"] for t, c in st["candidates"].items()}
        feed.say("chief", "Ready for the bell. " + (("Buys to place at 9:31 if the open is still above support: "
                 + ", ".join(f"{t} ${p}" for t, p in waiting.items()) + ".") if waiting else "No safe buys yet; we watch the open."))
    m = mo.get("macro") or {}
    notify("Morning meeting done", f"Ready before the bell | risk {m.get('risk_level', 'n/a')} | buys planned: "
           + (", ".join(f"{t} ${p}" for t, p in waiting.items()) or "none") + nc_line, tags="sunrise", who="chief")


def morning(st, desk, br, ex, data, prices, today, brk_state):
    """9:31 ET: the open has printed. Re-place stops, drop setups the open already broke, place the planned buys."""
    book = st["book"]
    if br.name == "sim":
        br.expire_day_orders()
    st["pending_meta"], st["armed"] = {}, {}
    for t in traded(st):  # re-place DAY stops
        L = account.lot(book, t, "trade")
        if L["qty"] > 1e-6 and L.get("stop"):
            ex.place_stop(t, L["stop"])
    if (st.get("morning") or {}).get("date") != str(today) or not st["morning"].get("prepped"):
        morning_prep(st, desk, data, prices, today, brk_state)  # the 9:00 meeting was missed (restart): do it now
    mo = st["morning"]
    for t in traded(st):  # don't hold a trade through earnings
        d = market.trading_days_until(market.next_earnings(t))
        if d is not None and 0 <= d <= CFG["exit_trading_before_earnings_days"] and account.lot(book, t, "trade")["qty"] > 1e-6:
            ex.exit_trade(t, prices[t], f"earnings {market.next_earnings(t)}: not holding a trade through it")
    refresh_candidates(st, desk, data, prices, today, brk_state)  # drops any setup the opening print already broke
    arm(st, ex, prices, today, brk_state)
    try:
        st["gap_flags"] = signals.gap_risk(st.get("nowcast") or {}, st["armed"])
        for t, why in st["gap_flags"].items():
            notify_once(st, f"gapflag:{t}:{today}", f"Open watch {t}", why, tags="eyes")
    except Exception as e:
        print("gap flags failed", e)
    if CFG["notify"]["morning_brief"]:
        m = mo.get("macro") or {}
        notify("Morning brief", f"Lineup {', '.join(T)} | risk {m.get('risk_level', 'n/a')} | armed: "
               + (", ".join(f"{t} ${a['entry']}" for t, a in st["armed"].items()) or "none")
               + f" | waiting: {', '.join(t for t in st['candidates'] if t not in st['armed']) or 'none'}" + (mo.get("nc_line") or ""), tags="sunrise")


# ======================================================================= hawk mode (always-on VM)
HAWK_EVENTS = []


def hawk_stream(st, wake):
    """Live trades from Alpaca's free IEX feed. Wakes the bot at once when a held trade touches its target or stop,
    or when a stock moves fast (a likely news reaction), instead of waiting for the next minute."""
    import collections
    hk = CFG["hawk"]
    hist = collections.defaultdict(collections.deque)
    last_wake = [0.0]
    try:
        from alpaca.data.live import StockDataStream
        from alpaca.data.enums import DataFeed
        ds = StockDataStream(os.environ["ALPACA_KEY"], os.environ["ALPACA_SECRET"], feed=DataFeed.IEX)

        async def on_trade(tr):
            t, px, now = tr.symbol, float(tr.price), time.time()
            market.LIVE[t] = (px, now)
            q = hist[t]; q.append((now, px))
            while q and now - q[0][0] > hk["move_window_min"] * 60:
                q.popleft()
            why = None
            if t not in T:
                return  # extra stream names only keep prices fresh; alerts stay on our lineup
            L = account.lot(st["book"], t, "trade")
            if L.get("qty", 0) > 1e-6 and L.get("target") and px >= L["target"]:
                why = f"{t} touched its target ${L['target']:.2f}"
            elif q and abs(px / q[0][1] - 1) * 100 >= hk["move_alert_pct"] and now - q[0][0] > 60:
                why = f"{t} moved {(px / q[0][1] - 1) * 100:+.1f}% in {int((now - q[0][0]) / 60)} min"
                q.clear()
            if why and now - last_wake[0] > 15:
                last_wake[0] = now
                HAWK_EVENTS.append(why)
                wake.set()
        extra = [x for x in hk.get("stream_extra", []) if x not in T]
        names = list(dict.fromkeys(list(T) + extra))[: hk.get("stream_max", 30)]  # free IEX feed: 30 symbols
        ds.subscribe_trades(on_trade, *names)
        ds.run()
    except Exception as e:
        print("price stream stopped", e)


def hawk_events(st):
    """Called each cycle: a fast move makes the whole news net (slow lane too) run right now."""
    if not HAWK_EVENTS:
        return []
    import re
    raw = list(dict.fromkeys(HAWK_EVENTS)); HAWK_EVENTS.clear()
    st["news_slow_at"] = 0
    now, et = time.time(), market.now_et()
    thr = CFG["hawk"]["move_alert_pct"]
    mine = set(traded(st)) | set(st.get("armed") or {})  # stocks we hold or have an order on: always worth a look
    recent = [x for x in st.get("hawk_recent", []) if now - x[0] < 900]
    cool = st.setdefault("hawk_cool", {})
    opening = dt.time(9, 30) <= et.time() < dt.time(9, 45)  # the first 15 minutes are always jumpy: only big moves count
    ev = []
    for e in raw:
        m = re.match(r"(\w+) moved ([+-][\d.]+)%", e)
        if not m:
            ev.append(e); continue  # target touches and anything else always pass
        t, pct = m.group(1), float(m.group(2))
        recent.append((now, t, 1 if pct > 0 else -1))
        big = abs(pct) >= 2 * thr
        if t in mine or big:
            ev.append(e); continue
        if opening or now < st.get("hawk_sector_until", 0) or now - cool.get(t, 0) < 1200:
            continue
        cool[t] = now
        ev.append(e)
    st["hawk_recent"] = recent
    for sign in (1, -1):
        names = sorted({t for _, t, s in recent if s == sign})
        if len(names) >= 4 and now >= st.get("hawk_sector_until", 0):
            st["hawk_sector_until"] = now + 1800
            word = "up" if sign > 0 else "down"
            msg = f"sector move: {len(names)} of our nuclear stocks moving {word} together ({', '.join(names)})"
            ev = [x for x in ev if not any(x.startswith(t + " moved") for t in names if t not in mine)] + [msg]
    if not ev:
        return []
    feed.post("chief", "Hawk alert: " + "; ".join(ev) + ". Checking the news for a reason.",
              [t for t in T if any(t in e for e in ev)], kind="alert",
              art={"big": ev[0], "sub": "Live price alert. The team is checking the news."})
    return ev


# ======================================================================= desk memory (long-term)
def nightly_builders(st, px=None):
    """Nov 29 build (Faudel's #1-#9): playbook cards, the sector map, non-news checks, market conditions, the failure log,
    the bench, data gaps and the paper day-trading desk. Runs inside memory_daily every evening, and once at start-up off
    hours when the cards don't exist yet (so the first cards are ready before the next session)."""
    if px is None:
        import yfshim as yf
        px = yf.download(list(T), start="2006-01-01", auto_adjust=True, progress=False)["Close"]
        px["_basket"] = (px[list(T)].pct_change().mean(axis=1).fillna(0) + 1).cumprod()
    try:  # playbook cards for every kind of event, graded against what happened, thin ones sent to the Hunter
        doc = playbook.build(px)
        graded = playbook.check(discovery._events())
        st["playbook"] = {"built": doc["built"], "cards": len(doc["cards"]), "thin": [c["name"] for c in doc["cards"].values() if c.get("thin")],
                          "graded_21d": len(graded), "held_21d": sum(1 for g in graded if g[5])}
        playbook.thin_to_hunt(doc["cards"])
    except Exception as e:
        print("playbook failed", e)
    try:  # the players: registry, analyst grades, claims log (players.py); follow/bench changes go to the feed
        before = {k: v for k, v in (st.get("players") or {}).items() if k in ("follow", "bench")}
        st["players"] = players.build(px)
        if ((st["players"].get("quarters_13f") or {}).get("oldest") or "9999") <= "2016-06-30":
            st["flags"]["holders13f_history_done"] = True  # the 13F backfill reached 2016
        for lab, key in (("now followed (right 60%+ of the time with an edge, and past the luck check)", "follow"), ("benched (no better than chance)", "bench")):
            new_ = sorted(set(st["players"].get(key) or []) - set(before.get(key) or []))
            if new_ and before:
                feed.post("gate", f"Players {lab}: {', '.join(new_[:8])}. Graded on their calls on our stocks vs each stock's group over "
                          "3 and 6 months (memory/players.json).", [], kind="learn")
        gone = sorted(set(before.get("follow") or []) - set(st["players"].get("follow") or []))
        if gone and before:
            feed.post("gate", f"No longer followed: {', '.join(gone[:8])}. Their records could still be luck: with this many players graded, "
                      "a few look great by chance, so a record has to clear the luck bar (and hold in both halves) to be followed.", [], kind="learn")
    except Exception as e:
        print("players failed", e)
    try:  # company numbers from the SEC's XBRL facts and Alpaca prices, weekly (fundamentals.py; Yahoo's 'info' after the switch)
        if time.time() - st["flags"].get("fundamentals_t", 0) > 6 * 86400:
            import fundamentals
            st["fundamentals"] = fundamentals.refresh(list(T) + ["OKLO", "SMR", "NNE"], px)
            st["flags"]["fundamentals_t"] = time.time()
    except Exception as e:
        print("fundamentals", e)
    try:  # past results days for the official earnings calendar (earnings_dates.py)
        import earnings_dates
        earnings_dates.refresh_past(list(T) + ["OKLO", "SMR", "NNE"])
    except Exception as e:
        print("earnings dates", e)
    try:
        st["sector_map"] = sector_map.build()
    except Exception as e:
        print("sector map failed", e)
    try:  # non-news causes for moves nobody explained yet (free checks), handed to the Hunter with the question
        for sp in ((st.get("news_radar") or {}).get("spots") or [])[-40:]:
            if sp.get("status") != "found" and sp.get("date") and "non_news" not in sp:
                sp["non_news"] = nonnews.check(sp.get("tickers") or [sp.get("ticker")], sp["date"], px)
    except Exception as e:
        print("non-news checks", e)
    try:  # market conditions on every day since 1995 (uranium trend, calm/panicky market) for tagging every result
        st["conditions"] = {"days": conditions.build(), "today": conditions.tag(dt.date.today()),
                            "change": conditions.regime_change(dt.date.today())}
    except Exception as e:
        print("conditions failed", e)
    try:  # every failure saved with what we expected, what happened and why (failures.py)
        import yfshim as _yf
        hl = _yf.download(sorted({v.get("ticker") for v in (st.get("vp_skipped") or [])[-200:] if v.get("ticker")}) or ["SPY"],
                          period="3mo", auto_adjust=True, progress=False)
        st["failures"] = {"new": failures.sync(st, dt.date.today(), {"high": hl["High"], "low": hl["Low"]}), **failures.summary()}
    except Exception as e:
        print("failure log failed", e)
    try:  # the bench: nothing is deleted; benched ideas run on paper and come back only on new data
        st["bench_sync"] = bench.sync(st, dt.date.today(), CFG)
        for role, ver, what in bench.agent_versions(st, dt.date.today()):
            feed.post("gate", f"Rewritten {role} agent ({ver}) {what} after its graded calls on the bench "
                      + ("beat the old version's." if what == "took over" else "did not beat the old version's."), [], kind="learn")
    except Exception as e:
        print("bench failed", e)
    try:
        datagaps.sync(st)
    except Exception as e:
        print("data gaps failed", e)
    try:  # the paper day-trading desk: setups that passed their replay record today's trades as practice (no money)
        import daytrade
        new_dt = daytrade.paper_today(st)
        lab = json.load(open(daytrade.OUT)) if os.path.exists(daytrade.OUT) else {}
        st["daytrade_view"] = {k: {x: v.get(x) for x in ("status", "days", "trades", "avg_pct_per_day", "t_stat")} for k, v in (lab.get("setups") or {}).items()}
        if new_dt:
            st["daytrade_view"]["paper_today"] = len(new_dt)
    except Exception as e:
        print("daytrade paper", e)


def memory_daily(st, data=None):
    if not any(e.get("source") == "SEC (backfill)" for e in desk_memory.events()):  # not "if empty": news events can arrive first
        n = desk_memory.backfill_sec(list(T))
        feed.post("researcher", f"Loaded {n:,} company events from SEC filings since 2019 into the desk's long-term memory "
                  "(contracts, earnings, share offerings, leadership changes), with what each stock did afterwards.", kind="learn",
                  art={"big": f"{n:,} past events remembered", "sub": "Long-term memory loaded from SEC filings since 2019"})
    import yfshim as yf
    px = yf.download(list(T), start="2006-01-01", auto_adjust=True, progress=False)["Close"]  # deep history: events back to 2007
    px["_basket"] = (px[list(T)].pct_change().mean(axis=1).fillna(0) + 1).cumprod()
    desk_memory.fill(px)
    try:
        peers.run()  # related companies' filings (Oklo, NuScale...) as events on our whole basket
    except Exception as e:
        print("peer events failed", e)
    desk_memory.fill(px, archive.EVENTS)
    try:  # past examples the Hunter found (research/hunt/events.json): outcomes from our own prices, never typed in
        playbook._hunted()
        if os.path.exists(playbook.HUNTED):
            desk_memory.fill(px, playbook.HUNTED)
    except Exception as e:
        print("hunted events", e)
    desk_memory.fill(px, discovery.HISTORY)
    desk_memory.fill(px, discovery.PEOPLE)
    try:  # price action as events (rebuilt each day from prices), outcomes filled the same way
        price_events.build(list(T))
        desk_memory.fill(px, price_events.PATH)
    except Exception as e:
        print("price events failed", e)
    try:  # the discovery engine: test every kind of event on everything collected, every night
        res, new = discovery.run()
        st["discovery"] = {k: res[k] for k in ("run_at", "events", "tests_tonight", "tests_ever")} | {"survivors": len(res["survivors"])}
        for s in new[:3]:
            feed.post("researcher", f"New pattern found by the discovery engine: {s['event']} -> {s['avg_pct']:+.2f}% "
                      f"{discovery.PLAIN.get(s['metric'], s['metric'])} ({s['n']} cases; older half {s['older_avg']:+.2f}%, newer half "
                      f"{s['newer_avg']:+.2f}%; it survived the correction for the {res['tests_tonight']} patterns tested tonight). "
                      "It goes into every stock file and the agents' context.", kind="learn",
                      art={"big": "New pattern found", "sub": s["event"][:60]})
    except Exception as e:
        print("discovery failed", e)
    nightly_builders(st, px)
    ev = desk_memory.events()
    st["memory_view"] = {"events": len(ev), "with_outcomes": sum(e.get("r20") is not None for e in ev),
                         "playbooks": desk_memory.all_playbooks(list(T)), "watch": desk_memory.watch_all()[-60:],
                         "recent": [{k: e.get(k) for k in ("date", "ticker", "title", "type", "r0", "r5", "r20")}
                                    for e in sorted(ev, key=lambda e: e["date"])[-40:]]}


# ======================================================================= research lab (evenings + Saturday)
def research_run(st, desk):
    if not CFG.get("research_lab", {}).get("enabled", True) or not desk.available:
        return
    have = sum(1 for t in shadow.trades(st) if "ret5d_pct" in t)
    if have < 120:  # practice trades recorded before the lab existed have no market context: replay them once
        try:
            sh = shadow.run_daily(st, rebuild=True)
            feed.post("shadow", f"Rebuilt the practice-trade record with market context for research: {sh.get('new', 0):,} trades.", kind="data")
        except Exception as e:
            feed.post("system", f"Shadow rebuild failed: {e}"[:200]); return
    try:
        res = research_lab.session(st, desk)
    except Exception as e:
        feed.post("system", f"Research session stopped: {e}"[:200]); return
    good = [research_lab._key(h) for h, r in res if r["verdict"] == "promising"]
    if res:
        notify("Research notes", f"Tested {len(res)} idea(s)." + (f" Promising: {', '.join(good)}." if good else " Nothing held up this time.")
               + " Notes are in Team chat.", tags="microscope", who="researcher")


# ======================================================================= huddle: the team talks when something changed
HUDDLE_ROLES = {"level": "Level Analyst: is the support level near the price still clean, or is it about to break?",
                "whale": "Whale Watcher: what do options, short volume and insider activity say right now?",
                "macro": "Macro Analyst: is this a market-wide or sector-wide move, or just this stock?",
                "engineer": "Plant Engineer: what is physically going on at the plants, mines, mills or enrichment behind this "
                            "(outage, refueling, permit, fuel supply, power prices), which company it really affects and for how long?",
                "investigator": "News Investigator: is there news behind this, and is it new or already priced in?",
                "risk": "Risk Manager: argue against whatever the team leans toward if there is a concrete reason.",
                "pm": "Portfolio Manager: close the huddle with one decision."}


def huddle_reasons(st, prices, now, hawk):
    r = []
    r += [f"fast move: {e}" for e in hawk]
    hc = CFG["huddle"]
    for t, c in st["candidates"].items():
        if t in prices and t not in st["armed"] and 0 <= prices[t] / c["entry"] - 1 <= hc["near_entry_pct"] / 100:
            r.append(f"{t} is within {hc['near_entry_pct']}% of its buy zone ${c['entry']} but no order is resting")
    for t in st["armed"]:
        if t in prices and prices[t] / st["armed"][t]["entry"] - 1 <= hc["near_entry_pct"] / 100:
            r.append(f"{t} is about to reach its resting buy at ${st['armed'][t]['entry']}")
    n_tr = len(st["book"]["trades"]) + sum(1 for t in traded(st) if account.lot(st["book"], t, "trade")["qty"] > 1e-6)
    if n_tr != st.get("huddle_trade_count", n_tr):
        r.append("a trade opened or closed since the last huddle")
    st["huddle_trade_count"] = n_tr
    for t, until in (st.get("boss_watch") or {}).items():
        if str(now.date()) <= until and t in prices:
            last_px = st.setdefault("boss_watch_px", {}).get(t)
            if last_px and abs(prices[t] / last_px - 1) >= 0.01:
                r.append(f"{t} (you asked us to watch it) moved {(prices[t] / last_px - 1) * 100:+.1f}% since we last looked")
            st["boss_watch_px"][t] = prices[t]
    hh, mm = map(int, hc["midday"].split(":"))
    if now.time() >= dt.time(hh, mm) and st["flags"].get(f"midday:{now.date()}") is None:
        st["flags"][f"midday:{now.date()}"] = True
        r.append("midday check-in")
    return r


def huddle(st, desk, ex, data, prices, today, brk_state, hawk):
    hc = CFG.get("huddle", {})
    if not (hc.get("enabled") and desk.available and market.market_open()):
        return
    now = market.now_et()
    reasons = huddle_reasons(st, prices, now, hawk)
    if not reasons:
        return
    last = st.get("huddle_last", 0)
    n_today = sum(1 for d in st.get("huddle_log", []) if d == str(today))
    if unleashed():  # as needed: talk about anything NEW; never re-discuss the same thing in the same hour
        seen = st.setdefault("huddle_seen", {})
        reasons = [r for r in reasons if time.time() - seen.get(r, 0) > 3600]
        if not reasons:
            return
        for r in reasons:
            seen[r] = time.time()
        for k in [k for k, v in seen.items() if time.time() - v > 86400]:
            del seen[k]
    else:
        if time.time() - last < hc["min_minutes_between"] * 60 and not any(x.startswith("fast move") for x in reasons):
            return
        if n_today >= hc["max_per_day"]:
            return
    st["huddle_last"] = time.time()
    st.setdefault("huddle_log", []).append(str(today)); del st["huddle_log"][:-50]
    tickers = sorted({t for t in T if any(t in x for x in reasons)}) or list(T)
    snap = {t: {"price": round(prices[t], 2), "waiting_buy": st["candidates"].get(t), "resting_order": st["armed"].get(t),
                "holding": account.lot(st["book"], t, "trade") if account.lot(st["book"], t, "trade")["qty"] > 1e-6 else None,
                "why_no_setup": (st.get("setup_status") or {}).get(t)} for t in tickers if t in prices}
    ctx = {"why_we_are_talking": reasons, "stocks": snap, "sector_pulse": {k: (st.get("sync") or {}).get(k) for k in ("pulse_up", "basket_vs_avg_pct")},
           "nowcast": st.get("nowcast"), "recent_headlines": [f["title"] for f in st["news_feed"] if f["ticker"] in tickers][-8:],
           "plants_now": plant.snapshot(st)}
    order = (["level"] if any("buy" in x for x in reasons) else []) + (["investigator"] if any("fast move" in x for x in reasons) else []) \
        + (["engineer"] if any("fast move" in x or "sector move" in x for x in reasons) else []) + ["macro", "risk"]
    order = list(dict.fromkeys(order))[: max(1, hc["max_turns"] - 1)]
    with feed.thread("Huddle: " + reasons[0][:70], tickers, kind="huddle"):
        feed.say("chief", "Quick huddle. Why: " + "; ".join(reasons) + ".", to="team")
        asked = []
        for role in order:
            try:
                out = desk.ask(role, "fast", HUDDLE_ROLES[role] + " Speak only if you add something; keep it to 1-3 sentences. "
                               "If you need a specific teammate's view, name them in \"ask\". "
                               '{"say":"","to":"","ask":""}', ctx, max_tokens=300)
            except Exception as e:
                feed.say("system", f"{role} couldn't answer: {e}"[:150]); break
            a = feed.norm_who(out.get("ask"))
            if a in HUDDLE_ROLES and a not in order and a != "pm" and len(asked) < 1:
                asked.append(a); order.append(a)
        try:
            d = desk.ask("pm", "fast", HUDDLE_ROLES["pm"] + " Allowed actions only: none; skip (cancel a waiting buy); exit (sell an "
                         "open trade on clear bad news). You can never buy. Default is none. "
                         '{"say":"","to":"team","action":"none|skip|exit","tickers":[],"reason":""}', ctx, max_tokens=300)
        except Exception as e:
            feed.say("system", f"PM couldn't answer: {e}"[:150]); return
        act, tks = str(d.get("action", "none")).lower(), [t for t in (d.get("tickers") or []) if t in T]
        done = []
        for t in tks:
            if act == "skip" and t in st["candidates"]:
                st["candidates"].pop(t); ex_cancel(st, t, "team huddle"); done.append(f"canceled the waiting buy on {t}")
            elif act == "exit" and account.lot(st["book"], t, "trade")["qty"] > 1e-6:
                ex.exit_trade(t, prices[t], "huddle: " + str(d.get("reason", ""))[:100]); done.append(f"sold {t}")
        feed.say("exec", ("Done: " + "; ".join(done)) if done else "No action. Everything stays as it is.", outcome=True, to="team")
    if done:
        notify("Huddle decision", "; ".join(done) + ". " + str(d.get("reason", ""))[:200], tags="speech_balloon", who="pm")


# ======================================================================= pre-market check-in (7:00-9:25 ET)
def premarket(st, desk, prices, today):
    now = market.now_et()
    if now.weekday() >= 5 or market.is_holiday(today) or not (dt.time(7, 0) <= now.time() <= dt.time(9, 25)) or st["flags"].get(f"premarket:{today}"):
        return
    st["flags"][f"premarket:{today}"] = True
    try:
        st["nowcast"] = signals.nowcast(T)
        st["nowcast_date"] = str(today)
    except Exception as e:
        st["nowcast"] = {"error": str(e)[:100]}
    g = [f"{t} {v['expected_gap_pct']:+.1f}%" for t, v in (st.get("nowcast") or {}).items() if isinstance(v, dict) and v.get("expected_gap_pct") is not None]
    try:  # what came in since the last close, rated 6+ (overnight_pack), instead of just the last 12 headlines
        ov = overnight_pack(st, now)
    except Exception as e:
        print("overnight pack", e); ov = {}
    heads = ([f"{x['ticker']} {x['materiality']}/10: {x['title']} ({x['published']})" for x in ov.get("stories", [])]
             or [f"{f['ticker']}: {f['title']}" for f in st.get("news_feed", [])[-12:]])
    waiting = {t: c["entry"] for t, c in st["candidates"].items()}
    try:  # reminders found to be wrong never come back (research/reminder_fixes.json)
        desk_memory.watch_fix()
    except Exception as e:
        print("reminder fixes", type(e).__name__, str(e)[:120])
    due = sorted(desk_memory.watch_mark(today), key=lambda x: not x.get("owner"))  # the ones Faudel asked for come first
    for x in due:
        mine = bool(x.get("owner"))
        feed.post("chief" if mine else (x.get("by") or "chief"),
                  (f"You asked us to remind you (saved {x['written']}): " if mine else f"Reminder written {x['written']}: ") + x["what"],
                  [x["ticker"]] if x.get("ticker") in T else [], kind="alert",
                  art={"big": f"Today: {x['what'][:50]}", "sub": f"Your reminder from {x['written']}" if mine else f"Noted by the team on {x['written']}"})
    mine = [x for x in due if x.get("owner")]
    if mine:  # his own reminders also reach his phone: one push for the day, whole (it waits for 8 AM with the quiet hours)
        notify("Your reminders for today", "\n".join("- " + _trim(x["what"], 200) for x in mine[:8])
               + (f"\n(+{len(mine) - 8} more on the page)" if len(mine) > 8 else ""), tags="calendar", who="chief", solo=True)
    with feed.thread(f"Pre-market check-in {today:%a %b %d}", T, kind="morning"):
        if due:
            feed.say("chief", "From the memory, due now: " + "; ".join(f"{x['what']} (noted {x['written']})" for x in due), to="team")
        if ov.get("stories") or ov.get("sources_down"):
            feed.say("chief", f"Since the close ({ov['since']}): "
                     + ("; ".join(f"{x['ticker']} {x['materiality']}/10 {x['title'][:90]} ({x['published']})" for x in ov["stories"][:5])
                        or "nothing rated 6+ came in overnight")
                     + (f". Sources down: {', '.join(ov['sources_down'])[:160]}" if ov.get("sources_down") else "") + ".", to="team")
        feed.say("chief", f"Morning, team. Market opens at 9:30. Watching {len(T)} stocks; setups waiting on "
                 f"{', '.join(f'{t} at ${p}' for t, p in waiting.items()) or 'none yet'}. Nowcast, what did Asia say?", to="nowcast")
        feed.say("nowcast", ("Asia's close points to these opens: " + ", ".join(g) + ". That gets priced in at 9:30, so it's context, not a trade.")
                 if g else "No fresh Asia close to read yet.", to="chief")
        if desk.available:
            ctx = {"overnight_headlines": heads, "overnight": ov, "nowcast": st.get("nowcast"), "waiting_setups": st["candidates"],
                   "coming_up_from_memory": desk_memory.watch_due(today, 7),
                   "last_prices": {t: prices.get(t) for t in T}, "research_notebook": research_lab.highlights(st),
                   "local_intel_overnight": intel_brief()}
            try:
                desk.ask("macro", "fast", "Macro Analyst at the pre-market check-in: what matters before the open today (futures mood, "
                         "calendar, overnight sector news)? 2-3 sentences. " '{"say":"","to":""}', ctx, max_tokens=300)
                desk.ask("pm", "fast", "Portfolio Manager closing the pre-market check-in: the plan for the open in 1-2 sentences "
                         "(which waiting setups matter, what would make us cancel one). You can't buy before 9:30. "
                         '{"say":"","to":"team"}', ctx, max_tokens=250)
            except Exception as e:
                feed.say("system", f"Agents unavailable: {e}"[:150])
    feed.post("chief", "Pre-market check-in done: " + (("Asia points to " + ", ".join(g) + ". ") if g else "")
              + (f"Setups waiting on {', '.join(waiting)}." if waiting else "No setups waiting yet.") + " Morning meeting at 9:31.",
              list(waiting), kind="alert", art={"big": "Good morning", "sub": "Pre-market check-in. Open the conversation to see the plan."})


# ======================================================================= panic-day rebound (strategy #2, paper first)
def _dayret(df):
    c = df.Close.dropna()
    return float(c.iloc[-1] / c.iloc[-2] - 1) if len(c) > 2 else 0.0


RELATED_PICKS = set()


def gap_bank(st, ex, data, prices, today, now):
    """Bank the jump: a panic-rebound stock that opens 5%+ above yesterday's close is sold right after the open and
    bought back near the close (unless the trade would have ended today anyway). Research 2026-11-23 (gap_bank_panic):
    our stocks earn most of their gains overnight and fade during the day after big gap-ups (2008-2026 average -0.44%
    open to close after a 2%+ gap; weaker since 2021). On the live panic trades, with 0.4% for costs and selling at 9:35:
    2008-2018 +0.8% -> +3.2% per trade, 2019-2026 +5.09% -> +5.05% (both halves equal). Insurance for bad years, free in good ones."""
    cfg = CFG.get("panic_rebound", {})
    pct = cfg.get("gap_bank_pct", 5.0)
    if not pct:
        return
    book, bank = st["book"], st.setdefault("gap_banked", {})
    t_now = now.time()
    if dt.time(9, 35) <= t_now <= dt.time(10, 15):
        for t, lots in list(book["lots"].items()):
            L = lots.get("panic") or {}
            if L.get("qty", 0) <= 1e-6 or L.get("opened") == str(today) or t in bank or t not in data or not prices.get(t):
                continue
            d = data[t]
            prev = d.Close[[x.date() < today for x in d.index]].dropna()
            if not len(prev):
                continue
            jump = prices[t] / float(prev.iloc[-1]) - 1
            if jump * 100 < pct or st["flags"].get(f"gapbank:{t}:{today}"):
                continue
            st["flags"][f"gapbank:{t}:{today}"] = True
            avg = L["cost"] / L["qty"]
            bank[t] = {"date": str(today), "meta": {k: v for k, v in L.items() if k not in ("qty", "cost", "selling", "exit_reason")},
                       "anchor": L.get("anchor") or avg, "proceeds": round(L["qty"] * prices[t], 2), "jump_pct": round(jump * 100, 1)}
            ex.exit_panic(t, prices[t], f"banked the jump: opened {jump * 100:+.1f}% vs yesterday's close; buying back near the close", tag="prg")
            feed.post("exec", f"Banked the jump on {t}: it opened {jump * 100:+.1f}% above yesterday's close, so I sold right after the open. "
                      "Our stocks usually give back part of a big morning jump during the day and make their gains overnight. "
                      "I buy it back near the close, unless the trade is due to end today or it's already +10% from where we bought.", [t],
                      kind="trade", art={"big": f"Banked {t} {jump * 100:+.1f}%", "sub": "Buying back near the close"})
    if market.cclock(now) >= dt.time(15, 45):
        for t, b in list(bank.items()):
            if b["date"] != str(today) or b.get("done"):
                if b["date"] < str(today - dt.timedelta(days=5)):
                    bank.pop(t, None)
                continue
            b["done"] = True
            px, anchor, m = prices.get(t), b["anchor"], b["meta"]
            if not px:
                continue
            if str(today) >= str(m.get("exit_on") or "9999") or px >= anchor * (1 + cfg.get("take_profit_pct", 10) / 100):
                feed.post("exec", f"{t}: not buying back. The trade was due to end today (or it's already +10% from our buy), "
                          f"so this morning's sale at ${b.get('sold_at', 0):.2f} was the exit.", [t], kind="trade")
                continue
            ex.buy_market(t, min(b.get("proceeds", 0), spendable(st, today)), px, "prr", {**m, "anchor": anchor},
                          f"buy back {t} after banking the morning jump")
            feed.post("exec", f"Bought {t} back at about ${px:.2f} (sold this morning at ${b.get('sold_at', 0):.2f}). Same plan: sell at "
                      f"+10% from the original ${anchor:.2f} near a close, or on {m.get('exit_on')}.", [t], kind="trade")


def panic_check(st, desk, ex, data, prices, today, brk_state, now, force=False):
    """Market falls 2%+, a stock falls 3%+ and sits 15%+ under its 20-day high: buy near the close, sell 6 sessions later.
    Tested 2019-2026 on 61 such days: +5.3% average over 6 days, up 70% of the time; loses 15-21% when the panic is the
    start of a crash (Mar 2020, May 2022) and stops didn't help, so the protection is position size."""
    cfg = CFG.get("panic_rebound", {})
    if not cfg.get("enabled"):
        return
    book = st["book"]
    late = market.cclock(now) >= dt.time(15, 38)
    for t, lots in list(book["lots"].items()):  # exits: 6 sessions later, near the close (or the first run after)
        L = lots.get("panic") or {}
        if L.get("qty", 0) <= 1e-6 or not L.get("exit_on"):
            continue
        px, avg = prices.get(t, L["cost"] / L["qty"]), L["cost"] / L["qty"]
        if str(today) > L["exit_on"] or (str(today) == L["exit_on"] and late):
            ex.exit_panic(t, px, f"panic-day rebound: held {cfg.get('hold_sessions', 6)} sessions")
        base = L.get("anchor") or avg  # after a banked jump the +10% still counts from the original buy price
        if late and L.get("opened") != str(today) and px >= base * (1 + cfg.get("take_profit_pct", 10) / 100):
            ex.exit_panic(t, px, f"panic-day rebound: up {(px / base - 1) * 100:.1f}%, took the profit early")
        elif late and L.get("opened") != str(today) and t in data and not st["flags"].get(f"missedexit:{t}:{today}"):
            hi = float(data[t].High.iloc[-1]); tp = base * (1 + cfg.get("take_profit_pct", 10) / 100)
            if hi >= tp > px:
                st["flags"][f"missedexit:{t}:{today}"] = True
                instant_review(st, "missed_exit", f"{t} touched +10% today but closed below, so we didn't sell",
                               {"ticker": t, "bought": round(avg, 2), "high_today": round(hi, 2), "now": round(px, 2), "target": round(tp, 2),
                                "rule": "sell near a close at +10% or on the sell date",
                                "history": "Of 153 past panic trades, 62 touched +10% intraday and closed below; they still finished +10.7% avg, 92% up."},
                               [t])
    for e in st.get("panic_log", []):  # practice record: every trigger is tracked, bought or not
        if e.get("result") is None and str(today) > e["exit_on"] and e["ticker"] in data:
            c = data[e["ticker"]].Close
            px = c[c.index <= pd_ts(e["exit_on"])]
            if len(px):
                e["result"] = round((float(px.iloc[-1]) / e["price"] - 1) * 100, 2)
                if e.get("rule_size_pct") and e.get("size_pct") and e["size_pct"] != e["rule_size_pct"]:  # did the PM's sizing help?
                    sc = st.setdefault("pm_size_score", {"calls": 0, "extra_pct_of_account": 0.0})
                    sc["calls"] += 1
                    sc["extra_pct_of_account"] = round(sc["extra_pct_of_account"] + e["result"] * (e["size_pct"] - e["rule_size_pct"]) / 100, 3)
                    e["pm_size_effect_pct"] = round(e["result"] * (e["size_pct"] - e["rule_size_pct"]) / 100, 3)
                feed.post("researcher", f"Panic-day rebound result: {e['ticker']} picked on {e['date']} at ${e['price']}, "
                          f"{e['result']:+.2f}% after {cfg.get('hold_sessions', 6)} sessions" + (" (we bought it)." if e.get("bought") else " (practice, not bought).")
                          + (f" The PM had said {e['pm_view']}" + (f" ({e['pm_why']})" if e.get("pm_why") else "") + "." if e.get("pm_view") else "")
                          + (f" The PM sized it {e['size_pct']}% instead of the rule's {e['rule_size_pct']}%, which "
                             f"{'added' if e['pm_size_effect_pct'] >= 0 else 'cost'} {abs(e['pm_size_effect_pct']):.2f}% of the account." if e.get("pm_size_effect_pct") is not None else ""),
                          [e["ticker"]], kind="learn")
    held = {t: l["panic"] for t, l in book["lots"].items() if l.get("panic", {}).get("qty", 0) > 1e-6 and l["panic"].get("opened") != str(today)}
    if held and late and not st["flags"].get(f"panic_check:{today}"):
        st["flags"][f"panic_check:{today}"] = True
        rows = {t: {"bought": round(L["cost"] / L["qty"], 2), "now": round(prices.get(t, 0), 2),
                    "pct": round((prices.get(t, 0) / (L["cost"] / L["qty"]) - 1) * 100, 2), "sell_on": L.get("exit_on")} for t, L in held.items()}
        with feed.thread(f"Panic trades check-in {today:%b %d}", list(held), kind="huddle"):
            feed.say("exec", "Where the panic-day trades stand: " + "; ".join(f"{t} {v['pct']:+.1f}% (bought ${v['bought']}, now ${v['now']}, sells {v['sell_on']})"
                     for t, v in rows.items()) + f". Rule: sell at +{cfg.get('take_profit_pct', 10)}% near a close, otherwise on the sell date.", to="team")
            if desk.available:
                ctx = {"panic_trades": rows, "market_today_pct": round(_dayret(data["SPY"]) * 100, 2) if "SPY" in data else None,
                       "recent_headlines": [f"{f['ticker']}: {f['title']}" for f in st.get("news_feed", [])[-12:]], "local_intel": intel_brief(5)}
                try:
                    desk.ask("macro", "fast", "Macro Analyst, daily check on the panic-day rebound trades: is the market calming (rebound "
                             "on track) or is this turning into a real crash? Name what you see. 1-2 sentences. "
                             '{"say":"","to":"team"}', ctx, max_tokens=250)
                    desk.ask("risk", "fast", "Risk Manager, daily check on the panic-day trades: anything that changes the risk (news on one "
                             "stock, the selloff spreading)? The rule sells on the date or at +10%; you can't change it, but say if "
                             "you'd want the owner to know something. 1-2 sentences. "
                             '{"say":"","to":"team"}', ctx, max_tokens=250)
                except Exception as e:
                    feed.say("system", f"Agents unavailable: {e}"[:150])
    if not (force or (dt.time(15, 30) <= market.cclock(now) <= dt.time(15, 58))) or st["flags"].get(f"panic:{today}") or "SPY" not in data:
        return
    st["flags"][f"panic:{today}"] = True
    spy = _dayret(data["SPY"])
    if spy > -cfg.get("market_drop_pct", 2) / 100 and not force:
        return
    hits = []
    for t in T:
        if t not in data or len(data[t]) < 25:
            continue
        r, c = _dayret(data[t]), data[t].Close
        dd = float(c.iloc[-1] / c.iloc[-20:].max() - 1)
        if r <= -cfg.get("stock_drop_pct", 3) / 100 and dd <= -cfg.get("below_high_pct", 15) / 100:
            hits.append((r, dd, t))
    hits.sort()
    rel = cfg.get("related_universe") or []
    if len(hits) < cfg.get("max_names", 3) and rel:  # nuclear first; empty slots go to the related stocks (tested: more trades, same quality)
        try:
            import yfshim as yf
            raw = yf.download(rel, period="4mo", auto_adjust=True, progress=False)
            extra = []
            for t in rel:
                if t in T or t not in raw["Close"]:
                    continue
                c = raw["Close"][t].dropna(); v = raw["Volume"][t].dropna()
                if len(c) < 45 or float(c.iloc[-1]) < 3 or float((c * v).tail(60).mean()) < 20e6:
                    continue
                r_, dd_ = float(c.iloc[-1] / c.iloc[-2] - 1), float(c.iloc[-1] / c.iloc[-20:].max() - 1)
                if r_ <= -cfg.get("stock_drop_pct", 3) / 100 and dd_ <= -cfg.get("below_high_pct", 15) / 100:
                    extra.append((dd_, r_, t, float(c.iloc[-1])))
            for dd_, r_, t, px in sorted(extra)[: cfg.get("max_names", 3) - len(hits)]:
                hits.append((r_, dd_, t)); prices[t] = px
                RELATED_PICKS.add(t)
        except Exception as e:
            print("related panic picks", e)
    if not hits:
        if spy <= -0.02:
            feed.post("chief", f"The market is down {spy * 100:.1f}% today, but none of our stocks is beaten down enough for the panic-day "
                      "rebound (needs -3% today and 15%+ under its 20-day high). No buys.", kind="alert")
        return
    vix = None
    try:
        import yfshim as yf
        vix = float(yf.download("^VIX", period="5d", auto_adjust=True, progress=False)["Close"].dropna().iloc[-1].squeeze())
    except Exception as e:
        print("vix", e)
    steps = cfg.get("size_steps", [10, 15, 25, 40, 50])
    below_trend = False
    try:  # crash brake: research 2026-11-23 (panic_rule_2008): S&P under its 200-day average -> smallest size only
        import yfshim as yf
        sc = yf.download("SPY", period="14mo", auto_adjust=True, progress=False)["Close"].dropna().squeeze()
        below_trend = bool(sc.iloc[-1] < sc.rolling(200).mean().iloc[-1])
    except Exception as e:
        print("spy trend", e)

    def rule_step(r):
        """Tested 2019-2026 (153 trades): calm-market first shocks (VIX under 25) and full capitulation (VIX 40+) rebound best;
        the grinding middle (VIX 25-40) is weakest. Stocks down 8%+ on the day rebound more than ones down 3-5%."""
        s = 0 if vix is None else (1 if (vix < 25 or vix >= 40) else -1)
        s += 1 if r <= -0.08 else (-1 if r > -0.05 else 0)
        if below_trend and cfg.get("small_below_200d", True):
            return 0  # 2008-2018 the rule lost money sizing up into a falling market (-65% drop); smallest size there cut it to -41%
        return max(0, min(len(steps) - 1, 2 + s))
    exit_on = sessions_after(str(today), cfg.get("hold_sessions", 6))
    eq = brk_state["equity"]
    room = max(0.0, eq * cfg.get("max_total_pct", 45) / 100 - sum(l.get("panic", {}).get("qty", 0) * prices.get(t, 0) for t, l in book["lots"].items()))
    cash = spendable(st, today)
    blocked = brk_state.get("no_new_today") and not unleashed()
    bought = []
    with feed.thread(f"Panic day {today:%b %d}: market {spy * 100:+.1f}%", [t for _, _, t in hits], kind="huddle"):
        feed.say("chief", f"Panic day: the market is {spy * 100:+.1f}% and {len(hits)} of our stocks fit the rebound setup: "
                 + ", ".join(f"{t} {r * 100:+.1f}% today, {dd * 100:.0f}% under its high" for r, dd, t in hits)
                 + f". History on 61 days like this: +5.3% average over 6 sessions, up 70% of the time.", to="team")
        views = {}
        if desk.available:
            ctx = {"market_today_pct": round(spy * 100, 2), "vix": vix, "setups": [{"ticker": t, "today_pct": round(r * 100, 2), "under_20d_high_pct": round(dd * 100, 1),
                   "rule_size_pct": steps[rule_step(r)]} for r, dd, t in hits], "rule_picks": [t for _, _, t in hits[: cfg.get("max_names", 3)]],
                   "size_steps_pct": steps, "sp500_below_200_day_average": below_trend,
                   "crash_brake": "When the S&P is under its 200-day average every panic buy is the smallest size (10%). 2008-2018 the rule "
                                  "lost money sizing up into falling markets; this brake turned -2.1%/yr into +1.5%/yr and cut the worst drop from -65% to -41%.",
                   "what_sizes_the_bet": {"VIX under 25": "+7.3% avg, 77% up", "VIX 25-40": "+2-3% avg, 61-66% up (weakest)",
                                          "VIX 40+": "+11.7% avg, 83% up", "stock down 8%+ today": "+7.9%", "stock down 3-5%": "+3.7%"},
                   "history": {"all_61_panic_days_6d_avg_pct": 5.3, "up_share": 0.70, "market_down_3pct_plus_days_avg_pct": 1.9,
                               "market_down_2_to_3pct_days_avg_pct": 7.6, "worst_days": "-15% to -21% (Mar 2020, May 2022)",
                               "sector_only_panics": "no edge"},
                   "recent_headlines": [f"{f['ticker']}: {f['title']}" for f in st.get("news_feed", [])[-15:]], "local_intel": intel_brief(6)}
            try:
                pmv = team_debate(st, desk, "It's a market panic day and the panic-day rebound rule is about to buy the picks near the close. "
                                  "Is this a one-off scare or the start of a crash? Is any pick falling on its OWN bad news? How big should each bet be?",
                                  ctx, "The rules buy the picks (that's what was tested) and set a size for each (rule_size_pct). You decide the "
                                  "final size: keep it, or move it ONE step up or down on size_steps_pct, based on the debate. Your sizing is "
                                  "scored against the rule's. Also say buy or skip as your own view. "
                                  '{"say":"","to":"team","views":[{"ticker":"","view":"buy|skip","size":"up|same|down","why":""}]}',
                                  max_tokens=700)
                views = {v.get("ticker"): v for v in (pmv or {}).get("views") or [] if isinstance(v, dict)}
            except Exception as e:
                feed.say("system", f"Agents unavailable: {e}"[:150])
        feed.say("risk", "The danger is the day this is the start of a crash (March 2020, May 2022: -15% to -21%) and a stop "
                 "won't save us, so size is the protection. Today's sizes follow the conditions"
                 + (f" (VIX {vix:.0f}): " if vix else ": ") +
                 f"between {steps[0]}% and {steps[-1]}% per stock, {cfg.get('max_total_pct', 100)}% total at most. "
                 f"We sell at +{cfg.get('take_profit_pct', 10)}% near a close, or on {exit_on} no matter what.", to="chief")
        for r, dd, t in hits[: cfg.get("max_names", 3)]:
            k = rule_step(r)
            nudge = ((views.get(t) or {}).get("size") or "same").lower()
            k2 = max(0, min(len(steps) - 1, k + (1 if nudge == "up" else -1 if nudge == "down" else 0)))
            if below_trend and cfg.get("small_below_200d", True):
                k2 = 0  # the crash brake isn't up for debate
            dollars = min(eq * steps[k2] / 100 * dd_mult(st), room, cash)
            L = account.lot(book, t, "panic")
            rec = {"date": str(today), "ticker": t, "price": round(prices[t], 2), "day_pct": round(r * 100, 2), "below_high_pct": round(dd * 100, 1),
                   "market_pct": round(spy * 100, 2), "exit_on": exit_on, "result": None, "bought": False,
                   "pm_view": (views.get(t) or {}).get("view"), "pm_why": (views.get(t) or {}).get("why"),
                   "vix": vix, "rule_size_pct": steps[k], "size_pct": steps[k2], "pm_size": nudge}
            if blocked or L["qty"] > 1e-6 or dollars < 5:
                rec["skipped"] = "brakes" if blocked else ("already holding" if L["qty"] > 1e-6 else "no cash left")
            else:
                meta = {"setup": "panic_rebound", "by": "rules", "exit_on": exit_on, "stop": None, "target": None,
                        "why": f"market {spy * 100:+.1f}%, {t} {r * 100:+.1f}% today and {dd * 100:.0f}% under its 20-day high"}
                if ex.buy_market(t, dollars, prices[t], "pr", meta, "panic-day rebound buy near the close"):
                    rec["bought"], rec["dollars"] = True, round(dollars, 2)
                    room -= dollars; cash -= dollars; bought.append(f"{t} ${dollars:.0f}")
            st.setdefault("panic_log", []).append(rec)
        st["panic_log"] = st["panic_log"][-300:]
        feed.say("exec", ("Bought near the close: " + ", ".join(bought) + f". Selling on {exit_on}.") if bought
                 else "No buys placed (" + ", ".join(sorted({x.get("skipped", "") for x in st["panic_log"][-len(hits[: cfg.get("max_names", 3)]):] if x.get("skipped")})) + "); tracked as practice.",
                 to="team", outcome=True)
    feed.post("chief", f"Panic-day rebound: market {spy * 100:+.1f}%. " + (f"Bought {', '.join(bought)}, selling {exit_on}." if bought
              else "Setup found, nothing bought; tracking it as practice."), [t for _, _, t in hits], kind="alert",
              art={"big": f"Panic day: {len(hits)} rebound setup{'s' if len(hits) != 1 else ''}", "sub": f"Market {spy * 100:+.1f}%. Hold 6 sessions"})
    notify("Panic-day rebound", (f"Bought {', '.join(bought)} near the close; selling {exit_on}." if bought else
           f"{len(hits)} setups, nothing bought."), tags="zap")


def instant_review(st, kind, title, facts, tickers=()):
    """Review a mistake the moment it happens: what went wrong, the lesson, and a fix to test. Lessons go into every
    agent's prompt from then on; fixes go to Saturday's research session. Capped per day to keep the cost tiny."""
    desk = DESK.get("d")
    today = str(market.now_et().date())
    n = sum(1 for x in st.get("lessons", []) if x.get("date") == today)
    if not (desk and desk.available) or n >= CFG.get("learning", {}).get("instant_reviews_per_day", 8):
        st.setdefault("lessons", []).append({"date": today, "kind": kind, "title": title, "lesson": None, "facts": facts})
        return
    try:
        with feed.thread(f"Instant review: {title}"[:90], list(tickers), kind="postmortem"):
            out = desk.ask("review", "fast", "Reviewer doing an INSTANT review of something that just went wrong or cost money. "
                           "In plain words: what happened, whether it was bad luck or a bad rule/decision (be honest: one bad "
                           "outcome isn't proof a rule is wrong), the lesson in one sentence the whole team should remember, and "
                           "a fix worth testing on history (or 'none' if it's normal noise). "
                           '{"say":"","to":"team","lesson":"","bad_luck_or_bad_rule":"luck|rule|decision","fix":""}',
                           {"what": kind, "facts": facts, "past_lessons": [x["lesson"] for x in st.get("lessons", []) if x.get("lesson")][-8:]},
                           max_tokens=600)
    except Exception as e:
        print("instant review", e); return
    rec = {"date": today, "kind": kind, "title": title, "lesson": out.get("lesson"), "cause": out.get("bad_luck_or_bad_rule"), "fix": out.get("fix")}
    st.setdefault("lessons", []).append(rec)
    del st["lessons"][:-120]
    fix = str(out.get("fix") or "")
    if fix and fix.lower() not in ("none", "n/a", ""):
        st.setdefault("research_queue", []).append({"q": f"Instant review fix ({kind}): {fix}", "date": today})
    feed.post("review", (out.get("say") or title) + (f"\n\nLesson: {out['lesson']}" if out.get("lesson") else "")
              + (f"\nFix to test Saturday: {fix}" if fix and fix.lower() not in ("none", "n/a") else ""),
              list(tickers), kind="learn", art={"big": title[:60], "sub": "Instant review: the team learns from it right away"})


def watch_mistakes(st, prices, data, today, now):
    """Spot the mistakes as they happen: sold too early, a rule's skipped buy that would have won."""
    keep = []
    for a in st.get("after_sale", []):  # sold too early: the stock ran 5%+ above our exit within 3 sessions
        if sessions_after(a["date"], 3) < str(today) or a["ticker"] not in prices:
            continue
        if not a.get("flagged") and prices[a["ticker"]] >= a["exit"] * 1.05:
            a["flagged"] = True
            instant_review(st, "sold_too_early", f"{a['ticker']} ran {(prices[a['ticker']] / a['exit'] - 1) * 100:+.1f}% after we sold",
                           a, [a["ticker"]])
        keep.append(a)
    st["after_sale"] = keep[-40:]
    keep = []
    for c in st.get("cancels", []):  # a waiting buy the rules canceled: would it have filled and hit its target?
        t = c["ticker"]
        if t not in prices or str(today) > sessions_after(c["valid_until"], 3):
            continue
        px = prices[t]
        if not c.get("would_fill") and px <= c["entry"]:
            c["would_fill"] = str(today)
        if c.get("would_fill") and not c.get("done"):
            if c.get("stop") and px <= c["stop"]:
                c["done"] = "rule saved us"
                st.setdefault("lessons", []).append({"date": str(today), "kind": "rule_saved", "title": f"Skipping {t} avoided a stop-out",
                                                     "lesson": f"The {c.get('why', 'rule')} that canceled {t} avoided a loss.", "facts": c})
            elif c.get("target") and px >= c["target"]:
                c["done"] = "rule cost us"
                instant_review(st, "rule_cost", f"Canceled {t} buy would have hit its target", c, [t])
        keep.append(c)
    st["cancels"] = keep[-40:]


def spy_close_on(st, day):
    b = st.get("benchmark") or {}
    sh = (b.get("shares") or {}).get("SPY")
    pts = [(d, v) for d, v in (b.get("equity") or []) if d <= day]
    return round(pts[-1][1] / sh, 2) if sh and pts else None


def score_calls(st, prices, today):
    """Every agent prediction ("CCJ up within 5 days") is graded at the official close of its last session, the session
    after (grading.py: the Dec 2 audit's fixes); the tally is each agent's track record, rebuilt from the graded calls."""
    import grading
    wrong = []
    due = []
    for c in st.get("calls", []):
        if c.get("result") is not None and st["flags"].get("calls_regraded") == "2026-12-02":
            continue
        end = sessions_after(c["date"], c["days"])
        if end >= str(today):  # its last session isn't over yet (graded the next session, with that day's official close)
            continue
        due.append((c, end))
    if due:
        tick = {"SPY"} | {c["ticker"] for c, _ in due} | {g for c, _ in due for g in grading.members(c["ticker"])}
        closes = grading.official_closes(tick, min(e for _, e in due), str(today))
        roles = set()
        for c, end in due:
            old = c.get("result")
            px = closes.get((c["ticker"], end))
            mates = {g: closes.get((g, end)) for g in grading.members(c["ticker"]) if g != c["ticker"]}
            spy = closes.get(("SPY", end))
            if px is None:
                if old is not None:  # an earlier grade with no official close to check it against: leave it
                    continue
                if sessions_after(end, grading.LATE_SESSIONS) > str(today) or c["ticker"] not in prices:
                    continue  # wait for the official close
                px, mates, spy = prices[c["ticker"]], {g: prices.get(g) for g in mates}, prices.get("SPY")
                c["graded_with"] = "live price (no official close for its last day)"
            try:
                if not c.get("spy"):  # calls made before Nov 29 didn't save the S&P: its close that day from the benchmark record
                    c["spy"] = spy_close_on(st, c["date"])
                grading.grade(c, px, mates, spy)
                c["graded_on"] = end
            except Exception as e:
                print("call grading", type(e).__name__, e)
                continue
            if old is not None and old != c["result"]:
                c["regraded"] = f"was {old} (graded at the open of its last day, or on the absolute move)"
            roles.add(c["role"])
            if old is None and c["result"] == "wrong":
                wrong.append(c)
        st["flags"]["calls_regraded"] = "2026-12-02"
        st["track"] = grading.track(st.get("calls", []))
        for role in roles:  # an agent that keeps missing gets its instructions rewritten (by the Hunter), tested on the bench first
            t = st["track"].get(role) or {}
            try:
                if "@" not in role and grading.needs_rewrite(t):
                    misses = [x for x in st.get("calls", []) if x.get("role") == role and x.get("claim_true") is False][-12:]
                    hunt.add("agent_rewrite", f"{role}|{today:%Y-%m}", f"The {role} agent's calls score worse than a coin flip: rewrite its instructions",
                             {"role": role, "record": {k: t.get(k) for k in ("calls", "right", "forecasts", "leans", "bets", "days", "brier_n", "brier_sum", "lucky")},
                              "misses": [{k: x.get(k) for k in ("date", "ticker", "direction", "days", "p", "vs", "move_pct", "group_move_pct", "why")} for x in misses]},
                             priority=4)
            except Exception as e:
                print("rewrite queue", e)
    try:  # the team book: score the team's picks, then re-rank the team (one record, one pot of money, shared by everyone)
        done = teambook.score_picks(st, prices, today, lambda d, n: sessions_after(d, n) <= str(today))
        for p in done:
            feed.post("pm", f"Team pick scored: {p['ticker']} ({'real money' if p.get('real') else 'practice'}) {p.get('move_pct', 0):+.1f}% over "
                      f"{p['days']} sessions, {p.get('excess_pct', 0):+.1f}% vs the S&P. Our pick, our result.", [p["ticker"]], kind="data")
        if done or st["flags"].get("team_ranked") != str(today):
            st["flags"]["team_ranked"] = str(today)
            ch = teambook.evaluate(st, CFG.get("team_book"), today)
            if ch:
                old, new, why = ch
                tm = st["team_seat"]
                feed.post("gate", f"The team {'moved up' if new > old else 'moved down'} to {tm['name']}: {why}."
                          + (f" The team now trades its picks with {tm['size_pct']}% of the account each, {tm['max_open']} at a time."
                             if tm.get("size_pct") else " Picks are practice again until the record recovers."),
                          [], kind="alert", art={"big": f"Team: {tm['name']}", "sub": "Earned together" if new > old else "A lesson for all of us"})
                notify(f"Team {'promoted' if new > old else 'demoted'}: {tm['name']}", why[:250], tags="trophy" if new > old else "small_red_triangle_down")
    except Exception as e:
        print("team book", e)
    if wrong:
        instant_review(st, "wrong_calls", f"{len(wrong)} wrong prediction{'s' if len(wrong) > 1 else ''} by the team",
                       [{k: c.get(k) for k in ("role", "ticker", "direction", "days", "move_pct", "why")} for c in wrong],
                       sorted({c["ticker"] for c in wrong}))


def mistakes_review(st, desk, today, now):
    """Friday after the close: the team lists the week's mistakes (losses, missed winners, wrong calls, rules that cost money),
    and proposes ONE fix. The fix goes to Saturday's research session to be tested before anything changes."""
    if not (now.weekday() == 4 and now.time() >= dt.time(16, 30)) or st["flags"].get(f"mistakes:{today}") or not desk.available:
        return
    st["flags"][f"mistakes:{today}"] = True
    week = str(today - dt.timedelta(days=7))
    book = st["book"]
    pack = {"closed_trades_this_week": [x for x in book["trades"] if str(x.get("exit_time", "")) >= week],
            "panic_results_this_week": [e for e in st.get("panic_log", []) if e.get("result") is not None and e.get("exit_on", "") >= week],
            "agent_calls_scored_this_week": [c for c in st.get("calls", []) if c.get("result") and c["date"] >= week],
            "track_records": st.get("track"), "why_no_buys": st.get("setup_status"),
            "pm_sizing_score": st.get("pm_size_score"), "conviction_record": conviction_record(st),
            "notes_audit": st.get("notes_audit"), "recent_team_decisions": [c["title"] for c in st.get("chats", [])[-25:]],
            "owner_posts_this_week": [p["text"] for p in st.get("feed", []) if p.get("who") == "owner" and p.get("t", "") >= week]}
    try:
        with feed.thread(f"Mistakes review, week of {today - dt.timedelta(days=4):%b %d}", [], kind="research"):
            out = desk.ask("review", "smart", "Reviewer running the weekly MISTAKES review. Be specific and honest: list this week's "
                           "mistakes (losing trades and why, winners we missed or sold too early/late, agent calls that were wrong, "
                           "rules that cost money, anything the owner had to point out). Put a dollar or % cost on each when you can. "
                           "Then propose exactly ONE fix, written as a testable rule (what to change and what result would prove it). "
                           "It will be tested on history before anything changes. "
                           '{"say":"","to":"team","mistakes":[{"what":"","cost":"","lesson":""}],"fix":{"rule":"","test":""}}',
                           pack, max_tokens=1200)
        fix = (out.get("fix") or {}) if isinstance(out.get("fix"), dict) else {}
        st.setdefault("mistakes_log", []).append({"date": str(today), "mistakes": out.get("mistakes"), "fix": fix})
        del st["mistakes_log"][:-30]
        if fix.get("rule"):
            st.setdefault("research_queue", []).append({"q": f"Mistakes review fix: {fix['rule']} Test: {fix.get('test', '')}", "date": str(today)})
        ms = [m for m in (out.get("mistakes") or []) if isinstance(m, dict)]
        feed.post("review", (out.get("say") or "Weekly mistakes review.") + ("\n\n" + "\n".join(
            f"- {m.get('what')}" + (f" (cost: {m.get('cost')})" if m.get("cost") else "") + (f". Lesson: {m.get('lesson')}" if m.get("lesson") else "")
            for m in ms[:6]) if ms else "") + (f"\n\nProposed fix (tested Saturday before anything changes): {fix['rule']}" if fix.get("rule") else ""),
                  kind="learn", art={"big": "Mistakes review", "sub": f"{len(ms)} mistake{'s' if len(ms) != 1 else ''} found, 1 fix to test"})
    except Exception as e:
        print("mistakes review", e)


def read_results(st, desk, t, f):
    """Read one results release: numbers, guidance, and every dated promise, which goes on the calendar to be checked."""
    with feed.thread(f"{t} results, {f['date']}", [t], kind="news"):
        out = desk.ask("investigator", "fast", "News Investigator reading a company's official RESULTS release (filed with the SEC). "
                       "If this is not actually the quarterly/annual results, set is_results false and stop. Otherwise pull out: the "
                       "key numbers that matter for the stock (production, revenue, profit, cash, contracts), the guidance, and every "
                       "concrete PROMISE management made with a date or deadline (production targets, restarts, licenses, contracts, "
                       "construction milestones), so we can check later if they delivered. Then say in 2 plain sentences what it means "
                       "for the stock. "
                       '{"say":"","to":"team","is_results":true,"numbers":[""],"guidance":[""],'
                       '"promises":[{"promise":"","due":"YYYY-MM-DD (end of the period if only a quarter/year is given)"}],"tone":"better|same|worse"}',
                       {"ticker": t, "form": f["form"], "filed": f["date"], "release_text": f["text"]}, max_tokens=1500)
    if not out.get("is_results", True):
        return
    pr = [p for p in (out.get("promises") or []) if isinstance(p, dict) and p.get("promise")]
    rec = {"ticker": t, "filed": f["date"], "numbers": out.get("numbers"), "guidance": out.get("guidance"), "promises": pr, "tone": out.get("tone"),
           "summary": out.get("say")}
    st.setdefault("results_notes", {}).setdefault(t, []).append(rec)
    st["results_notes"][t] = st["results_notes"][t][-8:]
    desk_memory.watch_add([{"date": p.get("due"), "ticker": t, "what": f"Did {t} deliver? They promised on {f['date']}: {p['promise']}"[:200]}
                           for p in pr], "investigator")
    feed.post("investigator", (out.get("say") or f"{t} reported results.")
              + ("\n\nKey numbers: " + "; ".join(str(x) for x in (out.get("numbers") or [])[:5]) if out.get("numbers") else "")
              + ("\nGuidance: " + "; ".join(str(x) for x in (out.get("guidance") or [])[:3]) if out.get("guidance") else "")
              + ("\nPromises we'll check: " + "; ".join(f"{p['promise']} (by {p.get('due', '?')})" for p in pr[:4]) if pr else ""),
              [t], kind="data", art={"big": f"{t} results", "sub": f"Read from the SEC filing, {f['date']}. {len(pr)} promises tracked"})


def nuclear_weekly(st, desk, prices, today, now, force=False):
    """Friday after the close: the one-page Nuclear Weekly note, published on the site and posted to the feed."""
    if not st["flags"].get("weekly_first") and desk.available:  # the very first issue goes out right away
        st["flags"]["weekly_first"] = True
        force = True
    if not force and (not (now.weekday() == 4 and now.time() >= dt.time(17, 0)) or st["flags"].get(f"weekly:{today}")):
        return
    if not desk.available:
        return
    st["flags"][f"weekly:{today}"] = True
    week = str(today - dt.timedelta(days=7))
    book = st["book"]
    eqs = [e for e in book.get("equity", []) if e[0] >= week]
    pack = {"uranium_price": uprice.summary(), "sprott_trust": sput.summary(), "plants": plant.snapshot(st),
            "big_news_this_week": [f"{p.get('title') or ''} {str(p.get('text') or '')[:220]}" for p in st.get("feed", [])
                                   if p.get("t", "") >= week and p.get("kind") in ("alert", "data", "learn") and p.get("who") not in ("chief",)][-40:],
            "results_this_week": {t: [x for x in v if x["filed"] >= week] for t, v in (st.get("results_notes") or {}).items()},
            "trades_closed": [x for x in book["trades"] if str(x.get("exit_time", "")) >= week],
            "open_positions": {t: {k: round(v.get("qty", 0) * prices.get(t, 0), 2) for k, v in l.items() if v.get("qty", 0) > 1e-6}
                               for t, l in book["lots"].items()},
            "account": {"now": round(account.equity(book, prices), 2), "start": CFG["capital_cap"], "week_start": eqs[0][1] if eqs else None},
            "coming_up": st.get("catalysts", [])[:8], "lessons": [x["lesson"] for x in st.get("lessons", []) if x.get("lesson")][-5:],
            "congress": (st.get("congress_view") or {}).get("latest", [])[:5], "jobs": st.get("jobs_view")}
    out = desk.ask("review", "smart", "Write this week's NUCLEAR WEEKLY: a one-page research note on the nuclear and uranium markets that a "
                   "finance professional would respect. Clear, specific, no hype, plain English, numbers where they matter. Sections: "
                   "'The week in nuclear' (what actually happened and why it matters), 'Uranium and the fuel chain', 'Plants and power', "
                   "'Policy and deals', 'What the desk did' (our trades and why, honest about losses), 'What we're watching next'. "
                   "Give 3-4 headline stats. Only use facts in the data. "
                   '{"headline":"","summary":"2-3 sentences","stats":[{"label":"","value":"","tone":"pos|neg|"}],'
                   '"sections":[{"title":"","paragraphs":[""],"bullets":[""]}]}', pack, max_tokens=3000)
    if not out.get("sections"):
        return
    path = weekly.publish(out, today)
    feed.post("review", f"This week's Nuclear Weekly is out: {out.get('headline', '')}. {out.get('summary', '')}\n\nRead it: {path}",
              [], kind="learn", art={"big": "Nuclear Weekly", "sub": out.get("headline", "")[:80]})


def red_team(st, desk, prices, today, now):
    """Sunday evening: replay the real nuclear/uranium shocks on what we hold, then the Risk Manager plays attacker."""
    if not (now.weekday() == 6 and now.time() >= dt.time(17, 0)) or st["flags"].get(f"redteam:{today}") or not desk.available:
        return
    st["flags"][f"redteam:{today}"] = True
    try:
        s = redteam.stress(st["book"], prices, account.equity(st["book"], prices))
        st["red_team"] = {"date": str(today), **s}
        with feed.thread(f"Nuclear red team, week of {today + dt.timedelta(days=1):%b %d}", list(s["positions"]), kind="research"):
            out = desk.ask("risk", "smart", "Risk Manager playing the NUCLEAR RED TEAM. Your job is to find what could hurt this account "
                           "this week. The account is a nuclear and uranium specialist on purpose, so don't say 'diversify'; find the "
                           "nuclear-specific blowups. Use the replay of real past shocks on today's positions, the catalyst calendar, the "
                           "plants, the uranium price and the Sprott trust. Give the 3 biggest threats (with the dollar damage from the "
                           "closest past shock), the early warning sign for each that the team should watch, and ONE protective idea "
                           "worth testing on history. Plain words. "
                           '{"say":"","to":"team","threats":[{"threat":"","damage":"","warning_sign":""}],"protect_idea":""}',
                           {"stress_test": s, "coming_up": st.get("catalysts", [])[:10], "plants_now": plant.snapshot(st),
                            "sprott": sput.summary()}, max_tokens=1400)
        th = [x for x in (out.get("threats") or []) if isinstance(x, dict)]
        worst = s["scenarios"][0] if s["scenarios"] else None
        if out.get("protect_idea"):
            st.setdefault("research_queue", []).append({"q": f"Red team protection idea: {out['protect_idea']}", "date": str(today)})
        feed.post("risk", (out.get("say") or "Weekly nuclear red team.")
                  + ("\n\n" + "\n".join(f"- {x.get('threat')}" + (f" (damage: {x.get('damage')})" if x.get("damage") else "")
                                          + (f". Watch for: {x.get('warning_sign')}" if x.get("warning_sign") else "") for x in th[:3]) if th else "")
                  + (f"\n\nIdea to test: {out['protect_idea']}" if out.get("protect_idea") else ""),
                  list(s["positions"]), kind="learn",
                  art={"big": "Nuclear red team", "sub": (f"Worst replay: {worst['scenario']}, {'+' if worst['dollars'] >= 0 else '−'}${abs(worst['dollars']):.0f}"
                                                          if worst else "No open positions to stress")})
    except Exception as e:
        print("red team", e)


def cover_negative(st, ex, today):
    """If our books show less than $0 cash (spent money we don't have), sell parked money right away to pay it back."""
    fc = free_cash(st, today)
    if fc >= -1 or st["flags"].get(f"cover{int(time.time() // 900)}:{today}"):
        return
    st["flags"][f"cover{int(time.time() // 900)}:{today}"] = True  # at most every 15 minutes
    held = park_ticker(st)
    L = (st["book"]["lots"].get(held, {}).get("park") or {})
    px = spy_px(st, held)
    if not (L.get("qty", 0) > 1e-6 and px):
        notify("Cash below zero", f"Our books show ${fc:.0f} cash and nothing parked to sell. Check the account.", tags="warning", act=True)
        return
    q = min(L["qty"], round(-fc * 1.01 / px, 6))
    try:
        real = (ex.br.positions() or {}).get(held, {}).get("qty")
        if real is not None:
            q = min(q, float(real))
        if q <= 1e-6:  # the broker shows none of the parked fund: don't send a zero-share order or claim it was paid back
            notify_once(st, f"cover_none:{today}", "Cash below zero", f"Our books show ${fc:.0f} cash, but the broker shows no {held} to sell. Check the account.")
            return
        log_order(st, ex.br.market_sell(held, round(q, 6), px, "pkx"), f"sold parked {held} to pay back ${-fc:.0f} overspent")
        time.sleep(0 if ex.br.name == "sim" else 2)
        process_fills(st, ex.br, ex, today)
        feed.post("exec", f"Paid back the ${-fc:.0f} we overspent by selling parked {held}. Cash is back at or above $0.", [held], kind="alert")
    except Exception as e:
        ops.note_reject(st, CFG, notify, f"cover sale {held}: {e}")


def reconcile(st, br, today):
    """Once a day after the close: does Alpaca hold what our books say we hold? Any gap gets an alert."""
    if st["flags"].get(f"reconcile:{today}"):
        return
    st["flags"][f"reconcile:{today}"] = True
    try:
        real = br.positions() or {}
    except Exception as e:
        print("reconcile", e); return
    mine = {}
    for t, lots in st["book"]["lots"].items():
        q = sum(v.get("qty", 0) for v in lots.values())
        if q > 1e-6:
            mine[t] = q
    gaps = []
    for t in sorted(set(mine) | set(real)):
        a, b = mine.get(t, 0.0), float((real.get(t) or {}).get("qty", 0))
        if abs(a - b) > max(1e-4, 0.01 * max(a, b)):
            gaps.append(f"{t}: books {a:.4f}, Alpaca {b:.4f}")
    try:  # every order is a day order, so after the close Alpaca should hold none
        left = [o for o in (br.open_orders() or []) if o.get("status") not in ("filled", "canceled", "expired")]
    except Exception:
        left = []
    if left:
        gaps.append("open orders after the close: " + ", ".join(f"{o['side']} {o['symbol']} {o.get('kind')} ${o.get('price')}" for o in left[:5]))
    st["reconcile"] = {"date": str(today), "gaps": gaps, "ok": not gaps}
    if gaps:
        notify("Books vs Alpaca don't match", "; ".join(gaps)[:300], tags="warning")
        feed.post("officer", "Daily check of our books against Alpaca found differences: " + "; ".join(gaps), [], kind="alert")


def park_check(st, ex, prices, today, now):
    """Never let cash sit: near the close, whatever no strategy is using goes into the S&P 500 (SPY).
    Tested 2019-2026 with the panic rule: $1,000 -> $12,120 (37%/yr, worst drop -31%) vs $5,880 leaving it in cash."""
    cfg = CFG.get("parking", {})
    if not cfg.get("enabled") or not (dt.time(15, 52) <= market.cclock(now) <= dt.time(15, 58)) or st["flags"].get(f"park:{today}"):
        return
    st["flags"][f"park:{today}"] = True
    if cfg.get("mode") == "trend_2x":
        try:  # once a day: is the S&P above its 200-day average?
            import yfshim as yf
            sc = yf.download("SPY", period="14mo", auto_adjust=True, progress=False)["Close"].dropna().squeeze()
            last = float(prices.get("SPY") or sc.iloc[-1])
            sma = float(sc.tail(200).mean())
            was = (st.get("park_trend") or {}).get("above")
            st["park_trend"] = {"date": str(today), "above": last > sma, "spy": round(last, 2), "sma200": round(sma, 2)}
            if was is not None and was != st["park_trend"]["above"]:
                notify("Parking switch", f"S&P {last:.0f} is now {'above' if last > sma else 'below'} its 200-day average {sma:.0f}: idle cash moves to "
                       f"{park_target(st)}", tags="arrows_counterclockwise")
        except Exception as e:
            print("park trend", e)
    target, held = park_target(st), park_ticker(st)
    book = st["book"]
    L = (book["lots"].get(held, {}).get("park") or {})
    px_old = prices.get(held) or spy_px(st, held)
    sell_q, why = 0.0, ""
    if L.get("qty", 0) > 1e-6 and px_old:
        if held != target:
            sell_q, why = L["qty"], f"parking switch: {held} -> {target}"
        elif free_cash(st, today) < 0:  # spent more than we had (margin): pay it back from the parked money
            sell_q, why = min(L["qty"], round(-free_cash(st, today) * 1.01 / px_old, 6)), f"sold parked {held} to cover a negative cash balance"
    if sell_q > 1e-6:
        try:
            real = (ex.br.positions() or {}).get(held, {}).get("qty")
            if real is not None:
                sell_q = min(sell_q, float(real))  # fractional rounding: never ask to sell more than the broker holds
            log_order(st, ex.br.market_sell(held, round(sell_q, 6), px_old, "pkx"), why)
            time.sleep(0 if ex.br.name == "sim" else 2)
            process_fills(st, ex.br, ex, today)
        except Exception as e:
            ops.note_reject(st, CFG, notify, f"parking sale {held}: {e}")
            notify("Parking sale failed", f"{why}: {str(e)[:150]}", tags="warning")
    px = prices.get(target) or spy_px(st, target)
    if not px:
        return
    eq = account.equity(book, prices)
    idle = free_cash(st, today) - eq * cfg.get("keep_cash_pct", 3) / 100
    if cfg.get("max_total_pct") and target == cfg.get("up_ticker", "SPY"):
        # Faudel, Dec 1: "Count the S&P fund, and switch it to the 1x fund." Single stocks + the fund stay within
        # max_total_pct overnight; whatever is left stays in cash (research/earned_sizing.json).
        Lp = book["lots"].get(target, {}).get("park") or {}
        have = Lp.get("qty", 0) * px
        room = eq * cfg["max_total_pct"] / 100 - sizing.stock_exposure(st, prices) - have
        if room < -1 and have > 0:
            q = min(Lp["qty"], round(-room / px, 6))
            try:
                log_order(st, ex.br.market_sell(target, q, px, "pkx"), f"trimmed parked {target}: stocks + fund over {cfg['max_total_pct']}%")
                time.sleep(0 if ex.br.name == "sim" else 2)
                process_fills(st, ex.br, ex, today)
                feed.post("exec", f"Trimmed ${q * px:.0f} of parked {target} so our stocks and the S&P fund stay within "
                          f"{cfg['max_total_pct']}% of the account overnight.", [target], kind="alert")
            except Exception as e:
                ops.note_reject(st, CFG, notify, f"parking trim {target}: {e}")
        idle = min(idle, max(0.0, room))
    if idle >= cfg.get("min_usd", 20):
        what = {"SSO": "a 2x S&P 500 fund (SSO), because the S&P is above its 200-day average",
                "SGOV": "T-bills (SGOV), because the S&P is below its 200-day average",
                "SPY": "the S&P 500 (SPY), because the S&P is above its 200-day average" if cfg.get("mode") == "trend_2x" else "the S&P 500 (SPY)"}.get(target, target)
        if ex.buy_market(target, idle, px, "pk", {"setup": "parking", "by": "rules"}, f"parked ${idle:.0f} idle cash in {target}"):
            feed.post("exec", f"Parked ${idle:.0f} of idle cash in {what}. It gets sold automatically the moment a trade needs the money.",
                      [target], kind="alert")


def pd_ts(d):
    import pandas as pd
    return pd.Timestamp(d)


# ======================================================================= discoveries -> action (the bot adjusts itself)
def px_ok(prices, t):
    return bool(prices.get(t))


def _rules():
    """Patterns that passed the discovery engine, turned into rules: which event type, which stocks, which way, how long."""
    out = []
    for s in discovery._load(discovery.OUT, {}).get("survivors", []):
        ty, grp = s["event"].split(" (", 1)[0], s["event"].split(" (", 1)[1].rstrip(")")
        tks = (list(T) if grp.startswith("all our") or "basket" in grp else discovery.GROUPS.get(grp, []))
        out.append({"type": ty.replace("intel_", "news_"), "tickers": tks, "basket": "basket" in grp, "up": s["avg_pct"] > 0,
                    "relative": s["metric"].startswith("x") and "basket" not in grp,  # vs the basket: a tilt, not a reason to buy outright
                    "days": {"x1": 1, "x5": 5, "x20": 20, "r1": 1, "r5": 5, "r20": 20}.get(s["metric"], 5), "pattern": s})
    return out


def seasonal_check(st, ex, data, prices, today, now):
    """Two calendar trades that passed their tests (paper):
    - Year-end bounce: around Dec 18 buy the 3 worst year-to-date names (10% each), sell mid-January
      (2007-2025: +13.9% avg, up 15 of 19 years).
    - Uranium spot momentum: after a month where spot uranium rose 5%+, buy the 5 miners (4% each) for 20 sessions
      (miners' next month +6.5% vs +1.7% normally, both halves positive)."""
    if not (dt.time(15, 30) <= market.cclock(now) <= dt.time(15, 58)) or st["flags"].get(f"seasonal:{today}"):
        return
    st["flags"][f"seasonal:{today}"] = True
    book = st["book"]
    eq = account.equity(book, prices)
    bought = []
    if today.month == 12 and today.day >= 18 and not st["flags"].get(f"yearend:{today.year}"):
        st["flags"][f"yearend:{today.year}"] = True
        ytd = {}
        for t in T:
            c = data[t].Close.dropna() if t in data else None
            if c is None or t not in prices:
                continue
            c0 = c[c.index >= f"{today.year}-01-01"]
            if len(c0) > 150:
                ytd[t] = prices[t] / float(c0.iloc[0]) - 1
        for t in sorted(ytd, key=ytd.get)[:3]:
            if account.lot(book, t, "auto")["qty"] > 1e-6:
                continue
            meta = {"setup": "year_end", "by": "rules", "exit_on": f"{today.year + 1}-01-13", "days": "mid-January",
                    "why": f"year-end bounce: {t} is {ytd[t] * 100:+.0f}% this year, among the 3 worst of our stocks"}
            if ex.buy_market(t, eq * 0.10 * dd_mult(st), prices[t], "au", meta, "year-end bounce buy"):
                bought.append(f"{t} ({ytd[t] * 100:+.0f}% this year)")
        if bought:
            feed.post("chief", "Year-end bounce: bought " + ", ".join(bought) + ", 10% each, selling around Jan 13. History (2007-2025): "
                      "the 3 worst names of the year rose 13.9% on average from late December to mid-January, up in 15 of 19 years.",
                      [b.split()[0] for b in bought], kind="alert", art={"big": "Year-end bounce", "sub": "Seasonal trade, sells mid-January"})
        try:  # second tier (research 2026-11-24, year_end_wide): the 5 worst year-to-date among related + big stocks, small size
            ye = CFG.get("year_end_wide", {})
            if ye.get("enabled"):
                import yfshim as yf
                pool = [t for t in dict.fromkeys((CFG.get("panic_rebound", {}).get("related_universe") or [])
                                                 + (CFG.get("sharp_drop", {}).get("tier2_universe") or [])) if t not in T]
                raw = yf.download(pool, start=f"{today.year}-01-01", auto_adjust=True, progress=False)["Close"]
                ytd2 = {}
                for t in pool:
                    c = raw[t].dropna() if t in raw else None
                    if c is not None and len(c) > 150 and float(c.iloc[-1]) >= 3:
                        ytd2[t] = (float(c.iloc[-1]) / float(c.iloc[0]) - 1, float(c.iloc[-1]))
                got = []
                for t in sorted(ytd2, key=lambda x: ytd2[x][0])[:ye.get("n", 5)]:
                    if account.lot(book, t, "auto")["qty"] > 1e-6:
                        continue
                    meta = {"setup": "year_end", "by": "rules", "exit_on": f"{today.year + 1}-01-15", "days": "mid-January",
                            "why": f"year-end bounce (wider list): {t} is {ytd2[t][0] * 100:+.0f}% this year, among the 5 worst related/big stocks"}
                    if ex.buy_market(t, eq * ye.get("size_pct", 3) / 100 * dd_mult(st), ytd2[t][1], "au", meta, "year-end bounce buy (wider list)"):
                        got.append(f"{t} ({ytd2[t][0] * 100:+.0f}%)")
                if got:
                    feed.post("chief", "Year-end bounce, wider list: bought " + ", ".join(got) + f", {ye.get('size_pct', 3)}% each, selling around "
                              "Jan 15. Tested 2007-2025: the 5 worst related stocks beat the S&P by +0.7%/+5.3% (2008-18/2019-25), the 5 worst "
                              "big stocks by +3.4%/+3.5%; thin evidence (one trade a year), so small size.", [g.split()[0] for g in got], kind="alert")
        except Exception as e:
            print("year-end wide", e)
    up = uprice.summary() or {}
    sp = dict(up.get("spot") or {})
    mon = sp.get("month")
    dm = sput.spot_momentum()  # daily uranium price from the Sprott trust's books, once a month of history exists
    if dm:
        sp = {"1m_change_pct": dm["change_pct"]}
        mon = f"daily-{dm['as_of'][:7]}"  # at most one trade per calendar month either way
    if mon and (sp.get("1m_change_pct") or 0) >= 5 and not st["flags"].get(f"spotmom:{mon}") and not st["flags"].get(f"spotmom:{(dm or {}).get('as_of', '')[:7]}"):
        st["flags"][f"spotmom:{mon}"] = True
        bought = []
        for t in ("CCJ", "UEC", "DNN", "UUUU", "NXE"):
            if t not in prices or account.lot(book, t, "auto")["qty"] > 1e-6:
                continue
            meta = {"setup": "uranium_momentum", "by": "rules", "exit_on": sessions_after(str(today), 20), "days": 20,
                    "why": f"spot uranium rose {sp['1m_change_pct']:+.1f}% in {mon}; miners have followed strong spot months"}
            if ex.buy_market(t, eq * 0.04 * dd_mult(st), prices[t], "au", meta, "uranium momentum buy"):
                bought.append(t)
        if dm:
            st["flags"][f"spotmom:{dm['as_of'][:7]}"] = True
        if bought:
            st["uranium_momentum"] = {"month": mon, "change": sp["1m_change_pct"], "until": sessions_after(str(today), 20)}
            feed.post("chief", f"Uranium spot rose {sp['1m_change_pct']:+.1f}% in {mon}, so the miners trade is on: bought {', '.join(bought)}, "
                      "4% each, for 20 sessions. After +5% spot months the miners rose 6.5% the next month on average (2007-2026).",
                      bought, kind="alert", art={"big": "Uranium momentum", "sub": f"Spot {sp['1m_change_pct']:+.1f}% last month"})


def comeback_buy(st, ex, today, brk_state, comebacks, cb):
    """Intraday comeback: a stock that fell 6%+ below yesterday's close during the day but is back above it near the close.
    Research 2026-11-24 (intraday_comeback, 85 nuclear + related stocks): held 20 sessions it beat the S&P by +3.8% (2008-18)
    and +3.6% (2019-26); every threshold (4/6/8%) and hold (10/15/20 days) was positive in both eras, deeper dips did better,
    and stocks that dipped and did NOT come back showed no edge (-0.1% / +0.9%)."""
    if not comebacks or (brk_state.get("no_new_today") and not unleashed()):
        return
    if cb.get("only_below_200d", True):
        # Loss-cluster audit 2026-11-24: with the S&P ABOVE its 200-day average comebacks lost to the S&P in both eras
        # (-2.74% / -0.82% over 20 days); below it they won big (+5.08% / +12.17%). Calm-market dips are noise.
        tr = st.get("park_trend") or {}
        if not tr.get("date") or tr["date"] < str(today - dt.timedelta(days=4)):
            try:
                import yfshim as yf
                sc = yf.download("SPY", period="14mo", auto_adjust=True, progress=False)["Close"].dropna().squeeze()
                tr = {"date": str(today), "above": float(sc.iloc[-1]) > float(sc.tail(200).mean())}
            except Exception:
                return
        if tr.get("above"):
            return
    book = st["book"]
    open_n = sum(1 for l in book["lots"].values() if (l.get("auto") or {}).get("qty", 0) > 1e-6 and l["auto"].get("setup") == "comeback")
    room = cb.get("max_open", 3) - open_n
    got = []
    for dip, t, px in sorted(comebacks):
        if room <= 0:
            break
        if any((book["lots"].get(t, {}).get(k) or {}).get("qty", 0) > 1e-6 for k in ("auto", "panic")):
            continue
        if t in (st.get("avoid") or {}) and st["avoid"][t].get("until", "") >= str(today):
            continue
        dollars = min(brk_state["equity"] * cb.get("size_pct", 10) / 100 * dd_mult(st), spendable(st, today))
        if dollars < 5:
            break
        meta = {"setup": "comeback", "by": "rule", "exit_on": sessions_after(str(today), cb.get("hold_sessions", 20)), "days": cb.get("hold_sessions", 20),
                "why": f"fell {abs(dip) * 100:.1f}% during the day and came back above yesterday's close. Past cases beat the S&P by about 3.5% over 20 sessions."}
        if ex.buy_market(t, dollars, px, "au", meta, "intraday comeback"):
            got.append(f"{t} (down {abs(dip) * 100:.0f}% at the low) ${dollars:.0f}")
            room -= 1
    if got:
        feed.post("chief", "Intraday comeback: bought " + "; ".join(got) + ". These dropped hard during the day but buyers pushed them back "
                  "above yesterday's close. Since 2008 that beat the S&P by about 3.5% over the next 20 sessions, in good years and bad.",
                  [g.split()[0] for g in got], kind="trade", art={"big": "Intraday comeback", "sub": ", ".join(g.split()[0] for g in got)})
        notify("Intraday comeback", "Bought " + "; ".join(got), tags="boomerang")


def sharp_drop_add(st, ex, prices, today, cfg):
    """Second buy: an open sharp-drop trade that falls another 10% below the first buy gets the same dollars again (once),
    near the close; the +10% target then counts from the blended price and the sell date stays the same.
    Research 2026-11-24 (sharp_drop_add): the second buy alone, 2008-18 +3.53% a trade (+2.47% vs the S&P, t 2.3, n 155),
    2019-26 +4.13% (+2.58%, t 3.1, n 206), held about 5 days; also held at -7% and on the related stocks alone in both eras.
    Downside: the trade's worst cases get bigger (-31% worst 5% at double size), so total sharp-drop money is capped."""
    a = cfg.get("add", {})
    if not a.get("enabled"):
        return
    book, eq = st["book"], account.equity(st["book"], prices) if prices else st["book"]["cash"]
    live = {t: l["auto"] for t, l in book["lots"].items() if (l.get("auto") or {}).get("qty", 0) > 1e-6 and l["auto"].get("setup") == "sharp_drop"}
    for t, L in live.items():
        if L.get("added") or L.get("opened") == str(today) or str(today) >= L.get("exit_on", "9999"):
            continue
        px = prices.get(t)
        if not px:
            try:
                import yfshim as yf
                px = float(yf.Ticker(t).fast_info["last_price"])
            except Exception:
                continue
        first = L.get("entry") or L["cost"] / L["qty"]
        if px > first * (1 - a.get("drop_pct", 10) / 100):
            continue
        in_sd = sum(l["qty"] * (prices.get(x) or l["cost"] / l["qty"]) for x, l in live.items())
        room = eq * a.get("max_total_pct", 45) / 100 - in_sd
        dollars = min(L["cost"] * dd_mult(st), room, spendable(st, today))
        if dollars < 5:
            continue
        meta = {k: v for k, v in L.items() if k in ("setup", "by", "exit_on", "days", "why", "opened", "entry", "entry_time")}
        meta.update({"added": str(today), "add_price": round(px, 4)})
        if ex.buy_market(t, dollars, px, "au", meta, "sharp-drop second buy"):
            L["added"] = str(today)
            feed.post("chief", f"Sharp-drop second buy: {t} fell another {(1 - px / first) * 100:.1f}% below our first buy (${first:.2f} -> "
                      f"${px:.2f}), so we bought the same ${dollars:.0f} again. Tested: the second buy beat the S&P by about 2.5% a trade "
                      f"in both eras. Sell at +10% from the blended price or on {L.get('exit_on')}.", [t], kind="trade",
                      art={"big": f"{t} second buy", "sub": f"${dollars:.0f} at ${px:.2f}"})
            notify(f"SECOND BUY {t}", f"Down {(1 - px / first) * 100:.1f}% from our first buy; added ${dollars:.0f} at ${px:.2f}", tags="heavy_plus_sign")


def sharp_drop_check(st, ex, prices, today, brk_state, now):
    """Sharp-drop rebound, any day (no market panic needed): a stock that closes 15%+ lower than 5 sessions ago is bought
    near the close and sold near a close once it's +10% from the buy, or after 10 sessions. Research 2026-11-23
    (strategy_sweep_2026_11): 84 nuclear + related stocks, per trade vs the S&P over the same days: 2008-2018 +0.84%,
    2019-2026 +1.09% (+0.64/+0.89% at double costs); deeper drops did better in both eras (10% < 12% < 15% < 20%).
    About one trade a week. Small size because the edge is real but modest (t about 1-2)."""
    cfg = CFG.get("sharp_drop", {})
    if not cfg.get("enabled"):
        return
    book, clock = st["book"], market.cclock(now)
    late = clock >= dt.time(15, 38)
    for t, lots in list(book["lots"].items()):  # comeback catastrophe stop: -15% from the buy (research: exit_tests_2026_11_24)
        L = lots.get("auto") or {}
        if L.get("qty", 0) > 1e-6 and L.get("setup") == "comeback" and prices.get(t) and market.market_open() \
                and prices[t] <= (L.get("entry") or L["cost"] / L["qty"]) * (1 - CFG.get("comeback", {}).get("stop_pct", 15) / 100):
            ex.exit_panic(t, prices[t], f"intraday comeback: -{CFG.get('comeback', {}).get('stop_pct', 15)}% stop hit", kind="auto", tag="aux")
    for t, lots in list(book["lots"].items()):  # exits: +10% near a close, or the sell date
        L = lots.get("auto") or {}
        if L.get("qty", 0) <= 1e-6 or L.get("setup") != "sharp_drop":
            continue
        px = prices.get(t) or (st.get("last_prices") or {}).get(t)
        if not px:
            continue
        base = (L["cost"] / L["qty"]) if L.get("added") else (L.get("entry") or L["cost"] / L["qty"])  # after a second buy: +10% from the blended price
        if str(today) > L["exit_on"] or (str(today) == L["exit_on"] and late):
            ex.exit_panic(t, px, f"sharp-drop rebound: held {cfg.get('hold_sessions', 10)} sessions", kind="auto", tag="aux")
        elif late and L.get("opened") != str(today) and px >= base * (1 + cfg.get("take_profit_pct", 10) / 100):
            ex.exit_panic(t, px, f"sharp-drop rebound: up {(px / base - 1) * 100:.1f}%, took the profit", kind="auto", tag="aux")
    if not (dt.time(15, 40) <= clock <= dt.time(15, 56)) or st["flags"].get(f"sharpdrop:{today}"):
        return
    st["flags"][f"sharpdrop:{today}"] = True
    if brk_state.get("no_new_today") and not unleashed():
        return
    try:
        sharp_drop_add(st, ex, prices, today, cfg)
    except Exception as e:
        print("sharp drop add", e)
    open_n = sum(1 for l in book["lots"].values() if (l.get("auto") or {}).get("qty", 0) > 1e-6 and l["auto"].get("setup") == "sharp_drop")
    room = cfg.get("max_open", 3) - open_n
    tier1 = list(dict.fromkeys(list(T) + (CFG.get("panic_rebound", {}).get("related_universe") or [])))
    # second tier (research 2026-11-24, sharp_drop_wide): 140 big US stocks, only for slots nuclear + related don't fill
    tier2 = [t for t in (cfg.get("tier2_universe") or []) if t not in tier1]
    names = tier1 + tier2
    t1set = set(tier1)
    hits, comebacks, cb = [], [], CFG.get("comeback", {})
    try:
        import yfshim as yf
        raw = yf.download(names, period="2mo", auto_adjust=True, progress=False)
        for t in names:
            if t not in raw["Close"]:
                continue
            c = raw["Close"][t].dropna(); v = raw["Volume"][t].dropna()
            hist = c[[x.date() < today for x in c.index]]
            if len(hist) < 25:
                continue
            drop = cfg.get("drop_pct", 15) / 100
            if prices.get(t):
                last = float(prices[t])
            elif c.index[-1].date() == today:
                last = float(c.iloc[-1])
            elif hist.iloc[-1] / hist.iloc[-5] - 1 <= -drop + 0.10:  # close enough to qualify: ask for a live price
                try:
                    last = float(yf.Ticker(t).fast_info["last_price"])
                except Exception:
                    continue
            else:
                continue
            r5, r1 = last / float(hist.iloc[-5]) - 1, last / float(hist.iloc[-1]) - 1
            if last < cfg.get("min_price", 3) or float((c * v).tail(20).mean()) < cfg.get("min_dollar_volume", 5e6):
                continue
            if r5 <= -cfg.get("drop_pct", 15) / 100:
                hits.append((0 if t in t1set else 1, r1, r5, t, last))
            if cb.get("enabled") and t in t1set and c.index[-1].date() == today and t in raw["Low"]:  # comeback: tested on tier 1 only
                lo = float(raw["Low"][t].iloc[-1])
                if lo / float(hist.iloc[-1]) - 1 <= -cb.get("low_pct", 6) / 100 and last > float(hist.iloc[-1]):
                    comebacks.append((lo / float(hist.iloc[-1]) - 1, t, last))
    except Exception as e:
        print("sharp drop scan", e)
        return
    try:
        comeback_buy(st, ex, today, brk_state, comebacks, cb)
    except Exception as e:
        print("comeback", e)
    hits.sort()  # nuclear + related first, then the big-stock tier; within each, biggest drop today first (as tested)
    bought, swapped, sw = [], [], cfg.get("swap") or {}
    for _tier, r1, r5, t, px in hits:
        if (book["lots"].get(t, {}).get("auto") or {}).get("qty", 0) > 1e-6 or (book["lots"].get(t, {}).get("panic") or {}).get("qty", 0) > 1e-6:
            continue
        if t in (st.get("avoid") or {}) and st["avoid"][t].get("until", "") >= str(today):
            continue
        if room <= 0:  # slots full: swap out an open sharp-drop trade that already used most of its bounce (research: swap_for_better_trade)
            if not sw.get("enabled") or len(swapped) >= sw.get("max_per_day", 1):
                break
            best = None
            for u, lu in book["lots"].items():
                L = lu.get("auto") or {}
                if L.get("qty", 0) <= 1e-6 or L.get("setup") != "sharp_drop" or L.get("opened") == str(today) or u == t:
                    continue
                pu = prices.get(u) or (st.get("last_prices") or {}).get(u)
                if not pu:
                    continue
                g = pu / ((L["cost"] / L["qty"]) if L.get("added") else (L.get("entry") or L["cost"] / L["qty"])) - 1
                if g >= sw.get("gain_pct", 6) / 100 and (best is None or g > best[0]):
                    best = (g, u, pu)
            if not best:
                break
            ex.exit_panic(best[1], best[2], f"sharp-drop swap: up {best[0] * 100:.1f}%, sold to fund a fresh {r5 * 100:.0f}% drop in {t}",
                          kind="auto", tag="aux")
            swapped.append(f"{best[1]} (+{best[0] * 100:.1f}%) for {t}")
            room += 1
        big = r5 <= -cfg.get("deep_drop_pct", 20) / 100  # deeper crashes rebounded about twice as hard (research: strength_sizing)
        dollars = min(brk_state["equity"] * cfg.get("deep_size_pct" if big else "size_pct", 15 if big else 10) / 100 * dd_mult(st), spendable(st, today))
        if dollars < 5:
            break
        exit_on = sessions_after(str(today), cfg.get("hold_sessions", 10))
        meta = {"setup": "sharp_drop", "by": "rule", "exit_on": exit_on, "days": cfg.get("hold_sessions", 10),
                "why": f"down {r5 * 100:.1f}% in 5 sessions ({r1 * 100:+.1f}% today). Past cases beat the S&P by about 1% a trade."}
        if ex.buy_market(t, dollars, px, "au", meta, "sharp-drop rebound"):
            bought.append(f"{t} ({r5 * 100:.0f}% in 5 days) ${dollars:.0f}")
            room -= 1
    if swapped:
        feed.post("chief", "Sharp-drop swap: all 3 slots were full, so I sold " + "; ".join(swapped) + ". A rebound that is already up 6%+ "
                  "has used most of its expected bounce; a fresh 15% drop has all of it ahead (tested 2008-2026: 17.8%/yr vs 17.3% and "
                  "33.3% vs 32.0%, about 1-2 swaps a year).", [x.split()[0] for x in swapped], kind="trade")
    if bought:
        feed.post("chief", "Sharp-drop rebound: bought " + "; ".join(bought) + ". Rule: a stock down 15%+ in 5 sessions, sell at +10% near "
                  "a close or after 10 sessions. Tested 2008-2026 on our stocks and their neighbors: beat the S&P by about 1% a trade "
                  "in both the bad years and the good ones. Small size because it's a modest edge.", [b.split()[0] for b in bought],
                  kind="trade", art={"big": "Sharp-drop rebound", "sub": ", ".join(b.split()[0] for b in bought)})
        notify("Sharp-drop rebound", "Bought " + "; ".join(bought), tags="chart_with_upwards_trend")


def signal_trades(st, ex, prices, today, brk_state, now):
    """Two outside-data signals that held up 2008-2026 (research/trial_ledger.json: cross_market_signals):
    - AI power day: NVIDIA up 6%+ today -> buy the power trio (CEG, VST, TLN) near the close, sell after 5 sessions.
      Beat the S&P by +1.4% (2019-22) and +1.3% (2023-26) over normal; VST did the same 2016-18; bigger jumps, bigger effect.
    - Fear fading: VIX above 30 and down 2 days in a row -> buy our lineup near the close, sell after 20 sessions.
      Beat the S&P by +6.3% (2008-18) and +4.9% (2019-26) vs normal 20-day stretches. Rare: a few times a year."""
    cfg = CFG.get("signal_trades", {})
    if not cfg.get("enabled") or not (dt.time(15, 40) <= market.cclock(now) <= dt.time(15, 56)) or st["flags"].get(f"signals:{today}"):
        return
    st["flags"][f"signals:{today}"] = True
    if brk_state.get("no_new_today") and not unleashed():
        return
    import yfshim as yf
    book = st["book"]

    def today_move(sym):
        h = yf.download(sym, period="15d", auto_adjust=True, progress=False)["Close"].dropna().squeeze()
        past = h[[x.date() < today for x in h.index]]
        now_px = float(h.iloc[-1]) if h.index[-1].date() == today else float(yf.Ticker(sym).fast_info["last_price"])
        return now_px, past

    def buy_basket(tickers, pct_total, setup, days, why):
        tickers = [t for t in tickers if prices.get(t) and (book["lots"].get(t, {}).get("auto") or {}).get("qty", 0) <= 1e-6]
        if not tickers:
            return []
        each = min(brk_state["equity"] * pct_total / 100 * dd_mult(st), spendable(st, today)) / len(tickers)
        out = []
        exit_on = sessions_after(str(today), days)
        for t in tickers:
            if each >= 5 and ex.buy_market(t, each, prices[t], "au", {"setup": setup, "by": "rule", "exit_on": exit_on, "days": days, "why": why}, setup):
                out.append(t)
        return out
    msgs = []
    try:
        px, past = today_move("NVDA")
        mv = px / float(past.iloc[-1]) - 1
        if mv >= cfg.get("nvda_jump_pct", 6) / 100:
            got = buy_basket(["CEG", "VST", "TLN"], cfg.get("ai_power_pct", 15), "ai_power", 5,
                             f"NVIDIA {mv * 100:+.1f}% today. After 6%+ NVIDIA days the power stocks beat the S&P by about 1.3% over the next week (2016-2026).")
            if got:
                msgs.append(f"AI power day: NVIDIA {mv * 100:+.1f}%, bought {', '.join(got)} for 5 sessions")
    except Exception as e:
        print("ai power signal", e)
    try:
        vx, past = today_move("^VIX")
        last_ff = st.get("fear_fade_last") or "2000-01-01"
        if len(past) >= 2 and vx > cfg.get("vix_level", 30) and vx < float(past.iloc[-1]) < float(past.iloc[-2]) and \
                (dt.date.fromisoformat(last_ff) + dt.timedelta(days=28)) <= today:
            got = buy_basket(list(T), cfg.get("fear_fade_pct", 20), "fear_fade", 20,
                             f"VIX {vx:.1f} and falling 2 days in a row: fear is fading. Our stocks beat the S&P by about 5-6% over the next 20 sessions after this (2008-2026).")
            if got:
                st["fear_fade_last"] = str(today)
                msgs.append(f"Fear fading: VIX {vx:.1f} and falling, bought {', '.join(got)} for 20 sessions")
    except Exception as e:
        print("fear fade signal", e)
    if msgs:
        feed.post("macro", ". ".join(msgs) + ".", kind="trade", art={"big": "Signal trade", "sub": msgs[0][:80]})
        notify("Signal trade", "; ".join(msgs), tags="satellite")


def gapdown_shadow(st, data, prices, today, now):
    """Practice record, no money: our stocks that open 5%+ below yesterday's close. Daily bars 2008-2026 say buying at the
    official open and selling at the close beat the S&P by +1.9% (2008-18) / +1.3% (2019-26), but hourly bars show the bounce
    happens in the first hour and 5-minute bars (last 60 days) were negative from 9:35. The bot can only buy from about 9:35,
    so this logs the 9:35 price and the close for every case until there's enough real evidence to trade it."""
    log = st.setdefault("gapdown_shadow", [])
    if dt.time(9, 35) <= now.time() <= dt.time(9, 50) and not st["flags"].get(f"gapshadow:{today}"):
        st["flags"][f"gapshadow:{today}"] = True
        for t in T:
            d = data.get(t)
            if d is None or not prices.get(t):
                continue
            prev = d.Close[[x.date() < today for x in d.index]].dropna()
            if len(prev) and prices[t] / float(prev.iloc[-1]) - 1 <= -0.05:
                log.append({"date": str(today), "ticker": t, "gap_pct": round((prices[t] / float(prev.iloc[-1]) - 1) * 100, 1),
                            "px_935": round(prices[t], 2), "spy_935": prices.get("SPY")})
    if market.cclock(now) >= dt.time(15, 55):
        for e in log:
            if e["date"] == str(today) and e.get("close") is None and prices.get(e["ticker"]):
                e["close"] = round(prices[e["ticker"]], 2)
                e["ret_pct"] = round((e["close"] / e["px_935"] - 1) * 100, 2)
                if e.get("spy_935") and prices.get("SPY"):
                    e["vs_spy_pct"] = round(e["ret_pct"] - (prices["SPY"] / e["spy_935"] - 1) * 100, 2)
    del log[:-300]


def earnings_pop_check(st, ex, prices, today, now, brk_state):
    """Earnings-pop drift (research 2026-11-25, earnings_pop_drift): a stock that jumped 8%+ on its earnings reaction day keeps
    beating the S&P over the next 20 sessions, bought at the NEXT close: +3.39% (2008-18, n 20, beat 65%) / +6.43% (2019-26,
    n 21, t 2.1, beat 71%), across CCJ, MU, NVDA, ETN (post-earnings drift: investors adjust to a big beat slowly).
    Live: near the close, any lineup/related stock whose previous session was +8%+ with an earnings date on that day or the
    evening before gets 5% of the account for 20 sessions; at most 2 open. Small because there are only 41 past cases."""
    cfg = CFG.get("earnings_pop", {})
    if not cfg.get("enabled") or not (dt.time(15, 40) <= market.cclock(now) <= dt.time(15, 56)) or st["flags"].get(f"epop:{today}"):
        return
    st["flags"][f"epop:{today}"] = True
    if brk_state.get("no_new_today") and not unleashed():
        return
    book = st["book"]
    open_n = sum(1 for l in book["lots"].values() if (l.get("auto") or {}).get("qty", 0) > 1e-6 and l["auto"].get("setup") == "earnings_pop")
    if open_n >= cfg.get("max_open", 2):
        return
    names = list(dict.fromkeys(list(T) + (CFG.get("panic_rebound", {}).get("related_universe") or [])))
    import yfshim as yf
    try:
        raw = yf.download(names, period="1mo", auto_adjust=True, progress=False)["Close"]
    except Exception as e:
        print("earnings pop", e); return
    eq = account.equity(book, prices)
    for t in names:
        c = raw[t].dropna() if t in raw else None
        if c is None:
            continue
        c = c[[d < today for d in c.index.date]]  # sessions before today; the reaction day is the last one
        if len(c) < 3 or float(c.iloc[-1] / c.iloc[-2] - 1) < cfg.get("pop_pct", 8) / 100:
            continue
        react = c.index[-1].date()
        try:
            ed = yf.Ticker(t).get_earnings_dates(limit=8)
            dates = {d.date() for d in ed.index} if ed is not None else set()
        except Exception:
            dates = set()
        if not any(d in dates for d in (react, react - dt.timedelta(days=1), react - dt.timedelta(days=3))):
            continue  # a jump without earnings is a different event
        if any((book["lots"].get(t, {}).get(k) or {}).get("qty", 0) > 1e-6 for k in ("auto", "panic")):
            continue
        px = prices.get(t) or float(yf.Ticker(t).fast_info["last_price"])
        pop = float(c.iloc[-1] / c.iloc[-2] - 1) * 100
        meta = {"setup": "earnings_pop", "by": "rules", "exit_on": sessions_after(str(today), cfg.get("hold_sessions", 20)),
                "days": cfg.get("hold_sessions", 20), "why": f"earnings pop: {t} rose {pop:.1f}% on its earnings reaction day ({react})"}
        if ex.buy_market(t, eq * cfg.get("size_pct", 5) / 100 * dd_mult(st), px, "au", meta, "earnings-pop drift buy"):
            feed.post("chief", f"Earnings-pop drift: {t} jumped {pop:.1f}% on its earnings ({react}); bought {cfg.get('size_pct', 5)}% at today's "
                      "close for 20 sessions. History: big earnings beats keep drifting up, beating the S&P by +3.4%/+6.4% over 20 days "
                      "(2008-18/2019-26).", [t], kind="trade", art={"big": f"{t} earnings pop", "sub": "20-session hold"})
            notify(f"Earnings pop: {t}", f"+{pop:.1f}% on earnings; bought {cfg.get('size_pct', 5)}% for 20 sessions", tags="chart_with_upwards_trend")
            open_n += 1
            if open_n >= cfg.get("max_open", 2):
                break


def _ah_bars(t, today):
    """Today's minute bars from Alpaca (SIP, 15+ min delayed on the free plan; IEX fallback): regular-session volume,
    after-hours last price and volume."""
    import intraday, pandas as pd
    cl = intraday._client()
    start = dt.datetime.combine(today, dt.time(9, 30)).replace(tzinfo=market.ET)
    end = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=16)
    for feed_ in ("sip", "iex"):
        try:
            df = intraday._bars(cl, t, start, end, feed_)
            if not df.empty:
                break
        except Exception:
            df = pd.DataFrame()
    if df.empty:
        return None
    tm = df.ts.dt.time
    reg, ah = df[(tm >= dt.time(9, 30)) & (tm < dt.time(16, 0))], df[tm >= dt.time(16, 0)]
    if reg.empty or ah.empty:
        return None
    return {"close": float(reg.close.iloc[-1]), "day_vol": int(reg.volume.sum()), "ah_px": float(ah.close.iloc[-1]), "ah_vol": int(ah.volume.sum())}


def earnings_tonight(st, t, today):
    """True if t reports around today (after today's close, or before today's open): the after-hours move is then real news.
    Research 2026-11-25: on earnings nights after-hours drops did NOT bounce (-0.65%, n 19) and jumps did not fade (-0.57%)."""
    cache = st.setdefault("earn_tonight", {})
    if cache.get("_date") != str(today):
        cache.clear(); cache["_date"] = str(today)
    if t not in cache:
        try:
            import yfshim as yf
            ed = yf.Ticker(t).get_earnings_dates(limit=8)
            cache[t] = bool(ed is not None and any(d.date() in (today, today + dt.timedelta(days=1)) for d in ed.index))
        except Exception:
            cache[t] = True  # unknown: treat as an earnings night and skip, the safe side
    return cache[t]


def _safe(st, name, fn, *a, **k):
    """Run one rule; if it raises, log it, count it, and alert the owner once it keeps failing (3rd, 30th, 300th time in a row)."""
    errs = st.setdefault("rule_errors", {})
    try:
        out = fn(*a, **k)
        if name in errs:
            errs.pop(name, None)  # working again
        return out
    except Exception as e:
        traceback.print_exc()
        r = errs.setdefault(name, {"n": 0})
        r["n"] += 1
        r["last"], r["at"] = repr(e)[:240], dt.datetime.now().strftime("%Y-%m-%d %H:%M")
        if r["n"] in (3, 30, 300):
            msg = f"{name} has crashed {r['n']} cycles in a row: {r['last'][:160]}"
            try:
                feed.post("watchdog", msg, [], kind="alert", art={"big": "Rule failing", "sub": name})
                notify("Rule failing", msg, tags="rotating_light", priority="high", who="watchdog", act=True)
            except Exception:
                pass
        return None


def ah_dip_check(st, ex, today, now):
    """After-hours dip (research 2026-11-25, after_hours_dip, Alpaca SIP minute bars 2016-2026): one of our stocks trading 3%+
    under its 4 PM close after hours, on real volume (1%+ of the day's), bought at that after-hours price and sold at 9:35 the
    next morning: +1.84% (2016-18, n 36, up 69%) / +1.47% (2019-26, n 119, up 65%) after a 1% cost; positive for all 7 names
    tested. After-hours prices overshoot: the next open keeps only about half the move. Live: 16:30-19:45 ET, 8% of the
    account per trade, max 2, extended-hours limit buy just above the current price, sold in the first minutes after the open."""
    cfg = CFG.get("ah_dip", {})
    if not cfg.get("enabled") or not (dt.time(16, 30) <= now.time() <= dt.time(19, 45)) or now.weekday() >= 5 or market.is_holiday(today):
        return
    slot = f"ahdip{now.hour}{now.minute // 15}:{today}"
    if st["flags"].get(slot):
        return
    st["flags"][slot] = True
    book = st["book"]
    open_n = sum(1 for l in book["lots"].values() if (l.get("auto") or {}).get("qty", 0) > 1e-6 and l["auto"].get("setup") == "ah_dip")
    pend = sum(1 for v in (st.get("pending_meta") or {}).values() if isinstance(v, dict) and v.get("setup") == "ah_dip")
    if open_n + pend >= cfg.get("max_open", 2):
        return
    try:
        live = afterhours._fetch(list(T))  # near-real-time after-hours prices (Yahoo)
    except Exception:
        live = {}
    for t in T:
        if open_n + pend >= cfg.get("max_open", 2):
            break
        L = live.get(t)
        if not L or L["ah_px"] > L["close"] * (1 - cfg.get("drop_pct", 3) / 100):
            continue  # not down enough right now
        if any((book["lots"].get(t, {}).get(k) or {}).get("qty", 0) > 1e-6 for k in ("auto", "panic", "trade")):
            continue
        placed = st.setdefault("ah_dip_placed", {})
        if placed.get(t) == str(today):
            continue  # one after-hours buy per stock per night, even before the fill shows up
        if earnings_tonight(st, t, today):
            feed.post("nightwatch", f"{t} is down after hours on an earnings night: that is real news, not an overshoot, so no after-hours "
                      "dip buy (earnings-night drops did not bounce in the tests).", [t], kind="alert")
            placed[t] = str(today)
            continue
        b = _ah_bars(t, today)  # confirm on Alpaca's own bars: real after-hours volume, same move
        if not b or b["ah_vol"] < cfg.get("min_vol_share", 0.01) * b["day_vol"] or b["ah_px"] > b["close"] * (1 - cfg.get("drop_pct", 3) / 100):
            continue
        px = float(L["ah_px"])
        limit = round(px * (1 + cfg.get("limit_buffer_pct", 0.3) / 100), 2)
        dollars = min(account.equity(book, st.get("last_prices") or {}) * cfg.get("size_pct", 8) / 100 * dd_mult(st), free_cash(st, today))
        if dollars < 5:
            feed.post("nightwatch", f"After-hours dip on {t} ({(px / b['close'] - 1) * 100:+.1f}%) but no free cash for it tonight.", [t], kind="alert")
            continue
        meta = {"setup": "ah_dip", "by": "rules", "exit_on": sessions_after(str(today), 1), "days": 1,
                "why": f"after-hours dip: {t} {(px / b['close'] - 1) * 100:+.1f}% vs the 4 PM close on {b['ah_vol']:,} shares"}
        try:
            o = ex.br.limit_buy_ext(t, round(dollars / limit, 6), limit, "au", price_now=px)
        except Exception as e:
            ops.note_reject(st, CFG, notify, f"after-hours buy {t}: {e}")
            continue
        st["pending_meta"][o["client_id"]] = meta
        st.setdefault("pending_buys", {})[o["client_id"]] = {"usd": float(dollars), "t": str(today)}
        log_order(st, o, "after-hours dip buy")
        placed[t] = str(today)
        for k in [k for k, v in placed.items() if v < str(today - dt.timedelta(days=7))]:
            placed.pop(k, None)
        pend += 1
        feed.post("nightwatch", f"After-hours dip: {t} is {(px / b['close'] - 1) * 100:+.1f}% under its 4 PM close (${b['close']:.2f} -> "
                  f"${px:.2f}) on real volume. Placed an after-hours limit buy, ${dollars:.0f} at up to ${limit}. It sells in the first "
                  "minutes after tomorrow's open. Tested 2016-2026: +1.9% a trade before 2024, under 1% since, after costs; up about 2 times in 3.", [t], kind="trade",
                  art={"big": f"{t} after-hours dip", "sub": f"limit ${limit}, sells at the open"})
        notify(f"After-hours dip buy: {t}", f"{(px / b['close'] - 1) * 100:+.1f}% after hours; limit buy ${dollars:.0f} at ${limit}, sells at the open",
               tags="crescent_moon")


def ah_bank(st, ex, prices, today, now):
    """After-hours bank (research 2026-11-25, after_hours_bank): a held rule trade that trades 3%+ above its 4 PM close after
    hours on real volume is sold after hours and bought back at the next morning's first cycle. Minute data 2016-2026 (our
    stocks): sell at the after-hours price, buy back at 9:35 vs simply holding: +2.61% (2016-18, n 47, up 83%) / +1.90%
    (2019-26, n 284, up 74%) after a 1% cost. Same overshoot as the after-hours dip, other side. If the sale already reaches
    the trade's +10% target, or the trade ends tomorrow anyway, the sale is the exit and there is no buy back."""
    cfg = CFG.get("ah_bank", {})
    if not cfg.get("enabled") and not st.get("ah_banked"):
        return  # switched off and nothing sold last night that still needs buying back
    bank, book = st.setdefault("ah_banked", {}), st["book"]
    # evening: sell into an after-hours jump (only while switched on; the morning buy back always runs)
    if cfg.get("enabled") and dt.time(16, 30) <= now.time() <= dt.time(19, 45) and now.weekday() < 5 and not market.is_holiday(today):
        slot = f"ahbank{now.hour}{now.minute // 15}:{today}"
        if not st["flags"].get(slot):
            st["flags"][slot] = True
            held = [(t, k) for t, lots in book["lots"].items() for k in ("panic", "auto")
                    if (lots.get(k) or {}).get("qty", 0) > 1e-6 and (lots[k].get("setup") != "ah_dip") and lots[k].get("opened") != str(today)]
            live = {}
            if held:
                try:
                    live = afterhours._fetch(sorted({t for t, _ in held}))
                except Exception:
                    live = {}
            for t, k in held:
                Lv = live.get(t)
                if t in bank or not Lv or Lv["ah_px"] < Lv["close"] * (1 + cfg.get("jump_pct", 3) / 100) or earnings_tonight(st, t, today):
                    continue
                b = _ah_bars(t, today)
                if not b or b["ah_vol"] < cfg.get("min_vol_share", 0.01) * b["day_vol"] or b["ah_px"] < b["close"] * (1 + cfg.get("jump_pct", 3) / 100):
                    continue
                L = book["lots"][t][k]
                px = float(Lv["ah_px"])
                limit = round(px * (1 - cfg.get("limit_buffer_pct", 0.3) / 100), 2)
                avg = L["cost"] / L["qty"]
                try:
                    o = ex.br.limit_sell_ext(t, L["qty"], limit, "prg" if k == "panic" else "aux", price_now=px)
                except Exception as e:
                    ops.note_reject(st, CFG, notify, f"after-hours sell {t}: {e}")
                    continue
                L["selling"], L["exit_reason"] = str(today), f"after-hours bank: {(px / b['close'] - 1) * 100:+.1f}% after hours"
                log_order(st, o, f"after-hours bank: sell {t} into a {(px / b['close'] - 1) * 100:+.1f}% after-hours jump")
                bank[t] = {"date": str(today), "kind": k, "meta": {x: v for x, v in L.items() if x not in ("qty", "cost", "selling", "exit_reason")},
                           "anchor": L.get("anchor") or L.get("entry") or avg, "proceeds": round(L["qty"] * limit, 2), "sold_at": limit}
                feed.post("exec", f"After-hours bank on {t}: it's {(px / b['close'] - 1) * 100:+.1f}% above the 4 PM close after hours, so I put in "
                          f"an after-hours sale at ${limit}. After-hours jumps in our stocks usually shrink by the next morning (tested: buying "
                          "back at 9:35 beat holding by about 2% a time). I buy it back right after the open with the same plan, unless "
                          "the trade is done.", [t], kind="trade", art={"big": f"Banked {t} after hours", "sub": "buy back after the open"})
                notify(f"After-hours bank: {t}", f"{(px / b['close'] - 1) * 100:+.1f}% after hours; selling at ${limit}, buying back after the open", tags="crescent_moon")
    # next morning: buy back
    if dt.time(9, 31) <= now.time() <= dt.time(9, 45):
        for t, b in list(bank.items()):
            if b["date"] >= str(today) or b.get("done"):
                if b["date"] < str(today - dt.timedelta(days=5)):
                    bank.pop(t, None)
                continue
            px = prices.get(t)
            if not px:
                continue
            b["done"] = True
            if (book["lots"].get(t, {}).get(b["kind"]) or {}).get("qty", 0) > 1e-6:
                continue  # the after-hours sale never filled: we still hold it
            m, anchor = b["meta"], b["anchor"]
            target = 1 + (CFG.get("panic_rebound", {}).get("take_profit_pct", 10) if b["kind"] == "panic" else CFG.get("sharp_drop", {}).get("take_profit_pct", 10)) / 100
            if str(today) >= str(m.get("exit_on") or "9999") or b["sold_at"] >= anchor * target:
                feed.post("exec", f"{t}: not buying back; last night's after-hours sale at ${b['sold_at']} was the exit (target reached or the trade "
                          "was ending).", [t], kind="trade")
                continue
            ex.buy_market(t, min(b["proceeds"], spendable(st, today)), px, "prr" if b["kind"] == "panic" else "au", {**m, "anchor": anchor},
                          f"buy back {t} after the after-hours bank")
            feed.post("exec", f"Bought {t} back at about ${px:.2f} after selling it last night at ${b['sold_at']} "
                      f"({(b['sold_at'] / px - 1) * 100:+.1f}% better). Same plan and sell date.", [t], kind="trade")


def ah_dip_exit(st, ex, prices, today, now):
    """Sell after-hours dip lots in the first minutes after the open (the edge is gone by the open)."""
    if not (dt.time(9, 31) <= now.time() <= dt.time(10, 30)):
        return
    for t, lots in list(st["book"]["lots"].items()):
        L = lots.get("auto") or {}
        if L.get("qty", 0) > 1e-6 and L.get("setup") == "ah_dip" and L.get("opened") != str(today) and prices.get(t):
            ex.exit_panic(t, prices[t], "after-hours dip: sold at the open as planned", kind="auto", tag="aux")


def thanksgiving_dates(year):
    d = dt.date(year, 11, 1)
    tg = d + dt.timedelta(days=(3 - d.weekday()) % 7 + 21)
    return tg - dt.timedelta(days=2), tg, tg + dt.timedelta(days=1)  # Tuesday, Thanksgiving, Black Friday


def holiday_trades(st, ex, prices, today, brk_state, now):
    """Thanksgiving (research/trial_ledger.json: thanksgiving_trades, our nuclear stocks 1998-2025):
    - Run-up: buy the lineup at Tuesday's close, sell at Black Friday's close (1 pm). Positive in every era: +1.5% (1998-2007),
      +0.9% (2008-18), +0.4% (2019-25) after costs; beat the S&P by +0.9% / +0.7% (2008-18 / 2019-25). Small edge, small size.
    - Black Friday exit: Black Friday close -> Monday was down for our stocks 15 of 22 years (-1.7% / -0.4% / -1.7% by era).
      Any panic or automatic trade in our stocks that's due to sell within 3 sessions sells at Black Friday's close instead."""
    cfg = CFG.get("holiday_trades", {})
    if not cfg.get("enabled"):
        return
    tue, tg, bf = thanksgiving_dates(today.year)
    clock, book = market.cclock(now), st["book"]
    if today == tue and dt.time(15, 40) <= clock <= dt.time(15, 56) and not st["flags"].get(f"tgbuy:{today}"):
        st["flags"][f"tgbuy:{today}"] = True
        if brk_state.get("no_new_today") and not unleashed():
            return
        names = [t for t in T if prices.get(t) and (book["lots"].get(t, {}).get("auto") or {}).get("qty", 0) <= 1e-6]
        each = min(brk_state["equity"] * cfg.get("thanksgiving_pct", 15) / 100 * dd_mult(st), spendable(st, today)) / max(1, len(names))
        got = [t for t in names if each >= 5 and ex.buy_market(t, each, prices[t], "au", {
            "setup": "thanksgiving", "by": "rule", "exit_on": str(bf), "days": 2,
            "why": "Thanksgiving run-up: Tuesday's close to Black Friday's close was positive for our stocks in every era since 1998."}, "thanksgiving")]
        if got:
            feed.post("chief", f"Thanksgiving run-up: bought {', '.join(got)} (about ${each:.0f} each), selling at Black Friday's 1 pm close. "
                      "History: positive in every era since 1998, but a small edge (+0.4% after costs in 2019-25), so it's a small bet.",
                      got, kind="trade", art={"big": "Thanksgiving run-up", "sub": "Sell Black Friday's close"})
            notify("Thanksgiving run-up", f"Bought {', '.join(got)}; sell Friday near the 1 pm close", tags="turkey")
    if today == bf and dt.time(15, 45) <= clock <= dt.time(15, 57) and not st["flags"].get(f"bfexit:{today}"):
        st["flags"][f"bfexit:{today}"] = True
        soon = sessions_after(str(today), 3)
        sold = []
        for t, lots in list(book["lots"].items()):
            for kind, tag in (("panic", "prx"), ("auto", "aux")):
                L = lots.get(kind) or {}
                if L.get("qty", 0) > 1e-6 and L.get("exit_on") and L["exit_on"] <= soon and L.get("setup") != "thanksgiving":
                    ex.exit_panic(t, prices.get(t) or L["cost"] / L["qty"], "Black Friday exit: our stocks fell from Black Friday's close to "
                                  "Monday in 15 of the last 22 years, and this trade was due to end within 3 sessions anyway", kind=kind, tag=tag)
                    sold.append(t)
        if sold:
            feed.post("chief", f"Black Friday exit: sold {', '.join(sold)} early. They were due to sell within 3 sessions, and our stocks "
                      "have dropped from Black Friday's close to Monday in 15 of the last 22 years (-1.7% on average since 2019).",
                      sold, kind="trade", art={"big": "Black Friday exit", "sub": ", ".join(sold)})


def auto_check(st, desk, ex, data, prices, today, brk_state, now):
    cfg = CFG.get("auto_trade", {})
    if not cfg.get("enabled"):
        return
    book, late = st["book"], market.cclock(now) >= dt.time(15, 30)
    for t, lots in list(book["lots"].items()):  # exits on the pattern's own horizon
        L = lots.get("auto") or {}
        px = prices.get(t)
        if L.get("qty", 0) > 1e-6 and L.get("setup") in ("conviction", "team_idea") and px and market.market_open() and L.get("opened") != str(today):
            kind_ = "conviction" if L["setup"] == "conviction" else "team pick"
            if L.get("stop") and px <= L["stop"]:
                ex.exit_panic(t, px, f"{kind_} trade: stop ${L['stop']} hit", kind="auto", tag="aux"); continue
            if L.get("target") and px >= L["target"]:
                ex.exit_panic(t, px, f"{kind_} trade: target ${L['target']} hit", kind="auto", tag="aux"); continue
        if L.get("qty", 0) > 1e-6 and L.get("setup") != "sharp_drop" and L.get("exit_on") and (str(today) > L["exit_on"] or (str(today) == L["exit_on"] and late)):
            ex.exit_panic(t, prices.get(t, L["cost"] / L["qty"]), f"{ {'conviction': 'conviction', 'year_end': 'year-end bounce', 'uranium_momentum': 'uranium momentum', 'ai_power': 'AI power day', 'fear_fade': 'fear fading', 'thanksgiving': 'Thanksgiving run-up', 'comeback': 'intraday comeback', 'earnings_pop': 'earnings-pop drift', 'ah_dip': 'after-hours dip', 'team_idea': 'team pick'}.get(L.get('setup'), 'discovery') } trade: held {L.get('days', '?')} sessions", kind="auto", tag="aux")
    if not (dt.time(15, 30) <= market.cclock(now) <= dt.time(15, 58)) or st["flags"].get(f"auto:{today}"):
        return
    st["flags"][f"auto:{today}"] = True
    rules = _rules()
    if not rules:
        return
    todays = [e for e in desk_memory.events() + archive._load(archive.EVENTS, []) if e.get("date") == str(today)]
    try:
        todays += price_events.today(data, list(T))
    except Exception as e:
        print("live price events failed", e)
    acted = []
    common = {}
    for e in todays:
        common[e["type"]] = common.get(e["type"], 0) + 1
    for e in todays:
        ty = e["type"].replace("intel_", "news_")
        for ru in [r for r in rules if r["type"] == ty and (e["ticker"] == "_basket") == r["basket"]]:
            targets = (["CCJ"] if ru["basket"] else [e["ticker"]]) if ru["up"] else (list(T) if ru["basket"] else [e["ticker"]])
            targets = [t for t in targets if t in ru["tickers"] and t in T and t in prices]
            p = ru["pattern"]
            for t in targets:
                if ru["up"] and ru["relative"] and common.get(e["type"], 0) > len(T) / 2:
                    continue  # half the group did the same thing today: nothing stands out (that's a market move, not this stock)
                if ru["up"] and ru["relative"]:  # beats its group, not necessarily up: favor it (bigger size on its next support buy)
                    until = sessions_after(str(today), ru["days"])
                    st.setdefault("favor", {})[t] = {"until": until, "mult": cfg.get("favor_mult", 1.5),
                                                     "why": f"{e['title'][:80]} ({p['event']}: {p['avg_pct']:+.2f}% vs the basket)"}
                    acted.append(f"favor {t} until {until}")
                    continue
                if not ru["up"]:
                    until = sessions_after(str(today), ru["days"])
                    st.setdefault("avoid", {})[t] = {"until": until, "why": f"{e['title'][:80]} ({p['event']}: {p['avg_pct']:+.2f}% {discovery.PLAIN.get(p['metric'], '')})"}
                    acted.append(f"no new buys in {t} until {until}")
                    # A proven sharp drop (e.g. share offering: -4.5% over 5 days, down 76% of the time, both halves) also gets us OUT
                    # of anything we already hold in that stock. Short horizons only, so it never overrides a tested longer trade.
                    if p["avg_pct"] <= cfg.get("exit_on_bad_pct", -2.0) and ru["days"] <= 5 and px_ok(prices, t):
                        for kind, tag in (("panic", "prx"), ("auto", "aux")):
                            if account.lot(book, t, kind)["qty"] > 1e-6:
                                ex.exit_panic(t, prices[t], f"sold on proven bad news: {e['title'][:70]} ({p['event']} averaged "
                                              f"{p['avg_pct']:+.2f}% over the next {ru['days']} days in {p['n']} past cases)", kind=kind, tag=tag)
                                acted.append(f"sold {t} ({kind})")
                        if account.lot(book, t, "trade")["qty"] > 1e-6:
                            ex.exit_trade(t, prices[t], f"sold on proven bad news: {p['event']} averaged {p['avg_pct']:+.2f}%")
                            acted.append(f"sold {t} (support trade)")
                    continue
                L = account.lot(book, t, "auto")
                open_n = sum(1 for l in book["lots"].values() if l.get("auto", {}).get("qty", 0) > 1e-6)
                cash = spendable(st, today)
                dollars = min(brk_state["equity"] * cfg.get("size_pct", 10) / 100 * dd_mult(st), cash)
                if L["qty"] > 1e-6 or open_n >= cfg.get("max_open", 3) or dollars < 5 or (brk_state.get("no_new_today") and not unleashed()):
                    continue
                exit_on = sessions_after(str(today), ru["days"])
                meta = {"setup": "discovery", "by": "discovery engine", "exit_on": exit_on, "days": ru["days"],
                        "why": f"{e['title'][:90]} -> {p['event']} averaged {p['avg_pct']:+.2f}% ({p['n']} cases, both halves)"}
                if ex.buy_market(t, dollars, prices[t], "au", meta, "discovery trade"):
                    acted.append(f"bought {t} ${dollars:.0f}, selling {exit_on}")
            st.setdefault("auto_log", []).append({"date": str(today), "event": e["title"][:120], "type": ty, "pattern": p["event"],
                                                  "metric": p["metric"], "avg_pct": p["avg_pct"], "targets": targets, "up": ru["up"]})
    st["auto_log"] = st.get("auto_log", [])[-300:]
    if acted:
        feed.post("researcher", "Acting on what the discovery engine proved: " + "; ".join(acted[:6]) + ". These are patterns that held in "
                  "both halves of the history after correcting for how many were tested.", kind="alert",
                  art={"big": "Discovery in action", "sub": acted[0][:60]})
        notify("Discovery in action", "; ".join(acted[:4]), tags="bulb")


# ======================================================================= intel collector (free, no AI)
def launch_records(st, now, today):
    """Public records (records.py): FINRA short interest, lobbying reports (LDA.gov), federal awards (USAspending.gov) and
    House members' trade reports, each weekday evening after 5:40 PM (relaunched hourly if a restart cut it short); older
    House reports hourly at night (and on weekends) until 2024 onward is read."""
    import subprocess
    status = os.path.join(ROOT, "memory", "records_status.json")
    if (now.weekday() < 5 and now.time() >= dt.time(17, 40) and not st["flags"].get(f"records:{today}")
            and time.time() - st["flags"].get("records_t", 0) > 3600):
        st["flags"]["records_t"] = time.time()
        try:
            rs = json.load(open(status))
        except Exception:
            rs = {}
        if rs.get("evening_done") == str(today):
            st["flags"][f"records:{today}"] = True
            return "done"
        subprocess.Popen(["nice", "-n", "15", sys.executable, "records.py", "evening"], cwd=ROOT, start_new_session=True,
                         stdout=open("/tmp/records.log", "a"), stderr=subprocess.STDOUT)
        return "evening"
    if (not st["flags"].get("house_backfill_done") and (now.weekday() >= 5 or now.time() < dt.time(5, 0)
                                                       or (now.time() >= dt.time(21, 30) and st["flags"].get(f"records:{today}")))
            and time.time() - st["flags"].get("house_bf_t", 0) > 3600):
        st["flags"]["house_bf_t"] = time.time()
        try:
            hb = json.load(open(status)).get("house_backfill") or {}
        except Exception:
            hb = {}
        if hb.get("done"):
            st["flags"]["house_backfill_done"] = True
            return "backfill done"
        subprocess.Popen(["nice", "-n", "15", sys.executable, "records.py", "house_backfill", "150"], cwd=ROOT, start_new_session=True,
                         stdout=open("/tmp/records.log", "a"), stderr=subprocess.STDOUT)
        return "backfill"
    return None


def post_records(st):
    """The lines the public-records run left for the feed (memory/records_status.json), posted once each."""
    try:
        rp = os.path.join(ROOT, "memory", "records_status.json")
        mt = os.path.getmtime(rp) if os.path.exists(rp) else 0
        if mt <= st["flags"].get("records_mtime", 0):
            return 0
        st["flags"]["records_mtime"] = mt
        done = list(st["flags"].get("records_posted") or [])
        n = 0
        for it in (json.load(open(rp)).get("to_post") or []):
            if it.get("id") and it["id"] not in done and it.get("text"):
                done.append(it["id"])
                feed.post(it.get("who") or "filings", it["text"], [x for x in it.get("tickers") or [] if x in T], kind="data")
                n += 1
        st["flags"]["records_posted"] = done[-80:]
        return n
    except Exception as e:
        print("records post", e)
        return 0


def eia_switch(st, now):
    """Once, after hours, when the EIA key works (Faudel, Nov 30 2026: "switch gas and oil to EIA's official prices"): read
    EIA's whole daily price history, rebuild the macro events with it (price_events.py) and tell the team what changed.
    Retried hourly until EIA answers."""
    # once more with the spot prices: the first switch ran at 5:35 PM on Nov 30 on the futures version (EIA's futures series
    # end in April 2024, so it filled 2024-26 from UNG/USO); this rebuilds the history from Henry Hub and WTI spot
    if not os.environ.get("EIA_API_KEY") or st["flags"].get("eia_switch_spot"):
        return None
    if not (now.weekday() >= 5 or now.time() >= dt.time(16, 30) or now.time() < dt.time(7, 0)):
        return None
    if time.time() - st["flags"].get("eia_switch_t", 0) < 3600:
        return None
    st["flags"]["eia_switch_t"] = time.time()
    import keyed
    try:
        old = [e for e in json.load(open(price_events.PATH)) if e.get("ticker") == "_basket" and e.get("type", "").startswith(("macro_gas_", "macro_oil_"))]
    except Exception:
        old = []
    r = keyed.eia_prices(st, force=True)
    if not r or not r.get("ok"):
        print("eia switch: not yet", (r or {}).get("errors"))
        return "waiting"
    price_events.build(list(T))
    try:
        import yfshim as yf
        px = yf.download(list(T), start="2006-01-01", auto_adjust=True, progress=False)["Close"]
        px["_basket"] = (px[list(T)].pct_change().mean(axis=1).fillna(0) + 1).cumprod()
        desk_memory.fill(px, price_events.PATH)
    except Exception as e:
        print("eia switch fill", e)
    new = [e for e in json.load(open(price_events.PATH)) if e.get("ticker") == "_basket" and e.get("type", "").startswith(("macro_gas_", "macro_oil_"))]
    st["flags"]["eia_switch_done"] = st["flags"]["eia_switch_spot"] = str(now.date())
    count = lambda ev, k, src=None: sum(1 for e in ev if e["type"].startswith(f"macro_{k}_") and (src is None or e.get("source") == src))
    same = lambda k: len({(e["date"], e["type"]) for e in old if e["type"].startswith(f"macro_{k}_")}
                         & {(e["date"], e["type"]) for e in new if e["type"].startswith(f"macro_{k}_")})
    pc = keyed.prices_context() or {}
    lat = "; ".join(f"{k} {v}" for k, v in pc.items() if k != "source" and ("Henry Hub" in k or "WTI crude oil spot" in k))
    feed.post("macro", "Gas and oil now come from EIA's official daily prices: Henry Hub and WTI spot (EIA's NYMEX futures "
              f"series stop in April 2024). Rebuilt the macro event history: {count(new, 'gas', 'EIA (official)')} big gas days and "
              f"{count(new, 'oil', 'EIA (official)')} big oil days since 2007 from EIA (Yahoo's futures had {count(old, 'gas')} and "
              f"{count(old, 'oil')}; {same('gas')} and {same('oil')} are the same days). EIA posts these prices about once a week, "
              "so the days it hasn't posted yet come from UNG and USO on Alpaca until it catches up." + (f" Latest: {lat}." if lat else ""),
              [], kind="learn")
    return "done"


def intel_tick(st, today, force=False):
    """Every ~30 min: local + official news by place, tagged by rules. Once a day: every reactor's power level."""
    cfg = CFG.get("intel", {})
    if not cfg.get("enabled", True):
        return
    now = market.now_et()
    if force or time.time() - st.get("intel_at", 0) >= cfg.get("every_minutes", 30) * 60:
        st["intel_at"] = time.time()
        try:
            new = collector.run(tcfg(st), st)
            print(f"intel: {len(new)} new items")
            event_watch(st, new, today)
        except Exception as e:
            print("intel collector failed", e)
        for b in collector.bursts(today):
            key = f"burst:{b['place']}:{today}"
            if st["flags"].get(key):
                continue
            st["flags"][key] = True
            tk = [t for t in b["tickers"] if t in T]
            for t in tk[:3]:
                desk_memory.add_event(t, f"News burst: {b['place']} ({b['today']} stories today vs {b['normal']} normally)", "news_burst", today, "Intel collector")
            feed.post("crowd", f"{b['place']} is suddenly in the news: {b['today']} separate stories today, versus about {b['normal']} on a "
                      "normal day. Something may be happening there; the news desk is reading the stories now.", tk, kind="alert",
                      art={"big": f"{b['place']}: {b['today']} stories today", "sub": f"Normal day: {b['normal']}. Local news collector"})
    if (force or (now.time() >= dt.time(8, 30) and st["flags"].get(f"reactors:{today}") is None
                  and time.time() >= st.get("reactor_retry_at", 0))):
        st["flags"][f"reactors:{today}"] = True
        try:
            if not os.path.exists(reactors.HIST):
                n = reactors.backfill()
                feed.post("researcher", f"Reactor watch is on. Loaded every day of power output since 2019 for the 33 reactors CEG, VST "
                          f"and TLN own, and {n} outages into the long-term memory with what each stock did afterwards. Tested: a single "
                          "outage has not moved CEG (116 cases) and the VST/TLN numbers are too few and too mixed to trade. It stays as context.",
                          ["CEG", "VST", "TLN"], kind="learn", art={"big": f"{n} reactor outages remembered", "sub": "NRC daily power, 2019 to today"})
            snap, new = reactors.run()
            st["reactor_view"] = {"date": snap.get("date"), "us_fleet_running_pct": snap.get("us_fleet_running_pct"), "owners": snap.get("owners")}
            for o in new:
                tk = [o["owner"]] if o["owner"] in T else []
                feed.post("macro", f"Reactor watch: {o['unit']} ({o['owner']}) dropped to low power in today's NRC report. "
                          f"{o['owner']} fleet now {snap['owners'][o['owner']]['fleet_running_pct']}% running. History: one unit going "
                          "offline hasn't moved these stocks on its own; it matters if several go down or a restart drags on.", tk,
                          kind="alert", art={"big": f"{o['unit']} offline", "sub": f"{o['owner']} reactor, NRC daily power report"})
        except Exception as e:
            print("reactor watch failed", e)  # the NRC site blocks some cloud servers: try again in an hour, not tomorrow
            st["flags"].pop(f"reactors:{today}", None)
            st["reactor_retry_at"] = time.time() + 3600
    if (now.time() >= dt.time(8, 35) and st["flags"].get(f"reactors:{today}") and not st["flags"].get(f"plantrep:{today}")
            and DESK.get("d") and DESK["d"].available):  # the Plant Engineer's morning report, once the NRC numbers are in
        st["flags"][f"plantrep:{today}"] = True
        try:
            with feed.thread(f"Plant report {today:%b %d}", ["CEG", "VST", "TLN", "CCJ", "LEU"], kind="research"):
                rep = DESK["d"].ask("engineer", "fast", "Plant Engineer, morning plant report for the team and the owner. From "
                                    "plants_now: which of our companies' reactors are down or back, whether that's routine "
                                    "(refueling season) or a surprise, anything at mines, mills or enrichment, and what it means "
                                    "for which stock today. 3 short plain sentences, no jargon without explaining it. "
                                    '{"say":"","to":"team"}', plant.context(st), max_tokens=500)
            if rep.get("say"):
                feed.post("engineer", rep["say"], ["CEG", "VST", "TLN"], kind="data",
                          art={"big": "Plant report", "sub": f"Reactors, mines and fuel, {today:%b %d}"})
        except Exception as e:
            print("plant report", e)
    if now.time() >= dt.time(17, 30) and not st["flags"].get(f"earnread:{today}") and DESK.get("d") and DESK["d"].available:
        st["flags"][f"earnread:{today}"] = True  # read new results releases; the first run catches up on the last 40 days
        first = not st["flags"].get("earnread_backfill")
        st["flags"]["earnread_backfill"] = True
        done = st.setdefault("earnings_read", [])
        for t in T:
            try:
                fs = earnings.results_filings(t, since_days=40 if first else 5)
            except Exception as e:
                print("earnings", t, e); continue
            for f in fs:
                if f["accession"] in done:
                    continue
                done.append(f["accession"])
                try:
                    read_results(st, DESK["d"], t, f)
                except Exception as e:
                    print("read results", t, e)
        del done[:-200]
    if now.time() >= dt.time(7, 30) and not st["flags"].get(f"weather:{today}"):  # power-market weather, once a day
        st["flags"][f"weather:{today}"] = True
        try:
            wx = weather.forecast()
            st["weather_view"] = wx
            for region, v in wx.items():
                for e in v["extremes"][:1]:
                    key = f"wxalert:{region}:{e['date']}:{e['kind']}"
                    if st["flags"].get(key):
                        continue
                    st["flags"][key] = True
                    note = ("History: PJM heat has been a mild plus for CEG/TLN/VST in the days before (small sample)." if "PJM" in region and e["kind"] == "heat"
                            else "History: Texas extremes have been a minus for VST; extreme cold is the big risk (Winter Storm Uri, 2021, cost Vistra over $1 billion)."
                            if "Texas" in region else "History: PJM cold snaps haven't moved these stocks reliably.")
                    feed.post("engineer", f"Weather watch: {e['kind']} forecast for {region} on {e['date']} (high {e['high_f']}F, low {e['low_f']}F). "
                              f"Stocks exposed: {', '.join(v['stocks'])}. {note}", v["stocks"], kind="data",
                              art={"big": f"{e['kind'].title()} ahead: {region.split(' (')[0]}", "sub": f"{e['date']}, power markets"})
        except Exception as e:
            print("weather", e)
    if not st.get("reactor_view"):  # the page's Plants card: use the last saved reactor report until the next one runs
        try:
            snap = json.load(open(reactors.STATUS))
            st["reactor_view"] = {"date": snap.get("date"), "us_fleet_running_pct": snap.get("us_fleet_running_pct"), "owners": snap.get("owners")}
        except Exception:
            pass
    if not st.get("sput_view"):
        st["sput_view"] = sput.summary()
    st["license_view"] = licenses.summary()
    try:  # Night Watch: after-hours moves on our stocks and holdings, 16:20-20:00 (afterhours.py)
        if now.weekday() < 5 and not market.is_holiday(today):
            held = [t for t, l in st["book"]["lots"].items() if any(v.get("qty", 0) > 1e-6 for k, v in l.items() if k != "park")]
            afterhours.watch(st, today, now, list(T), held, lambda ti, msg: notify(ti, msg, tags="crescent_moon"),
                             lambda txt, tk: feed.post("nightwatch", txt, tk, kind="alert"))
    except Exception as e:
        print("night watch", e)
    try:  # order-flow data: one-time backfill (after hours), then a daily top-up after the close (intraday.py)
        import subprocess
        after_hours = now.time() >= dt.time(16, 45) or now.time() < dt.time(7, 30) or now.weekday() >= 5
        prog = {}
        try:
            prog = json.load(open(os.path.join(ROOT, "data/intraday/_progress_v3.json")))
        except Exception:
            pass
        last = st["flags"].get("intraday_backfill_t", 0)
        # relaunch every 30 min after hours until complete (a restart of the daemon kills the child; it resumes where it stopped)
        if after_hours and not prog.get("_complete") and time.time() - (last if isinstance(last, (int, float)) else 0) > 1800:
            st["flags"]["intraday_backfill_t"] = time.time()
            subprocess.Popen(["nice", "-n", "15", sys.executable, "intraday.py", "backfill"], cwd=ROOT, start_new_session=True,
                             stdout=open("/tmp/intraday_backfill.log", "a"), stderr=subprocess.STDOUT)
        elif now.weekday() < 5 and not market.is_holiday(today) and now.time() >= dt.time(16, 50) and not st["flags"].get(f"intraday:{today}"):
            st["flags"][f"intraday:{today}"] = True
            subprocess.Popen([sys.executable, "intraday.py", "daily"], cwd=ROOT, start_new_session=True,
                             stdout=open("/tmp/intraday_daily.log", "a"), stderr=subprocess.STDOUT)
    except Exception as e:
        print("intraday pull", e)
    try:  # 15-minute candles for day-trading research (candles.py): backfill when the market is shut, daily top-up after the close
        import subprocess
        idle = now.time() >= dt.time(16, 45) or now.time() < dt.time(7, 30) or now.weekday() >= 5 or market.is_holiday(today)
        cprog = {}
        try:
            cprog = json.load(open(os.path.join(ROOT, "data/candles15/_progress.json")))
        except Exception:
            pass
        last = st["flags"].get("candles_backfill_t", 0)
        if idle and not cprog.get("_complete") and time.time() - (last if isinstance(last, (int, float)) else 0) > 1800:
            st["flags"]["candles_backfill_t"] = time.time()
            subprocess.Popen(["nice", "-n", "15", sys.executable, "candles.py", "backfill"], cwd=ROOT, start_new_session=True,
                             stdout=open("/tmp/candles_backfill.log", "a"), stderr=subprocess.STDOUT)
        elif cprog.get("_complete") and now.weekday() < 5 and not market.is_holiday(today) and now.time() >= dt.time(16, 55) \
                and not st["flags"].get(f"candles:{today}"):
            st["flags"][f"candles:{today}"] = True
            subprocess.Popen([sys.executable, "candles.py", "daily"], cwd=ROOT, start_new_session=True,
                             stdout=open("/tmp/candles_daily.log", "a"), stderr=subprocess.STDOUT)
        c5 = {}
        try:
            c5 = json.load(open(os.path.join(ROOT, "data/candles5/_progress.json")))
        except Exception:
            pass
        last5 = st["flags"].get("candles5_backfill_t", 0)
        if idle and cprog.get("_complete") and not c5.get("_complete") and time.time() - (last5 if isinstance(last5, (int, float)) else 0) > 1800:
            st["flags"]["candles5_backfill_t"] = time.time()
            subprocess.Popen(["nice", "-n", "15", sys.executable, "candles.py", "backfill"], cwd=ROOT, start_new_session=True,
                             env={**os.environ, "CANDLE_MIN": "5"}, stdout=open("/tmp/candles5_backfill.log", "a"), stderr=subprocess.STDOUT)
        elif c5.get("_complete") and now.weekday() < 5 and not market.is_holiday(today) and now.time() >= dt.time(17, 5) \
                and not st["flags"].get(f"candles5:{today}"):
            st["flags"][f"candles5:{today}"] = True
            subprocess.Popen([sys.executable, "candles.py", "daily"], cwd=ROOT, start_new_session=True,
                             env={**os.environ, "CANDLE_MIN": "5"}, stdout=open("/tmp/candles5_daily.log", "a"), stderr=subprocess.STDOUT)
        c1 = {}  # 1-minute prices for the whole practice field, back to 2016, kept on the VM's disk (bigdata/candles1)
        try:
            c1 = json.load(open(os.path.join(bigdata.BIG, "candles1", "_progress_back.json")))
        except Exception:
            pass
        st["candles1_backfill"] = {k: c1.get(k) for k in ("cursor", "weeks_done", "rows", "paused", "_complete", "last", "feed")}
        night1 = now.weekday() >= 5 or now.time() >= dt.time(20, 0) or now.time() < dt.time(6, 30)
        last1 = st["flags"].get("candles1_backfill_t", 0)
        if night1 and not c1.get("_complete") and time.time() - (last1 if isinstance(last1, (int, float)) else 0) > 1800:
            st["flags"]["candles1_backfill_t"] = time.time()
            subprocess.Popen(["nice", "-n", "15", sys.executable, "candles.py", "backfill"], cwd=ROOT, start_new_session=True,
                             env={**os.environ, "CANDLE_MIN": "1"}, stdout=open("/tmp/candles1_backfill.log", "a"), stderr=subprocess.STDOUT)
        elif now.weekday() < 5 and not market.is_holiday(today) and now.time() >= dt.time(17, 20) and not st["flags"].get(f"candles1:{today}"):
            st["flags"][f"candles1:{today}"] = True
            subprocess.Popen(["nice", "-n", "10", sys.executable, "candles.py", "daily"], cwd=ROOT, start_new_session=True,
                             env={**os.environ, "CANDLE_MIN": "1"}, stdout=open("/tmp/candles1_daily.log", "a"), stderr=subprocess.STDOUT)
        # official daily prices for research (officialdaily.py, Nov 30: "keep yfinance out of all new work"): Alpaca daily
        # bars for every research ticker since 2016, into data/daily; the first fill after the evening jobs, then a top-up
        # each trading evening at 5:50 PM
        try:
            import officialdaily as _od
            odone = _od.complete()
            late = now.weekday() >= 5 or market.is_holiday(today) or now.time() >= dt.time(18, 10) or now.time() < dt.time(7, 30)
            if not odone and late and time.time() - st["flags"].get("officialdaily_bf_t", 0) > 1800:
                st["flags"]["officialdaily_bf_t"] = time.time()
                subprocess.Popen(["nice", "-n", "15", sys.executable, "officialdaily.py", "backfill"], cwd=ROOT, start_new_session=True,
                                 stdout=open("/tmp/officialdaily.log", "a"), stderr=subprocess.STDOUT)
            elif (odone and now.weekday() < 5 and not market.is_holiday(today) and now.time() >= dt.time(17, 50)
                  and not st["flags"].get(f"officialdaily:{today}")):
                st["flags"][f"officialdaily:{today}"] = True
                subprocess.Popen(["nice", "-n", "15", sys.executable, "officialdaily.py", "daily"], cwd=ROOT, start_new_session=True,
                                 stdout=open("/tmp/officialdaily.log", "a"), stderr=subprocess.STDOUT)
            elif odone:
                # The outside series only (VIX, Treasury yields, EIA; no Alpaca calls): a light check at 9:15 AM and
                # 8:40 PM that records what day each source has reached (Dec 7: "record when each one is really
                # available"), and the history fill until every series is in (the yields' history never arrived).
                slot = ("am" if dt.time(9, 15) <= now.time() < dt.time(9, 27) else
                        "pm" if dt.time(20, 40) <= now.time() < dt.time(21, 20) and now.weekday() < 5 and not market.is_holiday(today) else None)
                fill = late and not set(_od.MACRO) <= set(_od._load_prog().get("macro_done") or []) and time.time() - st["flags"].get("odmacro_fill_t", 0) > 3 * 3600
                if (slot and not st["flags"].get(f"odmacro:{today}:{slot}")) or (fill and not slot):
                    if slot:
                        st["flags"][f"odmacro:{today}:{slot}"] = True
                    st["flags"]["odmacro_fill_t"] = time.time()
                    subprocess.Popen(["nice", "-n", "15", sys.executable, "officialdaily.py", "macro"], cwd=ROOT, start_new_session=True,
                                     stdout=open("/tmp/officialdaily.log", "a"), stderr=subprocess.STDOUT)
        except Exception as e_:
            print("officialdaily launch", e_)
        # real spreads at the open and close for the pairs and day/night tests (spreadlab.py, Nov 30): the quote sample at
        # night until complete, then a nightly top-up of the 1-minute measures; it always stops by 6:15 AM on weekdays
        try:
            import spreadlab as _sl
            nights_ = now.weekday() >= 5 or now.time() >= dt.time(20, 0) or now.time() < dt.time(6, 0)
            if nights_ and time.time() - st["flags"].get("spreadlab_t", 0) > (3600 if not _sl.complete() else 20 * 3600):
                st["flags"]["spreadlab_t"] = time.time()
                hrs_ = 3.0
                if now.weekday() < 5 and now.time() < dt.time(6, 0):
                    hrs_ = max(0.1, (dt.datetime.combine(today, dt.time(6, 15)) - now.replace(tzinfo=None)).total_seconds() / 3600)
                subprocess.Popen(["nice", "-n", "15", sys.executable, "spreadlab.py", f"{hrs_:.2f}"], cwd=ROOT, start_new_session=True,
                                 stdout=open("/tmp/spreadlab.log", "a"), stderr=subprocess.STDOUT)
        except Exception as e_:
            print("spreadlab launch", e_)
        so_age = (time.time() - os.path.getmtime(holders13f.OUT)) if os.path.exists(holders13f.OUT) else 1e9
        if ((now.weekday() >= 5 or now.time() >= dt.time(20, 0)) and so_age > 6 * 86400
                and time.time() - st["flags"].get("holders13f_t", 0) > 2 * 3600):
            st["flags"]["holders13f_t"] = time.time()  # weekly: a new SEC 13F quarter? (shared owners, holders13f.py); retried if a restart cut it short
            subprocess.Popen(["nice", "-n", "15", sys.executable, "holders13f.py", "update"], cwd=ROOT, start_new_session=True,
                             stdout=open("/tmp/holders13f.log", "a"), stderr=subprocess.STDOUT)
        elif ((now.weekday() >= 5 or now.time() >= dt.time(22, 0) or now.time() < dt.time(5, 0)) and not st["flags"].get("holders13f_history_done")
              and time.time() - st["flags"].get("holders13f_bf_t", 0) > 3600):
            st["flags"]["holders13f_bf_t"] = time.time()  # older 13F quarters back to 2016, 4 per run, hourly at night, for grading the funds (players.py)
            subprocess.Popen(["nice", "-n", "15", sys.executable, "holders13f.py", "backfill", "4"], cwd=ROOT, start_new_session=True,
                             stdout=open("/tmp/holders13f.log", "a"), stderr=subprocess.STDOUT)
        # analyst actions from Alpaca's Benzinga news (official, analyst_news.py): back to 2015 at night until done, then
        # each evening's new items. The state file is read only when a launch is due.
        import analyst_news as _an
        an_flag = f"analyst_news_backfilled_v{_an.BACKFILL_VERSION}"
        if (not st["flags"].get(an_flag) and (now.weekday() >= 5 or now.time() >= dt.time(20, 30) or now.time() < dt.time(6, 0))
                and time.time() - st["flags"].get("analyst_news_bf_t", 0) > 3600):
            an_doc = (json.load(open(os.path.join(ROOT, "memory", "analyst_actions.json")))
                      if os.path.exists(os.path.join(ROOT, "memory", "analyst_actions.json")) else {})
            an_bf = an_doc.get("backfill") or {}
            if an_doc.get("backfill_version") == _an.BACKFILL_VERSION and an_bf and all(an_bf.get(x) == "done" for x in _an.TICKERS):
                st["flags"][an_flag] = True
            else:
                st["flags"]["analyst_news_bf_t"] = time.time()
                subprocess.Popen(["nice", "-n", "15", sys.executable, "analyst_news.py", "backfill"], cwd=ROOT, start_new_session=True,
                                 stdout=open("/tmp/analyst_news.log", "a"), stderr=subprocess.STDOUT)
        if (st["flags"].get(an_flag) and now.weekday() < 5 and not market.is_holiday(today) and now.time() >= dt.time(17, 0)
                and not st["flags"].get(f"analyst_news_up:{today}")):
            st["flags"][f"analyst_news_up:{today}"] = True
            subprocess.Popen(["nice", "-n", "15", sys.executable, "analyst_news.py", "update"], cwd=ROOT, start_new_session=True,
                             stdout=open("/tmp/analyst_news.log", "a"), stderr=subprocess.STDOUT)
        # insider trades from the SEC's Form 4s (insiders.py): back to 2016 at night until done, then each evening's new filings
        if (not st["flags"].get("insiders_backfilled") and (now.weekday() >= 5 or now.time() >= dt.time(21, 0) or now.time() < dt.time(5, 30))
                and time.time() - st["flags"].get("insiders_bf_t", 0) > 3600):
            st["flags"]["insiders_bf_t"] = time.time()
            try:
                import insiders as _ins
                bf = _ins._load().get("backfill") or {}
                if bf and all(bf.get(x) == "done" for x in _ins.US):
                    st["flags"]["insiders_backfilled"] = True
                else:
                    subprocess.Popen(["nice", "-n", "15", sys.executable, "insiders.py", "backfill"], cwd=ROOT, start_new_session=True,
                                     stdout=open("/tmp/insiders.log", "a"), stderr=subprocess.STDOUT)
            except Exception as e_:
                print("insiders launch", e_)
        if (st["flags"].get("insiders_backfilled") and now.time() >= dt.time(17, 30) and not st["flags"].get(f"insiders_up:{today}")):
            st["flags"][f"insiders_up:{today}"] = True
            subprocess.Popen(["nice", "-n", "15", sys.executable, "insiders.py", "update"], cwd=ROOT, start_new_session=True,
                             stdout=open("/tmp/insiders.log", "a"), stderr=subprocess.STDOUT)
        try:  # puts when the playbook and the team expect a drop: a forward paper book (putbook.py, Nov 30)
            import putbook
            putbook.tick(st, today, now, lambda txt, tk: feed.post("optspec", txt, tk, kind="learn"))
        except Exception as e_:
            print("putbook", type(e_).__name__, str(e_)[:160])
        try:  # the Jackpot desk, paper only: quote check 15:45-15:58, grades after 16:30 (jackpot.py, Dec 1)
            _px = st.get("last_prices") or {}
            if (CFG.get("jackpot") or {}).get("enabled", True):
                jackpot.tick(st, today, now, account.equity(st["book"], _px) if _px else st["book"]["cash"], _px,
                             lambda txt, tk: feed.post("jackpot", txt, [t for t in tk if t], kind="decision"),
                             lambda title, body: notify(title, body, tags="dart", who="jackpot"))
        except Exception as e_:
            print("jackpot", type(e_).__name__, secrets_guard.scrub(str(e_))[:160])
        try:  # the hedges on the bench, re-tested each quarter on new data (hedgebench.py, Nov 30)
            import hedgebench
            hedgebench.tick(st, today, now, lambda txt: feed.post("researcher", txt, [], kind="learn"), hunt.add)
        except Exception as e_:
            print("hedgebench", type(e_).__name__, str(e_)[:160])
        if now.time() >= dt.time(18, 20) and not st["flags"].get(f"trialbox:{today}"):  # researchers' tests join the trial ledger
            st["flags"][f"trialbox:{today}"] = True
            try:
                import trialbox
                got_ = trialbox.apply_inbox()
                if got_:
                    print("trial ledger: added", ", ".join(f"{g['family']} +{g['n']}" for g in got_), flush=True)
            except Exception as e_:
                print("trialbox", e_)
        launch_records(st, now, today)  # public records (records.py), each weekday evening; older House reports at night
        post_records(st)
        try:
            eia_switch(st, now)  # gas and oil to EIA's official prices, once the key answers (after hours)
        except Exception as e_:
            print("eia switch", e_)
        # Asia as it trades (signals.py): the Asia ETFs in Alpaca's overnight session, hourly from 8:30 PM to 4 AM on
        # weeknights (Sunday included); a big move is posted once a night (information only, like the nowcast)
        if ((now.time() >= dt.time(20, 30) or now.time() < dt.time(4, 0)) and (now.weekday() < 4 or now.weekday() == 6 or (now.weekday() == 4 and now.time() < dt.time(4, 0)))
                and time.time() - st["flags"].get("asia_live_t", 0) > 3600):
            st["flags"]["asia_live_t"] = time.time()
            try:
                live = signals.etf_live()
                comp, z = signals.etf_composite(live=live)
                st["asia_live"] = {**live, "composite_z": None if z is None else round(z, 2)}
                night = (now - dt.timedelta(hours=6)).date()
                if z is not None and abs(z) >= 2.5 and not st["flags"].get(f"asia_big:{night}"):
                    st["flags"][f"asia_big:{night}"] = True
                    feed.post("nowcast", "Asia is moving tonight (" + live.get("where", "") + "): "
                              + ", ".join(f"{k} {v * 100:+.1f}%" for k, v in live["moves"].items())
                              + f" vs their close, {abs(z):.1f}x a normal night. Information only: the open will price it in.",
                              [], kind="data")
            except Exception as e_:
                st["asia_live"] = {"error": str(e_)[:120]}
        if now.time() >= dt.time(21, 30) and not st["flags"].get(f"daytrade:{today}"):  # the paper day-trading lab (daytrade.py)
            st["flags"][f"daytrade:{today}"] = True
            subprocess.Popen(["nice", "-n", "15", sys.executable, "daytrade.py", "nightly"], cwd=ROOT, start_new_session=True,
                             stdout=open("/tmp/daytrade.log", "a"), stderr=subprocess.STDOUT)
        if (now.weekday() < 5 and not market.is_holiday(today) and dt.time(15, 45) <= now.time() < dt.time(16, 0)
                and not st["flags"].get(f"options_full:{today}") and (CFG.get("options_recorder") or {}).get("enabled", True)):
            st["flags"][f"options_full:{today}"] = True  # every expiry, every strike, while bids and asks are live
            subprocess.Popen(["nice", "-n", "5", sys.executable, "options_rec.py", "full", "sector"], cwd=ROOT, start_new_session=True,
                             stdout=open("/tmp/options_full.log", "a"), stderr=subprocess.STDOUT)
        if (now.weekday() < 5 and not market.is_holiday(today) and dt.time(16, 10) <= now.time() < dt.time(18, 0)
                and not st["flags"].get(f"options_full_rest:{today}") and (CFG.get("options_recorder") or {}).get("enabled", True)):
            st["flags"][f"options_full_rest:{today}"] = True  # every other practice-field stock, paced, after the close (VM disk)
            subprocess.Popen(["nice", "-n", "10", sys.executable, "options_rec.py", "full", "rest"], cwd=ROOT, start_new_session=True,
                             stdout=open("/tmp/options_full.log", "a"), stderr=subprocess.STDOUT)
        op = {}
        try:
            op = json.load(open(os.path.join(ROOT, "data/orbsip/_progress.json")))
        except Exception:
            pass
        lo = st["flags"].get("orbsip_t", 0)
        if idle and c5.get("_complete") and not op.get("complete") and time.time() - (lo if isinstance(lo, (int, float)) else 0) > 1800:
            st["flags"]["orbsip_t"] = time.time()  # stocks-in-play opening-range breakout replay (orbsip.py), resumable
            subprocess.Popen(["nice", "-n", "15", sys.executable, "orbsip.py"], cwd=ROOT, start_new_session=True,
                             stdout=open("/tmp/orbsip.log", "a"), stderr=subprocess.STDOUT)
        ofx = {}
        try:
            ofx = json.load(open(os.path.join(ROOT, "data/orbsip/_progress_fix.json")))
        except Exception:
            pass
        lf = st["flags"].get("orbsip_fix_t", 0)
        if idle and op.get("complete") and not ofx.get("complete") and time.time() - (lf if isinstance(lf, (int, float)) else 0) > 1800:
            st["flags"]["orbsip_fix_t"] = time.time()  # settle same-minute entry/stop trades with tick data (orbsip_fix.py)
            subprocess.Popen(["nice", "-n", "15", sys.executable, "orbsip_fix.py"], cwd=ROOT, start_new_session=True,
                             stdout=open("/tmp/orbsip_fix.log", "a"), stderr=subprocess.STDOUT)
    except Exception as e:
        print("candles pull", e)
    if now.weekday() < 5 and not market.is_holiday(today) and now.time() >= dt.time(16, 20) and not st["flags"].get(f"recent:{today}"):
        st["flags"][f"recent:{today}"] = True  # practice book for rules that only worked 2019-2026 (no money)
        try:
            recent.run(list(T), CFG.get("panic_rebound", {}).get("related_universe") or [], today,
                       breadth=CFG.get("sharp_drop", {}).get("tier2_universe") or [])
            rv = recent.summary()
            new_c = [k for k, v in rv["rules"].items() if v.get("candidate") and not (st.get("recent_view") or {}).get("rules", {}).get(k, {}).get("candidate")]
            st["recent_view"] = rv
            if new_c:
                feed.post("researcher", f"Recent-era practice book: {', '.join(new_c)} now has 30+ live trades beating the S&P (t 1.5+). "
                          "It failed 2008-2018 but is working in this market, so it's a candidate for real trading.", kind="alert",
                          art={"big": "Practice rule earned a look", "sub": ", ".join(new_c)})
                notify("Practice rule earned a look", ", ".join(new_c), tags="seedling")
            if today.weekday() == 4:
                lines = [f"{k}: {v['closed']} closed, " + (f"{v['avg_vs_spy_pct']:+.2f}% vs S&P each" if v.get("avg_vs_spy_pct") is not None else "no results yet")
                         for k, v in rv["rules"].items()]
                feed.post("researcher", "Recent-era practice book (rules that only worked since 2019, no money): " + "; ".join(lines) + ".",
                          kind="data", art={"big": "Recent-era practice book", "sub": "Is this market different? Live scores"})
        except Exception as e:
            print("recent book", e)
    st["deals_view"] = deals.summary()
    if now.time() >= dt.time(17, 45) and today.weekday() < 5 and not st["flags"].get(f"radarres:{today}"):
        st["flags"][f"radarres:{today}"] = True  # did options into earnings turn out cheap or expensive?
        try:
            for r in radarlog.resolve():
                feed.post("optspec", f"Earnings options check, {r['ticker']}: before earnings the options priced a move of about "
                          f"±{r['implied_move_pct']}% by {r['expiry']}. The stock really moved {r['actual_move_pct']}%"
                          + (f" (earnings day {r['earnings_jump_pct']:+.1f}%)" if r.get("earnings_jump_pct") is not None else "")
                          + f", so the options were {r['options_were']}."
                          + (f" Buying the straddle would have returned {r['straddle_return_pct']:+d}%." if r.get("straddle_return_pct") is not None else ""),
                          [r["ticker"]], kind="data", art={"big": f"Options were {r['options_were']}", "sub": f"{r['ticker']} earnings {r['earnings']}"})
            st["radar_score"] = radarlog.summary()
        except Exception as e:
            print("radar resolve", e)
    if not st["flags"].get(f"catalysts2:{today}"):  # the catalyst calendar, refreshed once a day
        st["flags"][f"catalysts2:{today}"] = True
        try:
            held = {t for t, l in st["book"]["lots"].items() if any((x or {}).get("qty", 0) > 1e-6 for x in l.values())}
            st["catalysts"] = sorted(catalysts.upcoming(list(T), live_orders=set(st.get("armed") or {}), held=held) + licenses.dated(),
                                     key=lambda x: x["date"])
        except Exception as e:
            print("catalysts", e)
    if now.time() >= dt.time(18, 15) and today.weekday() < 5 and not st["flags"].get(f"sput:{today}"):  # Sprott publishes NAV ~6pm
        st["flags"][f"sput:{today}"] = True
        try:
            snap, hist = sput.run()
            s = sput.summary(hist)
            st["sput_view"] = s
            prev = hist[-2]["premium_pct"] if len(hist) > 1 else None
            if s and s.get("premium_pct") is not None:
                crossed = prev is not None and (prev < 0) != (s["premium_pct"] < 0)
                big = s.get("change_1w_pts") is not None and abs(s["change_1w_pts"]) >= 3
                if crossed or big:
                    feed.post("macro", f"Sprott uranium trust: {s['premium_pct']:+.1f}% vs its asset value"
                              + (f" ({s['change_1w_pts']:+.1f} points this week)" if s.get("change_1w_pts") is not None else "") + ". "
                              + ("It's back ABOVE its value, so it can raise money and buy uranium again, which usually supports spot and the miners."
                                 if crossed and s["premium_pct"] >= 0 else
                                 "It slipped below its value, so it can't buy uranium for now." if crossed else
                                 "A big swing in investor demand for uranium."), ["CCJ", "UEC", "NXE", "DNN", "UUUU"], kind="data",
                              art={"big": f"Sprott trust {s['premium_pct']:+.1f}%", "sub": "Premium/discount to the uranium it holds"})
        except Exception as e:
            print("sput", e)
    if now.time() >= dt.time(7, 0) and not st["flags"].get(f"world:{today:%G-W%V}"):  # weekly: the country table
        st["flags"][f"world:{today:%G-W%V}"] = True
        try:
            wsum, changes = world.run()
            for ch in changes[:5]:
                feed.post("macro", f"World watch: {ch['country']} now has {ch['to']:.0f} reactors {ch['what']} (was {ch['from']:.0f}). "
                          "More reactors anywhere means more uranium demand later.", kind="alert",
                          art={"big": f"{ch['country']}: {ch['to']:.0f} {ch['what']}", "sub": "World Nuclear Association table"})
        except Exception as e:
            print("world watch failed", e)
    if now.time() >= dt.time(6, 30) and not st["flags"].get(f"people:{today:%G-W%V}"):  # weekly: bosses, insiders, owners, analysts
        st["flags"][f"people:{today:%G-W%V}"] = True
        try:
            pv, n = people.run(list(T))
            st["people_view"] = pv
            sq = [(t, (people.load(t) or {}).get("short_interest") or {}) for t in pv]
            sq = [(t, s) for t, s in sq if s.get("squeeze_watch")]
            if sq:
                feed.post("whale", "Short squeeze watch (stocks heavily bet against; good news can force short sellers to buy back fast): "
                          + "; ".join((f"{t} {s['pct_of_float']}% of shares sold short, " if s.get("pct_of_float") is not None else f"{t} ") + f"{s.get('days_to_cover') or '?'} days to cover"
                                      + (f" ({s['change_vs_last_month_pct']:+.0f}% vs last month)" if s.get("change_vs_last_month_pct") is not None else "")
                                      for t, s in sq) + ".", [t for t, _ in sq], kind="data",
                          art={"big": "Short squeeze watch", "sub": f"{len(sq)} heavily shorted stock{'s' if len(sq) > 1 else ''}"})
            big = [(t, v["net_insider_usd_12m"]) for t, v in pv.items() if abs(v.get("net_insider_usd_12m") or 0) >= 5_000_000]
            if big:
                feed.post("investigator", "Insider check (bosses trading their own stock, last 12 months): " + "; ".join(
                    f"{t} insiders net {'bought' if v > 0 else 'sold'} ${abs(v) / 1e6:.1f}M" for t, v in big) + ". It's in each stock file.", kind="learn")
        except Exception as e:
            print("people failed", e)
    if now.time() >= dt.time(16, 15) and not st["flags"].get(f"notecheck:{today}"):  # note checker: who reads the stock files
        st["flags"][f"notecheck:{today}"] = True
        rows = notes.report(st)
        if rows:
            NAMES = {"pm": "Portfolio Manager", "macro": "Macro Analyst", "whale": "Whale Watcher", "crowd": "Crowd Reader",
                     "level": "Level Analyst", "investigator": "News Investigator", "risk": "Risk Manager", "scout": "Scout",
                     "review": "Reviewer", "auditor": "Auditor", "strategist": "Strategist", "postmortem": "Postmortem",
                     "technical": "Chart Reader", "researcher": "Researcher"}
            lazy = [NAMES.get(r, r) for r, s, n, _ in rows if s < 0.5]
            feed.post("auditor", "Note check (does each teammate use the stock files?): " + "; ".join(
                f"{NAMES.get(r, r)} used them in {s * 100:.0f}% of {n} answers" + (f" (mostly {', '.join(top[:2])})" if top else "")
                for r, s, n, top in rows) + (f". Not reading enough: {', '.join(lazy)}." if lazy else ". Everyone is using them."), kind="learn")
    if now.time() >= dt.time(7, 0) and not st["flags"].get(f"uprice:{today}"):
        st["flags"][f"uprice:{today}"] = True
        try:
            st["uranium_price"] = uprice.run()
        except Exception as e:
            print("uranium price failed", e)
    if os.environ.get("CONGRESS_API_KEY") and (force or time.time() - st.get("congress_at", 0) >= CFG.get("congress_every_minutes", 60) * 60):
        st["congress_at"] = time.time()  # hourly, around the clock (4 requests; the free key allows 5,000 an hour)
        st["flags"][f"congress:{today}"] = True
        try:
            cs = congress.run()
            st["congress_view"] = cs
            for b in [b for b in (cs or {}).get("latest", []) if b.get("changed")][:3]:
                feed.post("macro", f"Congress: {b['title'][:120]}. Latest: {b['latest_action'][:140]} ({b['action_date']}).", kind="alert")
        except Exception as e:
            print("congress failed", e)
    if now.time() >= dt.time(7, 0) and not st["flags"].get(f"jobs:{today}"):
        st["flags"][f"jobs:{today}"] = True
        try:
            st["jobs_view"] = jobs.run()
        except Exception as e:
            print("jobs tracker failed", e)
    try:
        collector.view(st)
    except Exception as e:
        print("intel view failed", e)
    try:  # page views that don't need a price download: the long-term memory and the research log
        ev = desk_memory.events()
        mv = st.setdefault("memory_view", {})
        mv.update({"events": len(ev), "with_outcomes": sum(e.get("r20") is not None for e in ev), "watch": desk_memory.watch_all()[-60:],
                   "recent": [{k: e.get(k) for k in ("date", "ticker", "title", "type", "r0", "r5", "r20")} for e in sorted(ev, key=lambda e: e["date"])[-40:]]})
        mv.setdefault("playbooks", desk_memory.all_playbooks(list(T)))
        L = json.load(open(os.path.join(ROOT, "research", "trial_ledger.json")))
        st["research_log"] = [{"name": k, "trials": v.get("trials"), "verdict": v.get("verdict")} for k, v in L.get("strategies", {}).items()]
    except Exception as e:
        print("memory/research view failed", e)


def intel_brief(n=8):
    try:
        d = collector.digest(days=3, top=n)
        return {"top_local_items": d["top_items"], "bursts_today": d["bursts_today"], "reactors": d["reactors"]}
    except Exception as e:
        return {"error": str(e)[:100]}


# ======================================================================= owner posts (the owner asks the team to look now)
def positions_view(st, prices):
    """Every open position of every kind, in plain words, for agents answering the owner."""
    names = {"trade": "support setup", "panic": "panic-day rebound", "park": "parked idle cash", "core": "core holding"}
    out = []
    for t, lots in st["book"]["lots"].items():
        for kind, L in lots.items():
            q = L.get("qty", 0)
            if q <= 1e-6:
                continue
            avg, px = L["cost"] / q, prices.get(t) or (st.get("last_prices") or {}).get(t)
            what = (L.get("setup") or names.get(kind, kind)).replace("_", " ")
            out.append(f"{t}: {what}, ${L['cost']:.0f} at ${avg:.2f}" + (f", now ${px:.2f} ({(px / avg - 1) * 100:+.1f}%)" if px else "")
                       + (f", sells {L['exit_on']}" if L.get("exit_on") else "") + (f", opened {L['opened']}" if L.get("opened") else ""))
    return out


def clear_answered(st):
    """Research-queue items answered overnight (research/desk_facts.json) are removed so the lab doesn't redo them."""
    if st["flags"].get("answered_v1"):
        return
    st["flags"]["answered_v1"] = True
    q = st.get("research_queue", [])
    st["research_queue"] = [x for x in q if not re.search(r"berryman|10b5-1|pjm|capacity.auction", str(x.get("q", "")), re.I)]
    if len(q) != len(st["research_queue"]):
        feed.post("researcher", f"Cleared {len(q) - len(st['research_queue'])} research requests that were answered overnight: TLN's Nov 17 "
                  "insider sale was a pre-planned 10b5-1 sale (no signal), and the PJM 2029/30 auction is set to close Dec 15 with no "
                  "ruling on the delay request found. Details are in the checked-facts list every agent now reads.", ["TLN"], kind="learn")


def tidy_history(st):
    """One-time cleanup (owner, 2026-11-25: 'clear up any duplicated convos'): the Questioner loop (flag-cleanup bug) repeated the
    same questions all night, and 84 messages argued about a TLN order that had expired at the close on Nov 23. Those messages
    were being fed back to the agents as 'what teammates said'. Removes them, reworded repeat questions, same-story news from
    several outlets, and exact duplicate posts. Runs once (flag tidy_v1)."""
    if st["flags"].get("tidy_v1"):
        return None
    st["flags"]["tidy_v1"] = True
    ghost = lambda txt, t: "355.66" in str(txt) and str(t) >= "2026-11-23 16:00"
    n = {}
    before = len(st.get("feed", []))
    seen, out = set(), []
    for p in st.get("feed", []):
        key = json.dumps({k: p.get(k) for k in ("who", "title", "text")}, sort_keys=True, default=str)
        if key in seen or ghost(f"{p.get('title')} {p.get('text')}", p.get("t", "")):
            continue
        seen.add(key); out.append(p)
    st["feed"] = out; n["posts"] = before - len(out)
    m0 = sum(len(c.get("msgs", [])) for c in st.get("chats", []))
    chats = []
    for c in st.get("chats", []):
        day = (c.get("start") or "")[:10]
        c["msgs"] = [m for m in c.get("msgs", []) if not ghost(m.get("text"), f"{day} {m.get('t', '')}")]
        if c["msgs"] and not (c.get("title", "").startswith("The Questioner") and len(c["msgs"]) <= 1):
            chats.append(c)
    n["threads"] = len(st.get("chats", [])) - len(chats)
    st["chats"] = chats
    n["messages"] = m0 - sum(len(c["msgs"]) for c in chats)
    qs, keep = st.get("questions", []), []
    for q in qs:
        w = _ev_words(q.get("question"))
        if ghost(q.get("question"), q.get("t", "")) or (w and any(len(w & _ev_words(k["question"])) / max(1, len(w | _ev_words(k["question"]))) >= 0.5 for k in keep)):
            continue
        keep.append(q)
    n["questions"] = len(qs) - len(keep); st["questions"] = keep
    nf, keepn = st.get("news_feed", []), []
    for f in nf:
        w = _ev_words(f.get("title"))
        if w and any(k.get("ticker") == f.get("ticker") and len(w & _ev_words(k.get("title"))) / max(1, len(w | _ev_words(k.get("title")))) >= 0.6 for k in keepn):
            continue
        keepn.append(f)
    n["news"] = len(nf) - len(keepn); st["news_feed"] = keepn
    feed.post("officer", f"Cleanup: removed {n['posts']} repeated posts, {n['messages']} chat messages ({n['threads']} empty threads), "
              f"{n['questions']} repeated questions and {n['news']} same-story news items. Most were the Questioner's loop about a TLN "
              "order that had already expired; the agents no longer read them back as 'what teammates said'.", [], kind="data")
    return n


def judgment_tick(st, desk, prices, today, now, brk_state):
    """15:00-15:30 ET: the PM reads every rule strategy's note and sets today's stance before the rules trade (judgment.py)."""
    if not (dt.time(15, 0) <= market.cclock(now) <= dt.time(15, 30)):
        return
    if ((st.get("judgment") or {}).get("stance") or {}).get("date") == str(today):
        return
    pc = lambda t: _prev_close_px(st, t)
    day = {t: round((prices[t] / pc(t) - 1) * 100, 2) for t in list(T) + ["SPY", "NVDA"] if prices.get(t) and pc(t)}
    ctx = {"date": str(today), "moves_today_pct": day, "spy_above_200d": (st.get("park_trend") or {}).get("above"),
           "account": {"day_pct": brk_state.get("day_pct"), "week_pct": brk_state.get("week_pct"), "equity": brk_state.get("equity")},
           "open_positions": positions_view(st, prices), "recent_headlines": [f"{f['ticker']}: {f['title']}" for f in st["news_feed"]][-15:],
           "nowcast": st.get("nowcast"), "coming_up": [f"{c['date']}: {c['what']}" for c in (st.get("catalysts") or [])[:6]],
           "red_day_record": day_book_summary(st).get("line")}
    S = judgment.daily(st, desk, today, ctx)
    if not S:
        return
    moves = [f"{judgment.NOTES[k]['name']} x{v['mult']}: {v['reason']}" for k, v in S["setups"].items() if v["mult"] != 1]
    moves += [f"{t} x{v['mult']}: {v['reason']}" for t, v in S["tickers"].items() if v["mult"] != 1]
    feed.post("pm", "Today's stance on our rule strategies: " + (S.get("summary") or "")
              + (" Changes from the plain rules: " + " | ".join(moves) if moves else " All strategies at normal size."), [], kind="decision",
              art={"big": "Daily stance", "sub": f"{len(moves)} change(s) from the plain rules"})


def _prev_close_px(st, t):
    cache = st.get("prev_close") or {}
    if cache.get("_date") != str(market.now_et().date()):
        cache = st["prev_close"] = {"_date": str(market.now_et().date())}
    if cache.get(t):
        return cache[t]
    try:
        import yfshim as yf
        h = yf.Ticker(t).history(period="5d")["Close"].dropna()
        h = h[[d < market.now_et().date() for d in h.index.date]]
        v = float(h.iloc[-1]) if len(h) else None
        st.setdefault("prev_close", {})[t] = v
        return v
    except Exception:
        return None


def handle_owner_posts(st, desk, ex, data, prices, today, brk_state):
    st["boss_notes"] = [n for n in st.get("boss_notes", []) if n.get("owner_words")]  # notes must quote the owner
    cfg = CFG.get("owner_posts", {})
    if not cfg.get("enabled"):
        return
    try:
        msgs = inbox.poll()
    except Exception as e:
        print("inbox poll failed", e); return
    msgs = list(msgs) + _owner_replays(st)
    seen = st.setdefault("inbox_seen", [])
    tries = st.setdefault("owner_tries", {})  # posts that hit an error: {"n", "t", "err"}; they stay open until answered
    done_today = sum(1 for x in st.get("owner_posts", []) if x["date"] == str(today))

    def close(m):
        seen.append(m["id"]); del seen[:-300]
        tries.pop(m["id"], None)
        if m.get("replay"):  # a replay runs once, ever (the seen list above only keeps the last 300 posts)
            st.setdefault("owner_replayed", []).append(m["id"]); del st["owner_replayed"][:-200]

    for m in sorted(msgs, key=lambda x: str(x["time"])):
        if m["id"] in seen:
            continue
        tr = tries.get(m["id"]) or {}
        if tr.get("n") and time.time() - tr.get("t", 0) < OWNER_RETRY_S:
            continue  # a post that failed waits a little before its next try
        first = not tr.get("n")
        if first:
            if done_today >= cfg.get("max_per_day", 8) and not unleashed() and not m.get("replay"):
                close(m)
                feed.post("chief", f"Got your post, but that's {done_today} today, the daily cap. We'll pick it up tomorrow if it still matters.")
                continue
            done_today += 1
            st.setdefault("owner_posts", []).append({"date": str(today), "id": m["id"], "text": m["text"]})
            del st["owner_posts"][:-100]
            if m.get("note"):
                feed.post("chief", str(m["note"])[:600], [], kind="owner")
        try:
            owner_scan(st, desk, ex, data, prices, today, brk_state, m["text"], again=not first)
        except Exception as e:
            # Dec 4 2:38 AM: Faudel's "Send everything" post hit an error, was already marked read, and nobody ever
            # answered it. A post is only done once the team answered: a failed one is tried again (3 times), he is told at
            # once, and a post that keeps failing is logged for the Improver and he is told that too.
            n = tr.get("n", 0) + 1
            err = f"{type(e).__name__}: {secrets_guard.scrub(str(e))[:140]}"
            tries[m["id"]] = {"n": n, "t": time.time(), "err": err}
            print("owner post failed", n, err)
            try:
                failures.log("owner_unanswered", "an answer to Faudel's post", m["text"][:200], err,
                             key=f"owner_unanswered|{m['id']}|{n}", day=today)
            except Exception as e2:
                print("owner post failure log", type(e2).__name__)
            if n >= OWNER_TRIES:
                close(m)
                try:
                    events.improver_request("fix: Faudel's post got no answer", f"{err}; his post: {m['text'][:160]}",
                                            f"owner_unanswered|{m['id']}", today=today)
                except Exception as e2:
                    print("owner post improver request", type(e2).__name__)
                notify("Couldn't answer your post", f"The team hit an error {n} times in a row ({err[:120]}). It's logged for the "
                       "Improver's next run (7:07 PM); post it again after that.", tags="warning", who="chief", direct=True)
            elif n == 1:
                feed.post("chief", f"Your post hit an error on our side before the team could answer ({type(e).__name__}). "
                          "Nothing is lost: we try again in a couple of minutes.", [], kind="owner")
            continue
        close(m)


OWNER_TRIES, OWNER_RETRY_S = 3, 120


def _owner_replays(st=None, path=None, today=None):
    """Posts of Faudel's that never got an answer and that he asked to run again (research/owner_replay.json, written by a
    chat session): each runs once, like a post of his, with a line saying why it is being run again. An entry older than a
    week ("added") is ignored, and so is one that already ran."""
    try:
        d = json.load(open(path or os.path.join(ROOT, "research", "owner_replay.json")))
    except Exception:
        return []
    ran = set((st or {}).get("owner_replayed") or [])
    cut = str((today or dt.date.today()) - dt.timedelta(days=7))
    out = []
    for x in d.get("items") or []:
        if not (isinstance(x, dict) and x.get("id") and x.get("text")) or str(x.get("added") or "") < cut:
            continue
        if "replay:" + str(x["id"]) not in ran:
            out.append({"id": "replay:" + str(x["id"]), "time": str(x.get("time") or ""), "text": str(x["text"]),
                        "note": x.get("note"), "replay": True})
    return out


def _owner_waiting(st, poll=None):
    """True when a post of Faudel's (or one he asked to run again) is waiting for the team: the next cycle runs at once.
    A post that just failed waits OWNER_RETRY_S before its next try, so it doesn't force a cycle every minute."""
    seen, tries = st.get("inbox_seen", []), st.get("owner_tries", {})

    def ready(m):
        tr = tries.get(m["id"]) or {}
        return m["id"] not in seen and not (tr.get("n") and time.time() - tr.get("t", 0) < OWNER_RETRY_S)
    return any(ready(m) for m in _owner_replays(st)) or any(ready(m) for m in (poll or inbox.poll)("2h"))


OWNER_READ = ("Faudel types fast on his phone: read his words for what he most likely means (for example 'data bases' usually "
              "means data centers and 'up lift' a big increase) and, if it matters, say in a few words which reading you used.")
_UNCARDED = re.compile(r"\b(retail sales|ism|pmi|housing starts|durable goods|consumer (?:sentiment|confidence)|opec|ecb|bank of japan|boj|"
                       r"elections?|tariffs?|government shutdown|debt ceiling|trade deficit|industrial production|beige book|"
                       r"jackson hole|uranium (?:auction|tender)|sprott|spot price report)\b", re.I)  # events with no card type yet
_WANTS_SCAN = re.compile(r"\b(levels?|setups?|support|scan|rescan|buy|buys|buying|entry|entries|dips?)\b", re.I)


def _say_long(who, text, to="team", limit=880, outcome=False):
    """A thread message is cut at 900 characters: longer texts (an event card) go out in parts, split between lines."""
    part = ""
    for ln in str(text).split("\n"):
        if part and len(part) + 1 + len(ln) > limit:
            feed.say(who, part, to=to, outcome=outcome)
            part = ln
        else:
            part = f"{part}\n{ln}" if part else ln
    if part:
        feed.say(who, part[:limit], to=to, outcome=outcome)


def _done_text(done):
    """What the team did: one line when short, a list when long, so the end is never cut off (Dec 5: 11 reminders and 2
    tests didn't fit the line)."""
    one = "Done: " + "; ".join(done) + "."
    if len(one) <= 700:
        return one
    return "Done:\n" + "\n".join("- " + str(d).replace(": ", ":\n  ", 1).replace(" | ", "\n  ") if " | " in str(d) else "- " + str(d)
                                 for d in done)


def owner_scan(st, desk, ex, data, prices, today, brk_state, text, again=False):
    """The owner's post. A post about buys or setups makes the team rescan for support setups; any other question (news, a
    sector, an idea a friend told him) goes straight to the team. Specialists each add ONE new point or stay quiet, then the
    PM answers his actual question with both sides, checking current facts on the web when our files don't cover it."""
    import re
    words = set(re.findall(r"[A-Z]{2,5}", text.upper()))
    extra = sorted(w for w in words if w in shadow.GROUP and w not in T)[:3]
    if not again:  # (a second try after an error: his post is already on the page)
        feed.post("owner", text, [t for t in T if t in words] + extra, kind="owner")
    dump = "intel collector" in text.lower()
    week = None
    wants_scan = bool(_WANTS_SCAN.search(text))
    with feed.thread(f"You asked: {text[:70]}", list(T) + extra, kind="owner"):
        feed.say("owner", text, to="team")
        if dump:
            d = week = collector.digest(days=7, top=40, summaries=True)
            feed.say("chief", f"The boss asked us to read the collector's week: {d['stories']} separate stories in 7 days from "
                     f"{len(d['stories_by_place'])} places. Each of us gets the {len(d['top_items'])} it scored highest, with the start of "
                     "each story, plus the count by place and the reactor report. Read it from your seat. Anything with a date still "
                     "ahead becomes a dated reminder, and anything worth testing goes to the Research Lab.", to="team")
        before = set(st["candidates"])
        is_open = market.market_open()
        info, lines = {}, []
        if wants_scan:
            feed.say("chief", f"Heard you, boss. Everyone stop and read this. Re-scanning all {len(T)} stocks for a support setup right now."
                     + (f" I'll also check {', '.join(extra)} for you, for information only, since they're not in our trio." if extra else ""), to="owner")
            st.setdefault("last_scan", {}).clear()
            refresh_candidates(st, desk, data, prices, today, brk_state, force=True)
            if is_open:
                arm(st, ex, prices, today, brk_state)
        else:
            feed.say("chief", "Heard you, boss. Everyone stop and read this. The team is looking into it now.", to="owner")
        found = {t: st["candidates"][t] for t in T if t in st["candidates"]}
        why = {t: (st.get("setup_status") or {}).get(t) for t in T if t not in found}
        if wants_scan:
            if extra:
                try:
                    hx = market.fetch_hourly(extra)
                    for t in extra:
                        s_ = patient.setup_now(hx.get(t))
                        info[t] = s_ or {"none": patient.why_no_setup(hx.get(t))}
                except Exception as e:
                    info = {"error": str(e)[:100]}
            lines = [f"{t}: buy zone ${c['entry']} (support ${c['zone']}), stop ${c['stop']}, target ${c['target']}" for t, c in found.items()]
            lines += [f"{t}: nothing yet, {w}" for t, w in why.items() if w]
            lines += [f"{t} (info only): " + (f"support setup at ${v['entry']}" if "entry" in v else v.get("none", "?")) for t, v in info.items() if isinstance(v, dict)]
            feed.say("level", "Scan results:\n" + "\n".join(lines), to="owner")
            new = set(found) - before
            if new and is_open:
                feed.say("exec", "Placed: " + ", ".join(f"{t} buy at ${st['armed'][t]['entry']}" for t in new if t in st["armed"]), to="owner", outcome=True)
            elif new:
                feed.say("exec", "The market is closed, so these buys go in at the next open: " + ", ".join(new), to="owner", outcome=True)
        ans, done = None, []
        concrete = []  # every answer ends in an order, a card, a queued test or a graded expectation (Faudel, Dec 2)
        said_by = {}  # each teammate's point and the claims of his it builds on (the fact-check house rule)
        ev_kinds, ev_cards = events.kinds_in(text)[:3], {}
        # house rule (Faudel, Dec 2): every claim he makes is checked against official sources before anyone answers
        try:
            cal_events = events.read_calendar().get("events") or []
        except Exception:
            cal_events = []
        try:  # (the "Send everything" button's text is the page's own wording: it holds no claim of his for the Questioner to check)
            claims = factcheck.check(text, today, cal_events, ev_kinds, data, prices, is_open, desk if desk.available and not dump else None,
                                     {"EVENT_CALENDAR": events.calendar_view(today, 10)},
                                     web_search=int((CFG.get("owner_posts") or {}).get("web_searches", 0) or 0) or 2)
        except Exception as e:
            print("fact check failed", type(e).__name__, str(e)[:160])
            claims = []
        if factcheck.thread_text(claims):
            _say_long("questioner", factcheck.thread_text(claims), "owner")
        for k in ev_kinds:  # a known event is a research question: its card, from the official calendar, before anyone talks
            try:
                c, msg = events.card_for(k, today, held_groups=held_groups(st))
            except Exception as e:
                c, msg = None, f"the card couldn't be built ({type(e).__name__}: {secrets_guard.scrub(str(e))[:80]})"
            if c:
                ev_cards[k] = {"event": c["event"], "when": c["when"], "expected": c.get("expected"), "verdict": c["verdict"],
                               "registered_odds": c["expectation"]}
                _say_long("events", "From the official calendar: " + events.card_text(c), "owner")
                done.append(f"posted the {c['event'][:60]} card ({c['when'].replace('T', ' ')}{' ET' if 'T' in c['when'] else ''})"); concrete.append("card")
            else:
                ev_cards[k] = {"no_card": msg}
                events.ask(k, text, today)
                feed.say("events", f"{k}: {msg}. Logged; the 8:15 PM run answers it with a card.", to="owner")
                done.append(f"queued the {k} card for the 8:15 PM run"); concrete.append("card queued")
        other = _UNCARDED.findall(text)
        if other and not ev_kinds:  # an event we have no card type for: that's a miss (Faudel, Dec 2)
            what = ", ".join(sorted({o.lower() for o in other}))[:80]
            failures.log("no_card", f"a card or test for what Faudel asked about ({what})", text[:200], "no card type for this event yet",
                         key=f"no_card|{what}|{today}", day=today)
            events.improver_request(f"build a card for {what}", f"Faudel asked: {text[:160]}", what, today=today)
            feed.say("events", f"We have no card for {what} yet. That's a miss: logged, and the Improver builds the card at its next "
                     "run (7:07 PM) from official sources; the 8:15 PM run posts it.", to="owner")
            done.append(f"logged a miss (no card for {what}) and queued the card with the Improver"); concrete.append("miss logged")
        if desk.available:
            ctx = {"boss_post": text, "setups_found": found, "why_no_setup": why, "info_only": info, "market_open": is_open,
                   "nowcast": st.get("nowcast"), "prices": {t: prices.get(t) for t in T}, "open_trades": {t: account.lot(st["book"], t, "trade")
                   for t in T if account.lot(st["book"], t, "trade")["qty"] > 1e-6}, "resting_buys": st["armed"],
                   "ALL_POSITIONS_NOW": positions_view(st, prices),
                   "orders_today": [f"{o['time'][11:]} {o['side']} {o['symbol']} ({o.get('note', '')[:50]})" for o in st["orders_log"]
                                    if o["time"].startswith(str(today))],
                   "account": {"equity": round(account.equity(st["book"], prices), 2), "start": CFG["capital_cap"],
                               "cash": round(st["book"]["cash"], 2), "week_pct": brk_state.get("week_pct"), "day_pct": brk_state.get("day_pct")},
                   "strategy_notes": judgment.notes_for_agents(st), "todays_stance": (st.get("judgment") or {}).get("stance"),
                   "IMPORTANT": "Support setups (Patient Levels) are only one of our strategies. Rule trades (panic-day rebound, "
                                "sharp-drop rebound and its second buy, comeback, AI power day, fear fading, Thanksgiving run-up, "
                                "parking) run on their own schedule. Answer from ALL_POSITIONS_NOW and orders_today, never say "
                                "'no trades' if orders_today has buys.",
                   "recent_headlines": [f["title"] for f in st["news_feed"]][-10:], "research_notebook": research_lab.highlights(st)}
            ctx["local_intel"] = week if dump else intel_brief()
            ctx["today"] = str(today)
            try:
                ctx["EVENT_CALENDAR"] = events.calendar_view(today, 10)
            except Exception as e:
                ctx["EVENT_CALENDAR"] = {"note": f"unreadable ({type(e).__name__})"}
            ctx["EVENT_CARDS_FOR_THIS_POST"] = ev_cards
            ctx.update(factcheck.team_rules(claims))
            ctx["EVENT_RULES"] = ("Event dates and times come ONLY from EVENT_CALENDAR (official sources: BEA, BLS dates via the St. Louis "
                                  "Fed, the Fed, EIA, Treasury, the companies). If the boss names an event on a day EVENT_CALENDAR doesn't "
                                  "show, say plainly that it isn't scheduled then and give the real date and time; never agree to a date "
                                  "you can't see there. A card's verdict (trade, hedge, nothing) comes from a test; quote its numbers.")
            # everyone hears the boss, but each specialist adds ONE new point from its own seat or stays quiet (Nov 29: five near-identical answers)
            said, said_by = [], {}
            for role, seat in (("macro", "the market and sector mood"), ("whale", "options, short volume and insider moves"),
                               ("crowd", "what retail traders and analysts are saying"), ("risk", "what could go wrong with what the boss wants")):
                try:
                    out = desk.ask(role, "fast", f"The OWNER (your boss) just posted to the team. Your seat: {seat}. {OWNER_READ} "
                                   "Add ONE point from your seat that helps answer HIS question and that no teammate has made yet "
                                   "(see already_said): a fact, a number or a date, in 1-2 plain sentences. Don't restate the basket "
                                   "rule or anything in already_said. If you have nothing new from your seat, return {\"quiet\": true} "
                                   "and nothing else. Loyal but honest: if what he wants would break the rules (buys only at support "
                                   "with a stop), say so and offer the closest thing that doesn't. Follow FACT_RULE: never build on a "
                                   "claim of his that FACT_CHECK doesn't mark right. "
                                   + ("THE WEEK HE MEANS IS IN local_intel: top_items are the stories the collector scored highest "
                                      "(title, outlet, date, place and the start of the text), stories_by_place counts all of the week's "
                                      "stories, reactors is the fleet report. Read them from your seat and take your point from them. "
                                      if dump else "") +
                                   '{"say":"","to":"You","builds_on":[]}',
                                   {**ctx, "already_said": said}, max_tokens=260)
                    if isinstance(out, dict) and out.get("say") and out.get("quiet") is not True:
                        said.append(f"{role}: {str(out['say'])[:300]}")
                        said_by[role] = {"text": str(out["say"])[:300], "builds_on": out.get("builds_on")}
                except Exception as e:
                    feed.say("system", f"{role} couldn't answer: {e}"[:150]); break
            try:  # (the whole week's reading gets the stronger model: one call, a few cents, on a button he rarely presses)
                ans = desk.ask("pm", "smart" if dump else "fast",
                               f"Portfolio Manager. The OWNER (your boss) posted; teammates added their points (already_said). {OWNER_READ} "
                               "Answer HIS question first, directly, in plain English. If it's an idea or a view (a sector, a stock, a "
                               "story a friend told him), give both sides with numbers and dates: what supports it, what argues "
                               "against it, and what would make the desk act. Our data first (OUR_DATA, our feeds, the calendar and cards); "
                               "if a fact you need isn't there, name it in need_web (it is looked up on the web next, then you answer, "
                               "naming the sources in a few words), and put a question that needs real research in \"research\" for "
                               "the Hunter; never answer 'no evidence' only because our files are silent. "
                               + ("THIS POST HANDS YOU THE COLLECTOR'S WEEK (local_intel: the stories it scored highest, with the start of "
                                  "each, the count of all stories by place, the reactor report). Say in plain words the three to six "
                                  "things in it that matter for our stocks and why, in at most 1,400 characters, and say so when the "
                                  "week holds nothing that changes anything; open with how many of the week's stories you read. "
                                  "Every item with a date still ahead (after today) becomes a remind action, up to 12, but only with a "
                                  "date you can see in local_intel or EVENT_CALENDAR; every claim worth testing becomes a test action, "
                                  "up to 5. " if dump else "")
                               + "Follow EVENT_RULES and FACT_RULE: if FACT_CHECK has a "
                               "wrong claim, your first sentence tells him straight, with the right fact and its source, and "
                               "\"corrected\" lists its number; never answer as if a claim marked wrong or unverified were true. "
                               "Then turn his post into "
                               "CONCRETE actions: an order, a card, a queued test, a graded expectation or a dated reminder. Never 'watch' or "
                               "'keep an eye on': those aren't actions. Allowed: cancel_buy (drop a resting buy), exit (sell an open trade), "
                               "remind (something with a DATE still ahead: date YYYY-MM-DD, the ticker if it has one, and in text what "
                               "happens that day and why it matters to us; it comes back to the team and to the boss on that date; with no "
                               "date it isn't a reminder), card "
                               "(build or update the card for an event kind on EVENT_CALENDAR; kind is one of " + ", ".join(sorted(events.IMPORTANT | {"claims", "opex", "auction_bill", "eia_oil"}))
                               + "), test (queue a test for the research team, who have web access and 2016-2026 data: say what is tested, "
                               "on which data, and what result would change what we do), expect (register a graded probability that "
                               "the uranium miners close up on a date: date YYYY-MM-DD and p between 0 and 1; code grades it that "
                               "evening), no_card (he asked about an event or a question we have no card or test for: name it in text; "
                               "it's logged as a miss and the Improver builds it at its next run), remember (ONLY when the boss literally gave "
                               "an instruction in this post: his exact words in owner_words). Rule trades (panic, sharp-drop, comeback, "
                               "Thanksgiving, parking...) run on their own; you can't place new trades from here. End with exactly what "
                               "you did. "
                               '{"say":"","to":"You","post":"one-line headline of what the team found","corrected":[],"builds_on":[],'
                               '"actions":[{"type":"cancel_buy|exit|card|test|expect|no_card|remember|remind","ticker":"","kind":"","date":"",'
                               '"p":0.5,"text":"","owner_words":""}]}',
                               {**ctx, "already_said": said}, web_search=int((CFG.get("owner_posts") or {}).get("web_searches", 0) or 0),
                               max_tokens=3000 if dump else 900, to="owner", focus=text)
            except Exception as e:
                print("owner answer failed", e)
                if not MOCK:  # no answer is not an answer: handle_owner_posts tries the post again and tells him if it keeps failing
                    raise RuntimeError(f"the PM's answer failed ({type(e).__name__}: {secrets_guard.scrub(str(e))[:120]})") from e
            reminders = []
            for a in (ans or {}).get("actions") or []:
                if not isinstance(a, dict):
                    continue
                typ, t, txt = str(a.get("type", "")).lower(), str(a.get("ticker") or "").upper(), str(a.get("text") or "")[:300]
                if typ == "cancel_buy" and t in st["candidates"]:
                    st["candidates"].pop(t); ex_cancel(st, t, "owner/team answer"); done.append(f"canceled the buy on {t}"); concrete.append("order")
                elif typ == "exit" and t in T and account.lot(st["book"], t, "trade")["qty"] > 1e-6:
                    if is_open:
                        ex.exit_trade(t, prices[t], "owner's call: " + txt[:100]); done.append(f"sold {t}"); concrete.append("order")
                    else:
                        account.lot(st["book"], t, "trade")["exit_next_open"] = "owner's call: " + txt[:100]; done.append(f"{t} will be sold at the open"); concrete.append("order")
                elif typ == "card" and str(a.get("kind") or "").lower() in events.IMPORTANT | {"claims", "opex", "auction_bill", "eia_oil"}:
                    k = str(a["kind"]).lower()
                    if k in ev_cards and "no_card" not in ev_cards[k]:
                        continue  # already posted above
                    try:
                        c, msg = events.card_for(k, today, held_groups=held_groups(st))
                    except Exception as e:
                        c, msg = None, f"failed ({type(e).__name__})"
                    if c:
                        _say_long("events", "From the official calendar: " + events.card_text(c), "owner")
                        done.append(f"posted the {c['event'][:60]} card"); concrete.append("card")
                    else:
                        events.ask(k, text, today); done.append(f"queued the {k} card for the 8:15 PM run ({msg})"); concrete.append("card queued")
                elif typ == "expect":
                    rid = events.register_claim(txt or text[:120], a.get("date"), a.get("p"), "pm", today=today)
                    if rid:
                        done.append(f"registered the call: uranium miners up on {a.get('date')} at {round(100 * float(a.get('p')))}% "
                                    "(graded by code that evening)"); concrete.append("expectation")
                elif typ == "no_card" and txt:
                    failures.log("no_card", "a card or test for what Faudel asked about", txt[:200], "the team had none",
                                 key=f"no_card|{txt[:60]}|{today}", day=today)
                    events.improver_request(f"build a card or test: {txt[:120]}", f"Faudel asked: {text[:160]}", txt[:60], today=today)
                    done.append(f"logged a miss (no card or test for {txt[:80]}); the Improver builds it at its next run"); concrete.append("miss logged")
                elif typ == "remind" and txt:  # a dated reminder (desk memory's watch list): it comes back on its date
                    try:
                        d_ = dt.date.fromisoformat(str(a.get("date"))[:10])
                    except ValueError:
                        d_ = None
                    if d_ and d_ >= today and len(reminders) < 12:
                        desk_memory.watch_add([{"date": str(d_), "ticker": t if t in set(T) | set(shadow.GROUP) else "", "what": txt[:200]}],
                                              "pm", owner=True)
                        reminders.append(f"{d_:%b} {d_.day}: {txt[:110]}")
                elif typ in ("research", "test") and txt:
                    # "from": "owner" + his words: the scheduled research chats answer these first, as a desk fact with
                    # "answers_question" = his words, and announce_answers() tells him when it lands
                    if any(q_.get("asked") == text[:300] and desk_memory._same(str(q_.get("q")), txt, 0.5) for q_ in st.get("research_queue", [])):
                        done.append(f"already in the research queue: {txt[:120]}"); concrete.append("test queued")
                        continue  # (the same post run again: the same test isn't queued twice)
                    st.setdefault("research_queue", []).append({"q": txt, "date": str(today), "from": "owner", "asked": text[:300]})
                    done.append(f"queued a test with the research team: {txt[:120]}"); concrete.append("test queued")
                elif typ == "remember" and txt:
                    said_w = str(a.get("owner_words") or "")
                    norm = lambda x: re.sub(r"[^a-z0-9 ]", "", x.lower()).split()
                    if len(norm(said_w)) >= 3 and " ".join(norm(said_w)) in " ".join(norm(text)):  # must be his own words, quoted
                        st.setdefault("boss_notes", []).append({"note": txt, "owner_words": said_w, "date": str(today)}); del st["boss_notes"][:-20]
                        done.append(f"the team will keep your instruction (\"{said_w[:80]}\") in mind for a week")
                    else:
                        print("refused a 'remember' that was not the owner's own words:", txt[:120])
            if reminders:
                done.append(f"saved {len(reminders)} dated reminder{'s' if len(reminders) != 1 else ''}: " + " | ".join(reminders))
                concrete.append("reminder")
        try:  # the house rule, enforced: a wrong claim is corrected first; a teammate who went along is a miss (factcheck.py)
            fixed, fc_misses = factcheck.enforce(claims, ans if desk.available else None, said_by)
            if fixed:
                ans = dict(ans or {}, say=fixed)
            factcheck.log(text, claims, fc_misses, today)
            if fc_misses:
                feed.say("questioner", "Logged as misses (going along with a claim nobody had checked): "
                         + "; ".join(f"{feed.PEOPLE.get(m['who'], (m['who'],))[0]} {m['what']}" for m in fc_misses) + ".", to="owner")
        except Exception as e:
            print("fact check enforce", type(e).__name__, str(e)[:160])
        if wants_scan and (found or info or lines):
            concrete.append("rescan")
        if not concrete:  # a vague answer is a miss: logged, and the question becomes a queued test (Faudel, Dec 2)
            failures.log("vague_answer", "an order, a card, a queued test or a graded expectation", text[:200],
                         "the team's answer ended without a concrete action", key=f"vague|{text[:60]}|{today}", day=today)
            st.setdefault("research_queue", []).append({"q": f"Answer with a test or a card: {text[:240]}", "date": str(today),
                                                         "from": "owner", "asked": text[:300]})
            events.improver_request("answer with a card or test", f"Faudel asked: {text[:160]}", text[:60], today=today)
            done.append("the answer had no order, card, test or graded call, so that's logged as a miss and your question is queued as a test")
        if done:
            _say_long("exec", _done_text(done), "owner", outcome=True)
        headline = (ans or {}).get("post") or (f"Found {len(found)} setup{'s' if len(found) != 1 else ''}" if found else "The team looked into it")
        # his answer gets the room it needs: the whole text and the whole list of what was done (Dec 5: cut mid-sentence)
        feed.post("pm", ((ans or {}).get("say") or "\n".join(lines) or "The team couldn't answer right now (the AI agents are off).")
                  + (("\n\n" + _done_text(done)) if done else ""),
                  list(found) or T, kind="answer", art={"big": headline[:60], "sub": "The team's answer to your post"}, limit=4000)
    notify("Team answered your post", headline, tags="speech_balloon", who="pm", direct=True)


def radar_daily(st, desk, data, today, now):
    """The news net that grows itself (radar.py). Every weekday evening after the close, plus once right away as a look back
    over the last 20 sessions: big moves our news didn't explain are looked up on the web, the radar learns new searches,
    old ones are kept or retired by their record, and every material news call is scored."""
    rc = CFG.get("radar") or {}
    if not rc.get("enabled") or "SPY" not in data:
        return
    first = not (st.get("news_radar") or {}).get("backfilled")
    if not first and (now.weekday() >= 5 or now.time() < dt.time(16, 20) or st["flags"].get(f"radar:{today}")):
        return
    st["flags"][f"radar:{today}"] = True
    cap = ledger.allowance(CFG, st, "radar", rc.get("max_investigations_per_day", 3), (rc.get("live") or {}).get("max_per_day_big", 10), today=today)
    lines, backfill = radar.daily(st, desk, data, today, list(T), {**rc, "_topics": (CFG.get("news_sources") or {}).get("topics", {}),
                                                                    "_cap_today": cap},
                                  sessions_after=sessions_after, research_queue=st.setdefault("research_queue", []))
    rec = ((st.get("news_radar") or {}).get("record") or {}).get("summary")
    n = sum(1 for l in lines if "S&P on" in l)
    if lines or backfill:
        head = "Radar, looking back over the last 20 sessions" if backfill else "Radar tonight"
        body = "\n".join(f"- {l}" for l in lines) if lines else "Every big move had news behind it that we'd caught."
        feed.post("radar", f"{head}: big moves our news didn't explain, what caused them, and the searches I added so we catch "
                  f"that kind of story next time.\n\n{body}" + (f"\n\nHow well the team reads news: {rec}." if rec else ""),
                  list(T), kind="learn", art={"big": f"Radar: {n} blind spot{'s' if n != 1 else ''}", "sub": "What our news missed, and what we watch now"})
    if now.weekday() == 4 and not backfill:  # Friday: the week in one line, and how fast the news reached us
        sm = radar.summary(st)["searches_learned"]
        sp = radar.latency(st, 7)
        speed = ""
        if sp:
            srcs = ", ".join(f"{k} {v['median_min']} min" for k, v in list(sp["by_source"].items())[:4])
            slow = sp["slowest"][0] if sp["slowest"] else None
            speed = (f" Speed: {sp['n']} important stories reached the team a median {sp['median_min']} minutes after they came out "
                     f"({srcs})." + (f" Slowest: {slow['ticker']} \"{slow['title'][:70]}\" via {slow['source'][:30]}, {slow['lag_min'] // 60} h."
                                     if slow and slow["lag_min"] >= 120 else ""))
        feed.post("radar", f"Radar this week: learned searches {sm['trial']} on trial, {sm['kept']} kept, {sm.get('bench', 0) + sm.get('retired', 0)} on the bench (still running on paper)."
                  + (f" The team's news reading: {rec}." if rec else "") + speed, list(T), kind="learn")


def radar_sweep(st, desk, today, now):
    """When switched on (config radar.web_sweep): a web search for anything big the feeds missed. hours: "market" (9:30-16:00),
    "extended" (4:00-20:00 on trading days) or "always"; every_minutes sets the speed. Priced in the source table first."""
    ws = (CFG.get("radar") or {}).get("web_sweep") or {}
    if not ws.get("enabled") or not desk.available:
        return
    hours = ws.get("hours", "market")
    trading = now.weekday() < 5 and not market.is_holiday(today)
    if (hours == "market" and not market.market_open()) or (hours == "extended" and not (trading and dt.time(4, 0) <= now.time() <= dt.time(20, 0))):
        return
    if time.time() - st.get("radar_sweep_at", 0) < ws.get("every_minutes", 60) * 60:
        return
    st["radar_sweep_at"] = time.time()
    n = radar.sweep(st, desk, now, list(T), [f["title"] for f in st.get("news_feed", [])], ws.get("searches", 3))
    print("radar sweep found", n)


def _ext_prices(tickers):
    """Latest pre-market or after-hours price per ticker (Yahoo 5-minute bars with extended hours), today only."""
    import yfshim as yf
    raw = yf.download(sorted(set(tickers)), period="1d", interval="5m", prepost=True, progress=False, auto_adjust=True)
    out = {}
    if raw is None or raw.empty:
        return out
    today = market.now_et().date()
    for t in set(tickers):
        try:
            c = raw["Close"][t].dropna() if len(set(tickers)) > 1 else raw["Close"].dropna()
        except Exception:
            continue
        if len(c) and c.index[-1].tz_convert("America/New_York").date() == today:
            out[t] = float(c.iloc[-1])
    return out


def _overnight_prices(tickers):
    """Overnight (8 PM-4 AM ET, Blue Ocean ATS) prices from Alpaca's free overnight feed: the middle of the real-time
    indicative quote when it's fresh and tight, else the 15-minute-delayed last trade. {} without Alpaca keys."""
    key, sec = os.environ.get("ALPACA_KEY"), os.environ.get("ALPACA_SECRET")
    if not (key and sec):
        return {}
    import urllib.parse
    url = "https://data.alpaca.markets/v2/stocks/snapshots?" + urllib.parse.urlencode(
        {"symbols": ",".join(sorted(set(tickers))), "feed": "overnight"})
    d = json.loads(ratekeeper.fetch(url, {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": sec, "Accept": "application/json"}, timeout=20))
    d = d.get("snapshots", d) if isinstance(d, dict) else {}

    def age(ts):
        try:
            return time.time() - dt.datetime.fromisoformat(str(ts)[:19]).replace(tzinfo=dt.timezone.utc).timestamp()
        except Exception:
            return 1e9
    out = {}
    for t, sn in (d or {}).items():
        if not isinstance(sn, dict):
            continue
        q, tr = sn.get("latestQuote") or {}, sn.get("latestTrade") or {}
        bp, ap = float(q.get("bp") or 0), float(q.get("ap") or 0)
        if bp > 0 and ap >= bp and (ap - bp) / ((ap + bp) / 2) < 0.04 and age(q.get("t")) < 1800:
            out[t] = round((ap + bp) / 2, 4)
        elif tr.get("p") and age(tr.get("t")) < 3600:
            out[t] = float(tr["p"])
    return out


def radar_live(st, desk, data, today, now):
    """Nov 29, Faudel: "When one of our stocks moves and nothing explains it, the Radar Scout looks it up right away, any time
    prices are moving." Pre-market, the session and after hours (4:00-20:00 ET) on trading days, and the overnight session
    (8 PM-4 AM ET, Sunday night to Friday 4 AM, before each trading day). Every 5 minutes in the session (today's prices are
    already here), every 10 minutes otherwise. Normally 3 look-ups a day; on a busy day up to 10, paid for only from what the
    radar's monthly budget can spare (ledger.allowance)."""
    rc = CFG.get("radar") or {}
    lc = rc.get("live") or {}
    if not rc.get("enabled") or not lc.get("enabled", True) or "SPY" not in data:
        return
    t_ = now.time()
    trade_day = (now + dt.timedelta(days=1)).date() if t_ >= dt.time(20, 0) else now.date()
    if trade_day.weekday() >= 5 or market.is_holiday(trade_day):
        return
    if dt.time(4, 0) <= t_ < dt.time(20, 0) and trade_day == now.date():
        session = "regular" if market.market_open() else ("pre-market" if t_ < dt.time(9, 30) else "after hours")
    elif (t_ >= dt.time(20, 0) or t_ < dt.time(4, 0)) and lc.get("overnight", True):
        session = "overnight"
    else:
        return
    every = 300 if session == "regular" else 600
    if time.time() - st.get("radar_live_at", 0) < every:
        return
    st["radar_live_at"] = time.time()
    ext = None
    if session != "regular":
        try:
            ext = _overnight_prices(list(T) + ["SPY"]) if session == "overnight" else _ext_prices(list(T) + ["SPY"])
        except Exception as e:
            print("radar live prices", session, e)
            st["overnight_health" if session == "overnight" else "ext_price_health"] = {"at": now.strftime("%Y-%m-%d %H:%M"), "error": str(e)[:160]}
            return
        if session == "overnight":
            st["overnight_health"] = {"at": now.strftime("%Y-%m-%d %H:%M"), "priced": sorted(ext), "missing": sorted(set(T) - set(ext))}
        if "SPY" not in ext:
            return
    cap = ledger.allowance(CFG, st, "radar", lc.get("max_per_day", 3), lc.get("max_per_day_big", 10), today=trade_day)
    lines = radar.live(st, desk, data, ext, now, list(T), {**rc, "_topics": (CFG.get("news_sources") or {}).get("topics", {}), "_cap_today": cap},
                       session, sessions_after=sessions_after, research_queue=st.setdefault("research_queue", []))
    for l in lines:
        notify("Radar: unexplained move", l[:240], tags="satellite", who="radar")


def overnight_pack(st, now):
    """Everything important that came in while the market was shut (since the last close), for the 7:00 check-in and the
    9:00 meeting: stories rated 6+, moves the radar looked up before the bell, and any source that's down."""
    d = now.date()
    last = d - dt.timedelta(days=1)
    while last.weekday() >= 5 or market.is_holiday(last):
        last -= dt.timedelta(days=1)
    since = dt.datetime.combine(last, dt.time(16, 0), tzinfo=now.tzinfo).timestamp()
    items = [f for f in st.get("news_feed", []) if (f.get("materiality") or 0) >= 6 and float(f.get("ts") or 0) >= since]
    items.sort(key=lambda f: (-(f.get("materiality") or 0), -float(f.get("ts") or 0)))
    fmt = lambda ts: dt.datetime.fromtimestamp(float(ts), now.tzinfo).strftime("%a %H:%M")
    stories = [{"ticker": f["ticker"], "title": f["title"][:160], "source": str(f.get("source", ""))[:40], "materiality": f.get("materiality"),
                "direction": f.get("direction"), "why": str(f.get("why") or "")[:160], "published": fmt(f["ts"]),
                "reached_us_after_min": max(0, round((f["seen"] - float(f["ts"])) / 60)) if f.get("seen") and f["seen"] >= float(f["ts"]) - 600 else None}
               for f in items[:12]]
    spots = [{k: x.get(k) for k in ("tickers", "ticker", "vs_spy_pct", "status", "cause", "session", "live_at")}
             for x in (st.get("news_radar") or {}).get("spots", []) if x.get("date") == str(d) and x.get("session") == "pre-market"]
    down = {h: f"{v['status']} ({v['last_error']})" for h, v in ratekeeper.problems().items()}
    return {"since": f"{last:%a %b %d} 16:00 ET", "stories": stories, "pre_market_blind_spots": spots, "sources_down": down}


def news_tick(st, desk, ex):
    """Between full cycles at night and on weekends (every minute): the news fast lane, the slow lane every 5 minutes, the
    collector every 15 and the social listener every 15, scored and handled exactly as in the day."""
    now = market.now_et()
    today = now.date()
    _safe(st, "social_listen", social_listen, st, today, now)
    _safe(st, "intel_tick", intel_tick, st, today)  # (your posts don't wait for this: the loop checks the inbox every minute)
    _safe(st, "handle_news", handle_news, st, desk, ex, LAST.get("data") or {}, st.get("last_prices") or {}, today, st.get("brakes") or {})
    if LAST.get("data"):  # the overnight session (8 PM-4 AM) and pre-market: the live radar keeps its own 10-minute pace
        _safe(st, "radar_live", radar_live, st, desk, LAST["data"], today, now)


def keep_records(st, today, now):
    """The vault (vault.py): compress yesterday's raw file and save the day's numbers once a day; the live source table; a
    warning when the AI's web searches fail (the Radar Scout and the PM's fact checks depend on them)."""
    wh = st.get("web_search_health") or {}
    last = wh.get("last") or {}
    if (last.get("errors") and not last.get("searches_ok")) or (wh.get("refused") and str(wh["refused"].get("at", ""))[:10] == str(today)):
        why = ", ".join(f"{k} x{v}" for k, v in (last.get("errors") or {}).items()) or str((wh.get("refused") or {}).get("error", ""))[:160]
        notify_once(st, f"websearch:{today}", "AI web searches are failing",
                    f"The Radar Scout and the PM's fact checks can't search the web ({why}). If the message mentions it being "
                    "disabled, web search has to be switched on for the API account in the Claude Console (organization settings); "
                    "until then blind spots stay 'cause not found'.")
    try:  # keep the VM free: GCP's free tier allows 1 GB a month of data out (saves to GitHub, AI prompts, requests)
        tx = 0
        for line in open("/proc/net/dev").read().splitlines()[2:]:
            name, rest = line.split(":", 1)
            if name.strip() != "lo":
                tx += int(rest.split()[8])
        e = st.setdefault("egress", {})
        month = now.strftime("%Y-%m")
        if e.get("month") != month:
            e.update(month=month, bytes=0)
        prev_bytes = e.get("bytes", 0)
        if e.get("last_tx") is not None:
            e["bytes"] = e.get("bytes", 0) + max(0, tx - e["last_tx"] if tx >= e["last_tx"] else tx)  # a reboot resets the counter
            e["since"] = e.get("since") or now.strftime("%Y-%m-%d %H:%M")
        e["last_tx"] = tx
        # what each part sent (egress.py): GitHub saves, AI prompts, web requests; "other" = what no part claims
        got = egress.take()
        if got:
            pm = e.setdefault("parts", {})
            if pm.get("_month") != month:
                pm.clear(); pm["_month"] = month; pm["_start_bytes"] = prev_bytes if e.get("month") == month else 0
                pm["_since"] = now.strftime("%Y-%m-%d %H:%M")
            for k, (b, c) in got.items():
                v = pm.setdefault(k, [0, 0]); v[0] += b; v[1] += c
            claimed = sum(v[0] for k, v in pm.items() if not k.startswith("_") and k != "fetch_new_connections")
            pm["_other_bytes"] = max(0, e["bytes"] - pm.get("_start_bytes", 0) - claimed)
        import calendar as _cal
        days_in = _cal.monthrange(now.year, now.month)[1]
        tracked_days = max(0.25, (now - dt.datetime.fromisoformat(e["since"]).replace(tzinfo=now.tzinfo)).total_seconds() / 86400) if e.get("since") else 0
        if tracked_days >= 1:
            e["mb"] = round(e["bytes"] / 1e6, 1)
            e["projected_month_mb"] = round(e["bytes"] / 1e6 / tracked_days * days_in)
            pm = e.get("parts") or {}
            span = e["bytes"] - pm.get("_start_bytes", 0)
            if span > 0:
                e["split_pct"] = {k: round(100 * v[0] / span) for k, v in pm.items()
                                  if not k.startswith("_") and k != "fetch_new_connections"}
                e["split_pct"]["other"] = round(100 * pm.get("_other_bytes", 0) / span)
            e["extra_usd_month"] = egress.extra_cost(e["projected_month_mb"])
            al_ = egress.alert(e, month, tracked_days)  # only past $1 a month of extra cost, and once a month (Faudel, Dec 5)
            if al_:
                notify(al_[0], al_[1], tags="warning")
    except Exception as ex_:
        print("egress meter", ex_)
    try:
        lf = os.path.join(bigdata.BIG, "options_full", "_last.json")
        if os.path.exists(lf):
            st["options_full"] = json.load(open(lf))
    except Exception:
        pass
    if time.time() - st.get("bench_search_at", 0) >= 1800:  # benched searches keep reading the news, on paper (bench.py)
        st["bench_search_at"] = time.time()
        try:
            bench.run_searches(st)
        except Exception as ex_:
            print("bench searches", ex_)
    if os.path.exists(players.OUT) and not st["flags"].get("players_luck_v1"):  # Faudel, Nov 29: the luck check, applied now
        st["flags"]["players_luck_v1"] = True  # re-reads the grades on file (no re-grading, no price download): seconds
        try:
            before_f = list((st.get("players") or {}).get("follow") or [])
            st["players"] = players.build(None)
            gone = sorted(set(before_f) - set(st["players"].get("follow") or []))
            feed.post("gate", "Player grades now carry the luck check: with " + str(st["players"].get("banks_graded") or "many")
                      + " banks graded, a few look great by chance, so a bank is followed only once its record clears the luck bar "
                      "and holds in both halves." + (f" No longer followed: {', '.join(gone)} (could be luck)." if gone else ""),
                      [], kind="learn")
        except Exception as ex_:
            print("players luck relabel", ex_)
    if not os.path.exists(players.OUT) and not st["flags"].get("players_boot") and (
            now.weekday() >= 5 or now.time() >= dt.time(17, 0) or now.time() < dt.time(7, 0)):
        st["flags"]["players_boot"] = True  # the players layer (Nov 29): registry, analyst grades and calendar cards before Monday
        try:
            T[:] = st.get("active") or CFG["tickers"]
            nightly_builders(st)
            pl = st.get("players") or {}
            feed.post("researcher", f"Built the player list ({pl.get('players', 0)} players: funds, ETFs, bank analysts, customers, insiders) and "
                      f"graded {pl.get('analyst_calls_graded', 0)} analyst calls on our stocks against each stock's group over 3 and 6 months. "
                      f"Followed: {', '.join(pl.get('follow') or []) or 'none yet'}. Benched: {', '.join(pl.get('bench') or []) or 'none'}. "
                      "Calendar cards added: 13F deadlines, quarter ends, index rebalances, DOE's year end, December tax-loss selling, "
                      "big-tech results days.", kind="learn")
        except Exception as ex_:
            print("players first build", ex_)
    if not os.path.exists(playbook.PATH) and not st["flags"].get("builders_boot") and (
            now.weekday() >= 5 or now.time() >= dt.time(17, 0) or now.time() < dt.time(7, 0)):
        st["flags"]["builders_boot"] = True  # first build of the Nov 29 pieces right away, not at the next evening review
        try:
            T[:] = st.get("active") or CFG["tickers"]
            nightly_builders(st)
            feed.post("researcher", f"Built {st.get('playbook', {}).get('cards', 0)} playbook cards from the event history (what each kind of "
                      "event did next to each of our stocks), the sector map, market-condition tags since 1995, the failure log and the "
                      "bench. The team pulls the card for each news item before it discusses.", kind="learn")
        except Exception as ex_:
            print("first build", ex_)
    try:  # off Yahoo (yfshim.py): each trading day's side-by-side verdict after the close. Each group of calls (prices, option
        import yfshim  # chains, crypto, the VIX's history) moves on its own five clean trading days, at 8 PM; the rest stay.
        if now.weekday() < 5 and not market.is_holiday(today) and now.time() >= dt.time(16, 45) and st["flags"].get("sbs_day") != str(today):
            st["flags"]["sbs_day"] = str(today)
            v = yfshim.close_day(today)
            if v:
                st["sidebyside"] = {**v, "mode": yfshim.mode()}
                if yfshim.mode() == "compare":
                    feed.post("system", yfshim.day_line(v), [], kind="data")
        if (yfshim.mode() == "compare" and now.weekday() < 5 and now.time() >= dt.time(20, 0)
                and st["flags"].get("sbs_move_day") != str(today)):
            st["flags"]["sbs_move_day"] = str(today)
            due_ = yfshim.due()
            for g_ in due_:
                yfshim.move(g_, f"5 clean trading days in a row through {(st.get('sidebyside') or {}).get('day')}")
                if st.get("sidebyside"):
                    st["sidebyside"]["moved"] = sorted(set(st["sidebyside"].get("moved") or []) | {g_})
                feed.post("system", "Off Yahoo: " + yfshim.LABEL[g_] + " moved. " + yfshim.MOVED_TEXT[g_], [], kind="data")
            if due_:  # one message for the evening, whatever moved
                notify_once(st, f"sbs_move:{today}", "Off Yahoo: moved tonight",
                            "Five clean trading days in a row for: " + ", ".join(yfshim.LABEL[g_] for g_ in due_)
                            + ". They come from the official sources from now on; the rest stays on Yahoo with its own count.")
    except Exception as ex_:
        print("side-by-side", ex_)
    if time.time() - st.get("keyed_at", 0) >= 3600:  # free sources that need a free key (keyed.py): silent until the key is in
        st["keyed_at"] = time.time()
        try:
            import keyed
            keyed.grid(st, CFG)
            a_ = keyed.eia_alert(st)  # Faudel, Nov 30: alert when the EIA key starts failing or hits its limit
            if a_:
                notify_once(st, a_[0], a_[1], a_[2])
        except Exception as ex_:
            print("keyed sources", ex_)
    if time.time() - st.get("hunt_at", 0) >= 900:  # the Hunter's queue: open questions out, answers back in (hunt.py)
        st["hunt_at"] = time.time()
        try:
            hunt.sync(st, today)
            hunt.alerts(st, notify_once, today, now)
        except Exception as ex_:
            print("hunt queue", ex_)
    if time.time() - (st.get("disk") or {}).get("_t", 0) >= 6 * 3600:
        try:
            st["disk"] = {**bigdata.usage(), "_t": time.time()}
            if st["disk"]["disk_free_gb"] < bigdata.MIN_FREE_GB + 1:
                notify_once(st, f"disk:{today}", "VM disk almost full",
                            f"{st['disk']['disk_free_gb']} GB free of {st['disk']['disk_total_gb']} GB. The 1-minute backfill and the "
                            "full option chains pause below 3 GB free. Growing the VM's disk to 30 GB (standard) stays inside the free tier.")
        except Exception as ex_:
            print("disk usage", ex_)
    if time.time() - st.get("source_health_at", 0) >= 300:
        st["source_health_at"] = time.time()
        st["source_health"] = {"at": now.strftime("%Y-%m-%d %H:%M"), "sites": dict(list(ratekeeper.view().items())[:60])}
        try:  # a free limit we keep running out of (3 of the last 5 days): tell Faudel once a week (ratekeeper.LIMITS, Dec 2)
            for h_, v_ in ratekeeper.daily_limit_problems().items():
                notify_once(st, f"daily_limit:{h_}:{now:%G-%V}", f"{h_}: daily limit keeps running out",
                            f"We used up {h_}'s free daily limit ({v_['limit']} a day) on {v_['days']} of the last {v_['of']} days, so "
                            "some of its checks waited for the next day. Nothing is broken; it's a sign we ask it too often. " + v_['src'])
        except Exception as e:
            print("daily limits", type(e).__name__, str(e)[:120])
    done = vault.roll()
    if done:
        print("vault: compressed", done)
    if not st["flags"].get(f"vault:{today}") and now.time() >= dt.time(20, 30):  # the day's numbers, after the evening jobs
        st["flags"][f"vault:{today}"] = True
        for k in ("uranium_price", "sput_view", "reactor_view", "jobs_view", "intel_view", "nowcast", "brief", "congress_view",
                  "license_view", "deals_view", "stocktwits", "source_health", "intel_health"):
            if st.get(k):
                vault.snapshot(k, st[k])
        if (st.get("social") or {}).get("pulse"):
            vault.snapshot("social_pulse", st["social"]["pulse"])
        st["vault_stats"] = vault.stats(7)


def money_week(st, today, now):
    """The money rule (ledger.py): alerts any time, the cost-vs-value report and the budget moves every Saturday."""
    ledger.alerts(st, CFG, lambda title, body: notify(title, body, tags="moneybag", priority="high", who="gate", act=True))  # budget and credit are his call
    if now.weekday() != 5 or now.time() < dt.time(11, 0) or st["flags"].get(f"ledger:{today}"):
        return
    st["flags"][f"ledger:{today}"] = True
    try:
        st["failures_week"] = failures.weekly(st, today)
    except Exception as e:
        print("failure clusters", e)
    rep = ledger.report(st, CFG, today)
    moves = ledger.rebalance(st, CFG, today)
    st["ledger_report"] = rep
    body = "\n".join(f"- {l}" for l in ledger.weekly_post(rep) + ([f"Budget moved: {m}" for m in moves] if moves else []))
    feed.post("gate", "What our AI cost this month and what it brought in (the money rule: spend only where it pays):\n\n" + body,
              [], kind="learn", art={"big": f"AI: ${rep['spent_usd']:.2f} this month", "sub": f"{rep['hurdle_pct_of_account']}% of the account. Cost vs value"})
    try:  # the weekly evolution report (Nov 29, #9)
        ev = evolution.report(st, today)
        st["evolution_week"] = {"week": str(today), "lines": ev}
        feed.post("gate", "Weekly evolution report: what was born, benched and came back, each agent's record, what we learned "
                  "and what data we're hunting:\n\n" + "\n".join(f"- {l}" for l in ev), [], kind="learn",
                  art={"big": "How the desk evolved this week", "sub": ev[0][:80] if ev else ""})
    except Exception as e:
        print("evolution report", e)


def _qkey(x):
    return re.sub(r"[^a-z0-9 ]", "", str(x or "").lower()).strip()[:60]


def restore_research_queue(st, path=None):
    """Once per restore file: put back the research questions the evening Research Lab wiped (st["research_queue"] = [],
    Nov 23-Dec 2) that no desk fact has answered (research/research_queue_restore.json, built from the state history)."""
    import factbook
    try:
        d = json.load(open(path or os.path.join(ROOT, "research", "research_queue_restore.json")))
    except Exception:
        return 0
    done = st.setdefault("restored_queues", [])
    if not d.get("id") or d["id"] in done:
        return 0
    answered = {_qkey(f.get("answers_question")) for f in factbook.load() if f.get("answers_question")}
    q = st.setdefault("research_queue", [])
    have = {_qkey(x.get("asked") or x.get("q")) for x in q} | {_qkey(x.get("q")) for x in q}
    n = 0
    for x in d.get("items") or []:
        k = _qkey(x.get("asked") or x.get("q"))
        if k and k not in have and k not in answered and _qkey(x.get("q")) not in answered:
            q.append(dict(x)); have.add(k); n += 1
    done.append(d["id"])
    if n:
        feed.post("researcher", f"Put back {n} research questions that the evening Research Lab had been wiping since Nov 23 (a bug, now "
                  "fixed): questions now stay on the queue until a desk fact answers them.", kind="learn")
    return n


def announce_answers(st, today, now):
    """The scheduled research chats answer the owner's open questions as desk facts with "answers_question" (his words).
    When one lands, tell him in the feed and on his phone, and take the question off the research queue."""
    import factbook
    restore_research_queue(st)
    seen = st.setdefault("answered_q", [])
    key = _qkey
    for f in factbook.load():
        q = str(f.get("answers_question") or "").strip()
        if not q or q in seen:
            continue
        seen.append(q); del seen[:-200]
        k = key(q)
        st["research_queue"] = [x for x in st.get("research_queue", []) if k not in (key(x.get("q")), key(x.get("asked")))]
        verdict = str(f.get("verdict") or "")
        feed.post("researcher", f"The research team answered your question (\"{q[:140]}\"):\n\n{verdict}\n\nThe full answer is in the desk's "
                  "research notes, so every teammate sees it from now on.", [t for t in (f.get("tickers") or []) if isinstance(t, str)][:6],
                  kind="answer", art={"big": "Your question, answered", "sub": str(f.get("topic") or "")[:80]})
        notify("Research answered your question", verdict[:200], tags="mag", who="researcher")


# ======================================================================= supply-shock and licensing headlines
_ROUTINE = re.compile(r"biweekly notice|receipt of|notice of (acceptance|docketing|intent)|public meeting|meeting notice|"
                      r"no significant hazards|environmental assessment|exemption|extension of|withdrawal of|order imposing|"
                      r"information collection|correction", re.I)


def _ev_words(title):
    t = (title or "").lower()
    t = re.sub(r"\s[-|]\s[^-|]{2,40}$", "", t)  # drop " - Simply Wall St" style source tails
    return {w for w in re.findall(r"[a-z0-9]+", t) if len(w) > 2}


def _trim(txt, n):
    """Cut at a sentence (or at least a word) boundary instead of mid-word."""
    txt = (txt or "").strip()
    if len(txt) <= n:
        return txt
    cut = txt[:n]
    dot = max(cut.rfind(". "), cut.rfind("; "))
    if dot > n * 0.5:
        return cut[:dot + 1]
    return cut[:cut.rfind(" ")].rstrip(",;:") + "…"


def event_watch(st, items, today, now=None):
    """Big producer cuts (Kazatomprom, Cameco...), NRC licensing news and power deals get an alert with history attached.
    One push per topic, at normal priority, and none for a story the desk already has: an earlier alert, a deal on our list,
    a licence our calendar has marked done, an old article (pushpolicy.news_verdict; Faudel, Dec 5: a 5:44 AM push repeated
    a licence issued five days earlier, and three "Power deal news" pushes in an hour were about deals signed long before).
    What is held back goes to the page with the reason; routine NRC paperwork goes there quietly as before."""
    import hashlib
    now = now or market.now_et()
    sent = st.setdefault("event_watch", [])
    done = []
    for it in items:  # 'licence issued' headlines: every outlet counts here, before the same-story filter below drops them
        try:
            done += licenses.news_done(it.get("title"), f"{it.get('title', '')} {it.get('summary', '')}", it.get("link") or it.get("url"),
                                       today, it.get("ts"))
        except Exception as e:
            print("licence news done", e)
    if done:
        license_changes(st, today, done)
        st["license_view"] = licenses.summary()
    stamp = {"date": str(today), "at": now.strftime("%H:%M")}
    n_today = sum(1 for e in sent if e.get("date") == str(today) and e.get("push") is not False and e.get("kind") != "routine")
    said = sum(1 for e in sent if e.get("date") == str(today) and e.get("said"))
    lead, pending = {}, []  # this batch's pushes by topic: a later headline on the same topic rides along with the first
    for it in items:
        title = it.get("title") or ""
        text = f"{title} {it.get('summary', '')}"
        sh, lic = shocks.is_supply_shock(text), licenses.is_license_news(text)
        dl = None if (sh or lic) else deals.is_deal_news(text, title)
        if not (sh or lic or dl):
            continue
        key = "ev:" + hashlib.sha1(title[:80].lower().encode()).hexdigest()[:12]
        if st["flags"].get(key):
            continue
        st["flags"][key] = True
        if lic and not sh and _ROUTINE.search(title):
            feed.post("engineer", f"Routine NRC paperwork (no phone alert): {title}", [], kind="news")
            sent.append({**stamp, "kind": "routine", "title": title, "tickers": [], "push": False})
            continue
        kind = "supply" if sh else (dl or "license")
        try:
            v = pushpolicy.news_verdict(kind, it, now, sent, site=(sh or {}).get("site"))
        except Exception as e:  # the check itself broke: alert as before rather than lose the news
            print("news verdict", type(e).__name__, str(e)[:120])
            v = {"push": True, "why": "", "topic": None, "code": None}
        if v["push"] and n_today >= 4:
            v = {**v, "push": False, "why": "today's four news alerts are used up", "code": "cap"}
        entry = {**stamp, "kind": kind, "title": title, "tickers": [], "topic": v.get("topic")}
        if not v["push"]:
            entry.update(push=False, code=v.get("code"), why=str(v["why"])[:200])
            ld = lead.get(v["topic"]) if v.get("topic") else None
            if ld is not None and v.get("code") in ("topic", "story"):
                ld["more"].append(title)  # same topic as a push in this batch: it goes out with that one
            elif v.get("code") in ("old", "done", "on_file", "cap") and said < 6:
                said += 1  # on the page with the reason; a second outlet's copy of an alert we sent is just dropped
                entry["said"] = True
                feed.post("engineer", f"No phone alert for this one, the desk already has it: {title}. Why: {v['why']}.", [], kind="news")
            sent.append(entry)
            continue
        n_today += 1
        if sh:
            who = shocks.beneficiaries(sh["site"], T)
            h = shocks.HISTORY
            body = (f"Supply shock watch: {title}. In the last {h['events']} big producer cuts, the other miners averaged "
                    f"{h['other_miners_5d_avg_pct']:+.1f}% over 5 days and {h['other_miners_20d_avg_pct']:+.1f}% over 20 days, but only "
                    f"{h['up_after_20d']} went up. {h['note']} Watching {', '.join(who)}.")
            tick, big = who, f"SUPPLY SHOCK? {sh['site'].title()}"
        elif dl:
            who = deals.tickers_for(text) if dl == "deal" else ["LEU", "CCJ"]
            body = (f"Power deal news: {title}. {deals.HISTORY}" if dl == "deal" else
                    f"Fuel policy news: {title}. The US ban on Russian enriched uranium allows exceptions only until Jan 1 2028; "
                    "Centrus (LEU) gets well over half its supply through 2027 from Russia.")
            tick, big = who, ("POWER DEAL NEWS" if dl == "deal" else "RUSSIAN URANIUM NEWS")
        else:
            who = licenses.tickers_for(text)
            body = f"Licensing news: {title}. {licenses.calendar_line(text)} {licenses.history_line()}"
            for mv in licenses.news_moves(text):  # slip or early words about a tracked project: logged; the official page confirms
                licenses.log({"seen": str(today), "type": "news", "milestone": mv["milestone"], "project": mv["project"],
                              "row": f"news says {mv['direction']} ({mv['words']}): {title}"[:200], "before": mv["official_date"],
                              "after": None, "url": it.get("link") or it.get("url"), "tickers": mv["tickers"][:5]})
                body += (f" The headline says {mv['project']} may move {mv['direction']} ('{mv['words']}'); the official date on file is "
                         f"{mv['official_date'] or 'none'}. The evening check of the official page will confirm or not.")
            tick, big = who, "NRC LICENSING NEWS"
        entry["tickers"] = tick[:4]
        sent.append(entry)
        p = {"it": it, "sh": sh, "dl": dl, "lic": lic, "body": body, "tick": tick, "big": big, "entry": entry, "more": []}
        pending.append(p)
        if v.get("topic"):
            lead.setdefault(v["topic"], p)
    for p in pending:
        it, sh, dl, lic, title = p["it"], p["sh"], p["dl"], p["lic"], p["it"].get("title") or ""
        rd, on_file = "", False
        if DESK.get("d") and DESK["d"].available:
            try:
                r = DESK["d"].ask("engineer", "fast", "Plant Engineer: a headline just hit about uranium supply, reactor licensing or a "
                                  "power deal. In 2 short plain sentences: what physically changes (pounds of uranium, a reactor's timeline, "
                                  "megawatts sold) and which of our stocks it really affects. Say plainly if it is minor. Set on_file to "
                                  "true ONLY when the headline reports nothing beyond an entry already listed in "
                                  "power_deals_and_fuel_policy or license_tracker below, and name that entry and its date in say; a new "
                                  "deal, buyer, plant, date or decision is never on file, and when unsure it is false. "
                                  '{"say":"","on_file":false,"to":"team"}', {"headline": title, "summary": it.get("summary", "")[:300],
                                                            "also_in_this_batch": p["more"][:3],
                                                            "history": shocks.HISTORY if sh else (deals.HISTORY if dl else licenses.history_line()),
                                                            "power_deals_and_fuel_policy": deals.summary() if dl else None,
                                                            "license_tracker": licenses.summary() if lic else None,
                                                            "plants_now": plant.snapshot(st)}, max_tokens=350)
                rd = r.get("say") or ""
                on_file = r.get("on_file") is True and not sh and bool(rd)
            except Exception as e:
                print("event watch engineer", e)
        if on_file:  # the engineer checked it against our own lists: nothing new in it, so the page gets it and the phone doesn't
            p["entry"].update(push=False, said=True, why=f"the Plant Engineer finds nothing new in it: {_trim(rd, 160)}")
            feed.post("engineer", f"No phone alert for this one, the desk already has it: {title}.\n\nPlant Engineer: {rd}",
                      [t for t in p["tick"] if t][:4], kind="news")
            continue
        also = ("\n\nAlso on this: " + "; ".join(_trim(x, 110) for x in p["more"][:3])) if p["more"] else ""
        feed.post("engineer", p["body"] + (f"\n\nPlant Engineer: {rd}" if rd else "") + also, [t for t in p["tick"] if t][:4], kind="alert",
                  art={"big": p["big"], "sub": title[:90]})
        notify(p["big"], _trim(title, 140) + (f" (+{len(p['more'])} more on this)" if p["more"] else "")
               + (f" | {_trim(rd, 260)}" if rd else ""), tags="warning" if sh else ("handshake" if dl else "scroll"), who="engineer")
    del sent[:-250]


# ======================================================================= news (agents: veto + exits)
def handle_news(st, desk, ex, data, prices, today, brk_state):
    fresh = news.new_items(tcfg(st), st)
    try:
        fresh += radar.take_inbox(st)  # what the hourly web sweep found that the feeds missed
    except Exception as e:
        print("radar inbox", e)
    try:
        ic = CFG.get("intel", {})
        fresh += collector.handoff(st, ic.get("handoff_per_run", 5), ic.get("handoff_min_score", 4.5))
    except Exception as e:
        print("intel handoff failed", e)
    now_ = market.now_et()
    if not (now_.weekday() < 5 and not market.is_holiday(now_.date()) and dt.time(4, 0) <= now_.time() <= dt.time(20, 0)):
        # nights and weekends: everything is collected (and saved) every minute, but the News Scout reads it in batches every
        # 10 minutes: the same stories reach the team, for a fraction of the AI calls (the money rule)
        pend = st.setdefault("news_pending", [])
        pend += fresh
        if not pend or time.time() - st.get("news_batch_at", 0) < (CFG.get("news_sources") or {}).get("night_batch_minutes", 10) * 60:
            return
        st["news_batch_at"] = time.time()
        try:
            pend.sort(key=lambda it: -players.queue_rank(it))
        except Exception:
            pass
        fresh, st["news_pending"] = pend[:40], pend[40:][-200:]
    if not fresh:
        return
    # same story from another outlet (or already in the feed this week) is dropped before anyone spends time on it
    kept, seen_w = [], [(f.get("ticker"), _ev_words(f.get("title"))) for f in st.get("news_feed", [])[-250:]]
    for it in fresh:
        w = _ev_words(it.get("title"))
        if w and any(tk == it.get("ticker") and len(w & sw) / max(1, len(w | sw)) >= 0.6 for tk, sw in seen_w):
            continue
        seen_w.append((it.get("ticker"), w)); kept.append(it)
    fresh = kept
    try:  # the news we already read also carries analyst actions and results dates (official replacements for Yahoo's)
        import analyst_news, earnings_dates
        for it in fresh:
            title = it.get("title") or ""
            if players.RATING_HEADLINE.search(title):
                analyst_news.add_from_news(it.get("ticker"), title, it.get("ts"), it.get("source"))
            if earnings_dates.ANNOUNCE.search(title):
                ts_ = it.get("ts")
                earnings_dates.add_news(it.get("ticker"), [{"headline": title, "summary": it.get("summary") or "",
                                                            "created_at": dt.datetime.fromtimestamp(float(ts_), dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if ts_ else None}])
    except Exception as e:
        print("news -> analysts/earnings dates", e)
    try:  # the players layer: followed players first; a benched firm's rating call on a stock we don't hold is only logged
        active = {tk for tk in T if account.lot(st["book"], tk, "trade")["qty"] > 1e-6} | set(st.get("candidates") or {})
        held_back = [it for it in fresh if players.hold_back(it, it.get("ticker") in active)]
        if held_back:
            hb = st.setdefault("players_held_back", [])
            hb += [{"ticker": it.get("ticker"), "title": str(it.get("title"))[:140], "at": int(time.time())} for it in held_back]
            del hb[:-60]
            fresh = [it for it in fresh if it not in held_back]
        fresh.sort(key=lambda it: -players.queue_rank(it))
    except Exception as e:
        print("players queue", e)
    scored = {}
    if desk.available:
        try:
            tagged = []
            for it in fresh[:40]:
                tg = players.scout_tag(it) if it.get("title") else ""
                tagged.append({**it, "summary": (tg.strip() + " " + str(it.get("summary") or "")).strip()} if tg else it)
            for s in desk.scout(tagged):
                scored[s.get("id")] = s
        except Budget:
            pass
        except Exception as e:
            notify_once(st, "agent_error", "Agent desk error", f"{e}"[:200] + " Rules keep running.")
    feed = st["news_feed"]
    seen_at = int(time.time())
    lat = st.setdefault("news_latency", [])
    for it in fresh:
        s = scored.get(it["id"], {})
        feed.append({**{k: it[k] for k in ("ticker", "source", "title", "link", "ts")}, "seen": seen_at,
                     **{k: s.get(k) for k in ("materiality", "novelty", "direction", "event_type", "why")}})
        if (s.get("materiality") or 0) >= 6 and it.get("dated", True) and it.get("ts"):  # speed record: publication -> the team
            lag = (seen_at - float(it["ts"])) / 60
            if -10 <= lag <= 7 * 1440:
                lat.append({"ticker": it["ticker"], "title": str(it.get("title", ""))[:140], "source": str(it.get("source", ""))[:60],
                            "published": int(float(it["ts"])), "seen": seen_at, "lag_min": max(0, round(lag)), "materiality": s.get("materiality")})
        if (s.get("materiality") or 0) >= 6 and it["ticker"] in prices:
            memory.remember(st, {**it, **s}, prices[it["ticker"]])
            try:
                desk_memory.add_event(it["ticker"], it["title"], s.get("event_type"), source=it.get("source", ""),
                                      materiality=s.get("materiality"), direction=s.get("direction"), price=prices[it["ticker"]])
            except Exception as e:
                print("desk memory add failed", e)
    del lat[:-500]
    del feed[:-400]
    try:
        radar.credit(st, fresh, scored, today)
    except Exception as e:
        print("radar credit", e)
    try:
        event_watch(st, fresh, today)
    except Exception as e:
        print("event watch", e)
    groups = {}
    for it in fresh:
        s = scored.get(it["id"], {})
        if (s.get("materiality") or 0) >= CFG["materiality_to_convene_desk"] and s.get("novelty") != "stale":
            groups.setdefault(it["ticker"], []).append({**it, **s})
    for t, mat in groups.items():
        top = max(m["materiality"] for m in mat)
        if time.time() - st["cooldown"].get(t, 0) < CFG["desk_cooldown_minutes"] * 60 and top < 9:
            continue
        st["cooldown"][t] = time.time()
        if CFG["notify"]["material_news"]:
            notify(f"News {t} ({top}/10)", mat[0]["title"][:200] + " - desk reviewing", tags="newspaper")
        convene_news(st, desk, ex, data, prices, today, t, mat)


DEBATE_SEATS = {
    "macro": "Macro Analyst: the market, rates, the sector's trend and what the uranium price and Sprott trust say.",
    "engineer": "Plant Engineer: what is physically going on (plants, mines, enrichment, power prices, weather) and for how long.",
    "investigator": "News Investigator: the facts in the news and filings, what's new vs already known, lawsuits, deals, promises.",
    "whale": "Whale Watcher: options, short interest, insiders, big holders, analysts.",
    "crowd": "Crowd Reader: what retail and chatter are doing, and whether the move is already crowded.",
    "level": "Level Analyst: the chart, support and resistance, how this stock behaves after moves like this.",
    "risk": "Risk Manager: what could go wrong, the worst case in dollars, and whether the size is right.",
}


def team_debate(st, desk, question, ctx, decide_prompt, extra=(), max_tokens=700):
    """The whole team on one decision: every seat gives its view from its own files, then everyone reads everyone else,
    challenges what they disagree with or think was misread, and updates. The Portfolio Manager decides last, having
    heard all of it. Returns the PM's decision (dict in the format decide_prompt asks for)."""
    seats = dict(DEBATE_SEATS)
    for e in extra:
        if e == "optspec":
            seats["optspec"] = "Options Specialist: what the options market prices in, and whether an options trade beats buying the stock."
    feed.say("chief", f"Full-team debate: {question} Everyone gives a view from their own files first, then we argue it out.", to="team")
    first = {}
    for role, seat in seats.items():
        try:
            o = desk.ask(role, "fast", f"{seat} ROUND 1 of a full-team debate on: {question} Give your honest view from your seat, using the "
                         "facts in your desk_notes and the context (name the specific fact). Say for, against or unsure. 2-4 sentences. "
                         '{"say":"","to":"team","stance":"for|against|unsure","key_fact":""}', ctx, max_tokens=450)
            first[role] = {"stance": o.get("stance"), "said": o.get("say"), "key_fact": o.get("key_fact")}
        except Exception as e:
            print("debate r1", role, e)
    second = {}
    for role, seat in seats.items():
        if role not in first:
            continue
        try:
            o = desk.ask(role, "fast", f"{seat} ROUND 2. You've now heard every teammate (round_1). Challenge at least one teammate BY NAME "
                         "where you disagree or think they misread a fact (check it against the files), say what you learned from "
                         "the others, and give your final stance. 2-4 sentences. "
                         '{"say":"","to":"","stance":"for|against|unsure","changed_mind":false}',
                         {**ctx, "round_1": {feed.PEOPLE.get(k, (k,))[0]: v for k, v in first.items()}}, max_tokens=450)
            second[role] = {"stance": o.get("stance"), "said": o.get("say"), "changed_mind": o.get("changed_mind")}
        except Exception as e:
            print("debate r2", role, e)
    tally = {s: sum(1 for v in second.values() if v.get("stance") == s) for s in ("for", "against", "unsure")}
    feed.say("chief", f"Debate done: {tally['for']} for, {tally['against']} against, {tally['unsure']} unsure. Portfolio Manager decides.", to="pm")
    out = desk.ask("pm", "fast", "Portfolio Manager closing a full-team debate. Weigh the arguments, not the headcount: who brought facts, who "
                   "was corrected, what nobody could answer. " + decide_prompt,
                   {**ctx, "round_1": {feed.PEOPLE.get(k, (k,))[0]: v for k, v in first.items()},
                    "round_2": {feed.PEOPLE.get(k, (k,))[0]: v for k, v in second.items()}, "tally": tally}, max_tokens=max_tokens)
    out["_debate"] = {"tally": tally}
    st.setdefault("debates", []).append({"t": feed._now().strftime("%Y-%m-%d %H:%M"), "question": question[:160], "tally": tally,
                                         "decision": {k: v for k, v in out.items() if not str(k).startswith("_")}})
    del st["debates"][:-60]
    return out


ANSWERERS = ("macro", "engineer", "investigator", "whale", "crowd", "level", "risk", "optspec", "researcher")


def mover_radar(st, now):
    """Stocks in the states where big moves (+20% in 10 days) were 5-7x more likely, 2019-2026: very jumpy (volatility
    above 70%/yr) together with a volume surge, a 30%+ drop from the 2-month high, or a 15% move in 5 days. Both
    directions get bigger there. Covers our 10 and the ~74 related stocks; refreshed every 2 hours."""
    m = st.get("movers") or {}
    if m.get("at") and time.time() - m["at"] < 7200:
        return m.get("list", [])
    out = []
    try:
        import yfshim as yf, numpy as np
        names = list(T) + [t for t in CFG.get("panic_rebound", {}).get("related_universe", []) if t not in T]
        raw = yf.download(names, period="4mo", auto_adjust=True, progress=False)
        for t in names:
            try:
                c = raw["Close"][t].dropna(); v = raw["Volume"][t].dropna()
            except Exception:
                continue
            if len(c) < 65 or float(c.iloc[-1]) < 3 or float((c * v).tail(60).mean()) < 20e6:
                continue
            vol = float(c.pct_change().tail(20).std() * np.sqrt(252))
            vr = float(v.iloc[-1] / v.tail(21).iloc[:-1].mean())
            dd = float(c.iloc[-1] / c.tail(60).max() - 1)
            r5 = float(c.iloc[-1] / c.iloc[-6] - 1)
            why = []
            if vol > 0.7:
                if vr >= 3: why.append(f"volume {vr:.1f}x normal")
                if dd <= -0.30: why.append(f"{dd * 100:.0f}% under its 2-month high")
                if abs(r5) >= 0.15: why.append(f"{r5 * 100:+.0f}% in 5 days")
            if why:
                out.append({"ticker": t, "core": t in T, "volatility_pct": round(vol * 100), "why": why, "price": round(float(c.iloc[-1]), 2),
                            "note": "big moves 5-7x more likely here, in either direction"})
    except Exception as e:
        print("mover radar", e)
    out.sort(key=lambda x: (not x["core"], -x["volatility_pct"]))
    st["movers"] = {"at": time.time(), "time": now.strftime("%Y-%m-%d %H:%M"), "list": out[:20]}
    return out[:20]


def questioner(st, desk, prices, now, force=False):
    """The Questioner: every 2 hours it looks at EVERYTHING the bot has seen and asks what nobody noticed, what looks odd,
    what moved without a reason, what got dismissed. Each question goes to the teammate best placed to answer, who must
    say whether it's relevant or not (so 'irrelevant' is a checked answer, not an assumption). Relevant ones become
    research, reminders, or a note to the owner."""
    slot = f"{now:%Y-%m-%d}:{now.hour // 2}"
    if not desk.available or (not force and (not (7 <= now.hour <= 21) or st["flags"].get(f"questioner:{slot}"))):
        return
    st["flags"][f"questioner:{slot}"] = True
    qs = st.setdefault("questions", [])
    pack = {"latest_posts": [f"{p.get('who')}: {(p.get('title') or '')} {str(p.get('text') or '')[:200]}" for p in st.get("feed", [])[-50:]],
            "headlines_seen": [f"{n.get('ticker')}: {n.get('title')}" for n in st.get("news_feed", [])[-40:]],
            "local_intel": intel_brief(12), "prices_now": {t: prices.get(t) for t in T}, "last_closes": st.get("last_prices"),
            "insiders_and_short_interest": {t: {"insiders_net_12m": (people.load(t) or {}).get("insiders_last_12m", {}).get("net_usd"),
                                                "short": (people.load(t) or {}).get("short_interest")} for t in T},
            "sprott": sput.summary(), "uranium": uprice.summary(), "plants": plant.snapshot(st), "coming_up": st.get("catalysts", [])[:10],
            "mover_radar_big_moves_likely": mover_radar(st, now),
            "recent_debates": st.get("debates", [])[-3:], "open_positions": {t: list(l) for t, l in st["book"]["lots"].items()
                                                                            if any(v.get("qty", 0) > 1e-6 for v in l.values())},
            "already_asked_and_answered": [f"Q: {q['question'][:160]} -> A: {str(q.get('answer') or '')[:160]}" for q in qs[-30:]],
            "recently_canceled_orders": [f"{c.get('ticker')} buy ${c.get('entry')} from {c.get('date')}: canceled, no longer exists" for c in (st.get("cancels") or [])[-5:]]}
    try:
        with feed.thread(f"The Questioner, {now:%b %d %H:%M}", [], kind="research"):
            out = desk.ask("questioner", "fast", "You are THE QUESTIONER. Your only job is to notice what the rest of the team hasn't: a stock "
                           "that moved with no explanation, a headline nobody discussed, a number that changed quietly (short interest, "
                           "insiders, the Sprott discount, a reactor), something that contradicts what the team believes, a reminder that "
                           "came due, or something that looks irrelevant but might not be. Ask up to 5 sharp questions, each routed to ONE "
                           f"teammate who can answer it ({', '.join(ANSWERERS)}). Don't repeat or reword anything in already_asked_and_answered, and don't ask about orders in recently_canceled_orders. "
                           '{"say":"","to":"team","questions":[{"question":"","why_it_might_matter":"","ask":"role","kind":"missed|odd|unexplained|maybe_irrelevant"}]}',
                           pack, max_tokens=900)
            recent_q = [_ev_words(x["question"]) for x in qs if x.get("t", "") >= (now - dt.timedelta(days=7)).strftime("%Y-%m-%d %H:%M")]  # a week, not a day: TLN $355.66 was re-asked daily
            for q in [x for x in (out.get("questions") or []) if isinstance(x, dict) and x.get("question")][:5]:
                w = _ev_words(q["question"])
                if w and any(len(w & r) / max(1, len(w | r)) >= 0.35 for r in recent_q):
                    continue  # already asked in the last day, just reworded
                recent_q.append(w)
                who = q.get("ask") if q.get("ask") in ANSWERERS else "investigator"
                a = desk.ask(who, "fast", f"The Questioner asks you: {q['question']} (why it might matter: {q.get('why_it_might_matter', '')}). "
                             "Look into it with your files and the context, answer plainly, and give a verdict: relevant (it matters for "
                             "our stocks or trades), irrelevant (checked, and here's why it doesn't), or unsure. Then an action: none, "
                             "watch (with a date), research (a test worth running), or tell_owner. "
                             '{"say":"","to":"The Questioner","verdict":"relevant|irrelevant|unsure","action":"none|watch|research|tell_owner",'
                             '"watch_date":"YYYY-MM-DD","research_test":""}', {**pack, "question": q}, max_tokens=600)
                rec = {"t": now.strftime("%Y-%m-%d %H:%M"), "question": q["question"], "kind": q.get("kind"), "asked": who,
                       "answer": a.get("say"), "verdict": a.get("verdict"), "action": a.get("action")}
                qs.append(rec)
                if a.get("action") == "research" and a.get("research_test"):
                    st.setdefault("research_queue", []).append({"q": f"Questioner: {a['research_test']}", "date": str(now.date())})
                if a.get("action") == "watch" and a.get("watch_date"):
                    desk_memory.watch_add([{"date": a["watch_date"], "ticker": "", "what": f"Questioner follow-up: {q['question']}"[:200]}], "questioner")
                if a.get("action") == "tell_owner":
                    feed.post("questioner", f"Worth your attention: {q['question']}\n\n{feed.PEOPLE.get(who, (who,))[0]}: {a.get('say', '')}", [],
                              kind="alert", art={"big": "Something we almost missed", "sub": "The Questioner"})
        del qs[:-300]
        new = [q for q in qs[-5:] if q["t"] == now.strftime("%Y-%m-%d %H:%M")]  # this run's questions only
        if new:  # a run that found nothing new to ask posts nothing (it posted an empty "Asked the team:" on Dec 2)
            feed.post("questioner", "Asked the team: " + " | ".join(f"{q['question']} -> {q.get('verdict') or '?'}" for q in new),
                      [], kind="learn", art={"big": "The Questioner", "sub": "What nobody had noticed yet, checked"})
    except Exception as e:
        print("questioner", e)


def conviction_record(st):
    """The team's own calls (not a tested rule): how they have done, and how much money that earns them."""
    tr = [x for x in st["book"]["trades"] if x.get("setup") == "conviction"]
    n = len(tr)
    avg = round(sum(x["ret"] for x in tr) / n, 2) if n else None
    mult = 1.0 if n < 5 else max(0.5, min(2.0, 1 + avg / 10))
    return {"closed_trades": n, "avg_return_pct": avg, "wins": sum(1 for x in tr if x["ret"] > 0), "size_multiplier": round(mult, 2)}


def pop_guard(st, t, price, today):
    """No chasing big pops. Nuclear stocks after a +15% one-day jump (1999-2026, 129 cases): median -3.5% (older half)
    and -1.4% (newer half) over the next 5 days, -8.6% / -5.1% over 20 days; both halves agree (research/trial_ledger.json:
    news_pop_fade). Smaller 8-15% pops: the halves disagree, so no rule there."""
    s = [c for _, c in (st.get("spark") or {}).get(t, [])]
    sp = (st.get("spark") or {}).get(t, [])
    if sp and sp[-1][0] != str(today) and price:
        s = s + [price]
    jumps = [s[i] / s[i - 1] - 1 for i in range(max(1, len(s) - 5), len(s)) if s[i - 1]]
    big = max(jumps or [0])
    if big >= 0.15:
        return f"{t} jumped {big * 100:+.0f}% in one day within the last 5 sessions; big pops in our stocks usually give some back (median -3.5% / -1.4% the next week)"
    return None


def conviction_buy(st, ex, prices, today, t, d, headline):
    cfg = CFG.get("conviction", {})
    conv = int(d.get("conviction") or d.get("confidence") or 0)
    if not cfg.get("enabled"):
        return "conviction trades are off"
    if conv < cfg.get("min_conviction", 7):
        return f"BUY wanted but conviction {conv}/10 is under {cfg.get('min_conviction', 7)}"
    if not market.market_open() or t not in prices:
        return "BUY wanted but the market is closed"
    pg = pop_guard(st, t, prices.get(t), today)
    if pg:
        return "BUY wanted but not chasing: " + pg
    book = st["book"]
    if account.lot(book, t, "auto")["qty"] > 1e-6:
        return "already holding a conviction or discovery trade in it"
    eq = book["cash"] + sum(account.lot(book, x, k)["qty"] * prices.get(x, 0) for x in book["lots"] for k in ("trade", "panic", "auto", "core"))
    rec = conviction_record(st)
    open_amt = sum(l.get("auto", {}).get("qty", 0) * prices.get(x, 0) for x, l in book["lots"].items() if l.get("auto", {}).get("setup") == "conviction")
    room = eq * cfg.get("max_total_pct", 60) / 100 * rec["size_multiplier"] - open_amt
    dollars = min(eq * cfg.get("max_pct_each", 30) / 100 * conv / 10 * rec["size_multiplier"] * dd_mult(st), room,
                  spendable(st, today))
    if dollars < 5:
        return "BUY wanted but no cash or room left"
    px = prices[t]
    stop_pct = max(3.0, min(15.0, float(d.get("stop_pct") or 8)))
    tgt_pct = max(3.0, min(40.0, float(d.get("target_pct") or 10)))
    days = max(1, min(cfg.get("max_days", 10), int(d.get("days") or 5)))
    meta = {"setup": "conviction", "by": "agents", "exit_on": sessions_after(str(today), days), "days": days,
            "stop": round(px * (1 - stop_pct / 100), 2), "target": round(px * (1 + tgt_pct / 100), 2), "conviction": conv,
            "why": f"team conviction {conv}/10 on: {headline[:100]}. {str(d.get('reason', ''))[:160]}"}
    if ex.buy_market(t, dollars, px, "au", meta, f"conviction buy {conv}/10"):
        feed.post("pm", f"Conviction buy: {t} ${dollars:.0f} at about ${px:.2f} ({conv}/10). Why: {str(d.get('reason', ''))[:220]} "
                  f"Sell at ${meta['target']} (+{tgt_pct:.0f}%), stop ${meta['stop']} (-{stop_pct:.0f}%), or on {meta['exit_on']}.",
                  [t], kind="alert", art={"big": f"Conviction buy {t}", "sub": f"{conv}/10 from the team. ${dollars:.0f}"})
        notify(f"Conviction buy {t}", f"${dollars:.0f}, {conv}/10. {str(d.get('reason', ''))[:200]}", tags="brain")
        return f"bought ${dollars:.0f} (conviction {conv}/10)"
    return "BUY order failed"


def team_review(st, desk, today, now):
    """Friday 5:15 PM ET: the team reads its own record together (team picks, the ideas it passed on, every seat's calls
    against the S&P, what the Pattern Lab and the social listener found) and writes shared lessons, plus one tip per
    seat on what it can bring the team next week. Learning together, nobody blamed."""
    if not (now.weekday() == 4 and now.time() >= dt.time(17, 15)) or st["flags"].get(f"team_review:{today}") or not desk.available:
        return
    st["flags"][f"team_review:{today}"] = True
    week = str(today - dt.timedelta(days=8))
    picks = [p for p in st.get("team_picks", []) if p["date"] >= week or (p.get("result") and p["date"] >= str(today - dt.timedelta(days=30)))]
    calls = [c for c in st.get("calls", []) if c.get("result") and c["date"] >= week]
    seats_ = {}
    for c in calls:
        x = seats_.setdefault(c["role"], {"calls": 0, "vs_sp": []})
        x["calls"] += 1
        if c.get("excess_pct") is not None:
            x["vs_sp"].append(c["excess_pct"] if c["direction"] == "up" else -c["excess_pct"])
    seat_view = {r: f"{v['calls']} scored calls, {sum(v['vs_sp']) / len(v['vs_sp']):+.2f}% vs the S&P in their favor on average" if v["vs_sp"]
                 else f"{v['calls']} scored calls" for r, v in seats_.items()}
    pools = {d: teambook.pool_view(st, d) for d in sorted((st.get("team_pools") or {}))[-5:]}
    pack = {"team_picks": [{k: p.get(k) for k in ("date", "ticker", "days", "real", "move_pct", "excess_pct", "result", "credit", "thesis")} for p in picks],
            "team_book": teambook.for_agent(st, today), "ideas_brought_this_week": pools, "each_seats_calls_this_week": seat_view,
            "pattern_lab": (st.get("pattern_book") or {}).get("latest"), "social_spikes": (st.get("social") or {}).get("spikes"),
            "earlier_team_lessons": [x["lesson"] for x in (st.get("team_lessons") or [])[-8:]]}
    if not (picks or calls):
        return
    try:
        with feed.thread(f"Team review, week of {today - dt.timedelta(days=4):%b %d}", [], kind="learn"):
            out = desk.ask("review", "smart", "Reviewer leading the weekly TEAM review. The team decides together and owns its results together, "
                           "so never blame a seat. Read the team's picks and the ideas it passed on, and what each seat brought. Write up to 3 "
                           "team lessons (specific, checkable, not repeats of earlier_team_lessons) and, for each seat that took part, ONE "
                           "constructive tip on what it could bring the team next week from its own specialty. "
                           '{"say":"","to":"team","team_lessons":[""],"seat_tips":{"macro":""}}', pack, max_tokens=1300)
    except Exception as e:
        print("team review", e)
        return
    for ls in (out.get("team_lessons") or [])[:3]:
        if isinstance(ls, str) and ls.strip():
            st.setdefault("team_lessons", []).append({"date": str(today), "lesson": ls.strip()[:300]})
    del st.setdefault("team_lessons", [])[:-20]
    tips = out.get("seat_tips") if isinstance(out.get("seat_tips"), dict) else {}
    st.setdefault("seat_tips", {}).update({r: str(v)[:240] for r, v in tips.items() if v and r in feed.PEOPLE})
    if out.get("team_lessons"):  # the reviewer's own message is already in the feed; this pins the lessons
        feed.post("review", "Team lessons this week: " + " | ".join(x["lesson"] for x in st["team_lessons"][-3:]), [], kind="learn",
                  art={"big": "Team review", "sub": "Lessons for all of us"})


def social_listen(st, today, now):
    """Social Listener (social.py): every 15 minutes, around the clock (Nov 29: every free source 24/7, as fast as it can
    without getting blocked; the ratekeeper slows a site down only if it pushes back)."""
    cfg = CFG.get("social", {})
    if not cfg.get("enabled", True):
        return
    S = st.get("social") or {}
    if time.time() - S.get("last_run", 0) < cfg.get("every_minutes", 15) * 60:
        return
    names = sorted(set(T) | set(social.NAMES))
    rd = None
    forums = time.time() - S.get("ape_forums_at", 0) >= 3300  # hourly: WallStreetBets and 4chan on their own too (social.py log)
    try:
        rd = intel.reddit(names, forums=forums)
    except Exception:
        pass
    S = social.run(st, list(T), apewisdom=rd if isinstance(rd, dict) and "error" not in rd else None)
    S["last_run"] = time.time()
    if forums:
        S["ape_forums_at"] = time.time()
    posted = S.setdefault("posted", {})
    for d in [d for d in posted if d != str(today)]:
        posted.pop(d)
    new = [x for x in S.get("spikes", []) if x not in posted.get(str(today), [])]
    if new:
        posted.setdefault(str(today), []).extend(new)
        feed.post("social", "Chatter spike: " + "; ".join(new) + ". Retail buzz surges have tended to reverse over 5-20 days, so this is "
                  "a don't-chase flag unless real news explains it.", sorted({x.split()[0] for x in new}), kind="data")


HUNTERS = {  # the in-bot pattern researchers: one specialty works each evening, picked by its record (pattern_lab_daily)
    "reversal": "drops, washouts and bounces: oversold stocks, gaps down, capitulation days, failed breakdowns",
    "momentum": "trends and breakouts: new highs, strong relative strength vs the basket, persistence after big up days",
    "calendar": "timing: weekdays, the turn of the month, months of the year, the days around holidays and quarter ends",
    "regime": "the market around the stock: VIX levels and turns, the S&P's trend, what the nuclear basket just did",
    "volume": "volume and volatility: volume surges, quiet days, range expansion and contraction, gaps on heavy volume",
}


def pick_hunter(st):
    """Darwin for researchers: specialties whose patterns pass get more turns, untried ones get tried, and a specialty that
    keeps producing nothing fades (but never to zero: a fresh angle can still win)."""
    H = st.setdefault("hunters", {})
    def score(k):
        h = H.get(k) or {}
        n, w = h.get("tested", 0), h.get("promising", 0)
        return (w + 1) / (n + 4) + 0.25 / math.sqrt(1 + n) + (0.001 * ((hash(k) + int(time.time() // 86400)) % 7))
    return max(HUNTERS, key=score)


def pattern_lab_daily(st, desk, today, now):
    """Weekday evenings (5:05 PM ET) and Saturday 11 AM: test the researchers' queued patterns and one pattern hunter's
    proposals on 2008-2026, score the pattern book's live matches, and put tonight's matches in tomorrow's team pool."""
    cfg = CFG.get("pattern_lab", {})
    if not cfg.get("enabled", True):
        return
    evening = now.weekday() < 5 and not market.is_holiday(today) and now.time() >= dt.time(17, 5)
    saturday = now.weekday() == 5 and now.time() >= dt.time(11, 0)
    if not (evening or saturday) or st["flags"].get(f"pattern_lab:{today}"):
        return
    st["flags"][f"pattern_lab:{today}"] = True
    data = pattern_lab.load(CFG, need_date=today if evening else None)
    L = pattern_lab.ledger()
    lines = []
    q = pattern_lab.queued(L)[:cfg.get("queue_per_run", 6)]
    for p, r in (pattern_lab.test_and_record(q, data, CFG, today) if q else []):
        lines.append(f"{p.get('name')} (from {p.get('by') or 'a researcher'}): {r.get('verdict')}")
    try:
        mc = pattern_lab.context(data)
        market_now = {"sp500_vs_200_day_pct": round(float(mc["spy_dist_200d"].iloc[-1]), 1), "vix": round(float(mc["vix"].iloc[-1]), 1),
                      "nuclear_basket_5d_pct": round(float(mc["basket_ret_5d"].iloc[-1]), 1), "as_of": str(mc["spy"].index[-1].date())}
    except Exception:
        market_now = {}
    if desk.available and cfg.get("hunters", True):
        spec = pick_hunter(st)
        L = pattern_lab.ledger()
        tested = [{"name": x["pattern"]["name"], "rule": " and ".join(f"{c['f']} {c['op']} {c['v']}" for c in x["pattern"]["conditions"]),
                   "h": x["pattern"]["horizon"], "universe": x["pattern"]["universe"], "verdict": x["result"].get("verdict"),
                   "avg": (x["result"].get("all") or {}).get("avg"), "t": (x["result"].get("all") or {}).get("t")} for x in L["tests"][-60:]]
        ctx = {"your_specialty": f"{spec}: {HUNTERS[spec]}", "features": pattern_lab.FEATURES, "horizons": list(pattern_lab.HORIZONS),
               "universes": {k: len(v) for k, v in pattern_lab.universe(CFG).items()}, "patterns_tested_so_far": L["trials"],
               "hurdle_t_now": pattern_lab.hurdle(L["trials"] + 3), "recently_tested": tested,
               "pattern_book": pattern_lab.book_view(st, L), "your_record": st["hunters"].get(spec),
               "market_now": market_now,
               "how_the_lab_tests": "Signal at a close, entry at the NEXT close, hold `horizon` sessions, no overlapping trades in a stock, "
                                    "return minus the S&P after 0.2% costs, averaged per day. Promising = both 2008-18 and 2019-26 agree "
                                    "(t >= 1 each) and overall t >= the hurdle, which rises with every pattern ever tested."}
        try:
            with feed.thread(f"Pattern Hunter ({spec}) {today:%a %b %d}", [], kind="research"):
                out = desk.ask("hunter", "smart",
                               f"Pattern Hunter, specialty {spec}: {HUNTERS[spec]}. Propose up to 3 NEW patterns for the lab to test on 2008-2026, "
                               "each with an economic reason why it should work (who is forced to buy or sell, what is mispriced), using only "
                               "the listed features. Don't repeat anything in recently_tested; learn from what failed and why. Prefer simple "
                               "patterns (1-3 conditions) that fire often enough (15+ days in each era). "
                               '{"say":"","to":"team","patterns":[{"name":"","conditions":[{"f":"ret_5d","op":"<=","v":-12}],"horizon":5,'
                               '"universe":"nuclear|related|all","claim":"beats|lags","why":""}]}', ctx, max_tokens=1400)
            props = [p for p in (out.get("patterns") or []) if isinstance(p, dict)][:3]
            rep = pattern_lab.test_and_record(props, data, CFG, today, by=f"hunter:{spec}")
            h = st["hunters"].setdefault(spec, {"tested": 0, "promising": 0, "last": []})
            for p, r in rep:
                if r.get("verdict") in ("invalid", "already tested"):
                    lines.append(f"{(p or {}).get('name', '?')}: {r['verdict']} ({r.get('why', '')})")
                    continue
                h["tested"] += 1
                h["promising"] += r.get("verdict") == "promising"
                a = r.get("all") or {}
                h["last"] = (h["last"] + [f"{p['name']}: {r.get('verdict')} ({a.get('avg', 0):+.2f}%, t {a.get('t', 0)})"])[-6:]
                lines.append(f"{p['name']} ({spec}): {r.get('verdict')}, {a.get('avg', 0):+.2f}% vs the S&P per signal day, t {a.get('t', 0)}"
                             f" (2008-18 {(r.get('eras') or {}).get('2008-18', {}).get('avg')}, 2019-26 {(r.get('eras') or {}).get('2019-26', {}).get('avg')})")
        except Exception as e:
            print("pattern hunter", e)
    L = pattern_lab.ledger()
    book = st.setdefault("pattern_book", {"signals": []})
    try:
        pattern_lab.score_live(st, data)
        prom = pattern_lab.promising(L)
        nxt = sessions_after(str(today), 1) if evening else str(today + dt.timedelta(days=2))
        for e, t, d, px in (pattern_lab.matches_today(data, CFG, prom) if prom else []):
            if not any(s["key"] == e["key"] and s["t"] == t and s["date"] == d for s in book["signals"]):
                book["signals"].append({"key": e["key"], "name": e["pattern"]["name"], "t": t, "date": d, "px": round(px, 4),
                                        "h": e["pattern"]["horizon"], "claim": e["pattern"]["claim"], "x": None})
                r = e["result"]["all"]
                if e["pattern"]["claim"] == "beats":
                    teambook.pool_add_data(st, t, f"tested pattern '{e['pattern']['name']}' fired at {d}'s close ({r['avg']:+.2f}% vs the S&P "
                                                  f"over {e['pattern']['horizon']} sessions on past signals, t {r['t']})", nxt)
        del book["signals"][:-600]
    except Exception as e:
        print("pattern book", e)
    book["trials"], book["hurdle"] = L["trials"], pattern_lab.hurdle(L["trials"])
    book["view"] = pattern_lab.book_view(st, L)
    book["latest"] = [{"name": x["pattern"]["name"], "by": x["pattern"].get("by"), "verdict": x["result"].get("verdict"),
                       "avg": (x["result"].get("all") or {}).get("avg"), "t": (x["result"].get("all") or {}).get("t")} for x in L["tests"][-8:]][::-1]
    if lines:
        feed.post("hunter", "Pattern Lab tonight: " + "; ".join(lines[:6]) + f". {L['trials']} patterns tested so far; a new one needs "
                  f"t {pattern_lab.hurdle(L['trials'])} to count.", [], kind="learn",
                  art={"big": "Pattern Lab", "sub": f"{sum(1 for x in lines if 'promising' in x)} promising of {len(lines)} tested tonight"})


def team_session(st, desk, ex, prices, today, brk_state, now):
    """Once a trading day (2:00 PM ET by default), the whole team weighs today's pool of ideas together (team_debate) and
    the PM writes the team's picks. Picks are practice until the team's record earns money (teambook.py); then they are
    real (paper) trades, small and capped. Wins and losses belong to the team."""
    cfg = CFG.get("team_book", {})
    if not cfg.get("enabled", True) or not desk.available or not market.market_open():
        return
    clock = market.cclock(now)
    due = [x for x in cfg.get("session_times", ["14:00"]) if clock >= dt.time(*map(int, x.split(":")))
           and not st["flags"].get(f"team_session:{today}:{x}")]
    if not due or clock > dt.time(15, 45):
        return
    for x in due:
        st["flags"][f"team_session:{today}:{x}"] = True
    view = teambook.pool_view(st, today)
    if not view:
        feed.post("chief", "Team idea session: nobody brought an idea today and no tested pattern fired, so there's nothing to pick. "
                  "That's fine; we only trade when someone has specific evidence.", [], kind="data")
        return
    team = st.get("team_seat") or {"tier": 0, "name": "Practice"}
    real = team.get("tier", 0) >= 1
    br = BROKER.get("b")
    if br and br.name.upper().endswith("LIVE") and not cfg.get("live"):
        real = False
    if brk_state.get("killed") or brk_state.get("ops_halt") or brk_state.get("gate_block") or (brk_state.get("no_new_today") and not unleashed()):
        real = False
    book = st["book"]
    eq = account.equity(book, prices)
    mine = {t: l["auto"] for t, l in book["lots"].items() if (l.get("auto") or {}).get("qty", 0) > 1e-6 and l["auto"].get("setup") == "team_idea"}
    used = sum(L["qty"] * (prices.get(t) or L["cost"] / L["qty"]) for t, L in mine.items())
    ctx = {"todays_ideas": view, "team_book": teambook.for_agent(st, today), "open_team_trades": sorted(mine),
           "money": (f"Real money: {team['size_pct']}% of the account per pick, {team['max_open']} open at most ({len(mine)} open now)"
                     if real else "Practice: picks are scored but no money moves until the team's record earns it"),
           "all_positions_now": positions_view(st, prices), "coming_up": [f"{c['date']}: {c['what']}" for c in (st.get("catalysts") or [])[:8]],
           "social_chatter": social.for_agents(st, [v["ticker"] for v in view]),
           "how_to_pick": "Pick 0-2 ideas. Prefer ideas where more than one seat found specific evidence from its own files, or a tested "
                          "pattern is firing; weigh the doubts. Skip stocks reporting earnings soon and stocks that just jumped 15%+. "
                          "Zero picks is a fine answer."}
    try:
        with feed.thread(f"Team idea session {today:%a %b %d}", [v["ticker"] for v in view[:6]], kind="research"):
            fin = team_debate(st, desk, "Team idea session: which of today's ideas, if any, should the team pick together?", ctx,
                              "Write the team's picks (0-2): each with the team's conviction 1-10, days 1-10, target_pct 3-25, stop_pct 3-15, "
                              "the thesis in one or two sentences, and credit to the seats whose evidence it rests on. "
                              '{"say":"","to":"team","picks":[{"ticker":"","conviction":7,"days":5,"target_pct":10,"stop_pct":8,'
                              '"thesis":"","credit":["macro","level"]}],"passed_on":""}', max_tokens=900)
    except Exception as e:
        print("team session", e)
        return
    allowed = {v["ticker"] for v in view}
    for p in (fin.get("picks") or [])[:cfg.get("max_picks", 2)]:
        if not isinstance(p, dict):
            continue
        t = str(p.get("ticker", "")).upper()
        why_not = None
        if t not in allowed:
            why_not = f"{t} wasn't one of today's ideas"
        elif not prices.get(t):
            why_not = "no live price"
        else:
            try:
                d = market.trading_days_until(market.next_earnings(t))
                if d is not None and 0 <= d <= CFG["no_entry_days_before_earnings"]:
                    why_not = f"{t} reports earnings in {d} trading day(s)"
            except Exception:
                pass
            why_not = why_not or pop_guard(st, t, prices.get(t), today)
        if why_not:
            feed.post("pm", f"Team pick {t} set aside: {why_not}.", [t], kind="data")
            continue
        pick = {"ticker": t, "days": max(1, min(10, int(p.get("days") or 5))), "conviction": p.get("conviction"),
                "thesis": p.get("thesis"), "credit": [str(x) for x in (p.get("credit") or [])][:6]}
        stop_pct = max(3.0, min(15.0, float(p.get("stop_pct") or 8)))
        tgt_pct = max(3.0, min(25.0, float(p.get("target_pct") or 10)))
        dollars, bought = 0.0, False
        if real and len(mine) < team.get("max_open", 0) and account.lot(book, t, "auto")["qty"] <= 1e-6:
            dollars = min(eq * team.get("size_pct", 0) / 100 * dd_mult(st), eq * cfg.get("max_total_pct", 25) / 100 - used, spendable(st, today))
            if dollars >= 5:
                px = prices[t]
                meta = {"setup": "team_idea", "by": "team", "exit_on": sessions_after(str(today), pick["days"]), "days": pick["days"],
                        "stop": round(px * (1 - stop_pct / 100), 2), "target": round(px * (1 + tgt_pct / 100), 2), "credit": pick["credit"],
                        "why": f"team pick ({team.get('name')}): {str(pick['thesis'] or '')[:160]}"}
                if ex.buy_market(t, dollars, px, "au", meta, f"team pick ({team.get('name')})"):
                    bought, used = True, used + dollars
                    mine[t] = {"qty": 1, "cost": dollars}
        teambook.record_pick(st, pick, prices, today, real=bought, dollars=dollars if bought else 0.0)
        cred = ", ".join(feed.PEOPLE.get(r, (r,))[0] for r in pick["credit"]) or "the team"
        if bought:
            feed.post("pm", f"Team buy: ${dollars:.0f} of {t} at about ${prices[t]:.2f}, our pick together ({team.get('name')} level). "
                      f"Sell at +{tgt_pct:.0f}% or -{stop_pct:.0f}%, or after {pick['days']} sessions. Evidence from {cred}: {str(pick['thesis'] or '')[:220]}",
                      [t], kind="trade", art={"big": f"Team buys {t}", "sub": f"${dollars:.0f}, picked together"})
            notify(f"Team buy {t}", f"${dollars:.0f}. {str(pick['thesis'] or '')[:200]}", tags="handshake")
        else:
            feed.post("pm", f"Team practice pick: {t} for {pick['days']} sessions (no money yet; it is scored against the S&P). "
                      f"Evidence from {cred}: {str(pick['thesis'] or '')[:220]}", [t], kind="decision")
    if not fin.get("picks"):
        feed.post("pm", f"Team idea session: we passed on today's ideas. {str(fin.get('passed_on') or fin.get('say') or '')[:240]}", [], kind="decision")


def options_call(st, desk, t, mat, today):
    """A proven bearish event (share offering) on one of our stocks: price the real put and let the Options Specialist decide."""
    if not CFG.get("options_spec", {}).get("enabled", True) or any(p["ticker"] == t and not p.get("closed") for p in st.get("options_book", [])):
        return
    eq = account.equity(st["book"], st.get("last_prices") or {})
    cap, scap = eq * optspec.MAX_PCT / 100, eq * optspec.SPREAD_MAX_PCT / 100
    try:
        moves = optspec.history_moves()
        q = optspec.quote_put(t)
        ev = optspec.evaluate(q, moves)
        sp = optspec.best_spread(t, moves, scap)
    except Exception as e:
        print("options quote", e); return
    if not q or not ev:
        return
    if sp and (ev["avg_return_pct"] <= 0 or q["ask"] * 100 > cap):  # the put doesn't pay or doesn't fit: the spread is the trade
        s, sev = sp
        out = desk.ask("optspec", "fast", "Options Specialist. A possible share offering (dilution) just hit this stock. First: is this "
                       "really the company selling new shares (not a product 'offering' or old news)? A single put is too expensive or "
                       "doesn't pay here, so judge this bear put SPREAD (buy the higher put, sell the lower one; most it can lose is "
                       "what it costs). BUY only if the replay is positive and the news is real. "
                       '{"say":"","to":"team","real_offering":true,"decision":"BUY|SKIP","spreads":1,"why":""}',
                       {"ticker": t, "news": [m.get("title") for m in mat][:5], "spread": s, "replay_of_past_offerings": sev,
                        "single_put_for_comparison": {"put": q, "replay": ev}, "max_dollars": round(scap, 2)}, max_tokens=500)
        n = min(int(out.get("spreads") or 0), int(scap // (s["debit"] * 100)))
        if str(out.get("decision", "")).upper() == "BUY" and out.get("real_offering") and n >= 1:
            fin = team_debate(st, desk, f"The Options Specialist wants a practice put spread on {t} after a share offering ({mat[0].get('title', '')[:100]}). Should we?",
                              {"ticker": t, "spread": s, "replay": sev, "specialist": out}, "Final call: BUY or SKIP the put spread. "
                              '{"say":"","to":"team","decision":"BUY|SKIP","why":""}', extra=("optspec",))
            if str(fin.get("decision", "")).upper() != "BUY":
                feed.post("optspec", f"{t}: the team debated the put spread and said no. {fin.get('why') or fin.get('say') or ''}", [t], kind="data")
                return
            pos = {"kind": "spread", "ticker": t, "long": s["long"], "short": s["short"], "k_long": s["k_long"], "k_short": s["k_short"],
                   "expiry": s["expiry"], "qty": n, "paid": s["debit"], "date": str(today), "exit_on": sessions_after(str(today), 5),
                   "last_bid": s["mid_debit"], "why": str(out.get("why") or "")[:200], "news": mat[0].get("title")}
            st.setdefault("options_book", []).append(pos)
            feed.post("optspec", f"Practice put spread on {t}: buy the ${s['k_long']:g} put, sell the ${s['k_short']:g} put, expiring "
                      f"{s['expiry']}, {n} x ${s['debit']:.2f} (${s['debit'] * 100 * n:.0f}, the most it can lose). Best case "
                      f"+${sev['max_gain_usd'] * n:.0f}. Why: {out.get('why', '')} Replay of {sev['events_replayed']} past offerings: "
                      f"paid off {sev['paid_off_pct']}%, {sev['avg_return_pct']:+.0f}% average. Sells on {pos['exit_on']}, at 2x, or at half.",
                      [t], kind="alert", art={"big": f"Practice put spread: {t}", "sub": "Options Specialist, after a share offering"})
        return
    out = desk.ask("optspec", "fast", "Options Specialist. A possible share offering (dilution) just hit this stock. First: is this really "
                   "the company selling new shares (not a product 'offering' or old news)? Then use the real put price and the replay of "
                   "past offerings to decide: BUY puts only if the replay shows the put paying off on average after the spread, and "
                   "say how many contracts (each = 100 shares; the total must stay under max_dollars). Otherwise SKIP and say why "
                   "(too expensive, wrong kind of news, already priced in). This is a practice book for now: every call is scored. "
                   '{"say":"","to":"team","real_offering":true,"decision":"BUY|SKIP","contracts":1,"why":""}',
                   {"ticker": t, "news": [m.get("title") for m in mat][:5], "put": q, "replay_of_past_offerings": ev,
                    "history": optspec.TRIGGERS["offering_dilution"]["history"], "max_dollars": round(cap, 2)}, max_tokens=500)
    n = int(out.get("contracts") or 0)
    if str(out.get("decision", "")).upper() == "BUY" and out.get("real_offering") and n > 0 and ev["avg_return_pct"] > 0:
        fin = team_debate(st, desk, f"The Options Specialist wants practice puts on {t} after a share offering ({mat[0].get('title', '')[:100]}). Should we?",
                          {"ticker": t, "put": q, "replay": ev, "specialist": out}, "Final call: BUY or SKIP the puts. "
                          '{"say":"","to":"team","decision":"BUY|SKIP","why":""}', extra=("optspec",))
        if str(fin.get("decision", "")).upper() != "BUY":
            feed.post("optspec", f"{t}: the team debated the puts and said no. {fin.get('why') or fin.get('say') or ''}", [t], kind="data")
            return
        n = min(n, int(cap // (q["ask"] * 100)))
        if n < 1:
            feed.post("optspec", f"{t}: a put would make sense but one contract (${q['ask'] * 100:.0f}) is over the {optspec.MAX_PCT}% "
                      "limit for this account. Skipped.", [t], kind="data"); return
        pos = {**q, "qty": n, "paid": q["ask"], "date": str(today), "exit_on": sessions_after(str(today), 5), "last_bid": q["bid"],
               "why": str(out.get("why") or "")[:200], "news": mat[0].get("title")}
        st.setdefault("options_book", []).append(pos)
        feed.post("optspec", f"Practice put on {t}: {n} contract{'s' if n > 1 else ''} of the ${q['strike']:g} put expiring "
                  f"{q['expiry']} at ${q['ask']:.2f} (${q['ask'] * 100 * n:.0f}). Why: {out.get('why', '')} Replay of {ev['events_replayed']} "
                  f"past offerings: paid off {ev['paid_off_pct']}% of the time, {ev['avg_return_pct']:+.0f}% average. Sells on "
                  f"{pos['exit_on']}, at 2x, or if it loses half. Practice book: real prices, no money yet.",
                  [t], kind="alert", art={"big": f"Practice put: {t}", "sub": "Options Specialist, after a share offering"})


def options_mark(st, today, now):
    """Once a day near the close: value each practice put at its real bid; sell at 2x, at half, or on the sell date."""
    if not (market.cclock(now) >= dt.time(15, 45)) or st["flags"].get(f"optmark:{today}"):
        return
    st["flags"][f"optmark:{today}"] = True
    for p in st.get("options_book", []):
        if p.get("closed"):
            continue
        try:
            bid = optspec.mark_spread(p) if p.get("kind") == "spread" else optspec.mark(p["contract"], p["ticker"])
        except Exception as e:
            print("option mark", e); continue
        if bid is None:
            continue
        p["last_bid"] = bid
        why = ("worth 2x what we paid" if bid >= p["paid"] * (1 + optspec.TAKE_PROFIT) else "lost half its value" if bid <= p["paid"] * optspec.CUT_AT
               else "sell date reached" if str(today) >= p["exit_on"] else None)
        if why:
            p["closed"], p["exit_bid"] = str(today), bid
            p["pnl"] = round((bid - p["paid"]) * 100 * p["qty"], 2)
            feed.post("optspec", f"Closed the practice put on {p['ticker']} ({why}): paid ${p['paid']:.2f}, sold at ${bid:.2f}, "
                      f"{'+' if p['pnl'] >= 0 else '−'}${abs(p['pnl']):.2f}.", [p["ticker"]], kind="learn")
            if p["pnl"] < 0:
                instant_review(st, "option_loss", f"Practice put on {p['ticker']} lost ${abs(p['pnl']):.2f}", p, [p["ticker"]])


def convene_news(st, desk, ex, data, prices, today, t, mat):
    with feed.thread(f"News on {t}: {mat[0]['title'][:70]}", [t], kind="news"):
        _convene_news(st, desk, ex, data, prices, today, t, mat)


def _convene_news(st, desk, ex, data, prices, today, t, mat):
    book = st["book"]
    held = account.lot(book, t, "trade")["qty"] > 1e-6
    entry = {"ticker": t, "trigger": "news", "headline": mat[0]["title"][:160]}
    feed.say("scout", f"Flagging this for the team: \"{mat[0]['title'][:140]}\" ({mat[0].get('source', '')}). "
             f"{'We hold a trade in ' + t + '.' if held else ('We have a buy waiting on ' + t + '.' if t in st['candidates'] else 'No position in ' + t + '.')}")
    try:
        ch = market.snapshot(data[t], prices[t]) if t in data else {}
        material = [{k: m.get(k) for k in ("title", "summary", "source", "link", "materiality", "direction", "novelty", "event_type")} for m in mat]
        card, ripple = {}, None
        try:  # the team pulls the playbook card and traces the sector map BEFORE it discusses (Nov 29, #2 and #4)
            card = playbook.for_news(mat[0], t)
            ripple = sector_map.ripple_text(mat[0].get("title") or "")
            entry["card"] = [k for k in card if k != "how_to_use"]
        except Exception as e:
            print("card/ripple", e)
        entry["investigator"] = desk.investigator(t, material, [f["title"] for f in st["news_feed"] if f["ticker"] == t][-15:], ch,
                                                  card=card or None, ripple=ripple)
        try:
            entry["engineer"] = desk.ask("engineer", "fast", "Plant Engineer: the team's expert on how nuclear plants, mines, mills, "
                                         "enrichment and power markets physically work. Using how_it_works and plants_now, explain to the "
                                         "traders what this news means in the real world: what actually changes, for which company, how "
                                         "big, and for how long (days, months, years). Say if it's routine (e.g. a planned refueling). "
                                         "2-4 plain sentences. " '{"say":"","to":"team","real_effect":"","lasts":"days|weeks|months|years","routine":false}',
                                         {"ticker": t, "news": material, **plant.context(st)}, max_tokens=500)
        except Exception as e:
            entry["engineer"] = {"error": str(e)[:100]}
        if optspec.is_trigger([m.get("title") or "" for m in mat]) or any(m.get("event_type") == "offering_dilution" for m in mat):
            try:
                options_call(st, desk, t, mat, today)
            except Exception as e:
                print("options call", e)
        sec = [m for m in material if m["source"] == "SEC filing"]
        if sec:
            entry["filings"] = desk.filings(t, sec)
        ctx = {"ticker": t, "held_trade": held, "armed_or_waiting_buy": st["candidates"].get(t),
               "investigator": entry["investigator"], "plant_engineer": entry.get("engineer"), "filings": entry.get("filings"), "chart": ch,
               "short_interest": (people.load(t) or {}).get("short_interest"),
               "short_squeeze_note": "If short interest is high and this news is clearly good and new, short sellers may be forced to buy back fast; that can add to a move (not tested on history yet, use judgment).",
               "desk_memory_playbook": memory.playbook(st, t), "active_theses": active_theses(st, t),
               "similar_past_events": desk_memory.similar(mat[0]["title"], t),
               "playbook_card": card or None, "sector_ripple": ripple,
               "players_named": players.for_news(mat, t),
               "funds_latest_13f_moves": players.fund_moves(t),
               "calendar_this_week": mechanics.week_lines(tickers=[t]) or None,
               "shared_owners": holders13f.dragged_text(t), "shared_owners_note": "13F holdings (45+ days old): names that could get dragged along when these holders buy or sell. Inside a sub-group they explain part of how our names move together (research/shared_owners_test.md); not a timing signal.",
               "what_this_kind_of_event_did_before": desk_memory.playbook(mat[0].get("event_type") or "other", list(T)),
               "rules": "You may SELL an open trade on clearly bad durable news, SKIP to cancel a waiting buy, or BUY a CONVICTION "
                        "trade: your own call from the news plus everything in desk_notes (bosses, insiders, lawsuits, deals, history, "
                        "discoveries). For BUY give conviction 1-10 (7+ needed; it sets the size), target_pct, stop_pct and days (1-10). "
                        "Conviction trades are scored: a good record gives the team more money to bet, a bad one less.",
               "conviction_record": conviction_record(st)}
        entry["pm"] = desk.pm(ctx, "event")
        d = (entry["pm"].get("decisions") or {}).get(t, entry["pm"])
        if held or t in st["candidates"] or str(d.get("action", "")).upper() == "BUY":  # only argue when there is something to act on
            entry["risk"] = desk.challenge(t, d, {"held_trade": held, "waiting_buy": st["candidates"].get(t), "chart": ch})
            if entry["risk"].get("object"):
                entry["pm_reply"] = desk.pm({**ctx, "risk_manager_objection": entry["risk"], "reply_to": "Risk Manager",
                                             "instruction": "Reply to the Risk Manager's objection, then give your FINAL decision."}, "event")
                entry["pm"] = entry["pm_reply"]
    except Exception as e:
        entry["error"] = f"agent error: {e}"[:200]
        desk.record(entry)
        feed.say("system", f"The desk hit an error and did nothing: {e}"[:200])
        return
    d = (entry["pm"].get("decisions") or {}).get(t, entry["pm"])
    action = str(d.get("action", "HOLD")).upper()
    result = "no action"
    if action == "SELL" and held:
        if market.market_open():
            ex.exit_trade(t, prices[t], "agents: " + d.get("reason", "")[:120])
            result = "sold trade"
        else:
            account.lot(book, t, "trade")["exit_next_open"] = d.get("reason", "")[:120]
            result = "exit queued for the open"
    elif action in ("SKIP", "SELL") and t in st["candidates"]:
        st["candidates"].pop(t)
        ex_cancel(st, t, "team's news call")
        result = "canceled waiting buy"
    elif action == "BUY":
        try:
            fin = team_debate(st, desk, f"Should we make a conviction BUY of {t} on this news: \"{mat[0]['title'][:120]}\"? The PM proposed "
                              f"{d.get('conviction', '?')}/10.", {**ctx, "pm_proposal": d},
                              "Final call on the conviction buy: BUY or HOLD, with conviction 1-10 (7+ to buy), target_pct, stop_pct, days. "
                              '{"say":"","to":"team","action":"BUY|HOLD","conviction":0,"target_pct":10,"stop_pct":8,"days":5,"reason":""}')
            if str(fin.get("action", "")).upper() != "BUY":
                result = f"debate said no ({fin.get('_debate', {}).get('tally')})"
                d = fin
            else:
                d = {**d, **{k: v for k, v in fin.items() if not str(k).startswith("_")}}
                result = conviction_buy(st, ex, prices, today, t, d, mat[0]["title"])
        except Exception as e:
            result = f"debate failed, no buy: {e}"[:120]
    entry["result"] = result
    desk.record(entry)
    notify(f"Desk on {t}: {action} ({result})", (d.get("reason") or "")[:300], tags="brain")


# ======================================================================= intraday
def manage_open(st, ex, prices, today, brk_state):
    book = st["book"]
    for t in traded(st):
        L = account.lot(book, t, "trade")
        if L["qty"] <= 1e-6 or t not in prices:
            continue
        if brk_state["killed"]:
            ex.exit_trade(t, prices[t], "KILL SWITCH: account down 20% from peak"); continue
        if L.get("exit_next_open"):
            ex.exit_trade(t, prices[t], "agents (overnight decision): " + L.pop("exit_next_open")); continue
        if L.get("target") and prices[t] >= L["target"]:
            ex.exit_trade(t, prices[t], "target hit", tag="tp")
    if brk_state["killed"] and not st["flags"].get("kill_notified"):
        st["flags"]["kill_notified"] = True
        notify("KILL SWITCH", "Account is down 20% from its peak. Trades closed; set resume_after_kill to true to restart.",
               tags="rotating_light", priority="urgent", act=True)


def close_routine(st, desk, ex, data, prices, today, brk_state):
    import numpy as np
    book = st["book"]
    for t in traded(st):
        L = account.lot(book, t, "trade")
        if L["qty"] <= 1e-6:
            continue
        held = int(np.busday_count(dt.date.fromisoformat(L.get("opened", str(today))), today))
        if held >= L.get("max_days", 3):
            ex.exit_trade(t, prices[t], f"time limit ({held} days)")
    try:
        shadow_setups(st, data, prices, today)
    except Exception as e:
        print("shadow failed", e)
    if CFG.get("options_recorder", {}).get("enabled", True):
        try:  # before the close, while bids and asks are live
            rec = options_rec.record(CFG.get("options_recorder", {}).get("tickers") or T)
            snap = options_rec.put_call_snapshot(os.path.join(ROOT, rec["path"]))
            feed.post("options", f"Saved {sum(rec['contracts'].values()):,} option prices ({rec['files']} days on file). "
                      + " | ".join(f"{t}: put/call volume {v['pc_volume']}, open interest {v['pc_open_interest']}" for t, v in snap.items()),
                      T, kind="data", art={"big": f"{sum(rec['contracts'].values()):,} option prices saved", "sub": f"Day {rec['files']} of building our own options history"})
        except Exception as e:
            feed.post("system", f"Options recorder failed: {e}"[:200])


# ======================================================================= shadow setups (no money at risk)
def shadow_setups(st, data, prices, today):
    c = CFG["shadow_setups"]
    if not c["enabled"]:
        return
    sh = st.setdefault("shadow", [])
    for t in T:
        if t not in data:
            continue
        df = data[t]
        o, pc, cl = float(df.Open.iloc[-1]), float(df.Close.iloc[-2]), float(prices[t])
        gap = (o / pc - 1) * 100
        if gap <= c["gap_down_pct"]:
            lo, hi = float(df.Low.iloc[-1]), float(df.High.iloc[-1])
            stop, tgt = o * 0.97, pc
            r = (stop / o - 1) if lo <= stop else (tgt / o - 1) if hi >= tgt else (cl / o - 1)
            sh.append({"setup": "gap_down", "ticker": t, "date": str(today), "entry": round(o, 2), "done": True,
                       "ret_pct": round((r - 0.001) * 100, 2), "note": f"gap {gap:.1f}%"})
    del sh[:-500]


def shadow_summary(st):
    out = {}
    for x in st.get("shadow", []):
        if x.get("ret_pct") is None:
            continue
        g = out.setdefault(x["setup"], {"n": 0, "wins": 0, "sum": 0.0})
        g["n"] += 1; g["wins"] += x["ret_pct"] > 0; g["sum"] += x["ret_pct"]
    return {k: {"n": v["n"], "win_pct": round(v["wins"] / v["n"] * 100), "avg_ret_pct": round(v["sum"] / v["n"], 2)} for k, v in out.items()}


# ======================================================================= review
def evaluate_setups(st, data):
    """What would each armed/skipped setup have done (daily bars, stop-first)? Feeds the auditor."""
    for s in st["setup_log"]:
        if s.get("evaluated") or s["ticker"] not in data:
            continue
        after = data[s["ticker"]][data[s["ticker"]].index > s["date"]]
        if len(after) < 8:
            continue
        res, filled = None, False
        for _, r in after.head(8).iterrows():
            if not filled:
                if r.Low <= s["entry"]:
                    filled = True
                else:
                    continue
            if r.Low <= s["stop"]:
                res = s["stop"] / s["entry"] - 1; break
            if r.High >= s["target"]:
                res = s["target"] / s["entry"] - 1; break
        s["evaluated"], s["would_fill"] = True, filled
        s["would_ret_pct"] = round(res * 100, 2) if res is not None else (round((after.Close.iloc[7] / s["entry"] - 1) * 100, 2) if filled else None)


def grade_theses(st, prices):
    today = dt.date.today()
    for th in st.get("theses", []):
        if th.get("status") != "open":
            continue
        try:
            due = dt.date.fromisoformat(th.get("catalyst_date")) + dt.timedelta(days=3)
        except Exception:
            due = dt.date.fromisoformat(th["created"]) + dt.timedelta(days=30)
        if today >= due:
            moves = {t: round((prices[t] / p - 1) * 100, 2) for t, p in (th.get("start_prices") or {}).items() if t in prices}
            avg = sum(moves.values()) / len(moves) if moves else 0
            th["result_moves_pct"] = moves
            th["status"] = "right" if (th.get("direction") == "up" and avg > 0) or (th.get("direction") == "down" and avg < 0) \
                or (th.get("direction") == "volatile" and abs(avg) > 5) else "wrong"
            th["closed"] = str(today)


def scorecard(st):
    tr = st["book"]["trades"]
    by = {}
    for x in tr:
        g = by.setdefault(x["ticker"], {"n": 0, "wins": 0, "pnl": 0.0})
        g["n"] += 1; g["wins"] += x["pnl"] > 0; g["pnl"] = round(g["pnl"] + x["pnl"], 2)
    ev = [s for s in st["setup_log"] if s.get("evaluated") and s.get("would_fill")]
    avg = lambda xs: round(sum(x["would_ret_pct"] for x in xs) / len(xs), 2) if xs else None
    return {"by_ticker": by, "trades": len(tr), "pnl": round(sum(x["pnl"] for x in tr), 2),
            "skipped_setups_that_would_fill": len([s for s in ev if s["decision"] not in ("ARM", "PAUSED")]),
            "skipped_avg_ret_pct": avg([s for s in ev if s["decision"] not in ("ARM", "PAUSED")]),
            "armed_avg_ret_pct": avg([s for s in ev if s["decision"] == "ARM"]),
            "paused_by_basket_rule": {"would_fill": len([s for s in ev if s["decision"] == "PAUSED"]),
                                      "avg_ret_pct": avg([s for s in ev if s["decision"] == "PAUSED"])},
            "agent_cost_total": st.get("spend", {}).get("total_usd"), "agent_cost_by_role": st.get("spend", {}).get("by_role"),
            "shadow": shadow_summary(st), "ranking": st.get("ranking", {}).get("scores"),
            "strategist_theses": {"right": sum(1 for x in st.get("theses", []) if x.get("status") == "right"),
                                  "wrong": sum(1 for x in st.get("theses", []) if x.get("status") == "wrong")}}


def fill_check(st, data, today, thr=0.3):
    """Paper limit orders fill the moment the price touches them; real ones often need the price to trade THROUGH.
    Research 2026-11-23 (support buys, Dec 2023-Nov 2026): requiring a 0.3% trade-through cut the average trade from
    +0.44% to +0.15% and the newer half went negative. So every support fill is checked against the day's real low/high
    and the honest record (touch-only fills removed) is kept next to the paper one."""
    book = st["book"]

    def bar(t):
        d = data.get(t)
        if d is None or not len(d) or d.index[-1].date() != today:
            return None
        return float(d.Low.iloc[-1]), float(d.High.iloc[-1])
    for t, lots in book["lots"].items():
        L = lots.get("trade") or {}
        if L.get("qty", 0) > 1e-6 and L.get("opened") == str(today) and not L.get("fill_quality"):
            b = bar(t)
            if b:
                L["fill_quality"] = "touch-only" if b[0] >= L["entry"] * (1 - thr / 100) else "traded through"
    for r in book["trades"]:
        if r.get("setup") == "patient_level":
            if str(r.get("exit_time") or "")[:10] == str(today) and r.get("why_out") == "target hit" and not r.get("exit_fill"):
                b = bar(r["ticker"])
                if b:
                    r["exit_fill"] = "touch-only" if b[1] <= r["exit"] * (1 + thr / 100) else "traded through"
    sup = [r for r in book["trades"] if r.get("entry_fill") or r.get("exit_fill")]
    honest = [r for r in sup if r.get("entry_fill") != "touch-only"]
    adj = lambda r: (r.get("realistic_pnl", r["pnl"]) if r.get("exit_fill") != "touch-only" else
                     round((r.get("realistic_pnl", r["pnl"])) - r["dollars"] * 0.5 / 100, 2))  # a missed target usually means a worse exit
    st["fill_honesty"] = {"checked_trades": len(sup), "touch_only_entries": sum(1 for r in sup if r.get("entry_fill") == "touch-only"),
                          "touch_only_exits": sum(1 for r in sup if r.get("exit_fill") == "touch-only"),
                          "paper_pnl": round(sum(r["pnl"] for r in sup), 2), "honest_pnl": round(sum(adj(r) for r in honest), 2),
                          "note": "Honest = drop trades whose buy only touched the price, charge real costs, and take 0.5% off target exits that only touched."}
    return st["fill_honesty"]


def _prev_close(data, t, today):
    if t not in data:
        return None
    c = data[t].Close.dropna()
    c = c[[d < today for d in c.index.date]]  # works for tz-aware and plain dates
    return float(c.iloc[-1]) if len(c) else None


def day_attribution(st, data, prices, today, eq):
    """Every day (green or red): which positions made or lost the money, what the market and the basket did, which
    rules acted. Kept in st['day_book'] so red days can be studied as a group later, not reacted to one at a time."""
    book = st["book"]
    eqs = [e for e in book["equity"] if e[0] < str(today)]
    prev = eqs[-1][1] if eqs else CFG["capital_cap"]
    contrib = {}
    for t, lots in book["lots"].items():
        pc, px = _prev_close(data, t, today), prices.get(t)
        if not (pc and px):
            continue
        for kind, L in lots.items():
            q = L.get("qty", 0)
            if q > 1e-6:
                opened_today = L.get("opened") == str(today)
                base = (L["cost"] / q) if opened_today else pc
                contrib[f"{t} {kind}"] = round(q * (px - base), 2)
    rets = {t: (prices[t] / _prev_close(data, t, today) - 1) * 100 for t in T if prices.get(t) and _prev_close(data, t, today)}
    spc = _prev_close(data, "SPY", today)
    spy_d = round((prices["SPY"] / spc - 1) * 100, 2) if spc and prices.get("SPY") else None
    trend = st.get("park_trend") or {}
    e = {"date": str(today), "equity": round(eq, 2), "day_usd": round(eq - prev, 2), "day_pct": round((eq / prev - 1) * 100, 2),
         "spy_pct": spy_d, "basket_pct": round(sum(rets.values()) / len(rets), 2) if rets else None,
         "spy_above_200d": trend.get("above"), "by_position": dict(sorted(contrib.items(), key=lambda kv: kv[1])),
         "rules_acted": [o.get("note", "")[:60] for o in st["orders_log"] if o["time"].startswith(str(today))][:12],
         "closed_today": [x["ticker"] for x in book["trades"] if str(x.get("exit_time", "")).startswith(str(today))]}
    db = st.setdefault("day_book", [])
    if not db:  # first run: seed earlier days from the equity history (totals only, no breakdown)
        pe = CFG["capital_cap"]
        for d, v, *_ in eqs:
            db.append({"date": d, "equity": v, "day_usd": round(v - pe, 2), "day_pct": round((v / pe - 1) * 100, 2), "spy_pct": None,
                       "by_position": {}, "seeded": True})
            pe = v
    db[:] = [x for x in db if x["date"] != str(today)] + [e]
    del db[:-400]
    if e["day_usd"] < 0:
        worst = ", ".join(f"{k} ${v:+.2f}" for k, v in list(e["by_position"].items())[:3]) or "no positions"
        f2 = lambda v: "n/a" if v is None else f"{v:+.2f}%"
        feed.post("officer", f"Why today was red: account {e['day_pct']:+.2f}% (${e['day_usd']:+.2f}). S&P {f2(spy_d)}, our basket "
                  f"{f2(e['basket_pct'])} on average. Biggest drags: {worst}. Rules that acted today: "
                  f"{len(e['rules_acted'])}. {day_book_summary(st)['line']}", [], kind="data",
                  art={"big": f"Red day {e['day_pct']:+.2f}%", "sub": f"S&P {f2(spy_d)}, basket {f2(e['basket_pct'])}"})
    return e


def day_book_summary(st):
    db = st.get("day_book", [])
    red = [d for d in db if d["day_usd"] < 0]
    if not db:
        return {"line": "First day on record."}
    beat = sum(1 for d in red if d.get("spy_pct") is not None and d["day_pct"] > d["spy_pct"])
    line = (f"Record so far: {len(red)} red of {len(db)} days; on red days we lost {sum(d['day_pct'] for d in red) / max(1, len(red)):+.2f}% "
            f"on average and did better than the S&P {beat} of {len(red)} times." if red else f"{len(db)} days on record, none red.")
    if len(red) >= 20:
        line += " Enough red days to test for a pattern; the researcher checks this on Fridays."
    return {"line": line, "days": len(db), "red": len(red), "red_beat_spy": beat}


def review(st, desk, data, prices, today, brk_state):
    # Friday's weekly pieces (strategist, auditor, drift check, practice-trade lessons). If a Friday was missed, the next review catches up.
    lw = st["flags"].get("weekly_review_done")
    is_weekly = today.weekday() == 4 or not lw or lw < str(today - dt.timedelta(days=7))
    if is_weekly:
        st["flags"]["weekly_review_done"] = str(today)
    try:
        fh = fill_check(st, data, today)
        if fh.get("checked_trades"):
            feed.post("officer", f"Honest fills check: of {fh['checked_trades']} support trades, {fh['touch_only_entries']} buys and "
                      f"{fh['touch_only_exits']} target sells only touched the price (a real order might not have filled). "
                      f"Paper P&L ${fh['paper_pnl']:+.2f}; honest P&L ${fh['honest_pnl']:+.2f}.", [], kind="data",
                      art={"big": f"Honest P&L ${fh['honest_pnl']:+.2f}", "sub": f"Paper says ${fh['paper_pnl']:+.2f}"})
    except Exception as e:
        print("fill check", e)
    book = st["book"]
    b = st["benchmark"]
    if b["shares"] is None:
        b["shares"] = {"SPY": CFG["capital_cap"] / prices["SPY"]}
    bh = sum(b["shares"][t] * prices.get(t, 0) for t in b["shares"])
    b["equity"].append([str(today), round(bh, 2)])
    eq = account.equity(book, prices)
    book["equity"].append([str(today), round(eq, 2), round(account.core_value(book, prices), 2), round(account.trade_value(book, prices), 2)])
    try:
        for d in judgment.resolve(st, prices, today):
            feed.post("officer", f"Scoring the PM's override: {d['t']} {judgment.NOTES[d['setup']]['name']} at x{d['mult']} "
                      f"({d['reason'][:100]}). The stock moved {d['move_pct']:+.1f}% since, so the override was worth "
                      f"${d['value']:+.2f} vs the plain rule.", [d["t"]], kind="data")
    except Exception as e:
        print("judgment resolve", e)
    try:
        day_entry = day_attribution(st, data, prices, today, eq)
    except Exception as e:
        day_entry = None
        print("day attribution", e)
    evaluate_setups(st, data)
    try:  # Darwin scoreboard: each rule's live trades vs its backtest (flags only)
        spy = {str(d)[:10]: float(c) for d, c in data["SPY"]["Close"].dropna().tail(600).items()} if "SPY" in data else None
        st["scoreboard"] = darwin.build(st, spy)
    except Exception as e:
        print("scoreboard", e)
    memory.fill_reactions(st, data)
    grade_theses(st, prices)
    officer = {"settled_cash": round(account.settled_cash(book, today), 2), "cash": round(book["cash"], 2),
               "realized_short_term_gains": book["realized_st"], "wash_sale_flags": book["wash_flags"][-5:], "brakes": brk_state}
    try:
        real = BROKER["b"].positions()
        mism = {t: {"bot": round(sum(l["qty"] for l in book["lots"].get(t, {}).values()), 4), "broker": round(real.get(t, {}).get("qty", 0), 4)}
                for t in set(list(real) + list(book["lots"]))}
        officer["position_mismatch"] = {t: v for t, v in mism.items() if abs(v["bot"] - v["broker"]) > 0.001}
        if officer["position_mismatch"]:
            notify("Books don't match broker", json.dumps(officer["position_mismatch"])[:250], tags="warning")
    except Exception as e:
        officer["position_mismatch"] = f"check failed: {e}"[:120]
    st["officer"] = officer
    packet = {"date": str(today), "weekday": today.strftime("%A"), "goal": "+5% per week (not forced)", "lineup": T,
              "ALL_POSITIONS_NOW": positions_view(st, prices),
              "equity": round(eq, 2), "start": CFG["capital_cap"], "spy_buy_and_hold": round(bh, 2),
              "week_pct": brk_state["week_pct"], "day_pct": brk_state["day_pct"],
              "open_trades": {t: account.lot(book, t, "trade") for t in traded(st) if account.lot(book, t, "trade")["qty"] > 1e-6},
              "armed": st["armed"], "waiting": {t: c for t, c in st["candidates"].items() if t not in st["armed"]},
              "trades_closed_today": [x for x in book["trades"] if str(x.get("exit_time", "")).startswith(str(today))],
              "orders_today": [o for o in st["orders_log"] if o["time"].startswith(str(today))],
              "why_today_moved": day_entry,
              "day_book_so_far": day_book_summary(st),
              "red_day_rule": "On a red day, say whether any rule was broken or misfired (that is a fix) or whether it was the normal "
                              "cost of holding through a down market (that is not). Never change a rule because of one day; a pattern "
                              "needs many red days and a written test.",
              "desk_today": [{k: e.get(k) for k in ("ticker", "trigger", "result", "headline")} for e in st.get("desk_log", [])
                             if e.get("time", "").startswith(str(today))], "officer": officer}
    try:
        sh = shadow.run_daily(st)
        if sh.get("new"):
            feed.post("shadow", ("First run: replayed the last 60 days. " if sh.get("backfill") else "") +
                      f"{sh['new']} practice trades closed: {sh['wins']} wins, {sh['new'] - sh['wins']} losses, "
                      f"{sh['sumR']:+.2f}R in total (R = what one trade risks). Best: {sh['best']}. {sh['total']:,} practice trades on record.", kind="data",
                      art={"big": f"{sh['new']:,} practice trades", "sub": f"{sh['wins']} won, {sh['new'] - sh['wins']} lost, {sh['sumR']:+.1f}R. No money involved."})
        else:
            feed.post("shadow", "No practice trades closed today.", kind="data")
    except Exception as e:
        feed.post("system", f"Shadow desk failed: {e}"[:200])
    try:
        memory_daily(st, data)
    except Exception as e:
        print("desk memory daily failed", e)
    if CFG.get("research_lab", {}).get("daily", True):
        research_run(st, desk)
    if is_weekly:
        try:
            lr = shadow.learn_report(st)
            st["learn_report"] = lr
            if lr["status"] == "collecting":
                feed.post("shadow", f"Weekly lessons: still collecting ({lr['n']} practice trades; patterns need 120+).", kind="learn")
            else:
                pats = "; ".join(f"{p['what']} {p['direction']} ({p['older_vs_avg_R']:+.2f}R then {p['newer_vs_avg_R']:+.2f}R, n={p['n']})"
                                 for p in lr["patterns"]) or "nothing held up in both halves"
                feed.post("shadow", f"Weekly lessons from {lr['n']:,} practice trades (avg {lr['avg_R']:+.3f}R): {pats}. "
                          "These are candidates; each still needs a written-rule test.", kind="learn",
                          art={"big": "This week's lessons", "sub": f"{len(lr['patterns'])} pattern(s) held up twice. Still unproven."})
        except Exception as e:
            feed.post("system", f"Learn report failed: {e}"[:200])
    if is_weekly and st.get("scoreboard"):  # Darwin: every rule's live record vs its backtest, once a week
        try:
            sb = st["scoreboard"]
            feed.post("drift", darwin.post_text(sb), kind="data",
                      art={"big": "Rule scoreboard", "sub": f"Behind their backtest: {', '.join(sb['broken'])}" if sb["broken"] else
                           ("Running below their backtest: " + ", ".join(sb["weakening"]) if sb["weakening"] else "No rule behind its backtest")})
            if sb["broken"]:
                notify("Rule behind its backtest", sb["line"][:250], tags="chart_with_downwards_trend")
        except Exception as e:
            print("scoreboard post", e)
    if is_weekly:  # feedback loop: is each live signal still behaving like its research said?
        try:
            dr = signals.weekly_drift(st)
            packet["signal_drift"] = dr
            nice = {"asia_gap_nowcast": "Asia nowcast", "patient_levels": "The strategy"}
            stat = {"healthy": "working as researched", "weakening": "weakening", "broken": "broken", "collecting": "still collecting trades"}
            feed.post("drift", "Weekly check against the research: " + "; ".join(f"{nice.get(k, k)}: {stat.get(v.get('status'), v.get('status'))}"
                      + (f" (link to the open {v['avg_corr']})" if v.get('avg_corr') is not None else "")
                      + (f" ({v['n']} trades)" if v.get('n') else "") for k, v in dr["signals"].items()) + ".", kind="data",
                      art={"big": "Weekly check: " + ("all healthy" if all(v.get("status") in ("healthy", "collecting") for v in dr["signals"].values()) else "something slipped"),
                           "sub": "Live results compared with what the research promised"})
            bad = {k: v["status"] for k, v in dr["signals"].items() if v.get("status") in ("weakening", "broken")}
            if bad:
                notify("Signal drift", ", ".join(f"{k}: {v}" for k, v in bad.items())
                       + ". Check research/signals_registry.json retire rules.", tags="chart_with_downwards_trend")
        except Exception as e:
            print("drift check failed", e)
    with feed.thread(f"Daily review {today:%a %b %d}" + (" + weekly strategy" if is_weekly else ""), T, kind="review"):
        closed = [x for x in book["trades"] if str(x.get("exit_time", "")).startswith(str(today))]
        feed.say("officer", f"Numbers for the reviewer: account ${eq:,.2f} vs ${CFG['capital_cap']:,.0f} start, "
                 f"{brk_state['week_pct']:+.2f}% this week; the S&P buy-and-hold would be at ${bh:,.2f}. "
                 f"{len(closed)} trade(s) closed today. Settled cash ${officer['settled_cash']:,.2f}.")
        rev = None
        if desk.available:
            try:
                rev = desk.reviewer(packet, weekly=is_weekly)
                if is_weekly:
                    ch = learning.update_weights(st, CFG, today) if CFG["learning"]["enabled"] else {}
                    sc = scorecard(st)
                    sc["learning"] = ch
                    sc["postmortem_verdicts"] = {v: sum(1 for p in st.get("postmortems", []) if p.get("verdict") == v)
                                                 for v in ("bad_setup", "bad_execution", "regime_mismatch", "news_shock", "noise")}
                    au = desk.auditor(sc)
                    try:
                        sg = desk.strategist({"date": str(today), "lineup": T, "watchlist": CFG["watchlist"],
                                              "memory_playbook": {t: memory.playbook(st, t) for t in T},
                                              "material_news": [{k: e[k] for k in ("ticker", "type", "title", "date", "r1", "r5")}
                                                                for e in st.get("event_memory", [])][-60:],
                                              "intel_trends": dict(list(st.get("intel_history", {}).items())[-20:]),
                                              "open_theses": active_theses(st), "graded_theses": [x for x in st.get("theses", []) if x.get("status") != "open"][-10:],
                                              "calendar": (st.get("brief") or {}).get("calendar"), "radar": st.get("radar")})
                        for th in (sg.get("theses") or [])[:3]:
                            th.update(created=str(today), status="open", start_prices={t: round(prices[t], 2) for t in th.get("tickers", []) if t in prices})
                            st.setdefault("theses", []).append(th)
                            if th.get("conviction") == "high":
                                notify(f"Strategist: {', '.join(th.get('tickers', []))} ({th.get('direction')})",
                                       f"{th.get('thesis', '')[:180]} Catalyst: {th.get('catalyst', '')[:60]} {th.get('catalyst_date', '')}.", tags="crystal_ball")
                        st["theses"] = st.get("theses", [])[-60:]
                        st["strategy_note"] = sg.get("summary")
                    except Exception as e:
                        print("strategist failed", e)
                    try:  # Jackpot desk (paper): weekly review of open theses (cheap model), then at most one new thesis
                        _jp = lambda txt, tk: feed.post("jackpot", txt, [t for t in tk if t], kind="decision")
                        if (CFG.get("jackpot") or {}).get("enabled", True):
                            jackpot.review(st, desk, today, _jp)
                            jackpot.propose(st, desk, today, eq, _jp)
                    except Exception as e:
                        print("jackpot weekly", type(e).__name__, secrets_guard.scrub(str(e))[:160])
                    st["audits"].append({"date": str(today), "scorecard": sc, "auditor": au})
                    del st["audits"][:-20]
            except Exception as e:
                print("review failed", e)
    headline = (rev or {}).get("headline") or f"Account ${eq:.2f} ({brk_state['week_pct']:+.2f}% this week)"
    st["reviews"].append({"date": str(today), "headline": headline, "markdown": (rev or {}).get("review_markdown") or "_Agents off: numbers only._",
                          "equity": round(eq, 2), "bh": round(bh, 2), "week_pct": brk_state["week_pct"]})
    del st["reviews"][:-60]
    if CFG["notify"]["daily_review"]:
        notify("Daily review", f"{headline} | week {brk_state['week_pct']:+.2f}% vs +5% goal | SPY hold ${bh:.2f}", tags="memo")
    try:
        if CFG["promotion_gate"]["enabled"]:
            before = (st.get("gate") or {}).get("passed")
            st["gate"] = gate.evaluate(st, CFG)
            if st["gate"].get("passed") and not before:
                notify("Promotion gate PASSED", f"Paper record: Deflated Sharpe {st['gate']['dsr']} over {st['gate']['days']} days, "
                       f"worst drop {st['gate']['maxdd_pct']}%. Live trading is now allowed by the gate.", tags="trophy", priority="high", act=True)
    except Exception as e:
        print("gate failed", e)


# ======================================================================= cycle
def cycle(st, desk, br, ex, force=()):
    now = market.now_et()
    today = now.date()
    if (now.weekday() == 0 and now.time() >= dt.time(8, 0)) or "rank" in force or not st.get("ranking"):
        weekly_rank(st, force="rank" in force)
    T[:] = st["active"]
    tick = traded(st)
    extra = list(dict.fromkeys(["SPY", park_ticker(st), park_target(st)]))
    data, prices = market.fetch(tick + [x for x in extra if x not in tick])
    for t in tick + extra:  # a ticker Yahoo failed to send keeps its last known price
        if t not in prices and (st.get("last_prices") or {}).get(t):
            prices[t] = st["last_prices"][t]
    st["last_prices"], st["last_cycle"] = {t: round(prices[t], 2) for t in tick + extra if t in prices}, now.strftime("%Y-%m-%d %H:%M ET")
    LAST["data"] = data
    try:  # last 30 daily closes per stock, for the trade hover cards on the page
        st["spark"] = {t: [[str(i.date()), round(float(c), 2)] for i, c in data[t].Close.dropna().tail(30).items()] for t in tick if t in data}
    except Exception as e:
        print("spark", e)
    book = st["book"]
    is_open = market.market_open() or "close" in force or "morning" in force
    if is_open:
        process_fills(st, br, ex, today)
    brk_state = account.brakes(book, prices, CFG, today)
    if unleashed() and (brk_state.get("killed") or brk_state.get("risk_mult", 1) < 1):
        # paper keeps learning through a bad stretch; the drop still counts against the promotion gate
        if brk_state.get("killed"):
            notify_once(st, "paper_kill", "Paper account down 20%+",
                        "On real money this would stop all trading. On paper it keeps going so the team keeps learning; "
                        "the drop still counts against the promotion gate.")
        brk_state["killed"], brk_state["risk_mult"] = False, 1.0
    if not ops.check(st, CFG, notify, prices, brk_state["equity"], book["lots"], market.INTRADAY, market.market_open()):
        brk_state["no_new_today"], brk_state["ops_halt"] = True, True
    if not gate.live_entries_allowed(st, CFG, br.name):
        brk_state["no_new_today"], brk_state["gate_block"] = True, True
        notify_once(st, "gate_block", "Live buys blocked by the promotion gate",
                    "The paper record hasn't passed yet (Deflated Sharpe, net-of-cost halves, drawdown). Exits and stops "
                    "still run. Set live_override true in config.json to trade live anyway.")
    st["brakes"] = brk_state
    if market.market_open() or not st.get("equity_intraday"):  # the home-screen chart
        ei = st.setdefault("equity_intraday", [])
        ei.append([now.strftime("%Y-%m-%d %H:%M"), round(brk_state["equity"], 2)])
        del ei[:-4000]
    # weekly reviews run after the close / on the weekend, so they sit outside the market-hours block (each on its own guard)
    _safe(st, "questioner", questioner, st, desk, prices, now)
    _safe(st, "mistakes_review", mistakes_review, st, desk, today, now)
    _safe(st, "pattern_lab_daily", pattern_lab_daily, st, desk, today, now)
    _safe(st, "team_review", team_review, st, desk, today, now)
    _safe(st, "social_listen", social_listen, st, today, now)
    _safe(st, "announce_answers", announce_answers, st, today, now)
    _safe(st, "radar_daily", radar_daily, st, desk, data, today, now)
    _safe(st, "radar_sweep", radar_sweep, st, desk, today, now)
    _safe(st, "nuclear_weekly", nuclear_weekly, st, desk, prices, today, now)
    _safe(st, "red_team", red_team, st, desk, prices, today, now)
    _safe(st, "galapagos_market", galapagos_market, st, desk, ex, prices, now, is_open)  # AI islands; the Kraken's live picks
    if is_open:
        if (st["flags"].get("morning_done") != str(today) and now.time() >= dt.time(9, 31)) or "morning" in force:
            if now.time() >= dt.time(9, 31) and market.market_open():  # a forced test meeting before the open must not use up the real one
                st["flags"]["morning_done"] = str(today)
            _safe(st, "morning", morning, st, desk, br, ex, data, prices, today, brk_state)
            _safe(st, "process_fills", process_fills, st, br, ex, today)
        _safe(st, "manage_open", manage_open, st, ex, prices, today, brk_state)
        _safe(st, "process_fills", process_fills, st, br, ex, today)
        _safe(st, "ah_dip_exit", ah_dip_exit, st, ex, prices, today, now)
        _safe(st, "ah_bank", ah_bank, st, ex, prices, today, now)
        _safe(st, "cover_negative", cover_negative, st, ex, today)
        _safe(st, "judgment_tick", judgment_tick, st, desk, prices, today, now, brk_state)
        # each rule runs on its own: one rule crashing no longer silently skips every rule after it in the cycle
        _safe(st, "gap_bank", gap_bank, st, ex, data, prices, today, now)
        _safe(st, "gapdown_shadow", gapdown_shadow, st, data, prices, today, now)
        _safe(st, "afterhours.score", afterhours.score, st, today, now, prices, market.cclock(now))
        _safe(st, "process_fills", process_fills, st, br, ex, today)
        _safe(st, "panic_check", panic_check, st, desk, ex, data, prices, today, brk_state, now, force="panic" in force)
        _safe(st, "auto_check", auto_check, st, desk, ex, data, prices, today, brk_state, now)
        _safe(st, "team_session", team_session, st, desk, ex, prices, today, brk_state, now)
        _safe(st, "sharp_drop_check", sharp_drop_check, st, ex, prices, today, brk_state, now)
        _safe(st, "signal_trades", signal_trades, st, ex, prices, today, brk_state, now)
        _safe(st, "holiday_trades", holiday_trades, st, ex, prices, today, brk_state, now)
        _safe(st, "earnings_pop_check", earnings_pop_check, st, ex, prices, today, now, brk_state)
        _safe(st, "seasonal_check", seasonal_check, st, ex, data, prices, today, now)
        _safe(st, "process_fills", process_fills, st, br, ex, today)
        _safe(st, "park_check", park_check, st, ex, prices, today, now)
        _safe(st, "process_fills", process_fills, st, br, ex, today)
        _safe(st, "options_mark", options_mark, st, today, now)
        _safe(st, "score_calls", score_calls, st, prices, today)
        _safe(st, "watch_mistakes", watch_mistakes, st, prices, data, today, now)
        try:
            refresh_candidates(st, desk, data, prices, today, brk_state)
            arm(st, ex, prices, today, brk_state)
            process_fills(st, br, ex, today)
        except Exception as e:
            traceback.print_exc()
    try:
        premarket(st, desk, prices, today)
    except Exception as e:
        print("premarket failed", e)
    if (now.weekday() < 5 and dt.time(9, 0) <= now.time() < dt.time(9, 29) and not market.is_holiday(today)
            and (st.get("morning") or {}).get("date") != str(today)):
        try:  # the full morning meeting, before the bell
            st["morning"] = {"date": str(today), "prepped": False}
            morning_prep(st, desk, data, prices, today, brk_state)
        except Exception as e:
            traceback.print_exc()
    _safe(st, "intel_tick", intel_tick, st, today, force="intel" in force)
    _safe(st, "ah_dip_check", ah_dip_check, st, ex, today, now)
    _safe(st, "ah_bank", ah_bank, st, ex, st.get("last_prices") or {}, today, now)
    try:  # did every scheduled job run? (alerts + one automatic retry)
        watchdog.check(st, now, market.cclock, market.is_holiday,
                       lambda title, body: notify(title, body, tags="rotating_light", who="watchdog"),
                       lambda msg: feed.post("watchdog", msg, [], kind="alert", art={"big": "Missed job", "sub": msg[:90]}))
    except Exception as e:
        print("watchdog", e)
    if time.time() - st.get("dossier_at", 0) >= 1800 or "intel" in force:
        st["dossier_at"] = time.time()
        try:
            dossier.build_all(st, data, list(T))
        except Exception as e:
            print("stock files failed", e)
    hawk = hawk_events(st)
    try:
        huddle(st, desk, ex, data, prices, today, brk_state, hawk)
    except Exception as e:
        print("huddle failed", e)
    handle_owner_posts(st, desk, ex, data, prices, today, brk_state)
    handle_news(st, desk, ex, data, prices, today, brk_state)
    _safe(st, "radar_live", radar_live, st, desk, data, today, now)
    _safe(st, "keep_records", keep_records, st, today, now)
    _safe(st, "money_week", money_week, st, today, now)
    trading_day = now.weekday() < 5 and not market.is_holiday(today)  # Thanksgiving, Christmas...: no close routine, no review
    if ((trading_day and dt.time(15, 40) <= market.cclock(now) <= dt.time(15, 58)) or "close" in force) \
            and st["flags"].get("close_done") != str(today):
        st["flags"]["close_done"] = str(today)
        close_routine(st, desk, ex, data, prices, today, brk_state)
        process_fills(st, br, ex, today)
    if ((trading_day and dt.time(16, 5) <= now.time() <= dt.time(19, 0)) or "review" in force) \
            and st["flags"].get("review_done") != str(today):
        if trading_day and dt.time(16, 5) <= now.time() <= dt.time(19, 0):  # a forced test review must not use up the real one
            st["flags"]["review_done"] = str(today)
        review(st, desk, data, prices, today, account.brakes(book, prices, CFG, today))
    if trading_day and now.time() >= dt.time(16, 10):
        try:
            reconcile(st, br, today)
        except Exception as e:
            print("reconcile", e)
    cutoff = str(today - dt.timedelta(days=10))
    for k in [k for k in st["flags"] if (m_ := re.search(r"\d{4}-\d\d-\d\d", k)) and m_.group(0) < cutoff]:  # a date anywhere in the key
        del st["flags"][k]
    os.makedirs(os.path.join(ROOT, "orders"), exist_ok=True)
    json.dump({"date": str(today), "broker": br.name, "orders": [o for o in st["orders_log"] if o["time"].startswith(str(today))]},
              open(os.path.join(ROOT, "orders", "today.json"), "w"), indent=1)


def save_guard(st, now):
    """Faudel, Nov 30: "Before every save or push, check every outgoing file for the actual value of every key and
    private setting in the VM's env file. If any value shows up anywhere, block the push, fix it, and alert me."
    True = safe to push. A check that can't run blocks the push too (alert after three in a row)."""
    g = st.setdefault("secrets_guard", {"blocked": [], "check_errors": 0})
    try:
        hits = secrets_guard.outgoing(ROOT)
        g["check_errors"] = 0
    except Exception as e:
        g["check_errors"] = g.get("check_errors", 0) + 1
        print("secrets guard: check failed", type(e).__name__, str(e)[:120])
        if g["check_errors"] >= 3:
            notify_once(st, "secrets_check", "Saves paused: leak check not running",
                        f"The check for keys in outgoing files failed {g['check_errors']} times in a row ({type(e).__name__}), so "
                        "nothing is pushed until it works again. The bot keeps trading; the page waits.")
        return False
    g["checked_at"] = now.strftime("%Y-%m-%d %H:%M")
    if not hits:
        return price_guard(st, now)
    names = sorted({n for h in hits for n in h["names"]})
    paths = sorted({h["path"] for h in hits})
    done = secrets_guard.fix(ROOT, hits, f"desk {now:%F %H:%M} (leak check: hid {', '.join(names)} in {len(paths)} file(s))")
    again = secrets_guard.outgoing(ROOT)
    ok_ = not again
    g["blocked"] = (g.get("blocked") or [])[-20:] + [{"at": now.strftime("%Y-%m-%d %H:%M"), "settings": names, "files": paths[:10],
                                                     "fixed": ok_, "kept_on_vm": done.get("kept_local")}]
    notify_once(st, f"secrets_block:{now:%H}:{','.join(names)}", "Save blocked: private value in a file",
                f"{', '.join(names)} showed up in {', '.join(paths[:5])}{' and more' if len(paths) > 5 else ''}. "
                + ("Hid it and pushed the clean version." if ok_ else
                   "It is still there after the fix, so saves stay blocked until it's gone (ask Claude).")
                + (f" Kept off GitHub: {', '.join(done['kept_local'][:5])}." if done.get("kept_local") else ""))
    return ok_ and price_guard(st, now)


def price_guard(st, now):
    """Faudel, Dec 3: "add a price check to the push guard, like the key check, so raw prices can't reach the public repo
    again." Every outgoing file is checked (pricepublic.find); one with raw prices is taken out of the push and kept on
    the VM, and Faudel is told. True = safe to push."""
    g = st.setdefault("price_guard", {"blocked": [], "check_errors": 0})
    try:
        hits = pricepublic.outgoing(ROOT)
        g["check_errors"] = 0
    except Exception as e:
        g["check_errors"] = g.get("check_errors", 0) + 1
        print("price guard: check failed", type(e).__name__, str(e)[:120])
        if g["check_errors"] >= 3:
            notify_once(st, "price_check", "Saves paused: price check not running",
                        f"The check for raw prices in outgoing files failed {g['check_errors']} times in a row "
                        f"({type(e).__name__}), so nothing is pushed until it works again. The bot keeps trading.")
        return False
    g["checked_at"] = now.strftime("%Y-%m-%d %H:%M")
    prose = [h for h in hits if h["path"].startswith(pricepublic.NO_PROSE_PRICES)
             and all(w.startswith("prices written into") for w in h["why"])]
    if prose:  # the islands' words: take the prices out where they are and push the clean version (no alert needed)
        fixed = pricepublic.strip_files(ROOT, sorted({h["path"] for h in prose}))
        pricepublic.refold(ROOT, f"desk {now:%F %H:%M} (price check: took the prices out of {len(fixed)} islands file(s))")
        g["cleaned"] = (g.get("cleaned") or [])[-20:] + [{"at": now.strftime("%Y-%m-%d %H:%M"), "files": fixed[:10]}]
        hits = pricepublic.outgoing(ROOT)
    if not hits:
        return True
    why = sorted({w for h in hits for w in h["why"]})
    kept = pricepublic.keep_local(ROOT, hits, f"desk {now:%F %H:%M} (price check: kept {len(hits)} file(s) with raw prices on the VM)")
    ok_ = not pricepublic.outgoing(ROOT)
    g["blocked"] = (g.get("blocked") or [])[-20:] + [{"at": now.strftime("%Y-%m-%d %H:%M"), "files": kept[:10], "fixed": ok_, "why": why}]
    notify_once(st, f"price_block:{now:%F}:{','.join(kept[:3])}", "Save blocked: raw prices in a file",
                f"{', '.join(kept[:5])}{' and more' if len(kept) > 5 else ''} had raw prices ({'; '.join(why)}), so they stay on "
                "the VM and out of the public repo. " + ("The rest was pushed." if ok_ else "Saves stay blocked until it's fixed (ask Claude)."))
    return ok_


def secrets_sweep(st):
    """After the Nov 30 lock-down, and again whenever the set of keys and private settings changes (Dec 1: six new keys):
    every file in the repo and on the page checked for every private value. Data files are cleaned (the next save pushes
    them); a private value inside code is reported, never rewritten. Names only, never values, in the post and alerts."""
    cov = secrets_guard.coverage()
    g = st.setdefault("secrets_guard", {"blocked": [], "check_errors": 0})
    g["coverage"] = cov
    last = g.get("sweep") or {}
    if st["flags"].get("secrets_sweep_v1") and (last.get("names") == cov["covered"]
                                               or (last.get("names") is None and last.get("settings_checked") == len(cov["covered"]))):
        last["names"] = cov["covered"]
        return None
    new_names = sorted(set(cov["covered"]) - set(last.get("names") or [])) if last else []
    now_s = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    st["flags"]["secrets_sweep_v1"] = st["flags"].get("secrets_sweep_v1") or now_s
    r = secrets_guard.sweep(ROOT)
    extra = [x["path"] for x in r["fixed"] if not x["path"].startswith(secrets_guard.SAVED)]
    for p in extra:  # cleaned files the regular save doesn't add (research files written by the researchers)
        os.system(f"cd {ROOT} && git add -- '{p}' >/dev/null 2>&1")
    g["sweep"] = {"at": now_s, "checked": r["checked"], "fixed": [x["path"] for x in r["fixed"]], "code": [x["path"] for x in r["code"]],
                  "binary": [x["path"] for x in r["binary"]], "settings_checked": len(cov["covered"]), "names": cov["covered"],
                  "new": new_names}
    found = r["fixed"] + r["code"] + r["binary"]
    if found:
        names = sorted({n for x in found for n in x["names"]})
        notify_once(st, f"secrets_sweep:{now_s}", "Private values found in the repo",
                    f"{', '.join(names)} showed up in {len(found)} file(s). Cleaned: {', '.join(x['path'] for x in r['fixed'][:5]) or 'none'}."
                    + (f" In code (not touched, ask Claude): {', '.join(x['path'] for x in r['code'][:5])}." if r["code"] else "")
                    + (f" In binary files (ask Claude): {', '.join(x['path'] for x in r['binary'][:5])}." if r["binary"] else ""))
    if cov["not_hideable"]:
        notify_once(st, "secrets_short:" + ",".join(cov["not_hideable"]), "A key is too short to hide",
                    f"{', '.join(cov['not_hideable'])}: under 5 characters (or only digits), so the leak guard can't tell it apart "
                    "from ordinary text. A longer value would let it be hidden everywhere.")
    feed.post("engineer", "Leak check" + (f" for the new keys ({', '.join(new_names)})" if new_names else "") + f": went through all "
              f"{r['checked']} files in the repo and the page for the values of {len(cov['covered'])} keys and private settings. "
              + (f"Found and cleaned {len(r['fixed'])} file(s)" + (f"; {len(r['code'])} code file(s) need a look" if r["code"] else "") + "."
                 if found else "None found.")
              + " Every save is checked before it's pushed, and keys are hidden from errors and logs.", [], kind="learn")
    return r


def main():
    args = sys.argv[1:]
    st = load_state()
    desk = Desk(CFG, st)
    DESK["d"] = desk
    if os.environ.get("GITHUB_ACTIONS") and CFG.get("runner") == "vm" and args and args[0] in ("loop", "once"):
        print("runner is 'vm': GitHub run skipped so two copies never trade at once"); return
    try:
        if os.environ.get("AUTO_GIT") == "1":
            secrets_sweep(st)  # once: anything private already in the repo or on the page
    except Exception as e:
        print("secrets sweep", type(e).__name__, str(e)[:120])
    if os.environ.get("AUTO_GIT") == "1":  # GitHub's history rewritten while we were down? Move onto it before anything else
        try:
            sg_ = syncguard.check(st, ROOT, market.now_et(), alert=lambda k, t, b: notify_once(st, k, t, b))
            if sg_ != "ok":
                print("history sync at start:", sg_, flush=True)
            if sg_ == "resynced-code":
                save_state(st)
                sys.exit(0)  # the new history brought new code: systemd starts us again on it
        except SystemExit:
            raise
        except Exception as e:
            print("history sync at start", type(e).__name__, str(e)[:160])
    br = brk.make(CFG, st)
    BROKER["b"] = br
    st["broker"] = br.name
    ex = Exec(st, br)
    force = tuple(a.replace("--force-", "") for a in args if a.startswith("--force-"))
    if args and args[0] == "owner-post":
        import time as _t
        inbox.LOCAL.append({"id": f"local-{_t.time():.0f}", "time": _t.time(), "text": " ".join(a for a in args[1:] if not a.startswith("--"))[:500]})
        cycle(st, desk, br, ex, force)
    elif not args or args[0] == "once":
        cycle(st, desk, br, ex, force)
    elif args[0] == "loop":
        minutes = float(args[args.index("--minutes") + 1]) if "--minutes" in args else 13
        end = time.time() + minutes * 60
        while True:
            try:
                cycle(st, desk, br, ex)
            except Exception as e:
                traceback.print_exc()
                notify_once(st, "cycle_error", "Desk cycle error", str(e)[:250])
            save_state(st)
            if time.time() + CFG["poll_seconds"] > end:
                break
            time.sleep(CFG["poll_seconds"])
    elif args[0] == "daemon":
        import threading
        last_push, last_dash = 0, 0
        wake = threading.Event()
        if br.name.startswith("alpaca"):
            def stream():
                try:
                    from alpaca.trading.stream import TradingStream
                    ts = TradingStream(os.environ["ALPACA_KEY"], os.environ["ALPACA_SECRET"], paper=br.paper)

                    async def on_update(data):
                        if getattr(data, "event", "") in ("fill", "partial_fill", "rejected", "canceled"):
                            wake.set()
                    ts.subscribe_trade_updates(on_update)
                    ts.run()
                except Exception as e:
                    print("trade stream stopped", e)
            threading.Thread(target=stream, daemon=True).start()
            if CFG.get("hawk", {}).get("stream_prices"):
                threading.Thread(target=hawk_stream, args=(st, wake), daemon=True).start()
        if time.time() - st.get("online_at", 0) > 6 * 3600:  # restarts after code updates happen often: announce only real starts
            notify("Swing Desk online", f"Always-on mode started ({br.name}). Hawk mode: live prices, news every minute.", tags="green_heart")
        st["online_at"] = time.time()
        st.pop("restart_pending", None)  # this start already runs the newest code (systemd pulls before starting)
        try:  # reminders found to be wrong come off the list (research/reminder_fixes.json, Dec 5)
            gone_ = desk_memory.watch_fix()
            if gone_:
                feed.post("chief", (f"Took {len(gone_)} reminders off the list because the facts behind them were wrong"
                                    if len(gone_) != 1 else "Took one reminder off the list because the facts behind it were wrong")
                          + ": " + "; ".join(f"{x['date']} {x.get('ticker') or ''} {x['what'][:70].rstrip('.')}".strip() for x in gone_[:5])
                          + (f" and {len(gone_) - 5} more" if len(gone_) > 5 else "")
                          + ". The reasons are in research/reminder_fixes.json.", [], kind="learn")
        except Exception as e:
            print("reminder fixes", type(e).__name__, str(e)[:120])
        try:  # a new code version is a 'shipped' line in the change log, naming the commits (changelog.py)
            changelog.note_version(st, bootguard.RUN.get("fp"), bootguard.RUN.get("commit"))
        except Exception as e:
            print("changelog version", type(e).__name__, str(e)[:120])
        last_cycle = 0
        alive = {"t": time.time()}

        def hang_guard():  # if the loop stops moving (a network call that never returns), exit so systemd restarts us fresh
            limit = CFG.get("hang_restart_minutes", 90) * 60
            while True:
                time.sleep(60)
                if time.time() - alive["t"] > limit:
                    print(f"hang guard: no loop progress for {limit // 60} min, exiting for a clean restart", flush=True)
                    try:
                        save_state(st)
                    except Exception:
                        pass
                    os._exit(3)
        threading.Thread(target=hang_guard, daemon=True).start()
        while True:
            alive["t"] = time.time()
            now = market.now_et()
            weekday = now.weekday() < 5
            try:  # a key added with deploy/add-key.sh asks for a restart; it waits for a safe moment like new code (jobguard.py)
                names_ = jobguard.key_request(st, now)
                if names_:
                    print("new key waits for a safe restart:", ", ".join(names_), flush=True)
            except Exception as e:
                print("restart request:", type(e).__name__, flush=True)
            try:  # new code that waited for the data jobs loads at the first loop after the last one ends (jobguard.py)
                jobs_ = jobguard.note(st, now)
                go_, _why = jobguard.ready(st, now, weekday and not market.is_holiday(now.date()), jobs_)
                if go_:
                    print("new code: loading it now that the data jobs are done:", ", ".join(st["restart_pending"].get("files", [])[:8]), flush=True)
                    st.pop("restart_pending", None)
                    save_state(st)
                    sys.exit(0)
                msg_ = jobguard.overdue(st, now)
                if msg_:
                    notify_once(st, "restart_wait", "New code waiting for data jobs", msg_)
            except SystemExit:
                raise
            except Exception as e:
                print("job guard", type(e).__name__, str(e)[:120])
            if os.environ.get("AUTO_GIT") == "1":  # the price files move to the private repo at the first safe moment (Dec 2)
                try:
                    if not (st.get("data_repo") or {}).get("moved_at"):
                        mv_ = datarepo.migrate(st, now, CFG, jobguard.running(), weekday and not market.is_holiday(now.date()),
                                               alert=lambda k, t, b: notify_once(st, k, t, b))
                        if mv_ == "moved":
                            print("price files moved to the private repo:", st["data_repo"].get("private_head"), flush=True)
                            feed.post("engineer", "The price files now live in the private repo swing-desk-data (Alpaca's terms "
                                      "don't allow sharing their data). The public repo stopped tracking them; the bot reads them "
                                      "from the private copy.", [], kind="learn")
                            last_push = 0  # save now, so the untracking reaches GitHub
                    elif now.hour == 3 and now.minute < 2:
                        datarepo.tidy(st, now)
                except Exception as e:
                    print("data repo", type(e).__name__, secrets_guard.scrub(str(e))[:160])
            try:  # the night's held pushes go out as one push once the quiet hours end (pushpolicy.py, Dec 5)
                push_flush(now)
            except Exception as e:
                print("push flush", type(e).__name__, str(e)[:120])
            try:  # every key tested on a real request after each start; failures alert Faudel (keycheck.py, Dec 1)
                keycheck.tick(st, now, lambda txt: feed.post("engineer", txt, [], kind="learn"),
                              lambda key, title, body: notify_once(st, key, title, body))
            except Exception as e:
                print("key check", type(e).__name__, str(e)[:120])
            try:  # earned sizing: today's tiers, and any setup that moved up or down (sizing.py, Dec 1)
                sizing_tick(st, now)
            except Exception as e:
                print("sizing tick", type(e).__name__, str(e)[:120])
            try:  # the licensing calendar: official schedule pages read every weekday evening; a moved date is news (licenses.py, Dec 1)
                licensing_tick(st, now)
            except Exception as e:
                print("licensing tick", type(e).__name__, secrets_guard.scrub(str(e))[:120])
            try:  # catch our own misses: page check every 30 min in the session, the misses review at 4:30 PM (misses.py, Dec 1)
                misses.page_tick(st, now, None, CFG, lambda key, title, body: notify_once(st, key, title, body))
                misses.tick(st, CFG, now, weekday and not market.is_holiday(now.date()), DESK.get("d"),
                            lambda txt, tk, art: feed.post("misses", txt, tk, kind="learn", title="What we missed today", art=art),
                            lambda key, title, body: notify_once(st, key, title, body))
            except Exception as e:
                print("misses", type(e).__name__, secrets_guard.scrub(str(e))[:160])
            try:  # calls against the field and the base rate, once a day, in shadow: nothing reads it yet (callskill.py, Dec 8)
                callskill.tick(st, CFG, now, lambda txt: feed.post("auditor", txt, [], kind="learn", title="Calls against the field"))
            except Exception as e:
                print("call skill", type(e).__name__, secrets_guard.scrub(str(e))[:160])
            try:  # the world brief's expectations: price claims graded by code as they come due (worldbrief.py, Dec 1)
                worldbrief.tick(st, now)
            except Exception as e:
                print("world grades", type(e).__name__, secrets_guard.scrub(str(e))[:120])
            try:  # Saturdays 6 AM, before the report: factor split, leads and breaks on official prices (econ.py, Dec 1)
                econ.tick(st, now, lambda txt: feed.post("researcher", txt, [], kind="learn", title="What moved our stocks"))
            except Exception as e:
                print("econ", type(e).__name__, secrets_guard.scrub(str(e))[:160])
            try:  # the Saturday report: the honest scoreboard first, computed by code (scoreboard.py, Dec 1)
                scoreboard.saturday(st, CFG, now, lambda txt, tk: feed.post("auditor", txt, tk, kind="learn", title="Saturday report"),
                                    lambda title, body: notify(title, body, tags="bar_chart", who="auditor"))
            except Exception as e:
                print("saturday report", type(e).__name__, secrets_guard.scrub(str(e))[:160])
            try:  # the aggressive twin: same trades at the rules' own sizes, no caps; marked every evening (twin.py, Dec 1)
                twin_tick(st, now)
            except Exception as e:
                print("twin tick", type(e).__name__, secrets_guard.scrub(str(e))[:120])
            try:  # the Galápagos: memory meter, registry, start gates, the islands' evening run, the page (islands.py, Dec 2)
                galapagos_tick(st, now)
            except Exception as e:
                print("galapagos tick", type(e).__name__, secrets_guard.scrub(str(e))[:160])
            try:  # every agent's schedule and last check on its card; a missed schedule alerts Faudel and the Improver (agentclock.py)
                agentclock.tick(st, now, market.is_holiday, lambda title, body: notify(title, body, tags="alarm_clock", who="watchdog"),
                                lambda what, why, ref: events.improver_request(what, why, ref, today=now.date()),
                                covered={j[1] for j in watchdog.JOBS})
            except Exception as e:
                print("agent clock", type(e).__name__, secrets_guard.scrub(str(e))[:160])
            try:  # the official event calendar, its cards and graded odds, from 8:15 PM (events.py, Dec 2)
                events_tick(st, now)
            except Exception as e:
                print("events", type(e).__name__, secrets_guard.scrub(str(e))[:160])
            try:  # before the open: conditions, which setups press or back off, sizes, what the team improves next (preopen.py)
                preopen.tick(st, now, CFG, lambda txt: feed.post("conditions", txt, [], kind="learn", title="Before the open"),
                             market.is_holiday)
            except Exception as e:
                print("pre-open post", type(e).__name__, secrets_guard.scrub(str(e))[:120])
            try:  # the change log: what was tried, passed, shipped, failed or rolled back since yesterday, posted at 9 PM (changelog.py)
                changelog.daily(st, now, lambda txt: feed.post("improver", txt, [], kind="learn", title="Changelog"))
            except Exception as e:
                print("changelog", type(e).__name__, secrets_guard.scrub(str(e))[:120])
            try:  # prices before 2016 from Tiingo, kept on the VM only (personal-use terms); evenings until complete (tiingo.py, Dec 1)
                tiingo.tick(st, now, lambda key, title, body: notify_once(st, key, title, body), CFG)
            except Exception as e:
                print("tiingo tick", type(e).__name__, secrets_guard.scrub(str(e))[:120])
            active = weekday and dt.time(8, 0) <= now.time() <= dt.time(19, 0)  # every minute while it matters
            # off-hours: a full cycle every 10 min weeknights, 30 min weekends; in between, news every minute (news_tick) and your posts at once
            due = active or time.time() - last_cycle >= (600 if weekday else 1800)
            if not due:  # your posts never wait: check the inbox every minute, day or night, and run at once if you wrote
                try:
                    due = _owner_waiting(st)
                except Exception:
                    pass
            if not due and not active and time.time() - st.get("news_tick_at", 0) >= CFG.get("night_news_seconds", 60):
                st["news_tick_at"] = time.time()  # nights and weekends: news every minute between the full cycles
                try:
                    news_tick(st, desk, ex)
                    save_state(st)
                except Exception as e:
                    traceback.print_exc()
            if due:
                last_cycle = time.time()
                try:
                    tidy_history(st)
                    clear_answered(st)
                except Exception as e:
                    print("tidy", e)
                try:
                    if now.weekday() == 5 and now.time() >= dt.time(10, 0) and not st["flags"].get(f"research:{now:%F}"):
                        st["flags"][f"research:{now:%F}"] = True  # Saturday research session (was the GitHub 10am run)
                        T[:] = st.get("active") or CFG["tickers"]
                        try:
                            memory_daily(st)
                        except Exception as e:
                            print("desk memory failed", e)
                        research_run(st, desk)
                    else:
                        cycle(st, desk, br, ex)
                    bootguard.cycle(True)
                    if not active and not archive.complete():  # nights and weekends: read old news, 4 minutes at a time
                        prog = archive.step(240)
                        st["archive_progress"] = prog
                        if prog.get("topics_done") == prog.get("topics") and not st["flags"].get("archive_done"):
                            st["flags"]["archive_done"] = True
                            feed.post("researcher", f"The news archive is complete: {prog['events_total']:,} tagged events since 2019 across "
                                      "our 10 companies, the uranium market, government and laws. The discovery engine tests them every night.", kind="learn")
                except Exception as e:
                    traceback.print_exc()
                    notify_once(st, "cycle_error", "Desk cycle error", str(e)[:250])
                    try:
                        tb_ = traceback.extract_tb(e.__traceback__)[-1]
                        failures.log("error", "the desk cycle runs clean", f"{type(e).__name__}: {str(e)[:200]}",
                                     f"{os.path.basename(tb_.filename)}:{tb_.lineno} in {tb_.name}", tags=["cycle"],
                                     key=f"err|{type(e).__name__}|{tb_.filename}|{tb_.lineno}|{now:%Y-%m-%d}")
                    except Exception:
                        pass
                    if bootguard.cycle(False, err=traceback.format_exc()[-1500:]) == "rollback":  # new code whose first cycles all fail
                        save_state(st)
                        sys.exit(0)
                st["heartbeat"] = now.strftime("%Y-%m-%d %H:%M")
                save_state(st)
                if time.time() - last_dash > 300:
                    dashboard.build(st, CFG); last_dash = time.time()
                # save to GitHub so the page updates: every 15 min in market hours, hourly otherwise (keeps data use low)
                fresh = len(st.get("feed", [])) + sum(len(c.get("msgs", [])) for c in st.get("chats", [])[-5:])
                news = fresh != st.get("_pushed_feed")  # something new to see (your post answered, a trade, an alert): save now
                if news or time.time() - last_dash > 300:
                    dashboard.build(st, CFG); last_dash = time.time()
                if os.environ.get("AUTO_GIT") == "1" and (time.time() - last_push > (600 if active else 3600) or (news and time.time() - last_push > 45)):
                    st["_pushed_feed"] = fresh
                    try:  # nothing with a key or a private value in it leaves the VM (state, page, memory, data)
                        secrets_guard.scrub_files(ROOT)  # (imported at the top: a local import here made every except handler
                        # earlier in main() fail with UnboundLocalError on the first loop; that crash rolled back the Dec 2 build)
                    except Exception as ex_:
                        print("secrets guard", ex_)
                    sg_ = "ok"
                    try:  # a rewritten history is never rebased or merged into: resync onto it, or stop saving and alert
                        sg_ = syncguard.check(st, ROOT, now, alert=lambda k, t, b: notify_once(st, k, t, b))
                        if sg_.startswith("resynced"):
                            print("history sync:", st["git_sync"].get("resynced"), flush=True)
                            feed.post("engineer", "GitHub's history was rewritten as planned (the price files are out of it). The bot "
                                      "moved onto the new history and kept every file of its own.", [], kind="learn")
                            if sg_ == "resynced-code":
                                save_state(st)
                                sys.exit(0)
                    except SystemExit:
                        raise
                    except Exception as e:
                        print("history sync", type(e).__name__, str(e)[:160])
                    blocked_ = sg_ == "blocked"  # GitHub's history changed without a plan: no pull, no push, until a chat session checks
                    before = os.popen(f"git -C {ROOT} rev-parse HEAD").read().strip()
                    os.system("true" if blocked_ else f"cd {ROOT} && for p in state.json docs orders data memory research/trial_ledger.json research/discoveries.json research/hunt/queue.json; do [ -e \"$p\" ] && git add -A \"$p\"; done; "
                              f"git commit -qm 'desk {now:%F %H:%M}' >/dev/null 2>&1; "
                              # a pull that stops halfway (as on Nov 25, 04:42) used to block every later save; clear it and fall back to a merge
                              f"(test -d .git/rebase-merge -o -d .git/rebase-apply) && git rebase --abort >/dev/null 2>&1; "
                              f"git pull -q --rebase --autostash -X theirs >/dev/null 2>&1 || {{ git rebase --abort >/dev/null 2>&1; "
                              f"git pull -q --no-rebase --no-edit -X ours >/dev/null 2>&1; }}")
                    rc = os.system(f"cd {ROOT} && git push --progress 2>/tmp/desk_push.log") if (save_guard(st, now) and not blocked_) else 0
                    if rc:  # one failed save is usually a collision with a chat session's push; alert only if it keeps failing
                        st["git_fail_since"] = st.get("git_fail_since") or time.time()
                        if time.time() - st["git_fail_since"] > 900:
                            notify_once(st, "git_push", "Desk can't save to GitHub", "Saves have failed for 15+ minutes: the page won't update until "
                                        "the VM can push (check the deploy key).")
                    else:
                        st["git_fail_since"] = 0
                    try:  # the private clone of the price files: its own save (datarepo.py)
                        if datarepo.save(st, CFG, now, alert=lambda k, t, b: notify_once(st, k, t, b)) and time.time() - ((st.get("data_repo") or {}).get("fail_since") or time.time()) > 7200:
                            notify_once(st, "data_repo_save", "Price files aren't saving",
                                        "The private repo swing-desk-data hasn't accepted the bot's saves for 2+ hours (check its deploy key).")
                    except Exception as e:
                        print("data repo save", type(e).__name__, secrets_guard.scrub(str(e))[:120])
                    try:  # what this save sent: git's own count of the pack, plus ~8 KB for the two SSH sessions (pull + push)
                        m_ = re.findall(r"Writing objects: 100% \(\d+/\d+\), ([\d.]+) (bytes|KiB|MiB|GiB)", open("/tmp/desk_push.log").read())
                        n_ = float(m_[-1][0]) * {"bytes": 1, "KiB": 1024, "MiB": 1048576, "GiB": 1073741824}[m_[-1][1]] if m_ else 0
                        egress.add("git", int(n_) + 8000)
                    except Exception:
                        pass
                    last_push = time.time()
                    # research/ scripts never run inside the bot, and the scheduled researchers push them during market hours: no restart for those
                    changed = os.popen(f"git -C {ROOT} diff --name-only {before} HEAD -- '*.py' config.json requirements.txt deploy ':(exclude)research/' ':(exclude)tests/'").read().strip()
                    if before and changed:  # new code arrived: restart so it runs (systemd brings the bot straight back)
                        print("new code:", changed.replace("\n", ", "))
                        # ... unless a data job is running: a restart would end it (Faudel, Nov 30: "no pushes while data
                        # jobs are running"). Then it waits for the last job (checked every loop, above).
                        if jobguard.new_code(st, now, changed):
                            save_state(st)
                            sys.exit(0)
                        print("new code waits for:", ", ".join(st["restart_pending"]["waiting_for"]), flush=True)
                        save_state(st)
            wake.wait(CFG.get("daemon_poll_seconds", 60) if active else 60)
            wake.clear()
    elif args[0] == "research":
        T[:] = st.get("active") or CFG["tickers"]
        try:
            memory_daily(st)
        except Exception as e:
            print("desk memory failed", e)
        research_run(st, desk)
    elif args[0] == "intel":
        T[:] = st.get("active") or CFG["tickers"]
        intel_tick(st, market.now_et().date(), force=True)
        v = st.get("intel_view") or {}
        print(v.get("week"), "stories this week;", "failed sources:", (v.get("health") or {}).get("failed"))
        cv = st.get("congress_view")
        print("congress key:", "set" if os.environ.get("CONGRESS_API_KEY") else "MISSING",
              "| bills tracked:", (cv or {}).get("tracked"), "|", [b["title"][:70] for b in (cv or {}).get("latest", [])[:3]])
    elif args[0] == "test-notify":
        t = ntfy_topic()
        if not t:
            print("NTFY_TOPIC secret is empty or missing."); sys.exit(1)
        print(f"Sending to topic: {t[:3]}{'*' * max(len(t) - 3, 0)} ({len(t)} characters)")
        notify("Swing Desk connected", "Phone alerts work: lineup, armed orders, fills, news, morning brief, daily review.")
        if NOTIFY_ERR:
            e_ = NOTIFY_ERR[-1]
            print("Sending failed:", e_)
            if "429" in e_:
                print("ntfy.sh's free limit for this shared GitHub machine is used up. Fix: make a free ntfy.sh account, "
                      "create an access token, and add it as the GitHub secret NTFY_TOKEN.")
            sys.exit(1)
        print("Sent. If your phone got nothing, the ntfy app is subscribed to a different name (names are case-sensitive).")
        return
    elif args[0] == "test-agents":
        print(desk.ask("technical", "fast", 'Reply {"ok":true}', "ping", max_tokens=30))
        save_state(st); return
    elif args[0] == "test-broker":
        print(br.name, br.account(), br.positions(), br.open_orders()[:5])
        return
    save_state(st)
    dashboard.build(st, CFG)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        notify("Swing Desk ERROR", str(e)[:300], tags="warning", priority="high", act=True)
        raise
