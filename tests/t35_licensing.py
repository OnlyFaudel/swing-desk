"""Licensing calendar (licenses.py): base rates computed from the sourced track record, checkpoints for dates past the
options' reach, the official-page tracker (NRC schedule tables, FAST-41 change log, CNSC facility page), the log and the
live overlay, news slip/early words, and run.licensing_tick's posts and phone alerts."""
import os, sys, json, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import fakenet; fakenet.install()
import licenses as L
d0 = tempfile.mkdtemp()
L.LOG, L.LIVE, L.WATCH = (os.path.join(d0, x) for x in ("log.json", "live.json", "watch.json"))
today = dt.date(2026, 12, 1)
ok = True
def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)

# 1) base rates from the track record (each line sourced in the file)
br = L.base_rates(today)
check((br["nrc_new_reactor"]["n"], br["nrc_new_reactor"]["early"], br["nrc_new_reactor"]["late"]) == (6, 4, 1), f"NRC new reactors: 6 dates, 4 early, 1 late {br['nrc_new_reactor']['n'], br['nrc_new_reactor']['early'], br['nrc_new_reactor']['late']}")
check((br["restart_company_target"]["n"], br["restart_company_target"]["late"]) == (3, 2), "restarts: 3 company dates, 2 late (Palisades, Duane Arnold), 1 early (Crane)")
check(br["new_build_first_power"]["late"] == 3 and br["new_build_first_power"]["early"] == 0, "first-of-a-kind builds: all 3 late (Vogtle 3, Vogtle 4, Aurora)")
check(br["cnsc_decision"]["days_after_hearing"] == [20, 56, 69], "CNSC decisions 20, 56 and 69 days after the hearing")
check(br["nrc_fuel_facility"]["late"] == 1 and any("95%" in a for a in br["nrc_fuel_facility"]["agency"]), "fuel facilities: Project IKE's slip + the NRC's own on-time record")
check(all(e.get("source") for k in br for e in br[k]["examples"]), "every example carries its source")
# every milestone has an official source with a URL (or says why not)
ms = L.milestones()
check(all((m.get("source") or {}).get("url") for m in ms), "every calendar milestone has a source URL")
check(all(m.get("tickers") or m.get("readthrough") for m in ms), "every milestone names the stocks it hits")

# 2) the Jackpot feed: playable dates, too-close dates, and checkpoints for dates past the options' reach
fj = {r["id"]: r for r in L.for_jackpot(today, dt.date(2028, 10, 31))}
check(fj["palisades-restart"]["playable"] is False and "past due" in fj["palisades-restart"]["why_not"], "Palisades (past due) is not a bet, it's a slip to watch")
cp = [c["id"] for c in fj["rook1-production"].get("checkpoints", [])]
check(fj["rook1-production"]["playable"] and "rook1-shaft-sinking" in cp and "rook1-airstrip" not in cp, f"Rook I 2030: playable through checkpoints in reach, not the too-close airstrip {cp}")
check("gle-paducah-licence" not in fj and L.get("gle-paducah-licence")["done_on"] == "2026-11-30" and L.get("gle-paducah-staff-review")["status"] == "done",
      "GLE licence issued Nov 30 2026 (two months early): done, so no longer a bet")
check((br["nrc_fuel_facility"]["early"], br["nrc_fuel_facility"]["late"]) == (1, 1), "fuel facilities: GLE two months early, Project IKE late")
check(fj["centrus-new-capacity"]["playable"] is False, "Centrus 2029 has no dated checkpoint inside reach: not playable")
check("early" in fj["kronos-final-se"]["base_rate"], "each candidate carries its base-rate line")
cat = L.dated(45, today)
check({c["date"] for c in cat} >= {"2026-12-20", "2026-12-31"} and all(c["kind"] == "license" for c in cat), "catalyst calendar gets the next 45 days")

# 3) the tracker: baseline, a moved target, a target turned actual, a CNSC renewal, a FAST-41 change, an unreadable page
K = [m for m in ms if m["id"] == "kronos-final-se"][0]["watch"]["url"]
P = [m for m in ms if m["id"] == "porthope-decision"][0]["watch"]["url"]
F = [m for m in ms if m["id"] == "lajaramesa-rod"][0]["watch"]["url"]
kron = ("<table><tr><td>Review Schedule Established/Schedule Letter Issued to Applicant</td><td>6/16/2026 &ndash; A</td></tr>"
        "<tr><td>Draft Safety Evaluation &mdash; Safety Evaluation sections drafted, and information gaps identified</td><td>February 2027 &ndash; T</td></tr>"
        "<tr><td>Final Safety Evaluation &mdash; Final Safety Evaluation updated and issued.</td><td>September 2027 &ndash; T</td></tr>"
        "<tr><td>Draft Environmental Assessment (EA)</td><td>February 2027 &ndash; T</td></tr><tr><td>Final EA</td><td>May 2027 &ndash; T</td></tr></table>")
cnsc = "<table><tr><td>Licence issued:</td><td>March 1, 2017</td></tr><tr><td>Licence expires:</td><td>February 28, 2027</td></tr></table>"
fast = "<table><tr><td>Issuance of Lead Agency Record of Decision (Agency Action)</td><td>11-17-2027</td><td>11-17-2028</td><td>---</td><td>No</td></tr></table>"
pages = {K: kron, P: cnsc, F: fast}
def fetch(url):
    if url in pages:
        return pages[url].encode()
    raise OSError("HTTP Error 403: Forbidden")
ch = L.track(today, fetch)
big = [c for c in ch if L.is_big(c)]
check(not big, f"day 1 (baseline): the pages agree with the calendar, nothing to alert {[(c['type'], c.get('milestone')) for c in big]}")
pages[K] = kron.replace("September 2027 &ndash; T", "December 2027 &ndash; T").replace(
    "February 2027 &ndash; T</td></tr><tr><td>Final Safety", "January 2027 &ndash; A</td></tr><tr><td>Final Safety", 1)
pages[P] = cnsc.replace("March 1, 2017", "January 20, 2027").replace("February 28, 2027", "February 28, 2047")
pages[F] = fast + "<table><tr><td>Issuance of Lead Agency Record of Decision (Agency Action)</td><td>11-17-2027</td><td>03-15-2029</td><td>---</td><td>No</td></tr></table>"
d2 = dt.date(2026, 12, 2)
ch2 = L.track(d2, fetch)
kinds = {(c["type"], c.get("milestone")) for c in ch2 if L.is_big(c)}
print(sorted(kinds))
check(("moved", "kronos-final-se") in kinds, "KRONOS final SE moved September -> December 2027: a date move")
check(("done", "kronos-draft-se") in kinds, "KRONOS draft SE turned actual: done")
check(("done", "porthope-decision") in kinds and sum(1 for c in ch2 if c.get("milestone") == "porthope-decision") == 1, "Port Hope licence renewed: one 'done' (not two)")
check(("moved", "lajaramesa-rod") in kinds, "FAST-41 change log: La Jara Mesa decision moved to 2029")
mv = next(c for c in ch2 if c.get("milestone") == "kronos-final-se")
check(mv["days"] == 92 and "LATER" in L.change_text(mv) and "NNE" in L.change_text(mv), "the move says how far and which stock: " + L.change_text(mv)[:120])
check(L.get("kronos-final-se")["date"] == "2027-12-31" and L.get("kronos-final-se")["base_date"] == "2027-09-30", "the live overlay now wins over the base file")
check(L.get("porthope-decision")["status"] == "done" and L.get("kronos-draft-se")["status"] == "done", "done milestones are marked done")
log = L.recent_log(30, d2)
check(len([e for e in log if e["type"] in ("moved", "done")]) >= 4 and all(e.get("url") for e in log if e["type"] in ("moved", "done")), "every change is logged with its official page")
ch3 = []
for d in (dt.date(2026, 12, 3), dt.date(2026, 12, 4)):
    ch3.append(L.track(d, fetch))
un = [[c["url"] for c in x if c["type"] == "unreadable"] for x in ch3]
check(un[0] and not un[1] and len(set(un[0])) == len(un[0]), f"a page unreadable for 3 days is reported once ({len(un[0])} pages on day 3, {len(un[1])} on day 4)")
ch3 = ch3[0]
check(not any("403" in c.get("row", "") and "Bearer" in c.get("row", "") for c in ch3), "errors carry no secrets")

# 3b) a CNSC decision made before the tracker's first read still counts (licence issued after the Nov 5 hearing)
L.LIVE, L.WATCH = os.path.join(d0, "live2.json"), os.path.join(d0, "watch2.json")
pages2 = {P: cnsc.replace("March 1, 2017", "November 27, 2026").replace("February 28, 2027", "February 28, 2047")}
ch4 = L.track(today, lambda u: pages2[u].encode() if u in pages2 else (_ for _ in ()).throw(OSError("403")))
check(any(c["type"] == "done" and c["milestone"] == "porthope-decision" and c["after"] == "2026-11-27" for c in ch4), "first read: licence issued Nov 27 after the Nov 5 hearing -> done")
check(L.auto_checked(L.get("kronos-final-se")) and not L.auto_checked(L.get("rook1-shaft-sinking")), "only milestones the bot sees on an official page can be Jackpot claims")

# 4) news: slip and early words about a tracked project
nm = L.news_moves("NRC delays review of NANO Nuclear's KRONOS application after new questions")
check(nm and nm[0]["direction"] == "later" and nm[0]["project"].startswith("KRONOS") and "NNE" in nm[0]["tickers"], f"news slip words map to the project {nm[:1]}")
nm = L.news_moves("Constellation says Crane restart is ahead of schedule")
check(nm and nm[0]["direction"] == "earlier" and "CEG" in nm[0]["tickers"], "news early words map to Crane / CEG")
check(L.is_license_news("Holtec says Palisades restart delayed again") and not L.is_license_news("Cameco beats earnings estimates"), "licensing news filter")
check("Calendar:" in L.calendar_line("NRC holds Belews Creek early site permit meeting"), "a headline gets its calendar line: " + L.calendar_line("NRC holds Belews Creek early site permit meeting")[:140])

# 4b) news: 'licence issued' headlines mark the milestone and its checkpoints done (two different headlines, or one official)
L.CLAIMS = os.path.join(d0, "claims.json")
L.LIVE = os.path.join(d0, "live3.json")
d5 = dt.date(2026, 12, 5)
ts5 = dt.datetime(2026, 12, 4, 21, 0, tzinfo=dt.timezone.utc).timestamp()
neg = ["NRC accepts NANO Nuclear's KRONOS construction permit application for review",
       "NRC to issue KRONOS construction permit next year, NANO Nuclear says",
       "NRC sets schedule for Belews Creek early site permit",
       "NRC issues draft environmental assessment for KRONOS construction permit",
       "Kentucky group challenges KRONOS construction permit",
       "NRC delays KRONOS construction permit"]
check(all(L.news_done(t, t, "https://example.com/a", d5) == [] for t in neg), "application, schedule, draft, will, challenge and delay headlines are not 'done'")
c1 = L.news_done("NRC issues construction permit for NANO Nuclear's KRONOS reactor - Reuters", "", "https://news.google.com/x1", d5, ts5)
c1b = L.news_done("NRC issues construction permit for NANO Nuclear's KRONOS reactor - Yahoo Finance", "", "https://news.google.com/x2", d5, ts5)
check(c1 == [] and c1b == [] and L.get("kronos-cp")["status"] != "done", "one headline (and the same wire story on another site) is only a claim")
c2 = L.news_done("NANO Nuclear wins NRC construction permit for KRONOS micro-reactor", "", "https://www.ans.org/news/x", d5, ts5)
ids = {c["milestone"] for c in c2}
check(ids == {"kronos-cp", "kronos-draft-se", "kronos-draft-ea", "kronos-final-ea", "kronos-final-se"},
      f"a second, different headline: the permit and the four reviews that lead to it are done {sorted(ids)}")
check(all(c["after"] == "2026-12-04" and c["by"] == "news" for c in c2) and L.get("kronos-cp")["status"] == "done" and L.get("kronos-final-se")["done_on"] == "2026-12-04",
      "dated the day of the first headline (Dec 4 evening in New York)")
txt = L.change_text(next(c for c in c2 if c["milestone"] == "kronos-cp"))
check("DONE" in txt and "2 different headlines" in txt and "no official page" in txt and "NNE" in txt, "the post says it came from the news: " + txt[:150])
check(L.news_done("NANO Nuclear gets NRC construction permit for KRONOS", "", "https://x.com/y", d5) == [], "once done, more headlines change nothing")
check(any(e.get("by") == "news" and e.get("milestone") == "kronos-cp" for e in L.recent_log(30, d5)), "logged, marked as from the news")
o = L.news_done("NRC approves Crane Clean Energy Center restart", "", "https://www.nrc.gov/reading-rm/news/x", d5)
check({c["milestone"] for c in o} == {"crane-nrc-decision", "crane-fema-exercise"} and L.get("crane-restart")["status"] != "done",
      "one headline from nrc.gov is enough; the approval marks the decision and the exercise before it, not the restart itself")
check(L.news_done("Holtec's Palisades gets NRC approval to restart", "", "https://www.nrc.gov/x", d5) == [] and L.get("palisades-restart")["status"] != "done",
      "an approval is not 'back in operation'")
r = L.news_done("Regulators approve licences for Kronos and Belews Creek", "", "https://www.nrc.gov/x", d5)
check(all(c["milestone"].startswith("belews") for c in r) and L.get("belews-creek-esp")["status"] == "done", "a headline naming two projects counts for each one it names")
r = L.news_done("NRC licenses first new plant in years", "A roundup: Belews Creek, Duane Arnold and Port Hope all moved", "https://www.nrc.gov/x", d5)
check(r == [], "a headline naming no project, over a summary naming several, is no claim")
L.LIVE = os.path.join(d0, "live2.json")

# 5) run.licensing_tick: big changes post and buzz, the rest posts quietly; once a day after 17:30
import run, feed, market
posts, buzz = [], []
feed.post = lambda who, text, tickers=(), kind="note", title=None, art=None: posts.append((who, text, kind, tuple(tickers)))
run.notify = lambda title, body, tags="", priority="default", who=None: buzz.append((title, priority))
L.track = lambda today=None, fetch=None: [dict(mv, baseline=False), {"type": "new_row", "milestone": None, "project": "GLE", "row": "Meeting notice", "after": "2026-12-10", "url": K, "tickers": ["CCJ"]}]
st = {"flags": {}, "book": {"lots": {"NNE": {"trade": {"qty": 1.0}}}}}
run.licensing_tick(st, dt.datetime(2026, 12, 2, 17, 0, tzinfo=run.radar.NY) if hasattr(run, "radar") else dt.datetime(2026, 12, 2, 17, 0))
check(not posts, "not before 17:30")
run.licensing_tick(st, dt.datetime(2026, 12, 2, 17, 35))
check(any(p[2] == "alert" and "DATE MOVED" in p[1] for p in posts) and any(p[2] == "news" for p in posts), "the move is an alert; the meeting notice posts quietly")
check(buzz and buzz[0][1] == "default", "phone alert at normal priority, also on a held stock (Dec 5: high is for what Faudel must act on)")
n = len(posts)
run.licensing_tick(st, dt.datetime(2026, 12, 2, 18, 35))
check(len(posts) == n, "once a day")
print("ALL PASS" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
