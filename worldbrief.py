"""The weekly world brief's graded expectations (Faudel, Dec 1 2026: "every week, write a plain-English world brief
covering the economy (rates, inflation, jobs), politics and policy, AI spending, power demand, weather, and what's
happening in uranium countries. For each item, use the sector map to say how it could hit our stocks and what would
change the view. Turn every claim into a graded expectation, so the team's common sense gets scored too.")

The World Brief agent writes research/world/brief-YYYY-MM-DD.md and appends its expectations to
research/world/expectations.json (never edits old ones):
  {"id", "made" (YYYY-MM-DD), "topic" (economy | policy | ai_spending | power | weather | uranium_countries | other),
   "claim" (one plain sentence), "confidence" (0.5-0.95: how likely the claim is right), "what_would_change_it",
   "kind": "price" with "price": {"ticker", "vs" (optional, e.g. "SPY"), "direction": "up"|"down", "days" (sessions),
                                  "threshold_pct" (optional, default 0)}
        | "fact" with "fact": {"question", "deadline" (YYYY-MM-DD)}}
Price claims are graded here, by code, on official daily prices once their sessions have passed. Fact claims are graded
by the agent after their deadline, with a source, in research/world/grades.json ({"id", "right": true|false, "source",
"graded"}). The score: share right, and the Brier score (0 = perfect, 0.25 = a coin flip), overall and by topic.
"""
import datetime as dt
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.join(ROOT, "research", "world", "expectations.json")
GRADES = os.path.join(ROOT, "research", "world", "grades.json")
OUT = os.path.join(ROOT, "memory", "world_grades.json")


def _items(path, key="items"):
    try:
        d = json.load(open(path))
    except Exception:
        return []
    x = d.get(key) if isinstance(d, dict) else d
    return [i for i in (x or []) if isinstance(i, dict) and i.get("id")]


def grade_price(e, R):
    """{"right", "ret_pct", "from", "to"} once the claim's sessions have passed, else None. R: daily returns (DataFrame)."""
    import pandas as pd
    p = e.get("price") or {}
    t, vs = p.get("ticker"), p.get("vs")
    days = int(p.get("days") or 20)
    if t not in R:
        return None
    r = R[t] - (R[vs] if vs and vs in R else 0)
    r = r[r.index > pd.Timestamp(e["made"])].dropna()
    if len(r) < days:
        return None
    ret = float((1 + r.iloc[:days]).prod() - 1)
    th = float(p.get("threshold_pct") or 0) / 100
    right = ret > th if p.get("direction", "up") == "up" else ret < -th
    return {"right": bool(right), "ret_pct": round(ret * 100, 2), "from": str(r.index[0].date()), "to": str(r.index[days - 1].date())}


def score(rows):
    g = [r for r in rows if r.get("right") is not None]
    if not g:
        return None
    br = sum((float(r.get("confidence") or 0.6) - (1.0 if r["right"] else 0.0)) ** 2 for r in g) / len(g)
    return {"graded": len(g), "right": sum(1 for r in g if r["right"]), "share_right_pct": round(100 * sum(1 for r in g if r["right"]) / len(g)),
            "brier": round(br, 3)}


def run(R=None, today=None):
    today = today or dt.date.today()
    exp = _items(EXP)
    facts = {g["id"]: g for g in _items(GRADES)}
    if R is None and any(e.get("kind") == "price" for e in exp):
        import officialdaily as od
        names = sorted({(e.get("price") or {}).get("ticker") for e in exp if e.get("kind") == "price"} |
                       {(e.get("price") or {}).get("vs") for e in exp if e.get("kind") == "price"} - {None})
        start = min(e["made"] for e in exp)
        R = od.load(names, start, str(today), "ret")
    rows = []
    for e in exp:
        row = {k: e.get(k) for k in ("id", "made", "topic", "claim", "confidence", "kind")}
        if e.get("kind") == "price" and R is not None:
            g = grade_price(e, R)
            if g:
                row.update(g)
        elif e.get("kind") == "fact" and e["id"] in facts:
            row.update(right=bool(facts[e["id"]].get("right")), source=facts[e["id"]].get("source"))
        rows.append(row)
    by = {}
    for r in rows:
        by.setdefault(r.get("topic") or "other", []).append(r)
    out = {"written": str(today), "all": score(rows), "by_topic": {k: score(v) for k, v in by.items() if score(v)},
           "open": sum(1 for r in rows if r.get("right") is None), "rows": rows[-300:]}
    return out


def lines(w):
    if not w or not w.get("rows"):
        return ["The first world brief lands this weekend; its expectations get graded as they come due."]
    a = w.get("all")
    if not a:
        return [f"{len(w['rows'])} expectations on file from the world briefs, none due yet ({w['open']} open)."]
    out = [f"World brief: {a['graded']} expectations graded, {a['right']} right ({a['share_right_pct']}%). Brier score {a['brier']} "
           f"(0 is perfect, 0.25 a coin flip){': better than a coin flip' if a['brier'] < 0.25 else ': no better than a coin flip yet'}. "
           f"{w['open']} still open."]
    for k, v in sorted((w.get("by_topic") or {}).items(), key=lambda kv: -kv[1]["graded"]):
        out.append(f"{k.replace('_', ' ')}: {v['right']} of {v['graded']} right, Brier {v['brier']}.")
    wrong = [r for r in w["rows"] if r.get("right") is False][-3:]
    for r in wrong:
        out.append(f"Wrong: \"{str(r.get('claim'))[:120]}\" ({r.get('made')}{', ' + format(r['ret_pct'], '+.1f') + '%' if r.get('ret_pct') is not None else ''}).")
    return out


def tick(st, now):
    """Every evening: grade what's due (code-graded prices; agent-graded facts are read in)."""
    if st["flags"].get(f"world_grades:{now.date()}") or now.time() < dt.time(19, 0):
        return None
    st["flags"][f"world_grades:{now.date()}"] = True
    if not _items(EXP):
        return None
    w = run(today=now.date())
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(w, open(OUT + ".tmp", "w"), indent=1, default=str)
    os.replace(OUT + ".tmp", OUT)
    st["world_view"] = {"written": w["written"], "all": w["all"], "open": w["open"]}
    return w
