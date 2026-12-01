"""Hunter, thin_card-a6ef5c253e (Yellow Cake raises and purchases), pass 1, 2026-12-01.

Writes one research/hunt/events.json entry per stock and first-public date for each Yellow Cake plc placing launch or
uranium purchase found in its own releases (RNS, yellowcakeplc.com) and trade press. Deliveries of uranium already bought,
quarterly NAV updates, buybacks and the June 2020 uranium SALE are left out (not raises or purchases; the sale points the
other way). Yellow Cake news is sector news, so every core stock gets the date; the four power names are kept as a
control (no direct channel). A stock is skipped on dates its official daily prices are filler (TLN before its Jul 2024
Nasdaq listing is a flat $14 with zero volume) or don't exist yet (CEG before Feb 2022). Never types returns: the VM
computes them.

London RNS times: 07:00 London is before the US open; launches after the London close (16:30-17:30 London, 11:30-12:30
ET) land while the US market is open, so the first-public US session is the same date either way.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "research", "hunt", "events.json")
FOR = "thin_card-a6ef5c253e"
FOUND = "2026-12-01 09:55"
FUEL = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU"]
POWER = ["BWXT", "CEG", "VST", "TLN"]
FIRST_REAL = {"CEG": "2022-02-02", "TLN": "2024-07-01"}  # official daily data: before these the rows are missing/filler

E = [
    ("2018-08-10", "Yellow Cake buys 350,000 lb U3O8 from Kazatomprom at US$23.30/lb (US$8.2m)",
     "https://www.yellowcakeplc.com/purchase-of-additional-uranium-3/", "yellowcakeplc.com release",
     "2018-08-10 (site timestamp 15:01 UTC = 11:01 ET)", "purchase", "small purchase"),
    ("2019-04-11", "Yellow Cake placing launch (raised £25.9m / US$33.9m, upsized) to buy 1.175m lb from Kazatomprom at US$25.88/lb",
     "https://www.yellowcakeplc.com/placing-announcement/", "yellowcakeplc.com release; WNN 2019-04-12",
     "2019-04-11 (site timestamp 08:40 UTC; RNS time not shown)", "raise",
     "medium confidence on the day: the RNS may have gone out after the London close on Apr 10; results Apr 12 "
     "(https://wnn.world-nuclear.org/articles/yellow-cake-announces-next-uranium-purchase)"),
    ("2021-02-25", "Yellow Cake launches placing (at least US$110m at £2.23, final ~US$140m) to buy 3.5m lb from Kazatomprom at US$28.95/lb",
     "https://www.lse.co.uk/rns/launch-announcement-50xohhcoxvpingu.html", "RNS 4172Q",
     "2021-02-25 17:12 London (12:12 ET, US market open)", "raise",
     "results 2021-02-26 (RNS 4786Q, https://www.investegate.co.uk/announcement/rns/yellow-cake--yca/results-of-placing-and-retail-offer/6485825)"),
    ("2021-03-15", "Yellow Cake exercises full US$100m 2021 Kazatomprom option (3.5m lb at US$28.95) and buys 440,000 lb more at US$27.34",
     "https://otp.investis.com/clients/uk/yellow_cake/rns/regulatory-story.aspx?cid=2392&newsid=1460847", "RNS 1878S",
     "2021-03-15 (RNS time not shown; Yellow Cake purchase RNSs go out at 07:00 London)", "purchase",
     "the Kazatomprom part was flagged at the Feb 25 launch; the 440k lb market purchase was new"),
    ("2021-05-11", "Yellow Cake buys 343,053 lb U3O8 in the market at US$29.15/lb (US$10m)",
     "https://www.yellowcakeplc.com/purchase-of-additional-uranium/", "yellowcakeplc.com release",
     "2021-05-11 (site timestamp 11:46 UTC = 07:46 ET)", "purchase", "small market purchase"),
    ("2021-06-16", "Yellow Cake launches placing (up to 25m shares at £2.50, ~£62.5m) to buy 1-2m lb from Kazatomprom at US$32.23/lb",
     "https://www.yellowcakeplc.com/wp-content/uploads/2021/06/Proposed-Purchase-of-Uranium-and-Placing-of-New-Ordinary-Shares.pdf",
     "Yellow Cake launch announcement (PDF); Alliance News brief 16:42 UTC",
     "2021-06-16 after the London close (Alliance brief 16:42 UTC = 12:42 ET, US market open)", "raise",
     "https://www.morningstar.co.uk/uk/news/AN_1623861778211064700/in-brief-yellow-cake-to-raise-funds-for-purchase-of-uranium.aspx"),
    ("2021-08-27", "Yellow Cake buys 2.0m lb U3O8 from Kazatomprom at US$32.23/lb (US$64.5m)",
     "https://www.yellowcakeplc.com/purchase-of-2-million-lb-u3o8-for-us32-23-lb/", "yellowcakeplc.com release",
     "2021-08-27 (site timestamp 11:43 UTC = 07:43 ET)", "purchase", ""),
    ("2021-10-26", "Yellow Cake launches ~US$150m placing to buy ~3m lb (1m lb Kazatomprom at US$47.58, up to 2m lb Curzon at US$46.32)",
     "https://www.yellowcakeplc.com/wp-content/uploads/2021/10/Proposed-Purchase-of-Uranium-and-Placing.pdf",
     "Yellow Cake launch announcement (PDF); WNN 2021-10-27",
     "2021-10-26 (RNS time not shown; either 07:00 or after the London close, both inside the Oct 26 US session)", "raise",
     "https://wnn.world-nuclear.org/articles/yellow-cake-to-make-additional-uranium-purchases"),
    ("2023-02-02", "Yellow Cake launches ~US$50m (£40.4m) placing at £4.12 to fund 2022 Kazatomprom option at US$48.90/lb",
     "https://otp.tools.investis.com/clients/uk/yellow_cake/rns/regulatory-story.aspx?cid=2392&newsid=1665962", "RNS 7951O",
     "2023-02-02 (time not shown; results went out 2023-02-03 07:00 London)", "raise", "upsized to ~£62m by the close"),
    ("2023-02-09", "Yellow Cake exercises 2022 Kazatomprom option: 1.35m lb U3O8 at US$48.90/lb",
     "https://www.lse.co.uk/rns/YCA/exercise-of-kazatomprom-2022-option-cmku7gjoxjw48bu.html", "RNS",
     "2023-02-09 07:00 London (02:00 ET)", "purchase", "flagged at the Feb 2 launch"),
    ("2023-09-27", "Yellow Cake launches up-to-US$125m placing at £5.50 to buy ~1.5m lb under 2023 Kazatomprom option at US$65.50/lb",
     "https://www.investegate.co.uk/announcement/rns/yellow-cake--yca/proposed-purchase-of-uranium-and-placing/7782053", "RNS",
     "2023-09-27 (time not shown; Alliance brief 2023-09-28 05:58 UTC)", "raise",
     "medium confidence on the time: if released after 21:00 London the first US session would be Sep 28"),
    ("2025-09-24", "Yellow Cake launches US$125m placing at £5.64 (upsized to US$175m) to buy 1.33m lb from Kazatomprom at US$75.08/lb",
     "https://www.investegate.co.uk/announcement/rns/yellow-cake--yca/proposed-uranium-purchase-and-new-share-placing/9127425",
     "RNS; results RNS 6966A same day",
     "2025-09-24 (launch and results both dated Sep 24 London; Alliance story 08:23 UTC)", "raise",
     "the desk's archive dates this 2025-09-25 (the press follow-up), a day late"),
    ("2026-02-11", "Yellow Cake launches placing (min US$75m, raised US$110m at £6.29) for the 2026 Kazatomprom option and more U3O8",
     "https://www.investegate.co.uk/announcement/rns/yellow-cake--yca/results-of-placing/9426825",
     "results RNS (gives the launch time)", "2026-02-11 17:29 London (12:29 ET, US market open)", "raise",
     "results 2026-02-12"),
    ("2026-03-17", "Yellow Cake elects 1,160,766 lb from Kazatomprom at US$86.15/lb (US$100m, 2026 option) plus 100,000 lb more",
     "https://www.ticker.app/lse/YCA/rns/2026-03-17/Delivery-and-Additional-Purchase-of-Uranium/8611W", "RNS 8611W",
     "2026-03-17 07:00 London (03:00 ET)", "purchase",
     "same release reports delivery of the 2025 option's 1,331,912 lb; https://www.investegate.co.uk/announcement/rns/yellow-cake--yca/delivery-and-additional-purchase-of-uranium/9477019"),
]


def main():
    ev = json.load(open(PATH))
    have = {(e.get("ticker"), e.get("date"), e.get("card")) for e in ev}
    added = 0
    for date, title, url, source, published, kind, note in E:
        for t in FUEL + POWER:
            if date < FIRST_REAL.get(t, "0000"):
                continue
            if (t, date, "yellow_cake") in have:
                continue
            n = f"{kind}; sector event (Yellow Cake buys physical U3O8)"
            if t in POWER:
                n += "; power name kept as a control, no direct channel"
            if note:
                n += "; " + note
            ev.append({"for": FOR, "card": "yellow_cake", "ticker": t, "date": date, "title": title, "url": url,
                       "source": source, "published": published, "found_at": FOUND, "note": n})
            added += 1
    json.dump(ev, open(PATH, "w"), indent=1)
    print("added", added, "dates", len(E))


if __name__ == "__main__":
    main()
