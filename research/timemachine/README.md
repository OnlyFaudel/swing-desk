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
- Built by `timemachine/frames.py` (t91). Every price carries the minute it became knowable (the 10:00 price at 10:00,
  the day's bar at 16:15, an outside series at 19:00 after its delay in `officialdaily.AVAILABLE`); a frame reads only
  what is stamped strictly before its own minute, and the last save of state.json before it.
- Two guards, in the suite and again on every round's frames. `leak_check`: every item, number and save must carry a
  full stamp before the frame (a bare date fails; so does anything riding along outside the checked parts).
  `unchanged_by_future`: the frame built from everything must equal the frame built from sources with every later value
  removed; this is the one that catches code reading tomorrow under an old date. A frame that fails either is not written.
- Moments (v0, New York): pre 09:15 (after the morning brief), filled at the open; am 09:50, filled at the 10:00 price;
  eve 19:05, filled at the next open. A window of h sessions runs from the fill to the close of the h-th session,
  counting the fill's own. The evening frame of one day and the morning frame of the next share a fill: the difference
  between them is what the night's news was worth.
- Not yet: a frame at every real decision (agent calls, team sessions, PM stances, skips, exits). That needs 5-minute
  bars for all 84; on Dec 8 the 5-minute files held 7 names and the 15-minute files 14, while `data/intraday` has the
  open, 9:35, 9:45, 10:00, 15:30 and close for all 84. Until then a call made at 2 PM counts from that evening's frame:
  late for the desk, never early.
- Items carry a layer: world (public record), desk (our own reading: posts, calls, stances, lessons), owner (Faudel's
  posts; he is a contestant, so the others never get them). Packs are cut by layer, which is also how "does the desk's
  own reading help?" gets tested. Text is washed on the way in: no links, no addresses, nothing shaped like a key (the
  old saves predate the desk stripping keys from its own error messages).
- Prices in a frame are percent moves only. The daily file is adjusted and `data/intraday` is not (they sit up to 1.9%
  apart on a name-day, mostly dividends): a move is always a ratio inside one file on one day, chained with daily
  returns, never a level from one file over a level from the other.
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

## How it is built (Dec 9)
- `timemachine/outcomes.py` (t92): the move of every name from the frame's fill to the close of the h-th session, and
  the target (1 if it beat the field's median, one half if exactly on it). A window counts once nine in ten of the field
  have a move. `frames.py` imports nothing from the Time Machine, and a frame carrying an outcome fails its check.
- `timemachine/score.py` (t93), per contestant, frame and horizon: `brier_gain` and `log_gain` (how much closer than one
  half for every name; probabilities clipped to 1%..99% for the log), `ic` (rank correlation with the moves that
  followed), `top_vs_field` (its top fifth against the field, in points, before costs). One half for every name is
  exactly 0 on all four; a lean is below 0 on the first two and 0 on the others. A day's value is the mean of its
  frames; the t is on days, widened for overlapping windows (Newey-West, lag h-1) and never narrower than the plain one.
- Shuffled twins: the same answers with the names relabelled, one relabelling per twin held across all frames. A twin
  keeps the contestant's habits and loses only its picking. This guards against luck inside days; luck across days
  (a tilt that sat on the right side of the market for two weeks) is what the day count and the bar are for.
- Verdicts: "too early to tell" under the round's minimum days; "skill shown" needs the bar on `ic`, a positive
  `brier_gain` and a place in the best `twin_max` of its twins; "worse than a coin" is the bar the other way.
- Sealed days: `score.sealed(day, rule)`, one day in `one_in` by a hash of the date and the round's salt. They are
  scored only by an exam the round file itself declares.
- `timemachine/baselines.py`: hold_field, always_up, momentum (20 sessions), reversal (5 sessions), random; and five
  from outside the brief: low_vol, gap_fade (9:50 only), after_hours (mornings only), news_count (the zero line for
  reading), core_ten (the control for a fixed tilt).
- `timemachine/desk.py` (t94), the desk replayed from a frame's desk layer: desk_calls (every seat's live calls, added
  up by the caller's own stated edge), desk_pm (the PM's calls and stance), plain_rules (names the rules armed with the
  agents off). A call counts from the first frame built after it was made.
- Frame format 1 (Dec 10) adds what the replay needs: `sessions` (the finished sessions the frame knows of), `core`
  (the ten core names), and `setup` items from the rules' own log, without price levels and without the later "would it
  have filled". Until a round is written down, a stored frame in an older format is built again; after that, never.
- Not from a frame alone, so not in the nightly run yet: the gradient-boosted model and the eight code islands. Their
  answers are made by hand in a session and pushed to `tm`, until the workflow can install what they need.
- `timemachine/run.py nightly` is the one thing the private repo's workflow calls. It writes under the `tm` branch:
  `frames/<day>/<kind>.json` (built once, the night after the session), `outcomes/...` (rewritten nightly: windows
  ripen), `answers/<contestant>/...`, `scores/<round>.json` (only with a round file: nothing is scored before its round
  is written down), `status.json` (counts, and the key check's status code).
- An answer is `{"frame": <hash>, "p": {"1": {ticker: probability}, "5": {...}, "10": {...}}}`. A name left out or a
  value that is not a probability becomes one half and is counted; an answer to another build of the frame is no answer.
- A frame is never rebuilt in place once a round has used it. A new frame format is a new version in its own folder,
  and a new round.
- The workflow (`research/timemachine/workflow.yml` is a reading copy; the one that runs is in the private repo) only
  fetches and calls `python3 -m timemachine.run actions`. It runs on a 3:17 AM New York schedule (which GitHub has
  fired many hours late), whenever the VM saves price files to `main`, and whenever a request file
  (`requests/<name>.json`, `{"job": "build"}`) is pushed to `tm`. Its first step prints whether the key answers, as an
  HTTP status code; `status.json` on `tm` carries that code. The old history branch is fetched only while a session
  up to Dec 7 still lacks a frame. The run needs nothing beyond Python's standard library.
- Whoever can push to this repo's main can run code next to the private data and the Time Machine key: the workflow
  checks out this repo's main. That is Faudel, his sessions and his scheduled runs, through the tests and pushcheck.
- A contestant nobody has asked yet (no answer file) is waiting, not failing: it gets no verdict until every frame of
  the round has a file. Whoever asks writes a file for every frame, a failed call included, and that one does count.

## v0 (Saturday Dec 12 2026): the minimum
Frame compiler with its leak check; layer a frames; seven baselines (hold the field, always up, momentum rank, reversal
rank, gradient-boosted on the numbers pack, random picks at matched turnover, the plain rules without the PM), the real
desk (calls and PM stances from the snapshots), the eight code islands; Haiku, Sonnet and Opus 5.5 once the key is in;
1- and 5-session scores. Budget $10.

## Changes
- 2026-12-08: first version.
- 2026-12-08, later: `timemachine/frames.py` and t91. The moments moved from "before the open, 2 PM, after the close" to
  09:15, 09:50 and 19:05, because those are the moments with a price for all 84 to fill at; windows defined; a second
  guard added (the rebuild from cut sources). First real build: 33 frames for the 11 sessions Nov 20 to Dec 7, all 84
  names in each, none refused.
- 2026-12-12: an outside value is stamped with its recorded arrival (`Prices.measured`, from `_arrivals.json`), and by
  the delay table only where that was never measured; EIA's delay goes from 6 to 8 sessions (a weekly batch). A stored
  frame that fails a guard, or holds a value the record says arrived after its minute (`arrived_late`), is set aside
  under `frames_retired/` and built again, even in a round. Found by rebuilding all 45 frames: the three of Dec 11 held
  oil and gas prices that reached our files the next morning. Also found: the price files are revised after the fact
  (dividend adjustments), so a frame is reproducible only from the files of its own day.
- 2026-12-11: winner recall and the false-alarm rate added to the score file (reported, never part of a verdict). The
  private repo's schedule fires about 17 hours late (Dec 10's 3:17 AM run came at 8:37 PM), so the workflow now also
  runs whenever the VM saves price files to `main`; a session's frames are still built only after 1 AM the next day.
- 2026-12-10, later: the islands and the gradient-boosted model built to round 0's definitions (`offline.py`, t95);
  round 0 scored for the first time (12 open days, every verdict "too early to tell"). The 5-session numbers looked
  spectacular for reversal and the model; ten years of the same arithmetic say such a stretch comes by itself 2.5% of
  the time, and that the t over overlapping windows ran about 2.4 times too high at 10 days. Round 0 amended (stricter):
  no 5-session verdict in this window. Measured on the way: one day's ic has a standard deviation of 0.25 on the 84.
- 2026-12-10: frame format 1; the desk replayed; five contestants from outside the brief; round 0 written down
  (`rounds/round-000.json`). The private repo's schedule did not fire on its first night (Dec 10, 3:17 AM): runs were
  started by hand; watched.
- 2026-12-09: outcomes, scores, shuffled twins, five baselines and the nightly run (t92, t93). The twins are relabelled
  once per twin across all frames, not per frame (stricter: a per-frame shuffle would let a habit pass for picking).
