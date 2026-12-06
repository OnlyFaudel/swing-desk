"""Where the VM's outgoing data goes (Faudel, Nov 29: "Where does the outgoing data come from?").

Google's free tier covers 1 GB a month of data OUT of the VM. Downloads are free; what counts is what we send: GitHub
saves, the text of every AI prompt, and each web request (its headers, plus the connection setup when a new connection is
opened). Each part adds bytes here; run.keep_records folds them into st["egress"]["parts"] each cycle next to the total the
network card reports, so "other" (what no part claims) stays visible.

The alert (Faudel, Dec 5 2026: "about 18 cents a month over the free tier. Only alert me when the extra cost passes $1 a
month, and at most once a month"): the month's pace is turned into dollars past the free 1 GB at Google's price for data
sent from North America, about $0.12 a GB; nothing is said below $1 a month, and a month gets one alert at most."""
import threading

FREE_GB, USD_PER_GB, ALERT_USD = 1.0, 0.12, 1.0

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


def extra_cost(projected_mb):
    """Dollars past the free tier in a month that sends this much."""
    return round(max(0.0, float(projected_mb or 0) / 1000.0 - FREE_GB) * USD_PER_GB, 2)


def alert(e, month, tracked_days):
    """(title, text) when this month's pace costs more than ALERT_USD past the free tier and the month has had no alert yet
    (e is st["egress"]; the month alerted is kept in it). Needs three tracked days: one busy day is not a month's pace."""
    cost = extra_cost(e.get("projected_month_mb"))
    if cost <= ALERT_USD or tracked_days < 3 or e.get("alerted_month") == month:
        return None
    e["alerted_month"] = month
    gb = e["projected_month_mb"] / 1000.0
    top = sorted((e.get("split_pct") or {}).items(), key=lambda kv: -kv[1])[:2]
    senders = ", ".join(f"{k.replace('_', ' ')} {v}%" for k, v in top) if top else "GitHub saves and AI prompts"
    return ("VM data out: about ${:.2f} extra this month".format(cost),
            f"At this pace the VM sends about {gb:.1f} GB this month. Google's free tier covers {FREE_GB:.0f} GB and charges about "
            f"${USD_PER_GB:.2f} for each GB after that, so the extra comes to about ${cost:.2f}. Biggest senders: {senders}. "
            f"This alert comes once a month at most, and only above ${ALERT_USD:.0f} a month.")
