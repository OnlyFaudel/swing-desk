# Creator log

One entry per run: time, thread, what was found, verdict, what the next run should do.
Rotation: 1 insiders/holders -> 2 government/regulators -> 3 people -> 4 idea lab -> 5 data scout -> 1 ...

## 2026-11-29 08:55 UTC, thread 1 (insiders and big holders)
- Built the full official insider record: SEC Insider Transactions Data Sets (every Form 4, 2006 to 2026 Q3, 83 quarterly zips)
  for the 85-stock universe -> research/insider_trades_edgar.csv.gz (all open-market buys + officer/director sales >= $10k).
  Scripts: round66_insider_edgar.py (build), round66_insider_buys_test.py (buys), round66_insider_sells_check.py (sells).
- Buys: 8 variants (any >= $10k, >= $50k, CEO/CFO >= $100k, clusters of 2+ / 3+ insiders in 30 days, $250k+ in 30 days,
  and buys into a 20%+ fall). None works in both eras; win rates 43-50%, medians negative. Buys after a 20%+ fall look good
  (+4.5% / +6.0% in 20 days) but any 20%+ fall already gives +0.9% / +3.4% without insiders (t ~1 for the difference).
  Verdict: REJECTED fact added. Note agents.py's whale prompt and intel.py's note still say insider-buy clusters "matter";
  the rejected fact now overrides that for the agents. (Not edited: outside this run's file scope.)
- Sells: heavy/clustered insider selling is followed by slightly BETTER returns vs SPY (+0.4% to +0.9% in 20 days). Updated
  the existing "Insider sales in general" fact with the 18-year evidence.
- Current (Sep 15 - Nov 28 2026, EDGAR submissions API): only open-market buys were URG (CFO + VP Finance, Nov 11, $0.65-0.67;
  stock now $0.49) and ASPI (small, Sep). TLN/OKLO selling is mostly 10b5-1. 13G round for Sep 30: Global X / VanEck
  each own 5-7% of OKLO, SMR, LTBR, NNE, LEU (ETF-flow crowding). No activist 13D in our names. Facts added (context).
- Gaps: CCJ, NXE, DNN insiders report on Canada's SEDI, not EDGAR. 13F: the SEC 13F data set for Q3 2026 holdings
  (filings Sep-Nov 2026) is not out yet (latest covers filings to Aug 31); check in December.
- Access notes: SEC blocks User-Agents with the github noreply email; the repo's UA "SwingDesk research swingdesk.bot@gmail.com" works.
- Next run: thread 2 (government and regulators): NRC ADAMS licensing milestones for OKLO (Aurora COL), TerraPower/Kemmerer,
  SMR/TVA, Palisades restart status; DOE/LPO awards; FERC/PJM co-location and the Dec 2026 PJM auction; uranium import rules
  (Russian ban waivers end 2027, Section 232). Then congressional trades in our names (House Clerk / Senate eFD).

## 2026-11-29 ~14:00 UTC, thread 2 (government and regulators)
- Sources: Federal Register API (official, no key; 142 nuclear/uranium documents Aug-Nov 2026 + presidential documents since
  Apr 2025), ANS Nuclear Newswire (articles 8300-8620, readable by id: ans.org/news/article-NNNN/), energy.gov, House Clerk
  2026 PTR bulk index + PDFs. Script: research/round72_federal_policy_events.py (15 federal events 2019-2026, stock vs SPY).
- Price check: government "wins" are priced. 2026 NRC permits/rules, DOE pilot criticality, CEG's $5B DOE loan and the Senate
  permitting bill all gave ~0 on the day and the reactor names fell over the next 20 sessions. Big one-day moves only on
  surprises: May 23 2025 EOs (+19% avg day) and the Jul 12 2019 uranium Sec.232 rejection (UUUU -37%, URG -34%, UEC -26%).
- Uranium trade: Jan 14 2026 Sec.232 proclamation = no tariffs, negotiate, "consider price floors"; nothing since in the
  Federal Register. Still open in both directions = the biggest federal tail risk for UUUU/UEC/URG. Russian ban waivers end
  Dec 31 2027. Enrichment: GLE (49% CCJ) final EIS + Cameco exclusive offtake; Orano Ike slipped to Jun 2027 (RAIs due Dec 14).
- Calendar: permitting bill (Senate 62-33 Nov 19, nuclear amendments) needs the lame-duck House before Jan 3 2027; NRC final
  rule for DOE-authorized designs (Oct 26) is OKLO's bridge; Oklo Aurora-INL 3/5 DOE approvals; FERC rejected Oklo's PJM
  complaint Sep 25; VST $4.2B and CEG $5B DOE loans are conditional; Crane restart 2H 2027 (final NRC approval pending).
- Congress trades: copy-trading already failed (ledger informed_money_patterns); 2026 House PTRs show only Pelosi VST buy
  (Jan), Delaney BWXT (child acct) buys then $100-250k sale Aug 25, small Letlow VST. Added as a REJECTED fact (do-not-propose).
- Written: 4 facts (federal policy reactions = context; uranium trade protection = event to 2027-06-30; federal calendar =
  event to 2027-03-31; congressional copy-trading = rejected). Nothing tradeable; no rule queued. 1 script, ~15 events, no variants.
- Overlap note: the Decision-makers routine (research/influence/log.md) also plans "thread 2 regulators" next; this run covered
  NRC/DOE/Federal Register/Sec.232, so it can focus on FERC/PJM co-location, NY PSC and the Texas Dec 3/10/17 items.
- Access: federalregister.gov API and govinfo PDFs work by curl; ans.org works; disclosures-clerk.house.gov works;
  regulations.gov web 403 (api.regulations.gov with DEMO_KEY works); congress.gov, usitc.gov, commerce.gov 403.
- Next run: thread 3 (people): CEO remarks from Q3 calls (OKLO DeWitte, CCJ Gitzel, LEU Poneman/Vexler, CEG Dominguez, VST
  Burke, TLN), hyperscaler nuclear deals in Oct-Nov 2026 (Google-CEG 11-unit uprates Oct 6, Amazon-CEG Calvert Cliffs Oct 1,
  Amazon/AEP/X-energy Indiana Oct 19, Meta-Oklo Ohio), Sprott SPUT issuance and Kazatomprom 2027 guidance. Also re-check: did
  the House pass the permitting bill; any Sec.232 critical-minerals agreement or uranium price floor.

## 2026-11-29 ~17:00 UTC, thread 3 (people)
- Test (official EDGAR): every 8-K Item 5.02 for 68 US filers in our universe 2008-2026 (2,991 filings; 171 CEO exits, 103 CFO
  exits classified from the text; acceptance time = public moment). Scripts: round74_exec_changes.py (download/classify, cache in
  scratchpad) and round74_exec_changes_test.py (stock vs SPY, 0.2% cost). CEO exit, 20 sessions after: -2.35% (t -3.2) in 2008-18
  but +1.15% in 2019-26; abrupt, planned, CFO and interim slices all flip or fade. 8 variants. REJECTED fact added.
- People news: Kazatomprom lost half its management board Nov 23-26 (production chief detained by KNB, commercial chief removed,
  procurement chief resigned). KAP.L -9.9% Nov 25 then fully back; our miners rose that day. 2026 guidance unchanged; 2027 guidance
  ~Feb 1 (acid-plant delay, tax 9% -> 12.4%). SPUT 16% below NAV, not buying. Event fact (expires 2027-02-28).
- Q3 2026 management remarks (verified OKLO 10-Q "2028-2029" first powerhouse; LEU 8-K: FY27 DOE budget leaves ~$0.8B HALEU
  backlog unfunded): power names raising guidance/signing deals; speculative names selling shares while timelines slip. Context fact.
- People calendar fact (NNE Nov 30, SMR UBS/B.Riley, NXE Dec 16 first concrete, TLN CEO Jan 1, KAP ~Feb 1, Q4 mid/late Feb).
  Federal calendar fact updated: House had not voted the permitting bill as of Nov 28.
- No new hyperscaler nuclear deals found after Oct 6 (Google-CEG) beyond Meta via Oklo-Centrus fuel (Nov 13) and TLN's unnamed
  750 MW capacity deal (Nov 11). Earlier power_deal_events test already covers deal-day behaviour.
- Next run: thread 4 (idea lab). Candidate from threads 1-3 not yet tested: "funding window" = speculative name (OKLO, SMR, NNE,
  LTBR, LEU) files an ATM/prospectus supplement (424B5, S-3ASR) or announces an offering -> 20-day return vs SPY, using EDGAR
  acceptance times (the share-issuance fact only tested yearly share counts, not filing-dated offerings). Run it inside
  round64_darwin_sweep.py before calling anything a win. Also: Dec 3 PUC vote outcome (Decision-makers routine owns it).

## 2026-11-29 ~20:00 UTC, thread 4 (idea lab: "funding window")
- Owner questions: none open (no "from": "owner" items in research_queue; the Texas/data-center one is already answered).
- Access: this run's direct sec.gov request (company_tickers.json via curl) was refused by the cloud approval gate, so the full EDGAR
  test could not run here. Wrote research/round78_funding_window.py: 'download' (VM only: EDGAR submissions, 424B5/424B4/424B1/424B2,
  SUPPL/F-10, deal 8-Ks; first 60 kB of each prospectus classified equity / ATM / underwritten / convertible / debt-only / resale)
  and 'test' (day 0 = first close after acceptance; react, 5/20/40-session vs SPY minus 0.2%; 20-session run-up before; eras;
  baseline = same stocks any day; writes research/round78_funding_window.json). The test half was checked on Yahoo data.
- DATA REQUEST FOR THE VM: run `SCR=/tmp/r78 python3 research/round78_funding_window.py download && python3 research/round78_funding_window.py test`
  and commit research/round78_funding_window.json; the next Creator run turns it into a verdict (and runs round64_darwin_sweep.py if AVOID/DIP passes).
- Preliminary (Yahoo filing list, 15 deal 8-Ks in speculative names 2023-26, entry the session after the filing date): 5 sessions
  -6.1% mean / -5.5% median vs SPY (33% up, t -1.6); 20 sessions median -10.1% (mean +4.3%, NNE outlier) vs +2.9% baseline.
  2026's big raises (OKLO ATM May 13 and Sep 11, LEU $500M + warrants Sep 9) fell 36-50% in 40 sessions but peers fell 34-45%:
  the sector move, not the raise, did most of the damage. Desk facts: preliminary result (context, not a rule) and who has live
  share-sale programs / fresh shelves (OKLO $1B ATM live; LEU S-3ASR Nov 2). 1 rule family, 4 holds, 15 events.
- New idea for later: raises CLUSTER near sector tops (May and Sep 2026). Test "3+ equity raises across the speculative names within
  10 sessions -> sector basket next 20/40 sessions" once the VM's offerings.csv exists (same script, extra few lines).
- Next run: thread 5 (data scout) unless the VM has committed round78_funding_window.json, in which case finish thread 4 first.

## 2026-11-30 ~01:00 UTC, thread 5 (data scout)
- Owner questions: none open (no "from": "owner" items in research_queue). round78_funding_window.json not on main yet, so
  thread 4's funding-window verdict still waits on the VM.
- Inventory: compared candidate feeds with what the code already reads (EDGAR/EFTS, Federal Register, NRC status + yearly
  archives, FINRA short data, EIA-930/ERCOT/CourtListener/PJM behind keys, GDELT, Google News, Sprott, congress.gov, Alpaca).
- New and worth wiring: (1) Wikipedia page views (Wikimedia Analytics API, no key, CC0, daily per article since 2015-07) =
  public attention gauge; (2) Kalshi market data (no login; markets, candlesticks, historical) = crowd odds on our federal
  events. Context or redundant: SEC fails-to-deliver (short-interest family already rejected), USAspending awards (fact
  checks), Census HS 2844 uranium imports by country (now needs a free Census key), EIA nuclear-outage routes (same data as
  reactors.py). Still no feed: SEDI (Canadian insiders for CCJ/NXE/DNN) is a separate CSA system with no bulk/API.
- Kalshi now (Nov 30): new US reactor license before 2027 = 2-3% Yes (~$0.9M traded); nuclear data center on a military base
  before 2030 ~60% (thin); permitting-reform market unreadable (page says finalized, aggregator 42%). Event fact added.
- Wrote research/round83_wiki_attention.py: download (VM) resolves Wikipedia titles for 16 tickers + 5 sector pages and
  pulls daily views; test = (a) spikes >=3x 60-day median -> 5/20-session vs SPY, split rise/fall day; (b) the live
  sharp-drop entry split "hot" (>=2x in the 5 UTC days before) vs quiet, live exits, trades averaged per day; (c) sector
  attention >=2x -> nuclear basket. No look-ahead: UTC day D only used from the first session after D. Selftest on synthetic
  views passes (plumbing only). Era 1 is 2015-07..2018 (no per-article data earlier), so a pass is at best practice-book.
- Facts: feed inventory (ops, expires 2027-06-30), Kalshi nuclear odds (event, expires 2027-01-02). No rule; no variants run on
  real data (3 families queued).
- DATA REQUESTS FOR THE VM: (a) `SCR=/tmp/r83 python3 research/round83_wiki_attention.py download && python3
  research/round83_wiki_attention.py test`, commit research/round83_wiki_attention.json; (b) still pending:
  round78_funding_window.py download+test; (c) optional: a free Census API key (CENSUS_API_KEY) for monthly HS 284420
  enriched-uranium imports by country; (d) optional: Kalshi /markets for series KXREACTOR, KXDATACENTER, KXPERMIT into
  memory/intel daily (no key) so agents see the odds.
- Next run: thread 1 (insiders/holders) with the Q3 2026 13F data set if the SEC has posted it (filings Sep-Nov 2026), plus
  any December Form 4 buys; but first, if round83 or round78 JSON is on main, turn it into verdicts (and run
  round64_darwin_sweep.py with a hot/quiet filter if the sharp-drop split holds in both eras).

## 2026-11-30 ~05:00 UTC, thread 1 (insiders and big holders: Q3 2026 13F)
- Owner questions: none open. round78/round83 JSON still not on main (VM data requests from the last two runs still pending).
- Access: sec.gov direct requests refused in this cloud run again; the SEC 13F data set page (read via search link) shows the
  newest zip is 01jun2026-31aug2026 (Q3 holdings window 01sep-30nov not posted yet). Used Yahoo holder tables (yfinance) for
  Q3 13F top-10 holders of 18 names, plus search-surfaced 13F news.
- Found (13F as of Sep 30, public by Nov 16): Fidelity cut CCJ ~29% (FMR and FIL), NRG -45%, VST -15%; T. Rowe cut UUUU -25%
  and UEC -5%; Sachem Head TLN -15%. Adders: Hancock Prospecting NXE +112%, Progeny 3 new CCJ ($205M), Segra new UEC,
  BlackRock LEU +68%, MFN/Alger TLN. VanEck nuclear ETF outflows (UEC/DNN/LEU/NNE -10 to -20%); brokers piled into
  OKLO/SMR/NNE. Situational Awareness cut its book $20.2B -> $1.58B, none of our names. Insiders Nov 24-30: no new buys
  (ASPI director/COO sales only). Context fact added (expires 2027-02-17, when Q4 13Fs land).
- Wrote research/round84_13f_ownership.py: does 13F ownership change predict our stocks? SEC 13F data sets 2013-2026,
  30 names (nuclear + utilities), breadth / split-adjusted inst shares / net buyers, original 13F-HR filed by the 45-day
  deadline only, signal = first session after the deadline. Cross-section top-minus-bottom third 20/60 sessions + extremes,
  eras 2013-18 / 2019-26, t across quarters. Selftest passes (plumbing only). No real result yet, 0 variants run on data.
- DATA REQUEST FOR THE VM: `SCR=/tmp/r84 python3 research/round84_13f_ownership.py download && python3
  research/round84_13f_ownership.py build && python3 research/round84_13f_ownership.py test`, commit
  research/round84_13f_ownership.json (still pending too: round78 funding window, round83 wiki attention).
- Next run: thread 2 (government/regulators): Dec 3 Texas PUC Comanche Peak vote outcome, House permitting bill in the lame
  duck, NRC December actions (Palisades/Crane, Oklo, TerraPower), any Section 232 uranium move. First turn any round78/83/84
  JSON on main into verdicts (round64_darwin_sweep.py before calling anything a win).

## 2026-11-30 ~09:00 UTC, thread 2 (government and regulators)
- Owner questions: none open (no "from": "owner" items in research_queue). round78/83/84 JSON still not on main (VM data requests pending).
- Permitting bill: House Rules Committee set for Nov 30, floor vote planned week of Dec 1 (simple-majority rule; Huffman/Casten/Levin/CPC against,
  Freedom Caucus silent). The NRC "skip uncontested hearings" change already passed the House alone (H.R. 5549, voice vote Nov 11). Fallback vehicle if
  it fails: government funding bill or NDAA. Federal calendar fact updated.
- NRC Nov 20-30: no news release on our companies since the Nov 9 Long Mott permit; Federal Register: Orano draft EIS (Nov 25), Holtec Pioneer SMR-300
  CP application received, General Matter EIS notice, Nine Mile Point 1 EA (CEG, routine). DOE: nothing new found after the Oct loans.
- New: the CR expires Dec 11 (lapse Dec 12), shutdown called "more likely" in late-Nov reporting. Tested round89_shutdown_deadlines.py (4 shutdowns,
  25 averted deadlines, 2011-2025, two baskets vs SPY): no effect that holds in both eras; the Oct 2025 shutdown coincided with a +30% nuclear rally.
  A lapse pauses NRC routine licensing after carryover (~10 working days), so it can slip dated NRC items. Event fact added (expires 2027-01-31).
- Not done: Texas PUC Comanche Peak vote is Dec 3 (outcome not yet known); Salem 1 questioner item left to the Questioner/agents (not an owner question).
- Next run: thread 3 (people): outcome of the Dec 3 PUC vote and the House permitting vote, NNE/SMR conference remarks (UBS, B. Riley early Dec),
  NXE Dec 16 first concrete; first turn any round78/83/84 JSON on main into verdicts (round64_darwin_sweep.py before calling anything a win).

## 2026-11-30 ~13:00 UTC, thread 3 (people)
- Owner questions: none open (research_queue holds 3 Questioner items, none "from": "owner"). round78/83/84 JSON still not on main.
- Found a people event the desk had no fact on: Jensen Huang resigned as Nvidia CEO Nov 12 (affair + alleged foreign-intelligence
  targeting, board probe opened Nov 8) and was reinstated Nov 23 after US-government input; probe still open, no end date.
  Our names fell with NVDA on Nov 12 (miners -3 to -6%, LEU -7%, SMR -8%; power held up) and on the Nov 20 selloff (-5 to -12%),
  then jumped Nov 23 (NVDA +31.5%, our names +4.6 to +10.2%). Nov 11 -> Nov 27: SMR -33.5%, LEU -23.8%, CCJ -13.9% vs SPY -4.1%.
- round94_ai_tether.py: 2026 correlation with SMH is the highest on record for the reactor/fuel names (+0.64) and the highest since
  2011 for miners (+0.59); our groups fell on 83-90% of SMH -1.5% days in 2026. Red Cloud's "uranium now trades with AI" claim checks
  out (URNM down on 79% of 76 such days since Jul 2025 vs 50% base). Context fact (expires 2027-03-31).
- Trade test (36 variants: SMH/NVDA -1.5%/-3% days, 3 groups, fell-with vs held-up, 1-20 sessions, both eras + independent per-stock
  re-check): nothing holds in both eras -> REJECTED fact. ai_scare practice rule (NVDA -6%) got its first live win: Nov 5 -> power
  trio +11.6% vs SPY in 10 sessions; Nov 20 and Nov 24 cases still open (noted on that fact).
- Next run: thread 4 (idea lab). First turn any round78/83/84 JSON on main into verdicts. Otherwise candidate: whole-account check of
  a correlation cap that counts AI-chip exposure (AMD/NVDA picks from sharp_drop) together with our nuclear names, since the tie is
  now ~0.6+; also record the Dec 3 PUC and House permitting-vote outcomes if the Decision-makers routine has not.

## 2026-11-30 ~17:00 UTC, thread 4 (idea lab: drop cause)
- Owner questions: none open (research_queue has Questioner/review items only). round78/83/84 JSON still not on main (VM data requests pending).
- Idea (from thread 3's AI-tether finding): does the CAUSE of a sharp drop decide the rebound? Shared drops (SMH -5% over the same 5
  sessions, peer group -7.5%, or most of the fall explained by beta x S&P) vs the stock's own drop vs one-day shocks.
- round96_drop_cause.py (6,341 live sharp-drop signals 2008-2026, live exit, costs, vs SPY, per-day clustered, peer and next-open
  checks): nuclear+related chip-led drops +2.4%/trade better in 2008-18 (t 2.2) but +1.0% (t 0.9) in 2019-26 and WORSE in 2023-26;
  own drops trail shared by -2.0%/-0.8% (t -1.8/-0.7) yet still beat the S&P recently; tier-2 flips sign between eras.
- round96_drop_cause_sim.py (round64 + DC switches, 16 runs): best = 1.5x size on shared drops, 25.4%/yr vs 24.9% (all four
  sub-periods slightly up) but uneven neighbours and with the slot swap off it loses 2008-12 and 2008-18. ~0.5 pt/yr is inside the noise.
  Verdict: REJECTED fact added (~25 variants). Side result: slot swap OFF beats ON again (25.3 vs 24.9%/yr) - third confirmation;
  config sharp_drop.swap.enabled is still true (Faudel's call; not touched, market open).
- Next run: thread 5 (data scout): check whether the VM wired Wikipedia views/Kalshi; look for a free source of Canadian insider
  filings (SEDI alternatives) and NRC ADAMS API access notes. First turn any round78/83/84 JSON on main into verdicts; record the
  Dec 3 Texas PUC Comanche Peak vote and the House permitting vote if no other routine has.

## 2026-11-30 ~20:45 UTC, thread 5 (data scout: Canadian insiders, NRC API, CFTC)
- Owner questions: none open (research_queue holds Questioner/review items only). round78/83/84 JSON still not on main; Wikipedia
  views and Kalshi are still not wired (only research/round83_wiki_attention.py exists).
- Canadian insiders: the HFIA (NDAA FY2026, Dec 18 2025) put foreign-issuer directors/officers under Form 4 from Mar 18 2026, but
  the SEC's Mar 5 2026 order exempts Canada (and Chile, EEA, Korea, Switzerland, UK) if they report at home (SEDI). So CCJ/NXE/DNN
  insiders stay off EDGAR (0 rows in the SEC data sets through Sep 30 2026, 0 in memory/insider_trades.json). sedi.ca is now behind a
  ShieldSquare bot-check, no bulk/API. Yahoo (people.py route): CCJ and CCO.TO 0 rows; NXE newest Jul 3, DNN newest Aug 25 (stale).
  Ops fact added: treat "no insider trades" on these three as unknown. Small impact (insider-buy rule already rejected).
- NRC ADAMS Public Search API (Dec 2025): POST adams-api.nrc.gov/aps/api/search, header Ocp-Apim-Subscription-Key, free sign-up at
  adams-api-developer.nrc.gov; filters DocketNumber / DocumentType / DateAddedTimestamp. Good for a daily "new documents on our
  dockets" check. NRC News Releases RSS (feed=news) and plant-status RSS are not in collector.py FEEDS (event feed is).
- CFTC COT: free PRE API, no token for light use; no uranium contract found in the index or 2016 file -> no U3O8 positioning data.
- Feed-inventory fact updated (items 7-10). No trade rule, 0 variants.
- DATA REQUESTS: (a) Faudel: create the free ADAMS APS key and put it on the VM (env name for the Engineer to pick); (b) Engineer,
  after the close: add ("NRC news releases", "https://www.nrc.gov/public-involve/rss?feed=news", False) to collector.py FEEDS;
  (c) VM: search publicreporting.cftc.gov contract names for URANIUM to confirm none; (d) still pending: round78, round83, round84 runs.
- Next run: thread 1 (insiders/holders): new Form 4s Dec 1-7 for the U.S. names, any 13D/13G; record the Dec 3 Texas PUC Comanche Peak
  vote and the House permitting vote if no other routine has; first turn any round78/83/84 JSON on main into verdicts.

## 2026-12-01 ~00:50 UTC, thread 1 (insiders: routine vs opportunistic)
- Owner questions: none open (research_queue holds Questioner/review/radar items only). round78/83/84 JSON still not on main;
  data/daily (officialdaily backfill) is not on main either, and research/round64_data_official.py does not exist (simulator pending).
- Current flow: memory/insider_trades.json (VM, Nov 30) shows no open-market buys in our U.S. names since VST's Burke (Sep 1);
  Nov was all sales (TLN COO 10b5-1 ~$20M, TLN CNO Casulli non-plan ~$2.5M, OKLO founders 10b5-1, NNE/UUUU/BWXT small).
  Web search turned up no new 13D/13G or insider buys for Dec 1. This cloud run cannot reach sec.gov from the shell (refused).
- Test: round99_opportunistic_insiders.py, Cohen-Malloy-Pomorski split (routine = same calendar month in each of the 3 prior
  years, else opportunistic), filing-date entry, official 15-min-bar closes, 13 core names, 2016-20 / 2021-26, vs SPY and peers.
  92% of core-name trades are unclassifiable (young listings). Opportunistic buys (VST only) +5.4% 20d in 2016-20, -1.9% in
  2021-26; opportunistic sells followed by GAINS (+9.7% mean, -2.8% median); "routine sells bearish" = one BWXT exec 2020-21.
  REJECTED fact added (54 cells, trials_inbox family insider_buys).
- DATA REQUEST FOR THE VM: once data/daily is on main, rerun `python3 research/round99_opportunistic_insiders.py` (widens itself to
  all ~80 insider-file tickers) and commit the JSON; same queue as round78/83/84.
- Next run: thread 2 (government/regulators): Dec 3 Texas PUC Comanche Peak vote outcome, the House permitting vote (Dec 1-3),
  Dec 11 funding deadline status, NRC December actions; first turn any round78/83/84/99 JSON on main into verdicts.

## 2026-12-01 ~06:40 UTC, thread 2 (government: NRC decision calendar for our own names)
- Owner questions: none open (16 research_queue items, none "from": "owner"). New on main: data/daily and
  research/round64_data_official.py now exist (Hunter, Dec 1), so the whole-account simulator is no longer "pending".
  round78/83/84 JSON still not on main.
- House permitting bill: Rules Committee advanced the rule 8-5 on Nov 30; floor this week (rule vote first); no result yet.
  Permitting fact updated. NRC news releases since Nov 15: only a Nov 25 workshop advisory (no company news).
- New event fact: pending NRC decisions by stock with NRC target dates. NNE KRONOS: draft SE + draft EA Feb 2027, final EA
  May 2027, final SE Sep 2027. CEG Crane: final EA/FONSI done Sep 18; restart license amendment got NRC questions Sep 25;
  decision ~Mar 4 2027 (NNN tracker) or May 2027 (Neutron Bytes); restart 2027. LEU: 2 Piketon expansion amendments
  under review, no dates; DOE lease-extension target Dec 31 2026. OKLO and SMR: no docketed NRC application.
  UUUU/UEC are licensed by Agreement States. A Dec 12 shutdown would slip these after ~10 working days.
- Test round100_nrc_milestones.py (8 company NRC milestones 2023-26): day 0 -2.6% vs SPY (6/8 down), +20 sessions -2.3%
  (t -0.3). 2021-26 only (no earlier listings), so context, not a rule. 3 variants to trials_inbox (license_events_2026).
- Next run: thread 3 (people): record the House permitting floor result and the Dec 3 Texas PUC Comanche Peak vote if no
  other routine has; NNE/SMR/OKLO remarks at early-December conferences; check the CEG Crane official target dates in NRC
  letter ML25345A027 if a search surfaces it. Still waiting: round78/83/84 JSON.

## 2026-12-01 ~15:30 UTC, thread 3 (people: NNE results, SMR's ENTRA1 bill, hyperscaler energy people)
- Owner questions: none open (12 research_queue items, none "from": "owner"). round78/83/84/99 JSON still not on main.
- NNE fiscal-2026 results (Nov 30): $563M cash vs FY27 spend guide $150-190M (~3 yrs runway), Q4 revenue $0.99M vs $1.51M est,
  KRONOS permit target 2H 2027 (matches NRC schedule), fuel deal "coming months", New Mexico fuel-site close Q1 2027, Tillman
  up-to-$100M milestone equity framework. Closed $10.17 (+6.6%), AH -2.2%. Context fact added (no signal).
- SMR (from the Q3 10-Q, Note 9/MD&A): a BINDING ENTRA1-TVA PPA triggers Milestone Contribution 2 (35%; step 1 at 15% cost
  $507M cash), so a likely ~$1B+ cash bill vs ~$1.86B cash+investments, with a fresh $750M ATM open since Aug 11 (CEO/CCO 10b5-1
  plans adopted same day). The Sep 2 2025 TVA framework headline: SMR +16.7% in two days, all given back by day 4. Context fact
  added ("don't chase a TVA-PPA pop"); one case, so no rule, 0 variants.
- Hyperscaler energy people: nothing new Nov 20-Dec 1 (Meta's Urvi Parekh left earlier; Anthropic's Nov 10 buildout was gas).
  House: rule + Senate amendment to H.R. 2347 both on the Dec 1 floor schedule, no result yet (permitting fact updated).
- Next run: thread 4 (idea lab). Candidate: "pre-revenue reactor names after a big customer headline" (SMR TVA Sep 2025, OKLO
  Meta Jan 2026, NNE/OKLO deal days) - collect official headline times and test fade-the-pop with the whole-account simulator
  (round64_data_official.py now exists). Also record the House permitting result and the Dec 3 Texas PUC vote if no one has.

## 2026-12-01 ~12:50 UTC, thread 4 (idea lab: do own deal-headline pops fade?)
- Owner questions: none open (no "from": "owner" items in research_queue). round78/83/84 JSON still not on main.
- Test round109_deal_pops.py (official daily, 0.2% cost, entry close of d+1, per-day clustered): 26 curated own deal headlines
  (customer PPAs, fuel/industrial partners, government awards/loans; OKLO, SMR, NNE, LEU, CEG, VST, TLN, CCJ, UUUU, 2023-10..2026-10).
  Reaction +7.5% (t 4.0). Afterwards -2.0% / -5.0% vs SPY over 5/20 sessions (median -4.1%, 32% up; vs NLR -3.5%); big pops
  (>= +10%, n 10) -5.9% over 5 (t -2.7, 2 of 10 up). Independent check: all other 2-day +10% pops in core 10 + reactor names do NOT
  fade (2016-20 +3.5% mean / -3.1% median over 20; 2021-26 +3.5% / -3.3%). Placebo p ~0.05. No 2016-20 deal sample exists.
  Verdict: REJECTED as a buy (don't extend earnings_pop to deals); fade is recent-only, short-side, so context for trimming only.
  Simulator not run (not a win). ~30 variants to trials_inbox (family news_pop_fade).
- Not done: House permitting floor result (H.R. 2347 Senate amendment, on the Dec 1 schedule) not out yet at 07:50 ET.
- Next run: thread 5 (data scout) - a free, dated company press-release feed (BusinessWire/GlobeNewswire RSS per company, SEC 8-K
  item 1.01/7.01/8.01 filing times via the VM) so deal headlines can be tagged automatically and this fade watched live; also record
  the House permitting result and the Dec 3 Texas PUC Comanche Peak vote if no other routine has.

## 2026-12-01 ~16:40 UTC, thread 5 (data scout: how fast our companies' own news reaches the bot)
- Owner questions: none open (18 research_queue items, none "from": "owner"). round78/83/84/99 JSON still not on main.
- Asked last run: a dated company press-release feed so deal headlines can be tagged. Finding: speed is already fine, labeling is missing.
  SEC submissions API is real time (<1 s per the SEC API page; news.py polls it, vault shows 1-2 min). Wire releases arrive in
  2-8 min via Google News / Yahoo per-ticker RSS / PR Newswire energy (NexGen PCE assays, Energy Fuels plant). But 8-Ks cover only
  9 of 17 core-name deal headlines same day (CEG 1/5, UUUU 0/2), and OKLO/SMR/NNE are not polled at all. Company pages: OKLO =
  Business Wire, no RSS; LEU = PR Newswire, gcs-web RSS page; CEG and VST = email alerts only. No per-company Business Wire /
  GlobeNewswire feed found. Script research/round111_news_latency.py (SEC coverage of round109 deals + vault latency by source).
  Ops fact added. 0 trading variants (nothing tested for profit).
- Caught on the way: NRC licensed GLE's Paducah laser plant Nov 30 (~15:30 ET, release 26-085; ~2 months early). Cameco 49% + sole
  seller; LEU's rival. CCJ no reaction in the last 30 min; day +2.9% with the sector. Event fact added (no signal).
- Note: the NRC news-release RSS is already in config news_sources (news.py), so the Nov 30 request to add it to collector.py is moot.
- DATA REQUESTS / ENGINEER (after the close, rehearse + pushcheck): (a) news.py: tag items 'own_release' (title starts with the
  company name, or a wire/own-domain link) and 'deal' (plus contract words), keep the earliest seen time per story, so round109's
  fade can be watched live; (b) add OKLO/SMR/NNE CIKs to the SEC fast-lane poll (or the radar's) so their 8-Ks are seen;
  (c) pages.py: watch Constellation's newsroom listing if a stable page exists (its deals rarely get an 8-K);
  (d) VM weekly: `python3 research/round111_news_latency.py`, commit the JSON; (e) still pending: round78/83/84/99 runs.
- Next run: thread 1 (insiders/holders): December Form 4s for the U.S. names, any 13D/13G; check CCJ/LEU Dec 1 close after the GLE
  license; record the House permitting result and the Dec 3 Texas PUC Comanche Peak vote if no other routine has.

## 2026-12-01 ~20:45 UTC, thread 1 (insiders: does SECTOR-WIDE insider buying time the basket?)
- Owner questions: none open (19 research_queue items, none "from": "owner").
- Current flow: no new open-market insider buys or activist 13Ds found for Nov 30 - Dec 1 (web search; VM Form 4 file last
  updated Nov 30, all sales/tax/awards). Last sizable buys in the universe: UUUU CEO Bhappu 74k sh @ $13.08 (Jul 7), chair Hansen 4k (Jul 8).
- Test round112_insider_breadth.py: stock-by-stock insider signals were already rejected (rounds 'Buying after insider purchases',
  99), so this tried the aggregate version (Lakonishok-Lee): buyers30 / breadth30 / npr60 across the 80-stock Form 4 universe as
  percentiles vs prior 504 sessions -> core-13 basket vs SPY, 20/60 sessions, all days and inside sell-offs, plus month-end
  correlations vs the core basket and (independent check) the 80-stock universe. Nothing clears t 3; signs flip across eras
  (buyers30 top-10% 20d +2.8 pts 2016-20, -1.1 2021-26); month-end correlations all negative (universe80 buyers30 2021-26 t -2.1);
  inside sell-offs insider breadth adds nothing. REJECTED fact added; 60 variants to trials_inbox (family insider_buys).
  Simulator not run (nothing passed). Insider data set ends Sep 30 2026.
- Thread 1 is now exhausted for buy/sell rules (per-stock, clusters, CEO, opportunistic, sector-wide all rejected); future thread-1
  runs should only record new events (big 13D, Form 144 waves, holder exits) unless new data (Canadian SEDI) appears.
- Next run: thread 2 (government): House permitting result (H.R. 2347 Senate amendment), Dec 3 Texas PUC Comanche Peak vote,
  Dec 11 funding deadline, NRC December actions. Still waiting on VM: round78/83/84/99 JSON.

## 2026-12-02 ~01:00 UTC, thread 2 (government: permitting bill through Congress, Dec 11 deadline, AP1000 federal pipeline)
- Owner questions: none open (19 research_queue items, none "from": "owner").
- PERMITTING BILL DONE IN CONGRESS: House concurred in the Senate amendment to H.R. 2347 (BAAJA) 249-176 on Tue Dec 1 ~5:53 pm ET,
  after the close (R 202-11, D 46-165; rule 213-210 earlier). Same text as the Senate, so it goes to Trump (supports it; 10 days,
  Sundays excepted, after presentment). Run-up Nov 24 -> Dec 1 close: fuel/reactor basket +12.2% vs SPY, power +3.7% (also GLE
  license + rebound). Wed Dec 2 is the reaction day. Facts 92 and 54 updated (verdict: calendar date, not a trade).
- Dec 11 funding deadline: no vote schedule; White House floated a CR to Mar 31, some Democrats want February (Newsweek Nov 30).
  round89 had used yfinance and missed the Jan 31-Feb 3 2026 lapse, so re-ran it on official prices: research/round116_shutdowns_
  official.py (2016-26, 4 shutdowns + 20 averted deadlines, 24 cells). Nothing holds in both eras (Jan 2026 lapse: fuel/reactor
  -10.3% vs SPY next 10 sessions, power +9.6%). Shutdown fact updated; 24 variants to trials_inbox (family funding_deadlines).
- New event fact: big US reactors (AP1000). DOE's $17.5B conditional supply-chain loan (Jun 23) still has no named partners; the
  Westinghouse-US government definitive agreements and the $120B Korea framework are still pending; BWXT's CEO expects the first
  US new-build orders by YE2026 / 1H27. Past federal Westinghouse headlines faded: Oct 28 2025 $80B deal CCJ +23% then -16% vs SPY
  over 20 sessions (BWXT -16%); Jun 23 2026 loan CCJ +3% then -18% (BWXT -15%). Don't chase the first-order pop (fits round109).
- Nothing new from the NRC on our companies since GLE's Nov 30 license. Texas PUC Comanche Peak vote still on the Dec 3 agenda.
- Next run: thread 3 (people). Also record (a) the Dec 2 reaction to the House pass (fuel/reactor and power baskets vs SPY) and the
  signing date; (b) the Dec 3 Texas PUC Comanche Peak result (VST); (c) any CR text/vote before Dec 11. Still waiting on VM:
  round78/83/84/99 JSON.

## 2026-12-02 ~05:00 UTC, thread 3 (people: investor days, LEU Dec 7)
- Owner questions: none open (20 research_queue items, none "from": "owner").
- People news: Centrus (LEU) Investor Day Mon Dec 7, 9:00 ET at Piketon (Vexler, Tinelli, Brouillette fireside; announced Nov 24, no
  targets promised). BofA cut SMR $12 -> $4 Dec 1 (stock still +4%). UUUU gadolinium/terbium milestones Dec 1. Kazatomprom's Q3
  accounts came out Nov 27 without the auditor's report (investigations). DOE picks 3 of 5 nuclear-campus states by Dec 31 (UT, TN,
  OK, LA, ID). Nothing new from hyperscaler energy people. Facts 62 (calendar) and 60 (Kazatomprom) updated.
- Built the missing data: research/investor_days.json, 65 dated company investor/analyst days 2016-26 (nuclear core + power/grid).
  Test research/round118_investor_days.py (official daily, vs SPY/XLU, 0.2% cost, clustered by day, placebo): week BEFORE -1.5%
  (t -2.8) but only 2021-26 is significant (placebo p 0.006; 2016-20 -0.7%, t -0.9); event day +1.0% (t 1.5), after nothing;
  SMR 2023 / NNE 2025 popped then lost 30-41% in 20 sessions. REJECTED fact added; 30 variants (family investor_days).
  LEU now +6% vs SPY since its Nov 24 announcement. Simulator not run (nothing passed).
- Not done (pre-market): Dec 2 reaction to the House permitting pass; Dec 3 Texas PUC Comanche Peak vote.
- Next run: thread 4 (idea lab) or record first: Dec 2 basket reaction to the permitting bill + signing date, Dec 3 PUC result,
  LEU Dec 7 investor-day move (out-of-sample check for round118). Idea candidate: "pre-event sag" across ALL scheduled company
  events we have dates for (investor days + KAP updates + earnings) as one pooled test. DATA REQUEST for the VM: EDGAR 8-K
  Item 7.01 filings whose exhibit says "investor day"/"analyst day" for the 670-stock universe (more events for round118).

## 2026-12-02 ~08:55 UTC, thread 4 (idea lab: thematic-ETF flow days)
- Owner questions: none open (18 research_queue items, none "from": "owner").
- Idea from thread 1 (13G: URA/NLR own 5-7% of OKLO, SMR, LTBR, NNE, LEU; 13F showed uranium-ETF outflows): ETF creations/
  redemptions push the held names regardless of news, so flow-driven moves should reverse. Skipped last run's "pooled pre-event
  sag" idea: the ledger already has the pre-earnings window (5 sessions before: -0.65% / -0.13%, no rule), so pooling would mostly
  repeat it.
- Test research/round122_etf_flow_days.py (official daily 2016-26; flow proxy = ETF volume vs prior 20-day avg; entry at the trigger
  close; ETF-held basket minus SPY; 0.2% cost; non-panic days; one event per 5 sessions; placebo). URA -3% on 2x volume: 5d +2.4%
  (n 12) 2016-20 vs -0.7% (n 15) 2021-26, signs flip; heavy-minus-normal-volume drops add nothing; NLR as independent trigger n 3-4;
  URA -5% drops in 2021-26 kept falling (-5.6% 20d on heavy volume, n 7). Up flow days did not fade (URA +5% on 2x volume 2021-26
  +6.2% 20d, n 20). REJECTED fact added; 117 variants to trials_inbox (family etf_flow_days). Simulator not run (nothing passed;
  note round64_data_official.py now exists, so future winners can go through the simulator).
- Next run: thread 5 (data scout) or record first: Dec 2 reaction to the House permitting pass + signing date, Dec 3 Texas PUC
  Comanche Peak vote (VST), LEU Dec 7 investor day (out-of-sample for round118). DATA REQUEST for the VM: daily ETF shares
  outstanding for URA/NLR/URNM/NUKZ (issuer holdings/NAV files) would give a real flow series instead of the volume proxy.

## 2026-12-02 ~13:30 UTC, thread 5 (data scout: real ETF flow data for URA/NLR/URNM/URNJ/NUKZ)
- Owner questions: none open (15 research_queue items, none "from": "owner").
- Asked last run: daily ETF shares outstanding for a real flow series. Finding: no free official daily flow HISTORY exists. SEC Form
  N-PORT Data Sets (quarterly zips 2019Q4-2026Q3) carry each fund's MONTHLY sales/reinvestments/redemptions (Item B.6) and net
  assets, but only quarter-end reports are public, up to 60 days after the quarter -> 2-4 months stale; the more-frequent N-PORT
  rule is delayed to Nov 17 2027 / May 18 2028 (SEC 2025-64). Issuer pages show today's shares outstanding only (URNM Dec 1:
  41,115,000 sh, $1.569B, -0.21% premium; URNJ 17,810,000 sh, $273.2M). Global X / VanEck pages unreadable from the cloud.
- Wrote research/round127_etf_flows_nport.py (VM download + reduce + test: real flows vs round 122's volume proxy, flows vs
  returns, quarter flow -> ETF-held basket 20/60d from the public date). Selftest passes; not run on real data (sec.gov 403 here).
  Era 1 is ~5 quarters, so it cannot pass the two-era bar: context only. Ops fact added. 0 variants on real data.
- DATA REQUESTS: (a) VM: `SCR=/tmp/r127 python3 research/round127_etf_flows_nport.py download && python3
  research/round127_etf_flows_nport.py test`, commit research/round127_etf_flows.csv + .json (~10 GB streamed, each zip deleted
  after reduction); (b) Engineer, after the close (rehearse + pushcheck): extend sput.py's pattern to a daily snapshot of shares
  outstanding/NAV/premium for URA, NLR, URNM, URNJ, NUKZ from the issuer fund pages (memory/intel/etf_flows.json) so a daily
  flow history starts now; (c) still pending: round78/83/84/99 runs.
- Not recorded (run was pre-market): Dec 2 reaction to the House permitting pass; Dec 3 Texas PUC Comanche Peak vote.
- Next run: thread 1 (insiders/holders) or record first: Dec 2 permitting-bill reaction + signing date, Dec 3 PUC result (VST),
  LEU Dec 7 investor day (out-of-sample for round118).

## 2026-12-02 ~17:30 UTC, thread 1 (insiders/big holders: IPO lock-up expiries)
- Owner questions: none open (16 research_queue items, none "from": "owner").
- Current flow: no open-market insider buys in our U.S. names since VST's Burke (Sep 2); VM Form 4 file (Dec 1 17:30) shows only
  sales: TLN COO 10b5-1 (Nov 19, ~$19.8M) and CNO/CAO non-plan; OKLO Dec 1 small same-price sells (sell-to-cover on vesting).
  No new 13D/13G found by search. Canadian names: SEDI mirrors (wealthawesome, HL/FactSet, TipRanks) show nothing after Jun 9 (NXE)
  / Jul 1 (CCJ); NexGen insiders' big option-related selling May 28-29 2026 (Curyer 3.0M sh at C$16.19) added to the Canadian fact.
- New idea for thread 1 (ledger had 0 'lockup' trials): pre-IPO holders' 180-day lock-up end. research/round129_lockup_expiry.py
  (official daily, 53 traditional IPOs in the universe 2016-26, hand-excluded SPACs/spin-offs/up-listings, placebo 2,000 draws).
  Around the unlock (-5..+5) -4.9% vs SPY in 2016-20 (t -1.9, placebo p 0.005) and -5.2% in 2021-26 (t -1.2, p 0.07); 10 before +
  day 0 -1.3% / -8.9%; buying after the unlock earns nothing (-0.6% / +1.1% at 10 sessions). Same sign both eras but under the t 3
  bar; REJECTED fact added (with the caution: don't open a new position in a recent IPO the week before its unlock). Simulator not
  run (fresh listings almost never enter the trading universe, filter would bind on ~0 trades). 60 variants (family lockup_expiry).
- Out-of-sample later: FRMI, NUCL, XE, NWCL are in official_universe.json but not yet in data/daily; once fetched, check FRMI (~Mar
  30 2026, fell ~25% with earnings), NUCL (~Aug 24 2026), XE (Sep 1 or Oct 24 2026, sources disagree) and NWCL (~late Mar 2027).
- Next run: thread 2 (government): Dec 2 reaction to the House permitting pass + signing date, Dec 3 Texas PUC Comanche Peak vote
  (VST), Dec 11 funding deadline/CR, NRC December actions; LEU Dec 7 investor day (out-of-sample for round118). Still waiting on
  VM: round78/83/84 JSON (round99 JSON is on main but is still the 13-name version, not the widened rerun).

## 2026-12-02 ~20:50 UTC, thread 2 (government: NRC EO 14300 rule calendar)
- Owner questions: none open (17 research_queue items, none "from": "owner").
- Checks: permitting bill (BAAJA) still unsigned as of this run (White House Dec 1 release, no ceremony date); CR: no new text as of
  Dec 1, end-date talk Feb / Mar 31 / mid-April 2027 (both facts updated). Dec 2 prices not yet in data/daily, so the reaction is
  still unrecorded. Texas PUC Comanche Peak vote is tomorrow (Dec 3).
- New: the NRC missed EO 14300's 18-month final-rule deadline (~Nov 23 2026) on 15 of ~27 rules; its own table dates them Dec 15
  2026 - Sep 24 2027. For our names: Part 57 microreactor rule Jan 26 2027 (OKLO, NNE, BWXT), reactor licensing/siting Feb 26 2027,
  radiation protection (ALARA) Feb 25 2027, materials licensing Feb 2 2027 (LEU), ISR mining rule Jul 2 2027 (UEC/URG/UUUU, then a
  state-adoption lag). Done: DOE/DoW-authorized-design bridge rule (effective ~Nov 25), Part 53 (effective Apr 29 2026).
- Test research/round131_nrc_rule_days.py: rule days do nothing (reactor basket react -1.2% mean ex-EO, drift10 +0.4% vs placebo
  -1.1%, t +0.2); only the EO signing itself moved the group (+32.7%). Context only (18 months of history). Event fact added
  (expires 2027-09-30). 7 variants (family nrc_rule_days).
- Next run: thread 3 (people) or record first: Dec 2 basket reaction to the House pass + the signing date when announced, Dec 3 PUC
  result (VST), LEU Dec 7 investor day (out-of-sample for round118), Dec 11 CR outcome. ACRS direct-final comment deadline Dec 17:
  a significant adverse comment would withdraw it (watch, low impact).

## 2026-12-03 ~01:00 UTC, thread 3 (people: who is buying the power; Dec 2 reaction to the permitting bill)
- Owner questions: none open (research_queue empty).
- Recorded the Dec 2 reaction to the House permitting pass (official daily): fuel/reactor basket -0.5% vs SPY -0.0% after a +14.8% five-session
  run (opened ~1% lower; LEU -3.7%, NNE -5.5%), power +2.2% but on its own news (CEG finished the ~4.4 GW PJM gas sale to LS Power, +3.0%; VST deal
  +2.4%). Sell-the-news, as round 91 says. Signing Thu Dec 3 afternoon at Interior (already on fact 92 from Decision-makers).
- People: Dec 2 Vistra/Diamondback/Helix (Selipsky) 486 MW islanded GAS + storage, 15-yr PPA with an unnamed "leading frontier AI lab", $2.3B,
  power Q4 2027. With Anthropic's $3.4B gas deal (Nov 10) and OpenAI/SB Energy's Piketon gas campus, the frontier labs are buying gas, while the
  nuclear PPAs all come from MSFT/GOOGL/AMZN/META. CEOs Dominguez ("massive overestimation" of data-center load by utilities) and Burke (ERCOT
  queues overstated) still report signing. New context fact (who is buying the power); two confounded anecdote days, no test, 0 variants.
  Calendar fact 62 updated (Vistra deal, CEG sale close, Goldman Sachs energy conference early Jan 2027, UEC date still not out).
- Next run: thread 4 (idea lab) or record first: Dec 3 Texas PUC Comanche Peak vote (VST), signing-day move, LEU Dec 7 investor day
  (out-of-sample for round118), VST Dec 2 deal-pop fade check (~Dec 31, fact 95/127 out-of-sample). Idea candidate: none strong from this run;
  revisit thread 1's insider-buying cluster idea only if new Form 4 buys appear.

## 2026-12-03 ~04:50 UTC, thread 4 (idea lab: blocked, no price files)
- Owner questions: none open (research_queue empty).
- price files: not linked, the scheduled task's GitHub access covers only OnlyFaudel/swing-desk (403 on OnlyFaudel/swing-desk-data; a
  run cannot add repos). Since the Dec 2 20:35 ET move, no scheduled Creator run can test anything on prices until Faudel recreates
  the task in a chat with BOTH repos attached. No test run, no simulator, 0 variants.
- Idea checked instead (untested family credit_ratings): rating-agency actions (IG crossings for VST/NRG/TLN/CEG, CCJ/BWXT). Free
  SEC 17g-7(b) XBRL rating histories exist (since Jun 2012) but lag 12 months, live on agency sites whose terms (Moody's) forbid
  scraping/data mining, and a hand list from company releases is too small for 2016-20. Parked as an ops fact (not rejected, not
  to be proposed). VST: S&P investment grade Dec 2 2025; S&P+Fitch IG release Mar 17 2026.
- Next run: thread 5 (data scout) or, if prices are linked again, thread 4 with a fresh idea. Still to record: Dec 3 Texas PUC
  Comanche Peak vote (VST), Dec 3 permitting-bill signing-day move, LEU Dec 7 investor day (out-of-sample for round118), Dec 11 CR.

## 2026-12-03 ~06:00 UTC, thread 5 (data scout: daily wholesale power prices)
- Owner questions: none open (research_queue empty).
- price files: not linked, the scheduled task's GitHub access covers only OnlyFaudel/swing-desk (clone of swing-desk-data asks for
  credentials). No stock test run, 0 variants.
- Gap closed on the source side: econ.py and round 85 said no wholesale power history is collected. EIA's wholesale page
  republishes ICE next-day on-peak power (2014-26 yearly Excel files, no key, downloadable from the cloud). PJM West, Mass Hub,
  Mid-C, Palo Verde, SP15 are complete; ERCOT North died Nov 7 2019 (Texas needs ERCOT's own np4-190-cd DAM prices via the
  bot's existing ERCOT key, or NP4-180-ER history); gas hubs stop after 2017; ~9-day lag (biweekly posting). Raw ICE rows kept
  off the repo.
- Found: PJM West on-peak 2026 avg $94.5/MWh (2025 60.7, 2024 42.4, 2022 86.8): highest in the record, and above Mass Hub
  (73.9) for the first full year since at least 2014; Sep-Nov 2026 PJM $83-94 vs Mass $43-51. Context fact for CEG/TLN/VST + ops
  fact with data requests.
- Built research/round136_power_prices.py (download/build/summary run here on real EIA data; selftest ok; the 24-variant stock
  test of PJM power jumps and the PJM-over-New-England premium waits for the VM).
- Data requests for the VM: run round136 download+test and commit the JSON; add a daily ERCOT DAM hub-price pull (np4-190-cd,
  HB_NORTH/HB_HOUSTON) in keyed.py and backfill from NP4-180-ER; then swap econ.py's gas stand-in for real power prices.
- Next run: thread 1 (insiders) - check for new Form 4 buys and the Dec 1-3 Form 4/144s; still record Dec 3 PUC Comanche Peak
  vote (VST), Dec 3 signing-day move, LEU Dec 7 investor day, Dec 11 CR. If round136 JSON lands, read it first.

## 2026-12-03 ~12:50 UTC, thread 1 (insiders and big holders: Dec 1-3 filings, Cameco's own share sales)
- Owner questions: none open (research_queue empty).
- price files: not linked, the scheduled task's GitHub access covers only OnlyFaudel/swing-desk (clone of swing-desk-data asks for
  credentials). No test, 0 variants (no trials_inbox entry).
- Insider BUYS: none new. Last open-market buys in our US names remain VST CEO Burke (Aug 24-Sep 1), CEG director Crandall (Aug 11),
  UUUU CEO Bhappu/chair Hansen (Jul 7-8); no new 13D in our names found by search. Cluster idea stays rejected (fact 41).
- Sells: TLN officers kept selling into the highs: Lebsack ~$5.6M discretionary Nov 30-Dec 1, CAO Wright ~$5.7M under his plan;
  discretionary total since Nov 11 ~$8.8M, no CEO/director sale (fact 0 updated). OKLO founders: correction to the 10b5-1 calendar
  fact: they already sell ~80k shares on the first trading day of each month (Nov 2, Dec 1) under the old plan, before the new 2.5M
  plan starts Jan 12; the two founders' Form 4s report the same trust sales (don't double-count).
- New: Cameco renewed and DOUBLED its ATM to US$1B (Nov 5 2026, to Dec 5 2029, TD/CIBC/Scotia) under a new US$3B shelf (F-10
  333-299849). ~3.4% of shares at ~$67; the 2024 US$500M program looks unused (share count flat at 435.5M Feb-Jul 2026). Ready
  route for Westinghouse AP1000 equity; context fact (expires 2027-03-31).
- Next run: thread 2 (government) or record first: Dec 3 Texas PUC Comanche Peak vote (VST), Dec 3 permitting-bill signing-day move,
  LEU Dec 7 investor day (out-of-sample for round118), Dec 9 FINRA short interest, Dec 11 CR. Check Cameco's Q4 results (~mid-Feb)
  for ATM sales. If round136 JSON lands, read it first.

## 2026-12-03 ~17:20 UTC, thread 2 (government: FERC and Texas PUC meeting days, tested)
- Owner questions: none open (research_queue has no "from": "owner" item).
- price files: LINKED this run (swing-desk-data cloned next to the repo, `datarepo.py link` ok; data through Dec 2). Web: search
  titles only; page reading (web-fetch) was refused this run, so nothing below quotes a page body.
- Live items: Texas PUC Comanche Peak vote (item 10 today) and the permitting-bill signing not yet reported in search at ~11:45 ET
  (Hunter is on the PUC result). New: the consumer advocates' PJM auction complaint is FERC docket EL27-21-000 (PJM answer filed
  Nov 30, from PJM's filing file names); added to fact 169. FERC's Dec 17 meeting is after the Dec 9-15 window, so a postponement
  would have to be a notational order.
- Test research/round139_agency_meeting_days.py (official prices, 113 FERC meetings 2016-26, 111 PUCT meetings 2021-26 from the
  Hunter's calendar): meeting days are NOT riskier for CEG/VST/TLN/NRG/PEG (abs excess 0.86% vs 0.99% on other Thursdays; 2021-26
  1.09% vs 1.12%; PUCT 1.54% vs 1.64% for VST+NRG) and no drift before/on/after in either era. REJECTED fact added; fact 73's
  "treat FERC meeting days as event risk" corrected to "treat the dated orders as event risk". 24 variants (family
  agency_meeting_days) in trials_inbox. Simulator not run (no candidate).
- Next run: thread 3 (people). Record first: Dec 3 PUC Comanche Peak result + the 4CP/12-peak transmission-cost rule vote (VST/NRG),
  signing-day move (Dec 3 prices), LEU Dec 7 investor day (out-of-sample for round118), any FERC order in EL27-21 before Dec 9,
  Dec 11 CR. With prices linked, the round136 power-price stock test can run here once EIA's files are in $SCR (the download needs
  page access; otherwise still a VM request).

## 2026-12-04 ~00:45 UTC, thread 3 (people: quick check, signing recorded)
- Owner questions: none open (research_queue empty).
- price files: LINKED (data through Dec 3). Web: search titles; one SEC page read through the fetch helper; CNBC page fetch failed.
- People: nothing new since the Dec 3 01:00 UTC entry. Two searches surfaced only known items (CEG-Google Oct 6; Oklo-Centrus definitive
  HALEU contracts Nov 12, already in fact 75: deliveries from Piketon from 2029, Oklo prepays, formalizes the June LOI; LEU -7.4% / OKLO
  -5.5% that day and -12.5% / -7.1% since, vs SPY -2.4%: one more deal headline that did not hold, as facts 95/127 say).
- Recorded: Trump SIGNED the permitting bill Thu Dec 3 (fact 92). Signing day: fuel/reactor basket +1.0%, power +1.3%, SPY +0.0%
  (pass day Dec 1 +3.8%, Dec 2 -0.5%): no spike, no sell-off. FERC's 90-day transmission-pricing clock runs to ~Mar 3 2027.
- No test, 0 variants (no trials_inbox entry). Texas PUC Comanche Peak result still not public (Hunter is on it).
- Next run: thread 4 (idea lab; prices are linked). Record first: LEU Dec 7 investor day (out-of-sample for round118: what Vexler says
  on HALEU funding now that DOE stopped paying and Oklo prepays), PUC Comanche Peak + 4CP rule result, Dec 9 FINRA short interest,
  Dec 11 CR. The round136 power-price stock test can run with prices linked if EIA's files can be downloaded (else VM request).

## 2026-12-04 ~08:55 UTC, thread 4 (idea lab: 5% stake disclosures, tested)
- Owner questions: none open (research_queue has no "from": "owner" item).
- price files: LINKED (data through Dec 3). No web search this run (the test used the Hunter's dated filings).
- Idea from thread 1: does a 13D/13G stake disclosure predict the stock? The playbook has a card for it and the Hunter dated 34
  filings 2016-26, but nobody had measured the days after. research/round141_stake_disclosures.py (+ .json): next 5/20/60 sessions vs
  SPY and vs the other core names, 0.2% cost, entry one session later when EDGAR's acceptance time is unknown, clustered by day.
- Result: nothing. All filings -1.0% vs SPY at 20 sessions (t -0.4; 2016-20 -1.7%, 2021-26 -0.7%). Index funds crossing 5%: -2.8% vs
  peers in the first 5 sessions (t -1.8, cooling after the run-up), gone by 60. New/larger non-index holders: -2.5% vs SPY (t -0.7).
  Holders cutting (Rubric/TLN x3, Bawabeh, Barclays, QIA): +1.9% (t 0.2), so no weakness after a big holder sells down.
  Limits: 34 events, 9 before 2021, no true activist 13D campaign in our names. REJECTED fact added. 30 variants (new family
  stake_disclosures) in trials_inbox. Simulator not run (no candidate).
- Next run: thread 5 (data scout). Record first: LEU Dec 7 investor day (out-of-sample for round118), PUC Comanche Peak + 4CP rule
  result, Dec 9 FINRA short interest, Dec 11 CR. Untested Hunter cards left for a later thread 4: acquisition (39 dated events:
  acquirer after the announcement) and index_addition/index_change (28). round136 power-price stock test still needs EIA's files.

## 2026-12-04 ~16:45 UTC, thread 5 (data scout: EIA quarterly U.S. uranium production; Census data-center spending checked)
- Owner questions: none open (research_queue has no "from": "owner" item).
- price files: LINKED (data through Dec 3). Web: two searches, four pages read through the fetch helper.
- New feed: EIA Domestic Uranium Production Report (quarterly, ~7 weeks after quarter end, free xlsx tables 1-2, facility level; the
  bot has no EIA uranium route). Q3 2026 (out Nov 20): 243,673 lb U3O8, -78% from Q2's 1,087,504. Cause: UUUU stopped White Mesa in
  June after reaching guidance (next campaign December, ~1M lb), so the count rebounds in the Feb/May 2027 reports. EIA is reposting
  the report: 17,352 lb of UEC's was counted twice (Skillings, Dec 1; corrected Q3 226,321 lb). Release day Nov 20: miners -5% to
  -10% but URA -6.6%, SPY -3.6% and all bounced Nov 23: market sell-off, no reaction to the report. Context fact added (expires
  2027-02-28); feed-inventory fact got items 11-12. No trade rule, 0 variants (no trials_inbox entry).
- Census construction spending (C30): press release has only a private "Office" line, no data-center line; the time-series file
  privsatime.xlsx was not opened from here.
- DATA REQUESTS: (a) VM: open census.gov/construction/c30/xlsx/privsatime.xlsx and report whether it has a "Data center" row and from
  which month; (b) Engineer, after the close, low priority: a quarterly read of EIA's qupd_tbl1/tbl2.xlsx into the miners' dossiers.
- Next run: thread 1 (insiders/holders): Form 4s Dec 1-7, any 13D/13G. Record first: LEU Dec 7 investor day (out-of-sample for
  round118), PUC Comanche Peak + 4CP rule result, Dec 9 FINRA short interest, Dec 11 CR. Data-scout ideas not yet looked at: Nasdaq
  trade-halt RSS (LULD halts in OKLO/SMR/NNE), White House presidential-actions feed (executive orders before the Federal Register),
  Department of War daily contract announcements (BWXT). Untested Hunter cards for thread 4: acquisition (39), index changes (28).

## 2026-12-05 ~00:50 UTC, thread 1 (insiders and big holders: quick check)
- Owner questions: none open (research_queue has no "from": "owner" item).
- price files: LINKED (not read this run). Web: two searches, four pages read through the fetch helper.
- nothing new since the Dec 3 12:50 UTC entry: no new open-market insider buy and no new 13D/13G in our names surfaced. The hits were
  all old (Van Eck 13Gs on LEU 5.13% and UUUU 5.17% filed Feb 13; Vanguard's Oklo 13G/A to 0% filed Mar 27 is its Jan 12 reporting
  split, not a sale; Rep. Cisneros's small CCJ sale is Dec 24 2025, disclosed Jan 12). No fact added, no test, 0 variants.
- Next run: thread 2 (government). Record first: LEU Dec 7 investor day (out-of-sample for round118), PUC Comanche Peak + 4CP rule
  result, Dec 9 FINRA short interest, Dec 11 CR. Thread 1 next time: Form 4s Dec 4-11 (search can't see EDGAR's daily index; the
  bot's insiders.py feed is the better source). Untested Hunter cards for thread 4: acquisition (39), index changes (28). Data-scout
  ideas not yet looked at: Nasdaq trade-halt RSS, White House presidential-actions feed, Department of War contract announcements.

## 2026-12-05 ~08:50 UTC, thread 2 (government: quick check)
- Owner questions: none open (research_queue has no "from": "owner" item).
- price files: LINKED (not read this run). Web: three searches, three pages read through the fetch helper.
- nothing new since the Dec 3 17:20 UTC entry and the Dec 4 updates in facts 91/170: no FERC order in EL27-21 surfaced (PJM auction
  still opens Wed Dec 9 unless a notational order lands Mon-Tue); no CR text or vote date yet (newest coverage found is Nov 30-Dec 1:
  end date February vs Mar 31, Iran-war limits and $5B Golden Dome the sticking points); Texas PUC Comanche Peak + 4CP rule result
  still not public in search (RTO Insider's tag page is a stale Feb 2026 copy). No fact added, no test, 0 variants.
- Next run: thread 3 (people). Record first: any FERC EL27-21 order Dec 7-8, LEU Dec 7 investor day (out-of-sample for round118),
  PUC Comanche Peak + 4CP rule result (default approval Sat Dec 12 under Util. Code 39.169(e)), Dec 9 FINRA short interest, Dec 11
  CR. Untested Hunter cards for thread 4: acquisition (39), index changes (28). Data-scout ideas not yet looked at: Nasdaq
  trade-halt RSS, White House presidential-actions feed, Department of War contract announcements.

## 2026-12-05 ~16:45 UTC, thread 3 (people: quick check)
- Owner questions: none open (research_queue has no "from": "owner" item).
- price files: LINKED (not read this run). Web: two searches, no page read.
- nothing new since the Dec 4 00:45 UTC entry: the searches surfaced only known items (CEG-Google 890 MW Oct 6, Meta's earlier
  nuclear deals, Kazatomprom's CEO change already in fact 60); no new hyperscaler power deal and no new executive, Sprott or
  Kazatomprom statement dated Dec 4-5. Friday's sell-off is already fact 181. No fact added, no test, 0 variants.
- Next run: thread 4 (idea lab). Record first: any FERC EL27-21 order Dec 7-8, LEU Dec 7 investor day (out-of-sample for round118),
  PUC Comanche Peak + 4CP rule result (default approval Sat Dec 12), Dec 9 FINRA short interest, Dec 11 CR. Thread 4 candidates:
  index changes (28 dated Hunter events; the Dec 11 Russell and Dec 18 S&P/FTSE days in fact 71 make it timely); the round136
  power-price stock test still needs EIA's files. Data-scout ideas not yet looked at: Nasdaq trade-halt RSS, White House
  presidential-actions feed, Department of War contract announcements.

## 2026-12-06 ~00:45 UTC, thread 4 (idea lab: index additions and deletions, round 156)
- Owner questions: none open (research_queue has no "from": "owner" item).
- price files: LINKED (daily prices through Dec 4). Web: none needed (the events are the Hunter's dated index_change card).
- Tested: buy after one of our names is announced as joining an index, sell/avoid after a deletion (30 dated announcements
  2017-2026, 25 additions and 5 removals, entry at the first session's close, 5 and 20 sessions vs SPY and vs the other core
  names, 0.2% cost, clustered by day). 10 variants (family event_cards, logged in trials_inbox.json).
- Result: REJECTED. Additions at 5 sessions +5.3% vs SPY (t 1.7, median -0.25%, 47% up), +6.3% vs the other names (t 2.5) but
  that is four outliers (FISN Nov 2026, NNE Sep 2024, URG May 2026, VST 2024); 20 sessions +5.0% vs the others (t 1.2). Only two
  usable additions before 2021, so the two-era rule can't be met. Removals fall with the group (-6.7% vs SPY, -1.9% vs the
  others, 4 days). Simulator not run (no candidate). Desk fact added (rejected): no index buying to count on for UROY into
  Dec 11, no extra selling to fear in URG.
- Every Hunter event card is now tested (acquisition round 142, offerings 143, index changes 156).
- Next run: thread 5 (data scout): Nasdaq trade-halt RSS, White House presidential-actions feed, Department of War contract
  announcements. Record first: any FERC EL27-21 order Dec 7-8, LEU Dec 7 investor day (out-of-sample for round118), PUC Comanche
  Peak + 4CP rule result (default approval Sat Dec 12), Dec 9 FINRA short interest, Dec 11 CR. Thread 4 next time: the round136
  power-price stock test still needs EIA's files; otherwise take an idea from threads 1-3.

## 2026-12-06 ~08:55 UTC, thread 5 (data scout: halts, White House, War Department contracts)
- Owner questions: none open (research_queue has no "from": "owner" item).
- price files: LINKED (not read this run). Web: three searches, five pages read through the fetch helper (whitehouse.gov and the
  war.gov contract list could not be read directly: one refused, one came back without its links).
- Found: (1) Nasdaq's trade-halt RSS is free, covers Nasdaq and other-exchange listings, updates once a minute (poll no faster),
  has reason codes (LUDP/LUDS/M volatility pauses, T1/T2 news, T12, H10) and a by-day history (&haltdate=mmddyyyy). The bot reads
  no halt data today. (2) White House presidential-actions feed (address from Feeder's directory, not tested): first text of
  executive orders and determinations, hours to days before the Federal Register; nothing on our sector Dec 4-5. (3) Department
  of War contracts: $7.5M+ each business day at 5 p.m.; no feed confirmed; low value (BWXT contract rule already rejected).
- Verdict: one desk fact added (ops). No test, 0 variants.
- Data requests for the bot (VM, after the close, low priority): (a) Engineer: one test call of the halt feed, confirm NYSE names
  appear, then a once-a-minute reader that flags a halt in a held or about-to-buy name; (b) a by-day backfill of the halt feed since
  2016 (one call a minute) saved as research/halts_history.csv for a thread-4 test; (c) one test call of the two whitehouse.gov
  feed addresses in the fact.
- Next run: thread 1 (insiders/holders: Form 4s Dec 4-11, any 13D/13G). Record first: any FERC EL27-21 order Dec 7-8, LEU Dec 7
  investor day (out-of-sample for round118), PUC Comanche Peak + 4CP rule result (default approval Sat Dec 12), Dec 9 FINRA short
  interest, Dec 11 CR. Thread 4 next time: volatility-pause test once halts_history.csv exists; the round136 power-price stock
  test still needs EIA's files.

## 2026-12-06 ~16:45 UTC, thread 1 (insiders and big holders: quick check)
- Owner questions: none open (research_queue has no "from": "owner" item).
- price files: LINKED (TLN and OKLO closes read through Dec 4). Web: two searches, no page read.
- nothing new that matters since the Dec 5 00:50 UTC entry. The bot's Form 4 feed (filings through Dec 4) has one new trade: TLN's
  Chief Accounting Officer Plagens sold 1,563 shares Dec 3 at $397.59 (~$0.62M, not under a plan; half his stake gone in two
  weeks). Added as an update to the existing TLN officer-selling fact (discretionary selling now ~$9.4M across 3 officers; still
  context only, insider sales don't predict our names). No insider buy, no new 13D/13G; the searches surfaced only old items
  (Energy Fuels CEO's July buy is already in the feed). No new fact, no test, 0 variants.
- Next run: thread 2 (government). Record first: any FERC EL27-21 order Dec 7-8 (PJM auction opens Dec 9), LEU Dec 7 investor day
  (out-of-sample for round118), PUC Comanche Peak + 4CP rule result (default approval Sat Dec 12), Dec 9 FINRA short interest,
  Dec 11 CR. Thread 1 next time: Form 4s filed Dec 7-14 from the bot's feed. Thread 4 next time: volatility-pause test once
  halts_history.csv exists; the round136 power-price stock test still needs EIA's files.

## 2026-12-09 ~00:45 UTC, thread 2 (government: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, no page read.
- nothing new: DOE results were the known $2.7B enrichment awards, HALEU rounds and the $11M HALEU-package awards; trade-rule
  results were the known Section 232 refusal and Russian-ban waiver pages (all on file). Decision-Makers checked FERC EL27-21,
  NRC permits, Texas PUC and Hazle Twp at 16:51 ET Dec 8 (nothing new), so not repeated. No fact, no test, 0 variants.
- Next run: thread 3 (people). Record first: UEC results Dec 10, Dec 11 CR, Dec 11 Russell/Dec 18 S&P index days, Oracle Dec 14,
  PJM auction close Dec 15 / results Dec 22, any EL27-21 order. Thread 4 next time: volatility-pause test once halts_history.csv
  exists; round136 power-price test still needs EIA's files.

## 2026-12-09 ~08:50 UTC, thread 3 (people)
- Owner questions: none open. price files: LINKED (LEU/SPY closes read, percentages only). Web: three searches, three pages read
  through the fetch helper. Hyperscaler/Sprott/Kazatomprom searches surfaced only old items (Meta Jan 2026 deals, 2025 reports).
- Found: Centrus (LEU) Dec 7 investor day: 96 cascades by 2033 (13 years earlier), 2026 capex guidance raised to $500-650M, revenue
  to $500-550M, CFO openly on dilution worries and "capital markets" as an option. LEU -10.7% Dec 7 vs SPY -1.0%; week before -2.3%
  vs SPY 0.0%. Out-of-sample for round118: agrees (pre-event sag, no pop to chase).
- Verdict: one event fact added (LEU, watch for a raise; a filing is a risk day, not a buy). Out-of-sample note appended to the
  rejected investor-day fact. No test, 0 variants.
- Next run: thread 4 (idea lab) only if halts_history.csv or EIA's power files exist; otherwise thread 1 (Form 4s Dec 7-14 from the
  bot's feed; any LEU S-3/424B/convertible filing). Record first: UEC results Dec 10, Dec 11 CR, Dec 11 Russell/Dec 18 S&P index
  days, Oracle Dec 14, PJM auction close Dec 15 / results Dec 22, any EL27-21 order.

## 2026-12-09 ~16:45 UTC, thread 1 (insiders and big holders: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, no page read.
- nothing new: the bot's Form 4 feed (through Dec 8) adds only small items: LEU CEO Vexler option exercise + tax withholding
  Dec 4 (no open-market trade), OKLO GC Narayanadas plan sale ~$12k Dec 4, NNE director Law plan sale ~$63k Dec 3. No insider
  buy, no new 13D/13G (searches surfaced only the known July UUUU CEO buy and old LEU 13G pages). No fact, no test, 0 variants.
  halts_history.csv and EIA's power files still missing, so thread 4 stays blocked.
- Next run: thread 2 (government). Record first: UEC results Dec 10, Dec 11 CR, Dec 11 Russell/Dec 18 S&P index days, Oracle
  Dec 14, PJM auction close Dec 15 / results Dec 22, any EL27-21 order, any LEU S-3/424B/convertible filing.

## 2026-12-10 ~00:45 UTC, thread 2 (government: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, no page read.
- nothing new: NRC's newest release is still 26-085 (GLE Paducah licence, Nov 30, on file); DOE results were the known $2.7B
  enrichment and $11M HALEU-package awards. Hunter covered PJM auction / FERC EL27-21 at 00:12 UTC. No fact, no test, 0 variants.
- Next run: thread 3 (people). Record first: UEC results Dec 10, Dec 11 CR, Dec 11 Russell/Dec 18 S&P index days, Oracle Dec 14,
  PJM auction close Dec 15 / results Dec 22, any EL27-21 order (comments due Dec 17), any LEU S-3/424B/convertible filing.

## 2026-12-10 ~08:45 UTC, thread 3 (people: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, no page read.
- nothing new: UEC fiscal Q1 2027 results (Dec 10) not out yet at 03:45 ET; hyperscaler search surfaced only items on file
  (Google/Constellation 11-unit uprate Oct 6, Meta/Vistra/Oklo Jan 2026). No fact, no test, 0 variants.
- Next run: thread 1 (Form 4s Dec 7-14 from the bot's feed; any LEU S-3/424B/convertible filing). Thread 4 stays blocked until
  halts_history.csv or EIA's power files exist. Record first: UEC results Dec 10, Dec 11 CR, Dec 11 Russell/Dec 18 S&P index days,
  Oracle Dec 14, PJM auction close Dec 15 / results Dec 22, any EL27-21 order (comments due Dec 17).

## 2026-12-10 ~16:45 UTC, thread 1 (insiders and big holders: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, no page read.
- nothing new: the bot's Form 4 feed (through Dec 9 17:35 ET) adds only small items since last run: OKLO GC Narayanadas another
  plan sale ~$4k Dec 9, TLN director Abbas sale ~$100k (275 sh, not on a plan) Dec 9. No insider buy, no new 13D/13G (searches
  surfaced only the July UUUU CEO buy and old LEU 13G pages). UEC's Dec 10 drop already answered by the Hunter. No fact, no test,
  0 variants. halts_history.csv and EIA's power files still missing, so thread 4 stays blocked.
- Next run: thread 2 (government). Record first: Dec 11 CR, Dec 11 Russell/Dec 18 S&P index days, Oracle Dec 14, PJM auction close
  Dec 15 / results Dec 22, any EL27-21 order (comments due Dec 17), any LEU S-3/424B/convertible filing.

## 2026-12-11 ~00:45 UTC, thread 2 (government: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, no page read.
- nothing new: NRC's newest release still 26-085 (GLE Paducah, on file); permitting search surfaced only the House pass Dec 1 and
  signing Dec 3 (both on file). No fact, no test, 0 variants.
- Next run: thread 3 (people). Record first: Dec 11 CR outcome, Dec 11 Russell/Dec 18 S&P index days, Oracle Dec 14, PJM auction
  close Dec 15 / results Dec 22, any EL27-21 order (comments due Dec 17), any LEU S-3/424B/convertible filing.

## 2026-12-11 ~08:45 UTC, thread 3 (people: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, one page read.
- nothing new: hyperscaler search surfaced only items on file (Meta/Vistra/Oklo/TerraPower Jan 2026, Google/Constellation);
  Cameco/Kazatomprom/Sprott search surfaced only old items (Cameco+Orano buying TEPCO's 5% of Cigar Lake, announced Jun 2 2026,
  Cameco to 57.418% for ~C$115.75M, close expected Q3 2026: too small and too old to matter). No fact, no test, 0 variants.
- Next run: thread 1 (Form 4s Dec 10-14 from the bot's feed; any LEU S-3/424B/convertible filing). Thread 4 stays blocked until
  halts_history.csv or EIA's power files exist. Record first: Dec 11 CR outcome, Dec 11 Russell/Dec 18 S&P index days, Oracle
  Dec 14, PJM auction close Dec 15 / results Dec 22, any EL27-21 order (comments due Dec 17).

## 2026-12-11 ~16:45 UTC, thread 1 (insiders and big holders: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, no page read.
- nothing new: the bot's Form 4 feed (updated Dec 10 17:33 ET) has nothing after last run's items (TLN Abbas sale, OKLO GC plan
  sales, LEU CEO exercise/withholding). Searches surfaced only the July UUUU CEO buy and old LEU/DNN/NNE 13G pages. No LEU
  S-3/424B/convertible seen. No fact, no test, 0 variants. Thread 4 stays blocked (no halts_history.csv / EIA power files).
- Next run: thread 2 (government). Record first: Dec 11 CR outcome, Dec 18 S&P index day, Oracle Dec 14, PJM auction close
  Dec 15 / results Dec 22, any EL27-21 order (comments due Dec 17), any LEU raise.

## 2026-12-12 ~00:45 UTC, thread 2 (government: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, no page read.
- nothing new: NRC's release list still tops out at 26-085 (GLE Paducah, on file); the FERC/PJM search surfaced no EL27-21 order
  (only old auction releases and the EL27-11 filing). No fact, no test, 0 variants.
- Next run: thread 3 (people). Record first: Dec 11 CR outcome, Dec 18 S&P index day, Oracle Dec 14, PJM auction close Dec 15 /
  results Dec 22, any EL27-21 order (comments due Dec 17), any LEU raise.

## 2026-12-12 ~08:45 UTC, thread 3 (people: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, no page read.
- nothing new: hyperscaler search surfaced only items on file (Meta/Vistra/Oklo/TerraPower Jan 2026, Google/Constellation);
  Cameco/Kazatomprom/Sprott search surfaced only old items (2025 production figures, Cigar Lake/TEPCO stake, on file). No fact,
  no test, 0 variants.
- Next run: thread 1 (Form 4s Dec 10-14 from the bot's feed; any LEU S-3/424B/convertible filing). Thread 4 stays blocked until
  halts_history.csv or EIA's power files exist. Record first: Dec 11 CR outcome, Dec 18 S&P index day, Oracle Dec 14, PJM auction
  close Dec 15 / results Dec 22, any EL27-21 order (comments due Dec 17), FERC Dec 17 co-location order (Hunter: agenda E-1).

## 2026-12-12 ~16:45 UTC, thread 1 (insiders and big holders)
- Owner questions: none open. price files: LINKED (read UEC/CCJ/URA closes only). Web: one search, no page read.
- Found: UEC CEO Adnani ($125k at $5.00), EVP Melbye ($75k at $5.19) and CFO Man ($52k at $5.20) bought on the open market Dec 11,
  not on plans, the day after UEC's -15.8% results drop: the first UEC open-market buys in the feed (since Nov 2025). Also only an
  OKLO GC plan sale (~$7k). No 13D/13G, no LEU raise seen.
- Verdict: context fact added (insider buying, clusters included, is already rejected 2008-2026; URG's post-fall buys failed too).
  No test, 0 variants.
- Next run: thread 2 (government). Record first: Dec 18 S&P index day, Oracle Dec 14, PJM auction close Dec 15 / results Dec 22,
  any EL27-21 order (comments due Dec 17), FERC Dec 17 co-location order (agenda E-1). Thread 4 still blocked (no
  halts_history.csv / EIA power files). Optional later: how UEC does vs the miners by Jan 31 after this cluster (descriptive only).

## 2026-12-13 ~00:45 UTC, thread 2 (government: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, no page read.
- nothing new: NRC's release list surfaced nothing past 26-085 (GLE Paducah, on file) and the 2026 licensing-overhaul items (on
  file); the FERC co-location search surfaced only the Dec 2025 PJM order and its law-firm write-ups, no Dec 17 2026 order yet and
  no EL27-21 order. No fact, no test, 0 variants.
- Next run: thread 3 (people). Record first: Oracle Dec 14, PJM auction close Dec 15 / results Dec 22, FERC Dec 17 open meeting
  (co-location, agenda E-1; EL27-21 comments due Dec 17), Dec 18 S&P index day. Thread 4 still blocked (no halts_history.csv /
  EIA power files).

## 2026-12-13 ~08:45 UTC, thread 3 (people: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, no page read.
- nothing new: hyperscaler/power-deal search surfaced only items on file (Constellation Q3 Peak+/uprates/Crane, Meta-Vistra-Oklo-
  TerraPower Jan 2026, Google/Constellation, Amazon/Talen FERC); Cameco/Kazatomprom/Sprott search surfaced only 2025 items. No
  fact, no test, 0 variants.
- Next run: thread 1 (Form 4s Dec 11-15 from the bot's feed; follow-up on the UEC cluster; any LEU raise). Record first: Oracle
  Dec 14, PJM auction close Dec 15 / results Dec 22, FERC Dec 17 open meeting (co-location, agenda E-1; EL27-21 comments due
  Dec 17), Dec 18 S&P index day. Thread 4 still blocked (no halts_history.csv / EIA power files).

## 2026-12-13 ~16:45 UTC, thread 1 (insiders: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: one search, no page read.
- nothing new: the bot's Form 4 feed (updated Dec 12 17:30) has nothing filed since the Dec 11 UEC cluster and the OKLO GC sale
  (both on file); the search surfaced only those and the Jul 2026 UUUU Bhappu buy (on file). No 13D/13G, no LEU raise. No fact,
  no test, 0 variants.
- Next run: thread 2 (government). Record first: Oracle Dec 14, PJM auction close Dec 15 / results Dec 22, FERC Dec 17 open
  meeting (co-location, agenda E-1; EL27-21 comments due Dec 17), Dec 18 S&P index day. Thread 4 still blocked (no
  halts_history.csv / EIA power files).

## 2026-12-14 ~00:45 UTC, thread 2 (government: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, no page read.
- nothing new: NRC's release list still tops out at 26-085 (GLE Paducah, on file) plus the 2026 licensing items on file; the FERC
  co-location search surfaced only the Dec 2025 PJM order and its write-ups (no Dec 17 2026 order yet, no EL27-21 order). No fact,
  no test, 0 variants.
- Next run: thread 3 (people). Record first: Oracle Dec 14, PJM auction close Dec 15 / results Dec 22, FERC Dec 17 open meeting
  (co-location, agenda E-1; EL27-21 comments due Dec 17), Dec 18 S&P index day. Thread 4 still blocked (no halts_history.csv /
  EIA power files).

## 2026-12-14 ~08:45 UTC, thread 3 (people: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, no page read.
- nothing new: hyperscaler search surfaced only items on file (Google/Constellation 890 MW Oct 2026, Meta-Vistra-Oklo-TerraPower
  Jan 2026, Carnegie Jun 2026 review); Cameco/Kazatomprom/Sprott search surfaced only 2025 items and the Cigar Lake TEPCO stake
  (on file, Jul 2). No fact, no test, 0 variants.
- Next run: thread 1 (Form 4s Dec 12-15 from the bot's feed; any LEU raise). Record first: Oracle Dec 14, PJM auction close
  Dec 15 / results Dec 22, FERC Dec 17 open meeting (co-location, agenda E-1; EL27-21 comments due Dec 17), Dec 18 S&P index day.
  Thread 4 still blocked (no halts_history.csv / EIA power files).

## 2026-12-14 ~16:45 UTC, thread 1 (insiders: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: one search, no page read.
- nothing new: the bot's Form 4 feed (updated Dec 13 17:30) has nothing filed since the Dec 11 UEC cluster (Adnani, Man, Melbye)
  and the OKLO GC sale (both on file); the search surfaced only those and the Jul 2026 UUUU Bhappu buy (on file). No 13D/13G, no
  LEU raise. No fact, no test, 0 variants.
- Next run: thread 2 (government). Record first: Oracle Dec 14, PJM auction close Dec 15 / results Dec 22, FERC Dec 17 open
  meeting (co-location, agenda E-1; EL27-21 comments due Dec 17), Dec 18 S&P index day. Thread 4 still blocked (no
  halts_history.csv / EIA power files).

## 2026-12-15 ~00:45 UTC, thread 2 (government: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, no page read.
- nothing new: NRC's 2026 release list still tops out at 26-085 (GLE Paducah) plus licensing items on file (Clinch River SMR,
  Long Mott HTGR permit, DOE/DoW-authorized designs rule, Part 50/53 overhaul); DOE search surfaced only on-file items ($2.7B
  enrichment awards, HALEU program, reactor pilot). No fact, no test, 0 variants.
- Next run: thread 3 (people). Record first: PJM auction close Dec 15 / results Dec 22, FERC Dec 17 open meeting (co-location,
  agenda E-1; EL27-21 comments due Dec 17), Dec 18 S&P index day. Thread 4 still blocked (no halts_history.csv / EIA power files).

## 2026-12-15 ~08:45 UTC, thread 3 (people: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, no page read.
- nothing new: hyperscaler search surfaced only items on file (Google/Constellation 20-yr deal, Meta-Vistra-Oklo-TerraPower
  Jan 2026); Cameco/Kazatomprom/Sprott search surfaced only 2025 production figures and the Dec 2025 Sprott report. No fact,
  no test, 0 variants.
- Next run: thread 1 (Form 4s Dec 12-15 from the bot's feed; any LEU raise). Record first: PJM auction close Dec 15 / results
  Dec 22, FERC Dec 17 open meeting (co-location, agenda E-1; EL27-21 comments due Dec 17), Dec 18 S&P index day. Thread 4 still
  blocked (no halts_history.csv / EIA power files).

## 2026-12-15 ~16:45 UTC, thread 1 (insiders: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: one search, no page read.
- Found: the bot's Form 4 feed (updated Dec 14 17:33) adds Oklo founders' Dec 10 forms (filed Dec 14): a 632,750-share gift
  (code G) plus paired J transfers between their own entities, same year-end pattern as Dec 2025. No P or S, so not a signal
  for our insider tests. Wrote a context fact so agents don't read it as founder selling. Nothing else new since the Dec 11 UEC
  buy cluster; no 13D/13G, no LEU raise in the search. No test, 0 variants.
- Next run: thread 2 (government). Record first: PJM auction results Dec 22, FERC Dec 17 open meeting (co-location, agenda E-1;
  EL27-21 comments due Dec 17), Dec 18 S&P index day, Oklo founders' 10b5-1 plan from Jan 12. Thread 4 still blocked (no
  halts_history.csv / EIA power files).

## 2026-12-16 ~00:45 UTC, thread 2 (government: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, one page read (ANS index; article and Federal
  Register notice blocked).
- Found: the NRC WITHDREW the AP1000 design-certification renewal direct final rule (FR Dec 4 2026, doc 2026-24698) after a
  significant adverse comment (7 comments); it was due to take effect Dec 28. Procedural delay, not a denial; no new date.
  Corrected the federal-calendar fact that said "renewed Oct 14" and added a context fact (CCJ, BWXT). NRC releases otherwise
  still top out at 26-085; FERC co-location search surfaced only the Dec 2025 order (on file). No test, 0 variants.
- Next run: thread 3 (people). Record first: FERC Dec 17 open meeting (co-location, agenda E-1; EL27-21 comments due Dec 17),
  Dec 18 S&P index day, PJM auction results Dec 22, AP1000 renewal reissue (read FR 2026-24698 if the bot can fetch it: data
  request), Oklo founders' 10b5-1 plan from Jan 12. Thread 4 still blocked (no halts_history.csv / EIA power files).

## 2026-12-16 ~08:45 UTC, thread 3 (people: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, no page read.
- nothing new: hyperscaler search surfaced only the Jan 2026 Meta-Vistra-Oklo-TerraPower deals and Meta-Constellation (on file);
  Cameco/Kazatomprom/Sprott search surfaced only 2025 figures, the Dec 2025 Sprott report and the Cigar Lake TEPCO stake (on
  file). No fact, no test, 0 variants.
- Next run: thread 1 (Form 4s Dec 15-16 from the bot's feed; any LEU raise). Record first: FERC Dec 17 open meeting
  (co-location, agenda E-1; EL27-21 comments due Dec 17), Dec 18 S&P index day, PJM auction results Dec 22, AP1000 renewal
  reissue (FR 2026-24698, data request), Oklo founders' 10b5-1 plan from Jan 12. Thread 4 still blocked (no halts_history.csv /
  EIA power files).

## 2026-12-16 ~16:45 UTC, thread 1 (insiders: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: one search, no page read.
- Found: the bot's Form 4 feed (updated Dec 15 17:32) adds two Oklo officer forms filed Dec 15: CPO Renner and Chief of Staff
  Hanson each had a small award settle Dec 13 (code M) and sold ~500 shares Dec 14 at $18.92 (~$9k each, ~40% of the vest =
  tax cover). Added as an update to the Oklo founders' context fact. No P (buy) rows anywhere since the Dec 11 UEC cluster; the
  search surfaced no new 13D/13G and no LEU raise. No test, 0 variants.
- Next run: thread 2 (government). Record first: FERC Dec 17 open meeting (co-location, agenda E-1; EL27-21 comments due Dec 17),
  Dec 18 S&P index day, PJM auction results Dec 22, AP1000 renewal reissue (FR 2026-24698, data request), Oklo founders' 10b5-1
  plan from Jan 12. Thread 4 still blocked (no halts_history.csv / EIA power files).

## 2026-12-17 ~00:45 UTC, thread 2 (government: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, no page read.
- nothing new: NRC releases still top out at 26-085 (laser enrichment license, on file); FERC search surfaced only the Dec 2025
  PJM co-location order and its 2026 follow-ups (on file). The Dec 17 FERC open meeting had not happened yet at run time
  (19:40 ET Dec 16). No fact, no test, 0 variants.
- Next run: thread 3 (people). Record first: FERC Dec 17 open meeting outcome (co-location, agenda E-1; EL27-21 comments due
  Dec 17), Dec 18 S&P index day, PJM auction results Dec 22, AP1000 renewal reissue (FR 2026-24698, data request), Oklo
  founders' 10b5-1 plan from Jan 12. Thread 4 still blocked (no halts_history.csv / EIA power files).

## 2026-12-17 ~08:50 UTC, thread 3 (people: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, two pages read.
- Found: Kazatomprom signed a multi-year natural-uranium supply deal with Kairos Power (private) on Dec 15 at the G20 in Miami;
  no volumes or price; Kairos says it covers its first 500 MW through 2037 (~0.1-0.2 Mlb/yr, tiny). Added as a context fact
  (CCJ, UEC, UUUU, DNN, NXE, LEU). Hyperscaler search: nothing new (Meta/Google/Constellation deals on file). A Trading
  Economics "6-week high" item carries a Dec 2025 date: stale, ignored. No test, 0 variants.
- Next run: thread 1 (Form 4s Dec 16-17 from the bot's feed). Record first: FERC Dec 17 open meeting outcome (co-location,
  agenda E-1; EL27-21 comments due Dec 17), Dec 18 S&P index day, PJM auction results Dec 22, AP1000 renewal reissue
  (FR 2026-24698, data request), Oklo founders' 10b5-1 plan from Jan 12. Thread 4 still blocked (no halts_history.csv / EIA
  power files).

## 2026-12-17 ~16:50 UTC, thread 1 (insiders: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, two pages read (via one fetch).
- nothing new: the bot's Form 4 feed (updated Dec 16 17:33) has nothing filed after Dec 15 (the Oklo tax-cover sales, on file);
  no P rows since the Dec 11 UEC cluster (Adnani, Man, Melbye; on file); search surfaced no new 13D/13G or LEU raise.
  FERC Dec 17 meeting: no order found yet at 11:45 ET; White & Case's Dec 14 agenda summary confirms E-1 = EL25-49-000/-003,
  AD24-11-002, Constellation v. PJM EL25-20-002, ER26-1088/ER26-1479 ("may be an order on the compliance filings and
  requests for rehearing"); ER27-531 is NOT on the agenda. No fact, no test, 0 variants.
- Next run: thread 2 (government). Record first: FERC Dec 17 E-1 outcome (EL25-49 / EL25-20 order text), Dec 18 S&P index
  day, PJM auction results Dec 22, Exelon EL27-11 comments Dec 21, AP1000 renewal reissue (FR 2026-24698, data request),
  Oklo founders' 10b5-1 plan from Jan 12. Thread 4 still blocked (no halts_history.csv / EIA power files).

## 2026-12-18 ~00:45 UTC, thread 2 (government: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: three searches, one fetch (FERC page refused, NRC list read).
- nothing new: FERC's December 2026 meeting summaries page exists but the fetch was refused, and no search result yet reports
  the Dec 17 E-1 outcome (EL25-49 / EL25-20 PJM co-location); NRC's 2026 release list (stored copy Dec 17) still tops out at
  26-085 (Nov 30). No fact, no test, 0 variants.
- Next run: thread 3 (people). Record first: FERC Dec 17 E-1 outcome (a press account or the order text; data request for the
  bot if only ferc.gov has it), Dec 18 S&P index day, PJM auction results Dec 22, Exelon EL27-11 comments Dec 21, AP1000 renewal
  reissue (FR 2026-24698, data request), Oklo founders' 10b5-1 plan from Jan 12. Thread 4 still blocked (no halts_history.csv /
  EIA power files).

## 2026-12-18 ~08:50 UTC, thread 3 (people: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: three searches, no fetch.
- nothing new: the FERC Dec 17 PJM co-location order (EL25-49-003) is already on file (FERC/PJM rule calendar fact); the
  Google-Constellation 3.6 GW / 890 MW uprate deal surfacing in search is the Oct 2026 deal already on file; no new
  hyperscaler, CEO, Sprott or Kazatomprom item. No fact, no test, 0 variants.
- Next run: thread 1 (insiders: Form 4s Dec 17-18 from the bot's feed). Record first: Dec 18 S&P index day outcome, PJM
  auction results Dec 22, Exelon EL27-11 comments Dec 21, AP1000 renewal reissue (FR 2026-24698, data request), Oklo founders'
  10b5-1 plan from Jan 12. Thread 4 still blocked (no halts_history.csv / EIA power files).

## 2026-12-18 ~16:45 UTC, thread 1 (insiders: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, one page read.
- nothing new: the bot's Form 4 feed (updated Dec 17 17:35) has nothing filed after Dec 15 (Oklo tax-cover sales, on file); last
  P rows are still the Dec 11 UEC cluster. A Stocktwits "Energy Fuels leadership buys" item is from Jul 10 2026 (Bhappu 74,000 sh
  at $13.08 Jul 7, Hansen 4,000 at $12.695 Jul 8; already in the feed). Search surfaced no new 13D/13G. No fact, no test, 0 variants.
- Next run: thread 2 (government). Record first: Dec 18 S&P index day outcome, PJM auction results Dec 22, Exelon EL27-11
  comments Dec 21, AP1000 renewal reissue (FR 2026-24698, data request), Oklo founders' 10b5-1 plan from Jan 12. Thread 4 still
  blocked (no halts_history.csv / EIA power files).

## 2026-12-19 ~00:45 UTC, thread 2 (government: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, one fetch (two DOE pages).
- nothing new: the DOE HALEU items that surfaced are old (third HALEU round to NASA/Radiant Jul 22 2026; $11M HALEU transport
  package awards incl. Westinghouse and Centrus's American Centrifuge Operating, Dec 8 2025). NRC search shows only on-file items
  (Long Mott CP, Crane EA). No fact, no test, 0 variants.
- Next run: thread 3 (people). Record first: PJM auction results Dec 22, Exelon EL27-11 comments Dec 21, AP1000 renewal reissue
  (FR 2026-24698, data request), Oklo founders' 10b5-1 plan from Jan 12, any NRC release after 26-085. Thread 4 still blocked
  (no halts_history.csv / EIA power files).

## 2026-12-19 ~08:45 UTC, thread 3 (people: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: three searches, one page read.
- nothing new that matters: Kazatomprom-Kairos supply deal (Dec 15) and the Uranium One contract vote (Dec 10) are on file. Only new
  item: Oklo and Lightbridge amended their non-binding Jan 2025 MOU to run through Dec 31 2029 (InvestorsHub via Finviz, Dec 17
  08:23): fuel-source evaluation, Lightbridge Fuel tests at Groves-1, 2027 recycling feasibility studies, possible co-located fuel
  plant at an Oklo Idaho site; no money, volumes or obligations. Partnership-headline fade fact already covers it. No fact, no test,
  0 variants.
- Next run: thread 1 (insiders: Form 4s Dec 17-19 from the bot's feed, NNE chairman's 10b5-1 sales from ~Dec 23). Record first:
  PJM auction results Dec 22, Exelon EL27-11 comments Dec 21, AP1000 renewal reissue (FR 2026-24698, data request), Oklo founders'
  10b5-1 plan from Jan 12, any NRC release after 26-085. Thread 4 still blocked (no halts_history.csv / EIA power files).

## 2026-12-19 ~16:45 UTC, thread 1 (insiders: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, no fetch.
- nothing new: the bot's Form 4 feed (updated Dec 18 17:32) still has nothing filed after Dec 15 (Oklo tax-cover sales, on file);
  last P rows are the Dec 11 UEC cluster (Melbye, Man; on file). Searches surfaced no new insider buy and no dated new 13D/13G
  in our names. No fact, no test, 0 variants.
- Next run: thread 2 (government). Record first: Exelon EL27-11 comments Dec 21, PJM auction results Dec 22, NNE chairman's 10b5-1
  sales from ~Dec 23, AP1000 renewal reissue (FR 2026-24698, data request), Oklo founders' 10b5-1 plan from Jan 12, any NRC release
  after 26-085. Thread 4 still blocked (no halts_history.csv / EIA power files).

## 2026-12-20 ~00:45 UTC, thread 2 (government: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, no fetch.
- nothing new: NRC results are on file (26-083/26-085, Long Mott CP, AP1000 renewal withdrawal); only new item is an NRC
  subsequent-license-renewal application for Prairie Island (Xcel, not in our names) and a Columbia CGEP commentary (Dec 14) on NRC
  licensing record (opinion, no event). No DOE/EO action dated this week. No fact, no test, 0 variants.
- Next run: thread 3 (people). Record first: Exelon EL27-11 comments Dec 21, PJM auction results Dec 22, NNE chairman's 10b5-1
  sales from ~Dec 23, AP1000 renewal reissue (FR 2026-24698, data request), Oklo founders' 10b5-1 plan from Jan 12, any NRC
  release after 26-085. Thread 4 still blocked (no halts_history.csv / EIA power files).

## 2026-12-20 ~08:50 UTC, thread 3 (people: quick check)
- Owner questions: none open. price files: LINKED (read VST/NRG/CEG/SPY Dec 8-18). Web: three searches, two pages read.
- Found: Texas PUC adopted Project 58000 (~Thu Dec 17, per TDWorld Dec 18): 12CP replaces 4CP; take-or-pay floor cut to 15 years
  (180 payments at 85% of contracted peak or 12CP demand); cash-paid upgrades + security. Gross vs net billing of co-located loads
  (Comanche Peak-Amazon) not stated. VST/NRG no reaction beyond SPY on Dec 17-18. Updated the Project 58000 fact (verdict, expires
  2027-06-01). Comanche Peak-Amazon approval (Dec 11, ANS Dec 18) already on file. No executive quotes or new hyperscaler deal found.
  No test, 0 variants.
- Next run: thread 1 (insiders: Form 4s Dec 18-23, NNE chairman's 10b5-1 sales from ~Dec 23). Record first: Exelon EL27-11 comments
  Dec 21, PJM auction results Dec 22, Project 58000 adopted text (net-metering loads gross vs net), AP1000 renewal reissue (FR
  2026-24698, data request), Oklo founders' 10b5-1 plan from Jan 12, any NRC release after 26-085. Thread 4 still blocked.

## 2026-12-20 ~16:50 UTC, thread 1 (insiders: quick check)
- Owner questions: none open. price files: LINKED (not read). Web: two searches, one page read (a second fetch, quantisnow.com,
  stalled on an approval; skipped, don't use that site).
- nothing new: the bot's Form 4 feed (updated Dec 19 17:30) still has nothing filed after Dec 15. Searches turned up only old
  items: Goldman's SMR 13G (9.0%, event Dec 31 2025, filed Jan 30 2026, StockTitan), already stale. No fact, no test, 0 variants.
- Next run: thread 2 (government). Record first: Exelon EL27-11 comments Dec 21, PJM auction results Dec 22, NNE chairman's 10b5-1
  sales from ~Dec 23, Project 58000 adopted text (gross vs net co-located loads), AP1000 renewal reissue (FR 2026-24698, data
  request), Oklo founders' 10b5-1 plan from Jan 12, any NRC release after 26-085. Thread 4 still blocked.

## 2026-12-21 ~00:50 UTC, thread 2 (government: one item)
- Owner questions: none open. price files: LINKED (not read). Web: three searches, seven pages read; the adopted PUC order
  (interchange.puc.texas.gov, docket 58000 item 89) stalled on an approval, skipped: don't fetch that site from a run.
- Found (Project 58000, gross vs net billing of co-located loads): before the Dec 17 vote, PUC staff declined BOTH the generators'
  net-billing request and the public power group's gross-metering request (Load Factor News, Dec 12, trade press), so no carve-out
  for plant-site loads in the draft. Whether the adopted text changed that is still unread. Vote date Dec 17 confirmed (NBC 5).
  Fact updated: don't assume Comanche Peak-Amazon is exempt. Context, not a trade. No test, 0 variants.
- No data request filed for the order: datareq.py needs the link to appear on an official page, and we only have it from TDWorld.
- No new NRC/DOE/executive-order item found this week.
- Next run: thread 3 (people). Record first: Exelon EL27-11 comments Dec 21, PJM auction results Dec 22 (after the close), NNE
  chairman's 10b5-1 sales from ~Dec 23, Project 58000 adopted text in the Texas Register "Adopted Rules" (16 TAC 25.192/25.193/
  25.252), AP1000 renewal reissue (FR 2026-24698, data request), Oklo founders' 10b5-1 plan from Jan 12, any NRC release after
  26-085. Thread 4 still blocked (no halts_history.csv / EIA power files).

## 2026-12-21 ~08:55 UTC, thread 3 (people: Sprott-Yellow Cake)
- Owner questions: none open. price files: LINKED (read Dec 10-18 2026 and Apr-Nov 2021). Web: eight searches, about 15 pages read.
- Found (missed by the Dec 19 round-up and our Dec 19-20 runs): Sprott's uranium trust confirmed on Dec 18 it is in advanced talks to
  take over Yellow Cake plc, all in units, about GBP1.46bn, firm offer or walk away by Jan 15 2027. No new pounds bought, and SPUT still
  can't issue at a ~16% discount. CCJ and URNM flat that day. One precedent (Uranium Participation Corp 2021): the announcement pop
  faded within 60 sessions. New event fact: don't buy the miners on it.
- Beaver Valley (Explorer's fact): still unconfirmed, all three companies declined to comment; added that the reports disagree on the
  source document (state regulator filing vs a document Bloomberg saw) and nobody names the agency.
- PJM rule calendar fact updated: backstop procurement refiled Nov 9 (ER27-454, effective dates asked Jan 29 / Feb 28 2027),
  ER27-522 (Jan 16 2027). Exelon EL27-11 comments: due today, none readable yet.
- 0 variants (the 2021 precedent is n=1, descriptive only).
- Data request for the bot (still open from the Dec 19 round-up): SPUT's daily NAV, price and pounds from sprott.com.
- Next run: thread 1 (insiders: Form 4s Dec 18-23, NNE chairman's 10b5-1 sales from ~Dec 23). Record first: VST's Dec 21 reaction and
  any Vistra 8-K on Beaver Valley, EL27-11 comments filed Dec 21, PJM auction results Dec 22 (after the close), Sprott-Yellow Cake
  Jan 15 deadline, Project 58000 adopted text, AP1000 renewal reissue (FR 2026-24698, data request), Oklo founders' 10b5-1 plan from
  Jan 12, any NRC release after 26-085. Thread 4 still blocked (no halts_history.csv / EIA power files).
