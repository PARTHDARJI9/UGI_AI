"use strict";
/* ===== Bridge to your app =====
   Set window.penther.backend = async (action, payload) => result   (see PROMPT.md) */
const call=async(action,payload={})=>{
  if(!window.penther.backend){toast("App sathe hju jodayu nathi: "+action);return null}
  try{const r=await window.penther.backend(action,payload);act("Done: "+action);return r}
  catch(e){toast("Error: "+e.message);return null}
};
const el=(tag,props={},...kids)=>{const n=Object.assign(document.createElement(tag),props);n.append(...kids);return n};
const store=(k,v)=>{try{if(v===undefined)return JSON.parse(localStorage.getItem("penther."+k))||[];localStorage.setItem("penther."+k,JSON.stringify(v))}catch{return[]}};
function toast(t){const n=el("div",{className:"toast",textContent:t,role:"status"});document.body.append(n);setTimeout(()=>n.remove(),2800)}

/* ===== Mood colours ===== */
const MOODS={calm:"#3cc4ff",listening:"#3ee6a8",thinking:"#a98bff",happy:"#ffc15e",love:"#ff7eb3",sad:"#6c8cff",alert:"#ff5c6c"};
let mood="calm",moodUntil=0;
function setMood(name,seconds=12){if(!MOODS[name])return;mood=name;moodUntil=Date.now()+seconds*1000}
function detectMood(t){
  if(/error|warning|danger|failed|alert|ચેતવણી|ભૂલ|खतरा|गलती/i.test(t))return"alert";
  if(/sorry|sad|unfortunately|દુઃખ|માફ|दुख|माफ़/i.test(t))return"sad";
  if(/love|dear|પ્રેમ|प्यार|❤/i.test(t))return"love";
  if(/great|happy|congrat|nice|done|awesome|સરસ|ખુશ|અભિનંદન|खुश|बधाई|😊|🎉/i.test(t))return"happy";
  return"calm";
}
window.penther.setMood=setMood;
let shown=[60,196,255],base="#3cc4ff";
const rgbOf=h=>{const n=parseInt(h.slice(1),16);return[n>>16,n>>8&255,n&255]};
(function tint(){
  const s=$("st").textContent;
  if(Date.now()>moodUntil&&s!=="Speaking")mood="calm";
  const key=s.startsWith("Listening")?"listening":s.startsWith("Thinking")?"thinking":mood;
  const to=rgbOf(key==="calm"?base:MOODS[key]);
  shown=shown.map((v,i)=>v+(to[i]-v)*.08);
  const hex="#"+shown.map(v=>Math.round(v).toString(16).padStart(2,"0")).join("");
  if(hex!==color){color=hex;window.holo.setColor(hex);document.documentElement.style.setProperty("--cy",hex)}
  $("mood").textContent="Mood: "+key;
  requestAnimationFrame(tint);
})();
document.querySelectorAll(".sw").forEach(b=>b.onclick=()=>{base=rgb2hex(b.style.getPropertyValue("--s"));
  document.querySelectorAll(".sw").forEach(x=>x.setAttribute("aria-pressed",x===b))});
function rgb2hex(c){return c.trim()}

/* ===== Chat ===== */
const speakReply=reply;
reply=function(t){setMood(detectMood(t),30);speakReply(t)};
const demoAsk=ask;
ask=async function(q){
  if(!window.penther.backend)return demoAsk(q);
  window.holo.stop();add(q,"u");set("thinking","Thinking…");
  const r=await call("chat",{text:q});
  if(r){add(String(r));setMood(detectMood(String(r)),30);if(!window.__pyVoiceActive)reply(String(r));}
  else set("idle","Ready");
};
if($("mic")){
  $("mic").onclick=()=>{
    if(!window.penther.backend)return;
    window.holo.stop();
    const on=$("mic").classList.toggle("on");
    set(on?"listening":"idle",on?"Listening…":"Ready");
    call("voice.toggle",{on});
  };
}

/* ===== Page building blocks ===== */
const panel=(title,...kids)=>el("div",{className:"card"},el("h2",{textContent:title}),...kids);
const note=t=>el("p",{className:"date",textContent:t});
const btn=(label,fn,cls="btn")=>el("button",{className:cls,type:"button",textContent:label,onclick:fn});
const field=(ph,type="text")=>el("input",{className:"in",placeholder:ph,type,ariaLabel:ph});
const output=()=>el("pre",{className:"out",textContent:"Result ahiya dekhashe."});
const run=(out,action,payload)=>async()=>{const r=await call(action,payload?.());if(r!=null)out.textContent=typeof r==="string"?r:JSON.stringify(r,null,2)};
function actions(title,desc,list){const o=output();return panel(title,note(desc),
  el("div",{className:"row"},...list.map(([l,a])=>btn(l,run(o,a)))),o)}
function listPanel(key,title,ph,withTime){
  const ul=el("ul",{className:"list"}),text=field(ph),when=withTime&&field("Time","datetime-local");
  const syncBackend=(items,addedText)=>{
    if(!window.penther.backend)return;
    if(key==="memory"&&addedText)call("memory.add",{text:addedText});
    if(key==="tasks")call("tasks.save",{items});
    if(key==="plan")call("plan.save",{items});
  };
  const draw=()=>{const items=store(key);ul.replaceChildren(...items.map((it,i)=>{
    const c=el("input",{type:"checkbox",checked:it.done,ariaLabel:"Done",onchange:()=>{items[i].done=c.checked;store(key,items);syncBackend(items);draw()}});
    return el("li",{className:it.done?"done":""},c,el("span",{textContent:it.text+(it.when?"  ·  "+new Date(it.when).toLocaleString("en-IN"):"")}),
      btn("Delete",()=>{const rem=items.splice(i,1)[0];store(key,items);syncBackend(items);if(key==="memory"&&window.penther.backend&&rem)call("memory.delete",{text:rem.text});draw()},"link"))}));
    if(!items.length)ul.append(el("li",{className:"date",textContent:"Haju kai nathi. Upar thi umero."}))};
  const form=el("form",{className:"row",onsubmit:e=>{e.preventDefault();if(!text.value.trim())return;
    const val=text.value.trim();const items=store(key);items.push({text:val,when:when?when.value:"",done:false});store(key,items);syncBackend(items,val);text.value="";draw()}},
    text,...(when?[when]:[]),el("button",{className:"btn main",textContent:"Add"}));
  draw();
  if(window.penther.backend){
    window.penther.backend("dashboard.sync",{}).then(d=>{
      if(d&&Array.isArray(d[key])){store(key,d[key]);draw();}
    }).catch(()=>{});
  }
  return panel(title,form,ul);
}
setInterval(()=>{const t=store("tasks");let hit=false;
  t.forEach(x=>{if(x.when&&!x.done&&!x.told&&new Date(x.when)<=Date.now()){x.told=hit=true;toast("Reminder: "+x.text);setMood("alert");window.holo.speak(x.text)}});
  if(hit)store("tasks",t)},5000);
let cam;
const stopCam=()=>{cam?.getTracks().forEach(t=>t.stop());cam=null};
function quick(cards){return cards.map(([t,d,a])=>actions(t,d,a))}

/* ===== Pages ===== */
const PAGES={
"Neural Voice AI":()=>[panel("Voice conversation",note("Mic dabavi ne bolo. Jawab hologram bolshe."),
  el("div",{className:"row"},btn("Start / stop mic",()=>{$("mic").click();call("voice.toggle",{on:$("mic").classList.contains("on")})},"btn main"),btn("Stop speaking",()=>{window.holo.stop();set("idle","Ready")}))),
  (()=>{const i=field("Lakho je hologram bole");return panel("Speak test",i,el("div",{className:"row"},btn("Speak",()=>i.value.trim()&&reply(i.value),"btn main")))})()],
"Vision Center":()=>{const v=el("video",{autoplay:true,muted:true,playsInline:true,className:"video"}),o=output();
  return[panel("Camera",v,el("div",{className:"row"},
    btn("Start camera",async()=>{try{stopCam();cam=await navigator.mediaDevices.getUserMedia({video:true});if(!v.isConnected)return stopCam();v.srcObject=cam}catch{toast("Camera permission mali nahi")}},"btn main"),
    btn("Stop",stopCam),
    btn("Analyse frame",run(o,"vision.analyse",()=>{const c=el("canvas",{width:v.videoWidth,height:v.videoHeight});if(v.videoWidth)c.getContext("2d").drawImage(v,0,0);return{image:v.videoWidth?c.toDataURL("image/jpeg",.8):null}})))),panel("Result",o)]},
"Specialist Agents":()=>["Coder","Researcher","Writer","Teacher","Planner","Translator"].map(n=>{const i=field("Task for "+n),o=output();
  return panel(n+" agent",i,el("div",{className:"row"},btn("Run",run(o,"agent.run",()=>({agent:n,task:i.value})),"btn main")),o)}),
"Gesture Control":()=>quick([["Gesture tracking","Camera thi haath na gesture.",[["Start","gesture.start"],["Stop","gesture.stop"]]],["Gestures","Set karela gesture juo.",[["Show list","gesture.list"]]]]),
"Hybrid Control":()=>quick([["Voice + gesture","Banne sathe control.",[["Enable","hybrid.start"],["Disable","hybrid.stop"]]]]),
"Automation Center":()=>{const i=field("Command, dakhla tarike: open notepad"),o=output();return[panel("Run a command",i,
  el("div",{className:"row"},btn("Run",()=>{if(i.value.trim()&&confirm("Aa command chalavu? "+i.value))run(o,"automation.run",()=>({command:i.value}))()},"btn main")),o),
  ...quick([["Routines","Save karela routines.",[["Show","automation.list"]]]])]},
"Desktop Remote":()=>quick([["Remote access","Fakt tamara potana device mate.",[["Start","remote.start"],["Stop","remote.stop"],["Status","remote.status"]]]]),
"Smart Planner":()=>[listPanel("plan","Aaj no plan","Kayu kaam?")],
"Tasks & Reminders":()=>[listPanel("tasks","Tasks and reminders","Task lakho",true)],
"Memory Vault":()=>[listPanel("memory","Yaad rakhvani vaato","Kai pan lakho")],
"File Intelligence":()=>{const o=output(),i=field("File","file");i.onchange=async()=>{const f=i.files[0];if(!f)return;
  o.textContent=f.name+"\n"+(f.size/1024).toFixed(1)+" KB\n\n"+(/\.(txt|md|py|js|json|csv|html|log)$/i.test(f.name)?await f.slice(0,3000).text():"Preview fakt text files mate.")};
  return[panel("File joi lo",i,o),...quick([["Ask about files","Python thi search / summary.",[["Pick and summarise","files.summarise"]]]])]},
"Live PC Telemetry":()=>{const o=output();return[panel("Live stats",note("Dashboard na gauges pan aa j data vapre chhe."),el("div",{className:"row"},btn("Refresh",run(o,"telemetry.get"),"btn main")),o)]},
"Security Vault":()=>quick([["Vault","Passwords browser ma save thata nathi. Tamari app ni vault vaprashe.",[["Unlock","vault.unlock"],["Lock","vault.lock"]]]]),
"Settings":()=>{const u=field("Ollama model name");u.value="qwen2.5:1.5b";return[panel("AI model",u,el("div",{className:"row"},btn("Save",()=>call("settings.save",{model:u.value}),"btn main"))),
  panel("Microphone and voice",el("div",{className:"row"},btn("Test voice",()=>reply("નમસ્તે! હું PENTHER છું."))))]},
"Character":()=>[panel("Mood preview",note("Mood pramane hologram no color badlay chhe."),
  el("div",{className:"row"},...Object.keys(MOODS).map(m=>{const b=btn(m,()=>setMood(m));b.style.borderColor=MOODS[m];return b})))]
};

/* ===== Navigation: the hologram moves to a small avatar on other pages ===== */
const view=$("view"),mini=$("mini"),glc=$("gl"),home=glc.parentElement;
window.onPentherNavigate=name=>{
  stopCam();
  const page=PAGES[name],dash=!page;
  document.body.classList.toggle("paged",!dash);
  $("page").textContent=dash?"Dashboard":name;
  if(dash){home.insertBefore(glc,home.querySelector(".node"));view.replaceChildren();wires()}
  else{mini.prepend(glc);view.replaceChildren(el("h1",{textContent:name}),el("div",{className:"grid"},...page()))}
};
