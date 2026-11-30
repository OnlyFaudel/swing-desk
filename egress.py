"""Where the VM's outgoing data goes (Faudel, Nov 29: "Where does the outgoing data come from?").

Google's free tier covers 1 GB a month of data OUT of the VM. Downloads are free; what counts is what we send: GitHub
saves, the text of every AI prompt, and each web request (its headers, plus the connection setup when a new connection is
opened). Each part adds bytes here; run.keep_records folds them into st["egress"]["parts"] each cycle next to the total the
network card reports, so "other" (what no part claims) stays visible."""
import threading

_L = threading.Lock()
_C = {}


def add(part, nbytes=0, count=1):
    with _L:
        c = _C.setdefault(part, [0, 0])
        c[0] += int(nbytes or 0)
        c[1] += int(count or 0)


def take():
    with _L:
        out = {k: list(v) for k, v in _C.items()}
        _C.clear()
    return out
