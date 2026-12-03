"""Earnings-date estimates that don't move with the calendar (Faudel, Dec 3 2026).

The old "overdue" rule put a company's results at today + 3 days whenever its last known release was over 100 days old,
so UUUU's date slid Dec 4, Dec 5, Dec 6 (a Sunday) and DNN's said Dec 6. Now: the company's announced date first; else 52
weeks after the same quarter last year or about a quarter after the last release (dates it announced earlier count as
releases); never a weekend; no estimate at all when our record is stale. 10-Q and 10-K filing days count as releases for
filers without an 8-K 2.02."""
import os, sys, json, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import earnings_dates as E

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


doc = {"past": {"UUUU": ["2016-03-08"], "DNN": ["2026-03-11", "2026-03-31"], "UEC": ["2026-03-10", "2026-06-09", "2026-09-29"],
                "CCJ": ["2025-11-05", "2026-02-13", "2026-05-05", "2026-07-31", "2026-10-30"], "SAT": ["2025-12-14", "2026-09-10"]},
       "announced": {"UUUU": [{"date": "2026-11-05", "headline": "Energy Fuels Announces Q3-2026 Earnings Conference"}],
                     "UEC": [{"date": "2026-12-10", "headline": "UEC will release fiscal Q1 2027 results before markets open on Dec 10"}]}}
days = [dt.date(2026, 12, 1) + dt.timedelta(days=i) for i in range(6)]
got = {t: [(E.next_date(t, d, doc) or {}).get("date") for d in days] for t in ("UUUU", "DNN", "UEC", "CCJ", "SAT")}
check(len(set(got["UUUU"])) == 1 and got["UUUU"][0] == "2027-02-04", f"UUUU's estimate stays put: {got['UUUU']}")
check(all(x is None for x in got["DNN"]), "DNN: our record is stale (last results Mar 31), so no made-up date")
check(set(got["UEC"]) == {"2026-12-10"} and E.next_date("UEC", days[0], doc)["how"] == "announced", "UEC: the announced Dec 10")
check(len(set(got["CCJ"])) == 1, f"CCJ: 52 weeks after last year's quarter, the same every day: {got['CCJ'][0]}")
for t, v in got.items():
    for x in v:
        if x:
            check(dt.date.fromisoformat(x).weekday() < 5, f"{t} {x} is a weekday")
check(got["SAT"][0] == "2026-12-14", f"a 52-week date on a Sunday moves to Monday: {got['SAT'][0]}")
check(all(E.next_date(t, d, doc) is None or E.next_date(t, d, doc)["date"] > str(d + dt.timedelta(days=3)) or
          E.next_date(t, d, doc)["how"] == "announced" for t in doc["past"] for d in days),
      "no estimate sits three days out (the old overdue rule)")

# 10-Q and 10-K filing days count as releases
import earnings
sub = {"filings": {"recent": {"form": ["10-Q", "8-K", "10-K", "4"], "filingDate": ["2026-11-06", "2026-11-05", "2026-02-25", "2026-11-20"],
                              "items": ["", "7.01", "", ""], "accessionNumber": ["a", "b", "c", "d"], "primaryDocument": ["x"] * 4}}}
earnings.cik = lambda t: "0000000001"
earnings._get = lambda url: sub
import tempfile
E.OUT = os.path.join(tempfile.mkdtemp(), "earnings_dates.json")
E._load = lambda: json.loads(json.dumps({"past": {}, "announced": {}, "checked_6k": []}))
saved = {}
E._save = lambda d: saved.update(d)
E.refresh_past(["OKLO"])
check(saved["past"]["OKLO"] == ["2026-02-25", "2026-11-06"], f"10-Q and 10-K days are releases: {saved['past'].get('OKLO')}")
print("ALL OK" if ok else "FAILED")
sys.exit(0 if ok else 1)
