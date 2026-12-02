"""Key tests (keycheck.py): a refused key or a hit limit alerts at once; a service that doesn't answer (network trouble or
its outage) is not a key failure: the feed says so, and only 12+ hours without an answer alert. EIA's alerts come from its
own hourly calls (keyed.eia_alert), not from here. (Dec 1: a flaky connection to EIA alerted 'Key test failed'.)"""
import os, sys, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import keycheck as K

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


R = lambda ok_, status=None, why="", **kw: {"ok": ok_, "asked": "x", "status": status, "why": why, **kw}
st = {"eia_key": {"kind": "network", "fails": 1}}
check(K.kind_of("COURTLISTENER_TOKEN", R(False, 0, "CourtListener answered 0: TimeoutError: "), st) == "network", "a timeout is network")
check(K.kind_of("COURTLISTENER_TOKEN", R(False, 401, "CourtListener refused the token"), st) == "key", "401 is the key")
check(K.kind_of("YOUTUBE_API_KEY", R(False, 403, "today's YouTube quota is used up", reason="quotaExceeded"), st) == "limit", "YouTube quota is a limit")
check(K.kind_of("YOUTUBE_API_KEY", R(False, 400, "Google says the key isn't valid", reason="keyInvalid"), st) == "key", "an invalid YouTube key is the key")
check(K.kind_of("TIINGO_API_KEY", R(False, 429, "limit", kind="limit"), st) == "limit" and
      K.kind_of("TIINGO_API_KEY", R(False, 401, "refused", kind="refused"), st) == "key", "Tiingo's own kinds")
check(K.kind_of("EIA_API_KEY", R(False, None, "URLError"), st) == "network" and
      K.kind_of("EIA_API_KEY", R(False, None, "x"), {"eia_key": {"kind": "key"}}) == "key", "EIA uses its own calls' kind")
check(K.kind_of("ERCOT_SUBSCRIPTION_KEY", R(False, 500, "ERCOT answered 500: oops"), st) == "network", "a 500 is their outage")
check(K.kind_of("SEC_CONTACT_EMAIL", R(True, 200), st) is None, "working: no kind")
check(K.kind_of("ERCOT_SUBSCRIPTION_KEY", R(False, None, "not tried: the login failed first"), st) == "skipped", "not tried: no alert of its own")

clock = {"t": 1_800_000_000.0}
K.time.time = lambda: clock["t"]
results = {"r": {}}
K.run_all = lambda st_: {k: dict(v) for k, v in results["r"].items()}
posts, alerts = [], []
st = {"online_at": 1.0, "flags": {}, "eia_key": {"kind": "network", "fails": 2}}
results["r"] = {"COURTLISTENER_TOKEN": R(False, 0, "CourtListener answered 0: TimeoutError: "),
                "EIA_API_KEY": R(False, None, "URLError: <urlopen error ...>"), "YOUTUBE_API_KEY": R(True, 200)}
K.tick(st, dt.datetime(2026, 12, 1, 20, 4), posts.append, lambda key, title, body: alerts.append((key, title, body)))
check(not alerts, "network trouble: no phone alert")
check("CourtListener didn't answer" in posts[-1] and "the key wasn't refused" in posts[-1] and "EIA didn't answer" in posts[-1], "the feed says it plainly: " + posts[-1][:120])
clock["t"] += 13 * 3600
K.tick(st, dt.datetime(2026, 12, 2, 9, 4), posts.append, lambda key, title, body: alerts.append((key, title, body)), force=True)
check([a[0] for a in alerts] == ["keytest_down:COURTLISTENER_TOKEN"] and "nothing to swap" in alerts[0][2], f"13 hours without an answer: one alert, not about the key ({alerts})")
alerts.clear()
results["r"] = {"COURTLISTENER_TOKEN": R(True, 200, items=5), "YOUTUBE_API_KEY": R(False, 400, "Google says the key isn't valid", reason="keyInvalid")}
K.tick(st, dt.datetime(2026, 12, 2, 10, 4), posts.append, lambda key, title, body: alerts.append((key, title, body)), force=True)
check(len(alerts) == 1 and alerts[0][1] == "Key test failed: YOUTUBE_API_KEY", "a refused key alerts at once")
check("COURTLISTENER_TOKEN" not in st["key_tests"]["down_since"], "an answer clears the outage clock")
print("t49 OK" if ok else "t49 FAILED")
sys.exit(0 if ok else 1)
