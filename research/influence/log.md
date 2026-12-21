# Decision-makers log

One entry per run: time, thread, what was found, verdict, what the next run should do.

## 2026-11-29 ~10:30 UTC, thread 1 (local and state decisions)
First run (map was empty). Went deep on the three states where our power names' data-center deals sit: Texas, Pennsylvania, Ohio.
- Texas PUC Docket 59399 (VST): Comanche Peak-Amazon 1.2 GW co-location ("net metering arrangement"). ERCOT study Oct 13
  recommends approval with conditions; PUC staff agrees and calls the issues "only semantic"; no hearing, briefs closed Nov 17.
  On the Dec 3 2026 open-meeting agenda (item 10); fallback Dec 11; statutory deadline Dec 12. Expected: approval with ERCOT's
  conditions, so little price impact unless delayed or denied. Amazon (Nov 5) confirms direct off-take, site prep under way.
- Texas politics is the big one: Abbott's Aug 3 audit order and Sep 21 TCEQ permit pause; Nov 3 election of Gina Hinojosa
  (promised a data-center moratorium, takes office Jan 19), Democratic House, GOP Senate; SB 296 (2-year ban) and tax-break repeal
  bills already filed. Price check (round68_state_politics_events.py): Aug 4 VST -8.2% vs TLN -1.3%; Nov 4 VST -13.8%, NRG -13.5%
  vs TLN -8.5%, XLU +0.4% (VST earnings were Nov 6, so not confounded). Jul 31-Nov 27: VST -17%, NRG -30% vs TLN +8%.
  3 events only: context, no rule, nothing queued. Calendar: Dec 10 ERCOT audit reports, Dec 17 PUC meeting on them, Jan 12
  session, Jan 19 inauguration/moratorium, Mar 12 filing deadline, May 31 sine die.
- Pennsylvania: Shapiro re-elected and Democrats flipped the Senate (trifecta from Jan 2027). HB 1834 (data centers pay own grid
  costs) passed the House 104-95, dies with the session Nov 30, likely back in 2027. Salem Township (TLN Susquehanna/Amazon)
  expanded its data-center overlay to ~4,500 acres in Oct.
- Ohio: Gov.-elect Amy Acton (Jan 11) wants a conditional data-center moratorium; SB 374 tax-break cutoff in lame duck; all 21 local
  anti-data-center ballot questions passed Nov 3. Matters for OKLO (Pike County/Meta), VST (Perry, Davis-Besse).
- Written: 3 event facts (Dec 3 PUC vote; Texas calendar; PA/OH), 13 map entities, 12 upcoming decisions.
- Verdict: the one dated, near-term, asset-specific decision is the Dec 3 PUC vote (low surprise risk). The tradeable thing is
  the Texas political calendar as event risk for VST/NRG versus TLN, not a rule.
- Not covered yet in thread 1: Piketon/Pike County permits (LEU, OKLO), INL/Idaho (OKLO Aurora), Oak Ridge/Roane County (OKLO
  fuel, LEU centrifuges), TVA board (SMR/ENTRA1), Utah/Wyoming uranium permits (UUUU, UEC), Saskatchewan/CNSC (NXE, DNN),
  Londonderry Twp (CEG Crane). Pick these up when the rotation returns to thread 1.
- Access notes: PUCT Interchange, PUCT open-meeting PDFs, gov.texas.gov, ans.org, govtech, woub reachable by curl from the
  sandbox; legiscan.com, sec.gov (default UA), courtlistener, api.open.fec.gov returned 403; lda.senate.gov 503.
- Next run: thread 2 (regulators and dockets). Check first: did the PUC approve 59399 on Dec 3 (update the fact); what the
  Dec 10 ERCOT reports said. Then FERC/PJM co-location (Talen-Amazon, Susquehanna), NRC commission votes and hearings for
  OKLO/SMR/TerraPower/Palisades, NY PSC ZEC extension (CEG upstate plants), DOE fuel/HALEU program decisions (LEU).

## 2026-11-29 ~21:30 UTC, thread 2 (regulators and dockets)
Dec 3 PUC vote (59399) and Dec 10 ERCOT reports have not happened yet; next run checks them.
- FERC/PJM (the big one): FERC's Jun 18 2026 show-cause orders (EL26-67..72) replaced a national large-load rule (RM26-4).
  PJM answered Nov 16 with ER27-531 "Fast Energization" (one 12-month study cluster for generators + 50 MW+ loads, non-firm
  loads curtail within 5 min, readiness deposits up front, load registry) + TO cost filing ER27-520. Requested: 60-day comment
  period (~Jan 15 2027), FERC order by Mar 16 2027. Data Center Coalition/CEBA already object. FERC 2027 meetings Jan 21,
  Feb 18, Mar 18; Dec 2026 meeting presumably Dec 17 (schedule page did not render).
- Test round81_ferc_colocation_events.py: 9 FERC/PJM/PUCT data-center rule decisions 2024-26, TLN/CEG/VST/NRG vs XLU.
  2-day reactions follow the content: Feb 20 2025 show-cause -10.4%, Talen ISA rejection Nov 1 2024 -4.2% (CEG -10.9%,
  earnings-confounded), PJM filing Nov 16 2026 -3.6%; DOE directive Oct 2025 +7.0%, Dec 2025 order +4.4%, Jun 2026 +3.9%.
  Same signs vs SPY. 20-session drift 7/8 negative (median -7.7%, t ~ -1.2): not significant. Context, nothing queued.
- PA PUC: Consumer Advocate v. PPL (C-2026-3065756, filed Oct 2) asks for a data-center class with mandatory interruptible
  service; Shapiro moved to intervene; final order due ~early Jul 2027 (9-month statute). Matters to TLN because Amazon's
  Susquehanna campus is front-of-meter (a PPL-zone customer) since Apr 2026 (inference). Model large-load tariff Apr 30 2026.
- LEU/DOE: DOE won't fund more HALEU production; Piketon long-term lease extension targeted before Dec 31 2026 (not promised;
  miss = impairment), lease ends Oct 1 2027; TENEX 2026-27 waiver still undecided; $900M HALEU task order pays mostly 2028-31.
- CEG: NY ZEC 2.0 locked through 2049 (Jun 11 2026 plan; pays from Apr 2029) = settled. Crane: fuel-receipt amendment Jul 1,
  final EA/FONSI Sep 25; final restart approvals "expected in 2027". NRC is 3-2 R (Nieh chair; Weaver reconfirmed to 2031;
  Crowell D seat ends Jun 30 2027). Oklo's Aurora-INL has no NRC review (2020 COL denied Jan 2022; DOE path).
- Texas: PUC adopted the SB 6 large-load rule Sep 18 2026 (effective Oct 8; $50k/MW security); other SB 6 rules in 58317.
- Written: 5 desk facts (3 event, 2 context), 7 new map entities (FERC, PJM, NRC, DOE-NE, PA PUC, PA OCA, NY PSC), 11
  upcoming decisions. Verdict: FERC's ruling on ER27-531 (by ~Mar 16 2027) is the dated regulator decision most likely to
  move TLN/CEG/VST; LEU's Dec 31 lease target is the nearest single-stock item. No tradeable rule.
- DATA REQUESTS FOR THE VM (official sites/APIs, blocked or unreadable here): FERC eLibrary docket sheets ER27-531, ER27-520,
  EL26-67 (official comment deadline, protests list, any deficiency letter); FERC 2026 meeting schedule (confirm Dec 17);
  PA PUC docket C-2026-3065756 (ALJ, hearing schedule); NRC ADAMS for Crane exemption/amendment schedule; whether the D.C.
  Circuit Talen ISA appeal is still pending (CourtListener). PJM's own filing PDF returned "page not found" here.
- Next run: thread 3 (political money and lobbying: Senate LDA, OpenFEC). First check: Dec 3 PUC vote on 59399 (update the
  fact), Dec 10 ERCOT audit reports, Dec 15 PJM auction, Dec 17 FERC agenda, and whether DOE/Centrus announced the lease.

## 2026-11-30 ~UTC midday, thread 3 (political money and lobbying)
Dec 3 PUC vote, Dec 10 ERCOT reports, Dec 15 PJM auction, Dec 17 FERC meeting: all still ahead (today is Nov 30). No DOE/Centrus
lease news found.
- The dated item THIS WEEK: the House takes up the Senate-passed BAAJA permitting bill (Senate 62-33 Nov 19; vehicle H.R. 2347).
  Rules Committee Nov 30 4 pm and floor Dec 1-3 (secondary sources: DebateUS, Heatmap/Politico Pro). Johnson tries suspension
  (two-thirds, needs ~71 Dems), fallback a rule; New Dems lean yes, Progressive Caucus and Huffman no, Jeffries uncommitted;
  TD Cowen odds 75%. Failure -> Capito/Whitehouse want it on the Dec 11 funding bill; after Jan 3 it starts over.
- The structural change: Democrats take both chambers Jan 3 2027. Likely chairs: Pallone (House E&C; called for a national AI
  data-center moratorium Jun 2026, softened to "guardrails"), Huffman (Natural Resources), DeLauro (Approps); Senate Whitehouse
  (EPW/NRC; "hostile takeover" of NRC by DOE, pulled support for Wright's renomination 2025), Heinrich (ENR; data-center demand
  agenda, GAO probe of federal mining finance), Murray (Approps), Wyden (Finance), Reed (Armed Services). Ratepayer Protection Act
  (data centers pay grid costs) passed the House 417-3 Sep 16; expect a tougher 2027 version.
- Money: Constellation lobbies ~$2.4M/quarter (Q3 2026: fuel/enrichment bills, NRC hearings, ARC Act, data-center ratepayer
  bills, RTO design, tariffs). Cameco tripled to $180k in Q3 2026 and added Section 232 tariffs + DOE uranium stockpile = the
  uranium import-remedy fight is live. Centrus vs Urenco both lobby HALEU money and Russian-ban waivers. Uranium Producers of
  America pushes the miners' side. Small: Oklo $50k, LTBR $52.5k (ADVANCE Act amendment), Vistra $50k (fights are in Austin).
  CEG's employee PAC: $910k given Jan 2025-Oct 2026, ~77% Republican (Guthrie, Jason Smith, LaHood...): the industry's access
  was built around the majority that leaves Jan 3.
- Test research/round91_congress_votes.py: 14 congressional floor votes/bill texts 2018-26 + 4 chamber-flip elections, basket vs
  SPY, one obs per event, entry at first close after the news, 0.2% cost. Raw 20-session drift looks good (fuel +9.9%, power +6.6%,
  t 2.2/2.9) but it is overlapping 2025 OBBBA windows; one event per bill: fuel +2.7% vs +3.3% 2019-26 baseline, power +3.1% vs
  +1.8% (final vote per bill power +7.7%, n 6, t 2.1). Only one 2008-18 event, so no cross-era check. Senate BAAJA pass itself:
  fuel -4.7%, power -2.4%. Chamber flips: day-after fuel -1.0%, power -2.1%, no follow-through. Verdict: context, nothing queued.
- Written: 3 desk facts (BAAJA House vote = event to 2027-01-05; new Congress chairs = event to 2027-03-31; lobbying/PAC = context),
  10 map entities, 4 upcoming decisions (Dec 1 BAAJA, Jan 3 new Congress, Jan 20 Q4 LDA reports, Jan 31 FEC year-end).
- DATA REQUESTS FOR THE VM (direct API calls were refused here): (1) Senate LDA API lda.senate.gov/api/v1/filings/ for clients
  Constellation, Vistra, Talen, NRG, Cameco, Centrus, Oklo, NuScale, BWXT, Energy Fuels, Uranium Energy, NEI, Data Center
  Coalition, 2019-2026: quarterly amounts + issue codes + bill numbers, into research/influence/lda_filings.csv; (2) OpenFEC
  schedule_b for CEPAC C00793711, NEI PAC C00239848 and the Vistra/NRG/BWXT/Talen corporate PACs (find ids via /committees/?q=),
  2025-26 recipients, to see post-election shifts toward Pallone/Whitehouse/Heinrich/Murray; (3) congress.gov API: actions on
  H.R. 2347 (BAAJA) Dec 1-11 and the status of PN786 (LaCerte FERC full term) - returned to the President on Jan 3 if unconfirmed?
- Next run: thread 4 (ownership and boards: 13D/13G changes, activists, interlocking boards, proxy comp targets). First check:
  did the House pass BAAJA (update the BAAJA fact; if it failed, is it on the Dec 11 CR?), Dec 3 PUC vote on 59399, Dec 10 ERCOT
  reports, and whether Cameco's Q4 LDA filing (due Jan 20) keeps Section 232 on its list.

## 2026-11-30 ~evening UTC, thread 4 (ownership and boards)
First checks: BAAJA still not voted (Rules Committee Nov 30 4 pm, floor as early as Dec 1 under a RULE, not suspension; GOP 218 of
433) -> appended to the BAAJA fact. Dec 3 PUC, Dec 10 ERCOT, Dec 15 PJM, Dec 17 FERC still ahead. No Centrus lease news.
- Built on Creator's 13G/13F facts (not redone). Went to proxies, lock-ups and big-holder sell-downs instead.
- Big holders: Fluor is fully OUT of SMR (111M shares sold Sep 2025 - Apr 23 2026, ~$2.43B; zero at Sep 30 per its 10-Q) = the
  SMR overhang is gone. CEG: Calpine sellers (ECP + co-investors) got 50M CEG shares Jan 7 2026; half unlocked Jun 30 2026, the rest
  unlocks Jun 30 2027; ECP sold 11M in the Jun 1 2026 secondary (CEG bought 2M, ~$558M). Remaining ECP holding not verified.
- Test research/round98_holder_selldowns.py (3 sell-down announcements + 1 unlock, 2025-26 only, vs SPY and peers, entry after the
  news, 0.2% cost): mean -2.6% vs peers across the news, -5.3% at 20 sessions; CEG -7.1% vs peers in the 5 sessions before the Jun 30
  unlock, +18.1% in the 20 after. n tiny, one era -> context, nothing queued.
- Pay targets: TLN PSUs on absolute adjusted equity value/share (2026 hurdles ~$453/486/521), VST PSUs on FCFbG/share + rel. TSR;
  neither pays for data-center deals as such (supports buybacks). SMR 2025 bonus wanted 12 module orders and $247.5M revenue, got 0
  and $51M. OKLO and SMR equity is time-vested only. LEU LTIP = cumulative net income.
- Boards: OKLO (Mark Peters ex-INL, Poneman ex-Centrus CEO/Deputy Energy Sec.), SMR (Dale Klein ex-NRC chair, Southern Co board),
  LEU (Kirkland Donald = HII chairman; BWXT holds LEU Class B), VST (QIA 5.5%; ex-NEI CNO director), TLN (Rubric 7.8% + MFN 6.6%).
  LEU's 4.99% Section 382 rights plan runs to Jun 30 2029 = activists blocked. No activist 13D in any of our names in 2026.
- Written: 3 desk facts (big-holder sell-downs = event to 2027-07-31; boards/pay = context to 2027-06-30; 2027 proxy calendar =
  event to 2027-07-01), BAAJA fact updated, 7 map entities, 4 upcoming decisions (Jan 1 TLN CEO, ~Mar 31 proxies, Jun 30 2027 CEG
  unlock, Jun 30 2029 LEU rights plan).
- Verdict: nothing tradeable now. The one dated ownership event with size is CEG's Jun 30 2027 unlock; SMR lost its biggest overhang.
- Access notes: curl from the sandbox was blocked this run; the web-fetch subagent worked for sec.gov, company IR pages, boardroomalpha.
  Long proxies were only partly read verbatim (fetch tool summarises the rest): items marked * in the board fact need checking.
- DATA REQUESTS FOR THE VM: (1) every underwritten secondary / registered block sale by SELLING STOCKHOLDERS (no company proceeds)
  in the 85-stock universe 2008-2026 from EDGAR 424B2/424B4/424B7 filings (date, holder, shares, price) -> research/holder_selldowns.csv,
  so round98 can be run properly in both eras; (2) the 13G/A filings by ECP ControlCo / Calpine co-investors in CEG since Jan 2026
  (current holding before the Jun 30 2027 unlock); (3) 8-K Item 5.07 vote results for SMR's Dec 16 2025 special meeting (authorized
  shares to 662M?) and the 2026 annual meetings of SMR, OKLO, LEU, TLN, VST; (4) EDGAR full-text search for new SC 13D filings in our
  tickers weekly.
- Next run: thread 5 (contracts, grants, courts, jobs, patents). First check: House BAAJA outcome (Dec 1-3), Dec 3 PUC vote on 59399,
  Dec 10 ERCOT reports, Dec 15 PJM auction, Dec 17 FERC meeting, Centrus lease news.

## 2026-12-01 ~13:30 UTC, thread 5 (contracts, grants, courts, jobs, patents)
First checks: House BAAJA rule + Senate amendment on the Dec 1 floor schedule (11 am), no result found yet -> next run records it.
Dec 3 PUC, Dec 10 ERCOT, Dec 15 PJM, Dec 17 FERC still ahead. No Centrus lease news.
- Contracts: Army Janus (DIU OTA, up to $2.2B to FY2031) picked BWXT's 20 MWe BANR for Fort Campbell Aug 26 2026 (after close);
  others Radiant (up to $750M), GA-EMS, Antares, Westinghouse (eVinci, Fort Drum; 49% Cameco). OKLO/NNE/SMR not picked. Navy NNPP
  packages to BWXT: $2.1B Feb 19 2025, $2.6B Jul 17 2025, $1.45B May 7 2026, $189M fuel Oct 1 2026. Oklo Eielson: still only the
  Aug 31 2023 Notice of Intent to Award, no signed PPA found. Centrus: DOE deconversion IDIQ (Oct 2024, $800M max, 6 awardees), bid on
  two Jun 2026 task orders (max $80M each), no award date.
- Courts: NuScale has two D. Oregon class actions (Truedson 26-cv-00328, class May-Nov 2025, names Fluor; Chang 3:26-cv-02483 filed
  Nov 11 2026, class Feb 27-Sep 10 2026, lead-plaintiff deadline Jan 11 2027). Oklo: law-firm "investigations" only. Talen v. FERC
  (5th Cir. 25-60019) fully briefed Aug 2025, FERC says moot, no ruling found. 9th Cir. upheld Grand Canyon monument Apr 1 2026;
  Bears Ears/Grand Staircase cut ~90% Jul 13 2026; Baaj Nwaavjo on press lists of next cuts (UUUU Pinyon Plain area), no date.
- Divestitures: CEG's $5.0B sale of 5 PJM gas plants to LS Power (DOJ consent decree from Calpine) expected to close by Dec 31 2026;
  Brazos Valley ($860M) closed Oct 2026 (~$250M Q4 gain). CEG's $1B Crane DOE guarantee undrawn; $5B uprate loan still conditional.
- Jobs: jobs.py already snapshots 6 boards (Oklo 54 open roles flat Nov 23-30; Kairos 85, Valar 122, Antares 84, Radiant 44, CEG 7).
  Only a week of history, nothing to read yet. NuScale posts on Jobvite (jobs.jobvite.com/nuscale-power), not covered.
- Patents: skipped (no decision-maker angle; grants lag filings by years).
- Test research/round107_contract_awards.py: 12 BWXT government-award releases 2018-26, entry at day-0 close, 0.2% cost.
  Day 0 +0.9% vs SPY; +20 sessions +1.6% vs SPY (t 0.5) but -1.7% vs HII/GD; 2016-20 (n 4) +3.6%/+1.8%, 2021-26 (n 8)
  +0.5%/-3.4%; any-day baseline +0.2-0.4%. REJECTED (contract headlines are expected backlog). 6 variants -> trials_inbox.
- Written: 2 desk facts (contracts/courts/divestitures = event to 2027-03-31; BWXT contract headlines = rejected), 7 map entities,
  3 upcoming decisions (Dec 31 CEG-LS Power close, Jan 11 2027 SMR lead-plaintiff deadline, Sep 2028 Janus first unit).
- DATA REQUESTS FOR THE VM: (1) USAspending API spending_by_award for recipients BWX Technologies / BWXT Nuclear Operations Group /
  Nuclear Fuel Services, American Centrifuge Operating, Oklo, NuScale, Lightbridge, NANO Nuclear, 2016-2026 (award id, action date,
  amount, agency) -> research/influence/usaspending_awards.csv, so round107 can use obligation dates (and find the Feb 2017 $795M day);
  (2) CourtListener (keyed.py already has the token path): add "LS Power" + "Constellation" and "Truedson"/"NuScale" and docket
  25-60019 (5th Cir.) to COURT_NAMES or a watch list; post when a lead plaintiff is appointed or Talen v. FERC is decided;
  (3) jobs.py: add NuScale (Jobvite page count, if its terms allow), The Nuclear Company (greenhouse "thenuclearcompany"), and check
  whether Centrus, NANO Nuclear, X-energy, TerraPower publish greenhouse/ashby/lever boards; keep counts by keyword (licensing,
  construction, fuel) so a hiring surge or cut shows up after ~3 months of history.
- Next run: thread 1 (local and state decisions). First check: House BAAJA result, Dec 3 PUC vote on Docket 59399 (Comanche Peak-
  Amazon), Dec 7 Hazle Township vote, CEG-LS Power closing news, any lead-plaintiff motion news in the NuScale cases.

## 2026-12-01 ~22:15 UTC, thread 1 (local and state decisions: Tennessee/TVA, Piketon, mine permits)
First checks: House BAAJA RULE adopted 213-210 on Dec 1 (one Democrat yes); vote on agreeing to the Senate text expected the same
evening, no final tally found by ~22:00 UTC (BAAJA fact updated). Dec 3 PUC, Dec 7 Hazle Twp, CEG-LS Power, NuScale lead plaintiff:
nothing new yet.
- TVA (new): board drops to 4 of 9 on Jan 3 2027 when holdovers Graham and Klein must leave = no quorum (5). Without a quorum TVA
  cannot start new programs, so no Clinch River BWRX-300 build decision (NRC construction permit Sep 28 2026; TVA 10-K "has not yet
  decided") and no ENTRA1/NuScale PPA (still none; TVA's Nov 13 investor call never mentioned ENTRA1 or NuScale). Nominations PN786
  (Graham) and PN730 (Beaman) have had no EPW hearing; Democrats chair EPW from Jan 3, so restoration is spring 2027 at best.
- Japan money: JBIC and NEXI listed 10 GE BWRX-300 projects (Clinch River 1-5, Bellefonte 5-9, up to $40B) on Oct 23 2026; their
  rule allows a decision from ~Dec 7. Helps GEV, not SMR.
- Piketon (new): SB Energy/OpenAI's 10 GW PORTS-Pike campus on and beside DOE's Portsmouth land, powered by 9.2-10 GW of NEW GAS
  (no nuclear). Pike County commissioners approved a non-binding term sheet Nov 18 (~$3-4B payments, up to $1.5B PILOT); final vote
  undated. OPSB local hearing on the first gas plant Dec 10; Army Corps FAST-41 permit target Jan 29 2027. Matters as context for LEU
  (DOE busy leasing Portsmouth land while Centrus waits for its own lease, target Dec 31) and OKLO (neighbour; AI buyer chose gas).
- Mine permits: CNSC licences for Rook I (Mar 2026) and Wheeler River (Feb 2026) are done; UEC Christensen Ranch (WDEQ, Mar 2026) and
  Burke Hollow (TCEQ, production Apr 2026) done; UUUU Whirlwind/Energy Queen/Bullfrog permitting has no dated decision. Oklo's Oak Ridge
  land transfer approved 5-1 (Apr 2026) but deeds wait on clawback terms. No dated state/provincial decision for the miners before mid-2027.
- No price test: each item has n of 1-3 with uncertain dates (TVA-ENTRA1 day, Japan package day, NRC permit day); nothing queued,
  0 variants, nothing added to trials_inbox.
- Written: 3 desk facts (TVA quorum/JBIC = event to 2027-04-30; Piketon campus = event to 2027-03-31; mine/fuel-site permits = context
  to 2027-06-30), BAAJA fact updated, 9 map entities, 5 upcoming decisions (Dec 7 JBIC/NEXI, Dec 10 OPSB, Jan 3 TVA quorum, Jan 29
  Corps permit, Feb 2027 TVA board).
- Access notes: thehill.com, cnbc.com, tva.com and rocketcitynow.com fetches failed (client_error); the web-fetch subagent worked for
  local news, voltgridnews, utilitydive, TVA's q4cdn transcript, foejapan, canada.ca.
- DATA REQUESTS FOR THE VM: (1) congress.gov API: status of nominations PN786 and PN730 (TVA) weekly until Jan 3, and any new TVA
  nominations after Jan 3; (2) clerk.house.gov roll call for the Dec 1 vote on the Senate amendment to H.R. 2347 and the signing date
  (congress.gov actions); (3) pages.py: watch JBIC's and NEXI's English "projects under consideration"/press-release pages for the US
  SMR decision, and OPSB's case search for "Portsmouth Gas DevCo" (case number, evidentiary hearing date); (4) Pike County
  commissioners' agenda page for the final SB Energy agreement vote.
- Next run: thread 2 (regulators and dockets). First check: BAAJA final roll call and signing; Dec 3 Texas PUC vote on 59399; JBIC/NEXI
  decision; Dec 10 ERCOT reports and OPSB hearing; DOE-Centrus lease news; Dec 11 funding deadline; Dec 15 PJM auction; Dec 17 FERC.

## 2026-12-02 ~12:30 UTC, thread 2 (regulators and dockets: PJM capacity-market complaint, state commissions outside TX/PA/NY/OH)
First checks: BAAJA signing not announced yet (Congress done Dec 1, 249-176); Dec 3 Texas PUC vote on 59399 not yet held; JBIC/NEXI
Clinch River decision not found; no DOE-Centrus lease news. Nothing changed there.
- FERC (new, the dated one): Exelon v. PJM, EL27-11 (filed Nov 3 2026, fast-track): replace PJM's 3-year-forward capacity auction
  with a prompt auction from 2030/31, so the May 2027 auction (first after the price collar ends) would not run. PJM opposes fast
  track (Nov 4); FERC notice Nov 13: comments/answers due Dec 21 2026. Exelon wants an order by Jan 31 2027; PJM says Feb 28 (it posts
  2030/31 parameters by Mar 1). FERC meetings Jan 21, Feb 18. Generators' positions arrive Dec 21. Matters to CEG/VST/TLN/NRG.
- New Jersey: Power NJ Act (signed Jul 13 2026) = at least 1,100 MW of new advanced nuclear via capacity certificates. BPU (Pres.
  Hertz-Shargel): EOI guidance comments close Dec 4, final guidance Jan 2027, EOIs Mar 2027, provisional qualification Jun 2027.
  CY24 ZEC refunds done (May 2026, CEG ~$84M).
- Maryland: PSC (Chair Barve) must adopt nuclear procurement rules by Jul 1 2027; PC 74 gave CEG two gas plants (150 + 564 MW, Dec 30
  2025; CPCN filings by Jul 1 2027); 2026 RELIEF Act cut the large-load tariff threshold to 25 MW. Calvert Cliffs-Amazon 690 MW PPA
  incl. 190 MW uprate (2030-32) is grid-delivered, so no co-location ruling; NRC uprate amendment not yet filed.
- Illinois: ICC (Chair Scott) raised ComEd large-load deposits Mar 19 2026; ComEd's 30 data-center hookups cost $3.1B vs $721M deposits
  (P2026-0364); POWER Act (SB4016/HB5513) had no floor vote by Dec 1 in the veto session's final week, likely 2027.
- DOE federal-land campuses: Paducah (Brookfield/NextEra, gas) and Savannah River (Amentum, gas bridging to nuclear); none of ours.
- Test research/round124_state_nuclear_support.py: 11 state nuclear-support decisions 2016-26 (ZEC laws, NY/NJ votes, court wins),
  owners EXC/PEG/CEG, official daily. 2-day +0.70% vs XLU (t 1.95, 8/11), then 20-session drift -1.12% (t -1.5); vs SPY drift +1.2%
  but below CEG's any-day drift (+2.9%). 2016-20 (n 7) and 2021-26 (n 4) same shape. REJECTED; 4 variants to trials_inbox.
- Written: 3 desk facts (EL27-11 = event to 2027-06-30; NJ/MD/IL state calendar = event to 2027-07-31; round124 = rejected), Piketon
  fact updated (DOE sites chose gas), 5 map entities, 9 upcoming decisions.
- Access notes: ferc.gov news pages, pv-magazine (redirect loop), justia dockets and the MD PSC staff-report PDF (302) failed; Utility
  Dive, PJM filing PDFs, federalregister public-inspection, nj.gov, psc.maryland.gov, mgaleg, capitolnewsillinois worked.
- DATA REQUESTS FOR THE VM: (1) FERC eLibrary docket EL27-11: list of intervenors and their positions after Dec 21 (CEG, VST, TLN,
  NRG, IMM, states), and any order; (2) 3rd Cir. No. 26-1901 Exelon Corp v. FERC (CourtListener): which order is challenged, argument
  date; (3) Maryland PSC PC 71 docket: were proposed nuclear procurement regulations filed by Sep 1 2026, and RM docket number;
  (4) ICC e-docket P2026-0364 and the data-center inquiry docket: schedule and proposed-order date; (5) ILGA bill status for SB4016/
  HB5513 weekly from Jan 2027.
- Next run: thread 3 (political money and lobbying). First check: Dec 3 Texas PUC 59399 result (VST), BAAJA signing date, Illinois
  veto-session outcome, Dec 4 NJ comments closed, Dec 7 JBIC/NEXI, LEU Dec 7 investor day, Dec 11 funding deadline, Dec 15 PJM auction.

## 2026-12-02 ~19:30 UTC, thread 3 (political money and lobbying: the uranium import fight, the Graham Act, oversight gavels)
First checks: BAAJA signing set for Thu Dec 3 at the Interior Department (White House via political.org/GSM Dec 2); Illinois POWER Act
had no veto-session vote (failed May 31, back in 2027); Dec 3 Texas PUC vote, JBIC/NEXI, DOE-Centrus lease: nothing new yet.
- Uranium trade fight (who decides, who pays to push): a remedy under Proclamation 11001 sits with Lutnick (Commerce) and Greer
  (USTR), no deadline after the Jul 13 2026 update, no Federal Register action. FOR protection: Energy Fuels (BIS-2025-0025 comment
  May 16 2025: variable tariff on all foreign U3O8 waived for buyers with >=5% US supply, 7-10 yrs, 20M lb / $2B reserve; hired
  Brownstein Jun 2026), UPA/Invariant (Q1 2026: reserve funding, FY27 NDAA defense purchases of US-origin unobligated uranium), UEC
  (reserve offer May 21 2026). EXPOSED: Cameco (Q3 lobbying tripled; MD&A says uranium no longer excluded from potential tariffs on
  Canadian energy products). 54 House Democrats incl. Huffman (Aug 17 2026) attacked price floors in minerals deals, and they hold
  the gavels from Jan 3, so 'no remedy' is the base case.
- Graham Sanctioning Russia and Iran Act (signed Sep 18 2026, H.R. 5334; Senate 86-11, House 262-159): orders enforcement of the
  Russian LEU ban incl. swaps, KEEPS the statutory waivers to Jan 1 2028, Rosatom leadership sanctions from Jan 1 2028. New to the
  desk. LEU's TENEX cliff stays Dec 31 2027.
- Oversight from Jan 3 2027: Garcia (Oversight), Lofgren (Science; referred Wright to DOJ Aug 4 2026), Heinrich/Huffman (equity-stake
  document demand Feb 2 2026), Blumenthal/Schiff/Warren (14 minerals deals, $8.9B, Jul 30 2026), Markey (Wright-Oklo, Sep 2025).
  Exposed: CCJ (Cameco itself lists 'Congressional investigations' of the Westinghouse partnership), OKLO, UUUU (federal loan), LEU.
- Energy-Water appropriators: Fleischmann (chair, Oak Ridge) / Kaptur (ranking, Toledo, in line for 2027); Senate FY27 bill Nuclear
  Energy $1.8B + $1B IIJA repurposed to SMRs/advanced reactors/enrichment. The Dec 11 CR length decides whether any of it happens.
- Test research/round133_uranium_trade_decisions.py (official daily 2016-26): 8 US trade-protection decisions, spread UEC/UUUU/URG
  minus CCJ/DNN/NXE. Signed 2-day reaction +3.4% (6/8) = all the 2019 refusal (-29.9%); Jan 14 2026 'no tariff' proclamation moved the
  spread +4.3% (read as still alive). Signed 20-session drift after day 1 +1.6% (t 0.5; 2016-20 +2.9%, 2021-26 -0.6%), vs URA similar.
  6 Russian-ban steps: LEU vs SPY reaction +1.2%, drift -6.1% (1/6 up). REJECTED; 8 variants to trials_inbox. Nothing queued.
- Written: 3 desk facts (uranium trade fight = event to 2027-06-30; round133 = rejected; Democratic oversight = event to 2027-06-30);
  BAAJA, lobbying and state facts updated; 7 new map entities, UPA and Cameco entries updated; 4 upcoming decisions (Dec 3 signing,
  Jan 2027 committee organizing, ~Mar 3 FERC 90-day clock, Dec 31 2027 Russian waivers end).
- Access notes: regulations.gov BIS-2025-0025-0093 (UPA comment) and silmarilmedia.com failed; one lda.senate.gov print page hit
  ROBOTS_UNREACHABLE; mining-journal is paywalled; notus.org redirects off-host. Law-firm memos, senate.gov/house.gov letters, Cameco's
  SEC 6-K, lda.gov print pages and regulations.gov 0144 worked.
- DATA REQUESTS FOR THE VM: (1) LDA API: Q4 2026 LD-2s (due Jan 20) for Energy Fuels (Brownstein), UPA (Invariant), UEC, Cameco,
  Centrus, Oklo: issue text and bill numbers, flag any new 'Section 232' or 'price floor' wording; (2) congress.gov API: FY27 NDAA
  conference text, search 'unobligated uranium' / 'uranium reserve'; CR text after Dec 11 for Energy-Water anomalies; (3) Federal
  Register API weekly: presidential documents or Commerce/USTR notices with 'uranium' + 'Section 232' or 'minimum import price';
  (4) regulations.gov API: list BIS-2025-0025 commenters with 'uranium' in the title (Cameco, utilities, NEI positions).
- Next run: thread 4 (ownership and boards). First check: BAAJA signed Dec 3 (record the time), Dec 3 Texas PUC 59399 vote (VST),
  Dec 7 JBIC/NEXI and LEU investor day, Dec 11 CR length and Energy-Water anomalies, Dec 15 PJM auction, Dec 21 EL27-11 filings.

## 2026-12-03 ~10:30 UTC, thread 4 (ownership and boards: insider selling plans and board buybacks)
First checks: Dec 3 items (BAAJA signing at Interior, Texas PUC 59399 open meeting) had not happened yet at run time (~5 am ET);
Dec 7 JBIC/NEXI + LEU investor day, Dec 11 CR, Dec 15 PJM auction, Dec 21 EL27-11 filings still ahead.
- price files: not linked, this task's GitHub access covers only OnlyFaudel/swing-desk (clone of swing-desk-data asks for
  credentials; no add-repo tool in this session). No price test run, 0 variants.
- New angle (not covered before): Item 408 'insider trading arrangement' disclosures in the Q3 2026 10-Qs / NNE FY26 10-K, read on
  sec.gov for OKLO, SMR, NNE, LTBR, ASPI, LEU, BWXT, UUUU, UEC, CEG, VST, TLN. These tell us WHEN pre-set insider selling starts.
  OKLO: founders Jacob + Caroline DeWitte (trusts) up to 2.5M shares (~1.3%), sales Jan 12 - Dec 31 2027 (adopted Sep 29); CFO
  Bealmear option exercise/sell-to-cover 233,714 from Feb 1 2027. NNE: chairman Jay Jiang Yu (14.9% via I Financial Ventures)
  ended his June plan after selling ~474k Sep 1-2, new plan Sep 24 for up to 883,226 (to Jun 30 2027; first sale ~Dec 23); CEO
  Walker 150k (~Dec 24); director Law 81k (live). LTBR COO + 1 director from ~Dec 28. VST: GC Moore 57.5k (live since Nov 20),
  Dore 50k from Jan 4. TLN: Berryman sold his whole plan on day one (Nov 17), CAO Wright 45k live from Nov 30. SMR = sell-to-cover
  only; ASPI CFO terminated hers. None at CEG, LEU, BWXT, UUUU, UEC. CCJ/NXE/DNN are foreign filers (no Item 408).
- Board buybacks: TLN $1.5B ASR (signed Sep 29, ~3.8M shares delivered Oct 1, settles no later than Q1 2027; ~10% of shares),
  funded by selling ~$1.5B of already-cleared 2027/28 + 2028/29 PJM capacity revenues (net ~$1.3B; the Dec 15 2029/30 auction is
  untouched); $1.5B authority left to 2028. VST +$1.5B (~$2.5B left to 2028). CEG bought 3.79M shares in Q3 at $271.62, ~$2.0B left.
- Verdict: nothing tradeable. Planned insider sales are small vs volume and the Creator's tests found planned sales carry no edge;
  the use is calendar awareness (founder-sale headlines in OKLO from Jan 12, NNE from ~Dec 23) and knowing TLN's ASR dealer bid
  ends by Mar 31 2027. Not testable under house rules (Item 408 data starts mid-2023, no 2016-20 half).
- Written: 2 desk facts (10b5-1 plan calendar = event to 2027-06-30; buybacks/ASR = event to 2027-03-31); map: Oklo, Talen, Vistra
  board entries updated, 1 new entity (NNE's Yu / I Financial Ventures), 4 upcoming decisions (Dec 23, Jan 4, Jan 12, Mar 31).
- Access notes: WebSearch with site:sec.gov returns the 10-Q URLs directly; the web-fetch subagent read all 13 filings (Vistra's
  Item 2/5 only as a tool summary; NNE 10-K partly summarised).
- DATA REQUESTS FOR THE VM: (1) parse inline-XBRL ecd:TrdArr* tags (TrdArrIndName, TrdArrIndTitle, TrdArrAdoptionDate,
  TrdArrTerminationDate, TrdArrSecuritiesAggAvailAmt, TrdArrDuration, Rule10b5-1ArrAdoptedFlag) from every 10-Q/10-K of the 85-stock
  universe since mid-2023 -> research/trading_plans.csv; then test returns from the earliest-sale date (adoption + 90 days) for plans
  >= 0.5% of shares, 2023-26 only, flagged as one-era; (2) weekly Form 4 watch for NNE (Yu, Walker) from Dec 21 and OKLO (DeWitte
  trusts) from Jan 12, tagging plan sales so the news reader doesn't score them as fresh negatives; (3) Talen 8-K/Q4 release for
  the ASR final settlement date and total shares; (4) 10-K Item 9B (Feb-Mar 2027) for plans adopted Oct-Dec 2026.
- Next run: thread 5 (contracts, grants, courts, jobs, patents). First check: BAAJA signed Dec 3 (time), Texas PUC 59399 vote
  (VST), Dec 4 S&P quarterly index changes, Dec 7 JBIC/NEXI + LEU investor day, Dec 11 CR, Dec 15 PJM auction.

## 2026-12-03 16:51 ET, thread 5 (contracts, grants, courts, jobs, patents): nothing new
- Quick check (3 searches): no new contract award, court filing or lead-plaintiff order since the Dec 1 thread-5 entry; the
  NuScale ENTRA1 class actions (Truedson Feb 2026, Chang Nov 11 2026, lead-plaintiff deadline Jan 11 2027) are already on file.
  No published result yet for the Dec 3 Texas PUC 59399 vote or a Dec 3 BAAJA signing. Price files linked; no test, 0 variants.
- Next run: thread 1 (local and state decisions). First check: Texas PUC 59399 outcome (VST), BAAJA signing, Dec 7 Hazle Township
  vote + JBIC/NEXI + LEU investor day, Dec 11 CR, Dec 15 PJM auction, CEG-LS Power close by Dec 31.

## 2026-12-04 04:51 ET, thread 1 (local and state decisions): Texas PUC transmission-cost rule (new); Dec 3 outcomes not public yet
- First checks (6 searches, 3 pages): no published result yet for the Dec 3 Texas PUC vote on 59399 (VST), no report of a Dec 3
  BAAJA signing, nothing new on Hazle Township before its Dec 7 vote. Price files linked; no test, 0 variants.
- New (not on file before): Texas PUC Project 58000, the last big SB 6 rule, was on the same Dec 3 agenda. It replaces 4CP
  (four summer peaks) with 12 monthly 30-minute peaks for sharing ERCOT transmission costs and adds a minimum billing demand for
  loads of 75 MW and up, billed whether or not the load has energized, for 240 payments (20 years). Proposed Jul 9 2026 (Texas
  Register Jul 24); SB 6 deadline Dec 31; staff change has utilities refile by Jun 1 2027. "Generators with data centers on site"
  asked to soften the 20-year floor (not named). Outcome of the vote, final text and treatment of co-located (net-metered) loads:
  unknown. Sources are two Texas Dispatch previews (Dec 2, Dec 3), the Texas Register notice and ERCOT's copy of the proposal.
- Verdict: nothing tradeable. It matters for what co-location at Comanche Peak is worth to Amazon (VST) and for how firm Texas
  data-center load is (VST, NRG), but only once the adopted text is known. One vote day, no price test.
- Written: 1 desk fact (Project 58000 = event to 2026-12-31); 59399 fact got a status line; map: PUCT entry updated, 2 upcoming
  decisions (Dec 31 SB 6 deadline, Jun 1 2027 tariff refiling).
- Access notes: thetexasdispatch.com and texasenergyandpower.com read fine through the web-fetch subagent.
- DATA REQUESTS FOR THE VM: (1) PUCT Interchange, control numbers 59399 and 58000: list filings dated Dec 3-4 (signed order,
  adopted rule, memo with commissioner changes) and save the order text; (2) the Dec 3 open-meeting video/minutes page for the
  votes on items 59399, 59943 and 58000; (3) in the adopted 58000 text, search 'net metering arrangement', 'co-located',
  'minimum billing demand' and '240' to see how Comanche Peak-Amazon load is billed.
- Next run: thread 2 (regulators and dockets). First check: Dec 3 PUC results (59399 and Project 58000), BAAJA signing, Dec 7
  Hazle Twp + JBIC/NEXI + LEU investor day, Dec 8 FERC on the advocates' complaint, Dec 10 ERCOT audit reports and OPSB hearing,
  Dec 11 CR, Dec 15 PJM auction.

## 2026-12-04 16:52 ET, thread 2 (regulators and dockets): nothing new
- Quick check (7 searches, 5 pages): no new decision, docket or filing since the Dec 2 thread-2 entry. FERC had not ruled on the
  consumer advocates' complaint to postpone PJM's Dec 9-15 capacity auction (EL27-21) as of Fri Dec 4 2:47 pm ET (WTAP); the only
  new paper is the advocates' Dec 3 reply to PJM's Nov 30 answer, so a stop now needs a notational order on Dec 7 or 8. NRC's 2026
  release list shows nothing after GLE's Nov 30 license (26-085, already on file). Dec 3 Texas PUC results (59399, Project 58000)
  still not published anywhere I could read (RTO Insider's tag page served a February copy). NRDC's "FERC rejects PJM's plan"
  release is the Oct 13 IRAS rejection, already on file. Price files linked; no test, 0 variants.
- Written: status line on desk fact 169 (PJM auction delay) and on the Dec 8 map decision. Nothing else changed.
- Access notes: nrc.gov news list and wtap.com read fine; energynews.pro returned a bot check.
- DATA REQUESTS FOR THE VM (unchanged, still open): FERC eLibrary EL27-21 for any order Dec 7-8; PUCT Interchange 59399 and 58000
  for filings dated Dec 3-4.
- Next run: thread 3 (political money and lobbying). First check: FERC on EL27-21 (by Dec 8), Dec 3 Texas PUC results, Dec 7
  Hazle Twp + JBIC/NEXI + LEU investor day, Dec 10 ERCOT audit reports and OPSB hearing, Dec 11 CR, Dec 15 PJM auction close.

## 2026-12-05 04:52 ET, thread 3 (political money and lobbying): BAAJA signed Dec 3 (recorded); nothing else new
- Quick check (5 searches, 1 page): President Trump signed BAAJA (H.R. 2347) on Thu Dec 3 2026. White House fact sheet dated
  Dec 3, posted 3:17 pm ET; it gives no signing time, place or public-law number and names no nuclear provision. CNBC and The
  Hill carried it the same day (both refused the fetch). No new uranium Section 232 action, no CR text or vote before Dec 11, no
  FERC order on the advocates' complaint (EL27-21) found. Price files linked; no test, 0 variants.
- Prices (official daily): Dec 3 fuel/reactor basket +1.0%, power +1.3%, SPY 0.0%. Fri Dec 4 fuel/reactor -6.8% (NNE -14.0%,
  OKLO -13.0%, SMR -9.0%, LEU -8.2%), power -4.6% (CEG -5.9%), SPY -1.5%. I did not find out why Dec 4 fell; not attributed to
  the law.
- Verdict: a calendar item, not a trade (round 91). The signing fixes two FERC dates: large-load transmission pricing revised by
  Mar 3 2027, final rule by Dec 3 2027 (provisions as on file from the House-vote fact; enrolled text not re-read this run).
- Written: 1 new desk fact (BAAJA is law = event to 2027-12-03); status line on the House-vote fact (index 92); map: Mar 3 2027
  decision confirmed, Dec 3 2027 decision added.
- DATA REQUESTS FOR THE VM: (1) congress.gov API: public-law number and enrolled text of H.R. 2347; confirm the 90-day and
  one-year FERC deadlines and the section numbers; (2) FERC eLibrary: any new RM docket opened for the BAAJA large-load pricing
  revision; (3) still open: EL27-21 order Dec 7-8; PUCT 59399 and 58000 filings dated Dec 3-4; LDA Q4 LD-2s after Jan 20.
- Next run: thread 4 (ownership and boards). First check: why the Dec 4 drop (any 13D/13G, offering or insider filing behind
  NNE/OKLO/SMR/LEU), FERC on EL27-21 (by Dec 8), Dec 7 Hazle Twp + JBIC/NEXI + LEU investor day, Dec 3 Texas PUC results,
  Dec 11 CR, Dec 15 PJM auction close.

## 2026-12-05 16:58 ET, thread 4 (ownership and boards): nothing new
- Quick check (2 searches, 2 pages read): no new 13D/13G, activist stake, board or officer change in our names since the Dec 3
  thread-4 entry. The search surfaced only older filings: Energy Fuels 8-Ks of Apr 17 2026 (leadership update, headline only) and
  May 15 2026 (Frydenlund to special counsel ahead of an October 2026 retirement, Longenecker to Chief Legal Officer and head of
  government relations, effective May 11). The Dec 4 drop needs no ownership explanation: Explorer's fact 181 has it as an
  AI-trade sell-off plus Oklo target cuts, not a filing. Price files linked; no test, 0 variants.
- Not read: a NuScale Schedule 13G notice on quantisnow (date and holder unknown; the page redirected and the fetch asked for
  approval, so I skipped it). The Creator covers 13G changes.
- To verify next thread-4 run (not changed now, no source read): the map entry "Energy Fuels (CEO Mark Chalmers)" may be stale;
  the Creator log has Form 4 buys by "CEO Bhappu" (Jul 7 2026), and the Apr 17 2026 8-K may be that handover. Longenecker now
  runs Energy Fuels' government relations (the Section 232 push), which belongs in that entry once confirmed.
- Written: nothing beyond this entry.
- DATA REQUESTS FOR THE VM: (1) EDGAR full-text/daily index: SC 13D, SC 13G and amendments filed Dec 1-5 for the core names
  (the NuScale 13G above: holder, percent, event date); (2) Energy Fuels 8-K accession 0001062993-26-002047 (Apr 17 2026): who
  changed role; (3) still open: FERC eLibrary EL27-21 order Dec 7-8; PUCT 59399 and 58000 filings dated Dec 3-4; congress.gov
  public-law number for H.R. 2347; LDA Q4 LD-2s after Jan 20.
- Next run: thread 5 (contracts, grants, courts, jobs, patents). First check: FERC on EL27-21 (by Dec 8), Dec 7 Hazle Twp vote +
  JBIC/NEXI + LEU investor day, Dec 3 Texas PUC results, Dec 10 ERCOT audit reports and OPSB hearing, Dec 11 CR, Dec 15 PJM
  auction close, NuScale lead-plaintiff deadline Jan 11.

## 2026-12-06 04:52 ET, thread 5 (contracts, grants, courts, jobs, patents): nothing new since Dec 3; one old gap filled (DOE light-water SMR awards)
- Quick check (3 searches, 1 page): no new contract award, grant, court filing or lead-plaintiff order since the Dec 3 thread-5
  entry (search results were all items on file: Jan 2026 enrichment awards, NuScale suits). No FERC order on the advocates'
  complaint (EL27-21) found; nothing expected over the weekend. Price files linked; no test, 0 variants.
- Gap filled (old, was not on file): DOE's Generation III+ SMR Pathway to Deployment Program ($900M solicitation, Mar 2025).
  Round 1 Dec 2025: $800M to TVA and Holtec. Round 2 May 14 2026: $94M to eight companies: NPPD $27.9M and Constellation SMR
  Development $17.3M (early site permits, Nebraska and New York), BWXT $21.4M (Mount Vernon, Indiana), Scot Forge $12.3M,
  Framatome $8.8M, Global Nuclear Fuel $3.0M, American Forgemasters $2.9M, Container Technologies $0.5M. NuScale/ENTRA1 in
  neither round. About $6M left; another round only "if additional funds become available" (no date). Source: energy.gov release.
- Verdict: context, not a trade (round 107 already rejected BWXT award headlines; amounts are small).
- Written: 1 desk fact (context to 2027-05-14), 1 map entity (the DOE program). No dated decision to add.
- Not read: the Dec 2025 round-1 release, Constellation's New York site name, any NRC early-site-permit filing date.
- DATA REQUESTS FOR THE VM: (1) USAspending: assistance awards under the Gen III+ SMR program to Constellation SMR Development,
  BWXT Nuclear Energy and NPPD (obligation dates, amounts), added to the open usaspending_awards.csv request; (2) NRC ADAMS:
  any early-site-permit pre-application letter from Constellation SMR Development (site, planned filing date); (3) still open:
  FERC eLibrary EL27-21 order Dec 7-8; PUCT 59399 and 58000 filings dated Dec 3-4; congress.gov public-law number for
  H.R. 2347; EDGAR SC 13D/13G Dec 1-5 (the NuScale 13G); LDA Q4 LD-2s after Jan 20.
- Next run: thread 1 (local and state decisions). First check: Dec 7 Hazle Twp vote + JBIC/NEXI + LEU investor day, FERC on
  EL27-21 (by Dec 8), Dec 3 Texas PUC results, Dec 10 ERCOT audit reports and OPSB hearing, Dec 11 CR, Dec 15 PJM auction
  close, NuScale lead-plaintiff deadline Jan 11. Thread 4 to-do stands: verify the Energy Fuels CEO name in the map.

## 2026-12-06 16:50 ET, thread 1 (local and state decisions): nothing new
- Quick check (2 searches, 0 pages): nothing new since the Dec 4 thread-1 entry. Hazle Township: the newest items found are
  the ones on file (Nov 2025 rejection, Jun 2026 six-month pause); the supervisors' vote is tomorrow, Dec 7, so there is no
  result to read yet. Texas PUC Dec 3 votes (59399, Project 58000): still no published outcome; the search returned only the
  Jul 2026 proposal and older Texas Register pages. Sunday, no agency action expected. Price files linked; no test, 0 variants.
- Written: nothing beyond this entry.
- DATA REQUESTS FOR THE VM (all still open, none new): PUCT Interchange 59399 and 58000 filings dated Dec 3-4 and the Dec 3
  open-meeting minutes; FERC eLibrary EL27-21 order Dec 7-8; congress.gov public-law number for H.R. 2347; EDGAR SC 13D/13G
  Dec 1-5 (the NuScale 13G); USAspending Gen III+ SMR awards; LDA Q4 LD-2s after Jan 20.
- Next run: thread 2 (regulators and dockets). First check: Dec 7 Hazle Twp vote result + JBIC/NEXI + LEU investor day, FERC
  on EL27-21 (by Dec 8), Dec 3 Texas PUC results, Dec 10 ERCOT audit reports and OPSB hearing, Dec 11 CR, Dec 15 PJM auction
  close, NuScale lead-plaintiff deadline Jan 11. Thread 4 to-do stands: verify the Energy Fuels CEO name in the map.

## 2026-12-08 16:51 ET, thread 2 (regulators and dockets): nothing new
- Quick check (5 searches, 0 pages; no Dec 7 runs happened, so this covered Dec 6-8): no FERC order found on the eight
  consumer advocates' complaint to postpone PJM's 2029/30 capacity auction (EL27-21); results showed only the Nov 27 filing
  and Nov 30 coverage. Today (Dec 8) was the one secondary report's requested ruling date: no public order as of this run,
  so the auction schedule on file stands (window closes ~Dec 15, results Dec 22). NRC: newest permits in results are the ones
  on file (Clinch River Sep 28, Long Mott Nov). Texas PUC Dec 3 votes (59399, Project 58000): still no published outcome; the
  search returned the Sep 18 large-load rule (58481) and Abbott's audit, both on file. Hazle Twp Dec 7 supervisors' vote:
  no result published yet (newest items are Nov 2025 and Jun 2026, on file). Price files linked; no test, 0 variants.
- Written: nothing beyond this entry.
- DATA REQUESTS FOR THE VM (still open): FERC eLibrary EL27-21 issuances Dec 7-9; PUCT Interchange 59399 and 58000 filings
  dated Dec 3-8 and the Dec 3 open-meeting minutes; Hazle Township Dec 7 meeting minutes/agenda; congress.gov public-law
  number for H.R. 2347; EDGAR SC 13D/13G Dec 1-5 (the NuScale 13G); USAspending Gen III+ SMR awards; LDA Q4 LD-2s after Jan 20.
- Next run: thread 3 (political money and lobbying). First check: EL27-21 order, Hazle Twp Dec 7 result, Texas PUC Dec 3
  outcomes, Dec 10 ERCOT audit reports and OPSB hearing, Dec 11 CR deadline, Dec 15 PJM auction close, Dec 21 EL27-11
  answers, Dec 22 BRA results. Thread 4 to-do stands: verify the Energy Fuels CEO name in the map.

## 2026-12-09 04:50 ET, thread 3 (political money and lobbying): one dated update (stopgap vote today); nothing else new
- Quick check (5 searches, 3 pages via one reader): no new lobbying, PAC, uranium Section 232 or nuclear-bill action since the
  Dec 5 thread-3 entry. Hazle Twp Dec 7 vote: still no published result (newest items Nov 2025 and Jun 2026, on file).
- NEW: the House votes today (Wed Dec 9) on a clean stopgap to Mar 19 2027 (MilCon-VA, legislative branch to Sep 30 2027),
  reportedly under suspension (two-thirds). Senate: Thune filed cloture Dec 3 on H.R. 2913 as the vehicle for a broader package;
  Monday's procedural vote postponed; Democrats want Iran war-funding limits. Lapse 11:59 pm Fri Dec 11. No DOE, NRC, nuclear,
  uranium, grid or data-center provision in any of the three reports (secondary press; congress.gov not read).
- Verdict: calendar, not a trade (round 116: past lapses and averted deadlines show nothing that holds in both eras). If the
  stopgap passes, the next deadline is Mar 19 2027 and Centrus' HALEU cascade stays unfunded until FY2027 bills pass.
- Written: desk fact 90 (shutdown) updated with Dec 9 status; map: Dec 9 House vote, Dec 11 lapse, Mar 19 2027 deadline added.
  Price files linked; no test, 0 variants.
- DATA REQUESTS FOR THE VM: (1) congress.gov API: the House stopgap's bill number, text and roll call (Dec 9), and Senate action on
  H.R. 2913 (Dec 9-11); (2) still open: FERC eLibrary EL27-21 issuances Dec 7-9; PUCT 59399/58000 filings Dec 3-8 and Dec 3
  minutes; Hazle Township Dec 7 minutes; H.R. 2347 public-law number; EDGAR SC 13D/13G Dec 1-5 (NuScale 13G); USAspending Gen III+
  SMR awards; LDA Q4 LD-2s after Jan 20.
- Next run: thread 4 (ownership and boards). First check: stopgap outcome (Dec 9 House, Dec 11 lapse), EL27-21 order, Hazle Twp
  result, Dec 10 ERCOT audit reports and OPSB hearing, Dec 15 PJM auction close, Dec 16 EL26-67 answers, Dec 17 PUC meeting.
  Thread 4 to-do stands: verify the Energy Fuels CEO name in the map.

## 2026-12-09 16:50 ET, thread 4 (ownership and boards): nothing new that moves a stock; map to-do closed
- Quick check (3 searches, 3 pages via one reader): no new 13D, 13D/A or 13G in our names since the Dec 5 thread-4 entry. The
  NuScale 13G in results is Goldman Sachs' (25.5M Class A, 9.0%, event Dec 31 2025, filed Jan 30 2026): old, not the Dec 1-5 one
  still on the data-request list. Stopgap: no House result published yet for today's vote (results were the Sep 2026 stopgap).
  Hazle Twp, EL27-21: not rechecked (searched this morning).
- To-do closed: Energy Fuels' CEO is Ross Bhappu since Apr 15 2026 (Chalmers retired, consults two years; Mining Weekly Feb 27
  2026, and Bhappu is quoted as President and CEO in the Nov 4 2026 release). The map entry named Chalmers; fixed. Desk facts
  already had Bhappu. Also on file now: Jeffrey Olsen (ex-CEO Boart Longyear, ex-Rio Tinto; Dyno Nobel director) joined the UUUU
  board Nov 4 2026 as audit-committee financial expert. Governance context, not a trade.
- Written: map entity updated (Energy Fuels). No desk fact, no test, 0 variants. Price files linked.
- DATA REQUESTS FOR THE VM (still open): congress.gov stopgap bill number, text and roll call (Dec 9) and Senate action on
  H.R. 2913 (Dec 9-11); FERC eLibrary EL27-21 issuances Dec 7-10; PUCT 59399/58000 filings Dec 3-8 and Dec 3 minutes; Hazle
  Township Dec 7 minutes; EDGAR SC 13D/13G Dec 1-5 (NuScale 13G); USAspending Gen III+ SMR awards; LDA Q4 LD-2s after Jan 20.
- Next run: thread 5 (contracts, grants, courts, jobs, patents). First check: stopgap outcome (Dec 9 House, Dec 11 lapse),
  EL27-21 order, Hazle Twp result, Dec 10 ERCOT audit reports and OPSB hearing, Dec 15 PJM auction close, Dec 16 EL26-67
  answers, Dec 17 PUC meeting, NuScale lead-plaintiff deadline Jan 11.

## 2026-12-10 04:50 ET, thread 5 (contracts, grants, courts, jobs, patents): nothing new
- Quick check (5 searches, 1 page): no new DOE/DoD award in our names since the Dec 6 thread-5 entry (results were the Jan 2026
  $2.7B enrichment awards, the $94M light-water SMR awards and Centrus' Jul 2026 HALEU contract, all on file). Courts: the only
  newer item, OPB's Nov 12-16 story on investors suing over executives' stock sales, is NuScale's Nov 11 securities class action
  (D. Or.; four unnamed executives, >$3.25M of share sales alleged), already on file with the Jan 11 2027 lead-plaintiff deadline;
  Oklo's PJM complaint is the Sep 25 FERC rejection, on file. Stopgap: no published result yet for the Dec 9 House vote (search
  returned the Sep 2026 stopgap). Price files linked; no test, 0 variants.
- Written: nothing beyond this entry.
- DATA REQUESTS FOR THE VM (still open): congress.gov stopgap bill number, text and roll call (Dec 9) and Senate action on
  H.R. 2913 (Dec 9-11); FERC eLibrary EL27-21 issuances Dec 7-10; PUCT 59399/58000 filings Dec 3-8 and Dec 3 minutes; Hazle
  Township Dec 7 minutes; EDGAR SC 13D/13G Dec 1-5 (NuScale 13G); USAspending Gen III+ SMR awards; LDA Q4 LD-2s after Jan 20.
- Next run: thread 1 (local and state). First check: Hazle Twp Dec 7 result, stopgap outcome (Dec 11 lapse), EL27-21 order,
  Dec 10 ERCOT audit reports and OPSB hearing, Dec 15 PJM auction close, Dec 16 EL26-67 answers, Dec 17 PUC meeting.

## 2026-12-10 16:50 ET, thread 1 (local and state): nothing new that moves our stocks
- Quick check (3 searches, 2 pages via one reader): Hazle Twp Dec 7 vote still has no published result (newest items Nov 2025
  rejection and Jun 2026 six-month pause, on file). Stopgap: no published result for the Dec 9 House vote (search returned the
  Sep 2026 stopgap); lapse still 11:59 pm Fri Dec 11.
- Not on file before, context only: Carbon County (Utah) Planning Commission approved a conditional use permit on Nov 12 2026 for
  Valar Atomics' Raceway Energy Campus (640 acres of state trust land near Price; gas plant first, then 40-120 helium-cooled small
  reactors, ~3 GW "full build"; one nay, Commissioner Lisa Simmons; no public hearing, County Attorney Christian Bryner called it
  administrative). Still needs a county building permit, a Utah DAQ air permit and an NRC construction permit; the permit lapses
  if no substantial action within a year. Valar is private (no ticker); it is a peer to OKLO/NNE/SMR for sites and NRC attention,
  not a decision about our companies (sltrib Nov 13; Daily Caller republished by BizPac Nov 13).
- Verdict: no trade. Written: this entry only. Price files linked; no test, 0 variants.
- DATA REQUESTS FOR THE VM (still open): congress.gov stopgap bill number, text and roll call (Dec 9) and Senate action on
  H.R. 2913 (Dec 9-11); FERC eLibrary EL27-21 issuances Dec 7-10; PUCT 59399/58000 filings Dec 3-8 and Dec 3 minutes; Hazle
  Township Dec 7 minutes; EDGAR SC 13D/13G Dec 1-5 (NuScale 13G); USAspending Gen III+ SMR awards; LDA Q4 LD-2s after Jan 20.
- Next run: thread 2 (regulators and dockets). First check: stopgap outcome (Dec 11 lapse), EL27-21 order, Dec 10 ERCOT audit
  reports and OPSB hearing, Dec 15 PJM auction close, Dec 16 EL26-67 answers, Dec 17 PUC and FERC meetings, Hazle Twp result.

## 2026-12-11 04:50 ET, thread 2 (regulators and dockets): nothing new
- Quick check (3 searches, 1 reader on 4 pages): FERC EL27-21 has no new order in search results (newest items are the Dec 2025
  co-location order and the Jun 2026 rehearing order, on file). Stopgap: House 344-74 on Dec 9 to Mar 19 2027 (AP via AJC,
  GovExec) is already on file (map upcoming 61-63, desk fact 90); no Senate passage published yet; lapse 11:59 pm tonight.
  Energy-Water (DOE nuclear, NRC) rides the CR, not full year. ERCOT audit reports and OPSB hearing: not rechecked.
- Written: map entity (House Energy-Water subcommittee) upcoming_decisions refreshed to the Dec 9 vote and Mar 19 cliff. No desk
  fact, no test, 0 variants. Price files linked.
- DATA REQUESTS FOR THE VM (still open): congress.gov stopgap bill number and Senate action Dec 10-11; FERC eLibrary EL27-21
  issuances Dec 7-11; PUCT 59399/58000 filings Dec 3-8 and Dec 3 minutes; Hazle Township Dec 7 minutes; EDGAR SC 13D/13G Dec 1-5
  (NuScale 13G); USAspending Gen III+ SMR awards; LDA Q4 LD-2s after Jan 20.
- Next run: thread 3 (political money and lobbying). First check: stopgap outcome (lapse or law), EL27-21 order, Dec 15 PJM
  auction close, Dec 16 EL26-67 answers, Dec 17 PUC and FERC meetings, Hazle Twp result, NuScale lead-plaintiff deadline Jan 11.

## 2026-12-11 16:50 ET, thread 3 (political money and lobbying): nothing new
- Quick check (2 searches): no Senate passage of the stopgap published yet (results were the Aug 2026 stopgap); House passed it
  344-74 on Dec 9 (on file); lapse 11:59 pm tonight. Lobbying: results were LD-2 filings already covered (Q3, due Oct 20); Q4
  LD-2s are due Jan 20 2027. No new PAC or FEC item surfaced. Price files linked; no test, 0 variants.
- Written: this entry only.
- DATA REQUESTS FOR THE VM (still open): congress.gov stopgap bill number and Senate action Dec 10-11; FERC eLibrary EL27-21
  issuances Dec 7-11; PUCT 59399/58000 filings Dec 3-8 and Dec 3 minutes; Hazle Township Dec 7 minutes; EDGAR SC 13D/13G Dec 1-5
  (NuScale 13G); USAspending Gen III+ SMR awards; LDA Q4 LD-2s after Jan 20.
- Next run: thread 4 (ownership and boards). First check: stopgap outcome (lapse or law over the weekend), EL27-21 order, Dec 15
  PJM auction close, Dec 16 EL26-67 answers, Dec 17 PUC and FERC meetings, Hazle Twp result, NuScale lead-plaintiff deadline Jan 11.

## 2026-12-12 04:50 ET, thread 4 (ownership and boards): nothing new
- Quick check (3 searches, 1 reader on 2 pages): no new 13D/13G or activist stake in our names; the results were old pages (LEU
  13G, Global X's Dec 2025 UEC 13G/A, the tikr Cameco holders piece), the same ones the Creator logged as old Dec 3-11. Stopgap:
  Roll Call (Dec 10, 4:24 am) says Thune filed cloture on the House-passed CR (to Mar 19, 344-74) for a vote to advance it
  Fri Dec 11, with the final vote possibly into the weekend without unanimous consent; the Senate's own package failed cloture
  45-50. No source dated Dec 11 or later yet, so the Senate result and whether funding lapsed are unknown. Energy-Water is not
  among the full-year bills in it (MilCon-VA and Legislative Branch are), consistent with desk fact 90.
- Written: this entry only. Price files linked; no test, 0 variants.
- DATA REQUESTS FOR THE VM (still open): congress.gov Senate action on the House CR Dec 11-13 (cloture and final roll calls);
  FERC eLibrary EL27-21 issuances Dec 7-12; PUCT 59399/58000 filings Dec 3-8 and Dec 3 minutes; Hazle Township Dec 7 minutes;
  EDGAR SC 13D/13G Dec 1-11 (NuScale 13G); USAspending Gen III+ SMR awards; LDA Q4 LD-2s after Jan 20.
- Next run: thread 5 (contracts, grants, courts, jobs, patents). First check: Senate CR result (lapse or law), EL27-21 order,
  Dec 15 PJM auction close, Dec 16 EL26-67 answers, Dec 17 PUC and FERC meetings, Hazle Twp result, NuScale lead plaintiff Jan 11.

## 2026-12-12 16:50 ET, thread 5 (contracts, grants, courts, jobs, patents): nothing new
- Quick check (2 searches, 1 reader on 1 page): DOE award results were all already on file (Jan 5 2026 $2.7B HALEU/LEU
  enrichment awards, Jul 2026 Centrus HALEU contract, the $94M SMR round). Stopgap: Bloomberg Government's shutdown tracker
  (Dec 10, 10:00 UTC, paywalled) says only that lawmakers were "trending toward the House's preferred narrower" CR; search
  still turns up no Senate final vote or lapse report dated Dec 11 or later. Outcome unknown.
- Written: this entry only. Price files linked; no test, 0 variants.
- DATA REQUESTS FOR THE VM (still open): congress.gov Senate action on the House CR Dec 11-13 (cloture and final roll calls,
  enactment); FERC eLibrary EL27-21 issuances Dec 7-12; PUCT 59399/58000 filings Dec 3-8 and Dec 3 minutes; Hazle Township
  Dec 7 minutes; EDGAR SC 13D/13G Dec 1-11 (NuScale 13G); USAspending Gen III+ SMR awards and DOE awards to our names Dec 1-12;
  CourtListener NuScale securities docket (lead-plaintiff deadline Jan 11); LDA Q4 LD-2s after Jan 20.
- Next run: thread 1 (local and state). First check: Senate CR result (lapse or law), EL27-21 order, Dec 15 PJM auction close,
  Dec 16 EL26-67 answers, Dec 17 PUC and FERC meetings, Hazle Twp result, NuScale lead plaintiff Jan 11.

## 2026-12-13 04:50 ET, thread 1 (local and state): one old item filed, nothing else new
- Quick check (2 searches, 1 reader on 1 page): Senate CR result still not findable (results were the Aug 2026 stopgap); outcome
  (lapse or law) unknown. Local: found an item missing from our files: Calvert County (MD) commissioners unanimously approved a
  six-month data-center moratorium on Aug 18 2026 (WJLA) after Amazon dropped its on-site data centers at Calvert Cliffs in early
  Aug; three incumbent commissioners lost June primaries to project opponents. It predates and does not touch CEG's Sep 30 grid
  PPA with Amazon (690 MW); it matters only for a future co-located campus there. Other hits (Colleton SC, Carson County/Fermi,
  Linn County/Duane Arnold rezoning recommendation) are not our names or are already on file (Fermi).
- Written: map entity (Calvert County Board of County Commissioners) + upcoming decision 2027-02-18 (moratorium ends, approximate,
  end date not published); desk fact (event, CEG, expires 2027-02-28). No test, 0 variants. Price files linked.
- DATA REQUESTS FOR THE VM (still open): congress.gov Senate action on the House CR Dec 11-13 (cloture and final roll calls,
  enactment); Calvert County BOCC agendas Dec 2026-Feb 2027 (moratorium extension or data-center zoning text); FERC eLibrary EL27-21
  issuances Dec 7-12; PUCT 59399/58000 filings Dec 3-8 and Dec 3 minutes; Hazle Township Dec 7 minutes; EDGAR SC 13D/13G Dec 1-11
  (NuScale 13G); USAspending Gen III+ SMR awards and DOE awards to our names Dec 1-12; CourtListener NuScale securities docket
  (lead-plaintiff deadline Jan 11); LDA Q4 LD-2s after Jan 20.
- Next run: thread 2 (regulators and dockets). First check: Senate CR result (lapse or law), EL27-21 order, Dec 15 PJM auction
  close, Dec 16 EL26-67 answers, Dec 17 PUC and FERC meetings, Hazle Twp result, NuScale lead plaintiff Jan 11.

## 2026-12-13 16:50 ET, thread 2 (regulators and dockets): nothing new
- Quick check (4 searches, 1 reader on 3 pages): STOPGAP CLOSED: the Senate passed the House CR 82-14 Fri Dec 11 evening (NPR via
  WUNC, AP via Boston Globe), no lapse; ABC (updated Dec 12 7:38 pm) quotes Trump saying Saturday he signed it. Already on file in
  desk fact "stopgap" (Night Shift Dec 12, cloture 85-14) and the world brief, so this log's "outcome unknown" lines were stale;
  dropped from the data requests. No Energy-Water, DOE or NRC provision named. Dockets: no FERC order in EL27-21 found (the PJM
  2029/30 auction opened Dec 9 as scheduled, on file); no published outcome of the PUCT Dec 3 Project 58000 vote (results were the
  Jul 9 proposal, on file). Nothing else new.
- Written: this entry only. Price files linked; no test, 0 variants.
- DATA REQUESTS FOR THE VM (still open): PUCT Project 58000 filings/order Dec 3-17 and Dec 3 minutes; FERC eLibrary EL27-21
  issuances Dec 7-15; Calvert County BOCC agendas Dec 2026-Feb 2027; Hazle Township Dec 7 minutes; EDGAR SC 13D/13G Dec 1-11
  (NuScale 13G); USAspending Gen III+ SMR awards and DOE awards to our names Dec 1-12; CourtListener NuScale securities docket
  (lead-plaintiff deadline Jan 11); LDA Q4 LD-2s after Jan 20.
- Next run: thread 3 (political money and lobbying). First check: Dec 15 PJM auction close, Dec 16 EL26-67 answers, Dec 17 PUC
  and FERC meetings (58000 adoption by the Dec 31 deadline), Dec 21 EL27-11 comments, Dec 22 PJM BRA results, Hazle Twp result.

## 2026-12-14 04:50 ET, thread 3 (political money and lobbying): nothing new
- Quick check (2 searches): lobbying results were Q3 LD-2s and older Quiver/Legis1 items already covered (Q4 LD-2s due Jan 20
  2027); no new PAC, FEC or hearing item. The ANS "How will midterm results impact nuclear energy?" piece is already in desk
  fact "Federal nuclear calendar after the Nov 2026 midterms". No Senate ENR/EPW nuclear hearing dated after Dec 13 surfaced.
- Written: this entry only. Price files linked; no test, 0 variants.
- DATA REQUESTS FOR THE VM (still open): PUCT Project 58000 filings/order Dec 3-17 and Dec 3 minutes; FERC eLibrary EL27-21
  issuances Dec 7-15; Calvert County BOCC agendas Dec 2026-Feb 2027; Hazle Township Dec 7 minutes; EDGAR SC 13D/13G Dec 1-11
  (NuScale 13G); USAspending Gen III+ SMR awards and DOE awards to our names Dec 1-12; CourtListener NuScale securities docket
  (lead-plaintiff deadline Jan 11); LDA Q4 LD-2s after Jan 20.
- Next run: thread 4 (ownership and boards). First check: Dec 15 PJM auction close, Dec 16 EL26-67 answers, Dec 17 PUC and FERC
  meetings (58000 adoption by the Dec 31 deadline), Dec 21 EL27-11 comments, Dec 22 PJM BRA results, Hazle Twp result.

## 2026-12-14 16:50 ET, thread 4 (ownership and boards): nothing new
- Quick check (2 searches, 1 reader on 1 page): no new 13D/13G or activist stake in our names (results were the old LEU and UUUU
  13Gs, tikr Cameco holders). One item missing from our files, not new: Centrus added Kevin Graney to its board Nov 10 2026
  (ex-President of General Dynamics Electric Boat 2019-24 and NASSCO 2017-19, ex-Navy submarine officer and Bechtel nuclear
  engineer; the chairman cited centrifuge manufacturing scale-up). Committees and board size not stated. Another naval-nuclear
  supply-chain link (with Donald/HII and BWXT's Class B). Governance context, not a trade.
- Written: map entity updated (Centrus board). No desk fact, no test, 0 variants. Price files linked.
- DATA REQUESTS FOR THE VM (still open): PUCT Project 58000 filings/order Dec 3-17 and Dec 3 minutes; FERC eLibrary EL27-21
  issuances Dec 7-15; Calvert County BOCC agendas Dec 2026-Feb 2027; Hazle Township Dec 7 minutes; EDGAR SC 13D/13G Dec 1-14
  (NuScale 13G); USAspending Gen III+ SMR awards and DOE awards to our names Dec 1-12; CourtListener NuScale securities docket
  (lead-plaintiff deadline Jan 11); LDA Q4 LD-2s after Jan 20.
- Next run: thread 5 (contracts, grants, courts, jobs, patents). First check: Dec 15 PJM auction close, Dec 16 EL26-67 answers,
  Dec 17 PUC and FERC meetings (58000 adoption by the Dec 31 deadline), Dec 21 EL27-11 comments, Dec 22 PJM BRA results, Hazle
  Twp result, Centrus Piketon lease extension (DOE target Dec 31).

## 2026-12-15 04:50 ET, thread 5 (contracts, grants, courts, jobs, patents): nothing new
- Quick check (2 searches): DOE award results were the Jan 2026 $2.7B HALEU/LEU enrichment awards and Centrus' Jul 2026 $900M
  HALEU contract, both already in desk facts (Centrus/DOE dated decisions). No new DOE/DoD award, Piketon lease extension
  notice or court docket for our names surfaced. Piketon lease extension (DOE target Dec 31) still open.
- Written: this entry only. Price files linked; no test, 0 variants.
- DATA REQUESTS FOR THE VM (still open): PUCT Project 58000 filings/order Dec 3-17 and Dec 3 minutes; FERC eLibrary EL27-21
  issuances Dec 7-15; Calvert County BOCC agendas Dec 2026-Feb 2027; Hazle Township Dec 7 minutes; EDGAR SC 13D/13G Dec 1-14
  (NuScale 13G); USAspending Gen III+ SMR awards and DOE awards to our names Dec 1-14; CourtListener NuScale securities docket
  (lead-plaintiff deadline Jan 11); LDA Q4 LD-2s after Jan 20.
- Next run: thread 1 (local and state). First check: Dec 15 PJM auction close, Dec 16 EL26-67 answers, Dec 17 PUC and FERC
  meetings (58000 adoption by the Dec 31 deadline), Dec 21 EL27-11 comments, Dec 22 PJM BRA results, Hazle Twp result,
  Centrus Piketon lease extension (DOE target Dec 31).

## 2026-12-15 16:50 ET, thread 1 (local and state): nothing new
- Quick check (2 searches): local/state results were items already on file (Carbon County UT permit Nov 12, Linn County Duane
  Arnold rezoning, Coweta/Spartanburg/Wyoming County data-center votes, Baltimore County moratorium). PJM 2029/30 BRA: only the
  planning-parameters report and the Jul 14 2028/29 results surfaced; 2029/30 results still due Dec 22 (on file).
- Written: this entry only. Price files linked; no test, 0 variants.
- DATA REQUESTS FOR THE VM (still open): PUCT Project 58000 filings/order Dec 3-17 and Dec 3 minutes; FERC eLibrary EL27-21
  issuances Dec 7-15; Calvert County BOCC agendas Dec 2026-Feb 2027; Hazle Township Dec 7 minutes; EDGAR SC 13D/13G Dec 1-15
  (NuScale 13G); USAspending Gen III+ SMR awards and DOE awards to our names Dec 1-15; CourtListener NuScale securities docket
  (lead-plaintiff deadline Jan 11); LDA Q4 LD-2s after Jan 20.
- Next run: thread 2 (regulators and dockets). First check: Dec 16 EL26-67 answers, Dec 17 PUCT and FERC open meetings (58000
  adoption by the Dec 31 deadline), Dec 21 EL27-11 comments, Dec 22 PJM BRA results, Hazle Twp result, Piketon lease (Dec 31).

## 2026-12-16 04:50 ET, thread 2 (regulators and dockets): nothing new
- Quick check (2 searches): FERC/PJM co-location results were the Dec 2025 EL25-49 order, the Jun 2026 compliance and EL26-67
  orders, all on file; PUCT Project 58000 results were the Jul 9 proposal and the governor/TCEQ pause items, all on file. No
  new FERC order, PUCT order or NRC vote dated after Dec 15 surfaced. Dec 17 PUCT open meeting (58000, ERCOT energizing pause)
  and FERC open meeting are still the next dated decisions.
- Written: this entry only. Price files linked; no test, 0 variants.
- DATA REQUESTS FOR THE VM (still open): PUCT Project 58000 filings/order Dec 3-17 and Dec 3 minutes; FERC eLibrary EL27-21
  issuances Dec 7-16 and EL26-67 answers due Dec 16; Calvert County BOCC agendas Dec 2026-Feb 2027; Hazle Township Dec 7
  minutes; EDGAR SC 13D/13G Dec 1-16 (NuScale 13G); USAspending Gen III+ SMR awards and DOE awards to our names Dec 1-16;
  CourtListener NuScale securities docket (lead-plaintiff deadline Jan 11); LDA Q4 LD-2s after Jan 20.
- Next run: thread 3 (political money and lobbying). First check: Dec 17 PUCT and FERC open-meeting outcomes (58000 adoption by
  the Dec 31 deadline, energizing pause), Dec 21 EL27-11 comments, Dec 22 PJM BRA results, Hazle Twp result, Piketon lease (Dec 31).

## 2026-12-16 16:50 ET, thread 3 (political money and lobbying): nothing new
- Quick check (2 searches): results were BAAJA's House/Senate passage and Dec 3 signing, the Nov post-election nuclear bills, and
  the 2026 House E&C / Science nuclear hearings (Jan, Apr, Sep), all already in desk facts (BAAJA is law; Federal nuclear
  calendar after the Nov 2026 midterms). No new LDA filing, PAC/FEC item or nuclear hearing dated after Dec 14 surfaced; Q4
  LD-2s are due Jan 20 2027 and the new Congress's committee rosters come in January.
- Written: this entry only. Price files linked; no test, 0 variants.
- DATA REQUESTS FOR THE VM (still open): PUCT Project 58000 filings/order Dec 3-17 and Dec 3 minutes; FERC eLibrary EL27-21
  issuances Dec 7-16 and EL26-67 answers due Dec 16; Calvert County BOCC agendas Dec 2026-Feb 2027; Hazle Township Dec 7
  minutes; EDGAR SC 13D/13G Dec 1-16 (NuScale 13G); USAspending Gen III+ SMR awards and DOE awards to our names Dec 1-16;
  CourtListener NuScale securities docket (lead-plaintiff deadline Jan 11); LDA Q4 LD-2s after Jan 20.
- Next run: thread 4 (ownership and boards). First check: Dec 17 PUCT and FERC open-meeting outcomes (58000 adoption by the
  Dec 31 deadline, energizing pause), Dec 21 EL27-11 comments, Dec 22 PJM BRA results, Hazle Twp result, Piketon lease (Dec 31).

## 2026-12-17 04:50 ET, thread 4 (ownership and boards): nothing new
- Quick check (2 searches): 13D/13G results were the old LEU and UUUU 13Gs and the tikr Cameco holders page; board results were
  Centrus' Nov 10 Graney appointment (on file) and older or out-of-universe items (enCore, X-energy, Nuclear Fuels, Terra
  Innovatum). No new activist stake or board change in our names dated after Dec 14.
- Written: this entry only. Price files linked; no test, 0 variants.
- DATA REQUESTS FOR THE VM (still open): PUCT Project 58000 filings/order Dec 3-17 and Dec 3 minutes; FERC eLibrary EL27-21
  issuances Dec 7-17 and EL26-67 answers due Dec 16; Calvert County BOCC agendas Dec 2026-Feb 2027; Hazle Township Dec 7
  minutes; EDGAR SC 13D/13G Dec 1-17 (NuScale 13G); USAspending Gen III+ SMR awards and DOE awards to our names Dec 1-17;
  CourtListener NuScale securities docket (lead-plaintiff deadline Jan 11); LDA Q4 LD-2s after Jan 20.
- Next run: thread 5 (contracts, grants, courts, jobs, patents). First check: Dec 17 PUCT and FERC open-meeting outcomes (58000
  adoption by the Dec 31 deadline, energizing pause), Dec 21 EL27-11 comments, Dec 22 PJM BRA results, Hazle Twp result,
  Piketon lease (Dec 31).

## 2026-12-17 16:50 ET, thread 5 (contracts, grants, courts, jobs, patents): one Texas item, nothing new in thread 5
- Quick check (2 searches): DOE award results were the Jan 6 2026 $2.7B enrichment awards and the Jul 2026 Centrus HALEU
  contract (on file); no new DOE/DoD award, court docket or hiring signal for our names after Dec 14. Dec 17 PUCT check turned
  up one item not on file: Project 59999, the Standard Large Load Interconnection Agreement (staff draft Nov 5, comments closed
  Dec 14, no vote date; Troutman Nov 23). The ERCOT calendar page for today's PUC meeting has no agenda; Project 58000 outcome
  still not found.
- Written: desk fact (Project 59999, event, expires 2027-03-31); map.json PUCT entry updated and a Jan 14 2027 upcoming
  decision. Verdict: context for VST/NRG/CEG, no trade signal. Price files linked; no test, 0 variants.
- DATA REQUESTS FOR THE VM (still open): PUCT Project 58000 order and Dec 17 open-meeting minutes; Project 59999 filings
  (comments Dec 14, any proposal for adoption); FERC eLibrary EL27-21 issuances Dec 7-17 and EL26-67 answers; Calvert County
  BOCC agendas Dec 2026-Feb 2027; Hazle Township Dec 7 minutes; EDGAR SC 13D/13G Dec 1-17 (NuScale 13G); USAspending Gen III+
  SMR awards and DOE awards to our names Dec 1-17; CourtListener NuScale securities docket (lead-plaintiff deadline Jan 11);
  LDA Q4 LD-2s after Jan 20.
- Next run: thread 1 (local and state). First check: Dec 17 PUCT outcome (58000 by Dec 31), Dec 21 EL27-11 comments, Dec 22
  PJM BRA results, Hazle Twp result, Piketon lease (Dec 31).

## 2026-12-18 04:50 ET, thread 1 (local and state): nothing new
- Quick check (2 searches): PUCT results were still the Jul 9 Project 58000 adoption and the Dec 17 ERCOT calendar page (no
  outcome posted yet); local results were out-of-universe or on file (Callaway County Dec 2 incentives, Ameren; Linn County /
  Duane Arnold rezoning, NextEra; Carson County / Fermi abatement). No council, zoning, permit or state-bill decision for our
  names' sites dated after Dec 14.
- Written: this entry only. Price files linked; no test, 0 variants.
- DATA REQUESTS FOR THE VM (still open): PUCT Project 58000 order and Dec 17 open-meeting minutes; Project 59999 filings;
  FERC eLibrary EL27-21 issuances Dec 7-18 and EL26-67 answers; Calvert County BOCC agendas Dec 2026-Feb 2027; Hazle Township
  Dec 7 minutes; EDGAR SC 13D/13G Dec 1-18 (NuScale 13G); USAspending Gen III+ SMR awards and DOE awards to our names Dec 1-18;
  CourtListener NuScale securities docket (lead-plaintiff deadline Jan 11); LDA Q4 LD-2s after Jan 20.
- Next run: thread 2 (regulators and dockets). First check: Dec 17 PUCT and FERC open-meeting outcomes (58000 by Dec 31),
  Dec 21 EL27-11 comments, Dec 22 PJM BRA results, Hazle Twp result, Piketon lease (Dec 31).

## 2026-12-18 16:50 ET, thread 2 (regulators and dockets): one Texas item, Dec 17 PUC outcome still unverified
- Quick check (3 searches, 1 fetch round): FERC results were the Dec 18 2025 co-location order and its 2026 follow-ups (on file).
  Texas turned up one item not on file: ERCOT told the PUC on Dec 7 it wants to quickly energize nine Batch Zero data centers
  (~5 GW peak; Build.inc Dec 8 citing RTO Insider), a request with no approval, date or named project. The Dec 17 outcome is
  still unconfirmed: only an event listing (hulicalendar) says energization resumes for qualifying base-load data centers and
  the wider queue study slips to an October 2027 report. The FourWeekMBA "182 days" page would not load.
- Written: UPDATE on the "Texas data-center freeze: the decision calendar" desk fact; map.json ERCOT entry. Verdict: context
  for VST/NRG/CEG, no trade signal; the Jan 19 moratorium is still the main Texas risk. Price files linked; no test, 0 variants.
- DATA REQUESTS FOR THE VM (still open): PUCT Dec 17 open-meeting minutes and Project 59142 filings Dec 7-18 (ERCOT's
  nine-load request, any PUC action); Project 58000 order; Project 59999 filings; FERC eLibrary EL27-21 issuances Dec 7-18 and
  EL26-67 answers; Calvert County BOCC agendas Dec 2026-Feb 2027; Hazle Township Dec 7 minutes; EDGAR SC 13D/13G Dec 1-18
  (NuScale 13G); USAspending DOE awards to our names Dec 1-18; CourtListener NuScale securities docket (lead-plaintiff
  deadline Jan 11); LDA Q4 LD-2s after Jan 20.
- Next run: thread 3 (political money and lobbying). First check: Dec 17 PUC outcome / Project 59142, Dec 21 EL27-11 comments,
  Dec 22 PJM BRA results, Hazle Twp result, Piketon lease (Dec 31).

## 2026-12-19 04:50 ET, thread 3 (political money and lobbying): nothing new
- Quick check (2 searches, 1 fetch round): lobbying results were Constellation's Q3 2026 LD-2 ($60k, energy tax and budget
  provisions; Quiver Oct 15) and older LDA prints and hearings; Texas results were ERCOT's Dec 10 Batch Zero audit and community
  impact filings (on file) and Abbott's Jul 24 PUC/ERCOT ratepayer release (old). No new LDA, PAC/FEC item, hearing or bill for
  our names dated after Dec 14; Dec 17 PUC outcome still not posted (ERCOT calendar page only).
- Written: this entry only. Price files linked; no test, 0 variants.
- DATA REQUESTS FOR THE VM (still open): PUCT Dec 17 open-meeting minutes and Project 59142 filings Dec 7-19; Project 58000 order;
  Project 59999 filings; FERC eLibrary EL27-21 issuances Dec 7-19 and EL26-67 answers; Calvert County BOCC agendas Dec 2026-Feb
  2027; Hazle Township Dec 7 minutes; EDGAR SC 13D/13G Dec 1-19 (NuScale 13G); USAspending DOE awards to our names Dec 1-19;
  CourtListener NuScale securities docket (lead-plaintiff deadline Jan 11); LDA Q4 LD-2s after Jan 20.
- Next run: thread 4 (ownership and boards). First check: Dec 17 PUC outcome / Project 59142, Dec 21 EL27-11 comments, Dec 22
  PJM BRA results, Hazle Twp result, Piketon lease (Dec 31).

## 2026-12-19 16:50 ET, thread 4 (ownership and boards): no new 13D/13G; one Texas schedule item
- Quick check (2 searches, 1 fetch round): 13G results for SMR (Goldman 9.0%, filed Jan 30 2026), LEU (VanEck 5.13%, Feb 13
  2026) and UUUU (VanEck 5.17%, Feb 13 2026) are all year-end-2025 passive filings, nothing dated after Dec 14; no activist
  13D or board change found. Texas: LetsDataScience (Dec 17) reports ERCOT's Dec 16 schedule to the PUC: Batch Zero studies
  Apr-Oct 2027, report Oct 8 2027, withdraw/reduce deadline Jan 29 2027, contested cases decided ~Mar 31 2027, commitment
  deadline Dec 7 2027. No PUC vote on it reported at Dec 17. Partial restart for a few base loads still unverified.
- Written: UPDATE on the Texas freeze calendar desk fact; new event fact "ERCOT Batch Zero 2027 study schedule" (expires
  2027-10-08); map.json upcoming_decisions Jan 29, Mar 31, Oct 8 2027. Verdict: context for VST/NRG/CEG, no trade signal.
  Price files linked; no test, 0 variants.
- DATA REQUESTS FOR THE VM (still open): ERCOT's Dec 16 Batch Zero schedule filing (Project 59142) and PUCT Dec 17 minutes;
  Project 58000 order; Project 59999 filings; FERC eLibrary EL27-21 issuances Dec 7-19 and EL26-67 answers; Calvert County
  BOCC agendas Dec 2026-Feb 2027; Hazle Township Dec 7 minutes; EDGAR SC 13D/13G Dec 1-19 (any 13G/A on our names; the
  "NuScale 13G" request is Goldman's Jan 30 2026 filing, 9.0%, already old); USAspending DOE awards to our names Dec 1-19;
  CourtListener NuScale securities docket (lead-plaintiff deadline Jan 11); LDA Q4 LD-2s after Jan 20.
- Next run: thread 5 (contracts, grants, courts, jobs, patents). First check: Dec 21 EL27-11 comments, Dec 22 PJM BRA results,
  Project 58000 by Dec 31, Piketon lease (Dec 31), NuScale lead-plaintiff deadline Jan 11.

## 2026-12-20 04:50 ET, thread 5 (contracts, grants, courts, jobs, patents): nothing new
- Quick check (2 searches, 1 fetch): DOE award results were on file: the Jan 5 2026 $2.7B HALEU/LEU enrichment awards, the May
  2026 "$94M" Gen III+ SMR round 2, and Centrus' $900M HALEU task order (ANS Jul 6 2026, options to $1.07B; already in map.json).
  NuScale securities-suit results were the Feb 2026 filings (Pomerantz, Robbins Geller, DJS); no new docket item dated after
  Dec 14. No new contract, grant, court ruling, hiring surge or patent for our names.
- Written: this entry only. Price files linked; no test, 0 variants.
- DATA REQUESTS FOR THE VM (still open): ERCOT's Dec 16 Batch Zero schedule filing (Project 59142) and PUCT Dec 17 minutes;
  Project 59999 filings; FERC eLibrary EL27-21 issuances Dec 7-20 and EL26-67 answers; Calvert County BOCC agendas Dec 2026-Feb
  2027; Hazle Township Dec 7 minutes; EDGAR SC 13D/13G Dec 1-20 (any 13G/A on our names); USAspending DOE awards to our names
  Dec 1-20; CourtListener NuScale securities docket (lead-plaintiff deadline Jan 11); LDA Q4 LD-2s after Jan 20.
  (Project 58000 dropped from the list: the Creator logged its adoption Dec 20.)
- Next run: thread 1 (local and state). First check: Dec 21 EL27-11 comments, Dec 22 PJM BRA results, Hazle Twp result,
  Piketon lease (Dec 31), NuScale lead-plaintiff deadline Jan 11.

## 2026-12-20 16:50 ET, thread 1 (local and state): nothing new
- Quick check (2 searches, 1 fetch): Hazle Township results were older items: the Nov 2025 rejection of NorthPoint's land-
  development application (NewsBytes Oct 5 2026), the Jun 2026 six-month data-center pause, and the Feb 2026 DEP hearing. None
  give the Dec 7 2026 vote outcome. County data-center votes in December (Cochise AZ, Dec 10) are not near our assets. No new
  local or state decision for our names dated after Dec 14.
- Written: this entry only. Price files linked; no test, 0 variants.
- DATA REQUESTS FOR THE VM (still open): Hazle Township Dec 7 2026 minutes (Project Hazelnut); ERCOT's Dec 16 Batch Zero schedule
  filing (Project 59142) and PUCT Dec 17 minutes; Project 59999 filings; FERC eLibrary EL27-21 issuances Dec 7-20 and EL26-67
  answers; Calvert County BOCC agendas Dec 2026-Feb 2027; EDGAR SC 13D/13G Dec 1-20 (any 13G/A on our names); USAspending DOE
  awards to our names Dec 1-20; CourtListener NuScale securities docket (lead-plaintiff deadline Jan 11); LDA Q4 LD-2s after Jan 20.
- Next run: thread 2 (regulators and dockets). First check: Dec 21 EL27-11 comments, Dec 22 PJM BRA results, PUCT Dec 17
  outcome, Piketon lease (Dec 31), NuScale lead-plaintiff deadline Jan 11.

## 2026-12-21 04:50 ET, thread 2 (regulators and dockets): Texas restart confirmed; DOE stay-open orders lose again in court
- Texas: ERCOT's own Dec 17 slides (read) say energization "resumes for Large Loads classified as Base Load", "Starting now", checked
  project by project: 208 projects, ~73 GW requested (slide 6 says 204 / 66.4 GW). 136 studied loads (~107 GW) wait for the Oct 8
  2027 report. No PUC vote on it found, no Vistra/NRG/Constellation project named. Dec 17: VST +4.0%, NRG +2.2%, TLN +3.8%, SPY +3.3%,
  so no Texas-specific move. The "unverified" wording in the desk facts and map is replaced.
- New to the desk: D.C. Circuit voided DOE's first Campbell 202(c) order (Sep 11) and refused rehearing Dec 4. DOE keeps issuing new
  ones; Constellation's Eddystone 3-4 (760 MW, PJM) runs to Feb 18 2027 (headlines only). DOE's May 2026 order says the units are not
  capacity resources, so no PJM auction effect.
- FERC Dec 17: only the co-location order (EL25-49-003, on file) touches our names; EL27-11, EL27-21, ER27-531 not acted on; the
  order leaves ER27-531 and ER27-520 to "subsequent order(s)". EL27-11 comments (due today) not readable yet.
- Lead, one source, not in the facts: TDWorld (Dec 18) mentions a PUC draft, Project 58847, that would require PUC certification for
  computing loads of 25 MW and up.
- Written: 2 desk facts updated, 1 new event fact (202(c), expires 2027-03-31); map.json: ERCOT entry, new DOE/D.C. Circuit entry, two
  Dec 17 decisions closed, Feb 18 and ~Mar 4 2027 added. Verdict: context, no trade signal. Price files linked; no test, 0 variants.
- Couldn't read: voltgridnews.com and lexology.com (site errors).
- DATA REQUESTS FOR THE VM (still open): DOE's current Eddystone order (Nov 2026) and any Dec 18 renewal for Schahfer/Culley; PUC Project
  58847 draft; ERCOT market notice on base-load energization; PUCT Dec 17 minutes; Hazle Township Dec 7 minutes; Project 59999 filings;
  FERC eLibrary EL27-11 comments (Dec 21), EL27-21 issuances, EL26-67 answers; Calvert County BOCC agendas Dec 2026-Feb 2027; EDGAR
  SC 13D/13G Dec 1-21; USAspending DOE awards to our names Dec 1-21; CourtListener NuScale docket (lead-plaintiff deadline Jan 11);
  LDA Q4 LD-2s after Jan 20.
- Next run: thread 3 (political money and lobbying). First check: EL27-11 comments (who sided with Exelon), Dec 22 PJM BRA results,
  Piketon lease (Dec 31), Project 58847, NuScale lead-plaintiff deadline Jan 11.
