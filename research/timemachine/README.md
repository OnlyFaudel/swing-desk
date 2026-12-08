# The Time Machine (Blueprint v2, Dec 8 2026)

Plan: https://claude.ai/artifact/SHYi5H7pzyNtQYhBocatnn (section "The Time Machine"). This file is the build spec; it
changes only with a dated line under "Changes" at the bottom.

Faudel, Dec 8: "Any commit shows what the desk knew at that moment. Use it to race AIs against each other on the same
real days, keep the ones that are really better, and prove they aren't lucky." "Probabilities first, money second."

## Fixed rules (his words, not ours to move)
- Trade only the 84. Learn from anything.
- Proof before money: nothing drives a trade until it clears the luck bar out of sample, after real costs, with every
  test and contestant counted as a trial. An AI contestant earns an island slot only after finals on clean windows
  (layers a and b), the sealed exam and live shadow. A test may be swapped only for a stricter one.
- No future leaks: a frame holds only what existed before it, checked every round.
- Paper money only. Contestants never touch Alpaca or any key; every contestant book is simulated.
- Legal routes only. No raw prices in the public repo, and no private-data jobs in its Actions.
- Spending stays inside the Time Machine workspace's limit ($80 a month). Heavy work runs as code, not in chats.

## Where things live
- Code: this repo, `timemachine/` (public; MIT or Apache dependencies only). Tests in `tests/` like everything else.
- Written-down rounds: `research/timemachine/rounds/round-NNN.json`, committed BEFORE the round runs.
- Frames, answers, scores: the private repo `swing-desk-data`, branch `tm` (frames carry prices and Benzinga text).
  Never `main` there except the one workflow file: the VM pushes price files to `main` (datarepo.commit_push replays its
  commits when someone else wrote, since Dec 8; a second writer under `data/` would still block it).
- Runs: GitHub Actions in the PRIVATE repo, overnight. Never the public repo's Actions (its logs are public), never the
  VM during the session.
- The key: one Actions secret in the private repo, `TIME_MACHINE_API_KEY` (its own Console workspace). Not on the VM.
  The runner strips its value from any error text before a result is written (secrets_guard.scrub).
- What the public page gets: percentages, probabilities, decisions and outcomes. Reasoning text stays private.

## Frames
- A frame = everything the desk knew at one moment, one file with a hash: prices to that minute (past moves in percent,
  as traded then), the vault (from Nov 29), notes and facts as written then, open positions, option data, the calendar.
  Every item carries `public_at` and `seen_at`.
- Sources: the snapshot at or just before the frame time. `backup-public-history-20261207` in the private repo holds
  1,282 saves of state.json from 2026-11-20 06:25 to 2026-12-07 21:15 New York time; the public repo's own history
  after that; `data/` in the private repo for prices and the vault.
- Leak check: the frame FAILS if any item is dated after it. The suite plants a future item and requires the failure.
- Moments: before the open, 2 PM, after the close, and every real decision (agent calls, team sessions, PM stances,
  skips, exits). Fills at the next 5-minute bar, or the next open for after-close frames, at measured spreads.
- Two packs: the 84 in full; the wide set (research/official_universe.json) in numbers only.

## Layers
- a: our own days, Nov 20 2026 on. b: rebuilt days from each model's cutoff + probe + 30 days to Nov 19 (Haiku, Sonnet
  and Opus 5.5: trained to June 2026, so early August on), from Alpaca's news history, EDGAR filing times, prices, the
  calendar. c: 2016 to mid-2026, masked frames and models frozen at a past year (ChronoBERT / ChronoGPT, MIT): learning
  and exams only, never a money winner.

## What a contestant returns (validated JSON)
For each stock: p(beats the field's MEDIAN) over 1, 5 and 10 sessions (base rate exactly one half by construction), and
a paper-book decision inside our caps. A missing or broken answer scores as the base rate and counts against it.

## Scores (the day is the unit; overlapping windows are clustered)
Skill above the base rate (Brier, log, calibration, rank); paper profit after costs against holding the field, with
turnover; same-frame duels; uniqueness; consistency; winner recall with false alarms (each winner tagged knowable or
not); cost per frame; its place among its own shuffled twins; skill by market condition.

## Selection
- Splits: blocks of weeks with a 10-session gap. Qualify (wide and cheap), finals (blocks no finalist was picked on),
  sealed (one day in five by a rule whose hash is committed before round one; it covers future days too), live shadow.
- Every contestant is a trial: bar = max(2, sqrt(2 ln N)), and it must also beat its shuffled twins.
- Each round file states the power first: how many days it needs for the edge we care about, or "no verdict possible".
- Duels: paired day-level differences, sequential with error control. Field: model confidence set, overfitting
  probability. Leak checks every round: canaries, masked against named, flipped facts.
- A fifth of every round comes from outside Faudel's brief (`origin`: brief | scout | invented). Each round file names
  the next two classes of test to try if this one fails.

## v0 (Saturday Dec 12 2026): the minimum
Frame compiler with its leak check; layer a frames; seven baselines (hold the field, always up, momentum rank, reversal
rank, gradient-boosted on the numbers pack, random picks at matched turnover, the plain rules without the PM), the real
desk (calls and PM stances from the snapshots), the eight code islands; Haiku, Sonnet and Opus 5.5 once the key is in;
1- and 5-session scores. Budget $10.

## Changes
- 2026-12-08: first version.
