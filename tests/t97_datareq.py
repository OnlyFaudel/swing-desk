"""The agents' data requests get a reader on the VM (Improver, Dec 16 2026, imp-20261214-1).

Requests written in research/improver/next.json were read by nothing (the Cleveland Fed page sat from Dec 4 to Dec 14).
datareq.work fetches an open request from research/data_requests.json when its address is https on an official host and
appears on the official page it was found on, saves the file outside the repo's committed folders and records the
outcome. With a fake network: a good request is saved once (not fetched again the next evening); an address not on its
page, an unofficial host and plain http are refused without fetching the file; a failing server is retried on later
evenings up to 3 times; at most 5 requests an evening. Fails without datareq.py (the reader didn't exist)."""
import json, os, tempfile, hashlib

import datareq

tmp = tempfile.mkdtemp()
req_path, done_path, save = (os.path.join(tmp, "req.json"), os.path.join(tmp, "done.json"), os.path.join(tmp, "big"))
PAGE = "https://www.clevelandfed.org/indicators-and-data/inflation-nowcasting"
FILE = "https://www.clevelandfed.org/-/media/files/webcharts/inflationnowcasting/nowcast_month.json"
FINRA_PAGE = "https://www.finra.org/finra-data/browse-catalog/equity-short-interest/files"
pages = {PAGE: '<div data-config="/-/media/files/webcharts/inflationnowcasting/nowcast_month.json?sc_lang=en">',
         FILE: b'[{"chart": {"subcaption": "2026"}}]',
         FINRA_PAGE: "<a href=\"x.csv\">files</a>"}
calls = []


def fetch(url):
    calls.append(url)
    if url not in pages:
        raise OSError("HTTP Error 503")
    return pages[url]


items = [{"id": "nowcast-month", "url": FILE, "found_on": PAGE, "why": "t", "by": "test"},
         {"id": "not-on-page", "url": "https://www.finra.org/files/shrt20160115.csv", "found_on": FINRA_PAGE},
         {"id": "unofficial", "url": "https://example.com/data.csv", "found_on": PAGE},
         {"id": "plain-http", "url": "http://www.clevelandfed.org/x.json", "found_on": PAGE},
         {"id": "down", "url": "https://www.eia.gov/electricity/monthly/epm.zip", "found_on": "https://www.eia.gov/electricity/monthly/"},
         {"id": "closed", "url": FILE, "found_on": PAGE, "status": "closed"}]
json.dump({"items": items}, open(req_path, "w"))

out = datareq.work("2026-12-16", fetch, req_path, done_path, save)
assert out["nowcast-month"]["status"] == "saved", out
rec = json.load(open(done_path))["items"]["nowcast-month"]
assert rec["sha256"] == hashlib.sha256(pages[FILE]).hexdigest() and rec["bytes"] == len(pages[FILE])
assert os.path.exists(os.path.join(save, "nowcast-month", "2026-12-16-nowcast_month.json"))
assert rec["head"].startswith('[{"chart"')
assert out["not-on-page"]["status"] == "refused" and "https://www.finra.org/files/shrt20160115.csv" not in calls
assert out["unofficial"]["status"] == "refused" and out["plain-http"]["status"] == "refused"
assert "https://example.com/data.csv" not in calls and not any(c.startswith("http://") for c in calls)
assert out["down"]["status"] == "failed" and out["down"]["tries"] == 1
assert "closed" not in out

# the same evening again: nothing new is fetched; later evenings retry only the failing one, 3 times in all
calls.clear()
assert datareq.work("2026-12-16", fetch, req_path, done_path, save) == {} and calls == []
for day in ("2026-12-17", "2026-12-18", "2026-12-19"):
    datareq.work(day, fetch, req_path, done_path, save)
d = json.load(open(done_path))["items"]
assert d["down"]["tries"] == 3 and d["nowcast-month"]["status"] == "saved"
assert all(c.startswith("https://www.eia.gov/") for c in calls), calls

# the host check: subdomains of listed hosts pass, look-alikes don't
assert datareq.official("https://alfred.stlouisfed.org/series?seid=CPIAUCSL")
assert datareq.official("https://www.sec.gov/cgi-bin/browse-edgar")
assert not datareq.official("https://stlouisfed.org.evil.com/x")
assert not datareq.official("https://notclevelandfed.org/x")
assert not datareq.official("https://user:pw@www.eia.gov/x")

# at most 5 requests an evening
many = [{"id": f"r{i}", "url": FILE, "found_on": PAGE} for i in range(8)]
json.dump({"items": many}, open(req_path, "w"))
out = datareq.work("2026-12-20", fetch, req_path, os.path.join(tmp, "done2.json"), save)
assert len(out) == 5, len(out)
print("t97_datareq ok")
