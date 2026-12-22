"use strict";
const $ = id => document.getElementById(id);
const steps = ["Game & voice runtime","Ollama runtime","Lumi AI model","Speech recognition","Voice models","Lumi AI backend","AI warm-up","Service verification"];
const screenshots = [
 ["single-player.webp","Single-player combat"],["level-selection.webp","Three arenas"],["lumi-chat-en.webp","Meet Lumi"],["multiplayer-gameplay.webp","Two-player duel"],["lumi-voice.webp","Voice conversation"],["performance-analysis.webp","Match analysis"],["lumi-chat-ar.webp","Arabic conversation"],["game-modes.webp","Game modes"],["main-menu.webp","Main menu"],["multiplayer-connection.webp","Network connection"],["multiplayer-lobby.webp","Multiplayer lobby"],["lumi-chat-interface.webp","AI chat"]
];
let galleryIndex=0, previousFocus=null;
function gallery(){
 $("gallery").replaceChildren();
 for(let i=0;i<3;i++){
  const [file,title]=screenshots[(galleryIndex+i)%screenshots.length];
  const b=document.createElement("button");b.className="gallery-card";b.style.animationDelay=(i*70)+"ms";
  const img=document.createElement("img");img.src="assets/"+file;img.alt=title;
  const label=document.createElement("span");label.textContent=title;const arrow=document.createElement("b");arrow.textContent="↗";label.append(arrow);
  b.append(img,label);b.onclick=()=>{previousFocus=b;$("largeImage").src=img.src;$("largeImage").alt=title;$("largeCaption").textContent=title;$("lightbox").hidden=false;$("closeLightbox").focus();};$("gallery").append(b);
 }
}
function closeGallery(){ $("lightbox").hidden=true; previousFocus?.focus(); }
$("prevGallery").onclick=()=>{galleryIndex=(galleryIndex+screenshots.length-3)%screenshots.length;gallery()};
$("nextGallery").onclick=()=>{galleryIndex=(galleryIndex+3)%screenshots.length;gallery()};
$("closeLightbox").onclick=closeGallery;
$("lightbox").onclick=e=>{if(e.target===$("lightbox"))closeGallery()};
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&!$("lightbox").hidden)closeGallery()});
gallery();
let reduced=matchMedia("(prefers-reduced-motion: reduce)").matches;
function setReduced(value){reduced=value;document.documentElement.classList.toggle("reduced",reduced);$("motion").setAttribute("aria-pressed",String(reduced));$("motionLabel").textContent=reduced?"Motion off":"Motion on";}
$("motion").onclick=()=>setReduced(!reduced);setReduced(reduced);
const profiles={
 idle:["GAME LAUNCHER","Your next duel<br>awaits.","Prepare your game and Lumi's AI features, then enter the arena.","Prepare game","✦","Awaiting setup"],
 preparing:["AI INITIALIZATION","Awakening<br>Lumi.","Preparing local AI services. Keep this window open until setup finishes.","Preparing…","✧","Preparing services"],
 ready:["READY TO PLAY","Enter the<br>arena.","The game and Lumi's AI services are ready. Your duel begins now.","Play Match-3 Duel","▶","AI services ready"],
 playing:["DUEL IN PROGRESS","The battle<br>is yours.","Match-3 Duel is running. Lumi is available inside the game.","Game running…","✦","Game running"],
 cleaning:["CLOSING SESSION","Until the<br>next duel.","Stopping the services started by this launcher.","Finishing…","✧","Stopping services"],
 finished:["SESSION COMPLETE","Another<br>duel?","Your game has closed and managed services are stopped.","Prepare again","✦","Session ended"],
 error:["SETUP INTERRUPTED","Let's try<br>again.","Check the message below and the logs before retrying.","Retry setup","↻","Setup interrupted"]
};
let readySince=0;
let state={phase:"idle",step:0,completed:0,message:"First setup may download several GB of AI files.",download:null}, api=null, preview=false;
function render(next){
 const changed=state.phase!==next.phase&&Object.prototype.hasOwnProperty.call(next,"phase");
 state={...state,...next};
 if(changed){
  document.body.dataset.phase=state.phase;
  const heading=document.querySelector(".status-heading");
  heading.classList.remove("phase-enter");void heading.offsetWidth;heading.classList.add("phase-enter");
  if(state.phase==="ready") readySince=performance.now();
 }
 const p=profiles[state.phase]||profiles.error;
 $("stateKicker").textContent=p[0];$("headline").innerHTML=p[1];$("description").textContent=p[2];$("buttonLabel").textContent=p[3];$("buttonIcon").textContent=p[4];$("availability").textContent=p[5];
 const busy=["preparing","cleaning"].includes(state.phase);
 $("primary").disabled=busy||state.phase==="playing";$("primary").classList.toggle("busy",busy);
 $("statusDot").className="status-dot "+(state.phase==="error"?"error":state.phase==="ready"||state.phase==="playing"?"ready":busy?"active":"");
 $("stepCount").textContent=state.completed+" / 8";
 $("stepLabel").textContent=state.phase==="ready"||state.phase==="playing"?"Preparation complete":"Preparation";
 $("progressFill").style.width=(state.completed/8*100)+"%";
 document.querySelector(".progress-track").setAttribute("aria-valuenow",state.completed);
 document.querySelector(".progress-track").classList.toggle("busy",state.phase==="preparing");
 $("tasks").replaceChildren(...steps.map((name,i)=>{
  const n=i+1,done=n<=state.completed,active=n===state.step&&state.phase==="preparing",failed=n===state.step&&state.phase==="error"&&!done;
  const div=document.createElement("div");div.className="task "+(done?"done":active?"active":failed?"failed":"");
  const mark=document.createElement("span");mark.className="task-icon";mark.textContent=done?"✓":failed?"!":"";
  const label=document.createElement("span");label.textContent=name;
  const st=document.createElement("span");st.className="task-state";st.textContent=done?"Ready":active?"Working":failed?"Failed":"Pending";
  div.append(mark,label,st);return div;
 }));
 $("activityText").textContent=state.message;
 const dl=state.download;
 $("downloadProgress").hidden=!(dl&&state.phase==="preparing");
 if(dl){$("downloadName").textContent=dl.name;$("downloadPercent").textContent=dl.percent+"%";$("downloadFill").style.width=dl.percent+"%"}
 $("footnote").textContent=preview?"Simulated setup · does not launch the game.":state.phase==="ready"?"No API key required.":state.phase==="playing"?"Close the game to return here.":"Already downloaded files will be reused.";
}
function localPreview(){
 preview=true;$("previewBadge").hidden=false;$("minimize").hidden=true;$("close").hidden=true;$("logs").hidden=true;
 render({message:"Preview only. Select Prepare game to see the setup animation."});
 let token=0;
 api={
  prepare(){
   const id=++token;render({phase:"preparing",completed:0,step:1,message:"Preview · validating game files",download:null});
   let n=1;
   function advance(){
    if(id!==token)return;
    if(n===8){render({phase:"ready",step:8,completed:8,message:"Preview · all services ready",download:null});return;}
    n++;render({phase:"preparing",step:n,completed:n-1,message:"Preview · "+steps[n-1],download:null});
    if(n===3||n===5){
      let pct=0;
      const t=setInterval(()=>{if(id!==token||state.step!==n){clearInterval(t);return;}pct+=20;render({download:{name:n===3?"Preview model":"Preview voice models",percent:pct}});if(pct>=100)clearInterval(t)},100);
    }
    setTimeout(advance,n===3||n===5?1000:600);
   }
   setTimeout(advance,650);
  },
  play(){render({phase:"playing",step:8,completed:8,message:"Preview · game launch animation",download:null});setTimeout(()=>{render({phase:"finished",step:0,completed:0,message:"Preview · session finished.",download:null});},2600)}
 };
}
function connect(){
 if(window.qt&&qt.webChannelTransport&&typeof QWebChannel!=="undefined"){
  new QWebChannel(qt.webChannelTransport,channel=>{
   api=channel.objects.launcher;
   api.stateChanged.connect(json=>{try{render(JSON.parse(json))}catch(e){console.error(e)}});
   api.requestState();
  });
 }else if(window.qt){render({phase:"error",message:"Could not connect to the desktop launcher. Restart the application."});$("primary").disabled=true;}
 else localPreview();
}
$("primary").onclick=()=>{if(!api)return;if(state.phase==="ready"){api.play()}else if(["idle","finished","error"].includes(state.phase)){api.prepare()}};
$("logs").onclick=()=>api?.openLogs?.();$("minimize").onclick=()=>api?.minimize?.();$("close").onclick=()=>api?.closeWindow?.();
$("drag").addEventListener("pointerdown",e=>{if(e.button===0)api?.beginMove?.()});
render(state);connect();

// Original procedural crystal artwork. The geometry is rendered in 3D perspective
// on a 2D canvas, and never depends on a CDN, GPU shader, or external service.
const canvas=$("magic"), ctx=canvas.getContext("2d");
let w=1,h=1,dpr=1,mouseX=0,mouseY=0,px=0,py=0,visible=true;
let startTime=performance.now(),last=0;
const palette=["#ee6677","#68b4ff","#63e5b3","#f7cb74","#ba92ff"];
const stars=Array.from({length:85},(_,i)=>({x:((Math.sin(i*127.1+3)*43758.5453)%1+1)%1,y:((Math.sin(i*311.7+13)*19341.123)%1+1)%1,r:.35+((i*7)%11)/11*1.15,p:i*1.71}));
function resize(){
 const rect=canvas.getBoundingClientRect();w=rect.width||1;h=rect.height||1;dpr=Math.min(devicePixelRatio||1,2);
 canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);ctx.setTransform(dpr,0,0,dpr,0,0)
}
new ResizeObserver(resize).observe(canvas);resize();
canvas.parentElement.addEventListener("pointermove",e=>{const r=canvas.getBoundingClientRect();mouseX=(e.clientX-r.left)/w-.5;mouseY=(e.clientY-r.top)/h-.5});
canvas.parentElement.addEventListener("pointerleave",()=>{mouseX=mouseY=0});
document.addEventListener("visibilitychange",()=>{visible=!document.hidden});
function line(x1,y1,x2,y2,c,width=1){ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.strokeStyle=c;ctx.lineWidth=width;ctx.stroke()}
function glow(x,y,r,rgb,a){let g=ctx.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,`rgba(${rgb},${a})`);g.addColorStop(.35,`rgba(${rgb},${a*.35})`);g.addColorStop(1,`rgba(${rgb},0)`);ctx.fillStyle=g;ctx.fillRect(x-r,y-r,r*2,r*2)}
const ringN=6;
function mesh(){
 const v=[[0,-1.5,0]];
 for(let i=0;i<ringN;i++){let a=i*2*Math.PI/ringN;v.push([Math.cos(a)*.61,-.83,Math.sin(a)*.61])}
 for(let i=0;i<ringN;i++){let a=i*2*Math.PI/ringN;v.push([Math.cos(a)*.98,-.16,Math.sin(a)*.98])}
 for(let i=0;i<ringN;i++){let a=i*2*Math.PI/ringN;v.push([Math.cos(a)*.60,.72,Math.sin(a)*.60])}
 v.push([0,1.55,0]);
 const f=[];
 for(let i=0;i<ringN;i++){
  let j=(i+1)%ringN;
  f.push([0,1+i,1+j],[1+i,7+i,7+j],[1+i,7+j,1+j],[7+i,13+i,13+j],[7+i,13+j,7+j],[13+i,19,13+j]);
 }
 return {v,f}
}
const crystal=mesh();
function gem(cx,cy,size,rot,color,tilt=.14,main=false){
 let c=Math.cos(rot),s=Math.sin(rot),ct=Math.cos(tilt),st=Math.sin(tilt);
 const pts=crystal.v.map(([x,y,z])=>{let a=x*c+z*s,b=-x*s+z*c;let yy=y*ct-b*st,zz=y*st+b*ct;let scale=1/(1+zz*.13);return {x:cx+a*size*scale,y:cy+yy*size*scale,z:zz}});
 const faces=crystal.f.map((f,i)=>({f,i,z:f.reduce((a,j)=>a+pts[j].z,0)/3})).sort((a,b)=>b.z-a.z);
 const rgb=[parseInt(color.slice(1,3),16),parseInt(color.slice(3,5),16),parseInt(color.slice(5,7),16)];
 if(main)glow(cx,cy,size*2.2,rgb.join(","),.30);
 for(const face of faces){
  const q=face.f.map(i=>pts[i]),z=face.z;
  let lighting=Math.max(.22,Math.min(1.25,.73-z*.52+Math.sin(face.i*4.13)*.15));
  let tone=rgb.map(k=>Math.round(Math.min(255,k*lighting+12)));
  const minY=Math.min(...q.map(p=>p.y)), maxY=Math.max(...q.map(p=>p.y));
  const grad=ctx.createLinearGradient(q[0].x,minY,q[1].x,maxY+1);
  grad.addColorStop(0,`rgb(${tone.map(k=>Math.min(255,k+30)).join(",")})`);
  grad.addColorStop(.57,`rgb(${tone.join(",")})`);
  grad.addColorStop(1,`rgb(${tone.map(k=>Math.round(k*.58)).join(",")})`);
  ctx.beginPath();ctx.moveTo(q[0].x,q[0].y);ctx.lineTo(q[1].x,q[1].y);ctx.lineTo(q[2].x,q[2].y);ctx.closePath();ctx.fillStyle=grad;ctx.fill();
  ctx.strokeStyle=main?"rgba(237,207,255,.28)":"rgba(255,255,255,.28)";ctx.lineWidth=main?.85:.6;ctx.stroke();
 }
 if(main){
  let q=pts[0];glow(q.x,q.y,size*.55,"249,225,255",.4);
  let a=pts[1],b=pts[7];line(a.x,a.y,b.x,b.y,"#f6e6ff8a",1.2);
 }
}
function draw(now){
 requestAnimationFrame(draw);
 if(!visible||now-last<28)return;
 last=now;
 let t=reduced?2.4:(now-startTime)*.001;
 px+=(mouseX-px)*.055;py+=(mouseY-py)*.055;
 const cx=w*.665+(reduced?0:px*15), cy=h*.405+(reduced?0:py*13);
 const scale=Math.min(w*.27,h*.27), R=scale*1.04;
 ctx.clearRect(0,0,w,h);
 for(const p of stars){let a=.20+.36*(.5+.5*Math.sin(t*.9+p.p));ctx.beginPath();ctx.arc(p.x*w,p.y*h,p.r,0,Math.PI*2);ctx.fillStyle=`rgba(219,192,255,${a})`;ctx.fill()}
 glow(cx,cy,R*1.67,"153,82,220",.23);glow(cx,cy,R*.85,"234,167,251",.20);
 // Fine engraved orbit, arc fragments, and a counter-rotating geometric sigil.
 ctx.save();ctx.translate(cx,cy);ctx.rotate(t*.055);
 for(let i=0;i<4;i++){ctx.beginPath();ctx.arc(0,0,R*(1+i*.075),0,Math.PI*2);ctx.strokeStyle=i===0?"#d2aaeb42":i===3?"#b79cdb15":"#d3b7cf23";ctx.lineWidth=1;ctx.stroke()}
 for(let i=0;i<72;i++){const a=i*Math.PI/36,r=R*1.14;const small=i%6===0?9:3;line(Math.cos(a)*r,Math.sin(a)*r,Math.cos(a)*(r+small),Math.sin(a)*(r+small),i%6===0?"#d7bb8c90":"#d3a6e534",1)}
 for(let i=0;i<6;i++){const a=i*Math.PI/3;let x=Math.cos(a)*R*1.23,y=Math.sin(a)*R*1.23;ctx.save();ctx.translate(x,y);ctx.rotate(a+Math.PI/4);ctx.fillStyle="#d9b97b9a";ctx.fillRect(-2,-2,4,4);ctx.restore()}
 for(let i=0;i<2;i++){ctx.beginPath();for(let j=0;j<3;j++){let a=(j*2*Math.PI/3)+i*Math.PI+Math.PI/2;const x=Math.cos(a)*R,y=Math.sin(a)*R;j?ctx.lineTo(x,y):ctx.moveTo(x,y)}ctx.closePath();ctx.strokeStyle="#e2bff226";ctx.stroke()}
 ctx.restore();
 ctx.save();ctx.translate(cx,cy);ctx.rotate(-.28);ctx.strokeStyle="#dac1f547";ctx.lineWidth=1;ctx.beginPath();ctx.ellipse(0,0,R*1.37,R*.43,0,0,Math.PI*2);ctx.stroke();ctx.restore();
 const floatY=Math.sin(t*1.3)*6;
 // Orbit the five elemental gems, drawing rear gems before the centerpiece.
 const orbit=palette.map((color,i)=>{let a=i*2*Math.PI/5+t*.29;return {color,x:cx+Math.cos(a)*R*1.08,y:cy+Math.sin(a)*R*.65,z:Math.sin(a),rot:t*.52+i}});
 for(const g of orbit.filter(g=>g.z<0)){glow(g.x,g.y,25,"174,115,233",.12);gem(g.x,g.y,scale*.12,g.rot,g.color,.12)}
 gem(cx,cy+floatY,scale*.57,t*.24+.6,"#b891ff",.18, true);
 for(const g of orbit.filter(g=>g.z>=0)){glow(g.x,g.y,32,"225,165,255",.16);gem(g.x,g.y,scale*.13,g.rot,g.color,-.1)}
 if(!reduced&&readySince){
  const elapsed=(now-readySince)/1000;
  if(elapsed<2.4){
   let u=Math.max(0,elapsed/2.4),radius=R*(.6+u*.98);
   ctx.beginPath();ctx.arc(cx,cy,radius,0,Math.PI*2);ctx.strokeStyle=`rgba(247,218,162,${(1-u)*.82})`;ctx.lineWidth=2.2*(1-u)+.3;ctx.stroke();
   for(let i=0;i<35;i++){let a=i*2.399,rr=R*(.33+u*(1.05+(i%5)*.14)),x=cx+Math.cos(a)*rr,y=cy+Math.sin(a)*rr;ctx.fillStyle=`rgba(252,222,170,${(1-u)*.9})`;ctx.fillRect(x,y,2.5,2.5)}
  }
 }
 for(let i=0;i<13;i++){let a=i*2.399+t*.12,r=R*(.65+((i*17)%20)/26),x=cx+Math.cos(a)*r,y=cy+Math.sin(a)*r;let alpha=.3+.55*(.5+.5*Math.sin(t*2+i));line(x-2,y,x+2,y,`rgba(251,227,179,${alpha})`);line(x,y-2,x,y+2,`rgba(251,227,179,${alpha})`)}
}
requestAnimationFrame(draw);
