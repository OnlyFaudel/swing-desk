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

## 2026-12-03 19:08, Thursday (weekday run)

- Price files: linked. Suite: 46 of 46 (feedparser had to be installed in the cloud copy first).
- Rollbacks: one since the last run, Dec 2 10:19 PM (code 0a001fc9: the Galápagos tick failed, and its error handler
  crashed on a name main() imported further down). A chat session fixed it the same night (eaa96446, running since
  11:26 PM) with tests/t64_loop_safety.py, which checks every function for that shape. Nothing left to do; it passes.
- Missed schedules (memory/improver_requests.json, 3 items, all false alarms, all closed in events_done.json):
  - Misses Review, Dec 3 5:30 PM: it had run and posted at 4:30. The clock read misses_view "day", a key nothing writes;
    the review's done mark is misses "day". It would have alerted every trading day. Fixed, tests/t66_clock_misses.py
    (commit 1879f0d).
  - Plant report, Dec 3 9:30 AM: the NRC page failed at 8:30, the hourly retry ran at 9:30:10, the report posted 9:31.
    The deadline was 9:30:00, on top of the retry. Now 9:45; a second failed try still alerts.
    tests/t67_plant_deadline.py (commit 8291b53).
  - Questioner, Dec 2 8:48 PM: the 8:06 PM run's mark landed just before a restart. Already fixed Dec 2 (t61). Dec 3: 7
    checks, no alert.
- Event cards: memory/improver_requests.json had no card items. The standing item due first (the Cleveland Fed nowcast,
  before the Dec 10 CPI card) shipped: events.py reads the page's month-over-month and year-over-year tables each
  evening, the CPI and PCE cards show the release month's number as "Expected", and every reading is kept in
  memory/cleveland_nowcast.json (the page has no history). Read Dec 3: November CPI -0.06% on the month, 3.73% on the
  year, core +0.21%; PCE +0.10%, core +0.27%. 12 new checks in tests/t50_events.py (commit fbdbe81).
  Not done: the surprise split (needs past nowcasts; queue imp-20261203-1). Not verified: the reader against the raw
  page. The cloud run only gets the page through the web reader, so the fixture carries the page's rows, not its HTML.
  Tonight's 8:15 PM run is the first real check; a CPI card is requested for it (research/events/requests.json). If
  "Cleveland Fed inflation nowcast" shows as down in memory/events.json tomorrow, fix the parser first.
  Claim checks: no memory/claim_checks.json yet. Events health: 14 of 14 sources ok. Expectations: 4 registered, under 20.
- Review:
  - Trades: none closed since Dec 1 (17 in all). Account $1,066.78 vs peak $1,069.16. Nothing new.
  - Misses: ASPI +87.3% over 5 sessions, not owned, third miss in 4 weeks: the misses review sent it to the Hunter.
  - Skipped setups: 83 captured, 0 graded; today 6 armed, 0 skipped (first day without a skip). The Nov 20 ones were
    due today (8 sessions). If still ungraded after Dec 4's review, look in misses.py.
  - Exits: 5 early sales (UUUU +16.1% and +13.4%, BWXT +13.9%, TLN +12.0%, CEG +11.5% since sold), all sold Nov 27, so
    one day. 30 exits failed Dec 1; no re-test without a second day (queue imp-20261203-2, benched).
  - Sizing: no tier change since Dec 2. Twin +1.67% vs our book +0.36% since Dec 1 (3 days, no twin trade closed).
  - Sources: EIA's keyed check failed at 6:26 PM (connection to api.eia.gov; EIA prices fine at 5:26 PM): one failure,
    watch. The licensing calendar couldn't read one permits.performance.gov page at 5:30 PM. Nothing to fix yet.
  - Agents: 257 calls. Graded right: Level 0 of 21, PM 0 of 12, Macro 1 of 19, Scout 6 of 21, Risk 4 of 15,
    Investigator 3 of 15. The new AI islands repeat the pattern (island_macro: "down" at 52% because it won't buy).
    The PM rewrite is on the bench; the others follow it (imp-20261202-5). AI spend $2.89 of $25 this month.
  - Playbook: nothing new.
- Tried against the luck bar: nothing tonight. The run went to three false alerts and the nowcast. No new trials.
- Wake test: 2 days of counts (Postmortem 647 checks, 0 wakes, no trade closed; Radar Scout 172 checks, 0 wakes).
  Weekend, with 4+ days.
- Next: check the nowcast reader against tonight's run; the surprise split's history (data request for the bot);
  PM rewrite on the bench; wake test on the weekend.

## 2026-12-04 19:08, Friday (weekday run)

- Price files: linked. Suite: 53 of 53 (the cloud copy needed requirements.txt installed first).
- Rollbacks: none since Dec 2. Open requests (memory/improver_requests.json): none, all 3 closed Dec 3.
- Found and fixed tonight (two commits, both pushed about 7:20 PM, outside market hours, pushcheck Go):
  1. **The event calendar had been saving over the desk's long-term memory since Dec 2** (commit ae4c9ec).
     events.py (Dec 2) writes memory/events.json; desk_memory kept its list of past events in the same file. From the
     calendar's first run (Dec 2, 8:15 PM) the 2,170-event list was gone and desk_memory.events() returned the calendar
     (a dict) to every reader. Found from one line in the failure log (Dec 4 2:38 AM, "string indices must be integers",
     desk_memory.py all_playbooks). What it broke, Dec 3 and Dec 4:
     - the evening memory job stopped at its first line: no outcome fills, peer filings, price events, discovery run
       (last run Dec 2 4:10 PM), playbook cards (built Dec 2 4:12 PM) or skip grading (65 skips, 0 graded);
     - the Level Analyst's call crashed while its context was built, every time. The scan's fallback armed each setup as
       "rules (agents off)": 63 arm decisions on 7 stocks in two sessions, 0 skips (Dec 1-2: 178 skips, 2 arms).
       3 filled, 3 hit their stops: UEC -1.9%, LEU -2.2%, CCJ -1.6%, -$3.45 (-$3.75 with realistic costs);
     - news reactions (the similar-past-events context), the 3:30 PM discovery-pattern check and the stock files read the
       same list. My Dec 3 note "first day without a skip" was this, and I didn't look into it then.
     Fix: the list lives in memory/desk_events.json, events() always returns a list, and the first read restores the last
     list the bot saved (public commit 587bb8a, Dec 2 8:06 PM, raw prices taken out) from
     research/improver/desk_events_20261202.json. The calendar keeps memory/events.json. Lost for good: events the desk
     would have added Dec 2 8:15 PM to Dec 4 (the news archive has the headlines). tests/t71_desk_events_file.py:
     14 checks, 8 fail without the fix.
  2. **A failed Level Analyst call never arms a setup** (commit 00884c4). A call that raises now leaves the setup
     unarmed, goes in the failure log (once per day and error kind) and on the stock's status line, and is asked again at
     the next scan. A resting setup armed as "rules (agents off)" is put to the analyst as soon as it is available, and
     its resting buy is canceled if the analyst skips it: 5 are resting now (UUUU, VST, TLN to Dec 9; NXE, LEU to
     Dec 10). With the agents really off (no key, budget spent) the rules still arm, as before.
     tests/t72_level_failsafe.py runs the real scan with the Dec 3-4 crash: 13 checks, 4 fail without the fix.
  No trials: both restore rules in force, neither changes one. Not verified: the restore on the VM. First check next
  run: memory/desk_events.json exists with 2,170+ events, state "discovery" run_at is Dec 5 or later (the Saturday
  10 AM session runs the memory job), the Level Analyst's lines in setup_log carry its reasons again on Monday, and the
  5 resting setups were judged.
- Event cards: the nowcast reader worked against the live page (Dec 3, 8:15 PM: memory/cleveland_nowcast.json has the
  day, November CPI -0.06% and core +0.21%, the numbers I read by hand), and the Dec 10 CPI card shows it as "Expected".
  14 of 14 sources ok. Expectations: 4 graded, Brier 0.192 (under 20). All 4 are Dec 3 events graded on the same basket
  move (+0.11%), so they are one day, not four bets: when the count reaches 20, count days (queue imp-20261204-3).
  Claim checks: no memory/claim_checks.json yet.
- Review:
  - Trades: 3 closed since Dec 3, all Patient Level, all armed without the analyst, all stopped (above). 20 trades in
    all. Account $1,049.98 vs peak $1,069.16 (-1.8%); today -$16.80, of which the 3 trades -$3.45 and the rest the
    S&P parking position (S&P -1.5% on the day).
  - Misses: ASPI +63.6% over 5 sessions, third miss in 4 weeks, with the Hunter. UUUU -7.4% today (2.6x usual), no
    cause found yet (the Radar keeps looking). Nothing new to test.
  - Skipped setups: 65 skips in memory/skip_grades.json, 0 graded. Grading runs inside the evening memory job, which
    was dead Dec 3-4 (fix 1). If the Nov 20 skips are still ungraded after Saturday's job, the cause is in misses.py.
  - Exits: nothing new (early Thanksgiving sales: still one day; benched until a second).
  - Sizing: no tier change. Twin -1.83% vs our book -1.23% since Dec 1 (worst day -3.4% vs -1.6%); the twin closed
    5 trades (2 of its own), no winner, -$19.55.
  - Sources: EIA's keyed check failed again at 6:36 PM (api.eia.gov connection, second evening running, both about
    6:30 PM; EIA prices then read "cooling"). Queue imp-20261204-2: find out whether it's our pacing or EIA's evenings.
  - Agents: the Level Analyst judged 0 setups in two sessions (every call crashed, fixes 1 and 2), and the agent clock
    still counted its wakes (9 and 6), so nothing alerted. AI spend $3.92 of $25 this month.
  - Playbook: cards not rebuilt since Dec 2 (fix 1). Nothing to re-test until they are.
- Tried against the luck bar: nothing tonight. The run went to the two fixes. No new trials.
- Wake test: 3 days of counts (Postmortem woke 3 times Dec 4 on the 3 closed trades; Radar Scout 0 wakes in 339
  checks). Weekend run.
- Next: check the restore and the analyst's return (above); a sweep for other files two modules save under one name
  (queue imp-20261204-1); the wake test; the EIA evening failures.
