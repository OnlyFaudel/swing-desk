"""Raw prices stay off the public repo and page (Faudel, Dec 3 2026: "percentages instead of raw prices on the public
page and in the public state file. Also add a price check to the push guard, like the key check, so raw prices can't
reach the public repo again."). Alpaca's terms don't allow sharing their data (Dec 2).

- split(st): the public state (no last_prices or spark) and the private part, kept in data/intraday (the private repo).
- view(st): what the page shows instead: each stock's change today and its last 30 days as % from the first day, how far
  a stock with an order or a setup is from its buy price (%), our held positions' marks (account data, like the trades),
  and the benchmark's value.
- find(path, blob): why a file would put raw prices in public ([] if it wouldn't).
- outgoing(root): every file the next push would send, checked with find().
- keep_local(root, hits, message): take those files out of the push; they stay on the machine.
"""
import datetime as dt
import gzip
import json
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
PRIVATE_FILE = os.path.join(ROOT, "data", "intraday", "state_private.json")
PRIVATE_KEYS = ("last_prices", "spark")
PRIVATE_DIRS = ("data/daily/", "data/candles5/", "data/candles15/", "data/intraday/", "data/labs/", "data/orbsip/",
                "data/options/", "data/options_summary/", "data/vault/", "bigdata/")
KEY_RX = re.compile(rb'"(last_prices|spark)"\s*:\s*[\{\[]\s*"')  # the keys with something in them
BAR_RX = {k: re.compile(rb'"' + k + rb'"\s*:\s*-?\d') for k in (b"open", b"high", b"low", b"close")}
CSV_HEAD = re.compile(r"\b(open|o)\b.{0,40}\b(high|h)\b.{0,40}\b(low|l)\b.{0,40}\b(close|c)\b", re.I)


def split(st):
    """(public, private) for save_state."""
    pub = {k: v for k, v in st.items() if k not in PRIVATE_KEYS}
    priv = {k: st[k] for k in PRIVATE_KEYS if k in st}
    return pub, priv


def save_private(priv, path=None):
    path = path or PRIVATE_FILE
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w") as fh:
        json.dump(priv, fh)
    os.replace(path + ".tmp", path)


def load_private(st, path=None):
    """Put the private part back into a loaded state (a state saved before Dec 3 still has it inline: kept as is)."""
    try:
        priv = json.load(open(path or PRIVATE_FILE))
    except Exception:
        return st
    for k in PRIVATE_KEYS:
        if k in priv and k not in st:
            st[k] = priv[k]
    return st


def _held(st):
    lots = (st.get("book") or {}).get("lots") or {}
    out = set()
    for t, L in lots.items():
        for x in (L.values() if isinstance(L, dict) else []):
            if isinstance(x, dict) and (x.get("qty") or 0) > 1e-6:
                out.add(t)
    return out


def view(st, today=None):
    """{"px_view": {t: {"day_pct", "spark_pct", "vs_entry_pct"}}, "marks": {held t: price}, "benchmark_now": $}."""
    today = str(today or dt.date.today())
    lp, sp = st.get("last_prices") or {}, st.get("spark") or {}
    out = {}
    for t in sorted(set(lp) | set(sp)):
        s = [x for x in (sp.get(t) or []) if isinstance(x, (list, tuple)) and len(x) == 2 and x[1]]
        now, v = lp.get(t), {}
        if s:
            base = float(s[0][1])
            v["spark_pct"] = [[d, round((float(c) / base - 1) * 100, 2)] for d, c in s]
            if now and s[-1][0] != today:
                v["spark_pct"].append([today, round((float(now) / base - 1) * 100, 2)])
            prev = s[-2][1] if s[-1][0] == today and len(s) > 1 else s[-1][1] if s[-1][0] != today else None
            if now and prev:
                v["day_pct"] = round((float(now) / float(prev) - 1) * 100, 2)
        a = (st.get("armed") or {}).get(t) or (st.get("candidates") or {}).get(t)
        if now and isinstance(a, dict) and a.get("entry"):
            v["vs_entry_pct"] = round((float(now) / float(a["entry"]) - 1) * 100, 2)
        if v:
            out[t] = v
    marks = {t: lp[t] for t in _held(st) if lp.get(t)}
    bm = (st.get("benchmark") or {}).get("shares")
    bnow = round(sum(float(n or 0) * float(lp.get(t) or 0) for t, n in bm.items()), 2) if isinstance(bm, dict) else None
    return {"px_view": out, "marks": marks, "benchmark_now": bnow}


def find(path, blob):
    """Why this file would put raw prices in public: [] if it wouldn't."""
    path = path.replace("\\", "/")
    why = []
    if path.endswith(".py") or path.startswith("tests/"):  # code and its test fixtures (made-up numbers)
        return why
    if any(path.startswith(d) for d in PRIVATE_DIRS):
        why.append("a private price folder")
    if path.endswith(".gz"):
        try:
            blob = gzip.decompress(blob)[:50 * 1048576]
        except Exception:
            return why
    if KEY_RX.search(blob):
        why.append("raw last prices or price history (last_prices/spark)")
    if all(len(r.findall(blob[:20 * 1048576])) >= 10 for r in BAR_RX.values()):
        why.append("price bars (open, high, low, close)")
    if path.endswith((".csv", ".csv.gz")):
        head = blob[:400].decode("utf-8", "replace").splitlines()[:1]
        if head and CSV_HEAD.search(head[0]):
            why.append("a price table (open, high, low, close columns)")
    return why


def _git(root, *a, binary=False):
    r = subprocess.run(["git", "-C", root, *a], capture_output=True, text=not binary)
    return r.stdout


def outgoing(root=ROOT, upstream="origin/main"):
    """[{"commit", "path", "why"}] for every file in every commit the next push would send."""
    hits = []
    for c in _git(root, "rev-list", f"{upstream}..HEAD").split():
        for path in _git(root, "diff-tree", "--no-commit-id", "--name-only", "-r", "-m", "--root", c).splitlines():
            path = path.strip()
            if not path:
                continue
            blob = _git(root, "cat-file", "-p", f"{c}:{path}", binary=True)
            if not blob or len(blob) > 200 * 1048576:
                continue
            why = find(path, blob)
            if why:
                hits.append({"commit": c[:10], "path": path, "why": why})
    return hits


def keep_local(root, hits, message, upstream="origin/main", saved=None):
    """Fold the unpushed commits into one without the files that carry prices: they stay on disk, out of every push
    (.git/info/exclude). Returns the paths kept local."""
    import secrets_guard
    _git(root, "reset", "-q", "--soft", upstream)
    kept = sorted({h["path"] for h in hits})
    for p in kept:
        _git(root, "rm", "-q", "--cached", "--ignore-unmatch", "--", p)
    try:
        with open(os.path.join(root, ".git", "info", "exclude"), "a") as fh:
            fh.write("".join("\n/" + p for p in kept) + "\n")
    except Exception:
        pass
    for p in saved or secrets_guard.SAVED:
        if os.path.exists(os.path.join(root, p)):
            _git(root, "add", "-A", "--", p)
    _git(root, "commit", "-qm", message)
    return kept
