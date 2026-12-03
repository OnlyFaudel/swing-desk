# t60: a copy of the repo without the private price files says so (once, loudly) instead of quietly returning empty
# tables, says nothing when the files are there, and the Jackpot desk saves its option quotes in a private folder.
import io, os, sys, tempfile
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import officialdaily as od

def calls(n):
    err, old = io.StringIO(), sys.stderr
    sys.stderr = err
    try:
        tables = [od.load(["CCJ"], "2026-11-02", "2026-11-06") for _ in range(n)]
    finally:
        sys.stderr = old
    return tables, err.getvalue()

# 1) no data/daily: empty tables, one note that names the fix
od.OUT = os.path.join(tempfile.mkdtemp(), "data", "daily")
od._NOTED.clear()
tables, said = calls(3)
assert all(len(t) == 0 for t in tables), "no files, so the tables are empty"
assert said.count("officialdaily: data/daily is missing") == 1, f"one note per process, got: {said!r}"
assert "OnlyFaudel/swing-desk-data" in said and "datarepo.py link" in said, said

# 2) the folder is there (linked): no note
os.makedirs(od.OUT)
od._NOTED.clear()
tables, said = calls(2)
assert said == "", f"files linked, so nothing to say: {said!r}"

# 3) the Jackpot desk's saved option quotes are Alpaca data too: they go in a private folder, which no public save carries
import jackpot, datarepo
rel = os.path.relpath(jackpot.QUOTES, os.path.dirname(os.path.abspath(jackpot.__file__)))
assert any(rel == d or rel.startswith(d + os.sep) for d in datarepo.DIRS), f"quotes saved outside the private folders: {rel}"
ignored = [l.strip() for l in open(".gitignore") if l.strip().startswith("/data/")]
assert any(rel == l[1:] or rel.startswith(l[1:] + "/") for l in ignored), f".gitignore doesn't cover {rel}"

# 4) the in-browser Lab's hourly prices (from the Monday ranking run) stay private too, never docs/ (the public page)
import inspect, dashboard
src = inspect.getsource(dashboard.write_lab)
assert '"docs"' not in src and '"intraday"' in src, "write_lab must default to the private data folder"
assert "/docs/lab.json" in [l.strip() for l in open(".gitignore")], ".gitignore must keep docs/lab.json out of the public repo"
d = tempfile.mkdtemp()
dashboard.ROOT = d
import pandas as pd
idx = pd.date_range("2026-01-02 09:30", periods=450, freq="h")
h = pd.DataFrame({"Open": 1.0, "High": 1.0, "Low": 1.0, "Close": 1.0}, index=idx)
dashboard.write_lab({"CCJ": h})
assert os.path.exists(os.path.join(d, "data", "intraday", "lab_hourly.json")) and not os.path.exists(os.path.join(d, "docs", "lab.json"))
print("ALL OK")
