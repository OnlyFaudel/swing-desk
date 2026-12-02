"""Hunter, index_change card pass 3 (2026-12-02 ET morning run): MSCI quarterly-review changes for our names.
Dates are the first session after MSCI's announcement (MSCI posts review results after the US close; the hour is not
printed on the lists). No returns typed (the VM computes them). Re-runnable: skips rows already present."""
import json
P = "research/hunt/events.json"
FOR = "thin_card-02c729a484"
FOUND = "2026-12-02 09:40"
U25M = "https://www.msci.com/eqb/us/MSCI_May25_USPublicList.pdf"
U25N = "https://app2.msci.com/eqb/us/MSCI_Nov25_USPublicList.pdf"
S25N = "https://app2.msci.com/eqb/gimi/smallcap/MSCI_Nov25_SCPublicList.pdf"
T26M = "https://app2.msci.com/eqb/gimi/stdindex/MSCI_May26_STPublicList.pdf"
S26M = "https://app2.msci.com/eqb/gimi/smallcap/MSCI_May26_SCPublicList.pdf"
S26N = "https://www.msci.com/eqb/gimi/smallcap/MSCI_Nov26_SCPublicList.pdf"
rows = [
 dict(ticker="BWXT", date="2025-05-14", type="index_addition", subtype="migration_up",
      title="BWX Technologies moves up from the MSCI US Small Cap 1750 to the MSCI US Prime Market 750 (May 2025 review, effective at the close May 30, 2025)",
      url=U25M, source="MSCI US Equity Indexes May 2025 review list",
      published="2025-05-13 (Tue), MSCI review announcement ('New York, May 13, 2025'), after the US close",
      note="Prime 750 line 'BWX TECHNOLOGIES BILL HOLDINGS' (additions column); Small Cap 1750 line 'ALERUS FINANCIAL BWX TECHNOLOGIES' (deletions column). A size migration: small-cap funds sell, mid/large-cap funds buy, so the net flow is smaller than a fresh addition. BWXT is NOT on the May 2025 MSCI Global Standard list (MSCI USA unchanged). First index row for BWXT on the card."),
 dict(ticker="NNE", date="2025-05-14", type="index_addition",
      title="NANO Nuclear Energy added to the MSCI US Small Cap 1750 and MSCI US Investable Market 2500 (May 2025 review, effective at the close May 30, 2025)",
      url=U25M, source="MSCI US Equity Indexes May 2025 review list",
      published="2025-05-13 (Tue), MSCI review announcement, after the US close",
      note="'NANO NUCLEAR ENERGY' stands alone in the additions column of both sections; the column is inferred from the text layout (no paired deletion visible), so treat as likely, not certain. Practice-field name."),
 dict(ticker="OKLO", date="2025-11-06", type="index_addition", subtype="migration_up",
      title="Oklo moves up: added to the MSCI US Prime Market 750 and deleted from the MSCI US Small Cap 1750 and MSCI USA Small Cap (Nov 2025 review, effective at the close Nov 24, 2025)",
      url=U25N, source="MSCI US Equity Indexes and Global Small Cap Nov 2025 review lists",
      published="2025-11-05 (Wed), MSCI review announcement ('New York, November 05, 2025'), after the US close",
      note="Lines: Prime 750 'OKLO A KBR' (Oklo added, KBR deleted); US Small Cap 1750 'VOYA FINANCIAL OKLO A' (Oklo deleted); Global Small Cap USA 'MOLINA HEALTHCARE OKLO A' (Oklo deleted), " + S25N + ". Leaving MSCI USA Small Cap implies a move into the MSCI USA Standard index (the Nov 2025 Standard list itself was not read; the May 2026 Standard list deletes OKLO, which fits). Practice-field name."),
 dict(ticker="ASPI", date="2025-11-06", type="index_addition",
      title="ASP Isotopes added to the MSCI USA Small Cap, MSCI US Small Cap 1750 and MSCI US Investable Market 2500 (Nov 2025 review, effective at the close Nov 24, 2025)",
      url=S25N, source="MSCI Global Small Cap and US Equity Indexes Nov 2025 review lists",
      published="2025-11-05 (Wed), MSCI review announcement, after the US close",
      note="Global Small Cap USA line 'ASP ISOTOPES COMFORT SYSTEMS USA' (ASPI added). US lists: " + U25N + " (IMI 2500 addition clear; the Small Cap 1750 column is inferred from layout). Practice-field name."),
 dict(ticker="URG", date="2025-11-06", type="index_removal",
      title="Ur-Energy deleted from the MSCI US Small Cap 1750 and MSCI US Investable Market 2500 (Nov 2025 review, effective at the close Nov 24, 2025)",
      url=U25N, source="MSCI US Equity Indexes Nov 2025 review list",
      published="2025-11-05 (Wed), MSCI review announcement, after the US close",
      note="Lines: 'SMARTSTOP SELF STOR REIT UR-ENERGY(US)' (Small Cap 1750) and 'UNITED STATES ANTIMONY UR-ENERGY(US)' (IMI 2500); Ur-Energy in the deletions column. Not on the MSCI US Micro Cap list. Practice-field name."),
 dict(ticker="OKLO", date="2026-05-13", type="index_removal", subtype="migration_down",
      title="Oklo moves down: deleted from the MSCI USA (Standard) index and added to the MSCI USA Small Cap (May 2026 review, effective at the close May 29, 2026)",
      url=T26M, source="MSCI Global Standard and Global Small Cap May 2026 review lists",
      published="2026-05-12 (Tue), MSCI review announcement ('Geneva, May 12, 2026'), after the US close",
      note="Standard list: 'OKLO A' in the MSCI USA deletions column. Small Cap list " + S26M + ": 'OKLO A' in the MSCI USA additions column (inferred from layout; the section's counts, 63 added and 31 deleted, match). Not on the May 2026 MSCI US Equity (Prime 750 etc.) list. A size migration down: standard-index funds sell more than small-cap funds buy. Practice-field name."),
 dict(ticker="UROY", date="2026-11-12", type="index_addition",
      title="Uranium Royalty added to the MSCI USA Small Cap (Nov 2026 review, effective at the close Nov 30, 2026)",
      url=S26N, source="MSCI Global Small Cap Nov 2026 review list",
      published="2026-11-11 (Wed), MSCI review announcement ('Geneva, November 11, 2026'), after the US close",
      note="Line 'URANIUM ROYALTY THREDUP A' (Uranium Royalty in the additions column, ThredUp deleted). Same week as UROY's Russell 3000 addition (2026-11-16 row), so the two events overlap in any window over 2 sessions. Same list deletes Deep Yellow (Australia) and Yellow Cake (UK) from small cap; neither is in our price data. Practice-field name."),
]
e = json.load(open(P))
have = {(x.get("card"), x.get("ticker"), x.get("date"), x.get("type")) for x in e}
n = 0
for r in rows:
    k = ("index_change", r["ticker"], r["date"], r["type"])
    if k in have: continue
    row = {"for": FOR, "card": "index_change", **r, "found_at": FOUND}
    row = {k2: row[k2] for k2 in ["for", "card", "type", "subtype", "ticker", "date", "title", "url", "source", "published", "found_at", "note"] if k2 in row}
    e.append(row); n += 1
json.dump(e, open(P, "w"), indent=1)
print("added", n, "rows; events.json now", len(e))
