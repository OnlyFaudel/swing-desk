# t83: the islands' hand-over from paper to the lab's paper account (Dec 6 2026, before phase 2's gate could open).
#
# What was wrong: the morning sent a sell for every planned exit, also for positions bought on paper before the island
# went live (the lab account holds no such shares; on a paper account a sell with nothing behind it opens a short); the
# evening's check counted those paper positions as a gap between the books and the account (about 5% with one island's
# five positions, which would have kept the AI islands' gate shut for good); a share count was rounded to 6 decimals,
# up as often as down (a count above the holding is refused, every morning); a stock sold and rebought the same morning
# lost its new position (the buy was read before the sell); and a failed evening lost that day's fills for good.
#
# The fake account below behaves like Alpaca's paper account: orders fill at the price we set, the newest order is
# listed first, a sell past the holding is refused, and a sell with no position behind it is ACCEPTED as a short, so the
# test fails if the code ever sends one.
import json, math, os, random, sys, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import islands, islandrun, labbroker, aiislands

islands.DIR = os.path.join(tempfile.mkdtemp(), "gp")
CFG = json.load(open("config.json"))
ok = lambda c, m: (_ for _ in ()).throw(AssertionError(m)) if not c else print("PASS", m)


class FakeLab(labbroker.LabBroker):
    def __init__(self, prices, equity=100000.0):
        self.px, self.pos, self.orders, self.shorts, self.equity, self.clock = dict(prices), {}, [], [], equity, "2026-12-08 09:35"

    def account(self):
        return {"cash": self.equity, "equity": self.equity, "status": "ACTIVE", "blocked": False}

    def positions(self):
        return {t: q for t, q in self.pos.items() if abs(q) > 1e-12}

    def values(self):
        return {t: abs(q) * self.px[t] for t, q in self.positions().items()}

    def _fill(self, t, side, qty, island):
        o = {"id": f"o{len(self.orders) + 1}", "client_id": labbroker.cid(island), "symbol": t, "side": side, "qty": qty,
             "price": self.px[t], "at": self.clock}
        self.orders.append(o)
        self.pos[t] = self.pos.get(t, 0.0) + (qty if side == "buy" else -qty)
        return {"id": o["id"], "symbol": t, "side": side, "status": "accepted", "client_id": o["client_id"]}

    def market_buy(self, t, notional, island):
        return self._fill(t, "buy", math.floor(float(notional) / self.px[t] * 1e9) / 1e9, island)

    def market_sell(self, t, qty, island):
        q, held = labbroker.shares(qty), self.pos.get(t, 0.0)
        if held <= 1e-12:
            self.shorts.append((t, q, island))  # Alpaca's paper account would take this as a short sale
        elif q > held + 1e-12:
            raise RuntimeError(f"insufficient qty available for order (requested: {q}, available: {held})")
        return self._fill(t, "sell", q, island)

    def fills(self, after):
        return [dict(o) for o in reversed(self.orders)]  # newest first, like Alpaca


def paper(book, t, usd, px, day, exit_on):
    return islands.buy(book, t, usd, px, day, 0.1, {"exit_on": exit_on, "why": "paper", "signal": f"x:{t}:{day}"})


# ---- 1) share counts: 9 decimals, never above the holding
random.seed(7)
vals = [14.925373134, 14.9253736, 261.943305, 0.1 + 0.2, 3.0000000004] + [random.uniform(0.01, 500) for _ in range(2000)]
ok(all(labbroker.shares(v) <= v + 1e-12 and v - labbroker.shares(v) < 1.1e-9 for v in vals), "a share count is cut to 9 decimals, never rounded up")
ok(float(f"{14.9253736:.6f}") > 14.9253736, "(the old 6-decimal rounding went above the holding: that order is refused)")

# ---- 2) the first live morning: paper exits stay on paper, new buys go to the account, benched islands send nothing
PX = {"SMR": 3.6, "LEU": 84.0, "CCJ": 66.0, "UEC": 6.4, "NXE": 7.5}
islands.save("gates.json", {"gates": {"phase2": {"open": True, "since": "2026-12-06 03:00"}, "ai": {"open": False}}})
islands.save("registry.json", {"species": {"c-001": {"id": "c-001", "kind": "code", "status": "alive"},
                                           "c-002": {"id": "c-002", "kind": "code", "status": "alive"},
                                           "c-003": {"id": "c-003", "kind": "code", "status": "benched"}}})
b1 = islands.new_book(5000, "2026-12-02")
paper(b1, "SMR", 1000, 3.8, "2026-12-03", "2026-12-08")
paper(b1, "LEU", 1000, 88.0, "2026-12-03", "2026-12-17")
b1.update(mode="live", plan={"buy": [], "sell": ["SMR"]})
b2 = islands.new_book(5000, "2026-12-02")
b2.update(mode="live", plan={"buy": [{"t": "CCJ", "usd": 1000.0, "signal": "c-002:CCJ:2026-12-07", "why": "test rule"}], "sell": []})
b3 = islands.new_book(5000, "2026-12-02")
b3.update(mode="shadow", plan={"buy": [{"t": "UEC", "usd": 1000.0, "signal": "c-003:UEC:2026-12-07"}], "sell": []})
islands.save("books.json", {"books": {"c-001": b1, "c-002": b2, "c-003": b3}, "day": "2026-12-07", "mode": "live"})
lab = FakeLab(PX)
out = islandrun.morning(CFG, broker=lab)
bk = islands.load("books.json")
B = bk["books"]
ok(out["sent"] == 1 and not out["errors"] and [o["symbol"] + o["side"] for o in lab.orders] == ["CCJbuy"], f"one real order: the new buy ({out})")
ok(not lab.shorts and all(q >= 0 for q in lab.pos.values()), "no sell for the paper position: nothing short in the account")
ok(B["c-001"]["plan"] == {"buy": [], "sell": ["SMR"]} and "SMR" in B["c-001"]["pos"], "the paper exit waits in the plan for the evening")
ok(B["c-003"]["plan"]["buy"] and not B["c-003"].get("sent"), "a benched island sends nothing")
ok(B["c-002"]["sent"][0]["client_id"].startswith("gp-c-002-") and B["c-002"]["plan"] == {"buy": [], "sell": []}, "the order carries its island")

# ---- 3) that evening: the fill lands in its book as a real position; paper positions are no gap
day = "2026-12-08"
gap = islandrun.reconcile(B, day, CFG, {}, broker=lab)
p = B["c-002"]["pos"]["CCJ"]
ok(p.get("real") and abs(p["qty"] - lab.pos["CCJ"]) < 1e-9 and p["opened"] == day and p["exit_on"] > day, f"the fill is a real position with the account's share count: {p}")
ok(gap == 0.0, f"paper positions don't count against the account (the old check read about 2% here): {gap}")
ok(1000 < p["cost"] <= 1003 and B["c-002"]["cash"] < 4000, "the book pays the fill plus half the spread")
dd = {t: {"open": v, "close": v * 1.01, "ret": 0.01, "ron": 0.0} for t, v in PX.items()}
spec = {"id": "c-001", "does": "test", "rule": {"conditions": [{"f": "ret_1d", "op": ">=", "v": 99999.0}], "horizon": 10, "tickers": [], "size_pct": 20, "max_open": 5}}
fills, _ = islandrun.step("c-001", spec, B["c-001"], day, dd, {}, CFG, "live", next_day="2026-12-09")
tr = B["c-001"]["trades"][-1]
ok(len(fills) == 1 and tr["t"] == "SMR" and not tr.get("real") and "SMR" not in B["c-001"]["pos"] and "LEU" in B["c-001"]["pos"],
   "the paper position left on paper at the open, like every shadow exit")
ok(not B["c-001"].get("stale_plans"), "a paper exit waiting in the plan isn't a stale order")
ok(len(lab.orders) == 1 and not lab.shorts, "and nothing went to the account for it")
gap2 = islandrun.reconcile(B, day, CFG, {}, broker=lab)
ok(gap2 == 0.0 and len(B["c-002"]["applied"]) == 1, "a fill is applied once, however often the evening runs")

# ---- 4) the real position's exit: sold at the account, the whole holding, and the trade is marked real
B["c-002"]["plan"] = {"buy": [], "sell": ["CCJ"]}
B["c-002"]["pos"]["CCJ"]["exit_why"] = "held 5 sessions"
islands.save("books.json", bk)
lab.clock, lab.px["CCJ"] = "2026-12-15 09:35", 69.0
out = islandrun.morning(CFG, broker=lab)
ok(out["sent"] == 1 and not out["errors"] and not lab.positions() and not lab.shorts, f"the real position was sold in full, no dust, no short: {out} {lab.pos}")
bk = islands.load("books.json"); B = bk["books"]
gap = islandrun.reconcile(B, "2026-12-15", CFG, {}, broker=lab)
tr = B["c-002"]["trades"][-1]
ok(gap == 0.0 and "CCJ" not in B["c-002"]["pos"] and tr["real"] and tr["why_out"] == "held 5 sessions" and 3.5 < tr["ret_pct"] < 4.5,
   f"the sale closed the book's position at the real fill, after costs: {tr}")

# ---- 5) a book that says more than the account holds: sell what is there, say so, never short
b4 = islands.new_book(5000, "2026-12-02")
b4["pos"]["UEC"] = {"qty": 10.0, "cost": 64.0, "px": 6.4, "val": 64.0, "opened": "2026-12-10", "last": "2026-12-14", "real": True}
b4.update(mode="live", cash=4936.0, plan={"buy": [], "sell": ["UEC"]})
b5 = islands.new_book(5000, "2026-12-02")
b5["pos"]["NXE"] = {"qty": 20.0, "cost": 150.0, "px": 7.5, "val": 150.0, "opened": "2026-12-10", "last": "2026-12-14", "real": True}
b5.update(mode="live", cash=4850.0, plan={"buy": [], "sell": ["NXE"]})
islands.save("registry.json", {"species": {k: {"id": k, "kind": "code", "status": "alive"} for k in ("c-004", "c-005")}})
islands.save("books.json", {"books": {"c-004": b4, "c-005": b5}})
lab = FakeLab(PX)
lab.pos["UEC"] = 6.0  # the account holds 6 of the book's 10; and no NXE at all
out = islandrun.morning(CFG, broker=lab)
ok(out["sent"] == 1 and len(out["errors"]) == 2 and not lab.shorts and not lab.positions(), f"sold the 6 it holds, sent nothing for the stock it doesn't hold: {out['errors']}")
B = islands.load("books.json")["books"]
gap = islandrun.reconcile(B, "2026-12-15", CFG, {}, broker=lab)
rest = B["c-004"]["pos"]["UEC"]
ok(abs(rest["qty"] - 4.0) < 1e-9 and abs(rest["cost"] - 25.6) < 1e-6 and B["c-004"]["trades"][-1]["cost"] == 38.4, f"a part sale closes that part of the position: {rest}")
ok(gap > 0 and abs(gap - round(100 * (4 * 6.4 + 20 * 7.5) / 100000, 3)) < 1e-9, f"and what the books hold beyond the account shows as a gap: {gap}")

# ---- 6) shares in the account that no book owns are a gap too (they used to count as nothing)
lab = FakeLab(PX)
lab.pos["LEU"] = 10.0
ok(islandrun.reconcile({"c-009": islands.new_book(5000, "2026-12-02")}, "2026-12-15", CFG, {}, broker=lab) == 0.84, "unowned shares are valued at the account's own value")

# ---- 7) sold and rebought the same morning (Alpaca lists the newest order first): the new position survives
b6 = islands.new_book(5000, "2026-12-02")
b6["pos"]["UEC"] = {"qty": 100.0, "cost": 640.0, "px": 6.4, "val": 640.0, "opened": "2026-12-01", "last": "2026-12-14", "real": True, "signal": "old"}
b6.update(mode="live", cash=4360.0, plan={"buy": [{"t": "UEC", "usd": 800.0, "signal": "c-006:UEC:2026-12-14"}], "sell": ["UEC"]})
b7 = islands.new_book(5000, "2026-12-02")  # a second island holds the same stock: both sales fit inside the holding
b7["pos"]["UEC"] = {"qty": 50.0, "cost": 320.0, "px": 6.4, "val": 320.0, "opened": "2026-12-01", "last": "2026-12-14", "real": True}
b7.update(mode="live", cash=4680.0, plan={"buy": [], "sell": ["UEC"]})
islands.save("registry.json", {"species": {k: {"id": k, "kind": "code", "status": "alive"} for k in ("c-006", "c-007")}})
islands.save("books.json", {"books": {"c-006": b6, "c-007": b7}})
lab = FakeLab(PX)
lab.pos["UEC"] = 150.0
lab.clock = "2026-12-15 09:35"
out = islandrun.morning(CFG, broker=lab)
ok(out["sent"] == 3 and not out["errors"] and not lab.shorts and abs(lab.pos["UEC"] - 125.0) < 1e-6, f"two islands sold the same stock and one bought it back: {out} {lab.pos}")
B = islands.load("books.json")["books"]
gap = islandrun.reconcile(B, "2026-12-15", CFG, {}, broker=lab)
np_ = B["c-006"]["pos"].get("UEC") or {}
ok(gap == 0.0 and np_.get("opened") == "2026-12-15" and abs(np_["qty"] - 125.0) < 1e-6 and np_.get("signal") == "c-006:UEC:2026-12-14"
   and len(B["c-006"]["trades"]) == 1 and "UEC" not in B["c-007"]["pos"], f"the sale closed the old position and the new one is in the book: {np_}")

# ---- 8) an evening that failed: its fills are still found the next evenings
B2 = islands.load("books.json")["books"]
for b in B2.values():
    b.pop("applied", None)
B2["c-006"]["pos"].pop("UEC")
B2["c-006"]["trades"].clear()
B2["c-006"]["pos"]["UEC"] = {"qty": 100.0, "cost": 640.0, "px": 6.4, "val": 640.0, "opened": "2026-12-01", "last": "2026-12-14", "real": True}
after = []
keep = lab.fills
lab.fills = lambda a: (after.append(a), keep(a))[1]
islandrun.reconcile({"c-006": B2["c-006"]}, "2026-12-17", CFG, {}, broker=lab)
ok((dt.datetime(2026, 12, 17, 4, 0).astimezone() - after[0]).days == islandrun.LOOK_BACK_DAYS and B2["c-006"]["trades"] and B2["c-006"]["pos"]["UEC"]["opened"] == "2026-12-17",
   "the evening looks back several days for fills it hasn't applied")

# ---- 9) the evening an island goes live: last evening's paper plan fills on paper one last time; later plans don't
b8 = islands.new_book(5000, "2026-12-02")
b8.update(mode="shadow", plan={"buy": [{"t": "NXE", "usd": 1000.0, "signal": "c-008:NXE:2026-12-07", "why": "x"}], "sell": []})
spec8 = {"id": "c-008", "does": "test", "rule": {"conditions": [{"f": "ret_1d", "op": ">=", "v": 99999.0}], "horizon": 3, "tickers": [], "size_pct": 20, "max_open": 5}}
fills, _ = islandrun.step("c-008", spec8, b8, "2026-12-08", dd, {}, CFG, "live", next_day="2026-12-09", paper_plan=True)
ok(len(fills) == 1 and "NXE" in b8["pos"] and not b8["pos"]["NXE"].get("real") and not b8.get("stale_plans"), "the plan made on paper filled on paper")
b8["plan"] = {"buy": [{"t": "CCJ", "usd": 1000.0, "signal": "c-008:CCJ:2026-12-08"}], "sell": []}
fills, _ = islandrun.step("c-008", spec8, b8, "2026-12-09", dd, {}, CFG, "live", next_day="2026-12-10")
ok(not fills and "CCJ" not in b8["pos"] and b8["stale_plans"] == 1, "a live plan the morning never sent is dropped and counted, never filled on paper")
for mode_, want in (("live", []), ("shadow", ["SMR"])):  # a signal for a stock whose paper position leaves tomorrow
    b9 = islands.new_book(5000, "2026-12-02")
    paper(b9, "SMR", 1000, 3.8, "2026-12-03", "2026-12-09")
    b9["pos"]["SMR"]["last"] = "2026-12-07"
    spec9 = {**spec8, "id": "c-009", "_table": {"2026-12-08": [("SMR", 0.0)]}}
    islandrun.step("c-009", spec9, b9, "2026-12-08", dd, {}, CFG, mode_, next_day="2026-12-09")
    ok(b9["plan"]["sell"] == ["SMR"] and [x["t"] for x in b9["plan"]["buy"]] == want,
       f"{mode_}: {'no real rebuy while the paper position is still in the book' if mode_ == 'live' else 'on paper it may sell and rebuy at the same open'}")

# ---- 10) the AI islands when their gate opens: paper positions leave on paper, nothing is ordered twice in a day
class Desk:
    def __init__(self):
        self.say = {"nick": "", "buys": [{"t": "UEC", "usd_pct": 10, "why": "test", "hold": 3}], "sells": [{"t": "CCJ", "why": "done"}], "say": ""}

    def ask(self, *a, **k):
        return self.say


islands.DIR = os.path.join(tempfile.mkdtemp(), "gp")
islands.save("registry.json", {"species": {"a-news": {"id": "a-news", "kind": "ai", "style": "news", "status": "alive", "name": "Headline Trader of the AI Lab", "born": "2026-12-02"}}})
ab = islands.new_book(5000, "2026-12-02")
islands.buy(ab, "CCJ", 500, 66.0, "2026-12-03", 0.1, {"why": "paper", "hold": 5})
islands.save("ai_books.json", {"books": {"a-news": ab}})
st = {"galapagos": {"gates": {"phase2": {"open": True}, "ai": {"open": True}}}, "book": {"lots": {}}, "spend": {}}
lab, desk = FakeLab(PX), Desk()
aiislands.tick(st, desk, dt.datetime(2026, 12, 14, 10, 6), PX, CFG, True, broker=lab)
A = islands.load("ai_books.json")["books"]["a-news"]
ok(not lab.shorts and [o["symbol"] + o["side"] for o in lab.orders] == ["UECbuy"] and "CCJ" not in A["pos"] and len(A["trades"]) == 1 and not A["trades"][0].get("real"),
   f"its paper position was sold on paper, its new buy went to the account: {[(o['symbol'], o['side']) for o in lab.orders]}")
aiislands.tick(st, desk, dt.datetime(2026, 12, 14, 11, 40), PX, CFG, True, broker=lab)
ok(len(lab.orders) == 1, "the same stock isn't ordered again before the evening's fills are in the book")
abk = islands.load("ai_books.json")
gap = islandrun.reconcile(abk["books"], "2026-12-14", CFG, {}, broker=lab)
islands.save("ai_books.json", abk)
ok(gap == 0.0 and abk["books"]["a-news"]["pos"]["UEC"].get("real") and abk["books"]["a-news"]["pos"]["UEC"]["hold"] == 3, "the evening puts the fill in its book as a real position")
desk.say = {"buys": [], "sells": [{"t": "UEC", "why": "target reached"}], "say": ""}
aiislands.tick(st, desk, dt.datetime(2026, 12, 15, 10, 6), PX, CFG, True, broker=lab)
aiislands.tick(st, desk, dt.datetime(2026, 12, 15, 11, 40), PX, CFG, True, broker=lab)
ok([o["side"] for o in lab.orders] == ["buy", "sell"] and not lab.shorts and not lab.positions(), f"one sell order for the real position, whatever it says later that day: {[o['side'] for o in lab.orders]}")
lab2 = FakeLab(PX)  # the account doesn't hold what the book says: the sale is refused, not sent
A = islands.load("ai_books.json")["books"]
A["a-news"]["pos"]["UEC"].pop("sell_sent", None)
islands.save("ai_books.json", {"books": A})
res = aiislands.tick(st, desk, dt.datetime(2026, 12, 16, 10, 6), PX, CFG, True, broker=lab2)
ok(not lab2.orders and not lab2.shorts and any("sell UEC" in e for r in res for e in r.get("errors") or []), f"no order when the account holds none: {res}")

# ---- 11) "Tell me if anything fails": a run with a problem is reported once
gp = {}
runs = [{"date": "2026-12-08", "at": "2026-12-08 19:16", "mode": "live", "ok": True, "errors": [], "recon_gap_pct": 0.0}]
ok(islands.run_problems(gp, runs, []) == [], "a clean evening says nothing")
runs.append({"date": "2026-12-09", "at": "2026-12-09 19:16", "mode": "live", "ok": True, "errors": [], "recon_gap_pct": 1.2})
out = islands.run_problems(gp, runs, [])
ok(len(out) == 1 and "differ by 1.20%" in out[0][1] and islands.run_problems(gp, runs, []) == [], f"books that don't match the account: told once: {out}")
runs.append({"date": "2026-12-10", "at": "2026-12-10 19:16", "mode": "shadow", "ok": False, "errors": ["c-002: KeyError: 'x'"], "recon_gap_pct": None})
out = islands.run_problems(gp, runs, [{"at": "2026-12-10 09:35", "sent": 2, "errors": ["c-004 sell UEC: the lab account holds none, nothing sent"]}])
ok(len(out) == 2 and "KeyError" in out[0][1] and "holds none" in out[1][1] and "2 sent" in out[1][1], f"an evening with errors and a morning with a refused order: {out}")
ok(islands.run_problems(gp, runs, [{"at": "2026-12-10 09:35", "sent": 2, "errors": ["x"]}]) == [], "and not told twice")

islands.DIR = os.path.join(tempfile.mkdtemp(), "gp")
islands.save("gates.json", {"gates": {"phase2": {"open": True}}})
for k in ("ALPACA_LAB_KEY", "ALPACA_LAB_SECRET"):
    os.environ.pop(k, None)
out = islandrun.morning(CFG, st={"key_tests": {"results": {}}})
ok(out["sent"] == 0 and "couldn't start" in out["errors"][0] and "aren't set" in out["errors"][0] and islands.load("mornings.json")["runs"][-1] == out,
   f"a morning whose broker can't start is on record, so it gets reported: {out['errors']}")
ok(len(islands.run_problems({}, [], islands.load("mornings.json")["runs"])) == 1, "and the bot reports it")

# ---- 12) the memory meter's extra readings: the swap's size, and who was biggest at the hour's lowest moment
import memmeter
islands.DIR = os.path.join(tempfile.mkdtemp(), "gp")
smp = memmeter.sample(dt.datetime(2026, 12, 7, 17, 0))
hr = islands.load("mem.json")["hours"]["2026-12-07 17"]
ok(smp and "swap_total" in smp and isinstance(hr.get("top"), list) and 1 <= len(hr["top"]) <= 5, f"the hour's lowest sample keeps the biggest programs: {hr.get('top')}")
ok(all(isinstance(n, str) and isinstance(mb, float) and "/" not in n and "=" not in n and len(n) <= 40 for n, mb in hr["top"]),
   "names and sizes only, never a command line")
ok(any(n.startswith("t83_islands_handover.py") for n, _ in memmeter.top_procs(400)), "a Python job goes by its script's name")
print("ALL OK")
