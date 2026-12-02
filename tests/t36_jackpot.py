"""Jackpot desk (jackpot.py), paper only: the template checked in code, the ladder (2% -> 3/4/5%, 3 open, 12% total, same
driver = one budget, 4 Wrong/Early in a row = one step down), strikes from Alpaca's chain paying 3x at the target with
expiry 3+ months past the deadline and 6+ months out, buy at the ask / value and sell at the bid, the exits (trigger -> next
day, 3x -> half, 60 days before expiry, claim true), the grades (Right, Wrong, Early, Lucky), the weekly proposal with a
separate case against, and tick()'s time windows."""
import os, sys, json, math, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import fakenet; fakenet.install()
import licenses as L, jackpot as J
d0 = tempfile.mkdtemp()
L.LOG, L.LIVE, L.WATCH = (os.path.join(d0, x) for x in ("log.json", "live.json", "watch.json"))
J.PATH, J.QUOTES = os.path.join(d0, "jackpot.json"), os.path.join(d0, "q")
ok = True
def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)

# fake Alpaca: NNE calls and puts, strikes 10-60, three expiries; quotes we can move
EXP = ["2027-06-18", "2027-12-17", "2028-01-21"]
S = {"NNE": 30.0}
def tv(k, s):
    return 4.0 * math.exp(-(k - s) / 20)
def q_for(sym):
    und, rest = sym[:3], sym[3:]
    kind = rest[6]
    k = int(rest[7:]) / 1000
    s = S[und]
    ask = round((max(s - k, 0) if kind == "C" else max(k - s, 0)) + tv(k if kind == "C" else 2 * s - k, s), 2)
    return {"bp": round(max(ask - 0.3, 0.05), 2), "ap": ask}
OVR = {}
def fake_alpaca(url):
    if "/v2/options/contracts" in url:
        kind = "call" if "type=call" in url else "put"
        lo = url.split("expiration_date_gte=")[1][:10]
        return {"option_contracts": [{"symbol": f"NNE{e[2:4]}{e[5:7]}{e[8:10]}{'C' if kind == 'call' else 'P'}{k * 1000:08d}",
                                      "strike_price": str(k), "expiration_date": e} for e in EXP if e >= lo for k in range(10, 61, 5)]}
    if "options/snapshots" in url:
        syms = url.split("symbols=")[1].split("&")[0].replace("%2C", ",").split(",")
        return {"snapshots": {s: {"latestQuote": {**(OVR.get(s) or q_for(s)), "t": "x"}, "impliedVolatility": 0.7} for s in syms}}
    if "stocks/snapshots" in url:
        return {"NNE": {"latestTrade": {"p": S["NNE"]}}}
    raise AssertionError(url)
import putbook
putbook._alpaca = fake_alpaca
J._alpaca = fake_alpaca

today = dt.date(2026, 12, 4)
good = {"claim": "The NRC finishes the KRONOS final safety evaluation by June 30 2027, three months before its September target.",
        "milestones": [{"kind": "milestone_done", "milestone": "kronos-final-se", "by": "2027-06-30"}], "deadline": "2027-06-30",
        "evidence": [{"kind": "calendar", "link": "calendar:kronos-final-se", "what": "official date September 2027"},
                     {"kind": "history", "link": "https://thebreakthrough.org/press/release-the-nrc-issues-construction-permit-for-terrapowers-natrium-reactor", "what": "Kemmerer 8 months early"},
                     {"kind": "card", "link": "card:licensing", "what": "approvals and timing"}],
        "history_check": {"similar": 6, "paid": 4, "source": "calendar base rate, nrc_new_reactor"},
        "kill": [{"kind": "close_below", "ticker": "NNE", "level": 18}, {"kind": "milestone_later_than", "milestone": "kronos-final-se", "after": "2027-09-30"}],
        "case_against": "The NRC already finished early three times; the market expects it.", "answer": "The stock trades as if September holds.",
        "bet": {"ticker": "NNE", "direction": "up", "structure": "call", "target": 50}, "driver": "license:kronos"}

# 1) the template, in code
check(J.validate(good, today) == [], f"a complete thesis passes {J.validate(good, today)}")
bad = dict(good, evidence=good["evidence"][:2], kill=[], bet={"ticker": "NNE", "direction": "up", "structure": "stock", "target": 50},
           case_against="", milestones=[{"kind": "milestone_done", "milestone": "not-a-milestone", "by": "2027-06-30"}])
pb = J.validate(bad, today)
check(len(pb) >= 5 and any("never stock" in x for x in pb) and any("evidence" in x for x in pb) and any("case against" in x for x in pb)
      and any("not in the licensing calendar" in x for x in pb) and any("prove-it-wrong" in x for x in pb), f"missing parts are named: {pb}")
check(any("calls for up" in x for x in J.validate(dict(good, bet=dict(good["bet"], direction="down")), today)), "calls only for up")

# 2) the ladder
d = J.load()
usd, why = J.budget(d, 1054.0)
check(abs(usd - 21.08) < 0.01 and why is None, f"start: 2% of $1,054 = $21.08 at most to lose (got {usd})")
fake_open = [{"status": "open", "driver": f"x{i}", "position": {"cost": 21.0}} for i in range(3)]
check(J.budget({"theses": fake_open, "log": []}, 1054.0)[0] == 0, "3 theses open: no 4th at the start step")
check(abs(J.budget({"theses": fake_open[:1], "log": []}, 1054.0, "x0")[0] - 0.08) < 0.01 or J.budget({"theses": fake_open[:1], "log": []}, 1054.0, "x0")[0] == 0,
      "same driver shares one budget")
gr = lambda g, pnl, day: {"grade": g, "graded_on": day, "status": "closed", "money": {"pnl": pnl, "ret": pnl / 20, "cost": 20}}
rec = {"theses": [gr("Right", 40, "2027-01-0%d" % i) for i in (1, 2)] + [gr("Wrong", -20, "2027-01-0%d" % i) for i in (3, 4, 5)], "log": []}
check(J.step(rec) == 1 and abs(J.budget(rec, 1054.0)[0] - 31.62) < 0.01, "5 graded, 2 Right, net gain: step 2 (3%)")
rec["theses"].append(gr("Early", -20, "2027-01-06"))
check(J.step(rec) == 0, "four Wrong/Early in a row: one step down")
check(J.cushion({"theses": [gr("Early", -1, "2027-02-0%d" % i) for i in (1, 2)], "log": []}) == J.LONG_CUSHION, "Early keeps happening: longer expiries")

# 3) strikes and expiry from the chain; buy at the ask
th = dict(good, id="J-1", status="approved")
d["theses"].append(th)
posts = []
J.trade(d, today, 1054.0, lambda txt, tk: posts.append(txt))
pos = th["position"]
check(th["status"] == "open" and pos["expiry"] == "2027-12-17", f"expiry: first listed 3+ months past the deadline and 6+ months out ({pos['expiry']})")
check(pos["structure"] == "call" and pos["legs"][0]["strike"] == 30 and pos["payoff_x"] >= 3, f"lowest strike that pays 3x at $50: {pos['legs'][0]['strike']} ({pos['payoff_x']}x)")
check(abs(pos["cost"] - 21.08) < 0.01 and abs(pos["qty"] * pos["debit"] * 100 - 21.08) < 0.01, "sized in dollars: a fraction of a contract at the ask")
check(posts and "paper" in posts[0], "the open is posted")
# a spread when the single option can't pay 3x
th_s, prob = J.price(dict(good, bet={"ticker": "NNE", "direction": "up", "structure": "call", "target": 36}), today)
check(th_s and th_s["structure"] == "call_spread" and th_s["payoff_x"] >= 3 and th_s["legs"][1]["strike"] <= 36, f"a call spread inside the target when a call can't pay 3x ({th_s and th_s['legs']})")
check(J.price(dict(good, deadline="2028-06-30"), today)[0] is None, "no listed expiry far enough: no bet")

# 4) marks at the bid; 3x -> sell half; the claim comes true -> Right, sold the next day
d1 = dt.date(2026, 12, 7)
J.trade(d, d1, 1054.0)
check(pos["marks"][-1][1] < pos["cost"], f"valued at the bid the next day: ${pos['marks'][-1][1]} < ${pos['cost']} cost")
S["NNE"] = 45.0
J.trade(d, dt.date(2026, 12, 8), 1054.0)
check(pos["halved"] and len(th["exits"]) == 1 and th["exits"][0]["frac"] == 0.5 and th["status"] == "open", "worth 3x: half sold, the rest runs")
L.set_live("kronos-final-se", status="done", done_on="2027-05-03")
J.evening(d, dt.date(2027, 5, 3), {"NNE": 45.0})
check(th["grade"] == "Right" and pos["exit_due"] == "2027-05-04", "claim came true by the deadline: Right, sell the next day")
J.trade(d, dt.date(2027, 5, 4), 1054.0)
check(th["status"] == "closed" and th["money"]["pnl"] > 0 and th["grade"] == "Right", f"closed at the bid, money kept apart: {th['money']}")

# 5) a trigger -> Wrong (sold next day); the claim comes true within 12 months -> Early
L.set_live("kronos-final-se", status="scheduled", done_on=None)
lv = json.load(open(L.LIVE)); lv["kronos-final-se"] = {"date": "2027-09-30"}; json.dump(lv, open(L.LIVE, "w")); L._cache.clear()
S["NNE"] = 30.0
th2 = dict(good, id="J-2", status="approved", driver="license:kronos-2")
d["theses"].append(th2)
J.trade(d, dt.date(2027, 5, 10), 1054.0)
J.evening(d, dt.date(2027, 5, 11), {"NNE": 17.5})
check(th2["grade"] == "Wrong" and "trigger" in th2["grade_why"] and th2["position"]["exit_due"] == "2027-05-12", "close below the trigger: Wrong, sold the next day")
J.trade(d, dt.date(2027, 5, 12), 1054.0)
check(th2["status"] == "closed" and th2["money"]["pnl"] < 0 and th2["grade"] == "Wrong", "sold at the bid at a loss")
L.set_live("kronos-final-se", status="done", done_on="2027-06-20")
J.evening(d, dt.date(2027, 6, 21), {"NNE": 30.0})
check(th2["grade"] == "Early", "Wrong, then the claim came true within 12 months: Early")

# 6) Lucky: the bet made money but the claim never came true; 60 days before expiry the rest is sold
th3 = dict(good, id="J-3", status="approved", driver="price", milestones=[{"kind": "close_above", "ticker": "NNE", "level": 80, "by": "2027-06-30"}],
           kill=[{"kind": "close_below", "ticker": "NNE", "level": 5}])
S["NNE"] = 30.0
d["theses"].append(th3)
J.trade(d, dt.date(2026, 12, 10), 1054.0)
S["NNE"] = 47.0
J.trade(d, dt.date(2026, 12, 11), 1054.0)
check(th3["position"]["halved"], "3x: half sold")
J.trade(d, dt.date(2027, 10, 18), 1054.0)
check(th3["status"] == "closed" and any("60 days" in x["why"] for x in th3["exits"]), "60 days before expiry with the claim open: sold")
J.evening(d, dt.date(2027, 7, 1), {"NNE": 47.0})
check(th3["grade"] == "Lucky" and th3["money"]["pnl"] > 0, f"deadline passed, money made: Lucky, not a win ({th3.get('grade')})")
r = J.record(d)
check(r["graded"] == 3 and r["right"] == 1 and r["early"] == 1 and r["lucky"] == 1, f"record counts grades apart from money {r}")
check(os.path.exists(os.path.join(J.QUOTES, "2026-12-07.json")), "each day's thesis-contract quotes are saved")

# 7) the weekly proposal: Strategist writes, the Questioner argues against, the answer, the template check
import hunt
hunts = []
hunt.add = lambda *a, **k: hunts.append(a)
class Desk:
    available = True
    def __init__(self): self.calls = []
    def ask(self, role, tier, system, payload, web_search=0, max_tokens=900, to=None, post=True):
        self.calls.append((role, tier))
        if system == J.PROMPT:
            t = {k: v for k, v in good.items() if k not in ("case_against", "answer")}
            return {"theses": [t, t], "summary": "one"}
        if system == J.AGAINST:
            return {"case_against": "Approvals tended to be priced in before the date."}
        if system == J.ANSWER:
            return {"answer": "The date on file is September; we bet on earlier.", "withdraw": False}
        return {}
desk = Desk()
J.save({"theses": [], "log": []})
made = J.propose({"last_prices": {"NNE": 30.0}}, desk, today, 1054.0)
check(len(made) == 1 and made[0]["status"] == "approved" and made[0]["case_against"] and made[0]["answer"], f"one thesis a week, argued against and answered: {made and made[0]['status']} {made and made[0].get('problems')}")
check([c[0] for c in desk.calls] == ["strategist", "questioner", "strategist"] and desk.calls[0][1] == "smart" and desk.calls[1][1] == "fast", "smart model writes, a separate cheap agent argues against")
check(hunts and hunts[0][0] == "jackpot_history", "the Hunter is asked for past cases like it")

# 8) tick() windows: trades 15:45-15:58, grades after 16:30, each once a day; never on weekends
import market
st = {"flags": {}, "last_prices": {"NNE": 30.0}}
S["NNE"] = 30.0
o = J.tick(st, dt.date(2026, 12, 7), dt.datetime(2026, 12, 7, 15, 50), 1054.0, {"NNE": 30.0})
check("sold" in o and J.load()["theses"][0]["status"] == "open", "15:50: the approved thesis opens on paper")
check(J.tick(st, dt.date(2026, 12, 7), dt.datetime(2026, 12, 7, 15, 55), 1054.0, {}) == {}, "once a day")
o = J.tick(st, dt.date(2026, 12, 7), dt.datetime(2026, 12, 7, 16, 40), 1054.0, {"NNE": 30.0})
check("graded" in o and st.get("jackpot_view", {}).get("step") == "Start", "16:40: grades checked, the page view updated")
check(J.tick(st, dt.date(2026, 12, 5), dt.datetime(2026, 12, 5, 15, 50), 1054.0, {}) is None, "nothing on a Saturday")
print("ALL PASS" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
