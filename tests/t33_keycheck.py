"""New keys (Dec 1): each tested on a real request after a start (names only in state, never values), failures alert;
the SEC gets the contact email and no other site does; the leak guard covers short credentials as whole words and
YouTube-style key= URLs; the sweep re-runs when the set of keys changes."""
import os, sys, json, time, datetime as dt
sys.path.insert(0, os.getcwd())
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")
VALS = {"SEC_CONTACT_EMAIL": "faudel.test@example.com", "YOUTUBE_API_KEY": "AIzaFAKEyoutubeKEY0123456789abcdefghij",
        "COURTLISTENER_TOKEN": "0123456789abcdef0123456789abcdef01234567", "ERCOT_USERNAME": "faudel.test@example.com",
        "ERCOT_PASSWORD": "Pw!short", "ERCOT_SUBSCRIPTION_KEY": "abcdef0123456789abcdef0123456789", "EIA_API_KEY": "eiaFAKEkey0123456789abcd"}
os.environ.update(VALS)
import contact, keycheck as K, secrets_guard as G
G._C["items"] = None
# ---------------------------------------------------------------- the email goes to the SEC only
sec_ua = contact.ua(url="https://data.sec.gov/submissions/CIK0001009001.json")
assert VALS["SEC_CONTACT_EMAIL"] in sec_ua and VALS["SEC_CONTACT_EMAIL"] in contact.ua()
for u in ("https://apewisdom.io/x", "https://api.finra.org/data", "https://lda.senate.gov/api/v1/filings/", "https://notsec.gov.evil.com/"):
    assert contact.ua(url=u) == "SwingDesk personal research", u
assert VALS["SEC_CONTACT_EMAIL"] in contact.ua(url="https://efts.sec.gov/LATEST/search-index?q=x") and contact.real()
# ---------------------------------------------------------------- real-request tests (faked network)
ANSWERS = {}
def fake_get(url, headers, data=None, timeout=25):
    for k, v in ANSWERS.items():
        if k in url:
            return v(url, headers, data) if callable(v) else v
    raise AssertionError(url)
K._get = fake_get
def sec_ok(url, h, d):
    assert VALS["SEC_CONTACT_EMAIL"] in h["User-Agent"]
    return 200, json.dumps({"filings": {"recent": {"form": ["6-K"] * 40}}})
ANSWERS.update({
    "data.sec.gov": sec_ok,
    "googleapis.com/youtube": lambda u, h, d: (403, json.dumps({"error": {"code": 403, "errors": [{"reason": "accessNotConfigured"}],
                                                                           "message": "YouTube Data API v3 has not been used in project 12345"}})),
    "courtlistener.com": lambda u, h, d: (401, '{"detail":"Invalid token."}') if h["Authorization"] != "Token " + VALS["COURTLISTENER_TOKEN"] else (200, '{"count": 17, "results": []}'),
    "b2clogin.com": lambda u, h, d: (400, json.dumps({"error": "invalid_grant", "error_description": "AADB2C90225: The username or password provided in the request are invalid.\r\nCorrelation ID: x"})),
})
st = {"flags": {}, "online_at": 1000.0, "eia_key": {"fails": 0, "ok_at": "2026-12-01 01:00"}, "keyed_health": {"EIA prices": {"ok": True, "items": 48}}}
posts, alerts = [], []
now = dt.datetime(2026, 12, 1, 6, 50, tzinfo=ET)
res = K.tick(st, now, posts.append, lambda k, t, b: alerts.append((k, t, b)))
assert res["SEC_CONTACT_EMAIL"]["ok"] and res["SEC_CONTACT_EMAIL"]["items"] == 40 and res["SEC_CONTACT_EMAIL"]["email_in_sec_requests"] and not res["SEC_CONTACT_EMAIL"]["email_to_other_sites"]
assert not res["YOUTUBE_API_KEY"]["ok"] and "isn't turned on" in res["YOUTUBE_API_KEY"]["why"] and res["YOUTUBE_API_KEY"]["status"] == 403
assert res["COURTLISTENER_TOKEN"]["ok"] and res["COURTLISTENER_TOKEN"]["items"] == 17
assert not res["ERCOT_USERNAME"]["ok"] and "refused the username or password" in res["ERCOT_USERNAME"]["why"] and "AADB2C90225" in res["ERCOT_USERNAME"]["why"]
assert res["ERCOT_SUBSCRIPTION_KEY"]["why"].startswith("not tried") and res["EIA_API_KEY"]["ok"]
# names only: no value anywhere in what's stored, posted or alerted
blob = json.dumps(st) + json.dumps(posts) + json.dumps(alerts)
for n, v in VALS.items():
    assert v not in blob, f"{n} leaked"
assert posts and "SEC contact email works (in the SEC's requests only)" in posts[0] and "YouTube FAILED" in posts[0] and "CourtListener works (17 dockets found)" in posts[0]
assert {a[1] for a in alerts} == {"Key test failed: YOUTUBE_API_KEY", "Key test failed: ERCOT_USERNAME"}, alerts  # the data key wasn't tried (login failed first): the login's alert covers it
# once per start; a failed test retries after an hour; a new start tests again
assert K.tick(st, now) is None
st["key_tests"]["t"] -= 3700
ANSWERS["googleapis.com/youtube"] = lambda u, h, d: (200, '{"items":[{"id":"x"}]}')
def login_ok(u, h, d):
    assert b"grant_type=password" in d
    return 200, json.dumps({"id_token": "eyJ.fake.jwt"})
ANSWERS["b2clogin.com"] = login_ok
def ercot_ok(u, h, d):
    assert h["Ocp-Apim-Subscription-Key"] == VALS["ERCOT_SUBSCRIPTION_KEY"] and h["Authorization"] == "Bearer eyJ.fake.jwt"
    return 200, json.dumps({"data": [[1, 2]] * 24})
ANSWERS["api.ercot.com"] = ercot_ok
res = K.tick(st, now)
assert all(r["ok"] for r in res.values()), {n: r["why"] for n, r in res.items() if not r["ok"]}
assert res["ERCOT_SUBSCRIPTION_KEY"]["items"] == 24 and st["key_tests"]["retries"] == 1
assert K.tick(st, now) is None, "all fine: no retry"
st["online_at"] = 2000.0
assert K.tick(st, now) is not None, "a new start tests again"
st["flags"]["keytest_now"] = True
assert K.tick(st, now) is not None and "keytest_now" not in st["flags"]
# a test that raises doesn't stop the others; missing keys are skipped
ANSWERS["courtlistener.com"] = lambda u, h, d: (_ for _ in ()).throw(RuntimeError("boom " + VALS["COURTLISTENER_TOKEN"]))
del os.environ["YOUTUBE_API_KEY"]
G._C["items"] = None
res = K.run_all(st)
assert "YOUTUBE_API_KEY" not in res and not res["COURTLISTENER_TOKEN"]["ok"] and VALS["COURTLISTENER_TOKEN"] not in json.dumps(res)
os.environ["YOUTUBE_API_KEY"] = VALS["YOUTUBE_API_KEY"]
# ---------------------------------------------------------------- the leak guard: coverage, short credentials, key= URLs
G._C["items"] = None
os.environ["ERCOT_PASSWORD"] = "Pw!sh7"      # 6 characters: hidden as a whole word only
os.environ["SHORT_SERVICE_TOKEN"] = "abc"       # under 5: can't be hidden
cov = G.coverage()
assert "ERCOT_PASSWORD" in cov["covered"] and cov["whole_word_only"] == ["ERCOT_PASSWORD"] and "SHORT_SERVICE_TOKEN" in cov["not_hideable"], cov
for n in ("SEC_CONTACT_EMAIL", "YOUTUBE_API_KEY", "COURTLISTENER_TOKEN", "ERCOT_USERNAME", "ERCOT_SUBSCRIPTION_KEY"):
    assert n in cov["covered"], n
t = G.scrub("login Pw!sh7 failed; Pw!sh7x stays; xPw!sh7 stays; email faudel.test%40example.com; url ?part=id&key=AIzaOTHER123456789")
assert t == "login <hidden> failed; Pw!sh7x stays; xPw!sh7 stays; email <hidden>; url ?part=id&key=<hidden>", t
assert G.find("the password is Pw!sh7.") == ["ERCOT_PASSWORD"] and G.find("Pw!sh7x") == []
assert G.find(b"ua: SwingDesk personal research faudel.test@example.com") == ["ERCOT_USERNAME"] or set(G.find(b"faudel.test@example.com")) <= {"ERCOT_USERNAME", "SEC_CONTACT_EMAIL"}
# ---------------------------------------------------------------- the sweep re-runs when the set of keys changes
import run, feed
swept, fposts, nots = [], [], []
G.sweep = lambda root: (swept.append(1), {"checked": 900, "fixed": [], "code": [], "binary": []})[1]
feed.post = lambda who, txt, tk, kind=None: fposts.append(txt)
run.notify_once = lambda st, key, title, body: nots.append((key, title, body))
stx = {"flags": {"secrets_sweep_v1": "2026-11-30 19:54"},
       "secrets_guard": {"sweep": {"at": "2026-11-30 19:54", "checked": 894, "settings_checked": 6, "fixed": [], "code": [], "binary": []}}}
run.secrets_sweep(stx)
assert len(swept) == 1 and stx["secrets_guard"]["sweep"]["names"] == cov["covered"] and "Leak check" in fposts[0], fposts
assert any("A key is too short" in n[1] and "SHORT_SERVICE_TOKEN" in n[2] for n in nots), nots
assert all(v not in json.dumps(stx) + json.dumps(fposts) + json.dumps(nots) for v in VALS.values())
run.secrets_sweep(stx)
assert len(swept) == 1, "same keys: no second sweep"
os.environ["NEW_SERVICE_TOKEN"] = "zzzzzzzzzzzz9999"; G._C["items"] = None
run.secrets_sweep(stx)
assert len(swept) == 2 and stx["secrets_guard"]["sweep"]["new"] == ["NEW_SERVICE_TOKEN"] and "NEW_SERVICE_TOKEN" in fposts[-1]
print("t33 keycheck + guard + contact: all passed")

# ---------------------------------------------------------------- ERCOT answers with no rows: the reason says what came back
ANSWERS["b2clogin.com"] = login_ok
def ercot_empty(u, h, d):
    if "operatingDayFrom" in u:
        return 200, json.dumps({"_meta": {"totalRecords": 0, "pageSize": 50, "totalPages": 0, "currentPage": 1}, "report": {}, "fields": [], "data": []})
    return 200, json.dumps({"_meta": {"totalRecords": 1000}, "fields": [{"name": "operatingDay"}, {"name": "hourEnding"}], "data": [["2026-11-30", "24:00"]]})
ANSWERS["api.ercot.com"] = ercot_empty
os.environ["ERCOT_PASSWORD"] = VALS["ERCOT_PASSWORD"]
r = K.ercot()["ERCOT_SUBSCRIPTION_KEY"]
assert not r["ok"] and "no rows for" in r["why"] and r["diag"]["meta"]["totalRecords"] == 0 and r["diag"]["unfiltered"]["rows"] == 1, r
assert r["diag"]["unfiltered"]["first"] == ["2026-11-30", "24:00"]
print("t33 ERCOT diagnostics: passed")

# ---------------------------------------------------------------- the bot's hourly ERCOT call falls back to the newest rows
import keyed, tempfile
keyed.GRID = os.path.join(tempfile.mkdtemp(), "grid.json")
def fake_ercot(path, params=None):
    if "act_sys_load" in path:
        if params and "operatingDayFrom" in params:
            return {"_meta": {"totalRecords": 0}, "fields": [], "data": []}
        return {"_meta": {"totalRecords": 900}, "fields": [{"name": "operatingDay"}], "data": [["2026-11-30", 1], ["2026-11-29", 2]]}
    return {"data": [["oc"]]}
keyed._ercot = fake_ercot
st5 = {}
out = keyed.ercot(st5)
h = st5["keyed_health"]["ERCOT"]
assert out["actual_load_rows"] == 2 and out["latest"] == ["2026-11-30", 1] and "newest rows" in out["query"] and h["ok"], (out, h)
assert '"totalRecords": 0' in out["query"]
print("t33 keyed.ercot fallback: passed")
