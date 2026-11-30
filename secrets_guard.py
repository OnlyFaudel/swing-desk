"""Keeps keys (and Faudel's email) out of everything the bot saves or shows. The repo and the page are public: on Nov 30
2026 an EIA error message carried the request URL, api_key included, into state.json and the page.

scrub(text)            the value of every secret environment variable (names ending in KEY, KEY_ID, CLIENT_ID, SECRET,
                       TOKEN, PASSWORD, PASS, TOPIC, EMAIL or USERNAME; 8+ characters) and any api_key=/token=/password=/
                       secret= in a URL
                       become <hidden>
scrub_files(root)      before each GitHub save: the same for every changed text file about to be committed
"""
import os
import re
import subprocess

_NAMES = re.compile(r"(KEY|KEY_ID|CLIENT_ID|SECRET|TOKEN|PASSWORD|PASS|TOPIC|EMAIL|USERNAME)$", re.I)
_URLQ = re.compile(r"((?:api_key|apikey|api-key|access_token|auth_token|token|password|passwd|secret|client_secret|signature)=)[^&\s'\"<>\\]+",
                   re.I)
TEXT = (".json", ".html", ".htm", ".md", ".txt", ".csv", ".js", ".xml", ".log", ".jsonl", ".yml", ".yaml")
HIDDEN = "<hidden>"


def values():
    """The secret values in this process's environment, longest first (so a key that contains another is hidden whole)."""
    return sorted({v.strip() for k, v in os.environ.items() if _NAMES.search(k) and v and len(v.strip()) >= 8},
                  key=len, reverse=True)


def scrub(text, vals=None):
    if not isinstance(text, str) or not text:
        return text
    for v in (vals if vals is not None else values()):
        if v in text:
            text = text.replace(v, HIDDEN)
    return _URLQ.sub(r"\1" + HIDDEN, text)


def scrub_files(root, paths=("state.json", "docs", "orders", "data", "memory", "research"), max_mb=40):
    """Every changed or new text file under paths (git's view), scrubbed in place. Returns the files it changed."""
    vals = values()
    try:
        out = subprocess.run(["git", "-C", root, "status", "--porcelain", "-uall", "--"] + list(paths), capture_output=True,
                             text=True, timeout=120).stdout
    except Exception as e:
        print("secrets guard: git status failed", e)
        return []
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
        print("secrets guard: hid secrets in", ", ".join(fixed[:10]))
    return fixed
