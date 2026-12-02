"""Boot guard (bootguard.py): a new code version that keeps exiting at start, or whose first cycles all fail, is rolled
back to the last version that ran clean: one commit, pushed, logged in the change log, one alert. The good version itself
is never rolled back, a version is never rolled back twice, and nothing happens outside the VM's always-on service."""
import os, sys, json, subprocess, tempfile
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import bootguard as B

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


def sh(*a, cwd=None):
    return subprocess.run(a, cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


d0 = tempfile.mkdtemp()
remote, repo = os.path.join(d0, "remote.git"), os.path.join(d0, "desk")
sh("git", "init", "-q", "--bare", "-b", "main", remote)
sh("git", "clone", "-q", remote, repo)
for k, v in (("user.name", "desk"), ("user.email", "desk@example.com")):
    sh("git", "config", k, v, cwd=repo)


def write(path, text):
    os.makedirs(os.path.dirname(os.path.join(repo, path)) or repo, exist_ok=True)
    open(os.path.join(repo, path), "w").write(text)


def commit(msg):
    sh("git", "add", "-A", cwd=repo)
    sh("git", "commit", "-q", "-m", msg, cwd=repo)
    sh("git", "push", "-q", "origin", "HEAD:main", cwd=repo)
    return sh("git", "rev-parse", "HEAD", cwd=repo)


write("run.py", "print('v1')\n")
write("config.json", '{"v": 1}\n')
write("research/study.py", "x = 1\n")
good_sha = commit("v1")
B.ROOT, B.PATH, B.CHANGELOG = repo, os.path.join(repo, ".bootguard.json"), os.path.join(repo, "memory", "changelog.json")

# nothing happens outside the VM's always-on service
sys.argv = ["run.py", "once"]
os.environ.pop("AUTO_GIT", None)
check(B.boot(1000) is None and not os.path.exists(B.PATH), "not the always-on service: no notes, no action")
sys.argv = ["run.py", "daemon"]
os.environ["AUTO_GIT"] = "1"

# v1 runs 31 minutes with 2 clean cycles: good
t = 1_000_000
B.boot(t)
fp1 = B.RUN["fp"]
B.cycle(True, t + 60)
check(not (B.load().get("good") or {}).get("fp"), "not good after one cycle and one minute")
B.cycle(True, t + 31 * 60)
check(B.load()["good"]["fp"] == fp1 and B.load()["good"]["commit"] == good_sha, "good after 30 minutes and 2 clean cycles")

# the bot's own saves and research files don't change the code version
write("state.json", '{"x": 1}\n')
write("research/study.py", "x = 2\n")
commit("desk save")
check(B.fingerprint()[0] == fp1, "state saves and research files don't change the code version")

# v2 breaks at start: 3 quick exits -> rolled back on the 4th start
write("run.py", "raise SystemExit('v2 broken')\n")
write("newmod.py", "y = 2\n")
write("config.json", '{"v": 2}\n')
bad_sha = commit("v2: new module")
exits = []


class Exited(Exception):
    pass


real_exit = B.os._exit
B.os._exit = lambda code: (_ for _ in ()).throw(Exited(code))
try:
    os.environ["FAKE_TEST_TOKEN"] = "tg_FAKE_zz91bootguardvalue"
    T = t + 3600
    for i in range(3):
        B.boot(T + i * 25)
        d = B.load()
        d["last_crash"] = {"t": T + i * 25, "fp": B.RUN["fp"], "tb": B._scrub("Traceback: KeyError tg_FAKE_zz91bootguardvalue in run.py line 9")}
        B.save(d)
    check(open(os.path.join(repo, "run.py")).read() == "raise SystemExit('v2 broken')\n", "3 starts: not yet")
    try:
        B.boot(T + 80)
    except Exited as e:
        exits.append(e.args[0])
finally:
    B.os._exit = real_exit
check(exits == [0], "4th start in 30 minutes: rolled back, and exits so systemd starts the good code")
check(open(os.path.join(repo, "run.py")).read() == "print('v1')\n" and json.load(open(os.path.join(repo, "config.json")))["v"] == 1
      and not os.path.exists(os.path.join(repo, "newmod.py")), "every code file is back to v1 (a new module removed)")
check(open(os.path.join(repo, "research/study.py")).read() == "x = 2\n" and os.path.exists(os.path.join(repo, "state.json")),
      "research files and the bot's saves are left alone")
log = sh("git", "log", "-1", "--format=%s", cwd=repo)
check(log.startswith(f"rollback: code back to {good_sha[:8]}") and "exited at start 3 times" in log, "one commit says why: " + log)
check(sh("git", "rev-parse", "HEAD", cwd=repo) == sh("git", "--git-dir", remote, "rev-parse", "main"), "pushed")
d = B.load()
check(d["good"]["fp"] == fp1 and d["rolled"][-1]["from"] == bad_sha and "newmod.py" in d["rolled"][-1]["files"],
      "the rollback commit is the new good version (same code as v1); the record names the bad commit and files")
check("tg_FAKE_zz91bootguardvalue" not in json.dumps(d) and "<hidden>" in d["rolled"][-1]["error"], "the crash text is kept, keys hidden")
cl = json.load(open(B.CHANGELOG))["entries"]
check(cl[-1]["kind"] == "rolled_back" and bad_sha[:8] in cl[-1]["what"], "the change log has the rollback")

# v3: starts fine but its first 3 cycles all fail -> rolled back
write("run.py", "print('v3')\n")
commit("v3")
T2 = T + 7200
B.boot(T2)
r = [B.cycle(False, T2 + 60 * i, err="ZeroDivisionError in cycle") for i in (1, 2, 3)]
check(r == [None, None, "rollback"] and open(os.path.join(repo, "run.py")).read() == "print('v1')\n", "first 3 cycles fail: rolled back")

# v4: one clean cycle, then failures: not rolled back (it ran; something outside likely broke)
write("run.py", "print('v4')\n")
commit("v4")
T3 = T2 + 7200
B.boot(T3)
B.cycle(True, T3 + 60)
r = [B.cycle(False, T3 + 60 * i) for i in (2, 3, 4, 5)]
check(r == [None] * 4 and open(os.path.join(repo, "run.py")).read() == "print('v4')\n", "a version that ran a clean cycle isn't rolled back for later failures")

# the good version crash-looping is an outage: alert, no rollback
B.os._exit = lambda code: (_ for _ in ()).throw(Exited(code))
try:
    sh("git", "checkout", "-q", "HEAD~1", "--", "run.py", cwd=repo)
    commit("back to v1 code by hand")
    fpg = B.fingerprint()[0]
    check(fpg == fp1, "same code as v1 = the good version")
    T4 = T3 + 7200
    for i in range(5):
        B.boot(T4 + i * 25)
    check(True, "the good version starting 5 times in 2 minutes: no rollback, no exit")
    check(any(k.startswith(f"crashloop:{fp1}") for k in B.load()["alerts"]), "one alert instead")
finally:
    B.os._exit = real_exit

# a version already rolled back once and pushed again: not rolled back twice (no fight with a re-push)
write("run.py", "raise SystemExit('v2 broken')\n")
write("newmod.py", "y = 2\n")
write("config.json", '{"v": 2}\n')
commit("v2 again")
B.os._exit = lambda code: (_ for _ in ()).throw(Exited(code))
try:
    T5 = T4 + 7200
    for i in range(5):
        B.boot(T5 + i * 25)
    check(open(os.path.join(repo, "newmod.py")).read() == "y = 2\n" and any(k.startswith("crashloop:") for k in B.load()["alerts"]),
          "the same broken code pushed again: alert, not a second rollback")
finally:
    B.os._exit = real_exit

print("t43 OK" if ok else "t43 FAILED")
sys.exit(0 if ok else 1)
