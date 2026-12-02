# Agent calls audit, Dec 2 2026 (Faudel: "Check the grading for a bug. If the 16% is real, find the pattern the agents keep getting wrong and have the Improver fix it, the PM first. Keep the rules trading as they are.")

## Is the grading right?

Every graded call (123, all made Nov 23-27) was re-graded from the daily price files (data/daily), independently of
score_calls: 116 of 121 checkable grades match when graded at the due day's close (118 at its open). The price math and the
up/down sign are right. Four real problems in how calls are recorded and counted (fixed in code tonight, see below):

1. **Graded at the open of the due day, not its close.** score_calls runs in market hours, so a 5-day call was graded at
   the first cycle after 9:30 on day 5, with that minute's price: 4 sessions plus a gap. Changes 3-5 of 121 grades.
2. **"right" counted the absolute direction even when the call claimed "vs group" or "vs the S&P".** No effect on the
   123 old calls (none had "vs"), but all 117 open calls have it.
3. **A herd of calls counted as many independent pieces of evidence.** The 123 graded calls are only 49 distinct
   stock-day-direction bets and 9 day-direction bets: on Nov 24 alone, 37 "down" calls from 9 agents on the same
   falling group. One wrong market call became ~100 wrong calls. Earned say (10 graded) and rewrites (20 graded) could
   have fired on a single week.
4. **"Don't buy" was recorded as "down".** Many "down" calls are decisions not to act, not forecasts. The PM's reasons:
   "I'm holding off", "Nothing requires an exit", "the default of doing nothing applies", "the basket gate is closed".
   The Level Analyst's: "the desk rule blocks new buys while the basket is below its 10-day average". Skipping a buy
   because a rule's gate is closed is not a prediction that the stock falls.

No damage yet: none of the 123 graded calls carried a probability ("p"), so earned say is still x1 for everyone and no
rewrite was triggered.

## Is the 16% real?

Yes, as a record of what happened: the prices really rose. 18 of 123 right (15%). But it is mostly one bet:

- 112 of the 123 graded calls were "down" (203 of all 240 calls). 94% of the down calls came after the stock had
  fallen over the previous 5 sessions (average -8.3%; 65% after a drop of 5% or more).
- The group then rebounded: the stocks called down rose +11.1% on average over their windows, their groups +9.0%
  (UUUU +20-30%, DNN +16-25%, UEC +10-14%, CCJ +9-12%).
- Against their own group, the down calls were right 40 of 112 (36%): still worse than a coin flip, but most of the
  16% is the group's rebound, not stock picking. The 11 up calls were all right in absolute terms (7 of 11 vs group).
- Our own prompt already says it: "after a 10%+ drop the next 5 days rose 52% of the time (+1.7% on average)" and "in late
  Nov 2026 the team's calls were 90% down and mostly wrong". The skew came back anyway: Dec 1-2 calls are 29 down, 6 up.

**The pattern: after a drop, the agents turn the rules' caution (gate closed, no buy, skipped setup) into "down" calls,
and they pile onto each other's call.** The rules are right to stay out of a falling sector; the agents are wrong to
forecast that it keeps falling.

## The PM first (12 graded calls, 0 right; 21 calls, all "down")

All 21 PM calls are "down". Their reasons describe inaction: no resting order, no holding, basket gate closed, "no fresh
catalyst", "nothing requires an exit", "default of doing nothing". Since Nov 30 its calls carry p 0.52-0.55 with reasons
like "Nothing specific beats a coin flip" and "no clear edge either way": a coin flip recorded as a forecast.

What the fix has to do (through the bench, like every rewrite):
- A call is a forecast with its own reason, never the PM's decision restated. Holding off, a closed gate, no order and
  "nothing requires an exit" mean no call.
- No call when the PM itself says there's no edge (p under 0.6 means leave it out).
- After a sector drop, start from the base rate (rebounds slightly more likely than not) and say what specific fact beats it.
- Read the teammates' calls as one view, not as confirmation: five seats saying "down" because the gate is closed is one fact.
- Bench test: replay the PM's Nov 23-Dec 2 inputs with the old and new instructions; the new one should make far fewer
  calls, no gate-driven "down" calls, and keep its decisions (skip/hold) unchanged. Ship only if the decisions don't change.

Then the same for Level, Risk, Macro, Investigator and Scout (in that order: most graded calls first).

## Keep as they are

The rules (basket gate, setups, sizes) made our good trades and are not part of this fix. Nothing is slowed or muted:
agents keep making calls; only calls that aren't forecasts stop counting.
