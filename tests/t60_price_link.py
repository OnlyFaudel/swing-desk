# t60: a copy of the repo without the private price files says so (once, loudly) instead of quietly returning empty
# tables, and says nothing when the files are there.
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
print("ALL OK")
