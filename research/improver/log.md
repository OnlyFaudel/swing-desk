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

## 2026-12-05 19:08, Saturday (weekend run)

- Price files: linked. Suite: 53 of 53 at the start, 58 of 58 at the end (5 new tests).
- Rollbacks: none since Dec 2. Open requests (memory/improver_requests.json): none (the 3 from Dec 2-3 are closed).
  No memory/claim_checks.json yet. Events: 14 of 14 sources ok; 8 expectations registered, under 20.
- Friday's fix on the VM (queue imp-20261204-0): the desk memory is back (memory/desk_events.json 2,221 events;
  discovery ran Dec 5 10:24 AM; playbook cards rebuilt 10:26). Still to see on Monday: the Level Analyst's own reasons
  in setup_log.
- Correction to my Dec 3-4 notes: skips are graded inside the 4:30 PM misses review, not the memory job, and only
  12 calendar days on. The first ones (Nov 23) are due Monday Dec 7; nothing was broken. Run by hand tonight: of the
  5 Nov 23 skips, 4 would have filled and all 4 hit their stops (-1.59%). One day so far.
- Shipped tonight (5 commits, pushed 7:29 PM, pushcheck Go, no data job running):
  1. **A Level Analyst answer with no decision never arms a setup** (d11203a). A cut-off or unreadable answer fell
     through to ARM with an empty reason. tests/t74_level_no_decision.py, 17 checks, 13 fail without it.
  2. **The trial ledger can't be wiped by one bad read** (a7a68de). Three of its four writers started from an empty
     ledger on any read error and saved it: all 204 families gone, every luck bar down to 2. It hasn't happened.
     Now one safe writer (trialbox). tests/t76_ledger_safe.py, 13 checks.
  3. **Test: one file, one writer** (e57a91b). 105 save paths read from the source; no file with two writers of
     different shapes is left. tests/t73_one_writer.py, 9 checks. Closes the sweep (imp-20261204-1) except
     aiislands.py and islands.py, which were only searched, not read (imp-20261205-3).
  4. **Wake test decided** (4a7ffa4), family agent_wakes, 13 alternatives, bar 2.27. Radar Scout: its trigger fired
     0 times in 18 sessions (Nov 10-Dec 4). It watched only our 10 stocks with a bar above the misses review's, so
     nobody looked up ASPI's +19%, +20%, +52% days or NNE's -14%, and the review said "the Radar keeps looking" at
     UUUU's -7.4% when it never had. Lower bars on our 10 add 2 to 8 look-ups, mostly days with news; the same bar
     on OKLO, SMR, NNE, LTBR, ASPI adds 4 nobody explained. Nothing clears a bar on 18 sessions, so decided on cost
     (about 4 cents a look-up, inside the 3-a-day cap): the 4:20 PM sweep covers those 5 as well, our own stocks
     first, and the misses review hands its unexplained surprises to the Radar for the next sweep. Postmortem:
     19 of 20 closed trades got one in the same cycle; a schedule adds nothing; trigger kept. The one miss (a banked
     jump with no buy-back, UUUU +$16.09 Nov 27) is queued (imp-20261205-2). tests/t75_radar_wider.py, 23 checks.
     Not verified: a live look-up on a related name; Monday's sweep is the first.
  5. **Playbook cards are graded against the group** (18b0a5d). 95 "card broke" lines for Nov 8-27, 93 pointing the
     way the whole group went; average miss 9.9 points raw, 3.6 with the other nine names taken out. Old rule on the
     desk's real events: 103 of 277 broken; new: 43. tests/t77_card_vs_group.py, 10 checks, 5 fail without it.
- Tested against the luck bar (4 ideas, 46 variants):
  - Leader and followers (round 152, 11 variants, bar 2.19): **failed**. Best +0.44% t 2.15, only in 2016-20
    (+0.92%); -0.09% since 2021; -0.31% with a one-cent spread; the independent check disagrees.
  - Bigger swingers (round 153, 8 variants, simulator, bar 2.04): **failed**. Highest-beta swap -0.13 account points
    per signal day (t -1.5, both halves negative); account 12.1% a year vs 17.0%, worst drop -19.4% vs -18.0%.
  - Data audit (round 154): analyst actions (8, bar 2.04, best t 1.66) and headline bursts (6, all negative):
    **benched**. Table: 13 datasets; the vault and option chains are too new to test.
  - Catch-up (round 155, 13 variants, bar 2.26): bought at the next open, nothing (t 0.26 to 1.38). Lag of 5+
    points read at 3:45 PM, bought at the close, sold at the next close: +1.03% t 2.62, halves +1.15% / +0.81%,
    136 days, 10 of 11 years up. **Passed the first bar only, not shipped**: since 2021 alone t 1.4, UEC and NXE
    carry it (CCJ +0.13% on 51 of the days), 0.5% more cost gives t 1.35, worst day -13.8%, the check with LEU in
    the group is t 1.97, the power names show nothing. The simulator is next (imp-20261205-1).
- Review:
  - Trades: none since Dec 4 (20 in all). Account $1,049.98 vs peak $1,069.16.
  - Misses: ASPI and NNE now fall inside the Radar's sweep (above).
  - Skipped setups: 65 skips, 0 graded; first grades Monday (above).
  - Exits: nothing new.
  - Sizing: no tier change. Twin -1.83% vs our book -1.23% since Dec 1.
  - Sources: EIA's keyed check passed at 6:31 PM tonight after two evening failures; GDELT cooling down after 38
    failures in 24 hours (HTTP 429). Queue imp-20261204-2 stays open.
  - Agents: 280 calls, 159 graded, 22 right. Level Analyst 46 of 49 calls "down", 0 of 30 right, all from the week of
    Nov 23-27: its call rewrite (level-v2-calls) went on the bench beside the PM's, calls only (1 trial, agent_calls).
  - Playbook: the card grading fix (above). No card re-tested tonight.
- Not done: the playbook's thin cards were not re-tested; the catch-up simulator run; the delegated tests' code
  (rounds 152-154) was not re-read line by line, only their result files against the numbers reported.
- Next: catch-up through the simulator; Monday's checks (analyst reasons, the wider sweep, the card-break count,
  first skip grades); the Postmortem's banked-jump miss.

## 2026-12-08 19:07, Tuesday (weekday run; first run since my task was paused Dec 6-7)

- Price files: linked. Suite: ALL PASSED 72 (the run needed requirements.txt installed first; 22 tests failed on a
  missing feedparser before that, not on the code). Pushcheck Go.
- Rollbacks: none since Dec 5 (memory/changelog.json: 7 starts, Dec 5-8, no rollback). Agent and job misses: none open.
  Claim checks: 2 posts (Dec 5), 2 claims marked unverified, nobody went along; no candidate needed.
- **Shipped: earnings cards test each company on its own results days** (0490d7a). The open request (UEC's Dec 10 card,
  "only 0 past releases") came from past_days reading the shared seed file, which has no per-company days, while
  memory/earnings_dates.json held 3-24 results filings per company. Now: the company's own filings (8-K 2.02,
  10-Q/10-K, results 6-Ks, one per release), the company measured first, every group from the close before to the
  close after (release times aren't on file), other days without overlapping windows, the bar counting each company.
  UEC Dec 10: 9 days, -0.94% avg, typical move 2.96% vs 3.61%, verdict NOTHING (t -0.66, bar 3.06). 13 companies, 26
  tests: none on direction; LEU on size (11.8% vs 3.8%, t 4.32, 15 days since 2023; queued imp-20261208-2). Card
  re-requested for tonight's 8:15 PM run. tests/t50_events.py, 10 new checks, fail on the old code.
- **Found: non-trading days read as 0% returns.** TLN's file has a $14 close at volume 0 on 1,902 days (taken private
  Dec 2016, relisted July 2024); 73 of 676 tickers have such days (SIM 769, NIO 611, ADPT 532, DO 486). No fake jump
  at the relisting (ret starts clean), but the power producers' group carried a flat member for 7 years. Left out of
  the event cards tonight; the central fix (officialdaily.load) moves every baseline, so it is queued first
  (imp-20261208-1) with the simulator rerun.
- Review:
  - Trades: none since Dec 4 (20 in all). Account $1,049.99 vs peak $1,069.16.
  - Misses: ASPI +14.9% today, +78% this week, third miss in four weeks; the misses review sent it to the Hunter.
    BWXT sold early on Thanksgiving, +13.4% since: already tested Dec 1 (30 exit rules, none better).
  - Skipped setups: 18 graded (Nov 20-24): 13 Level skips that would have filled all hit their stops (-1.59% each),
    3 armed ones too. Three days, one falling week: no test yet, it counts toward the skip grade (imp-20261201-2).
  - Exits: nothing new.
  - Sizing: no tier change (panic_rebound New, 61 bets, t 2.45). Twin -1.78% vs our book -1.22% since Dec 1.
  - Sources: events 0 sources down; event trials 117, bar 3.09. Spend $6.64 this month.
  - Agents: no new graded run read tonight (callskill.py's first read Dec 8: right 21% vs 25% base rate).
  - Playbook: nothing re-tested tonight.
- Not done: the catch-up simulator run (imp-20261205-1), no breeding child (the earnings feature isn't a
  pattern_lab feature yet).
- Next: volume-0 days in officialdaily.load + simulator rerun; catch-up through the simulator; LEU into results.

## 2026-12-09 19:07, Wednesday (weekday run)

- Price files: linked. Suite: ALL PASSED 75 (after installing requirements.txt again: 26 tests failed on a missing
  feedparser first, not on the code). Pushcheck Go.
- Rollbacks: none since Dec 8 (memory/changelog.json last entry Dec 8 20:05, a start). Event, schedule and job requests:
  none open (all 4 recent keys in events_done.json).
- **Shipped: no-trade days (volume 0) leave officialdaily.load** (8ae4a8164add, imp-20261208-1). First try, the plain mask
  (drop stock rows with volume 0 for every field but volume, outside series kept), **failed**: simulator on today's data
  (pickles rebuilt with --force; a first rerun silently reused the cached pickles and came out identical) left 2023-26
  and every worst drop identical but lifted 2019-22 from 40.0% to 45.1% a year at today's sizes, all from one fake
  trade: an EXE (old Chesapeake) panic buy on 2020-06-26 held 157 days across the bankruptcy gap that booked +279% on
  2021-02-10, the new shares' first day chained to the stale price. Second version also leaves out the first return
  after more than 5 no-trade sessions (DARK_MAX): today's sizes 40.4% -> 39.7% a year (2019-22 40.0 -> 38.8, 2023-26
  unchanged), approved sizes 18.4 -> 18.3, every worst drop unchanged. A correction, not an edge, so it ships though
  the history gets slightly worse; no trials. Test t94 (8 checks; on the old code 4 fail and the DARK_MAX check stops
  it). Our 84: TLN 1,902 days, EXE 156, OKLO 28, VRT 22, LEU 2; none in 2026, so live rules on our names don't change.
  Still blind: a position held into a delisting is booked at its last traded price (EXE now -0.2%; the old shares were
  cancelled). Queued as imp-20261209-1.
- Review:
  - Trades: none closed since Dec 4 (20 in all). Account $1,051.94 vs peak $1,069.16.
  - Misses: MOD +22.7% today (6.9x its usual move, +75% this week), third such miss in four weeks; the misses review
    sent it to the Hunter. BWXT +16.6% and VST +12.1% since the Thanksgiving sales: tested Dec 1, nothing new.
  - Skipped setups: none logged today.
  - Exits: nothing new.
  - Sizing: no tier change (panic_rebound New, 61 bets, t 2.45, bar 3.03). Twin -0.61% vs our book -1.04% since Dec 1.
  - Sources: the event calendar's last build is Dec 8 (tonight's 8:15 PM run is after this one). AI spend $7.30 of $17
    this month.
  - Agents: not read tonight.
  - Playbook: nothing re-tested.
- Not done: catch-up through the simulator (imp-20261205-1); LEU results days (imp-20261208-2); no breeding child.
- Next: catch-up through the simulator (imp-20261205-1); dark holdings in the simulator (imp-20261209-1).

## 2026-12-10 19:07, Thursday (weekday run)

- Price files: linked. Pickles rebuilt with round64_data_official.py --force before every simulator run.
- Rollbacks: none since Dec 9 (last entry Dec 9 20:06, a start). Event, schedule and job requests: none open.
  Claim checks: still the 2 from Dec 5, nobody went along; no candidate needed.
- **Shipped: the simulator closes a lot whose stock stops trading** (imp-20261209-1, ac4737186a5e). Over the whole
  history exactly one simulator trade is held through a dark stretch: EXE's (old Chesapeake) panic buy of 2020-06-26,
  156 of 157 sessions dark, booked -0.2% and marked at its entry price all the while. Now a lot whose stock hasn't
  traded for more than DARK_MAX (5) sessions is closed at its last traded price less DARK_LOSS (90%); the real
  value of the cancelled shares can't be seen in the files. Today's sizes 39.7 -> 38.7% a year (2019-22 38.8 -> 36.7,
  2023-26 unchanged), approved sizes 18.3 -> 18.0, every worst drop unchanged; sensitivity: -50% gives 39.5, -100%
  38.5. Over the 0.5-point line the item set, so it ships. A correction, not an edge: no trials. earned_sizing.json
  and earned_records.json rebuilt (the panic record now holds that -90% bet). Test t96 (7 checks, made-up history:
  a CCJ panic buy that goes dark 8 sessions); on the old file it fails, with DARK_LOSS off 4 checks fail. The
  simulator's pickle folders can now be pointed elsewhere (ES_SZ_DIR, ES_WIDE_DIR; defaults unchanged).
- Found on the way: the panic rule bought EXE 11 times from January to June 2020, the last the session before it
  went dark (-27, -17, +38, -15, -1, +52, -40, +24, +16, -39, then the -90%). Queued a distress filter known on the
  day (imp-20261210-1).
- Review:
  - Trades: LEU patient_level bought Dec 9 11:57 at $76.13, stopped Dec 10 13:45 at $74.89 (-1.63%, -$0.90 after
    costs). 21 trades in all; account $1,042.58 vs peak $1,069.16.
  - Misses: MOD +70.9% over 5 sessions and ASPI +15.0% (third repeat in 4 weeks, with the Hunter); CCJ -5.0% with no
    cause on file went to the Radar Scout.
  - Skipped setups: 50 patient_level lines today (NXE 13, VST 8, UUUU 7, TLN 7...); the level buys are paused while
    the basket is under its 10-day average (-2.8%).
  - Exits: patient_level is 0 for 5 (avg -1.49%, all stops within 1-2 days); thanksgiving 9 of 10, panic 3 of 3,
    sharp 3 of 3. Queued imp-20261210-2 (too few bets to test tonight).
  - Sizing: no tier change (panic_rebound New, 61 bets, t 2.45, bar 3.03). Twin -5.01% vs our book -1.92% since Dec 1.
  - Sources: the event calendar's last build is Dec 9 (tonight's 8:15 PM run comes after this one).
  - Spend: $8.05 this month, $12.34 of the $29.50 prepaid credit (budget_total_usd). At December's pace (about $0.80
    a day) the credit runs out around Dec 31; the monthly cap ($25) is not the binding one. Adding credit is
    Faudel's call (real money): flagged in the run summary.
  - Agents: graded calls still lean "down" into a rising group: PM 0 of 22 right, Level 2 of 48, Macro 2 of 28,
    Investigator 5 of 26 (imp-20261202-4 and -5 already cover it; nothing new to ship tonight).
  - Playbook: nothing re-tested.
- Not done: catch-up through the simulator (imp-20261205-1, needs a 3:45 PM read in the daily simulator); LEU results
  days (imp-20261208-2); no breeding child.
- Next: catch-up through the simulator; the panic rule's distress filter; patient_level's record.

## 2026-12-11 19:07, Friday (weekday run)

- Price files: linked (tests needed `pip install -r requirements.txt` first in this container; then ALL PASSED 78).
- Rollbacks: none since Dec 10 (bot entries Dec 10 19:12, Dec 11 18:55 and 18:58 are starts). Event, schedule and
  job requests: none open. Claim checks: nothing new since Dec 5.
- **Tested, no change: Patient Level buys, 0 for 5 live** (imp-20261210-2, round 161). The live engine (round 147's
  copy, official hourly bars from 15-minute candles, core 10, 0.1% costs) against riding the field, t by fill day:
  2016-20 2,729 trades, edge +0.43%/trade t 5.48 (picking t 5.17, timing t 2.08); 2021-26 4,075 trades, edge +0.33%
  t 4.29 (timing t 3.79, picking only t 1.63). Independent check, close to close so the touch-filled limit price
  can't help: +0.26% t 3.66 and +0.30% t 3.74, bar 2.80. In 2016-20 the in-bar fill gives +0.16% a trade (t 3.72),
  which a live limit order may not get; in 2021-26 it is nothing (t 0.74). Live 0 of 5 has p 0.11 at its 35% win
  rate: not evidence the rule broke. Not modelled: the volume filter, the basket gate, the 3:30 PM cutoff. 1 trial.
- Found: Patient levels' sizing has history_bets 0 (the daily simulator has no hourly level buys), so the setup with
  the strongest tested edge over its field sits at 1/4 size by default. Queued imp-20261211-1 (needs the level buys in
  a whole-account run before any size change).
- Honest note on yesterday's ship: booking EXE's dark lot at -90% made that week -33.7% and dropped panic_rebound's
  sizing t from 2.45 to 1.86 (2.72 without that week). The tier is New either way (bar 3.03), so no size changed;
  the -90% is an assumption (old Chesapeake shares were cancelled), sensitivity in the Dec 10 entry.
- Review:
  - Trades: none closed today; 21 in all. Account $1,041.57 vs peak $1,069.16. No open positions.
  - Misses: MOD +77% over 5 sessions (third in 4 weeks, with the Hunter); AVGO +8.7% and META one-offs, watched.
  - Skipped setups: none logged today.
  - Exits: nothing new (patient_level stops covered above).
  - Sizing: no tier change; ai_power Best (t 3.76, bar 3.02), the rest New. Twin -5.8% vs our book -2.03% since
    Dec 1 (twin won 0 of 2 weeks).
  - Sources: event calendar last built Dec 10 (tonight's 8:15 PM run is after this one); watchdog only the old Dec 3
    Plant report miss.
  - Spend: $9.44 this month, $13.73 of the $29.50 prepaid credit; still on course to run out around month end (flagged
    Dec 10; Faudel's call).
  - Agents: not read tonight. Playbook: nothing re-tested.
- Not done: catch-up through the simulator (imp-20261205-1); EXE distress filter (imp-20261210-1); LEU results days
  (imp-20261208-2); no breeding child.
- Next: catch-up through the simulator; the panic rule's distress filter; patient levels into a whole-account run.

## 2026-12-12 19:07, Saturday (weekend run)

- Price files: linked. Rollbacks: none since Dec 11 (bot entries Dec 11 18:55, 18:58 and Dec 12 10:38 are starts).
  Event, schedule and job requests: none open (all keys in events_done.json). Claim checks: nothing new since Dec 5.
  Watchdog: only the old Dec 3 Plant report miss; rule_errors empty.
- **Failed: distress filter for the panic rule** (imp-20261210-1, round 164, 6 trials, bar 3.03). Every panic signal
  2017-26 graded as the live rule trades it (close buy, +10% close or day 6, dark lots -90%, 0.2% costs), 84-name panic
  universe. Skipping stocks already 60/70/80%+ under their 252-session high removes the BEST buys: at 80%, 34 removed
  trades averaged +10.1% vs +3.4% for the 1,101 kept, positive in both halves; independent check on 700 wide big
  stocks: removed 67 trades +7.1% (t 4.1) vs kept +1.1%. EXE's 2020 buys were mostly big winners (+91%, +99%, +30%)
  until the last two went dark. Deeply beaten stocks rebound hardest; the bankruptcy tail is rare (EXE, once in 10
  years). No change; the -90% dark booking already prices it.
- **Failed: catch-up at the close through the whole-account simulator** (imp-20261205-1, round 165, 2 trials, catch_up
  N 15, bar 2.33). Round 155's edge lived in sub-$3 shares: 81 of 156 laggard signals were DNN, UEC, NXE or UUUU under
  $3 or thin (the simulator's $3 / $5M filter). Tradeable trades: 56, +0.16% (t 0.28), without UEC and NXE -0.05%.
  Live sizing + catch-up 10%: 2016-20 13.84%/yr worst -17.7% vs 13.99% / -17.2%; 2021-26 18.73% vs 18.57%, same worst
  drop. Worse in one half: not built. Added a hook for rules under test to the simulator (S["extra"]), checked in t96.
- **Data audit: short interest benched** (round 166, 2 trials, new family short_interest, bar 2.0). 27 stocks x 26
  settlements, counted 9 sessions after settlement: rank corr with the next 10 sessions net of the same stocks -0.05
  (t -0.99) for the change in shares short, -0.04 (t -0.77) for days to cover. Single period, 13 months: retest after
  the FINRA backfill. Option chains and the vault still too new; 8-K item numbers not saved yet.
- Review:
  - Trades: none since Dec 10 (21 in all). Account $1,041.44 since Nov 20 (+4.1%, worst -2.4%) vs 1x S&P -1.5%.
  - Misses: Friday's MOD +77% over 5 sessions (third in 4 weeks) went to the Hunter, who found missed movers are the
    definition's base rate (Dec 12, 2 variants rejected); AVGO and META one-offs.
  - Skipped setups: level buys still PAUSED (basket -5.5% under its 10-day average on the last log line).
  - Exits: nothing new.
  - Sizing: all New except ai_power; panic_rebound 60 bets t 1.86 vs bar 3.03. Twin -5.8% vs our book -2.03% since Dec 1
    (twin 0 of 2 weeks, 12% win rate).
  - Sources: event calendar built Dec 11; next week PPI Tue 8:30, bill auctions Mon.
  - Spend: $9.87 this month, $14.16 of the $29.50 prepaid credit (flagged Dec 10; Faudel's call).
  - Agents: Level 2 right of 50 graded calls, Scout 13 of 46; candidates for PM (Dec 2) and Level (Dec 5) are already on
    the bench (imp-20261202-4/5). No new candidate tonight.
  - Playbook: 337 card-stock pairs, 49 thin; 78 non-thin pairs went the other way in 2026 (e.g. restart and supply_cut
    on CCJ, DNN, LEU, NXE). Cards are context only; not re-tested tonight.
- **Benched: cutting size into results days** (imp-20261208-2, round 167, 1 trial, event_cards). Of 160 simulator
  trades in our 10 names with known results dates, 10 held through a results day: +12.4% avg, 9 won (LEU Nov 2025
  -19.0%), vs +3.0% for the other 150; skipping them would have cost about $624 of simulated gains. Tiny and one half
  (7 buy days, 2024-26; 2016-20 has 3 dates): retest when 8-K item 2.02 dates back to 2016 are saved (imp-20261205-4).
- Not done: patient levels into a whole-account run (imp-20261211-1); CPI/PCE surprise split (imp-20261203-1); no
  breeding child (nothing new to breed around).
- Next: patient levels' history into sizing; the CPI and PCE surprise split before January's CPI; the EDGAR 8-K dates.

## 2026-12-13 19:07, Sunday (weekend run)

- Price files: linked. Rollbacks: none since Dec 12 (bot entries are starts only). Event, schedule and job requests:
  none open (all keys in events_done.json). Claim checks: nothing new since Dec 5. Watchdog: only the old Dec 3 Plant
  report miss; rule_errors empty.
- **Benched: Patient Levels' history into sizing** (imp-20261211-1, round 169, 3 trials, patient_levels N 44, bar 2.74).
  3,806 hourly level trades 2016-26 (core 10, live engine, now with the live basket gate and volume filter: 36,951 armings
  stopped by the gate, 4,084 by the volume filter) run through the whole-account simulator at their own fill and exit
  prices (new hook, checked in t96). Trades alone: +0.47% avg, t 6.72 by day (2016-20 t 5.62, 2021-26 t 4.31). In the
  account at 0.2% round trip with the live tiers: 2016-20 14.25%/yr worst -17.15% vs 13.99 / -17.24; 2021-26 19.58 / -9.29
  vs 18.57 / -10.05; weekly record 395 bets +0.35% t 3.30 (it would sit at Proven/Best). Holds without LEU (t 3.38) and
  with a fill that must trade 0.1% through the limit (t 3.15). But it turns on cost: at 0.4% round trip the record is
  t 1.45 and both halves' return falls; with the stricter fill at 0.3%, t 2.27 (under the bar) and 2021-26 17.62% vs
  18.17%. 2016-20's record alone is t 1.05 (128 bets), and the 4 live level trades paid 0.09-0.30 pt more than their
  paper P&L. Not shipped: sizing it up 3-4x on an edge that one realistic cost assumption erases is not proof. Queued
  imp-20261213-3: measure the real cost from 20 live level trades, then rerun round 169.
- Review:
  - Trades: none closed since Dec 10 (21 in all). Account $1,041.57 vs peak $1,069.16. Open: panic UUUU and LEU (Dec 10,
    out Dec 18), sharp drop LEU, NNE (out Dec 21), SMR (Dec 22).
  - Misses: no new review since Friday's (MOD +77%, with the Hunter; AVGO and META one-offs).
  - Skipped setups: level buys still PAUSED on Friday (NXE 15:16 setup paused by the basket gate).
  - Exits: nothing new.
  - Sizing: all New except ai_power; panic t 2.45 vs bar 3.03, sharp drop t 2.30 vs 2.88. Twin -5.8% vs our book -2.03%
    since Dec 1 (0 of 2 weeks).
  - Sources: event calendar built Dec 12; next: bill auctions Mon 11:30, PPI Tue 8:30.
  - Spend: $10.21 this month, $14.50 of the $29.50 prepaid credit (flagged Dec 10; Faudel's call).
  - Agents: no new graded calls read tonight; candidates for PM and Level still on the bench.
  - Playbook: not re-tested tonight.
- Not done (time): data audit dataset this weekend (short interest done Saturday); the CPI/PCE surprise split (before
  January's CPI); no breeding child (nothing new to breed around).
- Next: CPI and PCE surprise split; the EDGAR 8-K dates data request; EIA Electric Power Monthly history.

## 2026-12-14 19:07, Monday

- Price files: linked. Rollbacks: none since Dec 13 (bot entries are starts only; last new code Dec 12). Event, schedule
  and job requests: none open (all keys in events_done.json). Watchdog and rule_errors empty. Claim checks: nothing new.
- **Shipped: the nowcast read keeps the page's data addresses** (imp-20261203-1, a build, no trial). The Cleveland Fed's
  page and user guide link no download: past nowcasts exist only in the page's chart, which loads them from addresses
  written in the page. The evening read (same fetch, once a day) now keeps those addresses in
  memory/cleveland_nowcast.json "links". t50 fails without it; suite ALL PASSED 78.
- **Finding: data requests are a dead letter.** Nothing on the VM acts on requests written in next.json (only preopen.py
  reads it, to show the top items). The Dec 4 "save the nowcast page" request sat 10 days; the FINRA/8-K requests
  (imp-20261205-4) and econ.py's ERCOT request are in the same state. Queued imp-20261214-1: a request file the VM works.
- Review:
  - Trades: 22 closed (1 new): UUUU panic_rebound in Dec 10 15:31 at 5.29, banked the jump at 5.61 today 9:44, +6.09%
    (realistic +$0.56 on $9.77). Last 3 Patient Level trades all stopped out (-2.16, -1.64, -1.63).
  - Misses: MOD +33.8% over 5 sessions (with the Hunter, base rate per Dec 12); PCG +6.2% one-off; BWXT level setup
    skipped 10x by the basket pause, would have closed +1.2% (one day; the gate has rounds 86/104/120/137 behind it).
  - Skipped setups: level buys still paused (NXE, UUUU, BWXT, VST, TLN setups at 15:15).
  - Exits: the banked jump worked on UUUU; nothing new to test.
  - Sizing: all New except ai_power; panic_rebound 60 bets t 1.86 vs bar 3.05. Twin -4.83% vs our book -1.92% since
    Dec 1 (1 of 3 weeks, win rate 22%).
  - Sources: Cleveland nowcast read daily (11 days on file); data-request channel broken (above).
  - Spend: $11.04 this month (total $15.33).
  - Agents and playbook: nothing new tonight.
- Not done (time): the cost check for Patient Levels needs 20 live trades (has 5); no breeding child.
- Next: read the nowcast page's links after tonight's 8:15 PM run and build the split; the data-request reader.

## 2026-12-15 19:07, Tuesday

- Price files: linked. Rollbacks: none since Dec 14 (bot entries are starts only; last new code Dec 14 20:04). Event,
  schedule and job requests: none open (all keys in events_done.json). Watchdog and rule_errors empty. Claim checks:
  nothing new.
- **Shipped: the CPI and PCE surprise split** (imp-20261203-1, d8baf01, 6 trials in event_cards). Last night's read kept
  the chart addresses the Cleveland Fed page references; one is nowcast_month.json, every business day's nowcast for every
  month since 2013-07 with the actual at its release. The evening read now fetches it (raw copies on the VM's disk in
  bigdata/, ~7 MB each, a new dated copy only when it changes) and parses it into memory/cleveland_nowcast.json
  "history": the last nowcast before each release and the actual. CPI and PCE past days carry the core surprise, so the
  cards' existing split runs. On the file: core CPI hotter than nowcast, uranium miners -0.76% vs +0.63% when cooler,
  t -2.63 (2016-20 -0.85, 2021-26 -2.89, same direction), power producers t -1.57, S&P -1.28; PCE nothing (|t| <= 1.58).
  Under the event_cards bar (~3.2): card context, no trade. Caveat: the chart's past values are taken as real-time
  readings (the Cleveland Fed's 2023 commentary describes them as such; not checked line by line).
  How I saw the file: the web reader declined it (it saw no reference in the rendered page), but t50 run outside the
  suite called card_for without its fake fetch, so the code read the real page and fetched the file it references. That
  leak is fixed (the test passes its fake; inside run.sh the dead proxy hid it). I only read the format from that copy.
- **Finding: the CPI seed has 7 non-release days.** 130 of the seed's 137 CPI days (2016 on) match the nowcast chart's
  release days; the other 7 are all early February (2017-02-13 ... 2024-02-09), likely BLS seasonal-factor revision
  vintages in ALFRED. PCE has 2 unmatched (2018-12-21, 2025-12-23). Queued imp-20261215-1.
- Review:
  - Trades: none closed today (22 in all). Account $1,039.70 vs peak $1,069.16.
  - Misses: MOD +23.8% over 5 sessions (third in 4 weeks, with the Hunter); ORCL +9.9% and IRM +4.6% one-offs.
  - Skipped setups: none logged today.
  - Exits: nothing new.
  - Sizing: all New except ai_power; panic_rebound 60 bets t 1.86 vs bar 3.05. Twin -6.98% vs our book -2.19% since Dec 1
    (0 of 3 weeks, win rate 22%).
  - Sources: nowcast chart now read; the data-request channel is still a dead letter (imp-20261214-1, top of the queue).
  - Spend: $12.13 this month, $16.42 in all against the $17 budget (Faudel's call; flagged Dec 10).
  - Agents and playbook: nothing new tonight.
- Next: the data-request reader; the CPI seed's February days; EIA Electric Power Monthly history.

## 2026-12-16 19:07, Wednesday

- Price files: linked. Rollbacks: none since Dec 15 (bot entries are starts only; last new code Dec 15 20:04). Event,
  schedule and job requests: none open (all 4 keys in events_done.json). Watchdog and rule_errors empty. Claim checks:
  nothing new (2 items, both Dec 5).
- **Shipped: the data-request reader** (imp-20261214-1, a build, no trial). datareq.py: agents append {id, url, found_on,
  why} to research/data_requests.json; after the 8:15 PM calendar the VM fetches open ones (https on official hosts only,
  the address must appear on its found_on page, redirects off official hosts refused, 60 MB a file, 5 a night, 3 tries),
  saves the file in bigdata/requests/ (VM disk only) and records status, bytes, sha256 and a scrubbed text head in
  memory/data_requests.json. t97 fails without it; suite ALL PASSED 79 (this container needed requirements.txt
  installed first: feedparser was missing, which failed 26 tests at HEAD too). The file starts empty: FINRA's and
  ERCOT's addresses still have to be found on their official pages before they can be filed (imp-20261205-4).
- Review:
  - Trades: none closed today (22 in all); nothing open.
  - Misses: AMD +9.3%, GEV +8.6%, POWL +8.4% (POWL a repeat per the review, routed to a test there); no MOD tonight.
  - Skipped setups: level setups logged (DNN, UUUU, BWXT, CEG, VST, TLN), none taken (basket pause).
  - Exits: nothing new.
  - Sizing: all New except ai_power; panic_rebound 60 bets t 1.86 vs bar 3.05; sharp_drop 316 bets t 2.32 vs 2.88. Twin
    -7.65% vs our book -2.29% since Dec 1 (0 of 3 weeks, win rate 20%).
  - Sources: the data-request channel now has a reader (above).
  - Spend: total $17.19, past the $17 budget ($12.90 this month; pm $4.61, scout $2.07). Queued imp-20261216-1 (trim the
    calls that add least, by test); the prepaid credit itself stays Faudel's.
  - Agents and playbook: nothing new tonight.
- Next: the CPI seed's February days (before January's CPI card); the spend trim; EIA Electric Power Monthly history.

## 2026-12-17 19:07, Thursday

- Price files: linked. Rollbacks: none since Dec 16 (bot entries are starts only; last new code Dec 16 20:05). Event,
  schedule and job requests: none open (all 4 keys in events_done.json). Watchdog and rule_errors empty. Claim checks:
  nothing new.
- **Shipped: CPI cards count only real CPI releases** (imp-20261215-1, 3 trials in event_cards). The seed's CPI days are
  ALFRED vintages of CPIAUCSL, which also gets a vintage when BLS publishes revised seasonal factors in early February.
  Keeping the last vintage of each month drops exactly the 7 February revision days and loses no release: all 130 match
  the Cleveland Fed's release record. Card on clean days: miners t +0.25 -> -0.28, power producers 1.75 -> 1.52
  (2016-20 -0.38, 2021-26 2.02), S&P 0.48 -> 0.25. The nowcast surprise split doesn't change (those days had no
  nowcast; miners t -2.63). Verdict still nothing. PCE left as the seed has it: 2018-12-21 was a real BEA release (the
  chart dates it 12-24); 2025-12-23 not checked, 1 day of 130. t50 fails without the fix; suite ALL PASSED 79
  (requirements.txt had to be installed in this container again).
- **Correction: the spend item was wrong** (imp-20261216-1 benched). Dec 15 and 16 I compared the bot's all-time AI
  spend with a $17 monthly budget. The approved budget is $25 a month since Dec 2 (Faudel; config research_budget), and
  each part pauses alone at its cap. December so far: $13.88; the islands' own $10 is separate. The real limit is the
  prepaid credit: $18.17 of $29.50 used (62%) at about $0.94 a day, so the 80% alert to Faudel comes around Dec 23 and
  the credit runs out about Dec 29 unless he adds some. That's his call (money), and the ledger already stops the
  agents while the rules keep trading.
- Review:
  - Trades: 1 closed: LEU panic_rebound -1.96% (Dec 10 to Dec 17 9:36 AM; sold into an open +6.2% vs yesterday's
    close, still under the entry). 23 in all; nothing open. Account $1,044.37 vs peak $1,069.16.
  - Misses: LTBR +20.9% (ours, a one-off so far), NVDA +11.8%, AMD +11.6% (third in 4 weeks, sent to the Hunter by
    the review).
  - Skipped setups: CEG patient level skipped at 15:15 (entry 11.7% under the price after +5.8% today); right call.
  - Exits: the LEU open-jump exit sold at a loss (the jump came after a fall below entry); one trade, nothing to test.
  - Sizing: nothing new. Twin -3.95% vs our book -1.75% since Dec 1 (1 of 3 weeks, win rate 18%).
  - Sources: nothing new.
  - Agents and playbook: nothing new tonight.
- Next: EIA Electric Power Monthly release history (top); Patient Levels cost check (5 of 20 live trades);
  FINRA/ERCOT addresses for the data-request file.

## 2026-12-18 19:07, Friday

- Price files: linked. Rollbacks: none since Dec 17 (bot entries are starts only; last new code Dec 17 20:05). Watchdog
  and rule_errors empty. Claim checks: nothing new. One open event request: "build the test for license cards"
  (Duane Arnold's final EA, queued Dec 17, 0 past releases).
- **Shipped: license cards get a past-days test** (imp-20261218-1, 6 trials in event_cards). License cards read no past
  days at all (the shared seed has none). Now an operating-licensing milestone is measured on the 13 subsequent licence
  renewals the NRC issued 2019-2026, from its own Completed Applications table (research/licensing/past_actions.json,
  each row sourced to nrc.gov), plus the calendar's track_record dates of the same kind (Palisades' Apr 5 2026 relief
  requests, a Sunday, so it drops out). Two sessions, close before to close after: miners -1.81% avg, up 23% (t -1.25,
  size t 1.39); power -1.12% (t -0.92, size t 1.68); S&P -0.37%; all under the card's bar 2.00 -> nothing. Only 2 days
  fall in 2016-20, and the card says so. Caveat in the card: other companies' plants, so it measures the sector, not
  NEE. Duane Arnold's milestone is no longer in licenses.dated as of tonight (its date or status moved in the log), so
  the re-requested card posts for the next operating-licensing milestone. t50 fails without it (no past_action_days);
  suite ALL PASSED 79 (requirements.txt installed again in this container).
- Review:
  - Trades: 2 closed, both panic_rebound after 6 sessions: LEU +6.7% (73.79 -> 78.73), UUUU +5.96%. 25 in all.
  - Misses: URG +11.5% (2.6x usual), AMD (third in 4 weeks, with the Hunter), GEV; nothing new to test here.
  - Skipped setups: none logged today.
  - Exits: both 6-session time exits sold winners; nothing new to test on two trades.
  - Sizing: panic_rebound still New (60 bets, t 1.86 vs 2.92). Twin +1.76% vs our book -0.59% since Dec 1 (1 of 3
    weeks, twin worst drop -9.2% vs ours -2.6%).
  - Sources: the NRC's SLR table is a new official source (hand-kept rows, no parser yet).
  - Agents and playbook: nothing new tonight.
- Next: past actions for the other licensing kinds (new reactors, fuel facilities, CNSC; Belews Creek's draft EIS card
  is due Dec 31); EIA Electric Power Monthly history; Patient Levels cost check.

## 2026-12-19 19:07, Saturday

- Price files: linked. Rollbacks: none since Dec 18 (bot entries are starts only; last new code Dec 18 20:06). Watchdog
  and rule_errors empty. Claim checks: nothing new. Missed schedules: none open. Three event requests open: two
  "walk-forward test of the hedge" (Monday's 13- and 26-week bill auctions) and Belews Creek's license card.
- **Fixed: the bill-auction "hedge" was a test artifact** (imp-20261219-1, 6 trials in event_cards). TreasuryDirect
  lists only the last 250 bill auctions (68 days, Dec 2025-Dec 2026); the size test compared them with every day since
  2016, when power producers moved far less (1.16% typical vs 2.03%, t 3.23 vs bar 3.09). Other days now come from the
  event days' own span and each move is divided by its trailing usual size: bill auctions t 0.27, notes and bonds (record
  dense only from 2021) 3.03 -> 0.67, CPI 0.35 -> 0.20. No kind reaches the bar; no hedge anywhere. No walk-forward
  needed. t50 fails on the old code (t 8.26); a real 3x event-day move is still a hedge. Commit 196e96b.
- **Shipped: new-reactor license cards get their test** (imp-20261218-2, 6 trials). 13 NRC actions 2016-2024 from
  nrc.gov (COLs for South Texas, Levy, Lee, North Anna, Turkey Point; PSEG and Clinch River ESPs, Clinch River's draft
  and final EIS and final SE; the Kairos Hermes and Hermes 2 permits) plus the track record: 18 session days, 11 in
  2016-20. Belews Creek's draft EIS card: nothing (S&P +0.44% t 1.84, power +0.89% t 1.63, miners +0.12% t 0.15, bar
  2.00). Checked by hand: the event days really are quiet (11 of 18 miner moves under 1%). Commit c32268a.
- **Shipped: short interest keeps every settlement and backfills five years** (imp-20261205-4). FINRA's files page says
  the archive before its five rolling years is OTC stocks only: a 2016 backfill for our listed names can't come from
  FINRA, so round 166's retest will be 2021-26 only. shortint.py kept the last 30 settlements; now it keeps all and asks
  for 1,830 days once at the next settlement run. t98 (new) fails on the old code. Commit 02cdde8. 8-K items: the
  Explorer's edgar-bulk-submissions idea covers them.
- Review:
  - Trades: none since Friday (weekend). 25 closed in all; nothing open. Account $1,056.70 (+5.67% since Nov 20) vs
    holding the S&P +1.61%; worst drop -2.6% vs -6.9%.
  - Misses: nothing new since Friday's review (URG, AMD with the Hunter, GEV).
  - Skipped setups: none logged.
  - Exits: nothing new.
  - Sizing: panic_rebound still New (61 bets, t 1.91 vs bar 3.05). Twin +1.76% vs our book -0.59% since Dec 1.
  - Sources: new official source on file: the NRC's new-reactor pages (hand-kept rows). FINRA's archive limits noted.
  - Agents: every agent's probability score is about a coin flip (Brier 0.23-0.27, at most 23 bets each), too few
    to single one out. Finding: the bench is starved. level-v2-calls and pm-v2-calls use their 4 shadow tries a day
    but rarely give a call (3 graded shadow calls since Dec 5 vs 17+ live Level calls), so the 15-bet takeover test
    can't decide for months. Queued imp-20261219-2: score an abstention as 50/50 on matched runs.
  - Playbook: tax-loss selling (timely) was tested Dec 17 by the Explorer (gone after 2020); the thin cards (insider,
    13D/G, index, acquisitions) have no new data. Nothing to re-test.
  - Event expectations: 32 graded, Brier 0.249 (just under 0.25); many share a day, so imp-20261204-3 still stands.
- Data audit: licensing (tested through the cards: nothing), short interest (backfill shipped, retest waits), nowcast
  row brought up to date.
- Next: the bench's abstentions (imp-20261219-2); EIA Electric Power Monthly history; Patient Levels cost check;
  fuel-facility and CNSC past actions (imp-20261219-3).

## 2026-12-20 19:07, Sunday

- Price files: linked. Rollbacks: none (the bot's only entry since Friday is Dec 19's start of 02cdde8). Watchdog and
  rule_errors empty, no source down in events health, no open improver requests (all 8 done), claim checks: nothing new.
- **Shipped: the agents' bench judges a rewrite on the same prompts** (imp-20261219-2, commit 00c5fc8). Since Dec 5
  level-v2-calls had 0 graded bets and pm-v2-calls 1, against live 8 and 2: the 15-bets-each rule couldn't decide for
  months, and it compared different calls. Now every shadow run goes into state "bench_runs" with the live agent's call
  on that prompt; no call scores 0.25 (p is floored at 0.5, so no call = a 50/50 call); runs where neither called are
  skipped. Takeover needs 15+ matched runs over 5+ days, 0.01 better and a day-clustered paired t of -2 or better
  (stricter than the old margin alone); 45 matched runs without that sends it back to the bench. t99 fails on the old
  code; suite ALL PASSED 81. Check Jan 3: matched runs still under 15 means the quota (4 a day) is the bottleneck.
- **Benched: EIA Electric Power Monthly history** (imp-20261202-8). EIA's back-issues page lists editions 2004-2026 by
  month only, with no release day, and our reader can't open the PDFs (robots). A "around the 24th" rule would put the
  test on wrong days, so the card waits on the calendar's own record (Nov 24 kept, Dec 23 next) until 8 days.
- **Failed (data audit): option chains don't size the next day better than recent moves** (3 trials, bar 2.38). 14 days,
  54 tickers, 716 stock-days: implied-move error vs 20-day realized t -1.22; ranking, implied 0.28 vs realized 0.37
  (implied worse, t -2.34); put/call volume vs next-day direction t -0.36. 2021-26 only (chains start Nov 2026).
- Review:
  - Trades: none since Friday (weekend); 25 closed, nothing open.
  - Misses: nothing new since Friday's review.
  - Skipped setups: none new (last: UEC patient_level skipped Dec 18, zone too close to entry).
  - Exits: nothing new.
  - Sizing: panic_rebound New (61 bets, t 1.91 vs bar 3.05); sharp_drop New (316, t 2.32). Twin +1.76% vs book -0.59%
    since Dec 1 (twin worst -9.2% vs ours -2.6%).
  - Sources: EIA's EPM archive has months only (above); no source down.
  - Agents: bench fixed (above). AI spend $16.07 of $17 this month with 11 days left ($0.16 today): watch it.
  - Playbook: nothing re-testable on new data.
- Next: fuel-facility and CNSC past actions (imp-20261219-3); Patient Level cost check (needs 20 closed); postmortem for a
  banked jump never bought back.
