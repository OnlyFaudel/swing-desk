"""Is it safe to push now? Run before every push from a chat session or a researcher: `python3 pushcheck.py`.

Faudel, Nov 30 2026: "make tonight's timing the rule: no pushes while data jobs are running." A push that changes the
bot's code (any .py outside research/, config.json, requirements.txt, deploy/) makes the bot restart when it pulls it,
and a restart ends the jobs it is running. Research files, notes and the bot's own saves never restart it, so they can be
pushed any time. Rules (PUSHING.md):
  1. no code push from 9:25 AM to 4:05 PM New York time on trading days;
  2. no code push while the bot reports a data job running (state.json "jobs_running", saved every 10 minutes from
     8 AM to 7 PM on weekdays and hourly otherwise), or while an earlier push is still waiting to load ("restart_pending");
  3. before the bot reports its jobs (code older than Nov 30 evening): not from 3:40 to 6:30 PM on trading days.
The bot itself also holds a restart until its jobs finish (jobguard.py), so a push that slips through never ends a job.

Exit code 0 = go (or nothing in the push restarts the bot), 1 = wait (the reason is printed). No yfinance, no network
beyond `git fetch`."""
import datetime as dt
import fnmatch
import json
import os
import re
import subprocess
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.abspath(__file__))
ET = ZoneInfo("America/New_York")
MARKET = (dt.time(9, 25), dt.time(16, 5))
OLD_EVENING = (dt.time(15, 40), dt.time(18, 30))


def git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)


def restarts_bot(path):
    """The same files run.py restarts for: '*.py' config.json requirements.txt deploy, never research/ or tests/."""
    if path.startswith(("research/", "tests/")):
        return False
    return path in ("config.json", "requirements.txt") or path.startswith("deploy/") or fnmatch.fnmatch(path, "*.py")


def holidays():
    try:
        return set(re.findall(r'"(\d{4}-\d{2}-\d{2})"', open(os.path.join(ROOT, "market.py")).read().split("HALF_DAYS")[0]))
    except Exception:
        return set()


def check(now=None, fetch=True, state=None, outgoing=None):
    """(go, lines)."""
    now = now or dt.datetime.now(ET)
    if fetch:
        git("fetch", "-q", "origin", "main")
    if outgoing is None:
        r = git("log", "FETCH_HEAD..HEAD", "--name-only", "--format=")
        outgoing = sorted({l.strip() for l in r.stdout.splitlines() if l.strip()})
    try:  # no raw prices in the public repo (Faudel, Dec 3): any outgoing file that has them stops the push
        import pricepublic
        bad = pricepublic.outgoing(ROOT, "FETCH_HEAD")
    except Exception as e:
        return False, [f"Stop: the price check couldn't run ({type(e).__name__}); fix it before pushing."]
    if bad:
        return False, ["Stop: raw prices in " + "; ".join(f"{h['path']} ({', '.join(h['why'])})" for h in bad[:6])
                       + ". Keep price data in the private repo (the data/ links) or show percentages."]
    code = [p for p in outgoing if restarts_bot(p)]
    if not code:
        return True, [f"Go: nothing in this push restarts the bot ({len(outgoing)} file(s), research/notes/data only)."]
    lines = [f"This push restarts the bot: {', '.join(code[:8])}{' ...' if len(code) > 8 else ''}"]
    trading = now.weekday() < 5 and str(now.date()) not in holidays()
    if trading and MARKET[0] <= now.time() < MARKET[1]:
        return False, lines + ["Wait: market hours (9:25 AM-4:05 PM on trading days). Push after 4:05 PM once the evening jobs are done."]
    if state is None:
        try:
            state = json.loads(git("show", "FETCH_HEAD:state.json").stdout or "{}")
        except Exception:
            state = {}
    jr = state.get("jobs_running")
    rp = state.get("restart_pending")
    if rp:
        return False, lines + [f"Wait: an earlier push is still waiting to load (since {rp.get('since')}, for "
                               f"{', '.join(rp.get('waiting_for') or [])})."]
    if jr is None:  # the bot doesn't report its jobs yet: the known evening window
        if trading and OLD_EVENING[0] <= now.time() < OLD_EVENING[1]:
            return False, lines + ["Wait: the evening data jobs run 3:45-6:30 PM (option chains, candles, records) and this "
                                   "copy of the bot doesn't report its jobs yet."]
        return True, lines + ["Go: outside the evening jobs window (the bot doesn't report its jobs yet)."]
    try:
        age = (now.replace(tzinfo=None) - dt.datetime.strptime(jr["at"], "%Y-%m-%d %H:%M")).total_seconds() / 60
    except Exception:
        age = 1e9
    if jr.get("jobs"):
        names = ", ".join(f"{j['job']} (since {j.get('since')})" for j in jr["jobs"])
        return False, lines + [f"Wait: data jobs running at the bot's last save ({jr['at']}): {names}."]
    if age > 75:
        return False, lines + [f"Wait: the bot's last save is {age:.0f} minutes old, so its jobs can't be seen. Check that it is running."]
    return True, lines + [f"Go: no data job running at the bot's last save ({jr['at']}, {age:.0f} min ago). If one started since, "
                          "the bot holds its restart until it ends."]


if __name__ == "__main__":
    ok, out = check(fetch="--no-fetch" not in sys.argv)
    print("\n".join(out))
    sys.exit(0 if ok else 1)
