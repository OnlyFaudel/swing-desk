"""A map of the whole sector (Faudel, Nov 29 2026, #4): "Map who's connected to whom: mines, mills, enrichment, fuel
makers, reactors, utilities and their big customers like data centers. Add governments, regulators, laws, courts and each
company's bosses. When news hits one piece, trace who else gets hit. The Texas election hitting VST, CEG, BWXT and TLN
together was exactly that kind of chain."

memory/sector_map.json: nodes {id: {name, kind, aliases}} and edges [from, to, relation, sign] where sign says how news
that is GOOD for `from` tends to land on `to` (+ same way, - the opposite way, ~ either). Built nightly from the base map
below (public facts), the bosses on file (people.py), the decision-makers map (research/influence/map.json) and new links
the Hunter found (research/hunt/map_additions.json). ripple(text) finds the pieces a headline names and walks up to two
links to our stocks, so the team sees the chain before it discusses."""
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(ROOT, "memory", "sector_map.json")
OURS = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE"]

# id: (name, kind, aliases)
NODES = {
    "CCJ": ("Cameco", "company", ["Cameco", "CCO"]), "NXE": ("NexGen Energy", "company", ["NexGen", "Rook I", "Arrow deposit"]),
    "UEC": ("Uranium Energy Corp", "company", ["Uranium Energy", "UEC"]), "DNN": ("Denison Mines", "company", ["Denison", "Wheeler River", "Phoenix"]),
    "UUUU": ("Energy Fuels", "company", ["Energy Fuels", "White Mesa", "Pinyon Plain"]), "LEU": ("Centrus Energy", "company", ["Centrus", "Piketon"]),
    "BWXT": ("BWX Technologies", "company", ["BWXT", "BWX Technologies"]), "CEG": ("Constellation Energy", "company", ["Constellation", "Crane Clean Energy", "Calpine"]),
    "VST": ("Vistra", "company", ["Vistra", "Comanche Peak", "Energy Harbor"]), "TLN": ("Talen Energy", "company", ["Talen", "Susquehanna"]),
    "OKLO": ("Oklo", "company", ["Oklo", "Aurora powerhouse"]), "SMR": ("NuScale Power", "company", ["NuScale"]), "NNE": ("Nano Nuclear Energy", "company", ["Nano Nuclear"]),
    "cigar": ("Cigar Lake mine", "mine", ["Cigar Lake"]), "mcarthur": ("McArthur River mine / Key Lake mill", "mine", ["McArthur River", "Key Lake"]),
    "inkai": ("JV Inkai (Kazakhstan)", "mine", ["Inkai"]), "westinghouse": ("Westinghouse Electric", "fuel maker", ["Westinghouse", "AP1000"]),
    "kazatomprom": ("Kazatomprom", "miner", ["Kazatomprom", "KAP"]), "orano": ("Orano", "enricher", ["Orano"]), "urenco": ("Urenco", "enricher", ["Urenco"]),
    "rosatom": ("Rosatom / TENEX", "enricher", ["Rosatom", "TENEX", "Techsnabexport"]), "sput": ("Sprott Physical Uranium Trust", "fund", ["Sprott", "SPUT", "physical uranium trust"]),
    "yellowcake": ("Yellow Cake plc", "fund", ["Yellow Cake"]), "uprice": ("Uranium price", "market", ["uranium price", "spot uranium", "U3O8", "term price"]),
    "haleu": ("HALEU and enrichment capacity", "theme", ["HALEU", "enrichment", "enriched uranium", "SWU", "centrifuge"]),
    "dc": ("Data-center power demand", "theme", ["data center", "data centre", "hyperscale", "AI power", "large load", "co-location", "colocation"]),
    "smrhype": ("Small reactors (SMR) buzz", "theme", ["small modular", "SMR", "microreactor", "advanced reactor"]),
    "navy": ("US Navy / naval reactors", "customer", ["naval reactor", "Navy", "submarine", "aircraft carrier"]),
    "msft": ("Microsoft", "customer", ["Microsoft"]), "amzn": ("Amazon / AWS", "customer", ["Amazon", "AWS"]), "goog": ("Google", "customer", ["Google", "Alphabet"]),
    "meta": ("Meta", "customer", ["Meta Platforms", "Meta "]), "nvda": ("NVIDIA / AI chips", "market", ["NVIDIA", "Nvidia"]),
    "nrc": ("NRC (US Nuclear Regulatory Commission)", "regulator", ["NRC", "Nuclear Regulatory Commission"]), "cnsc": ("CNSC (Canada)", "regulator", ["CNSC", "Canadian Nuclear Safety Commission"]),
    "doe": ("US Department of Energy", "government", ["Department of Energy", "DOE", "Energy Secretary"]), "ferc": ("FERC", "regulator", ["FERC", "Federal Energy Regulatory Commission"]),
    "ercot": ("ERCOT (Texas grid)", "grid", ["ERCOT"]), "pjm": ("PJM (eastern grid)", "grid", ["PJM", "capacity auction"]),
    "txgov": ("Texas government (governor, legislature, PUC)", "government", ["Texas", "PUCT", "Public Utility Commission of Texas", "Abbott", "Austin lawmakers"]),
    "pagov": ("Pennsylvania government and PUC", "government", ["Pennsylvania", "Shapiro", "PA PUC"]),
    "congress": ("US Congress", "government", ["Congress", "Senate", "House of Representatives", "lawmakers"]),
    "whitehouse": ("White House / executive orders", "government", ["White House", "executive order", "Trump administration", "Biden administration"]),
    "sask": ("Saskatchewan government", "government", ["Saskatchewan"]), "kzgov": ("Kazakhstan government", "government", ["Kazakhstan"]),
    "niger": ("Niger (junta, Orano's mines)", "government", ["Niger"]), "russia": ("Russia (sanctions, import ban)", "government", ["Russia", "Russian uranium"]),
    "ira45u": ("IRA nuclear tax credit (45U) and tech-neutral credits", "law", ["45U", "Inflation Reduction Act", "production tax credit"]),
    "ruban": ("Prohibiting Russian Uranium Imports Act", "law", ["Russian uranium ban", "Prohibiting Russian Uranium Imports"]),
    "courts": ("Courts (lawsuits, rulings)", "court", ["court", "judge", "lawsuit", "ruling"]),
    "tva": ("TVA", "utility", ["TVA", "Tennessee Valley Authority"]), "gas": ("Natural gas prices", "market", ["natural gas", "Henry Hub"]),
}
# from, to, relation, sign (+ news good for `from` tends to help `to`; - hurts it; ~ either way)
EDGES = [
    ("cigar", "CCJ", "Cameco's mine (operator, majority owner)", "+"), ("mcarthur", "CCJ", "Cameco's mine and mill", "+"),
    ("inkai", "CCJ", "Cameco's share of Kazakh output", "+"), ("kazatomprom", "inkai", "partner and operator", "~"),
    ("westinghouse", "CCJ", "Cameco owns 49% (Brookfield 51%)", "+"), ("uprice", "CCJ", "sells uranium", "+"),
    ("uprice", "NXE", "developer: value rises with the price", "+"), ("uprice", "UEC", "unhedged producer", "+"),
    ("uprice", "DNN", "developer", "+"), ("uprice", "UUUU", "producer", "+"), ("sput", "uprice", "buys pounds in the spot market", "+"),
    ("yellowcake", "uprice", "buys pounds", "+"), ("kazatomprom", "uprice", "biggest producer: a cut lifts the price, more output lowers it", "~"),
    ("niger", "uprice", "mines supply Orano", "~"), ("russia", "haleu", "Rosatom/TENEX is the biggest enricher", "~"),
    ("rosatom", "LEU", "Centrus buys Russian LEU it resells; bans and waivers matter", "~"), ("haleu", "LEU", "Centrus makes HALEU at Piketon", "+"),
    ("haleu", "OKLO", "fuel for its reactors", "+"), ("haleu", "BWXT", "fuel and TRISO", "+"), ("doe", "LEU", "HALEU contracts and funding", "+"),
    ("doe", "OKLO", "fuel and site support", "+"), ("doe", "BWXT", "fuel and environmental contracts", "+"), ("navy", "BWXT", "builds naval reactors", "+"),
    ("congress", "ira45u", "writes the tax credits", "~"), ("ira45u", "CEG", "nuclear credit props existing plants", "+"),
    ("ira45u", "VST", "nuclear credit", "+"), ("ira45u", "TLN", "nuclear credit", "+"), ("congress", "ruban", "passed the Russian ban", "~"),
    ("ruban", "LEU", "ban and waivers decide its Russian supply", "~"), ("ruban", "haleu", "pushes Western enrichment", "+"),
    ("whitehouse", "nrc", "executive orders on licensing speed", "~"), ("whitehouse", "doe", "sets policy", "~"),
    ("nrc", "OKLO", "licenses its reactors", "~"), ("nrc", "SMR", "certified its design", "~"), ("nrc", "NNE", "licensing", "~"),
    ("nrc", "CEG", "licenses its fleet and the Crane restart", "~"), ("nrc", "VST", "licenses Comanche Peak and others", "~"),
    ("nrc", "TLN", "licenses Susquehanna", "~"), ("nrc", "LEU", "licenses Piketon", "~"), ("nrc", "UEC", "ISR licensing (with states)", "~"),
    ("cnsc", "NXE", "licenses Rook I", "~"), ("cnsc", "DNN", "licenses Wheeler River", "~"), ("cnsc", "CCJ", "licenses its mines", "~"),
    ("sask", "NXE", "provincial approvals", "~"), ("sask", "DNN", "provincial approvals", "~"), ("sask", "CCJ", "royalties and approvals", "~"),
    ("kzgov", "kazatomprom", "owner and tax setter", "~"),
    ("dc", "CEG", "sells nuclear power to tech (Microsoft, Meta)", "+"), ("dc", "VST", "sells power to data centers", "+"),
    ("dc", "TLN", "Susquehanna powers AWS", "+"), ("dc", "OKLO", "pitches reactors to data centers", "+"), ("dc", "SMR", "pitches to data centers", "+"),
    ("dc", "NNE", "pitches microreactors", "+"), ("dc", "BWXT", "rides the nuclear-demand story", "+"), ("dc", "uprice", "more reactors need more fuel", "+"),
    ("nvda", "dc", "AI demand drives data-center build", "+"), ("msft", "CEG", "Crane restart contract", "+"), ("meta", "CEG", "nuclear deal", "+"),
    ("amzn", "TLN", "AWS data-center campus at Susquehanna", "+"), ("goog", "dc", "buys nuclear power", "+"), ("amzn", "dc", "buys power", "+"),
    ("msft", "dc", "buys power", "+"), ("meta", "dc", "buys power", "+"),
    ("txgov", "ercot", "the PUC oversees ERCOT; laws on large loads", "~"), ("txgov", "dc", "data-center rules in Texas", "~"),
    ("ercot", "VST", "Vistra's home market (Comanche Peak, gas fleet)", "+"), ("pjm", "CEG", "capacity prices pay its fleet", "+"),
    ("pjm", "TLN", "capacity prices", "+"), ("pjm", "VST", "Energy Harbor plants in PJM", "+"), ("ferc", "pjm", "approves PJM rules", "~"),
    ("ferc", "dc", "co-location rules for data centers at plants", "~"), ("ferc", "TLN", "ruled on the AWS co-location deal", "~"),
    ("pagov", "TLN", "Pennsylvania rules and deals", "~"), ("pagov", "CEG", "Pennsylvania plants", "~"), ("gas", "VST", "gas sets power prices", "+"),
    ("gas", "CEG", "higher gas lifts nuclear's margin", "+"), ("gas", "TLN", "power prices", "+"),
    ("smrhype", "OKLO", "the story", "+"), ("smrhype", "SMR", "the story", "+"), ("smrhype", "NNE", "the story", "+"), ("smrhype", "BWXT", "builds components", "+"),
    ("tva", "SMR", "potential customer", "+"), ("courts", "nrc", "can overturn licences", "~"), ("orano", "DNN", "McClean Lake partner", "~"),
    ("urenco", "haleu", "Western enricher", "~"), ("orano", "haleu", "Western enricher", "~"), ("westinghouse", "BWXT", "partner and competitor", "~"),
]


def _load(p, d):
    try:
        return json.load(open(p))
    except Exception:
        return d


def build():
    nodes = {k: {"name": v[0], "kind": v[1], "aliases": v[2]} for k, v in NODES.items()}
    edges = [list(e) + ["base"] for e in EDGES]
    try:  # bosses on file (people.py): public roles only
        import people
        for t in OURS:
            p = people.load(t) or {}
            for b in (p.get("officers") or p.get("bosses") or [])[:3]:
                nm = b.get("name") if isinstance(b, dict) else None
                if nm and len(nm) > 4:
                    bid = "boss:" + re.sub(r"\W+", "_", nm.lower())
                    nodes[bid] = {"name": f"{nm} ({b.get('title', 'officer')}, {t})", "kind": "boss", "aliases": [nm]}
                    edges.append([bid, t, b.get("title") or "officer", "~", "people.py"])
    except Exception as e:
        print("sector map: bosses", e)
    inf = _load(os.path.join(ROOT, "research", "influence", "map.json"), {})
    for ent in (inf.get("entries") or inf.get("people") or inf.get("institutions") or []) if isinstance(inf, dict) else []:
        nm, tks = ent.get("name"), [t for t in (ent.get("tickers") or []) if t in OURS]
        if nm and tks:
            nid = "inf:" + re.sub(r"\W+", "_", nm.lower())[:40]
            nodes.setdefault(nid, {"name": nm, "kind": ent.get("kind") or "decision-maker", "aliases": [nm]})
            for t in tks:
                edges.append([nid, t, str(ent.get("why") or ent.get("role") or "decides")[:80], "~", "influence map"])
    try:  # shared owners (13F, holders13f.py): who holds what, and which names move with which when they trade
        so = _load(os.path.join(ROOT, "memory", "shared_owners.json"), {})
        alias = {"VAN ECK": ["VanEck", "Van Eck", "NLR"], "MIRAE": ["Global X", "Mirae", "URA ETF"], "SPROTT": ["Sprott", "URNM", "URNJ"],
                 "ALPS": ["ALPS Advisors"]}
        for t, sh in (so.get("shared") or {}).items():
            if t not in nodes:
                continue
            for m in sh.get("shared_holders", [])[:3]:
                nm = m["manager"]
                mid = "holder:" + re.sub(r"\W+", "_", nm.lower())[:40]
                al = next((v for k, v in alias.items() if k in nm.upper()), [" ".join(nm.split()[:2]).title()])
                nodes.setdefault(mid, {"name": nm.title(), "kind": "holder", "aliases": al})
                k = next(k for k in m if k.startswith("share_of_"))
                edges.append([mid, t, f"holds {m[k]:.0%} of its 13F shares ({so.get('period')})", "+", "13F"])
            for x in sh.get("dragged_along", [])[:3]:
                b = x["ticker"]
                if b not in nodes:
                    nodes[b] = {"name": b, "kind": "company (not traded)", "aliases": [b]}
                edges.append([t, b, f"shares holders: {x['shared_active']:.0%} of {t}'s institutional shares sit with non-index "
                              f"holders that also own {b}", "+", "13F"])
    except Exception as e:
        print("sector map: shared owners", e)
    for a in _load(os.path.join(ROOT, "research", "hunt", "map_additions.json"), []):
        f, t = a.get("from"), a.get("to")
        if not f or not t:
            continue
        for x in (f, t):
            if x not in nodes and not any(x.lower() == n["name"].lower() for n in nodes.values()):
                nodes["h:" + re.sub(r"\W+", "_", x.lower())[:40]] = {"name": x, "kind": "found", "aliases": [x]}
        fid = next((k for k, n in nodes.items() if k == f or n["name"].lower() == f.lower()), "h:" + re.sub(r"\W+", "_", f.lower())[:40])
        tid = next((k for k, n in nodes.items() if k == t or n["name"].lower() == t.lower()), "h:" + re.sub(r"\W+", "_", t.lower())[:40])
        edges.append([fid, tid, str(a.get("relation", ""))[:80], a.get("sign", "~"), "Hunter"])
    doc = {"nodes": nodes, "edges": edges, "doc": __doc__.split("\n\n")[1]}
    json.dump(doc, open(PATH + ".tmp", "w"), indent=0)
    os.replace(PATH + ".tmp", PATH)
    return {"nodes": len(nodes), "edges": len(edges)}


def _doc():
    d = _load(PATH, None)
    if not d:
        build()
        d = _load(PATH, {"nodes": {}, "edges": []})
    return d


def match(text, d=None):
    """Map pieces a headline names (by alias, whole words)."""
    d = d or _doc()
    hits = []
    for nid, n in d["nodes"].items():
        for a in n.get("aliases") or []:
            if len(a) >= 3 and re.search(r"(?<![A-Za-z])" + re.escape(a.strip()) + r"(?![A-Za-z])", text, re.I if not a.isupper() else 0):
                hits.append(nid); break
    return hits


def ripple(text, k=8, d=None):
    """Who else gets hit: our stocks within two links of what the headline names, with the chain. [] if nothing."""
    d = d or _doc()
    start = match(text, d)
    out = {}
    for s in start:
        frontier = [(s, [], "+")]
        for depth in range(2):
            nxt = []
            for node, path, sign in frontier:
                for f, t, rel, sg, *_ in d["edges"]:
                    if f != node:
                        continue
                    sgn = "~" if "~" in (sign, sg) else ("+" if sign == sg else "-")
                    step = path + [f"{d['nodes'].get(f, {}).get('name', f)} -> {d['nodes'].get(t, {}).get('name', t)} ({rel})"]
                    if t in OURS and t != s:
                        r = out.setdefault(t, {"ticker": t, "hops": len(step), "chains": [], "sign": sgn, "via": d["nodes"].get(s, {}).get("name", s)})
                        if len(r["chains"]) < 2 and step not in r["chains"]:
                            r["chains"].append(step)
                        if len(step) < r["hops"]:
                            r.update(hops=len(step), sign=sgn, via=d["nodes"].get(s, {}).get("name", s))
                    nxt.append((t, step, sgn))
            frontier = nxt
        if s in OURS:
            out[s] = {"ticker": s, "hops": 0, "chains": [["named directly"]], "sign": "+", "via": s}
    return sorted(out.values(), key=lambda r: (r["hops"], r["ticker"]))[:k]


def ripple_text(text, d=None):
    r = ripple(text, d=d)
    if not r:
        return None
    way = {"+": "moves with", "-": "moves against", "~": "can go either way with"}
    return {"who_else_gets_hit": [f"{x['ticker']} {way.get(x['sign'], 'linked to')} {x['via']}: " + " | ".join(" / ".join(c) for c in x["chains"])
                                  for x in r],
            "how_to_use": "The sector map traced who is linked to what this headline names (up to two links). Check whether the "
                          "linked stocks are already moving before acting on the ones that are not yet."}
