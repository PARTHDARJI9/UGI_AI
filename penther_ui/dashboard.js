
const I={"spark": "<path d=\"M12 3l2.2 6.8L21 12l-6.8 2.2L12 21l-2.2-6.8L3 12l6.8-2.2z\"/>", "mic": "<rect x=\"9\" y=\"3\" width=\"6\" height=\"11\" rx=\"3\"/><path d=\"M5 11a7 7 0 0 0 14 0M12 18v3\"/>", "eye": "<path d=\"M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z\"/><circle cx=\"12\" cy=\"12\" r=\"3\"/>", "bolt": "<path d=\"M13 2L4 14h7l-1 8 9-12h-7z\"/>", "hand": "<path d=\"M8 13V5a1.5 1.5 0 0 1 3 0v6-7a1.5 1.5 0 0 1 3 0v7-5a1.5 1.5 0 0 1 3 0v9c0 4-2.5 7-6 7-3 0-4.5-2-7-6-1-2 1-3 2.500-1z\"/>", "bot": "<rect x=\"4\" y=\"8\" width=\"16\" height=\"12\" rx=\"3\"/><path d=\"M12 8V4M9 13v1M15 13v1\"/>", "screen": "<rect x=\"3\" y=\"4\" width=\"18\" height=\"12\" rx=\"2\"/><path d=\"M8 21h8M12 16v5\"/>", "cal": "<rect x=\"3\" y=\"5\" width=\"18\" height=\"16\" rx=\"2\"/><path d=\"M3 10h18M8 3v4M16 3v4\"/>", "check": "<circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M8 12l3 3 5-6\"/>", "folder": "<path d=\"M3 6a2 2 0 0 1 2-2h4l2 3h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z\"/>", "memory": "<ellipse cx=\"12\" cy=\"6\" rx=\"8\" ry=\"3\"/><path d=\"M4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.600 3 8 3s8-1.300 8-3\"/>", "gear": "<circle cx=\"12\" cy=\"12\" r=\"3.5\"/><path d=\"M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2\"/>", "home": "<path d=\"M3 11l9-8 9 8M5 10v10h14V10\"/>", "chart": "<path d=\"M4 20V10M10 20V4M16 20v-7M22 20H2\"/>", "lock": "<rect x=\"5\" y=\"11\" width=\"14\" height=\"10\" rx=\"2\"/><path d=\"M8 11V7a4 4 0 0 1 8 0v4\"/>", "smile": "<circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M8 14s1.500 2 4 2 4-2 4-2M9 9v1M15 9v1\"/>", "up": "<path d=\"M12 19V5M6 11l6-6 6 6\"/>"};
const svg=n=>`<svg class="i" viewBox="0 0 24 24">${I[n]}</svg>`;
const G=[
 ["AI","spark",[["Neural Voice AI","mic"],["Vision Center","eye"],["Specialist Agents","bolt"]]],
 ["Control","hand",[["Gesture Control","hand"],["Hybrid Control","bolt"],["Automation Center","bot"],["Desktop Remote","screen"]]],
 ["Work","cal",[["Smart Planner","cal"],["Tasks & Reminders","check"],["File Intelligence","folder"],["Memory Vault","memory"]]],
 ["System","gear",[["Live PC Telemetry","chart"],["Security Vault","lock"],["Settings","gear"]]]];
const $=id=>document.getElementById(id),dock=$("dock"),fan=$("fan");
const item=([n,i])=>`<button class="it" data-go="${n}">${svg(i)}<span>${n}</span></button>`;
dock.innerHTML=G.map(([n,i],k)=>`<button data-g="${k}">${svg(i)}<span>${n}</span></button>`).join("");
dock.children[1].insertAdjacentHTML("afterend",`<button class="hub" data-go="Nexus">${svg("spark")}<span>Dashboard</span></button>`);
let cur=null;
function show(key,html,all){
  if(cur===key||!html){cur=null;fan.className=""}else{cur=key;fan.innerHTML=html;fan.className="open"+(all?" all":"")}
  dock.querySelectorAll("[data-g]").forEach(b=>b.classList.toggle("on",b.dataset.g===String(cur)));
}
const everything=()=>G.map(g=>`<div class="col"><h3>${g[0]}</h3>${g[2].map(item).join("")}</div>`).join("");
/* App hook: Python/your app replaces this to switch the real page */
window.onPentherNavigate=window.onPentherNavigate||(()=>{});
document.addEventListener("click",e=>{
  const g=e.target.closest("[data-g]"),go=e.target.closest("[data-go]");
  if(g)return show(g.dataset.g,G[g.dataset.g][2].map(item).join(""));
  if(go){window.onPentherNavigate(go.dataset.go)}
  if(!e.target.closest("#search")&&(go||!e.target.closest("#fan")))show(null);
});
$("search").oninput=e=>{const v=e.target.value.trim().toLowerCase();
  const m=G.flatMap(g=>g[2]).filter(x=>x[0].toLowerCase().includes(v));cur=null;
  show("s",v&&m.length?m.map(item).join(""):"")};
addEventListener("keydown",e=>{
  if(e.key==="Escape")show(null);
  if(e.ctrlKey&&e.key.toLowerCase()==="k"){e.preventDefault();$("search").focus()}
  if(e.ctrlKey&&e.code==="Space"){e.preventDefault();show("all",everything(),true)}
});
const set=(s,t)=>{window.holo.setState(s);$("st").textContent=t};
const add=(t,c="")=>{const d=document.createElement("div");d.className="m "+c;d.textContent=t;$("log").append(d);$("log").scrollTop=1e9};
let timers=[];
function reply(text){add(text);set("speaking","Speaking");window.holo.speak(text,()=>set("idle","Ready"))}
function ask(q){timers.forEach(clearTimeout);window.holo.stop();add(q,"u");set("thinking","Thinking…");
  /* app: replace this demo reply with your Ollama answer, then call reply(answer) */
  timers=[setTimeout(()=>reply("નમસ્તે Parth! હું PENTHER છું. હમણાં આ ડેમો જવાબ છે, પણ મારા હોઠ મારા અવાજ સાથે ચાલે છે."),900)]}
$("f").onsubmit=e=>{e.preventDefault();const v=$("q").value.trim();if(v){$("q").value="";ask(v)}};
document.querySelectorAll(".ask button").forEach(b=>b.onclick=()=>ask(b.textContent));
$("mic").onclick=()=>{timers.forEach(clearTimeout);window.holo.stop();const on=$("mic").classList.toggle("on");set(on?"listening":"idle",on?"Listening (preview)":"Ready")};
$("date").textContent=new Date().toLocaleDateString("en-IN",{weekday:"long",day:"numeric",month:"long",year:"numeric"});
function wires(){
  const s=$("wires"),r=s.getBoundingClientRect(),st=document.querySelector(".stage").getBoundingClientRect();
  s.innerHTML=[...document.querySelectorAll(".node")].map((n,i)=>{const b=n.getBoundingClientRect();
    const x=b.right-r.left,y=b.top+b.height/2-r.top,ex=st.left-r.left+st.width*.2,ey=r.height*(.48+i*.045),mx=x+(ex-x)*.5;
    return `<path stroke="${n.style.getPropertyValue("--c")}" d="M${x} ${y} H${mx} L${mx+40} ${ey} H${ex}"/>`}).join("");
}
addEventListener("resize",wires);wires();

const act=t=>{const li=document.createElement("li"),tm=document.createElement("time");tm.textContent=new Date().toLocaleTimeString("en-IN",{hour:"2-digit",minute:"2-digit"});li.append(tm,t);$("acts").prepend(li)};
act("PENTHER Nexus started");
document.addEventListener("click",e=>{const g=e.target.closest("[data-go]");if(g)act("Opened "+g.dataset.go)},true);
const tick=()=>$("clock").textContent=new Date().toLocaleTimeString("en-IN",{hour12:false});tick();setInterval(tick,1000);

/* App hook: window.penther.setStats({cpu:0-100, ram:0-100, disk:0-100}) */
window.penther={setStats(o){for(const k of ["cpu","ram","disk"]){const v=Number(o[k]);if(!Number.isFinite(v))continue;
  const el=$("g-"+k);el.style.setProperty("--v",v);el.querySelector("b").textContent=Math.round(v)+"%"}$("statnote").textContent="Live"}};

let color="#3cc4ff";
const tools=document.querySelector(".tools");
for(const [name,c] of [["Cyan","#3cc4ff"],["Violet","#a98bff"],["Emerald","#3ee6a8"],["Rose","#ff7eb3"]]){
  const b=document.createElement("button");b.className="sw";b.style.setProperty("--s",c);b.title=name;b.setAttribute("aria-label",name);b.setAttribute("aria-pressed",c===color);
  b.onclick=()=>{color=c;window.holo.setColor(c);document.documentElement.style.setProperty("--cy",c);
    tools.querySelectorAll(".sw").forEach(x=>x.setAttribute("aria-pressed",x===b));act("Hologram colour: "+name)};
  tools.append(b);
}

/* Enter opens the first search result; F = focus mode */
$("search").addEventListener("keydown",e=>{if(e.key==="Enter"){fan.querySelector("[data-go]")?.click();e.target.value="";e.target.blur()}});
addEventListener("keydown",e=>{if(e.key.toLowerCase()==="f"&&!e.ctrlKey&&!/INPUT/.test(e.target.tagName)){document.body.classList.toggle("focus")}});

/* real microphone level */
let stream,actx,an,buf,level=0;
$("mic").addEventListener("click",async()=>{
  if(!$("mic").classList.contains("on")){stream?.getTracks().forEach(x=>x.stop());actx?.close();stream=actx=an=null;return}
  try{const s=await navigator.mediaDevices.getUserMedia({audio:true});
    if(!$("mic").classList.contains("on")){s.getTracks().forEach(x=>x.stop());return}
    stream=s;actx=new AudioContext();an=actx.createAnalyser();an.fftSize=256;buf=new Uint8Array(an.frequencyBinCount);actx.createMediaStreamSource(s).connect(an);act("Microphone on")}
  catch{act("Microphone permission not given")}
});

/* HUD: rotating rings, projector base, voice waveform */
const fx=$("fx"),x=fx.getContext("2d");
function hud(ms){
  const t=ms/1000,d=Math.min(devicePixelRatio||1,2),w=fx.clientWidth,h=fx.clientHeight;
  if(fx.width!==(w*d|0)||fx.height!==(h*d|0)){fx.width=w*d;fx.height=h*d}
  x.setTransform(d,0,0,d,0,0);x.clearRect(0,0,w,h);x.strokeStyle=color;
  const cx=w/2,cy=h*.4,R=Math.min(w*.3,h*.38),busy=$("st").textContent!=="Ready";
  [[1,.16,1.3,.5],[1.09,-.1,.5,.35],[1.19,.06,2.2,.16]].forEach(([k,sp,len,al],i)=>{
    x.globalAlpha=al;x.lineWidth=i?1:2;
    for(let j=0;j<3;j++){const a=t*sp*(busy?4:1)+j*2.094;x.beginPath();x.arc(cx,cy,R*k,a,a+len*.7);x.stroke()}});
  x.globalAlpha=.3;x.lineWidth=1;
  for(let i=0;i<120;i++){const a=i/120*6.283+t*.03,r=R*.94;x.beginPath();x.moveTo(cx+Math.cos(a)*r,cy+Math.sin(a)*r);x.lineTo(cx+Math.cos(a)*(r+(i%10?4:10)),cy+Math.sin(a)*(r+(i%10?4:10)));x.stroke()}
  const base=h-56;
  for(let i=0;i<4;i++){const p=(t*.35+i/4)%1;x.globalAlpha=(1-p)*.55;x.beginPath();x.ellipse(cx,base,R*(.4+p*.75),R*(.07+p*.12),0,0,6.283);x.stroke()}
  if(an){an.getByteFrequencyData(buf);level=buf.reduce((a,b)=>a+b,0)/buf.length/128;window.holo.setLevel(level)}
  const st=$("st").textContent;
  x.globalAlpha=.85;x.lineWidth=2.5;x.lineCap="round";
  for(let i=-32;i<=32;i++){
    const v=an?buf[Math.abs(i)]/255:st==="Speaking"?Math.abs(Math.sin(t*9+i*.6)*Math.sin(t*3+i*.23)):.04;
    const len=2+v*34*(1-Math.abs(i)/40);x.beginPath();x.moveTo(cx+i*7,h-52-len/2);x.lineTo(cx+i*7,h-52+len/2);x.stroke()}
  requestAnimationFrame(hud);
}
requestAnimationFrame(hud);
