"""The memory meter (Galápagos phase 1): how much of the VM's 1 GB is free, all day and through the evening data jobs,
and what the islands' own evening run takes. Phase 2 (the code islands trading the lab's paper account) starts by itself
only when the meter shows room (Faudel, Dec 2 2026: "phase 2 starts itself when the memory meter shows room").

Every 10 minutes: the machine's available memory (/proc/meminfo MemAvailable), swap in use, and the bot's own size
(VmRSS). The islands' runner (islandrun.py) records its own peak (ru_maxrss) after each evening. Kept in
memory/galapagos/mem.json for 7 days (hourly lows and highs). Room means: at least 3 days measured, the islands' runner
measured in shadow (so its memory is already inside the lows), and the lowest free memory over those days still at
least min_free_mb plus what going live adds (the lab broker's library and its orders, live_extra_mb).
"""
import datetime as dt
import os
import resource

KEEP_DAYS = 7


def _meminfo():
    out = {}
    try:
        with open("/proc/meminfo") as fh:
            for line in fh:
                k, v = line.split(":", 1)
                out[k.strip()] = int(v.split()[0]) / 1024.0  # MB
    except Exception:
        pass
    return out


def _rss_mb():
    try:
        with open("/proc/self/status") as fh:
            for line in fh:
                if line.startswith("VmRSS:"):
                    return int(line.split()[1]) / 1024.0
    except Exception:
        pass
    return None


def peak_self_mb():
    """This process's peak memory (for the islands' runner to record about itself)."""
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 1)


def sample(now, every_min=10):
    """Take a sample if 10 minutes passed; hourly buckets keep the low and high. Returns the sample or None."""
    import islands
    d = islands.load("mem.json", {"hours": {}, "first": None})
    last = d.get("last")
    stamp = now.strftime("%Y-%m-%d %H:%M")
    if last and (now.replace(tzinfo=None) - dt.datetime.strptime(last, "%Y-%m-%d %H:%M")).total_seconds() < every_min * 60 - 5:
        return None
    m = _meminfo()
    if not m.get("MemAvailable"):
        return None
    s = {"avail": round(m["MemAvailable"], 1), "total": round(m.get("MemTotal", 0), 1),
         "swap": round(max(0.0, m.get("SwapTotal", 0) - m.get("SwapFree", 0)), 1), "rss": round(_rss_mb() or 0, 1)}
    h = d.setdefault("hours", {}).setdefault(now.strftime("%Y-%m-%d %H"), {"lo": s["avail"], "hi": s["avail"], "swap": s["swap"],
                                                                         "rss": s["rss"], "n": 0})
    h["lo"], h["hi"] = min(h["lo"], s["avail"]), max(h["hi"], s["avail"])
    h["swap"], h["rss"], h["n"] = max(h["swap"], s["swap"]), max(h["rss"], s["rss"]), h["n"] + 1
    cut = (now - dt.timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d %H")
    d["hours"] = {k: v for k, v in d["hours"].items() if k >= cut}
    d["first"] = d.get("first") or stamp
    d["last"], d["now"] = stamp, s
    islands.save("mem.json", d)
    return s


def room(st, cfg, now=None):
    """(ok, why) for phase 2's gate."""
    import islands
    g = (islands.cfg_lab(cfg).get("gates") or {}).get("phase2") or {}
    need_days = float(g.get("min_days_measured", 3))
    need_free = float(g.get("min_free_mb", 150)) + float(g.get("live_extra_mb", 60))
    d = islands.load("mem.json", {"hours": {}})
    hours = d.get("hours") or {}
    if not hours or not d.get("first"):
        return False, "the memory meter has no readings yet"
    first = dt.datetime.strptime(d["first"], "%Y-%m-%d %H:%M")
    last = dt.datetime.strptime(d.get("last") or d["first"], "%Y-%m-%d %H:%M")
    days = (last - first).total_seconds() / 86400
    if days < need_days:
        return False, f"the memory meter has {days:.1f} of {need_days:.0f} days measured"
    cut = (last - dt.timedelta(days=need_days)).strftime("%Y-%m-%d %H")
    lows = [v["lo"] for k, v in hours.items() if k >= cut]
    low = min(lows) if lows else 0
    runs = [r for r in islands.runner_history() if r.get("peak_mb")]
    if not runs:
        return False, "the islands' evening run hasn't been measured yet"
    peak = max(r["peak_mb"] for r in runs[-5:])
    if low < need_free:
        return False, (f"the lowest free memory over {need_days:.0f} days is {low:.0f} MB, under the {need_free:.0f} MB phase 2 "
                       f"needs (the islands' run peaks at {peak:.0f} MB); a bigger computer is Faudel's call")
    return True, (f"memory meter: lowest free {low:.0f} MB over {need_days:.0f} days, with the islands' run (peak {peak:.0f} MB) "
                  f"already inside it; phase 2 needs {need_free:.0f} MB")


def view(st, cfg):
    import islands
    d = islands.load("mem.json", {"hours": {}})
    hours = d.get("hours") or {}
    lows = sorted(((k, v["lo"]) for k, v in hours.items()), key=lambda x: x[1])
    runs = [r for r in islands.runner_history() if r.get("peak_mb")]
    ok, why = room(st, cfg)
    return {"now": d.get("now"), "since": d.get("first"), "low_mb": lows[0][1] if lows else None,
            "low_at": lows[0][0] if lows else None, "runner_peak_mb": max((r["peak_mb"] for r in runs[-5:]), default=None),
            "room": ok, "why": why}
