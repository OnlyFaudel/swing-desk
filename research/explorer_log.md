# Explorer log

One entry per run: time, beat, what was found, verdict, what the next run on this beat should do.

## 2026-11-29 13:39 UTC (run 1) - beat: short_interest
- Found: FINRA consolidated short interest via the official API (history only from 2017-12-29) and Reg SHO daily short-volume files (2009-08 onward, both eras). Current crowding (Nov 13 settlement, published Nov 24): NNE 44% of float, LEU 28%, OKLO 24%, SMR 23%, UUUU 23%, ASPI 22%, URG 20%; shorts at 1-year highs in OKLO, UUUU, UEC, URG, TLN (+90% in 6 weeks) and URA. Next publications Dec 9, Dec 24, Jan 12.
- Tested (round73_short_interest.py, round73_short_volume.py, round73_short_volume_check.py; 202 variants): days to cover, SI jumps, covering, 1-year-high shorts, squeeze set-ups, short-volume ratio alone and as a filter on sharp-drop rebounds. Nothing robust: SI signals flip between 2018-21 and 2022-26; the short-volume filter looked strong (t 3.6) only while counting overlapping days of the same crash and vanished as real non-overlapping live-rule trades (high-minus-low +0.9%, t 0.75).
- Verdict: rejected (desk fact) + one context fact (crowding snapshot, expires Dec 24). No patterns queued (short data isn't a Pattern Lab feature).
- Next run on this beat: an event study of activist short reports (Iceberg, Hunterbrook, Kerrisdale, others) on our names with a full list of dates, or public borrow-fee data if an official source exists; if neither yields anything, retire the beat.
