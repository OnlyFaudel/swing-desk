"""The desk replayed (Blueprint v2, Dec 10 2026): what the real desk said, read back out of a frame's desk layer.

Faudel: "today's real desk, including PM stances", and "the plain rules without the PM", as contestants. Each of these
reads one frame and nothing else, so it inherits the frame's guards: a call counts from the first frame built after it
was made. With v0's three moments, a call made at 2 PM counts from that evening: late for the desk, never early.

  desk_calls   every seat's graded calls except the PM's and the islands'. A call is live while fewer sessions have
               finished since its date than it was made for. An up call moves its name above one half by the caller's
               own stated edge (its p minus one half; 0.05 where it gave none), a down call below; calls on one name
               add up, to at most 0.2 either way.
  desk_pm      the PM alone: its own calls the same way, plus its stance (a name it sizes down counts as one down call,
               a name it sizes up as one up call).
  plain_rules  the rules with the agents off: a name whose latest entry in the rules' log, since the last finished
               session, is ARM sits at 0.6. Paused and skipped names stay at one half.

Changing any of this after a round has scored it makes a new contestant with a new name, and a new trial.
"""
EDGE = 0.05  # one call with no stated probability: the desk's usual "55% sure"
CAP = 0.2
ARMED = 0.6


def live_calls(frame, want):
    """The frame's calls that are still running: fewer finished sessions since the call's date than its days."""
    done = frame.get("sessions") or []
    for it in frame.get("items") or []:
        if it.get("kind") != "call" or it.get("direction") not in ("up", "down") or not want(str(it.get("role") or "")):
            continue
        d, n = it.get("date"), it.get("days")
        if d and isinstance(n, (int, float)) and not isinstance(n, bool) and sum(1 for s in done if s > d) < n:
            yield it


def _answer(frame, pushes):
    net = {}
    for t, v in pushes:
        net[t] = net.get(t, 0.0) + v
    return {t: round(0.5 + max(-CAP, min(CAP, net.get(t, 0.0))), 4) for t in frame["field"]}


def _push(call):
    p = call.get("p")
    w = p - 0.5 if isinstance(p, (int, float)) and not isinstance(p, bool) and 0.5 < p <= 1.0 else EDGE
    return call.get("ticker"), (w if call["direction"] == "up" else -w)


def desk_calls(frame):
    return _answer(frame, [_push(c) for c in live_calls(frame, lambda r: r != "pm" and not r.startswith("island"))])


def desk_pm(frame):
    pushes = [_push(c) for c in live_calls(frame, lambda r: r == "pm")]
    for it in frame.get("items") or []:
        if it.get("kind") == "stance":
            for t, m in (it.get("tickers") or {}).items():
                if isinstance(m, (int, float)) and not isinstance(m, bool) and m != 1:
                    pushes.append((t, EDGE if m > 1 else -EDGE))
    return _answer(frame, pushes)


def plain_rules(frame):
    done = frame.get("sessions") or []
    since = done[-1] if done else ""
    latest = {}
    for it in frame.get("items") or []:  # items come oldest first: the last entry seen for a name is its latest
        if it.get("kind") == "setup" and str(it.get("date") or "") >= since and it.get("ticker"):
            if it["ticker"] not in latest or it["seen_at"] >= latest[it["ticker"]]["seen_at"]:
                latest[it["ticker"]] = it
    return {t: ARMED if (latest.get(t) or {}).get("decision") == "ARM" else 0.5 for t in frame["field"]}


DESK = {"desk_calls": desk_calls, "desk_pm": desk_pm, "plain_rules": plain_rules}
