"""The Galapagos lab's Alpaca keys (Dec 2 2026): paper only. Alpaca's paper endpoint must answer them, the live endpoint
must refuse them, and they can't be the main account's; anything else is refused and alerts Faudel. No value ever shows
up in the result."""
import os, sys, json
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import keycheck as K

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


for n in ("ALPACA_LAB_KEY", "ALPACA_LAB_SECRET", "ALPACA_KEY", "ALPACA_SECRET"):
    os.environ.pop(n, None)
check(K.alpaca_lab() is None, "no lab keys: no test")

answers = {}
seen = []


def fake_get(url, headers, data=None, timeout=25):
    seen.append((url, headers.get("APCA-API-KEY-ID")))
    return answers.get((url, headers.get("APCA-API-KEY-ID")), (401, '{"message":"unauthorized"}'))


K._get = fake_get
LAB_K, LAB_S, MAIN_K, MAIN_S = "PKLABKEY1234567890", "labsecretvalue1234567890", "PKMAINKEY123456789", "mainsecretvalue123456"
os.environ.update(ALPACA_LAB_KEY=LAB_K, ALPACA_LAB_SECRET=LAB_S, ALPACA_KEY=MAIN_K, ALPACA_SECRET=MAIN_S)

answers[(K.LAB_PAPER, LAB_K)] = (200, json.dumps({"id": "lab-1", "status": "ACTIVE", "equity": "100000"}))
answers[(K.LAB_PAPER, MAIN_K)] = (200, json.dumps({"id": "main-1", "status": "ACTIVE", "equity": "1063"}))
r = K.alpaca_lab()
check(r["ok"] and r["equity"] == 100000 and r["live_refused"], f"paper key, live refused, its own account: works ({r.get('why')})")
check(any(u == K.LAB_LIVE for u, _ in seen), "the live endpoint was asked (and refused it)")
blob = json.dumps(r)
check(LAB_K not in blob and LAB_S not in blob and MAIN_S not in blob, "no key value in the result")
st = {"key_tests": {"results": {"ALPACA_LAB_KEY": r}}}
check(K.lab_ok(st), "the islands' broker may use it")
check("100,000" in K._line("ALPACA_LAB_KEY", r), K._line("ALPACA_LAB_KEY", r))

answers[(K.LAB_LIVE, LAB_K)] = (200, json.dumps({"id": "live-9", "status": "ACTIVE"}))
r = K.alpaca_lab()
check(not r["ok"] and r.get("live") and K.kind_of("ALPACA_LAB_KEY", r) == "key", "a key the LIVE endpoint accepts is refused and alerts")
check(not K.lab_ok({"key_tests": {"results": {"ALPACA_LAB_KEY": r}}}), "the islands' broker won't use it")
del answers[(K.LAB_LIVE, LAB_K)]

os.environ["ALPACA_LAB_KEY"] = "AKLIVEKEY12345678"
r = K.alpaca_lab()
check(not r["ok"] and r.get("live"), "an AK... key (Alpaca's live keys) is refused without asking anyone")
os.environ["ALPACA_LAB_KEY"] = LAB_K

answers[(K.LAB_PAPER, MAIN_K)] = (200, json.dumps({"id": "lab-1", "status": "ACTIVE"}))
r = K.alpaca_lab()
check(not r["ok"] and "MAIN" in r["why"], "keys that open the main account are refused")
answers[(K.LAB_PAPER, MAIN_K)] = (200, json.dumps({"id": "main-1", "status": "ACTIVE"}))

os.environ["ALPACA_LAB_KEY"] = MAIN_K
r = K.alpaca_lab()
check(not r["ok"] and "main account's key" in r["why"], "the main key pasted as the lab key is refused")
os.environ["ALPACA_LAB_KEY"] = LAB_K

del answers[(K.LAB_PAPER, LAB_K)]
r = K.alpaca_lab()
check(not r["ok"] and r["status"] == 401 and K.kind_of("ALPACA_LAB_KEY", r) == "key", "a wrong secret: refused, alert")

os.environ.pop("ALPACA_LAB_SECRET")
r = K.alpaca_lab()
check(not r["ok"] and "both" in r["why"], "only one of the two set: say so")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
