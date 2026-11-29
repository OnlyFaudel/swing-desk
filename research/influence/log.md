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
