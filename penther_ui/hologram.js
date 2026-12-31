
(()=>{

"use strict";
const $=id=>id==="gl"?document.getElementById("gl"):{set textContent(t){console.warn(t)}};
/* ---------- hologram girl: portrait brought to life in WebGL ---------- */
const DEFAULT_IMG=window.GIRL_IMG;
const DEFAULT_PTS=[[.417,.329],[.578,.329],[.500,.436]]; // left eye, right eye, mouth
let pts=DEFAULT_PTS,aspect=150/199;
const cv=$("gl"),gl=cv.getContext("webgl",{alpha:true,premultipliedAlpha:true});
if(!gl) $("cap").textContent="Aa browser ma WebGL chalu nathi.";
const U={};
if(gl){
const vs=`attribute vec2 p;uniform vec2 scale;varying vec2 v;
void main(){v=vec2(p.x*.5+.5,.5-p.y*.5);gl_Position=vec4(p*scale,0.,1.);}`;
const fs=`precision highp float;varying vec2 v;
uniform sampler2D tex;uniform vec3 col;uniform vec2 eL,eR,mo;
uniform float shape,T,mouth,blink,yaw,pitch,boot,think,energy,asp;
float rnd(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
float blob(vec2 p,vec2 c,vec2 r){vec2 d=(p-c)/r;return exp(-dot(d,d));}
void main(){
 vec2 uv=v;
 float eyeD=abs(eR.x-eL.x);
 vec2 face=vec2((eL.x+eR.x)*.5,mix(eL.y,mo.y,.35));
 // head turn: nearer parts (face, nose) move more than hair and shoulders
 float head=blob(uv,face,vec2(eyeD*1.7,eyeD*1.55));
 float nose=blob(uv,face,vec2(eyeD*.55,eyeD*.6));
 uv-=vec2(yaw,pitch)*(head*.020+nose*.012);
 uv.y+=sin(T*1.5)*.0022*smoothstep(.45,.9,v.y);
 // flowing hair
 float hair=(1.-head)*smoothstep(.15,.6,v.y)*smoothstep(.06,.2,abs(v.x-.5));
 uv.x+=sin(T*1.4+v.y*17.)*.0045*hair;
 uv.x+=step(.992,sin(T*.8)*sin(v.y*11.+T*6.))*.012;
 float lipArea=blob(uv,mo,vec2(eyeD*.42,eyeD*.22));
 uv.x=mo.x+(uv.x-mo.x)*(1.-shape*.22*lipArea*smoothstep(0.,.12,abs(shape)));
 // talking: lower lip and chin move down
 vec2 md=uv-mo;
 float wide=smoothstep(eyeD*.42,0.,abs(md.x));
 float low=smoothstep(-.003,.004,md.y)*smoothstep(eyeD*.75,eyeD*.15,md.y);
 float open=mouth*eyeD*.13*wide;
 uv.y-=open*low;
 float cavity=blob(v,mo+vec2(0.,open*.5),vec2(eyeD*.23,open*.55+.0005))*smoothstep(0.,.15,mouth);
 vec3 src=texture2D(tex,uv).rgb;
 // blink: cover each eye with nearby skin and draw the closed lash line
 float lash=0.;
 for(int i=0;i<2;i++){vec2 e=i==0?eL:eR;vec2 d=(uv-e)/vec2(eyeD*.25,eyeD*.13);
   float m=smoothstep(1.25,.6,length(d))*smoothstep(.05,.7,blink);
   vec3 skin=texture2D(tex,vec2(uv.x,e.y+eyeD*.25+(uv.y-e.y)*.25)).rgb;
   src=mix(src,skin,m);
   float curve=(uv.y-e.y)/(eyeD*.13)-.35*(1.-d.x*d.x);
   lash=max(lash,smoothstep(.22,0.,abs(curve))*smoothstep(1.,.6,abs(d.x))*smoothstep(.6,1.,blink));}
 float l=dot(src,vec3(.22,.5,.28));
 l=clamp((l-.015)*1.2,0.,1.);
 l*=1.-cavity*.8; l*=1.-lash*.65;
 float glow=(texture2D(tex,uv+vec2(.012,0.)).b+texture2D(tex,uv-vec2(.012,0.)).b)*.5;
 float scan=.92+.08*sin(v.y*620.-T*7.);
 float sweep=smoothstep(.05,0.,abs(v.y-(mod(T*(.22+think*.9),1.6)-.3)));
 vec3 c=col*(l*1.05+glow*.06)+vec3(1.)*smoothstep(.62,1.,l)*.35;
 c*=scan*(.95+.05*sin(T*23.));
 c+=col*l*(sweep*.55+energy*.6);
 // twinkling light particles
 vec2 cell=floor(vec2(v.x*asp,v.y+T*.018)*170.);
 float sp=step(.985-energy*.03,rnd(cell))*pow(.5+.5*sin(T*3.+rnd(cell+7.)*6.28),4.);
 c+=col*sp*smoothstep(.02,.2,glow)*1.3;
 // assemble from the bottom up, soft edges
 float build=smoothstep(0.,.08,boot*1.2-(1.-v.y)-rnd(floor(v*140.))*.1);
 float edge=smoothstep(0.,.08,v.x)*smoothstep(1.,.92,v.x)*smoothstep(1.,.82,v.y);
 c*=build*edge;
 float body=dot(src,vec3(.22,.5,.28))*.5+glow*.5;
 float solid=smoothstep(.06,.22,body)*build*edge;
 gl_FragColor=vec4(c,clamp(max(solid,max(c.r,max(c.g,c.b))),0.,1.));
}`;
const sh=(t,src)=>{const o=gl.createShader(t);gl.shaderSource(o,src);gl.compileShader(o);
  if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(o));return o};
const pr=gl.createProgram();gl.attachShader(pr,sh(gl.VERTEX_SHADER,vs));gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,fs));gl.linkProgram(pr);gl.useProgram(pr);
gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);
const a=gl.getAttribLocation(pr,"p");gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,2,gl.FLOAT,false,0,0);
for(const n of "shape scale col eL eR mo T mouth blink yaw pitch boot think energy asp".split(" "))U[n]=gl.getUniformLocation(pr,n);
gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
for(const [k,x] of [["WRAP_S","CLAMP_TO_EDGE"],["WRAP_T","CLAMP_TO_EDGE"],["MIN_FILTER","LINEAR"],["MAG_FILTER","LINEAR"]])gl.texParameteri(gl.TEXTURE_2D,gl["TEXTURE_"+k],gl[x]);
}
function setPortrait(src){
  const im=new Image();
  im.onload=()=>{aspect=im.width/im.height;
    const k=Math.min(1,1600/Math.max(im.width,im.height)),c=document.createElement("canvas");
    c.width=im.width*k;c.height=im.height*k;c.getContext("2d").drawImage(im,0,0,c.width,c.height);
    gl?.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,c)};
  im.src=src;
}
setPortrait(DEFAULT_IMG);


/* API: holo.setState("idle"|"listening"|"thinking"|"speaking"), holo.setLevel(0..1) */
/* lip sync: text -> mouth shapes [open, width, milliseconds] */
function visemes(text){
  const out=[];
  for(let i=0;i<text.length;i++){
    let ch=text[i].toLowerCase();const code=ch.charCodeAt(0);
    if(code>=0x0A80&&code<=0x0AFF)ch=String.fromCharCode(code-0x180); // Gujarati -> Devanagari
    const next=text.charCodeAt(i+1);let v;
    if(/[\s.,!?;:\u0964-]/.test(ch))v=[0,0,/[.!?\u0964]/.test(ch)?260:70];
    else if(/[mbp\u092a-\u092e]/.test(ch))v=[.02,0,75];
    else if(/[aआा]/.test(ch))v=[1,.1,120];
    else if(/[eiइईएऐिीेै]/.test(ch))v=[.45,.9,100];
    else if(/[ouwउऊओऔुूोौव]/.test(ch))v=[.55,-1,105];
    else if(/[अ]/.test(ch))v=[.7,.1,100];
    else if(/[fv\u092b]/.test(ch))v=[.15,.3,70];
    else if(/[\u093c\u094d\u0902\u0903\u0abc\u0acd]/.test(ch))v=[.15,0,35];
    else v=[.28,.2,60];
    out.push({i,o:v[0],w:v[1],d:v[2]});
    // a bare Indic consonant carries an inherent "a"
    const nx=next>=0x0A80&&next<=0x0AFF?next-0x180:next;
    if(ch>="क"&&ch<="ह"&&!(nx>=0x093e&&nx<=0x094d))out.push({i,o:.65,w:.1,d:75});
  }
  return out;
}
let lip=null,ext=null,shape=0;
function startLip(text,ms){
  const q=visemes(text),total=q.reduce((a,b)=>a+b.d,0)||1,k=ms?ms/total:1;
  let at=0;for(const v of q){v.at=at;at+=v.d*k}
  return lip={q,end:at,t0:performance.now(),voice:false};
}
function lipNow(){
  if(!lip)return null;
  let e=performance.now()-lip.t0;
  if(e>lip.end){if(!lip.voice){const done=lip.done;lip=null;done?.();return null}e=e%lip.end}
  let n=0;while(n<lip.q.length-1&&lip.q[n+1].at<=e)n++;
  return lip.q[n];
}
function stopSpeech(){window.speechSynthesis?.cancel();lip=null;ext=null}
function speak(text,done){
  stopSpeech();state="speaking";
  const gu=/[\u0A80-\u0AFF]/.test(text),hi=/[\u0900-\u097F]/.test(text);
  let lang=gu?"gu-IN":hi?"hi-IN":"en-IN",say=text;
  const voices=window.speechSynthesis?.getVoices()||[];
  if(gu&&!voices.some(v=>v.lang.startsWith("gu"))){ // no Gujarati voice: read it with a Hindi voice
    lang="hi-IN";say=text.replace(/[\u0A80-\u0AFF]/g,c=>String.fromCharCode(c.charCodeAt(0)-0x180))}
  const me=startLip(say);
  const finish=()=>{if(lip!==me)return;lip=null;state="idle";done?.()};
  me.done=()=>{state="idle";done?.()};
  if(!window.speechSynthesis)return;
  const u=new SpeechSynthesisUtterance(say);u.lang=lang;u.rate=.95;
  const same=voices.filter(v=>v.lang.replace("_","-").startsWith(lang.slice(0,2)));
  const female=same.find(v=>/female|neerja|swara|dhwani|heera|kalpana|zira|aria|jenny/i.test(v.name));
  if(female||same[0])u.voice=female||same[0];
  u.onstart=()=>{if(lip===me){me.voice=true;me.t0=performance.now()}};
  u.onboundary=e=>{if(lip!==me)return;const v=me.q.find(v=>v.i>=e.charIndex);if(v)me.t0=performance.now()-v.at};
  u.onend=finish;
  u.onerror=()=>{me.voice=false}; // no usable voice: let the lips finish on their own
  speechSynthesis.speak(u);
}
let state="idle",level=0,mouth=0,blink=0,next=2,yaw=0,pitch=0,mx=0,my=0,moved=-9;
let rgb=[60/255,196/255,1];window.holo={speak,stop(){stopSpeech();state="idle"},
  /* for your app's own voice (Python TTS) */
  lipsync(text,seconds,done){stopSpeech();state="speaking";startLip(text,seconds*1000).done=()=>{state="idle";done?.()}},
  setMouth(v){ext={v:Math.max(0,Math.min(1,+v||0)),t:performance.now()}},setColor(c){const n=parseInt(c.slice(1),16);rgb=[(n>>16)/255,(n>>8&255)/255,(n&255)/255]},setState(s){state=s;if(s!=="listening")level=0},setLevel(v){level=Math.max(0,Math.min(1,+v||0))}};
addEventListener("pointermove",e=>{mx=e.clientX/innerWidth*2-1;my=e.clientY/innerHeight*2-1;moved=performance.now()/1000});
function frame(ms){
  const t=ms/1000,talk=state==="speaking";
  const now=lipNow(),live=ext&&performance.now()-ext.t<200?ext.v:null;
  const target=live??now?.o??0;
  shape+=((now?.w??0)-shape)*.3;
  mouth+=(target-mouth)*.45;
  if(t>next){blink=Math.sin(Math.min(1,(t-next)/.18)*Math.PI);if(t>next+.18){blink=0;next=t+2+Math.random()*4}}
  const follow=t-moved<4;
  yaw+=((follow?mx*.45:Math.sin(t*.45)*.28)-yaw)*.05;
  pitch+=((follow?my*.2:Math.sin(t*.7)*.04)-pitch)*.05;
  if(gl){
    const dpr=Math.min(devicePixelRatio||1,2),w=cv.clientWidth*dpr|0,h=cv.clientHeight*dpr|0;
    if(cv.width!==w||cv.height!==h){cv.width=w;cv.height=h;gl.viewport(0,0,w,h)}
    let sy=.98,sx=sy*aspect*h/(w||1);if(sx>1){sy/=sx;sx=1}
    const set=(k,v)=>gl.uniform1f(U[k],v);
    gl.uniform3f(U.col,...rgb);
    gl.uniform2f(U.scale,sx,sy);gl.uniform2fv(U.eL,pts[0]);gl.uniform2fv(U.eR,pts[1]);gl.uniform2fv(U.mo,pts[2]);
    set("T",t);set("shape",shape);set("mouth",mouth);set("blink",blink);set("yaw",yaw);set("pitch",pitch);set("asp",aspect);
    set("boot",Math.min(1,t/2));set("think",state==="thinking"?1:0);
    set("energy",state==="listening"?level:talk?mouth*.12:0);
    gl.drawArrays(gl.TRIANGLE_STRIP,0,4);
  }
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);

})();
