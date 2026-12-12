# t84: the outside series in the official price files (VIX, Treasury yields, EIA spot prices), Dec 7 2026.
#
# What was wrong: the saved files had Treasury yields on 24 of 2,748 trading days (November and December 2026 only),
# although the history fill had "run": it ran once, on an evening when the Treasury's files didn't all come, and set its
# flag anyway. And nothing recorded when a source really showed a day: Cboe's history file gets the VIX close late, so
# the evening run has traded on yesterday's VIX without anyone having measured the delay.
import datetime as dt, json, os, sys, tempfile, types
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import pandas as pd
import officialdaily as O, ratekeeper, keyed

ok = lambda c, m: (_ for _ in ()).throw(AssertionError(m)) if not c else print("PASS", m)
tmp = tempfile.mkdtemp()
O.OUT = os.path.join(tmp, "data", "daily"); O.PROG = os.path.join(O.OUT, "_progress.json")
O.UNIVERSE = os.path.join(tmp, "universe.json"); json.dump({"tickers": ["AAA"]}, open(O.UNIVERSE, "w"))
O.START = dt.date(2024, 1, 1); O.PACE = 0
TODAY = dt.date(2026, 12, 7)


class D(dt.date):
    @classmethod
    def today(cls):
        return TODAY


NOW = dt.datetime(2026, 12, 7, 17, 50)


class DT(dt.datetime):
    @classmethod
    def now(cls, tz=None):
        return NOW.replace(tzinfo=tz) + dt.timedelta(hours=5) if tz else NOW


O.dt = type("dtmod", (), {"date": D, "datetime": DT, "time": dt.time, "timedelta": dt.timedelta, "timezone": dt.timezone})


def fake_bars(cl, syms, start, end, adjusted):
    idx = [d.date() for d in pd.bdate_range(start.date(), min(end.date(), TODAY))]
    return {s: pd.DataFrame({"open": 10.0, "high": 10.5, "low": 9.5, "close": [10 + i * 0.01 for i in range(len(idx))], "volume": 1000.0}, index=idx)
            for s in syms}


O._bars = fake_bars; O._client = lambda: None
down = {"2025"}  # the Treasury's 2025 file doesn't come tonight
calls = []


def fake_fetch(url, headers=None, timeout=None, **k):
    calls.append(url)
    if "VIX_History" in url:
        ratekeeper.STAMPS[url] = "Tue, 08 Dec 2026 05:10:00 GMT"
        rows = "".join(f"{d.strftime('%m/%d/%Y')},1,1,1,{15 + i % 9}\n" for i, d in enumerate(pd.bdate_range("2024-01-02", VIX_LAST)))
        return ("DATE,OPEN,HIGH,LOW,CLOSE\n" + rows).encode()
    if "treasury.gov" in url:
        y = url.split("daily-treasury-rates.csv/")[1][:4]
        if y in down:
            raise TimeoutError("timed out")
        rows = "".join(f'{d.strftime("%m/%d/%Y")},4.1,4.05,4.{20 + i % 9}\n' for i, d in enumerate(pd.bdate_range(f"{y}-01-02", min(pd.Timestamp(f"{y}-12-31"), pd.Timestamp(TODAY)))))
        return ('Date,"1 Mo","3 Mo","10 Yr"\n' + rows).encode()
    raise RuntimeError("unknown page")


VIX_LAST = "2026-12-04"
ratekeeper.fetch = fake_fetch
eia = pd.Series([3.0 + i * 0.001 for i in range(len(pd.bdate_range("2024-01-02", "2026-12-01")))], index=pd.bdate_range("2024-01-02", "2026-12-01"))
keyed.series = lambda sid: eia

# ---- 1) the first fill, as on the VM: prices and the series that came; the yields' history didn't
O._MAC.clear()
O._MAC["s"] = {"^VIX": pd.Series([15.0, 16.0], index=[dt.date(2026, 12, 3), dt.date(2026, 12, 4)])}
O.backfill()
p = O._load_prog(); p["macro_v2"] = "2026-12-01"; O._save_prog(p)  # the old flag: "done"
ok("DGS10" not in set(O._read(2025, 6).t) and O.complete(), "start: finished months have no Treasury yields, and the old flag says done")

# ---- 2) an evening when one Treasury year doesn't come: this year's yields still arrive; nothing is ticked off for yields
O._MAC.clear()
n = O.refill_macro()
p = O._load_prog()
ok(calls.index(next(u for u in calls if "rates.csv/2026" in u)) < calls.index(next(u for u in calls if "rates.csv/2024" in u)), "this year's file is read first")
ok(set(p["macro_done"]) == {"^VIX", "HENRYHUB", "WTI", "BRENT"} and "DGS 2025" in p["macro_bad"] and "macro_v2" not in p,
   f"the series that came are ticked off, the yields are not: {p['macro_done']} {p['macro_bad']}")
ok("DGS10" not in set(O._read(2024, 6).t) and (O._read(2024, 6).t == "^VIX").sum() >= 19 and (O._read(2024, 6).t == "WTI").sum() >= 19,
   "VIX and EIA history written; no half-filled yields")
ok(len(O._read(2024, 6)[O._read(2024, 6).t == "AAA"]) >= 19, "the stocks' rows are untouched")

# ---- 3) the next evening everything comes: the yields' whole history is written once, then left alone
down.clear(); O._MAC.clear(); calls.clear()
n = O.refill_macro()
p = O._load_prog()
j = O._read(2024, 6)
ok(n > 1000 and set(p["macro_done"]) == set(O.MACRO) and not p["macro_bad"] and (j.t == "DGS10").sum() >= 19 and (j.t == "DGS3MO").sum() >= 19
   and j[j.t == "DGS10"]["ret"].isna().all() and j.duplicated(["t", "date"]).sum() == 0, f"the yields' history is in every month: {n} rows")
ok(p["macro_rows"]["DGS10"]["first"] == "2024-01-02" and p["macro_rows"]["DGS10"]["last"] == "2026-12-07", f"and the progress file says what each series covers: {p['macro_rows']['DGS10']}")
calls.clear()
ok(O.refill_macro() == 0 and not calls, "once every series is in, the fill asks for nothing more")

# ---- 4) the availability record: when each series first showed each day
seen = json.load(open(os.path.join(O.OUT, "_arrivals.json")))["series"]
ok(seen["^VIX"]["days"]["2026-12-04"].get("start") and seen["^VIX"]["checks"][-1]["latest"] == "2026-12-04"
   and seen["^VIX"]["checks"][-1]["stamp"].startswith("Tue, 08 Dec"), "a day already there when the record began says nothing about delay; every check is on record with the source's stamp")
ok(seen["DGS10"]["days"]["2026-12-07"] and seen["HENRYHUB"]["checks"][-1]["latest"] == "2026-12-01", "yields reach today, EIA is days behind: both recorded")
VIX_LAST, NOW = "2026-12-07", dt.datetime(2026, 12, 8, 9, 15)  # the next morning Cboe's file has Monday's close
O._MAC.clear()
O._macro_series()
seen = json.load(open(os.path.join(O.OUT, "_arrivals.json")))["series"]
d7 = seen["^VIX"]["days"]["2026-12-07"]
ok(d7["first"] == "2026-12-08 09:15" and "start" not in d7 and d7["stamp"].startswith("Tue, 08 Dec"), f"Monday's VIX close first seen Tuesday 9:15 AM, with Cboe's own stamp: {d7}")

# the record's name: the private price repo ignores "_seen.json" (social.py's working file), so the first evening's
# record, written under that name, never left the VM. The record written under the old name carries over.
import shutil
igndir = os.path.join(tmp, "oldname"); os.makedirs(igndir)
shutil.copy(os.path.join(O.OUT, "_arrivals.json"), os.path.join(igndir, "_seen.json"))
keep_out, O.OUT = O.OUT, igndir
O.note_seen({"^VIX": pd.Series([17.0], index=["2026-12-08"])}, {"^VIX": "x"}, now=dt.datetime(2026, 12, 8, 20, 40))
moved = json.load(open(os.path.join(igndir, "_arrivals.json")))["series"]["^VIX"]["days"]
O.OUT = keep_out
ok("2026-12-07" in moved and moved["2026-12-08"]["first"] == "2026-12-08 20:40" and "_seen.json" not in open("officialdaily.py").read().split("def note_seen")[0],
   "the availability record is data/daily/_arrivals.json (a name the price repo saves); what was recorded as _seen.json carries over")

# ---- 5) the light check (no Alpaca): this month's rows for the outside series, nothing else
O._MAC.clear(); calls.clear()
O._bars = lambda *a, **k: (_ for _ in ()).throw(AssertionError("the light check must not call Alpaca"))
out = O.macro()
dec = O._read(2026, 12)
ok(out["latest"]["^VIX"] == "2026-12-07" and set(dec[dec.t == "^VIX"].date) >= {"2026-12-04", "2026-12-07"} and not out["bad"] and len(calls) == 3,
   f"the light check wrote the new VIX day with 3 requests: {out['latest']}")

# ---- 6) known(): each series on the day an evening decision could first have used it
w, k = O.load(["AAA", "^VIX", "DGS10", "WTI"], "2026-11-16", "2026-12-07"), O.known(["AAA", "^VIX", "DGS10", "WTI"], "2026-11-16", "2026-12-07")
day, prev = pd.Timestamp("2026-12-07"), pd.Timestamp("2026-12-04")
ok(k.loc[day, "^VIX"] == w.loc[prev, "^VIX"] and k.loc[day, "DGS10"] == w.loc[day, "DGS10"] and k.loc[day, "AAA"] == w.loc[day, "AAA"],
   "known(): the evening has yesterday's VIX, today's yields and today's prices")
late = w["WTI"].reindex(w["AAA"].dropna().index).ffill().shift(O.AVAILABLE["WTI"])
ok(k.loc[pd.Timestamp("2026-12-01"), "WTI"] == late.loc[pd.Timestamp("2026-12-01")] and k.loc[pd.Timestamp("2026-12-01"), "WTI"] != w.loc[pd.Timestamp("2026-12-01"), "WTI"]
   and O.AVAILABLE["WTI"] == O.AVAILABLE["BRENT"] == O.AVAILABLE["HENRYHUB"] == 8,
   "known(): EIA's spot prices eight sessions late (a weekly batch: the Dec 2 value arrived on Dec 12)")
ok(O.AVAILABLE["^VIX"] == 1 and set(O.AVAILABLE) == set(O.MACRO), "every outside series has its delay written down")
print("ALL OK")
