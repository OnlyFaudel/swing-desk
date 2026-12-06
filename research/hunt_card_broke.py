"""Hunter, Dec 5 2026: failure_pattern-4426e101d5 ("37 failures in 4 weeks: card_broke|rising/panicky").

Reads only: memory/failures.json, memory/playbook_cards.json, the bot's event files (discovery._events) and the official
daily prices (officialdaily, data/daily). Writes nothing but its printout. Not a trading rule: it measures the grading
rule in playbook.check ("a card broke when the 5-day move has the other sign and is 3+ points from the card's median").

Questions:
 A. the 95 logged breaks: how many separate stock-weeks, and did they point the way the group went (the Improver's claim)?
 B. old rule (raw move) and new rule (move vs the group, Dec 5) on every graded event since 2016: break rates by year.
 C. base rate: the same rule on EVERY trading day of the same stock (no news needed). If a day with the card's news
    "breaks" no more or less often than any day, the break flag says how much the stock swings, not that a card failed.
 D. what is left under the new rule in the last 28 days.
Run: python3 research/hunt_card_broke.py   (after python3 datarepo.py link ../swing-desk-data)
"""
import os, sys, json, collections, datetime as dt
sys.path.insert(0, os.getcwd())
os.environ.setdefault("DESK_MOCK", "1")
import numpy as np, pandas as pd
import officialdaily, playbook, discovery

CORE = ["CCJ", "NXE", "UEC", "DNN", "UUUU", "LEU", "BWXT", "CEG", "VST", "TLN"]
cards = json.load(open("memory/playbook_cards.json"))["cards"]
F = [x for x in json.load(open("memory/failures.json"))["items"] if x["kind"] == "card_broke"]

ret = officialdaily.load(CORE, "2016-01-01", None, "ret")
close = (1 + ret.fillna(0)).cumprod().where(ret.notna())
basket = (1 + ret.mean(axis=1).fillna(0)).cumprod()
f5 = close.shift(-5) / close - 1            # close of day d to close 5 sessions later, as desk_memory.fill does (after the first day)
b5 = basket.shift(-5) / basket - 1
x5 = f5.sub(b5, axis=0) * 100
f5 = f5 * 100
days = close.index


def at(frame, t, d):
    i = days.searchsorted(pd.Timestamp(d))
    if i >= len(days) or t not in frame:
        return None
    v = frame[t].iloc[i]
    return None if pd.isna(v) else float(v)


def broke(exp, act):
    return not (np.sign(exp) == np.sign(act) or abs(act - exp) < 3)


# ---------------------------------------------------------------- A
print("A. the 95 logged breaks")
pairs = collections.Counter((x["tickers"][0], x["day"]) for x in F)
weeks = {(t, dt.date.fromisoformat(d).isocalendar()[:2]) for t, d in pairs}
print(f"  lines {len(F)}, separate stock-days {len(pairs)}, separate stock-weeks {len(weeks)}, event days {len({d for _, d in pairs})}")
same = tot = 0
miss_raw, miss_x = [], []
for x in F:
    t, d = x["tickers"][0], x["day"]
    r, g, xx = at(f5, t, d), None, at(x5, t, d)
    i = days.searchsorted(pd.Timestamp(d))
    if i < len(days) and not pd.isna(b5.iloc[i]):
        g = float(b5.iloc[i]) * 100
    if r is None or g is None:
        continue
    tot += 1
    same += np.sign(r) == np.sign(g)
    exp = float(x["expected"].split(" over 5 days")[0].split()[-1].rstrip("%"))
    miss_raw.append(abs(r - exp)); miss_x.append(abs(xx - exp))
print(f"  official prices: {same} of {tot} moved the way the 10-name basket moved over the same 5 sessions; "
      f"average miss raw {np.mean(miss_raw):.1f} points, vs the basket {np.mean(miss_x):.1f}")
by_log = collections.Counter(x["at"][:10] for x in F)
print("  logged on:", dict(sorted(by_log.items())))
cond = collections.Counter(("%s/%s" % (x["cond"].get("uranium"), x["cond"].get("market"))) if x["cond"] else "no reading" for x in F)
print("  conditions tag of the event day:", dict(cond))
print("  by event day:", dict(sorted(collections.Counter(x["day"] for x in F).items())))
n_cards_per = collections.Counter(pairs.values())
print("  lines per stock-day:", dict(sorted(n_cards_per.items())))

# ---------------------------------------------------------------- B
print("\nB. old and new rule on every graded event since 2016 (current cards, so in-sample medians)")
ev = [e for e in discovery._events() if e.get("r5") is not None and e.get("ticker") in CORE and (e.get("date") or "") >= "2016-01-01"]
rows = []
for e in ev:
    for cid in playbook._cards_for(e):
        s = ((cards.get(cid) or {}).get("stocks") or {}).get(e["ticker"])
        if not s or not s["moves"].get("r5") or s["n"] < 5:
            continue
        exp_r = s["moves"]["r5"]["median"]
        xm = s["moves"].get("x5") or {}
        exp_x = xm["median"] if xm.get("n", 0) >= 5 and xm.get("median") is not None else exp_r
        rows.append({"card": cid, "t": e["ticker"], "date": e["date"][:10], "r5": e["r5"], "x5": e.get("x5"), "exp_r": exp_r, "exp_x": exp_x,
                     "old": broke(exp_r, e["r5"]), "new": broke(exp_x, e["x5"]) if e.get("x5") is not None else broke(exp_r, e["r5"]),
                     "has_x": e.get("x5") is not None, "title": (e.get("title") or "")[:90], "type": e.get("type")})
R = pd.DataFrame(rows)
R["year"] = R["date"].str[:4]
print(f"  graded card-events {len(R)} ({R['has_x'].sum()} with a vs-the-group reading); break rate old {R['old'].mean():.1%}, new {R['new'].mean():.1%}")
print("  card medians: |raw median| under 1 point in %.0f%% of graded card-events, |vs-group median| under 1 point in %.0f%%"
      % (100 * (R["exp_r"].abs() < 1).mean(), 100 * (R["exp_x"].abs() < 1).mean()))
y = R.groupby("year").agg(n=("old", "size"), old=("old", "mean"), new=("new", "mean"))
print(y.round(3).to_string())

# ---------------------------------------------------------------- C
print("\nC. base rate: the same rule on every trading day of the stock (no news), per card-stock pair, weighted as the events are")
base_old, base_new, w = [], [], []
per_card = collections.defaultdict(lambda: [0, 0.0, 0.0, 0, 0])  # n, sum base_old, sum base_new, breaks old, breaks new
for (cid, t), g in R.groupby(["card", "t"]):
    er, ex = g["exp_r"].iloc[0], g["exp_x"].iloc[0]
    fr, fx = f5[t].dropna(), x5[t].dropna()
    bo = float(((np.sign(fr) != np.sign(er)) & ((fr - er).abs() >= 3)).mean())
    bn = float(((np.sign(fx) != np.sign(ex)) & ((fx - ex).abs() >= 3)).mean())
    base_old.append(bo); base_new.append(bn); w.append(len(g))
    pc = per_card[cid]
    pc[0] += len(g); pc[1] += bo * len(g); pc[2] += bn * len(g); pc[3] += int(g["old"].sum()); pc[4] += int(g["new"].sum())
w = np.array(w)
print(f"  any-day break rate: old rule {np.average(base_old, weights=w):.1%}, new rule {np.average(base_new, weights=w):.1%}"
      f"   (events: old {R['old'].mean():.1%}, new {R['new'].mean():.1%})")
print("  per card (events n, event break rate new, any-day rate new, difference):")
out = []
for cid, (n, so, sn, ko, kn) in per_card.items():
    out.append((cid, n, kn / n, sn / n, kn / n - sn / n, ko / n, so / n))
for cid, n, a, b, d, ao, bo in sorted(out, key=lambda r: -r[1]):
    print(f"   {cid:26s} n {n:5d}  new: events {a:5.1%} any day {b:5.1%} diff {d:+5.1%} | old: events {ao:5.1%} any day {bo:5.1%}")
# is the event break rate different from the any-day rate? one number per day (events on the same day averaged), t on the day means
Rx = R[R["has_x"]].copy()
key = {(cid, t): bn for ((cid, t), _), bn in zip(R.groupby(["card", "t"]), base_new)}
Rx["base"] = [key[(c, t)] for c, t in zip(Rx["card"], Rx["t"])]
Rx["excess"] = Rx["new"].astype(float) - Rx["base"]
for name, sub in (("2016-20", Rx[Rx["date"] < "2021-01-01"]), ("2021-26", Rx[Rx["date"] >= "2021-01-01"]), ("all", Rx)):
    dm = sub.groupby("date")["excess"].mean()
    tstat = dm.mean() / (dm.std(ddof=1) / np.sqrt(len(dm))) if len(dm) > 2 else float("nan")
    print(f"  {name}: events {len(sub)}, days {len(dm)}, break rate minus any-day rate {dm.mean():+.1%} a day, t {tstat:+.2f}")

# ---------------------------------------------------------------- D
print("\nD. the last 28 days (events dated Nov 7 on) under each rule")
L = R[R["date"] >= "2026-11-07"]
print(f"  graded card-events {len(L)}: old rule breaks {int(L['old'].sum())} ({L['old'].mean():.0%}), new rule {int(L['new'].sum())} ({L['new'].mean():.0%}); "
      f"any-day rate for the same pairs: old {np.mean([key_o for key_o in [dict(((c, t), b) for ((c, t), _), b in zip(R.groupby(['card', 't']), base_old))[(c, t)] for c, t in zip(L['card'], L['t'])]]):.0%}, "
      f"new {np.mean([key[(c, t)] for c, t in zip(L['card'], L['t'])]):.0%}")
Ln = L[L["new"]]
print("  new-rule breaks by stock:", dict(collections.Counter(Ln["t"])))
print("  new-rule breaks by card:", dict(collections.Counter(Ln["card"])))
print("  separate stock-days among them:", len({(a, b) for a, b in zip(Ln["t"], Ln["date"])}))
sd = L.drop_duplicates(["t", "date"])
print(f"  as separate stock-days: {len(sd)} graded; vs-the-group move beyond 3 points either way: {(sd['x5'].abs() >= 3).mean():.0%}")
allx = pd.concat([x5[t].dropna() for t in CORE])
print(f"  any day since 2016, all 10 names: vs-the-group 5-day move beyond 3 points {(allx.abs() >= 3).mean():.0%}; "
      f"raw beyond 3 points {(pd.concat([f5[t].dropna() for t in CORE]).abs() >= 3).mean():.0%}")
for _, r in Ln.sort_values(["t", "date"]).iterrows():
    print(f"   {r['date']} {r['t']:5s} {r['card']:18s} exp {r['exp_x']:+5.1f} got {r['x5']:+6.1f} (raw {r['r5']:+6.1f}) | {r['title'][:70]}")

# how often is the headline about another company? rough keyword check on the last-28-day graded rows
NAMES = {"CCJ": "cameco|ccj|westinghouse", "NXE": "nexgen|nxe|rook", "UEC": "uranium energy|uec", "DNN": "denison|dnn|wheeler",
         "UUUU": "energy fuels|uuuu|white mesa", "LEU": "centrus|leu\\b|piketon", "BWXT": "bwx|bwxt", "CEG": "constellation|ceg|crane|three mile",
         "VST": "vistra|vst|comanche", "TLN": "talen|tln|susquehanna"}
import re
Lt = L.drop_duplicates(["t", "date", "title"])
named = sum(bool(re.search(NAMES[t], ti, re.I)) for t, ti in zip(Lt["t"], Lt["title"]))
print(f"\n  headlines graded in the last 28 days: {len(Lt)}; naming the stock's own company (keyword check): {named} ({named / max(1, len(Lt)):.0%})")
print("  event types behind them:", dict(collections.Counter(Lt["type"]).most_common(8)))

# ---------------------------------------------------------------- E
print("\nE. does a card's median call the direction of the NEXT example? (median of earlier examples only, 5+ of them; move vs the group)")
Rs = R[R["has_x"]].sort_values("date")
hits = []
for (cid, t), g in Rs.groupby(["card", "t"]):
    g = g.drop_duplicates("date")
    xs, ds = g["x5"].tolist(), g["date"].tolist()
    for i in range(5, len(xs)):
        prior = [v for v, d0 in zip(xs[:i], ds[:i]) if (pd.Timestamp(ds[i]) - pd.Timestamp(d0)).days >= 10]  # earlier examples whose 5 sessions were over
        if len(prior) < 5:
            continue
        m = float(np.median(prior))
        if m == 0 or xs[i] == 0:
            continue
        hits.append({"card": cid, "t": t, "date": ds[i], "med": m, "hit": float(np.sign(m) == np.sign(xs[i])), "gain": float(np.sign(m) * xs[i]), "big": abs(m) >= 1})
H = pd.DataFrame(hits)
for label, sub in (("all medians", H), ("|median| 1 point or more", H[H["big"]]), ("|median| 2 points or more", H[H["med"].abs() >= 2])):
    for name, s2 in (("2016-20", sub[sub["date"] < "2021-01-01"]), ("2021-26", sub[sub["date"] >= "2021-01-01"])):
        dm = s2.groupby("date").agg(hit=("hit", "mean"), gain=("gain", "mean"))
        if len(dm) < 3:
            print(f"  {label}, {name}: {len(s2)} examples (too few)"); continue
        th = (dm["hit"].mean() - 0.5) / (dm["hit"].std(ddof=1) / np.sqrt(len(dm)))
        tg = dm["gain"].mean() / (dm["gain"].std(ddof=1) / np.sqrt(len(dm)))
        print(f"  {label}, {name}: {len(s2)} examples on {len(dm)} days; right side {dm['hit'].mean():.1%} (t {th:+.2f} against 50%); "
              f"move in the card's direction {dm['gain'].mean():+.2f} points vs the group (t {tg:+.2f}), before costs")

# ---------------------------------------------------------------- F
print("\nF. checks")
# the bot's own x5 against the official one computed here (same definition: after the first day, minus the 10-name basket)
cmp_ = []
for _, r in R.drop_duplicates(["t", "date"]).iterrows():
    o = at(x5, r["t"], r["date"]); orr = at(f5, r["t"], r["date"])
    if o is not None and r["x5"] is not None:
        cmp_.append((r["x5"], o, r["r5"], orr, r["date"]))
C = pd.DataFrame(cmp_, columns=["bot_x5", "off_x5", "bot_r5", "off_r5", "date"])
print(f"  stock-days compared {len(C)}: r5 bot vs official corr {C['bot_r5'].corr(C['off_r5']):.3f}, median abs gap {(C['bot_r5'] - C['off_r5']).abs().median():.2f}; "
      f"x5 corr {C['bot_x5'].corr(C['off_x5']):.3f}, median abs gap {(C['bot_x5'] - C['off_x5']).abs().median():.2f}, gap over 3 points in {((C['bot_x5'] - C['off_x5']).abs() > 3).mean():.1%}")
Cl = C[C["date"] >= "2026-11-07"]
print(f"  last 28 days: {len(Cl)} stock-days, x5 median abs gap {(Cl['bot_x5'] - Cl['off_x5']).abs().median():.2f}, gap over 3 points in {((Cl['bot_x5'] - Cl['off_x5']).abs() > 3).mean():.1%}")
# new rule regraded with official numbers, last 28 days
Lo = L.copy()
Lo["ox"] = [at(x5, t, d) for t, d in zip(Lo["t"], Lo["date"])]
Lo = Lo[Lo["ox"].notna()]
Lo["new_off"] = [broke(e, a) for e, a in zip(Lo["exp_x"], Lo["ox"])]
print(f"  last 28 days regraded on official vs-the-group moves: {int(Lo['new_off'].sum())} breaks of {len(Lo)} ({Lo['new_off'].mean():.0%})")
# headlines that name the stock's own company vs the rest (keyword check), whole record, new rule
R["own"] = [bool(re.search(NAMES[t], ti, re.I)) for t, ti in zip(R["t"], R["title"])]
for own, g in R.groupby("own"):
    print(f"  headline names the company: {own}: {len(g)} card-events, new-rule break rate {g['new'].mean():.1%}, share of |x5| 3+ points {(g['x5'].abs() >= 3).mean():.1%}")
print("  share of graded card-events whose headline names the company, by card:")
print("   " + "; ".join(f"{c} {v:.0%}" for c, v in R.groupby("card")["own"].mean().sort_values().items()))
