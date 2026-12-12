"""The Time Machine's nightly run (Blueprint v2, Dec 9 2026). One entry point, so the workflow file in the private repo
never has to change: it checks out this repo and calls

  python3 -m timemachine.run nightly --data <private>/data --old <private>:<backup ref> --new <this repo>:<ref> --tm <folder>

Everything is written under --tm, which the workflow commits to the private repo's branch `tm` (never `main`):
  frames/<day>/<kind>.json            built once, each rebuilt from cut sources first (frames.unchanged_by_future)
  outcomes/<day>/<kind>.json          rewritten every night: windows ripen
  answers/<contestant>/<day>/<kind>.json
  scores/<round>.json                 only when a round file is given: nothing is scored before its round is written down
  status.json                         what this run did, in counts

A frame is built the night after its session, once the VM's evening saves are in; never for a moment still ahead.
"""
import datetime as dt
import glob
import json
import os
import subprocess
import sys

from . import baselines as B
from . import desk as D
from . import frames as F
from . import outcomes as O
from . import score as S

SINCE = "2026-11-20"  # layer a: the first day the desk saved what it knew
ROSTER = {**B.BASELINES, **D.DESK}  # every contestant that answers from a frame alone: the nightly run answers for them
BACKUP = "backup-public-history-20261207"  # private repo branch: the saves of state.json up to the Dec 7 rewrite
OLD_LAST = "2026-12-07"                    # the last session whose frames need that branch


def _read(p):
    with open(p) as f:
        return json.load(f)


def _write(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n")


def snapshots(old, new):
    """Every save on the backup branch, then the saves of the live history made after the backup's last one."""
    entries = list(F.git_snapshots([old]).entries) if old else []
    last = entries[-1][0] if entries else ""
    if new:
        entries += [e for e in F.git_snapshots([new]).entries if e[0] > last]
    return F.Snapshots(entries)


def frame_files(tm):
    root = os.path.join(tm, "frames")
    out = []
    for day in sorted(os.listdir(root)) if os.path.isdir(root) else []:
        for kind in F.MOMENTS:
            p = os.path.join(root, day, kind + ".json")
            if os.path.exists(p):
                out.append((day, kind, p))
    return out


def _stored(p, key):
    try:
        return _read(p).get(key)
    except (OSError, ValueError, AttributeError):
        return None


def nightly(data, old, new, tm, since=SINCE, now=None, rebuild=False, field=None, prices=None, core=(), frozen=False):
    """frozen: a round has been written down, so stored frames and answers stay exactly as they are. Until then a
    frame in an older format (its "v") is built again, and so are the answers made from it."""
    now = now or dt.datetime.now(F.NY).strftime("%Y-%m-%d %H:%M")
    field = field or F.the_field()
    prices = prices or F.load_prices(data, since, now[:10], names=set(field) | {"SPY"} | set(F.OUTSIDE))
    snaps = snapshots(old, new)
    did = {"ran": now, "frames_new": 0, "frames_refused": 0, "answers_new": 0}
    for day in [d for d in prices.sessions if d >= since]:
        if now < f"{(dt.date.fromisoformat(day) + dt.timedelta(days=1)).isoformat()} 01:00":
            continue  # the night after the session, when the evening saves are in
        for kind in F.MOMENTS:
            p = os.path.join(tm, "frames", day, kind + ".json")
            if os.path.exists(p) and not rebuild and (frozen or _stored(p, "v") == F.V):
                continue
            same, frame, _ = F.unchanged_by_future(day, kind, prices, snaps, field, core=core)
            if not same:
                did["frames_refused"] += 1
                print(f"{day} {kind}: LEAK: the future changes this frame; not written")
                continue
            F.write_frame(frame, os.path.join(tm, "frames"))
            did["frames_new"] += 1
    ripe = {str(h): 0 for h in O.HORIZONS}
    files = frame_files(tm)
    did["frames_repaired"] = []
    for day, kind, p in files:
        frame = _read(p)
        wrong = F.leak_check(frame) + F.arrived_late(frame, prices)
        if wrong:
            # A stored frame that fails a guard is set aside and built again, frozen or not: no round keeps a frame it
            # knows to be wrong. The old file stays under frames_retired/ with the reason.
            aside = os.path.join(tm, "frames_retired", day, f"{kind}.{str(frame.get('hash'))[:12]}.json")
            _write(aside, {"why": wrong[:6], "set_aside": now, "frame": frame})
            os.remove(p)
            same, frame, _ = F.unchanged_by_future(day, kind, prices, snaps, field, core=core)
            if not same or F.leak_check(frame) or F.arrived_late(frame, prices):
                raise SystemExit(f"{day} {kind}: a stored frame fails its guards and cannot be built clean; stopping")
            F.write_frame(frame, os.path.join(tm, "frames"))
            did["frames_repaired"].append(f"{day}/{kind}")
        o = O.of_frame(prices, frame)
        _write(os.path.join(tm, "outcomes", day, kind + ".json"), o)
        for h in ripe:
            ripe[h] += 1 if o["h"][h] else 0
        for name, fn in ROSTER.items():
            a = os.path.join(tm, "answers", name, day, kind + ".json")
            if not os.path.exists(a) or rebuild or ((not frozen or f"{day}/{kind}" in did["frames_repaired"]) and _stored(a, "frame") != frame["hash"]):
                _write(a, B.answer(name, frame, fn=fn))
                did["answers_new"] += 1
    did.update(frames=len(files), days=len({d for d, _, _ in files}), ripe=ripe, last_session=prices.sessions[-1] if prices.sessions else None,
               key=os.environ.get("TM_KEY_STATUS") or "not checked")
    _write(os.path.join(tm, "status.json"), did)
    return did


def score_round(tm, round_file, exam=False):
    """Score a written-down round. Sealed days are left out unless this is the exam the round file itself declares."""
    rd = _read(round_file)
    if exam and not rd.get("exam"):
        raise SystemExit("this round file does not declare an exam; sealed days stay sealed")
    horizons = [int(h) for h in rd["horizons"]]
    lo, hi = (rd.get("window") or {}).get("from") or SINCE, (rd.get("window") or {}).get("to") or "9999"
    used, kept_back = [], set()
    for day, kind, p in frame_files(tm):
        if not lo <= day <= hi:
            continue
        if S.sealed(day, rd["sealed"]) != bool(exam):
            kept_back.add(day)
            continue
        frame = _read(p)
        if F.leak_check(frame):
            raise SystemExit(f"{day} {kind}: a stored frame fails its leak check; nothing scored")
        o = _read(os.path.join(tm, "outcomes", day, kind + ".json"))
        if o["frame"] != frame["hash"]:
            raise SystemExit(f"{day} {kind}: the outcome file belongs to another build of this frame; nothing scored")
        used.append((day, kind, frame, o))
    ids = [c["id"] for c in rd["contestants"]]
    bar_t = S.bar(rd.get("trials") or len(ids) * len(horizons))
    res = {}
    for cid in ids:
        res[cid], bad = {}, {"missing": 0, "broken": 0, "not_asked": 0}
        for h in horizons:
            rows, waiting = [], 0
            for day, kind, frame, o in used:
                if not o["h"].get(str(h)):
                    continue
                a = os.path.join(tm, "answers", cid, day, kind + ".json")
                if not os.path.exists(a):
                    waiting += 1  # not asked yet. Whoever asks writes a file for every frame, a failed call included
                    continue
                try:
                    ans = _read(a)
                except ValueError:
                    ans = None
                if isinstance(ans, dict) and ans.get("frame") != frame["hash"]:
                    ans = None  # an answer to another build of the frame is no answer
                p, prob = S.read_answer(ans, frame["field"], horizons)
                bad["missing"] += prob["missing"]
                bad["broken"] += 1 if prob["broken"] else 0
                rows.append((day, p[h], o["h"][str(h)]))
            s = S.summarize(rows, h, twins=int(rd.get("twins", 200)), seed=int(rd.get("seed", 0))) if rows else {"frames": 0, "days": 0}
            s["verdict"] = "too early to tell" if waiting or not rows else S.verdict(
                s, h, bar_t, int((rd.get("min_days") or {}).get(str(h), 20)), float(rd.get("twin_max", 0.05)))
            bad["not_asked"] += waiting
            res[cid][str(h)] = s
        res[cid]["answers"] = bad
    out = {"round": rd["id"], "exam": bool(exam), "bar": bar_t, "frames": len(used), "days": len({d for d, _, _, _ in used}),
           "days_kept_back": len(kept_back), "sealed_rule": S.rule_hash(rd["sealed"]), "results": res}
    _write(os.path.join(tm, "scores", rd["id"] + (".exam" if exam else "") + ".json"), out)
    return out


def actions(private, tm, public="."):
    """What the private repo's workflow runs, nightly and on request. The workflow passes the same arguments forever;
    what happens here is decided by this repo's code and by the round files committed in it."""
    field, data = F.the_field(public), os.path.join(private, "data")
    now = dt.datetime.now(F.NY).strftime("%Y-%m-%d %H:%M")
    prices = F.load_prices(data, SINCE, now[:10], names=set(field) | {"SPY"} | set(F.OUTSIDE))
    rounds = sorted(glob.glob(os.path.join(public, "research", "timemachine", "rounds", "round-*.json")))
    frozen = bool(rounds)  # once a round is written down, the frames it will be scored on never change
    # The old history is fetched only while a session up to Dec 7 still lacks a frame (the first run, or a new format).
    old = None
    path = lambda d, k: os.path.join(tm, "frames", d, k + ".json")
    if any(not os.path.exists(path(d, k)) or (not frozen and _stored(path(d, k), "v") != F.V)
           for d in prices.sessions if SINCE <= d <= OLD_LAST for k in F.MOMENTS):
        ref = "origin/" + BACKUP
        if subprocess.run(["git", "-C", private, "rev-parse", "--verify", "--quiet", ref + "^{commit}"], capture_output=True).returncode:
            got = subprocess.run(["git", "-C", private, "fetch", "--quiet", "--filter=blob:none", "origin", f"+refs/heads/{BACKUP}:refs/remotes/{ref}"],
                                 capture_output=True, text=True, timeout=1200)
            if got.returncode:
                raise SystemExit("cannot fetch the backup of the old public history: frames before Dec 8 would lose what the desk knew")
        old = (private, ref)
    did = nightly(data, old, (public, "HEAD"), tm, now=now, field=field, prices=prices, core=F.the_core(public), frozen=frozen)
    did["scored"] = []
    for rf in rounds:
        if not _read(rf).get("closed"):
            did["scored"].append(score_round(tm, rf)["round"])
    # A request is a small JSON file pushed to tm under requests/: the push starts the workflow. {"job": "build"} asks
    # for exactly what every run does, so it is done once the run got here; anything else waits for code that knows it.
    req = os.path.join(tm, "requests")
    did["requests_done"], did["requests_waiting"] = [], []
    for name in sorted(x for x in os.listdir(req) if x.endswith(".json")) if os.path.isdir(req) else []:
        try:
            job = (_read(os.path.join(req, name)) or {}).get("job")
        except (ValueError, AttributeError):
            job = "unreadable"
        if job == "build":
            os.makedirs(os.path.join(req, "done"), exist_ok=True)
            os.replace(os.path.join(req, name), os.path.join(req, "done", name))
            did["requests_done"].append(name)
        else:
            did["requests_waiting"].append(name)
    _write(os.path.join(tm, "status.json"), did)
    return did


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(prog="timemachine.run")
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("nightly")
    n.add_argument("--data", required=True)
    n.add_argument("--old", help="repo_folder:ref of the backup of the old public history")
    n.add_argument("--new", help="repo_folder:ref of the live history of state.json")
    n.add_argument("--tm", required=True)
    n.add_argument("--since", default=SINCE)
    n.add_argument("--round", help="a written-down round file: score it after the build")
    n.add_argument("--rebuild", action="store_true")
    w = sub.add_parser("actions")
    w.add_argument("--private", required=True)
    w.add_argument("--tm", required=True)
    s = sub.add_parser("score")
    s.add_argument("--tm", required=True)
    s.add_argument("--round", required=True)
    s.add_argument("--exam", action="store_true")
    a = ap.parse_args(argv)
    pair = lambda x: tuple(x.rsplit(":", 1)) if x else None
    if a.cmd == "actions":
        did = actions(a.private, a.tm)
        print("time machine:", json.dumps(did, sort_keys=True))
        return 1 if did["frames_refused"] else 0
    if a.cmd == "nightly":
        did = nightly(a.data, pair(a.old), pair(a.new), a.tm, a.since, rebuild=a.rebuild)
        print("nightly:", json.dumps(did, sort_keys=True))
        if a.round and os.path.exists(a.round):
            out = score_round(a.tm, a.round)
            print(f"scored {out['round']}: {out['frames']} frames on {out['days']} days, {out['days_kept_back']} days kept back")
        elif a.round:
            print("no round file yet: nothing scored")
        return 1 if did["frames_refused"] else 0
    out = score_round(a.tm, a.round, a.exam)
    print(f"scored {out['round']}: {out['frames']} frames on {out['days']} days, {out['days_kept_back']} days kept back")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
