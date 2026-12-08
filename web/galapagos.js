/* The Galápagos (islands.py). Tap "Patient Levels" in the top bar to flip the page to the lab, tap "Galápagos" to flip
   back. Dec 4 2026 redesign (Faudel's mockup): the AI islands are the Darwin part of the lab, so they sit on the left
   as cards (generation, last move); the code rules are small chips on the right; the Kraken sits between them and
   feeds Patient Levels. Below: AI generations (one row per slot), the selected island's card, the leaderboard against
   the S&P 500, the records to beat, the Kraken and today's events. Fog thins as an island's proof climbs toward the
   luck bar. Percentages and trades only: no prices.
   Dec 6 2026: every card shows the same thing, the island's lab record since the lab opened (return, with what sits in
   open positions and what closed trades made labelled apart). The founders have no lab book: their cards say so and
   keep their own experiment's numbers inside. The phase 2 gate card has a "Memory to spare" bar. */
(function(){
const G=S.galapagos||{islands:[]};
const IS=G.islands||[];
const BYID=Object.fromEntries(IS.map(x=>[x.id,x]));
const K=G.kraken||{};
const fmtP=(x,d=1)=>x==null||isNaN(x)?"—":(x>=0?"+":"−")+Math.abs(+x).toFixed(d)+"%";
const fmtPts=(x,d=1)=>x==null||isNaN(x)?"—":(x>=0?"+":"−")+Math.abs(+x).toFixed(d);
const cls=x=>x==null||isNaN(x)||Math.abs(x)<0.005?"":x>0?"pos":"neg";
const SLOT={news:"News",bottom_fisher:"Bottom-fishing",macro:"Macro",options_jackpot:"Options jackpot",momentum:"Momentum"};
const slotName=s=>SLOT[s]||String(s||"").replace(/_/g," ").replace(/^./,c=>c.toUpperCase());
const own=x=>String(x.name||x.id).split(" of ")[0];
// an AI island goes by its slot until it has named itself from its own trades (today they all carry the same first name)
const nick=x=>x.kind==="ai"&&x.slot?slotName(x.slot)+" AI":own(x);
const from=x=>{const p=String(x.name||"").split(" of "); return x.kind==="ai"?"generation "+(x.gen||1)+" of its slot":p.length>1?"of "+p.slice(1).join(" of "):""};
const proof=x=>x.t==null||!x.bar?0:Math.max(0,Math.min(1,x.t/x.bar));
const cleared=x=>x.fog===false&&x.t!=null&&x.bar&&x.t>=x.bar;
const kindC=x=>x.status==="benched"?"bench":x.kind==="ai"?"ai":x.kind==="founder"?"founder":"code";
const hhmm=s=>{const m=String(s||"").match(/(\d\d):(\d\d)$/); if(!m) return ""; const h=+m[1]; return (h%12||12)+":"+m[2]+(h<12?" AM":" PM")};
const noBook=x=>x.lab_book===false;
const statusPill=x=>x.status==="benched"?["Benched","pb"]:noBook(x)?["Founder","pm"]:x.status==="graduated"?["Graduated","pg"]:cleared(x)?["Cleared the bar","pg"]:x.new?["Born "+esc((x.born||"").slice(5)),"pn"]:["In fog","pf"];
const MON=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
const md=s=>{const m=String(s||"").match(/^\d{4}-(\d\d)-(\d\d)/); return m?MON[+m[1]-1]+" "+(+m[2]):""};
const AI=IS.filter(x=>x.kind==="ai"), CODE=IS.filter(x=>x.kind!=="ai"), LAB=IS.filter(x=>!noBook(x));
const aliveAI=AI.filter(x=>x.status!=="benched");
let sel=(aliveAI[0]||IS[0]||{}).id, sortKey="vs_since", sortDir=-1;

// The lab record, the same on every card: the return on its slice since the lab opened and its closed trades. What sits
// in open positions (valued at the latest prices) is labelled "open", apart from what closed trades made.
function trLine(x){
  if(noBook(x)) return "No lab book";
  const n=x.trades||0;
  if(x.open) return n?`${fmtP(x.open_pct)} open · ${fmtP(x.closed_pct)} in ${n} closed`:`${fmtP(x.open_pct??x.ret_pct)} open · 0 closed`;
  return `${fmtP(x.ret_pct)} · ${n} closed`}
function lastMove(x){const l=x.last; return l&&l.t?`Bought ${esc(l.t)}${l.at?" · "+esc(l.at.slice(5,10))+" "+hhmm(l.at):""}`:(x.open?`${x.open} open position${x.open===1?"":"s"}`:"No move yet")}

function gates(){
  const title={phase2:"Phase 2: code islands trade the lab account",ai:"AI islands trade the lab account",kraken:"The Kraken's first live pick"};
  return ["phase2","ai","kraken"].map(k=>{const g=(G.gates||{})[k]||{}, bars=(G.gate_bars||{})[k]||[];
    return `<div class="g2gate"><div class="g2gh"><b>${title[k]}</b><span class="g2pill ${g.open?"pg":"pf"}">${g.open?"Open":"Waiting"}</span></div>
      ${bars.map(b=>{const f=Math.max(0,Math.min(1,b.need?b.have/b.need:0)); return `<div class="g2bar"><div><span>${esc(b.label)}</span><b>${b.have} / ${b.need}${b.unit?" "+esc(b.unit):""}</b></div><i><u style="width:${(f*100).toFixed(0)}%" class="${f>=1?"full":""}"></u></i></div>`}).join("")}
      <p>${g.open?`Opened by itself on ${esc(g.since||"")}: ${esc(g.why||"")}`:esc(g.waiting_on||"not checked yet")}</p></div>`}).join("");
}

function map(){
  const dec=[...(K.taken||[]),...(K.passed||[])];
  const cnt=f=>{const d=dec.filter(r=>f(BYID[r.island]||{})); return [d.length,d.filter(r=>r.take).length]};
  const [aiN,aiT]=cnt(x=>x.kind==="ai"), [cN,cT]=cnt(x=>x.kind&&x.kind!=="ai");
  const q=(G.generations||{}).queued||[];
  const card=x=>{const p=proof(x), b=statusPill(x);
    return `<button type="button" class="g2isl ai ${kindC(x)} ${cleared(x)?"clr":""} ${x.id===sel?"sel":""}" data-id="${esc(x.id)}" style="--fog:${(0.78+0.22*p).toFixed(2)}" aria-label="${esc(nick(x))}, AI island, ${esc(b[0])}, open its card">
      <b>${esc(nick(x))}</b> <span class="gen">gen ${x.gen||1}</span><br><span>${trLine(x)}</span><br><span>${lastMove(x)}</span>${x.new||x.status!=="alive"?`<br><em class="g2pill ${b[1]}">${b[0]}</em>`:""}</button>`};
  const chip=x=>`<button type="button" class="g2isl chip ${kindC(x)} ${cleared(x)?"clr":""} ${x.id===sel?"sel":""}" data-id="${esc(x.id)}" style="--fog:${(0.78+0.22*proof(x)).toFixed(2)}" aria-label="${esc(nick(x))}, ${x.kind==="founder"?"founder":"code island"}, open its card"><b>${esc(nick(x))}</b><br><span>${trLine(x)}</span></button>`;
  return `<div class="g2map" role="group" aria-label="Map of the lab: AI islands, the Kraken, code islands">
    <div class="g2pan aip"><h3>AI islands · ${aliveAI.length}${(G.generations||{}).total?" of "+G.generations.total+" slots":""}</h3><div class="g2cards">${AI.filter(x=>x.status!=="benched").map(card).join("")}
      ${q.length?`<div class="g2isl ai queued"><b>Queued</b><br><span>${q.map(esc).join(" · ")}</span></div>`:""}</div></div>
    <div class="g2mid"><div class="g2flow"><span class="a">${aiN} AI signal${aiN===1?"":"s"}<br>${aiT} taken</span><span class="arr" aria-hidden="true">→</span></div>
      <button type="button" class="g2kr" data-kr="1" aria-label="The Kraken, open its panel"><svg aria-hidden="true" width="34" height="34" viewBox="0 0 34 34" fill="none" stroke="#C8BFFF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 16a8 8 0 0 1 16 0v2"/><path d="M9 16v2"/><path d="M9 18c0 4-3 4-3 8M13 19c0 5-2 5-2 9M17 19v9M21 19c0 5 2 5 2 9M25 18c0 4 3 4 3 8"/><circle cx="14" cy="14" r="1.2" fill="#C8BFFF"/><circle cx="20" cy="14" r="1.2" fill="#C8BFFF"/></svg><b>The Kraken</b><span>${(G.gates||{}).kraken&&G.gates.kraken.open?"live":"in shadow"} · ${K.shadow_sessions??0} sessions</span></button>
      <div class="g2flow r"><span class="arr" aria-hidden="true">←</span><span>${cN} code signal${cN===1?"":"s"}<br>${cT} taken</span></div>
      <div class="g2down" aria-hidden="true">⇣</div>
      <div class="g2pl"><b>Patient Levels</b><span>main book · ${K.live_bets??0} Kraken pick${(K.live_bets??0)===1?"":"s"}</span></div></div>
    <div class="g2pan codep"><h3>Code islands · ${CODE.filter(x=>!noBook(x)).length}${CODE.some(noBook)?` · founders · ${CODE.filter(noBook).length}`:""}</h3><div class="g2chips">${CODE.map(chip).join("")}</div><p>Fixed rules and their tweaks: judged on 10 years of history first, then live. Founders are the older experiments they descend from; those keep their own records outside the lab.</p></div>
    <p class="g2leg"><i class="d ai"></i>AI<i class="d code"></i>code rule<i class="d founder"></i>founder<i class="d ring"></i>cleared the luck bar · Fog thins as an island's proof climbs toward the bar. Tap any island for its card.</p></div>`;
}

function generations(){
  const g=G.generations||{slots:[]};
  const res=x=>`Started ${esc(md(x.born))} · ${trLine(x)}`;
  const end=x=>x.status==="benched"?esc(x.ended||"Benched"):lastMove(x);
  const chipG=(id,i)=>{const x=BYID[id]; if(!x) return ""; const alive=x.status!=="benched";
    return `${i?'<span class="arr" aria-hidden="true">→</span>':""}<${alive?'button type="button"':"div"} class="g2gen ${alive?"":"dead"}" data-id="${esc(id)}"><b>${esc(nick(x))}</b> <span class="gen">gen ${x.gen||1}</span><br>${res(x)}<br><span class="end">${end(x)}</span>${x.changed?`<br><span class="chg">Changed: ${esc(x.changed)}</span>`:""}</${alive?"button":"div"}>`};
  return `<div class="g2box gens"><div class="g2h"><h2>AI generations</h2><span>One row per AI slot. An island dies when it crashes, its luck fades or its child beats it on the same days; a child takes the slot.</span></div>
    ${g.slots.map(s=>`<div class="g2row"><span class="slot">${esc(slotName(s.slot))}</span>${s.chain.map(chipG).join("")}</div>`).join("")}
    ${(g.queued||[]).map(q=>`<div class="g2row"><span class="slot">${esc(q)}</span><div class="g2gen dead dash"><b>Not born yet</b><br>${esc(g.queued_note||"queued")}</div></div>`).join("")}</div>`;
}

function vsCells(v){v=v||{}; return `<td class="num ${cls(v.vs_today)}">${fmtPts(v.vs_today,2)}</td><td class="num ${cls(v.vs_month)}">${fmtPts(v.vs_month,2)}</td><td class="num ${cls(v.vs_since)}">${fmtPts(v.vs_since,2)}</td><td class="num">${v.weeks?v.weeks_beat+" of "+v.weeks:"—"}</td>`}

function detail(){
  const x=BYID[sel]; if(!x) return "";
  const v=x.vs||{}, p=proof(x), b=statusPill(x), kids=(x.children||[]).map(c=>esc(nick(BYID[c]||{name:c}))).join(", ")||"none yet";
  const par=(x.parents||[]).map(c=>esc(nick(BYID[c]||{name:c}))).join(", ")||(x.kind==="ai"?"none: first of its slot":"none: a founder");
  const kd=[...(K.taken||[]),...(K.passed||[])].filter(r=>r.island===x.id);
  // next to just holding the same stocks (Faudel, Dec 3: "+189% only counts as skill if it beat holding them"): round 160
  const tt=v=>v==null?"—":(+v<0?"−":"")+Math.abs(+v).toFixed(2);
  const holdL=h=>h.hold&&h.split?`<div class="vh">Holding the same ${h.hold.stocks} stocks: <b>${fmtP(h.hold.ret_pct)}</b>, worst drop ${fmtP(h.hold.worst_pct)}. ${h.split.beat_hold?"It beat holding them.":"It did not beat holding them."}</div>`
    +`<div class="vh">By buy day, its trades made ${fmtP(h.split.trade_pct,2)}: ${fmtP(h.split.any_day_pct,2)} is the field on any day, ${fmtP(h.split.timing_pct,2)} the days it picked (t ${tt(h.split.timing_t)}), ${fmtP(h.split.picking_pct,2)} the stocks it picked (t ${tt(h.split.picking_t)}).</div>`:"";
  const holdAll=()=>{const s=((x.history||{}).all||{}).split; if(!s) return ""; const bar=x.bar??G.bar, past=v=>v!=null&&+v>=bar;
    const beat=["2016-20","2021-26"].filter(k=>(((x.history||{})[k]||{}).split||{}).beat_hold).length;
    return `<div class="vh"><b>Skill is an edge over holding its field.</b> It beat holding in ${beat} of 2 halves. Over both: the days it picked ${fmtP(s.timing_pct,2)} a trade (t ${tt(s.timing_t)}), the stocks it picked ${fmtP(s.picking_pct,2)} (t ${tt(s.picking_t)}). The luck bar is ${bar}${past(s.timing_t)||past(s.picking_t)?"":": neither is past it"}.</div>`;};
  const hist=x.history?Object.entries(x.history).filter(([k,h])=>h&&h.ret_pct!=null).map(([k,h])=>`<div>${esc(k)}: ${fmtP(h.ret_pct)} over ${h.trades} trades, t ${(+h.t).toFixed(2)}, worst drop ${fmtP(h.worst_pct)}</div>${holdL(h)}`).join("")+holdAll():"";
  const tl=t=>t?`<div class="tr"><b>${esc(t.t)}</b><span>${esc(t.in||"")} → ${esc(t.out||"")}</span><span class="${cls(t.ret_pct)}">${fmtP(t.ret_pct,2)}</span></div>`:"";
  return `<div class="g2box det" id="g2det"><div class="col">
      <div class="lab">Island card</div><h2><i class="d ${kindC(x)}"></i>${esc(nick(x))}</h2><div class="sub">${esc(from(x))}${x.kind==="ai"?` · ${esc(slotName(x.slot))} slot · generation ${x.gen||1}`:""}</div>
      <div><span class="g2pill ${b[1]}">${b[0]}</span> <span class="g2pill pm">${esc(x.mode||"")}</span></div>
      <p>${esc(x.does||(x.kind==="ai"?"An AI trader with its own $5,000 paper slice. It decides at set times each session and writes down why.":""))}</p>
      ${x.changed?`<p class="chg"><b>What it changed from its parent:</b> ${esc(x.changed)}</p>`:""}
      <div class="sub">Parent: <b>${par}</b><br>Children: <b>${kids}</b>${x.cost_usd!=null?`<br>AI cost so far: <b>$${(+x.cost_usd).toFixed(2)}</b>`:""}</div></div>
    <div class="col"><div class="lab">Record in the lab${G.lab_since?" since "+esc(md(G.lab_since)):""}</div>
      ${noBook(x)?`<p class="sub"><b>No lab book.</b> A founder is one of the experiments that ran before the lab opened. It keeps its own record and holds no slice of the lab's paper account, so it has no lab return and no lab trades. Its children trade in the lab.</p>
      <div class="lab2">Its own experiment</div><div class="sub hist">${((x.own||{}).lines||[]).map(l=>`<div>${esc(l)}</div>`).join("")||"<div>Nothing on file yet.</div>"}</div>`
      :`<div class="kv"><div><span>Return</span><b class="${cls(x.ret_pct)}">${fmtP(x.ret_pct,2)}</b></div><div><span>Vs the S&P since it started</span><b class="${cls(v.vs_since)}">${fmtPts(v.vs_since,2)}${v.vs_since==null?"":" pts"}</b></div>
        <div><span>In ${x.open||0} open position${x.open===1?"":"s"}</span><b class="${cls(x.open_pct)}">${x.open?fmtP(x.open_pct,2):"—"}</b></div><div><span>From ${x.trades??0} closed trade${x.trades===1?"":"s"}</span><b class="${cls(x.closed_pct)}">${x.trades?fmtP(x.closed_pct,2):"—"}</b></div>
        <div><span>Worst drop</span><b>${fmtP(x.worst_pct,2)}</b></div><div><span>Green days</span><b>${v.green_days_pct==null?"—":v.green_days_pct+"%"}</b></div>
        <div><span>Vs the S&P today</span><b class="${cls(v.vs_today)}">${fmtPts(v.vs_today,2)}</b></div><div><span>This month</span><b class="${cls(v.vs_month)}">${fmtPts(v.vs_month,2)}</b></div>
        <div><span>Weeks it beat the S&P</span><b>${v.weeks?v.weeks_beat+" of "+v.weeks:"—"}</b></div></div>
      <div class="sub">The return is on its $5,000 slice. Open positions count at their latest value; closed trades are after costs.</div>
      <div class="lab2">Proof</div><i class="pbar"><u style="width:${(p*100).toFixed(0)}%" class="${cleared(x)?"full":""}"></u></i>
      <div class="sub">t ${x.t==null?"—":(+x.t).toFixed(2)} against a luck bar of ${x.bar??G.bar} (${G.trials} trials in the lab). ${x.fog===false?"":"Still in fog: too few closed trades to tell skill from luck."}</div>
      ${hist?`<div class="lab2">History test${(x.history||{}).as_of?", prices through "+esc(md(x.history.as_of)):""}</div><div class="sub hist">${hist}</div>`:""}
      ${(x.retests||[]).map(r=>`<div class="lab2">Re-test, ${esc(md(r.at))}</div><div class="sub hist"><div>${esc(r.what||"")}</div>${Object.entries(r.halves||{}).map(([k,h])=>`<div>${esc(k)}: ${fmtP(h.avg_pct,2)} a trade over ${h.trades} trades, t ${(+h.t).toFixed(2)}</div>`).join("")}<div>${esc(r.verdict||"")}</div>${r.vs_hold_note?`<div class="vh">${esc(r.vs_hold_note)}</div>`:""}</div>`).join("")}`}</div>
    <div class="col"><div class="lab">Now</div>
      <div class="sub">${noBook(x)?"It trades outside the lab's books. ":x.open!=null?`${x.open} open position${x.open===1?"":"s"}${x.mode==="live"&&x.open_paper?` (${x.open_paper===x.open?(x.open===1?"it is":"all"):x.open_paper} still on paper from before it went live: ${x.open_paper===1?"it leaves":"they leave"} on paper)`:""}. `:""}${x.last&&x.last.t?`Last move: bought ${esc(x.last.t)} (${esc((x.last.at||"").slice(5))}).`:""}</div>
      ${x.last&&x.last.why?`<p class="why">“${esc(x.last.why)}”</p>`:""}
      ${noBook(x)?"":`<div class="lab2">What the Kraken did with its signals</div>
      <div class="sub">${kd.length?kd.slice(0,4).map(r=>`${esc(r.t)}: ${r.take?"taken":"passed"} (${esc((r.why||[]).join("; "))})`).join("<br>"):"No signals judged in the Kraken's last session."}</div>
      <div class="lab2">Best and worst closed trade</div>${x.best||x.worst?tl(x.best)+(x.worst&&x.worst!==x.best?tl(x.worst):""):'<div class="sub">No closed trades yet.</div>'}`}</div></div>`;
}

function board(){
  const top=((G.vs||{}).rows||[]).map(r=>({...r,vs:r,_top:1}));
  const val=(x,k)=>k==="name"?nick(x).toLowerCase():k==="proof"?proof(x):k.startsWith("vs_")?(x.vs||{})[k]:x[k];
  const srt=L=>L.slice().sort((a,b)=>{const x=val(a,sortKey),y=val(b,sortKey); if(x==null) return 1; if(y==null) return -1; return (x<y?-1:x>y?1:0)*sortDir});
  const L=[...srt(AI),...srt(CODE)];
  const th=(k,lab,c="")=>`<th data-sort="${k}" class="${c}"><button type="button">${lab}${sortKey===k?(sortDir<0?" ↓":" ↑"):""}</button></th>`;
  const row=x=>{const b=statusPill(x), p=proof(x);
    return `<tr data-id="${esc(x.id)}" class="${x.id===sel?"sel":""}"><td><button type="button" class="nm"><i class="d ${kindC(x)}"></i><span><b>${esc(nick(x))}</b><br><small>${esc(from(x))}</small></span></button></td>
      <td class="num ${cls(x.ret_pct)}">${fmtP(x.ret_pct,2)}</td>${vsCells(x.vs)}<td class="num">${fmtP(x.worst_pct,1)}</td><td class="num">${noBook(x)?"—":x.trades??0}</td><td class="num">${noBook(x)?"—":x.open||0}</td>
      <td>${noBook(x)?"<small>no lab book</small>":`<i class="pbar s"><u style="width:${(p*100).toFixed(0)}%" class="${cleared(x)?"full":""}"></u></i> <small>${x.t==null?"—":(+x.t).toFixed(2)} / ${x.bar??G.bar}</small>`}</td>
      <td><span class="g2pill ${b[1]}">${b[0]}</span></td><td><small>${esc(x.mode||"")}</small></td></tr>`};
  const topRow=r=>`<tr class="g2top"><td><span class="nm"><i class="d ${r.kind==="kraken"?"ai":"main"}"></i><span><b>${esc(r.name)}</b><br><small>${esc(r.note||(r.since?"since "+r.since.slice(5):""))}</small></span></span></td>
      <td class="num ${cls(r.ret_pct)}">${fmtP(r.ret_pct,2)}</td>${vsCells(r)}<td class="num">${fmtP(r.worst_pct,1)}</td><td></td><td></td><td></td><td></td><td></td></tr>`;
  return `<div class="g2box"><div class="g2h"><h2>Leaderboard against the S&P 500</h2><span>Each island's lab record${G.lab_since?" since "+esc(md(G.lab_since)):""}: its return (open positions at their latest value, closed trades after costs), then its lead over the S&P in percentage points over the same days. AI islands first. Tap a column to sort, a name to open its card.</span></div>
    <div class="g2scroll"><table class="g2tab"><thead><tr>${th("name","Island")}${th("ret_pct","Return","num")}${th("vs_today","Vs S&P today","num")}${th("vs_month","This month","num")}${th("vs_since","Since start","num")}<th class="num">Weeks beat</th>${th("worst_pct","Worst drop","num")}${th("trades","Closed trades","num")}${th("open","Open now","num")}${th("proof","Proof")}<th>Status</th><th>Mode</th></tr></thead>
    <tbody>${top.map(topRow).join("")}${L.map(row).join("")}</tbody></table></div>
    <p class="foot">Losing to the S&P on a given day is normal. What counts is the rolling windows and the luck bar.</p></div>`;
}

function records(){
  const R=(G.vs||{}).records; if(!R) return "";
  const who=id=>id==="main"?"Main book":esc(nick(BYID[id]||{name:id}));
  const fv=(k,v)=>v==null?"—":k.startsWith("vs_")?fmtPts(v,2)+" pts":k==="worst_pct"?fmtP(v,1):v+"%";
  return `<div class="g2box"><h2>Records to beat</h2><p class="sub">Set at each month's end; a record only moves up when someone beats it. ${R.first_set?`The first ones are set on ${esc(R.first_set)}; until then this shows who leads so far.`:""}</p>
    <table class="g2tab rec"><thead><tr><th>Measure</th><th>Record</th><th>${R.first_set?"Leading so far":"Chasing it"}</th></tr></thead><tbody>
    ${R.rows.map(r=>{const c=r.record?r.chaser:r.leader; return `<tr><td>${esc(r.label)}</td><td>${r.record?`<b>${fv(r.key,r.record.value)}</b> <small>${who(r.record.holder)}, ${esc(r.record.set)}</small>`:"<small>none yet</small>"}</td><td>${c?`${who(c.id)} <small>${fv(r.key,c.value)}</small>`:`<small>needs ${esc(r.needs)}</small>`}</td></tr>`}).join("")}</tbody></table></div>`;
}

function krakenBox(){
  const g=(G.gates||{}).kraken||{}, seen=(K.taken||[]).length+(K.passed||[]).length;
  return `<div class="g2box kr" id="g2kr"><div class="g2h"><h2>The Kraken</h2><span class="g2pill ${g.open?"pg":"pm"}">${g.open?"Live":"In shadow"}</span></div>
    <div class="kv three"><div><span>Signals seen</span><b>${seen}</b></div><div><span>Taken</span><b>${(K.taken||[]).length}</b></div><div><span>Passed</span><b>${(K.passed||[]).length}</b></div></div>
    <p>Last session: ${esc(K.day||"none yet")}. It decides which island signals Patient Levels takes, and how big. ${g.open?"":"In shadow every decision is logged and nothing is traded."}</p>
    <p>Trained on ${K.labels??0} of the ${K.min_labels??60} graded signals it needs. It follows an AI island only after 30 live signals and a proof over the bar.</p>
    <p>History test: ${esc((K.history||{}).why||"not run yet")}</p></div>`;
}

function events(){
  const ev=[];
  AI.forEach(x=>{if(x.last&&x.last.at) ev.push([x.last.at,`${esc(nick(x))} bought ${esc(x.last.t)}.`,"ai"])});
  IS.filter(x=>x.new&&x.kind==="code").forEach(x=>ev.push([(x.born||"")+" 00:00",`${esc(nick(x))} was born ${esc(from(x))}.`,"code"]));
  Object.entries(G.gates||{}).forEach(([k,g])=>{if(g.open&&g.since) ev.push([g.since,`Gate opened: ${esc(k)}. ${esc(g.why||"")}`,"gate"])});
  if(K.day){const n=(K.taken||[]).length+(K.passed||[]).length; ev.push([K.day+" 19:30",`The Kraken judged ${n} signal${n===1?"":"s"} and took ${(K.taken||[]).length}.`,"kr"])}
  ev.sort((a,b)=>a[0]<b[0]?1:-1);
  return `<div class="g2box"><h2>Latest in the lab</h2>${ev.slice(0,8).map(e=>`<div class="ev"><span class="${e[2]}">${esc(e[0].slice(5,10))} ${hhmm(e[0])}</span><span>${e[1]}</span></div>`).join("")||'<p class="sub">Nothing yet.</p>'}</div>`;
}

function render(){
  const v=$("gpview"); if(!v) return;
  const m=G.mem||{}, closed=LAB.reduce((a,x)=>a+(x.trades||0),0), open=LAB.reduce((a,x)=>a+(x.open||0),0), nf=IS.length-LAB.length;
  v.innerHTML=`<div class="g2">
    <div class="g2head"><h1>Galápagos</h1><p>AI islands are born, compete and get replaced; the Kraken follows the ones that clear the luck bar (${G.bar} for the ${G.trials} trials in the lab so far). Code islands are fixed rules, kept for comparison. Everything trades the lab's paper account, apart from the main book, after real costs.</p></div>
    <div class="g2note"><b>Updated ${esc(G.updated||"")}.</b> ${IS.length} islands. The ${LAB.length} with a lab book have ${closed} closed trade${closed===1?"":"s"} and ${open} open position${open===1?"":"s"} between them${G.lab_since?" since "+esc(md(G.lab_since)):""}${closed?"":": everything is still in full fog"}.${nf?` The ${nf} founders are older experiments with no lab book; their own numbers are inside their cards.`:""} No real money.</div>
    <div class="g2gates">${gates()}</div>
    <div id="g2mapw">${map()}</div>
    ${generations()}
    <div id="g2detw">${detail()}</div>
    <div id="g2boardw">${board()}</div><div class="g2side">${krakenBox()}${records()}${events()}</div>
    <p class="foot">Memory: ${m.now?`${Math.round(m.now.avail)} MB free of ${Math.round(m.now.total)} MB now; lowest ${m.low_mb==null?"—":Math.round(m.low_mb)+" MB"}${m.low_at?" ("+esc(md(m.low_at))+", "+hhmm(m.low_at+":00")+" hour)":""}; ${m.runner_low_mb==null?"":Math.round(m.runner_low_mb)+" MB free at the heaviest moment of the islands' evening run, which itself peaks at "}${m.runner_peak_mb??"—"} MB.`:"no readings yet."}</p></div>`;
  bind();
}
function pick(id,scroll){sel=id; $("g2mapw").innerHTML=map(); $("g2detw").innerHTML=detail(); $("g2boardw").innerHTML=board(); bind();
  if(scroll){const d=$("g2det"); if(d) d.scrollIntoView({behavior:matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth",block:"nearest"})}}
function bind(){
  const v=$("gpview");
  v.querySelectorAll("button[data-id]").forEach(b=>b.onclick=()=>pick(b.dataset.id,true));
  v.querySelectorAll("tr[data-id] .nm").forEach(b=>b.onclick=()=>pick(b.closest("tr").dataset.id,true));
  v.querySelectorAll("th[data-sort] button").forEach(b=>b.onclick=()=>{const k=b.parentNode.dataset.sort; sortDir=k===sortKey?-sortDir:(k==="name"?1:-1); sortKey=k; $("g2boardw").innerHTML=board(); bind()});
  const kr=v.querySelector("[data-kr]"); if(kr) kr.onclick=()=>{const d=$("g2kr"); if(d) d.scrollIntoView({behavior:"smooth",block:"nearest"})};
}

// the switch: "Patient Levels" in the top bar flips the whole page to the Galápagos, "Galápagos" flips it back
const wm=document.querySelector(".bar .wm");
if(wm){
  const view=document.createElement("div"); view.id="gpview"; view.hidden=true;
  const cols=document.querySelector(".cols"); cols.parentNode.insertBefore(view,cols.nextSibling);
  wm.setAttribute("role","button"); wm.tabIndex=0; wm.title="Switch to the Galápagos, the bot's paper lab";
  let on=false, built=false;
  const flip=()=>{on=!on; if(on&&!built){render(); built=true;} view.hidden=!on; cols.hidden=on; document.body.classList.toggle("gp",on);
    wm.textContent=on?"Galápagos":"Patient Levels"; wm.title=on?"Back to Patient Levels":"Switch to the Galápagos, the bot's paper lab";
    if(on) history.replaceState(null,"","#galapagos"); else if(location.hash==="#galapagos") history.replaceState(null,"",location.pathname);};
  wm.onclick=flip; wm.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();flip()}};
  if(location.hash==="#galapagos") setTimeout(flip,0);
}
})();
