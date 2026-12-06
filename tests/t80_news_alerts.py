"""News alerts: one push per topic, none for a story the desk already has (run.event_watch + pushpolicy.news_verdict;
Faudel, Dec 5 2026: "Don't push news the desk already has, group same-topic news into one push").

What went out that week, replayed here with the real headlines:
  - Nov 30 to Dec 5: the GLE Paducah licence (issued Nov 30) was pushed again on Dec 1, Dec 3 and, at 5:44 AM, Dec 5;
  - Dec 3-4: one ERock/Vistra supply story, three pushes;
  - Dec 5, 8:25-9:20 AM: three "Power deal news" pushes about Vistra deals signed in Sep 2025 and Jan 2026 (the Sep 2025
    Amazon deal was missing from deals.DEALS), one of them a market round-up that named no deal at all.
New things must still go out: a deal partner or a size nobody has named, a lawsuit after a licence, a supply cut."""
import os, sys, json, tempfile, types, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import pushpolicy as P, licenses as L, deals

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


d0 = tempfile.mkdtemp()
L.LIVE = os.path.join(d0, "live.json")
L.CLAIMS = os.path.join(d0, "claims.json")
L.LOG = os.path.join(d0, "log.json")
json.dump({"gle-paducah-licence": {"status": "done", "done_on": "2026-11-30"}, "gle-paducah-staff-review": {"status": "done", "done_on": "2026-11-30"},
           "long-mott-cp": {"status": "done", "done_on": "2026-11-09"}}, open(L.LIVE, "w"))

# ---- the desk's own lists
vst = [d for d in deals.DEALS if d["seller"] == "VST"]
check(any(d["date"] == "2025-09-29" and "Amazon" in d["buyer"] and d["size_mw"] == 1200 and d["day0_pct"] == -4.5 for d in vst)
      and any(d["date"] == "2026-01-09" and d["buyer"] == "Meta" for d in vst), "the deal list has Vistra's Amazon deal (Sep 29 2025) next to its Meta deal")
import statistics
d0s = [d["day0_pct"] for d in deals.DEALS]
check(len(d0s) == 8 and f"{statistics.mean(d0s):+.1f}%" in deals.HISTORY and f"{statistics.median(d0s):+.1f}%" in deals.HISTORY
      and "8 deals only" in deals.HISTORY and f"{sum(1 for x in d0s if x > 0)} of the 8 rose" in deals.HISTORY,
      "the history line is the average, median and count of the list as it stands")
check([d["date"] for d in deals.DEALS] == sorted(d["date"] for d in deals.DEALS) and all(isinstance(d["day0_pct"], (int, float)) for d in deals.DEALS),
      "deals stay in date order, each with its day's move")
roundup = "Texas’ Data Center Boom Faces a Roadblock—But These 2 Power Stocks Have Options"
rsum = "Vistra and NRG have signed contracts to supply data center customers in Texas."
check(deals.is_deal_news(f"{roundup} {rsum}") == "deal" and deals.is_deal_news(f"{roundup} {rsum}", roundup) is None,
      "a round-up whose headline names no seller and no deal is not deal news")
check(deals.is_deal_news("Vistra Signs Nuclear Power Deals With AWS and Meta", "Vistra Signs Nuclear Power Deals With AWS and Meta") == "deal"
      and deals.is_deal_news("ERock Announces 486 MW Agreement to Supply Onsite Power for West Texas AI Data Center Campus A JV of Vistra.",
                             "ERock Announces 486 MW Agreement to Supply Onsite Power for West Texas AI Data Center Campus") == "deal",
      "a headline naming the seller, or a deal, still is")
today = dt.date(2026, 12, 5)
rep = lambda t, s="": L.already_done(t, f"{t} {s}", today)
check(all(rep(t) and rep(t)["id"] == "gle-paducah-licence" for t in (
    "NRC issues license for GLE’s laser enrichment facility in Kentucky - ExchangeMonitor",
    "Silex Systems (ASX:SLX): What Does the Paducah Licence Milestone Mean for the Laser Enrichment Developer? - Kalkine Media",
    "Silex–Cameco uranium plant secures US operating licence - Mining.com.au",
    "NRC issues licence for world's first commercial laser enrichment plant")), "headlines about the GLE licence repeat a milestone done since Nov 30")
check((rep("NRC issues construction permit for Dow/X-energy Long Mott project") or {}).get("id") == "long-mott-cp",
      "Long Mott's construction permit (done Nov 9) is recognised by its name")
check(not rep("Paducah laser enrichment licence faces lawsuit from Kentucky group") and not rep("GLE applies to expand Paducah laser enrichment plant")
      and not rep("NRC issues operating license for Long Mott reactors") and not rep("NRC approves Crane restart at Three Mile Island")
      and not rep("NRC issues early site permit for Belews Creek") and not rep("Duke seeks second 20-year license extension for Brunswick"),
      "a lawsuit, a new application, a new kind of licence or a decision still open is not a repeat")
check(L.already_done("NRC issues license for GLE’s laser enrichment facility in Kentucky", "", dt.date(2026, 12, 1)) is None,
      "on the day after the licence it is still news (two days before it counts as on file)")
check(all(m.get("news_keys") for m in L.milestones() if m.get("status") == "done"), "every decided milestone can be found by name in a headline")
check(P.sizes("ERock Announces 486 MW Agreement") == {486} == P.sizes("486MW bridge-to-grid project") and P.sizes("a 1.2 GW campus") == {1200},
      "megawatts are read the same however they are written")
check(P.deal_pairs("Vistra Signs Nuclear Power Deals With AWS and Meta - Wisevoter") == [("VST", "amazon"), ("VST", "meta")]
      and P.deal_pairs("Constellation metals unit laws") == [], "seller-buyer pairs are read from the headline (AWS is Amazon; 'metals' isn't Meta)")

# ---- the week, replayed through run.event_watch
import run, feed
posts, pushes = [], []
feed.post = lambda who, text, tickers=(), kind="note", title=None, art=None: posts.append((kind, str(text)))
run.notify = lambda title, body, **k: pushes.append((title, body, k))
run.plant.snapshot = lambda st: {}
run.DESK.clear()
run.T[:] = ["CCJ", "NXE", "DNN", "UEC", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
st = {"flags": {}, "event_watch": [], "book": {"lots": {}}}
GLE = "The NRC has licensed Global Laser Enrichment's Paducah Laser Enrichment Facility in Kentucky."
JV = "The campus is a joint venture of Vistra, Diamondback Energy and Helix Digital."


def feed_in(when, title, summary="", ts=None):
    now = dt.datetime.fromisoformat(when)
    n = len(pushes)
    run.event_watch(st, [{"title": title, "summary": summary, "link": "https://example.com/x", "ts": ts}], now.date(), now=now)
    e = next((x for x in reversed(st["event_watch"]) if x["title"] == title), None)
    return len(pushes) > n, e


p, e = feed_in("2026-11-30 16:00", "NRC issues license for Paducah Laser Enrichment Facility - WPSD Local 6", GLE)
check(p and pushes[-1][0] == "NRC LICENSING NEWS" and "priority" not in pushes[-1][2] and e["at"] == "16:00" and e["topic"].startswith("license:GLE Paducah"),
      "Nov 30: the licence is news, pushed once, at normal priority")
p2, _ = feed_in("2026-11-30 18:00", "RELEASE: NRC Issues License for First U.S. Uranium Enrichment Facility in Nearly 15 Years - The Breakthrough Institute", GLE)
p3, _ = feed_in("2026-12-01 08:00", "NRC issues licence for world's first commercial laser enrichment plant")
p4, _ = feed_in("2026-12-01 09:00", "NRC licenses Global Laser Enrichment to build Paducah laser enrichment plant - energynews.pro")
check(not (p2 or p3 or p4), "the same licence from three more outlets that evening and the next morning: no more pushes")
n_posts = len(posts)
p5, e5 = feed_in("2026-12-03 07:00", "Silex Systems (ASX:SLX): What Does the Paducah Licence Milestone Mean for the Laser Enrichment Developer? - Kalkine Media")
p6, e6 = feed_in("2026-12-05 05:44", "NRC issues license for GLE’s laser enrichment facility in Kentucky - ExchangeMonitor")
check(not p5 and not p6 and e6["push"] is False and "marked done since 2026-11-30" in e6["why"], f"Dec 3 and Dec 5 5:44 AM: no push, the calendar has it ({e6.get('why')})")
said = [t for k, t in posts[n_posts:] if k == "news"]
check(len(said) == 2 and said[1].startswith("No phone alert for this one, the desk already has it: NRC issues license for GLE") and "Why: our licensing calendar" in said[1],
      "and the page says so, with the reason")

p, e = feed_in("2026-12-03 09:10", "ERock Announces 486 MW Agreement to Supply Onsite Power for West Texas AI Data Center Campus", JV)
check(p and pushes[-1][0] == "POWER DEAL NEWS" and e["topic"] == "deal:VST" and deals.HISTORY in [t for k, t in posts if k == "alert"][-1],
      "Dec 3: the ERock/Vistra supply story is pushed once, with the deal history on the page")
p2, e2 = feed_in("2026-12-03 11:40", "ERock Signs Deal With JV of Vistra, Diamondback, Helix Digital to Deliver Power to AI Data Center in Texas - www.marketscreener.com", JV)
p3, e3 = feed_in("2026-12-04 10:05", "ERock to supply natural gas generators for 486MW bridge-to-grid project planned at Texas data center", JV)
check(not p2 and not p3 and "more on a topic" in e2["why"] and "the same 486 MW" in e3["why"], f"the second and third headline on it: no push ({e3.get('why')[:60]})")

n_push, n_posts = len(pushes), len(posts)
a, ea = feed_in("2026-12-05 08:25", "Vistra locks in long-term power deals with hyperscalers as regulators circle - Crypto Briefing")
b, eb = feed_in("2026-12-05 08:50", roundup, rsum)
c, ec = feed_in("2026-12-05 09:20", "Vistra Signs Nuclear Power Deals With AWS and Meta - Wisevoter")
check(not (a or b or c) and len(pushes) == n_push, "Dec 5, 8:25 to 9:20 AM: the three 'Power deal news' pushes don't go out")
check(eb is None, "the round-up isn't logged as deal news at all")
check(ec["push"] is False and "VST with Amazon (AWS) (2025-09-29)" in ec["why"] and "VST with Meta (2026-01-09)" in ec["why"],
      f"'Vistra signs deals with AWS and Meta': both deals are on our list ({ec.get('why')})")
check(any(k == "news" and "Vistra Signs Nuclear Power Deals With AWS and Meta" in t and "on our deal list already" in t for k, t in posts[n_posts:]),
      "the page shows it with the reason")
check(sum(1 for x in st["event_watch"] if x["date"] == "2026-12-05" and x.get("push") is not False) == 0, "no news push at all on the morning of Dec 5")

# ---- new things still go out
p, e = feed_in("2026-12-05 10:00", "Vistra signs 20-year nuclear power deal with Microsoft for Beaver Valley")
check(p and "push" not in e, "a deal with a partner nobody has named goes out, also minutes after other Vistra headlines")
p, e = feed_in("2026-12-05 10:10", "Microsoft and Vistra agree Beaver Valley nuclear power deal - Reuters")
check(not p, "the same new deal from a second outlet doesn't")
p, e = feed_in("2026-12-05 10:20", "Vistra signs deal to supply 800 MW to an unnamed data center customer in Ohio")
check(p, "an unnamed buyer with a size nobody has named goes out too (Sep 29 2025 was announced that way)")
p, e = feed_in("2026-12-05 10:30", "Paducah laser enrichment licence faces lawsuit from Kentucky group", GLE)
check(p, "a lawsuit over the licence is a new kind of news about the project: it goes out")
p, e = feed_in("2026-12-05 10:40", "Kentucky group sues over Paducah laser enrichment licence", GLE)
check(not p, "the lawsuit from a second outlet doesn't")
p, e = feed_in("2026-12-05 10:50", "Talen signs 20-year agreement to supply 1,500 MW to Oracle data centers")
check(p and sum(1 for x in st["event_watch"] if x["date"] == "2026-12-05" and x.get("push") is not False) == 4, "four pushes on Dec 5, each one something new")
p, e = feed_in("2026-12-05 11:00", "Kazatomprom cuts 2027 uranium production guidance by 10%")
check(not p and e["push"] is False and e["code"] == "cap" and e["why"] == "today's four news alerts are used up" and posts[-1][0] == "news",
      "a fifth alert in a day stays on the page (four pushes a day at most)")
p, e = feed_in("2026-12-06 09:00", "Kazatomprom lowers 2027 uranium output target as sulphuric acid runs short")
check(p and pushes[-1][0].startswith("SUPPLY SHOCK? Kazatomprom"), "the next morning the same cut is pushed: a capped alert never reached him, so it isn't 'known'")
p, e = feed_in("2026-12-06 09:30", "Uranium jumps after Kazatomprom reduces mine production plan")
check(not p and "more on a topic" in e["why"], "a second headline on the same producer's cut is not")
p, e = feed_in("2026-12-06 10:00", "Cameco suspends production at Cigar Lake mine after flooding")
check(p, "another producer's cut is its own topic")
old_ts = dt.datetime(2026, 12, 1, 12, 0).timestamp()
p, e = feed_in("2026-12-06 10:30", "Orano halts uranium production at Somair mine in Niger", ts=old_ts)
check(not p and "published 5 days ago" in e["why"], "an article published five days ago is not news")

# ---- one batch, one push
st2 = {"flags": {}, "event_watch": [], "book": {"lots": {}}}
pushes.clear(); posts.clear()
now = dt.datetime(2026, 12, 8, 10, 0)
batch = [{"title": "Talen signs 20-year agreement to supply 1,500 MW to Oracle data centers", "summary": "", "ts": None},
         {"title": "Oracle picks Talen's Susquehanna for 1,500 MW data center power deal - Bloomberg", "summary": "", "ts": None},
         {"title": "Talen shares jump on Oracle power contract", "summary": "Talen signed a data center supply agreement.", "ts": None}]
run.event_watch(st2, batch, now.date(), now=now)
check(len(pushes) == 1 and "(+2 more on this)" in pushes[0][1] and pushes[0][1].startswith("Talen signs 20-year agreement"),
      f"three headlines on one deal in one batch: one push that says two more came with it ({pushes[0][1][:80] if pushes else None})")
alert = [t for k, t in posts if k == "alert"]
check(len(alert) == 1 and "Also on this: Oracle picks Talen" in alert[0], "and the page post lists them")

# ---- the Plant Engineer's check against our own lists
st3 = {"flags": {}, "event_watch": [], "book": {"lots": {}}}
pushes.clear(); posts.clear()
asked = []


def ask(role, tier, prompt, ctx, **k):
    asked.append((prompt, ctx))
    return {"say": "Nothing new: this is the Clinton deal with Meta of June 3 2025, already on the list.", "on_file": True}


run.DESK["d"] = types.SimpleNamespace(available=True, ask=ask)
run.event_watch(st3, [{"title": "Constellation's nuclear contract draws praise from Illinois lawmakers", "summary": "The data center agreement keeps Clinton open.", "ts": None}],
                now.date(), now=now)
check(asked and "on_file" in asked[0][0] and "never on file" in asked[0][0] and asked[0][1]["power_deals_and_fuel_policy"]["deals"],
      "the engineer gets our deal list and is asked whether the headline adds anything to it")
check(not pushes and st3["event_watch"][-1]["push"] is False and any(k == "news" and "Plant Engineer: Nothing new" in t for k, t in posts),
      "when it adds nothing, the page gets the engineer's line and the phone gets nothing")
pushes.clear()
run.event_watch(st3, [{"title": "Cameco halts production at McArthur River mine after flooding", "summary": "", "ts": None}], now.date(), now=now)
check(len(pushes) == 1, "a supply cut is never held back on the engineer's say-so (we keep no list to check it against)")
run.DESK.clear()

src = open("run.py").read()
body = src[src.index("def event_watch("):src.index("# ======================================================================= news (agents: veto + exits)")]
check('priority="high"' not in body and "pushpolicy.news_verdict" in body, "news alerts never ask for high priority")
page = open(os.path.join("web", "app.html")).read()
check("(S.event_watch||[]).filter(e=>e.push!==false)" in page, "the page's alert card lists what was pushed, not what was held back")

print("t80 OK" if ok else "t80 FAILED")
sys.exit(0 if ok else 1)
