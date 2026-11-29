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
