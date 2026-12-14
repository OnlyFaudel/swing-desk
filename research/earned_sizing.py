"""Earned sizing: the math before anything is built (Faudel, Dec 1 2026, 02:31 AM ET).

  "Each setup's position size grows with its graded record. More trades, a higher hit rate and passing the luck check
  earn it bigger bets. New or unproven setups stay small. Count trades on the same idea as one bet. Our stocks move
  together, so rebound trades bought the same week count as one position when sizing. Keep hard caps even for the best
  setups, and never put the whole account in overnight, because a gap like Nov 4 skips right past a stop. Propose the
  caps. Show me the math first: what your caps would have done over 2019-26, including the 54% drop from January to
  November, compared with today's sizes."

Same whole-account simulator as research/round64_darwin_sweep.py with the live settings (WIDE=1 RES=0.1 SLOTSWAP=sharp
GMIN=0.06 psize=0.75: panic rebound, sharp drop incl. the big-stock list and the slot swap, comeback, fear fading, AI
power day, year-end, Thanksgiving; parking in SSO above the S&P 200-day, T-bills below; account brake; 0.2% round trip).
Official prices only: run research/round64_data_official.py first (Alpaca SIP daily bars, Cboe VIX; no Yahoo).

What changes in "earned" mode (today's mode reproduces round64 exactly):
  * One idea = one bet: every buy a rule makes in the same calendar week is one bet, graded as one result
    (dollar-weighted return of its lots). The record only uses bets whose last lot closed BEFORE the day of the buy.
  * Tiers from that record (per rule), as a share of the rule's tested size: New 1/4 / Earning 1/2 (8+ bets, average > 0,
    won at least half) / Proven 3/4 (20+ bets and t >= 2, the basic luck check) / Best full (40+ bets and t >= 3). Tested
    rules start at Earning until 8 bets are graded. A bad run (last 10 bets losing on average with fewer than 4 winners)
    takes one tier back until it clears. The record grades every signal the rule gave (an uncapped shadow run), not only
    what the caps let us buy, so small sizes never starve a rule of its record.
  * Hard caps, even for Best: one idea at most IDEA_CAP of the account.
  * Same-week rebound buys are one position: panic, sharp, comeback, fear and year-end lots bought in the last 5
    sessions may not be worth more than CLUSTER of the account together.
  * Overnight cap: all single-stock lots together at most OVN of the account at the close (index parking is separate).
  * Gap fix (both modes in the comparison): a stop that the open gaps through fills at the open, not at the stop.

Every run starts 2016-10-17 (first S&P 200-day average) so the records can build; 2019-26 results are rebased to
2019-01-02. Stress test: the same runs with every trade 1 and 2 points worse (costs 1.2% / 2.2% round trip), i.e. edges
smaller than the backtest says. COLD=1 also runs the proposal starting from an empty record on 2019-01-02.
Output: research/earned_sizing.json. Run:  python3 research/earned_sizing.py
"""
import json
import os
import time
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CFG = json.load(open(os.path.join(ROOT, "config.json")))

SZ, WD = os.environ.get("ES_SZ_DIR", "/tmp/sz"), os.environ.get("ES_WIDE_DIR", "/tmp/wide")   # a test points these at small files
N = pd.read_pickle(os.path.join(SZ, 'daily_max.pkl')); C, L, V, O = N['Close'], N['Low'], N['Volume'], N['Open']
Z = pd.read_pickle(os.path.join(WD, 'sso.pkl')); X = pd.read_pickle(os.path.join(SZ, 'cross.pkl'))['Close']
NUC = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
REL = [t for t in CFG['panic_rebound']['related_universe'] if t in C and t not in NUC]
U = NUC + REL
WW = pd.read_pickle(os.path.join(WD, 'wide.pkl'))
WIDE = [t for t in sorted(set(WW.columns.get_level_values(1))) if t not in C.columns]
C = pd.concat([C, WW['Close'][WIDE]], axis=1); L = pd.concat([L, WW['Low'][WIDE]], axis=1)
V = pd.concat([V, WW['Volume'][WIDE]], axis=1); O = pd.concat([O, WW['Open'][WIDE]], axis=1)
TIER2 = WIDE
GMIN, RES, SLOTS = 0.06, 0.1, 3
P = dict(ptp=0.10, phold=6, pmkt=-0.02, pstk=-0.03, phigh=-0.15, psize=0.75, stp=0.10, shold=10, sdrop=-0.15, ssize=1.0,
         cstop=0.85, chold=20, clow=-0.06, csize=0.10, fvix=30, fhold=20, fsize=0.20, ajump=0.06, ahold=5, asize=0.15,
         tgsize=0.15, yesize=0.10, pcap=100)
idx = C.loc["2007-06-01":].index
C = C.reindex(idx); L = L.reindex(idx); V = V.reindex(idx); O = O.reindex(idx)
spy = C['SPY']; sma = spy.rolling(200).mean(); above = (spy > sma)
sso = Z['SSO'].reindex(idx).ffill(); pabove = above
tb = (Z['^IRX'].reindex(idx).ffill() / 100 / 252).fillna(0)
vix = X['^VIX'].reindex(idx).ffill(); nvda = X['NVDA'].reindex(idx).ffill()
R = C.pct_change(); r5 = C.pct_change(5); dv = (C * V).rolling(20).mean(); ok = (C > 3) & (dv > 5e6)
HI20 = C.rolling(20).max()
spygap = (O['SPY'] / C['SPY'].shift(1) - 1).fillna(0)
COLS = list(C.columns); CI = {t: k for k, t in enumerate(COLS)}
REBOUND = ("panic", "sharp", "comeback", "fear", "yearend")
ALLR = ("panic", "sharp", "comeback", "fear", "ai", "yearend", "tg")
TIERNAME = ["New", "Earning", "Proven", "Best"]
FAMILY = {"panic": "panic_day_rebound", "sharp": "strategy_sweep_2026_11", "comeback": "intraday_comeback",
          "fear": "cross_market_signals", "ai": "cross_market_signals", "yearend": "year_end_bounce", "tg": "thanksgiving_trades"}
_LEDGER = json.load(open(os.path.join(ROOT, "research", "trial_ledger.json")))["strategies"]
TRIALS = {k: int((_LEDGER.get(f) or {}).get("trials") or 0) for k, f in FAMILY.items()}
DARK_MAX = 5        # same as officialdaily.DARK_MAX: no-trade sessions after which a held lot counts as gone dark
DARK_LOSS = 0.9     # what a lot that went dark is assumed to lose from its last traded price (S['dark_loss']; None = old booking)
BARS = {k: round(max(2.0, np.sqrt(2 * np.log(max(n, 2)))), 2) for k, n in TRIALS.items()}   # same rule as trialbox.bar()


def run(start, S, cost=0.002, brake=0.25, brake_mult=0.5, rules=ALLR):
    days = idx[idx >= start]
    I = {d: i for i, d in enumerate(idx)}
    cash = 1000.0; pos = []; curve = []; state = {}
    TR = []; bets = {}; rec = {k: [] for k in rules}; recw = {k: [] for k in rules}; tcache = {}; tlog = {k: [] for k in rules}
    expo, parkf, gaps, buys = [], [], [], []
    attr = {"park": 0.0, "tbill": 0.0, "costs": 0.0}  # where the money came from (round113_scoreboard.py)
    earned = S.get("tiers", False)
    wk = lambda i: tuple(idx[i].isocalendar()[:2])

    def record(k, i):
        src = S["ext_rec"] if S.get("ext_rec") else rec   # grade the rule's own signals (an uncapped shadow run), not just what the caps let us buy
        r = [x for fi, x in src[k] if fi < i and fi >= S.get("rec_from_i", 0)]
        n = len(r); st0 = S.get("start_tier", 0)
        if n < S["n_earn"]:
            return st0, n, None, None
        a = np.array(r); m = a.mean(); sd = a.std(ddof=1)
        t = m / (sd / np.sqrt(n)) if sd > 0 else 0.0
        hit = (a > 0).mean()
        tr = 0
        bar = (S.get("bars") or {}).get(k)
        if m > 0 and hit >= S["hit"] and (bar is None or t >= bar):
            tr = 1
            if n >= S["n_proven"] and t >= max(S["t_proven"], bar or 0):
                tr = 2
                if n >= S["n_best"] and t >= max(S["t_best"], bar or 0):
                    tr = 3
        if S.get("credit"):          # research credit: the record can lift a rule above its start tier, not sink it
            tr = max(tr, st0)
        last = a[-S["recent"]:]
        bad = len(last) >= S["recent"] and last.mean() < 0 and (last > 0).mean() < S.get("bad_hit", 1.01)
        if bad:                      # a bad run takes one tier back
            tr = max(0, tr - 1)
        return tr, n, t, hit

    def tier(k, i):
        if (k, i) not in tcache:
            tcache[(k, i)] = record(k, i)
            tr = tcache[(k, i)][0]
            if not tlog[k] or tlog[k][-1][1] != tr:
                tlog[k].append((str(idx[i].date()), tr, tcache[(k, i)][1]))
        return tcache[(k, i)][0]

    for d in days:
        i = I[d]
        # overnight: what the open did to everything held since yesterday's close (lots + parked money)
        if i > 0 and curve:
            g = 0.0
            for p in pos:
                o_, c_ = O.iat[i, p['j']], C.iat[i - 1, p['j']]
                if not (np.isnan(o_) or np.isnan(c_)):
                    g += p['q'] * (o_ - c_)
            gs = g / curve[-1]
            gp = state.get('parked', cash) * S.get("park_lev", 2) * spygap.iloc[i] / curve[-1] if pabove.iloc[i - 1] else 0.0
            gaps.append((d, gs, gp))
        if i > 0:
            if pabove.iloc[i - 1]:
                fund = (sso.iloc[i] / sso.iloc[i - 1] - 1) if S.get("park_lev", 2) == 2 else (spy.iloc[i] / spy.iloc[i - 1] - 1)
                if np.isnan(fund):
                    fund = 0
                inf_ = state.get('parked', cash)        # money that sat in the fund overnight (decided at yesterday's close)
                attr["park"] += inf_ * fund; attr["tbill"] += (cash - inf_) * tb.iloc[i]
                cash += inf_ * fund + (cash - inf_) * tb.iloc[i]
            else:
                attr["tbill"] += cash * tb.iloc[i]
                cash *= 1 + tb.iloc[i]
        keep = []
        for p in pos:
            px = C.iat[i, p['j']]
            if np.isnan(px):
                # a lot whose stock stops trading (bankruptcy, delisting, take-private): after DARK_MAX dark sessions it is
                # closed at its last traded price less DARK_LOSS (the shares' real value can't be seen in the files);
                # before this, EXE's 2020-06-26 panic buy was held 157 days and booked -0.2% (imp-20261209-1)
                p['dark'] = p.get('dark', 0) + 1
                if p['dark'] > DARK_MAX and S.get("dark_loss", DARK_LOSS) is not None:
                    px = p.get('last', p['e']) * (1 - S.get("dark_loss", DARK_LOSS))
                    cash += p['q'] * px * (1 - cost / 2); attr["costs"] += p['q'] * px * cost / 2
                    close_lot(p, px, i, TR, bets, cost)
                else:
                    keep.append(p)
                continue
            p['dark'] = 0; p['last'] = px
            done = False
            xf = (S.get("exits") or {}).get(p['k'])
            if xf is not None:  # an exit variant under test (research/round114_rebound_exits.py): "hold" | ("sell", px) | ("part", frac)
                act = xf(p, i)
                if isinstance(act, tuple) and act[0] == "part":
                    q_ = p['q'] * act[1]
                    cash += q_ * px * (1 - cost / 2); attr["costs"] += q_ * px * cost / 2
                    part_lot(p, q_, px, i, TR, bets, cost)
                    keep.append(p); continue
                if isinstance(act, tuple) and act[0] == "sell":
                    px = act[1]
                    cash += p['q'] * px * (1 - cost / 2); attr["costs"] += p['q'] * px * cost / 2
                    close_lot(p, px, i, TR, bets, cost)
                else:
                    keep.append(p)
                continue
            if p['k'] == "panic": done = px >= p['e'] * (1 + P['ptp']) or i - p['i'] >= P['phold']
            if p['k'] == "sharp": done = px >= p['e'] * (1 + P['stp']) or i - p['i'] >= P['shold']
            if p['k'] in ("fear", "ai", "yearend", "tg") or p['k'] in (S.get("extra") or {}): done = i >= p['x']
            if p['k'] == "comeback":
                stop = p['e'] * P['cstop']
                if L.iat[i, p['j']] <= stop:
                    o_ = O.iat[i, p['j']]
                    px = min(stop, o_) if (S.get("gapfix") and not np.isnan(o_)) else stop
                    done = True
                done = done or i - p['i'] >= P['chold']
            if done:
                cash += p['q'] * px * (1 - cost / 2); attr["costs"] += p['q'] * px * cost / 2
                close_lot(p, px, i, TR, bets, cost)
            else:
                keep.append(p)
        pos = keep
        # a week's bet is graded once the week is over and its last lot is closed
        cw = wk(i)
        for key, b in bets.items():
            if not b['final'] and b['open'] == 0 and key[1] != cw:
                b['final'] = True; rec[key[0]].append((b['last_i'], b['pnl'] / b['cost']))
                recw[key[0]].append(("%d-W%02d" % key[1], str(idx[b['last_i']].date()), round(b['pnl'] / b['cost'], 5)))
        val = cash + sum(p['q'] * (C.iat[i, p['j']] if not np.isnan(C.iat[i, p['j']]) else p['e']) for p in pos)
        curve.append(val); state['peak'] = max(state.get('peak', val), val)
        held = {p['j'] for p in pos}
        bk = brake_mult if (brake and val < state['peak'] * (1 - brake)) else 1

        def lotval(p):
            px_ = C.iat[i, p['j']]
            return p['q'] * (px_ if not np.isnan(px_) else p['e'])

        def room(k, extra_free=0.0):
            """dollars this rule may still add today under the tiers and the caps (inf when no cap applies)"""
            r_ = np.inf
            if earned and S.get("tiermode", "size") == "size":
                r_ = min(r_, S["size"][tier(k, i)] * val * bk - S["_used"].get((k, wk(i)), 0.0))
            if S.get("idea_cap"):
                r_ = min(r_, S["idea_cap"] * val * bk - S["_used"].get((k, wk(i)), 0.0))
            if S.get("cluster") and k in REBOUND:
                r_ = min(r_, S["cluster"] * val - sum(lotval(p) for p in pos if p['k'] in REBOUND and p['i'] > i - 5) + extra_free)
            if S.get("ovn"):
                r_ = min(r_, S["ovn"] * val - sum(lotval(p) for p in pos) + extra_free)
            return r_

        def buy(j, frac, k, x=None, limit=np.inf, at=None):
            """at: a fill price inside the day for a rule under test (research/round169_patient_levels_sim.py); default the close"""
            nonlocal cash
            if earned and S.get("tiermode") == "mult":
                frac = frac * S["mult"][tier(k, i)]
            want = min(val * frac * bk, limit, room(k))
            avail = cash if k == "panic" else cash - RES * val
            amt = min(want, avail)
            if amt < 5:
                return 0.0
            p0 = C.iat[i, j] if at is None else at
            px = p0 * (1 + cost / 2); key = (k, wk(i))
            pos.append(dict(j=j, q=amt / px, e=p0, e0=p0, i=i, k=k, x=x, key=key, cost=amt))
            cash -= amt; held.add(j); attr["costs"] += amt * (cost / 2) / (1 + cost / 2)
            b = bets.setdefault(key, dict(cost=0.0, pnl=0.0, open=0, last_i=i, final=False))
            b['cost'] += amt; b['open'] += 1
            S["_used"][key] = S["_used"].get(key, 0.0) + amt
            buys.append((d, k, COLS[j], amt / val, tier(k, i) if earned else None))
            return amt

        def buy_idea(k, items, x=None):
            """items: [(j, frac)] in the rule's own order; one idea, one bet; the rule's weights split what the tier allows"""
            if not items:
                return
            tot = sum(it[1] for it in items) * val * bk * (S["mult"][tier(k, i)] if (earned and S.get("tiermode") == "mult") else 1)
            r_ = room(k)
            scale = 1.0 if (not np.isfinite(r_) or tot <= r_) else max(0.0, r_) / tot
            for it in items:   # (j, frac) or (j, frac, fill price)
                buy(it[0], it[1] * scale, k, x, at=it[2] if len(it) > 2 else None)

        if "fear" in rules and i > 2 and vix.iloc[i] > P['fvix'] and vix.iloc[i] < vix.iloc[i - 1] < vix.iloc[i - 2] and i - state.get('lastfear', -99) >= 20:
            state['lastfear'] = i
            js = [CI[t] for t in NUC if t in CI and ok.iat[i, CI[t]] and CI[t] not in held]
            buy_idea("fear", [(j, P['fsize'] / len(js)) for j in js], i + int(P['fhold']))
        if "ai" in rules and i > 0 and nvda.iloc[i] / nvda.iloc[i - 1] - 1 >= P['ajump']:
            js = [CI[t] for t in ("CEG", "VST", "TLN") if t in CI and ok.iat[i, CI[t]] and CI[t] not in held]
            buy_idea("ai", [(j, P['asize'] / len(js)) for j in js], i + int(P['ahold']))
        if "yearend" in rules and d.month == 12 and d.day >= 18 and state.get('ye') != d.year:
            state['ye'] = d.year; y0 = idx[(idx.year == d.year)][0]; i0 = I[y0]
            ytd = [(C.iat[i, CI[t]] / C.iat[i0, CI[t]] - 1, CI[t]) for t in NUC if ok.iat[i, CI[t]] and not np.isnan(C.iat[i0, CI[t]])]
            ex_i = I[idx[idx >= pd.Timestamp(d.year + 1, 1, 13)][0]] if (idx >= pd.Timestamp(d.year + 1, 1, 13)).any() else len(idx) - 1
            buy_idea("yearend", [(j, P['yesize']) for _, j in sorted(ytd)[:3] if j not in held], ex_i)
        if "tg" in rules and d.month == 11:
            tgd = pd.Timestamp(d.year, 11, 1); tgd = tgd + pd.Timedelta(days=(3 - tgd.dayofweek) % 7 + 21)
            if d == tgd - pd.Timedelta(days=2):
                js = [CI[t] for t in NUC if ok.iat[i, CI[t]] and CI[t] not in held]
                buy_idea("tg", [(j, P['tgsize'] / len(js)) for j in js], i + 2)
        if "panic" in rules and spy.iloc[i] / spy.iloc[i - 1] - 1 <= P['pmkt']:
            hits = [(R.iat[i, j], j) for j, t in enumerate(COLS) if t in NUC and ok.iat[i, j] and R.iat[i, j] <= P['pstk'] and C.iat[i, j] / HI20.iat[i, j] - 1 <= P['phigh']]
            fill = [(C.iat[i, j] / HI20.iat[i, j] - 1, j) for j, t in enumerate(COLS) if t in REL and ok.iat[i, j] and R.iat[i, j] <= P['pstk'] and C.iat[i, j] / HI20.iat[i, j] - 1 <= P['phigh']]
            picks = [j for _, j in sorted(hits)] + [j for _, j in sorted(fill)]
            npan = sum(1 for p in pos if p['k'] == "panic")
            items = []
            for j in picks[:max(0, 3 - npan)]:
                if j in held:
                    continue
                vx = vix.iloc[i]; s = 1 if (vx < 25 or vx >= 40) else -1; s += 1 if R.iat[i, j] <= -0.08 else (-1 if R.iat[i, j] > -0.05 else 0)
                step = [10, 15, 25, 40, 50][max(0, min(4, 2 + s))] if above.iloc[i] else 10
                items.append((j, min(step, P['pcap']) / 100 * P['psize']))
            buy_idea("panic", items)
        if "sharp" in rules:
            ns = sum(1 for p in pos if p['k'] == "sharp")
            c1 = sorted([j for j, t in enumerate(COLS) if t in U and ok.iat[i, j] and r5.iat[i, j] <= P['sdrop'] and j not in held], key=lambda j: R.iat[i, j])
            c2 = sorted([j for j, t in enumerate(COLS) if t in TIER2 and ok.iat[i, j] and r5.iat[i, j] <= P['sdrop'] and j not in held], key=lambda j: R.iat[i, j])
            cl_ = c1 + c2
            ssz = lambda j: (0.15 if r5.iat[i, j] <= -0.20 else 0.10) * P['ssize']
            buy_idea("sharp", [(j, ssz(j)) for j in cl_[:max(0, SLOTS - ns)]])
            for j in cl_[max(0, SLOTS - ns):]:
                if j in held:
                    continue
                op = [(C.iat[i, p['j']] / p['e'] - 1, p) for p in pos if p['k'] == 'sharp' and p['i'] < i and not np.isnan(C.iat[i, p['j']])]
                op = [z for z in op if z[0] >= GMIN]
                if not op:
                    break
                g, p = max(op, key=lambda z: z[0])
                # with caps, swap only if the new lot can actually be bought (never sell a winner for nothing)
                if (earned or S.get("idea_cap") or S.get("cluster") or S.get("ovn")) and min(room("sharp", lotval(p)), val * ssz(j) * bk * (S["mult"][tier("sharp", i)] if (earned and S.get("tiermode") == "mult") else 1)) < 5:
                    break
                pxs = C.iat[i, p['j']]
                cash += p['q'] * pxs * (1 - cost / 2); attr["costs"] += p['q'] * pxs * cost / 2
                close_lot(p, pxs, i, TR, bets, cost); pos.remove(p)
                state['swaps'] = state.get('swaps', 0) + 1
                buy(j, ssz(j), "sharp")
        if "comeback" in rules and not above.iloc[i] and i > 0:
            nc = sum(1 for p in pos if p['k'] == "comeback")
            cands = [j for j, t in enumerate(COLS) if t in U and ok.iat[i, j] and j not in held and L.iat[i, j] / C.iat[i - 1, j] - 1 <= P['clow'] and C.iat[i, j] > C.iat[i - 1, j]]
            buy_idea("comeback", [(j, P['csize']) for j in cands[:max(0, 3 - nc)]])
        for k_, fn_ in (S.get("extra") or {}).items():
            # a rule under test (research/round165_catchup_sim.py): fn_(i, held) -> ([(j, frac)], exit index) or None;
            # bought at today's close, sold at the close of the exit index
            if k_ in rules:
                got = fn_(i, held)
                if got:
                    buy_idea(k_, got[0], got[1])
        ex = sum(lotval(p) for p in pos)
        pc = S.get("park_cap")
        state['parked'] = max(0.0, min(cash, pc * val - ex)) if pc is not None else cash
        expo.append(ex / val); parkf.append(state['parked'] / val if pabove.iloc[i] else 0.0)
    e = pd.Series(curve, index=days)
    return dict(e=e, expo=pd.Series(expo, index=days), park=pd.Series(parkf, index=days),
                gaps=pd.DataFrame(gaps, columns=['d', 'stocks', 'park']).set_index('d'),
                trades=pd.DataFrame(TR, columns=['rule', 'yr', 'ret', 'held', 'entry', 'exit', 'cost', 'tk']),
                buys=pd.DataFrame(buys, columns=['d', 'rule', 'tk', 'frac', 'tier']), tlog=tlog, rec=rec, recw=recw, swaps=state.get('swaps', 0),
                attr=attr, open_lots=[dict(k=p['k'], tk=COLS[p['j']], cost=p['cost'], value=p['q'] * (C.iat[I[days[-1]], p['j']]
                                      if not np.isnan(C.iat[I[days[-1]], p['j']]) else p['e'])) for p in pos])


def part_lot(p, q, px, i, TR, bets, cost):
    """Sell q of a lot's shares (the rest stays open): the sold part is its own trade; the bet stays open."""
    c_ = p['cost'] * q / p['q']
    TR.append((p['k'], idx[i].year, px * (1 - cost / 2) / (p['e'] * (1 + cost / 2)) - 1, i - p['i'], idx[p['i']], idx[i], c_, COLS[p['j']]))
    b = bets[p['key']]
    b['pnl'] += q * px * (1 - cost / 2) - c_; b['last_i'] = max(b['last_i'], i)
    p['q'] -= q; p['cost'] -= c_


def close_lot(p, px, i, TR, bets, cost):
    TR.append((p['k'], idx[i].year, px * (1 - cost / 2) / (p['e'] * (1 + cost / 2)) - 1, i - p['i'], idx[p['i']], idx[i], p['cost'], COLS[p['j']]))
    b = bets[p['key']]
    b['pnl'] += p['q'] * px * (1 - cost / 2) - p['cost']; b['open'] -= 1; b['last_i'] = max(b['last_i'], i)


def cagr(x):
    return ((x.iloc[-1] / x.iloc[0]) ** (365.25 / (x.index[-1] - x.index[0]).days) - 1) * 100


def dd(x):
    return ((x / x.cummax() - 1).min()) * 100


def stats(res, a="2019-01-02", b="2026-11-30"):
    e = res['e']; w = e.loc[a:b]
    yr = w.resample("YE").last(); yr = pd.concat([pd.Series([w.iloc[0]], index=[w.index[0]]), yr]).pct_change().dropna() * 100
    j0, j1 = e.loc[:"2026-01-28"].iloc[-1], e.loc[:"2026-11-20"].iloc[-1]
    g = res['gaps'].loc[a:b]; tot = g.stocks + g.park
    ex = res['expo'].loc[a:b]; pk = res['park'].loc[a:b]
    n4 = res['gaps'].loc["2026-11-04"] if pd.Timestamp("2026-11-04") in res['gaps'].index else None
    worst = tot.idxmin()
    return dict(
        cagr_19_26=round(cagr(w), 1), worst_drop_19_26=round(dd(w), 1), end_from_1000=round(1000 * w.iloc[-1] / w.iloc[0]),
        cagr_19_22=round(cagr(w.loc[:"2022-12-31"]), 1), cagr_23_26=round(cagr(w.loc["2023-01-01":]), 1),
        yearly={str(k.year): round(v, 1) for k, v in yr.items()},
        jan28_to_nov20_2026=round((j1 / j0 - 1) * 100, 1), worst_drop_2026=round(dd(e.loc["2026-01-01":b]), 1),
        nov4_gap_stocks=round(n4.stocks * 100, 2) if n4 is not None else None,
        nov4_gap_parking=round(n4.park * 100, 2) if n4 is not None else None,
        nov4_day=round((e.loc["2026-11-04"] / e.loc[:"2026-11-03"].iloc[-1] - 1) * 100, 2),
        nov4_held_stock_pct=round(res['expo'].loc[:"2026-11-03"].iloc[-1] * 100, 1),
        worst_gap=dict(date=str(worst.date()), stocks=round(g.stocks[worst] * 100, 2), park=round(g.park[worst] * 100, 2)),
        worst_stock_gap=dict(date=str(g.stocks.idxmin().date()), pct=round(g.stocks.min() * 100, 2)),
        gaps_worse_than_5pct=int((tot < -0.05).sum()),
        stock_exposure=dict(avg=round(ex.mean() * 100, 1), max=round(ex.max() * 100, 1), days_over_60=int((ex > 0.6).sum()),
                            days_over_90=int((ex > 0.9).sum()), days=len(ex)),
        parked_in_sso_avg=round(pk.mean() * 100, 1),
        full_2016_26=dict(cagr=round(cagr(e), 1), worst_drop=round(dd(e), 1)),
        bets_2019_26={k: len([1 for fi, _ in v if idx[fi] >= pd.Timestamp(a)]) for k, v in res['rec'].items()},
        swaps=res['swaps'])


BASE = dict(tiers=False, gapfix=True, n_earn=8, hit=0.5, n_proven=20, t_proven=2.0, n_best=40, t_best=3.0, recent=8)
CAPS = dict(idea_cap=0.20, cluster=0.30, ovn=0.60)
EARN = dict(tiers=True, tiermode="mult", mult={0: 0.25, 1: 0.5, 2: 0.75, 3: 1.0}, start_tier=1, credit=False,
            n_earn=8, hit=0.5, n_proven=20, t_proven=2.0, n_best=40, t_best=3.0, recent=10, bad_hit=0.4)
PROPOSED = dict(BASE, **EARN, **CAPS)          # tiers graded on every signal (ext_rec = the uncapped run's record)
APPROVED = dict(PROPOSED, bars=BARS, start_tier=0, park_lev=1, park_cap=0.80)   # Faudel, Dec 1 3:32 AM
SIM_TO_LIVE = {"panic": "panic_rebound", "sharp": "sharp_drop", "comeback": "comeback", "fear": "fear_fade", "ai": "ai_power",
               "yearend": "year_end", "tg": "thanksgiving"}
VARIANTS = [
    ("today (as the simulator had it: stops fill at the stop even on a gap)", dict(BASE, gapfix=False)),
    ("today's sizes", dict(BASE)),
    ("cap only: 20% per idea", dict(BASE, idea_cap=0.20)),
    ("cap only: same-week rebound buys 30% together", dict(BASE, cluster=0.30)),
    ("cap only: single stocks 60% overnight", dict(BASE, ovn=0.60)),
    ("caps 20/30/60, no tiers", dict(BASE, **CAPS)),
    ("caps 25/40/75, no tiers", dict(BASE, idea_cap=0.25, cluster=0.40, ovn=0.75)),
    ("PROPOSED: tiers (tested rules start at 1/2) + caps 20/30/60", dict(PROPOSED)),
    ("PROPOSED with caps 25/40/75", dict(PROPOSED, idea_cap=0.25, cluster=0.40, ovn=0.75)),
    ("PROPOSED, strict start (1/4)", dict(PROPOSED, start_tier=0)),
    ("PROPOSED, research credit as a floor (3/4)", dict(PROPOSED, start_tier=2, credit=True)),
    ("PROPOSED + stocks and S&P fund together at most 70% overnight", dict(PROPOSED, park_cap=0.70)),
    ("PROPOSED + stocks and S&P fund together at most 80% overnight", dict(PROPOSED, park_cap=0.80)),
    ("PROPOSED + park in the 1x S&P fund instead of 2x", dict(PROPOSED, park_lev=1)),
    ("today's sizes + park in the 1x S&P fund instead of 2x", dict(BASE, park_lev=1)),
    ("APPROVED: luck-bar tiers + caps 20/30/60 + 1x fund, stocks and fund at most 80% overnight", dict(APPROVED)),
    ("approved but stocks and fund at most 90%", dict(APPROVED, park_cap=0.90)),
    ("approved but stocks and fund at most 70%", dict(APPROVED, park_cap=0.70)),
    ("approved but the 2x fund, uncounted", dict(APPROVED, park_lev=2, park_cap=None)),
]
STRESS = ["today's sizes", "PROPOSED: tiers (tested rules start at 1/2) + caps 20/30/60",
          "APPROVED: luck-bar tiers + caps 20/30/60 + 1x fund, stocks and fund at most 80% overnight",
          "PROPOSED + stocks and S&P fund together at most 70% overnight", "PROPOSED + park in the 1x S&P fund instead of 2x"]


def starting_tiers(rec):
    """each tested rule's record on the official 2016-26 history (one bet per rule per week, every signal) -> tier"""
    rows = {}
    for k, v in rec.items():
        a = np.array([x for _, x in v]); n = len(a)
        m = a.mean(); sd = a.std(ddof=1); t = m / (sd / np.sqrt(n)); hit = (a > 0).mean(); last = a[-10:]
        tr = 0; b = BARS[k]
        if n >= EARN["n_earn"] and m > 0 and hit >= EARN["hit"] and t >= b:
            tr = 1
            if n >= EARN["n_proven"]:
                tr = 2
                if n >= EARN["n_best"] and t >= max(EARN["t_best"], b):
                    tr = 3
        if len(last) >= EARN["recent"] and last.mean() < 0 and (last > 0).mean() < EARN["bad_hit"]:
            tr = max(0, tr - 1)
        rows[k] = dict(bets=n, avg_pct=round(m * 100, 2), won_pct=round(hit * 100), t=round(t, 2), bar=float(BARS[k]), family=FAMILY[k], last10_avg_pct=round(last.mean() * 100, 2),
                       last10_won=int((last > 0).sum()), tier=TIERNAME[tr], share_of_tested_size=EARN["mult"][tr])
    return rows


if __name__ == "__main__":
    start = str(max(pd.Timestamp("2016-01-01"), sma.first_valid_index()).date())
    out = {"written": time.strftime("%Y-%m-%d %H:%M"), "start": start, "quoted": "2019-01-02 to 2026-11-30, rebased to $1,000",
           "data": "official (round64_data_official.py); T-bills earn 0 here (DGS3MO not in data/daily yet)",
           "proposed": {k: v for k, v in PROPOSED.items()}, "runs": {}, "stress": {}}
    keep = {}
    for extra in (0.0, 0.01, 0.02):
        base = run(start, dict(BASE, _used={}), cost=0.002 + extra)
        for name, S in VARIANTS:
            if extra and name not in STRESS:
                continue
            t0 = time.time()
            res = base if (name == "today's sizes") else run(start, dict(S, _used={}, ext_rec=base['rec'] if S.get("tiers") else None), cost=0.002 + extra)
            st = stats(res)
            st["tier_path"] = res['tlog'] if S.get("tiers") else None
            (out["runs"] if not extra else out["stress"].setdefault(f"edge {extra * 100:.0f} point(s) weaker per trade", {}))[name] = st
            if not extra:
                keep[name] = res
            print(f"-{extra * 100:.0f}pt {name[:62]:62s} {st['cagr_19_26']:5.1f}%/yr worst {st['worst_drop_19_26']:6.1f}% | 19-22 {st['cagr_19_22']:5.1f} 23-26 {st['cagr_23_26']:5.1f} "
                  f"| Jan28-Nov20 {st['jan28_to_nov20_2026']:+6.1f}% 2026 worst {st['worst_drop_2026']:6.1f}% | Nov4 {st['nov4_gap_stocks']:+.2f}% | gaps>5% {st['gaps_worse_than_5pct']} "
                  f"| stocks avg {st['stock_exposure']['avg']:.0f}% max {st['stock_exposure']['max']:.0f}% | {time.time() - t0:.0f}s", flush=True)
        if not extra:
            out["starting_tiers"] = starting_tiers(base['rec'])
            out["bars"] = {k: float(v) for k, v in BARS.items()}; out["trials"] = TRIALS
            # the live bot's history record (sizing.py): every signal on official prices, one bet per rule per ISO week
            json.dump({"written": time.strftime("%Y-%m-%d %H:%M"), "source": "research/earned_sizing.py (today's sizes run, official prices, "
                       "0.2% round trip; a bet = one rule's buys in one ISO week, graded when its last lot closed)", "start": start,
                       "bets": {SIM_TO_LIVE[k]: [{"week": w, "closed": c, "ret": r} for w, c, r in v] for k, v in base['recw'].items()}},
                      open(os.path.join(ROOT, "research", "earned_records.json"), "w"), indent=0)
            for nm in ("today's sizes", "PROPOSED: tiers (tested rules start at 1/2) + caps 20/30/60"):
                tr = keep[nm]['trades']; w = tr[(tr.exit >= "2026-01-29") & (tr.exit <= "2026-11-20")]
                e = keep[nm]['e']; a0, a1 = e.loc[:"2026-01-28"].iloc[-1], e.loc[:"2026-11-20"].iloc[-1]
                out["runs"][nm]["slide_2026"] = dict(account_jan28=round(a0), account_nov20=round(a1),
                                                     trade_pnl_by_rule={k: round(v) for k, v in (w.ret * w.cost).groupby(w.rule).sum().items()},
                                                     parking_and_rest=round(a1 - a0 - (w.ret * w.cost).sum()))
    if os.environ.get("COLD") == "1":
        base = run("2019-01-02", dict(BASE, _used={}))
        res = run("2019-01-02", dict(PROPOSED, _used={}, ext_rec=base['rec'])); st = stats(res); st["tier_path"] = res['tlog']
        out["runs"]["PROPOSED, cold start (every record empty on 2019-01-02)"] = st
        print("cold start", st['cagr_19_26'], st['worst_drop_19_26'], st['jan28_to_nov20_2026'], flush=True)
    pd.to_pickle(keep, "/tmp/earned_runs.pkl")
    json.dump(out, open(os.path.join(ROOT, "research", "earned_sizing.json"), "w"), indent=1, default=str)
