"""Baselines: the contestants every other contestant has to beat (Blueprint v2, Dec 9 2026).

Each reads a frame's numbers and nothing else, and answers with a probability for every name of the field. They cost
nothing and need no key. If an AI contestant cannot beat a ranking by last month's move, it has shown nothing.

  hold_field   one half for every name: holding the field. Scores exactly 0; it is the line the others are measured from.
  always_up    0.6 for every name: the lean. It cannot rank, so it scores below the line. Kept as the reminder of what
               the agents' own calls did (85% "down" while 80% of the field rose).
  momentum     names ranked by their last 20 sessions, strongest highest.
  reversal     names ranked by their last 5 sessions, weakest highest.
  random       a fresh shuffle each frame, seeded by the frame's hash: what luck alone looks like on these days.

A ranking becomes probabilities spread evenly from 0.5 - WIDTH/2 to 0.5 + WIDTH/2. The same numbers answer all three
horizons. Changing a baseline after a round has been scored is a new contestant with a new name, and a new trial.
"""
import random

HORIZONS = (1, 5, 10)
WIDTH = 0.2


def _spread(field, key):
    """Rank the field by key(ticker) (None = unknown, placed in the middle) and spread probabilities evenly."""
    known = sorted((t for t in field if key(t) is not None), key=lambda t: (key(t), t))
    unknown = sorted(t for t in field if key(t) is None)
    mid = len(known) // 2
    order = known[:mid] + unknown + known[mid:]
    n = len(order)
    return {t: round(0.5 + WIDTH * ((i / (n - 1)) - 0.5), 4) if n > 1 else 0.5 for i, t in enumerate(order)}


def _num(frame, t, k):
    return ((frame["numbers"].get("tickers") or {}).get(t) or {}).get(k)


def hold_field(frame):
    return {t: 0.5 for t in frame["field"]}


def always_up(frame):
    return {t: 0.6 for t in frame["field"]}


def momentum(frame):
    return _spread(frame["field"], lambda t: _num(frame, t, "r20"))


def reversal(frame):
    return _spread(frame["field"], lambda t: None if _num(frame, t, "r5") is None else -_num(frame, t, "r5"))


def random_ranks(frame):
    order = sorted(frame["field"])
    random.Random(int(frame["hash"][:16], 16)).shuffle(order)
    place = {t: i for i, t in enumerate(order)}
    return _spread(frame["field"], lambda t: place[t])


BASELINES = {"hold_field": hold_field, "always_up": always_up, "momentum": momentum, "reversal": reversal, "random": random_ranks}


def answer(name, frame, horizons=HORIZONS):
    p = BASELINES[name](frame)
    return {"v": 0, "contestant": name, "frame": frame["hash"], "t": frame["t"], "p": {str(h): dict(sorted(p.items())) for h in horizons}}
