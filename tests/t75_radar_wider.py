"""The wake test's decision for the Radar Scout (Improver, Dec 5 2026): same bar, wider net.

Nov 10-Dec 4 (18 sessions) its trigger never fired: it only watched our 10 stocks, and its bar (6% or 2.5x the stock's usual
gap to the S&P) is above the misses review's (2x the usual move). So nobody looked up ASPI's +19%, +20% and +52% days or
NNE's -14%, and the review wrote "the Radar keeps looking" about UUUU's -7.4% (Dec 4) when the Radar had never looked.
Now: the 4:20 PM sweep also covers config radar "also" (our stocks first, searches still learned for the lineup only), and
a surprise the review finds with no radar spot is handed to the radar, which looks it up once at its next sweep."""
import os, sys, json, types, contextlib, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import numpy as np
import pandas as pd
import radar, misses, agentclock

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


# no posts, no vault, no scoring: only the sweep's own choices are under test
said = []
radar.feed = types.SimpleNamespace(thread=lambda *a, **k: contextlib.nullcontext(), say=lambda *a, **k: said.append(a),
                                   post=lambda *a, **k: None)
sys.modules["vault"] = types.SimpleNamespace(save=lambda *a, **k: None)
radar.score = lambda st, data, today: None
radar.darwin = lambda st, today, a=21, b=60: []
radar.weigh = lambda *a, **k: {}
radar.explained = lambda st, s: None
looked = []


def investigate(st, desk, spot, watching):
    looked.append("+".join(spot.get("tickers") or [spot["ticker"]]))
    return {"found": True, "cause": "a supply deal", "source": "company release", "tickers": spot.get("tickers") or [spot["ticker"]],
            "keywords": ["enrichment contract", "isotope supply"], "searches": ["ASP Isotopes supply agreement HALEU"]}


radar.investigate = investigate
desk = types.SimpleNamespace(available=True)
days = pd.bdate_range(end="2026-12-04", periods=80)
today = days[-1].date()
rng = np.random.default_rng(3)


def frame(last=None):
    r = rng.normal(0, 0.004, len(days))
    if last is not None:
        r[-1] = last
    c = 50 * np.cumprod(1 + r)
    return pd.DataFrame({"Open": c, "High": c, "Low": c, "Close": c, "Volume": 1e6}, index=days)


def state():
    return {"news_radar": {"backfilled": "2026-11-29", "spots": [], "topics": {}, "calls": [], "record": {}, "inbox": []}, "news_feed": []}


LINEUP = ["CCJ", "UUUU"]
ALSO = ["OKLO", "SMR", "NNE", "LTBR", "ASPI"]
cfg = {"move_pct": 6.0, "_cap_today": 3, "also": ALSO}

# 1. a related name's big day with no headline is looked up; without "also" (the old sweep) nobody looks
data = {"SPY": frame(0.0), "CCJ": frame(0.001), "UUUU": frame(0.002), "ASPI": frame(0.20), "NNE": frame(0.001)}
st = state()
lines, _ = radar.daily(st, desk, data, today, LINEUP, {k: v for k, v in cfg.items() if k != "also"})
check(looked == [] and not st["news_radar"]["spots"], "the old sweep (our stocks only): ASPI +20% is looked up by nobody")
st = state()
lines, _ = radar.daily(st, desk, data, today, LINEUP, cfg)
sp = st["news_radar"]["spots"]
check(looked == ["ASPI"] and len(lines) == 1 and "ASPI" in lines[0], "the wider sweep looks ASPI's +20% day up")
check(len(sp) == 1 and sp[0]["ticker"] == "ASPI" and sp[0]["status"] == "found", "and logs the spot with its cause")
check(not st["news_radar"]["topics"], "no search is learned for a stock outside the lineup")
del looked[:]
radar.daily(st, desk, data, today, LINEUP, cfg)
check(looked == [], "the same day is not looked up twice")

# 2. our own stocks come first when the day's look-ups run out
data2 = {"SPY": frame(0.0), "CCJ": frame(0.07), "UUUU": frame(0.001), "ASPI": frame(0.52), "NNE": frame(-0.14)}
st = state()
del looked[:]
radar.daily(st, desk, data2, today, LINEUP, {**cfg, "_cap_today": 1})
status = {x["ticker"]: x["status"] for x in st["news_radar"]["spots"]}
check(looked == ["CCJ"], f"one look-up left: it goes to our own stock, not the bigger move outside the lineup ({looked})")
check(status.get("ASPI") == "not investigated" and status.get("NNE") == "not investigated", "the others are logged as not looked up")

# 3. a surprise the misses review hands over is looked up once at the next sweep
st = state()
check(radar.hand_over(st, "UUUU", today, -7.4, -5.9) is True and st["news_radar"]["spots"][-1]["status"] == radar.HANDED,
      "hand_over puts the surprise in the blind-spot log, waiting")
check(radar.hand_over(st, "UUUU", today, -7.4, -5.9) is False and len(st["news_radar"]["spots"]) == 1, "the same stock and day is not added twice")
quiet = {"SPY": frame(0.0), "CCJ": frame(0.001), "UUUU": frame(0.001)}
del looked[:]
nxt = (days[-1] + pd.offsets.BDay(1)).date()
lines, _ = radar.daily(st, desk, quiet, nxt, LINEUP, cfg)
check(looked == ["UUUU"] and lines and lines[0].endswith("(from the misses review)"), "the next sweep looks it up and says where it came from")
del looked[:]
radar.daily(st, desk, quiet, nxt, LINEUP, cfg)
check(looked == [], "once, not every evening")
st = state()
radar.hand_over(st, "UUUU", today, -7.4, -5.9)
del looked[:]
radar.daily(st, desk, quiet, nxt, LINEUP, {**cfg, "_cap_today": 0})
check(looked == [] and st["news_radar"]["spots"][0]["status"] == radar.HANDED, "no look-ups left that day: it waits for the next sweep")

# 4. the misses review hands over, and never says the Radar is looking when it isn't
r = misses.route("surprise", {"ticker": "UUUU", "radar": None, "handed": True})
check(r[0] == "radar" and "handed to the Radar Scout" in r[1], f"a handed-over surprise goes to the radar: {r}")
r = misses.route("surprise", {"ticker": "UUUU", "radar": radar.HANDED})
check(r[0] == "radar", "the same on a second review the same day (the waiting spot is not read as a found cause)")
r = misses.route("surprise", {"ticker": "UUUU", "radar": "a supply deal"})
check(r[0] == "test", "a cause the Radar found still goes to the source check")
r = misses.route("surprise", {"ticker": "UUUU", "radar": "not investigated (budget)"})
check(r[0] == "nothing" and "wasn't looked up" in r[1], "look-ups used up: it says so")
src = open(os.path.join(os.path.dirname(os.path.abspath(misses.__file__)), "misses.py")).read()
check("keeps looking" not in src, "misses.py no longer says 'the Radar keeps looking'")

cl = pd.DataFrame({t: 50 * np.cumprod(1 + np.r_[rng.normal(0, 0.008, len(days) - 1), x]) for t, x in
                   (("UUUU", -0.074), ("CCJ", 0.002), ("SPY", -0.015))}, index=days)
st = {"active": ["UUUU", "CCJ"], "book": {"lots": {}, "trades": []}, "setup_log": [], "calls": [], "feed": [],
      "news_radar": {"spots": []}, "page_check": {"day": str(today), "problems": []}}
rev = misses.review(st, {"tickers": ["UUUU", "CCJ"], "panic_rebound": {"related_universe": []}}, today,
                    dt.datetime(2026, 12, 4, 16, 31), cl, {}, None, {})
su = [m for m in rev["surprises"] if m["ticker"] == "UUUU"]
spots = st["news_radar"]["spots"]
check(len(su) == 1 and su[0]["route"][0] == "radar", f"the review routes UUUU's -7.4% (no spot) to the radar: {[m.get('route') for m in su]}")
check(len(spots) == 1 and spots[0]["ticker"] == "UUUU" and spots[0]["status"] == radar.HANDED and abs(spots[0]["vs_spy_pct"] + 5.9) < 0.2,
      f"and the spot is waiting in the radar's log, measured against the S&P: {spots}")

# 5. the settings and the agent card say it
conf = json.load(open(os.path.join(os.path.dirname(os.path.abspath(misses.__file__)), "config.json")))
check(conf["radar"].get("also") == ALSO, "config radar 'also' lists OKLO, SMR, NNE, LTBR and ASPI")
check(conf["radar"]["move_pct"] == 6 and not (conf["radar"].get("web_sweep") or {}).get("enabled"), "the bar and the paid web sweep are unchanged")
check(all(t in radar.NAMES for t in ALSO), "the radar knows each company's name")
w = str(agentclock.AGENTS["radar"]["wakes"])
check("ASPI" in w and "misses review" in w and agentclock.AGENTS["radar"].get("trigger_only") is True, "the agent table says what wakes the Radar Scout")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
