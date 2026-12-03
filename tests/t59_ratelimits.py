"""Paced to published free limits (Faudel, Dec 2 2026): CourtListener 5 a minute, 50 an hour, 125 a day; the same for every
service with a published limit. Over a budget the request isn't sent (Cooling); a 'slow down' backs off by itself (and
honours Retry-After); a slow-down is never a failed-key alert; only a daily limit we keep hitting (3 of 5 days) alerts."""
import os, sys, json, time, tempfile, urllib.error
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import ratekeeper as R
import keycheck as K
import keyed

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


R.PATH = os.path.join(tempfile.mkdtemp(), "rk.json")
R.S.clear(); R._loaded["t"] = 1
sent = []
R._get = lambda url, headers, data, timeout: (sent.append(url), b'{"count": 3, "results": []}')[1]
CL = "https://www.courtlistener.com/api/rest/v4/search/?q=x"
for i in range(5):
    R.fetch(CL)
try:
    R.fetch(CL); check(False, "a 6th request in a minute should wait")
except R.Cooling as e:
    check("5 a minute" in str(e) and len(sent) == 5, f"5 a minute, then the request isn't sent ({e})")
h = R.S["www.courtlistener.com"]
h["q"] = [time.time() - 120] * 50  # 50 in the last hour, none in the last minute
check(R.room(CL) == "50 an hour", "50 an hour")
h["q"] = []
h["qd"][R._utc_day(time.time())] = 125
try:
    R.fetch(CL); check(False, "the 126th request of the day should wait")
except R.Cooling as e:
    check("daily limit" in str(e) and R._utc_day(time.time()) in h.get("full_days", []), "125 a day, and the full day is noted")
check(R.daily_limit_problems() == {}, "one full day is no alert")
now = time.time()
h["full_days"] = [R._utc_day(now - 86400 * i) for i in (0, 1, 3)]
p = R.daily_limit_problems()
check("www.courtlistener.com" in p and p["www.courtlistener.com"]["days"] == 3, f"3 of the last 5 days: alert ({p})")
# a gap limit waits instead of refusing
slept = []
R.time.sleep, real_sleep = (lambda s: slept.append(s)), R.time.sleep
G = "https://api.gdeltproject.org/api/v2/doc/doc?query=x"
R.fetch(G); R.fetch(G)
R.time.sleep = real_sleep
check(len(slept) == 1 and 5 <= slept[0] <= 5.6, f"GDELT: one request every 5 seconds, waited ({slept})")
# a site that says slow down backs off, as long as it asks
R.report("https://api.ercot.com/x", 429, retry_after="1800")
check(R.S["api.ercot.com"]["until"] >= time.time() + 1700, "Retry-After is honoured")
check(not R.ok("https://api.ercot.com/x"), "and the site waits")
# the key test goes through the pacer: a used-up budget is 'not tried', never a failed key
os.environ["COURTLISTENER_TOKEN"] = "tok-test-123456"
h["qd"][R._utc_day(time.time())] = 125
r = K.courtlistener()
check(r["ok"] is False and r["kind"] == "limit" and "not tried" in r["why"], f"paced key test: {r['why']}")
check(K.kind_of("COURTLISTENER_TOKEN", r) == "limit", "counted as a limit, not a key problem")
r429 = K._res(False, "x", 429, None, "CourtListener says slow down")
check(K.kind_of("COURTLISTENER_TOKEN", r429) == "limit", "a 429 'slow down' is a limit")
st = {"flags": {"keytest_now": True}, "online_at": 1}
alerts = []
K.run_all = lambda st_: {"COURTLISTENER_TOKEN": dict(r429)}
K.tick(st, __import__("datetime").datetime.now(), post=None, alert=lambda k, t, b: alerts.append(t))
check(alerts == [], f"no 'Key test failed' alert for a slow-down ({alerts})")
check("slow down" in K._line("COURTLISTENER_TOKEN", dict(r429, kind="limit")), K._line("COURTLISTENER_TOKEN", dict(r429, kind="limit")))
# CourtListener's collector: 2 names a run, in turn
h["qd"] = {}
h["q"] = []
asked = []
real_fetch = R.fetch
R.fetch = lambda url, headers=None, data=None, timeout=15: (asked.append(url), b'{"results": []}')[1]
keyed._TOK.clear()
keyed.courtlistener(every_minutes=0)
first = list(asked)
asked.clear()
keyed.courtlistener(every_minutes=0)
check(len(first) == 2 and len(asked) == 2 and first != asked, "2 names a run, the next 2 the run after")
names = len(keyed.COURT_NAMES)
check(48 * keyed.COURT_PER_RUN <= 125, f"every 30 minutes: {48 * keyed.COURT_PER_RUN} a day, under 125")
R.fetch = lambda url, headers=None, data=None, timeout=15: (_ for _ in ()).throw(R.Cooling("www.courtlistener.com: 5 a minute"))
i_before = keyed._TOK["court_i"]
keyed.courtlistener(every_minutes=0)
check(keyed._TOK["court_i"] == i_before, "a paced run leaves the same names first in line")
R.fetch = real_fetch

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
