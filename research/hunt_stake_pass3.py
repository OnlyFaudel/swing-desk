"""Hunter: stake_disclosed card, pass 3 (BWXT, UEC, UUUU, CEG: the four thinnest core names on this card).
Appends dated Schedule 13G filings to research/hunt/events.json. Dates only; the VM computes the moves.
Each date is the filing's signature date (no document prints its EDGAR acceptance time); the VM should
read the acceptance time from the accession number in the URL and move a row to the next session if
EDGAR accepted it after 16:00 ET. One row per stock and day (two same-day Vanguard filings share a row)."""
import json

FOR = "thin_card-f648a97056"
FOUND = "2026-12-06 07:15"
SIG = " (signature date; acceptance time not shown)"
A = "https://www.sec.gov/Archives/edgar/data/"
PASSIVE = "Passive 13d-1(b) filing by an index or mutual-fund manager; a calendar event more than news."

rows = [
 # ticker, date, title, url, source, note
 ("BWXT", "2017-01-30", "BlackRock 13G on BWX Technologies: 5.1% (5,022,720 shares) as of Dec 31 2016",
  A + "0001486957/000021545717002192/bwx.technologies.inc.txt", "SEC SC 13G",
  PASSIVE + " First filing (no amendment number)."),
 ("BWXT", "2017-08-10", "T. Rowe Price Associates 13G on BWX Technologies: 11.1% (10,998,742 shares) as of Jul 31 2017",
  A + "0001486957/000008025517001349/bwxt13gjul17.htm", "SEC SC 13G",
  "Passive 13d-1(b), but an active stock-picker crossing 10% (a 10% crossing is filed within 10 days of the month end, "
  "which is why this one is dated August and not February). The largest single-holder line found for BWXT."),
 ("BWXT", "2018-01-31", "BlackRock 13G on BWX Technologies: 5.7% (5,685,315 shares) as of Dec 31 2017",
  A + "0001486957/000021545718004683/us05605h1005_013118.txt", "SEC SC 13G", PASSIVE + " Annual year-end filing."),
 ("BWXT", "2018-02-07", "Capital Research Global Investors 13G on BWX Technologies: 5.9% (5,923,172 shares) as of Dec 29 2017",
  A + "0001486957/000142284818000280/edgbwxt.txt", "SEC SC 13G",
  "Passive 13d-1(b); an active manager (Capital Group) newly over 5%. First filing (no amendment number)."),
 ("BWXT", "2022-02-04", "BlackRock 13G on BWX Technologies: 5.3% (4,890,010 shares) as of Dec 31 2021",
  A + "1486957/000083423722007336/us05605h1005_020422.txt", "SEC SC 13G",
  PASSIVE + " Filed as a new 13G (no amendment number), so BlackRock had dropped under 5% in between."),
 ("BWXT", "2026-04-29", "Vanguard's two new reporting units file 13Gs on BWX Technologies: Vanguard Portfolio Management 5.35% "
  "(4,905,748 shares) and Vanguard Capital Management 5.21% (4,782,142 shares), both as of Mar 31 2026",
  A + "0001486957/000210012126000157/primary_doc.xml", "SEC SCHEDULE 13G (two filings, same day)",
  "Looks mechanical (my reading, not stated in the filings): two Vanguard units with new filer numbers each filed a fresh 13G, and the "
  "same day brought Vanguard 13Gs on UUUU and CEG (and on VST on Apr 28, already on file). Probably not a change in what the "
  "funds own. Second filing: "
  + A + "0001486957/000210011926000217/primary_doc.xml"),
 ("UEC", "2017-08-18", "Pacific Road (Reno Creek sellers) 13G on Uranium Energy: 12.52% (20,498,803 shares, including warrants) "
  "as of Aug 9 2017", A + "0001334933/000114420417044114/v473496_sc13g.htm", "SEC SC 13G",
  "13d-1(c), not an index fund: the private-equity funds UEC paid in shares and warrants for Reno Creek (deal announced May 9 "
  "2017, see the acquisition card; this filing's event date is Aug 9 2017, closing date not checked). The percentage counts warrant "
  "shares. The thing to watch after a filing like this is the holder selling down."),
 ("UEC", "2018-01-31", "BlackRock 13G on Uranium Energy: 5.2% (8,148,427 shares) as of Dec 31 2017",
  A + "0001334933/000021545718004593/us9168961038_013118.txt", "SEC SC 13G", PASSIVE + " First filing (no amendment number)."),
 ("UUUU", "2017-02-23", "Mestena, LLC 13G on Energy Fuels: 6.5% (4,303,032 shares) as of Dec 31 2016",
  A + "0001385849/000169925117000001/mestena13g.htm", "SEC SC 13G",
  "13d-1(d), a family mineral holding company, not a fund. The filing does not say how the shares were acquired (not checked "
  "here whether they are the shares Energy Fuels issued for the Alta Mesa property in 2016). A possible seller, like Pacific Road at UEC."),
 ("UUUU", "2020-02-06", "BlackRock 13G on Energy Fuels: 5.0% (5,008,136 shares) as of Dec 31 2019",
  A + "1385849/000083423720008197/ca2926717083_020620.txt", "SEC SC 13G", PASSIVE + " First filing; just at the line."),
 ("UUUU", "2021-02-02", "BlackRock 13G on Energy Fuels: 5.2% (7,045,543 shares) as of Dec 31 2020",
  A + "1385849/000083423721006903/ca2926717083_020221.txt", "SEC SC 13G", PASSIVE + " Annual year-end filing."),
 ("UUUU", "2026-02-13", "Van Eck Associates (NLR) 13G on Energy Fuels: 5.17% (12,251,167 shares) as of Dec 31 2025",
  A + "0001385849/000086917826000007/primary_doc.xml", "SEC SCHEDULE 13G",
  PASSIVE + " ETF holder (VanEck's uranium and nuclear fund) crossing 5% as the fund grew."),
 ("UUUU", "2026-02-17", "Global X Management (URA) 13G on Energy Fuels: 5.75% (13,635,299 shares) as of Dec 31 2025",
  A + "0001385849/000090514826000907/primary_doc.xml", "SEC SCHEDULE 13G",
  PASSIVE + " ETF holder; the May 18 2026 row (6.83% as of Mar 31) is the next filing in this series. Feb 16 2026 was a market holiday."),
 ("UUUU", "2026-04-29", "Vanguard Capital Management 13G on Energy Fuels: 7.31% (17,675,625 shares) as of Mar 31 2026",
  A + "0001385849/000210011926000058/primary_doc.xml", "SEC SCHEDULE 13G",
  "Looks mechanical (my reading): part of Vanguard's Apr 28-29 2026 batch of fresh 13Gs from two units with new filer numbers (same day as BWXT and CEG)."),
 ("CEG", "2022-03-09", "Vanguard Group 13G on Constellation Energy: 12.05% (39,346,890 shares) as of Feb 28 2022",
  A + "1868275/000110465922031855/tv0006-constellationenergyco.htm", "SEC SC 13G",
  PASSIVE + " First holder filing after the Feb 2 2022 spin-off from Exelon; over 10%, so filed within 10 days of the month end."),
 ("CEG", "2023-02-07", "BlackRock 13G on Constellation Energy: 7.6% (24,968,484 shares) as of Dec 31 2022",
  A + "1868275/000130655023008327/us21037t1097_020723.txt", "SEC SC 13G", PASSIVE + " First year-end filing after the spin-off."),
 ("CEG", "2023-02-09", "FMR (Fidelity) 13G on Constellation Energy: 7.614% (24,872,706 shares), year-end 2022 filing",
  A + "1868275/000031506623001497/filing.txt", "SEC SC 13G",
  "Passive 13d-1(b); an active manager. The document prints no event date (its joint-filing agreement is dated Dec 30 2022)."),
 ("CEG", "2023-02-14", "Capital International Investors 13G on Constellation Energy: 7.5% (24,465,202 shares) as of Dec 30 2022",
  A + "1868275/000156223023000028/SEC13G_Filing.htm", "SEC SC 13G",
  "Passive 13d-1(b); an active manager (Capital Group). Deadline-day filing: check the acceptance time. The Feb 17 2026 row "
  "(5.5%) is a later filing in this series, so Capital cut its stake between the two."),
 ("CEG", "2024-02-14", "T. Rowe Price Associates 13G on Constellation Energy: 6.1% (19,391,588 shares) as of Dec 31 2023",
  A + "1868275/000008025524000776/ceg13gdec23.txt", "SEC SC 13G",
  "Passive 13d-1(b); an active manager newly over 5% (no amendment number). Deadline-day filing: check the acceptance time."),
 ("CEG", "2026-04-29", "Vanguard Capital Management 13G on Constellation Energy: 6.39% (23,174,480 shares) as of Mar 31 2026",
  A + "0001868275/000210011926000298/primary_doc.xml", "SEC SCHEDULE 13G",
  "Looks mechanical (my reading): part of Vanguard's Apr 28-29 2026 batch of fresh 13Gs from two units with new filer numbers (same day as BWXT and UUUU)."),
]

path = "research/hunt/events.json"
ev = json.load(open(path))
have = {(x["card"], x["ticker"], x["date"]) for x in ev}
added = 0
for t, d, title, url, src, note in rows:
    if ("stake_disclosed", t, d) in have:
        continue
    ev.append({"for": FOR, "card": "stake_disclosed", "ticker": t, "date": d, "title": title, "url": url,
               "source": src, "published": d + SIG, "found_at": FOUND, "note": note})
    added += 1
json.dump(ev, open(path, "w"), indent=1)
print("added", added, "total", len(ev))
