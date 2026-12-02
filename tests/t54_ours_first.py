"""Our data first, web search last (Faudel, Dec 2 2026), and the Dec 2 spend cuts.

Every web-capable call answers first with no web tool, from our vault and feeds (OUR_DATA); only facts the agent names
as missing get a web pass, each one logged as a data gap; research questions go to the Hunter's queue. Plus: the cost of
every call is recorded by where it came from, and the Level Analyst isn't asked again about an unchanged setup."""
import os, sys, json, tempfile, datetime as dt, types
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import agents, vault, datagaps, hunt

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


d0 = tempfile.mkdtemp()
datagaps.PATH = os.path.join(d0, "data_gaps.json")
hunt.DIR = d0
hunt.QUEUE = os.path.join(d0, "queue.json")
vault.OUT = os.path.join(d0, "vault")
vault.RAW = os.path.join(d0, "raw")
os.makedirs(vault.RAW)
today = dt.date.today()
with open(os.path.join(vault.RAW, f"{today}.jsonl"), "w") as f:
    for r in ({"k": "news", "src": "World Nuclear News", "t": "Cameco signs long-term uranium supply contract with Polish utility",
               "s": "Deliveries start 2028", "u": "https://example.org/a", "ts": 1796200000, "tk": ["CCJ"]},
              {"k": "social", "src": "StockTwits", "t": "much ado about memory chips", "s": "", "u": "", "ts": 1796200100, "tk": []},
              {"k": "news", "src": "Reuters", "t": "Micron raises memory prices again", "s": "", "u": "https://example.org/b",
               "ts": 1796200200, "tk": ["MU"]}):
        f.write(json.dumps(r) + "\n")

# the lookup: routed tickers count, short tickers match whole words only
tk = {"CCJ", "MU", "PLTR"}
terms = vault.terms_of("Did CCJ sign a uranium contract with Poland?", tk)
check(terms[0] == "ccj" and "uranium" in terms and "contract" in terms, f"the question's words: ticker first ({terms})")
hits = vault.lookup(terms, must_any=["ccj"])
check(len(hits) == 1 and hits[0]["title"].startswith("Cameco"), "a Cameco headline matches CCJ through its routing")
mu = vault.lookup(vault.terms_of("MU memory prices", tk), must_any=["mu"])
check([h["src"] for h in mu] == ["Reuters"], "MU doesn't match 'much'; the routed Micron headline does")

# a desk that talks to a fake model
agents.MOCK = False
cfg = json.load(open("config.json"))
cfg.update(agents_enabled=True, budget_daily_usd=100, budget_monthly_usd=1000, budget_total_usd=10000)
st = {}
desk = agents.Desk(cfg, st)
desk.client = object()
calls, replies = [], []


def fake_create(**kw):
    calls.append(kw)
    text, n = replies.pop(0)
    return types.SimpleNamespace(content=[types.SimpleNamespace(type="text", text=text)], stop_reason="end_turn",
                                 usage=types.SimpleNamespace(input_tokens=2000, output_tokens=200,
                                                             server_tool_use=types.SimpleNamespace(web_search_requests=n)))


desk._create = fake_create


def owner_answer(q, web=3):
    return desk.ask("questioner", "fast", "Check his claims.", {"boss_post": q}, web_search=web, post=False, focus=q)


# 1) our data answers it: one call, no web tool
replies[:] = [('{"claims":[{"claim":"CCJ signed with Poland","verdict":"right","source":"World Nuclear News"}]}', 0)]
out = owner_answer("Did CCJ sign a uranium contract with Poland?")
check(len(calls) == 1 and "tools" not in calls[0], "first answer has no web tool")
check("OUR DATA FIRST" in calls[0]["system"], "the agent is told to use our data first")
body = json.loads(calls[0]["messages"][0]["content"])
check(body.get("OUR_DATA", {}).get("vault_matches", [{}])[0].get("src") == "World Nuclear News", "OUR_DATA carries the vault's match")
check(out["claims"][0]["verdict"] == "right", "the data-first answer is the answer")
day = st["web_gate"]["days"][str(today)]
check(day["asked"] == 1 and day["ours"] == 1 and day["web"] == 0, f"tally: answered from our data ({day})")

# 2) a missing fact: logged as a data gap, then one web pass limited to it
calls.clear()
replies[:] = [('{"claims":[],"need_web":["CCJ 2026 contract volume in pounds"]}', 0),
              ('{"claims":[{"claim":"volume","verdict":"right","source":"cameco.com"}]}', 1)]
out = owner_answer("CCJ contracted 30 million pounds this year, right?")
check(len(calls) == 2 and "tools" not in calls[0], "two calls: data first, then the web")
check(calls[1]["tools"][0]["max_uses"] == 1, "the web pass may search only as many times as facts are missing")
check(len(calls[1]["messages"]) == 3 and "CCJ 2026 contract volume" in calls[1]["messages"][2]["content"],
      "the web pass is told exactly what to look up")
check(out.get("_web_for") == ["CCJ 2026 contract volume in pounds"] and "need_web" not in out, "the final answer is the web pass's")
gaps = json.load(open(datagaps.PATH))["gaps"]
gk = [k for k in gaps if k.startswith("web:")]
check(len(gk) == 1 and gaps[gk[0]]["status"] == "open" and "questioner" in gaps[gk[0]]["why"], f"logged as a data gap ({gk})")
check(day["web"] == 1 and day["gaps"] == 1 and day["searches"] == 1, f"tally: one web pass, one search ({day})")

# the same gap again counts again (so the Hunter sees how often we need it)
calls.clear()
replies[:] = [('{"claims":[],"need_web":["CCJ 2026 contract volume in pounds"]}', 0), ('{"claims":[]}', 1)]
owner_answer("and the volume?")
check(json.load(open(datagaps.PATH))["gaps"][gk[0]]["count"] == 2, "each need adds to the gap's count")

# 3) a research question: the Hunter's queue, no web
calls.clear()
replies[:] = [('{"claims":[],"research":"How did CCJ trade in the 10 days after each US uranium import ban vote since 2008?"}', 0)]
owner_answer("does CCJ always rally after import bans?")
q = json.load(open(hunt.QUEUE))["items"]
check(len(calls) == 1 and len(q) == 1 and q[0]["kind"] == "unanswered" and "import ban" in q[0]["title"],
      "a research question goes to the Hunter's queue instead of a paid search")
check(day["hunter"] == 1, "tally: one question for the Hunter")

# 4) a call that never had the web isn't changed
calls.clear()
replies[:] = [('{"say":"ok"}', 0)]
desk.ask("macro", "fast", "Market mood.", {"x": 1}, post=False)
check("OUR DATA FIRST" not in calls[0]["system"] and "OUR_DATA" not in calls[0]["messages"][0]["content"],
      "agents without web access are unchanged")

# 5) out of budget before the web pass: keep the data-first answer
calls.clear()
desk.cfg["budget_daily_usd"] = st["spend"]["day_usd"] + 0.0001  # room for the first call only
replies[:] = [('{"claims":[],"need_web":["a fact"]}', 0)]
out = desk.ask("questioner", "fast", "Check.", {"boss_post": "x"}, web_search=2, post=False, focus="CCJ uranium contract")
check(len(calls) == 1 and out.get("_web_skipped") == "budget", "no web pass past the budget; the data-first answer stands")
desk.cfg["budget_daily_usd"] = 100

# the daily limit on web passes: past it, the need waits for the Hunter instead of a paid search
calls.clear()
desk.cfg["web_last"] = {"max_web_passes_per_day": 1}
replies[:] = [('{"claims":[],"need_web":["LEU HALEU contract value"]}', 0)]
out = owner_answer("LEU won a big HALEU contract?")
q = json.load(open(hunt.QUEUE))["items"]
check(len(calls) == 1 and out.get("_web_skipped") == "daily limit" and any("HALEU" in x["title"] for x in q),
      "past the daily web limit the fact goes to the Hunter's queue, still logged as a gap")
desk.cfg["web_last"] = {"max_web_passes_per_day": 12}

# per call site: the cost of every call, by where it came from
month = str(today)[:7]
sites = st["spend"]["month_by_site"][month]
check(any(k.startswith("questioner:owner_answer") for k in sites), f"cost recorded by call site ({sorted(sites)[:4]})")
check(sites[[k for k in sites if k.startswith("questioner:owner_answer")][0]][1] >= 5, "calls counted per site")

# the Level Analyst isn't asked again about an unchanged setup
import run
s0 = {"zone": 60.1, "entry": 60.4, "stop": 59.2, "target": 66.0, "dist_to_entry_pct": 3.1}
st2 = {"news_feed": [{"ticker": "CCJ", "seen": 100}]}
key, news, prev = run.level_memo(st2, "CCJ", s0, today)
check(prev == {}, "first look: ask the Level Analyst")
st2["level_seen"] = {"CCJ": {"key": key, "date": str(today), "news": news, "decision": "SKIP", "reason": "far from the zone"}}
check(run.level_memo(st2, "CCJ", s0, today)[2].get("decision") == "SKIP", "same setup, same day, no news: reuse the judgment")
check(run.level_memo(st2, "CCJ", {**s0, "dist_to_entry_pct": 0.4}, today)[2] == {}, "the price moved toward the zone: ask again")
st2["news_feed"].append({"ticker": "CCJ", "seen": 200})
check(run.level_memo(st2, "CCJ", s0, today)[2] == {}, "a new CCJ headline: ask again")
check(run.level_memo(st2, "CCJ", s0, today + dt.timedelta(days=1))[2] == {}, "a new day: ask again")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
