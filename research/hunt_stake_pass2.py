"""Hunter: stake_disclosed card, pass 2 (CCJ, DNN, VST had no real 13D/13G example).
Appends dated 13G filings to research/hunt/events.json. Dates only; the VM computes the moves.
Each date is the filing's signature date (EDGAR acceptance time not shown on the document);
the VM should check the acceptance time from the accession number and move the row to the
next session if EDGAR accepted it after 16:00 ET."""
import json

FOR = "thin_card-f648a97056"
FOUND = "2026-12-01 12:25"
SIG = " (signature date; acceptance time not shown)"

rows = [
 # ticker, date, title, url, source, note
 ("CCJ", "2019-02-08", "Beutel, Goodman & Co. 13G on Cameco: 5.41% (21,415,858 shares) as of Dec 31 2018",
  "https://www.sec.gov/Archives/edgar/data/1009001/000136197419000003/cameco_13g_dec2018.txt", "SEC SC 13G",
  "Passive 13d-1(b) Canadian value manager; annual year-end filing, a calendar event more than news."),
 ("CCJ", "2021-02-10", "Beutel, Goodman & Co. 13G on Cameco: 5.26% (20,861,650 shares) as of Dec 31 2020",
  "https://www.sec.gov/Archives/edgar/data/1009001/000136197421000004/cameco_13g_dec2020.txt", "SEC SC 13G",
  "Passive 13d-1(b); holding slightly down from the 2018 filing. Annual year-end filing."),
 ("CCJ", "2026-07-27", "BlackRock 13G on Cameco: 5.02% (21,875,115 shares) as of Jun 30 2026",
  "https://www.sec.gov/Archives/edgar/data/0001009001/000201238326002143/primary_doc.xml", "SEC SCHEDULE 13G",
  "Passive 13d-1(b), index/ETF holder crossing 5% after a quarter end; just over the line."),
 ("DNN", "2017-01-19", "Beutel, Goodman & Co. 13G on Denison: 5.49% (29,291,500 shares) as of Dec 31 2016",
  "https://www.sec.gov/Archives/edgar/data/0001063259/000136197417000006/denison_13g_dec2016.txt", "SEC SC 13G",
  "Passive 13d-1(b) value manager; original filing (no amendment number)."),
 ("DNN", "2022-03-31", "MMCAP (MM Asset Management) 13G on Denison: 6.73% incl. warrants (24.9M shares + 32.1M warrants)",
  "https://www.sec.gov/Archives/edgar/data/1063259/000106299322009103/formsc13g.htm", "SEC SC 13G",
  "13d-1(c) passive investor (hedge fund); the percent counts warrant shares, so the common stake alone is ~3%. Event date blank on the form."),
 ("DNN", "2023-02-14", "Global X (URA) 13G on Denison: 5.08% (41,830,968 shares) as of Dec 31 2022",
  "https://www.sec.gov/Archives/edgar/data/1063259/000143235423000016/sc13g-uradenisonminescorp.htm", "SEC SC 13G",
  "Passive 13d-1(b); the uranium ETF crossing 5% because of fund size. Feb 14 deadline filing, often after the close."),
 ("DNN", "2024-02-14", "Global X (URA) annual 13G on Denison: 5.12% (45,632,450 shares) as of Dec 31 2023",
  "https://www.sec.gov/Archives/edgar/data/1063259/000143235424000022/annualsc13g-uradenisonmine.htm", "SEC SC 13G",
  "Annual repeat of the 2023 filing; same holder, little new information."),
 ("DNN", "2025-08-14", "VanEck 13G on Denison: 5.99% (53,746,220 shares) as of Jun 30 2025",
  "https://www.sec.gov/Archives/edgar/data/0001063259/000086917825000062/primary_doc.xml", "SEC SCHEDULE 13G",
  "Passive 13d-1(b); mostly the VanEck Uranium and Nuclear ETF (NLR). Aug 14 deadline filing."),
 ("DNN", "2025-11-12", "VanEck 13G/A on Denison: 7.04% (63,183,060 shares) as of Sep 30 2025",
  "https://www.sec.gov/Archives/edgar/data/0001063259/000086917825000081/primary_doc.xml", "SEC SCHEDULE 13G",
  "NLR holds 51,140,983 of these. Holding up from 5.99%. A later Amendment No. 2 (8.51%, 76,290,047 shares, as of Dec 31 2025; accession 0000869178-26-000004) prints no signature date, so it is left for the VM to date from EDGAR."),
 ("VST", "2018-01-16", "Qatar Investment Authority / Seismic Holding 13G on Vistra: 5.34% (22,880,381 shares)",
  "https://www.sec.gov/Archives/edgar/data/0001692819/000090342318000022/qatar13g.htm", "SEC SC 13G",
  "13d-1(c) sovereign fund, passive certification. The cover prints event date 'December 31, 2018', which conflicts with the Jan 16 2018 signature and the 2018 accession number; read as a typo for 2017."),
 ("VST", "2018-02-07", "Vanguard 13G on Vistra: 5.18% (22,197,359 shares) as of Dec 31 2017",
  "https://www.sec.gov/Archives/edgar/data/0001692819/000093247118004086/vistraenergycorp.htm", "SEC SC 13G",
  "Passive index holder; first Vanguard 13G after the 2017 listing. Annual filing, calendar event."),
 ("VST", "2022-03-07", "Qatar Investment Authority 13G on Vistra: 5.10% (22,890,145 shares) as of Feb 25 2022",
  "https://www.sec.gov/Archives/edgar/data/1692819/000114036122008105/brhc10034881_sc13g.htm", "SEC SC 13G",
  "13d-1(c); Item 10 reads 'Not Applicable'. Share count barely changed from 2018 (22.88M -> 22.89M) on a larger base (448.8M vs 428.3M shares); the filing does not say why a fresh original 13G was needed."),
 ("VST", "2025-08-05", "Qatar Investment Authority / Seismic Holding 13G/A on Vistra: 5.5% (18,675,188 shares) as of Jun 30 2025",
  "https://www.sec.gov/Archives/edgar/data/0001692819/000144144925000007/primary_doc.xml", "SEC SCHEDULE 13G",
  "QIA cut from 22.89M to 18.68M shares between Feb 2022 and Jun 2025; 5.5% implies a share base near 340M (vs 448.8M in 2022), so Vistra's smaller share count kept it over 5%. Sale timing not shown in the filing."),
 ("VST", "2026-04-28", "Vanguard Portfolio Management 13G on Vistra: 5.01% (16,991,032 shares) as of Mar 31 2026",
  "https://www.sec.gov/Archives/edgar/data/0001692819/000210012126000044/primary_doc.xml", "SEC SCHEDULE 13G",
  "Passive; filed by Vanguard Portfolio Management (a separate filer CIK from The Vanguard Group), just over 5%. Administrative, not news."),
 ("VST", "2026-08-07", "State Street 13G on Vistra: 5.0% (16,867,244 shares) as of Jun 30 2026",
  "https://www.sec.gov/Archives/edgar/data/0001692819/000009375126000559/primary_doc.xml", "SEC SCHEDULE 13G",
  "Passive index holder at exactly 5%. Administrative, not news."),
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
