"""Round 178 (weekly research, Dec 19 2026): the turn-of-the-month effect, a family never tested on the desk.

Idea (Ariel 1987; Lakonishok & Smidt 1988; McConnell & Xu 2008; Etula, Rinne, Suominen & Vaittinen 2020 "Dash for
Cash"): pension, payroll and fund money arrives around month end, so stocks earn most of their return from the last
trading day of a month through the first three of the next, and are weak in the days just before (funds raising cash
to pay out). Rule: hold the basket only in the window, park otherwise. Calendar only, known years ahead: no look-ahead.

Windows (trading days; -1 = the month's last session, +1 = the next month's first):
  W1 -1..+3 (buy the close of -2, sell the close of +3), W2 -1..+2, W3 -3..+3, W4 +1..+3, W5 -6..-2 ("dash for cash"
  weakness, an avoid rule: the edge would be NEGATIVE).
Universes: core 10 (CCJ NXE UEC DNN UUUU LEU BWXT CEG VST TLN), ours (core + config related_universe), and the wide
set (every other stock in data/daily, price > $3 and 20-day dollar volume > $5M at the entry close) as the
independent check, plus SPY itself.
Measures, each window is one observation (returns clustered by window; the window's days share one shock):
  timing  = mean daily return inside the window minus mean daily return on the month's other days (same stocks): the
            edge over holding the field (CLAUDE.md "skill is an edge over holding the field"), t across months.
  vs SPY  = basket window return minus SPY's, after 0.2% round-trip cost.
  trade   = basket window return after 0.2% cost (what the account sees vs parked cash).
Halves 2016-20 and 2021-26 (official Alpaca daily since 2016; nothing earlier). Bar: sqrt(2 ln n) for n trials.
Output: research/round178_turn_of_month.json
"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
import officialdaily as od

COST = 0.002
CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
REL = json.load(open(os.path.join(HERE, "..", "config.json")))["panic_rebound"]["related_universe"]
OURS = list(dict.fromkeys(CORE + REL))
ret = od.load(None, "2016-01-01", None, "ret")
close = od.load(None, "2016-01-01", None, "close")
vol = od.load(None, "2016-01-01", None, "volume").reindex(close.index)
ret = ret[[c for c in ret.columns if c not in od.MACRO]]
ret = ret.mask(ret.abs() > 0.6)          # a split the adjuster missed is not a move
days = ret.index[ret["SPY"].notna()]
ret = ret.reindex(days); close = close.reindex(days); vol = vol.reindex(days)
ok = (close > 3) & ((close * vol).rolling(20).mean() > 5e6)
WIDE = [c for c in ret.columns if c not in OURS and c != "SPY" and not c.startswith("^")]

# position of each session relative to month end
s = pd.Series(np.arange(len(days)), index=days)
mk = days.to_period("M")
last_i = s.groupby(mk).max()            # index of the last session of each month
pos_rows = []
for m, li in last_i.items():
    pos_rows.append((m, li))
WINDOWS = {"W1 -1..+3": (-1, 3), "W2 -1..+2": (-1, 2), "W3 -3..+3": (-3, 3), "W4 +1..+3": (1, 3), "W5 -6..-2": (-6, -2)}


def rel_index(li, k):
    """session index for relative position k around the month end whose last session is li (k=-1 -> li, +1 -> li+1)"""
    return li + (k + 1 if k < 0 else k)


def basket_daily(names, entry_i):
    """equal-weight basket of the names tradable at the entry close (fixed membership through the window)"""
    cols = [c for c in names if c in ret.columns and bool(ok.iat[entry_i, ret.columns.get_loc(c)])]
    return cols


rows = []
for m, li in pos_rows:
    for wn, (a, b) in WINDOWS.items():
        i0, i1 = rel_index(li, a), rel_index(li, b)     # first and last session held
        e = i0 - 1                                       # buy at this close
        if e < 25 or i1 >= len(days):
            continue
        # the month's other days: from +4 of the previous month end to -7 of this one (outside every window)
        prev = last_i.get(m - 1)
        if prev is None:
            continue
        o0, o1 = rel_index(prev, 4), rel_index(li, -7)
        if o1 - o0 < 5:
            continue
        for un, names in (("core10", CORE), ("ours", OURS), ("wide", WIDE), ("SPY", ["SPY"])):
            cols = ["SPY"] if un == "SPY" else basket_daily(names, e)
            if len(cols) < (1 if un == "SPY" else 3):
                continue
            R = ret.iloc[i0:i1 + 1][cols]
            win = ((1 + R.fillna(0)).prod() - 1).mean()                 # buy-and-hold each name, equal dollars
            spyw = (1 + ret["SPY"].iloc[i0:i1 + 1]).prod() - 1
            din = R.mean(axis=1).mean()
            dout = ret.iloc[o0:o1 + 1][cols].mean(axis=1).mean()
            rows.append(dict(month=str(m), date=str(days[e].date()), year=days[e].year, w=wn, u=un, n=len(cols),
                             trade=win - COST, vs_spy=win - spyw - (COST if un != "SPY" else 0),
                             timing=din - dout, raw=win))
df = pd.DataFrame(rows)
df["half"] = np.where(df.year <= 2020, "2016-20", "2021-26")


def tstat(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    return (x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 2 and x.std() > 0 else np.nan


out = {}
cells = df.groupby(["w", "u"])
NTRIALS = len(WINDOWS) * 3          # 5 windows x 3 stock universes (SPY is the reference, not a trial)
BAR = round(float(np.sqrt(2 * np.log(NTRIALS))), 2)
print(f"trials {NTRIALS}, bar t {BAR}")
print(f"{'window':11s} {'univ':6s} | {'half':7s} {'n':>3s} {'timing bp/d':>11s} {'t':>5s} | {'vsSPY%':>7s} {'t':>5s} | {'trade%':>7s} {'t':>5s} {'won':>4s}")
for (wn, un), g in cells:
    for h, gh in list(g.groupby("half")) + [("all", g)]:
        r = dict(n=int(len(gh)), timing_bp=round(gh.timing.mean() * 1e4, 1), t_timing=round(tstat(gh.timing), 2),
                 vs_spy=round(gh.vs_spy.mean() * 100, 3), t_vs_spy=round(tstat(gh.vs_spy), 2),
                 trade=round(gh.trade.mean() * 100, 3), t_trade=round(tstat(gh.trade), 2),
                 won=round(float((gh.trade > 0).mean()) * 100, 0))
        out.setdefault(wn, {}).setdefault(un, {})[h] = r
        print(f"{wn:11s} {un:6s} | {h:7s} {r['n']:3d} {r['timing_bp']:11.1f} {r['t_timing']:5.2f} | {r['vs_spy']:7.3f} {r['t_vs_spy']:5.2f} | {r['trade']:7.3f} {r['t_trade']:5.2f} {r['won']:4.0f}")

# luck bar for the timing measure: the same 5-session block placed at every other spot of the month (core10, W1 length)
rng = np.random.default_rng(178)
core_daily = ret[CORE].where(ok[CORE].shift(1).fillna(False)).mean(axis=1)
blocks = []
for m, li in pos_rows:
    prev = last_i.get(m - 1)
    if prev is None or li + 4 >= len(days):
        continue
    for st in range(prev + 4, li - 6):
        blocks.append((m, core_daily.iloc[st:st + 5].mean()))
bk = pd.DataFrame(blocks, columns=["m", "r"])
w1 = df[(df.w == "W1 -1..+3") & (df.u == "core10")].copy()
w1["din"] = w1.timing  # already relative to the month's other days
pct = [float((bk.r < core_daily.iloc[rel_index(li, -1):rel_index(li, 3) + 1].mean()).mean()) for m, li in pos_rows
       if rel_index(li, 3) < len(days)]
print(f"W1 core10: the window beat {np.mean(pct) * 100:.0f}% of same-length blocks elsewhere in the months on average")
out["_luck"] = {"w1_core10_mean_percentile_vs_other_blocks": round(float(np.mean(pct)) * 100, 1)}
out["_meta"] = {"trials": NTRIALS, "bar_t": BAR, "cost_round_trip": COST, "core": CORE, "ours_n": len(OURS),
                "wide_n": len(WIDE), "first": str(df.date.min()), "last": str(df.date.max())}
json.dump(out, open(os.path.join(HERE, "round178_turn_of_month.json"), "w"), indent=1)


# ---------------------------------------------------------------- whole-account simulator (live settings)
# The rule only earns money for the account if it beats what the cash it takes would have made (parked in SSO above the
# S&P 200-day, T-bills below) and doesn't crowd out the live rules. Run with TOMSIM=1 after research/round64_data_official.py:
# the live simulator's source is read and a "tom" rule is added in memory (the file itself is not changed): buy the core 10
# (tradable, not already held) at the close of session -2, total size TOMSIZE of the account, sell at the close of +3 (W1).
# Placebo (TOMDAY=mid): the same 4-session hold placed mid-month (entry two sessions before the first session on/after the
# 15th): if the placebo moves the account as much, the change is the other rules' path shifting, not the month end.
if os.environ.get("TOMSIM") == "1":
    import subprocess
    src = open(os.path.join(HERE, "round64_darwin_sweep.py")).read()
    add = '''        if "tom" in rules and i+2<len(idx) and ((idx[i+1].month!=idx[i+2].month) if TOMDAY!="mid" else (idx[i+2].day>=15 and idx[i+1].day<15 and idx[i+1].month==idx[i+2].month)):
            js=[cols.index(t) for t in NUC if ok.iat[i,cols.index(t)] and cols.index(t) not in held]
            for j in js: buy(j,TOMSIZE/len(js),"tom",i+4)
        if "panic" in rules and spy.iloc[i]'''
    src = src.replace('        if "panic" in rules and spy.iloc[i]', add, 1)
    src = src.replace('p[\'k\'] in ("fear","ai","yearend","tg")', 'p[\'k\'] in ("fear","ai","yearend","tg","tom")', 1)
    src = src.replace('allr=tuple(r for r in ("panic","sharp","comeback","fear","ai","yearend","tg")',
                      'allr=tuple(r for r in ("panic","sharp","comeback","fear","ai","yearend","tg")+(("tom",) if TOMSIZE>0 else ())', 1)
    src = src.replace("import os\n", "import os\nTOMSIZE=float(os.environ.get('TOMSIZE','0')); TOMDAY=os.environ.get('TOMDAY','end')\n", 1)
    assert src.count('"tom"') >= 3
    p = os.path.join(HERE, "_r178_sim_tmp.py"); open(p, "w").write(src)
    for sz, where in (("0", "end"), ("0.15", "end"), ("0.30", "end"), ("0.15", "mid"), ("0.30", "mid")):
        env = dict(os.environ, WIDE="1", RES="0.1", SLOTSWAP="sharp", GMIN="0.06", TOMSIZE=sz, TOMDAY=where, TROUT=f"/tmp/claude-0/r178_tr_{sz}_{where}.pkl")
        o = subprocess.run([sys.executable, p], env=env, capture_output=True, text=True, cwd=HERE).stdout
        print(f"--- TOMSIZE {sz} {where}\n" + "\n".join(l for l in o.splitlines() if "QUAD" in l or "WITHOUT" in l or l.lstrip().startswith(("tom", "rule"))))
    os.remove(p)
