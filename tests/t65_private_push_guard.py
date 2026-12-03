# t65: the private repo's saves (swing-desk-data) go through the same leak check as the public saves (Faudel, Nov 30:
# "Before every save or push, check every outgoing file for the actual value of every key and private setting in the VM's
# env file. If any value shows up anywhere, block the push, fix it, and alert me."). Until Dec 2 the private push had none.
#
# On local repos: a text file is cleaned before it is committed; a .gz is caught by the check, cleaned and pushed with an
# alert; a binary file is kept on the VM and named in the alert; a check that can't run blocks the push and alerts after
# three in a row. Names only in the alerts, never the value.
import gzip, os, sys, subprocess, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
for k, v in (("GIT_AUTHOR_NAME", "t"), ("GIT_AUTHOR_EMAIL", "t@t"), ("GIT_COMMITTER_NAME", "t"), ("GIT_COMMITTER_EMAIL", "t@t")):
    os.environ[k] = v
import datarepo, secrets_guard

SECRET = "sk-test-Q7wE9rT2yU4iO6pA8sD0fG"
secrets_guard.secret_items = lambda refresh=False: [("FAKE_LAB_KEY", SECRET)]
secrets_guard.values = lambda: [SECRET]


def git(cwd, *a):
    r = subprocess.run(["git", "-C", cwd, *a], capture_output=True, text=True)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def remote_has(path_in_repo, binary=False):
    r = subprocess.run(["git", "-C", bare, "show", f"main:{path_in_repo}"], capture_output=True)
    return r.stdout if r.returncode == 0 else None


T = tempfile.mkdtemp()
bare, clone, seed = (os.path.join(T, x) for x in ("private.git", "vm-data", "seed"))
subprocess.run(["git", "init", "-q", "--bare", "-b", "main", bare], check=True)
subprocess.run(["git", "clone", "-q", bare, seed], check=True, capture_output=True)
os.makedirs(os.path.join(seed, "data", "labs"))
open(os.path.join(seed, "data", "labs", "spreads.json"), "w").write('{"CCJ": 0.05}\n')
git(seed, "add", "-A"); git(seed, "commit", "-qm", "seed"); git(seed, "branch", "-M", "main"); git(seed, "push", "-q", "-u", "origin", "main")
subprocess.run(["git", "clone", "-q", bare, clone], check=True, capture_output=True)

cfg = {"data_repo": {"url": bare, "path": clone, "key": ""}}
st = {"data_repo": {"moved_at": "2026-12-02 20:30"}}
alerts = []
al = lambda k, t, b: alerts.append((k, t, b))
now = dt.datetime(2026, 12, 2, 23, 0)

# 1) an ordinary save: pushed, no alert
open(os.path.join(clone, "data", "labs", "spreads.json"), "w").write('{"CCJ": 0.06}\n')
assert datarepo.save(st, cfg, now, alert=al) == 0 and not alerts
assert b"0.06" in remote_has("data/labs/spreads.json"), "pushed"

# 2) a text file with the value: hidden before the commit, so nothing to block
open(os.path.join(clone, "data", "labs", "run_errors.json"), "w").write('{"error": "401 for key ' + SECRET + '"}\n')
assert datarepo.save(st, cfg, now, alert=al) == 0
got = remote_has("data/labs/run_errors.json")
assert got and SECRET.encode() not in got and b"<hidden>" in got, got
assert not alerts, "cleaned before it was committed: nothing reached a commit, so no alert"

# 3) a .gz with the value: the scrub doesn't open .gz files, the check does: fixed, pushed clean, alerted (names only)
with gzip.open(os.path.join(clone, "data", "labs", "minute_exec_2026.csv.gz"), "wt") as fh:
    fh.write("t,date,px\nCCJ,2026-12-02,70.1\n# " + SECRET + "\n")
assert datarepo.save(st, cfg, now, alert=al) == 0
got = gzip.decompress(remote_has("data/labs/minute_exec_2026.csv.gz"))
assert SECRET.encode() not in got and b"CCJ,2026-12-02,70.1" in got, got
assert len(alerts) == 1 and alerts[0][1] == "Save blocked: private value in a file" and "FAKE_LAB_KEY" in alerts[0][2], alerts
assert "Hid it and pushed the clean version" in alerts[0][2] and SECRET not in alerts[0][2], alerts[0][2]
assert st["secrets_guard"]["blocked"][-1]["repo"] == "swing-desk-data" and st["secrets_guard"]["blocked"][-1]["fixed"]

# 4) a binary file with the value: kept on the VM, never pushed, named in the alert
open(os.path.join(clone, "data", "labs", "model.bin"), "wb").write(b"\x00\xff\xfe" + SECRET.encode() + b"\x00\x81")
alerts.clear()
assert datarepo.save(st, cfg, now, alert=al) == 0
assert remote_has("data/labs/model.bin") is None, "the binary file stays on the VM"
assert os.path.exists(os.path.join(clone, "data", "labs", "model.bin")), "kept on disk"
assert alerts and "Kept off GitHub: data/labs/model.bin" in alerts[-1][2], alerts

# 5) a check that can't run blocks the push; three in a row alert
real_outgoing = secrets_guard.outgoing
secrets_guard.outgoing = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("git broke"))
open(os.path.join(clone, "data", "labs", "spreads.json"), "w").write('{"CCJ": 0.07}\n')
alerts.clear()
for i in range(3):
    assert datarepo.save(st, cfg, now, alert=al) == 3, "blocked"
assert b"0.07" not in remote_has("data/labs/spreads.json"), "nothing pushed while the check can't run"
assert [a[1] for a in alerts] == ["Price-file saves paused: leak check not running"], alerts
secrets_guard.outgoing = real_outgoing
assert datarepo.save(st, cfg, now, alert=al) == 0 and b"0.07" in remote_has("data/labs/spreads.json"), "back once it runs"
assert st["data_repo"]["last_save"]["ok"]
print("OK t65: the private repo's saves are checked for private values like the public ones")
