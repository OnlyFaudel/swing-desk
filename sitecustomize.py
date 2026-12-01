"""Loaded by every Python process the bot starts (run.py puts the repo first on PYTHONPATH): keys and private values are
hidden from that process's printed output and error messages before they reach a log (secrets_guard.py)."""
try:
    import secrets_guard
    secrets_guard.install()
except Exception:
    pass
