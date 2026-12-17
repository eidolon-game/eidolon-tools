const words={
  chapter:['Prima Discesa','First Descent'], begin:['Inizia la discesa','Begin descent'],
  help:['Comandi','Controls'], pause:['Pausa','Paused'], resume:['Riprendi','Resume'], back:['Indietro','Back'],
  retry:['Dal checkpoint','From checkpoint'], quit:['Titolo','Title'], reduced:['Movimento ridotto','Reduced motion'],
  hit:['Colpisci','Attack'],dodge:['Schiva','Dodge'],move:['Muoviti','Move'],act:['Interagisci','Interact'],
  moveKeys:['WASD o frecce','WASD or arrows'],attackKeys:['Clic sinistro o Spazio','Left click or Space'],
  evadeKeys:['Clic destro o Maiusc','Right click or Shift'],joy:['Leva sinistra','Left stick'],
  button:['Pulsante a schermo','On-screen button'],guide:['Tieni premuto per colpire in sequenza. Schiva quando la creatura spalanca le mandibole.','Hold to strike repeatedly. Dodge when the creature opens its jaws.'],
  floor:['Catacombe  ·  Piano I','Catacombs  ·  Floor I'],hp:['Salute','Health'],
  advance:['Segui le fiamme verso destra →','Follow the flames to the right →'],
  clear:['Sconfiggi gli Striscianti','Defeat the Crawlers'],
  track:['Avvicinati allo Strisciante →','Approach the Crawler →'],
  beyond:['Oltrepassa il cancello →','Go through the gate →'],
  enter:['Entra nella luce al centro della sala','Step into the light at the centre'],
  leave:['Raggiungi la scala a destra →','Reach the stairway on the right →'],
  up:['Torna al centro del passaggio ↑','Return to the passage ↑'],
  down:['Torna al centro del passaggio ↓','Return to the passage ↓'],
  inspect:['Esamina lo scrigno','Search chest'],exit:['Risali a Valdris','Return to Valdris'],
  start:['Kael Veyr  ·  Prima missione per la Gilda dell’Egida','Kael Veyr  ·  First mission for the Aegis Guild'],
  restore:['Ripresa dal checkpoint','Checkpoint restored'],
  first:['Uno a terra. Qualcosa si muove ancora…','One down. Something else is moving…'],
  gate:['Il cancello si apre  ·  Checkpoint','The gate opens  ·  Checkpoint'],
  warn:['Affondo! Schiva','Lunge! Dodge'],
  voice:['[Una voce incomprensibile]  «La testa… cosa mi succede?»','[An unintelligible voice]  “My head… what’s happening to me?”'],
  quiet:['«È passata. Sarà la stanchezza.»','“It’s gone. I must be tired.”'],
  salve:['Unguento della Gilda  ·  Salute ripristinata','Guild salve  ·  Health restored'],
  dead:['Sei caduto','You have fallen'],death:['Riprendi dall’ultimo checkpoint con la salute al massimo.','Return to the last checkpoint with full health.'],
  surface:['Il dormitorio','The dormitory'],night:['Valdris  ·  Sera','Valdris  ·  Evening'],
  rest:['Riposa','Rest'],report:['Ho consegnato il rapporto alla Gilda. Due Striscianti abbattuti, come da incarico.\n\nDella voce non ho scritto nulla.','I handed in my report to the Guild. Two Crawlers put down, as ordered.\n\nI left out the voice.'],
  home:['La porta di casa','The front door'],dawn:['Valdris  ·  Mattino','Valdris  ·  Morning'],
  boy:['Un bambino mi apre la porta. Mi si aggrappa alle gambe e ride.\n\n«Fratellone! Sei tornato!»','A little boy opens the door. He wraps his arms around my legs and laughs.\n\n“Big brother! You’re back!”'],
  ask:['«Mamma, chi è?»','“Mum, who is he?”'],
  end:['Fine dell’estratto','End of excerpt'],
  reply:['«Kael, che domande. È Noah, tuo fratello.»\n\nMia madre sorride. Ieri, quando sono uscito da questa casa, avevo solo una sorella.','“What a question, Kael. It’s Noah, your brother.”\n\nMother smiles. Yesterday, when I left this house, I only had a sister.'],
  replay:['Gioca ancora','Play again'],audio:['Audio','Sound']
};
let language=0, touch=matchMedia('(pointer:coarse)').matches||navigator.maxTouchPoints>0;
const tr=k=>words[k][language];
let audio, output, sound=false, beat=0;
function note(hz,to,time,level=.1,kind='sine',delay=0) {
  if(!sound || !output)return;
  const start=audio.currentTime+delay, osc=audio.createOscillator(), gain=audio.createGain();
  osc.type=kind;osc.frequency.setValueAtTime(hz,start);osc.frequency.exponentialRampToValueAtTime(to,start+time);
  gain.gain.setValueAtTime(.0001,start);gain.gain.exponentialRampToValueAtTime(level,start+.035);
  gain.gain.exponentialRampToValueAtTime(.0001,start+time);
  osc.connect(gain);gain.connect(output);osc.start(start);osc.stop(start+time+.05);
}
$('audio').onclick=()=>{
  $('audio').blur();
  if(!audio && window.AudioContext) {
    audio=new AudioContext();output=audio.createGain();output.connect(audio.destination);
  }
  if(!output)return;
  audio.resume();sound=!sound;
  output.gain.setTargetAtTime(sound?.56:0,audio.currentTime,.022);
  $('audio').setAttribute('aria-pressed',String(sound));beat=0;
  if(sound)note(392,392,.6);
};
function music(dt){
  if(!sound)return;
  beat-=dt;
  if(beat<=0) {
    beat=world.foe && world.foe.action!=='wait'?1.5:3.5;
    const root=world.mode==='menu'?73.42:55;
    note(root,root*.99,4,.09);note(root*1.5,root*1.5,3.8,.046,'triangle',.13);
    note(root*4,root*4,2.1,.035,'sine',.51);note(root*3,root*3,2,.032,'sine',1.25);
  }
}
let notice='',remain=0,previous='';
const world=createWorld((event,enemy)=>{
  if(event==='strike') {
    note(145,38,.22,.19,'triangle');note(720,440,.17,.044);
    if(!reduced) for(let i=0;i<14;i++)sparks.push({x:enemy.x,y:enemy.y*.38-.62,u:Math.random()*5-2.5,v:-Math.random()*3,life:.15+Math.random()*.32});
  } else if(event==='warn') note(88,137,.55,.13,'triangle');
  else if(event==='hurt')note(90,27,.37,.27,'triangle');
  else if(event==='gate'||event==='start'||event==='inspect'||event==='restore') {
    for(const [i,h] of [220,330,440].entries())note(h,h,1.9,.09,'sine',.21*i);
  } else if(event==='voice') {
    for(const [i,h] of [220,323,406,118].entries())note(h,h*.72,2.2,.11,'triangle',i*.26);
  } else if(['swing','dodge','miss'].includes(event))note(208,50,.19,.04,'triangle');
  if(['start','restore','first','gate','voice','quiet','inspect'].includes(event)){
    notice=event==='inspect'?'salve':event; remain=event==='voice'?3.2:2.55;
  }
  if(event==='dead'||event==='exit') show();
});
const keys=new Set(), pointers=new Map();
let stickId=null, vx=0,vy=0,queuedHit=false,queuedDodge=false;
function resetStick(){
  vx=vy=0;stickId=null;$('stick').firstElementChild.style.transform='';
}
function release(){
  keys.clear();pointers.clear();resetStick();queuedHit=queuedDodge=false;
}
function guide() {
  $('guide').replaceChildren();
  for(const [action,value] of [['move',touch?'joy':'moveKeys'],['hit',touch?'button':'attackKeys'],['dodge',touch?'button':'evadeKeys'],['act',touch?'button':'E'],['pause',touch?'Ⅱ':'Esc']]) {
    const term=document.createElement('dt'), desc=document.createElement('dd');
    term.textContent=tr(action);desc.textContent=words[value]?tr(value):value;
    $('guide').append(term,desc);
  }
}
function translateUI(){
  document.documentElement.lang=language?'en':'it';
  document.querySelectorAll('[data-t]').forEach(n=>n.textContent=tr(n.dataset.t));
  $('lang').textContent=language?'IT':'EN';$('lang').ariaLabel=language?'Italiano':'English';
  for(const id of ['audio','pause','hp'])$(id).ariaLabel=tr(id);
  canvas.ariaLabel=tr('floor');
  $('controls').innerHTML='<kbd>WASD</kbd> '+tr('move')+' <kbd>'+(language?'Space':'Spazio')+'</kbd> '+tr('hit')+' <kbd>Shift</kbd> '+tr('dodge')+' <kbd>E</kbd> '+tr('act')+' <kbd>Esc</kbd> '+tr('pause');
  document.body.classList.toggle('touch',touch);
  guide();previous='';
}
function refresh(){
  const {p,foe:e,kills,seen}=world;
  if(world.mode!=='play')return;
  const action=world.prompt();
  let objective=p.x<8?'advance':kills<2?e.action==='wait'?'track':'clear':seen?'leave':p.x<22?'beyond':'enter';
  if(kills===2 && ((p.x>=17 && p.x<20)||(p.x>=25.6 && p.x<28 && seen)) && Math.abs(p.y)>.71) objective=p.y>0?'up':'down';
  const warning=e?.action==='wind';
  const cue=warning?'warn':remain>0?notice:'';
  const key=[p.hp,objective,kills,action,cue,!!p.dodgeCD].join('.');
  if(previous===key)return;
  previous=key;
  $('hp').setAttribute('aria-valuenow',p.hp);
  Array.from($('hp').children).forEach((b,i)=>b.classList.toggle('empty',i>=p.hp));
  $('objective').innerHTML='<small>'+tr('floor')+'</small>'+tr(objective)+(objective==='clear'?'  ·  '+kills+'/2':'');
  $('cue').textContent=cue?tr(cue):'';
  $('use').hidden=!action;
  $('use').textContent=action?(touch?'':'[E]  ')+tr(action):'';
  $('dodge').classList.toggle('wait',!!p.dodgeCD);
}
function show() {
  release();
  const mode=world.mode, panel=$('panel');
  const menu=['menu','help','surface','home','end'].includes(mode);
  document.body.classList.toggle('playing',!menu);
  $('title').hidden=mode!=='menu' && mode!=='help';
  $('hud').hidden=$('pause').hidden=mode!=='play';
  if(mode==='menu'||mode==='play'){
    if(panel.open)panel.close();
    if(mode==='play')document.activeElement?.blur();
    else $('begin').focus({preventScroll:true});
    previous='';refresh();return;
  }
  const [cap,body,next]={
    pause:['floor','guide','resume'],help:['chapter','guide','back'],
    dead:['floor','death','retry'],surface:['night','report','rest'],
    home:['dawn','boy','ask'],end:['chapter','reply','replay']
  }[mode];
  $('overline').textContent=tr(cap);$('heading').textContent=tr(mode);$('story').textContent=tr(body);
  $('options').hidden=!['pause','help'].includes(mode);
  $('retry').hidden=mode!=='pause';$('quit').hidden=!['dead','pause','end'].includes(mode);
  $('next').textContent=tr(next);
  if(!panel.open)panel.showModal();
  $('next').focus({preventScroll:true});panel.scrollTop=0;
}
function mode(name){world.mode=name;show()}
function start(retry=false){sparks=[];world.start(retry);show()}
function pause(){if(world.mode==='play')mode('pause')}
$('lang').onclick=()=>{language=1-language;translateUI();refresh();$('lang').blur()};
$('help').onclick=()=>mode('help');
$('begin').onclick=()=>start();
$('pause').onclick=pause;
$('retry').onclick=()=>start(true);
$('quit').onclick=()=>mode('menu');
$('use').onclick=()=>world.use();
$('next').onclick=()=>{
  if(world.mode==='dead'||world.mode==='end')start(world.mode==='dead');
  else mode(({pause:'play',help:'menu',surface:'home',home:'end'})[world.mode]);
};
$('panel').oncancel=e=>{
  e.preventDefault();
  if(world.mode==='help'||world.mode==='pause')$('next').click();
};
$('reduced').checked=reduced;
$('reduced').onchange=e=>{reduced=e.target.checked;sparks=[]};
addEventListener('keydown',e=>{
  if(e.ctrlKey||e.altKey||e.metaKey)return;
  if(world.mode==='menu' && e.code==='Enter' && document.activeElement===document.body){$('begin').click();return}
  if(world.mode!=='play')return;
  if(e.code==='Escape'){e.preventDefault();pause();return}
  if((e.code==='Enter'||e.code==='Space')&&e.target.tagName==='BUTTON')return;
  if(!['KeyW','KeyS','KeyA','KeyD','ArrowLeft','ArrowUp','ArrowDown','ArrowRight','ShiftLeft','ShiftRight','Space','KeyE','KeyR','KeyQ'].includes(e.code))return;
  e.preventDefault();
  if(e.repeat)return;
  keys.add(e.code);
  if(e.code==='Space')queuedHit=true;
  if(e.code.includes('Shift')||e.code==='KeyQ')queuedDodge=true;
  if(e.code==='KeyE')world.use();
  if(e.code==='KeyR')start(true);
});
addEventListener('keyup',e=>keys.delete(e.code));
function stick(e) {
  const box=$('stick').getBoundingClientRect();
  const dx=e.clientX-box.x-box.width/2,dy=e.clientY-box.y-box.height/2, r=Math.hypot(dx,dy);
  const d=Math.max(r,box.width*.3);
  vx=r<6||Math.abs(dx)<.22*r?0:dx/d;
  vy=r<6||Math.abs(dy)<.22*r?0:dy/d;
  $('stick').firstElementChild.style.transform='translate('+vx*32+'px,'+vy*32+'px)';
}
addEventListener('pointerdown',e=>{
  if(!touch && e.pointerType==='touch'){touch=true;translateUI()}
},true);
for(const id of ['scene','stick','dodge','hit']) {
  const el=$(id);
  el.oncontextmenu=e=>e.preventDefault();
  el.onpointerdown=e=>{
    if(world.mode!=='play'||(id==='scene' && e.pointerType==='touch'))return;
    if(id==='stick' && stickId!==null)return;
    e.preventDefault();el.setPointerCapture(e.pointerId);
    if(id==='stick'){stickId=e.pointerId;stick(e)}
    else if(id==='dodge'||e.button===2)queuedDodge=true;
    else if(e.button===0){queuedHit=true;pointers.set(e.pointerId,true)}
  };
  el.onpointermove=e=>{if(e.pointerId===stickId)stick(e)};
  el.onpointercancel=el.onlostpointercapture=el.onpointerup=e=>{
    pointers.delete(e.pointerId);if(e.pointerId===stickId)resetStick();
  };
}
for(const id of ['hit','dodge'])$(id).onclick=e=>{
  if(e.detail===0){if(id==='hit')queuedHit=true;else queuedDodge=true;}
};
addEventListener('blur',pause);
document.addEventListener('visibilitychange',()=>{if(document.hidden)pause()});
addEventListener('resize',()=>{resetStick();fit()});
let last=0;
function frame(stamp) {
  const dt=Math.min(.09,(stamp-last)/1000);
  last=stamp;
  if(world.mode==='play') {
    const key=(a,b)=>Number(keys.has(a)||keys.has(b));
    const input={x:vx+key('KeyD','ArrowRight')-key('KeyA','ArrowLeft'),
      y:vy+key('KeyS','ArrowDown')-key('KeyW','ArrowUp'),
      hit:queuedHit||keys.has('Space')||pointers.size>0,dodge:queuedDodge};
    remain-=dt;
    const count=Math.ceil(dt*60);
    for(let i=0;i<count;i++)world.step(dt/count,input);
    queuedHit=queuedDodge=false;
    refresh();
  }
  if(!document.hidden){draw(world,dt);music(dt)}
  requestAnimationFrame(frame);
}
fit();translateUI();
Promise.all(['cover','stone','depth'].map(id=>$(id).decode())).then(()=>{
  $('begin').disabled=false;
  requestAnimationFrame(frame);
}).catch(()=>{$('begin').textContent='Immagini non disponibili · Ricarica'});
