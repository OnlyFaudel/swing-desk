# t63: the Galápagos build (Dec 2): island books with real costs, the start gates (each opens only on its own test, once,
# with a note), the memory meter, the code islands' shadow step, the Kraken's labels/model/decisions, the AI islands in
# shadow, the lab broker's refusals, and a page view with percentages and trades only.
import json, math, os, sys, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import numpy as np
import pandas as pd
import islands

T = tempfile.mkdtemp()
islands.DIR = os.path.join(T, "gp")
CFG = json.load(open("config.json"))
ok = lambda c, m: (_ for _ in ()).throw(AssertionError(m)) if not c else None

# ---- 1) books: costs, settlement, value by returns, records
b = islands.new_book(5000, "2026-12-01")
p = islands.buy(b, "CCJ", 1000, 50.0, "2026-12-01", 0.10, {"why": "test"})
ok(p and abs(p["qty"] - 1000 / 50.05) < 1e-6, "a buy pays half the spread above the price")
islands.revalue(b, {"CCJ": {"close": 51.0, "ret": None}}, "2026-12-01")
ok(abs(p["val"] - p["qty"] * 51.0) < 1e-3, "bought today: worth its shares at today's close")
islands.revalue(b, {"CCJ": {"close": 999.0, "ret": 0.02}}, "2026-12-02")
ok(abs(p["val"] - p["qty"] * 51.0 * 1.02) < 1e-3, "later days move by the adjusted return, never the raw price (split-safe)")
tr = islands.sell(b, "CCJ", p["val"] * 1.01, "2026-12-03", 0.10, CFG, "time")
ok(tr and tr["ret_pct"] < (1.02 * 1.01 * 51 / 50 - 1) * 100, "a sale pays half the spread plus the SEC fee and TAF")
ok(islands.free_cash(b, "2026-12-03") < b["cash"] and abs(islands.free_cash(b, "2026-12-04") - b["cash"]) < 1e-6,
   "sale proceeds settle the next session")
ok(islands.sell_fees(100, 50, CFG) > 0, "fees on sells")
r = islands.record({**b, "trades": [{"t": "X", "in": f"2026-01-{d:02d}", "out": f"2026-01-{d+1:02d}", "ret_pct": 1.0 + (d % 3) * .1}
                                    for d in range(1, 21)]}, 19)
ok(r["trades"] == 20 and r["t"] > 0 and r["bar"] == islands.bar(19) and r["view_1000"]["taken"] > 0, "records and the $1,000 view")
ok(islands.bar(100) == 3.03 and islands.bar(1000) == 3.72, "the luck bar")
ok(islands.crowding({"a": {"pos": {"CCJ": {}}}, "b": {"pos": {"CCJ": {}, "UEC": {}}}}, ["UEC"]) == {"CCJ": ["a", "b"], "UEC": ["b", "main book"]},
   "crowding: the same stock held twice is one bet")

# ---- 2) the memory meter
import memmeter
now = dt.datetime(2026, 12, 6, 12, 0)
hours = {(now - dt.timedelta(hours=h)).strftime("%Y-%m-%d %H"): {"lo": 400.0, "hi": 500.0, "swap": 0, "rss": 300, "n": 6} for h in range(90)}
islands.save("mem.json", {"hours": hours, "first": (now - dt.timedelta(hours=89)).strftime("%Y-%m-%d %H:%M"), "last": now.strftime("%Y-%m-%d %H:%M")})
room, why = memmeter.room({}, CFG)
ok(not room and "hasn't been measured" in why, f"no room before the islands' run is measured: {why}")
islands.save("runs.json", {"runs": [{"date": "2026-12-03", "mode": "shadow", "ok": True, "errors": [], "peak_mb": 130}]})
room, why = memmeter.room({}, CFG)
ok(room, f"room with 400 MB free and the run measured: {why}")
hours[now.strftime("%Y-%m-%d %H")]["lo"] = 120.0
islands.save("mem.json", {"hours": hours, "first": (now - dt.timedelta(hours=89)).strftime("%Y-%m-%d %H:%M"), "last": now.strftime("%Y-%m-%d %H:%M")})
room, why = memmeter.room({}, CFG)
ok(not room and "120 MB" in why, f"no room when the lowest free memory is too low: {why}")
# Dec 2 fix: the 10-minute samples miss the runner's few seconds, so the runner's own reading of the machine decides
hours[now.strftime("%Y-%m-%d %H")]["lo"] = 400.0
islands.save("mem.json", {"hours": hours, "first": (now - dt.timedelta(hours=89)).strftime("%Y-%m-%d %H:%M"), "last": now.strftime("%Y-%m-%d %H:%M")})
run1 = {"date": "2026-12-03", "mode": "shadow", "ok": True, "errors": []}
islands.save("runs.json", {"runs": [{**run1, "peak_mb": 130, "avail_min_mb": 190}]})
room, why = memmeter.room({}, CFG)
ok(not room and "190 MB while the islands' run" in why, f"lows of 400 MB all day don't hide a 190 MB dip during the run: {why}")
islands.save("runs.json", {"runs": [{**run1, "peak_mb": 247}]})
room, why = memmeter.room({}, CFG)
ok(not room and "adds up to 247 MB, leaving 153 MB" in why, f"an older run without its own reading: its whole peak on top of the low: {why}")
islands.save("runs.json", {"runs": [{**run1, "peak_mb": 130, "avail_min_mb": 300}]})
room, why = memmeter.room({}, CFG)
ok(room and "300 MB while" in why, f"room when the run's own low is fine: {why}")
# Dec 6 fix: one old run without its own reading (Dec 2: its "peak" was the bot's own size, 247 MB) kept the whole test on
# the fallback above ("211 MB less 247 MB leaves -36 MB"). Once a later run has measured the machine, the old one is left out.
mixed = [{**run1, "date": "2026-12-02", "peak_mb": 247.1}, {**run1, "peak_mb": 106.8, "avail_min_mb": 272.0},
         {**run1, "date": "2026-12-04", "peak_mb": 107.5, "avail_min_mb": 268.2}]
islands.save("runs.json", {"runs": mixed})
hours[now.strftime("%Y-%m-%d %H")]["lo"] = 210.9
islands.save("mem.json", {"hours": hours, "first": (now - dt.timedelta(hours=89)).strftime("%Y-%m-%d %H:%M"), "last": now.strftime("%Y-%m-%d %H:%M")})
room, why = memmeter.room({}, CFG)
ok(room and "211 MB over 3 days and 268 MB while" in why and "247" not in why and "peak 108 MB" in why, f"the old run's bad reading is left out: {why}")
m_ = memmeter.measure({}, CFG)
ok(m_["left"] == 210.9 and m_["need"] == 210.0 and m_["peak"] == 107.5 and m_["during"] == 268.2 and m_["low_at"] == now.strftime("%Y-%m-%d %H"), f"the test's own numbers: {m_}")
v_ = memmeter.view({}, CFG)
ok(v_["runner_peak_mb"] == 107.5 and v_["spare_mb"] == 210.9 and v_["need_mb"] == 210.0 and v_["room"], "the page gets the same numbers, and the run's real peak")
hours[now.strftime("%Y-%m-%d %H")]["lo"] = 209.0
islands.save("mem.json", {"hours": hours, "first": (now - dt.timedelta(hours=89)).strftime("%Y-%m-%d %H:%M"), "last": now.strftime("%Y-%m-%d %H:%M")})
room, why = memmeter.room({}, CFG)
ok(not room and "209 MB over 3 days" in why and "under the 210 MB" in why, f"one MB short is still short: {why}")
hours[now.strftime("%Y-%m-%d %H")]["lo"] = 400.0
ok(0 < memmeter.peak_self_mb() < 2000 and (memmeter.avail_mb() or 1) > 0, "the runner's own peak and the machine's free memory read")
import subprocess
big = bytearray(160 * 1048576)  # a parent this size (like the bot) must not show up in its child's own peak
for i in range(0, len(big), 4096):
    big[i] = 1
kid = subprocess.run([sys.executable, "-c", "import memmeter; print(memmeter.peak_self_mb())"], capture_output=True, text=True)
ok(kid.returncode == 0 and float(kid.stdout.strip()) < 120, f"a started process reads its own peak, not the bot's: {kid.stdout} {kid.stderr[-200:]}")
del big
islands.save("runs.json", {"runs": [{**run1, "peak_mb": 130}]})
hours[now.strftime("%Y-%m-%d %H")]["lo"] = 120.0

# ---- 3) the gates: in order, by their own tests, once, with a note
hours[now.strftime("%Y-%m-%d %H")]["lo"] = 400.0
islands.save("mem.json", {"hours": hours, "first": (now - dt.timedelta(hours=89)).strftime("%Y-%m-%d %H:%M"), "last": now.strftime("%Y-%m-%d %H:%M")})
notes, st = [], {"galapagos": {}}
islands.check_gates(st, now, CFG, notes.append)
ok(not islands.is_open(st, "phase2") and "1 of 2 shadow evenings" in st["galapagos"]["gates"]["phase2"]["waiting_on"], "phase 2 waits for 2 clean shadow evenings")
islands.save("runs.json", {"runs": [{"date": d, "mode": "shadow", "ok": True, "errors": [], "peak_mb": 130} for d in ("2026-12-03", "2026-12-04")]})
opened = islands.check_gates(st, now, CFG, notes.append)
ok(opened == ["phase2"] and islands.is_open(st, "phase2") and len(notes) == 1 and notes[0].startswith("Started: the code islands"),
   f"phase 2 starts itself with a note: {opened} {notes}")
ok(islands.load("gates.json")["gates"]["phase2"]["open"], "the runner sees phase 2 is live")
ok(not islands.is_open(st, "ai") and "0 of 5 live evenings" in st["galapagos"]["gates"]["ai"]["waiting_on"], "the AI islands wait for phase 2 to run cleanly")
runs = islands.load("runs.json")["runs"] + [{"date": f"2026-12-{d}", "mode": "live", "ok": True, "errors": [], "recon_gap_pct": 0.1, "peak_mb": 140} for d in range(7, 12)]
runs[-1]["recon_gap_pct"] = 2.0
islands.save("runs.json", {"runs": runs})
islands.check_gates(st, now, CFG, notes.append)
ok(not islands.is_open(st, "ai") and "differ by 2.00%" in st["galapagos"]["gates"]["ai"]["waiting_on"], "books that don't match Alpaca keep the AI gate shut")
runs[-1]["recon_gap_pct"] = 0.2
islands.save("runs.json", {"runs": runs})
islands.check_gates(st, now, CFG, notes.append)
ok(islands.is_open(st, "ai") and notes[-1].startswith("Started: the AI islands"), "the AI islands start themselves after 5 clean live evenings")
ok(not islands.is_open(st, "kraken"), "the Kraken waits for its own tests")
n_before = len(notes)
islands.check_gates(st, now, CFG, notes.append)
ok(len(notes) == n_before, "an open gate never posts twice")

# ---- 4) the Kraken
import kraken
kraken.HISTORY = os.path.join(T, "kh.json")
kraken.VM_HISTORY = os.path.join(T, "kh_vm.json")  # (Dec 7: the VM's own rerun, saved in the repo on Dec 6, is newer than this
#                                                     test's file and says "fail", so the test read the VM's verdict, not its own)
ok(not kraken.ready(st, CFG, now)[0], "no history test, no live pick")
json.dump({"made": "2026-12-05 10:00", "verdict": "pass", "why": "test"}, open(kraken.HISTORY, "w"))
ok(not kraken.ready(st, CFG, now)[0] and "sessions in shadow" in kraken.ready(st, CFG, now)[1], "the history test alone isn't enough")
islands.append_jsonl("kraken_log.jsonl", [{"id": f"x{d}", "day": f"2026-11-{d:02d}", "island": "c-001", "t": "CCJ", "mode": "shadow", "take": False}
                                          for d in range(10, 20)])
ok(kraken.ready(st, CFG, now)[0], f"history test + 10 shadow sessions + clean evenings: {kraken.ready(st, CFG, now)}")
json.dump({"made": "2026-10-01 10:00", "verdict": "pass"}, open(kraken.HISTORY, "w"))
ok(not kraken.ready(st, CFG, now)[0], "a stale history test doesn't count")
idx = pd.bdate_range("2026-01-01", periods=40)
d = pd.DataFrame({"Open": 100.0, "High": 101.0, "Low": 99.0, "Close": 100.0}, index=idx)
d.iloc[21, d.columns.get_loc("High")] = 110.0  # the target is hit the first day
y = kraken.label(d, str(idx[20].date()), CFG)
ok(y is not None and y > 0, f"a target hit is a win after costs: {y}")
d2 = d.copy()
d2.iloc[21, d2.columns.get_loc("Low")] = 90.0
d2.iloc[21, d2.columns.get_loc("High")] = 110.0
ok(kraken.label(d2, str(idx[20].date()), CFG) < 0, "stop and target the same day: the stop counts first")
ok(kraken.label(d, str(idx[-2].date()), CFG) is None, "no label before the window has passed")
rng = np.random.default_rng(3)
X = rng.normal(size=(300, 5))
yy = (X[:, 0] + rng.normal(scale=.8, size=300) > 0).astype(int)
m = kraken.train([{"x": list(X[i]), "y": int(yy[i]), "day": f"2026-{1 + i // 31:02d}-{1 + i % 28:02d}"} for i in range(300)])
ok(m and 0 < kraken.prob(m, [2, 0, 0, 0, 0]) < 1 and kraken.prob(m, [2, 0, 0, 0, 0]) > kraken.prob(m, [-2, 0, 0, 0, 0]), "the scorecard learns")
ok(kraken.train([{"x": [0] * 5, "y": 1, "day": "2026-01-01"}] * 10) is None, "no model under 60 labels")
ok(kraken.bet_size(0.5) == 0 and 0 < kraken.bet_size(0.6) < kraken.bet_size(0.8) <= 1, "normal-CDF sizing")
x = {"rec_like_now": 1.0, "rec_n": 2.0, "t_vs_bar": 0.5, "agree": 1, "crowd": 0, "_n_island": 30, "_t": 4.0, "_like": 7, "_bucket": "rising/calm"}
mm = {"w": [3.0, 0, 0, 0, 0, 0], "mu": [0] * 5, "sd": [1] * 5, "a": 1.0, "b": 0.0}
dd = kraken.decide({"t": "CCJ", "island": "c-001"}, x, mm, CFG)
ok(dd["take"] and 0 < dd["size"] <= 0.25, f"a cleared island with a high chance is taken at a quarter size: {dd}")
ok(not kraken.decide({"t": "CCJ"}, {**x, "crowd": 1}, mm, CFG)["take"], "the same bet already held counts once")
ok(not kraken.decide({"t": "CCJ"}, x, mm, CFG, "ai", ai_live_signals=12)["take"], "an AI island needs 30 live signals first")
ok(not kraken.decide({"t": "CCJ"}, {**x, "t_vs_bar": -0.1}, mm, CFG)["take"], "an island under the luck bar isn't trusted")
ok(kraken.ladder_step(CFG, 25, 5.0)[1] == 0.75 and kraken.ladder_step(CFG, 25, 5.0, bad_run=True)[1] == 0.5, "the ladder and a bad run")

# ---- 5) a code island's shadow step on synthetic prices
import islandrun
idx = pd.bdate_range("2025-01-01", "2026-12-04")
def frame(seed, drift):
    r = np.random.default_rng(seed).normal(drift, .02, len(idx))
    c = 50 * np.cumprod(1 + r)
    return pd.DataFrame({"Open": c * .995, "High": c * 1.01, "Low": c * .99, "Close": c, "Volume": 2e6}, index=idx)
data = {"CCJ": frame(1, 0.001), "UEC": frame(2, 0.0), "SPY": frame(3, 0.0004)}
data["^VIX"] = pd.DataFrame({"Open": 18.0, "High": 18.0, "Low": 18.0, "Close": 18.0, "Volume": 0.0}, index=idx)
F = islandrun.features_for(data)
spec = {"id": "c-900", "does": "test rule", "rule": {"conditions": [{"f": "ret_1d", "op": ">=", "v": -100.0}], "horizon": 2,
                                                       "tickers": ["CCJ", "UEC"], "size_pct": 20, "max_open": 2}}
bk = islands.new_book(5000, "2026-11-25")
days = [str(x.date()) for x in idx[-6:]]
fills_all, sigs_all = [], []
for i, day in enumerate(days):
    ts = pd.Timestamp(day)
    dd_ = {t: {"open": float(data[t].at[ts, "Open"]), "close": float(data[t].at[ts, "Close"]),
               "ret": float(data[t]["Close"].pct_change().at[ts]), "ron": float(data[t].at[ts, "Open"] / data[t]["Close"].shift(1).at[ts] - 1)}
           for t in ("CCJ", "UEC")}
    f_, s_ = islandrun.step("c-900", spec, bk, day, dd_, F, CFG, "shadow", next_day=days[i + 1] if i + 1 < len(days) else None)
    fills_all += f_
    sigs_all += s_
ok(any(f["side"] == "buy" for f in fills_all), "planned buys fill at the next open")
ok(any(f["side"] == "sell" for f in fills_all), "positions leave after their holding period")
ok(sigs_all and all("features" in s and s["kind"] == "code" for s in sigs_all), "every signal goes to the Kraken with its features")
ok(len(bk["pos"]) <= 2 and bk["cash"] > 0, "never more than max_open, never borrowing")

# ---- 6) the lab broker refuses anything but the lab's own paper keys
import labbroker
for env, why in (({}, "aren't set"), ({"ALPACA_LAB_KEY": "PKX", "ALPACA_LAB_SECRET": "s", "ALPACA_KEY": "PKX"}, "main account"),
                 ({"ALPACA_LAB_KEY": "AKLIVE", "ALPACA_LAB_SECRET": "s"}, "live-style"),
                 ({"ALPACA_LAB_KEY": "PKLAB", "ALPACA_LAB_SECRET": "s"}, "key test")):
    old = {k: os.environ.pop(k, None) for k in ("ALPACA_LAB_KEY", "ALPACA_LAB_SECRET", "ALPACA_KEY")}
    os.environ.update(env)
    try:
        labbroker.LabBroker({"key_tests": {"results": {}}})
        ok(False, f"should refuse: {why}")
    except labbroker.LabRefused as e:
        ok(why in str(e), f"refused for the right reason ({why}): {e}")
    for k in ("ALPACA_LAB_KEY", "ALPACA_LAB_SECRET", "ALPACA_KEY"):
        os.environ.pop(k, None)
ok(labbroker.island_of(labbroker.cid("c-001")) == "c-001" and labbroker.island_of("desk-au-1") is None, "every lab order carries its island")

# ---- 7) the AI islands in shadow: decide, name themselves, stay within their share, signal the Kraken
import aiislands


class FakeDesk:
    def __init__(self):
        self.calls = []

    def ask(self, role, tier, system, payload, **k):
        self.calls.append((role, tier, k.get("web_search")))
        return {"nick": "Headline Trader", "buys": [{"t": "CCJ", "usd_pct": 10, "why": "contract news", "hold": 3}], "sells": [], "say": "ok"}


reg = islands.sync({"species": {}}, CFG, dt.datetime(2026, 12, 7, 9))
islands.save("registry.json", reg)
st = {"galapagos": {}, "book": {"lots": {}}, "spend": {}}
desk = FakeDesk()
res = aiislands.tick(st, desk, dt.datetime(2026, 12, 7, 10, 6), {"CCJ": 66.0, "UEC": 6.4}, CFG, True)
ok(res and all(r.get("buys") == 1 for r in res if "island" in r and "skipped" not in r), f"each AI island decided once in shadow: {res}")
ok(all(c[0].startswith("island_") and c[1] == "fast" for c in desk.calls), "island roles on the fast model (their own budget)")
ab = islands.load("ai_books.json")["books"]
ok(all("CCJ" in b["pos"] for b in ab.values()), "shadow buys land in each island's own book")
reg2 = islands.load("registry.json")
ok(all(r["name"].startswith("Headline Trader") for r in reg2["species"].values() if r["kind"] == "ai"), "named at the first call, II/III when taken")
ok(len({r["name"] for r in reg2["species"].values() if r["kind"] == "ai"}) == 5, "names are unique")
n_calls = len(desk.calls)
aiislands.tick(st, desk, dt.datetime(2026, 12, 7, 10, 30), {"CCJ": 66.0}, CFG, True)
ok(len(desk.calls) == n_calls, "one decision per scheduled slot")
st["spend"] = {"month_by_role": {"2026-12": {"island_news": [2.5, 1]}}}
real_month = aiislands.dt.date.today
aiislands_dt = aiislands.dt
class _D(dt.date):
    @classmethod
    def today(cls):
        return dt.date(2026, 12, 7)
aiislands.dt = type("m", (), {"date": _D, "datetime": dt.datetime, "time": dt.time, "timedelta": dt.timedelta})
res = aiislands.tick(st, desk, dt.datetime(2026, 12, 7, 11, 40), {"CCJ": 66.0}, CFG, True)
aiislands.dt = aiislands_dt
ok(any(r.get("island") == "a-news" and "share" in str(r.get("skipped")) for r in res), f"an island past its $2 share goes quiet: {res}")
ok(islands.read_jsonl("ai_signals.jsonl") and islands.read_jsonl("kraken_log.jsonl"), "AI signals reach the Kraken, which logs a decision")

# ---- 8) the page: percentages and trades, no price series
v = islands.page_view({"galapagos": {}, "book": {"lots": {}}, "twin": {}}, CFG)
txt = json.dumps(v)
ok(v["islands"] and "spark" not in txt and "last_prices" not in txt, "the page view carries no price series")
print("ALL OK")
