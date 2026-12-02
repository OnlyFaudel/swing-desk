"""World brief grading (worldbrief.py): price claims are graded by code once their sessions pass (against a benchmark
when one is named), fact claims take the agent's grade, the score is the share right and the Brier score by topic, and the
Saturday lines say whether the team beats a coin flip."""
import os, sys, json, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import pandas as pd
import worldbrief as W

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


d0 = tempfile.mkdtemp()
W.EXP, W.GRADES, W.OUT = (os.path.join(d0, x) for x in ("exp.json", "grades.json", "out.json"))
days = pd.bdate_range("2026-12-01", "2027-02-26")
R = pd.DataFrame({"URA": [0.01] * len(days), "SPY": [0.002] * len(days), "VST": [-0.004] * len(days)}, index=days)
exp = [
    {"id": "wb-1", "made": "2026-12-05", "topic": "uranium_countries", "claim": "Kazakh supply news keeps the miners firm",
     "confidence": 0.7, "kind": "price", "price": {"ticker": "URA", "vs": "SPY", "direction": "up", "days": 20}},
    {"id": "wb-2", "made": "2026-12-05", "topic": "power", "claim": "Power stocks lag as gas falls", "confidence": 0.6,
     "kind": "price", "price": {"ticker": "VST", "direction": "up", "days": 10, "threshold_pct": 1}},
    {"id": "wb-3", "made": "2026-12-05", "topic": "economy", "claim": "November CPI comes in at or under 3.0%", "confidence": 0.8,
     "kind": "fact", "fact": {"question": "Is Nov CPI YoY <= 3.0%?", "deadline": "2026-12-15"}},
    {"id": "wb-4", "made": "2027-02-20", "topic": "policy", "claim": "Not due yet", "confidence": 0.6,
     "kind": "price", "price": {"ticker": "URA", "direction": "up", "days": 20}},
]
json.dump({"items": exp}, open(W.EXP, "w"))
json.dump({"items": [{"id": "wb-3", "right": False, "source": "BLS CPI release, Dec 10 2026", "graded": "2026-12-11"}]}, open(W.GRADES, "w"))
g = W.grade_price(exp[0], R)
check(g and g["right"] and g["from"] == "2026-12-07" and abs(g["ret_pct"] - ((1.008 ** 20 - 1) * 100)) < 0.01,
      f"URA vs SPY over 20 sessions from the next session: right ({g})")
check(W.grade_price(exp[1], R)["right"] is False, "VST fell: the 'up' claim is wrong")
check(W.grade_price(exp[3], R) is None, "not due: ungraded")
w = W.run(R, dt.date(2027, 2, 26))
check(w["all"]["graded"] == 3 and w["all"]["right"] == 1 and w["open"] == 1, f"3 graded (1 right), 1 open ({w['all']})")
br = ((0.7 - 1) ** 2 + (0.6 - 0) ** 2 + (0.8 - 0) ** 2) / 3
check(abs(w["all"]["brier"] - round(br, 3)) < 1e-9 and w["by_topic"]["economy"]["right"] == 0, "Brier score from each claim's confidence")
ln = W.lines(w)
print("\n".join(ln))
check("no better than a coin flip" in ln[0] and any(l.startswith("Wrong:") and "CPI" in l for l in ln), "the report says it plainly")
st = {"flags": {}}
W.run = lambda R=None, today=None: w
check(W.tick(st, dt.datetime(2027, 2, 26, 18, 0)) is None, "not before 7 PM")
check(W.tick(st, dt.datetime(2027, 2, 26, 19, 5)) and st["world_view"]["open"] == 1 and os.path.exists(W.OUT), "graded each evening, saved")
print("t48 OK" if ok else "t48 FAILED")
sys.exit(0 if ok else 1)
