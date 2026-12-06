"""An announced earnings date counts only when the headline is about that company (earnings_dates.names_company, Dec 5 2026).

Dec 4: the results preview "UEC Gears Up to Report Q1 Earnings: What's in Store for the Stock?" sat in Centrus's news feed
(news items carry their peers' tickers) and was saved as Centrus's announced date, Dec 10. Centrus had announced nothing.
The event calendar listed "LEU earnings (date announced by the company)", the team told Faudel "Centrus earnings Dec 10"
and saved a reminder for it, and from Dec 7 the no-entry-before-earnings and no-trade-through-earnings rules would have
followed the phantom date. UEC does report on Dec 10."""
import os, sys, json, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import earnings_dates as E, events

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


PREVIEW = "UEC Gears Up to Report Q1 Earnings: What's in Store for the Stock?"
check(not E.names_company("LEU", PREVIEW) and E.names_company("UEC", PREVIEW), "a preview of UEC's results is about UEC, not Centrus")
real = {"NXE": "NexGen Energy Scheduled to Report Third Quarter 2026 Earnings", "UUUU": "Energy Fuels Announces Q3-2026 Earnings Conference Call",
        "LEU": "Centrus Energy Announces Third Quarter 2026 Earnings Conference Call", "BWXT": "BWX Technologies Schedules Third Quarter 2026 Earnings Release",
        "VST": "Vistra to Report Third Quarter 2026 Financial and Operating Results on Nov. 6, 2026",
        "TLN": "Talen Energy to Report Third Quarter 2026 Financial Results on November 3, 2026",
        "NNE": "NANO Nuclear Energy Announces Q4 Fiscal 2026 Business Update Webcast",
        "UEC": "Uranium Energy will release Q1 results before markets open Dec. 10. Its call starts at 11 a.m. EST. - Stock Titan",
        "CCJ": "Cameco to report fourth quarter results on February 12", "CEG": "Constellation to Host Fourth Quarter Earnings Call Feb. 20"}
check(all(E.names_company(t, h) for t, h in real.items()), "each company's own announcement names it")
check(E.names_company("LEU", "Why Centrus (NYSE: LEU) shares are moving") and not E.names_company("CEG", "CEGX to report results on Dec 10")
      and not E.names_company("LEU", "") and not E.names_company("LEU", None), "the ticker counts as a whole word only; no headline is no")

d0 = tempfile.mkdtemp()
E.OUT = os.path.join(d0, "earnings_dates.json")
json.dump({"announced": {"LEU": [{"date": "2026-11-05", "seen": "2026-10-22T22:02", "headline": real["LEU"]},
                                 {"date": "2026-12-10", "seen": "2026-12-04T12:49", "headline": PREVIEW}],
                         "UEC": [{"date": "2026-12-10", "seen": "2026-12-03T12:00", "headline": real["UEC"]}]},
           "past": {"LEU": ["2026-02-10", "2026-05-06", "2026-08-05", "2026-11-05"], "UEC": ["2025-12-10", "2026-03-11", "2026-06-10", "2026-09-24"]}},
          open(E.OUT, "w"))
today = dt.date(2026, 12, 5)
doc = E._load()
check([r["date"] for r in doc["announced"]["LEU"]] == ["2026-11-05"] and len(doc["announced"]["UEC"]) == 1,
      "the date saved from the other company's headline is dropped when the file is read")
leu, uec = E.next_date("LEU", today), E.next_date("UEC", today)
check(leu and leu["how"] == "estimate" and leu["date"] >= "2027-02-01", f"Centrus's next date is its own estimate again, in February ({leu})")
check(uec == {"date": "2026-12-10", "how": "announced", "detail": real["UEC"]}, "UEC's announced Dec 10 stays")
ROUNDUP = "Cameco, Centrus peers: Uranium Energy to report results on December 10"
check(not any(E.names_company(t, ROUNDUP) for t in ("LEU", "CCJ", "UEC")), "a round-up naming several of our companies is nobody's announcement")
check(E.add_news("LEU", [{"headline": PREVIEW, "summary": "Uranium Energy reports on Dec 10.", "created_at": "2026-12-04T12:49:00Z"},
                         {"headline": ROUNDUP, "summary": "", "created_at": "2026-12-04T13:00:00Z"}]) == 0
      and E.next_date("LEU", today)["how"] == "estimate", "neither the preview nor the round-up is saved under Centrus again")
check(E.add_news("LEU", [{"headline": "Centrus Energy to report fourth quarter results on February 9, 2027", "summary": "", "created_at": "2026-12-20T13:00:00Z"}]) == 1
      and E.next_date("LEU", dt.date(2026, 12, 21))["how"] == "announced", "Centrus's own announcement still is")
check(E.add_news("UEC", [{"headline": PREVIEW, "summary": "Uranium Energy reports on Dec. 10.", "created_at": "2026-12-04T12:49:00Z"}]) == 0
      and E.next_date("UEC", today)["date"] == "2026-12-10", "under UEC the preview changes nothing (the date is already there)")

# the calendar file built before the fix still lists the phantom event until the next evening build: it is dropped when read
events.OUT = os.path.join(d0, "events.json")
json.dump({"built": "2026-12-04", "health": {}, "events": [
    {"id": "e1", "kind": "earnings", "title": "LEU earnings (date announced by the company)", "when": "2026-12-10", "source": PREVIEW, "tickers": ["LEU"]},
    {"id": "e2", "kind": "earnings", "title": "UEC earnings (date announced by the company)", "when": "2026-12-10", "source": real["UEC"][:120], "tickers": ["UEC"]},
    {"id": "e3", "kind": "cpi", "title": "CPI (BLS)", "when": "2026-12-10T08:30", "source": "https://www.bls.gov/schedule/", "time_known": True, "important": True}]},
          open(events.OUT, "w"))
cal = events.read_calendar()
check([e["id"] for e in cal["events"]] == ["e2", "e3"], "the calendar the team reads no longer lists 'LEU earnings Dec 10'")
events.CARDS = os.path.join(d0, "cards.json")
view = events.calendar_view(today, 10)
check(not any("LEU earnings" in e["event"] for e in view["events"]) and view["next_by_kind"]["earnings"]["event"].startswith("UEC earnings"),
      "and the team's prompts get UEC's date only")
src = open("events.py").read()
check(src.count("json.load(open(OUT))") == 0 and "events.read_calendar()" in open("run.py").read(),
      "every reader of the saved calendar goes through the check")

print("t82 OK" if ok else "t82 FAILED")
sys.exit(0 if ok else 1)
