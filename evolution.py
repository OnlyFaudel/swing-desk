"""The weekly evolution report, added to the Saturday money post (Faudel, Nov 29 2026, #9): "what was born, what got benched,
what came back, each agent's record, what the bot learned about the sector, and what data it's hunting for."
"""
import datetime as dt
import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))


def _load(p, d):
    try:
        return json.load(open(os.path.join(ROOT, p)))
    except Exception:
        return d


def report(st, today=None):
    import agents, bench, datagaps, failures, hunt
    today = today or dt.date.today()
    cut = str(today - dt.timedelta(days=7))
    lines = []
    nr = st.get("news_radar") or {}
    born = [x["q"] for v in (nr.get("topics") or {}).values() for x in v if str(x.get("added", "")) >= cut]
    disc = _load("research/discoveries.json", {})
    new_pat = [s["event"] for s in disc.get("survivors", []) if str(s.get("last", "")) >= cut][:4]
    bw = bench.week(today)
    srcs = [s for s in hunt.results("sources") if str(s.get("found_at", "")) >= cut]
    lines.append("Born: " + (", ".join(filter(None, [f"{len(born)} new searches" if born else "",
                                                     f"{len(new_pat)} new patterns that hold up" if new_pat else "",
                                                     f"{len(bw['new_agent_versions'])} rewritten agents on trial" if bw["new_agent_versions"] else "",
                                                     f"{len(srcs)} data sources found" if srcs else ""])) or "nothing new this week") + ".")
    lines.append("Benched (still running on paper): " + (", ".join(bw["benched"][:6]) or "nothing") + ".")
    lines.append("Came back (passed on new data): " + (", ".join(bw["returned"][:6]) or "nothing") + f". Attempts so far: {bw['attempts_total']}.")
    tr = {k: v for k, v in (st.get("track") or {}).items() if v.get("calls", 0) >= 1}
    if tr:
        rows = sorted(tr.items(), key=lambda kv: -agents.weight(kv[1]))
        lines.append("Agents' records: " + "; ".join(f"{k} {agents.record_line(v)}" for k, v in rows[:8]) + ".")
    ans = [a for a in hunt.results("answers") if str(a.get("found_at", "")) >= cut]
    cards = _load("memory/playbook_cards.json", {}).get("cards") or {}
    thin = [c["name"] for c in cards.values() if c.get("thin")]
    learned = []
    if ans:
        learned.append(f"{len(ans)} open questions answered ("
                       + "; ".join(f"{str(a.get('question', ''))[:50]} -> {a.get('cause_kind', '?')}" for a in ans[:3]) + ")")
    if cards:
        learned.append(f"{len(cards)} playbook cards, {len(thin)} still thin")
    m = _load("memory/sector_map.json", {})
    if m:
        learned.append(f"sector map: {len(m.get('nodes', {}))} pieces, {len(m.get('edges', []))} links")
    lines.append("Learned about the sector: " + ("; ".join(learned) or "nothing new") + ".")
    gs = datagaps.summary()
    q = (st.get("hunt") or {})
    lines.append(f"Data hunt: {gs['gaps']} gaps logged ({', '.join(f'{v} {k}' for k, v in gs['by_status'].items())}); "
                 f"{q.get('open', 0)} questions waiting for the Hunter."
                 + (f" Waiting on you: {'; '.join(gs['waiting_on_faudel'][:3])}." if gs["waiting_on_faudel"] else ""))
    fs = failures.summary()
    if fs.get("last_28d"):
        lines.append("Failures (4 weeks): " + ", ".join(f"{v} {failures.KINDS.get(k, k)}" for k, v in fs["last_28d"].items())
                     + (". Biggest cluster: " + fs["top_clusters"][0]["what"] if fs.get("top_clusters") else "") + ".")
    sb = st.get("sidebyside") or {}
    if sb:
        if sb.get("streaks"):  # each group of calls moves on its own five clean trading days (yfshim.GROUPS)
            import yfshim
            lines.append("Off Yahoo: " + "; ".join(
                f"{yfshim.LABEL.get(g, g)} " + ("moved" if g in (sb.get("moved") or []) else f"{n} of 5 clean days")
                for g, n in sb["streaks"].items())
                + (f" (last: {'; '.join(sb.get('why', [])[:2])})" if sb.get("why") else "") + ".")
        else:
            lines.append(f"Off Yahoo: data comes from {sb.get('mode', 'compare')}; clean side-by-side days in a row: {sb.get('streak', 0)} of 5"
                         + (f" (last: {'; '.join(sb.get('why', [])[:2])})" if sb.get("why") else "") + ".")
    use = _load("research/hunt/usage.json", {})
    mins = 0
    for day, v in use.items():
        if day >= cut:
            for r in v.get("runs", []):
                try:
                    a, b = dt.datetime.fromisoformat(r["fired_at"][:19]), dt.datetime.fromisoformat(r["finished_at"][:19])
                    mins += max(0, (b - a).total_seconds() / 60)
                except Exception:
                    pass
    if mins:
        lines.append(f"Research chats this week: about {mins / 60:.1f} hours of runs on your Claude plan.")
    return lines
