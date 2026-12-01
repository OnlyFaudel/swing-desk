"""Who the bot says it is when it asks the SEC for data.

The SEC asks every automated reader to name itself with a real contact email. Faudel's email is kept OFF the public
repo: it lives in /etc/swingdesk.env on the VM as SEC_CONTACT_EMAIL (add it with deploy/add-key.sh SEC_CONTACT_EMAIL).
config sec_contact_email is a fallback for a private copy of the repo.

Only the SEC gets the email (Dec 1): it asks every automated reader for one. Every other site (FINRA, the Fed, ApeWisdom,
company transcript pages) gets the plain name: no reason to hand Faudel's email to sites that don't ask for it.
ua(url=...) picks the right one; ua() with no url is the SEC's."""
import json
import os
import urllib.parse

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


PLAIN = "SwingDesk personal research"


def is_sec(url):
    host = (urllib.parse.urlparse(str(url)).hostname or "").lower()
    return host == "sec.gov" or host.endswith(".sec.gov")


def ua(cfg=None, url=None):
    """The SEC's User-Agent (name + contact email); for any other site's url, the plain name."""
    if url is not None and not is_sec(url):
        return PLAIN
    return f"{PLAIN} {email(cfg)}"


def real():
    """True once a real contact email is set (not the placeholder)."""
    return email() != _FALLBACK
