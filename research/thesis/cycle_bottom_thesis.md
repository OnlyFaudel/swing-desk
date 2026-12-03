# The cycle-bottom thesis (written Dec 2, 2026)

Faudel, Dec 1: "The rules only trust what they can test, so the bot has no place for a view like the sector is near a
cyclical bottom. Write it up as a thesis in the Jackpot format." Evidence: `cycle_bottom_evidence.md` (sections 1-7,
every number sourced and dated). History check: `research/round130_thesis_drawdowns.py` -> `history_check.json`.
Machine-readable version (what the Saturday report checks): `thesis.json`.

**Status: open, graded as a view, not a bet.** The core holding stays at 0% until the 2011-2020 test runs on the VM's
Tiingo prices (see the end).

## The claim

Uranium shares are in an equity correction inside a commodity upswing, not at the start of a 2011-2016-style bust:
**CCJ closes at or above 75% of its Jan 28, 2026 high on some day by June 30, 2027.**

That means getting back half of the fall. CCJ's lowest close was 43% of its high, on Nov 20. It was 49% on Nov 30 and
50% on Dec 2. The 75% line is +49% from the Dec 2 close. CCJ stands for the group: URA, URNM and NLR fell the same way
from the same Jan 28 high.

"Bottom" here means the share prices, not the uranium price. Uranium itself is at a record. Cameco's month-end long-term
(term) price was US$98.50/lb on Nov 30, the highest in its series since 1996. Spot was $89.78. The 2011-2016 bust was a
bust in the commodity (spot -87%, term -69%). This is a different kind of fall: CCJ -50.9% from its high to Nov 30
while the term price rose and the S&P 500 was -5.9% from its own high.

My odds: **about 50%**. The history check gives 62%, and I shade it down for the reasons in "The case against".

## What has to happen (checked by code)

- **The milestone:** a CCJ close at or above 75% of its Jan 28, 2026 close (adjusted, official prices), on any day by
  2027-06-30.
- **Deadline:** 2027-06-30. That's late enough to cover Kazatomprom's 2027 guidance, Cameco's Q4 results, the 2026
  contracting totals (all ~February 2027) and a market reaction to them.

## Evidence (four kinds)

1. **Data: the commodity is rising, not falling.** The term price is at a series high: $98.50 at end-Nov 2026, up from
   $98.00 in October and $29.00 at the March 2018 trough. Term is above spot, which is what a market looks like when
   utilities need to lock in supply.
   https://www.cameco.com/invest/markets/uranium-price
2. **Filing: US utilities are covered to 2029, then mostly uncovered.**
   - Unfilled requirements for 2026-2035 are 186 Mlb of a 360 Mlb maximum (52%).
   - 2031-2034 are 69-94% unfilled. Utilities usually contract 3-5 years ahead, so the window for those years is
     2026-2029.
   - Source: EIA 2025 Uranium Marketing Annual Report. https://www.eia.gov/uranium/marketing/index.php
3. **Data: global contracting has been below replacement for 13 straight years.**
   - About 116 Mlb was contracted in 2025, against about 179 Mlb of reactor needs.
   - About 3.1 billion lb of needs are uncovered through 2045.
   - Source: UxC, via Yellow Cake. https://www.yellowcakeplc.com/uranium-market/
4. **Filing: a demand date the bear case can't move.** The US waivers for Russian enriched uranium end no later than
   Jan 1, 2028, pulling demand to Western conversion and enrichment.
   https://www.nrc.gov/reading-rm/doc-collections/fact-sheets/uranium-import-ban.html
5. **News: supply discipline.**
   - Kazatomprom cut its 2026 plan about 10% and said it won't return to full levels "at this time" (WNN, 2025-08-22).
     https://world-nuclear-news.org/articles/kazatomprom-to-lower-uranium-production-in-2026
   - Management says 2027 will be "broadly consistent with 2026".
     https://discoveryalert.com/analysis/kazatomprom-uranium-production-outlook-september-2026/
   - Its new acid plant slipped to Q3 2027-Q1 2028.
     https://www.kazatomprom.kz/en/media/view/Kazatomprom%20announces%201H2026%20Financial%20Results
   - Kazakhstan plans a strategic reserve by the end of 2027. How much of it takes mined uranium off the market isn't
     set yet.
6. **History: the cycle research.**
   - Commodity slumps last longer than booms, and a long fall says nothing by itself about the end (no duration
     dependence). IMF WP 99/155: https://econpapers.repec.org/RePEc:imf:imfwpa:1999/155
   - Super-cycles run 30-40 years and peak 16-20 years after the start. If uranium's upswing began at the 2016-18
     trough, it is about 8-10 years in: mid-cycle by those averages, not late. This is an analogy, not a forecast.
     https://www.nber.org/papers/w18874 and
     https://desapublications.un.org/working-papers/super-cycles-commodity-prices-mid-nineteenth-century
7. **News: the selling looks like flows, not fundamentals.**
   - From late August the miners traded with small caps and liquidity proxies, not with uranium.
   - Sprott is a fund sponsor, so not neutral.
     https://sprott.com/insights/uranium-miners-a-liquidity-shock-not-a-broken-thesis/
   - Forecasts went up while the shares fell: the IEA's 2026 outlook raised its 2050 nuclear capacity to 886 GW, from
     728 GW a year earlier (Stated Policies). https://world-nuclear-news.org/articles/energy-crisis-reinforces-comeback-of-nuclear-power-says-iea

## History check

**Method.** `history_check.json`, on official prices from 2016 on. The names are CCJ, NXE, UEC, DNN, UUUU, URA, URNM,
NLR and LEU. An episode is the first close at or below half of a name's 2-year high. Success means getting back to 75%
of that high within 146 sessions (Dec 2 to Jun 30).

**Results, with the term price higher than a year earlier (like now):**
- 31 episodes, 24 with the full 7 months.
- **15 of 24 succeeded (62%).**
- As independent market events (names falling within a month of each other count once): **8 of 13**.
- After the 50% line, the median further fall within 7 months was -10.8%. The worst was -60.4%.
- 6 months later, the median was +50.5% (75% were up). 12 months later, the median was +122.9% (87% were up). The
  2020 and 2025 rebounds pull these medians up.

**How much weight it carries:**
- Only two earlier falls caught 4 or more names at once: March 2020 and April 2025. Every name got back to 75% both
  times.
- Both were market-wide crashes with a fast rebound. This one is sector-only, with the S&P near its high. So the
  closest cases are n=2, and not really alike.
- The bust years (2011-2015) aren't in this data. Official prices start in 2016, and the earlier half needs the VM's
  Tiingo prices. The term price was falling in only 3 episodes here, all in 2017.

## Dated tests

These are graded as "fact" expectations in `research/world/expectations.json`; the Sunday World Brief grades them after
their deadlines.

| id | by | the thesis expects | counts against it | odds |
|---|---|---|---|---|
| thesis-2026-12-02-01 | 2027-02-28 | Kazatomprom's 2027 production guidance (100% basis) has a midpoint at or below 30,000 tU (2026: 27,500-29,000) | above 30,000: back toward full output; also a kill trigger | 80% |
| thesis-2026-12-02-02 | 2027-02-28 | Global term contracting for 2026 (UxC's total, as quoted by Cameco's Q4 results or UxC) is at least 90 Mlb (42.2 Mlb by Sep 15; 2025: ~116) | under 90: utilities are still waiting, the timing case wins | 60% |
| thesis-2026-12-02-03 | 2027-06-30 | The Sprott Physical Uranium Trust trades at or above its NAV on at least one day, so it can issue units and buy uranium again (it was ~15% below in late October) | still below NAV all the way: the 2021-24 buyer stays switched off | 55% |
| thesis-2026-12-02-04 | 2027-06-30 | **No** definitive (binding) US AP1000 order is announced. The thesis doesn't need one: uranium demand comes from the reactors already running | an order would raise the odds, not lower them | 65% |

Cameco's 2027 plan (Q4 results, ~Feb 2027) is where test 02's number will come from. Read it for two more things,
which aren't graded: whether utilities are still deferring, and how fast the record term price reaches Cameco's
realized price ($65.78/lb in Q3 2026 against a $96.50 term price).

## Prove-it-wrong triggers

- **CCJ closes below 36.8% of its Jan 28 high**, which is 15% under the Nov 20 low. A fall that deep is a new leg down,
  not a retest. Checked every day by code.
- **The term price is below $85/lb at a month-end** (Cameco's page, which the bot reads every month). That's a 14% drop
  from the record, and the upswing framing breaks. Checked by code.
- **Test 01 comes out wrong**: Kazatomprom guides 2027 above 30,000 tU, so supply discipline is ending. Graded in
  February.

Any trigger means the thesis is graded Wrong. If CCJ then reaches 75% of its high within 12 months of the deadline, the
grade is Early, as on the Jackpot desk.

## The case against, and the answer

The case against is section 7 of the evidence file, as its holders make it. In short:

1. **"Bottom" can't mean uranium; it's at a record.**
   - Answer: agreed. The claim is only about the shares. The commodity is the reason the correction should end, not the
     thing that bottoms.
2. **Utilities are covered to ~2029, hold inventory, and contracted ~3% less than 2025's pace by Sep 15. TD Cowen's
   model shows a 2030-33 surplus.**
   - This is the strongest point, and why the odds are a coin flip rather than the 62% base rate.
   - Answer: the 2031+ needs are mostly uncovered (52% of 2026-35, 69-94% of 2031-34). Those years have to be bought
     in the next three years, and 13 straight years below replacement can't run forever.
   - Test 02 grades whether the buying has started.
3. **AI power buyers want speed, which favors gas.**
   - True for 2027-2030 electricity.
   - Answer: uranium demand comes from the reactors already running (restarts, uprates, life extensions), and the claim
     doesn't need a new reactor on time. Test 04 bets the slippage continues.
4. **Delivery keeps slipping (no AP1000 order, Palisades late, Darlington late and over budget, Oklo).**
   - Answer: same as 3. The pre-revenue builders aren't the bet.
5. **Valuations were rich and earnings estimates are falling.**
   - Partly answered by the 50% fall.
   - Cameco's contracts reprice slowly: floors in the mid-to-high $70s, ceilings near $160, Q3 2026 realized price
     $65.78 against a $96.50 term price. So the record price reaches earnings over 2027-2030.
   - Not a full answer: if estimates keep falling, the multiple stays down.
6. **Supply is coming, and the young companies keep issuing shares.**
   - Dilution is real for OKLO, SMR and NNE, which is why the bet is CCJ.
   - On uranium supply: Kazatomprom is flat (test 01), US output is small, and Niger's material may go to non-Western
     buyers. That one cuts both ways.
7. **The shares had run far ahead.**
   - Yes: URNM tripled from April 2025 to January 2026, and the fall gave back about half.
   - The history check counts what happened after falls of this size with the term price rising.
8. **Flow-driven selling can go on regardless of fundamentals.**
   - Yes. That's why there's a price trigger, and why this is graded as a view rather than bet.
   - The sign to watch is test 03: SPUT back at NAV means the marginal buyer is back.

## The bet: why not yet

The Jackpot desk bets on "a slip or an early approval the market isn't expecting", at odds well above what options
price in. This thesis is a broad view at about even odds, and its catalysts are dates everyone knows. Under the desk's own
rule ("say no thesis when nothing clears the bar"), it doesn't clear the bar for a bet.

It's graded anyway, which is the point of writing it down: the milestone and triggers by code, the tests by the World
Brief. It becomes a bet if the odds move clearly. For example, test 02 at or above 100 Mlb and SPUT at NAV before the
milestone is hit would justify a CCJ call spread under the Jackpot rules: expiry at least 3 months past the deadline,
paying at least 3x if CCJ reaches the line, size from the ladder.

## The core holding

It stays at 0%, as decided Dec 1, until the 2011-2020 core test runs. That test has to run on the VM, because Tiingo's
prices can't leave it.
- The Tiingo download finished at 7:43 PM tonight: 13 tickers, 2010-2017.
- The check against our official prices runs tomorrow evening.
- The test is the next piece of work, and its results go to Faudel privately.

This thesis doesn't change that rule. A view at even odds is not a reason to hold the core.
