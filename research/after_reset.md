# Queued for after Monday's reset (Dec 7, 7:00 PM ET)

Faudel, Dec 3 2026: his weekly Claude limit was at 59% on Thursday, resetting Monday 7:00 PM ET. Until then only the
before-reset items run (research cuts, price-repo links, the queue wipe, the live gate reading, earnings dates, the
price-free public state). These wait, in his words, in this order:

## 7. VIX same-day close
VIX: the delay is our file's, not the market's. The islands decide in the evening and buy at the next open, and the VIX
close is public that afternoon. Our December price file still had no VIX for Wednesday after midnight, because Cboe's
history file updates late (islandrun.py's comment blames FRED, but the reader uses Cboe's file). Get the same-day close
in the evening run from an official Cboe source, then re-test the Fear Relief Buyer with same-day VIX, still buying at
the next open. If it clears both halves and the luck bar, it's our first island with skill; if not, it stays in fog.
Same rule for every outside series (VIX, Treasury yields, EIA gas and oil, filings, news): record when each one is
really available, and make history tests and live rules use exactly that.

## 8. The move off Yahoo
The move off Yahoo is stuck. memory/sidebyside.json shows 3 trading days, 0 clean, and the same 3 failures every day:
intraday bars (the free official feed is 15+ minutes behind, so it always misses the latest bars), last_price (0
comparisons, so it can never pass) and options (4 to 16 of 48 agree). As built it never reaches 5 clean days, so live
trading stays on Yahoo. And after a switch, the panic-day rule would size on yesterday's VIX from Cboe's file instead of
today's. Fix the comparisons so each source is judged on what it can actually have at that moment, decide by test which
calls move, and tell me the date.

## 9. Missing data
The saved November and December price files have no Treasury-yield rows at all (DGS10, DGS3MO), though officialdaily
says they should, and EIA gas and oil stop at Nov 24. Find out why and backfill.

## 10. History rewrite and new species
Yes to one history rewrite, after the state-file fix: scan the whole public history for anything with prices and remove
it all at once, backup first, VM re-sync like last time. (The price detector is pricepublic.find; its first scan of the
current tree flagged docs/index.html and state.json, both fixed going forward on Dec 3.) Yes to breeding new species
inside the Improver's and Hunter's runs, within the research budget. Breed mostly around new information (insider
filings, event cards, power prices, fund flows) rather than new settings on the same price features, and track which
kind of breeding produces islands that pass.

## 11. Islands vs buy-and-hold
Show every island's history next to just holding the same stocks over the same years. 2021-26 was a huge run for
nuclear stocks, so +189% only counts as skill if it beat holding them.

## 12. The AI islands as the Darwin loop (Dec 3, replaces any earlier AI-islands message)
Goal: the AI islands are the Darwin part of the lab. They're born, compete, die and get replaced, and the Kraken follows
the ones that prove themselves into Patient Levels. Make that loop real:

1. Fixed AI slots: 8 AI islands at a time: the 5 now, a UUUU day trader, a Student and one spare slot, each with its own
   $5,000 lab slice. A birth only fills an empty slot, so the API cost stays flat. I approve raising the AI islands'
   budget from $10 to $16 a month ($2 a slot); price the day trader's extra decisions and tell me if it needs more.
   - UUUU day trader: day-trades UUUU and the few stocks that move most with it (pick them by test), lab only, flat by
     the close, after real costs. It makes the most trades, so it's our fastest test of whether an AI can learn.
   - Student: reads the main book's closed trades, every island's signals and records, and the Kraken's grades, and tries
     to beat the main book on the same setups. It only counts if it beats the Full-Size Twin on the same days.
2. Death: an island is benched when it crashes (a drawdown limit on its slice, set by test), when its proof clears the
   luck bar the wrong way, or when its own child beats it on the same days. Benched islands keep their full logs for the
   others to learn from.
3. Birth: an empty slot gets a child of any island, alive or dead. The child reads its parent's full trade log and
   lessons and picks one change: the same idea with a fix (later entry, tighter stop, fewer trades), or the inverse of a
   parent that was reliably wrong. Inverse children can short in the lab if Alpaca's paper account allows it; in the main
   book a short signal becomes a skip. Only invert a parent whose losses came from direction, not trading costs.
4. Proof: every AI island ever born counts as a trial, so the luck bar rises as we breed more. A child replaces its parent
   only by beating it on the same days. The Kraken follows an AI island only after 30 live signals and a proof over the bar.
5. Names: an island names itself after its first 10 trades, from what it actually did, "of" its parent. Remove the
   "Headline Trader" example from the naming instruction.
6. Page: follow the updated mockup: https://claude.ai/artifact/U5tMYkPSTHBQN8QcFRX4cy (project/Main.dc.html). AI islands
   on the left of the map with bigger cards showing their generation and last move, code islands as small chips on the
   right, and an "AI generations" section in place of the family trees: one row per slot showing each generation, how it
   ended (crashed, luck faded, beaten by its child) and what its child changed. Its sample view is made-up numbers; build
   only the real view.
7. Two things from today's first AI buys: Momentum bought UUUU while its own reason says "the desk's data shows no edge
   that justifies chasing it", so check that every buy matches its reason. And the AI reasons quote raw prices ("entry at
   7.60"), so strip prices before any reason reaches the public page.

Be honest about the record they learn from: 15 of our 17 closed trades were green, but 10 were the Thanksgiving trade,
which comes once a year, 6 were buys after sharp drops that bounced, and only 1 came from the agents. Anything that
learns from that has to prove itself on new trades.

Note (Dec 3, 2:52 PM: Faudel re-sent this same AI-islands message; it is the one above). The price quotes in the AI
reasons ("entry at 7.60", "Denison sits at 2.05") are in the public repo today, in memory/galapagos/ai_signals.jsonl
and ai_books.json; the Dec 3 price check (pricepublic.find) looks for price keys, bars and tables, not prices written
in sentences, so stripping them is part of item 12.7.

## 13-18. From Faudel, Dec 3 4:23 PM (after the reset)
13. **The goal, forever, as a ratchet:** more green days and a bigger lead over the S&P 500 every month than the month
    before; no finish line. At each month's end record the best numbers so far: share of green days and green weeks,
    return vs the S&P over rolling 1-, 3-, 6- and 12-month windows (in %), and worst drop. The next generation's target is
    to beat those records; when one does, the records move up. Losing to the S&P on a given day is normal; the rolling
    windows and the luck bar are what count. Show it on the Galápagos page for every island, the Kraken's picks and the
    main book: return vs the S&P today, this month and since it started, the share of weeks it beat the S&P, and the
    current records and who's chasing them. Same table in the Saturday report.
14. **More green days the way the best funds get them:** many islands with different styles that lose on different days,
    combined by the Kraken. Track how often the islands lose on the same days, and breed toward styles that win when the
    others lose.
15. **Find more Thanksgivings:** that setup went 9 for 10 this year, +4.2% a trade on average. Hunt for other calendar and
    event setups like it (other holidays, index rebalances, earnings seasons, licensing dates) and test them the same way.
16. **Every trading day counts:** every island trades every session, in shadow or in the lab, so no learning day is wasted.
17. **Keep the honest checks** (luck bar, after costs, both halves of history for code rules). They're what make a record real.
18. **Low priority:** write the team's notes in Markdown with [[links]] between related notes, so Faudel can open the repo
    in Obsidian and browse the team's brain as a graph.

Done on Dec 3 instead of waiting (Faudel, 4:23 PM): the prices in the AI islands' reasons are stripped where they're
written and on the page, and the price check now catches prices written into sentences (pricepublic.sentence_prices);
the old copies go in the one history rewrite.

## 19. From the Dec 6 memory and hand-over fixes (chat, Dec 6 2:00 AM)
19.1 **What uses the memory at the low.** The memory meter now keeps the five biggest programs at each hour's lowest
    sample (memory/galapagos/mem.json, hours[..].top). After Monday Dec 7's 4-6 PM data jobs, read that hour's list,
    tell Faudel what was running (name and MB) and how much running the after-close jobs one at a time would give back
    (intraday 4:50, candles 4:55 / 5:05 / 5:20 and the options recorder 4:10-6 PM start by the clock and can overlap).
    Then build the one-at-a-time queue if the numbers say it helps. Free; no bigger computer needed for it.
19.2 **The AI islands' gate counts 5 clean live evenings even if no island sent an order in them** (the code rules fire
    rarely: one island traded in the first 3 sessions). Their live orders are guarded and tested against a fake account
    (tests/t83), never against the real one. Ask Faudel whether the gate should also need one real fill first.
19.3 **Founders have no lab book** (their cards say so since Dec 6, with their own numbers inside). If Faudel wants them
    to trade in the lab like the others, each needs a rule the evening run can execute: a build, his call.
19.4 **The first live evening is Monday Dec 7, 7:15 PM** (phase 2's gate opened Dec 6 once the bad reading was dropped).
    Check runs.json after it: mode live, no errors, recon_gap_pct 0; and mornings.json after Tuesday 9:35 AM.

## Progress (started Dec 7, 7:10 PM)
- **7, re-test: done (round 159).** With the same day's VIX the Fear Relief Buyer makes +3.83% a trade instead of +1.84%
  (329 trades on 74 buy days); t by buy day 3.36 against a bar of 2.45 for 20 lab trials; 2021-26 clears it (2.78),
  2016-20 doesn't (1.90; +3.69% a trade there). Two separate sets of stocks both show it. Not graduated (the lab asks
  for the bar in both halves). On its card as a re-test.
- **7, the same-day close: NOT solved.** Cboe's delayed-quote pages have the close by 4:30 PM, but their notice forbids
  automated downloads ("strictly prohibited ... Cboe will block IP addresses"), so we don't use them. Cboe's history
  file (the one we may download) didn't have Monday's close at 6 PM. Shipped Dec 7: the availability record
  (data/daily/_arrivals.json, with Cboe's own Last-Modified stamp; it was first written as _seen.json, a name the price repo ignores, so the Dec 7 evening's record stayed on the VM until the rename that night) and a light check at 9:15 AM and 8:40 PM. NEXT: read the
  record on Dec 8 after 9:30 AM. If Monday's close was there before 9:15 AM, build a pre-open pass (the island reads the
  VIX at 9:20 and its buys go with the 9:35 orders: same rule as the history test). If it comes the same evening, run
  the islands after it. If neither, tell Faudel the choices (a rule on VIX funds that Alpaca has at the close, or a
  paid index feed: his call).
- **7, every outside series:** officialdaily.AVAILABLE and known() shipped Dec 7 (VIX 1 session late, yields 0, EIA 6);
  CLAUDE.md tells every run. The numbers get corrected from _arrivals.json as it fills.
- **8: the comparisons rebuilt, pushed Dec 7 (yfshim.py, t85).** What was wrong, from the VM's own record:
  (1) intraday bars were asked for bars the free feed can't have yet (full-market data stops 15 minutes back) and the
  bar at that edge comes back cut short; (2) last_price had no comparisons because nothing calls fast_info in the
  normal loop; (3) option chains were judged strike by strike on open interest, where the two sources show different
  days' counts; (4) hourly bars could never match (Alpaca's start on the hour, Yahoo's on the half hour: "0 of 142
  bars"); (5) crypto days ended at different hours; (6) one odd closing print failed a 20-day window. And one switch
  would have flipped everything at once, side sources included (earnings dates, analyst actions at 1 of 8, macro events
  at 5 of 8), and left the panic-day rule on yesterday's VIX.
  Now: each group (stock and ETF prices; option chains; crypto; the VIX's history) is judged on what it can have and
  moves on its own five clean trading days, counted from Dec 8. Official intraday = full-market bars to 16 minutes back
  + IEX in real time for the newest minutes; today's daily row rebuilt from them; hourly bars built from 30-minute
  ones; the VIX's newest day stays Yahoo's until Cboe's file has it; history before 2016 and names Alpaca lacks stay on
  Yahoo. Side sources never move by themselves (yfshim.move by hand after a look at their misses).
  **The date: Mon Dec 14, 8 PM at the earliest** (trading days Dec 8, 9, 10, 11, 14), group by group; every day that
  isn't clean moves that group's date by the days it has to count again.
  NOT TESTED AGAINST ALPACA ITSELF: the sandbox has no keys, so t85 runs on a fake that behaves the way the VM's record
  says Alpaca does. Dec 8 is the first real day. CHECK Dec 8 after 4:45 PM: memory/sidebyside.json verdicts["2026-12-08"]
  groups, and the "examples"/"good" lines of each kind (fresh_price and options most of all). If a rule has to change,
  set FAIR_SINCE to the day it changed.
  Known limits to tell Faudel: official extended-hours prices are 16 minutes old before 8 AM and after 5 PM (IEX is
  closed); the VIX during the day has no source we may use but Yahoo; SQ and X (dead tickers) are still in some list.
- **10, the rewrite: done Dec 7, 9:25 PM.** The scan of every file version ever public (the push guard's own
  detector) flagged 2,369 versions in 254 files: 1,056 old copies each of state.json and docs/index.html (last prices and
  price history), 6 versions of the AI islands' two lab files (prices in their words), and data/candles1: 250
  one-minute price files that were public for an hour on Nov 29 and that the Dec 2 rewrite missed (it removed the
  folders in its list; candles1 wasn't in it). Now: candles1 is out of every commit, the old state and page copies are
  one-line notes, the lab files are scrubbed. 1,985 commits became 1,785; today's files are byte for byte the same; a
  fresh clone of GitHub scans clean (0 of 12,871 versions). The complete old history is in the private repo, branch
  backup-public-history-20261207. .history_rewrite.json (id 2026-12-07-prices-in-history) tells the VM to re-sync.
  LIMITS, told to Faudel: GitHub can still serve an old commit to someone who has its exact ID until GitHub clears
  unreferenced commits; nothing links to them any more. Any other copy of the repo made before 9:25 PM (his PC) must be
  cloned again, never pushed from.
- **10, breeding: the tool is in (research/galapagos/breed.py, t87), the runs are paused.** One child a run: written
  down first (what, why, which kind of breeding), then tested like every island, next to holding its field; copies are
  turned away; born needs an edge over the field above zero in both halves (10+ buy days each) and a free slice (12
  code islands at most); every child tested is a lab trial, born or not (islands.lab_trials counts the turned away);
  research/galapagos/breeding_log.json keeps the score by kind of breeding. The 27 features a rule can use today are
  all prices, volume, the VIX and the calendar, so "new information" starts with a feature: a dated history as it was
  known each day (Hunter), added to pattern_lab.features with a test (Improver), then one child. Nothing is bred until
  the Improver's and Hunter's tasks are back on (paused since Dec 6, 6:57 PM; Faudel's call).
- **11: done Dec 7 (round 160, islandrun.vs_hold, t86; on every code island's card).** As traded, NO island beat
  holding its own field in either half. Fear Relief Buyer 2021-26: +155% (the card's +189% was Dec 2; its five open
  buys fell since) against +268% for holding the same 84 stocks; 2016-20: -4% against +180%. Each trade taken apart
  (by buy day): of its +2.47% a trade in 2021-26, +1.07% is the field on any day, +0.81% the days it picked (t 1.14),
  +0.59% the stocks it picked (t 0.59). Nothing in the lab clears the luck bar (2.45) on timing or picking. Closest:
  the Fear Relief Buyer with the same day's VIX (timing +1.26%, t 2.09; picking +1.65%, t 1.93; both halves positive;
  it beat holding in 2021-26, +353% against +268%, not in 2016-20) and the Volume Surge Buyer's 2021-26 picks
  (+11.2% a trade, t 2.15 on 32 days; negative on 10 trades in 2016-20). The Breakout Rider picks bad days (timing
  -0.73% a trade, t -2.44). The hold itself is flattered: the field was chosen in 2026, knowing the winners; the
  islands trade the same flattered field, which is why the field and not the S&P is the fair yardstick.
  RULE FROM NOW ON (Faudel: "only counts as skill if it beat holding them"): a history test ends with
  islandrun.vs_hold, and a child passes on timing + picking against the luck bar, not on its trades' average alone.
- **9: cause found, fix shipped Dec 7.** The yields' history fill ran once (Dec 1) on an evening when the Treasury's
  files didn't all come, and set its flag anyway: 24 of 2,748 days had yields. Now each series is ticked off only when
  its whole history came; the VM fills it the first night after the push. EIA "stopping" a week back is EIA's own
  publishing delay. CHECK Dec 8: _progress.json macro_done has all six, macro_bad is empty.
- **19.1: read Dec 7.** At the day's two lowest moments only one data job was running (the options recorder, 142 MB, at
  the 4 PM hour's low of 233 MB; the candles job, 109 MB, at the 5 PM hour's low of 219 MB). So a one-at-a-time queue
  would give back nothing; my 50-100 MB estimate was wrong. The bigger piece is the bot itself, 399 MB at 5 PM against
  about 300 in the day. Not needed for phase 2; no build.

- **Dec 8: Faudel's brief for the next phase replaces the morning's requests** ("Know everything knowable about our 84
  stocks... get measurably better at trading them every week. Nothing gets stored without being learned from").
  Blueprint v1 (https://claude.ai/artifact/LGUCFukGpYvPxiQbLNoTVr) is the answer: the map, the frontier, the learning
  machine, the ranked plan, the red team. Its working copy is research/frontier.json (build order, 30 candidates, the
  Explorer's frontier_scan beat, the Hunter's dated-history job; CLAUDE.md "Blueprint and frontier").
  BUILT: item 1, callskill.py (every graded call against its field and the base rate, in shadow; test t88). First
  read: 216 calls on 11 days, 85% said down while 80% of the field rose, right 21% against a 25% base rate, -0.41%
  against the field (t -0.45): no skill shown yet. NEXT: item 2, the dated store and the wide-set event lab (Alpaca's
  news history on the VM, SEC acceptance times and 8-K items, ten event families written down before any run).
  WAITS ON FAUDEL: the 8 research tasks are still off (a permission check stopped the chat from switching them on);
  the Max plan's API credit (he checks his billing page); the 4 GB VM (he resizes).
- **Dec 8, from the 9:50 AM check (not fixed yet, on purpose).** (a) Monday's VIX close reached Cboe's file at 9:11 PM
  ET (Last-Modified Tue 02:11 GMT; we first saw it Tue 9:16 AM): the same evening, but after the islands' 7:15 PM run.
  AVAILABLE says one session late and history tests match that, so nothing is wrong today. Making the evening run wait
  for the day's row would change what c-001 knows when it decides: that is round 159's same-day variant, a rule change
  that needs its own history test first, not a fix. (b) Alpaca's option open interest was "as of" two sessions back on
  Tuesday morning and near-the-money quotes compared right after the open agreed 0% of the time: judge option quotes
  only 10:00-15:45, make FAIR_SINCE per group so an options change doesn't restart the price count, and check whether
  the open-interest date catches up later in the day. (c) MOD: one daily move differed by 8.1 points between Yahoo and
  Alpaca (cause unknown; MOD is the stock c-006 bought). AEE: a uniform 0.66% level gap, a dividend adjusted on
  different days. Read verdicts["2026-12-08"] in memory/sidebyside.json before touching the comparison.
- **Dec 12, outside series:** EIA's delay in `officialdaily.AVAILABLE` goes from 6 to 8 sessions. The record of arrivals
  (`data/daily/_arrivals.json`) shows why: Dec 7's evening file ended Dec 1, and the values for Dec 2 to Dec 8 all came
  together between Dec 11 8:40 PM and Dec 12 9:15 AM. EIA publishes in weekly batches, so a Wednesday's value is 7
  sessions old when it lands. Any history test that read HENRYHUB, WTI or BRENT through `known()` before today saw
  them up to two sessions early. The Time Machine now stamps an outside value with its recorded arrival where there is
  one (`timemachine/frames.py`), and set aside and rebuilt the three frames that held values our files did not have yet.
