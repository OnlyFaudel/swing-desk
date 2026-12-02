import os, sys, json, time, glob, shutil
sys.path.insert(0, os.getcwd())
import fakenet; fakenet.install()
import ratekeeper, vault
ratekeeper.PATH = "./.rk3.json"
vault.RAW, vault.OUT = "./.vr3", "./vout3"
shutil.rmtree(vault.RAW, ignore_errors=True)
import run, collector, social
st = json.load(open("state.json")); run.T[:] = st.get("active") or run.CFG["tickers"]
cfg = run.tcfg(st)
collector.time.sleep = lambda s: None  # no waiting in tests
raw, health = collector.collect(cfg)
g = {k: v for k, v in health.items() if k.startswith("GDELT")}
print("collect:", len(raw), "raw items;", len(health), "sources; GDELT:", g)
assert len(g) == 1 and all(v == 8 for v in g.values())  # one GDELT query per run, in turn (Nov 29: 429s)
print("GDELT items kept (routed):", sum(1 for r in raw if r["place"].startswith("GDELT")))
lines = [json.loads(l) for f in glob.glob(vault.RAW + "/*.jsonl") for l in open(f)]
from collections import Counter
print("vault:", len(lines), Counter(l["k"] for l in lines), "GDELT lines:", sum(1 for l in lines if l["src"].startswith("GDELT")))
# a GDELT 429 -> cooling, collector carries on
fakenet.FAIL = {"gdeltproject": "429"}
raw2, h2 = collector.collect(cfg)
print("GDELT refusing ->", {k: v for k, v in h2.items() if k.startswith("GDELT")}, "| other sources still read:", sum(1 for v in h2.values() if v))
fakenet.FAIL = {}
# GDELT plain-text answer (bad query) -> []
old_body = fakenet.body
fakenet.body = lambda url: b"Queries containing OR'd terms must be surrounded by ()" if "gdeltproject" in url else old_body(url)
ratekeeper.S.clear()
print("GDELT text answer ->", collector._gdelt("x"))
fakenet.body = old_body
# social pass
S = social.run(st, list(run.T))
print("social sources:", S["sources"])
sl = [json.loads(l) for f in glob.glob(vault.RAW + "/*.jsonl") for l in open(f) if '"k": "social"' in l]
print("social vault lines:", len(sl), sl[0]["src"] if sl else None, sl[0]["tk"] if sl else None)
print("collector + social OK")
