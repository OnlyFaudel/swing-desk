"""The memory meter (Galápagos phase 1): how much of the VM's 1 GB is free, all day and through the evening data jobs,
and what the islands' own evening run takes. Phase 2 (the code islands trading the lab's paper account) starts by itself
only when the meter shows room (Faudel, Dec 2 2026: "phase 2 starts itself when the memory meter shows room").

Every 10 minutes: the machine's available memory (/proc/meminfo MemAvailable), swap in use, and the bot's own size
(VmRSS). The islands' runner (islandrun.py) records its own peak (VmHWM) after each evening. Kept in
memory/galapagos/mem.json for 7 days (hourly lows and highs). Room means: at least 3 days measured, the islands' runner
measured in shadow, and the lowest free memory still at least min_free_mb plus what going live adds (the lab broker's
library and its orders, live_extra_mb). The 10-minute samples almost never land inside the runner's few seconds, so the
runner records the machine's free memory itself at its heaviest points (avail_min_mb). A run without that reading counts
only while no recent run has one (then its whole peak goes on top of the lowest sample); once a later run has measured the
machine itself, the older run is left out. (Dec 2: the first VM run's peak read 247 MB, which was the bot's own size
carried into the new process by ru_maxrss; the runner itself peaks near 107 MB on the VM, now read from its own VmHWM.
Until Dec 6 that one old run kept the whole test on the fallback: "211 MB less 247 MB leaves -36 MB".)

Each hour's lowest sample also keeps the five biggest programs at that moment (name and MB only), so the question "what
used the memory at the low" has an answer.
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


def avail_mb():
    """The machine's available memory right now (MB), or None."""
    v = _meminfo().get("MemAvailable")
    return round(v, 1) if v else None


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
    """This process's peak memory (for the islands' runner to record about itself): VmHWM, the high-water mark of its own
    memory since it started. Not ru_maxrss: in a process the bot starts, Linux carries the bot's own size over into it
    (the first VM run reported 247 MB, the bot's size; the runner itself peaks near 133 MB)."""
    try:
        with open("/proc/self/status") as fh:
            for line in fh:
                if line.startswith("VmHWM:"):
                    return round(int(line.split()[1]) / 1024.0, 1)
    except Exception:
        pass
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
         "swap": round(max(0.0, m.get("SwapTotal", 0) - m.get("SwapFree", 0)), 1), "rss": round(_rss_mb() or 0, 1),
         "swap_total": round(m.get("SwapTotal", 0), 1)}
    h = d.setdefault("hours", {}).setdefault(now.strftime("%Y-%m-%d %H"), {"lo": s["avail"], "hi": s["avail"], "swap": s["swap"],
                                                                         "rss": s["rss"], "n": 0})
    if h["n"] == 0 or s["avail"] < h["lo"]:  # the hour's lowest moment so far: who was using the memory
        h["top"] = top_procs()
    h["lo"], h["hi"] = min(h["lo"], s["avail"]), max(h["hi"], s["avail"])
    h["swap"], h["rss"], h["n"] = max(h["swap"], s["swap"]), max(h["rss"], s["rss"]), h["n"] + 1
    cut = (now - dt.timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d %H")
    d["hours"] = {k: v for k, v in d["hours"].items() if k >= cut}
    d["first"] = d.get("first") or stamp
    d["last"], d["now"] = stamp, s
    islands.save("mem.json", d)
    return s


def top_procs(n=5):
    """The n biggest programs right now: [[name, MB], ...]. The program's own name only; for a Python job its script and
    first word ("candles.py daily"), never a whole command line."""
    out = []
    try:
        pids = [p for p in os.listdir("/proc") if p.isdigit()]
    except Exception:
        return out
    for p in pids:
        try:
            name, rss = None, None
            with open(f"/proc/{p}/status") as fh:
                for line in fh:
                    if line.startswith("Name:"):
                        name = line.split(None, 1)[1].strip()
                    elif line.startswith("VmRSS:"):
                        rss = int(line.split()[1]) / 1024.0
                        break
            if not name or not rss or rss < 5:
                continue
            if name.startswith("python"):
                with open(f"/proc/{p}/cmdline", "rb") as fh:
                    cmd = [c.decode("utf-8", "replace") for c in fh.read().split(b"\0") if c]
                i = next((k for k, c in enumerate(cmd) if c.endswith(".py")), None)
                if i is not None:
                    name = os.path.basename(cmd[i])
                    nxt = cmd[i + 1] if i + 1 < len(cmd) else ""
                    if nxt.isalnum() and len(nxt) <= 12:
                        name += " " + nxt
            out.append([name[:40], round(rss, 1)])
        except Exception:
            continue
    out.sort(key=lambda x: -x[1])
    return out[:n]


def measure(st, cfg):
    """Phase 2's memory test with its numbers (MB): {"ok", "why", "need", "left", "low", "low_at", "during", "peak"}.
    left is what the test compares with need: the lower of the machine's lowest free memory over the measured days and
    its free memory at the islands' run's heaviest moment."""
    import islands
    g = (islands.cfg_lab(cfg).get("gates") or {}).get("phase2") or {}
    need_days = float(g.get("min_days_measured", 3))
    need_free = float(g.get("min_free_mb", 150)) + float(g.get("live_extra_mb", 60))
    out = {"ok": False, "why": "", "need": need_free, "left": None, "low": None, "low_at": None, "during": None, "peak": None}
    d = islands.load("mem.json", {"hours": {}})
    hours = d.get("hours") or {}
    if not hours or not d.get("first"):
        return {**out, "why": "the memory meter has no readings yet"}
    first = dt.datetime.strptime(d["first"], "%Y-%m-%d %H:%M")
    last = dt.datetime.strptime(d.get("last") or d["first"], "%Y-%m-%d %H:%M")
    days = (last - first).total_seconds() / 86400
    cut = (last - dt.timedelta(days=need_days)).strftime("%Y-%m-%d %H")
    lows = sorted((v["lo"], k) for k, v in hours.items() if k >= cut)
    low, low_at = lows[0] if lows else (0, None)
    out.update(low=low, low_at=low_at)
    runs = [r for r in islands.runner_history() if r.get("peak_mb")]
    recent = runs[-5:]
    seen = [r for r in recent if r.get("avail_min_mb")]
    how = ""
    if seen:  # the runner measured the machine at its heaviest points: the true low includes it (older runs without that
        peak, during = max(r["peak_mb"] for r in seen), min(r["avail_min_mb"] for r in seen)  # reading are left out)
        left = min(low, during)
        out.update(peak=peak, during=during, left=left)
        how = (f"the lowest free memory is {low:.0f} MB over {need_days:.0f} days and {during:.0f} MB while the islands' "
               f"run was at its heaviest (peak {peak:.0f} MB)")
    elif recent:  # no run has measured the machine yet: count the runner's whole peak on top of the lowest sample
        peak = max(r["peak_mb"] for r in recent)
        left = low - peak
        out.update(peak=peak, left=left)
        how = (f"the lowest free memory over {need_days:.0f} days is {low:.0f} MB and the islands' run adds up to "
               f"{peak:.0f} MB, leaving {left:.0f} MB")
    if days < need_days:
        return {**out, "why": f"the memory meter has {days:.1f} of {need_days:.0f} days measured"}
    if not runs:
        return {**out, "why": "the islands' evening run hasn't been measured yet"}
    if out["left"] < need_free:
        return {**out, "why": f"{how}, under the {need_free:.0f} MB phase 2 needs; a bigger computer is Faudel's call"}
    return {**out, "ok": True, "why": f"memory meter: {how}; phase 2 needs {need_free:.0f} MB"}


def room(st, cfg, now=None):
    """(ok, why) for phase 2's gate."""
    m = measure(st, cfg)
    return m["ok"], m["why"]


def view(st, cfg):
    import islands
    d = islands.load("mem.json", {"hours": {}})
    hours = d.get("hours") or {}
    lows = sorted(((k, v["lo"]) for k, v in hours.items()), key=lambda x: x[1])
    m = measure(st, cfg)
    return {"now": d.get("now"), "since": d.get("first"), "low_mb": lows[0][1] if lows else None,
            "low_at": lows[0][0] if lows else None, "runner_peak_mb": m["peak"], "runner_low_mb": m["during"],
            "room": m["ok"], "why": m["why"], "spare_mb": m["left"], "need_mb": m["need"], "gate_low_mb": m["low"],
            "gate_low_at": m["low_at"]}
