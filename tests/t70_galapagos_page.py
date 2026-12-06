"""The Galápagos page, Dec 4 2026 redesign (Faudel's mockup) with the S&P 500 comparison.

Checks the numbers behind it: a book against the S&P over the same days (today, this month, since it started, weeks it
beat the S&P, green days, worst drop); records that are set at a month's end and only move up; the page data (AI
generations by slot with the queued slots, gate progress, each island's S&P numbers, the AI islands' last move with the
prices taken out); the Saturday report's table; and that the page code reads no price fields."""
import json, os, sys, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import vsmarket as V, islands, pricepublic

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


spx = [["2026-11-27", 100], ["2026-11-30", 101], ["2026-12-01", 102], ["2026-12-02", 101], ["2026-12-03", 103],
       ["2026-12-04", 103], ["2026-12-07", 104]]
c = V.compare([["2026-12-01", 1010], ["2026-12-02", 1005], ["2026-12-03", 1040], ["2026-12-04", 1030], ["2026-12-07", 1050]], 1000, spx)
check(c["ret_pct"] == 5.0 and c["spx_pct"] == 2.97 and c["vs_since"] == 2.03, f"since it started: {c['ret_pct']} vs {c['spx_pct']}")
check(c["today_pct"] == 1.94 and c["vs_today"] == 0.97, "today against the S&P's day")
check(c["vs_month"] == 2.03 and c["weeks"] == 1 and c["weeks_beat"] == 1, "this month, and one finished week that beat the S&P")
check(c["green_days_pct"] == 60.0 and c["worst_pct"] == -0.96, "green days and worst drop")
check(V.compare([], 1000, spx) is None and V.compare([["2026-12-07", 4999]], 5000, spx)["vs_since"] == -0.99, "no marks: nothing; one day: counted from the start value")
check("vs_1m" not in c, "a rolling window only once there are enough sessions")

# records: set at a month's end, only move up
doc, saved = {}, []
rows = [{"id": "a", "green_days_pct": 70.0, "days": 12}, {"id": "b", "green_days_pct": 60.0, "days": 30}, {"id": "c", "green_days_pct": 99.0, "days": 3}]
r = V.records(rows, "2026-12-30", doc, saved.append)
g = [x for x in r["rows"] if x["key"] == "green_days_pct"][0]
check(g["record"] is None and g["leader"]["id"] == "a" and r["first_set"] == "January 1", "before the first month-end: a leader, no record (3 days is too few)")
r = V.records([{"id": "a", "green_days_pct": 65.0, "days": 14}, {"id": "b", "green_days_pct": 66.0, "days": 32}], "2027-01-04", doc, saved.append)
g = [x for x in r["rows"] if x["key"] == "green_days_pct"][0]
check(g["record"] == {"value": 70.0, "holder": "a", "set": "2026-12"} and g["chaser"]["id"] == "b", f"December's best became the record; b is chasing: {g}")
V.records([{"id": "b", "green_days_pct": 68.0, "days": 50}], "2027-01-29", doc, saved.append)
r = V.records([{"id": "b", "green_days_pct": 80.0, "days": 52}], "2027-02-01", doc, saved.append)
check([x for x in r["rows"] if x["key"] == "green_days_pct"][0]["record"]["value"] == 70.0, "January's 68 didn't beat 70: the record stays")
V.records([{"id": "b", "green_days_pct": 81.0, "days": 70}], "2027-02-26", doc, saved.append)
r = V.records([{"id": "b", "green_days_pct": 50.0, "days": 72}], "2027-03-01", doc, saved.append)
check([x for x in r["rows"] if x["key"] == "green_days_pct"][0]["record"] == {"value": 81.0, "holder": "b", "set": "2027-02"}, "February's 81 beat it: the record moves up")

# the page data
islands.DIR = tempfile.mkdtemp()
reg = {"species": {"f-twin": {"id": "f-twin", "kind": "founder", "name": "Full-Size Twin of the Twin", "generation": 0, "status": "alive", "born": "2026-12-02"},
                   "c-001": {"id": "c-001", "kind": "code", "name": "Fear Relief Buyer of Pattern Tester", "generation": 1, "status": "alive", "born": "2026-12-02",
                             "does": "Buys on a day the VIX drops 8%+ from 18 or higher; holds 10 sessions."},
                   "a-news": {"id": "a-news", "kind": "ai", "style": "news", "name": "Headline Trader of the AI Lab", "status": "alive",
                              "born": "2026-12-02", "generation": 1}}}
islands.save("registry.json", reg)
islands.save("books.json", {"books": {"c-001": {"start": 5000.0, "cash": 5000.0, "pos": {}, "trades": [], "marks": [["2026-12-03", 5100.0]]}}})
islands.save("ai_books.json", {"books": {"a-news": {"start": 5000.0, "cash": 4500.0, "pos": {}, "trades": [], "marks": [["2026-12-03", 4999.0]]}}})
islands.append_jsonl("ai_signals.jsonl", [{"id": "a-news:NXE:2026-12-03 11:35", "island": "a-news", "t": "NXE",
                                           "why": "entry at 7.60 with a tight 7.47 stop and 7.82 target, 1.2% above the level"}])
st = {"benchmark": {"equity": spx}, "book": {"lots": {}, "trades": []},
      "twin": {"start": 1000.0, "careful_start": 1000.0, "marks": [{"d": "2026-12-02", "twin": 1010.0, "careful": 1002.0}, {"d": "2026-12-03", "twin": 1030.0, "careful": 1004.0}]}}
cfg = json.load(open("config.json"))
v = islands.page_view(st, cfg, dt.datetime(2026, 12, 4, 0, 30))
by = {x["id"]: x for x in v["islands"]}
check(by["c-001"]["vs"]["vs_since"] == round(2.0 - (103 / 101 - 1) * 100, 2), "each island's lead over the S&P")
# Dec 6: every card shows the same thing, the island's lab record. A founder has no lab book: no lab return, no lab
# trades, no S&P row of its own; what its own experiment shows sits inside its card.
tw = by["f-twin"]
check(tw["lab_book"] is False and tw["ret_pct"] is None and tw["trades"] is None and tw["vs"] is None and tw["fog"],
      "a founder has no lab record")
check(any("+3.00%" in l and "its own paper book" in l.lower() for l in tw["own"]["lines"]) and any("Against the S&P" in l for l in tw["own"]["lines"]),
      f"its own experiment's numbers are inside its card: {tw['own']['lines']}")
check(by["c-001"]["lab_book"] is True and by["c-001"]["trades"] == 0 and by["c-001"]["open"] == 0 and by["c-001"]["ret_pct"] == 2.0,
      "a lab book's record: return and closed trades")
mixed = islands.new_book(5000, "2026-12-02")
islands.buy(mixed, "AAA", 1000, 50.0, "2026-12-02", 0.1)
islands.buy(mixed, "BBB", 1000, 20.0, "2026-12-02", 0.1)
islands.revalue(mixed, {"AAA": {"close": 47.0}, "BBB": {"close": 21.0}}, "2026-12-02")
islands.sell(mixed, "BBB", mixed["pos"]["BBB"]["val"], "2026-12-03", 0.1, cfg, "time")
islands.mark(mixed, {}, "2026-12-03")
r = islands.record(mixed, 19)
check(r["open"] == 1 and r["trades"] == 1 and r["open_pct"] < 0 < r["closed_pct"] and abs(r["open_pct"] + r["closed_pct"] - r["ret_pct"]) < 0.011
      and r["open_paper"] == 1, f"the return splits into what sits in open positions and what closed trades made: {r['open_pct']} + {r['closed_pct']} = {r['ret_pct']}")
check([r["id"] for r in v["vs"]["rows"]] == ["main", "kraken"] and v["vs"]["rows"][0]["ret_pct"] == 0.4 and v["vs"]["rows"][1]["note"] == "no live picks yet",
      "the main book and the Kraken's picks lead the table")
check(len(v["vs"]["records"]["rows"]) == 7, "the records table has its seven measures")
gn = v["generations"]
check(gn["slots"] == [{"slot": "news", "chain": ["a-news"]}] and gn["total"] == 8 and len(gn["queued"]) == 3, f"AI generations by slot, 8 slots, 3 queued: {gn['slots']}")
last = by["a-news"]["last"]
check(last["t"] == "NXE" and last["at"] == "2026-12-03 11:35" and not pricepublic.sentence_prices(last["why"]) and "1.2%" in last["why"],
      f"the AI's last move, prices taken out: {last['why']}")
check("from 18 or higher" in by["c-001"]["does"], "a code rule's own description keeps its VIX level")
check({"phase2", "ai", "kraken"} <= set(v["gate_bars"]) and v["gate_bars"]["phase2"][0]["need"] == 3, "gate progress bars")
import zoneinfo
aware = dt.datetime(2026, 12, 4, 2, 0, tzinfo=zoneinfo.ZoneInfo("America/New_York"))  # the bot's own clock has a time zone
gb = islands.gate_bars(st, cfg, aware, {"since": "2026-12-02 22:18"}, {})
check("error" not in gb and gb["phase2"][0]["have"] == 1.2, f"gate bars with the bot's time-zone clock (Dec 4: they came back empty on the VM): {gb.get('error')}")
check(len(gb["phase2"]) == 2, "no memory bar before the meter has a number")
gb = islands.gate_bars(st, cfg, aware, {"since": "2026-12-02 22:18", "spare_mb": 210.94, "need_mb": 210.0}, {})
check(gb["phase2"][2] == {"label": "Memory to spare", "have": 210.9, "need": 210, "unit": "MB"}, f"the memory bar shows what the gate's test compares: {gb['phase2']}")
check(not pricepublic.find("state.json", json.dumps({"galapagos": {"view": v}}).encode()), "nothing in the page data trips the price check")

import scoreboard
lines = scoreboard._galapagos_lines({"galapagos": {"view": v}}, dt.datetime(2026, 12, 5, 8, 0))
txt = "\n".join(lines)
check("Against the S&P 500" in txt and "Patient Levels (main book)" in txt and "Records to beat" in txt, "the Saturday report carries the same table")

js = open("web/galapagos.js").read()
check(all(k in js for k in ("AI generations", "Leaderboard against the S&P 500", "Records to beat", "g2isl", "generations()")) and "last_prices" not in js
      and "gpsvg" not in js, "the page code has the new sections and reads no prices")
check(all(k in js for k in ("No lab book", "} open · ", " closed`", "b.unit", "Its own experiment")) and "a trade`" not in js,
      "one record line on every card (open and closed labelled apart), founders' own numbers inside, a unit on the gate bars")
check("__GALAPAGOS__" in open("web/app.html").read() and ".g2map" in open("web/app.html").read(), "the page loads it, with its styles")
print("ALL OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
