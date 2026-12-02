"""t41: would copying the 13F funds have paid (players.py, Dec 1): each graded move gets its own and the S&P's return over
3/6 months from the copy day (official adjusted prices), a fund's adds in one quarter are one bet, costs come off, both
halves and the fund_copy luck bar decide 'pays', the pooled summary and the Saturday report line."""
import datetime as dt
import os
import sys

sys.path.insert(0, os.getcwd())
import numpy as np
import pandas as pd

fails = []


def check(cond, what):
    if not cond:
        fails.append(what)
        print("FAIL:", what)


import players
import scoreboard

days = pd.bdate_range("2017-01-02", periods=2600)
rets = pd.DataFrame({"SPY": 0.0003, "CCJ": 0.0008, "UEC": -0.0002}, index=days)


def fake_load(tks, a, b, field):
    assert field == "ret"
    return rets[[t for t in tks if t in rets]].loc[pd.Timestamp(a):]


grades = {}
qs = pd.date_range("2017-03-31", periods=36, freq="QE")
for k, q in enumerate(qs):
    pub = (q + pd.Timedelta(days=45)).date()
    base = pd.Timestamp(pub) + pd.offsets.BDay(1)
    for cik, t, d in (("A", "CCJ", 1), ("A", "CCJ", 1), ("B", "UEC", 1), ("B", "CCJ", -1)):
        key = f"{cik}|{t}|{q.date()}|{len(grades)}"
        grades[key] = {"cik": cik, "firm": "FUND " + cik, "ticker": t, "dir": d, "period": str(q.date()), "date": str(pub),
                       "base_day": str(base.date()), "final": True, "right_3m": True, "vs_group_3m": 1.0}
doc = {"grades": grades}
n = players.copy_fields(doc, fake_load)
r0 = next(iter(doc["grades"].values()))
check(n == 2 * len(grades) and "ret_3m" in r0 and "spy_3m" in r0 and "ret_6m" in r0, f"fields filled: {n} fields, {r0}")
exp_ccj = ((1.0008 ** 63) - 1) * 100
check(abs(r0["ret_3m"] - exp_ccj) < 0.05, f"3-month return from adjusted daily returns: {r0['ret_3m']} vs {exp_ccj:.2f}")
check(players.copy_fields(doc, fake_load) == 0, "filled rows are skipped next time")

rows_a = [r for r in grades.values() if r["cik"] == "A"]
ca = players.copy_record(rows_a)
check(ca["bets"] == 36 and ca["moves"] == 72, f"two adds in one quarter are one bet: {ca['bets']} bets of {ca['moves']} moves")
exp = ((1.0008 ** 63) - (1.0003 ** 63)) * 100 - 0.2
check(abs(ca["avg_vs_spy_3m_pct"] - exp) < 0.05, f"after costs vs the S&P: {ca['avg_vs_spy_3m_pct']} vs {exp:.2f}")
cb = players.copy_record([r for r in grades.values() if r["cik"] == "B"])
check(cb["avg_vs_spy_3m_pct"] < 0 and cb.get("cuts") == 36 and cb["after_cuts_vs_spy_3m_pct"] > 0,
      f"B's adds lost to the S&P; after its cuts the stock still beat it (the cuts were wrong): {cb}")
check(players.copy_record([])["bets"] == 0, "no adds, no record")

# luck: a constant edge has no spread (t undefined) -> give A noise so t is real
for i, r in enumerate(r for r in grades.values() if r["cik"] == "A"):
    r["ret_3m"] += (i % 5 - 2) * 0.5
recs = {"A": {"name": "FUND A", "copy": players.copy_record([r for r in grades.values() if r["cik"] == "A"]), "status": "watch"},
        "B": {"name": "FUND B", "copy": players.copy_record([r for r in grades.values() if r["cik"] == "B"]), "status": "bench"}}
players._copy_luck(recs)
check(recs["A"]["copy"]["pays"] and recs["A"]["copy"]["verdict"].startswith("copying paid"), f"A pays: {recs['A']['copy']}")
check(not recs["B"]["copy"].get("pays") and "lost" in recs["B"]["copy"]["verdict"], f"B doesn't: {recs['B']['copy'].get('verdict')}")
check(recs["A"]["copy"]["bar"] == 2.0 and recs["A"]["copy"]["family"] == "fund_copy", "bar max(2, sqrt(2 ln N))")
few = {"C": {"name": "FUND C", "copy": {"bets": 3}}}
players._copy_luck(few)
check(few["C"]["copy"]["verdict"].startswith("too few"), "under 8 bets: too few")

summ = players.copy_summary(doc, recs)
check(summ["pooled"]["bets"] == 72 and [x["fund"] for x in summ["pass"]] == ["Fund A"] and summ["top"][0]["fund"] == "Fund A",
      f"summary: {summ['pooled']['bets']} pooled bets, pass {summ['pass']}")
lines = scoreboard.lines_funds({"fund_copy": summ, "quarters_13f": {"n": 36, "oldest": "2017-03-31"}})
check(lines[0].startswith("Copying every fund's adds") and "36 quarters" in lines[0] and "Fund A" in lines[1], f"report lines: {lines[:2]}")
check(scoreboard.lines_funds({}) == ["No 13F copy record yet."], "nothing yet")
src = open("players.py").read()
check("copy_fields(fdoc)" in src and '"fund_copy": _safe_copy_summary(fdoc, frec)' in src, "build fills and reports it")
check("yfinance" not in src.split("would copying them have paid?")[1].split("def load():")[0] and
      "yfshim" not in src.split("would copying them have paid?")[1].split("def load():")[0], "no Yahoo in the new code")
print("t41 OK" if not fails else f"t41 FAILED: {len(fails)}")
sys.exit(1 if fails else 0)
