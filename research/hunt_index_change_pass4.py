"""Hunter, index_change card pass 4 (2026-12-02 ET afternoon run): S&P/TSX Composite changes for our Toronto-listed
names, plus the December 2026 S&P/TSX rebalance date (calendar). Dates are the first session after the announcement
(S&P/TSX quarterly reviews go out Friday at 17:15 ET, so the first session is the next Monday). No returns typed (the VM
computes them). Re-runnable: skips rows already present."""
import json

FOR = "thin_card-02c729a484"
FOUND = "2026-12-02 15:40"

EV = "research/hunt/events.json"
rows = [
 dict(ticker="NXE", date="2017-03-13", type="index_addition",
      title="NexGen Energy added to the S&P/TSX Composite Index (March 2017 quarterly review), effective at the open March 20, 2017",
      url="https://newswire.ca/news-releases/sp-dow-jones-indices-announces-changes-to-the-sptsx-canadian-indices-615914504.html",
      source="S&P Dow Jones Indices quarterly review (CNW release)",
      published="2017-03-10 17:15 ET (Fri, after the close), so first session Mon 2017-03-13",
      note="Same release also adds NXE to the S&P/TSX Composite High Beta Index. NexGen was later DELETED from the Composite "
           "(Sept 2019 review, already on the card) and re-added in March 2021 (already on the card), so NXE now has an "
           "add-delete-add sequence. The row was read from a fetch summary of the release table, not verbatim."),
 dict(ticker="UUUU", date="2021-12-06", type="index_addition",
      title="Energy Fuels (TSX:EFR) added to the S&P/TSX Composite Index (December 2021 quarterly review), effective before the open December 20, 2021",
      url="https://spglobal.com/spdji/en/documents/indexnews/announcements/20211203-1445683/1445683_2021-12-03compositereview-pr.pdf",
      source="S&P Dow Jones Indices quarterly review (S&P/TSX Composite)",
      published="2021-12-03 (Fri), after the close (S&P/TSX reviews are released 17:15 ET; no time on the PDF), so first session Mon 2021-12-06",
      note="Row: 'ADDED Energy Fuels Inc. (TSX:EFR) Energy Coal & Consumable Fuels'; one of 12 additions that review (mostly "
           "Canadian oil and gas). The Toronto line is the indexed one; the NYSE American line (UUUU) is what we trade, so "
           "the forced buying hits the TSX book and reaches UUUU through arbitrage. First index row for UUUU from the "
           "Canadian side."),
]

CAL = "research/hunt/calendar.json"
cal_rows = [
 dict(date="2026-12-21",
      what="S&P/TSX Composite and S&P/TSX 60 December quarterly rebalance effective before the open (S&P index changes; "
           "first rebalance under the new foreign-issuer rule; pro-forma files from Dec 4)",
      players=["S&P Dow Jones Indices"], tickers=["CCJ", "NXE", "DNN", "UUUU"],
      source="https://www.spglobal.com/spdji/en/documents/indexnews/announcements/20260911-1485202/1485202_sp-tsx-indices-foreign-issuer-results-20260911.pdf",
      confirmed=True,
      note="S&P DJI (Sept 11 2026): TSX-listed companies not domiciled or incorporated in Canada may now enter the S&P/TSX 60, "
           "Composite and SmallCap as 'foreign issuers' if they show material Canadian connections; implemented with the "
           "December 2026 rebalance, effective before the open Mon Dec 21 2026, pro-forma files Fri Dec 4. No company named. "
           "Our TSX-listed names (Cameco, NexGen, Denison, Energy Fuels) are already Canadian-incorporated, so the rule "
           "mainly matters if a US-domiciled uranium name with a TSX line is added. The December review results should "
           "come out Fri Dec 4 after the close (17:15 ET in past years); funds trade at the Fri Dec 18 close."),
]


def main():
    ev = json.load(open(EV))
    have = {(x.get("card"), x.get("ticker"), x.get("date")) for x in ev}
    n = 0
    for r in rows:
        if ("index_change", r["ticker"], r["date"]) in have:
            continue
        ev.append({"for": FOR, "card": "index_change", **r, "found_at": FOUND})
        n += 1
    json.dump(ev, open(EV, "w"), indent=1)
    cal = json.load(open(CAL))
    havec = {(x.get("date"), x.get("what")) for x in cal}
    m = 0
    for r in cal_rows:
        if (r["date"], r["what"]) in havec:
            continue
        cal.append({"for": FOR, **r, "found_at": FOUND})
        m += 1
    json.dump(cal, open(CAL, "w"), indent=1)
    print("events added", n, "calendar added", m)


if __name__ == "__main__":
    main()
