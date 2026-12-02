# Pushing to the repo

Faudel, Nov 30 2026: "make tonight's timing the rule: no pushes while data jobs are running."

**Run `bash tests/run.sh` and `python3 pushcheck.py` before every code push.** The tests must end with `ALL PASSED`;
pushcheck exit 0 means go, exit 1 prints why to wait. (Faudel, Dec 1: ship only when all tests pass, outside market hours.)

## Which pushes count

A push restarts the bot when it changes the bot's code: any `.py` file outside `research/`, `config.json`,
`requirements.txt` or anything in `deploy/`. A restart ends every job the bot is running, and some can't be redone
(the after-close option chains only exist while the quotes are live). Research files, notes, docs and the bot's own
saves never restart it: those can be pushed any time.

## The rule for code pushes

1. Never from 9:25 AM to 4:05 PM New York time on trading days.
2. Never while the bot reports a data job running (`jobs_running` in `state.json`), or while an earlier push is still
   waiting to load (`restart_pending`).
3. The evening jobs usually run 3:45 to about 6:30 PM on trading days (option chains, candles, intraday, analyst news,
   insiders, public records). The usual windows are 6:30 to 8 PM and 6:30 to 9:25 AM.

## The bot's own safety net

The bot lists its jobs from the operating system every loop (`jobguard.py`): every Python process started in its folder
except itself. When new code arrives while a job runs, the restart waits and happens at the first loop after the last
job ends. A restart that had to wait never lands in market hours: it waits for 4:05 PM. Jobs are never killed for a
restart. If the wait passes 3 hours, Faudel gets one alert naming the jobs.

New code that breaks is rolled back by the bot itself (`bootguard.py`, Dec 1). A code version that ran 30 minutes with
2 clean cycles is the good one. A newer version that exits at start 3 times within 30 minutes, or whose first 3 cycles
all fail, gets every code file put back to the good version in one commit (`rollback: code back to ...`), pushed, logged
in `memory/changelog.json`, with one alert to Faudel. Before re-pushing a change that was rolled back, find out why it
broke: the same code pushed again is not rolled back a second time, it only alerts.
