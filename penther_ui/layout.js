"use strict";
/* header Menu button, Voice / Notes tabs */
document.body.append($("fan"));
$("menu").onclick=e=>{e.stopPropagation();show("all",everything(),true)};
const tab=n=>{$("log").hidden=$("f").hidden=n;$("f").style.display=n?"none":"flex";$("notes").hidden=!n;
  $("tab-v").classList.toggle("main",!n);$("tab-n").classList.toggle("main",n)};
$("tab-v").onclick=()=>tab(false);$("tab-n").onclick=()=>tab(true);
try{$("notes").value=localStorage.getItem("penther.notes")||""}catch{}
$("notes").oninput=()=>{try{localStorage.setItem("penther.notes",$("notes").value)}catch{}};
