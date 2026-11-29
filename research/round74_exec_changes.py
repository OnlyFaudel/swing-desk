"""Round 74 (Creator, thread 3: people). Do CEO / CFO departures move our stocks, and is there a tradeable drift after?

Source: SEC EDGAR (official). data.sec.gov/submissions/CIK##########.json (+ the older 'files' pages) lists every 8-K with its
item numbers and the exact acceptance time. Item 5.02 = departure/appointment of directors and principal officers.
For each 8-K with item 5.02 we fetch the primary document and classify it by sentence (the boilerplate item header is removed):
  ceo_exit  : a sentence naming the Chief Executive Officer (or President and CEO) together with resign/retire/step down/
              terminate/separate/depart/leave
  cfo_exit  : same for the Chief Financial Officer
  'abrupt'  : the exit sentence says resign/terminat/separat/'effective immediately' and NOT retire (planned retirements are
              usually announced months ahead)
Universe: research/round64_data.py DAILY list, minus foreign filers (CCJ, NXE, DNN, BHP, RIO, TECK, TSM: no 8-Ks), ETFs, and the
mega-cap tech customers (AMD, AMZN, AVGO, GOOGL, META, MSFT, NVDA, ORCL, MU). ~65 stocks, 2008-2026.

No look-ahead: the public moment is the 8-K acceptance time (often the same minute as the press release). 'Day 0' = the
first session whose 4 pm close comes after acceptance. Reaction = close before -> day-0 close. Tradeable drift = buy at the
day-0 close (or the day-1 close), hold 5 / 20 sessions, minus SPY, minus 0.2% round-trip cost. One event per stock per
60 sessions (a CEO exit often comes with several 8-Ks). t-stats cluster by event month.

Downloads are cached in $SCR (scratchpad). Run: python3 research/round74_exec_changes.py
"""
import json, os, re, time, html
import numpy as np, pandas as pd, requests

SCR = os.environ.get("SCR", "/tmp/sec8k")
os.makedirs(f"{SCR}/docs", exist_ok=True)
UA = {"User-Agent": "SwingDesk research swingdesk.bot@gmail.com"}
from round64_data import DAILY  # noqa: E402  (run from research/ or with PYTHONPATH=research)

SKIP = {"CCJ", "NXE", "DNN", "BHP", "RIO", "TECK", "TSM", "SPY", "URA", "URNM",
        "AMD", "AMZN", "AVGO", "GOOGL", "META", "MSFT", "NVDA", "ORCL", "MU"}
CORE = {"OKLO", "SMR", "NNE", "LTBR", "LEU", "BWXT", "CEG", "VST", "TLN", "UEC", "UUUU", "URG", "ASPI", "NRG"}
UNIV = [t for t in DAILY if t not in SKIP]
tick = {v["ticker"]: v["cik_str"] for v in json.load(open(f"{SCR}/tickers.json")).values()}

S = requests.Session(); S.headers.update(UA)


def get(url, path):
    if os.path.exists(path):
        return open(path, "rb").read()
    for k in range(4):
        r = S.get(url, timeout=30)
        time.sleep(0.13)
        if r.status_code == 200:
            open(path, "wb").write(r.content); return r.content
        time.sleep(2 + 3 * k)
    return b""


def filings(t):
    cik = tick.get(t)
    if cik is None: return []
    j = json.loads(get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", f"{SCR}/sub_{t}.json") or b"{}")
    if not j: return []
    blocks = [j["filings"]["recent"]]
    for f in j["filings"].get("files", []):
        blocks.append(json.loads(get(f"https://data.sec.gov/submissions/{f['name']}", f"{SCR}/{f['name']}") or b"{}"))
    out = []
    for b in blocks:
        for i, form in enumerate(b.get("form", [])):
            if form == "8-K" and "5.02" in (b["items"][i] or ""):
                out.append(dict(t=t, cik=cik, company=j.get("name", ""), acc=b["accessionNumber"][i], doc=b["primaryDocument"][i],
                                when=b["acceptanceDateTime"][i], items=b["items"][i]))
    return out


DEP = r"(resign|\bretire[sd]?\b|retiring|retirement (from|as)|step(?:ped|ping|s)? down|terminat(?:e|ed|ion of) (?:the |his |her )?employment|depart(?:s|ed|ure)? (?:from|the company)|will depart|will leave|left the company|transition out)"
CEO = r"(chief executive officer|\bceo\b)"
CFO = r"(chief financial officer|\bcfo\b)"
ABR = r"(resign|terminat(?:e|ed|ion of) (?:the |his |her )?employment|effective immediately|without cause|for cause)"
NOISE = r"(entitled|eligib|benefit|annuity|vest|award|bonus|severance|performance|evaluation|designee|committee will|forward-looking|would be|in the event|if (he|she|mr|ms))"


def classify(raw, company=""):
    txt = html.unescape(re.sub(r"<[^>]+>", " ", raw.decode("utf-8", "replace")))
    txt = re.sub(r"\s+", " ", txt)
    txt = re.sub(r"Departure of Directors or (Certain )?Officers;?[^.]{0,200}", " ", txt, flags=re.I)  # item header
    sents = re.split(r"(?<=[.;])\s+", txt)
    first = (company.split() or ["the company"])[0].lower()
    res = dict(ceo_exit=False, cfo_exit=False, abrupt=False, interim=False)
    for s in sents:
        sl = s.lower()
        if len(sl) > 700 or not re.search(DEP, sl) or re.search(NOISE, sl): continue
        hit = False
        for key, pat in (("ceo_exit", CEO), ("cfo_exit", CFO)):
            m = re.search(pat + r"(?: of ([a-z][\w&.,' -]{0,40}))?", sl)
            if not m: continue
            of = (m.group(2) or "").strip()
            if of and not (of.startswith("the company") or of.startswith(first) or of.startswith("our")):
                continue  # a subsidiary's or another company's CEO
            res[key] = hit = True
        if hit and re.search(ABR, sl) and not re.search(r"retir|intent|intention|plan", sl): res["abrupt"] = True
    res["interim"] = bool(re.search(r"interim (chief executive|ceo|chief financial|cfo)", txt.lower()))
    return res


if __name__ == "__main__":
    rows = []
    for t in UNIV:
        fs = filings(t)
        for f in fs:
            if f["when"] < "2007-06": continue
            acc = f["acc"].replace("-", "")
            raw = get(f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/{acc}/{f['doc']}", f"{SCR}/docs/{acc}.htm")
            if not raw: continue
            rows.append({**f, **classify(raw, f["company"])})
        print(t, len(fs), flush=True)
    E = pd.DataFrame(rows)
    E.to_csv(f"{SCR}/exec_8k.csv", index=False)
    print("8-K 5.02 filings:", len(E), "ceo_exit", E.ceo_exit.sum(), "cfo_exit", E.cfo_exit.sum(), "abrupt", E.abrupt.sum())
