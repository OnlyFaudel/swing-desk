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
import json
import os
import sys

from . import baselines as B
from . import frames as F
from . import outcomes as O
from . import score as S

SINCE = "2026-11-20"  # layer a: the first day the desk saved what it knew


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


def nightly(data, old, new, tm, since=SINCE, now=None, rebuild=False, field=None):
    now = now or dt.datetime.now(F.NY).strftime("%Y-%m-%d %H:%M")
    field = field or F.the_field()
    prices = F.load_prices(data, since, now[:10], names=set(field) | {"SPY"} | set(F.OUTSIDE))
    snaps = snapshots(old, new)
    did = {"ran": now, "frames_new": 0, "frames_refused": 0, "answers_new": 0}
    for day in [d for d in prices.sessions if d >= since]:
        if now < f"{(dt.date.fromisoformat(day) + dt.timedelta(days=1)).isoformat()} 01:00":
            continue  # the night after the session, when the evening saves are in
        for kind in F.MOMENTS:
            p = os.path.join(tm, "frames", day, kind + ".json")
            if os.path.exists(p) and not rebuild:
                continue
            same, frame, _ = F.unchanged_by_future(day, kind, prices, snaps, field)
            if not same:
                did["frames_refused"] += 1
                print(f"{day} {kind}: LEAK: the future changes this frame; not written")
                continue
            F.write_frame(frame, os.path.join(tm, "frames"))
            did["frames_new"] += 1
    ripe = {str(h): 0 for h in O.HORIZONS}
    files = frame_files(tm)
    for day, kind, p in files:
        frame = _read(p)
        if F.leak_check(frame):
            raise SystemExit(f"{day} {kind}: a stored frame fails its leak check; stopping")
        o = O.of_frame(prices, frame)
        _write(os.path.join(tm, "outcomes", day, kind + ".json"), o)
        for h in ripe:
            ripe[h] += 1 if o["h"][h] else 0
        for name in B.BASELINES:
            a = os.path.join(tm, "answers", name, day, kind + ".json")
            if not os.path.exists(a) or rebuild:
                _write(a, B.answer(name, frame))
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
        res[cid], bad = {}, {"missing": 0, "broken": 0}
        for h in horizons:
            rows = []
            for day, kind, frame, o in used:
                if not o["h"].get(str(h)):
                    continue
                a = os.path.join(tm, "answers", cid, day, kind + ".json")
                ans = _read(a) if os.path.exists(a) else None
                if isinstance(ans, dict) and ans.get("frame") != frame["hash"]:
                    ans = None  # an answer to another build of the frame is no answer
                p, prob = S.read_answer(ans, frame["field"], horizons)
                bad["missing"] += prob["missing"]
                bad["broken"] += 1 if prob["broken"] else 0
                rows.append((day, p[h], o["h"][str(h)]))
            s = S.summarize(rows, h, twins=int(rd.get("twins", 200)), seed=int(rd.get("seed", 0))) if rows else {"frames": 0, "days": 0}
            s["verdict"] = S.verdict(s, h, bar_t, int((rd.get("min_days") or {}).get(str(h), 20)), float(rd.get("twin_max", 0.05))) if rows else "too early to tell"
            res[cid][str(h)] = s
        res[cid]["answers"] = bad
    out = {"round": rd["id"], "exam": bool(exam), "bar": bar_t, "frames": len(used), "days": len({d for d, _, _, _ in used}),
           "days_kept_back": len(kept_back), "sealed_rule": S.rule_hash(rd["sealed"]), "results": res}
    _write(os.path.join(tm, "scores", rd["id"] + (".exam" if exam else "") + ".json"), out)
    return out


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
    s = sub.add_parser("score")
    s.add_argument("--tm", required=True)
    s.add_argument("--round", required=True)
    s.add_argument("--exam", action="store_true")
    a = ap.parse_args(argv)
    pair = lambda x: tuple(x.rsplit(":", 1)) if x else None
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
