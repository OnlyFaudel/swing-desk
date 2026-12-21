"""A rewritten agent on the bench is judged on the same prompts as the live one (imp-20261219-2, Dec 20 2026): every shadow
run is recorded with the live agent's call on that prompt, a side with no call scores 0.25 (the same as a call at 50%),
and the rewrite takes over only on 15+ matched runs over 5+ days with a day-clustered paired t of -2 or better."""
import os, sys, json, datetime as dt, types
sys.path.insert(0, os.getcwd())
os.environ["DESK_MOCK"] = "1"
import agents, bench

ok = True


def check(cond, what):
    global ok
    print(("PASS " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


# 1. the shadow run is recorded even when the rewrite gives no call, with the live agent's call on the same prompt
agents.MOCK = False
day = str(dt.date.today())
replies = iter(['{"say": "nothing clean today"}', '{"call": {"ticker": "CCJ", "direction": "down", "p": 0.6, "days": 3}}'])
fake = types.SimpleNamespace(
    cfg={"bench": {"shadow_calls_per_day": 4}},
    state={"calls": [{"role": "level", "ticker": "UEC", "direction": "up", "date": day, "result": None}],
           "last_prices": {"CCJ": 60.0, "UEC": 5.0, "SPY": 600.0}},
    _check_budget=lambda role: None,
    _create=lambda **kw: types.SimpleNamespace(content=[types.SimpleNamespace(type="text", text=next(replies))], usage=None),
    _charge=lambda *a: 0)
bench.shadow_candidates = lambda role: [{"spec": {"version": "level-v2", "text": "x", "role": "level"}}]
import teambook
teambook.basket_prices = lambda lp: {}
kw = {"system": "s", "model": "m", "messages": []}
agents.Desk._shadow(fake, "level", kw, {"call": {"ticker": "UEC", "direction": "up"}})
agents.Desk._shadow(fake, "level", kw, {"say": "no call"})
runs = fake.state.get("bench_runs") or []
check(len(runs) == 2, "both shadow runs are recorded, the one without a call too")
check(runs and runs[0]["live"] == "UEC" and runs[0]["cand"] is None, "run 1: the live call, the rewrite abstained")
check(len(runs) > 1 and runs[1]["live"] is None and runs[1]["cand"] == "CCJ", "run 2: the rewrite's call, the live agent abstained")
agents.MOCK = True

# 2. matched runs: abstention = 0.25, neither-called skipped, ungraded waits
calls = [{"role": "level", "ticker": "UEC", "date": "2026-12-01", "result": "wrong", "brier": 0.49},
         {"role": "level@v2", "ticker": "CCJ", "date": "2026-12-02", "result": "right", "brier": 0.09},
         {"role": "level", "ticker": "NXE", "date": "2026-12-03", "result": None, "brier": None}]
runs = [{"role": "level", "ver": "v2", "day": "2026-12-01", "live": "UEC", "cand": None},
        {"role": "level", "ver": "v2", "day": "2026-12-02", "live": None, "cand": "CCJ"},
        {"role": "level", "ver": "v2", "day": "2026-12-02", "live": None, "cand": None},
        {"role": "level", "ver": "v2", "day": "2026-12-03", "live": "NXE", "cand": None}]
m = bench.matched({"calls": calls, "bench_runs": runs}, "level", "v2")
check(len(m) == 2, "a run where neither called is skipped and an ungraded call waits")
check(m[0] == {"day": "2026-12-01", "live": 0.49, "cand": 0.25} and m[1]["live"] == 0.25 and m[1]["cand"] == 0.09,
      "a side with no call scores 0.25")

# 3. the decision: a rewrite clearly better on 15 matched runs over 5 days takes over; one barely better does not
def make(diffs):
    cs, rs = [], []
    for i, (lb, cb) in enumerate(diffs):
        d = f"2026-12-{1 + i // 3:02d}"
        cs.append({"role": "level", "ticker": f"L{i}", "date": d, "result": "x", "brier": lb})
        cs.append({"role": "level@v2", "ticker": f"C{i}", "date": d, "result": "x", "brier": cb})
        rs.append({"role": "level", "ver": "v2", "day": d, "live": f"L{i}", "cand": f"C{i}"})
    return {"calls": cs, "bench_runs": rs}

bench._save = lambda d_: None
bench._attempt = lambda d, it, passed, why, today: it.setdefault("attempts", []).append(passed)
for name, rows, want in (("clearly better", [(0.30 + 0.01 * (i % 3), 0.20) for i in range(15)], "live"),
                         ("barely better, noisy", [(0.25 + (0.2 if i % 2 else -0.2), 0.245) for i in range(15)], "shadow"),
                         ("too few days", [(0.30, 0.20)] * 12, "shadow")):
    d = {"items": {"x": {"kind": "agent_version", "status": "shadow", "name": "v2", "spec": {"role": "level", "version": "v2"},
                         "benched": "2026-11-30", "history": []}}}
    bench._load = lambda d=d: d
    bench.agent_versions(make(rows), dt.date(2026, 12, 20))
    check(d["items"]["x"]["status"] == want, f"{name}: {want} (matched {d['items']['x']['score']['matched']})")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
