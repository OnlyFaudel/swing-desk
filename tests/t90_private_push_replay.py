# t90: the VM's price-file save survives another writer on the private repo (Dec 8 2026).
#
# The Time Machine's workflow file and its results live in the private repo too (Faudel, Dec 8: "Run overnight on GitHub
# Actions in the private repo"). datarepo.commit_push used to push with no fetch: the first commit anyone else made
# there would have had every later price save refused. Now a refused push fetches, replays our own commits (we only ever
# write under data/) and pushes again; and if another writer did touch data/, the clone is put back and the commit waits.
import os, subprocess, sys, tempfile
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import datarepo

good = True
def check(c, m):
    global good
    print(("PASS " if c else "FAIL ") + m)
    good = good and bool(c)

T = tempfile.mkdtemp()
bare, vm, other = (os.path.join(T, x) for x in ("private.git", "vm-data", "other"))
run = lambda *a, cwd=None: subprocess.run(list(a), cwd=cwd, check=True, capture_output=True, text=True)
git = lambda repo, *a: run("git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@example.com", *a)
run("git", "init", "-q", "--bare", "-b", "main", bare)
run("git", "clone", "-q", bare, vm)
os.makedirs(os.path.join(vm, "data", "daily"))
open(os.path.join(vm, "data", "daily", "2026-12.csv"), "w").write("t,date,ret\nCCJ,2026-12-07,0.01\n")
c = {"path": vm, "url": bare, "key": ""}
rc, _ = datarepo.commit_push(c, "data 1")
check(rc == 0 and "data/daily/2026-12.csv" in git(bare, "ls-tree", "-r", "--name-only", "main").stdout, "the first save reaches the private repo")

# someone else adds a file outside data/ (the workflow), the way the Time Machine does
run("git", "clone", "-q", bare, other)
os.makedirs(os.path.join(other, ".github", "workflows"))
open(os.path.join(other, ".github", "workflows", "timemachine.yml"), "w").write("name: time machine\n")
git(other, "add", "-A"); git(other, "commit", "-qm", "workflow"); git(other, "push", "-q", "origin", "HEAD:main")

open(os.path.join(vm, "data", "daily", "2026-12.csv"), "a").write("CCJ,2026-12-08,0.02\n")
rc, _ = datarepo.commit_push(c, "data 2")
files = git(bare, "ls-tree", "-r", "--name-only", "main").stdout.split()
log = git(bare, "log", "--format=%s", "main").stdout.split("\n")
check(rc == 0 and ".github/workflows/timemachine.yml" in files and "2026-12-08" in git(bare, "show", "main:data/daily/2026-12.csv").stdout,
      "a save after someone else's commit: refused once, replayed on top, pushed; both changes are there")
check(log[:3] == ["data 2", "workflow", "data 1"], f"our commit sits on top of theirs, nothing merged or lost: {log[:3]}")
check(git(vm, "status", "--porcelain").stdout == "" and git(vm, "rev-parse", "HEAD").stdout == git(bare, "rev-parse", "main").stdout,
      "the VM's clone is clean and level with the private repo")
rc, _ = datarepo.commit_push(c, "nothing new")
check(rc == 0, "a save with nothing new still returns clean")

# the case that must not be papered over: another writer changed the same price file
git(other, "pull", "-q", "origin", "main")
open(os.path.join(other, "data", "daily", "2026-12.csv"), "w").write("t,date,ret\nCCJ,2026-12-07,9.99\n")
git(other, "add", "-A"); git(other, "commit", "-qm", "someone else rewrote prices"); git(other, "push", "-q", "origin", "HEAD:main")
open(os.path.join(vm, "data", "daily", "2026-12.csv"), "a").write("CCJ,2026-12-09,0.03\n")
rc, _ = datarepo.commit_push(c, "data 3")
check(rc != 0, "a clash inside data/ is not pushed")
check(git(vm, "status", "--porcelain").stdout == "" and git(vm, "log", "-1", "--format=%s").stdout.strip() == "data 3"
      and "2026-12-09" in open(os.path.join(vm, "data", "daily", "2026-12.csv")).read()
      and not os.path.exists(os.path.join(vm, ".git", "rebase-merge")) and not os.path.exists(os.path.join(vm, ".git", "rebase-apply")),
      "the clone is put back exactly as it was: our commit waits, no half-finished replay")
check("9.99" in git(bare, "show", "main:data/daily/2026-12.csv").stdout, "and the private repo keeps what the other writer pushed")
print("ALL OK" if good else "FAILED")
sys.exit(0 if good else 1)
