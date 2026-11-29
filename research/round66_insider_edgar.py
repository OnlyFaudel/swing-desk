"""Round 66 (Creator, thread 1: insiders): every open-market insider purchase and sale in our universe, 2006-2026,
from the SEC's official Insider Transactions Data Sets (quarterly Form 3/4/5 bulk files, structured from the XML).

Source: https://www.sec.gov/data-research/sec-markets-data/insider-transactions-data-sets  (one zip per quarter)
Download once into /tmp/f345 (about 900 MB, 90 s):
  curl the page, take every *_form345.zip link, fetch with a User-Agent that names you and an email (SEC rule).
Universe: research/round64_data.py DAILY list (85 stocks), mapped to CIK via https://www.sec.gov/files/company_tickers.json
(saved as /tmp/f345/ciks.json). CCJ, NXE, DNN, TECK, RIO, BHP, TSM are foreign private issuers: their insiders report
on SEDI/abroad, NOT on SEC Form 4, so they never appear here.

Output: research/insider_trades_edgar.csv.gz: every Form 4 open-market purchase (code P) plus officer/director sales (S) >= $10k,
with the FILING date (the first day the public could know). Amendments (4/A) are dropped to avoid double counts.

No look-ahead: the data sets carry the filing DATE but not the acceptance time, and a Form 4 accepted after 4 pm only
shows up that evening. So event studies here act at the close of the trading day AFTER the filing date.
"""
import glob, io, json, os, zipfile
import pandas as pd

CIKS = json.load(open("/tmp/f345/ciks.json"))
C2T = {int(v): k for k, v in CIKS.items()}
OUT = os.path.join(os.path.dirname(__file__), "insider_trades_edgar.csv.gz")


def read(z, name, cols):
    with z.open(name) as f:
        return pd.read_csv(io.TextIOWrapper(f, "utf-8", errors="replace"), sep="\t", usecols=cols, dtype=str,
                           quoting=3, on_bad_lines="skip")


rows = []
for path in sorted(glob.glob("/tmp/f345/*_form345.zip")):
    z = zipfile.ZipFile(path)
    sub = read(z, "SUBMISSION.tsv", ["ACCESSION_NUMBER", "FILING_DATE", "DOCUMENT_TYPE", "ISSUERCIK", "ISSUERTRADINGSYMBOL"])
    sub = sub[sub.DOCUMENT_TYPE.eq("4")]
    sub["cik"] = pd.to_numeric(sub.ISSUERCIK, errors="coerce")
    sub = sub[sub.cik.isin(C2T)]
    if sub.empty:
        continue
    tr = read(z, "NONDERIV_TRANS.tsv", ["ACCESSION_NUMBER", "TRANS_DATE", "TRANS_CODE", "TRANS_SHARES",
                                         "TRANS_PRICEPERSHARE", "TRANS_ACQUIRED_DISP_CD", "SHRS_OWND_FOLWNG_TRANS",
                                         "DIRECT_INDIRECT_OWNERSHIP"])
    tr = tr[tr.TRANS_CODE.isin(["P", "S"]) & tr.ACCESSION_NUMBER.isin(sub.ACCESSION_NUMBER)]
    ow = read(z, "REPORTINGOWNER.tsv", ["ACCESSION_NUMBER", "RPTOWNERCIK", "RPTOWNERNAME", "RPTOWNER_RELATIONSHIP",
                                        "RPTOWNER_TITLE"])
    ow = ow[ow.ACCESSION_NUMBER.isin(sub.ACCESSION_NUMBER)].drop_duplicates("ACCESSION_NUMBER")
    df = tr.merge(sub, on="ACCESSION_NUMBER").merge(ow, on="ACCESSION_NUMBER", how="left")
    rows.append(df)
    print(os.path.basename(path), len(df))

D = pd.concat(rows, ignore_index=True)
D["ticker"] = D.cik.map(C2T)
D["filed"] = pd.to_datetime(D.FILING_DATE, format="%d-%b-%Y", errors="coerce")
D["traded"] = pd.to_datetime(D.TRANS_DATE, format="%d-%b-%Y", errors="coerce")
D["shares"] = pd.to_numeric(D.TRANS_SHARES, errors="coerce")
D["price"] = pd.to_numeric(D.TRANS_PRICEPERSHARE, errors="coerce")
D["usd"] = D.shares * D.price
D["owned_after"] = pd.to_numeric(D.SHRS_OWND_FOLWNG_TRANS, errors="coerce")
rel = D.RPTOWNER_RELATIONSHIP.fillna("")
D["officer"] = rel.str.contains("Officer")
D["director"] = rel.str.contains("Director")
D["ten_pct"] = rel.str.contains("TenPercent")
keep = ["ticker", "filed", "traded", "TRANS_CODE", "shares", "price", "usd", "owned_after", "RPTOWNERCIK",
        "RPTOWNERNAME", "RPTOWNER_TITLE", "officer", "director", "ten_pct", "DIRECT_INDIRECT_OWNERSHIP", "ACCESSION_NUMBER"]
D = D[keep].rename(columns={"TRANS_CODE": "code", "RPTOWNERCIK": "owner_cik", "RPTOWNERNAME": "owner",
                            "RPTOWNER_TITLE": "title", "DIRECT_INDIRECT_OWNERSHIP": "direct", "ACCESSION_NUMBER": "acc"})
D = D.sort_values(["filed", "ticker"]).reset_index(drop=True)
D = D[(D.code == "P") | ((D.officer | D.director) & (D.usd >= 10_000))]
D.to_csv(OUT, index=False, compression="gzip")
print("wrote", OUT, D.shape)
print(D.groupby(["ticker", "code"]).size().unstack(fill_value=0).sort_values("P", ascending=False).head(40))
