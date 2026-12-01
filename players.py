"""The players: who the big money in our sector is, what forces their hand, and whether they turn out right (Faudel,
Nov 29 2026: "I want the bot to understand how the big money in our sector thinks and decides... Grade the people too...
We follow more of the ones who are right and early, and the rest go to the bench." Plan, approved 9:27 PM:
https://claude.ai/artifact/14NDJAzhfmwyaj2LAQZuxw).

Grading, the same idea as our own agents: an analyst's rating or price-target change is a call on the stock against
its group. It is right when the stock then beats its group (or lags it, for a bearish call) over 3 months, and over 6
months. Measured from the close of the action day: the first-day jump is not credited, since nobody could trade it.
"After a run" = the stock had already moved 10+ points the same way vs its group in the 20 days before (chasing).
Neutral starts (Hold, Equal-Weight) and unchanged targets are logged but not graded. A grade is final once its 6 months
are up, and is never recomputed (so grades from Yahoo's long history survive the move to Alpaca's, which starts in 2016).

Follow / bench (players with 10+ graded calls). The luck check is the bot's own (pattern_lab's hurdle, discovery's
halves): with many players graded, a few look great by chance, so a record counts as skill only when its hit rate beats
luck by z >= max(2, sqrt(2 ln N)), N = every player of that kind ever graded (68 banks -> 2.9), AND it holds in both
its older and newer half. Every record shows how sure it is: how often luck alone does this well, and how many of the
N would by chance. Follow = right 60%+ with a 2+ point average edge AND past the luck check (its items go to the front
of the news queue). Bench = right half the time or less, or no average edge (its rating headlines stop reaching the
agents unless we hold the stock or have a buy waiting; still logged and graded; back only by being right on new
calls). In between, including good records luck could explain -> watch. Under 10 -> new.

memory/players.json         the registry: research/players_seed.json + what our files show (13F holders, analyst firms)
                            + what the Hunter confirmed (research/hunt/players.json), each with its record
memory/analyst_grades.json  every analyst action, graded once its window is complete
memory/claims.json          the claims log: who said what, when, about which stock, the source, the talk-vs-holdings checks
"""
import datetime as dt
import glob
import hashlib
import json
import os
import re

import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
SEED = os.path.join(ROOT, "research", "players_seed.json")
OUT = os.path.join(ROOT, "memory", "players.json")
GRADES = os.path.join(ROOT, "memory", "analyst_grades.json")
CLAIMS = os.path.join(ROOT, "memory", "claims.json")
NEWS_ACTIONS = os.path.join(ROOT, "memory", "analyst_actions.json")  # analyst_news.py (Alpaca/Benzinga, official)
CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
MIN_N = 10
FOLLOW_EDGE = 2.0  # points vs the group over 3 months, on average: a 60% hit rate with no real edge is not worth following
H3, H6, PRE, RUN = 63, 126, 20, 10.0  # trading days for 3 and 6 months; 20 days before; a 10-point run = chasing

BUY = {"buy", "outperform", "outperformer", "overweight", "sector outperform", "market outperform", "speculative buy",
       "strong buy", "accumulate", "positive", "top pick", "add", "conviction buy", "long-term buy", "speculative outperform",
       "moderate buy", "outperform (speculative)", "buy (speculative)"}
SELL = {"sell", "underperform", "underweight", "reduce", "negative", "sector underperform", "market underperform",
        "strong sell", "underperformer"}
HOLD = {"hold", "neutral", "equal-weight", "equal weight", "market perform", "sector perform", "peer perform", "sector weight",
        "in-line", "in line", "perform", "market weight", "mixed", "tender", "speculative hold"}

# analyst firms: one name per research team (mergers kept together), and how headlines spell them
FIRMS = {
    "BofA": ["B of A Securities", "BofA Securities", "BofA", "Bank of America", "Merrill Lynch"],
    "JPMorgan": ["JP Morgan", "J.P. Morgan", "JPMorgan"],
    "Goldman Sachs": ["Goldman Sachs", "Goldman"],
    "Morgan Stanley": ["Morgan Stanley"],
    "Jefferies": ["Jefferies"],
    "Wells Fargo": ["Wells Fargo"],
    "Barclays": ["Barclays"],
    "UBS": ["UBS"],
    "CIBC": ["CIBC"],
    "TD Cowen": ["TD Cowen", "Cowen & Co.", "Cowen and Company", "Cowen"],
    "TD Securities": ["TD Securities"],
    "Scotiabank": ["Scotiabank", "Scotia Capital"],
    "Roth": ["Roth MKM", "Roth Capital"],
    "Truist": ["Truist Securities", "Truist", "SunTrust Robinson Humphrey", "SunTrust"],
    "HSBC": ["HSBC"],
    "Mizuho": ["Mizuho"],
    "H.C. Wainwright": ["HC Wainwright & Co.", "H.C. Wainwright", "HC Wainwright"],
    "BMO Capital": ["BMO Capital", "BMO"],
    "RBC Capital": ["RBC Capital", "RBC"],
    "Raymond James": ["Raymond James"],
    "Canaccord Genuity": ["Canaccord Genuity", "Canaccord"],
    "Citigroup": ["Citigroup", "Citi"],
    "KeyBanc": ["Keybanc", "KeyBanc"],
    "Guggenheim": ["Guggenheim"],
    "Wolfe Research": ["Wolfe Research"],
    "Evercore ISI": ["Evercore ISI Group", "Evercore ISI", "Evercore"],
    "Stifel": ["Stifel"],
    "Bernstein": ["Bernstein"],
    "Seaport": ["Seaport Global", "Seaport Research"],
    "Craig-Hallum": ["Craig-Hallum"],
    "Northland": ["Northland Capital Markets", "Northland Securities"],
    "Lake Street": ["Lake Street"],
    "Benchmark": ["The Benchmark Company", "Benchmark Co"],
    "Needham": ["Needham"],
    "Baird": ["Baird"],
    "BTIG": ["BTIG"],
    "B. Riley": ["B. Riley Securities", "B. Riley", "B Riley"],
    "Daiwa": ["Daiwa Capital", "Daiwa"],
    "Deutsche Bank": ["Deutsche Bank"],
    "BNP Paribas": ["BNP Paribas", "Exane"],
    "CLSA": ["CLSA"],
    "Maxim Group": ["Maxim Group"],
    "Argus": ["Argus Research"],
    "Melius": ["Melius Research", "Melius"],
    "Vertical Research": ["Vertical Research"],
    "William Blair": ["William Blair"],
    "Cantor Fitzgerald": ["Cantor Fitzgerald"],
    "Sidoti": ["Sidoti & Co.", "Sidoti"],
    "Noble Capital": ["Noble Capital Markets"],
    "Janney": ["Janney Montgomery Scott", "Janney"],
    "Alembic": ["Alembic Global"],
    "Drexel Hamilton": ["Drexel Hamilton"],
    "Cormark": ["Cormark Securities", "Cormark"],
    "Dundee": ["Dundee Capital", "Dundee"],
    "Salman Partners": ["Salman Partners"],
    "GLJ Research": ["GLJ Research"],
    "Credit Suisse": ["Credit Suisse"],
    "Macquarie": ["Macquarie"],
    "National Bank": ["National Bank Financial", "National Bankshares", "NBF"],
    "Haywood": ["Haywood Securities", "Haywood"],
    "Desjardins": ["Desjardins"],
    "Oppenheimer": ["Oppenheimer"],
    "Piper Sandler": ["Piper Sandler"],
    "Citizens JMP": ["Citizens JMP", "JMP Securities"],
    "Wedbush": ["Wedbush"],
    "Loop Capital": ["Loop Capital"],
    "Ladenburg Thalmann": ["Ladenburg Thalmann"],
    "Morningstar": ["Morningstar"],
}
_FIRM_KEY = {}


def _norm(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s or "").lower()).strip()


for _canon, _alts in FIRMS.items():
    for _a in [_canon] + _alts:
        _FIRM_KEY[_norm(_a)] = _canon


def canon_firm(name):
    """One name per research team: 'B of A Securities' and 'BofA' -> 'BofA'; unknown firms keep their own name."""
    n = _norm(name)
    if not n:
        return None
    if n in _FIRM_KEY:
        return _FIRM_KEY[n]
    for k in sorted(_FIRM_KEY, key=len, reverse=True):  # 'jefferies llc' -> Jefferies
        if len(k) >= 4 and (n.startswith(k + " ") or n == k):
            return _FIRM_KEY[k]
    return re.sub(r"\s+", " ", str(name)).strip()


def bucket(rating):
    r = _norm(rating).replace(" ", "-") if rating else ""
    r2 = _norm(rating)
    if r2 in BUY or r in BUY:
        return 1
    if r2 in SELL or r in SELL:
        return -1
    if r2 in HOLD or r in HOLD or r2.replace(" ", "-") in HOLD:
        return 0
    return None


def _load(p, d):
    try:
        return json.load(open(p))
    except Exception:
        return d


def _save(p, obj, indent=0):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(obj, open(p + ".tmp", "w"), indent=indent)
    os.replace(p + ".tmp", p)


# ------------------------------------------------------------------ analyst actions (every source, merged)
def actions():
    """Every analyst action we have, one per (ticker, day, firm): Yahoo's history as filed by people.py (until the
    switch), and Alpaca's Benzinga news (official; analyst_news.py). Each: ticker, date, firm, action, from, to, target,
    prior_target, analyst, source."""
    out = {}

    def put(a):
        if not a.get("firm") or not a.get("ticker") or not re.match(r"\d{4}-\d{2}-\d{2}", str(a.get("date", ""))):
            return
        a["firm"] = canon_firm(a["firm"])
        k = (a["ticker"], a["date"][:10], a["firm"])
        if k not in out and a.get("source") == "benzinga":  # the same action dated a day apart by the two sources
            d = dt.date.fromisoformat(a["date"][:10])
            for dd in (-1, 1):
                k2 = (a["ticker"], str(d + dt.timedelta(days=dd)), a["firm"])
                if k2 in out:
                    k = k2
                    break
        old = out.get(k)
        if not old:
            out[k] = a
            return
        for f, v in a.items():  # same action from two sources: keep every field either one has
            if old.get(f) in (None, "", 0, 0.0) and v not in (None, ""):
                old[f] = v
        old["source"] = "+".join(sorted(set(str(old.get("source", "")).split("+")) | {str(a.get("source", ""))}))

    for e in _load(os.path.join(ROOT, "memory", "people_events.json"), []):
        if not str(e.get("type", "")).startswith("analyst_"):
            continue
        m = re.match(r"(.+?): (\w+) (.*?) -> (.*)$", e.get("title") or "")
        if m:
            put({"ticker": e["ticker"], "date": e["date"][:10], "firm": m.group(1), "action": m.group(2).lower(),
                 "from": m.group(3).strip(), "to": m.group(4).strip(), "target": None, "source": "yahoo"})
    for p in glob.glob(os.path.join(ROOT, "memory", "people", "*.json")):
        d = _load(p, {})
        for a in ((d.get("analysts") or {}).get("latest") or []):
            put({"ticker": d.get("ticker"), "date": str(a.get("date", ""))[:10], "firm": a.get("firm"),
                 "action": str(a.get("action") or "").lower(), "from": a.get("from") or "", "to": a.get("to") or "",
                 "target": a.get("target") or None, "source": "yahoo"})
    for a in _load(NEWS_ACTIONS, {}).get("actions", []):
        put({**a, "source": a.get("source") or "benzinga"})
    rows = sorted(out.values(), key=lambda a: (a["ticker"], a["firm"], a["date"]))
    last = {}
    for a in rows:  # a target change needs the firm's previous target on the same stock
        k = (a["ticker"], a["firm"])
        if a.get("target") and not a.get("prior_target") and k in last:
            a["prior_target"] = last[k]
        if a.get("target"):
            last[k] = a["target"]
    return sorted(rows, key=lambda a: a["date"])


def direction(a):
    """+1 bullish call, -1 bearish, 0 not a call (neutral start, unchanged target), None unreadable."""
    act = str(a.get("action") or "").lower()
    to = bucket(a.get("to"))
    if act in ("up", "upgrade", "upgrades"):
        return 1
    if act in ("down", "downgrade", "downgrades"):
        return -1
    if act in ("init", "initiated", "initiates", "assumed", "assumes", "reinstated", "reinstates", "resumed", "resumes"):
        return to if to is not None else None
    t, pt = a.get("target"), a.get("prior_target")
    if a.get("target_dir") in (1, -1) and not pt:  # Benzinga's headline says 'Raises/Lowers Price Target'
        return a["target_dir"]
    if t and pt:
        ch = float(t) / float(pt) - 1
        if ch >= 0.02:
            return 1
        if ch <= -0.02:
            return -1
        return 0
    return 0 if act in ("main", "reit", "maintains", "reiterates") else None


def kind_of(a):
    act = str(a.get("action") or "").lower()
    if act.startswith(("up", "down")):
        return "rating change"
    if act.startswith(("init", "assum", "reinst", "resum")):
        return "new coverage"
    return "target change"


# ------------------------------------------------------------------ grading
def _groups():
    try:
        import discovery
        return discovery.GROUPS
    except Exception:
        return {"miners": ["CCJ", "NXE", "UEC", "DNN", "UUUU"], "fuel and tech": ["LEU", "BWXT"], "power": ["CEG", "VST", "TLN"]}


def _group_index(px, t):
    """The stock's group as one price line: its sub-group without it (2+ names), else every other name we follow."""
    mates = next((g for g in _groups().values() if t in g), [])
    mates = [m for m in mates if m != t and m in px]
    name = "its sub-group (" + ", ".join(mates) + ")"
    if len(mates) < 2:
        mates = [m for m in px.columns if m != t and not str(m).startswith("_") and m in CORE]
        name = "the other nuclear names we follow"
    r = px[mates].pct_change(fill_method=None).mean(axis=1, skipna=True).fillna(0)
    return (1 + r).cumprod(), name


def _grade_one(a, c, g):
    """c: the stock's closes, g: its group line (same index). None if we can't place the day."""
    idx = c.index.values
    i = int(np.searchsorted(idx, np.datetime64(a["date"][:10])))
    if i <= PRE or i >= len(c):
        return None
    out = {"base_day": str(c.index[i])[:10], "d0_vs_group": round(((c.iloc[i] / c.iloc[i - 1]) - (g.iloc[i] / g.iloc[i - 1])) * 100, 2),
           "before_20d_vs_group": round(((c.iloc[i - 1] / c.iloc[i - 1 - PRE]) - (g.iloc[i - 1] / g.iloc[i - 1 - PRE])) * 100, 2)}
    for name, h in (("vs_group_3m", H3), ("vs_group_6m", H6)):
        if i + h < len(c):
            out[name] = round(((c.iloc[i + h] / c.iloc[i]) - (g.iloc[i + h] / g.iloc[i])) * 100, 2)
    out["final"] = "vs_group_6m" in out
    return out


def akey(a):
    return f"{a['ticker']}|{a['date'][:10]}|{a['firm']}"


def grade(px):
    """Grade every action whose window is complete; finished grades are kept as they are. px: daily closes."""
    doc = _load(GRADES, {"grades": {}})
    g_all = doc.setdefault("grades", {})
    lines = {}
    for a in actions():
        k = akey(a)
        if (g_all.get(k) or {}).get("final"):
            continue
        t = a["ticker"]
        if px is None or t not in px:
            continue
        if t not in lines:
            c = px[t].dropna()
            if len(c) < PRE + 5:
                continue
            gi, gname = _group_index(px, t)
            lines[t] = (c, gi.reindex(c.index).ffill(), gname)
        c, gi, gname = lines[t]
        r = _grade_one(a, c, gi)
        if r is None:
            continue
        d = direction(a)
        r.update({"ticker": t, "date": a["date"][:10], "firm": a["firm"], "kind": kind_of(a), "dir": d, "group": gname,
                  "what": f"{a.get('action') or ''} {a.get('from') or ''}->{a.get('to') or ''}".strip()
                          + (f", target {a.get('prior_target') or '?'}->{a['target']}" if a.get("target") else ""),
                  "analyst": a.get("analyst"), "source": a.get("source")})
        if d:
            for h in ("3m", "6m"):
                v = r.get(f"vs_group_{h}")
                if v is not None:
                    r[f"right_{h}"] = bool(d * v > 0)
            r["after_a_run"] = bool(d * r["before_20d_vs_group"] >= RUN)
        g_all[k] = r
    doc["built"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    doc["method"] = __doc__.split("\n\n")[1]
    _save(GRADES, doc)
    return doc


def _distinct(rows, days=90):
    """Repeat calls count once: the same firm, stock and direction within 90 days of its last counted call (a third
    target raise in two months is the same call, not three)."""
    keep, last = [], {}
    for r in sorted(rows, key=lambda r: r["date"]):
        k = (r.get("firm"), r["ticker"], r.get("dir"))
        d = dt.date.fromisoformat(r["date"][:10])
        if k in last and (d - last[k]).days <= days:
            continue
        last[k] = d
        keep.append(r)
    return keep


def _tail(k, n):
    """How often luck alone (a coin) gets k or more of n right."""
    from math import comb
    return sum(comb(n, i) for i in range(k, n + 1)) / 2 ** n if n else 1.0


def hurdle(N):
    """The luck hurdle for the best of N players (pattern_lab's rule): sqrt(2 ln N), never below 2."""
    from math import log, sqrt
    return round(max(2.0, sqrt(2 * log(max(N, 2)))), 2)


def _halves(c3):
    """Older and newer half of the graded calls: each must be right more than half the time with a positive edge."""
    if len(c3) < MIN_N:
        return None
    rows = sorted(c3, key=lambda r: r["date"])
    h = len(rows) // 2
    out = []
    for part in (rows[:h], rows[h:]):
        e = [r["dir"] * r["vs_group_3m"] for r in part if r.get("vs_group_3m") is not None]
        out.append(sum(bool(r["right_3m"]) for r in part) / len(part) > 0.5 and (not e or float(np.mean(e)) > 0))
    return all(out)


def luck(rec, N, family="players"):
    """Add how sure a record is, given that N players of its kind were graded, and its final status."""
    from statistics import NormalDist
    n = rec.get("n", 0)
    if not n:
        return rec
    p = _tail(rec["right_3m"], n)
    z = NormalDist().inv_cdf(min(max(1 - p, 1e-12), 1 - 1e-12)) if p < 1 else -9.0
    hz = hurdle(N)
    rec.update({"p_luck": round(p, 4), "z": round(z, 2), "hurdle_z": hz, "graded_in_family": N, "family": family,
                "lucky_expected": round(N * p, 1)})
    rec["beats_luck"] = bool(n >= MIN_N and z >= hz and rec.get("halves_agree"))
    rec["status"] = status(rec)
    return rec


def _rec(rows):
    """One record from graded calls (dir != 0), repeats counted once."""
    rows = _distinct([r for r in rows if r.get("dir")])
    c3 = [r for r in rows if r.get("right_3m") is not None]
    c6 = [r for r in rows if r.get("right_6m") is not None]
    if not c3:
        return {"n": 0, "status": "new"}
    e3 = [r["dir"] * r["vs_group_3m"] for r in c3 if r.get("vs_group_3m") is not None]
    out = {"n": len(c3), "right_3m": sum(bool(r["right_3m"]) for r in c3),
           "avg_edge_3m_pts": round(float(np.mean(e3)), 1) if e3 else None,
           "median_edge_3m_pts": round(float(np.median(e3)), 1) if e3 else None,
           "after_a_run": sum(1 for r in c3 if r.get("after_a_run")),
           "first": min(r["date"] for r in c3), "last": max(r["date"] for r in c3)}
    e6 = [r["dir"] * r["vs_group_6m"] for r in c6 if r.get("vs_group_6m") is not None]
    if c6:
        out.update({"n_6m": len(c6), "right_6m": sum(bool(r["right_6m"]) for r in c6),
                    "avg_edge_6m_pts": round(float(np.mean(e6)), 1) if e6 else None})
    out["halves_agree"] = _halves(c3)
    out["status"] = status(out)  # 'follow' only once luck() has checked it against the others graded
    return out


def status(rec):
    n = rec.get("n", 0)
    if n < MIN_N:
        return "new"
    hit = rec["right_3m"] / n
    edge = rec.get("avg_edge_3m_pts")
    if hit <= 0.5 or (edge is not None and edge <= 0):
        return "bench"
    if hit >= 0.6 and (edge is None or edge >= FOLLOW_EDGE) and rec.get("beats_luck"):
        return "follow"
    return "watch"


def _family(recs, family):
    """The luck check across one kind of player (banks, funds, people): N = every one graded."""
    N = sum(1 for r in recs.values() if r.get("n"))
    for r in recs.values():
        luck(r, N, family)
    return recs


def records(doc=None):
    """Per firm: overall, by kind of call, and per stock."""
    doc = doc or _load(GRADES, {})
    by = {}
    for r in (doc.get("grades") or {}).values():
        by.setdefault(r["firm"], []).append(r)
    out = {}
    for f, rows in by.items():
        rec = _rec(rows)
        rec["calls_logged"] = len(rows)
        rec["by_kind"] = {k: _rec([r for r in rows if r["kind"] == k]) for k in sorted({r["kind"] for r in rows})}
        rec["by_stock"] = {t: _rec([r for r in rows if r["ticker"] == t]) for t in sorted({r["ticker"] for r in rows})}
        rec["covers"] = sorted({r["ticker"] for r in rows})
        rec["analysts"] = sorted({r["analyst"] for r in rows if r.get("analyst")})[:6]
        out[f] = rec
    return _family(out, "banks")


def record_line(name, rec, ticker=None):
    """'Jefferies: right 8 of 13 calls on our stocks vs their group over 3 months (avg +4.2 pts) ...'"""
    if not rec or not rec.get("n"):
        return f"{name}: no graded calls on our stocks yet"
    s = f"{name}: right {rec['right_3m']} of {rec['n']} calls on our stocks vs their group over 3 months"
    if rec.get("avg_edge_3m_pts") is not None:
        s += f" (avg {rec['avg_edge_3m_pts']:+.1f} pts)"
    if rec.get("n_6m"):
        s += f", {rec['right_6m']} of {rec['n_6m']} over 6 months"
    if rec.get("after_a_run"):
        s += f"; {rec['after_a_run']} came after a 10-pt run the same way (late)"
    t = (rec.get("by_stock") or {}).get(ticker) if ticker else None
    if t and t.get("n"):
        s += f"; on {ticker}: {t['right_3m']} of {t['n']}"
    if rec.get("p_luck") is not None and rec["right_3m"] / rec["n"] > 0.5:
        fam = rec.get("family") or "players"
        s += (f"; how sure: luck alone does this well {rec['p_luck']:.0%} of the time, so of the {rec['graded_in_family']} {fam} graded "
              f"about {rec['lucky_expected']:g} would by chance")
        if rec.get("beats_luck"):
            s += f"; beats luck (z {rec['z']:.1f} vs the {rec['hurdle_z']:.1f} bar, both halves agree)"
        elif rec.get("n", 0) >= MIN_N and rec["right_3m"] / rec["n"] > 0.5:
            s += (f"; not proven (z {rec['z']:.1f}, the bar is {rec['hurdle_z']:.1f}"
                  + ("" if rec.get("halves_agree") else ", and its two halves disagree") + ")")
    s += f" [{({'follow': 'FOLLOW', 'bench': 'BENCHED: no better than chance', 'watch': 'watch: could be luck', 'new': 'too few to judge'})[rec['status']]}]"
    return s


# ------------------------------------------------------------------ funds: their 13F adds and cuts, graded
ETF_MGR = re.compile(r"MIRAE ASSET|GLOBAL X|VAN ECK|VANECK|SPROTT|ALPS ADVISORS|RANGE FUND|AMPLIFY|EXCHANGE TRADED CONCEPTS|"
                     r"PROSHARES|DIREXION|INVESCO|ISHARES|WISDOMTREE|FIRST TRUST", re.I)
# banks, brokers, wealth platforms and market makers: their 13F is clients' money, hedges and inventory, not a view
NOT_VIEWS = re.compile(r"GOLDMAN SACHS GROUP|JPMORGAN CHASE|MORGAN STANLEY|BANK OF AMERICA|CITIGROUP|WELLS FARGO|UBS GROUP|UBS AG|"
                       r"BNP PARIBAS|BARCLAYS|CREDIT SUISSE|ROYAL BANK OF CANADA|TORONTO.DOMINION|BANK OF MONTREAL|CANADIAN IMPERIAL|"
                       r"BANK OF NOVA SCOTIA|NATIONAL BANK OF CANADA|NOMURA|MIZUHO|HSBC|SOCIETE GENERALE|MITSUBISHI UFJ|SUMITOMO MITSUI|"
                       r"JANE STREET|CITADEL SECURITIES|SUSQUEHANNA|VIRTU|OPTIVER|\bIMC\b|HUDSON RIVER|JUMP FINANCIAL|TWO SIGMA SECURITIES|"
                       r"GTS SECURITIES|FLOW TRADERS|WOLVERINE|PEAK6|SIMPLEX|\bXTX\b|\bDRW\b|TOWER RESEARCH|CUBIST|"
                       r"RAYMOND JAMES FIN|STIFEL FIN|LPL FINANCIAL|AMERIPRISE|EDWARD JONES|ENVESTNET|INTERACTIVE BROKERS|"
                       r"CHARLES SCHWAB|COMMONWEALTH EQUITY|CETERA|OSAIC|CANADA LIFE|SUN LIFE|MANULIFE|PRUDENTIAL FIN|METLIFE", re.I)
OURS = CORE + ["OKLO", "SMR", "NNE"]


def _fund_path():
    import bigdata
    return bigdata.path("sec13f", "fund_grades.json")  # VM disk: tens of thousands of rows, never saved to GitHub


def grade_funds(px):
    """Each fund's 13F move in one of our stocks (new position, sold out, +25% or more, -25% or more; index giants and
    ETF managers left out: they follow money, not views), graded from the day after its 13F went public: the stock vs
    its group over 3 and 6 months. Small stakes (under 0.3% of the stock's 13F-reported shares) are skipped."""
    import holders13f
    path = _fund_path()
    doc = _load(path, {"grades": {}})
    g_all = doc.setdefault("grades", {})
    qs = holders13f.quarters()
    lines = {}
    for (p0, q0), (p1, q1) in zip(qs, qs[1:]):
        gap = (dt.date.fromisoformat(p1) - dt.date.fromisoformat(p0)).days
        if not 80 <= gap <= 100:
            continue
        filed = q1.get("filed") or {}
        for t in OURS:
            if px is None or t not in px:
                continue
            now_h, old_h = (q1.get("holders") or {}).get(t) or {}, (q0.get("holders") or {}).get(t) or {}
            tot = max(sum(h[1] for h in now_h.values()), sum(h[1] for h in old_h.values()), 1.0)
            for cik in set(now_h) | set(old_h):
                n, o = now_h.get(cik) or [None, 0.0, 0.0], old_h.get(cik) or [None, 0.0, 0.0]
                mgr = n[0] or o[0] or "?"
                if holders13f.INDEX.search(mgr) or ETF_MGR.search(mgr) or NOT_VIEWS.search(mgr) or max(n[1], o[1]) / tot < 0.003:
                    continue
                if o[1] <= 0:
                    d, what = 1, "new position"
                elif n[1] <= 0:
                    d, what = -1, "sold out"
                else:
                    ch = n[1] / o[1] - 1
                    if abs(ch) < 0.25:
                        continue
                    d, what = (1, f"added {ch:.0%}") if ch > 0 else (-1, f"cut {-ch:.0%}")
                key = f"{cik}|{t}|{p1}"
                if (g_all.get(key) or {}).get("final"):
                    continue
                pub = filed.get(cik) or str(dt.date.fromisoformat(p1) + dt.timedelta(days=45))
                if t not in lines:
                    c = px[t].dropna()
                    gi, gname = _group_index(px, t)
                    lines[t] = (c, gi.reindex(c.index).ffill())
                r = _grade_one({"date": str(dt.date.fromisoformat(pub) + dt.timedelta(days=1))}, *lines[t])
                if r is None:
                    continue
                r.update({"dir": d, "firm": mgr, "cik": cik, "ticker": t, "date": pub, "period": p1, "what": what, "kind": "13F",
                          "share_of_13f": round(max(n[1], o[1]) / tot, 4)})
                for h in ("3m", "6m"):
                    v = r.get(f"vs_group_{h}")
                    if v is not None:
                        r[f"right_{h}"] = bool(d * v > 0)
                r["after_a_run"] = bool(d * r["before_20d_vs_group"] >= RUN)
                g_all[key] = r
    doc["built"] = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    doc["quarters"] = [p for p, _ in qs]
    _save(path, doc)
    return doc


def fund_records(doc=None):
    doc = doc or _load(_fund_path(), {"grades": {}})
    by = {}
    for r in (doc.get("grades") or {}).values():
        by.setdefault(r["cik"], []).append(r)
    out = {}
    for cik, rows in by.items():
        rec = _rec(rows)
        rec.update({"name": sorted(rows, key=lambda r: r["date"])[-1]["firm"], "covers": sorted({r["ticker"] for r in rows}),
                    "by_stock": {t: _rec([r for r in rows if r["ticker"] == t]) for t in sorted({r["ticker"] for r in rows})},
                    "copy": copy_record(rows)})
        out[cik] = rec
    _copy_luck(out)
    return _family(out, "funds")


# ------------------------------------------------------------------ would copying them have paid? (Faudel, Dec 1 2026, #7)
# "Check whether copying them with a delay would still have paid ... judge them by their record and risk after the luck
# check, not by their best month." A 13F is public 45+ days after the quarter: copying means buying the day after it went
# public, long after the fund bought. Each add or new position is copied from that day for 3 months and measured against
# the S&P (official prices, adjusted, 0.2% round-trip costs). One fund's adds in one quarter are one bet. Risk = how widely
# the bets spread (their standard deviation) and the worst bet. A fund's copy record pays only if its t clears the luck
# bar of every fund with a copy record (family fund_copy) AND both halves of its record are positive.
COPY_COST, COPY_MIN = 0.2, 8
COPY_SPLIT = "2021-07-01"


def copy_fields(doc, load=None):
    """Fill each graded 13F move with the stock's own return and the S&P's over the 3 and 6 months after its copy day
    (official adjusted prices, officialdaily). Rows already filled are skipped. Returns how many rows changed."""
    import pandas as pd
    rows = [r for r in (doc.get("grades") or {}).values() if r.get("base_day")
            and ("ret_3m" not in r or (r.get("final") and "ret_6m" not in r))]
    if not rows:
        return 0
    if load is None:
        import officialdaily
        load = officialdaily.load
    tks = sorted({r["ticker"] for r in rows} | {"SPY"})
    R = load(tks, min(r["base_day"] for r in rows), None, "ret")
    if R is None or not len(R) or "SPY" not in R:
        return 0
    I = (1 + R.fillna(0)).cumprod()
    n = 0
    for r in rows:
        t = r["ticker"]
        if t not in I:
            continue
        i = int(I.index.searchsorted(pd.Timestamp(r["base_day"])))
        if i >= len(I.index):
            continue
        for name, h in (("3m", H3), ("6m", H6)):
            if i + h < len(I.index) and f"ret_{name}" not in r:
                r[f"ret_{name}"] = round(float(I[t].iloc[i + h] / I[t].iloc[i] - 1) * 100, 2)
                r[f"spy_{name}"] = round(float(I["SPY"].iloc[i + h] / I["SPY"].iloc[i] - 1) * 100, 2)
                n += 1
    return n


def _t(vals):
    if len(vals) < 3:
        return None
    sd = float(np.std(vals, ddof=1))
    return round(float(np.mean(vals)) / (sd / np.sqrt(len(vals))), 2) if sd > 0 else None


def copy_record(rows, cost=COPY_COST):
    """Copying the fund's adds and new positions from the day after its 13F went public, for 3 months, vs the S&P."""
    adds = [r for r in rows if r.get("dir") == 1 and r.get("ret_3m") is not None and r.get("spy_3m") is not None]
    if not adds:
        return {"bets": 0}
    bets, first = {}, {}
    for r in adds:
        k = (r.get("cik"), r.get("period"))
        bets.setdefault(k, []).append(r["ret_3m"] - r["spy_3m"] - cost)
        first[k] = min(first.get(k, r["date"]), r["date"])
    ex = [v for _, v in sorted((first[k], float(np.mean(v))) for k, v in bets.items())]
    h = len(ex) // 2
    out = {"bets": len(ex), "moves": len(adds), "avg_vs_spy_3m_pct": round(float(np.mean(ex)), 2),
           "median_vs_spy_3m_pct": round(float(np.median(ex)), 2), "beat_spy_pct": round(100 * sum(v > 0 for v in ex) / len(ex)),
           "t": _t(ex), "risk_sd_pct": round(float(np.std(ex, ddof=1)), 2) if len(ex) > 1 else None,
           "worst_bet_pct": round(min(ex), 2), "best_bet_pct": round(max(ex), 2),
           "halves_pct": [round(float(np.mean(ex[:h])), 2), round(float(np.mean(ex[h:])), 2)] if h else None,
           "from": min(first.values()), "to": max(first.values())}
    cuts = [r for r in rows if r.get("dir") == -1 and r.get("ret_3m") is not None and r.get("spy_3m") is not None]
    if cuts:
        out["after_cuts_vs_spy_3m_pct"] = round(float(np.mean([r["ret_3m"] - r["spy_3m"] for r in cuts])), 2)
        out["cuts"] = len(cuts)
    return out


def _copy_luck(recs):
    """The luck bar across every fund with a copy record (COPY_MIN+ bets), and each record's verdict."""
    N = sum(1 for r in recs.values() if (r.get("copy") or {}).get("bets", 0) >= COPY_MIN)
    bar = round(max(2.0, float(np.sqrt(2 * np.log(max(N, 2))))), 2)
    for r in recs.values():
        c = r.get("copy") or {}
        if c.get("bets", 0) < COPY_MIN:
            c["verdict"] = f"too few bets ({c.get('bets', 0)} of {COPY_MIN})"
            continue
        c.update({"bar": bar, "family": "fund_copy", "funds_in_family": N})
        hv = c.get("halves_pct") or [0, 0]
        c["pays"] = bool(c.get("t") is not None and c["t"] >= bar and hv[0] > 0 and hv[1] > 0)
        c["verdict"] = ("copying paid, past the luck check" if c["pays"] else
                        "copying lost to the S&P" if c["avg_vs_spy_3m_pct"] <= 0 else "no better than luck")
    return recs


def copy_summary(doc=None, recs=None):
    """Copying all funds' adds pooled, the funds that pass, and the best and worst records, for the Saturday report."""
    doc = doc or _load(_fund_path(), {"grades": {}})
    recs = recs or fund_records(doc)
    pooled = copy_record(list((doc.get("grades") or {}).values()))
    ranked = sorted(((r.get("copy") or {}).get("t") or -99, cik) for cik, r in recs.items() if (r.get("copy") or {}).get("bets", 0) >= COPY_MIN)
    def line(cik):
        r = recs[cik]
        c = r["copy"]
        return {"fund": r["name"].title(), "bets": c["bets"], "avg_vs_spy_3m_pct": c["avg_vs_spy_3m_pct"], "t": c.get("t"),
                "risk_sd_pct": c.get("risk_sd_pct"), "worst_bet_pct": c.get("worst_bet_pct"), "halves_pct": c.get("halves_pct"),
                "verdict": c.get("verdict"), "record_status": r.get("status")}
    return {"pooled": pooled, "funds_with_copy_record": len(ranked), "pass": [line(c) for _, c in ranked if recs[c]["copy"].get("pays")],
            "top": [line(c) for _, c in ranked[::-1][:5]], "bottom": [line(c) for _, c in ranked[:3]],
            "bar": next((recs[c]["copy"].get("bar") for _, c in ranked), None)}


_FUND_CACHE = {}


def fund_moves(ticker, doc=None, recs=None, top=3):
    """The latest quarter's 13F moves in this stock by funds with 10+ graded 13F moves (followed first), for the team."""
    if doc is None:  # the grades file is big after the backfill: read it once per change, not once per news item
        try:
            m = os.path.getmtime(_fund_path())
        except Exception:
            return None
        if _FUND_CACHE.get("m") != m:
            d_ = _load(_fund_path(), {"grades": {}})
            _FUND_CACHE.update({"m": m, "doc": d_, "recs": fund_records(d_)})
        doc, recs = _FUND_CACHE["doc"], recs or _FUND_CACHE["recs"]
    recs = recs or fund_records(doc)
    rows = [r for r in (doc.get("grades") or {}).values() if r["ticker"] == ticker]
    if not rows:
        return None
    last = max(r["period"] for r in rows)
    mv = [r for r in rows if r["period"] == last and (recs.get(r["cik"]) or {}).get("status") in ("follow", "watch", "bench")]
    order = {"follow": 0, "watch": 1, "bench": 2}
    mv.sort(key=lambda r: (order.get(recs[r["cik"]]["status"], 2), -r.get("share_of_13f", 0)))
    out = [f"{r['firm'].title()} {r['what']} in {ticker} (13F for {last}, public {r['date']}); its past 13F moves in our stocks: "
           + record_line("x", recs[r["cik"]]).split(": ", 1)[1] for r in mv[:top]]
    return out or None


# ------------------------------------------------------------------ the registry
def _patterns(p):
    """News patterns: case-sensitive proper names (headlines capitalise them), plus a case-blind match for long ones."""
    pats = []
    for a in (p.get("news") or []):
        a = str(a).strip()
        if len(a) >= 3:
            pats.append(re.compile(r"(?<![A-Za-z0-9])" + re.escape(a) + r"(?![A-Za-z0-9])", 0 if len(a) < 9 else re.I))
    for s in (p.get("symbols") or []):
        pats.append(re.compile(r"(?<![A-Za-z0-9$.])\$?" + re.escape(s) + r"(?![A-Za-z0-9])"))
    return pats


def _holder_stakes(match, ppl=None, so=None):
    """{ticker: share held} for holder-name patterns, from the holder lists (people.py) and the 13F data sets."""
    out = {}
    if not match:
        return out
    rx = re.compile("|".join(re.escape(m) for m in match), re.I)
    for d in (ppl or []):
        for h in (d.get("top_holders") or []):
            if rx.search(str(h.get("Holder") or "")) and h.get("pctHeld") is not None:
                out[d["ticker"]] = max(out.get(d["ticker"], 0), round(float(h["pctHeld"]), 4))
    for t, n in ((so or {}).get("names") or {}).items():
        for h in (n.get("top") or []):
            if rx.search(str(h.get("manager") or "")):
                out.setdefault(t + " (13F share)", round(float(h.get("share_of_13f") or 0), 4))
    return out


def build(px=None):
    """Nightly: grade the analysts, merge the seed, our files and the Hunter's confirmations into memory/players.json."""
    gdoc = grade(px) if px is not None else _load(GRADES, {})
    recs = records(gdoc)
    try:
        fdoc = grade_funds(px) if px is not None else _load(_fund_path(), {"grades": {}})
        try:  # each move's own return and the S&P's, for the copy-with-a-delay test (official prices)
            if copy_fields(fdoc):
                _save(_fund_path(), fdoc)
        except Exception as e:
            print("fund copy fields", type(e).__name__, str(e)[:120])
        frec = fund_records(fdoc)
    except Exception as e:
        print("fund grading", e)
        fdoc, frec = {"grades": {}}, {}
    try:
        ingest_hunter_claims()
        crec = claim_records(grade_claims(px))
    except Exception as e:
        print("claims", e)
        crec = {}
    seed = _load(SEED, {}).get("players", [])
    ppl = [_load(p, {}) for p in glob.glob(os.path.join(ROOT, "memory", "people", "*.json"))]
    try:
        import holders13f
        so = holders13f.load()
    except Exception:
        so = {}
    try:
        import hunt
        confirmed = hunt.results("players")
    except Exception:
        confirmed = []
    players = {}
    for p in seed:
        q = dict(p)
        q["holds"] = _holder_stakes(p.get("holder_match"), ppl, so)
        q["source"] = "seed"
        if p.get("holder_match") and p.get("graded") and frec:  # a seed fund's 13F moves, across its filing entities
            rx = re.compile("|".join(re.escape(m) for m in p["holder_match"]), re.I)
            rows = [r for r in (fdoc.get("grades") or {}).values() if rx.search(r.get("firm") or "")]
            if rows:
                q["record"] = luck(_rec(rows), sum(1 for r in frec.values() if r.get("n")), "funds")
                q["record"]["graded_on"] = "its 13F adds and cuts in our stocks"
        players[q["id"]] = q
    seed_rx = [re.compile("|".join(re.escape(m) for m in p["holder_match"]), re.I) for p in seed if p.get("holder_match")]
    for cik, rec in frec.items():  # other funds with a real record (8+ graded 13F moves)
        if rec.get("n", 0) >= 8 and not any(rx.search(rec["name"]) for rx in seed_rx):
            pid = f"fund:{cik}"
            players[pid] = {"id": pid, "name": rec["name"].title(), "kind": "fund (13F)", "role": f"13F filer holding {', '.join(rec['covers'][:6])}",
                            "news": [], "symbols": [], "tickers": rec["covers"], "graded": True, "record": rec, "status": "confirmed",
                            "source": "SEC 13F data sets", "makes_money_from": "fees and performance",
                            "forced_moves": "13F within 45 days of each quarter end"}
    for f, rec in recs.items():  # every analyst firm that covers our stocks, from the actions on file
        pid = "firm:" + _norm(f).replace(" ", "-")
        players[pid] = {"id": pid, "name": f, "kind": "bank analyst", "role": f"covers {', '.join(rec['covers'])}",
                        "news": FIRMS.get(f, [f]), "symbols": [], "tickers": rec["covers"], "graded": True,
                        "makes_money_from": "its bank's trading and underwriting",
                        "forced_moves": "ratings cluster around earnings and deals; a bank that just underwrote an offering usually starts or keeps a Buy",
                        "record": rec, "status": "confirmed", "source": "analyst actions on file", "analysts": rec.get("analysts")}
    names = {_norm(p["name"]): pid for pid, p in players.items()}
    for h in confirmed:  # the Hunter's checks: confirmed with a source, where they publish
        n = _norm(h.get("name"))
        if not n:
            continue
        pid = names.get(n) or next((pid for k, pid in names.items() if n in k or k in n), None)
        if not pid:
            pid = "hunter:" + n.replace(" ", "-")[:40]
            players[pid] = {"id": pid, "name": h["name"], "news": [h["name"]], "symbols": [], "graded": h.get("kind") not in ("ETF", "regulator", "customer"),
                            "source": "Hunter"}
            names[n] = pid
        p = players[pid]
        for f in ("kind", "role", "tickers", "makes_money_from", "forced_moves", "publishes", "note"):
            if h.get(f):
                p[f] = h[f]
        if h.get("confirmed") and (h.get("sources") or h.get("source")):
            p["status"] = "confirmed"
            p["sources"] = h.get("sources") or [h.get("source")]
            p.pop("to_confirm", None)
        elif h.get("confirmed") is False:
            p["status"] = "not confirmed"
            p["hunter_note"] = h.get("note")
    for p in players.values():
        cr = crec.get(_norm(p.get("name")))
        if cr and cr.get("n") and p.get("kind") != "bank analyst":
            p["record"] = cr
        if p.get("graded") and "record" not in p:
            p["record"] = {"n": 0, "status": "new", "note": "graded once its calls are logged (claims log; 13F adds and cuts)"}
        if p.get("record"):
            p["follow"] = p["record"].get("status", "new")
    doc = {"built": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "about": __doc__.split("\n\n")[0],
           "how_graded": __doc__.split("\n\n")[1], "follow_bench_rule": __doc__.split("\n\n")[2],
           "players": players}
    _save(OUT, doc)
    _INDEX.clear()
    fl = sorted((p["name"] for p in players.values() if p.get("follow") == "follow"))
    bn = sorted((p["name"] for p in players.values() if p.get("follow") == "bench"))
    qs = fdoc.get("quarters") or []
    return {"built": doc["built"], "players": len(players), "confirmed": sum(1 for p in players.values() if p.get("status") == "confirmed"),
            "to_confirm": sum(1 for p in players.values() if p.get("status") == "to confirm"),
            "analyst_calls_graded": sum(1 for g in (gdoc.get("grades") or {}).values() if g.get("dir") and g.get("right_3m") is not None),
            "fund_moves_graded": sum(1 for g in (fdoc.get("grades") or {}).values() if g.get("right_3m") is not None),
            "quarters_13f": {"n": len(qs), "oldest": qs[0] if qs else None, "newest": qs[-1] if qs else None},
            "banks_graded": sum(1 for r in recs.values() if r.get("n")), "luck_bar_banks": hurdle(sum(1 for r in recs.values() if r.get("n"))),
            "follow": fl, "bench": bn, "fund_copy": _safe_copy_summary(fdoc, frec)}


def _safe_copy_summary(fdoc, frec):
    try:
        return copy_summary(fdoc, frec)
    except Exception as e:
        return {"error": f"{type(e).__name__}: {str(e)[:120]}"}


def load():
    return _load(OUT, {}).get("players") or {}


def feeds():
    """Where confirmed players publish, as RSS (fund letters, Substack, podcasts, their own sites): [(name, url, tickers)].
    X is never read; a player who posts only there is followed through these other places."""
    out = {}
    for p in load().values():
        if p.get("status") != "confirmed":
            continue
        for pub in (p.get("publishes") or []):
            u = (pub.get("rss") if isinstance(pub, dict) else None) or ""
            if u.startswith("http") and not re.search(r"(^|//)(www\.)?(x|twitter)\.com/", u):
                out[u] = (p["name"], u, list(p.get("tickers") or []))
    return sorted(out.values())


_INDEX = {}


def _index():
    """Confirmed players and their headline patterns (rebuilt when the file changes)."""
    try:
        m = os.path.getmtime(OUT)
    except Exception:
        return []
    if _INDEX.get("m") != m:
        ps = [p for p in load().values() if p.get("status") == "confirmed"]
        _INDEX.clear()
        _INDEX.update({"m": m, "rows": [(p, _patterns(p)) for p in ps]})
    return _INDEX["rows"]


def mentions(text):
    text = text or ""
    return [p for p, pats in _index() if any(x.search(text) for x in pats)]


RATING_HEADLINE = re.compile(r"upgrad|downgrad|initiat|coverage|reiterat|maintain|price target|\bPT\b|outperform|overweight|"
                             r"underweight|underperform|equal.weight|\bneutral\b|\bbuy rating|sell rating|target to \$", re.I)


def note(p, ticker=None):
    """One plain line for the team: who, what they are, and their record (or why they aren't graded)."""
    s = f"{p['name']} ({p.get('kind', 'player')}: {p.get('role', '')})"
    if p.get("holds"):
        hs = sorted(((k, v) for k, v in p["holds"].items() if "13F" not in k), key=lambda kv: -kv[1])[:4]
        if hs:
            s += "; holds " + ", ".join(f"{k} {v:.1%}" for k, v in hs)
    if p.get("forced_moves") and p.get("kind") != "bank analyst":
        s += f"; forced to act by: {p['forced_moves']}"
    if p.get("record") and p["record"].get("n"):
        s += ". Record: " + record_line(p["name"], p["record"], ticker).split(": ", 1)[1]
    elif p.get("graded") is False and p.get("why_not_graded"):
        s += f". Not graded: {p['why_not_graded']}"
    return s


def _relevant(p, ticker, text):
    if p.get("in_map"):
        return False  # agencies and partners already reach the team through the sector map
    if p.get("kind") in ("customer", "partner", "producer") and ticker and ticker not in (p.get("tickers") or []):
        return False
    return True


def for_news(mat, ticker=None):
    """Players named in the news the team is about to discuss, each with its record. None when nobody is named."""
    seen, lines = set(), []
    for m in mat[:4]:
        text = f"{m.get('title') or ''} {m.get('summary') or ''}"
        for p in mentions(text):
            if p["id"] in seen or not _relevant(p, ticker, text):
                continue
            seen.add(p["id"])
            lines.append(note(p, ticker))
    if not lines:
        return None
    return {"players": lines[:5], "how_to_use": ("Who is behind this news and their record on our stocks (graded vs each stock's group over "
                                                 "3 and 6 months, from the day after; 'late' = after a 10-pt run). Funds that publish to "
                                                 "attract investors usually talk up what they own. A benched player's call is no better than chance.")}


def queue_rank(item):
    """+1 if a FOLLOW player is named (front of the news queue), -1 if only benched ones are, else 0."""
    ps = [p for p in mentions(f"{item.get('title') or ''} {item.get('summary') or ''}") if p.get("follow")]
    if any(p["follow"] == "follow" for p in ps):
        return 1
    if ps and all(p["follow"] == "bench" for p in ps):
        return -1
    return 0


def scout_tag(item):
    """A short tag for the News Scout's line when a graded player is named, e.g. '[Jefferies: right 8 of 13, 3 months]'."""
    tags = []
    for p in mentions(f"{item.get('title') or ''}"):
        r = p.get("record") or {}
        if r.get("n"):
            tags.append(f"{p['name']}: right {r['right_3m']} of {r['n']} vs group over 3 months, {r['status']}")
    return (" [" + "; ".join(tags[:2]) + "]") if tags else ""


def hold_back(item, active=False):
    """True when a headline is only a benched firm's rating or target call and we hold nothing in the stock: it is
    logged (and keeps being graded) but doesn't reach the agents."""
    if active:
        return False
    title = item.get("title") or ""
    if not RATING_HEADLINE.search(title):
        return False
    ps = [p for p in mentions(title) if p.get("kind") == "bank analyst"]
    return bool(ps) and all(p.get("follow") == "bench" for p in ps)


# ------------------------------------------------------------------ the claims log + talk against holdings
def claim(who, ticker, when, said, kind="statement", direction=None, source=None, url=None, due=None, by=None):
    """Log one public claim (who, when, which stock, what they said, the source). Deduped by who+stock+day+words."""
    doc = _load(CLAIMS, {"claims": []})
    cid = hashlib.sha1(f"{who}|{ticker}|{str(when)[:10]}|{_norm(said)[:120]}".encode()).hexdigest()[:12]
    if any(c.get("id") == cid for c in doc["claims"]):
        return cid
    c = {"id": cid, "who": who, "ticker": ticker, "when": str(when)[:16], "said": str(said)[:300], "kind": kind,
         "dir": direction, "source": source, "url": url, "due": due, "logged_by": by or "bot", "checks": {}}
    c["checks"].update(talk_vs_holdings(c))
    doc["claims"].append(c)
    del doc["claims"][:-3000]
    _save(CLAIMS, doc)
    return cid


def talk_vs_holdings(c, reg=None, so=None):
    """Do they hold it (a bullish claim from a holder is 'talking their book')? What did their next 13F show (said
    one thing, did another)?"""
    reg = reg if reg is not None else load()
    p = reg.get(c.get("who")) or next((q for q in reg.values() if _norm(q.get("name")) == _norm(c.get("who"))), None)
    out = {}
    if not p or not c.get("ticker"):
        return out
    if p.get("kind") == "bank analyst":
        return out  # a bank's 13F is mostly its clients' money, not a book its analysts talk
    held = {k.split(" ")[0]: v for k, v in (p.get("holds") or {}).items()}
    if c["ticker"] in held:
        out["holds_it"] = held[c["ticker"]]
        if c.get("dir") == 1:
            out["talking_their_book"] = True
    try:
        import holders13f
        so = so or holders13f.load()
    except Exception:
        so = so or {}
    rx = re.compile("|".join(re.escape(m) for m in (p.get("holder_match") or [])) or r"(?!x)x", re.I)
    for ch in ((so.get("changes_vs_prev") or {}).get(c["ticker"]) or []):
        if rx.search(str(ch.get("manager") or "")) and so.get("period", "") >= str(c.get("when", ""))[:10]:
            did = 1 if ch["shares_change"] > 0 else -1
            out["next_13f"] = f"{'added' if did > 0 else 'cut'} {abs(ch['shares_change']):,} shares by {so['period']}"
            if c.get("dir") and did != c["dir"]:
                out["said_one_thing_did_another"] = True
    return out


def grade_claims(px):
    """Claims about a stock with a direction are graded like analyst calls (vs its group over 3 and 6 months from the
    day after); claims the Hunter checked against what happened by their own date ("outcome": true/false) count as
    right or wrong. Extra credit is noted when the claim came before our other sources had the story."""
    doc = _load(CLAIMS, {"claims": []})
    lines = {}
    for c in doc["claims"]:
        if (c.get("grade") or {}).get("final"):
            continue
        if c.get("outcome") is not None:
            c["grade"] = {"final": True, "right_3m": bool(c["outcome"]), "dir": c.get("dir") or 1, "date": str(c["when"])[:10],
                          "ticker": c.get("ticker") or "-", "firm": c.get("who"), "by_own_date": True}
            continue
        t, d = c.get("ticker"), c.get("dir")
        if not t or not d or px is None or t not in px:
            continue
        if t not in lines:
            cl = px[t].dropna()
            gi, gname = _group_index(px, t)
            lines[t] = (cl, gi.reindex(cl.index).ffill())
        r = _grade_one({"date": str(c["when"])[:10]}, *lines[t])
        if r is None:
            continue
        r.update({"dir": d, "date": str(c["when"])[:10], "ticker": t, "firm": c.get("who")})
        for h in ("3m", "6m"):
            v = r.get(f"vs_group_{h}")
            if v is not None:
                r[f"right_{h}"] = bool(d * v > 0)
        r["after_a_run"] = bool(d * r["before_20d_vs_group"] >= RUN)
        c["grade"] = r
    _save(CLAIMS, doc)
    return doc


def claim_records(doc=None):
    doc = doc or _load(CLAIMS, {"claims": []})
    by = {}
    for c in doc.get("claims") or []:
        if c.get("grade"):
            by.setdefault(_norm(c.get("who")), []).append(c["grade"])
    return _family({w: _rec(rows) for w, rows in by.items()}, "people")


def ingest_hunter_claims():
    """Claims the Hunter logged (research/hunt/claims.json) go into the claims log with their checks."""
    try:
        import hunt
        found = hunt.results("claims")
    except Exception:
        found = []
    n = 0
    for h in found:
        if h.get("who") and h.get("when") and h.get("said"):
            claim(h["who"], (h.get("ticker") or "").upper() or None, h["when"], h["said"], h.get("kind") or "statement",
                  {"up": 1, "down": -1}.get(str(h.get("direction")).lower()), h.get("source"), h.get("url"), h.get("due"), by="Hunter")
            n += 1
    return n


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "records":
        for f, r in sorted(records().items(), key=lambda kv: -kv[1].get("n", 0)):
            print(record_line(f, r))
