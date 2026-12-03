"""The Galapagos' rules (Dec 2 2026): islands see a read-only copy of the main book (levels, setups, positions, conditions,
cards); a few islands are blind to the team's opinions; the variety check counts copies as one bet; the AI islands spend
their own $10 a month, never the team's money."""
import os, sys, json, types
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import galapagos as G
import agents, ledger

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


st = {"candidates": {"CCJ": {"setup": "patient_level", "zone": 60.1, "entry": 60.4, "stop": 59.2, "target": 66.0,
                             "dist_to_entry_pct": 3.0, "reason": "the Level Analyst thinks it's a thin level"}},
      "armed": {"BWXT": {"setup": "patient_level", "zone": 116.1, "entry": 116.6, "stop": 114.7, "target": 122.4,
                         "reason": "heavy volume at the level"}},
      "book": {"lots": {"SPY": {"park": {"qty": 0.88, "cost": 650.0}}, "CCJ": {"trade": {"qty": 0.0, "cost": 0.0}}},
               "trades": [{"ticker": "AMD", "setup": "sharp_drop", "entry_time": "2026-11-24 15:40", "ret": 13.8}]},
      "conditions": {"today": {"market": "nervous", "vix": 19.3}},
      "brakes": {"day_pct": -0.02, "week_pct": 2.1, "killed": False},
      "setup_status": {"CCJ": "the Level Analyst skipped the setup: weak value area"},
      "judgment": {"stance": {"setups": {"panic_rebound": {"mult": 1.0, "reason": "no panic day"}}}},
      "theses": [{"tickers": ["CCJ"], "thesis": "uranium term price rises", "conviction": "med"}]}
v = G.main_book_view(st)
b = G.main_book_view(st, blind=True)
check(v["levels_today"]["CCJ"]["entry"] == 60.4 and "BWXT" in v["resting_buys"], "islands see the levels and resting buys")
check(v["positions"] == [{"ticker": "SPY", "setup": "park", "qty": 0.88, "avg_cost": 738.6364}], f"open positions only ({v['positions']})")
check(v["conditions"]["vix"] == 19.3 and v["conditions"]["brakes"]["week_pct"] == 2.1, "conditions and brakes")
check(v["recent_trades"][0]["ticker"] == "AMD" and "cards" in v, "recent trades and the cards")
check("team_views" in v and "weak value area" in json.dumps(v["team_views"]), "a seeing island gets the team's opinions")
bj = json.dumps(b)
check("team_views" not in b and "weak value area" not in bj and "thin level" not in bj and "heavy volume" not in bj
      and "uranium term price" not in bj and "no panic day" not in bj, "a blind island gets no opinions, reasons, stance or theses")
check(b["levels_today"] == v["levels_today"], "blind or not, the facts are the same")
v["levels_today"]["CCJ"]["entry"] = 1.0
v["positions"].clear()
check(st["candidates"]["CCJ"]["entry"] == 60.4 and st["book"]["lots"]["SPY"]["park"]["qty"] == 0.88,
      "the view is a copy: changing it changes nothing in the main book")

cfg = {"galapagos": {"ai_islands": ["news", "bottom_fisher", "macro", "options_jackpot", "momentum"], "blind": []}}
check([i for i in cfg["galapagos"]["ai_islands"] if G.is_blind(i, cfg)] == ["news", "bottom_fisher"], "at least 2 AI islands are blind")
cfg["galapagos"]["blind"] = ["momentum", "macro"]
check([i for i in cfg["galapagos"]["ai_islands"] if G.is_blind(i, cfg)] == ["macro", "momentum"], "the named ones are blind")
real = json.load(open("config.json"))
check(sum(G.is_blind(i, real) for i in real["galapagos"]["ai_islands"]) >= 2, "the live config keeps at least 2 blind")

t = lambda tk, d: {"ticker": tk, "entry_time": f"2026-12-{d:02d} 10:00"}
isl = {"a": [t("CCJ", 1), t("MU", 2), t("CEG", 3)], "b": [t("CCJ", 1), t("MU", 2), t("CEG", 3), t("VST", 4)],
       "c": [t("OKLO", 1), t("LEU", 2)], "d": [t("BWXT", 1), t("TLN", 5)]}
main = [t("BWXT", 1), t("TLN", 5), t("NXE", 7)]
var = G.variety(isl, main)
check(var["copies"] == [{"islands": ["a", "b"], "overlap": 1.0}], f"a and b trade the same: one copy pair ({var['copies']})")
check(var["copies_main_book"] == {"d": 1.0}, "d just repeats the main book: flagged")
check(var["independent_bets"] == 2, f"a+b count once, d adds nothing new: 2 independent bets ({var['independent_bets']})")

# the islands' own $10: never the team's money, and the team's cap ignores it
check(ledger.part("island:momentum") == "islands" and ledger.part("pm") == "team", "island calls are billed to the islands")
agents.MOCK = False
c2 = json.load(open("config.json"))
c2.update(agents_enabled=True, budget_daily_usd=None, budget_monthly_usd=17, budget_total_usd=1000)
month = __import__("datetime").date.today().isoformat()[:7]
s2 = {"spend": {"day": "", "day_usd": 0, "month": month, "month_usd": 16.99, "total_usd": 20,
                "month_by_role": {month: {"island:momentum": [9.0, 50, 0], "pm": [7.99, 30, 0]}}, "by_role": {}}}
d = agents.Desk(c2, s2)
try:
    d._check_budget("pm"); check(True, "the team isn't stopped by the islands' spend ($7.99 of its $17)")
except agents.Budget as e:
    check(False, f"the team was stopped by island spend: {e}")
try:
    d._check_budget("island:momentum"); check(True, "an island with $1 left keeps going")
except agents.Budget as e:
    check(False, str(e))
s2["spend"]["month_by_role"][month]["island:momentum"][0] = 10.0
s2["spend"]["month_usd"] = 17.99
try:
    d._check_budget("island:momentum"); check(False, "an island past $10 should stop")
except agents.Budget as e:
    check("AI islands" in str(e), "islands stop at their $10; the team keeps running")
try:
    d._check_budget("pm"); check(True, "the team still runs")
except agents.Budget as e:
    check(False, str(e))
check(ledger.islands_usd(s2["spend"], month) == 10.0, "islands spend reported on its own")

# names and family trees (Dec 2): a species names itself from what it does and where it came from
reg = {}
G.founders(reg)
names = sorted(r["name"] for r in reg["species"].values())
check(len(names) == 6 and "Pattern Tester of the Pattern Lab" in names, f"the founders, generation 0 ({names[:3]})")
f_pl = next(k for k, r in reg["species"].items() if r.get("founder_of") == "pattern_lab")
f_tw = next(k for k, r in reg["species"].items() if r.get("founder_of") == "twin")
a = G.birth(reg, "Night Dip-Buyer", "buys our stocks after a drop of 6%+ that comes after 3 PM", parents=[f_pl], born_by="improver")
check(a["name"] == "Night Dip-Buyer of Pattern Tester" and a["generation"] == 1 and a["family"] == "Pattern Tester",
      f"named from what it does and its parent ({a['name']}, gen {a['generation']})")
b = G.birth(reg, "Quick Rebounder", "sells the dip-buyer's trades at the first green close", parents=[a["id"], f_tw], born_by="hunter")
check(b["name"] == "Quick Rebounder of Night Dip-Buyer" and b["generation"] == 2, "a cross of two islands, generation 2")
c = G.birth(reg, "Night Dip-Buyer", "a second species with the same idea", parents=[f_pl], born_by="improver")
check(c["name"] == "Night Dip-Buyer of Pattern Tester II", "a taken name gets II")
m = G.birth(reg, "Gap Fader", "fades opening gaps after a miss", sources=["miss"], born_by="hunter")
check(m["name"] == "Gap Fader of a Miss" and m["generation"] == 1 and m["family"] == "Gap Fader", "born from a miss: its own family")
for bad in ("CCJ Hunter", "Cameco Lover", "x", "Buys 3 stocks", "One Two Three Four"):
    try:
        G.birth(reg, bad, "?", sources=["miss"]); check(False, f"{bad!r} should be refused")
    except ValueError:
        check(True, f"refused name: {bad!r}")
t = G.family_tree(reg, a["id"])
check([x["name"] for x in t["bred_from"]] == ["Pattern Tester of the Pattern Lab"] and [x["name"] for x in t["bred_since"]] == [b["name"]],
      "its tree: bred from Pattern Tester, has bred Quick Rebounder")
t2 = G.family_tree(reg, b["id"])
check(len(t2["bred_from"]) == 2 and t2["bred_from"][0]["parents"][0]["name"].startswith("Pattern Tester"), "grandparents too")
fams = G.lineages(reg)
check(fams[0]["family"] == "Pattern Tester" and fams[0]["members"] == 4 and fams[0]["generations"] == 3, f"lineages ({fams[0]})")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
