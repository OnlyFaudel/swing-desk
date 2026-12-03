# Improver log

Newest last. Each run: time (New York), what was reviewed, ideas tried with their test numbers, what shipped, what failed,
what's next.

## 2026-12-01 20:05, set-up (chat session, before the first scheduled run)

- Built tonight: tests in the repo (tests/run.sh, 27 tests), the bot's own rollback (bootguard.py), the daily changelog
  (changelog.py, 9 PM), the aggressive twin (twin.py), conditions like now with a fixed press/back-off rule (moment.py) and
  the 8:45 PM pre-open post (preopen.py), weekly econometrics (econ.py) and world-brief grading (worldbrief.py).
- Licence news now closes calendar milestones (GLE Paducah was missed today; licenses.news_done).
- Tested: setups in deep sector drawdowns, 72 trials, not proven (difference t 2.27 vs bar 2.92). Leads: 246 pairs, only
  uranium group -> NXE next day counted, and it broke over the last year.
- Next: see next.json.

## 2026-12-02 19:25, Wednesday (first scheduled run, weekday)

- Rollbacks: none since the last run (memory/changelog.json: 5 entries, all "shipped"). Missed schedules: none alerted
  (agent_clock started 17:45 today, watchdog and rule_errors empty). Event requests: memory/improver_requests.json doesn't
  exist yet (events.py's first evening run is 8:15 PM); the three standing items (Cleveland Fed nowcast, EDGAR earnings
  days, EIA Electric Power Monthly history) are now queue items 6-8. Claim checks: no file yet.
- Note: Faudel raised the AI budget to $25 a month tonight (commit 24d5748); month to date $2.32.
- Review:
  - Trades: 17 closed since Nov 20, all winners in the last 12 (Thanksgiving run-up +1.7 to +10%, panic rebound +3.9/+6.0%,
    sharp drop +10.6 to +14.2%). Account $1,062.72 vs peak $1,064.73. Nothing new to test.
  - Misses: ASPI +51.9% today (+122.9% this week), not owned; one-off so far.
  - Skipped setups: Level Analyst skipped 7 names 9-13 times each today; 6 of 7 would never have filled, LEU would have hit
    its stop (skip saved money). 77 skips captured, 0 graded yet.
  - Exits: UUUU and CEG sold Nov 27, now +17.7% and +10.5%; tested Dec 1 (none of 30 trailing/split exits beat the rule).
    Nothing new.
  - Sizing: one tier change, year_end Earning -> New (9 bets, t 2.06 vs bar 2.64). Working as designed.
  - Sources: EIA, EIA prices, ERCOT keyed checks present; events health not yet written. Nothing new.
  - Agents: 240 calls, 123 graded; 52 graded calls gave inaction as their reason (gate closed, no order, nothing requires
    an exit, no edge): right 5 of 52 vs 13 of 71 for the rest. PM: 19 of its 21 calls are inaction or p under 0.6.
  - Playbook: nothing new.
- Tried: PM call rewrite (pm-v2-calls) put on the bench: calls only, decisions unchanged; takes over only if its
  probability score beats the live PM on 15+ new bets. The count difference isn't proven (by day t about 0.4, bar 2,
  one week), so the bench decides. Trial in agent_calls.
- Not tried tonight: wake test (one evening of agent_clock counts; weekend with 4+ days).
- Next: PM rewrite on the bench; Cleveland Fed nowcast before the next CPI card; wake test.
