"""Puts when the playbook and the team expect a drop (putbook.py): signal needs both, four variants opened at the
quoted ask, closed at the bid on the exit day, the real-trade check counts the worse price, stats per variant, URA."""
import os, sys, json, tempfile, datetime as dt
from zoneinfo import ZoneInfo
sys.path.insert(0, os.getcwd())
import putbook as P, trialbox
ET = ZoneInfo("America/New_York")
d0 = tempfile.mkdtemp()
P.PATH = os.path.join(d0, "putbook.json")
trialbox.LEDGER = os.path.join(d0, "ledger.json"); json.dump({"strategies": {}}, open(trialbox.LEDGER, "w"))
today = dt.date(2026, 12, 1)
now = dt.datetime(2026, 12, 1, 15, 42, tzinfo=ET)
ts = dt.datetime(2026, 12, 1, 11, 0, tzinfo=ET).timestamp()
cards = {"offering": {"stocks": {"CCJ": {"n": 40, "thin": False, "moves": {"r5": {"n": 40, "median": -3.1, "up_share": 0.3}}},
                                 "UEC": {"n": 8, "thin": True, "moves": {"r5": {"n": 8, "median": -5.0, "up_share": 0.2}}}}},
         "contract_win": {"stocks": {"CCJ": {"n": 50, "thin": False, "moves": {"r5": {"n": 50, "median": 1.0, "up_share": 0.6}}}}}}
import playbook
playbook.classify = lambda title, et=None: ["offering"] if "offering" in title.lower() else (["contract_win"] if "contract" in title.lower() else [])
P._cards = lambda: cards
st = {"flags": {}, "news_feed": [
    {"ticker": "CCJ", "title": "Cameco prices $500M offering", "ts": ts, "materiality": 8, "event_type": "offering_dilution"},
    {"ticker": "UEC", "title": "UEC announces offering", "ts": ts, "materiality": 8},
    {"ticker": "CEG", "title": "CEG wins contract", "ts": ts, "materiality": 8},
    {"ticker": "NXE", "title": "NXE offering", "ts": ts, "materiality": 3}],
    "team_pools": {"2026-12-01": {"ideas": {
        "CCJ": {"up": [{"role": "pm"}], "down": [{"role": "risk"}, {"role": "macro"}, {"role": "whale"}]},
        "UEC": {"up": [], "down": [{"role": "risk"}, {"role": "macro"}]},
        "CEG": {"up": [], "down": [{"role": "risk"}, {"role": "macro"}]},
        "NXE": {"up": [], "down": [{"role": "risk"}, {"role": "macro"}]}}}}}
# playbook alone, team alone, thin card, small news: no signal; CCJ: both
assert P.playbook_drop(st, "CCJ", today) == [("offering", 40, -3.1, 0.3)]
assert P.playbook_drop(st, "UEC", today) == [] and P.playbook_drop(st, "CEG", today) == [] and P.playbook_drop(st, "NXE", today) == []
sigs = P.signals(st, today)
assert [s["ticker"] for s in sigs] == ["CCJ", "URA"], sigs  # 4 core names with team down calls, CCJ has the card -> URA too
# market data fakes
calls = []
def fake_alpaca(url):
    calls.append(url)
    if "stocks/snapshots" in url:
        return {"CCJ": {"latestTrade": {"p": 100.0}}, "URA": {"latestTrade": {"p": 40.0}}}
    if "/v2/options/contracts" in url:
        und = "CCJ" if "CCJ" in url else "URA"
        px = 100 if und == "CCJ" else 40
        return {"option_contracts": [{"symbol": f"{und}261218P{k:08d}", "strike_price": str(k / 1000), "expiration_date": "2026-12-18"}
                                     for k in range(int(px * 0.85) * 1000, int(px * 1.05) * 1000 + 1, 1000)]
                + [{"symbol": f"{und}270115P{px * 1000:08d}", "strike_price": str(px), "expiration_date": "2027-01-15"}]}
    if "options/snapshots" in url:
        syms = url.split("symbols=")[1].split("&")[0].replace("%2C", ",").split(",")
        return {"snapshots": {s: {"latestQuote": {"bp": 2.0, "ap": 2.2, "t": "x"}, "impliedVolatility": 0.6} for s in syms}}
    if "options/bars" in url:
        return {"bars": {url.split("symbols=")[1].split("&")[0]: [{"vw": 2.4, "v": 5, "c": 2.4}]}}
    raise AssertionError(url)
P._alpaca = fake_alpaca
posts = []
out = P.tick(st, today, now, lambda txt, tk: posts.append((txt, tk)))
assert out == {"signals": 2, "opened": 8, "closed": 0}, out
d = P.load()
ccj = {p["variant"]: p for p in d["open"] if p["ticker"] == "CCJ"}
assert ccj["atm_5d"]["strike"] == 100 and ccj["otm5_5d"]["strike"] == 95 and ccj["atm_5d"]["expiry"] == "2026-12-18", ccj
assert ccj["atm_5d"]["exit_on"] == "2026-12-08" and ccj["atm_10d"]["exit_on"] == "2026-12-15", (ccj["atm_5d"]["exit_on"], ccj["atm_10d"]["exit_on"])
assert ccj["atm_5d"]["ask"] == 2.2 and posts and "Paper puts on CCJ" in posts[0][0] and "offering" in posts[0][0]
assert json.load(open(trialbox.LEDGER))["strategies"]["puts_on_expected_drops"]["trials"] == 4
# once a day
assert P.tick(st, today, now) is None
# the evening check: real trades at 2.4 > ask 2.2 -> entry counted at 2.4
P.tick(st, today, dt.datetime(2026, 12, 1, 16, 40, tzinfo=ET))
d = P.load()
e = [p for p in d["open"] if p["id"].endswith("CCJ-atm_5d")][0]
assert e["entry_real"]["vwap"] == 2.4 and e["entry_counted"] == 2.4, e
# Dec 8: the 5-day puts close at the bid (2.0); next signal day, CCJ already held -> skipped
st["flags"] = {k: v for k, v in st["flags"].items() if not k.startswith("putbook:")}
day8 = dt.date(2026, 12, 8); st["team_pools"] = {"2026-12-08": st["team_pools"]["2026-12-01"]}
for f in st["news_feed"]:
    f["ts"] = dt.datetime(2026, 12, 8, 11, 0, tzinfo=ET).timestamp()
out = P.tick(st, day8, dt.datetime(2026, 12, 8, 15, 45, tzinfo=ET), lambda txt, tk: posts.append((txt, tk)))
d = P.load()
closed = {p["id"]: p for p in d["closed"]}
c = closed["2026-12-01-CCJ-atm_5d"]
assert c["exit_bid"] == 2.0 and abs(c["ret"] - (2.0 / 2.2 - 1)) < 1e-4, c
assert out["closed"] == 4 and out["opened"] == 0, out  # CCJ and URA still hold their 10-day puts
assert any("already holding" in str(s.get("skipped")) for s in d["signals"])
# the exit's real trades (2.4) are better than the bid (2.0): the bid counts; entry counted 2.4 -> ret_counted = 2.0/2.4-1
P.tick(st, day8, dt.datetime(2026, 12, 8, 16, 45, tzinfo=ET))
d = P.load()
c = [p for p in d["closed"] if p["id"] == "2026-12-01-CCJ-atm_5d"][0]
assert c["exit_counted"] == 2.0 and abs(c["ret_counted"] - (2.0 / 2.4 - 1)) < 1e-4, c
s = P.stats(d)
assert s["atm_5d"]["trades"] == 2 and s["atm_5d"]["verdict"].startswith("too few") and s["atm_5d"]["bar"] == 2.0, s
# weekends and holidays do nothing
assert P.tick(st, dt.date(2026, 12, 5), dt.datetime(2026, 12, 5, 15, 45, tzinfo=ET)) is None
print("t30 putbook: all passed")
