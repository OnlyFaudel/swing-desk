"""The price files move to the private repo, and saves survive the public history's rewrite (Dec 2 2026).

End to end on local repos: a public repo, a private repo and the VM's clone. The move copies, pushes, checks, untracks and
links; a pull can't rebase or merge onto a rewritten history (the service's start-up pull included); a planned rewrite
(with its marker) is resynced without losing the VM's files or reviving the old history; an unannounced one stops the
saves and alerts once."""
import os, sys, json, shutil, subprocess, tempfile, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
for k, v in (("GIT_AUTHOR_NAME", "t"), ("GIT_AUTHOR_EMAIL", "t@t"), ("GIT_COMMITTER_NAME", "t"), ("GIT_COMMITTER_EMAIL", "t@t")):
    os.environ[k] = v
import datarepo, syncguard

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


def git(cwd, *a):
    r = subprocess.run(["git", "-C", cwd, *a], capture_output=True, text=True)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


T = tempfile.mkdtemp()
pub, priv, vm, vmdata, admin = (os.path.join(T, x) for x in ("public.git", "private.git", "vm", "vm-data", "admin"))
for b in (pub, priv):
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", b], check=True)
subprocess.run(["git", "clone", "-q", pub, vm], check=True, capture_output=True)
git(vm, "checkout", "-q", "-b", "main")


def write(p, txt):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").write(txt)


shutil.copy(".gitignore", os.path.join(vm, ".gitignore"))
write(os.path.join(vm, "bot.py"), "v1\n")
write(os.path.join(vm, "state.json"), '{"n": 1}\n')
write(os.path.join(vm, "data/daily/2026-12.csv"), "t,date,close\nCCJ,2026-12-02,70\n")
write(os.path.join(vm, "data/vault/2026-12-01.jsonl"), '{"t": "headline"}\n')
write(os.path.join(vm, "data/social/2026-12.csv"), "x\n")
git(vm, "add", "-A")
git(vm, "add", "-f", "data/daily", "data/vault")  # tracked before the move, like the real repo
git(vm, "commit", "-qm", "c1")
git(vm, "push", "-q", "-u", "origin", "main")
seed = os.path.join(T, "seed")  # the private repo's main exists before the VM clones it (the chat session seeded it)
subprocess.run(["git", "clone", "-q", priv, seed], check=True, capture_output=True)
write(os.path.join(seed, "README.md"), "private\n")
git(seed, "add", "-A"); git(seed, "commit", "-qm", "seed"); git(seed, "branch", "-M", "main"); git(seed, "push", "-q", "-u", "origin", "main")

cfg = {"data_repo": {"url": priv, "path": vmdata, "key": "", "move": True, "not_before": "20:30"}}
st, alerts = {}, []
al = lambda k, t, b: alerts.append((k, t))
wed = dt.datetime(2026, 12, 2, 20, 0)
check(datarepo.migrate(st, wed, cfg, [], True, al, root=vm).startswith("waiting: after the evening jobs"), "waits until after the evening jobs")
busy = [{"pid": os.getpid(), "job": "officialdaily.py daily"}]
check(datarepo.migrate(st, wed.replace(minute=0, hour=21), cfg, busy, True, al, root=vm).startswith("waiting: officialdaily"),
      "waits while a job could be writing the price folders")
r = datarepo.migrate(st, wed.replace(hour=21, minute=5), cfg, [], True, al, root=vm)
check(r == "moved", f"moved ({r}, {st.get('data_repo')})")
check(os.path.islink(os.path.join(vm, "data/daily")) and os.path.islink(os.path.join(vm, "data/vault")), "the folders are links now")
check(open(os.path.join(vm, "data/daily/2026-12.csv")).read().startswith("t,date"), "the bot still reads data/daily through the link")
check(not git(vm, "ls-files", "data/daily")[1] and git(vm, "ls-files", "data/social")[1] == "data/social/2026-12.csv",
      "the public repo no longer tracks the price folders; the rest of data/ stays")
check("data/daily/2026-12.csv" in git(priv, "ls-tree", "-r", "--name-only", "main")[1], "the private repo has the files")
check(os.path.isdir(os.path.join(vm, ".moved")) and not git(vm, "status", "--porcelain", "--", ".moved")[1], "old folders kept, ignored")
# the VM's normal save: the links must never be committed
git(vm, "add", "-A", "--", "state.json", "data")
check(not git(vm, "ls-files", "data/daily")[1], "a save doesn't add the links")
git(vm, "commit", "-qm", "desk save"); git(vm, "push", "-q", "origin", "main")
check(datarepo.migrate(st, wed.replace(hour=22), cfg, [], True, al, root=vm) == "done", "the move runs once")
write(os.path.join(vm, "data/daily/2026-12.csv"), "t,date,close\nCCJ,2026-12-03,71\n")  # the bot writes through the link
check(datarepo.save(st, cfg, wed.replace(hour=22)) == 0 and "71" in git(priv, "show", "main:data/daily/2026-12.csv")[1],
      "new price data is saved to the private repo")

# the rewrite: guarded pulls, a planned rewrite resynced, the old history never comes back
check(syncguard.protect(vm) is True and syncguard.protect(vm) is False, "origin/main made forward-only (once)")
subprocess.run(["git", "clone", "-q", pub, admin], check=True, capture_output=True)
_, tree, _ = git(admin, "rev-parse", "HEAD^{tree}")
write(os.path.join(admin, ".history_rewrite.json"), json.dumps({"id": "test-rewrite", "old_tip": git(admin, "rev-parse", "HEAD")[1]}))
write(os.path.join(admin, "bot.py"), "v2\n")
git(admin, "add", "-A")
_, tree2, _ = git(admin, "write-tree")
_, root_c, _ = git(admin, "commit-tree", tree2, "-m", "rewritten root")
git(admin, "push", "-q", "-f", "origin", f"{root_c}:refs/heads/main")
write(os.path.join(vm, "state.json"), '{"n": 2}\n')  # the VM's newest state, not committed yet
r = subprocess.run(["git", "-C", vm, "pull", "-q", "--rebase", "--autostash", "-X", "theirs"], capture_output=True, text=True)
check(r.returncode != 0 and json.load(open(os.path.join(vm, "state.json")))["n"] == 2 and not os.path.isdir(os.path.join(vm, ".git", "rebase-merge")),
      "the start-up pull fails before touching anything")
r = subprocess.run(["git", "-C", vm, "pull", "-q", "--no-rebase", "--no-edit", "-X", "ours"], capture_output=True, text=True)
check(r.returncode != 0 and not git(vm, "log", "--oneline", "-1", "--merges")[1], "the merge fallback fails too: nothing merged")
res = syncguard.check(st, vm, wed.replace(hour=23), alert=al)
check(res == "resynced-code", f"a planned rewrite is resynced ({res}, {st.get('git_sync')})")
_, head, _ = git(vm, "rev-parse", "HEAD")
check(git(vm, "rev-parse", "HEAD^")[1] == root_c, "the VM's save sits on the new history")
check(json.loads(git(vm, "show", "HEAD:state.json")[1])["n"] == 2, "the VM's newest state is kept")
check(open(os.path.join(vm, "bot.py")).read() == "v2\n", "new code from the rewritten history is taken")
check(git(pub, "rev-parse", "main")[1] == head, "pushed")
check(not git(pub, "log", "--oneline", "main", "--", "data/daily")[1], "the old history (with the price files) doesn't come back")
check(os.path.islink(os.path.join(vm, "data/daily")), "the links survive the resync")
# after the resync, an ordinary update pulls normally again
write(os.path.join(admin, "bot.py"), "v3\n")
git(admin, "fetch", "-q", "origin"); git(admin, "reset", "-q", "--soft", "origin/main"); git(admin, "add", "-A"); git(admin, "commit", "-qm", "v3")
git(admin, "push", "-q", "origin", "HEAD:main")
check(syncguard.check(st, vm, wed.replace(hour=23, minute=30), alert=al) == "ok", "an ordinary update is just ok")
r = subprocess.run(["git", "-C", vm, "pull", "-q", "--rebase", "--autostash", "-X", "theirs"], capture_output=True, text=True)
check(r.returncode == 0 and open(os.path.join(vm, "bot.py")).read() == "v3\n", "and the normal pull takes it")
# an unannounced rewrite (no marker): no pull, no push, one alert
_, t3, _ = git(admin, "rev-parse", "HEAD^{tree}")
os.remove(os.path.join(admin, ".history_rewrite.json")); git(admin, "add", "-A")
_, t4, _ = git(admin, "write-tree")
_, rogue, _ = git(admin, "commit-tree", t4, "-m", "rogue root")
git(admin, "push", "-q", "-f", "origin", f"{rogue}:refs/heads/main")
n_alerts = len(alerts)
check(syncguard.check(st, vm, wed.replace(hour=23, minute=45), alert=al) == "blocked" and len(alerts) == n_alerts + 1, "unannounced: blocked, alerted")
check(syncguard.check(st, vm, wed.replace(hour=23, minute=50), alert=al) == "blocked" and len(alerts) == n_alerts + 1, "alerted once")

# a research session links its clone of the private repo
fresh, fresh_data = os.path.join(T, "fresh"), os.path.join(T, "fresh-data")
subprocess.run(["git", "clone", "-q", pub, fresh], check=True, capture_output=True)
subprocess.run(["git", "clone", "-q", priv, fresh_data], check=True, capture_output=True)
linked = datarepo.link(fresh_data, root=fresh)
check("data/daily" in linked and open(os.path.join(fresh, "data/daily/2026-12.csv")).read().count("CCJ") == 1, f"link() for research ({linked})")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
