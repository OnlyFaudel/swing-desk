"""Licensing calendar and schedule tracker (Faudel, Dec 1 2026: "Build a calendar of every dated milestone tied to our stocks
and sector ... Track the schedules. A date that moves is news, so alert the team and log it. Feed it to the Jackpot desk.").

research/licensing/calendar.json is the hand-kept base: every dated milestone (NRC and CNSC licences, mine permits,
restarts and new builds, enrichment and fuel plants, DOE awards) with its official date, its source, the stocks it hits and
its kind. How often similar milestones slipped or came early is COMPUTED here from the file's track record (planned vs
actual dates, each sourced) plus the dated history of each milestone, never typed by hand.

Every evening the VM reads the official pages listed under "watch" (NRC review-schedule tables, the FAST-41 dashboard's
change log, CNSC facility pages). A target date that moves, a target that turns into an actual date, or a licence date
that changes is logged to memory/licensing_log.json and posted to the team; the live dates go to memory/licensing_live.json
and override the base file. Headlines about a tracked project with slip or early words are logged as "news says" (the
official page confirms or not). The Jackpot desk reads for_jackpot(): known dates are priced in, so it gets each date's
base rate for slipping or coming early, and for dates past the longest options (2028-2030) the earlier checkpoints.
"""
import datetime as dt
import html as _html
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
CAL = os.path.join(ROOT, "research", "licensing", "calendar.json")
STUDY = os.path.join(ROOT, "research", "licensing", "event_study.json")
LOG = os.path.join(ROOT, "memory", "licensing_log.json")
LIVE = os.path.join(ROOT, "memory", "licensing_live.json")
WATCH = os.path.join(ROOT, "memory", "licensing_watch.json")
CORE = ("CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN")
ON_TIME_DAYS = 15  # within this many days of the official date counts as on time
MIN_LEAD_DAYS = 45  # a date closer than this is too close for a thesis bet (the market needs time to notice)

NRC_RULE = ("NRC new-reactor reviews get a schedule of at most 18 months (2024 ADVANCE Act, 2025 executive orders); "
            "contested hearings sit outside that schedule.")

KEYWORDS = ("construction permit", "operating license", "combined license", "design certification", "design approval",
            "license amendment", "nrc approves", "nrc approved", "nrc accepts", "nrc issues", "license application",
            "early site permit", "license renewal", "restart approval", "limited work authorization", "licence",
            "cnsc", "environmental assessment", "record of decision", "review schedule")

SLIP = re.compile(r"\b(delay(s|ed)?|postpone[sd]?|push(es|ed)? back|slip(s|ped)?|behind schedule|later than (planned|expected)|"
                  r"extend(s|ed)? the (deadline|schedule|review)|setback|paus(e|ed|es)|halt(s|ed)?|deni(es|ed|al)|reject(s|ed)?)\b", re.I)
EARLY = re.compile(r"\b(ahead of schedule|earlier than (planned|expected)|accelerat(e|es|ed|ion)|months early|weeks early|"
                   r"sooner than|moved up|fast[- ]track(s|ed)?)\b", re.I)

_cache = {}


# ---------------------------------------------------------------------------------------------------- loading
def _load_json(path, default):
    try:
        mt = os.path.getmtime(path)
    except OSError:
        return default
    hit = _cache.get(path)
    if hit and hit[0] == mt:
        return hit[1]
    try:
        d = json.load(open(path))
    except Exception:
        return default
    _cache[path] = (mt, d)
    return d


def _save(path, d):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(d, open(path + ".tmp", "w"), indent=1, default=str)
    os.replace(path + ".tmp", path)
    _cache.pop(path, None)


def calendar():
    return _load_json(CAL, {"milestones": [], "track_record": [], "agency_record": [], "kinds": {}})


def live():
    return _load_json(LIVE, {})


def _d(s):
    try:
        return dt.date.fromisoformat(str(s)[:10]) if s else None
    except ValueError:
        return None


def milestones():
    """The calendar with the live overlay applied: a date or status the VM saw change on an official page wins."""
    lv = live()
    out = []
    for m in calendar().get("milestones", []):
        m = dict(m)
        o = lv.get(m["id"])
        if o:
            if o.get("date"):
                if m.get("date") and o["date"] != m["date"]:
                    m["base_date"] = m["date"]
                m["date"], m["label"] = o["date"], o.get("label") or m.get("label")
            for k in ("status", "done_on", "seen"):
                if o.get(k):
                    m[k] = o[k]
            m["live_source"] = o.get("source")
        out.append(m)
    return out


def get(mid):
    return next((m for m in milestones() if m["id"] == mid), None)


def auto_checked(m):
    """True when the tracker can see this milestone get done on its official page by itself (a matched schedule row, or a
    page whose change means done). Only these can be a Jackpot claim: the bot must be able to check it."""
    w = (m or {}).get("watch") or {}
    return bool(w.get("url") and (w.get("match") or w.get("on_change") == "done"))


# ---------------------------------------------------------------------------------------------------- base rates
def _days(a, b):
    return (_d(b) - _d(a)).days if _d(a) and _d(b) else None


WINDOW_DAYS = {"quarter": 91, "season": 91, "half": 182}


def timing(planned, actual, precision="day"):
    """early / on_time / late, judged at the precision the date was given in: a day within 15 days; a month, the same
    month; a quarter, season or half-year, inside that window; a year, the same year."""
    p, a = _d(planned), _d(actual)
    if not p or not a:
        return None
    if precision == "month":
        k = (a.year * 12 + a.month) - (p.year * 12 + p.month)
    elif precision in WINDOW_DAYS:
        k = -1 if a < p - dt.timedelta(days=WINDOW_DAYS[precision]) else (1 if a > p else 0)
    elif precision == "year":
        k = a.year - p.year
    else:
        k = 0 if abs((a - p).days) <= ON_TIME_DAYS else (a - p).days
    return "early" if k < 0 else ("late" if k > 0 else "on_time")


def base_rates(today=None):
    """For each kind: how often similar milestones slipped or came early, from the sourced track record plus every
    milestone's dated history (a date that moved). Late/early are measured against the first official date."""
    today = today or dt.date.today()
    cal = calendar()
    rows = []
    for r in cal.get("track_record", []):
        if r.get("measure") == "days_after_hearing":
            continue
        pr = r.get("precision", "day")
        if r.get("actual"):
            rows.append({"kind": r["kind"], "what": r["what"], "days": _days(r["planned"], r["actual"]), "done": True, "src": r.get("source"),
                         "timing": timing(r["planned"], r["actual"], pr)})
        elif r.get("current") and r.get("current") != r.get("planned"):
            rows.append({"kind": r["kind"], "what": r["what"], "days": _days(r["planned"], r["current"]), "done": False, "src": r.get("source"),
                         "timing": timing(r["planned"], r["current"], pr)})
        elif r.get("planned") and _d(r["planned"]) and _d(r["planned"]) < today:
            rows.append({"kind": r["kind"], "what": r["what"], "days": (today - _d(r["planned"])).days, "done": False, "src": r.get("source"),
                         "still_open": True, "timing": timing(r["planned"], str(today), pr)})
    linked = {r.get("milestone") for r in cal.get("track_record", []) if r.get("milestone")}
    for m in milestones():  # milestones whose official date moved (history) but are not in the track record
        h = [x for x in (m.get("history") or []) if x.get("date")]
        what = f"{m['project']}: {m['what']}"
        if len(h) >= 2 and m["id"] not in linked and m.get("same_move_as") not in linked:
            rows.append({"kind": m["kind"], "what": what, "days": _days(h[0]["date"], h[-1]["date"]), "done": m.get("status") == "done",
                         "src": h[-1].get("source"), "timing": timing(h[0]["date"], h[-1]["date"], m.get("precision", "day"))})
    hear = [r for r in cal.get("track_record", []) if r.get("measure") == "days_after_hearing" and r.get("actual")]
    out = {}
    for kind in cal.get("kinds", {}):
        rr = [r for r in rows if r["kind"] == kind and r["days"] is not None and r.get("timing")]
        early = [r for r in rr if r["timing"] == "early"]
        late = [r for r in rr if r["timing"] == "late"]
        ontime = [r for r in rr if r["timing"] == "on_time"]
        d = sorted(r["days"] for r in rr)
        o = {"n": len(rr), "early": len(early), "on_time": len(ontime), "late": len(late),
             "median_days": d[len(d) // 2] if d else None,
             "examples": [{"what": r["what"], "days": r["days"], "timing": r["timing"], "done": r["done"], "source": r.get("src")} for r in rr],
             "agency": [f"{a['what']}: {a['value']}" for a in cal.get("agency_record", []) if a["kind"] == kind]}
        if kind == "cnsc_decision" and hear:
            lags = sorted(_days(r["planned"], r["actual"]) for r in hear)
            o["days_after_hearing"] = lags
        out[kind] = o
    return out


def base_rate_line(kind, rates=None):
    """One plain sentence for a kind of milestone."""
    b = (rates or base_rates()).get(kind) or {}
    bits = []
    if b.get("n"):
        mo = lambda x: f"{abs(x) / 30.4:.0f} months" if abs(x) >= 45 else f"{abs(x)} days"
        ex = sorted(b["examples"], key=lambda e: e["days"])
        bits.append(f"{b['n']} past date{'s' if b['n'] != 1 else ''}: {b['early']} early, {b['on_time']} on time, {b['late']} late"
                    + (f" (actual vs the date given: from {mo(ex[0]['days'])} {'before' if ex[0]['days'] < 0 else 'after'} to "
                       f"{mo(ex[-1]['days'])} {'before' if ex[-1]['days'] < 0 else 'after'})" if len(ex) > 1 else ""))
    if b.get("days_after_hearing"):
        x = [str(v) for v in b["days_after_hearing"]]
        bits.append("CNSC decisions came " + (", ".join(x[:-1]) + " and " + x[-1] if len(x) > 1 else x[0]) + " days after the hearing")
    bits += b.get("agency") or []
    return "; ".join(bits) if bits else "no history yet (thin)"


# ---------------------------------------------------------------------------------------------------- calendar views
def upcoming(today=None, days=400, include_undated=False):
    today = today or dt.date.today()
    end = today + dt.timedelta(days=days)
    out = []
    for m in milestones():
        if m.get("status") == "done":
            continue
        d = _d(m.get("date"))
        if d is None:
            if include_undated:
                out.append(m)
            continue
        if d >= today - dt.timedelta(days=60) and d <= end:  # recent past-due dates stay visible (a pending date is news)
            out.append(m)
    return sorted(out, key=lambda m: m.get("date") or "9999")


def dated(days=45, today=None):
    """Catalyst-calendar entries (the page's calendar card) for milestones in the next `days`."""
    today = today or dt.date.today()
    out = []
    for m in upcoming(today, days):
        d = _d(m["date"])
        if d < today:
            continue
        tk = (m.get("tickers") or m.get("readthrough") or [""])[0]
        out.append({"date": m["date"], "ticker": tk, "what": f"{m['project']}: {m['what']} ({m.get('label')})", "kind": "license",
                    "lkind": m.get("kind")})
    return out


PAST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "research", "licensing", "past_actions.json")


def past_action_days(kind, today=None, past=None, cal=None):
    """Past days the agency finished an action of this licensing kind, since 2016: research/licensing/past_actions.json
    (official pages, hand-kept) plus the calendar's track_record actual dates. Dec 18 2026: license cards found no past
    days at all (the shared seed has none), so every one said "no test yet"."""
    today = today or dt.date.today()
    past = _load_json(PAST, {}) if past is None else past
    cal = calendar() if cal is None else cal
    days = {a["date"] for a in past.get("actions") or [] if a.get("kind") == kind and a.get("date")}
    days |= {t["actual"] for t in cal.get("track_record") or [] if t.get("kind") == kind and t.get("actual")}
    return [{"day": d} for d in sorted(days) if "2016-01-01" <= d < str(today)]


def checkpoints(mid, reach=None):
    """The earlier milestones that lead to `mid` (checkpoint_for chains, then the same project), dated on or before
    `reach` when given. These are what an options bet can use when the date itself is past the longest expiry."""
    ms = milestones()
    by = {m["id"]: m for m in ms}
    tgt = by.get(mid)
    if not tgt:
        return []
    chain, todo = [], [mid]
    while todo:
        cur = todo.pop()
        for m in ms:
            if m.get("checkpoint_for") == cur and m["id"] not in [c["id"] for c in chain]:
                chain.append(m)
                todo.append(m["id"])
    for m in ms:
        if m["project"] == tgt["project"] and m["id"] != mid and m["id"] not in [c["id"] for c in chain] and m.get("status") != "done":
            if _d(m.get("date")) and (not _d(tgt.get("date")) or _d(m["date"]) <= _d(tgt["date"])):
                chain.append(m)
    chain = [c for c in chain if c.get("status") != "done" and _d(c.get("date")) and (reach is None or _d(c["date"]) <= reach)]
    return sorted(chain, key=lambda c: c["date"])


def for_jackpot(today=None, reach=None):
    """Candidates for thesis bets: upcoming dated milestones that hit our stocks, each with its base rate for slipping or
    coming early, and for dates past the options' reach (or undated) the checkpoints that fall inside it.
    reach: the last date a bet can be built around (longest expiry minus the desk's 3-month cushion)."""
    today = today or dt.date.today()
    reach = reach or today + dt.timedelta(days=700)
    rates = base_rates(today)
    out = []
    for m in upcoming(today, days=3000, include_undated=True):
        if not (m.get("tickers") or m.get("readthrough")):
            continue
        d = _d(m.get("date"))
        row = {"id": m["id"], "project": m["project"], "what": m["what"], "date": m.get("date"), "label": m.get("label"),
               "date_type": m.get("date_type"), "kind": m["kind"], "tickers": m.get("tickers") or [], "readthrough": m.get("readthrough") or [],
               "status": m.get("status"), "source": (m.get("source") or {}).get("url"), "bot_can_check_done": auto_checked(m),
               "base_rate": base_rate_line(m["kind"], rates)}
        if d and today + dt.timedelta(days=MIN_LEAD_DAYS) <= d <= reach:
            row["playable"] = True
        elif d and d < today + dt.timedelta(days=MIN_LEAD_DAYS):
            row["playable"] = False
            row["why_not"] = "too close: a bet needs months for the market to notice" if d >= today else "past due: watch for the slip"
        else:
            cps = [c for c in checkpoints(m["id"], reach) if _d(c["date"]) >= today + dt.timedelta(days=MIN_LEAD_DAYS)]
            row["playable"] = bool(cps)
            row["checkpoints"] = [{"id": c["id"], "what": c["what"], "date": c["date"], "label": c.get("label")} for c in cps]
            if not cps:
                row["why_not"] = "beyond the options' reach and no earlier checkpoint"
        if m.get("history"):
            row["moved"] = [f"{h.get('seen')}: {h.get('label')}" for h in m["history"]]
        lags = (rates.get(m["kind"]) or {}).get("days_after_hearing")
        if lags and m.get("hearing_end"):
            he = _d(m["hearing_end"])
            row["expected_window"] = f"{he + dt.timedelta(days=min(lags))} to {he + dt.timedelta(days=max(lags))} (past CNSC decisions after the hearing)"
        out.append(row)
    return out


def projects_view(today=None):
    """One line per project: its next milestone (the shape agents.py reads: project/status/next/window)."""
    today = today or dt.date.today()
    seen, out = set(), []
    ms = milestones()
    for m in sorted(ms, key=lambda x: (x.get("status") == "done", x.get("date") or "9999")):
        if m["project"] in seen:
            continue
        seen.add(m["project"])
        done = [x for x in ms if x["project"] == m["project"] and x.get("status") == "done"]
        last = max(done, key=lambda x: x.get("done_on") or "")["what"] + f" ({max(done, key=lambda x: x.get('done_on') or '').get('done_on')})" if done else ""
        nxt = m if m.get("status") != "done" else None
        parts = ([f"Done: {last}."] if last else []) + (["PAST DUE."] if nxt and nxt.get("status") == "pending" else []) \
            + ([] if nxt else ["Nothing pending on file."]) + (["Its date has moved before."] if nxt and nxt.get("history") else [])
        out.append({"project": m["project"], "tickers": m.get("tickers") or m.get("readthrough") or [],
                    "status": " ".join(parts),
                    "next": nxt["what"] if nxt else "-", "window": (nxt.get("label") or nxt.get("date") or "no date") if nxt else "-",
                    "why_it_matters": m.get("note") or ""})
    return out


# ---------------------------------------------------------------------------------------------------- news
def _keys():
    ks = []
    for m in milestones():
        for k in m.get("news_keys") or []:
            ks.append((k.lower(), m))
    return ks


def is_license_news(text):
    t = (text or "").lower()
    return any(k in t for k in KEYWORDS) and ("nrc" in t or "cnsc" in t or "nuclear" in t or "licen" in t or "permit" in t) \
        or any(k in t for k, _ in _keys() if len(k) > 5 and ("licen" in t or "permit" in t or "approv" in t or "restart" in t))


def projects_in(text):
    t = (text or "").lower()
    out = {}
    for k, m in _keys():
        if k in t:
            out.setdefault(m["project"], []).append(m)
    return out


def tickers_for(text):
    out = []
    for ms in projects_in(text).values():
        for m in ms:
            for x in (m.get("tickers") or []) + (m.get("readthrough") or []):
                if x not in out:
                    out.append(x)
    return out or ["OKLO", "SMR", "NNE", "LEU"]


def news_moves(text):
    """A headline about a tracked project with slip or early words: [{project, direction, words, next milestone}]."""
    sl, ea = SLIP.search(text or ""), EARLY.search(text or "")
    if not (sl or ea):
        return []
    out = []
    for proj, ms in projects_in(text).items():
        nxt = sorted([m for m in ms if m.get("status") != "done"], key=lambda m: m.get("date") or "9999")
        out.append({"project": proj, "direction": "later" if sl and not ea else ("earlier" if ea and not sl else "unclear"),
                    "words": (sl or ea).group(0), "milestone": nxt[0]["id"] if nxt else None,
                    "official_date": nxt[0].get("date") if nxt else None, "tickers": tickers_for(proj.lower())})
    return out


# A licence, permit or approval reported as issued. Read from the headline only (summaries mix in background), and never
# when the headline is about an application, a hearing, a schedule, a draft or something that will or may happen.
CLAIMS = os.path.join(ROOT, "memory", "licensing_claims.json")
DONE_WORDS = re.compile(r"\b(licen[cs]es|licen[cs]ed|issues|issued|grants|granted|approves?|approved|authori[sz]es|authori[sz]ed|"
                        r"renews|renewed|wins|won|secures|secured|receives|received|gets|got|clears|cleared|green[- ]?light(s|ed)?|"
                        r"green[- ]?lit)\b", re.I)
DONE_OBJ = re.compile(r"licen[cs]|permit|approv|authori[sz]|record of decision|go-ahead|green[- ]?li", re.I)
NOT_YET = re.compile(r"\b(applications?|appl(y|ies|ied)|accept(s|ed|ance)?|docket(s|ed)?|hearings?|schedul(e|es|ed)|scoping|drafts?|"
                     r"comments?|propos(e|es|ed|al)|seeks?|seeking|plans?|expect(s|ed)?|could|would|might|may|nears?|nearing|closer|"
                     r"path|on track|submit(s|ted)?|filings?|fil(e|es|ed)|will|to (approve|licen[cs]e|grant|issue|authori[sz]e)|"
                     r"consider(s|ing)?|weigh(s|ing)?|exemptions?|deny|denie[sd]|reject(s|ed)?|delay(s|ed)?|sues?|lawsuit|challenge[sd]?)\b", re.I)
OFFICIAL = ("nrc.gov", "cnsc-ccsn.gc.ca", "canada.ca", "energy.gov", "federalregister.gov", "govinfo.gov", "sec.gov", "regulations.gov",
            "performance.gov")
TARGET_WORDS = ("construction permit", "early site permit", "operating licen", "combined licen", "restart", "renew",
                "record of decision", "design certification", "design approval", "limited work authori")
NEWS_NEED = 2  # different headlines before the news alone marks a milestone done (one is enough from an official site)


def _bare(title):
    """A headline without its ' - Outlet' tail, normalised: the same wire story on two sites counts once."""
    return _norm(re.sub(r"\s+[-–—|]\s+[^-–—|]{2,60}$", "", title or ""))


def _ts_day(ts):
    try:
        from zoneinfo import ZoneInfo
        return dt.datetime.fromtimestamp(float(ts), ZoneInfo("America/New_York")).date() if ts else None
    except (TypeError, ValueError, OSError, OverflowError):
        return None


def _score(title, m):
    """How well a headline's words fit a milestone's (construction permit, restart, renewal...)."""
    t = title.lower()
    tw = set(re.findall(r"[a-z]{6,}", t))
    w = (m.get("what") or "").lower()
    s = sum(3 for k in TARGET_WORDS if k in t and k in w)
    s += 2 if re.search(r"licen[cs]", t) and re.search(r"licen[cs]|decision", w) else 0
    s += 2 if "permit" in t and "permit" in w else 0
    s += 1 if re.search(r"approv|authori", t) and re.search(r"approv|decision|licen|authori|permit|restart", w) else 0
    return s + min(2, len(tw & (set(re.findall(r"[a-z]{6,}", w)) - {"nuclear", "decision", "reactor", "approves", "issues"})))


def _target(title, ms):
    """The open milestone a 'licence issued' headline is about: its words match the milestone's (construction permit,
    restart, renewal...), and between equals the decision the others lead to (checkpoint_for) wins."""
    open_ = [m for m in ms if m.get("status") != "done"]
    ends = {m.get("checkpoint_for") for m in ms}
    best = max(open_, key=lambda m: (_score(title, m), m["id"] in ends), default=None)
    return best if best and _score(title, best) >= 2 else None  # 'approval' alone is too vague (Holtec's Palisades vs its SMR site)


def already_done(title, text="", today=None, fresh_days=2):
    """The milestone a licence headline repeats: one our calendar has had marked done for `fresh_days` days or more, so the
    desk has it and the phone doesn't need it again (Dec 5 2026, 5:44 AM: "NRC issues license for GLE's laser enrichment
    facility", done and on the page since Nov 30; Dec 4: Long Mott's construction permit, done since Nov 9).
    Read from the headline (the summary only when it names one project). A headline about what is still ahead (an
    application, a hearing, a lawsuit, a delay) is never a repeat. Returns the milestone, else None."""
    today = today or dt.date.today()
    if not title or NOT_YET.search(title) or SLIP.search(title):
        return None
    projs = projects_in(title)
    if not projs:
        allp = projects_in(text)
        projs = allp if len(allp) == 1 else {}
    cut = str(today - dt.timedelta(days=fresh_days))
    ms_all = milestones()
    for proj in projs:
        ms = [m for m in ms_all if m["project"] == proj]
        old = [m for m in ms if m.get("status") == "done" and m.get("done_on") and str(m["done_on"]) <= cut]
        open_ = [m for m in ms if m.get("status") != "done"]
        if not old:
            continue
        best = max(old, key=lambda m: (_score(title, m), m.get("checkpoint_for") is None))
        if _score(title, best) < 2:  # not about a decision we have (a new kind of licence for the same project)
            continue
        if not open_:  # everything on this project's calendar is decided: a headline about that decision repeats it
            return best
        if DONE_WORDS.search(title) and DONE_OBJ.search(title) and _score(title, best) > max(_score(title, m) for m in open_):
            return best
    return None


def _chain(mid, ms):
    """Every milestone that leads to `mid` (checkpoint_for, followed back): done when the decision itself is done."""
    out, todo = [], [mid]
    while todo:
        cur = todo.pop()
        for m in ms:
            if m.get("checkpoint_for") == cur and m["id"] != mid and m["id"] not in out:
                out.append(m["id"])
                todo.append(m["id"])
    return out


def news_done(title, text="", link=None, today=None, ts=None, need=NEWS_NEED):
    """A headline saying a tracked project's licence or permit was issued. One headline is a claim; a second, different
    headline (or one from an official site) marks the milestone and the checkpoints that lead to it done, dated the day
    of the first headline, and logs it. Returns the changes in track()'s shape (by="news") for posting.
    Missed on Dec 1 2026: the GLE Paducah licence was in the news all day and the calendar still showed it pending."""
    today = today or dt.date.today()
    if not title or not DONE_WORDS.search(title) or not DONE_OBJ.search(title) or NOT_YET.search(title) or SLIP.search(title):
        return []
    projs = projects_in(title)
    if not projs:
        allp = projects_in(text)
        projs = allp if len(allp) == 1 else {}  # a roundup naming several projects is not a claim about one
    if not projs:
        return []
    from urllib.parse import urlparse
    host = (urlparse(link).netloc.lower() if link else "").split(":")[0]
    official = any(host == d or host.endswith("." + d) for d in OFFICIAL)
    day = str(min(_ts_day(ts) or today, today))
    ms_all = milestones()
    claims = dict(_load_json(CLAIMS, {}))
    out = []
    for proj in projs:
        tgt = _target(title, [m for m in ms_all if m["project"] == proj])
        if not tgt:
            continue
        c = dict(claims.get(tgt["id"]) or {"titles": [], "links": [], "first": day})
        if c.get("confirmed"):
            continue
        b = _bare(title)
        if b not in c["titles"]:
            c["titles"], c["links"] = c["titles"] + [b], c["links"] + [link or ""]
        c["first"], c["last"] = min(c.get("first") or day, day), str(today)
        c["official"] = bool(c.get("official") or official)
        claims[tgt["id"]] = c
        if len(c["titles"]) < need and not c["official"]:
            continue
        c["confirmed"] = str(today)
        src = next((x for x in c["links"] if x), None) or (tgt.get("source") or {}).get("url")
        for mid in [tgt["id"]] + _chain(tgt["id"], ms_all):
            m = next(x for x in ms_all if x["id"] == mid)
            if m.get("status") == "done":
                continue
            tk = (m.get("tickers") or []) + [t for t in (m.get("readthrough") or []) if t not in (m.get("tickers") or [])]
            ch = {"type": "done", "milestone": mid, "project": m["project"], "what": m.get("what"), "row": f"news: {title}"[:200],
                  "before": m.get("date"), "after": c["first"], "days": _days(m.get("date"), c["first"]), "url": src,
                  "tickers": tk, "by": "news", "headlines": len(c["titles"]), "official": c["official"], "baseline": False}
            set_live(mid, status="done", done_on=c["first"], seen=str(today), source=src)
            log({"seen": str(today), **{k: ch.get(k) for k in ("type", "milestone", "project", "what", "row", "before", "after", "days",
                                                               "url", "tickers", "by", "headlines")}})
            out.append(ch)
    cut = str(today - dt.timedelta(days=45))
    _save(CLAIMS, {k: v for k, v in claims.items() if (v.get("last") or "") >= cut or v.get("confirmed")})
    return out


def calendar_line(text):
    """For a licensing headline: the tracked project's next official date and how often such dates moved."""
    lines = []
    rates = None
    for proj, ms in list(projects_in(text).items())[:2]:
        nxt = sorted([m for m in ms if m.get("status") != "done" and m.get("date")], key=lambda m: m["date"])
        if not nxt:
            continue
        rates = rates or base_rates()
        m = nxt[0]
        lines.append(f"Calendar: {proj}: {m['what']} officially {m.get('label') or m['date']} ({m.get('date_type', '').replace('_', ' ')}). "
                     f"Similar dates: {base_rate_line(m['kind'], rates)}.")
    return " ".join(lines)


# ---------------------------------------------------------------------------------------------------- the event study line
def history_line():
    s = _load_json(STUDY, {})
    return s.get("line") or ("Licensing approvals in 2023-26: first-day moves were mixed and most of it was gone within 5 trading days "
                             "(research/licensing/event_study.json not built yet).")


HISTORY = history_line()


def summary():
    return {"rule": NRC_RULE, "history": history_line(), "projects": projects_view(),
            "moves_logged": len(recent_log(365)), "last_moves": recent_log(30)[-5:]}


# ---------------------------------------------------------------------------------------------------- the log
def recent_log(days=30, today=None):
    today = today or dt.date.today()
    cut = str(today - dt.timedelta(days=days))
    return [e for e in (_load_json(LOG, {"entries": []}).get("entries") or []) if str(e.get("seen", "")) >= cut]


def log(entry):
    import secrets_guard
    d = _load_json(LOG, {"entries": []})
    d = {"entries": list(d.get("entries") or [])}
    d["entries"].append(secrets_guard.scrub_obj(entry))
    d["entries"] = d["entries"][-1000:]
    _save(LOG, d)


def set_live(mid, **kw):
    lv = dict(live())
    cur = dict(lv.get(mid) or {})
    cur.update({k: v for k, v in kw.items() if v is not None})
    lv[mid] = cur
    _save(LIVE, lv)


# ---------------------------------------------------------------------------------------------------- page parsing
MONTHS = {m: i for i, m in enumerate(("january", "february", "march", "april", "may", "june", "july", "august", "september",
                                      "october", "november", "december"), 1)}
SEASON_END = {"spring": (6, 20), "summer": (9, 22), "fall": (12, 20), "autumn": (12, 20), "winter": (3, 20)}
DATE_RE = re.compile(r"(\d{1,2}/\d{1,2}/\d{4}|\d{2}-\d{2}-\d{4}|(?:January|February|March|April|May|June|July|August|September|October|"
                     r"November|December)\s+(?:\d{1,2},\s*)?\d{4}|(?:Spring|Summer|Fall|Autumn|Winter)\s+\d{4})")
FLAG_RE = re.compile(r"^\s*(?:\||[-\u2013\u2014])\s*(?:[-\u2013\u2014]\s*)?([AT])(?=\s|\||$)")
BIG_WORDS = re.compile(r"final (safety|environmental|ea\b|documentation)|decision|permit (issued|granted)|licen[cs]e (issued|granted|renewed)|"
                       r"renew|approv|denied|deni(al|es)|record of decision", re.I)


def parse_date(s):
    """'6/16/2026' / '11-17-2027' -> that day; 'February 2027' -> the month's last day (precision month); 'May 7, 2026';
    'Fall 2026' -> the season's last day (precision season)."""
    s = s.strip()
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})$", s) or re.match(r"(\d{2})-(\d{2})-(\d{4})$", s)
    if m:
        try:
            return dt.date(int(m.group(3)), int(m.group(1)), int(m.group(2))), "day"
        except ValueError:
            return None, None
    m = re.match(r"([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})$", s)
    if m and m.group(1).lower() in MONTHS:
        try:
            return dt.date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2))), "day"
        except ValueError:
            return None, None
    m = re.match(r"([A-Za-z]+)\s+(\d{4})$", s)
    if m and m.group(1).lower() in MONTHS:
        y, mo = int(m.group(2)), MONTHS[m.group(1).lower()]
        nxt = dt.date(y + (mo == 12), mo % 12 + 1, 1)
        return nxt - dt.timedelta(days=1), "month"
    if m and m.group(1).lower() in SEASON_END:
        y = int(m.group(2)) + (m.group(1).lower() == "winter")
        mo, dd = SEASON_END[m.group(1).lower()]
        return dt.date(y, mo, dd), "season"
    return None, None


def page_text(raw):
    """HTML -> one text line per table row / paragraph, cells joined with ' | '."""
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", "replace")
    t = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", raw)
    t = re.sub(r"(?i)</t[dh]\s*>", " | ", t)
    t = re.sub(r"(?i)<br\s*/?>|</(tr|p|li|div|h[1-6]|dt|dd|caption)\s*>", "\n", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    t = _html.unescape(t).replace("\xa0", " ")
    lines = []
    for ln in t.split("\n"):
        ln = re.sub(r"\s+", " ", ln).strip(" |")
        if ln:
            lines.append(ln)
    return lines


def _norm(s):
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def parse_rows(lines, parser):
    """{key: {"label", "context", "dates": [iso...], "flag": "A"|"T"|None, "precision", "done"}} for a page's dated rows.
    A row's key is its own text (plus the section above it when the text is short, e.g. "Estimated Completion" under each
    licensing action); a line that starts with its date (a news list) is keyed by the text after the date."""
    rows, ctx = {}, ""
    for ln in lines:
        found = list(DATE_RE.finditer(ln))
        if not found:
            if len(ln) > 25 and not ln.lower().startswith(("skip to", "an official website", "here's how")):
                ctx = ln
            continue
        label = ln[:found[0].start()].strip(" |:-\u2013\u2014")
        dates, flag, prec = [], None, None
        for f in found:
            d, p = parse_date(f.group(1))
            if d:
                dates.append(str(d))
                prec = p
                fm = FLAG_RE.match(ln[f.end():])
                if fm:
                    flag = fm.group(1)
                elif p == "season" or re.match(r"\s*\(?(projected|estimated|expected|target)", ln[f.end():], re.I):
                    flag = flag or "T"
        if not dates:
            continue
        done = None
        if parser == "fast41_changes":
            tail = ln[found[-1].end():].lower()
            done = ("yes" in tail.split("---")[-1]) if "---" in tail else None
        if not label:  # "November 2026: Commission public hearing ..." -> keyed by its title
            label = ln[found[0].end():].strip(" |:-\u2013\u2014")[:160]
            key = "item | " + _norm(label)[:90]
        elif parser == "fast41_changes" or len(label) >= 30:
            key = _norm(label)[:90]
        else:
            key = _norm(ctx)[:60] + " | " + _norm(label)[:60]
        k, i = key, 2
        while k in rows and rows[k]["dates"] != dates:
            k, i = f"{key} #{i}", i + 1
        rows[k] = {"label": (label or ctx)[:160], "context": ctx[:120], "dates": dates, "flag": flag, "precision": prec, "done": done}
    return rows


def _same(a, b, prec):
    if not a or not b:
        return a == b
    return a[:7] == b[:7] if prec in ("month", "season") else a == b


def _match(m, row):
    keys = [k.lower() for k in ((m.get("watch") or {}).get("match") or [])]
    hay = (row["label"] + " " + row.get("context", "")).lower()
    return bool(keys) and any(k in hay for k in keys)


def compare(url, parser, old, new, ms, today):
    """Changes between two snapshots of one page, matched to calendar milestones where possible. The first reading
    compares matched rows with the calendar's own dates (so a move since the research shows once), unless the milestone
    says compare_base: false. A milestone with on_change: done is marked done when its row changes (a CNSC page's licence
    dates change when the renewal is decided)."""
    out = []
    first = old is None
    old = old or {}
    for key, r in new.items():
        hit = [m for m in ms if (m.get("watch") or {}).get("url") == url and _match(m, r)]
        mid = hit[0]["id"] if hit else None
        w = (hit[0].get("watch") or {}) if hit else {}
        o = old.get(key)
        cur = r["dates"][-1]
        if parser == "fast41_changes":  # a change log: every new (milestone, original, current) line is a change
            if o and o["dates"] == r["dates"] and o.get("done") == r.get("done"):
                continue
            if first and not hit:
                continue
            for m in hit:
                base = m.get("date")
                if r.get("done") and m.get("status") != "done":
                    out.append({"type": "done", "milestone": m["id"], "row": r["label"], "before": base, "after": cur})
                elif base and not _same(base, cur, r["precision"]):
                    out.append({"type": "moved", "milestone": m["id"], "row": r["label"], "before": base, "after": cur})
            if not hit and not first:
                out.append({"type": "row_changed", "milestone": None, "row": r["label"], "before": (o or {}).get("dates"), "after": r["dates"]})
            continue
        if first:
            for m in hit:
                da = (m.get("watch") or {}).get("done_if_after")
                if da and m.get("status") != "done" and _d(cur) and _d(cur) > _d(da) and _d(cur) <= today:
                    out.append({"type": "done", "milestone": m["id"], "row": r["label"], "before": m.get("date"), "after": cur})
                    continue
                if not (m.get("watch") or {}).get("compare_base", True):
                    continue
                base = m.get("date")
                actual = r["flag"] == "A" or (r["flag"] is None and _d(cur) and _d(cur) <= today)
                if actual and m.get("status") != "done" and base and _d(cur) and abs((_d(cur) - _d(base)).days) < 400:
                    out.append({"type": "done", "milestone": m["id"], "row": r["label"], "before": base, "after": cur})
                elif not actual and base and not _same(base, cur, r["precision"]):
                    out.append({"type": "moved", "milestone": m["id"], "row": r["label"], "before": base, "after": cur})
            continue
        if o is None:
            if hit and hit[0].get("status") != "done":
                kind = "moved" if r["flag"] == "T" or (_d(cur) and _d(cur) > today) else "done"
                out.append({"type": kind, "milestone": mid, "row": r["label"], "before": hit[0].get("date"), "after": cur, "flag": r["flag"]})
            else:
                out.append({"type": "new_row", "milestone": mid, "row": r["label"], "before": None, "after": cur, "flag": r["flag"]})
            continue
        ocur = o["dates"][-1]
        changed = not _same(ocur, cur, r["precision"]) or (len(r["dates"]) != len(o["dates"]) and parser != "cnsc_facility")
        if hit and w.get("on_change") == "done" and changed:
            out.append({"type": "done", "milestone": mid, "row": r["label"], "before": ocur, "after": cur})
        elif o.get("flag") != "A" and r.get("flag") == "A":
            out.append({"type": "done", "milestone": mid, "row": r["label"], "before": ocur, "after": cur})
        elif o.get("flag") == "T" and r.get("flag") is None and changed and _d(cur) and _d(cur) <= today:
            out.append({"type": "done", "milestone": mid, "row": r["label"], "before": ocur, "after": cur})
        elif changed:
            out.append({"type": "moved", "milestone": mid, "row": r["label"], "before": ocur, "after": cur, "flag": r.get("flag")})
    return out


def _fetch(url):
    import ratekeeper
    return ratekeeper.fetch(url, {"User-Agent": "Mozilla/5.0 (swing-desk licensing calendar; official pages only)",
                                  "Accept": "text/html,application/xhtml+xml"}, timeout=30)


def track(today=None, fetch=None):
    """Read every watched official page once, compare with the last snapshot, log and return the changes.
    Each change: {type moved|done|new_row|row_changed|unreadable, milestone, project, row, before, after, days, url, tickers}."""
    today = today or dt.date.today()
    fetch = fetch or _fetch
    snap = dict(_load_json(WATCH, {}))
    ms = milestones()
    by = {m["id"]: m for m in ms}
    urls = {}
    for m in ms:
        w = m.get("watch") or {}
        if w.get("url"):
            urls.setdefault(w["url"], w.get("parser", "text"))
    changes = []
    for url, parser in urls.items():
        prev = snap.get(url) or {}
        try:
            lines = page_text(fetch(url))
            rows = parse_rows(lines, parser)
            if not rows:
                raise ValueError("no dated rows on the page")
        except Exception as e:
            import secrets_guard
            prev["fails"] = int(prev.get("fails", 0)) + 1
            prev["last_error"] = secrets_guard.scrub(str(e))[:160]
            snap[url] = prev
            if prev["fails"] == 3:
                changes.append({"type": "unreadable", "milestone": None, "url": url, "row": prev["last_error"]})
            continue
        for c in compare(url, parser, prev.get("rows"), rows, ms, today):
            m = by.get(c.get("milestone")) or {}
            c.update(url=url, project=m.get("project") or next((x["project"] for x in ms if (x.get("watch") or {}).get("url") == url), url),
                     what=m.get("what"), tickers=(m.get("tickers") or []) + [t for t in (m.get("readthrough") or []) if t not in (m.get("tickers") or [])],
                     days=_days(c.get("before"), c.get("after")) if isinstance(c.get("before"), str) else None,
                     baseline=not prev.get("rows"))
            changes.append(c)
        snap[url] = {"rows": rows, "checked": str(today), "fails": 0}
    seen_c, uniq = set(), []
    for c in changes:  # one alert per milestone and kind (a CNSC renewal changes both licence dates)
        k = (c.get("milestone"), c["type"]) if c.get("milestone") else id(c)
        if k not in seen_c:
            seen_c.add(k)
            uniq.append(c)
    changes = uniq
    for c in changes:
        mid = c.get("milestone")
        if c["type"] in ("moved", "done") and mid:
            set_live(mid, date=c["after"] if c["type"] == "moved" else None, status="done" if c["type"] == "done" else None,
                     done_on=c["after"] if c["type"] == "done" else None, seen=str(today), source=c["url"],
                     label=f"{c['row'][:80]} ({c['after']}, seen {today})")
        log({"seen": str(today), **{k: c.get(k) for k in ("type", "milestone", "project", "what", "row", "before", "after", "days", "url", "tickers", "baseline")}})
    _save(WATCH, snap)
    return changes


def change_text(c):
    """A change in one plain sentence for the team."""
    if c["type"] == "unreadable":
        return f"Licensing calendar: can't read {c['url']} for 3 days ({c.get('row')}); its dates aren't being checked."
    who = f"{c.get('project')}: {c.get('what') or c.get('row')}"
    tk = f" Hits {', '.join(c['tickers'][:5])}." if c.get("tickers") else ""
    if c["type"] == "moved":
        d = c.get("days")
        way = "" if d is None else (f" {abs(d)} days {'LATER' if d > 0 else 'EARLIER'}" if abs(d) < 60 else f" {abs(d) / 30.4:.0f} months {'LATER' if d > 0 else 'EARLIER'}")
        return f"DATE MOVED{way}: {who} was {c.get('before')}, the official page now says {c.get('after')}.{tk} Source: {c['url']}"
    if c["type"] == "done":
        d = _days(c.get("before"), c.get("after")) if c.get("before") else None
        when = "" if d is None else (" on schedule" if abs(d) <= ON_TIME_DAYS else
                                     (f", {abs(d)} days {'early' if d < 0 else 'late'}" if abs(d) < 60 else
                                      f", {abs(d) / 30.4:.0f} months {'early' if d < 0 else 'late'}"))
        was = f"the date on file was {c['before']}" if c.get("before") else "no date was on file"
        how = ""
        if c.get("by") == "news":
            how = (" Per an official site." if c.get("official") else f" Per {c.get('headlines', 2)} different headlines;") + \
                  ("" if c.get("official") else " no official page has shown it yet.")
        return f"DONE{when}: {who} on {c.get('after')} ({was}).{how}{tk} Source: {c['url']}"
    if c["type"] == "new_row":
        return f"New schedule line on the official page for {c.get('project')}: {c.get('row')} {c.get('after')}{' (' + c['flag'] + ')' if c.get('flag') else ''}. Source: {c['url']}"
    return f"Schedule page changed for {c.get('project')}: {c.get('row')} now {c.get('after')}. Source: {c['url']}"


def is_big(c):
    """Moves and completions of a milestone on file are news, and so is any new or changed line on an official page that
    reads like a decision (final reports, permits or licences issued, renewals, denials). The rest goes to the page quietly."""
    if c.get("baseline") and not c.get("milestone"):
        return False
    if c["type"] in ("moved", "done") and c.get("milestone"):
        return True
    return c["type"] in ("new_row", "moved", "done", "row_changed") and bool(BIG_WORDS.search(str(c.get("row") or "")))
