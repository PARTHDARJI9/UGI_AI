"use strict";
/* PENTHER World: live Earth with your location and real day / night.
   App hook: penther.setLocation(lat, lon, "City") */
(()=>{
const CITIES={Ahmedabad:[23.02,72.57],Gandhinagar:[23.22,72.65],Surat:[21.17,72.83],Vadodara:[22.31,73.18],Rajkot:[22.30,70.80],Bhavnagar:[21.76,72.15],Jamnagar:[22.47,70.06],Junagadh:[21.52,70.46],Anand:[22.56,72.95],Mehsana:[23.60,72.40],Bhuj:[23.24,69.67],Mumbai:[19.08,72.88],Delhi:[28.61,77.21],Bengaluru:[12.97,77.59]};
const g=id=>document.getElementById(id),cv=g("globe"),x=cv.getContext("2d"),R=Math.PI/180;
let me=null,lon0=75,lat0=18,drag=null,touched=0;
try{me=JSON.parse(localStorage.getItem("penther.loc"))}catch{}
for(const n in CITIES)g("city").append(new Option(n,n));
function place(lat,lon,name){
  lat=Number(lat);lon=Number(lon);if(!Number.isFinite(lat)||!Number.isFinite(lon))return;
  me={lat,lon,name:name||"Your location"};touched=0;
  try{localStorage.setItem("penther.loc",JSON.stringify(me))}catch{}
}
window.penther.setLocation=place;
g("city").onchange=e=>{const c=CITIES[e.target.value];if(c)place(c[0],c[1],e.target.value)};
g("locate").onclick=()=>{
  const fail=()=>g("where").textContent="Location na mali. Niche thi city pasand karo.";
  if(!navigator.geolocation)return fail();
  g("where").textContent="Location shodhu chhu…";
  navigator.geolocation.getCurrentPosition(p=>{
    const{latitude:a,longitude:o}=p.coords;
    const near=Object.entries(CITIES).map(([n,[la,lo]])=>[Math.hypot(la-a,(lo-o)*Math.cos(a*R))*111,n]).sort((p,q)=>p[0]-q[0])[0];
    g("city").value="";place(a,o,near[0]<40?near[1]:"Your location")},fail,{timeout:10000});
};
/* point under the sun right now (approximate, within about 1 degree) */
function sun(){
  const d=new Date(),day=(d-Date.UTC(d.getUTCFullYear(),0,0))/864e5,h=d.getUTCHours()+d.getUTCMinutes()/60;
  return{lat:-23.44*Math.cos(2*Math.PI*(day+10)/365),lon:(12-h)*15};
}
const vec=(la,lo)=>[Math.cos(la*R)*Math.cos(lo*R),Math.cos(la*R)*Math.sin(lo*R),Math.sin(la*R)];
function project(la,lo,r){
  const c=Math.cos(la*R),s=Math.sin(la*R),dl=(lo-lon0)*R,cl=Math.cos(lat0*R),sl=Math.sin(lat0*R);
  return[r*c*Math.sin(dl),-r*(cl*s-sl*c*Math.cos(dl)),sl*s+cl*c*Math.cos(dl)];
}
cv.onpointerdown=e=>{drag=[e.clientX,e.clientY];cv.setPointerCapture(e.pointerId)};
cv.onpointermove=e=>{if(!drag)return;lon0-=(e.clientX-drag[0])*.5;lat0=Math.max(-60,Math.min(60,lat0+(e.clientY-drag[1])*.4));drag=[e.clientX,e.clientY];touched=performance.now()};
cv.onpointerup=cv.onpointercancel=()=>drag=null;
cv.ondblclick=()=>touched=0;
const land=(window.LAND||[]);
let lastText=0;
function draw(ms){
  const t=ms/1000,d=Math.min(devicePixelRatio||1,2),S=cv.clientWidth;
  if(S){
    if(cv.width!==(S*d|0)){cv.width=cv.height=S*d}
    x.setTransform(d,0,0,d,0,0);x.clearRect(0,0,S,S);x.translate(S/2,S/2);
    const r=S*.4,col=typeof color==="string"?color:"#3cc4ff";
    if(!drag&&(!touched||ms-touched>5000)){          // swing gently around your place
      const lo=(me?me.lon:75)+Math.sin(t*.25)*28,la=me?me.lat*.7:18;
      lon0+=(((lo-lon0+540)%360)-180)*.04;lat0+=(la-lat0)*.04;
    }
    const halo=x.createRadialGradient(0,0,r*.8,0,0,r*1.22);
    halo.addColorStop(0,"rgba(30,90,170,.35)");halo.addColorStop(1,"rgba(30,90,170,0)");
    x.fillStyle=halo;x.beginPath();x.arc(0,0,r*1.22,0,7);x.fill();
    x.fillStyle="#07101f";x.beginPath();x.arc(0,0,r,0,7);x.fill();
    x.strokeStyle=col;x.lineWidth=1;x.globalAlpha=.5;x.stroke();
    const s=sun(),sv=vec(s.lat,s.lon);
    for(let i=0;i<land.length;i+=2){
      const lo=land[i],la=land[i+1],[px,py,z]=project(la,lo,r);if(z<=0)continue;
      const v=vec(la,lo),lit=v[0]*sv[0]+v[1]*sv[1]+v[2]*sv[2]>0;
      x.globalAlpha=(lit?.95:.55)*(.35+.65*z);x.fillStyle=lit?col:"#ffb547";
      const k=lit?1.7:1.2;x.fillRect(px-k/2,py-k/2,k,k);
    }
    // satellite orbit
    const a=t*.6,ox=Math.cos(a)*r*1.18,oy=Math.sin(a)*r*.38;
    x.save();x.rotate(-.45);x.globalAlpha=.35;x.strokeStyle=col;x.beginPath();x.ellipse(0,0,r*1.18,r*.38,0,0,7);x.stroke();
    if(Math.sin(a)>0||Math.hypot(ox,oy)>r){x.globalAlpha=1;x.fillStyle="#fff";x.beginPath();x.arc(ox,oy,2.5,0,7);x.fill()}
    x.restore();
    if(me){
      const[px,py,z]=project(me.lat,me.lon,r);
      if(z>0){
        x.strokeStyle="#ff5c7a";x.lineWidth=1.5;
        for(let i=0;i<3;i++){const p=(t*.6+i/3)%1;x.globalAlpha=1-p;x.beginPath();x.arc(px,py,3+p*18,0,7);x.stroke()}
        x.globalAlpha=1;x.beginPath();x.moveTo(px,py);x.lineTo(px,py-24);x.stroke();
        x.fillStyle="#ff5c7a";x.beginPath();x.arc(px,py-27,4.5,0,7);x.fill();
        x.fillStyle="#fff";x.beginPath();x.arc(px,py,2.5,0,7);x.fill();
      }
    }
    x.globalAlpha=1;
  }
  if(ms-lastText>1000){
    lastText=ms;
    if(me){
      const s=sun(),a=vec(me.lat,me.lon),b=vec(s.lat,s.lon),up=a[0]*b[0]+a[1]*b[1]+a[2]*b[2]>0;
      g("where").textContent=me.name;
      g("coords").textContent=Math.abs(me.lat).toFixed(2)+"° "+(me.lat<0?"S":"N")+", "+Math.abs(me.lon).toFixed(2)+"° "+(me.lon<0?"W":"E");
      g("sky").textContent=up?"☀ Tamare tyan atyare divas chhe":"☾ Tamare tyan atyare raat chhe";
    }
  }
  requestAnimationFrame(draw);
}
requestAnimationFrame(draw);
})();
