"""Frames: everything the desk knew at one moment, and nothing after it (Blueprint v2, Dec 8 2026).

Faudel: "Any commit shows what the desk knew at that moment." "No future leaks: a frame holds only what existed before
it, checked every round."

A frame is one JSON file with a hash. It is built from two things, each cut at the frame's minute:
  - prices: every value carries the minute it became knowable (STAMPS, BAR_AT, OUTSIDE), and only earlier ones are read;
  - a snapshot: the last save of state.json before the frame (the desk's news, notes, calls, positions, calendar).
What happened next (the fill, the moves after it) is never in a frame: outcomes are another module and another file.

Two guards. The suite runs both (t91) and every round runs them again on its frames:
  - leak_check(frame): every item, number and snapshot must be stamped strictly before the frame's minute;
  - unchanged_by_future(...): the frame built from everything must equal the frame built from sources with every later
    value removed. A future row that changes a frame is a leak, whatever its stamp says.

Frames hold percent moves, never raw stock prices. They still live only in the private repo (branch tm): they carry
news text and numbers made from Alpaca's bars.

v0 moments (New York): pre 09:15 (after the morning brief; fills at the open), am 09:50 (fills at the 10:00 price),
eve 19:05 (fills at the next open). Not "2 PM, filled at the next 5-minute bar" as first planned: on Dec 8 the 5-minute files held 7 tickers
and the 15-minute files 14, while data/intraday has the open, 9:35, 9:45, 10:00, 15:30 and close for all 84. Any other
moment needs 5-minute bars for the 84 first (research/ideas.json, "bars5-for-the-84").

  python3 -m timemachine.frames compile --data ../swing-desk-data/data --snap ../swing-desk-data:origin/bk1207 \
      --day 2026-12-01 --out /tmp/frames
  python3 -m timemachine.frames check /tmp/frames/2026-12-01/am.json
"""
import bisect
import csv
import datetime as dt
import gzip
import hashlib
import json
import os
import re
import statistics
import subprocess
import sys
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
V = 1  # 1 (Dec 10): the last sessions the frame knows of, and the rules' own log (setup items), for the desk's replay
MOMENTS = {"pre": {"at": "09:15", "fill": "open", "session": "same"},
           "am": {"at": "09:50", "fill": "px1000", "session": "same"},
           "eve": {"at": "19:05", "fill": "open", "session": "next"}}
# The minute each price became knowable, on its own day (data/intraday: px935 is the 9:34 bar's close, and so on).
# pre_px is the last pre-market print, whenever that was: knowable for sure only once the session has opened.
STAMPS = {"ron": "09:30", "open": "09:30", "pre_px": "09:30", "px935": "09:35", "px945": "09:45", "px1000": "10:00",
          "px1530": "15:30", "close": "16:00", "ah_px": "20:00"}
BAR_AT = "16:15"      # the day's finished bar (return, volume). A half day ends at 1 PM; we wait for 4:15 anyway
OUTSIDE_AT = "19:00"  # outside series: officialdaily.known()'s "public by about 7 PM", after the delay below
OUTSIDE = {"^VIX": 1, "DGS3MO": 0, "DGS10": 0, "HENRYHUB": 8, "WTI": 8, "BRENT": 8}  # = officialdaily.AVAILABLE (t91)
LOOK = {"news": 5, "post": 2, "call": 21, "event": 21, "lesson": 7, "setup": 7}  # calendar days of each kind a frame carries
SESSIONS = 15  # how many finished sessions a frame lists (a call for 10 sessions made 10 sessions ago is still countable)
STAMP = re.compile(r"\d{4}-\d\d-\d\d \d\d:\d\d")
NEVER = "9999-12-31 00:00"  # the stamp of a value the record of arrivals says our files do not hold yet
TOP = {"v", "t", "tz", "day", "kind", "fill", "field", "core", "sessions", "numbers", "snapshot", "items", "dropped", "hash"}


# ---------------------------------------------------------------- small things
def _f(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v and abs(v) != float("inf") else None


def _pct(x, n=2):
    return round(100.0 * x, n)


def _comp(rets):
    p = 1.0
    for r in rets:
        p *= 1.0 + r
    return p - 1.0


def minute(epoch):
    """An epoch time as the desk's clock wrote it: 'YYYY-MM-DD HH:MM', New York."""
    return dt.datetime.fromtimestamp(float(epoch), NY).strftime("%Y-%m-%d %H:%M")


def _back(day, n):
    return (dt.date.fromisoformat(day) - dt.timedelta(days=n)).isoformat()


_URL = re.compile(r"https?://\S+")
_MAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PAIR = re.compile(r"(?i)\b(api[_-]?key|apikey|access[_-]?token|token|secret|password|passwd|authorization)(\s*[=:]\s*)\S+")
_LONG = re.compile(r"[A-Za-z0-9_\-]{24,}")


def clean(s, n=600):
    """Text as a frame may carry it: no links, no addresses, nothing shaped like a key. The old saves were made before
    the desk stripped keys from its own error messages (Dec 2026), so a frame never copies their text unwashed."""
    s = _URL.sub("", str(s or ""))
    s = _MAIL.sub("[email]", s)
    s = _PAIR.sub(lambda m: m.group(1) + m.group(2) + "[masked]", s)
    s = _LONG.sub(lambda m: "[masked]" if re.search(r"[A-Za-z]", m.group(0)) and re.search(r"\d", m.group(0)) else m.group(0), s)
    return " ".join(s.split())[:n]


def clean_obj(o, n=240, depth=4):
    """The same wash for every string inside a small dict or list."""
    if isinstance(o, str):
        return clean(o, n)
    if isinstance(o, bool) or o is None or isinstance(o, int):
        return o
    if isinstance(o, float):
        return o if _f(o) is not None else None
    if isinstance(o, dict) and depth:
        return {clean(k, 60): clean_obj(v, n, depth - 1) for k, v in sorted(o.items(), key=lambda kv: str(kv[0]))}
    if isinstance(o, (list, tuple)) and depth:
        return [clean_obj(v, n, depth - 1) for v in list(o)[:60]]
    return clean(o, n)


def digest(frame):
    body = {k: v for k, v in frame.items() if k != "hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()


# ---------------------------------------------------------------- prices, each with the minute it became knowable
class Prices:
    """Daily rows (t, date, ret, ron, volume; outside series: close) and data/intraday rows. Read only through known().
    arrivals: {series: [(minute of a fetch, the latest date the series held then), ...]}, oldest first, from
    data/daily/_arrivals.json. Where a value's arrival was measured, that minute is its stamp; where it was not (it was
    already there at the first recorded fetch), the delay table is: the cautious side of what was measured."""

    def __init__(self, daily=(), intraday=(), outside=None, arrivals=None):
        self.outside = dict(OUTSIDE if outside is None else outside)
        self.arrivals = arrivals or {}
        self.daily, self.intra = {}, {}
        for r in daily:
            self.daily.setdefault(r["t"], {})[str(r["date"])[:10]] = r
        for r in intraday:
            self.intra.setdefault(r["t"], {})[str(r["date"])[:10]] = r
        self.sessions = sorted({d for t, rows in self.daily.items() if t not in self.outside for d in rows})

    def _outside_at(self, name, d):
        """When a value of an outside series dated d became knowable: the minute our files first held it where that was
        recorded, else 7 PM New York its delay in sessions later."""
        seen = self.measured(name, d)
        if seen:
            return seen
        i = bisect.bisect_left(self.sessions, d) + self.outside[name]
        return f"{self.sessions[i]} {OUTSIDE_AT}" if i < len(self.sessions) else None

    def measured(self, name, d):
        """The minute of the first recorded fetch that held the value dated d; None if the record cannot say (the value
        was already there when it began); NEVER if the record runs past d and still does not hold it."""
        checks = self.arrivals.get(name) or []
        if not checks or d <= checks[0][1]:
            return None
        return next((at for at, latest in checks if latest >= d), NEVER)

    def known(self, T, names=None):
        """What was knowable strictly before minute T: finished bars, today's prints so far, the last after-hours
        move, the outside series as they had arrived."""
        day = T[:10]
        out = {"bars": {}, "today": {}, "ah": {}, "outside": {}}
        for t in (sorted(self.daily) if names is None else names):
            rows = self.daily.get(t) or {}
            if t in self.outside:
                vals = [(d, _f(r.get("close")), self._outside_at(t, d)) for d, r in sorted(rows.items())]
                vals = [v for v in vals if v[1] is not None and v[2] and v[2] < T]
                if vals:
                    out["outside"][t] = vals[-2:]
                continue
            bars = [(d, _f(r.get("ret")), _f(r.get("volume"))) for d, r in sorted(rows.items()) if f"{d} {BAR_AT}" < T]
            bars = [b for b in bars if b[1] is not None]
            if bars:
                out["bars"][t] = bars
            pts = {}
            if f"{day} {STAMPS['ron']}" < T and _f((rows.get(day) or {}).get("ron")) is not None:
                pts["ron"] = _f(rows[day]["ron"])
            mine = self.intra.get(t) or {}
            for k, at in STAMPS.items():
                v = _f((mine.get(day) or {}).get(k)) if k not in ("ron", "ah_px", "pre_px") else None
                if v is not None and f"{day} {at}" < T:
                    pts[k] = v
            if pts:
                out["today"][t] = pts
            for d in sorted(mine, reverse=True):
                if f"{d} {STAMPS['ah_px']}" < T:
                    a, c = _f(mine[d].get("ah_px")), _f(mine[d].get("close"))
                    if a and c:
                        out["ah"][t] = (d, a / c - 1.0)
                    break
        return out

    def cut(self, T):
        """A copy with every value not knowable before T physically gone (for unchanged_by_future)."""
        daily, intra = [], []
        for t, rows in self.daily.items():
            for d, r in rows.items():
                if t in self.outside:
                    at = self._outside_at(t, d)
                    if at and at < T:
                        daily.append(dict(r))
                elif f"{d} {BAR_AT}" < T:
                    daily.append(dict(r))
                elif f"{d} {STAMPS['ron']}" < T:
                    daily.append({"t": t, "date": d, "ron": r.get("ron")})
        for t, rows in self.intra.items():
            for d, r in rows.items():
                keep = {k: r.get(k) for k, at in STAMPS.items() if k != "ron" and f"{d} {at}" < T and r.get(k) not in (None, "")}
                if keep:
                    intra.append({"t": t, "date": d, **keep})
        return Prices(daily, intra, self.outside, self.arrivals)


def load_prices(data_dir, first, last, names=None, back_days=130, intraday=True):
    """The monthly price files (the private repo's data/ layout) for first..last, plus the months the look-back needs."""
    a = dt.date.fromisoformat(first) - dt.timedelta(days=back_days)
    b = dt.date.fromisoformat(last)
    want = None if names is None else set(names)
    daily, intra = [], []
    y, m = a.year, a.month
    while (y, m) <= (b.year, b.month):
        for kind, name, rows in (("daily", f"{y}-{m:02d}.csv.gz", daily), ("intraday", f"{y}-{m:02d}.csv", intra)):
            p = os.path.join(data_dir, kind, name)
            if not os.path.exists(p) or (kind == "intraday" and not intraday):
                continue
            with (gzip.open(p, "rt", newline="") if p.endswith(".gz") else open(p, newline="")) as f:
                rows.extend(r for r in csv.DictReader(f) if want is None or r["t"] in want)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    arrivals = {}
    try:
        with open(os.path.join(data_dir, "daily", "_arrivals.json")) as f:
            for name, rec in (json.load(f).get("series") or {}).items():
                arrivals[name] = sorted((c["at"], c["latest"]) for c in rec.get("checks") or [] if _stamp(c.get("at")) and c.get("latest"))
    except (OSError, ValueError, AttributeError):
        pass
    return Prices(daily, intra, arrivals=arrivals)


def numbers(k, T, field, extra=("SPY",)):
    """The frame's numbers: past moves in percent for each name, the field's last day, the outside series. Each block
    says as_of: the stamp of the newest value in it."""
    day, tick, newest = T[:10], {}, ""
    for t in sorted(set(field) | set(extra)):
        bars = k["bars"].get(t)
        if not bars:
            continue
        rets = [b[1] for b in bars]
        e = {"last": bars[-1][0], "n": min(len(rets), 60), "r1": _pct(rets[-1])}
        as_of = f"{bars[-1][0]} {BAR_AT}"
        for n in (5, 20, 60):
            if len(rets) >= n:
                e[f"r{n}"] = _pct(_comp(rets[-n:]))
        if len(rets) >= 20:
            e["vol20"] = _pct(statistics.pstdev(rets[-20:]))
            lv, top = 1.0, 0.0
            for r in rets[-20:]:
                lv *= 1.0 + r
                top = max(top, lv)
            e["off_hi20"] = _pct(lv / top - 1.0)
        vols = [b[2] for b in bars[-21:]]
        if len(vols) == 21 and all(v is not None for v in vols) and sum(vols[:-1]) > 0:
            e["vr"] = round(vols[-1] / (sum(vols[:-1]) / 20.0), 2)
        p, today = k["today"].get(t) or {}, {}
        if "ron" in p:
            today["gap"] = _pct(p["ron"])
        for name, a, b in (("first5", "px935", "open"), ("early", "px945", "open"), ("last30", "close", "px1530")):
            if p.get(a) and p.get(b):
                today[name] = _pct(p[a] / p[b] - 1.0)
        if bars[-1][0] == day and "ron" in p:
            today["day"] = _pct((1.0 + rets[-1]) / (1.0 + p["ron"]) - 1.0)
        if today:
            e["today"] = today
            as_of = max([as_of] + [f"{day} {STAMPS[x]}" for x in p])
        ah = k["ah"].get(t)
        if ah and ah[0] == bars[-1][0]:
            e["ah"] = _pct(ah[1])
            as_of = max(as_of, f"{ah[0]} {STAMPS['ah_px']}")
        e["as_of"] = as_of
        newest = max(newest, as_of)
        tick[t] = e
    out = {"tickers": tick}
    cur = [tick[t] for t in field if t in tick]
    if cur:
        last = max(e["last"] for e in cur)
        cur = [e for e in cur if e["last"] == last]
        mk = {"last": last, "n": len(cur), "med_r1": round(statistics.median(e["r1"] for e in cur), 2),
              "up_share": round(sum(1 for e in cur if e["r1"] > 0) / len(cur), 3), "as_of": f"{last} {BAR_AT}"}
        for n in (5, 20):
            have = [e[f"r{n}"] for e in cur if f"r{n}" in e]
            if have:
                mk[f"med_r{n}"] = round(statistics.median(have), 2)
        out["field"] = mk
    for name, vals in sorted(k["outside"].items()):
        d, v, at = vals[-1]
        o = {"date": d, "value": round(v, 4), "as_of": at}
        if len(vals) > 1:
            o["chg"] = round(v - vals[-2][1], 4)
        out.setdefault("outside", {})[name] = o
        newest = max(newest, at)
    out["as_of"] = newest or None
    return out


# ---------------------------------------------------------------- snapshots: the desk's own saves
class Snapshots:
    """Saves of state.json, oldest first: (minute, id, state or a function that reads it). at(T) is the last one
    strictly before T; two saves in the same minute keep the order they were given in."""

    def __init__(self, entries):
        self.entries = sorted(entries, key=lambda e: e[0])
        self._keys = [e[0] for e in self.entries]
        self._memo = (None, None)

    def at(self, T):
        i = bisect.bisect_left(self._keys, T) - 1
        if i < 0:
            return None
        at, sid, state = self.entries[i]
        if callable(state):
            if self._memo[0] != sid:
                self._memo = (sid, state())
            state = self._memo[1]
        return at, sid, state

    def cut(self, T):
        return Snapshots([e for e in self.entries if e[0] < T])


def git_snapshots(sources, path="state.json"):
    """Every commit of state.json on the given (repo folder, ref) pairs, by commit time. A blobless clone fetches
    each save the first time it is read."""
    entries = []
    for repo, ref in sources:
        r = subprocess.run(["git", "-C", repo, "log", ref, "--format=%H %ct", "--", path], capture_output=True, text=True, timeout=300)
        if r.returncode:
            raise RuntimeError(f"cannot list saves on {ref}: {r.stderr.strip()[:200]}")
        for line in reversed(r.stdout.split("\n")):  # git lists the newest first
            if line.strip():
                h, ct = line.split()
                entries.append((minute(ct), h, lambda repo=repo, h=h: json.loads(subprocess.run(
                    ["git", "-C", repo, "show", f"{h}:{path}"], capture_output=True, text=True, timeout=300, check=True).stdout)))
    return Snapshots(entries)


def _stamp(s):
    return s if isinstance(s, str) and STAMP.fullmatch(s) else None


def items_of(st, at, T, day):
    """The snapshot as dated items. `at` is the save's minute: anything in it without its own clock time is stamped
    seen_at = at (it existed by then). layer: world (public record), desk (our own reading of it), owner (Faudel's
    posts: he is a contestant too, so the others never get his calls)."""
    out, dropped = [], {}

    def drop(why):
        dropped[why] = dropped.get(why, 0) + 1

    def add(kind, layer, seen, public=None, **body):
        seen = seen or at
        if not seen < T or (public and not public < T):
            return drop("stamped at or after the frame")
        it = {"kind": kind, "layer": layer, "seen_at": seen}
        if public:
            it["public_at"] = public
        it.update({k: v for k, v in body.items() if v not in (None, "", [], {})})
        out.append(it)

    for n in st.get("news_feed") or []:
        ts = _f(n.get("ts"))
        if ts is None:
            drop("news with no time")
            continue
        pub = minute(ts)
        if pub[:10] < _back(day, LOOK["news"]):
            continue
        src = clean(n.get("source"), 80)
        add("news", "world", minute(n["seen"]) if _f(n.get("seen")) else None, pub, ticker=n.get("ticker"), source=src,
            title=clean(n.get("title"), 240), restricted=bool(re.search(r"(?i)benzinga|alpaca", src)) or None,
            desk={k: (clean(n[k], 240) if isinstance(n[k], str) else n[k]) for k in ("materiality", "novelty", "direction", "event_type", "why") if n.get(k) is not None})
    for p in st.get("feed") or []:
        t = _stamp(p.get("t"))
        if not t:
            drop("post with no time")
        elif t[:10] >= _back(day, LOOK["post"]):
            add("post", "owner" if p.get("who") == "owner" else "desk", t, who=p.get("who"), post_kind=p.get("kind"),
                title=clean(p.get("title"), 160), text=clean(p.get("text")), tickers=sorted(p.get("tickers") or []) or None)
    for c in st.get("calls") or []:
        if str(c.get("date") or "") < _back(day, LOOK["call"]):
            continue
        add("call", "desk", _stamp(f"{c.get('date')} {c.get('time')}"), role=c.get("role"), ticker=c.get("ticker"),
            direction=c.get("direction"), days=c.get("days"), p=c.get("p"), vs=c.get("vs"), date=c.get("date"),
            why=clean(c.get("why"), 240), result=c.get("result"), move_pct=c.get("move_pct"))
    for e in st.get("setup_log") or []:  # the rules' own log: what they armed, skipped or were told to pause, and why.
        if str(e.get("date") or "") >= _back(day, LOOK["setup"]):  # Price levels and the later "would it have filled" stay out
            add("setup", "desk", _stamp(f"{e.get('date')} {e.get('time')}"), date=e.get("date"), ticker=e.get("ticker"), setup=e.get("setup"),
                decision=e.get("decision"), dist_to_entry_pct=e.get("dist_to_entry_pct"), reward_risk=e.get("reward_risk"), reason=clean(e.get("reason"), 200))
    book = st.get("book") or {}
    lots = {t: {s: (_f(v.get("qty")) or 0.0) * (_f(v.get("cost")) or 0.0) for s, v in by.items() if isinstance(v, dict)}
            for t, by in (book.get("lots") or {}).items() if isinstance(by, dict)}
    total = (_f(book.get("cash")) or 0.0) + sum(sum(v.values()) for v in lots.values())
    for t in sorted(lots):
        if sum(lots[t].values()) > 0 and total > 0:
            add("position", "desk", None, ticker=t, setups=sorted(s for s, v in lots[t].items() if v > 0),
                cost_share_pct=_pct(sum(lots[t].values()) / total))
    stance = (st.get("judgment") or {}).get("stance") or {}
    if stance:
        add("stance", "desk", None, date=stance.get("date"), summary=clean(stance.get("summary")),
            setups={k: v.get("mult") for k, v in sorted((stance.get("setups") or {}).items()) if isinstance(v, dict)},
            tickers={k: v.get("mult") for k, v in sorted((stance.get("tickers") or {}).items()) if isinstance(v, dict)})
    for c in st.get("catalysts") or []:
        if str(c.get("date") or "") >= _back(day, 1):
            add("calendar", "desk", None, event_at=c.get("date"), ticker=c.get("ticker"), what=clean(c.get("what"), 240), by=c.get("by"))
    brief = st.get("brief") or {}
    if isinstance(brief.get("calendar"), dict):
        add("calendar", "world", _stamp(brief.get("built")), what="the market calendar in the morning brief", data=clean_obj(brief["calendar"]))
    for e in st.get("event_memory") or []:
        if str(e.get("date") or "") >= _back(day, LOOK["event"]):
            add("event", "desk", None, date=e.get("date"), ticker=e.get("ticker"), type=e.get("type"), title=clean(e.get("title"), 200),
                materiality=e.get("materiality"), called=e.get("direction_called"), r1=e.get("r1"), r5=e.get("r5"))
    for e in st.get("lessons") or []:
        if str(e.get("date") or "") >= _back(day, LOOK["lesson"]):
            add("lesson", "desk", None, date=e.get("date"), title=clean(e.get("title"), 200), lesson=clean(e.get("lesson"), 400), cause=e.get("cause"))
    out.sort(key=lambda it: (it.get("public_at") or it["seen_at"], it["kind"], json.dumps(it, sort_keys=True, default=str)))
    return out, dropped


# ---------------------------------------------------------------- the frame, and its guards
def compile_frame(day, kind, prices, snaps, field, extra=("SPY",), core=()):
    m = MOMENTS[kind]
    T = f"{day} {m['at']}"
    names = sorted(set(field) | set(extra) | set(prices.outside))
    known = prices.known(T, names)
    done = sorted({b[0] for t in list(extra) + sorted(field) for b in (known["bars"].get(t) or [])[-SESSIONS:]})[-SESSIONS:]
    frame = {"v": V, "t": T, "tz": "America/New_York", "day": day, "kind": kind,
             "fill": {"point": m["fill"], "session": m["session"]}, "field": sorted(field), "core": sorted(set(core) & set(field)), "sessions": done,
             "numbers": numbers(known, T, field, extra), "snapshot": None, "items": [], "dropped": {}}
    got = snaps.at(T) if snaps is not None else None
    if got:
        at, sid, st = got
        frame["items"], frame["dropped"] = items_of(st, at, T, day)
        posts = [p["t"] for p in st.get("feed") or [] if _stamp(p.get("t"))]
        frame["snapshot"] = {"id": str(sid), "at": at, "newest_inside": max(posts) if posts else None}
    frame["hash"] = digest(frame)
    return frame


def leak_check(frame):
    """Every way this frame could be holding its own future. An empty list is a pass."""
    T = frame.get("t")
    if not _stamp(T):
        return ["the frame has no time"]
    bad = [f"unknown part: {k}" for k in sorted(set(frame) - TOP)]

    def before(s, what):
        if not _stamp(s):
            bad.append(f"{what}: no full time stamp ({s!r})")
        elif not s < T:
            bad.append(f"{what}: stamped {s}, not before the frame ({T})")

    snap = frame.get("snapshot")
    if snap:
        before(snap.get("at"), "snapshot")
        if snap.get("newest_inside") and _stamp(snap.get("at")) and snap["newest_inside"] > snap["at"]:
            bad.append(f"snapshot: holds a post from {snap['newest_inside']}, after its own save at {snap['at']}")
    for i, it in enumerate(frame.get("items") or []):
        before(it.get("seen_at"), f"item {i} ({it.get('kind')}) seen_at")
        if "public_at" in it:
            before(it["public_at"], f"item {i} ({it.get('kind')}) public_at")

    def walk(o, where):
        if isinstance(o, dict):
            if o.get("as_of") is not None:
                before(o["as_of"], f"numbers {where}".strip())
            for k, v in o.items():
                walk(v, f"{where} {k}".strip())

    walk(frame.get("numbers") or {}, "")
    for d in frame.get("sessions") or []:
        before(f"{d} {BAR_AT}", f"session {d}")
    f = frame.get("fill") or {}
    if f.get("point") not in STAMPS or f.get("session") not in ("same", "next"):
        bad.append("fill: not a price we have for every name")
    elif f["session"] == "same" and f"{T[:10]} {STAMPS[f['point']]}" < T:
        bad.append(f"fill: {f['point']} was printed before the frame")
    if frame.get("hash") != digest(frame):
        bad.append("hash: does not match the content")
    return bad


def arrived_late(frame, prices):
    """Outside values this frame holds that, by the record of arrivals, reached our files at or after its minute. Only
    what the record proves: a value whose arrival was never measured is not listed. A frame that lists any is wrong."""
    out = []
    for name, v in sorted(((frame.get("numbers") or {}).get("outside") or {}).items()):
        seen = prices.measured(name, v.get("date") or "")
        if seen and not seen < frame["t"]:
            when = "do not hold it yet" if seen == NEVER else f"first held it at {seen}"
            out.append(f"{name} of {v.get('date')}: our files {when}, and the frame is from {frame['t']}")
    return out


def unchanged_by_future(day, kind, prices, snaps, field, extra=("SPY",), core=()):
    """Build the frame from everything, then from sources with every later value removed. They must be the same frame."""
    T = f"{day} {MOMENTS[kind]['at']}"
    a = compile_frame(day, kind, prices, snaps, field, extra, core)
    b = compile_frame(day, kind, prices.cut(T), snaps.cut(T) if snaps is not None else None, field, extra, core)
    return a["hash"] == b["hash"], a, b


def write_frame(frame, out_dir):
    """<out>/<day>/<kind>.json. Refuses a frame that fails its own check or holds a guarded value."""
    bad = leak_check(frame)
    if bad:
        raise ValueError("frame not written: " + "; ".join(bad[:5]))
    text = json.dumps(frame, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    try:
        import secrets_guard as g
        items = g.secret_items()
        if g._env_file_names() is None:
            # Off the VM its env file cannot be read, and the desk's guard then treats EVERY unknown variable as private.
            # In the workflow that made the workflow's own name a secret, and the Dec 10 frames (whose posts mention the
            # Time Machine) were refused. Off the VM, a frame is checked against variables named like a credential.
            items = [(n, v) for n, v in items if g._NAMES.search(n)]
        held = g.find(text, items)
    except ImportError:
        held = []
    if held:
        raise ValueError("frame not written: it holds the value of " + ", ".join(sorted(held)))
    p = os.path.join(out_dir, frame["day"], frame["kind"] + ".json")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(text + "\n")
    return p


def the_core(root="."):
    """The ten uranium and nuclear names the desk was built around (pattern_lab.NUC), read without importing it."""
    import ast
    with open(os.path.join(root, "pattern_lab.py")) as f:
        tree = ast.parse(f.read())
    return list(next(ast.literal_eval(n.value) for n in tree.body
                     if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == "NUC" for t in n.targets)))


def the_field(root="."):
    """The 84, exactly as pattern_lab.universe() lists them (t91 holds the two together): the core ten, then the related
    universe in config.json. Read from the files without importing pattern_lab, so the nightly run needs no pandas."""
    with open(os.path.join(root, "config.json")) as f:
        cfg = json.load(f)
    nuc = the_core(root)
    return nuc + [t for t in (cfg.get("panic_rebound") or {}).get("related_universe", []) if t not in nuc]


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(prog="timemachine.frames")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("compile")
    c.add_argument("--data", required=True, help="the private repo's data/ folder")
    c.add_argument("--snap", action="append", default=[], help="repo_folder:ref holding the saves of state.json (repeatable)")
    c.add_argument("--day", required=True)
    c.add_argument("--to")
    c.add_argument("--kinds", default="pre,am,eve")
    c.add_argument("--out", required=True)
    k = sub.add_parser("check")
    k.add_argument("files", nargs="+")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        worst = 0
        for p in a.files:
            with open(p) as f:
                bad = leak_check(json.load(f))
            print(p, "clean" if not bad else "LEAK: " + "; ".join(bad[:4]))
            worst = max(worst, 1 if bad else 0)
        return worst
    field = the_field()
    prices = load_prices(a.data, a.day, a.to or a.day, names=set(field) | {"SPY"} | set(OUTSIDE))
    snaps = git_snapshots([tuple(s.rsplit(":", 1)) for s in a.snap]) if a.snap else None
    days = [d for d in prices.sessions if a.day <= d <= (a.to or a.day)]
    made = leaks = 0
    for day in days:
        for kind in a.kinds.split(","):
            same, frame, _ = unchanged_by_future(day, kind, prices, snaps, field, core=the_core())
            if not same:
                leaks += 1
                print(f"{day} {kind}: LEAK: the future changes this frame; not written")
                continue
            write_frame(frame, a.out)
            made += 1
            print(f"{day} {kind}: {len(frame['numbers']['tickers'])} names, {len(frame['items'])} items, snapshot {(frame['snapshot'] or {}).get('at')}, {frame['hash'][:12]}")
    print(f"frames written: {made}; refused: {leaks}")
    return 1 if leaks else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
