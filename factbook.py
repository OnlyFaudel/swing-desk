"""Factbook: the desk's research archive (research/desk_facts.json), delivered to each agent the smart way.

Before (until 2026-11-29) every agent call carried EVERY fact for its role in full: ~27,000 characters for the PM and the
Strategist on every call, growing by a fact every few hours. Important facts got buried and costs grew for nothing.

Now each fact has:
  verdict   one line, the decision-relevant conclusion (written by hand for old facts; first sentence if missing)
  status    live (backs a live rule) | practice (practice book only) | rejected (tested, failed: don't propose again)
            | context (market knowledge) | event (dated; expires) | ops (how the bot itself is running)
  tickers   stocks it is about (found automatically when missing)
  expires   optional YYYY-MM-DD after which it is no longer shown

select(role, text) gives an agent: the full answer for the few facts most relevant to what it is looking at right now
(same tickers, same words), one line for every other fact it is allowed to see, and the rejected ideas as a short
"already tested, don't propose" list. Old-format facts (topic/answer/roles only) keep working.
"""
import json, os, re, datetime as dt

ROOT = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(ROOT, "research", "desk_facts.json")
UNIVERSE = {"CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN", "OKLO", "SMR", "NNE", "LTBR", "ASPI",
            "URG", "NRG", "PEG", "EXC", "GEV", "NVDA", "AMD", "SPY", "SSO", "SGOV", "SRUUF", "URA", "URNM", "XLU"}
STOP = {"the", "and", "for", "with", "that", "this", "from", "our", "are", "was", "not", "but", "its", "has", "have", "into",
        "over", "than", "when", "what", "after", "before", "about", "they", "their", "them", "which", "would", "there", "were",
        "been", "more", "less", "only", "also", "each", "every", "same", "very", "does", "did", "who", "how", "why", "all",
        "any", "one", "two", "new", "day", "days", "stock", "stocks", "trade", "trades", "s&p"}
_cache = {"mtime": None, "facts": []}


def _stem(w):
    for suf in ("ing", "ers", "ies", "es", "ed", "er", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def _words(s):
    return {_stem(w) for w in re.findall(r"[a-z0-9][a-z0-9'-]+", (s or "").lower()) if len(w) > 2 and w not in STOP}


def _tickers(s):
    return sorted({t for t in re.findall(r"\b[A-Z]{2,5}\b", s or "") if t in UNIVERSE})


def _verdict(f):
    v = (f.get("verdict") or "").strip()
    if v:
        return v
    a = re.sub(r"\s+", " ", f.get("answer", "")).strip()
    m = re.match(r"(.{40,240}?[.!?])(\s|$)", a)
    return (m.group(1) if m else a[:220]).strip()


def load():
    try:
        mt = os.path.getmtime(PATH)
        if mt != _cache["mtime"]:
            raw = json.load(open(PATH)).get("facts", [])
            out = []
            for f in raw:
                g = dict(f)
                g["verdict"] = _verdict(f)
                g["status"] = (f.get("status") or "context").lower()
                g["tickers"] = f.get("tickers") or _tickers(f.get("topic", "") + " " + f.get("answer", ""))
                g["_words"] = _words(f.get("topic", "") + " " + g["verdict"] + " " + f.get("answer", "")[:600])
                out.append(g)
            _cache.update(mtime=mt, facts=out)
    except Exception as e:
        print("factbook load", e)
    return _cache["facts"]


def select(role, text="", today=None, full_n=3, max_chars=9000):
    """What one agent should get for one call. `text` is whatever the agent is looking at (its payload as text)."""
    today = str(today or dt.date.today())
    current = [f for f in load() if not (f.get("expires") and f["expires"] < today)]
    facts = [f for f in current if role in f.get("roles", [role])]
    if not facts:
        return {}
    tk = set(_tickers(text))
    ww = _words(text[:20000])

    def score(f):
        w = len(ww & f["_words"])
        base = 2 * len(tk & set(f["tickers"])) + w / 2
        if base < 1:
            return base  # nothing in common with what the agent is looking at
        # live rules and dated events get a small lift; a rejected idea only shows in full when the agent is circling it
        return base + (1 if f["status"] in ("event", "live") else 0) - (2 if f["status"] == "rejected" and w < 3 else 0)
    ranked = sorted(facts, key=score, reverse=True)
    full = [f for f in ranked if score(f) >= 1.5][:full_n]
    out = {"relevant_research_in_full": [f"{f['topic']}: {f['answer']}" for f in full]}
    used = sum(len(x) for x in out["relevant_research_in_full"])
    lines = {"live": [], "event": [], "context": [], "practice": [], "ops": []}
    for f in facts:
        if f not in full and f["status"] != "rejected":
            lines.setdefault(f["status"], []).append(f"{f['topic'][:90]}: {f['verdict']}")
    # every agent gets every rejected idea (one line each), whatever its role: nobody should re-propose them
    rejected = [f["verdict"][:170] for f in current if f["status"] == "rejected" and f not in full]
    for k, label in (("event", "dated_events_to_watch"), ("live", "research_behind_our_live_rules"), ("context", "market_facts_we_checked"),
                     ("practice", "practice_book_only_not_live"), ("ops", "how_the_bot_is_running")):
        keep = []
        for ln in lines.get(k, []):
            if used + len(ln) > max_chars:
                break
            keep.append(ln)
            used += len(ln)
        if keep:
            out[label] = keep
    if rejected:
        out["already_tested_and_rejected_do_not_propose"] = rejected
    out["how_to_use"] = ("This is the desk's own research archive. Facts here were tested on our data; trust them over general "
                         "market lore, cite them by topic, and never propose an idea from the rejected list unless you bring new evidence.")
    return out


def normalize_file(path=PATH):
    """Add verdict/status/tickers fields to facts that lack them (keeps every existing field). Returns how many changed."""
    d = json.load(open(path))
    n = 0
    for f in d.get("facts", []):
        if not f.get("verdict"):
            f["verdict"] = _verdict(f); n += 1
        if not f.get("tickers"):
            f["tickers"] = _tickers(f.get("topic", "") + " " + f.get("answer", ""))
        f.setdefault("status", "context")
    json.dump(d, open(path, "w"), indent=1)
    return n
