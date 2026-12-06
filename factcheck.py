"""House rule (Faudel, Dec 2 2026): "the team checks every claim I make against official sources before answering, and
tells me straight when I'm wrong. Agreeing with me without checking counts as a miss, and the Saturday report shows how
often they corrected me." (That afternoon four agents had gone along with a GDP release "tomorrow" that BEA's calendar
didn't have.)

1. Before anyone answers, every factual claim in his post is listed and checked, including the ones hidden in a question
   ("the gdp tmr" claims a GDP release tomorrow): event dates against the official calendar (events.py) and price moves
   against our prices, by code; everything else by the Questioner, official sources first, with web search. Each claim
   gets right, wrong or unverified, with its source. Nothing is "right" without a source.
2. The thread opens with the check, and a wrong claim is corrected in the first line of the team's answer: if the answer
   leaves it out, the code puts the correction first.
3. A teammate who builds on a claim that is wrong or unverified, or an answer that doesn't correct a wrong claim, is a
   miss (failures kind "agreed_unchecked"). Every check is logged in memory/claim_checks.json; the Saturday report shows
   how many of his claims were checked, how many were wrong and how often the team corrected him.
"""
import datetime as dt
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(ROOT, "memory", "claim_checks.json")
HISTORY = os.path.join(ROOT, "research", "claims", "history.json")  # checks before this file existed (the Dec 2 GDP miss)
WD = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
KIND_NAME = {"gdp": "a GDP release", "pce": "the PCE inflation report", "jobs": "the jobs report", "cpi": "the CPI inflation report",
             "ppi": "the PPI report", "jolts": "the job openings report", "fomc": "a Fed decision", "fomc_minutes": "the Fed minutes",
             "eia_gas": "EIA's gas storage report", "eia_steo": "EIA's energy outlook", "eia_power": "EIA's power monthly",
             "claims": "jobless claims", "auction_long": "a Treasury note or bond auction", "index": "an index rebalance",
             "opex": "options expiry", "earnings": "earnings"}
MOVE = re.compile(r"\b(up|down|fell|dropped|dumped|tanked|rose|jumped|ripped|gained|lost|crashed|popped|soared|sank|climbed|slid|"
                  r"plunged|rallied)\b[^.?!\n]{0,12}?(\d+(?:\.\d+)?)\s*%", re.I)
UP_WORDS = {"up", "rose", "jumped", "ripped", "gained", "popped", "soared", "climbed", "rallied"}


# ---------------------------------------------------------------------------------------------------- when he means
def when_in(text, today):
    """The day or days a post points at: ("tomorrow", [date]) / ("this week", [dates]) / (None, [])."""
    t = (text or "").lower()
    nxt = lambda d: d + dt.timedelta(days=1)
    if re.search(r"\b(tmrw?|tmr|tomm?orr?ow|tomorow|tmw)\b", t):
        return "tomorrow", [nxt(today)]
    if re.search(r"\b(today|tonight|this (morning|afternoon|evening))\b", t):
        return "today", [today]
    m = re.search(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? (\d{1,2})\b", t)
    if m:
        try:
            d = dt.date(today.year, MONTHS[m.group(1)], int(m.group(2)))
            if d < today - dt.timedelta(days=60):
                d = dt.date(today.year + 1, d.month, d.day)
            return d.strftime("%b %-d"), [d]
        except ValueError:
            pass
    m = re.search(r"\b(\d{1,2})/(\d{1,2})\b", t)
    if m and 1 <= int(m.group(1)) <= 12:
        try:
            d = dt.date(today.year, int(m.group(1)), int(m.group(2)))
            return d.strftime("%b %-d"), [d]
        except ValueError:
            pass
    for i, w in enumerate(WD):
        if re.search(rf"\b{w[:3]}(?:{w[3:]})?\b", t):
            ahead = (i - today.weekday()) % 7 or 7
            if re.search(rf"\bnext {w[:3]}", t) and ahead < 7:
                ahead += 7 if ahead <= 2 else 0
            return w.title(), [today + dt.timedelta(days=ahead)]
    if re.search(r"\bthis week\b", t):
        mon = today - dt.timedelta(days=today.weekday())
        return "this week", [d for d in (mon + dt.timedelta(days=i) for i in range(5)) if d >= today]
    if re.search(r"\bnext week\b", t):
        mon = today - dt.timedelta(days=today.weekday()) + dt.timedelta(days=7)
        return "next week", [mon + dt.timedelta(days=i) for i in range(5)]
    return None, []


# ---------------------------------------------------------------------------------------------------- checks by code
def event_claims(text, today, calendar_events, kinds):
    """'The GDP tomorrow' claims a GDP release tomorrow: checked against the official calendar."""
    label, days = when_in(text, today)
    if not days or not kinds:
        return []
    out = []
    for k in kinds:
        if k not in KIND_NAME:
            continue
        of_kind = sorted((e for e in calendar_events or [] if e.get("kind") == k), key=lambda e: e["when"])
        hit = [e for e in of_kind if e["when"][:10] in {str(d) for d in days}]
        say_day = f"{label} ({days[0]:%a %b} {days[0].day})" if len(days) == 1 else f"{label}"
        claim = f"{KIND_NAME[k][0].upper() + KIND_NAME[k][1:]} {'comes out' if k != 'fomc' else 'happens'} {say_day}"
        src = (hit or of_kind or [{}])[0].get("source") or ""
        if hit:
            e = hit[0]
            out.append({"claim": claim, "verdict": "right", "by": "code", "kind": k,
                        "truth": f"{e['title']}: {_when(e)}", "source": _src_name(src), "url": _url(src)})
        else:
            later = [e for e in of_kind if e["when"][:10] > str(days[-1])]
            truth = (f"the official calendar has no {KIND_NAME[k].replace('a ', '').replace('the ', '')} {say_day}"
                     + (f"; the next is {later[0]['title']} on {_when(later[0])}" if later else "; none in the next 60 days"))
            out.append({"claim": claim, "verdict": "wrong", "by": "code", "kind": k, "truth": truth,
                        "source": _src_name(src) if src else "the official calendars (BEA, BLS, the Fed, EIA, Treasury)",
                        "url": _url(src)})
    return out


def _when(e):
    w = e["when"]
    d = dt.date.fromisoformat(w[:10])
    return f"{d:%a %b} {d.day}" + (f" at {dt.time.fromisoformat(w[11:16]).strftime('%-I:%M %p')} ET" if "T" in w else " (time not published)")


def _src_name(src):
    try:
        import events
        return events._src(src)
    except Exception:
        return str(src)[:60]


def _url(src):
    try:
        import events
        return {events.BEA_ICS: events.BEA_PAGE}.get(src, src if str(src).startswith("http") else "")
    except Exception:
        return ""


def price_claims(text, data, prices, market_open, today):
    """'CCJ is down 8% today' checked against our prices (the latest price against the last close; after the close, the
    last two closes). A move within a point (or a quarter of the claim) counts as right."""
    out = []
    for m in MOVE.finditer(text or ""):
        before = (text or "")[max(0, m.start() - 40): m.start()]
        if re.search(r"\b(if|when|once|should|would|could|might|target|stop|until|unless|below|above|wait|buy|sell)\b", before, re.I):
            continue  # "sell if UUUU is down 10%" is a plan, not a claim
        tks = [w.upper() for w in re.findall(r"\b[A-Za-z]{2,5}\b", before) if w.upper() in (data or {})]
        if not tks:
            continue
        t = tks[-1]  # the ticker named just before the move
        df = data[t]
        if "Close" not in getattr(df, "columns", []):
            continue
        c = df["Close"].dropna()
        if len(c) < 2:
            continue
        last_day = str(c.index[-1].date())
        if market_open and prices.get(t) and last_day < str(today):
            ref, now_, span = float(c.iloc[-1]), float(prices[t]), "today so far"
        else:
            ref, now_, span = float(c.iloc[-2]), float(c.iloc[-1]), f"on {c.index[-1]:%a %b} {c.index[-1].day}"
        actual = (now_ / ref - 1) * 100
        said = float(m.group(2)) * (1 if m.group(1).lower() in UP_WORDS else -1)
        ok_ = (actual > 0) == (said > 0) and abs(actual - said) <= max(1.0, 0.25 * abs(said))
        out.append({"claim": f"{t} {m.group(0).strip()}"[:80], "verdict": "right" if ok_ else "wrong", "by": "code",
                    "truth": f"{t} {actual:+.1f}% {span} (${ref:.2f} to ${now_:.2f})", "source": "our price feed (Alpaca)", "url": ""})
    return out


# ---------------------------------------------------------------------------------------------------- the Questioner checks the rest
PROMPT = ("You are THE QUESTIONER, and right now the team's fact-checker. HOUSE RULE (Faudel, Dec 2): every claim the boss makes is "
          "checked against official sources before anyone answers, and he is told straight when he's wrong; agreeing with him "
          "without checking is a miss. List every factual claim or assumption in his post, including ones hidden inside a "
          "question ('the gdp tmr' assumes a GDP release tomorrow; 'since CCJ beat earnings' assumes it beat). Skip opinions, "
          "wishes, plain questions and instructions to the team ('send everything', 'tell me what matters', 'look into X', "
          "'save the dates' say nothing that can be true or false: a post made only of those has no claims, return an empty "
          "list). CHECKED_BY_CODE already has the event dates and price moves: don't repeat those. Check "
          "each other claim against our own data first: EVENT_CALENDAR, OUR_DATA (our vault of saved news, filings and data) "
          "and the rest of this message. A claim our data can't settle: name the fact in need_web and it is looked up next "
          "on official sources (.gov sites, the company's own filings and press releases, exchanges, regulators), never from "
          "memory. verdict: right (with the source that "
          "shows it), wrong (say what is actually true, with the source), or unverified (you couldn't find an official "
          "source; never guess). One line each. "
          '{"claims":[{"claim":"","verdict":"right|wrong|unverified","truth":"","source":"","url":""}]}')


def check(text, today, calendar_events, kinds, data=None, prices=None, market_open=False, desk=None, ctx=None, web_search=2):
    """Every claim in his post, checked: code first, then the Questioner for the rest."""
    claims = event_claims(text, today, calendar_events, kinds) + price_claims(text, data, prices or {}, market_open, today)
    if desk is not None and getattr(desk, "available", False):
        try:
            out = desk.ask("questioner", "fast", PROMPT, {**(ctx or {}), "boss_post": text, "CHECKED_BY_CODE": claims},
                           web_search=web_search, max_tokens=700, to="owner", post=False, focus=text)
            for c in (out or {}).get("claims") or []:
                if not isinstance(c, dict) or not str(c.get("claim") or "").strip():
                    continue
                v = str(c.get("verdict") or "").lower()
                v = v if v in ("right", "wrong", "unverified") else "unverified"
                if v != "unverified" and not str(c.get("source") or "").strip():
                    v = "unverified"  # nothing is right or wrong without a source
                if any(_same(c["claim"], k["claim"]) for k in claims):
                    continue
                claims.append({"claim": str(c["claim"])[:160], "verdict": v, "by": "questioner", "truth": str(c.get("truth") or "")[:240],
                               "source": str(c.get("source") or "")[:100], "url": str(c.get("url") or "")[:200]})
        except Exception as e:
            print("fact check", type(e).__name__, str(e)[:120])
    for i, c in enumerate(claims, 1):
        c["n"] = i
    return claims


def _same(a, b):
    wa, wb = set(re.findall(r"[a-z]{3,}", a.lower())), set(re.findall(r"[a-z]{3,}", b.lower()))
    return bool(wa and wb) and len(wa & wb) / min(len(wa), len(wb)) >= 0.6


# ---------------------------------------------------------------------------------------------------- what he's told
def thread_text(claims):
    if not claims:
        return None
    lines = []
    for c in claims:
        src = f" ({c['source']}{', ' + c['url'] if c.get('url') else ''})" if c.get("source") else ""
        if c["verdict"] == "wrong":
            lines.append(f"{c['n']}. You said: {c['claim']}. That's not right: {c['truth']}{src}.")
        elif c["verdict"] == "right":
            lines.append(f"{c['n']}. {c['claim']}: checked, right. {c['truth']}{src}.")
        else:
            lines.append(f"{c['n']}. {c['claim']}: couldn't verify it from an official source, so the team won't treat it as fact.")
    return "Fact check before anyone answers:\n" + "\n".join(lines)


def correction(claims):
    wrong = [c for c in claims if c["verdict"] == "wrong"]
    if not wrong:
        return ""
    return "Correction first: " + " ".join(f"you said {c['claim'][0].lower() + c['claim'][1:]}, but {c['truth']} ({c['source']})." for c in wrong)


def team_rules(claims):
    """For every agent's context: the checked claims and what to do with them."""
    return {"FACT_CHECK": [{k: c.get(k) for k in ("n", "claim", "verdict", "truth", "source")} for c in claims],
            "FACT_RULE": ("House rule: never treat a claim of the boss's as true unless FACT_CHECK marks it right. Don't build on a "
                          "claim marked wrong or unverified. If any claim is wrong, the first sentence of your answer says so "
                          "plainly, with the right fact and its source. List in builds_on the numbers of the FACT_CHECK claims "
                          "your point relies on.")}


def enforce(claims, answer, said):
    """(the answer text with a correction first if it left a wrong claim out, the misses). said: {role: {"text", "builds_on"}}."""
    misses = []
    bad = {c["n"]: c for c in claims if c["verdict"] in ("wrong", "unverified")}
    for role, s in (said or {}).items():
        used = [n for n in _nums(s.get("builds_on")) if n in bad]
        if used:
            misses.append({"who": role, "claims": used, "what": f"built on {'a wrong' if any(bad[n]['verdict'] == 'wrong' for n in used) else 'an unverified'} "
                                                                 f"claim: {bad[used[0]]['claim'][:90]}"})
    text = str((answer or {}).get("say") or "")
    wrong = [c for c in claims if c["verdict"] == "wrong"]
    told = set(_nums((answer or {}).get("corrected")))
    left_out = [c for c in wrong if c["n"] not in told]
    if wrong and (left_out or not text):
        if text:
            misses.append({"who": "pm", "claims": [c["n"] for c in left_out], "what": f"answered without correcting: {left_out[0]['claim'][:90]}"})
        text = correction(wrong) + ("\n\n" + text if text else "")
    for n in _nums((answer or {}).get("builds_on")):
        if n in bad:
            misses.append({"who": "pm", "claims": [n], "what": f"answered as if true: {bad[n]['claim'][:90]}"})
            break
    return text, misses


def _nums(x):
    out = []
    for v in x if isinstance(x, list) else ([x] if x not in (None, "") else []):
        try:
            out.append(int(v))
        except (TypeError, ValueError):
            continue
    return out


# ---------------------------------------------------------------------------------------------------- the record
def log(post, claims, misses, today=None, path=None):
    path = path or LOG
    try:
        d = json.load(open(path))
    except Exception:
        d = {"items": []}
    d["items"].append({"day": str(today or dt.date.today()), "post": str(post)[:300],
                       "claims": [{k: c.get(k) for k in ("n", "claim", "verdict", "truth", "source", "by")} for c in claims],
                       "corrected": [c["n"] for c in claims if c["verdict"] == "wrong"], "misses": misses})
    d["items"] = d["items"][-1000:]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(d, open(path + ".tmp", "w"), indent=1)
    os.replace(path + ".tmp", path)
    try:
        import failures
        for m in misses:
            failures.log("agreed_unchecked", "check his claim against official sources before agreeing", f"{m['who']}: {m['what']}",
                         "house rule: every claim of the owner's is checked first", key=f"agreed|{m['who']}|{m['what'][:60]}|{post[:60]}|{today}", day=today)
    except Exception as e:
        print("fact check failures", e)
    return d


def _items(path=None, hist=None):
    out = []
    for p in (hist or HISTORY, path or LOG):
        try:
            out += json.load(open(p)).get("items") or []
        except Exception:
            pass
    return out


def stats(since=None, until=None, path=None, hist=None):
    it = [x for x in _items(path, hist) if (not since or x["day"] >= since) and (not until or x["day"] <= until)]
    claims = [c for x in it for c in x.get("claims") or []]
    wrong = [c for c in claims if c["verdict"] == "wrong"]
    corrected = sum(1 for x in it for c in x.get("claims") or [] if c["verdict"] == "wrong" and not x.get("went_along"))
    by = {}
    for x in it:
        for m in x.get("misses") or []:
            by[m["who"]] = by.get(m["who"], 0) + 1
    return {"posts": len(it), "claims": len(claims), "right": sum(1 for c in claims if c["verdict"] == "right"), "wrong": len(wrong),
            "unverified": sum(1 for c in claims if c["verdict"] == "unverified"), "corrected": corrected,
            "misses": sum(by.values()), "misses_by": by}


def lines(today, path=None, hist=None):
    """The Saturday report: this week and since the rule started."""
    import feed
    wk = stats(str(today - dt.timedelta(days=7)), str(today), path, hist)
    al = stats(None, str(today), path, hist)

    def one(s, label):
        if not s["claims"]:
            return f"{label}: no claims to check."
        who = ", ".join(f"{feed.PEOPLE.get(k, (k,))[0]} {v}" for k, v in sorted(s["misses_by"].items(), key=lambda kv: -kv[1]))
        return (f"{label}: {s['claims']} of your claims checked in {s['posts']} posts. {s['right']} right, {s['wrong']} wrong, "
                f"{s['unverified']} couldn't be verified. The team corrected you {s['corrected']} of {s['wrong']} times"
                + (f" ({round(100 * s['corrected'] / s['wrong'])}%)" if s["wrong"] else "") + ". "
                + (f"Misses (went along without checking): {s['misses']} ({who})." if s["misses"] else "No one went along without checking."))
    return [one(wk, "This week"), one(al, "Since the rule started (Dec 2)")]
