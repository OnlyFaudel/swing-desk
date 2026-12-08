# t89: an AI island names itself after its first 10 trades, from what it actually did (after-reset item 12.5).
#
# Faudel, Dec 3: "Names: an island names itself after its first 10 trades, from what it actually did, 'of' its parent.
# Remove the 'Headline Trader' example from the naming instruction." And Dec 8: "The AI islands' naming instruction gave
# one example, 'Headline Trader', and all five AI islands took that name. That's the failure I mean."
#
# So: no name and no naming question before 10 trades; the question carries the island's own trades and the names
# already taken, and no example; a taken name is refused; a child is "of" its parent; and the five names taken from the
# old example are dropped once (kept in "was"), so those islands name themselves again from their trades.
import json, os, sys, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import islands, aiislands

good = True
def check(c, m):
    global good
    print(("PASS " if c else "FAIL ") + m)
    good = good and bool(c)

islands.DIR = os.path.join(tempfile.mkdtemp(), "gp")
CFG = json.load(open("config.json"))
PX = {"CCJ": 66.0, "UEC": 6.4}
NOW = dt.datetime(2026, 12, 8, 10, 6)


class Desk:
    def __init__(self, nick=None):
        self.nick, self.calls = nick, []

    def ask(self, role, tier, system, payload, **k):
        self.calls.append((system, payload))
        o = {"buys": [], "sells": [], "say": "nothing today"}
        if self.nick:
            o["nick"] = self.nick
        return o


def trades(n, t="UEC"):
    return [{"t": t, "in": f"2026-11-{2 + d:02d}", "out": f"2026-11-{4 + d:02d}", "cost": 500.0, "proceeds": 505.0, "ret_pct": 1.0,
             "why_in": "fell hard on no news", "why_out": "bounced"} for d in range(n)]


def island(reg, sid):
    return reg["species"][sid]


def go(reg, sid, book, desk, now=NOW):
    r = island(reg, sid)
    return aiislands.decide({"galapagos": {}, "book": {"lots": {}}, "spend": {}}, desk, sid, r, r.get("style") or sid[2:], book, PX, now, CFG, reg, False)


reg = islands.sync({"species": {}}, CFG, NOW)
ai = [k for k, r in reg["species"].items() if r["kind"] == "ai"]
check(len(ai) == 5 and all(island(reg, k)["name"] is None for k in ai), "five AI islands, born without a name")
check("after 10 trades" in islands.label(island(reg, "a-news")), "until then the page says when it will name itself")

# --- before 10 trades: no question, and a volunteered name is ignored
book = islands.new_book(5000, "2026-11-01"); book["trades"] = trades(9)
d = Desk("Eager Namer")
go(reg, "a-news", book, d)
sysm, pack = d.calls[-1]
check(aiislands.trades_made(book) == 9 and island(reg, "a-news")["name"] is None and '"nick"' not in sysm and "Name yourself" not in sysm
      and "your_trades" not in pack, "9 trades: nobody asks for a name, and one offered anyway is not taken")

# --- at 10 trades: the question, with its own trades and the names taken, and no example
book["trades"] = trades(10)
d = Desk("Gap Fader")
go(reg, "a-news", book, d)
sysm, pack = d.calls[-1]
r = island(reg, "a-news")
check("You have now made 10 trades" in sysm and "judged from those trades and not from your instructions" in sysm and '"nick":""' in sysm,
      "10 trades: it is asked to name itself from what it did")
check("e.g." not in sysm and "for example" not in sysm.lower() and "Headline" not in sysm, "the question gives no example name to copy")
code_names = {r["nick"] for r in reg["species"].values() if r["kind"] != "ai" and r.get("nick")}
check(len(pack["your_trades"]) == 10 and set(pack["names_taken"]) == code_names and len(code_names) >= 8 and all(set(x) <= {"t", "sessions_held", "ret_pct", "why_in", "why_out", "still_held"} for x in pack["your_trades"]),
      "it sees its own trades (stock, sessions held, percent, its reasons; no prices) and the names already taken (the code islands' too)")
check(r["name"] == "Gap Fader of the AI Lab" and r["nick"] == "Gap Fader" and r["family"] == "Gap Fader" and r["named_after"] == 10,
      f"named from its answer, 'of' where it came from: {r['name']}")
d2 = Desk("Something Else")
go(reg, "a-news", book, d2)
check(island(reg, "a-news")["name"] == "Gap Fader of the AI Lab" and "Name yourself" not in d2.calls[-1][0], "a name is for life: never asked again")

# --- a name another island holds is refused (twice), whatever its capitals; the third time it gets a numeral
b2 = islands.new_book(5000, "2026-11-01"); b2["trades"] = trades(12, "CCJ")
d = Desk("gap fader")
go(reg, "a-macro", b2, d)
check("Gap Fader" in d.calls[-1][1]["names_taken"] and island(reg, "a-macro")["name"] is None and island(reg, "a-macro")["name_tries"] == 1,
      "the second island is shown the taken name; answering with it leaves it unnamed")
go(reg, "a-macro", b2, d)
check(island(reg, "a-macro")["name"] is None and island(reg, "a-macro")["name_tries"] == 2, "refused a second time")
go(reg, "a-macro", b2, Desk("CCJ Sniper"))
check(island(reg, "a-macro")["name"] is None and island(reg, "a-macro")["name_tries"] == 2, "a ticker in the name is not a name (and not a try)")
go(reg, "a-macro", b2, d)
check(island(reg, "a-macro")["name"] == "Gap Fader of the AI Lab II" and island(reg, "a-macro")["nick"] == "Gap Fader", "the third time it insists, it gets the name with a numeral")
b3 = islands.new_book(5000, "2026-11-01"); b3["trades"] = trades(10)
go(reg, "a-momentum", b3, Desk("Late Chaser"))
check(island(reg, "a-momentum")["name"] == "Late Chaser of the AI Lab", "a different name is taken as given")

# --- a child is "of" its parent, and joins its family
reg["species"]["a-kid"] = {"id": "a-kid", "kind": "ai", "style": "news", "name": None, "nick": None, "family": None, "parents": ["a-news"],
                           "status": "alive", "generation": 2}
b4 = islands.new_book(5000, "2026-11-01"); b4["trades"] = trades(10)
go(reg, "a-kid", b4, Desk("Tighter Stop"))
k = island(reg, "a-kid")
check(k["name"] == "Tighter Stop of Gap Fader" and k["family"] == "Gap Fader", f"a child names itself 'of' its parent: {k['name']}")
reg["species"]["a-orphan"] = {"id": "a-orphan", "kind": "ai", "style": "news", "name": None, "nick": None, "family": None, "parents": ["a-bottom_fisher"],
                              "status": "alive", "generation": 2}
go(reg, "a-orphan", b4, Desk("Patient Buyer"))
check(island(reg, "a-orphan")["name"] == "Patient Buyer of the AI Lab", "a parent with no name yet can't be named after")

# --- the names taken from the old example are dropped once, and those islands name themselves again from their trades
old = {"id": "a-options_jackpot", "kind": "ai", "style": "options_jackpot", "name": "Headline Trader of the AI Lab IV", "nick": "Headline Trader",
       "family": "Headline Trader", "parents": [], "status": "alive", "generation": 1}
reg["species"]["a-options_jackpot"] = dict(old)
b5 = islands.new_book(5000, "2026-12-01"); b5["trades"] = trades(2)
d = Desk("Headline Trader")
go(reg, "a-options_jackpot", b5, d)
o = island(reg, "a-options_jackpot")
check(o["name"] is None and o["nick"] is None and o["family"] is None and o["was"] == "Headline Trader of the AI Lab IV" and "Name yourself" not in d.calls[-1][0],
      "a name given before it had traded is dropped (kept in 'was'); with 2 trades it is not asked yet")
b5["trades"] = trades(10)
go(reg, "a-options_jackpot", b5, Desk("Catalyst Waiter"))
check(island(reg, "a-options_jackpot")["name"] == "Catalyst Waiter of the AI Lab" and island(reg, "a-options_jackpot")["was"] == "Headline Trader of the AI Lab IV",
      "after 10 trades it names itself from what it did")
go(reg, "a-options_jackpot", b5, Desk("Other"))
check(island(reg, "a-options_jackpot")["name"] == "Catalyst Waiter of the AI Lab", "a name earned after 10 trades is never dropped")

# --- the bot's loop drops the old names even for an island that is quiet (over its share) or already done this slot
islands.save("registry.json", {"species": {"a-news": dict(old, id="a-news", style="news", name="Headline Trader of the AI Lab")}})
islands.save("ai_books.json", {"books": {}})
st = {"galapagos": {}, "book": {"lots": {}}, "spend": {"month_by_role": {NOW.strftime("%Y-%m"): {"island_news": [99.0, 1]}}}}
out = aiislands.tick(st, Desk(), NOW, PX, CFG, True)
r = islands.load("registry.json")["species"]["a-news"]
check(any("skipped" in x for x in out) and r["name"] is None and r["was"] == "Headline Trader of the AI Lab", "the loop drops an old example name even when the island stays quiet")

src = open("aiislands.py").read()
check("Headline Trader" not in src and "e.g." not in src[src.index("def decide("):src.index("    system = (")], "the example is gone from the naming instruction")
print("ALL OK" if good else "FAILED")
sys.exit(0 if good else 1)
