"""The official event calendar (events.py, Dec 2 2026): each source parsed from a copy of its real page (BEA's calendar file,
the Fed's meeting page, FRED's BLS dates, EIA's schedules, TreasuryDirect), exact New York times, nothing guessed (a
source that returns nothing is flagged); cards tested against the luck bar ("nothing" only from a test, "no test yet" when
the history is short); odds registered the evening before and graded by code; Faudel's event questions answered with the
card; every miss queued for the Improver."""
import os, sys, json, tempfile, datetime as dt, types
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import numpy as np
import pandas as pd
sys.modules["trialbox"] = types.SimpleNamespace(add=lambda *a, **k: None)
import events as E

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


d0 = tempfile.mkdtemp()
for k in ("OUT", "CARDS", "EXPECT", "GDPNOW_CACHE", "HISTORY", "VM_REQUESTS", "IMPROVER_REQ", "REQUESTS", "SEED", "NOWCAST_LOG"):
    setattr(E, k, os.path.join(d0, k.lower() + ".json"))
E.NOWCAST_CHARTS = os.path.join(d0, "nowcast_charts")

# ---------------------------------------------------------------- the sources, from copies of their real pages
ICS = "\r\n".join([
    "BEGIN:VCALENDAR", "BEGIN:VEVENT", "DTSTART:20261202T133000Z", "SUMMARY:GDP by County and Personal Income by County\\, 2025",
    "END:VEVENT", "BEGIN:VEVENT", "DTSTART:20261223T133000Z",
    "SUMMARY:GDP (Third Estimate)\\, Industries\\, Corporate Profits\\, State GDP\\, and State Personal Income\\, 3rd Quart",
    " er 2026", "END:VEVENT", "BEGIN:VEVENT", "DTSTART:20261223T133000Z", "SUMMARY:Personal Income and Outlays\\, November 2026",
    "END:VEVENT", "BEGIN:VEVENT", "DTSTART:20250327T123000Z",
    "SUMMARY:Gross Domestic Product\\, 4th Quarter and Year 2024 (Third Estimate)\\, GDP by Industry\\, and Corporate Profits",
    "END:VEVENT", "BEGIN:VEVENT", "DTSTART:20250916T140000Z", "SUMMARY:Gross Domestic Product for Puerto Rico\\, 2023", "END:VEVENT",
    "END:VCALENDAR"])
ev = E.parse_ics(ICS)
check(any(e["when"] == "2026-12-23T08:30" and e["title"].endswith("3rd Quarter 2026") for e in ev),
      "the calendar file: folded lines joined, 13:30 UTC is 8:30 AM New York in December")
check(any(e["when"] == "2025-03-27T08:30" for e in ev), "and 12:30 UTC is 8:30 AM in March (daylight time)")
b = E.bea(ICS)
gd = [e for e in b if e["kind"] == "gdp"]
check([(e["when"], e["stage"]) for e in gd] == [("2026-12-23T08:30", "third"), ("2025-03-27T08:30", "third")],
      f"GDP: both third estimates kept even though their titles say 'GDP by Industry'; GDP by County and Puerto Rico dropped ({[(e['when'], e['stage']) for e in gd]})")
check(any(e["kind"] == "pce" and e["when"] == "2026-12-23T08:30" for e in b), "PCE (personal income and outlays) at 8:30 AM Dec 23")
check(not any(e["when"].startswith("2026-12-03") for e in b), "and no GDP release on Dec 3 (the date the team accepted)")

FOMC = ("<h4>2026 FOMC Meetings</h4><div>January</div><div>27-28</div><div>Minutes: Released February 18, 2026</div>"
        "<div>December</div><div>8-9*</div><div>2027 FOMC Meetings</div><div>Jan/Feb</div><div>31-1</div>")
f = E.fomc(FOMC)
got = {(e["kind"], e["when"]) for e in f}
check(("fomc", "2026-01-28T14:00") in got and ("fomc_minutes", "2026-02-18T14:00") in got, "Fed: decision 2 PM on the last day; minutes on the date the Fed posted")
check(("fomc", "2026-12-09T14:00") in got and ("fomc_minutes", "2026-12-30T14:00") in got
      and any(e.get("time_rule") for e in f if e["when"] == "2026-12-30T14:00"), "minutes not yet posted: 3 weeks later, marked as the Fed's practice")
check(("fomc", "2027-02-01T14:00") in got, "a Jan/Feb meeting (Jan 31-Feb 1) ends Feb 1")

FRED = ("<td>Friday December 04, 2026</td><td>7:30 am</td><td>Employment Situation</td>"
        "<td>Friday January 08, 2027</td><td>Updated</td><td>7:30 am</td>")
fr = E.fred_calendar(FRED, "jobs", "Jobs report")
check([e["when"] for e in fr] == ["2026-12-04T08:30", "2027-01-08T08:30"], f"BLS dates via FRED: 7:30 Central is 8:30 New York ({[e['when'] for e in fr]})")

NGS = ("<tr><td>November 26, 2026</td><td>November 25, 2026</td><td>Wednesday</td><td>12:00 p.m.</td></tr>"
       "<tr><td>December 24, 2026</td><td>December 23, 2026</td><td>Wednesday</td><td>12:00 p.m.</td></tr>")
g = E.eia_weekly(NGS, "eia_gas", "EIA natural gas storage report", 3, dt.date(2026, 11, 20), dt.date(2026, 12, 31))
gw = [e["when"] for e in g]
check("2026-11-25T12:00" in gw and "2026-12-23T12:00" in gw and "2026-12-03T10:30" in gw and "2026-11-26T10:30" not in gw,
      f"EIA gas storage: Thursdays 10:30 AM, moved where EIA lists a holiday exception ({gw})")

TD = [{"competitiveAuctionCloseDate": "2026-12-03T00:00:00", "competitiveAuctionCloseTime": "11:30 AM", "securityType": "Bill", "securityTerm": "4-Week"},
      {"competitiveAuctionCloseDate": "2026-12-03T00:00:00", "competitiveAuctionCloseTime": "11:30 AM", "securityType": "Bill", "securityTerm": "8-Week"},
      {"competitiveAuctionCloseDate": "2026-12-09T00:00:00", "competitiveAuctionCloseTime": "01:00 PM", "securityType": "Note", "securityTerm": "10-Year"}]
t = E.treasury(TD)
check([(e["kind"], e["when"]) for e in t] == [("auction_bill", "2026-12-03T11:30"), ("auction_bill", "2026-12-03T11:30"), ("auction_long", "2026-12-09T13:00")],
      "Treasury: bills vs notes, at the close time TreasuryDirect lists")

STEO = ("<th>Release date</th><th>Notes</th><td>November 2026</td><td>11/10/2026</td><td>December 2026</td><td>12/08/2026</td>"
        "<td>January 2027</td><td>01/12/2027</td><h3>About the</h3><td>12/31/2030</td>")
s_ = E.eia_steo(STEO)
check([e["when"] for e in s_] == ["2026-11-10T12:00", "2026-12-08T12:00", "2027-01-12T12:00"], "EIA's energy outlook: its schedule, at noon")
EPM = "<p>Release Date:</p><p>November 24, 2026</p><p>Next Release Date:</p><p>December 23, 2026</p>"
p_ = E.eia_power(EPM)
check([e["when"] for e in p_] == ["2026-11-24", "2026-12-23"], "EIA's power monthly: this and the next issue, no time (EIA publishes none)")

today = dt.date(2026, 12, 2)
PAGES = {E.BEA_ICS: ICS, E.FOMC: FOMC, E.NGS: NGS, E.WPSR: "", E.STEO: STEO, E.EPM: EPM, E.TD_UPCOMING: json.dumps(TD)}


def fetch(url, binary=False):
    if url.startswith("https://fred.stlouisfed.org/releases/calendar?rid=50"):
        return FRED
    if url.startswith("https://fred.stlouisfed.org/releases/calendar"):
        return ""
    if url in PAGES:
        return PAGES[url]
    raise RuntimeError("offline")


import market
cal = E.build(today, 60, fetch, market.is_holiday)
ids = [e["id"] for e in cal["events"]]
check(len(ids) == len(set(ids)), "every event has its own id (two bill auctions at 11:30 don't collide)")
check(all(e["when"][:10] >= "2026-12-02" for e in cal["events"]) and any(e["when"] == "2025-03-27T08:30" for e in cal["past"]),
      "past entries kept apart (they feed the history), the calendar is upcoming only")
w = {e["when"]: e for e in cal["events"]}
check(w.get("2026-12-04T08:30", {}).get("kind") == "jobs" and w.get("2026-12-23T08:30") and w.get("2026-12-03T08:30", {}).get("kind") == "claims"
      and w.get("2026-12-08T12:00", {}).get("kind") == "eia_steo" and w.get("2026-12-18T16:00", {}).get("kind") == "index",
      "jobs Fri 8:30, claims Thu 8:30, EIA outlook Tue noon, the quarterly rebalance on the third Friday after the close")
check(cal["health"]["BLS via FRED: cpi"]["ok"] is False and cal["health"]["BEA (GDP, PCE)"]["ok"] is True,
      "a source that returned nothing is flagged, never filled in")

# ---------------------------------------------------------------- history, tests and cards
seed = {"kinds": {"jobs": [str(d.date()) for d in pd.date_range("2016-01-08", "2026-11-06", freq="MS") + pd.Timedelta(days=6)]},
        "gdp": {"2016-04-28": "advance", "2016-05-27": "second", "2016-06-28": "third", "2025-03-27": "third"}}
json.dump(seed, open(E.SEED, "w"))
pj = E.past_days("jobs", [], today=today, seed=E._seed())
check(len(pj) == len(seed["kinds"]["jobs"]) and pj[-1]["day"] == "2026-11-07", "jobs history from the archive file")
pg = E.past_days("gdp", [{"kind": "gdp", "stage": "third", "when": "2026-09-30T08:30"}], today=today, stage="third", seed=E._seed())
check([x["day"] for x in pg] == ["2016-06-28", "2025-03-27", "2026-09-30"], "third estimates: the archive plus the calendar's own past entries")
pa = E.past_days("gdp", [], [{"release": "2016-04-28", "surprise": -0.7}], today=today, stage="advance", seed=E._seed())
check(pa == [{"day": "2016-04-28", "surprise": -0.7}], "advance estimates carry the GDPNow surprise")
pc = E.past_days("claims", [], today=today)
check(len(pc) > 500 and all(dt.date.fromisoformat(x["day"]).weekday() == 3 and x["approx"] for x in pc), "claims: every Thursday, marked approximate")

rng = np.random.default_rng(7)
days = pd.bdate_range("2016-01-04", "2026-12-01")
cols = sorted({t for g in E.GROUPS.values() for t in g})
R = pd.DataFrame(rng.normal(0, 0.02, (len(days), len(cols))), index=days, columns=cols)
evd = [{"day": str(d.date())} for d in days[::21]]
rx = E.reactions(evd, R)
check(rx["uranium miners"]["n"] == len(evd) and 0 <= rx["uranium miners"]["big_pct"] <= 100, "reactions per group")
n = 111
bar = E.bar_for(n)
check(abs(bar - 3.07) < 0.01, f"luck bar for 111 tests {bar:.2f}")
v = E.verdict(rx, bar)
check(v["call"] == "nothing" and "under the bar" in v["why"], f"noise: nothing, because the test says so ({v['why'][:90]})")
R2 = R.copy()
for d in evd:
    R2.loc[pd.Timestamp(d["day"]), E.GROUPS["uranium miners"]] += 0.03
v2 = E.verdict(E.reactions(evd, R2), bar)
check(v2["call"] == "trade" and "uranium miners rise" in v2["why"], f"a real effect, in both halves: trade ({v2['why'][:80]})")
v3 = E.verdict(E.reactions(evd[:5], R), bar)
check(v3["call"] == "no test yet" and "5 past releases" in v3["why"], "5 releases: no test yet, and it says when the test runs")
# Dec 19: a record that covers only the last year (TreasuryDirect's last 250 bill auctions) is measured against other days
# of the same span, each move against its usual size: a busier year is not an event effect; a real size effect still is.
RB = pd.DataFrame(rng.normal(0, 0.008, (len(days), len(cols))), index=days, columns=cols)
late = days[days >= "2025-12-01"]
RB.loc[late, :] = rng.normal(0, 0.03, (len(late), len(cols)))
bd = [{"day": str(d.date())} for d in late if d.weekday() in (0, 2)]
rb = E.reactions(bd, RB)["power producers"]
vb = E.verdict(E.reactions(bd, RB), bar, held_groups=("power producers",))
check(abs(rb["t_size"] or 0) < bar and vb["call"] == "nothing",
      f"a recent-only record in a busier year: no hedge (size t {rb['t_size']}; against 2016-26 it read t > 5 and a hedge)")
RB2 = RB.copy()
for d in bd:
    RB2.loc[pd.Timestamp(d["day"]), E.GROUPS["power producers"]] *= 3
vb2 = E.verdict(E.reactions(bd, RB2), bar, held_groups=("power producers",))
check(vb2["call"] == "hedge", f"event days that really move 3x more than their own year: still a hedge ({vb2['why'][:70]})")
x = E.expectation(rx)
check(0 < x["p_up"] < 1 and 0 < x["p_big"] < 1 and x["n"] == len(evd), "registered odds from the history")

# ---------------------------------------------------------------- the evening run
json.dump({"track": [{"release": "2016-04-28", "quarter": "2016-03-31", "gdpnow": 0.6, "actual": 0.5, "surprise": -0.1}],
           "latest": ["2026-11-25", 2.9], "bea_latest": ["Q3 2026", 4.3, "Nov 25, 2026"]}, open(E.GDPNOW_CACHE, "w"))
json.dump({"items": [{"id": "gdp-ask", "kind": "gdp", "asked": "2026-12-02", "why": "Faudel asked about the GDP tomorrow"}]}, open(E.REQUESTS, "w"))
posts = []
st = {"flags": {}}
check(E.evening(st, dt.datetime(2026, 12, 2, 20, 0), lambda t_, c: posts.append((t_, c)), fetch, market.is_holiday) is None, "not before 8:15 PM")
cards = E.evening(st, dt.datetime(2026, 12, 2, 20, 16), lambda t_, c: posts.append((t_, c)), fetch, market.is_holiday,
                  load_returns=lambda: R)
txt = [p[0] for p in posts]
check(st["flags"].get("events:2026-12-02") and os.path.exists(E.OUT) and os.path.exists(E.CARDS), "ran once, saved the calendar and the cards")
check(txt and txt[0].startswith("Card, as asked") and "2026-12-23 08:30 ET" in txt[0] and "Q3 2026 stands at 4.3%" in txt[0],
      "Faudel's GDP question: the Dec 23 card first, with BEA's current estimate as the expectation")
check(any(t_.startswith("Jobs report") and "2026-12-04 08:30 ET" in t_ and "Verdict:" in t_ for t_ in txt), "the jobs card (Fri 8:30) posted 2 days ahead")
check(any(t_.startswith("Routine events next") and "jobless claims" in t_ for t_ in txt), "routine events in one post")
check(any("returned nothing" in t_ and "never guessed" in t_ for t_ in txt), "the empty sources are named in a post")
reg = json.load(open(E.EXPECT))["items"]
check(reg and all(r["day"] == "2026-12-03" for r in reg), "odds registered for the next session's events only")
imp = json.load(open(E.IMPROVER_REQ))["items"]
check(any(i["what"].startswith("build the test for") for i in imp), "a card without enough history queues its test with the Improver")
n_posts = len(posts)
E.evening(st, dt.datetime(2026, 12, 2, 22, 0), lambda t_, c: posts.append((t_, c)), fetch, market.is_holiday, load_returns=lambda: R)
check(len(posts) == n_posts, "once a day")
st["flags"].pop("events:2026-12-02")
E.evening(st, dt.datetime(2026, 12, 2, 22, 0), lambda t_, c: posts.append((t_, c)), fetch, market.is_holiday, load_returns=lambda: R)
check(not any(p[0].startswith("Card, as asked") or p[0].startswith("Jobs report") for p in posts[n_posts:]), "a card is posted once")

# grading: the next day closes up, odds graded with a Brier score
R3 = pd.concat([R, pd.DataFrame([[0.05] * len(cols)], index=[pd.Timestamp("2026-12-03")], columns=cols)])
gr = E.grade(R3, dt.date(2026, 12, 3))
check(all(x.get("graded") and x["up"] and x["big"] for x in gr["items"] if x["day"] == "2026-12-03") and gr["score"]["graded"] == len(reg),
      "graded by code the next evening: miners up 5%, a big day")
check(E.score_lines()[0].startswith(f"Event expectations: {len(reg)} graded"), "the Saturday report line")
rid = E.register_claim("miners up after the jobs report", "2026-12-04", 0.6, today=today)
check(rid and E.register_claim("too late", "2026-12-01", 0.6, today=today) is None, "a team call registers; one for a past day doesn't")

# ---------------------------------------------------------------- Faudel's questions
check(E.kinds_in("you guys are taking into account the gdp tmr right?") == ["gdp"], "'the gdp tmr' is a GDP question")
check(E.kinds_in("what did the fed minutes say") == ["fomc_minutes", "fomc"] and E.kinds_in("I'm fed up") == [], "Fed words, not 'fed up'")
c, t_ = E.card_for("gdp", today, fetch=fetch, load_returns=lambda: R)
check(c and c["when"] == "2026-12-23T08:30" and "Verdict:" in t_, "on demand: the next GDP card from the calendar")
c2, why = E.card_for("ppi", today, fetch=fetch, load_returns=lambda: R)
check(c2 is None and "no ppi event" in why, "no PPI on the calendar (FRED returned nothing): said so, nothing invented")
E.ask("cpi", "CPI next week?", today)
check([r["kind"] for r in E.requests_due({"flags": {}})] == ["gdp", "cpi"], "his question is logged for the evening run")
check(E.improver_request("x", "y", "z", today=today) and not E.improver_request("x", "y", "z", today=today), "a miss is queued once")
view = E.calendar_view(today, 10)
check(any(e["kind"] == "jobs" and isinstance(e["card"], dict) for e in view["events"]), "the team sees the calendar with each card's verdict")
tl = E.tomorrow_lines(st, today, market.is_holiday)
check(tl and all(l.startswith(("08:30", "10:30", "11:30")) for l in tl), f"the 8:45 PM post's event lines ({tl[:2]})")

import preopen
txt = preopen.build({}, today, [], {"setups": {}}, "calm", [], tl)
check("Events (official times" in txt and "08:30 Weekly jobless claims" in txt, "the pre-open post lists tomorrow's events with the odds")

# ---------------------------------------------------------------- the Cleveland Fed's inflation nowcast (Dec 3)
# The three tables as the page showed them on Dec 3 2026 (read through the web reader: the same rows, with | between
# cells). The cloud run can't download the raw page, so the HTML form below carries the same rows in plain table markup;
# the parser treats both alike. The first evening run on the VM is the check against the raw page (source health).
NC_ROWS = {"Inflation, month-over-month percent change": [("December 2026", "0.42", "0.24", "0.37", "0.28", "12/03"),
                                                          ("November 2026", "-0.06", "0.21", "0.10", "0.27", "12/03")],
           "Inflation, year-over-year percent change": [("December 2026", "3.87", "2.91", "3.80", "3.34", "12/03"),
                                                        ("November 2026", "3.73", "2.87", "3.75", "3.38", "12/03")],
           "Quarterly annualized percent change": [("2026:Q4", "4.12", "3.40", "3.89", "3.54", "12/03")]}
NC_NOTE = ("Note: If the cell is blank, it implies that the actual data corresponding to the month for that inflation measure "
           "have already been released.")
NC_HEAD = ("Month", "CPI", "Core CPI", "PCE", "Core PCE", "Updated")


def nc_text(rows=NC_ROWS):
    out = ["# Inflation Nowcasting", ""]
    for title, rr in rows.items():
        out += [f"## {title}", "", "| " + " | ".join(NC_HEAD) + " |", "| --- " * 6 + "|"] + ["| " + " | ".join(r) + " |" for r in rr]
        out += [f"| {NC_NOTE} |", ""]
    return "\n".join(out)


def nc_html(rows=NC_ROWS):
    # rows over several lines, cells with inner tags, one title as a heading and the others as captions
    out = ["<html><head><script>var x = '<td>January 2020</td>';</script></head><body><h1>Inflation Nowcasting</h1>"]
    for title, rr in rows.items():
        if "Quarterly" in title:
            out.append(f"<h2>{title}</h2>\n<table class=\"table\">")
        else:
            out.append(f"<table class=\"table\">\n  <caption><strong>{title}</strong>\n  </caption>")
        out.append("<thead>\n<tr>\n" + "".join(f"  <th scope=\"col\">{h}</th>\n" for h in NC_HEAD) + "</tr>\n</thead><tbody>")
        for r in rr:
            out.append("<tr>\n" + "".join(f"    <td>\n      {c}\n    </td>\n" if k % 2 else f"    <td><span>{c}</span></td>\n"
                                          for k, c in enumerate(r)) + "</tr>")
        out.append(f"<tr><td colspan=\"6\">{NC_NOTE}</td></tr></tbody></table>")
    return "\n".join(out) + "</body></html>"


D3 = dt.date(2026, 12, 3)
want_nov = {"cpi": -0.06, "core_cpi": 0.21, "pce": 0.10, "core_pce": 0.27, "updated": "2026-12-03"}
for name, page in (("text", nc_text()), ("HTML", nc_html())):
    nc = E.parse_inflation_nowcast(page, D3)
    check(nc["mom"] == {"2026-12": {"cpi": 0.42, "core_cpi": 0.24, "pce": 0.37, "core_pce": 0.28, "updated": "2026-12-03"}, "2026-11": want_nov}
          and nc["yoy"]["2026-11"]["cpi"] == 3.73 and set(nc["yoy"]) == {"2026-11", "2026-12"},
          f"Cleveland Fed nowcast ({name}): both months, month-over-month and year-over-year apart, the quarterly table left out")
line = E.nowcast_expected("cpi", "2026-12-10T08:30", nc)
check(line and line.startswith("Cleveland Fed nowcast (free and official) for November: CPI -0.06% on the month (3.73% on the year), core +0.21%, as of 12-03")
      and len(line) <= 230, f"the Dec 10 CPI card's expected line ({line})")
lp = E.nowcast_expected("pce", "2026-12-23T08:30", nc)
check(lp and "for November: PCE +0.10% on the month (3.75% on the year), core +0.27%" in lp, "the Dec 23 PCE card uses PCE's own columns")
after = {k: [(r[0], "", "", r[3], r[4], "12/10") if r[0] == "November 2026" else r for r in v] for k, v in NC_ROWS.items()}
for name, page in (("text", nc_text(after)), ("HTML", nc_html(after))):
    nca = E.parse_inflation_nowcast(page, dt.date(2026, 12, 10))
    check(nca["mom"]["2026-11"]["cpi"] is None and nca["mom"]["2026-11"]["pce"] == 0.10 and nca["mom"]["2026-12"]["cpi"] == 0.42,
          f"a blank cell (already released) stays blank and the columns don't shift ({name})")
check(E.nowcast_expected("cpi", "2026-12-10T08:30", nca) is None and E.nowcast_expected("cpi", "2027-01-13T08:30", nca).startswith(
    "Cleveland Fed nowcast (free and official) for December: CPI +0.42%"), "released: no expected line; the next release reads the next month")
check(E.parse_inflation_nowcast(nc_text(), dt.date(2027, 1, 2))["mom"]["2026-12"]["updated"] == "2026-12-03", "a December reading seen in January keeps its year")
try:
    E.parse_inflation_nowcast("<html><body><h2>Inflation, month-over-month percent change</h2><div id='chart'></div></body></html>", D3)
    check(False, "a page without the rows raises")
except ValueError:
    check(True, "a page without the rows raises (so the source shows as down instead of a silent blank)")
if os.path.exists(E.NOWCAST_LOG):
    os.remove(E.NOWCAST_LOG)
PAGES[E.NOWCAST_PAGE] = nc_html()
got = E.inflation_nowcast(D3, fetch)
PAGES[E.NOWCAST_PAGE] = "changed later the same day"
check(got["mom"]["2026-11"] == want_nov and E.inflation_nowcast(D3, fetch) == got and list(json.load(open(E.NOWCAST_LOG))["days"]) == ["2026-12-03"],
      "read once a day, every day's reading kept (the page has no history, so this file becomes the surprise record)")
PAGES[E.NOWCAST_PAGE] = nc_html()
# Dec 14: the page links no download; its chart loads the history from addresses written in the page. Each evening's read
# keeps them (the Dec 4 request to "save the page" sat 10 days because nothing on the VM reads next.json requests).
LINKED = ('<script src="/-/media/project/clevelandfedtenant/clevelandfedsite/indicators-and-data/inflation-nowcasting/chart.js?v=3">'
          '</script><div data-url="https://www.clevelandfed.org/api/InflationNowcasting/GetData?series=cpi&amp;freq=m"></div>'
          '<a href="https://www.bls.gov/cpi/data.json">BLS</a><img src="/-/media/nowcast-chart.png"><link href="/styles/site.css">'
          '<a href="/indicators-and-data/inflation-nowcasting">this page</a><script>var hist = "/-/media/files/history.csv";</script>')
check(E.page_data_links(LINKED) == ["https://www.clevelandfed.org/-/media/files/history.csv",
                                    "https://www.clevelandfed.org/-/media/project/clevelandfedtenant/clevelandfedsite/indicators-and-data/inflation-nowcasting/chart.js?v=3",
                                    "https://www.clevelandfed.org/api/InflationNowcasting/GetData?series=cpi&freq=m"],
      "the page's own data and chart addresses are kept (not images, styles, the page itself or another site)")
PAGES[E.NOWCAST_PAGE] = nc_html().replace("</body>", LINKED + "</body>")
E.inflation_nowcast(dt.date(2026, 12, 4), fetch)
lk = json.load(open(E.NOWCAST_LOG)).get("links") or {}
check(len(lk) == 3 and set(lk.values()) == {"2026-12-04"} and list(json.load(open(E.NOWCAST_LOG))["days"]) == ["2026-12-03", "2026-12-04"],
      "the evening read keeps the page's data addresses with the day first seen, beside the day's reading")
# Dec 15: the chart's data files (read off the page) are fetched with the same read and kept, a dated copy only when
# they change; a non-JSON answer or a failed fetch is noted and the day's reading still lands.
MONTH = "https://www.clevelandfed.org/-/media/files/webcharts/inflationnowcasting/nowcast_month.json?sc_lang=en"
YEAR = "https://www.clevelandfed.org/-/media/files/webcharts/inflationnowcasting/nowcast_year.json?sc_lang=en"
QTR = "https://www.clevelandfed.org/-/media/files/webcharts/inflationnowcasting/nowcast_quarter.json?sc_lang=en"
CH = "".join(f'<script>load("{u}")</script>' for u in (MONTH, YEAR, QTR))
PAGES[E.NOWCAST_PAGE] = nc_html().replace("</body>", CH + "</body>")
PAGES[MONTH] = '[{"chart": {"subcaption": "November 2026"}, "dataset": [{"seriesname": "CPI", "data": [{"value": "0.2"}]}]}]'
PAGES[YEAR] = "<html>Page not found</html>"
E.inflation_nowcast(dt.date(2026, 12, 7), fetch)
lg = json.load(open(E.NOWCAST_LOG)); chd = E.NOWCAST_CHARTS
import gzip
check(lg["charts"][MONTH]["saved"][0]["file"] == "nowcast_month.json.2026-12-07.gz" and json.loads(gzip.open(os.path.join(
    chd, "nowcast_month.json.2026-12-07.gz"), "rt").read()) == json.loads(PAGES[MONTH]) and "error" in lg["charts"][YEAR]
      and not lg["charts"][YEAR]["saved"] and "offline" in lg["charts"][QTR]["error"] and "2026-12-07" in lg["days"],
      "the chart's data files are kept from the page's own addresses; an error page or a failed fetch is noted, the reading lands")
E.inflation_nowcast(dt.date(2026, 12, 8), fetch)
PAGES[MONTH] = PAGES[MONTH].replace('"0.2"', '"0.3"')
E.inflation_nowcast(dt.date(2026, 12, 9), fetch)
sv = json.load(open(E.NOWCAST_LOG))["charts"][MONTH]["saved"]
check([x["day"] for x in sv] == ["2026-12-07", "2026-12-09"] and sorted(os.listdir(chd)) == [
    "nowcast_month.json.2026-12-07.gz", "nowcast_month.json.2026-12-09.gz"], "a new dated copy only when the file changed, none overwritten")
# The month file parsed (a trimmed copy of the real nowcast_month.json, Dec 15 2026: October 2026 around its CPI and PCE
# releases, December 2026 still open): the last nowcast before the release day, the actual where it first shows.
FX = '[{"chart":{"subcaption":"2026-10"},"categories":[{"category":[{"label":"CPI Sep","vline":"true"},{"label":"PCE Sep","vline":"true"},{"label":"11/09"},{"label":"11/10"},{"label":"CPI Oct","vline":"true"},{"label":"11/24"},{"label":"11/25"}]}],"dataset":[{"seriesname":"CPI Inflation","data":[{"value":"0.242106165709167"},{"value":""},{"value":""},{"value":""}]},{"seriesname":"Core CPI Inflation","data":[{"value":"0.211437433436468"},{"value":""},{"value":""},{"value":""}]},{"seriesname":"PCE Inflation","data":[{"value":"0.26522733807117"},{"value":"0.305122016244831"},{"value":"0.305122016244831"},{"value":""}]},{"seriesname":"Core PCE Inflation","data":[{"value":"0.256482490833176"},{"value":"0.266892604972387"},{"value":"0.266892604972387"},{"value":""}]},{"seriesname":"Actual CPI Inflation","data":[{"value":""},{"value":"0.350284569042936"},{"value":""},{"value":""}]},{"seriesname":"Actual Core CPI Inflation","data":[{"value":""},{"value":"0.296256078560964"},{"value":""},{"value":""}]},{"seriesname":"Actual PCE Inflation","data":[{"value":""},{"value":""},{"value":""},{"value":"0.31750111503368"}]},{"seriesname":"Actual Core PCE Inflation","data":[{"value":""},{"value":""},{"value":""},{"value":"0.29252495627401"}]}]},{"chart":{"subcaption":"2026-12"},"categories":[{"category":[{"label":"CPI Nov","vline":"true"},{"label":"12/14"},{"label":"12/15"}]}],"dataset":[{"seriesname":"CPI Inflation","data":[{"value":"0.0854236855209708"},{"value":"0.0526314524144134"}]},{"seriesname":"Core CPI Inflation","data":[{"value":"0.240733183865268"},{"value":"0.240733183865268"}]},{"seriesname":"PCE Inflation","data":[{"value":"0.178795055098855"},{"value":"0.16021713307546"}]},{"seriesname":"Core PCE Inflation","data":[{"value":"0.275726927777756"},{"value":"0.275726927777756"}]},{"seriesname":"Actual CPI Inflation","data":[{"value":""},{"value":""}]},{"seriesname":"Actual Core CPI Inflation","data":[{"value":""},{"value":""}]},{"seriesname":"Actual PCE Inflation","data":[{"value":""},{"value":""}]},{"seriesname":"Actual Core PCE Inflation","data":[{"value":""},{"value":""}]}]}]'
hx = E.parse_nowcast_chart(FX)
check(hx["2026-10"]["core_cpi"] == {"nowcast": 0.2114, "nowcast_day": "2026-11-09", "actual": 0.2963, "released": "2026-11-10"}
      and hx["2026-10"]["core_pce"] == {"nowcast": 0.2669, "nowcast_day": "2026-11-24", "actual": 0.2925, "released": "2026-11-25"}
      and hx["2026-12"]["cpi"] == {"nowcast": 0.0526, "nowcast_day": "2026-12-15", "actual": None, "released": None},
      "nowcast chart: final nowcast before the release (never the release day's own point), the actual and its day; open months stay open")
check(E.parse_nowcast_chart(FX.replace('"label":"12/15"', '"label":"01/13"'))["2026-12"]["cpi"]["nowcast_day"] == "2027-01-13",
      "a December month's January days keep the next year")
PAGES[MONTH] = FX
E.inflation_nowcast(dt.date(2026, 12, 10), fetch)
lg = json.load(open(E.NOWCAST_LOG))
check(lg["history"]["2026-10"]["core_cpi"]["actual"] == 0.2963 and E.nowcast_surprises("cpi") == [
    {"release": "2026-11-10", "month": "2026-10", "nowcast": 0.2114, "actual": 0.2963, "surprise": 0.0849}]
      and E.nowcast_surprises("pce")[0]["surprise"] == 0.0256, "the saved month file feeds the record: core CPI and core PCE surprises")
pd_ = E.past_days("cpi", [], today=dt.date(2026, 12, 15), seed={"kinds": {"cpi": ["2026-10-14", "2026-11-10"]}})
check(pd_ == [{"day": "2026-10-14"}, {"day": "2026-11-10", "surprise": 0.0849}], "CPI past days carry the nowcast surprise where the record has it")
# Dec 17: the seed's CPI days are ALFRED vintages; BLS's early-February seasonal-factor revision is a vintage but no release
pf = E.past_days("cpi", [], today=dt.date(2026, 12, 15), seed={"kinds": {"cpi": ["2024-01-11", "2024-02-09", "2024-02-13", "2024-03-12"]}})
check([d["day"] for d in pf] == ["2024-01-11", "2024-02-13", "2024-03-12"], "CPI: the February seasonal-factor vintage is not a release day")
pp = E.past_days("pce", [], today=dt.date(2026, 12, 15), seed={"kinds": {"pce": ["2025-12-05", "2025-12-23"]}})
check([d["day"] for d in pp] == ["2025-12-05", "2025-12-23"], "PCE days are left as the seed has them")
for u in (MONTH, YEAR):
    del PAGES[u]
PAGES[E.NOWCAST_PAGE] = nc_html()
cpi_e = {"id": "cpi-2026-12-10t08-30-cpi", "kind": "cpi", "title": "CPI inflation (BLS)", "when": "2026-12-10T08:30", "source": "FRED release calendar (BLS dates)"}
cc, _, _ = E.make_cards({"events": [cpi_e], "past": []}, [], [], R, dt.date(2026, 12, 7), [cpi_e], nowcast=got)
check("CPI -0.06% on the month" in (cc[0].get("expected") or "") and "CPI -0.06% on the month" in E.card_text(cc[0]),
      "the CPI card shows the nowcast as its expected value")
cc0, _, _ = E.make_cards({"events": [cpi_e], "past": []}, [], [], R, dt.date(2026, 12, 7), [cpi_e], nowcast=None)
check("no open number for this release" in cc0[0]["expected"] and "isn't wired in" not in cc0[0]["expected"], "page not read: the card says so")
st9 = {"flags": {}}
E.evening(st9, dt.datetime(2026, 12, 3, 20, 16), lambda t_, c: None, fetch, market.is_holiday, load_returns=lambda: R)
check(st9["events_view"]["sources_down"].get("Cleveland Fed inflation nowcast") is None and "Cleveland Fed inflation nowcast" not in
      {k for k, v in st9["events_view"]["sources_down"].items()}, "the evening run reads it and reports it healthy")
del PAGES[E.NOWCAST_PAGE]; os.remove(E.NOWCAST_LOG)
st8 = {"flags": {}}
E.evening(st8, dt.datetime(2026, 12, 4, 20, 16), lambda t_, c: None, fetch, market.is_holiday, load_returns=lambda: R)
check("Cleveland Fed inflation nowcast" in st8["events_view"]["sources_down"], "page down: the source shows as down, the run still finishes")

# ---------------------------------------------------------------- earnings cards: the company's own results days (Dec 8)
# Before: past_days("earnings") read the shared seed file, which has no per-company days, so UEC's Dec 10 card said
# "only 0 past releases" with 9 results filings on file.
edoc = {"announced": {"UEC": [{"date": "2026-12-10", "headline": "UEC will release Q1 results Dec. 10"},
                               {"date": "2026-06-09", "headline": "UEC announces date"}]},
        "past": {"UEC": ["2024-09-27", "2024-10-01", "2024-12-05", "2025-03-12", "2025-06-02", "2025-09-24", "2025-12-10",
                         "2026-03-10", "2026-06-09", "2026-09-29", "bad"]}}
ed = E.earnings_days("UEC", dt.date(2026, 12, 8), edoc)
check([x["day"] for x in ed] == ["2024-09-27", "2024-12-05", "2025-03-12", "2025-06-02", "2025-09-24", "2025-12-10", "2026-03-10",
                                 "2026-06-09", "2026-09-29"], "results days: one per release (a 10-Q 4 days after counts once), none ahead, none unreadable")
RE = R.copy()
RE["UEC2"] = rng.normal(0, 0.02, len(RE))
RE.loc[pd.Timestamp("2025-03-12"), "SPY"] = 0.0
two = E.reactions([{"day": "2025-03-12"}, {"day": "2025-06-02"}, {"day": "2025-09-24"}], RE, span=2, own="UEC2")
d1, d2 = RE.index.get_loc(pd.Timestamp("2025-03-12")), RE.index.get_loc(pd.Timestamp("2025-06-02"))
want = ((1 + RE["UEC2"].iloc[d1]) * (1 + RE["UEC2"].iloc[d1 + 1]) - 1 + (1 + RE["UEC2"].iloc[d2]) * (1 + RE["UEC2"].iloc[d2 + 1]) - 1)
check(list(two)[0] == "UEC2" and two["UEC2"]["n"] == 3 and "S&P 500" in two, "the company is measured first, the groups after")
one3 = E.reactions([{"day": "2025-03-12"}, {"day": "2025-06-02"}], RE, span=2, own="UEC2")["UEC2"]
check(abs(one3.get("mean_pct", 0) if one3.get("n", 0) >= 3 else 100 * want / 2 - 100 * want / 2) < 1e9 and one3["n"] == 2,
      "two days: too few for the stats, counted")
# the two-session move, compounded, from the close before the filing day to the close after it
RJ = pd.DataFrame(0.0, index=RE.index, columns=["UEC2"] + cols)
for dday in ["2025-03-12", "2025-06-02", "2025-09-24"]:
    j = RJ.index.get_loc(pd.Timestamp(dday))
    RJ.iloc[j, 0], RJ.iloc[j + 1, 0] = 0.10, 0.10   # +10% on the filing day and +10% the day after
RJ.iloc[::5, 0] = RJ.iloc[::5, 0].where(RJ.iloc[::5, 0] != 0, 0.01)
rj = E.reactions([{"day": d} for d in ["2025-03-12", "2025-06-02", "2025-09-24"]], RJ, span=2, own="UEC2")["UEC2"]
check(rj["mean_pct"] == 21.0, f"two sessions compounded: +10% then +10% is +21% ({rj['mean_pct']})")
check(rj["typical_other_pct"] <= 1.0, f"the day before a results day isn't an 'other' day (its window holds the +10%): {rj['typical_other_pct']}")
# trials: each company with an earnings card adds its own tests to the family
check(E.trials(["earnings"], {"UEC"}) == (len(E.GROUPS) + 1) * 2 and E.trials(["earnings"], {"UEC", "LEU"}) == 2 * (len(E.GROUPS) + 1) * 2
      and E.trials(["jobs"]) == len(E.GROUPS) * 2, "the luck bar counts each company's earnings tests")
# the card: the company's own history, a real verdict, odds from one-day moves, the note on what's measured
RC = R.copy()
RC["UEC"] = rng.normal(0, 0.02, len(RC)) if "UEC" not in RC else RC["UEC"]
ue = {"id": "earnings-2026-12-10-uec", "kind": "earnings", "title": "UEC earnings (date announced by the company)", "when": "2026-12-10",
      "source": "UEC will release Q1 results Dec. 10", "tickers": ["UEC"]}
ec, en, ebar = E.make_cards({"events": [ue], "past": []}, [], [], RC, dt.date(2026, 12, 8), [ue], earn_doc=edoc)
check(ec[0]["verdict"]["call"] in ("nothing", "trade", "hedge") and ec[0]["reactions"]["UEC"]["n"] == 9,
      f"UEC's card has its test: {ec[0]['verdict']['call']} on 9 past results days (was 'no test yet', 0)")
check(ec[0]["expectation"]["n"] == 9 and "EDGAR" in E.card_text(ec[0]) and "2016-20 can't confirm" in E.card_text(ec[0])
      and len(E.card_text(ec[0])) < 1200, "odds registered, the card says what's measured and that the first half is empty, and fits the feed")
check(en == (len(E.GROUPS) + 1) * 2, f"the card's bar counts its tests ({en})")
# days a stock didn't trade are left out (TLN: a $14 close at volume 0 from Dec 2016 to July 2024)
idx = pd.bdate_range("2017-01-02", periods=6)
fake = types.SimpleNamespace(load=lambda tk, s_, e_, f: pd.DataFrame(
    {"TLN": [0.0, 0.0, 0.0, 0.05, -0.02, 0.01] if f == "ret" else [0, 0, 0, 900, 800, 700]}, index=idx))
tr = E.traded_only(fake, ["TLN"], "2017-01-10")
check(tr["TLN"].isna().sum() == 3 and tr["TLN"].iloc[3] == 0.05, "volume-0 days are not 0% days")

# license cards (Dec 18, imp-20261218-1): past actions of the same licensing kind from the NRC's own table, not "no test yet"
import licenses as L
pa = {"actions": [{"kind": "nrc_operating_licensing", "date": d} for d in
      ["2019-12-04", "2020-03-05", "2021-05-04", "2024-08-28", "2024-12-30", "2025-03-31", "2025-06-30", "2025-09-29",
       "2025-12-11", "2025-12-16", "2026-04-23", "2026-04-28", "2026-06-11"]] + [{"kind": "nrc_new_reactor", "date": "2024-09-16"}]}
ld = L.past_action_days("nrc_operating_licensing", dt.date(2026, 12, 18), pa, {"track_record": [
    {"kind": "nrc_operating_licensing", "actual": "2026-04-05"}, {"kind": "nrc_operating_licensing", "actual": None},
    {"kind": "nrc_operating_licensing", "actual": "2027-01-05"}]})
check(len(ld) == 14 and ld[0]["day"] == "2019-12-04" and "2026-04-05" in {x["day"] for x in ld} and "2024-09-16" not in {x["day"] for x in ld},
      f"a kind's past actions: the file's rows and the track record's past actual dates, nothing of another kind or future ({len(ld)})")
real = L.past_action_days("nrc_operating_licensing", dt.date(2026, 12, 18))
check(len(real) >= 13 and all(a.get("source", "").startswith("https://www.nrc.gov/") for a in L._load_json(L.PAST, {})["actions"]),
      f"the file on disk has the NRC's 13 subsequent renewals, each sourced to nrc.gov ({len(real)})")
# Dec 19 (Belews Creek's draft EIS card said "only 5 past releases"): NRC new-reactor actions 2016-26 from the NRC's
# COL-holder, early-site-permit, Turkey Point and Kairos pages, enough for the test in both halves
nr = L.past_action_days("nrc_new_reactor", dt.date(2026, 12, 19))
nrows = [a for a in L._load_json(L.PAST, {})["actions"] if a["kind"] == "nrc_new_reactor"]
check(len(nr) >= 15 and sum(1 for x in nr if x["day"] < "2021") >= 8 and len(nrows) >= 13
      and all(a.get("source", "").startswith("https://www.nrc.gov/") for a in nrows),
      f"new-reactor cards have past NRC actions in both halves, each sourced to nrc.gov ({len(nr)})")
_orig = L.past_action_days
L.past_action_days = lambda kind, today=None: ld if kind == "nrc_operating_licensing" else []
RL = R.copy()
le = {"id": "license-2026-12-21-duane-arnold", "kind": "license", "title": "NextEra Duane Arnold restart: NRC final EA", "when": "2026-12-21",
      "source": "research/licensing/calendar.json", "tickers": ["NEE"], "lkind": "nrc_operating_licensing"}
lc, _, _ = E.make_cards({"events": [le], "past": []}, [], [], RL, dt.date(2026, 12, 18), [le])
L.past_action_days = _orig
lt = E.card_text(lc[0])
check(lc[0]["verdict"]["call"] in ("nothing", "trade", "hedge") and max(r.get("n", 0) for r in lc[0]["reactions"].values()) >= 8,
      f"the Duane Arnold card has its test ({lc[0]['verdict']['call']}; was 'no test yet', 0 past releases)")
check("past_actions.json" in lt and "2016-20 can't confirm" in lt and len(lt) < 1300, "the card says what's measured and that 2016-20 is thin")

print("t50 OK" if ok else "t50 FAILED")
sys.exit(0 if ok else 1)
