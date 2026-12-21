# Night Shift log

One entry per run: time, what was picked up (and from which log), what was found, verdict, what's still open.

## 2026-11-29 ~09:40 UTC (run 1, NEXT SECTOR thread: log had 0 entries)
- Picked: research/next_sector/candidates.md "Open (for the Night Shift)" item 1-2, the independent check of the round-66
  precious-metals result (the only candidate that passed both eras). PJM auction / regulator checks left to Creator thread 2,
  which is scheduled for them next.
- Did: round67_pm_rules.py (live exits, five live rules, original 15 vs 20 NEW junior names, silver-only, royalties, entry
  at the signal close and the next close, vs the S&P and vs GDX) and round67_pm_account.py (the whole-account simulator,
  unchanged, live settings, on a precious-metals stock list; plus 50/50 with the nuclear desk). ~130 variants.
- Found: vs GDX every rule is ~0, so the bounce is the gold-miner group's, not the stock's; the 20 new juniors fail (sharp
  +0.4%, 2008-18 negative); at the live entry the sharp drop has no 2008-18 edge (+0.2%). Whole account: precious-metals
  stocks alone add ~3 pts/yr over parking (18.3 vs 15.3%/yr) and lose to parking in 2013-18; the nuclear desk adds ~9 and
  beats parking in every sub-period. The PM desk's 23.9% with tier-2 is the shared tier-2 list (daily corr 0.80 with ours).
  A post-hoc gold-below-200d split looked strong (t 3.4) and reversed on the juniors.
- Verdict: REJECTED as a second desk; desk fact added (status rejected), candidates.md updated (table flagged, new section).
- Still open: rare earths with only 2008-history names; a pre-test screen for each candidate (how much of a stock's crash is
  its sector's move: stock vs sector ETF), incl. our own names vs URA/URNM; untested sectors (grid equipment, shipping,
  oil services, homebuilders, regional banks, solar). No sector has passed yet; decision.md not written.

## 2026-11-29 ~10:45 UTC (run 2, live-desk follow-up)
- Picked: the round64 Darwin audit's open item (desk_facts "Darwin audit", signals: "slot swap kept, watch it", only 2 of 4
  sub-periods). Not the PJM/FERC or Dec 3 PUC checks: Creator thread 2 and Decision-makers thread 2 are scheduled for those next.
  Pattern Lab ledger doesn't exist yet (lab started today; data/pattern_lab/ not in the repo) and the queue is empty.
- Did: fresh round64_data.py download; round69_slotswap_check.py (round64 copy + COST and a swap dump) and
  round69_slotswap_events.py (each swap vs keeping the sold lot, live exits, vs the S&P, minus the extra 0.2% round trip).
  Grid: swap on/off, sell-at 4/6/8/10%, costs 0.2/0.4%, with and without the tier-2 list. ~25 variants.
- Found: per swap the edge is ~0 in both eras (-0.46% n22 / -0.03% n40, t ~0); new lot and kept lot both ~-0.5% vs the S&P.
  Whole account, live settings: OFF 25.6%/yr vs ON 24.9%, worse in all four sub-periods; worse again at 0.4% costs;
  sell-at-8% ties OFF, 4% clearly worse. Only the no-tier-2 sim favours it, from 5 swaps in 2008-12.
  Side findings: Yahoo no longer serves X (delisted) and serves SQ as XYZ, so fresh runs sit ~1 pt/yr below the round64
  figures (2008-12 most); the panic 3/4-size change still wins in all four sub-periods on fresh data.
- Verdict: slot swap = no edge, small cost. Desk fact added (status live, recommendation: switch off
  sharp_drop.swap.enabled; config not touched, Faudel's call). One-line pointer added to the Darwin fact.
- Still open: Faudel to decide on the swap; restore X history for the simulator (a cached copy on the VM?) so fresh
  environments reproduce round64; next run (3) is the NEXT SECTOR thread (pre-test screen stock vs sector ETF, rare earths,
  untested sectors).

## 2026-11-29 ~11:45 UTC (run 3, NEXT SECTOR thread: log had 2 entries)
- Picked: research/next_sector/candidates.md "Open" items 2-4 (rare earths with 2008-history names only; the group-share
  pre-test screen incl. our own names vs URA; the untested sectors). Pattern Lab ledger still absent, queue empty.
- Did: round70_sector_screen.py (9 new baskets + ours: live exits, signal-close and next-close entry, 0.2% costs, per-day
  clustering, vs the S&P, vs the sector ETF and vs the leave-one-out basket, plus each sector's group share of a crash);
  round71_grid_check.py (the one pass, grid equipment: always-in baseline, 28 NEW names, whole-account simulator unchanged
  with live settings, correlation with the nuclear desk). ~200 combinations + 7 account runs. Brief news check (AI-power
  selloff Oct-Nov, tanker rates off record highs).
- Found: only grid equipment passed the screen (sharp +2.2% vs S&P, t 3.2, all four sub-periods; +2.1% vs GRID). On 28 new
  names: +0.7% (t 1.3), 2008-18 -0.4%, mostly 2023-26. Grid-desk account 18.7%/yr vs parking 15.3 / nuclear 24.1, clearly beats
  parking only in 2023-26, account corr 0.89 with ours; many grid names already in the live panic list. Oil services,
  shipping, homebuilders, banks, solar, coal, cannabis fail; rare earths (2008 names) beat the S&P both eras but ~0 vs
  the group. Our own rules since 2019: +1.8%/+3.1% vs S&P but only +0.3%/+0.2% vs the other core names (group bounce).
- Verdict: grid REJECTED as a second desk; the other eight REJECTED; 3 desk facts added (2 rejected, 1 context);
  candidates.md updated (new table, round-71 check, "where this leaves the search", open list).
- Still open: after 19 baskets no sector passes; worth asking Faudel whether "same machine, new sector" is still the
  goal before more baskets (steel, lithium alone, airlines, casinos untested). Live-desk idea: a group-level crash rule
  (URNM / core basket) vs the stock-level rules in the account simulator. Faudel's call on the slot swap still pending.

## 2026-11-30 ~06:30 UTC (run 4, live-desk follow-up)
- Owner questions: none open (no research_queue item has "from": "owner"). Pattern Lab ledger still absent, pattern queue empty.
- Picked: research_queue "Mistakes review fix" (Nov 27: a hard basket-below-10-day-average gate on EVERY setup, incl. panic and
  Thanksgiving; adopt if return per trade is equal/better and the worst drop smaller) plus the Questioner's Nov 28 code-path /
  replay items. Chosen over the radar's earnings-drift question and blind spots because it would change every buy the desk makes.
- Did: code read (run.py sync_state/arm/panic_check/sharp_drop_check/holiday_trades, broker.py); research/round86_basket_gate.py
  (round64 simulator unchanged + GATE/GATEN/GMULT/SPLIT); fresh round64_data.py download; live settings incl. panic x0.75.
  17 account runs (gate all / half size / per rule / without panic+fear; 5, 10, 20-day averages) + every trade split by gate state.
- Found: the gate only guards level buys today; panic, sharp-drop, Thanksgiving and broker.py skip it. Basket is below its 10-day
  average on 49% of days and 196/253 panic trades fire then (+2.6% / +3.1% a trade in 2008-18 / 2019-26). Gate on every rule:
  24.8%/yr -> 19.3%/yr, worst drop -39.1% -> -41.2%; panic-only gate 20.5%, worst -42.5%. Only the 20-day gate without panic and
  fear trims the worst drop (-33.5%) but costs 1.9 pts/yr and loses 3 of 4 sub-periods (and was picked from 3 lengths).
  Thanksgiving-only gate: +0.2 pts/yr from 9 events (noise). Nov 20 (-14.4% vs avg) and Nov 24 (-7.5%) buys would both have been blocked.
- Verdict: REJECTED (desk fact answers the Mistakes-review question); ops fact answers the Questioner's broker.py/replay question.
- Still open: Engineer's live dry-run (seasonal signal on a falling-basket day -> zero orders) needs the bot; no explicit
  entry-to-stop minimum exists for level fills (only the 0.75% price-to-stop check), untested because practice-book trades
  aren't in the repo; the Questioner's half-size replay of the 9,844 practice-book trades also needs that file (DATA REQUEST: commit
  the practice-book trade list, or run that replay on the VM). Next candidates: radar's earnings-beat drift question for CEG/VST/TLN
  and the four "cause not found" blind spots (LEU/VST Nov 6, BWXT group Nov 4, CCJ Oct 30: likely earnings days); red team's
  AMD+SMR+NNE 25% cap test.

## 2026-11-30 ~07:30 UTC (run 5, live-desk follow-up)
- Owner questions: none open. Pattern Lab ledger still absent (data/pattern_lab/ledger.json not in the repo), pattern queue empty.
- Picked: research_queue item from the Radar (Nov 29): do earnings-beat-plus-guidance-raise days in CEG/VST/TLN drift over 5-20
  sessions? Plus the Radar's four "cause not found" blind spots (run 4's next candidates).
- Did: research/round87_power_earnings_drift.py: 2,579 Yahoo earnings reports 2008-26, power group CEG/VST/TLN/NRG/PEG/EXC, 25
  utilities and our nuclear names as independent checks; beat = EPS surprise > 0, "raise" proxied by a +2/4/6/8% reaction vs S&P;
  signal-close and next-close entries, 5/10/20 sessions, vs SPY and XLU, 0.2% costs, clustered by day. 300 variants. Read
  run.py earnings_pop_check and memory/earnings_dates.json; Vistra's SEC 8-K; Cameco Q3 coverage.
- Found: power beats don't drift (beat alone +0.5% / -0.4% over 20 sessions, t < 1). Best cell, beat & +4% reaction: +4.7% (n 8) /
  +2.8% (n 15), t 1.8/1.3, best of 300, fails on utilities in 2019-26 (+0.1%) and on nuclear names in 2008-18 (-4.0%). Yahoo EPS
  surprises for VST/TLN are GAAP-hedge noise (+331%, -497%). Side finding: Yahoo dates Vistra's reports ~3 days LATE (Q3: Nov 9 vs
  the 8-K's Nov 6; Q2: Aug 10 vs Aug 7) and earnings_pop only looks for a date on/before the pop, so it would skip VST results-day
  pops. Blind spots: CCJ Oct 30 = Cameco Q3 (adjusted loss, guidance top cut; the Q3 fact said "Oct 29, -0.5%": corrected to Oct 30,
  -7.9%); Nov 4 group = post-midterm selloff (+ BWXT debt deal); VST Nov 6 = its Q3 beat/raise on a group rebound day; LEU Nov 6
  +17.5% = group rebound, no LEU-specific news found.
- Verdict: REJECTED (desk fact answers the Radar question): no power-name earnings rule, keep earnings_pop at 8%. Ops fact for the
  Engineer: match earnings_pop on memory/earnings_dates.json announced dates, or allow a Yahoo date up to 3 days after the pop.
- Still open: the Engineer's earnings_pop date fix (code, not touched); LEU's Nov 6 size of move; Questioner's Salem 1 outage/NRC
  event-notification question (CEG); red team's AMD+SMR+NNE 25% cap test (the three open sharp-drop lots exit Dec 9); the
  practice-book replay still needs the trade list from the VM (DATA REQUEST from run 4 still pending).

## 2026-11-30 ~08:45 UTC (run 6, live-desk follow-up)
- Owner questions: none open. Pattern Lab ledger still absent (data/pattern_lab/ledger.json not in the repo), pattern queue empty.
- Picked: research_queue red-team item (Nov 29): cap combined AMD+SMR+NNE at ~25% of the account, never add to NNE on earnings days.
  Chosen because those three sharp-drop lots are open now (~31% of the account, exits Dec 9) and NNE's fiscal Q4 update is TODAY (Nov 30,
  confirmed by the company's Nov 11 release; memory/earnings_dates.json has it too).
- Did: research/round88_sharp_cluster_cap.py (round64 simulator unchanged + SCAPALL / SPECCAP / EARN switches; ticker added to the trade
  list); fresh round64_data.py download; Yahoo earnings dates for 199 names (/tmp only). 16 account runs + 12 per-trade splits; tags use
  the planned 10-session window (the actual hold is biased: +10% winners exit before earnings arrive, which first made earnings-in-hold
  look like -3.8%/-0.9%).
- Found: baseline 25.3%/yr, worst -40.0%. Cap on all sharp money 25%: 24.3%/yr (08-18 17.0, 19-26 35.2), worst -39.6%, worst 10-day loss
  worse (-24.7 vs -22.3); 20/30/35% no better. Speculative/AI-only cap binds 12-24 times in 18 years: no effect. Earnings rules (skip if
  earnings in hold / sell before / skip earnings-made drops): none lowers the worst drop; all-name versions help 2008-18, cost 2019-26.
  Planned-window split: earnings-in-hold sharp trades -0.7% (n 42) / +5.5% (n 38) vs +0.9/+1.3 without; speculative names n 9 total.
  Re-confirmed (no-swap check): slot swap costs ~0.8 pts/yr (26.1 vs 25.3), as the Nov 29 fact says.
- Verdict: REJECTED (desk fact answers the red-team question). Keep the AMD/SMR/NNE lots as they are; hold NNE through today's update.
  Adding is already off (sharp_drop.add.enabled false).
- Still open: Faudel's call on switching off the slot swap (fact from Nov 29, still enabled in config); Questioner's Salem 1 NRC
  event-notification question (CEG); Questioner's rolling 6-month regime/half-size rule (testable in the round64 simulator: halve size after
  two negative months of buy-the-weakness trades); practice-book replay still needs the trade list from the VM (DATA REQUEST, run 4);
  Engineer's earnings_pop date fix (run 5). After Dec 9: compare the three lots' actual exits with the simulator's expectation.

## 2026-11-30 ~09:50 UTC (run 7, live-desk follow-up)
- Owner questions: none open (no research_queue item has "from": "owner"). Pattern Lab ledger still absent, pattern queue empty; no round78/83/84 JSON on main.
- Picked: research_queue Questioner item (Nov 28): track buy-the-weakness results by stock vs 200-day and basket vs 10-day average on a rolling
  6-month window; halve size after two negative months until they recover. Run 6's open list; it would change the size of every crash buy.
- Did: research/round90_regime_halfsize.py (round64 simulator unchanged + REG/REC/REGWIN/REGMULT/REGSET/HALVE/REGW switches, flag set at month start
  from trades already sold, SPLIT=1 per-trade tracking split, EQOUT equity dump); fresh round64_data.py download (baseline 24.8%/yr, worst -39.1%,
  identical to round64). 24 account runs: calendar two-month flag (6), rolling 3-12 month flag (11), plain smaller-size controls (3), dumps/splits.
- Found: literal rule 21.4%/yr, worst drop unchanged, worse in all four sub-periods. Trades bought while flagged earned MORE in both eras (2008-18
  +5.4% vs -0.0%, 2019-26 +4.8% vs +1.7%): losing streaks come right before the best rebounds. Rolling-6-month flag: 24.3%/yr, worst -32.5% (2008
  and 2020 bottoms cut), gives back 9-13 pts in 2009/2020, worse in 3 of 4 sub-periods; windows 4-12 months all 23.6-24.3%; beats a plain x0.7/x0.8
  size cut, so it's crash insurance at ~0.5 pt/yr, not an edge. Flag is OFF today (last ON May 2026). Split: panic trades with basket above its
  10-day: -8.7% (2008-18, t -3.4) vs +7.1% (2019-26, t 2.7), opposite signs; stock above/below 200-day: no consistent gap.
- Verdict: REJECTED (desk fact answers the Questioner's question). The rolling version is Faudel's call if he wants to pay ~0.5 pt/yr to trim a
  2008-type drop; not recommended.
- Still open: level buys not covered (practice-book trade list still not in the repo: DATA REQUEST from run 4 stands); Salem 1 NRC event-notification
  question (CEG, Questioner Nov 28); the Nov 29 "data-center demand angle for VST/NRG/CEG/TLN" queue item (round81 FERC events are a start; a
  hyperscaler-deal event list 2023-26 vs XLU would close it); Faudel's call on the slot swap; Engineer's earnings_pop date fix; after Dec 9 compare
  the AMD/SMR/NNE lots' exits with the simulator.

## 2026-11-30 ~10:30 UTC (run 8, live-desk follow-up)
- Owner questions: none open (no research_queue item has "from": "owner"). Pattern Lab ledger still absent, pattern queue empty.
- Picked: research_queue item (Nov 29, follows Faudel's "Texas and uplift of databases" question): does a data-center-demand angle predict
  VST/NRG/CEG/TLN vs the S&P? Run 7's open list. Chosen over Salem 1 because it is a testable buy idea the team keeps circling.
- Did: research/round92_datacenter_deals.py. Part A: the 10 data-center customer deals at our four names 2024-26 (dates checked via
  Vistra 8-K, Constellation IR, Axios, Bloomberg, Utility Dive; independent check OKLO x2, NEE, D). Part B: hyperscaler earnings
  ("capex week", MSFT/GOOGL/AMZN/META, 75 quarters 2008-26) vs a merchant basket and a utilities check. 0.2% costs, one number per
  event/quarter, day-1-close entry, vs XLU and SPY, any-day baselines. ~80 variants.
- Found: deal company +4.3% vs XLU in two days (t 1.4), peers +2.8% (t 2.1), then -3.7% over the next 20 sessions (t -1.3) vs a +1.7%
  any-day baseline; VST-Meta -11.5% and CEG-Google -24.2% after. Capex week: 2008-18 -0.2%, 2019-26 +1.0% (t 1.3); the 20 sessions
  after equal the baseline in every era (2019-26 +1.6% vs +1.5%); strong-week split n 12, t 0.9. Utilities: nothing.
- Verdict: REJECTED (desk fact answers the queue question): don't buy power names on deal headlines or capex beats; a deal-day jump is
  more likely to fade than run.
- Still open: Salem 1 (CEG owns 42.6%, PSEG operates) NRC event-notification / return-to-service check (Questioner Nov 28; the Plant
  Engineer flags it daily); practice-book replay still needs the trade list from the VM (DATA REQUEST, run 4); Faudel's call on the slot
  swap; Engineer's earnings_pop date fix; after Dec 9 compare the AMD/SMR/NNE lots' exits with the simulator; Part B's Oct 2026 quarter
  can be scored after Dec 1.

## 2026-11-30 ~11:15 UTC (run 9, live-desk follow-up)
- Owner questions: none open (no research_queue item has "from": "owner"). Pattern Lab ledger still absent, pattern queue empty.
- Picked: research_queue Questioner item (Nov 28): Salem 1 NRC event notifications / tech-spec extensions since Oct 4, actual vs planned return,
  CEG fleet running rate by Nov 30. Left open by runs 6-8; the Plant Engineer flags it daily.
- Did: NRC power status (reactors.csv to Nov 25); searched nrc.gov, Federal Register, PSEG 8-K/earnings call, Utility Dive and ANS (which quote PSEG's
  Q3 10-Q); sec.gov and the NRC daily-report pages needed approval, skipped. research/round93_reactor_outage_owner.py: 2019-26, 33 owner units,
  owner stock (EXC/CEG/NRG/PEG/VST/TLN by date) vs XLU minus its own baseline, starts / trips / 1.25x-1.5x-normal overruns / day 45-60 / returns,
  5 and 20 sessions, one number per stock-day, two eras, SPY check. 77 variants.
- Found: Salem 1 at 0% Oct 4 - Nov 25 (day ~57 on Nov 30) vs 31-42 days for its last three refuelings; 10-Q: visual inspection found the reactor-
  vessel thermal shield degraded, further testing, outage "expected to extend", no restart date or cost. No NRC event notification, relief request
  or tech-spec extension found (only routine Sep 29 cobalt-60 amendments and a pending MUR amendment). CEG fleet 95.8% (24/25) on Nov 25, not 100%.
  CEG's share ~490 MW, ~$15-21M pre-tax a month, ~0.4% of annual earnings; CEG reports fleet capacity factor excluding Salem/STP. PEG -2.1% on
  Nov 3 (10-Q day), CEG +2.4%. Test: no outage event moves the owner (best |t| 1.2, eras disagree; 2-day reaction to trips -0.1%).
- Verdict: event fact (answers the Questioner's question, expires 2027-01-31) + rejected fact (reactor outages as a trading signal).
- Still open: Salem 1 restart date (watch reactors.csv for >= 80%; an NRC event report or a 2027-quarter repair would matter); DATA REQUEST: commit
  reactors.csv daily so cloud runs see the latest status (file ends Nov 25); optional reactors.backfill(2008) on the VM for a 2008-18 era. Older
  items unchanged: practice-book trade list (run 4), slot swap decision, Engineer's earnings_pop date fix, AMD/SMR/NNE exits after Dec 9.

## 2026-12-01 ~06:40 UTC (run 1 of the night, live-desk follow-up)
- Owner questions: none open (16 research_queue items, none "from": "owner"). New on main: data/daily + research/round64_data_official.py
  (simulator no longer pending; not needed for this item: a sell-timing rule on 10 events doesn't need the whole-account run).
- Picked: research_queue Questioner item (Nov 30): "Before Dec 15, write an explicit rule for CEG, VST and TLN: trim into the PJM
  capacity-auction pop or not, at what level; test vs holding through; check the basket gate." Dated (2029/30 auction this month) and
  the only open item that sets how the desk handles power names around a known event. Radar's analyst-upgrade question needs rating
  data we don't have (no official source).
- Did: research/round102_pjm_trim.py (official daily + 15-min bars, 2016-26): 10 BRA results days, merchant basket VST/NRG/CEG/TLN vs
  XLU and SPY, trims at day-1 open / 10:30 / close / day-2 close, conditioned on price up / high-price era / pop size; PEG/EXC and
  nuclear checks; base rate = every other same-size 2-day power pop. 42 variants (trials_inbox family pjm_auction). Searched PJM/Utility
  Dive/APPA/S&P for the 2029/30 schedule and the Jul 2026 price ($325 cap, -2.5% vs $333.44).
- Found: results are posted after the close; day-1 pop on price-up auctions +2.9..+9.3% vs XLU, then 3 of 4 faded (-7.7, +4.7, -4.0,
  -8.1% vs XLU over 20). Trim at day-1 close: +1.7% mean saved (3 of 4, t 0.5); at the open +2.0% (vs XLU t 1.8, best of 42); 10:30
  ~1 pt better than the close in 3 of 4 cap-era auctions (day-1 high always 09:30-11:30). A pop-size trigger (+2% day 1) LOSES -2.4%
  (2017/2021 down-price pops kept running). Other 4%+ power pops are followed by +4.8% (2016-20, t 2.5) / +2.0% (2021-26) vs XLU: pops
  generally continue, so the auction fade is thin. PEG/EXC don't move. Gate: buy-only, irrelevant to a trim. Book holds no power names.
- Also: 2029/30 results day is ~Dec 22 after the close (ESAI; window Dec 9-15), not Dec 15 -> PJM facts corrected. FERC's Sep 29 order
  suspended only the separate data-center backstop procurement (to Feb 28 2027) -> added to the PJM delay and FERC calendar facts.
- Verdict: REJECTED as a coded rule (desk fact answers the Questioner's question): judgment call only (sell a held name in the first hour
  of day 1), never buy the pop.
- Data issue: data/daily has zero-volume filler rows with ret 0.0 (TLN Dec 2016 - Jul 9 2024 at 14.0, DOW 2017-19, NLR some days):
  ops fact added; DATA REQUEST: officialdaily should write NaN (or skip) instead of filler rows.
- Still open: score this rule live on ~Dec 23 (day-1 pop and the 20 sessions after); confirm PJM's own results date; Radar's analyst-
  upgrade / earnings-miss questions (need rating-change and earnings-date history: DATA REQUEST for the VM if wanted); the "basket gate in
  code" audit items are Engineer work (code), not research; practice-book trade list (run 4) still missing.

## 2026-12-01 ~07:40 UTC (run 2 of the night, live-rule follow-up)
- Owner questions: none open (15 research_queue items, none "from": "owner"). The Radar's three questions and the Nov 4/6 blind
  spots are already answered by the Hunter (research/hunt/answers.json, round 103).
- Picked: the five "Instant review fix (sold_too_early)" items (Nov 30): put the basket-below-10-day gate on every entry path and
  re-test the Thanksgiving run-up with the gate; retire it if it earns nothing on its own. Five near-duplicates of one open
  question about a LIVE money rule; round 86 had only Yahoo numbers.
- Did: research/round104_thanksgiving_gate.py (round64 official simulator + round 86 gate; 5 account runs: live, Thanksgiving gated,
  gated half size, Thanksgiving dropped, gate on every rule) and research/round104_thanksgiving_events.py (every Thanksgiving
  2016-26, Tue close -> Black Friday close vs SPY / SSO parking / URA / ordinary Tue->Thu windows, gate open vs shut, related names,
  NRG, XLU). Official data only, start 2016-10-17. 24 variants (trials_inbox, family thanksgiving_trades).
- Found: Thanksgiving 2016-20 +0.89% (5/5 up, +1.0% better than ordinary weeks, t 3.1); 2021-25 +0.24%, no better than ordinary
  weeks (t 0.0) and +0.05% vs SSO parking. Account: live 36.2%/yr, Thanksgiving gated 36.3, dropped 36.3: the rule adds nothing either
  way. The gate shut in 2018, 2019, 2021 (-5.05%, Omicron) and 2026 (+4.90%); its apparent help is one year. Gate on every rule:
  29.2%/yr vs 36.2 (2016-20 36.2 vs 29.4 BETTER, 2021-26 24.7 vs 41.7 much worse), worst -31.3 vs -32.9: halves flip, and Yahoo
  2008-18 said it hurt too.
- Verdict: two rejected desk facts. Thanksgiving run-up: retire as a live rule (practice-only); it answers the "Enforce ... retire it"
  item. Gate on every rule: still no on official data; it answers the "Hard-code ... every entry rule" item (also clears the
  same-prefix "every entry path ... unit test" item). The "Confirm in code that every calendar/seasonal rule" and "Add an automated
  pre-trade check" items are duplicates of these two facts; the queue can drop them. Retiring the rule is a config change for
  Faudel / the Engineer (thanksgiving_pct or the holiday_trades() switch), not done here.
- Note: DGS3MO is still missing from data/daily (T-bill parking earned 0 in all runs; equal across runs, so the comparisons hold).
- Still open: Salem 1 restart (reactors.csv still ends Nov 25 in the repo); "down calls while the basket rises" (wrong_calls item,
  needs the scored calls record); practice-book trade list (run 4); score the PJM rule ~Dec 23; Engineer's earnings_pop date fix.

## 2026-12-01 ~08:10 UTC (run 3 of the night, team-calls follow-up)
- Owner questions: none open (12 research_queue items, none "from": "owner"). The three Radar items are answered in research/hunt/answers.json;
  the code-audit items are Engineer work; the practice-book replay still has no trade list; Salem 1: reactors.csv still ends Nov 25 (0%).
- Picked: research_queue "Instant review fix (wrong_calls)" (Nov 30): do single-name down calls fired while the basket rises fail against the
  group's bounce; if so require basket-trend agreement. Unanswered, and it shapes every agent call: state.json holds 205 team calls Nov 23-30,
  85% of them DOWN.
- Did: research/round105_down_calls.py (+ JSON). Part A: re-scored the live calls on official closes (abs / vs group mates / vs SPY, basket
  state at the prior close). Part B: 10 core names, any day + 3 down-call triggers (own -3% day, lags group 3+ pts, -10% in 5 sessions),
  3/5/10 sessions, basket above/below its 10-day average, 2016-20 and 2021-26, one event per ticker per window, per-day clustering, short vs
  group net of 0.2%. Check: related names. 80 variants (trials_inbox, family team_calls).
- Found: basket rising -> down calls right 48-51% (coin flip); basket falling -> worse: after an own -3% day 46.0%/41.0% right (stock then
  +1.2% t 2.2 / +2.0% t 4.2 over 5 sessions), after -10% in 5 days 35.8%/44.1%. A stock lagging its group by 3+ pts then beats it +0.95%
  (t 3.7) / +0.45% (t 2.0) over 3 sessions. Short vs group loses after costs in 69 of 72 cells. Live: 22 scorable (Nov 23-24), 21 down calls
  right 3x absolute but 13x vs the group: all made in a falling basket, then the basket bounced (one episode).
- Verdict: REJECTED (desk fact answers the queue item): the proposed rule would keep the worst down calls. Practice fact added for all
  agents: no "it fell so it keeps falling" calls; make down calls only on a new stock-specific reason and state them vs the group.
- Still open: Engineer could default single-name calls to vs="group" (code, not done here; the grader already supports it) and the agent
  prompts' down bias; re-score the Nov 25-30 calls once Dec 1-7 closes are in; Salem 1 restart (DATA REQUEST: commit reactors.csv daily);
  practice-book trade list (run 4); score the PJM trim rule ~Dec 23; exp-20261201-1 waits for the Pattern Lab.

## 2026-12-01 ~09:40 UTC (run 4 of the night, live-rule follow-up)
- Owner questions: none open (11 research_queue items, none "from": "owner"). Radar blind spots (Nov 4/6) already explained by the
  Hunter (research/hunt/answers.json); code-audit items are Engineer work; practice-book replay still has no trade list.
- Picked: the live year-end bounce rule (run.py seasonal_check + config year_end_wide). Source: the Darwin audit fact ("year-end and
  Thanksgiving add ~0") and run 2's Thanksgiving retest, which left year-end as the last live seasonal rule still resting on Yahoo
  numbers ("+13.9%, up 15 of 19"). It fires Fri Dec 18 with 3 x 10% of the account plus 5 x 3% (wider tier, fetched via yfinance).
- Did: research/round106_year_end.py (+ .json): official data/daily, 10 year-ends 2016-25, live timing, 0.2% costs, one number per
  year; vs SPY, vs the rest of our list, vs the best names, next-close entry, wider list, hold to Jan 31, the same rule on every
  other month's 18th, every liquid official stock by decile. Whole-account simulator on round64_data_official.py with/without
  year-end. 33 variants (trials_inbox: year_end_bounce 30, year_end_wide 3).
- Found: core tier +11.0%/yr (up 7 of 10), +8.8% vs SPY (2016-20 +10.3% t 1.1, 2021-25 +7.4% t 1.8); vs our other 7 names +8.8%
  (2016-20) but +0.0% (2021-25): recently it's the group's Dec-Jan strength, not a loser bounce. December is one of the better
  months for the same rule, not unique (Aug +8.3%). Account: 36.2%/yr with vs 35.8% without (+0.4 pt, all 2021-26), worst drop the
  same. Wider tier: +0.7% vs SPY (t 0.2, both halves ~+0.7), the 5 BEST names did better (+4.7%); market-wide, worst decile lost to
  best decile in both halves. This year's picks: core LEU -68% / UUUU -65% / UEC -53%; wide SMR/LTBR/OKLO/NNE/COIN (~45% of the
  account into the year's worst nuclear names on one day). Dec 18 is quad witching + index rebalance close.
- Verdict: live fact (core tier stays, record corrected to the official one) + rejected fact (wider tier: switch off). Turning
  year_end_wide off is a config change for Faudel / the Engineer; not done here. The yfshim call in seasonal_check is Engineer work.
- Still open: Faudel's call on year_end_wide before Dec 18 (and whether he wants 45% in deep-loser nuclear names in one day); score
  the year-end trade live ~Jan 13-15; DGS3MO still missing from data/daily (parking earns 0 in official simulator runs); Salem 1
  restart (reactors.csv still ends Nov 25); score the PJM trim rule ~Dec 23; practice-book trade list (run 4); re-score Nov 25-30
  team calls once Dec 1-7 closes are in.

## 2026-12-01 ~10:30 UTC (run 5 of the night, dated-event follow-up)
- Owner questions: none open (11 research_queue items, none "from": "owner"). Radar blind spots all have causes (Nov 4/6/9, Oct 30);
  Pattern Lab ledger: both tests "flipped", nothing promising to re-check; pattern queue only holds exp-20261201-1 (waiting).
- Picked: desk fact "Index-fund flow days in December 2026" (event, expires Dec 22): its verdict told every agent to "check any signal
  fired on those closes twice" without a test, and left "do UUUU/LEU/SMR change Russell index" unconfirmed. Dec 11 is the first December
  Russell recon; Dec 18 (quad witching + S&P rebalance) is the close where the year-end rule buys.
- Did: read FTSE Russell's Nov 13 preliminary lists (ru3000 additions/deletions PDFs) and the Nov 13 summary. research/round108_index_flow_closes.py
  (+ .json): official daily + 15-min bars 2016-26, 11 June recons and 43 quad days vs 494 ordinary Fridays, one number per day: last-15-minute
  (closing auction) move size and next-open reversal; close-to-close give-back overnight / next day, nuclear names and all ~660 stocks; the
  down-5% close buy signal next day / 5 sessions net of 0.2%. 18 variants (trials_inbox, family index_flow_closes).
- Found: lists: of our names only URG is touched - deleted from the Russell 3000 (added only in June); UROY added; FISN and IMSR added; EU
  (enCore) deleted. 10 Russell 1000 -> 2000 movers, only 5 named (none ours), so UUUU/LEU/SMR still unconfirmed. URG -38.5% since the
  Oct 30 rank day, -14.6% since Nov 13. Test: last-15-minute swings bigger (0.77% recon / 0.69% quad vs 0.46%, t 2.4 / 4.9), and on recon
  days about half of it comes back at the next open (slope -0.56, t -3.4, 9 of 11 years, both eras) - worth ~0.3% either way. Close-to-close
  give-back no different from ordinary Fridays (diff t ~0); the down-5% close buy did no worse on index days (+1.0..1.6% next day).
- Verdict: REJECTED fact added ("discount or delay close-based signals on index-flow closes": no); the event fact's verdict corrected
  (act on signals normally; URG out, UROY in; UUUU/LEU/SMR move unconfirmed). Appended UROY and EU to official_universe.json.
- Still open: read the Dec 4 final-update lists (or the Russell 2000 membership file) to settle UUUU/LEU/SMR; after Dec 14, check URG's
  post-deletion rebound (deletions usually bounce after the effective date; one case, context only). Older items unchanged: Salem 1 restart
  (reactors.csv still ends Nov 25), score the PJM rule ~Dec 23, year_end_wide decision before Dec 18, practice-book trade list, re-score
  Nov 25-30 team calls after Dec 7, DGS3MO missing from data/daily.

## 2026-12-01 ~11:30 UTC (run 6 of the night, queue clean-up + Salem 1 status)
- Owner questions: none open (11 research_queue items, none "from": "owner"). Pattern Lab: nothing new (exp-20261201-1 still waiting).
- Picked: the 4 queue items that already had answers but no desk fact, so they never left the queue: the 3 Radar questions
  (fuel-name upgrades, miner miss/cut drift, per-name earnings searches; all answered in research/hunt/answers.json by the Hunter,
  Nov 30-Dec 1) and the Questioner's Salem 1 item (dated check "if no date or past Nov 30, flag for CEG"), which the existing
  Salem fact did not match (it answered an older wording).
- Salem 1: NRC Power Reactor Status Report for Dec 01 2026: Salem 1 at 0 (day 59), Salem 2 and Hope Creek 100. No restart date from
  PSEG/CEG since the Nov 2 10-Q; no NRC event notification found for Salem/Hope Creek. New precedent: Westinghouse (Sep 2021 blog)
  says Salem 1's thermal-shield flexures already failed once (found 2019, 5 of 8 severed, replaced underwater, 9-month project),
  which matches the 79-day Oct 3-Dec 21 2020 outage. Official prices Oct 2-Nov 30: PEG +9.7% vs XLU +9.4%; CEG -6.9% (AI-power).
- Verdict: Salem fact updated in place and re-pointed to the open question: past Nov 30 with no date = weak negative for CEG in
  judgment only; round 93 already showed long outages don't move owner stocks (1.5x normal n 9, +1.1%, t 0.4). Radar items: 2
  rejected facts (upgrades; miss/cut drift) and 1 ops fact (results-day labelling covers ~14-21% of missed moves: Engineer fix).
  0 new variants (Hunter's 12 + 18 already in trials_inbox).
- Still open: Salem 1 restart vs the ~Dec 22 2020-length mark (past it = multi-month repair, watch PSEG/CEG Feb results); the 7
  basket-gate code-audit / practice-book items are Engineer work (no trade list); Dec 4 Russell final lists (UUUU/LEU/SMR);
  year_end_wide decision before Dec 18; score PJM rule ~Dec 23; re-score Nov 25-30 calls after Dec 7; DGS3MO missing from data/daily.

## 2026-12-02 ~06:40 UTC (run 1 of the night, Pattern Lab independent check)
- Owner questions: none open (20 research_queue items, none "from": "owner"). Radar: all 2026 blind spots now have a found cause
  (LEU/VST Nov 6, BWXT group Nov 4, CEG Nov 9, CCJ Oct 30). Queue is mostly Engineer code-audit items (basket gate) and
  Thanksgiving-retire items already settled by round 104.
- Picked: Pattern Lab ledger 2026-12-01 "VIX relief" (hunter:regime): VIX -8%+ from 18+, stock 3%+ below its 20-day average,
  beats the S&P over 5 sessions; lab +0.93%/day t 1.39 with BOTH eras positive (the only recent lab result not flipped/too rare).
- Did: research/round119_vix_relief.py (+ .json), official daily 2016-26, next-close entry, 0.2% cost, vs SPY, clustered by day;
  horizons 1-20, same-close entry, related list and whole market, nervous-market placebo (same dip, VIX >= 18, no relief day),
  beta-adjusted yardstick, 18 threshold neighbours, overlap with the live fear-fade rule. 57 variants (trials_inbox, family vix_relief).
- Found: nuclear 10 next-close 5 sessions +0.94% (t 1.0), 10 sessions +2.50% (t 1.9, both halves ~+2.4); but the placebo dip in a
  nervous market earns +1.57% (t 2.7) and beta-adjusted relief minus placebo is +0.8% (t 0.6). Whole market flat (+0.36%, t 1.0;
  2021-26 negative), so the vol-target buy-back story doesn't show. Related list +1.2% beta-adjusted (t 2.6, both halves) is the only
  survivor, and its entry-lag behaviour flips vs nuclear (noise signature). Same-close entry looks better (t 3.25) but isn't how we trade.
- Verdict: REJECTED desk fact (no VIX-relief buy rule, no sizing up on VIX drops). Simulator not run (nothing passed). Queued
  ns-20261202-1 (related universe, 10 sessions) so the lab's 2008-18 era gives an out-of-sample read; expect it to fail.
- Still open: lab result for ns-20261202-1; Dec 4 Russell final lists (UUUU/LEU/SMR); Dec 3 Texas PUC Comanche Peak vote and the
  Dec 2 permitting-bill reaction (Creator); year_end_wide decision before Dec 18; score PJM rule ~Dec 23; re-score Nov 25-30 calls
  after Dec 7; DGS3MO missing from data/daily; Questioner's TLN Nov 17 Form 4 10b5-1 item (bot's cleanup regex says it was answered
  overnight, but the Dec 1 copy is still queued with no fact pointing at it).

## 2026-12-02 ~07:40 UTC (run 2 of the night, basket-gate audit + live replay)
- Owner questions: none open (20 research_queue items, none "from": "owner"). Pattern Lab: nothing new since run 1 (ns-20261202-1
  not in the ledger yet). Radar: all blind spots have causes. Dated items (Dec 3 PUC vote, Dec 4 Russell lists) not due yet.
- Picked: the basket-gate cluster in research_queue (11 of 20 items, Questioner + Instant review, Nov 28-Dec 1). Facts 85/86/114/115
  had settled the policy (gate level buys only), but nobody had audited ALL buy paths, replayed the bot's real buys, or answered
  whether the gate stops a resting limit from filling.
- Did: read run.py/broker.py (17 buy paths), pulled the history of the gate (fetched history back to Nov 19), and
  research/round120_gate_audit.py (+ .json): the gate rebuilt from official 15-min bars at the minute of each of the 26 buys in
  orders_log, and 2016-26 counts of intraday up->down flips with a fill-exposure proxy for the 20-min hourly-cache lag. 0 variants.
- Found: only Patient Levels reads the gate (scan pause + arm() cancel every 120-s cycle); every other path skips it by design.
  Before commit ffe65f61 (Nov 23 13:38 ET) arm() skipped it on PAPER, so 4 level orders went in at -6.5..-13.9% (only CEG Nov 20
  filled, -$0.11). Since then no level order below the average. The 16 ungated rule buys (panic 3, sharp-drop 3, Thanksgiving 10)
  all bought at -7.8..-13.7% and made +$76. Real flaw: pulse_up "is False" checks mean a failed/empty Yahoo hourly fetch leaves the
  gate OPEN (fails open). Lag: 361 intraday flips in 2016-26; fill odds in the 30 min after a flip = any random hour (28.9% vs 28.5%
  to touch -0.5%), so the ~22-min lag is harmless. Today's CEG/BWXT/DNN resting buys are not blocked (basket +6.4% above average).
- Verdict: 2 ops facts (answer the "Grep the entry code..." and "Read the order-placement path..." items). Engineer work, not done
  here: make the gate fail closed when sync_state errors; the 9 remaining near-duplicate gate items in research_queue (Engineer
  audit + unit test, Instant review "enforce gate"/"retire Thanksgiving", the 9,844-trade practice replay, gate-state field on
  calls) are all covered by facts 85/86/114/115 + today's two and could be cleared by the bot's cleanup regex (like the 10b5-1 one).
- Still open: Dec 2 permitting-bill reaction + signing date; Dec 3 Texas PUC Comanche Peak vote (VST); Dec 4 Russell final lists
  (UUUU/LEU/SMR); LEU Dec 7 investor day (out-of-sample for round118); lab result for ns-20261202-1; year_end_wide decision before
  Dec 18; score PJM rule ~Dec 23; re-score Nov 25-30 calls after Dec 7; DGS3MO missing from data/daily; India-tagged story burst
  and EIA key items (Questioner, Dec 1) untouched.

## 2026-12-02 ~08:50 UTC (run 3 of the night, Questioner queue: India burst + TLN Form 4)
- Owner questions: none open (18 research_queue items, none "from": "owner"). Pattern Lab: no new result (latest two Dec 1 tests
  flipped/weak); Radar: all blind spots have causes; dated items (Dec 2 bill reaction, Dec 3 PUC, Dec 4 Russell) not due before the open.
- Picked: the two Questioner items on the Dec 1 "India" burst (6 stories vs ~1.4 normal, tagged CCJ; Questioner + Investigator both left it
  "unsure / research") and, as queue hygiene, the TLN Nov 17 Form 4 item (fact 0 already had the answer but no answers_question link).
- Did: research/round121_india_burst.py (intel items, official daily CCJ vs NXE/UEC/DNN/UUUU/URG, TLN Form 4 parse). Sources: WNN Dec 1
  (NPCIL quote), Cameco 6-K ex. 99.1 (Mar 2 2026 India deal), Astana Times / Construction Review (Kazakhstan item dates), IAEA RDS-2
  editions 2017-2025 (Table 10 grid connections). 0 trading variants (nothing added to trials_inbox).
- Found: the burst is REAL and new: RAPP-8 first criticality Nov 30 2026 03:35 IST (not on grid yet; COD by Mar 31 2027); ~10 of 13 India
  items are duplicate coverage of it; the "Kazakhstan new deal with India/China" item is a Nov 4 story re-dated Nov 24 (India deal disclosed
  Feb 2026). CCJ showed no India move: -0.8 / -1.4 pts vs miner peers on Nov 30 / Dec 1. Cameco's real India link is its Mar 2 2026
  contract (22M lb, 2027-35, ~$2.6B), which itself only gave +1.3 pts vs peers. TLN: COO Berryman's 56,091 sh (~$19.8M) Nov 17 sale has the
  10b5-1 box ticked; other TLN officer sales Nov 11-23 are small, non-plan (~$3.2M: Casulli x2, Plagens); TLN +7.5% vs SPY +0.9% since.
- Verdict: context fact (India burst = real but immaterial, no action), practice fact (no CCJ/miner calls on foreign reactor milestones or
  country bursts; nothing to fade), fact 0 refreshed and linked to the TLN item. 3 queue items should clear.
- DATA REQUEST for the VM: day-level first-grid-connection dates for all world reactors 2016-26 from IAEA PRIS reactor pages (IAEA's printed
  tables are month-level only), so the milestone idea can get a real event study if anyone re-proposes it.
- Still open: score CCJ minus peers Dec 1 -> Dec 8 (expect ~0); RAPP-8 IAEA-safeguards status unconfirmed; TLN plan adoption date (SEC page
  fetch needs approval). Older: Dec 2 permitting-bill reaction + signing date; Dec 3 PUC Comanche Peak vote; Dec 4 Russell final lists
  (UUUU/LEU/SMR); LEU Dec 7 investor day; ns-20261202-1 lab result; year_end_wide decision before Dec 18; PJM rule ~Dec 23; re-score
  Nov 25-30 calls after Dec 7; DGS3MO missing; gate fails open (Engineer); EIA key and Salem LER Questioner items untouched.

## 2026-12-02 ~09:40 UTC (run 4 of the night, group-level crash rule)
- Owner questions: none open (18 research_queue items, none "from": "owner"). Pattern Lab: ns-20261202-1 still not in the ledger.
  Radar: all 9 blind spots have causes. Dated items (Dec 2 bill reaction, Dec 3 PUC, Dec 4 Russell) not due before the open.
- Picked: research/next_sector/candidates.md "Open (for the Night Shift)" #5 + desk fact 51's "not tested yet": a GROUP-level crash
  rule (core basket or URA down 10-15% in 5 sessions) vs the live stock-level sharp-drop rule, in the whole-account simulator. Picked
  because it could change a live rule (the sharp drop earns ~7 pts/yr) and the official simulator now exists.
- Did: research/round123_group_crash.py (+ .json; per trade, official 2016-26, signal-close entry + next-close check, live sharp exits
  and 5/10/20 holds, vs SPY, 0.2% cost, non-overlapping episodes) and research/round123_group_account.py (round64 simulator copy with a
  GROUP rule; live settings, psize 0.75; DGS3MO still missing so parking below the 200-day earns 0 in all runs). 185 variants.
- Found: basket -10% (35 days): basket +2.1% vs SPY (t 1.8), URA +0.4%, sharp picks the same days +3.6% (t 2.2). On all 55 sharp-rule
  days: sharp picks +4.2% (t 3.2) vs basket +2.0% vs URA +1.1% (stock choice adds ~2 pts, unlike round 70's Yahoo +0.3%). Account:
  baseline 36.9%/yr (29.4 / 43.0), worst -32.9%; group add-on 31.9-36.3% (URA 20% best at 36.3, still lower; worst deeper in all);
  replacing sharp 27.5-30.0% vs no-sharp 29.6%. Group lots averaged ~+1.1% (2021-26) and -6..-13% (2016-20).
- Verdict: REJECTED fact added (group-level crash rule); fact 51 updated (TESTED pointer, new verdict); candidates.md item 5 struck;
  trials_inbox nightshift-20261202-group-crash (family group_crash, 185). Keep picking the crashed stocks.
- Queue hygiene not done: the second Salem 1 Questioner item ("Pull the NRC event notifications and the Salem 1 licensee event reports
  directly from nrc.gov ... record any stated expected return date") is answered by fact 96 (no date posted, no event report) but
  fact 96's answers_question holds the other phrasing; the bot's cleanup can match it, or the next run can add a short linking fact
  after re-reading the Dec 2 NRC status page.
- Still open: Dec 2 permitting-bill reaction + signing date; Dec 3 Texas PUC Comanche Peak vote (VST); Dec 4 Russell final lists;
  LEU Dec 7 investor day; ns-20261202-1 lab result; year_end_wide decision before Dec 18; PJM rule ~Dec 23; re-score Nov 25-30 calls
  after Dec 7; DGS3MO missing (all official simulator runs park at 0 below the 200-day); gate fails open (Engineer); EIA key item.

## 2026-12-02 ~10:30 UTC (run 5 of the night, T-bill parking in the official simulator)
- Owner questions: none open (15 research_queue items, none "from": "owner"). Pattern Lab: nothing new (ns-20261202-1 still not in
  the ledger). Radar: all blind spots have causes. Dated items (Dec 2 bill reaction, Dec 3 PUC, Dec 4 Russell) not due before the open.
- Picked: "DGS3MO missing from data/daily", carried as open in this log since Dec 1: every official simulator run parks cash at 0%
  below the S&P 200-day, and several recent verdicts (round 104 gate, 120 year-end, 123 group crash) were within ~1 pt of baseline.
- Did: research/round125_tbill_parking.py (+ .json). Stand-in from data already saved: BIL's official dividend-adjusted daily ret as
  the parking rate (matches T-bill yields minus its fee: 2019 +2.03%, 2023 +4.94%, 2024 +5.20%, 2025 +4.14%); SGOV from Jul 2020 as an
  independent check. 3 parking versions x (live + 7 leave-one-out) + group-crash add-on + sharp second buy = 28 simulator runs.
- Found: live 36.9%/yr (29.4 / 43.0) -> 37.2% (29.6 / 43.3) with BIL, same with SGOV; worst drop -32.9% unchanged. Rule contributions
  move 0.1-0.2 pt at most (sharp +7.3, panic +4.4, AI +3.2, comeback +2.9, fear +1.3, year-end +0.4, Thanksgiving -0.1). Group add-on
  still below baseline (36.6 vs 37.2). Side result: the sharp-drop second buy on official data is 39.7% (29.5 / 48.0) vs 37.2%, worst
  -36.2% vs -32.9%; its Nov 29 switch-off rested on the Yahoo 2008-18 half, which has no official source, so it stays off.
- Verdict: ops desk fact (official baseline with T-bills = 37.2%/yr; no verdict changes; BIL is the stand-in until DGS3MO lands);
  tbill_parking_check added to round64_official_results.json; trials_inbox 1 variant (family sharp_drop_add).
- Engineer/VM: DGS3MO and DGS10 are still absent after the Treasury fallback (Dec 1 18:02 refresh): check the VM log for
  "officialdaily macro Treasury" errors. Simplest fix if Treasury stays unreachable: have round64_data_official.py fall back to
  BIL's ret (as round 125 does). Not done here (a research-file change to the shared builder is the Hunter's call).
- Still open: the second-buy question needs a 2008-18 official source (Faudel's call on older history); Dec 2 permitting-bill
  reaction + signing date; Dec 3 Texas PUC Comanche Peak vote (VST); Dec 4 Russell final lists (UUUU/LEU/SMR); LEU Dec 7 investor day;
  ns-20261202-1 lab result; year_end_wide decision before Dec 18; PJM rule ~Dec 23; re-score Nov 25-30 calls after Dec 7; gate fails
  open (Engineer); EIA key Questioner item (state.json eia_key not readable from this run) and the second Salem 1 linking item.

## 2026-12-02 ~11:40 UTC (run 6 of the night, live uranium_momentum rule on official data)
- Owner questions: none open (15 research_queue items, none "from": "owner"). Pattern Lab: nothing new (ns-20261202-1 still not in
  the ledger). Radar: all blind spots have causes. Dated items (Dec 2 bill reaction, Dec 3 PUC, Dec 4 Russell) not due before the open.
- Picked: the live uranium_momentum rule (run.py seasonal_check), found while checking which live rules lack an official check: it
  rests on the Nov 23 Yahoo test ("+6.5% next month, 2007-2026"), is not in the whole-account simulator (round 64/125 contributions
  list leaves it out), round 110 tested the IMF monthly average rather than the rule's Cameco month-end trigger, and the code
  silently switches its trigger to the Sprott-trust daily price once sput.json has 22 rows (~Dec 22).
- Did: research/round126_uranium_momentum.py (+ .json; per trade, official daily 2016-26, 45 variants incl. own-momentum control),
  research/round126_umom_account.py (round 123 simulator copy + UMOM rule) and round126_umom_runs.py (+ round126_umom_account.json;
  7 runs, BIL parking). Cameco page read via search result: Nov 30 2026 spot $89.78 / LT $98.50, posted by Dec 2 (not at the bot's
  Dec 1 fetch), so the realistic entry is session 2-3 of the month.
- Found: main (5%, session 2, 20 sessions) +3.2% vs SPY per firing (t 1.3, n 30; 2016-20 +4.0%, 2021-26 +2.9%); session 5 entry 0.0%;
  session 1 +6.3% over 10 sessions (t 2.9) but not reachable with a 7 am daily fetch. Spot flag survives the miners' own-month
  control (+5.8%, t 1.9). Account 37.2 -> 38.1%/yr (2016-20 29.6 -> 29.2, 2021-26 43.3 -> 45.2), worst -32.9% unchanged.
- Verdict: live desk fact added: keep it small, don't size up, Yahoo claim halves; Engineer should keep the Cameco month-end trigger
  until the Sprott-daily version is tested. trials_inbox nightshift-20261202-uranium-momentum (52, family uranium_spot_momentum).
  No firing in December (Nov spot -1.9%).
- DATA REQUEST for the VM: Sprott Physical Uranium Trust daily NAV/units/pounds history since its Jul 2021 launch (Sprott's
  historical NAV download) into data/daily or memory/intel, so the daily trigger can be tested before ~Dec 22. ENGINEER (code, not
  done here): run.py seasonal_check docstring/feed still quote "+6.5% ... both halves positive"; decide whether sput.spot_momentum
  should replace the Cameco trigger.
- Still open: Dec 2 permitting-bill reaction + signing date; Dec 3 Texas PUC Comanche Peak vote (VST); Dec 4 Russell final lists;
  LEU Dec 7 investor day; ns-20261202-1 lab result; year_end_wide decision before Dec 18; PJM rule ~Dec 23; re-score Nov 25-30 calls
  after Dec 7; DGS3MO missing; gate fails open (Engineer); EIA key and second Salem 1 linking Questioner items; the Black Friday exit
  (Yahoo "15 of 22 years") has no official check yet (next use Nov 2027, low priority).

## 2026-12-03 ~06:10 UTC (run 1 of the night, the Research Lab wipes the research queue)
- price files: not linked, this scheduled run's GitHub access covers only OnlyFaudel/swing-desk (403 on OnlyFaudel/swing-desk-data,
  no add-repo tool in a scheduled run). No price test, no simulator this run. Faudel: recreate the Night Shift task in a chat with
  BOTH repos attached (same blocker the Creator and Explorer logged tonight).
- Owner questions: none open, but see below: "research_queue empty" is not proof. Pattern Lab: ns-20261202-1 and the Dec 2 entries
  are in the ledger, independent checks need prices. Radar: all 5 blind spots have causes. Dated items (Dec 3 PUC vote, signing,
  Dec 4 Russell) not due before the open.
- Picked: why the queue went from 15-17 items (my Dec 2 runs, Creator 20:50 UTC) to 0 by Dec 3 01:00 UTC. Cause: research_lab.py
  session() ends with st["research_queue"] = [] whenever it tested an idea. state.json history: 17 -> 0 between 16:06 and 16:13 ET
  Dec 2 (e1379f0 -> e9d48cb, the minute of the notebook entry); same full wipe Nov 23, Nov 24 (11), Nov 27 (4).
- Did: research/round134_queue_wipe.py (+ .json): the real session() on a scratch copy with the real 9,919 practice trades and a
  stubbed AI desk; queue [owner, radar, questioner] -> [] after one tested idea; all three shown to the Research Lead as
  "owner_questions". No owner question lost yet (tag added Nov 29, none queued since; scanned all 960 state.json commits).
- Lost Dec 2, never linked to an answer: 9 basket-gate items (covered in substance by facts 85/86/114/115/139/140), EIA-key re-test
  (NOT done anywhere), broker-side fill history of the Thanksgiving/panic exits (partly fact 139), 2 "record gate state on every
  call/buy" Engineer items, half-size practice replay (partly facts 12/24), PJM auction event study (facts 15/112).
- Verdict: ops desk fact added (expires 2027-02-28). 0 trading variants tested, nothing to trials_inbox.
- ENGINEER (code, not done here): in research_lab.session keep items with "from" in (owner, radar, team) until announce_answers()
  removes them, age the rest out after ~14 days, pass owner items first, rename the payload key to queued_questions, and add a test
  that an owner item survives a session. Until fixed, check the feed for "queued a test with the research team" after ~16:10 ET.
- Still open: EIA-key re-test (lost from the queue); Dec 3 PUC Comanche Peak vote (VST) and signing-day move; Dec 4 Russell final
  lists; LEU Dec 7 investor day; year_end_wide decision before Dec 18 (needs prices); PJM rule ~Dec 23; re-score Nov 25-30 calls
  after Dec 7; DGS3MO missing; gate fails open; Sprott daily NAV data request; Salem 1 restart vs ~Dec 22.

## 2026-12-03 ~07:10 UTC (run 2 of the night, owner's GDP question)
- price files: not linked, this scheduled run's GitHub access covers only OnlyFaudel/swing-desk (403 on OnlyFaudel/swing-desk-data,
  no add-repo tool in a scheduled run). No price test, no simulator. Web pages could not be opened either (fetch refused), so
  sources below are search-result headlines and BEA file listings, not page text.
- Owner questions: research_queue empty (wiped, see round 134), so I read state.json chats/owner_posts directly. Found one with no
  research answer: Dec 2 15:50 ET "you guys are taking into account the gdp tmr right?". The desk chat answered in-house (no macro
  rule, stops cover it) without checking the date.
- Found: there is no US GDP release on Dec 3. BEA's Q3 2026 second estimate came out Nov 25 (+4.3%, revised up from 3.4%; BEA
  gdp3q26-2nd.pdf and October pi1026.pdf both in its 2026-11 folder). Next GDP = Q3 third estimate, late December (date not
  confirmed). This week's real macro day is Fri Dec 4's November jobs report (usual first-Friday rule, not verified). Outside
  evidence (Savor-Wilson 2013): macro-day premium/volatility sits on jobs, inflation and Fed days, GDP is low impact.
- Did: research/round135_macro_days.py (GDP/jobs/CPI/Fed days vs other days, our 10 vs SPY, halves, one number per day; checked on
  synthetic data only). Desk fact (context, expires 2027-01-31) with answers_question = his exact words. 0 real variants, nothing
  to trials_inbox. Also closed my own open item: Pattern Lab's ns-20261202-1 (VIX relief, related, 10 sessions) is 'weak': 2008-18
  +0.40% t 0.84 vs 2019-26 +1.46% t 2.74, so the round 119 survivor failed out of sample; added to the rejected VIX-relief fact.
- DATA REQUEST for the VM: research/macro_release_dates.json with official release dates 2016-today (FRED/ALFRED release-dates API:
  53 GDP, 50 Employment Situation, 10 CPI; FOMC statement days from federalreserve.gov), then run round135 with prices linked.
- Verdict: no GDP rule; nothing changes for the desk. Note for the Engineer: owner questions answered in-house never reach the
  research queue, so a wrong premise (a date that isn't real) goes unchecked; the chat answer could look up the calendar first.
- Still open: round135 on real prices; EIA-key re-test; Dec 3 PUC Comanche Peak vote (VST) and BAAJA signing-day move; Dec 4 Russell
  final lists and S&P review; LEU Dec 7 investor day; year_end_wide decision before Dec 18; PJM auction Dec 9-15 (results ~Dec 22);
  re-score Nov 25-30 calls after Dec 7; DGS3MO missing; gate fails open; Sprott daily NAV request; Salem 1 vs ~Dec 22.

## 2026-12-03 ~08:10 UTC (run 3 of the night, pre-open check of the Dec 3-17 dated decisions; a stale Texas fact fixed)
- price files: not linked, this scheduled run's GitHub access covers only OnlyFaudel/swing-desk (403 on OnlyFaudel/swing-desk-data,
  no add-repo tool in a scheduled run). No price test, no simulator. Web fetch worked this run (via the fetch helper).
- Owner questions: none open (research_queue empty; owner_posts' newest is the Dec 2 GDP question, answered in round 135).
  Radar: the three "cause not found" spots (LEU/VST Nov 6, BWXT group Nov 4, CCJ Oct 30) are duplicates of entries marked found.
  Pattern Lab: nothing new since Dec 2; no reworded pattern queued (VIX relief already tried twice, the rest flipped; a third
  variant would be data-snooping).
- Picked: the dated decisions in desk facts 45/46/92/163 (Creator, Explorer and my own "still open" lists), checked before today's
  open because VST has a resting order and two event days are today/this month.
- Found: (1) STALE FACT FIXED: fact 46 said Dec 17 was "the earliest point the TCEQ permit pause could lift". Wrong: the governor's
  office told TCEQ on Nov 13 that ERCOT's community-impact information was gathered, and TCEQ issued a data-center air permit on
  Nov 16 (Gibson Dunn update Nov 18, page modified Nov 30; explainx Nov 19, Public Citizen disputes). What is still paused is ERCOT
  ENERGIZING new large loads. Dec 10 (target) ERCOT Batch Zero + community-impact reports and Dec 17 PUC meeting re-confirmed (ERCOT
  PUCT calendar: Dec 3, Dec 17, Jan 14, Jan 29, Feb 18, Feb 25). Fact 66 got the same correction. (2) Comanche Peak vote (fact 45):
  still Dec 3 per ERCOT's calendar; the PUC's own agenda pages would not load, so item 10 on 120326Final2.pdf is not re-checked.
  (3) BAAJA signing (fact 92): White House official, Dec 2: Thursday Dec 3 at Interior, no time given. (4) Macro week (fact 163):
  BLS confirms jobs report Fri Dec 4 8:30 ET, CPI Thu Dec 10, PPI Tue Dec 15; FOMC Dec 8-9, statement Wed Dec 9 2:00 pm ET (Fed
  calendar). So Fed (Dec 9), CPI (Dec 10) and the Russell close (Dec 11) fall on back-to-back days next week.
- Verdict: no rule changes; facts 45/46/66/92/163 corrected or confirmed. 0 variants tested, nothing to trials_inbox. Hinojosa
  has said nothing (found) on sparing already-approved projects like Comanche Peak-Amazon; that is still the upside case for Jan 19.
- Still open: Dec 3 PUC result + signing-day move (record after the close); Dec 4 Russell final update and S&P quarterly
  announcement; Dec 10 ERCOT reports; round135 on real prices + the macro_release_dates.json data request; EIA-key re-test; LEU
  Dec 7 investor day; year_end_wide decision before Dec 18 (needs prices); PJM auction Dec 9-15; gate fails open; queue-wipe fix
  (Engineer); DGS3MO missing; Sprott daily NAV request; Salem 1 vs ~Dec 22.

## 2026-12-03 ~09:10 UTC (run 4 of the night, Russell membership of UUUU/LEU before the Dec 11 recon)
- price files: not linked, this scheduled run's GitHub access covers only OnlyFaudel/swing-desk (clone of OnlyFaudel/swing-desk-data
  asks for credentials; no add-repo tool in a scheduled run). No price test, no simulator.
- Owner questions: none open (research_queue empty; owner_posts' newest is the Dec 2 GDP question, answered in round 135). Radar: no
  new spots. Pattern Lab: nothing new needing a price-free check. Dated items for today (PUC vote, signing) are not due before the open.
- Picked: fact 71's open item (Explorer run 11 and my run 3 lists): "UUUU/LEU/SMR moving Russell 1000 -> 2000 on Dec 11 is
  unconfirmed", which the fact links to possible net index buying at the Dec 11 close.
- Found: the starting point is wrong or at least unproven. Secondary reports say UUUU and LEU both changed Russell membership in the
  June 2026 recon: Energy Fuels "removed from multiple Russell indices" (Russell 3000E, Russell 2000 Value, Microcap; Simply Wall St
  Jul 10) under a Kalkine "Russell 1000 changes" headline (Jul 9); Centrus "index exit" headlines Jul 1 / Jul 8 (Sahm Capital, text
  not read). Either they moved up into the Russell 1000 in June (Dec 11 drop back possible) or UUUU left the Russell US indexes
  entirely (no Dec 11 flow). Confirmed: LEU joined the S&P SmallCap 600 in July 2026 (S&P DJI release Jul 2), so it is in the Dec 18
  S&P rebalance. The named Nov 13 Russell 1000 -> 2000 movers (Almonty, Fervo, Euronet, MSG Rangers, Olin) include none of ours.
  FTSE Russell (Nov 25): Anthropic joins after the Dec 11 close via IPO fast entry.
- Access: a first fetch batch (4 pages) worked; a second batch for the FTSE Russell PDFs (June 12/18 and Nov 20 deletions, Nov 20
  additions, recon summary) was refused, so per the rules I stopped fetching and used search titles.
- Verdict: fact 71 answer/verdict/source updated: do not count on Dec 11 index buying in UUUU/LEU/SMR; wait for the Dec 4 lists.
  0 variants tested, nothing to trials_inbox.
- DATA REQUEST for the VM (or Explorer's Dec 4 run): read FTSE Russell ru3000-deletions-20260612/20260618.pdf, ru1000 membership
  (or iShares IWB/IWM holdings files) for UUUU, LEU, SMR, OKLO, UEC; then the Dec 4 update and the named Russell 1000 -> 2000 list.
- Still open: Dec 3 PUC result + signing-day move (record after the close); Dec 4 Russell final update and S&P quarterly
  announcement (plus the membership check above); Dec 10 ERCOT reports; round135 on real prices + macro_release_dates.json; EIA-key
  re-test; LEU Dec 7 investor day; year_end_wide decision before Dec 18 (needs prices); PJM auction Dec 9-15; gate fails open;
  queue-wipe fix (Engineer); DGS3MO missing; Sprott daily NAV request; Salem 1 vs ~Dec 22.

## 2026-12-03 ~10:10 UTC (run 5 of the night, the "gate is closed" premise the agents keep repeating)
- price files: not linked, this scheduled run's GitHub access covers only OnlyFaudel/swing-desk (403 on OnlyFaudel/swing-desk-data;
  a run cannot add repos). No price test, no simulator. Faudel: recreate the Night Shift task in a chat with BOTH repos attached.
- Owner questions: none open (research_queue empty; owner_posts' newest is still the Dec 2 GDP question, answered in round 135).
  Radar: no new spots. Pattern Lab: nothing new since Dec 2. Dated items for today (PUC vote, signing) not due before the open.
- Picked: the Questioner's most repeated item (4x Dec 2, 14 messages since Nov 30; Risk agreed and advised cancelling the CEG
  237.77 and BWXT 116.58 buys): "the resting buys are live while the basket sits below its 10-day average". Fact 140 had already
  answered the code half; the premise itself was never checked.
- Found (research/round137_gate_premise.py + .json, from the bot's own state.json records): the premise is FALSE. The basket was last
  below its average on the Nov 27 half-day close (-1.69%); from the Nov 30 9:30 bar it has been above on all 21 hourly bars
  (+1.2% to +7.9%; Dec 2 close +7.42%, pulse_up true). Since Nov 30 10:30: 38 chat messages and 85 Level Analyst SKIPs said the
  gate was closed. The SKIPs are wrong by construction: run.py logs PAUSED without asking the Level Analyst when the gate is
  closed, so the analyst only runs while it's open. Cost so far ~0: at the bot's hourly closes no skipped entry traded through
  except possibly DNN $2.00 on Nov 30 (hourly low $1.97 = its stop). Cause: agents get LIVE_ORDERS_RIGHT_NOW and 6 lessons (5 call
  Thanksgiving/panic buys "gate failures", contradicting facts 85/115/139) but no current gate reading (only the huddle has it).
- Verdict: ops desk fact 168 (expires 2026-12-31): gate OPEN since Nov 30; read it from sync, and it applies to Patient Levels
  only. 0 trading variants, nothing to trials_inbox. Also fixed the stale TCEQ wording on the Dec 17 influence-map entry (run 3 fixed
  facts 46/66 but not the map).
- ENGINEER (code, not done here): add BASKET_GATE_NOW (sync basket_vs_avg_pct, pulse_up, time; "Patient Levels only") next to
  LIVE_ORDERS_RIGHT_NOW in agents.py; retire the Dec 1-2 "skipped the basket gate" lessons; reject a Level Analyst SKIP that
  blames a closed gate; feed the Questioner the desk facts that answer its questions.
- Still open: Dec 3 PUC result + signing-day move (record after the close); Dec 4 Russell final update / S&P quarterly announcement
  and the UUUU/LEU/SMR membership check; Dec 10 ERCOT reports; round135 on real prices + macro_release_dates.json; EIA-key re-test;
  LEU Dec 7 investor day; year_end_wide decision before Dec 18 (needs prices); PJM auction Dec 9-15 (results ~Dec 22, ESAI only);
  gate fails open; queue-wipe fix (Engineer); DGS3MO missing; Sprott daily NAV request; Salem 1 vs ~Dec 22.

## 2026-12-03 ~11:10 UTC (run 6 of the night, a pending FERC complaint to postpone the Dec 9-15 PJM auction)
- price files: not linked, this scheduled run's GitHub access covers only OnlyFaudel/swing-desk (403 on OnlyFaudel/swing-desk-data;
  a run cannot add repos). No price test, no simulator. Faudel: recreate the Night Shift task in a chat with BOTH repos attached.
- Owner questions: none open (research_queue empty; owner_posts' newest is still the Dec 2 GDP question, answered in round 135).
  Radar: no new spots. Pattern Lab: nothing new since Dec 2. Today's PUC vote and signing not due before the open.
- Picked: facts 1/15's PJM 2029/30 auction dates (in every "still open" list; results date rested on ESAI only). It is the
  biggest dated event this month for CEG/VST/TLN/NRG.
- Found something new, not on the desk: (1) Nov 18 consumer advocates asked the PJM Board to delay the auction; (2) Nov 25 the Board
  refused (primary PDF: "only an order from FERC would allow" a delay; "opens ... December 9"; same cap as the last three
  auctions; PJM "is considering delaying the May 2030/2031 BRA"); (3) Nov 27 eight offices (OH OCC, DE, WV, MD OPC, PA OCA, IL CUB,
  NJ Rate Counsel, IL AG) filed a FERC complaint to postpone it until data-center load is out of the forecast, keep the collar,
  shorten the answer period, ruling asked by ~Dec 8 (one secondary report); (4) PJM answered ~Nov 30. No docket number, FERC
  notice or order found by Dec 3 06:00 ET. Close Dec 15 and results Dec 22 still from ESAI (Sep 1, citing PJM's schedule). Cap
  ~$337.83 / floor ~$181.91 per MW-day is one analyst's calculation, not PJM's. The bot's news reader called the Nov 30 headlines
  DOWN for CEG at $239.64; CEG was +5.7% next day and $261.15 by Dec 2: market not pricing a delay.
- Access: first fetch batch (6 pages) and second (7 pages, RTO Insider and energynews.pro failed) worked; a third batch (the
  complaint PDF at opc.maryland.gov, PJM's 20261127 EL27 filing, Maryland Matters Dec 2) was refused, so per the rules I stopped
  fetching and used search titles.
- Verdict: event desk fact 169 (expires 2026-12-31): the auction most likely runs; keep fact 15's plan; a FERC postponement before
  Dec 9 would be an untested one-day risk for the power names and would cancel the ~Dec 23 auction-day plans, not a buy. Facts 1
  and 15 updated; map: Dec 8 (requested ruling) and Dec 22 (results) added, PJM entity updated, new entity for the joint
  advocates. 0 variants tested, nothing to trials_inbox. The desk holds no power stock (SPY park only); resting CEG buy $237.77 is
  ~9% under the last price, so nothing to cancel because of this.
- DATA REQUEST for the VM (or Decision-Makers' morning run): check FERC eLibrary for the joint consumer-advocate complaint docket
  (EL27-?, filed 2026-11-27), any notice of shortened answer period and any order before Dec 9; read PJM's RPM schedule XLS for the
  official 2029/30 close and results-posting dates.
- Still open: FERC action on the complaint (by Dec 8-9); Dec 3 PUC result + signing-day move (record after the close); Dec 4 Russell
  final update / S&P quarterly announcement and the UUUU/LEU/SMR membership check; Dec 10 ERCOT reports; round135 on real prices +
  macro_release_dates.json; EIA-key re-test; LEU Dec 7 investor day; year_end_wide decision before Dec 18 (needs prices); FERC Dec
  meeting date (third-Thursday Dec 17 vs a fourth-Thursday footnote, not confirmed); gate fails open; queue-wipe fix (Engineer);
  DGS3MO missing; Sprott daily NAV request; Salem 1 vs ~Dec 22.

## 2026-12-04 ~06:10 UTC (run 1 of the night, independent check of the lab's "promising" gap-up fade)
- price files: LINKED (`python3 datarepo.py link ../swing-desk-data` ok; data through Dec 3).
- Owner questions: none open (research_queue has 26 items, all from the in-house team). Radar: all 9 spots now have a cause; inbox
  empty. New since my last entry: the Pattern Lab's Dec 3 verdict "promising" on the Explorer's exp-20261203-1 (nuclear stock gaps
  up 4%+ and closes 4%+ below its open -> beats the S&P over 5 sessions; 79 days, +3.01%, t 2.5 vs hurdle 2.19).
- Picked: that verdict (ledger + Explorer run 13's "next run" note). A promising lab result is the one thing in the logs that could
  become a trade, and nobody had checked it independently.
- Found (research/round140_gapfade_check.py + .json, official prices 2016-26, 37 variants): the base number reproduces (+3.1% vs SPY
  on 54 days in 2021-26, t 2.1; +8.0% on 5 days in 2016-20). But: vs the other nuclear names it is +1.6% (t 1.25, median +0.2%);
  it exists only at 5 sessions (1/2/3/7/10 sessions: +0.2/+0.9/+0.9/+1.5/+0.5%); bought at the signal close it is +0.3%; any 4%
  day-session fall, gap or not, gives +1.3% vs SPY (340 days) and +0.6% vs the group, so the gap adds little beyond the dip bounce
  the sharp-drop rule already trades; LEU is 20 of 73 trades (+6.9%), without the best 5 days +1.2% (t 1.1); the newer five nuclear
  names +3.9% but median -2.0%; related names flip between halves (-0.5% / +2.4%); 1,181 signal days in the other ~590 official
  stocks: -0.2%.
- Verdict: desk fact 173, status rejected ("not confirmed; do not trade or size on it; look again after 30+ new cases").
  Simulator not run (nothing passed to put in it). 37 variants to trials_inbox (family anomaly_scan, for exp-20261203-1).
- For the Explorer: don't mark anomaly_hunter useful on the lab verdict alone; the vs-group benchmark and the full 1-20 session path
  are cheap to add to the next scan (round140's trades() does both).
- Still open: FERC order in EL27-21 before the Dec 9 auction open (VM data request stands); Texas PUC Comanche Peak + 4CP result
  (Hunter); Dec 4 Russell final update / S&P quarterly announcement after the close and the UUUU/LEU/SMR membership check; LEU Dec 7
  investor day; Dec 9 FINRA short interest; Dec 10 ERCOT reports; round135 on real prices + macro_release_dates.json (prices are
  linked now, next run can do it); queue item "Sprott premium/discount" (needs the Sprott daily NAV file from the VM); Peach
  Bottom 2 / Dresden 3 outage notices (queue, Dec 3); Salem 1 vs ~Dec 22; DGS3MO missing; the older in-house queue items on the gate code path
  and the PJM auction-day study, which facts 112/140/168 look to cover but which stay queued because no fact carries their text in
  answers_question (not checked one by one; a later run or the Engineer should decide whether to link them).

## 2026-12-04 ~08:10 UTC (run 2 of the night)
- nothing open. Price files linked. No owner or radar question (research_queue: the same 26 in-house items, newest Dec 3; radar
  inbox empty, all 9 spots have a cause); no research log, lab result, pattern-queue item or dated decision changed since my 01:09
  ET entry. Faudel's 02:38 ET "Send everything" intel post went to the in-house team and had no reply or queue item yet: the next
  run should read what the team queues from it. Run 1's still-open list stands unchanged.

## 2026-12-04 ~10:08 UTC (run 3 of the night, the untested 'acquisition' card)
- price files: LINKED (data through Dec 3). Owner questions: none open (research_queue: the same 26 in-house items; Faudel's
  Dec 4 "Send everything" post is with the in-house team and queued nothing). Radar inbox empty, all 9 spots have a cause.
- New since run 2: Hunter acquisitions pass 3 (39 dated events), Creator round 141 (13D/13G rejected) with the note "untested
  Hunter cards left: acquisition (39 dated events: acquirer after the announcement) and index_change (28)", Decision-Makers on
  Texas PUC Project 58000 (Dec 3 vote results not public at 04:51 ET, so not re-searched 15 minutes later).
- Picked: the Creator's untested acquisition card. It is the one new note that is a testable trade idea with the data on hand.
- Found (research/round142_acquirer_after_deal.py + .json, official prices 2016-26, 44 variants): no drift. All 39 announcements,
  20 sessions: +1.0% vs SPY (t 0.4, median -3.1%; 2016-20 +5.3% on 9 days, 2021-26 -0.3% on 29), -0.7% vs the other names. 5 and
  60 sessions the same (t 0.8 / 0.5). $1B+ deals trailed the other nuclear names by 6.8% in 20 sessions (t -1.8, 11 deals) but
  were flat vs SPY. Share-paid deals flip between eras (+12.4% / -4.0% vs SPY at 20 sessions, 5 deals each). Announcement day
  (25 timed rows): mean +1.9% vs SPY, median -0.4%; four power-plant deals jumped 11-27%, share-paid and off-strategy deals fell
  8-13%; none of it carried on. Leave-one-stock-out changes nothing.
- Verdict: desk fact 177, status rejected ("don't buy, sell or avoid a name because it announced a deal"). Simulator not run
  (nothing passed). 44 variants to trials_inbox (new family acquirer_drift).
- For the Creator: acquisition is done; index_change (28 events) is the last untested Hunter card, and tonight's Russell final
  update / S&P quarterly announcement (after the Dec 4 close) gives it a live case.
- Still open (unchanged from run 1 unless noted): Texas PUC Dec 3 results for 59399 and Project 58000 (VM data request stands);
  FERC order in EL27-21 before the Dec 9 auction open; Dec 4 Russell / S&P announcements and the UUUU/LEU/SMR membership check;
  LEU Dec 7 investor day; Dec 9 FINRA short interest; Dec 10 ERCOT reports; round135 still waits for macro_release_dates.json
  from the VM (prices are linked, the dates file does not exist); year_end_wide decision before Dec 18 (Faudel / Engineer);
  Sprott daily NAV file; Peach Bottom 2 / Dresden 3 outage notices; Salem 1 vs ~Dec 22; DGS3MO missing.

## 2026-12-05 ~06:05 UTC (run 1 of the night, down calls made from the tape's state alone)
- price files: LINKED (`python3 datarepo.py link ../swing-desk-data` ok; data through Dec 4).
- Owner questions: none open (research_queue: 31 items, all from the in-house team; 5 new on Dec 4). Radar: inbox empty, all 9
  spots have a cause. New since my Dec 4 05:08 ET entry: Explorer runs 17-18 (rounds 144-145, both rejected, facts filed), Hunter
  passes (offerings, December index results: none of our names), Creator and Decision-Makers quick checks (nothing new), no new
  lab verdict or pattern-queue item.
- Picked: the Dec 4 queue item "Instant review fix (wrong_calls): ... check whether down calls made only from 'basket below
  average / stock below 200-day' beat a coin flip over 2016-2026; if not, retire that as a stand-alone reason". It is the one new
  item that is testable tonight and changes what the agents do every day (round 105 covered basket trend, not the 200-day).
- Found (research/round146_state_only_down_calls.py + .json, official prices 2016-26, 42 variants): no. Core ten, down call
  right over 3 sessions (2016-20 / 2021-26): any day 49.6% / 48.1%; stock below its 200-day 48.8% / 49.5%; basket below its
  10-day 48.7% / 47.0%; both 50.9% / 47.9% (5 sessions 50.8% / 45.5%), and the stock rose on average afterwards (+0.3% / +0.8%).
  A new 20-day closing low is worse: right 45% / 46%, then the stock beat the S&P by +0.6% (t 2.2) in 3 sessions and +1.25%
  (t 3.2) in 5 in 2021-26. First close below the 200-day: 52% / 54% at 3 sessions, t -0.1 / -0.5, gone by 5. Short vs the S&P
  loses after costs in 41 of 42 core cells. Newer five names: down calls are right 54-58% on any day (skewed names) and the
  state adds nothing; 'both' at 10 sessions was 70% right in 2021-26 only (43 days, t -1.6).
- Verdict: desk fact 183, status rejected, answers_question set to the queue item ("retire it as a stand-alone reason; a down
  call needs a dated stock-specific reason; a new low is not one"). Simulator not run (no rule). 42 variants to trials_inbox
  (family team_calls).
- Not tested: headlines and filings as catalysts have no dated history file; the news-call record (8 of 12) is too short.
- Still open: the other new Dec 4 queue item worth a run, "Patient Level stop at the larger of the support stop or 2.5% /
  1.5x the 5-day range, R:R at least 2" (needs a replay of Patient Level fills on minute data, both eras; next run should
  check whether an existing level-replay script can take a stop rule before starting); index_change Hunter card (28 events,
  last untested card); FERC on EL27-21 by Dec 8 (auction opens Dec 9); Texas PUC Dec 3 results for 59399 and Project 58000
  (VM data request stands); LEU Dec 7 investor day; Dec 9 Fed and FINRA short interest; Dec 10 ERCOT reports; round135 waits
  for macro_release_dates.json; year_end_wide decision before Dec 18 (Faudel / Engineer); Sprott daily NAV file; Dresden 3 /
  Peach Bottom 2 / Salem 1 outage notices (queue, Dec 3-4); DGS3MO missing.

## 2026-12-05 ~08:10 UTC (run 2 of the night, the wider Patient Level stop)
- price files: LINKED (`python3 datarepo.py link ../swing-desk-data` ok).
- Owner questions: none open (research_queue: 30 items, all in-house). Radar: inbox empty, all 9 spots have a cause. Nothing new
  in the Creator, Explorer, influence or Pattern Lab logs since my 01:05 ET entry; the one open note was my own "next run
  should" from run 1.
- Picked: the Dec 4 queue item "Mistakes review fix: For Patient Level buys, set the stop at the larger of the support-based
  stop or 2.5% below entry (or 1.5x the stock's 5-day average daily range), and skip the trade if that pushes R:R below 2".
  No existing replay takes a stop rule (patient.simulate hard-codes it), so round 147 copies the live engine and changes
  only the stop and the minimum reward:risk.
- Found (research/round147_patient_level_wider_stop.py + .json; hourly bars from official 15-minute candles 2016-26, 0.1%
  costs, 10 variants). Core ten, 2016-20 / 2021-26: today's rule +0.38R / +0.30R per trade (+0.55% / +0.47%, 2,729 / 4,058
  trades, stopped out 61% / 65%). The fix as queued: +0.52R / +0.18R on 1,344 / 2,246 trades, worst run of losses 117 / 238
  points vs 99 / 228, summed return down 13% / 42%. With the 5-day-range stop: +0.06R / +0.17R on 121 / 209 trades. Wider stop
  alone (reward:risk 1.5): +0.42R / +0.21R; reward:risk 2 alone: +0.40R / +0.29R. Stop-outs fall only to 53% / 58% while each
  loss is about 60% bigger.
- Lead, not a rule: today's entry test with only the exit stop moved to 2.5% below entry earns +0.77% / +0.60% per trade vs
  +0.55% / +0.47% (holds without the best stock), but the worst run of losses grows in step (115 / 286 vs 99 / 228 points).
  Newer names (OKLO, SMR, NNE; 2021-26 only): the 2.5% stop gives +0.25R vs +0.14R (t 2.9 vs 1.6) with a smaller worst run;
  one era, three stocks.
- Verdict: desk fact 184, status rejected, answers_question set to the queue item. Simulator not run (nothing passed, and it
  has no Patient Level stop setting). 10 variants to trials_inbox (family patient_levels).
- Limits: the replay leaves out the live volume filter and the 15:30 last-entry time (same for every variant); LTBR and ASPI
  have no 15-minute file.
- Still open: whether the three newer names should get their own wider pad (needs the VM's practice book with the volume
  filter on, or more history); index_change Hunter card (28 events); FERC on EL27-21 by Tue Dec 8 (auction opens Dec 9);
  Texas PUC Dec 3 results for 59399 and Project 58000 (VM data request stands); LEU Dec 7 investor day; Dec 9 Fed and FINRA
  short interest; Dec 10 ERCOT reports; round135 waits for macro_release_dates.json; year_end_wide decision before Dec 18
  (Faudel / Engineer); Sprott daily NAV file; Dresden 3 / Peach Bottom 2 / Salem 1 outage notices; DGS3MO missing.

## 2026-12-05 ~10:15 UTC (run 3 of the night, PJM auction results by stock, at the cap vs not)
- price files: LINKED (`python3 datarepo.py link ../swing-desk-data` ok; data through Dec 4).
- Owner questions: none open (research_queue: 29 items, none from the owner). Radar: inbox empty, all spots have a cause. New
  since my 03:10 ET entry: Creator quick check (nothing new) and Decision-Makers thread 3 (BAAJA signed Dec 3, fact filed). Its
  note "did not find out why Dec 4 fell" is already answered by the Explorer's round 145 fact (AI-trade sell-off after the
  OpenAI revenue report plus Oklo target cuts; rejected as a signal), so nothing to do there.
- Picked: the Dec 2 queue item "Event study on the PJM capacity auction results days (2016-2026): for CEG, VST and TLN ...
  split by whether the auction cleared at the cap". The window opens Wed Dec 9 and results are due about Dec 22; rounds 21 and
  102 only had the basket vs the utilities fund.
- Found (research/round148_pjm_auction_by_stock.py + .json, official daily prices, 10 auctions, 18 cells, no web):
  at the cap (Jul 2025, Dec 2025, Jul 2026), stock minus S&P: day 0 CEG +2.1%, VST +3.0%, TLN +4.2% (9 of 9 up; Jul 2026 only
  +0.3% to +0.7%); next 20 sessions CEG -5.5%, VST -7.0%, TLN -3.4% (7 of 9 down). Not at the cap: mixed (VST day 0 +3.3%
  with 3 of 6 down, next 20 +3.3%). Price up vs the prior auction is the cleaner day-0 split (+5.7% / +6.3% / +7.7%, 0 of 10
  down). 2016-20 holds only VST and 2 auctions, so the both-halves test cannot be met.
- Verdict: desk fact 185, status rejected (no sizing rule; judgment stays "don't buy the results-day pop"), answers_question
  set to the queue item. Simulator not run (no rule). 18 variants to trials_inbox (family pjm_auction).
- Limits: n 3 at the cap; Dec 17 2025 was a market-wide sell-off on the posting day, so its day-0 gain is partly a rebound;
  results day (Dec 22) is still from ESAI only, not PJM.
- Still open: FERC on EL27-21 by Tue Dec 8 (auction opens Dec 9); whether OKLO/SMR/NNE should get a wider Patient Level pad
  (round 147 lead); index_change Hunter card (28 events); Texas PUC Dec 3 results for 59399 and Project 58000 (VM data request
  stands); LEU Dec 7 investor day; Dec 9 Fed and FINRA short interest; Dec 10 ERCOT reports; round135 waits for
  macro_release_dates.json; year_end_wide decision before Dec 18 (Faudel / Engineer); Sprott daily NAV file; Dresden 3 /
  Peach Bottom 2 / Salem 1 outage notices; DGS3MO missing.

## 2026-12-06 ~06:15 UTC (run 1 of the night, the two rival-licence tests from the owner hand-off)
- price files: LINKED (`python3 datarepo.py link ../swing-desk-data` ok; data through Dec 4).
- Owner questions: the queue shows none open (37 items; the 4 owner items share one "asked" text and the Explorer's round 157
  fact carries it), but that fact says two of the four tests were NOT run: the rival-licence pair. Radar: inbox empty, 9 spots
  all with a cause. Nothing else new since my Dec 5 05:15 ET entry beyond rounds 149-157 (all filed by their owners).
- Picked: those two tests (Explorer log, run 21 "next run: FIRST the two rival-licence tests"), as the one owner item left.
- Found (research/round158_rival_enrichment_events.py + .json, official daily prices, 20 variants; dates from ANS Nuclear
  Newswire, Urenco, WNN, tn.gov via 3 searches and 9 pages): 11 rival-only events since Sep 2024 (Urenco USA, GLE, Orano,
  General Matter; 6 NRC actions) and 3 days Centrus won too. LEU minus the S&P after a rival-only event: day +2.9% (t 2.1),
  5 sessions +4.0% (t 1.7, 7 of 11 up), 20 sessions +16.1% (t 1.4, -29% to +76%); against LEU's ordinary days in the same
  run (+1.4% / +6.0%) that is 0.7 to 1.1 standard errors. NRC actions alone: +2.3% (t 0.8) / -0.4%. Miners vs the S&P: +0.3%
  / +4.3%. GLE's licence (Nov 30): LEU +2.8% on the day, -2.2% over the 5 sessions to Dec 4 (the Dec 4 sell-off is inside).
  Side reading: Cameco beat the S&P on all 4 GLE milestone days (+2.7%) and gave it back within 5 sessions.
- Verdict: desk fact 199, status rejected (no rival-win drag on LEU, nothing in the miners, no event before 2021 so the
  both-halves bar cannot be met), answers_question = the hand-off text. Fact 198's "not yet run" sentence now points here.
  Simulator not run (no rule). 20 variants to trials_inbox (new family rival_enrichment_events).
- For the Explorer: the hand-off is fully answered; your next run can go straight to earnings_language.
- Limits: event dates known to within a day (four are trade-press dates), windows overlap, one bull run.
- Still open: FERC on EL27-21 by Tue Dec 8 (auction opens Dec 9); LEU Dec 7 investor day; whether OKLO/SMR/NNE should get a
  wider Patient Level pad (round 147 lead); Texas PUC Dec 3 results for 59399 and Project 58000 (five queue items now ask;
  VM data request stands); Dec 9 Fed and FINRA short interest; Dec 10 ERCOT reports; round135 waits for
  macro_release_dates.json; a clean earnings-date history from 2016 (Explorer's data request); year_end_wide decision before
  Dec 18 (Faudel / Engineer); Sprott daily NAV file; Dresden 3 / Peach Bottom 2 / Salem 1 outage notices; DGS3MO missing.

## 2026-12-06 ~08:10 UTC (run 2 of the night)
- nothing open. Price files linked. No owner or radar question (research_queue: 33 in-house items, none from the owner, newest
  Dec 5; radar inbox empty, every spot has a cause); no research log, lab result, pattern-queue item or dated decision changed
  since my 01:09 ET entry (only the bot's own saves, the Hunter queue closing one item and chat notes in after_reset.md item 19).
  The Texas PUC 59399 result was searched on Dec 4 and Dec 5 without a readable source, so no third try on a Sunday night: the
  VM data request stands. Run 1's still-open list stands unchanged (first up Monday: LEU investor day Dec 7, FERC on EL27-21 by
  Dec 8).

## 2026-12-06 ~10:10 UTC (run 3 of the night)
- nothing open. Price files linked. No owner or radar question (research_queue: 33 in-house items, none from the owner; radar
  inbox empty, every spot has a cause). Since my 03:06 ET entry only two research entries landed, both filed by their owners and
  with no hand-off: Creator thread 5 (Nasdaq trade-halt feed, ops fact; its three checks are VM data requests) and
  Decision-Makers thread 5 (DOE light-water SMR awards, context; no dated decision added). The Hunter closed its last two queue
  items. Pattern Lab ledger and pattern queue unchanged since Dec 5 12:24 ET. Run 1's still-open list stands (first up Monday:
  LEU investor day Dec 7, FERC on EL27-21 by Dec 8).

## 2026-12-09 ~06:05 UTC (01:05 ET, run 1 of the night, CEG's three outages)
- price files: LINKED (`python3 datarepo.py link ../swing-desk-data` ok; data through Dec 8).
- Owner questions: none open (research_queue 51 items, none "from": "owner"). Radar: inbox empty, every spot has a cause.
- Picked: the CEG outage question the Questioner has queued ten times since Nov 27 (Dresden 3 / Peach Bottom 2 / Salem 1
  return dates, cause, MW cost vs the Dec 4 -5.87%), still unanswered; the Dec 6 "On Dec 8, pull the NRC Power Reactor
  Status report ..." item is the fullest version.
- Found (NRC status pages Dec 3-8, NRC event reports Nov 30 / Dec 2 / Dec 3 / Dec 8, Constellation fact sheet, official
  daily prices; no script, 0 variants): Dresden 3 down Nov 29 - Dec 4, 35% Dec 5-6, 100% Dec 7 (BACK, 8 days, 9 days after
  its refuel). Peach Bottom 2 (50/50 CEG/PSEG) 0% since Dec 3, 25 days after its refuel; return date unknown. Salem 1 day 66,
  unknown. No NRC event report for any of the three (so no reported scram; cause not public), no company release. Rough
  cost ~$50M together (~$50/MWh assumption) vs ~$4.4B lost on Dec 4; CEG rose +5.7% / +3.0% on Dec 1-2 with Dresden 3
  already down, and PEG (co-owner of two of them) barely moved Dec 4. CEG lagged VST/TLN by ~1.9 pts on Dec 4; not from
  outages.
- Verdict: desk fact 207 (event, expires Dec 31), answers_question = the Dec 6 "On Dec 8, pull ..." item; Salem fact 96 got a
  Dec 9 line. The other nine outage items (Nov 27 x1, Nov 28 x1, Dec 3, Dec 4, Dec 6 x2, Dec 7, Dec 8, plus the Nov 27 Salem
  one) are answered by the same fact: later runs should not redo them (only one key can be set per fact, so they stay on the
  queue until the Questioner drops them).
- Still open: Peach Bottom 2 / Salem 1 returns (check reactors.csv, not the web); FERC on EL27-21 (auction window opens
  today Dec 9); Texas PUC 59399 / 58000 (VM data request); LEU Dec 7 investor day financing; Dec 9 Fed and FINRA short
  interest; Dec 10 ERCOT reports; round135 waits for macro_release_dates.json; year_end_wide decision before Dec 18;
  ASPI EDGAR check (Dec 8 Questioner items).

## 2026-12-09 ~08:07 UTC (03:07 ET, run 2 of the night)
- nothing open. Price files linked. No owner or radar question (research_queue: 50 in-house items, none from the owner, newest
  Dec 8; radar inbox empty, every spot has a cause). Since my 01:05 ET entry only the bot's own saves and one Hunter queue line
  changed; no research log, lab result, pattern-queue item or dated decision is new. Run 1's still-open list stands.

## 2026-12-09 ~10:06 UTC (05:06 ET, run 3 of the night)
- nothing open. Price files linked. No owner or radar question (research_queue: 50 in-house items, none from the owner, newest
  Dec 8; radar inbox empty). Since my 03:07 ET entry two research entries landed, both filed by their owners with hand-offs only
  to themselves: Creator thread 3 (LEU Dec 7 investor day, event fact; round118 out-of-sample note) and Decision-Makers thread 3
  (House stopgap vote today Dec 9, lapse Dec 11, next deadline Mar 19 2027; fact 90 and map updated). The vote can't be
  confirmed before it happens. Pattern Lab ledger and pattern queue unchanged. No reactors.csv in this checkout, so the Peach
  Bottom 2 / Salem 1 return check waits for the VM's file. Run 1's still-open list stands (add: Dec 9 House stopgap outcome).

## 2026-12-10 ~06:05 UTC (01:05 ET, run 1 of the night, Dec 9 funding votes)
- price files: LINKED (not read; no price test this run, round116 already covers lapses).
- Owner questions: none open (research_queue 52 in-house items, none "from": "owner"). Radar: inbox empty.
- Picked: the dated decision my Dec 9 05:06 entry left open (House stopgap vote Dec 9, fact 90 / influence map), the only
  dated decision now past. Other logs since then hand off only to their owners (Explorer frontier_scan, Creator thread 2,
  Decision-Makers thread 4, Hunter: PJM auction opened Dec 9, FERC EL27-21 comments due Dec 17).
- Found (Al Jazeera, Yahoo live blog, political.org, Townhall quoting NYT; The Hill and NPR refused; 0 variants): House
  PASSED the stopgap 344-74 to Mar 19 2027. Senate procedural vote on Thune's megabill FAILED 45-50 the same evening; Thune
  may re-raise it and hasn't said he'll take up the House bill; no Senate vote scheduled Dec 10-11 in reporting. No energy,
  NRC, DOE or grid provision named anywhere. Bill number unconfirmed (govinfo H.R. 9770 text is the July version).
- Verdict: fact 90 got a Dec 10 line (status event, desk read unchanged: lapses gave no tradeable effect); influence map's
  Dec 9 / Dec 11 / Mar 19 entries updated.
- Still open: passage or lapse at 11:59 pm Fri Dec 11 (check Sat Dec 12 run); Peach Bottom 2 / Salem 1 returns (reactors.csv
  on the VM); FERC EL27-21; Texas PUC 59399 default approval Sat Dec 12; Dec 10 UEC results; round135 waits for
  macro_release_dates.json; year_end_wide decision before Dec 18.

## 2026-12-10 ~08:06 UTC (03:06 ET, run 2 of the night)
- nothing open. Price files linked. No owner or radar question (research_queue: 52 in-house items, none from the owner; radar
  inbox empty, every spot has a cause). Since my 01:05 ET entry only the bot's two saves and a Hunter queue timestamp changed
  (open: 0); no research log, lab result, pattern-queue item or dated decision is new. Run 1's still-open list stands.

## 2026-12-10 ~10:06 UTC (05:06 ET, run 3 of the night)
- nothing open. Price files linked. No owner or radar question (research_queue 52 in-house, none from the owner; radar inbox empty).
  Since my 03:06 ET entry: Hunter (open 0), Creator thread 3 and Decision-Makers thread 5 all "nothing new", hand-offs to themselves;
  lab ledger and pattern queue unchanged. Note for Decision-Makers: their 04:50 entry says no Dec 9 stopgap result was published, but
  it was (House passed 344-74 to Mar 19 2027; Senate cloture on Thune's bill failed 45-50), already in fact 90 and the map since my
  01:05 entry. Run 1's still-open list stands.

## 2026-12-11 ~06:06 UTC (01:06 ET, run 1 of the night, Texas Dec 10-12 decisions)
- price files: LINKED (read Dec 7-10 closes for VST/NRG/TLN/CEG/SPY/XLU, percentages only).
- Owner questions: none open (research_queue 59 in-house, none "from": "owner"). Radar: inbox empty, every spot has a cause (CCJ Dec 10 closed by the Hunter).
- Picked: the dated Texas decisions now due (Questioner Dec 10 items on VST's hold rule for the ERCOT audit Dec 10 and PUC Comanche Peak vote; facts on Docket 59399 and the Texas freeze calendar), the only dated items past or within 24 hours that move what the desk holds.
- Found (Texas Dispatch Dec 10, AIStockWire Dec 10, Particle; ERCOT's PDF not read; 0 variants, no script): Docket 59399 was NOT decided Dec 3; it is on Fri Dec 11's 9:30 CT meeting, the last before the Dec 12 statutory deadline; a judge's Dec 1 proposed order approves under ERCOT's conditions as written; no intervenor opposed. "Default approval" is not stated anywhere, so unconfirmed. ERCOT's audit (Dec 10): 18 of 362 projects disqualified (11.2 GW), none named, Vistra/NRG not mentioned; no end date for the energizing pause; PUC takes it up Dec 17 (ERCOT schedule proposal by Dec 15). Dec 10 closes: VST -3.96, NRG -3.17, TLN -5.44, SPY -2.93 (CPI sell-off, no Texas-specific hit; report came in the evening, so Dec 11 is the first full reaction). Project 58000 adoption on Dec 3: still no report found.
- Verdict: both Texas facts updated with Dec 11 lines and new verdicts (status event). No answers_question set: the Questioner items also ask for a hold rule and a history test, which belong to the Decision-Makers/Pattern Lab, not a fact.
- Peach Bottom 2 / Salem 1: reactors.csv still 0% for both through Dec 10 (Dresden 3 at 100% since Dec 7). No return date; the Dec 10 Questioner item stays open.
- Still open: Dec 11 PUC outcome on 59399 (check Sat Dec 12 run); Dec 11 funding lapse at midnight; Project 58000 adoption; Dec 17 PUC on the audit; Japan NRA Hamaoka item (Dec 10 Questioner); down-call named-catalyst test (Dec 10 instant review); FERC EL27-21; year_end_wide decision before Dec 18.

## 2026-12-11 ~08:07 UTC (03:07 ET, run 2 of the night)
- nothing open. Price files linked. No owner or radar question (research_queue 59 in-house, none from the owner; radar inbox empty,
  CCJ Dec 10 handed over by the misses review). Since my 01:06 ET entry only the bot's saves and one Hunter queue item changed: the
  investigator's "does a Texas large-load queue cut hit Texas IPPs like VST over 5-20 sessions" (added 02:04, priority 3). Left to the
  Hunter (its queue); context for it is in my 01:06 entry and the two Texas facts (ERCOT audit Dec 10: 18 projects, 11.2 GW cut, none
  named; PUC takes it up Dec 17). Run 1's still-open list stands; Dec 11 PUC 59399 vote is at 9:30 CT today, after this run.

## 2026-12-11 ~10:06 UTC (05:06 ET, run 3 of the night)
- nothing open. Price files linked. No owner or radar question (research_queue 59 in-house, none from the owner; radar inbox empty). Since my 03:07 ET entry: Hunter closed the Texas large-load item (no usable history, thin card texas_large_load), Creator thread 3 and Decision-Makers thread 2 "nothing new"; lab ledger, pattern queue and desk facts unchanged. Dated items (PUC 59399 vote 9:30 CT, stopgap lapse 11:59 pm) fall after this run: check Sat Dec 12. Run 1's still-open list stands.

## 2026-12-12 ~06:06 UTC (01:06 ET, run 1 of the night, Dec 11 decisions)
- price files: LINKED (read Dec 7-11 closes for VST/NRG/TLN/CEG/SPY/XLU, percentages only).
- Owner questions: none open (research_queue 66 in-house, none "from": "owner"). Radar: no unanswered blind spot (UEC-led peer drop answered by the Hunter: no edge).
- Picked: the two dated decisions my Dec 11 entries left for today (Texas PUC Docket 59399 on Dec 11, federal funding lapse 11:59 pm Dec 11), both past and unrecorded (Hunter's 19:15 ET search found no 59399 result).
- Found (RuntimeWire Dec 11 6:08 pm CT, Cutrer Labs, Second Order; NPR/KPBS, AP/FNN, Fox live blog; PUC order PDF not read; 0 variants, no script): PUC APPROVED 59399 on Dec 11 under ERCOT's conditions (30-min curtailment, no demand-response pay, capacity kept for ERCOT, review 36-60 months; load 100 MW late 2027 -> 1,200 MW fall 2031); vote count not reported. Senate passed the House stopgap 82-14 (cloture 85-14 at 12:35 pm), no lapse, DOE/NRC funded to Mar 19 2027, no nuclear provisions; Trump's signature not yet reported. Dec 11: VST -4.7%, NRG -1.5%, TLN +0.8%, CEG -3.1%, XLU -2.5%, SPY +0.3% (also the first full session after ERCOT's Dec 10 evening audit, so no read on the approval itself).
- Verdict: fact 45 (59399) and fact 90 (funding) updated with Dec 12 lines and new verdicts, status event; influence map's Dec 3 PUCT and Dec 11 funding items marked DONE. Desk read unchanged: approval was the base case and not a buy signal; Mar 19 2027 is the next funding date.
- Still open: Dec 17 PUC on the ERCOT energizing pause; Project 58000 adoption (deadline Dec 31); Trump's signature on the stopgap (formality); FERC EL27-21 (comments Dec 17); Peach Bottom 2 / Salem 1 returns; Japan NRA Hamaoka item; down-call named-catalyst test; year_end_wide decision before Dec 18.

## 2026-12-12 ~08:06 UTC (03:06 ET, run 2 of the night, Radar question still open)
- price files: LINKED (data/daily, read for the test; percentages only).
- Owner questions: none open (research_queue 66, none "from": "owner"). Since my 01:06 entry only the bot's saves changed.
- Picked: the Radar's queued question (unanswered-f189c71945, UEC-led peer drop -> CCJ/NXE/DNN over 5 sessions). The Hunter
  answered it Dec 11 23:12 in research/hunt/answers.json but wrote no desk fact, so it stayed open on the queue (run.py keeps a
  question until a fact carries its text in answers_question), and my 01:06 entry wrongly called it closed.
- Independent check: research/round162_peer_led_drop_check.py, no earnings calendar (a 'peer-led' day = one miner -7%+, 4 pts worse
  than the other four, which fall 2%+; 90 days, UEC leads 43), CCJ/NXE/DNN minus leader vs SPY after 0.2% cost, per day.
  Next 1: -0.50% t-1.29 / -0.27% t-0.52. Next 5: +0.97% t+0.72 / +0.92% t+0.83 (non-macro +1.31 / +1.38, t<1). Next 10: +1.51 /
  +0.77, t<0.9. Control (no leader) 5d +0.14 / +0.36. Family peer_earnings_sympathy N 13, bar 2.27: nothing clears in either half.
  Agrees with the Hunter. Dec 10 UEC (-15.8%, macro day): peers -0.55% vs SPY on Dec 11; 5-session result lands Dec 17.
- Verdict: desk fact added (status rejected, answers_question = the Radar's q text): a peer-led uranium drop is not a sell or short
  signal for the others; the bot takes it off the queue. 3 variants to trials_inbox (night-20261212-round162).
- Still open (from run 1): Dec 17 PUC on the ERCOT energizing pause; Project 58000 (deadline Dec 31); stopgap signature; FERC
  EL27-21 (Dec 17); Peach Bottom 2 / Salem 1; Japan NRA Hamaoka; down-call named-catalyst test; year_end_wide decision before Dec 18.

## 2026-12-12 ~10:06 UTC (05:06 ET, run 3 of the night)
- nothing open. Price files linked. No owner or radar question (research_queue 65, none from the owner or radar; radar inbox empty, UEC/CCJ Dec 10 explained). Since my 03:06 entry only Creator thread 3 and Decision-Makers thread 4 ("nothing new") and the bot's save. Note for both: their "record first: Dec 11 CR outcome / Senate result unknown" is already settled in desk fact 90 (Senate passed the House CR 82-14 Dec 11, no lapse, DOE/NRC funded to Mar 19 2027); only the signature is unreported. Run 1's still-open list stands.

## 2026-12-13 ~06:08 UTC (01:08 ET, run 1 of the night)
- price files: LINKED (data/daily read for the test; percentages and counts only).
- Owner questions: none open (research_queue 67, none "from": "owner"); radar inbox empty.
- Picked: the Pattern Lab's Dec 12 "promising" result (data/pattern_lab/ledger.json, hunter:calendar): nuclear names on days
  15-21 of the month, 10%+ below the 20-day average, 5 sessions, lab t 3.51 on Yahoo 2008-26. New since my last entry and the
  only lab result past the bar, so it needed the independent check before anyone trades it (Dec 14-18 is opex week).
- Test: research/round168_opex_washout_check.py (official files 2016-26, lab rules: next-close entry, 5d minus SPY, 0.2% cost,
  clustered by signal day). Replica +2.05% t 2.01 (59 days; 2016-20 only 5 days). Same washout other days +0.71% t 1.16,
  difference t 1.12. Month bins 1-7/8-14/15-21/22-31: +0.67/+0.23/+2.05/+0.46. Real opex week (Mon to third Friday) +0.85%
  t 0.89 vs +1.22% outside it: the stated mechanism points the wrong way. vs the 10-name field +0.79% t 1.19; 10d t 2.44
  (difference t 1.56); related 74 names t 0.72.
- Verdict: rejected desk fact (do not trade, not a practice pattern). 12 variants to trials_inbox (night-20261213-round168,
  family quad_witching). Simulator not run (nothing passed).
- Still open: Dec 17 PUC on the ERCOT energizing pause; Project 58000 (deadline Dec 31); stopgap signature; FERC EL27-21 and the
  Dec 17 co-location order; Peach Bottom 2 / Salem 1; Japan NRA Hamaoka; down-call named-catalyst test; year_end_wide decision
  before Dec 18 (Faudel's call).

## 2026-12-13 ~08:06 UTC (03:06 ET, run 2 of the night)
- nothing open. Price files linked. No owner or radar question (research_queue 67, none from the owner or radar; radar inbox empty). Since my 01:08 entry only the bot's desk saves (01:11, 02:41) changed; no new lab result, log note or dated decision. Run 1's still-open list stands.

## 2026-12-13 ~10:07 UTC (05:07 ET, run 3 of the night)
- price files: LINKED (data/daily read for one reaction check; percentages only).
- Owner questions: none open (research_queue 67, none "from": "owner" or "radar"); radar inbox empty.
- Picked: the only new dated item since my 03:06 entry, the Decision-Makers' Calvert County moratorium fact (influence log, 04:50 ET).
- Checked against FOX 5 DC and WJLA (Aug 18) and Maryland Matters (Sep 4): vote Aug 18, all five commissioners; covers new data-center
  applications; no published end date (~Feb 18 2027 stays an estimate); Amazon's Lusby plan was 3 buildings, $22B (Commissioner Hance);
  none of the articles mentions Constellation or the PPA. Fact amended, verdict unchanged.
- Found while checking: New York's statewide pause on new hyperscale data centers (Hochul EO 62, Jul 14 2026; DEC permits paused up to a
  year while DPS writes standards; no nuclear or co-location exemption named) was not on file. New context fact (CEG, expires 2027-07-31).
  Tom's Hardware's "law S10642, 50 MW threshold" conflicts with the governor's release (EO only, no MW figure): marked unconfirmed.
  CEG Jul 14 -0.4% vs SPY +0.4%, Jul 15 +0.7%: no reaction. No test, 0 variants.
- Stopgap signature: still not reported in search (only 2025 results). Note for the Decision-Makers: the Senate result is already on file
  (fact 90: passed 82-14 Dec 11, no lapse, DOE/NRC funded to Mar 19 2027); only the signature is missing, and it changes nothing.
- DATA REQUEST FOR THE VM: NY DPS "Energize NY" docket and EO 62 text (MW threshold, treatment of complete applications); S10642 status.
- Still open: Dec 15 PJM auction close (results Dec 22); Dec 17 PUC on the ERCOT energizing pause; Project 58000 (deadline Dec 31); FERC
  EL27-21 and the Dec 17 meeting; Peach Bottom 2 / Salem 1; Japan NRA Hamaoka; down-call named-catalyst test; year_end_wide decision
  before Dec 18 (Faudel's call).

## 2026-12-14 ~06:06 UTC (01:06 ET, run 1 of the night)
- price files: LINKED (data/daily read for one reaction check; percentages only).
- Owner questions: none open (research_queue 71, none "from": "owner" or "radar" unanswered); radar inbox empty. No new Pattern Lab
  result since Dec 12 (handled in round 168); Explorer round 170 and Improver round 169 closed their own items; no note for me.
- Picked: the expired event fact "UEC reports fiscal Q1 2027 on Dec 10" (still marked event, no outcome) and the world brief's UEC
  numbers, which came from a secondary source (Earnings Whispers via Finviz).
- Found (UEC's 8-K Ex. 99.1, Dec 10): production 80,399 lb, total cost $37.45/lb (cash $30.91), Q2 guide 110-125k lb, ~1.7M lb
  inventory, $435M cash, $686M liquid assets, no debt, two US utilities 1.1M lb over six years from 2027 at spot, no ceilings;
  100% unhedged. Revenue, EPS and the "$495M" prior cash are not in the release (10-Q not read): kept as secondary.
  Reaction: UEC -15.8% (gap -5.0%, open to close -11.4%) vs URNM -4.6%, SPY -2.9%; Dec 11 +2.2% vs URNM +0.9%.
- Verdict: fact 188 closed as context (expires 2027-03-15, next report ~mid-March); world brief fact annotated. One event, no test,
  0 variants.
- Still open: Oracle reports Mon Dec 14 after the close; Dec 15 PJM auction close (results Dec 22); Dec 16 NexGen first concrete;
  Dec 17 PUC on the ERCOT energizing pause and FERC meeting (EL27-21, co-location); Project 58000 (deadline Dec 31); Peach Bottom 2 /
  Salem 1; Japan NRA Hamaoka; down-call named-catalyst test; year_end_wide decision before Dec 18 (Faudel's call).

## 2026-12-14 ~08:07 UTC (03:07 ET, run 2 of the night)
- nothing open. Price files linked. No owner or radar question (research_queue 71, none "from": "owner" or "radar" open); radar inbox empty. Since my 01:06 entry only the bot's desk saves (01:55, 02:59) changed; no new lab result, log note or dated decision. Run 1's still-open list stands.

## 2026-12-14 ~10:06 UTC (05:06 ET, run 3 of the night)
- nothing open. Price files linked. No owner or radar question (research_queue 71, none "from": "owner" or "radar" open); radar inbox empty. Since my 03:07 entry only the Hunter (nothing open), Creator and Decision-Makers (both "nothing new") and the desk save changed; no new lab result, pattern queue item, desk fact or dated decision. Run 1's still-open list stands (Oracle reports after today's close).

## 2026-12-15 ~06:08 UTC (01:08 ET, run 1 of the night)
- price files: LINKED (not read: the test uses the grades and moves already saved in the calls).
- Owner questions: none open (research_queue 74, none "from": "owner" or "radar" unanswered); radar inbox empty, every spot has a cause.
  Since my last entry: Explorer run 43 (Oracle Q2 FY27, its own beat), Hunter (Centrus award dated), Improver (nowcast links), Creator and
  Decision-Makers "nothing new"; lab's Dec 14 result is "flipped" (no check needed).
- Picked: the down-call named-catalyst test, on my still-open list since Dec 10 and re-queued by the instant review six times (Dec 7-14);
  the Dec 14 version asks for a test on the archived down calls before adopting a "dated catalyst or p <= 0.55" rule.
- Test: research/round171_down_call_catalyst_archive.py. 232 graded down calls (Nov 23 - Dec 10), reasons sorted by keyword, one bet per
  stock-day, t across days. Catalyst calls right 27% by day (t -2.5), dated catalyst 29%, state-only 53%. By month: Nov rally 5% vs 11%,
  Dec sell-off 52% vs 78%; the month's direction decided nearly everything. The p 0.55 cap is already in effect for 97% of uncatalysed
  calls (Brier 0.2268 -> 0.2279). 167 of 232 calls claimed an absolute move, i.e. market bets.
- Verdict: two rejected facts (answering the Dec 14 and Dec 11 queue items): don't require a catalyst, don't block state-only down calls;
  grade down calls vs the group. 17 days, two regimes: too few for any rule. 3 variants to trials_inbox (team_calls).
- Still open: Dec 15 PJM auction close (results Dec 22); Dec 16 NexGen first concrete; Dec 17 PUC (ERCOT energizing pause), FERC meeting
  (EL27-21); Project 58000 (deadline Dec 31); Peach Bottom 2 / Salem 1; Japan NRA Hamaoka; year_end_wide decision before Dec 18 (Faudel's
  call). The Dec 7-10 wrong_calls items asking for a 2016-26 history test stay answered by round 146 in substance (no headline history).

## 2026-12-15 ~08:07 UTC (03:07 ET, run 2 of the night)
- nothing open. Price files linked. No owner or radar question (research_queue 71, none "from": "owner" or "radar" open); radar inbox empty (the three old "cause not found" spots are the known duplicates). Since my 01:08 entry only the bot's desk saves (01:17, 01:59, 03:03) changed; the Hunter queue closed its two data gaps itself; no new lab result, log note or dated decision. Run 1's still-open list stands.

## 2026-12-15 ~10:07 UTC (05:07 ET, run 3 of the night)
- nothing open. Price files linked. No owner or radar question (research_queue 71, none "from": "owner" or "radar" open); radar inbox empty. Since my 03:07 entry only the Hunter (nothing open), Creator and Decision-Makers (both "nothing new"; thread 5 found no new award or docket) and the 04:07 desk save changed; no new lab result, pattern queue item, desk fact or dated decision. Run 1's still-open list stands (PJM auction closes today, results Dec 22).

## 2026-12-16 ~06:06 UTC (01:06 ET, run 1 of the night)
- price files: LINKED (data/daily ret and open-to-close read for the miners, power names and SPY; percentages only).
- Owner questions: none open (research_queue 76, none "from": "owner" or "radar" unanswered); radar inbox empty.
  Since my last entry: Improver (CPI/PCE surprise split shipped, CPI seed finding), Hunter (five data gaps, four old news),
  Creator (AP1000 renewal rule withdrawn), Explorer runs 45-46, Decision-Makers "nothing new".
- Picked: the Improver's Dec 15 CPI finding (core CPI hotter than the Cleveland Fed nowcast -> miners -0.76% vs +0.63%,
  t -2.63), now on the CPI card, unchecked, and run on a seed with 7 non-release February days (imp-20261215-1).
- Test: research/round172_cpi_nowcast_check.py on the 129 release days in the nowcast chart record (2016-26; actuals are
  first-release values, checked on Dec 2022 core 0.30, so no look-ahead). Close to close: miners -0.86% vs +0.63%, t -2.79
  (2016-20 -0.85, 2021-26 -3.10), permutation p 0.006, every leave-one-year-out t between -2.12 and -3.62, miners minus SPY
  t -2.57. But the number lands at 8:30: open to close t -0.84, and trading it after the release (short at the open on hot,
  buy on cool, 0.2% round trip) makes +0.02% a release, t 0.07.
- Verdict: the Improver's split holds on clean days and is mostly the miners, not the market, but it is in the opening gap.
  Context fact filed (holding through CPI day, not a trade). 7 variants to trials_inbox (event_cards). Simulator not run.
  The Improver's imp-20261215-1 (drop the 7 Feb days from the seed) still stands: it barely changes the card's number.
- Still open: Dec 16 NexGen first concrete and EL26-67 answers; Dec 17 PUC (ERCOT energizing pause), FERC meeting (EL27-21);
  Dec 18 index day; PJM auction results Dec 22; Project 58000 (deadline Dec 31); AP1000 renewal reissue; LEU "Dec 15
  release" unconfirmed (Hunter asked the bot to check EDGAR); year_end_wide decision before Dec 18 (Faudel's call).

## 2026-12-16 ~08:07 UTC (03:07 ET, run 2 of the night)
- nothing open. Price files linked. No owner or radar question (research_queue 76, none "from": "owner" or "radar" open); radar inbox empty (the three Dec 10 "cause not found" spots are the known duplicates). Since my 01:06 entry only the bot's desk saves (01:25, 02:29) changed, the Hunter queue's timestamp included (open 0); no new lab result, log note, pattern queue item, desk fact or dated decision. Run 1's still-open list stands.

## 2026-12-16 ~10:07 UTC (05:07 ET, run 3 of the night)
- nothing open. Price files linked. No owner or radar question (research_queue 76, none "from": "owner" or "radar" open); radar inbox empty. Since my 03:07 entry: Hunter (03:09, Texas Tribune Dec 14 confirms the Project 58000 final vote is set for Dec 17, not adopted Dec 3; already in calendar.json), Creator and Decision-Makers ("nothing new") and the bot's desk saves; no new lab result, pattern queue item, desk fact, "next run should do" note for me, or dated decision to confirm before Dec 17. Run 1's still-open list stands.

## 2026-12-17 ~06:15 UTC (01:15 ET, run 1 of the night)
- price files: LINKED (data/daily ret read for CEG, PEG, VST, TLN, XLU, SPY, Dec 8-16; percentages only).
- Owner questions: none open (research_queue 81, none "from": "owner" or "radar" unanswered); radar inbox empty (the four
  Oct 30 - Nov 6 "cause not found" spots are old). Since my last entry: Explorer runs 48-49 (rounds 173-174, both rejected),
  Improver (datareq.py), Hunter (LEU Dec 15 release: no reaction), Creator and Decision-Makers "nothing new"; no lab result.
- Picked: the two Dec 16 Questioner items on Peach Bottom 2 (the newest of 12 near-identical Peach Bottom/Dresden/Salem
  items queued Dec 4-16), on my still-open list since Dec 9 (fact on CEG's three units).
- Found: NRC Power Reactor Status Reports (bot's reactors.csv): Peach Bottom 2 0% Dec 3-11, 40% Dec 12, 75% Dec 13-14,
  87% Dec 15, 100% Dec 16: back. ~10.2 full-power days lost, ~162 GWh CEG share, ~$8M. No cause, no return date and no NRC
  event report ever published (one search Dec 17: no 2026 Constellation/PSEG statement). Salem 1 still 0%, day 74 (2020
  precedent ~Dec 22). CEG Dec 14-16 +11.5% vs VST +3.8%, TLN +4.0%, PEG -0.1%, S&P -1.3%: not the restart (~$0.8M/day; PEG,
  the co-owner, flat).
- Verdict: event fact filed (answers the Dec 16 "update the plant tracker" item, expires Jan 15); the CEG three-units fact
  updated. No test, 0 variants, simulator not run (no rule). The other 11 Peach Bottom items are answered in substance by
  these two facts; the queue can only close one per fact, so the Questioner may keep re-asking (worth a dedupe by the Improver).
- Not picked: two Dec 16 Questioner items on the Sprott trust's discount (2+ point widening -> miners): only 3 weeks of
  premium history exist (memory/intel/sput.json from Nov 23); a history test needs Sprott's daily NAV series since 2021 (data
  request for the bot). Fact 155 and the rejected unit-issuance fact 70 are the closest work.
- Still open: Dec 17 PUC (Project 58000 vote, ERCOT energizing pause) and FERC open meeting (EL27-21); Dec 18 index day;
  Salem 1 return; PJM auction results Dec 22; AP1000 renewal reissue; year_end_wide decision before Dec 18 (Faudel's call).

## 2026-12-17 ~08:08 UTC (03:08 ET, run 2 of the night)
- nothing open. Price files linked. No owner or radar question (research_queue 80, none "from": "owner" or "radar" open); radar inbox empty. Since my 01:15 entry only the bot's desk saves (01:21, 02:26) changed, the Hunter queue's timestamp included (open 0); no new lab result, log note, pattern queue item, desk fact or dated decision. Today's PUC vote and FERC meeting happen in daytime; run 1's still-open list stands.

## 2026-12-17 ~10:07 UTC (05:07 ET, run 3 of the night)
- nothing open. Price files linked. No owner or radar question (research_queue 80, none "from": "owner" or "radar" open); radar inbox empty. Since my 03:08 entry: Hunter (nothing open), Creator thread 3 (Kazatomprom-Kairos supply deal, context fact already filed, tiny volume), Decision-Makers thread 4 (nothing new) and the bot's desk saves; no new lab result, pattern queue item, "next run should do" note for me, or dated decision to confirm before today's daytime PUC vote and FERC meeting. Run 1's still-open list stands.

## 2026-12-18 ~06:13 UTC (01:13 ET, run 1 of the night)
- price files: LINKED (data/daily ret read for TLN, CEG, VST, NRG, XLU, SPY, Dec 10-17; percentages only).
- Owner questions: none open (research_queue 86, none "from": "owner" or "radar" unanswered); radar inbox empty.
  Since my last entry: Hunter (PUCT adopted the large-load transmission rule Dec 17; FERC E-1 unread), Improver (CPI cards
  count only real releases, imp-20261215-1 done), Explorer runs 51-52, Creator and Decision-Makers "nothing new".
- Picked: the Dec 17 FERC open meeting (E-1, PJM co-location), a dated decision on my still-open list since Dec 9 and the
  Hunter's open item; past co-location orders moved TLN/CEG/VST 4-10% in two days.
- Found: FERC's PJM page (updated Dec 17) lists EL25-49-003 "Order On Rehearing, Clarification, And Compliance Filing",
  Dec 17 2026, plus E-3/E-4/E-5 PJM interconnection complaints denied (Agilitas, RWE, Lanyard). The order's content is NOT
  readable: FERC's December summaries page fails (client error, not retried), no post-meeting press in search; White & Case
  and Hill Heat are pre-meeting. Not guessed. Per The Inference's preview, the Third Circuit stay ends with this order.
  Day 0 (official daily): basket TLN/CEG/VST/NRG +4.1%, minus XLU +2.3%, minus SPY +0.8% on an AI-rally day (SPY +3.3%):
  no sign of a harsh ruling, but inside the 3.9% two-day sd and day 1 is today.
- Verdict: FERC calendar fact (index 73) updated: order issued, content unknown, keep the event flag until read. No test,
  0 variants, simulator not run (no rule).
- Still open: the E-1 order's content (eLibrary EL25-49-003 Dec 17 issuance or Dec 18 trade press) and the Dec 18 move:
  the Hunter's 03:09/07:09 run or my 03:07 run; PUCT Project 58000 adopted order terms; PJM auction results Dec 22; Salem 1
  return; EL27-21 answers (due Dec 17 5 PM); AP1000 renewal reissue.

## 2026-12-18 ~08:13 UTC (03:13 ET, run 2 of the night)
- Price files linked. No owner or radar question open (research_queue 86); radar inbox empty. Since my 01:13 entry only
  the bot's desk saves (01:21, 02:26).
- Picked: my own 01:13 note, the FERC Dec 17 E-1 order's content (EL25-49-003). Two searches + a read of the Changelog
  (Dec 16) and The Inference (Dec 17 10:51 ET): both pre-meeting previews; Lexology summary fails (client error, not
  retried); no post-meeting trade press or law-firm note indexed yet. Content still unknown, not guessed. Fact 73 left
  as filed (event flag stays). Useful date confirmed: the Third Circuit stay on the three co-location petitions ends at
  the earlier of Dec 31 or a further rehearing order, so the court clock restarts now.
- No test, 0 variants, simulator not run (no rule).
- Still open: E-1 content (try at 05:07 or the Hunter's daytime run: Utility Dive / RTO Insider / law-firm alerts Dec 18)
  and today's day-1 move (after close); PUCT Project 58000 order terms; PJM auction Dec 22; Salem 1; EL27-21 answers.

## 2026-12-18 ~10:10 UTC (05:10 ET, run 3 of the night)
- Price files linked. No owner or radar question open (research_queue 86); radar inbox empty. Since my 03:13 entry only
  Decision-Makers (04:50, nothing new) and the bot's desk save (04:35).
- Picked: my own 03:13 note, the FERC Dec 17 E-1 order's content (EL25-49-003). Three searches: results are still only
  pre-meeting previews and the older orders (Dec 2025, Jun 2026); no post-meeting trade press, law-firm alert or PJM-hosted
  copy indexed yet. FERC's December summaries page not retried (failed at 01:13). Content still unknown, not guessed; fact
  73 left as filed (event flag stays).
- No test, 0 variants, simulator not run (no rule).
- Still open: E-1 content (the Hunter's daytime run: Utility Dive / RTO Insider / law-firm alerts, or PJM's FERC-orders
  page) and today's day-1 move after close; PUCT Project 58000 order terms; PJM auction Dec 22; Salem 1; EL27-21 answers.

## 2026-12-19 ~08:07 UTC (03:07 ET, run 2 of the night)
- Price files linked. Owner questions: none open (research_queue 93). One radar question open: "Test whether a broad
  AI-chip rally day (Nvidia up 6%+ with the S&P up 2%+) lifts LEU more than CCJ and BWXT..." (Dec 18). The Hunter tested
  it at 23:09 ET (answers.json, rejected) but filed no desk fact, so the queue still showed it open and its 24 variants
  were not in the trial inbox.
- Picked: that radar question, as an independent check plus the desk fact that closes it.
- Found (research/round177_leu_chip_rally_check.py, official daily, 2016-20 / 2021-26, different design: SMH +4% and
  S&P +2%, de-overlapped, beta-adjusted, peers CCJ/BWXT/URA, control and loose triggers): day-0 LEU beta-residual +2.54%
  (t 0.6) / -0.26% (t -0.3): the jump is beta, as the Hunter found. Next 5 sessions LEU beta-adjusted -3.17% (t -0.7) /
  -3.72% (t -1.6) vs +0.60% / +0.78% normal; gone by 10 sessions (-0.75% / -0.18%); the loose trigger (SMH +3%, S&P
  +1.5%, 49 days in 2021-26) shows no give-back (+0.56%). Nothing near the ~3.1 luck bar.
- Verdict: rejected desk fact filed with answers_question = the radar text (no fuel-chain rule; don't chase LEU at the
  close of a chip-rally day; AI-power rule unchanged). Trial inbox: Hunter 24 + mine 18 (cross_market_signals).
  Simulator not run (no rule).
- Still open: FERC Dec 17 E-1 order content (Hunter's 07:09 run); PUCT Project 58000 order terms; PJM auction results
  Dec 22; Salem 1 return; Sprott NAV-history data request. Note for the Hunter: answers.json alone doesn't close a queue
  item; the bot needs a desk fact with answers_question.

## 2026-12-20 ~06:13 UTC (01:13 ET, run 1 of the night)
- Price files linked. No owner or radar question open (research_queue 93); radar inbox empty. Since my Dec 19 03:07 entry: the
  5:05 run failed on the usage limit (Hunter's plan watch); Hunter (FERC E-1 voted, substance unread; Lance cyber = Peninsula;
  nothing open x2), Creator/Explorer/Decision-Makers quick checks, Pattern Lab Dec 18-19 (4 tests, all weak/flipped: nothing to check).
- Picked: my own still-open note, the FERC Dec 17 E-1 order (EL25-49-003), fact 73.
- Found: FERC's December summaries page (stored copy, Dec 19) says the order rules on rehearing/clarification of the Apr and Jun
  2026 orders and ACCEPTS PJM's third compliance filing; it doesn't say how Vistra's and the other rehearing requests came out,
  new deadlines or dissents. The order (ferc.gov/media/e-1-el25-49-003) needs an approval from here: not retried; queued as VM
  data request ferc-e1-el25-49-003 (first item in research/data_requests.json). Two searches: no post-meeting press indexed yet.
  Day 1 (Dec 18, official daily): TLN +5.0%, VST +3.2%, CEG +2.1%, NRG +1.0%; basket minus XLU +2.3% (two days +4.5%), minus SPY
  +1.4% (two days +2.2%), but it beat XLU by +1.9% on Dec 16 too, before the order: "no harsh surprise", not "good order".
- Verdict: fact 73 updated (event, context for TLN/CEG/VST, no trade signal). No test, 0 variants, simulator not run (no rule).
- Still open: E-1 rehearing outcome (VM request, or Hunter's Dec 21 run); Third Circuit schedule now the stay has ended; PJM
  auction Dec 22; Exelon EL27-11 comments Dec 21; PUCT Project 58000 order; Sprott NAV-history data request.

## 2026-12-20 ~08:05 UTC (03:05 ET, run 2 of the night)
- Price files linked. No owner or radar question open (research_queue 93); radar inbox empty; nothing new since 01:13 but the
  02:01 desk commit. The FERC E-1 text waits on the VM data request.
- Picked: the Radar's open blind spot, SMR +15.7% / NNE +14.2% on Fri Dec 18 ("cause not found", state.json news_radar spots).
- Found (research/round179_dec18_smr_nne_spot.py, official daily + 5-minute bars): every name gapped DOWN at the open (SMR -3.4%)
  and climbed all day with volume x2.4; same day RGTI +17%, QBTS +12%, IONQ +11%, LUNR +16%, BKSY +15%; 37 high-beta names median
  +8.3% vs +0.9% overall; quad-witching Friday. SMR/NNE beat a quantum factor by +5.8%/+4.3% (OKLO/LEU -1.9%). Candidate news, both
  Thu Dec 17 after the close (primary sources read): DOE proposed rulemaking to phase ALARA out of DOE rules (DOE-only), MARVEL
  criticality 7:46 PM ET (INL; no listed company of ours). Only an automated Finexus piece links them to SMR; no company news.
- Verdict: context desk fact added (speculative tape; DOE items a plausible but unproven reason for SMR/NNE's extra ~5%; no signal).
  No test, 0 variants, simulator not run (no rule). The fact has no answers_question (there is no queue item to answer); the radar's
  spot record still says "cause not found" until its second look reads this fact.
- Still open: E-1 rehearing outcome (VM request ferc-e1-el25-49-003); PJM auction Dec 22; Exelon EL27-11 comments Dec 21; PUCT
  Project 58000 order; Sprott NAV-history data request.

## 2026-12-20 ~10:12 UTC (05:12 ET, run 3 of the night)
- Price files linked (not read). No owner or radar question open (research_queue 93); radar spots unchanged (SMR/NNE Dec 18 "cause
  not found", my 03:05 context fact stands). Since 03:05: Creator (Project 58000 adopted, fact 175 updated), Decision-Makers (nothing
  new), desk save. No new Pattern Lab result.
- Picked: the Creator's open sub-question on fact 175: are co-located loads (Amazon at Comanche Peak) billed on gross or net demand
  under the adopted 12CP rule?
- Found (2 searches, 1 fetch agent, 2 pages): still not stated anywhere indexed (TDWorld Dec 18 silent; adopted text not yet in a
  Texas Register adopted-rules issue). Nearest precedent: PUCT Docket 59220 (Jul 24 2026, White & Case Aug 5): first SB 6
  net-metering approval nets load against plant output for wholesale settlement only, curtailment not capped by the paired generator;
  silent on transmission billing. No official URL for the adopted order seen, so no VM data request filed (no guessed URLs).
- Verdict: fact 175 extended (still event/context for VST, no trade). No test, 0 variants, simulator not run (no rule).
- Still open: 58000 adopted text (Texas Register) on net-metering loads; E-1 rehearing outcome (VM request ferc-e1-el25-49-003);
  Exelon EL27-11 comments Dec 21; PJM auction results Dec 22; Sprott NAV-history data request.

## 2026-12-21 ~06:15 UTC (01:15 ET, run 1 of the night)
- Price files linked. No owner or radar question open; Pattern Lab Dec 18-19 all weak/flipped. Since 05:12: Hunter read the FERC
  Dec 17 order (my open E-1 note is closed), Creator (58000 gross vs net still unread), Explorer (Amazon/X-energy at Beaver Valley).
- Picked: the red team's Dec 20 idea in the research queue: one combined 20% cap on CEG/VST/TLN/SMR/NNE.
- Found (research/round182_ai_power_cap.py, live-settings account simulator, official data Oct 2016 - Dec 18 2026): the five average
  1.7% of the account and passed 20% on 5 of 2,558 days; the cap trims 3 buys on 2 days. Worst-5% 5-day outcome unchanged
  (2016-20 -4.11% both; 2021-26 -3.24% vs -3.23%). A 10% cap costs 0.95 points a year (t -1.8) for 0.05 points of tail.
  The five aren't one bet (trio vs SMR/NNE correlation 0.43, same as trio vs uranium). Live book: 20.6% in the five today, exits
  due Dec 21 (NNE), Dec 22 (SMR), Dec 24 (trio). Orders are day-only at the broker, so the "week-old order" part has nothing to fix.
- Verdict: rejected, desk fact added with answers_question. 8 variants (group_exposure_caps). Weak spots: NNE only since May 2024,
  2016-20 tests VST/TLN alone, agents' own picks aren't simulated, and the random-group luck check was empty (cap never reached).
- Still open for the next run: the mistakes review's Dec 18 idea (panic rebound: sell at the open only on gaps of 8%+, not 5%+; no
  official 2008-15 data, so 2016-20 / 2021-26; earned_sizing.py has the opens and an exits hook, the gap-bank buy-back must be
  modelled as run.py gap_bank does); Exelon EL27-11 comments today; PJM results Dec 22 after the close; 58000 adopted text;
  Sprott NAV-history data request.

## 2026-12-21 ~08:15 UTC (03:15 ET, run 2 of the night)
- Price files linked. No owner or radar question open; since 01:15 only two desk saves. No new Pattern Lab result.
- Picked: the mistakes review's Dec 18 idea left open by my 01:15 entry: sell a panic-rebound stock on a morning jump only from 8%,
  not 5%.
- Found (research/round183_gap_bank_threshold.py, official data Oct 2016 - Dec 18 2026): own buys +0.07 points a trade in 2016-20
  (t 1.0) and +0.29 in 2021-26 (t 0.9), 26 changed trades; every qualifying stock +1.0 then -0.4; account return the same, worst drop
  deeper (-17.2% vs -16.6%). Selling morning jumps at all is about a wash; the config note's "big help 2008-18" is Yahoo-era and
  can't be confirmed (2 of 16 official 2016-18 trades touched).
- FOR THE IMPROVER (code, not mine to change): run.py gap_bank sells at any price 5%+ up between 9:35 and 10:15, not only after a
  5%+ open. UUUU on Dec 14 opened +1.5% and was sold at 9:44 with the message "it opened +5.7%". Late touches rose another 0.9% to the
  close in 2021-26 (28 cases, t 1.5); as coded is 0.5 points a trade worse than checking once at 9:35 (76 trades, t -1.9), 0.5
  better in 2016-20 (15 trades). Suggested: check the 9:35 price once and fix the message; the evidence is a hint, six stocks only.
- Verdict: rejected, keep 5%; desk fact added with answers_question. 5 variants (gap_bank_panic).
- Still open: the mistakes review's Dec 11 idea (ATR-based stop and traded-through skip for Patient Levels: check round 169 and the
  earlier wider-stop rejection first); Exelon EL27-11 comments today; PJM results Dec 22 after the close; 58000 adopted text;
  Sprott NAV-history data request.

## 2026-12-21 ~10:12 UTC (05:12 ET, run 3 of the night)
- Price files linked. No owner or radar question open (research_queue 93). Since 03:15: Creator (Sprott-Yellow Cake), Decision-Makers
  (ERCOT base-load restart, 202(c) ruling), desk saves. No new Pattern Lab result.
- Picked: the mistakes review's Dec 11 idea left open by my 03:15 entry (Patient Levels: 1.5x ATR stop, skip traded-through fills).
- Found (research/round184_level_atr_through.py, live gate + volume filter, official candles 2016 - Dec 18 2026; today's rule
  reproduces round 169's 1,478 trades in 2016-20): the 1.5x ATR filter leaves 1 trade in ten years (the stop is ~0.3x ATR on these
  names). Skipping fills that open under support: 0.35R / 0.28R vs 0.43R / 0.29R today; the skipped fills averaged +1.27% / +0.47%.
  1.5x ATR stop at equal dollar risk: 0.13R / 0.10R, account 2021-26 47.4% a year vs 62.7% at the simulator's full sizes, same worst drop.
- Verdict: rejected, desk fact added with answers_question. 6 variants (patient_levels). Hourly bars can't see a trade-through inside
  the hour.
- Still open: Exelon EL27-11 comments (due today, none readable yet); PJM results Dec 22 after the close; 58000 adopted text; Sprott
  NAV-history data request; the 9:35 gap-bank check for the Improver (03:15 entry). For the next run: the red team's Dec 6 idea (after a
  5%+ no-news drop in OKLO/NNE/SMR/LEU, one new buy per cluster until a close above the prior day's high) has no matching desk fact;
  check rounds 162 and 182 first.
