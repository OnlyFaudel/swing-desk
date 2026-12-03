/* The Galápagos (islands.py, Dec 2 2026): tap "Patient Levels" in the top bar to flip the page to the lab, tap
   "Galápagos" to flip back. One island per species, sized by its return after costs; fog until it clears the luck bar;
   "born" for its first 2 weeks; grey when benched; a flag when graduated; dashed boats for ideas passed on; a red ring
   when several islands hold the same bet. The Kraken lives in the sea between the archipelagos, its arms reaching the
   islands whose signals it took (solid) or passed on (faint) at its last decision. Percentages and trades only. */
(function(){
const G=S.galapagos||{islands:[]};
const IS=G.islands||[];
const BYID=Object.fromEntries(IS.map(x=>[x.id,x]));
const W=400,H=660;
const hash=s=>{let h=2166136261;for(const c of String(s)){h^=c.charCodeAt(0);h=Math.imul(h,16777619)}return h>>>0};
const rnd=seed=>()=>{seed=(Math.imul(seed^(seed>>>15),2246822507)+1013904223)>>>0;return seed/4294967296};
const fmtP=(x,d=1)=>x==null||isNaN(x)?"—":(x>=0?"+":"−")+Math.abs(+x).toFixed(d)+"%";

function size(x){const r=x.ret_pct==null?0:Math.max(-60,Math.min(200,+x.ret_pct));
  const base=x.new?15:19; return Math.max(9,base*Math.sqrt(1+r/100))}

function layout(){ // code islands (and the founders) up top, the sea and the Kraken in the middle, AI islands below
  const groups={code:IS.filter(x=>x.kind!=="ai"),ai:IS.filter(x=>x.kind==="ai")};
  const boxes={code:{x0:18,y0:56,x1:W-18,y1:330},ai:{x0:18,y0:452,x1:W-18,y1:H-22}};
  const pos={};
  for(const k of ["code","ai"]){
    const b=boxes[k], L=groups[k].slice().sort((a,c)=>(a.family||"").localeCompare(c.family||"")||(a.gen||0)-(c.gen||0));
    const cols=Math.max(3,Math.ceil(Math.sqrt(L.length*1.6))), rows=Math.max(1,Math.ceil(L.length/cols));
    const cw=(b.x1-b.x0)/cols, rh=(b.y1-b.y0)/rows;
    L.forEach((x,i)=>{const r=rnd(hash(x.id)); const c=i%cols, rw=Math.floor(i/cols);
      pos[x.id]={x:b.x0+cw*(c+.5)+(r()-.5)*cw*.35, y:b.y0+rh*(rw+.5)+(r()-.5)*rh*.3+(c%2?rh*.12:0)}});
  }
  return pos;
}

function blob(id,cx,cy,r){ // an island's coastline: a closed curve with a few bumps, fixed by its id
  const R=rnd(hash(id)), n=9, pts=[];
  for(let i=0;i<n;i++){const a=i/n*Math.PI*2, k=r*(.78+R()*.36); pts.push([cx+Math.cos(a)*k, cy+Math.sin(a)*k*.86])}
  let d=`M${((pts[0][0]+pts[n-1][0])/2).toFixed(1)},${((pts[0][1]+pts[n-1][1])/2).toFixed(1)}`;
  for(let i=0;i<n;i++){const p=pts[i], q=pts[(i+1)%n]; d+=` Q${p[0].toFixed(1)},${p[1].toFixed(1)} ${((p[0]+q[0])/2).toFixed(1)},${((p[1]+q[1])/2).toFixed(1)}`}
  return d+"Z";
}

function fill(x){ if(x.status==="benched") return "#3B4A52";
  if(x.kind==="ai") return "#5E55B8"; if(x.kind==="founder") return "#9C8A52"; return "#4E8466"}

function map(){
  const pos=layout(), K={x:W*.5,y:391};
  const kv=G.kraken||{}, taken=new Set((kv.taken||[]).map(r=>r.island)), passed=new Set((kv.passed||[]).map(r=>r.island));
  let s=`<svg id="gpsvg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Map of the Galápagos: ${IS.length} islands and the Kraken">
  <defs><filter id="gpfog" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="3.2"/></filter>
  <pattern id="gpwave" width="22" height="10" patternUnits="userSpaceOnUse"><path d="M0 6 Q5.5 2 11 6 T22 6" fill="none" stroke="#123245" stroke-width="1"/></pattern>
  <radialGradient id="gpsea" cx="50%" cy="58%" r="70%"><stop offset="0" stop-color="#0B2534"/><stop offset="1" stop-color="#05121B"/></radialGradient></defs>
  <rect width="${W}" height="${H}" fill="url(#gpsea)"/><rect width="${W}" height="${H}" fill="url(#gpwave)" opacity=".55"/>
  <text x="18" y="34" class="gparch">Code islands</text><text x="18" y="${H-268+40}" class="gparch">AI islands</text>`;
  for(const b of G.boats||[]){const a=pos[b.from], c=pos[b.to]; if(a&&c) s+=`<path d="M${a.x},${a.y} Q${(a.x+c.x)/2+14},${(a.y+c.y)/2-14} ${c.x},${c.y}" class="gpboat"/>`}
  // the Kraken's arms: solid to the islands whose signals it took, faint to those it passed on
  for(const [id,p] of Object.entries(pos)){ if(!taken.has(id)&&!passed.has(id)) continue;
    const t=taken.has(id); s+=`<path data-k="1" d="M${K.x},${K.y} C${K.x+(p.x-K.x)*.2},${K.y+(p.y>K.y?50:-50)} ${p.x+(K.x-p.x)*.25},${p.y+(p.y>K.y?-40:40)} ${p.x},${p.y}" class="gparm${t?" took":""}"/>`}
  for(const x of IS){const p=pos[x.id]; if(!p) continue; const r=size(x);
    s+=`<g class="gpi${x.status==="benched"?" bench":""}" data-id="${esc(x.id)}" tabindex="0" role="button" aria-label="${esc(x.name)}">`;
    if(x.ring) s+=`<circle cx="${p.x}" cy="${p.y}" r="${r+6}" class="gpring"/>`;
    s+=`<path d="${blob(x.id,p.x,p.y,r)}" fill="${fill(x)}" class="gpland"/>`;
    s+=`<path d="${blob(x.id+"b",p.x,p.y,r*.55)}" fill="#ffffff" opacity=".07"/>`;
    if(x.fog) s+=`<ellipse cx="${p.x}" cy="${p.y}" rx="${r*1.2}" ry="${r*.95}" class="gpfogc" filter="url(#gpfog)"/>`;
    if(x.status==="graduated") s+=`<path d="M${p.x} ${p.y-r} v-15 l10 4 l-10 4" class="gpflag"/>`;
    if(x.mode==="shadow") s+=`<circle cx="${p.x+r*.75}" cy="${p.y-r*.75}" r="3" class="gpshadow"/>`;
    const lab=/\(names itself/.test(x.name||"")?(x.name||"").replace(/ \(names itself.*$/,""):(x.name||"").replace(/ of .*/,"");
    s+=`<text x="${p.x}" y="${p.y+r+11}" class="gplab">${esc(lab.length>18?lab.slice(0,17)+"…":lab)}</text>`;
    if(x.new) s+=`<text x="${p.x}" y="${p.y-r-4}" class="gpborn">born</text>`;
    s+="</g>";
  }
  const sunk=kv.fog!==false; // half under water until its own record clears the bar
  s+=`<g class="gpk" data-id="kraken" tabindex="0" role="button" aria-label="The Kraken">
    ${[-1,1].map(d=>[0,1,2].map(i=>`<path d="M${K.x+d*8},${K.y+6} q${d*(14+i*9)},${18+i*4} ${d*(26+i*12)},${-2+i*6}" class="gptent"/>`).join("")).join("")}
    <ellipse cx="${K.x}" cy="${K.y-4}" rx="17" ry="15" class="gphead"/><circle cx="${K.x-6}" cy="${K.y-6}" r="2.4" class="gpeye"/><circle cx="${K.x+6}" cy="${K.y-6}" r="2.4" class="gpeye"/>
    ${sunk?`<rect x="${K.x-60}" y="${K.y-2}" width="120" height="40" class="gpwater"/>`:""}
    <text x="${K.x}" y="${K.y+44}" class="gplab">the Kraken</text></g></svg>`;
  return s;
}

function gateRow(){
  const n={phase2:"Phase 2: code islands trade the lab",ai:"AI islands trade the lab",kraken:"The Kraken's first live pick"};
  return Object.entries(G.gates||{}).map(([k,g])=>`<div class="gpgate${g.open?" open":""}"><b>${n[k]||k}</b><span>${g.open?"started "+esc(g.since||""):"shadow: "+esc(g.waiting_on||"checking")}</span></div>`).join("");
}

function list(sortKey,dir){
  const cols=[["name","Island"],["ret_pct","Return"],["worst_pct","Worst"],["trades","Trades"],["t","t/bar"],["mode","Mode"]];
  const L=IS.slice().sort((a,b)=>{const x=a[sortKey],y=b[sortKey]; if(x==null) return 1; if(y==null) return -1; return (x>y?1:x<y?-1:0)*dir});
  return `<table class="gplist"><tr>${cols.map(([k,n])=>`<th class="${k==="mode"?"gpmode":""}" data-sort="${k}" aria-sort="${k===sortKey?(dir>0?"ascending":"descending"):"none"}">${n}</th>`).join("")}</tr>`+
    L.map(x=>{const nm=String(x.name||""), i=nm.indexOf(" of "), nick=i>0?nm.slice(0,i):nm.replace(/ \(names itself.*$/,""), from=i>0?nm.slice(i+1):"names itself at its first call";
      return `<tr data-id="${esc(x.id)}"><td><b>${esc(nick)}</b><br><span class="mut">${esc(from)} · ${esc(x.kind==="founder"?"founder":x.kind==="ai"?"AI":"code")}${x.status!=="alive"?" · "+esc(x.status):""}</span></td>
      <td class="nw ${x.ret_pct>=0?"pos":x.ret_pct<0?"neg":""}">${fmtP(x.ret_pct)}</td><td class="nw">${fmtP(x.worst_pct)}</td><td>${x.trades??"—"}</td>
      <td class="nw">${x.t==null?"—":(+x.t).toFixed(2)+"/"+(x.bar??G.bar)}</td><td class="gpmode">${esc(x.mode||"")}</td></tr>`}).join("")+"</table>";
}

function tree(x){
  const up=(x.parents||[]).map(p=>BYID[p]).filter(Boolean), down=(x.children||[]).map(c=>BYID[c]).filter(Boolean);
  return `<div class="gptree"><div><span class="mut">Bred from</span>${up.length?up.map(p=>`<button data-id="${esc(p.id)}">${esc(p.name)}</button>`).join(""):`<span>${esc((x.sources||[]).join(", ")||"a founder")}</span>`}</div>
    <div><span class="mut">Bred since</span>${down.length?down.map(c=>`<button data-id="${esc(c.id)}">${esc(c.name)}</button>`).join(""):"<span>none yet</span>"}</div></div>`;
}

function sheet(html){const sh=$("gpsheet"); sh.innerHTML=`<button class="gpclose" aria-label="Close">×</button>`+html; sh.hidden=false; sh.scrollTop=0;
  sh.querySelector(".gpclose").onclick=()=>sh.hidden=true; sh.querySelectorAll("[data-id]").forEach(b=>b.onclick=()=>open(b.dataset.id));}

function tradeLine(t){return t?`<li><b>${esc(t.t)}</b> ${esc(t.in)} → ${esc(t.out)}: <span class="${t.ret_pct>=0?"pos":"neg"}">${fmtP(t.ret_pct,2)}</span><br><span class="mut">${esc(t.why_in||"")}${t.why_out?" · out: "+esc(t.why_out):""}</span></li>`:""}

function open(id){
  if(id==="kraken") return krakenPage();
  const x=BYID[id]; if(!x) return;
  const v=x.view_1000||{};
  sheet(`<h3>${esc(x.name)}</h3><p class="mut">${esc(x.kind==="founder"?"Founder (generation 0)":"Generation "+x.gen)} · family ${esc(x.family||"—")} · ${esc(x.mode==="shadow"?"in shadow: decisions and book are real, orders aren't sent yet":x.mode==="live"?"trading the lab's paper account":"keeps its own book")}${x.blind?" · blind to the team's opinions":""}</p>
    <p>${esc(x.does||x.note||"")}</p>
    <div class="gpkv"><div><span>Return after costs</span><b class="${x.ret_pct>=0?"pos":"neg"}">${fmtP(x.ret_pct)}</b></div><div><span>Worst drop</span><b>${fmtP(x.worst_pct)}</b></div>
    <div><span>At our size ($1,000)</span><b>${v.ret_pct==null?"—":fmtP(v.ret_pct)}</b></div><div><span>Trades</span><b>${x.trades??"—"}</b></div>
    <div><span>Luck bar</span><b>${x.t==null?"—":(+x.t).toFixed(2)+" vs "+(x.bar??G.bar)}</b></div><div><span>AI cost</span><b>${x.cost_usd==null?(x.kind==="ai"?"$0.00":"free"):"$"+(+x.cost_usd).toFixed(2)}</b></div></div>
    ${x.fog?`<p class="note">In fog: it hasn't cleared the luck bar (t ${x.t==null?"—":(+x.t).toFixed(2)} against ${x.bar??G.bar} for the lab's ${G.trials} trials), so its record could still be luck.</p>`:""}
    ${x.ring?`<p class="note">Red ring: other islands hold the same bet (${esc(x.ring)}), so it counts once.</p>`:""}
    <h4>What it caught</h4><ul class="gptr">${tradeLine(x.best)||"<li class='mut'>No closed trades yet.</li>"}${x.worst&&x.best&&x.worst!==x.best?tradeLine(x.worst):""}</ul>
    <h4>Family tree</h4>${tree(x)}`);
}

function krakenPage(){
  const k=G.kraken||{};
  const row=r=>`<li><b>${esc(r.t)}</b> from ${esc((BYID[r.island]||{}).name||r.island)}: ${r.take?`<span class="pos">taken</span>, size ${r.size}`:"passed"}<br><span class="mut">${esc((r.why||[]).join("; "))}</span></li>`;
  sheet(`<h3>The Kraken</h3><p class="mut">Decides which island signals Patient levels takes, and how big. ${k.gate&&k.gate.open?"Live since "+esc(k.gate.since):"In shadow: every decision is logged, nothing is traded"}.</p>
    <div class="gpkv"><div><span>Labeled signals</span><b>${k.labels??0} / ${k.min_labels??60}</b></div><div><span>Sessions in shadow</span><b>${k.shadow_sessions??0}</b></div>
    <div><span>Live picks</span><b>${k.live_bets??0}</b></div><div><span>Average pick</span><b>${k.live_avg_pct==null?"—":fmtP(k.live_avg_pct,2)}</b></div>
    <div><span>Luck bar</span><b>${(k.t??0).toFixed?(k.t??0).toFixed(2):k.t} vs ${k.bar??"—"}</b></div><div><span>Size step</span><b>${k.size_mult??0.25} of normal</b></div></div>
    <p class="note">History test: ${esc((k.history||{}).why||"not run yet")}</p>
    <h4>Its last decisions (${esc(k.day||"none yet")})</h4><ul class="gptr">${(k.taken||[]).map(row).join("")}${(k.passed||[]).slice(0,12).map(row).join("")||"<li class='mut'>No signals yet.</li>"}</ul>`);
}

function render(){
  const v=$("gpview"); if(!v) return;
  const m=G.mem||{};
  v.innerHTML=`<p class="status">The lab: ${IS.length} islands on the second paper account, apart from the main book. Each one's record is after real costs; fog until it clears the luck bar (${G.bar} for ${G.trials} trials).</p>
    <div class="gpgates">${gateRow()}</div>
    <div class="gpmapwrap"><div id="gpmap">${map()}</div><div class="gpzoom"><button id="gpzin" aria-label="Zoom in">+</button><button id="gpzout" aria-label="Zoom out">−</button></div><div id="gptip" hidden></div></div>
    <div class="grid2"><div class="panel"><h2>Every island</h2><div id="gplist">${list("ret_pct",-1)}</div></div>
    <div class="panel"><h2>Lineages</h2><table class="gplist"><tr><th>Family</th><th>Members</th><th>Generations</th><th>Alive</th><th>Benched</th><th>Graduated</th></tr>${(G.lineages||[]).map(f=>`<tr><td>${esc(f.family)}</td><td>${f.members}</td><td>${f.generations}</td><td>${f.alive}</td><td>${f.benched}</td><td>${f.graduated}</td></tr>`).join("")}</table>
    <h2 style="margin-top:14px">Memory meter</h2><p class="note">${m.now?`Free now ${Math.round(m.now.avail)} MB of ${Math.round(m.now.total)} MB; lowest ${m.low_mb==null?"—":Math.round(m.low_mb)+" MB"} (${esc(m.low_at||"")}). The islands' evening run peaks at ${m.runner_peak_mb??"—"} MB.`:"No readings yet."} ${esc(m.why||"")}</p></div></div>
    <div id="gpsheet" class="gpsheet" hidden></div>`;
  const svg=$("gpsvg"), tip=$("gptip");
  svg.querySelectorAll(".gpi,.gpk").forEach(g=>{g.onclick=()=>open(g.dataset.id); g.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();open(g.dataset.id)}};
    g.onmouseenter=e=>{const x=BYID[g.dataset.id]; if(!x){tip.hidden=true;return} tip.innerHTML=`<b>${esc(x.name)}</b><br>${fmtP(x.ret_pct)} · worst ${fmtP(x.worst_pct)} · ${x.trades??0} trades`; tip.hidden=false;};
    g.onmousemove=e=>{const r=$("gpmap").getBoundingClientRect(); tip.style.left=(e.clientX-r.left+12)+"px"; tip.style.top=(e.clientY-r.top+12)+"px"};
    g.onmouseleave=()=>tip.hidden=true;});
  let dir=-1, key="ret_pct";
  const bindList=()=>{$("gplist").querySelectorAll("th").forEach(th=>th.onclick=()=>{const k=th.dataset.sort; dir=k===key?-dir:-1; key=k; $("gplist").innerHTML=list(key,dir); bindList();});
    $("gplist").querySelectorAll("tr[data-id]").forEach(tr=>tr.onclick=()=>open(tr.dataset.id));};
  bindList();
  // zoom and pan: buttons, the wheel, and two-finger pinch on phones
  let vb=[0,0,W,H];
  const set=()=>svg.setAttribute("viewBox",vb.map(v=>v.toFixed(1)).join(" "));
  const zoom=(f,cx=vb[0]+vb[2]/2,cy=vb[1]+vb[3]/2)=>{const w=Math.max(W/5,Math.min(W,vb[2]*f)), h=w*H/W;
    vb=[Math.max(0,Math.min(W-w,cx-(cx-vb[0])*w/vb[2])),Math.max(0,Math.min(H-h,cy-(cy-vb[1])*h/vb[3])),w,h]; set()};
  $("gpzin").onclick=()=>zoom(.7); $("gpzout").onclick=()=>zoom(1/.7);
  svg.addEventListener("wheel",e=>{e.preventDefault(); const r=svg.getBoundingClientRect(); zoom(e.deltaY<0?.85:1/.85, vb[0]+(e.clientX-r.left)/r.width*vb[2], vb[1]+(e.clientY-r.top)/r.height*vb[3])},{passive:false});
  const pts=new Map(); let last=null;
  svg.addEventListener("pointerdown",e=>{pts.set(e.pointerId,e)});
  svg.addEventListener("pointermove",e=>{if(!pts.has(e.pointerId)) return; const prev=pts.get(e.pointerId); pts.set(e.pointerId,e);
    const r=svg.getBoundingClientRect();
    if(pts.size===2){const [a,b]=[...pts.values()]; const d=Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY); if(last) zoom(last/d, vb[0]+((a.clientX+b.clientX)/2-r.left)/r.width*vb[2], vb[1]+((a.clientY+b.clientY)/2-r.top)/r.height*vb[3]); last=d;}
    else if(pts.size===1&&vb[2]<W){vb[0]=Math.max(0,Math.min(W-vb[2],vb[0]-(e.clientX-prev.clientX)/r.width*vb[2])); vb[1]=Math.max(0,Math.min(H-vb[3],vb[1]-(e.clientY-prev.clientY)/r.height*vb[3])); set();}});
  const up=e=>{pts.delete(e.pointerId); if(pts.size<2) last=null};
  svg.addEventListener("pointerup",up); svg.addEventListener("pointercancel",up);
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
