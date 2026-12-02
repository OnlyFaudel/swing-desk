"""Hunter, index_change card pass 2 (2026-12-01 ET evening run). Appends dated index-change events.
Dates are the first session the list or release was public; no returns typed (the VM computes them)."""
import json
P = "research/hunt/events.json"
FOR = "thin_card-02c729a484"
FOUND = "2026-12-01 19:14"
rows = [
 dict(ticker="OKLO", date="2025-06-02",
      title="Oklo on FTSE Russell's Russell 3000 additions list (first on the 2025-05-30 update, not on the 2025-05-23 preliminary list); 2025 annual reconstitution effective after the close June 27, 2025",
      url="https://www.lseg.com/content/dam/ftse-russell/en_us/documents/other/ru3000-additions-20250530.pdf",
      source="FTSE Russell preliminary additions list (update)",
      published="2025-05-30 (Fri), posted after the US close",
      note="Checked: the 2025-05-23 additions list names TLN and LTBR but not OKLO, so OKLO first appears on the May 30 update -> first session Mon Jun 2. List does not say Russell 1000 vs 2000; later articles say Russell 3000 and 2000 (Simply Wall St, Jul 2025). OKLO listed via SPAC in May 2024, so de-SPAC, not an IPO addition. Russell list posting hour not printed."),
 dict(ticker="LTBR", date="2025-05-27",
      title="Lightbridge on FTSE Russell's preliminary Russell 3000 additions list (2025 annual reconstitution, effective after the close June 27, 2025); company later said Russell 2000 and 3000",
      url="https://www.lseg.com/content/dam/ftse-russell/en_us/documents/other/ru3000-additions-20250523.pdf",
      source="FTSE Russell preliminary additions list",
      published="2025-05-23 (Fri), posted after the US close",
      note="Mon May 26 2025 was Memorial Day, so first session Tue May 27 (same as the TLN row from pass 1). Practice-field name, not core."),
 dict(ticker="NNE", date="2024-09-10",
      title="NANO Nuclear Energy selected for the Russell 3000 (quarterly IPO additions), effective September 23, 2024",
      url="https://www.tipranks.com/news/the-fly/nano-nuclear-energy-joins-russell-3000-index",
      source="Company press release (GlobeNewswire, Sept 10 2024) via The Fly",
      published="2024-09-10 about 08:40 ET (The Fly updated_time 12:40 UTC; before the open)",
      note="Company site dates the post Sept 6 2024 and Russell's Q3 IPO list may have been public from Sept 6 after the close (first session Sept 9), so r0 on Sept 10 could be one session late; official volume jumps on Sept 10 (3.19M vs 1.16M on Sept 9), which fits the release as the day traders learned it. Release text says Russell 3000; its figure caption says Russell 2000 (conflict left as is). Also https://benzinga.com/z/40791775 and https://nanonuclearenergy.com/nano-nuclear-energy-joins-the-russell-3000-index/"),
 dict(ticker="URG", date="2026-05-26",
      title="Ur-Energy back on FTSE Russell's preliminary Russell 3000 additions list (June 2026 semi-annual reconstitution, effective after the close June 26, 2026)",
      url="https://www.lseg.com/content/dam/ftse-russell/en_us/documents/other/ru3000-additions-20260522.pdf",
      source="FTSE Russell preliminary additions list",
      published="2026-05-22 (Fri), posted after the US close (LSEG release of May 22 2026)",
      note="Mon May 25 2026 was Memorial Day, so first session Tue May 26 (official volume 15.4M vs 5.6M on May 22). URG had been on the 2025-06-13 Russell 3000 deletions list (a removal whose first-public date was not pinned, so not added). Practice-field name."),
]
ev = json.load(open(P))
have = {(e.get("card"), e["ticker"], e["date"]) for e in ev}
n = 0
for r in rows:
    if ("index_change", r["ticker"], r["date"]) in have:
        continue
    ev.append({"for": FOR, "card": "index_change", "type": "index_addition", **{k: r[k] for k in ("ticker", "date", "title", "url", "source", "published")}, "found_at": FOUND, "note": r["note"]})
    n += 1
json.dump(ev, open(P, "w"), indent=1)
print("added", n)
