"""Keeps keys and private settings out of everything the bot saves, shows or pushes. The repo and the page are public, and
on Nov 30 2026 an EIA error message carried the request URL, api_key included, into state.json and the page.
Faudel, Nov 30: "Lock it down against leaks":
  1. Before every save or push, check every outgoing file for the actual value of every key and private setting in
     the VM's env file. If any value shows up anywhere, block the push, fix it, and alert me.   -> outgoing(), fix()
  2. Strip keys and private values out of every error message and log before they're stored.  -> scrub(), install()
  3. Remove anything private that's still in the current files or on the page.                -> sweep()
  (4. EIA key failing or at its limit -> keyed.py / run.py alert.)

Which values: /etc/swingdesk.env is root-only on the VM (chmod 600), so the bot sees its variables through its own
environment. Every variable there that isn't a standard system one or one of the bot's own public switches counts as
private, and so does anything named like a secret. Values shorter than 8 characters, plain numbers, true/false and file
paths are left out: they can't be told apart from ordinary text. Exception (Dec 1): a setting named like a credential
(..._PASSWORD, ..._USERNAME, ..._EMAIL, ..._TOKEN, ..._KEY, ..._SECRET) counts from 5 characters, and a 5-7 character value
is only hidden where it stands as a whole word, so ordinary words that merely contain it are left alone. coverage() lists
which settings are covered (names only).
"""
import gzip
import os
import re
import subprocess
import sys
import time
import urllib.parse

ENV_FILE = "/etc/swingdesk.env"
HIDDEN = "<hidden>"
_NAMES = re.compile(r"(KEY|KEY_ID|CLIENT_ID|SECRET|TOKEN|PASSWORD|PASS|TOPIC|EMAIL|USERNAME|HANDLE)$", re.I)
# standard system/service variables and the bot's own public switches (DESK_*, research script knobs): never secrets
PUBLIC = {"PATH", "HOME", "LANG", "LANGUAGE", "USER", "LOGNAME", "SHELL", "PWD", "OLDPWD", "TERM", "TZ", "SHLVL", "_",
          "HOSTNAME", "MAIL", "PYTHONUNBUFFERED", "PYTHONPATH", "PYTHONHASHSEED", "PYTHONIOENCODING", "PYTHONDONTWRITEBYTECODE",
          "INVOCATION_ID", "JOURNAL_STREAM", "SYSTEMD_EXEC_PID", "MEMORY_PRESSURE_WATCH", "MEMORY_PRESSURE_WRITE",
          "NOTIFY_SOCKET", "MAINPID", "MANAGERPID", "LISTEN_FDS", "LISTEN_PID", "WATCHDOG_USEC", "WATCHDOG_PID",
          "RUNTIME_DIRECTORY", "STATE_DIRECTORY", "CACHE_DIRECTORY", "LOGS_DIRECTORY", "CONFIGURATION_DIRECTORY",
          "CREDENTIALS_DIRECTORY", "VIRTUAL_ENV", "VIRTUAL_ENV_PROMPT", "PS1", "LS_COLORS", "EDITOR", "PAGER", "LESS",
          "LESSOPEN", "LESSCLOSE", "MOTD_SHOWN", "DBUS_SESSION_BUS_ADDRESS", "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY",
          "https_proxy", "http_proxy", "no_proxy", "SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE",
          "GITHUB_ACTIONS", "CI", "AUTO_GIT", "ALPACA_PAPER", "COLUMNS", "LINES", "DISPLAY", "TMPDIR", "TEMP", "TMP",
          "SCR", "EXPECT", "DROPRULE", "INNER", "SPLIT", "PART", "COST", "CANDLE_MIN", "ARCHIVE_PART", "WIDE", "RES",
          "SLOTSWAP", "GMIN", "MUT"}
PUBLIC_PREFIX = ("LC_", "XDG_", "SSH_", "DESK_", "GIT_", "CONDA_", "PIP_", "PYTHON", "SYSTEMD_", "MPL", "OMP_", "MKL_",
                 "OPENBLAS_", "NUMEXPR_", "TF_", "CUDA")
_URLQ = re.compile(r"((?:api_key|apikey|api-key|access_token|auth_token|token|password|passwd|secret|client_secret|signature"
                   r"|(?<=[?&])key)=)"  # ?key= / &key= in a URL: Google's APIs (YouTube) take the key there
                   r"[^&\s'\"<>\\]+", re.I)
SHORT = 8  # values shorter than this are only matched as whole words
TEXT = (".json", ".html", ".htm", ".md", ".txt", ".csv", ".js", ".xml", ".log", ".jsonl", ".yml", ".yaml", ".tsv", ".svg")
CODE = (".py", ".sh", ".service", ".cfg", ".toml", ".ini")
SAVED = ("state.json", "docs", "orders", "data", "memory", "research/trial_ledger.json", "research/discoveries.json",
         "research/hunt/queue.json")  # what the VM's GitHub save adds
_C = {"t": 0, "items": None}


_CRED = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD|PASS|USERNAME|EMAIL)$", re.I)


def _skip_value(v, name=""):
    v = (v or "").strip()
    least = 5 if _CRED.search(name or "") else SHORT
    return (len(v) < least or v.lower() in ("true", "false", "yes", "no", "on", "off", "none", "null")
            or re.fullmatch(r"[\d.\-+:]+", v) is not None or v.startswith(("/", "~", "./")))


def _env_file_names():
    try:
        names = []
        for line in open(ENV_FILE):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                names.append(line.split("=", 1)[0].replace("export ", "").strip())
        return names
    except Exception:
        return None  # root-only on the VM: fall back to the environment


def _is_private_name(name):
    if name in PUBLIC or name.startswith(PUBLIC_PREFIX):
        return bool(_NAMES.search(name)) and not name.startswith(("DESK_", "PYTHON", "SYSTEMD_", "XDG_", "LC_"))
    return True


def secret_items(refresh=False):
    """[(name, value)] for every key and private setting, longest value first (cached 10 minutes)."""
    if not refresh and _C["items"] is not None and time.time() - _C["t"] < 600:
        return _C["items"]
    names = _env_file_names()
    if names is None:
        names = [k for k in os.environ if _is_private_name(k)]
    else:
        names = list(dict.fromkeys(names + [k for k in os.environ if _NAMES.search(k) and _is_private_name(k)]))
    items, skipped, covered = {}, [], {}
    for n in names:
        v = (os.environ.get(n) or "").strip().strip('"').strip("'")
        if not _skip_value(v, n):
            items.setdefault(v, n)
            covered[n] = len(v)  # two settings can share a value (an email used as a login): both are covered
        elif v and _CRED.search(n):
            skipped.append(n)
    _C["skipped"] = sorted(set(skipped))
    _C["covered"] = covered
    _C["items"] = sorted(((n, v) for v, n in items.items()), key=lambda x: -len(x[1]))
    _C["t"] = time.time()
    return _C["items"]


def values():
    return [v for _, v in secret_items()]


def _variants(v):
    out = {v}
    q = urllib.parse.quote(v, safe="")
    if q != v:
        out.add(q)
    return out


def scrub(text, vals=None):
    """Text with every private value (and any api_key=/token=... in a URL) replaced by <hidden>."""
    if not isinstance(text, str) or not text:
        return text
    for v in (vals if vals is not None else values()):
        for x in _variants(v):
            if x in text:
                if len(x) < SHORT:  # a short value: only where it stands alone
                    text = re.sub(r"(?<![A-Za-z0-9])" + re.escape(x) + r"(?![A-Za-z0-9])", HIDDEN, text)
                else:
                    text = text.replace(x, HIDDEN)
    return _URLQ.sub(r"\1" + HIDDEN, text)


def scrub_obj(o, vals=None):
    """The same for every string inside a dict/list (for errors stored in JSON)."""
    vals = vals if vals is not None else values()
    if isinstance(o, str):
        return scrub(o, vals)
    if isinstance(o, dict):
        return {k: scrub_obj(v, vals) for k, v in o.items()}
    if isinstance(o, list):
        return [scrub_obj(v, vals) for v in o]
    return o


def find(data, items=None):
    """Names of the private settings whose value is in data (bytes or str)."""
    items = items if items is not None else secret_items()
    if isinstance(data, str):
        data = data.encode("utf-8", "surrogateescape")
    hits = []
    for n, v in items:
        for x in _variants(v):
            b = x.encode("utf-8")
            if b in data and (len(x) >= SHORT or re.search(rb"(?<![A-Za-z0-9])" + re.escape(b) + rb"(?![A-Za-z0-9])", data)):
                hits.append(n)
                break
    return hits


def coverage():
    """Names only: which settings are hidden everywhere, which only as whole words (5-7 characters), and which credential-
    named settings are too short (under 5) or look like plain numbers to be hidden at all."""
    secret_items(refresh=True)
    cov = _C.get("covered") or {}
    return {"covered": sorted(cov), "whole_word_only": sorted(n for n, k in cov.items() if k < SHORT),
            "not_hideable": _C.get("skipped") or []}


def _git(root, *args, binary=False, timeout=120):
    r = subprocess.run(["git", "-C", root] + list(args), capture_output=True, timeout=timeout)
    return r.stdout if binary else r.stdout.decode("utf-8", "replace")


def _blob_hits(blob, path, items):
    names = find(blob, items)
    if path.endswith(".gz") and len(blob) < 80 * 1048576:
        try:
            names += [n for n in find(gzip.decompress(blob), items) if n not in names]
        except Exception:
            pass
    return names


def outgoing(root, upstream="origin/main", items=None):
    """Every file in every commit that the next push would send, checked for every private value. Returns
    [{"commit", "path", "names"}] (names of the settings, never their values)."""
    items = items if items is not None else secret_items()
    if not items:
        return []
    hits = []
    for c in _git(root, "rev-list", f"{upstream}..HEAD").split():
        for path in _git(root, "diff-tree", "--no-commit-id", "--name-only", "-r", "-m", "--root", c).splitlines():
            path = path.strip()
            if not path:
                continue
            blob = _git(root, "cat-file", "-p", f"{c}:{path}", binary=True)
            if not blob or len(blob) > 200 * 1048576:
                continue
            names = _blob_hits(blob, path, items)
            if names:
                hits.append({"commit": c[:10], "path": path, "names": names})
    return hits


def _fix_file(full, items):
    """Hide the values inside one file on disk. Returns 'scrubbed', 'regzipped', 'binary' or ''."""
    vals = [v for _, v in items]
    if full.endswith(".gz"):
        try:
            raw = gzip.decompress(open(full, "rb").read())
            if not find(raw, items):
                return ""
            txt = scrub(raw.decode("utf-8", "surrogateescape"), vals).encode("utf-8", "surrogateescape")
            with gzip.open(full + ".tmp", "wb") as fh:
                fh.write(txt)
            os.replace(full + ".tmp", full)
            return "regzipped"
        except Exception:
            return "binary"
    data = open(full, "rb").read()
    if not find(data, items):
        return ""
    try:
        txt = data.decode("utf-8")
    except UnicodeDecodeError:
        return "binary"
    with open(full + ".tmp", "w", encoding="utf-8") as fh:
        fh.write(scrub(txt, vals))
    os.replace(full + ".tmp", full)
    return "scrubbed"


def fix(root, hits, message, upstream="origin/main", items=None):
    """Block-and-fix: fold the unpushed commits into one, hide the values in each file that had them (text and .gz; a
    binary or code file is taken out of the commit and kept on the VM only), commit again. Returns what it did."""
    items = items if items is not None else secret_items()
    _git(root, "reset", "-q", "--soft", upstream)
    done = {"scrubbed": [], "regzipped": [], "kept_local": [], "missing": []}
    for path in sorted({h["path"] for h in hits}):
        full = os.path.join(root, path)
        if not os.path.isfile(full):
            done["missing"].append(path)
            continue
        how = "binary" if path.endswith(CODE) else _fix_file(full, items)
        if how == "binary":
            _git(root, "rm", "-q", "--cached", "--", path)
            try:
                with open(os.path.join(root, ".git", "info", "exclude"), "a") as fh:
                    fh.write("\n/" + path + "\n")
            except Exception:
                pass
            done["kept_local"].append(path)
        elif how:
            done[how].append(path)
    for p in SAVED:
        if os.path.exists(os.path.join(root, p)):
            _git(root, "add", "-A", "--", p)
    for path in done["scrubbed"] + done["regzipped"]:
        _git(root, "add", "--", path)
    _git(root, "commit", "-qm", message)
    return done


def scrub_files(root, paths=SAVED, max_mb=40):
    """Before each GitHub save: every changed or new text file under paths, scrubbed in place. Returns the files changed."""
    vals = values()
    out = _git(root, "status", "--porcelain", "-uall", "--", *paths)
    fixed = []
    for line in out.splitlines():
        if len(line) < 4 or line[:2].strip() == "D":
            continue
        p = line[3:].strip()
        if " -> " in p:
            p = p.split(" -> ")[-1]
        p = p.strip('"')
        full = os.path.join(root, p)
        if not p.lower().endswith(TEXT) or not os.path.isfile(full) or os.path.getsize(full) > max_mb * 1048576:
            continue
        try:
            txt = open(full, encoding="utf-8", errors="surrogateescape").read()
        except Exception:
            continue
        new = scrub(txt, vals)
        if new != txt:
            with open(full + ".tmp", "w", encoding="utf-8", errors="surrogateescape") as fh:
                fh.write(new)
            os.replace(full + ".tmp", full)
            fixed.append(p)
    if fixed:
        print("secrets guard: hid private values in", ", ".join(fixed[:10]))
    return fixed


def sweep(root, max_mb=150, items=None):
    """Once: every file in the current repo (the page included) checked for every private value. Data files are fixed
    in place (the next save commits them); code files are only reported. Returns {"checked", "fixed", "code", "binary"}."""
    items = items if items is not None else secret_items()
    out = {"checked": 0, "fixed": [], "code": [], "binary": []}
    if not items:
        return out
    for path in _git(root, "ls-files").splitlines():
        full = os.path.join(root, path)
        if not os.path.isfile(full) or os.path.getsize(full) > max_mb * 1048576:
            continue
        out["checked"] += 1
        names = _blob_hits(open(full, "rb").read(), path, items)
        if not names:
            continue
        if path.endswith(CODE) or path in ("config.json", "requirements.txt"):
            out["code"].append({"path": path, "names": names})  # never rewritten by the bot: reported to Faudel
            continue
        how = _fix_file(full, items)
        (out["fixed"] if how in ("scrubbed", "regzipped") else out["binary"]).append({"path": path, "names": names})
    return out


class _Scrubbed:
    """stdout/stderr that hide private values before anything is written (the VM journal and the job logs)."""

    def __init__(self, stream):
        self._s = stream

    def write(self, s):
        try:
            return self._s.write(scrub(s))
        except Exception:
            return self._s.write(s)

    def writelines(self, lines):
        for x in lines:
            self.write(x)

    def flush(self):
        return self._s.flush()

    def __getattr__(self, k):  # fileno, isatty, encoding, buffer ...
        return getattr(self._s, k)


def install():
    """Wrap this process's stdout and stderr (once)."""
    for name in ("stdout", "stderr"):
        s = getattr(sys, name, None)
        if s is not None and not isinstance(s, _Scrubbed):
            setattr(sys, name, _Scrubbed(s))
