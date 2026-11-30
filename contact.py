"""Who the bot says it is when it asks the SEC (and a few other public sites) for data.

The SEC asks every automated reader to name itself with a real contact email. Faudel's email is kept OFF the public
repo: it lives in /etc/swingdesk.env on the VM as SEC_CONTACT_EMAIL (add it with deploy/add-key.sh SEC_CONTACT_EMAIL).
config sec_contact_email is a fallback for a private copy of the repo."""
import json
import os

_FALLBACK = "swingdesk.bot@gmail.com"


def email(cfg=None):
    e = (os.environ.get("SEC_CONTACT_EMAIL") or "").strip()
    if not e:
        try:
            if cfg is None:
                cfg = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")))
            e = (cfg.get("sec_contact_email") or "").strip()
        except Exception:
            e = ""
    return e or _FALLBACK


def ua(cfg=None):
    return f"SwingDesk personal research {email(cfg)}"


def real():
    """True once a real contact email is set (not the placeholder)."""
    return email() != _FALLBACK
