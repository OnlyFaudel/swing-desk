# t62: the Saturday report grades the cycle-bottom thesis like a trade: the milestone and the price trigger on official
# returns (shares of the high, never a price), the term-price trigger, the dated tests; the first event decides.
import json, os, shutil, sys, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import pandas as pd
import scoreboard

root = tempfile.mkdtemp()
os.makedirs(os.path.join(root, "research", "thesis")); os.makedirs(os.path.join(root, "research", "world"))
shutil.copy("research/thesis/thesis.json", os.path.join(root, "research", "thesis", "thesis.json"))
shutil.copy("research/world/expectations.json", os.path.join(root, "research", "world", "expectations.json"))
th = json.load(open("research/thesis/thesis.json"))
assert th["milestone"]["at_least"] == 0.75 and th["deadline"] == "2027-06-30"

def path(shares):
    """Daily returns from the high date that walk through the given (date, share of the high) points."""
    pts = [("2026-01-28", 1.0)] + shares
    idx, vals = [], []
    for (d0, s0), (d1, s1) in zip(pts, pts[1:]):
        days = pd.bdate_range(d0, d1)[1:]
        for i, d in enumerate(days):
            idx.append(d); vals.append(s0 + (s1 - s0) * (i + 1) / len(days))
    sh = pd.Series([1.0] + vals, index=[pd.Timestamp("2026-01-28")] + idx)
    return sh.pct_change().fillna(0.0)

NOW = dt.datetime(2026, 12, 12, 9, 0)
base = [("2026-11-20", 0.433), ("2026-12-02", 0.503), ("2026-12-11", 0.52)]
lines = scoreboard._thesis_lines(NOW, root=root, ret=path(base), term={"2026-11": 98.5}, grades={})
txt = "\n".join(lines); print(txt)
assert "CCJ at 52% of its 2026-01-28 high" in txt and "kill line is 36.8%" in txt
assert "$98.50/lb for 2026-11" in txt and "pending (due 2027-02-28)" in txt and lines[-1] == "Status: open."
assert "8 of 13 similar falls" in txt and "Core holding: 0%" in txt

hit = scoreboard._thesis_lines(dt.datetime(2027, 3, 6), root=root, ret=path(base + [("2027-03-01", 0.76)]),
                               term={"2026-11": 98.5}, grades={})
assert hit[-1].startswith("Status: Right.") and "reached 75%" in hit[-1], hit[-1]

low = scoreboard._thesis_lines(dt.datetime(2027, 1, 16), root=root, ret=path(base + [("2027-01-15", 0.35)]),
                               term={"2026-11": 98.5}, grades={})
assert low[-1].startswith("Status: Wrong.") and "36.8%" in low[-1], low[-1]

tk = scoreboard._thesis_lines(dt.datetime(2027, 2, 6), root=root, ret=path(base), term={"2026-11": 98.5, "2027-01": 84.0}, grades={})
assert tk[-1].startswith("Status: Wrong.") and "term price below $85" in tk[-1], tk[-1]

kz = scoreboard._thesis_lines(dt.datetime(2027, 2, 13), root=root, ret=path(base), term={"2026-11": 98.5},
                              grades={"thesis-2026-12-02-01": {"right": False, "graded": "2027-02-07"}})
assert kz[-1].startswith("Status: Wrong.") and "Kazatomprom" in kz[-1] and "wrong" in "\n".join(kz), kz

# a hit before a later kill stays Right (the first event decides)
late = scoreboard._thesis_lines(dt.datetime(2027, 5, 1), root=root,
                                ret=path(base + [("2027-03-01", 0.76), ("2027-04-20", 0.35)]), term={"2026-11": 98.5}, grades={})
assert late[-1].startswith("Status: Right."), late[-1]

# the deadline passing without the milestone
over = scoreboard._thesis_lines(dt.datetime(2027, 7, 3), root=root, ret=path(base + [("2027-06-30", 0.6)]),
                                term={"2026-11": 98.5}, grades={})
assert "deadline (2027-06-30) passed" in over[-1], over[-1]
print("ALL OK")
