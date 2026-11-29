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
