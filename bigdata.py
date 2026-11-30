"""Big files that stay on the VM's own disk and never go into the GitHub saves.

Faudel, Nov 29 2026: "keep the big files on the VM's disk and compress them, so the free limit stops being the reason we
skip full option chains". Every save to GitHub is data OUT of the VM (Google's free tier: 1 GB a month), and git keeps
every version forever, so the big, ever-growing history lives here instead, gzip-compressed:
  bigdata/candles1/YYYY/YYYY-MM-DD.csv.gz   1-minute prices, 4:00-20:00 ET, every practice-field stock (back to 2016)
  bigdata/options_full/YYYY-MM-DD.csv.gz    every expiry and every strike for all 53 stocks, every trading day
Small summaries of them ARE saved to GitHub (data/options_summary/), so the page and the research chats can see them.
Code that needs the full files runs on the VM. Writers stop when the disk gets close to full (room())."""
import os
import shutil
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
BIG = os.environ.get("DESK_BIG") or os.path.join(ROOT, "bigdata")
MIN_FREE_GB = float(os.environ.get("DESK_BIG_MIN_FREE_GB", "3"))


def path(*parts):
    p = os.path.join(BIG, *parts)
    os.makedirs(p if not os.path.splitext(p)[1] else os.path.dirname(p), exist_ok=True)
    return p


def free_gb():
    return shutil.disk_usage(BIG if os.path.exists(BIG) else ROOT).free / 1e9


def room(need_gb=0.0):
    """True while the disk keeps MIN_FREE_GB free after writing need_gb more."""
    try:
        return free_gb() - need_gb > MIN_FREE_GB
    except Exception:
        return False


def usage():
    """Disk totals and how big each folder here is (walks the folders: call it a few times a day, not every minute)."""
    du = shutil.disk_usage(ROOT)
    out = {"disk_total_gb": round(du.total / 1e9, 1), "disk_free_gb": round(du.free / 1e9, 1), "at": time.strftime("%Y-%m-%d %H:%M")}
    if os.path.isdir(BIG):
        for d in sorted(os.listdir(BIG)):
            full = os.path.join(BIG, d)
            if os.path.isdir(full):
                n = files = 0
                for r, _, fs in os.walk(full):
                    for f in fs:
                        try:
                            n += os.path.getsize(os.path.join(r, f)); files += 1
                        except OSError:
                            pass
                out[d] = {"mb": round(n / 1e6, 1), "files": files}
    return out


def migrate(old, new):
    """Move a folder that used to live in data/ (and so went to GitHub) here. Files already here win only if newer.
    The next save records the old copies as deleted from the repo; their history stays in git."""
    old = old if os.path.isabs(old) else os.path.join(ROOT, old)
    if not os.path.isdir(old) or os.path.abspath(old) == os.path.abspath(new):
        return 0
    moved = 0
    for r, _, fs in os.walk(old):
        for f in fs:
            src = os.path.join(r, f)
            if f == "_lock":
                os.remove(src); continue
            dst = os.path.join(new, os.path.relpath(src, old))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
                os.remove(src)
            else:
                shutil.move(src, dst); moved += 1
    shutil.rmtree(old, ignore_errors=True)
    return moved
