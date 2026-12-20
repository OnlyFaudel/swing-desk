"""FINRA short interest keeps every settlement and asks once for FINRA's five-year window (Improver, Dec 19 2026).

The bot kept the last 30 settlements and asked for 400 days, so the short-interest test (round 166) had 13 months and
could never reach the history FINRA's API holds (five rolling years for listed stocks; the archive before that is OTC
only). With a fake FINRA: the first update asks for ~5 years and records it; later updates ask for 400 days; nothing
older is dropped after 60 settlements. Fails on the old code (30 kept, no 5-year ask)."""
import datetime as dt, os, sys, tempfile

import shortint as S

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


S.OUT = os.path.join(tempfile.mkdtemp(), "short_interest.json")
asked = []
today = dt.date.today()
dates = sorted({str(today - dt.timedelta(days=15 * k)) for k in range(1, 121)})  # 120 settlements, five years


def fake(body):
    rng = body["dateRangeFilters"][0]
    asked.append((dt.date.fromisoformat(rng["endDate"]) - dt.date.fromisoformat(rng["startDate"])).days)
    return [{"symbolCode": "CCJ", "settlementDate": d, "currentShortPositionQuantity": 1000 + i}
            for i, d in enumerate(dates) if rng["startDate"] <= d <= rng["endDate"]]


S._post = fake
r = S.update(force=True, names=["CCJ"])
h = S.history("CCJ")
check(asked and asked[0] >= 1800, f"the first update asks for FINRA's five-year window ({asked[0] if asked else None} days)")
check(len(h) >= 115 and h[0]["date"] == min(d for d in dates if d >= str(today - dt.timedelta(days=asked[0]))),
      f"every settlement is kept, not the last 30 ({len(h)})")
check((S._load().get("backfilled") or {}).get("rows", 0) >= 115, "the backfill is recorded with its rows and first date")
S.update(force=True, names=["CCJ"])
check(len(asked) == 2 and asked[1] < 500, f"later updates ask for the usual 400 days ({asked[-1]})")
check(len(S.history("CCJ")) == len(h), "a later update drops nothing older")
check(S.latest("CCJ")["date"] == dates[-1], "the latest settlement is still the newest")
print("t98 OK" if ok else "t98 FAILED")
sys.exit(0 if ok else 1)
