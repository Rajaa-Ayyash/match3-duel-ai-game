'use strict';
(() => {
  const $ = (q, el = document) => el.querySelector(q);
  const $$ = (q, el = document) => [...el.querySelectorAll(q)];
  const root = document.documentElement;
  const asset = path => window.MATCH3_ASSETS?.[path] || path;
  root.classList.add('js');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let motion = !reduced.matches;
  try { const saved = localStorage.getItem('match3-motion'); if (saved !== null) motion = saved === 'on'; } catch (_) {}
  const canvas = $('#particles'), ctx = canvas.getContext('2d');
  let W = 0, H = 0, stars = [], animation = 0, previous = 0;
  function resize() {
    W = innerWidth; H = innerHeight;
    const dpr = Math.min(devicePixelRatio || 1, 2);
    canvas.width = W*dpr; canvas.height = H*dpr; ctx.setTransform(dpr,0,0,dpr,0,0);
    stars = Array.from({length: Math.min(85, Math.floor(W*H/19000))}, () => ({x:Math.random()*W,y:Math.random()*H,r:.4+Math.random()*1.4,s:.15+Math.random()*.45,phase:Math.random()*6.28,c:Math.random()>.45?'#d7c4fa':'#f4d39a'}));
  }
  function tick(t) {
    if (!motion || document.hidden) {animation=0;return;}
    const dt = Math.min(35,t-(previous||t)); previous=t;
    ctx.clearRect(0,0,W,H);
    for(const s of stars){s.y-=s.s*dt*.045; s.x+=Math.sin(t*.00035+s.phase)*dt*.015;if(s.y<-5){s.y=H+5;s.x=Math.random()*W;} if(s.x<-5)s.x=W+5;if(s.x>W+5)s.x=-5;ctx.globalAlpha=.12+.4*(Math.sin(t*.0015+s.phase)+1)/2;ctx.fillStyle=s.c;ctx.beginPath();ctx.arc(s.x,s.y,s.r,0,Math.PI*2);ctx.fill();}
    ctx.globalAlpha=1; animation=requestAnimationFrame(tick);
  }
  function start(){if(ctx&&motion&&!animation&&!document.hidden){previous=0;animation=requestAnimationFrame(tick);}}
  function setMotion(on, save=false){motion=on;root.classList.toggle('motion-off',!on);const btn=$('#motion');btn.setAttribute('aria-pressed',String(on));$('span',btn).textContent=on?'Motion on':'Motion off';btn.title=on?'Disable animations':'Enable animations';if(save){try{localStorage.setItem('match3-motion',on?'on':'off')}catch(_){}}if(on)start();else{cancelAnimationFrame(animation);animation=0;if(ctx)ctx.clearRect(0,0,W,H);}}
  if(ctx){resize();addEventListener('resize',resize,{passive:true});document.addEventListener('visibilitychange',()=>{if(document.hidden){cancelAnimationFrame(animation);animation=0;}else start();});}
  setMotion(motion);$('#motion').addEventListener('click',()=>setMotion(!motion,true));
  reduced.addEventListener?.('change',e=>setMotion(!e.matches));
  const reveal = new IntersectionObserver(entries=>entries.forEach(e=>{if(e.isIntersecting){e.target.classList.add('in');reveal.unobserve(e.target)}}),{threshold:.08});
  $$('.reveal').forEach(e=>reveal.observe(e));
  const gateObserver=new IntersectionObserver(entries=>entries.forEach(e=>{if(e.isIntersecting){e.target.classList.add('gate-in');gateObserver.unobserve(e.target)}}),{threshold:0});
  $$('.threshold').forEach(e=>gateObserver.observe(e));
  const nav=$('#nav'), bar=$('#scroll-line'), hero=$('.hero'), art=$('.hero-art');
  let scrollPending=false;
  const updateScroll=()=>{const y=scrollY;nav.classList.toggle('scrolled',y>28);const full=document.documentElement.scrollHeight-innerHeight;bar.style.width=(full>0?y/full*100:0)+'%';if(motion&&y<hero.offsetHeight){art.style.setProperty('--my',Math.min(y*.07,35)+'px');}scrollPending=false;};
  addEventListener('scroll',()=>{if(!scrollPending){scrollPending=true;requestAnimationFrame(updateScroll)}},{passive:true});updateScroll();
  hero.addEventListener('pointermove',e=>{if(!motion||e.pointerType==='touch')return;const rect=hero.getBoundingClientRect();art.style.setProperty('--mx',((e.clientX-rect.width/2)/rect.width)*-18+'px');});
  hero.addEventListener('pointerleave',()=>art.style.setProperty('--mx','0px'));
  const navLinks=$$('#navlinks a');const navObs=new IntersectionObserver(entries=>entries.forEach(e=>{if(e.isIntersecting){navLinks.forEach(a=>a.classList.toggle('current',a.hash==='#'+e.target.id));}}),{rootMargin:'-20% 0px -50% 0px'});navLinks.forEach(a=>{const e=$(a.hash);if(e)navObs.observe(e)});
  const menu=$('#menu'), links=$('#navlinks');function closeMenu(){links.classList.remove('open');menu.setAttribute('aria-expanded','false');}menu.addEventListener('click',()=>{const open=links.classList.toggle('open');menu.setAttribute('aria-expanded',String(open));});navLinks.forEach(a=>a.addEventListener('click',closeMenu));document.addEventListener('keydown',e=>{if(e.key==='Escape')closeMenu()});
  const elements={
    fire:{color:'#ff627e',kind:'Fire / Attack',title:'Burn through defenses.',desc:"Deal 3 normal damage for every fire gem matched. Your opponent’s shield absorbs damage first.",power:'9',unit:'damage'},
    water:{color:'#60b8ff',kind:'Water / Defense',title:'Raise your shield.',desc:'Gain 2 shield points per matched water gem. Protect your health from normal damage.',power:'6',unit:'shield'},
    nature:{color:'#56d8ae',kind:'Nature / Recovery',title:'Return to strength.',desc:'Restore 2 health points for every matched nature gem. Stay in the duel longer.',power:'6',unit:'health'},
    lightning:{color:'#f3c959',kind:'Lightning / Direct attack',title:'Strike past the shield.',desc:'Deal 2 direct damage per lightning gem. Lightning bypasses shield and hits health.',power:'6',unit:'direct damage'},
    magic:{color:'#b38aff',kind:'Magic / Mana',title:'Charge your power.',desc:'Gain 2 mana per magic gem. Store 20 mana to unleash a 15-damage special attack.',power:'6',unit:'mana'}
  };
  const elementTabs=$$('.element-tab');
  function selectElement(key){const e=elements[key];if(!e)return;const stage=$('#element-stage');stage.style.setProperty('--ec',e.color);const img=$('#element-img');img.src=asset('assets/'+key+'.webp');img.alt=key+' gem';$('#element-kind').textContent=e.kind;$('#element-title').textContent=e.title;$('#element-desc').textContent=e.desc;$('#element-power').textContent=e.power;$('#element-unit').textContent=e.unit;elementTabs.forEach(b=>{const active=b.dataset.element===key;b.classList.toggle('active',active);b.setAttribute('aria-selected',String(active));b.tabIndex=active?0:-1;});if(motion&&stage.animate)stage.animate([{opacity:.48,transform:'translateY(5px)'},{opacity:1,transform:'translateY(0)'}],{duration:350,easing:'ease-out'});}
  function tabsKeyboard(tabs,select,attr){tabs.forEach((b,i)=>{b.addEventListener('click',()=>select(b.dataset[attr]));b.addEventListener('keydown',e=>{let n;if(e.key==='ArrowRight')n=(i+1)%tabs.length;else if(e.key==='ArrowLeft')n=(i-1+tabs.length)%tabs.length;else if(e.key==='Home')n=0;else if(e.key==='End')n=tabs.length-1;else return;e.preventDefault();select(tabs[n].dataset[attr]);tabs[n].focus();});});}
  tabsKeyboard(elementTabs,selectElement,'element');selectElement('fire');
  const ai={en:{title:'Ask Lumi during a duel',desc:'Get explanations grounded in the actual game rules. Lumi does not reveal specific moves, so the competition stays fair.',image:'lumi-chat-en.webp',alt:'Lumi answering an English question'},ar:{title:'الدعم باللغة العربية',desc:'Ask Lumi in Arabic and get answers in Arabic using the same game knowledge and rules.',image:'lumi-chat-ar.webp',alt:'Lumi answering an Arabic question'},voice:{title:'Speak naturally',desc:'Use your microphone to ask a question. Whisper transcribes the recording, and Piper reads the answer aloud.',image:'lumi-voice.webp',alt:'Lumi speaking in voice chat'},analysis:{title:'Learn from every match',desc:'After a duel, Lumi reviews your measured performance, identifies strengths and improvements, and recommends a practical next step.',image:'performance-analysis.webp',alt:'Post-match AI performance analysis'}};
  const aiTabs=$$('.ai-tabs button');function selectAI(key){const a=ai[key];if(!a)return;aiTabs.forEach(b=>{const active=b.dataset.ai===key;b.classList.toggle('active',active);b.setAttribute('aria-selected',String(active));b.tabIndex=active?0:-1});$('#ai-title').textContent=a.title;$('#ai-description').textContent=a.desc;$('#ai-image').src=asset('assets/'+a.image);$('#ai-image').alt=a.alt;$('#ai-screen').dataset.src='assets/'+a.image;$('#ai-screen').dataset.caption=a.alt;if(motion&&$('#ai-image').animate)$('#ai-image').animate([{opacity:.2},{opacity:1}],{duration:350});}
  tabsKeyboard(aiTabs,selectAI,'ai');selectAI('en');
  const gallery=$('#gallery');function galleryStep(dir){const width=$('.shot',gallery).getBoundingClientRect().width+13;gallery.scrollBy({left:dir*width,behavior:motion?'smooth':'instant'});}
  $('#gallery-prev').addEventListener('click',()=>galleryStep(-1));$('#gallery-next').addEventListener('click',()=>galleryStep(1));
  const light=$('#lightbox');$$('.shot').forEach(b=>b.addEventListener('click',()=>{$('#lightbox-image').src=asset(b.dataset.src);$('#lightbox-image').alt=b.dataset.caption;$('#lightbox-caption').textContent=b.dataset.caption;light.showModal()}));
  const mac=$('#platform-dialog');$('#mac-select').addEventListener('click',()=>mac.showModal());
  $$('dialog').forEach(d=>{$('.close',d).addEventListener('click',()=>d.close());d.addEventListener('click',e=>{if(e.target===d){const r=d.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)d.close();}})});
  const config=window.MATCH3_DOWNLOADS;if(config){const assign=(id,entry)=>{if(entry?.url)$(id).href=entry.url};assign('#win-link',config.windows);assign('#mac-arm-link',config.macArm);assign('#mac-intel-link',config.macIntel);if(config.windows?.fullLauncher)$('#win-status').textContent='Full launcher · Local AI included via automatic setup';const macReady=config.macArm?.fullLauncher&&config.macIntel?.fullLauncher;if(macReady){$('#mac-status').textContent='Full launcher · Choose your architecture';$('#mac-dialog-message').textContent='Select the correct archive for your Mac, then extract it and open the launcher.';}else if(config.macArm?.fullLauncher||config.macIntel?.fullLauncher){$('#mac-status').textContent='Launcher availability differs by architecture';$('#mac-dialog-message').textContent='Check which architecture includes the full AI launcher. The other link is the game-only preview.';}if(config.windows?.fullLauncher&&macReady) $('.setup-note p').textContent='First launch needs an internet connection and several GB of storage for AI runtimes and models. Extract the entire ZIP, open the launcher, select Prepare game, then Play. No manual Python or Ollama setup required.';}
  // Single disclosure at a time avoids a long accordion while retaining keyboard support.
  $$('.challenge-list details').forEach(d=>d.addEventListener('toggle',()=>{if(d.open)$$('.challenge-list details').forEach(other=>{if(other!==d)other.open=false})}));
})();
