const $=id=>document.getElementById(id);
const canvas=$('scene'), c=canvas.getContext('2d');
const PI=Math.PI, {sin,cos}=Math;
let W,H,U,D,clock=0, reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
let cam=0,pan=0;
let sparks=[];
const rand=n=>{const f=sin(n*123.7)*43758.54;return f-Math.floor(f)};
function fit() {
  W=innerWidth; H=innerHeight; D=Math.min(devicePixelRatio,1.65,2200/Math.max(W,H));
  canvas.width=W*D;canvas.height=H*D;c.setTransform(D,0,0,D,0,0);
  U=Math.min(H/(H>W?8.5:6.9),W/6.3,172);

}
function grad(x,y,u,v,...colors) {
  const g=c.createLinearGradient(x,y,u,v);
  colors.forEach((value,i)=>g.addColorStop(i/(colors.length-1),value));return g;
}
function rect(color,x,y,w,h){c.fillStyle=color;c.fillRect(x,y,w,h)}
function oval(color,x,y,w,h,ang=0) {
  c.fillStyle=color;c.beginPath();c.ellipse(x,y,w,h,ang,0,2*PI);c.fill();
}
function glow(x,y,r,color) {
  const g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,color);g.addColorStop(1,'#0000');
  rect(g,x-r,y-r,2*r,2*r);
}
function path(color,pts,stroke=0) {
  c.beginPath();c.moveTo(pts[0],pts[1]);
  for(let i=2;i<pts.length;i+=2)c.lineTo(pts[i],pts[i+1]);
  if(stroke){c.lineWidth=stroke;c.strokeStyle=color;c.stroke()}else{c.closePath();c.fillStyle=color;c.fill()}
}
function local(x,y,scale,face=1){c.save();c.translate(x,y);c.scale(scale*face,scale)}
function metal(w=20){return grad(-w,0,w,0,'#1b2121','#4d5148','#181f21','#889488','#f1d8ac')}
function shadow(x,y,r){oval('#0006',x,y,r,.18*r);oval('#0008',x,y,.6*r,.12*r)}
function hero(p,t) {
  local(p.x,p.y*.38,.015,p.face);
  const a=p.walking?sin(p.stride):0,lean=p.dash?.5:p.walking?.14:.03;
  const swing=1-p.attack/.46;
  const air=p.walking?Math.abs(a)*4:0;
  if(p.inv>.66)glow(0,-62,86,'#ff5539b0');
  // Individual thigh, shin, greave and boot. Feet lift on opposite phases.
  for(const s of [-1,1]) {
    const foot=s*(15+a*23), lift=p.walking?Math.max(0,cos(p.stride)*s)*14:0;
    const knee=foot*.48+6+lift*.8;
    path('#191819',[-3,-69+air,knee,-35,foot,-6-lift],15);
    path('#564034',[2,-65+air,knee+3,-37,foot+3,-10-lift],6);
    path('#161616',[knee-8,-34,knee+9,-35,foot+5,-10-lift,foot+14,-5-lift,foot+14,-lift,foot-7,-lift]);
    path('#ad9262',[knee-8,-31,knee+9,-32],2);
    path('#86877d',[knee+7,-28,foot+5,-10-lift,foot+12,-6-lift],1.6);
    oval(metal(),knee,-36,8,7);
  }
  c.translate(0,-65+air+sin(t*2.7)*.8);c.rotate(lean);
  // Torn hem moves independently from the arm holding the sword.
  const wind=p.walking?24:5,tail=-41-wind+sin(t*2)*4;
  path(grad(-30,-45,-18,28,'#bb462c','#671d16','#300e0b'),[-3,-47,-21,-42,tail+14,-17,tail-8,2,tail-4,2,tail-14,16,tail,11,tail-5,21,tail+13,13,tail+6,25,-8,15,0,-12]);
  path('#bd5130',[-2,-45,-19,-41,tail+6,-9,tail-7,1,tail+9,-10,-15,-30]);
  path('#360e09aa',[-12,-35,tail+11,8,tail+6,18,tail+22,8]);
  path('#161a1b',[-15,-44,16,-42,12,-7,22,18,5,20,0,8,-2,22,-24,18,-13,-10]);
  path(metal(),[-13,-42,12,-43,17,-23,10,-8,-10,-8,-17,-25]);
  path('#694c36',[-13,-9,12,-37,14,-32,-9,-5]);
  rect('#402d21',-14,-9,28,8);rect('#c49c64',5,-9,7,6);rect('#473629',-19,-7,10,12);
  path('#bf9a6c',[-15,14,0,17,14,12],1);
  // Neck, face, short hair and scarf.
  path('#bb865f',[-6,-58,9,-62,12,-54,15,-51,12,-50,10,-44,4,-43,5,-37,-6,-37]);
  path('#261f1b',[-8,-42,-13,-54,-17,-53,-13,-62,-17,-63,-9,-64,-11,-70,-3,-67,3,-71,6,-68,14,-68,12,-64,17,-61,11,-55,9,-58,5,-53,1,-57,-1,-50,-6,-53]);
  path('#ceaf84',[-13,-63,-8,-65,-10,-69,-3,-67,3,-70,8,-67,13,-68],1.4);
  path('#191a19',[6,-53,11,-53],1.5);
  path('#802819',[-18,-43,-8,-49,12,-44,14,-38,3,-33,-17,-36]);
  path('#d4653b',[-14,-45,6,-39,14,-41],2);
  // Upper arm, leather vambrace, hand, guard and tapered blade.
  const ex=p.attack?10:0, hx=p.attack?38:14, hy=p.attack?-23+18*swing:2;
  path('#211b19',[-13,-32,ex-8,-10,hx,hy],12);
  oval(metal(),-11,-32,13,11,-.25);
  path('#b69b6b',[-24,-30,-12,-25,0,-28],2);
  path('#80674a',[ex-8,-13,hx,hy],8);path('#31271f',[ex-8,-11,hx,hy],5);
  if(p.attack && swing<.8) {
    c.save();c.translate(2,-23);c.beginPath();c.arc(0,0,118,-1.7,-1.65+3.1*swing);
    c.strokeStyle='#ffedb9bf';c.lineWidth=3;c.stroke();c.strokeStyle='#ffd89745';c.lineWidth=12;c.stroke();c.restore();
  }
  c.translate(hx,hy);c.rotate(p.attack?-1.35+Math.min(swing*3.1,2.1):.56);
  rect('#251912',-14,-2,28,4);rect('#c1a263',-15,-3,4,6);
  path('#e6eee6',[11,-3,78,-2,90,0,78,3,11,4]);
  path('#667a80',[11,0,89,0,78,3,11,4]);path('#f7d486',[8,-14,12,-3,12,4,8,14,7,4,7,-4]);
  oval('#211d1a',0,0,7,6);c.restore();
}
function crawler(e,t) {
  local(e.x,e.y*.38,.016,e.face);
  const wind=e.action==='wind',down=e.action==='recover';
  const base=(wind?-34:down?-22:-42)+sin(t*4)*2;
  const chitin=()=>grad(0,-74,0,0,'#97816b','#382e2a','#110f11','#453328');
  function legs(side) {
    for(let i=-1;i<=1;i++) {
      const cycle=sin(e.stride+i*PI+side*1.5);
      const kx=i*49-14+side*6, ky=base-18+cycle*4;
      const fx=kx+i*23+side*11+cycle*7, fy=side*6-Math.max(0,cycle)*7;
      path('#100f11',[i*21-5,base+8,kx,ky,fx,fy-13],11);
      path(chitin(),[kx-8,ky+2,kx+3,ky-6,fx+5,fy-16,fx,fy,fx-5,fy-15]);
      path('#d3b995',[i*19-10,base,kx,ky-4,fx+3,fy-17],1.6);
      path('#0e1010',[fx-6,fy-14,fx+4,fy-12,fx+4,fy,fx-7,fy+2]);
      oval('#0a0c0d',kx,ky,7,7);
      path('#d1b795',[kx-4,ky-3,kx+2,ky-6,kx+6,ky],1.6);
    }
  }
  legs(-1);
  for(let i=0;i<5;i++){
    const x=-43+i*17,y=base-9*sin(i*.7);
    oval(e.hurt?'#af4835':chitin(),x,y,21,18+i*2,-.55);
    path('#b19777',[x-20,y-8,x-22,y-24,x-12,y-18,x+1,y-22,x+13,y-17,x+18,y-10],1.7);
  }
  legs(1);
  local(35,base+3,1);
  const gap=wind||down?17:5;
  oval('#110d10',0,0,23,19);
  glow(15,9,wind?41:22,'#ff5000');oval('#ff7036',12,9,11,7);
  for(let i=-1;i<=1;i++){
    path(chitin(),[2,i*4,20,i*(gap+4),43,i*(gap+1),31,i*(gap+10),12,i*(gap+12)]);
    path('#ead3a3',[18,i*(gap+6),42,i*(gap+1),32,i*(gap+7)]);
    for(let j=0;j<3;j++)oval('#ffd18c',j*5-5,-8+i*3,1.8,1.4);
  }
  c.restore();c.restore();
}
function torch(x,y,t,k=1) {
  local(x,y,k);
  const fl=sin(t*12+x)*.06+sin(t*8)*.04;
  shadow(0,0,.4);
  rect('#27221d',-.15,-1.2,.3,1.2);
  for(const z of [-1,-.28,-.12])rect('#866847',-.19,z,.38,.07);
  path('#100f0e',[-.35,-1.36,.35,-1.36,.16,-1,-.16,-1]);
  rect('#c59355',-.34,-1.34,.68,.045);
  glow(0,-1.5,2.1+fl,'#ff912a88');glow(0,-1.46,.65+fl,'#ff8b19');
  for(let i=-1;i<=1;i++){
    const h=(i?.33:.58)+fl;
    path('#ffb344',[.08*i-.13,-1.34,.08*i,-1.34-h,.08*i+.12,-1.34]);
  }
  oval('#fff9c6',0,-1.44,.09,.19+fl*.5);
  for(let i=0;i<6;i++) {
    const n=(t*.65+rand(x+i))%1;
    oval('#ffdf8a',.23*sin(i+t*2)*n,-1.52-n,.012,.02);
  }
  c.restore();
}
function pier(x,y,height,width) {
  local(x,y,width);
  const h=height/width;
  c.save();c.beginPath();c.rect(-.5,-h,1,h);c.clip();
  for(let i=0;i<h;i+=2)c.drawImage($('stone'),-.5,-h+i,1,2);
  c.restore();
  rect(grad(-.5,0,.5,0,'#000c','#14222358','#000a','#bcb68840'),-.5,-h,1,h);
  for(const [z,w,a] of [[0,1.4,.22],[.2,1.2,.12],[.36,1.08,.08],[h-.5,1.2,.13],[h-.3,1.4,.35]]) {
    rect(grad(-w/2,0,w/2,0,'#1c201f','#555140','#212422'),-w/2,-z-a,w,a);
    rect('#b9a875aa',-w/2,-z-a,w,.02);
  }
  c.restore();
}
function gate(open,t) {
  local(20,-.44,1);
  pier(.26,.04,4.7,.8);
  c.save(); c.transform(.48,.39,0,1,0,0);
  if(!open){
    for(let i=0;i<6;i++){
      const x=-.04+i*.46;
      rect('#101615',x,-3.9,.13,3.98);rect('#947b50',x,-3.9,.027,3.98);
    }
    for(let i=0;i<3;i++)rect('#26221e',-.12,-.33-i*1.6,2.6,.16);
    oval('#342b21',1.14,-1.84,.6,.51);oval('#e59849',1.14,-1.84,.44,.38);
    oval('#221b19',1.14,-1.84,.4,.34);
    path('#ffcb74',[1.14,-2.16,1.38,-1.84,1.14,-1.52,.9,-1.84]);
  }
  rect('#1a1c17',-.4,-4.6,3,.8);rect('#a89668',-.4,-3.94,3,.04);
  c.restore();
  pier(1.13,.97,4.7,.69);torch(1.06,.98,t,.72);c.restore();
}
function floor() {
  // 52 cells, including a two-cell recess on the near side.
  for(let x=0;x<32;x+=2) {
    if(x<cam-W/U*.5-3 || x>cam+W/U+2)continue;
    const [a,b]=bounds(x+1),top=a*.38, bottom=b*.38;
    for(let y=bottom;y<H/U+6;y+=2) c.drawImage($('stone'),x,y,2.002,2.005);
    rect(grad(x,bottom,x,bottom+1.5,'#03080a95','#040b0df7'),x,bottom,2.01,2);
    rect('#040b0df7',x,bottom+2,2.01,9);
    c.save();c.beginPath();c.rect(x,top,2.005,bottom-top+.01);c.clip();
    for(let y=top;y<bottom;y+=.38*3)c.drawImage($('stone'),x,y,2.005,1.15);
    rect(grad(x,top,x,bottom,'#ced4ad50','#48615e88','#071a20b3'),x,top,2.01,bottom-top);
    rect('#eeeac067',x,top,2,.028);rect('#c4ac7380',x,bottom-.03,2,.03);
    for(let n=0;n<18;n++){
      const u=x+rand(x*21+n)*2,v=top+rand(n*7+x)*(bottom-top);
      rect('#d4f7df38',u,v,rand(n+x)*.28,.006);
    }
    c.restore();
  }
}
function marker(x,y,color,t){
  local(x,y+.04*sin(t*2),1);
  glow(0,0,.56,color+'66');
  path(color,[0,-.21,.145,0,0,.21,-.145,0,0,-.21],.025);
  path(color,[0,-.11,.06,0,0,.11,-.06,0]);
  c.restore();
}
function courtyard(w,t) {
  for(const [x,y,h,r] of [[-.95,-.3,10,1.65],[5.7,-.45,3.8,.74],[9.55,-.4,8,1.25],[11,-1.98,2.1,.85],[18.7,-1.95,6,.86],[22,-1.16,8,1.4],[28.24,-.43,5.5,.9],[32.5,-.4,9,1.5]]){
    if(Math.abs(x-cam)>W/U+2)continue;
    pier(x,y,h,r);
    if(h>4) {
      path('#461d18',[x-.33,y-h+.3,x+.24,y-h+.3,x+.24,y-1.6,x+.11,y-1.9,x-.16,y-1.42,x-.33,y-1.6]);
      path('#b8965b',[x-.27,y-h+.3,x-.27,y-1.79,x-.16,y-1.64,x+.18,y-2.22,x+.18,y-h+.3],.019);
    }
  }
  for(const x of [3.7,7.2,13,16.9,24.5,29.3]){
    const len=2.4+rand(x)*2;
    if(Math.abs(x-cam)>W/U+2)continue;
    for(let i=len;i<H/U+7;i+=.17){
      c.beginPath();c.ellipse(x,-i,.047,.124,0,0,2*PI);c.strokeStyle='#1b211fb0';c.lineWidth=.035;c.stroke();
    }
  }
  floor();
  // Incised ring and rays on the wet stone.
  local(15,0,1);c.scale(1,.38);c.strokeStyle='#e7d19960';c.lineWidth=.022;
  for(const r of [2.96,3.07,3.37]){c.beginPath();c.arc(0,0,r,0,2*PI);c.stroke()}
  for(let i=0;i<32;i++) {c.rotate(PI/16);rect('#e7d19981',0,3.1,.028,i%4?.14:.24)}
  c.restore();
  for(const [x,y] of [[.06,-.34],[5.5,-.3],[9.3,-.25],[11.3,-1.65],[18.6,-1.65],[22,-.92],[27.55,-.99],[30.4,-.33]])torch(x,y,t,.86);
  gate(w.kills===2,t);
  // A low chest in the optional alcove.
  local(13,2.94,1);
  shadow(0,0,.62);
  rect('#251911',-.46,-.5,.92,.52);rect('#74452c',-.43,-.45,.86,.37);
  for(const x of [-.35,.27])rect('#c7a263',x,-.48,.08,.42);
  rect('#281809',-.47,-.37,.94,.06);rect('#d0b372',-.085,-.37,.17,.13);
  if(!w.found)marker(0,-.94,'#ffdf89',t);else rect('#15110f',-.44,-.5,.88,.15);
  c.restore();
  if(w.kills===2 && !w.seen){
    local(25,0,1);
    glow(0,-1.3,2.8,'#75e0ea9c');
    for(let i=0;i<26;i++){
      const a=i*53+t*.67,b=(rand(i)*3+t*.59)%3;
      oval('#d4ffffdc',cos(a)*(.34+b*.24),-b,.016,.045);
    }
    marker(0,-1.28,'#e1fffd',t);
    c.restore();
  }
  for(let i=0;i<8;i++){
    const x=30.7+i*.28,y=.36-i*.23;
    rect('#30342f',x,y-.25,.29,.26+i*.23);
    rect('#c3b790',x,y-.25,.29,.045);
  }
  glow(32,-1,3.45,'#ffe7aaab');
  if(w.seen)marker(30.85,-1.77,'#fff0af',t);
}
function particles(t,menu) {
  for(let i=0;i<Math.min(W/9,145);i++){
    const n=(rand(i*2+9)+t*.045)%1;
    const x=rand(771+i)*W+sin(i+t*.48)*28, y=(1-n)*H;
    if(menu && x<W*.45)continue;
    c.globalAlpha=sin(n*PI)*.86;
    const r=rand(i)*1.8+.28;
    if(i%5===0)glow(x,y,r*6,'#ff993477');
    oval(i%3?'#ffe09c':'#d7f0db',x,y,r*.72,r);
  }
  c.globalAlpha=1;
}
function draw(w,dt) {
  const menu=w.mode==='menu'||w.mode==='help'||['surface','home','end'].includes(w.mode);
  if(!reduced && !['pause','dead'].includes(w.mode))clock+=dt;
  const t=reduced?0:clock;
  c.clearRect(0,0,W,H);
  if(menu){if(w.mode==='menu'||w.mode==='help')particles(t,true);return;}
  const p=w.p, e=w.foe;
  const center=clamp(p.x+W/U*.12, W/U*.5-1.25,32-W/U*.5+.7);
  const track=1-Math.exp(-dt*9);
  cam+=(center-cam)*track;
  pan+=(p.y*.84-pan)*track;
  if(reduced||w.time<.12){cam=center;pan=p.y*.84}
  const scale=Math.max(W*1.09/2,H);
  c.drawImage($('depth'),-(scale*2-W)*(.3+cam*.012),0,scale*2,scale);
  rect(grad(0,0,0,H,'#0f1d22a1','#09202522','#09171973'),0,0,W,H);
  const wave=w.effect?sin(PI*w.effect/3.2):0;
  local(W/2-cam*U,H*(H>W?.58:.635)-pan*U*.38,U);
  if(!reduced && wave)c.transform(1,wave*.022*sin(t*4),wave*.08*cos(t*4),1,0,0);
  courtyard(w,t);
  shadow(p.x,p.y*.38,.59);
  if(e) {
    shadow(e.x,e.y*.38,1.19);
    if(e.action==='wind'){
      const {x,y}=e.target;
      oval('#eb602d55',x,y*.38,1.15,.437);
      c.beginPath();c.ellipse(x,y*.38,1.15,.437,0,0,PI*2);c.strokeStyle='#ffbe77';c.lineWidth=.024;c.stroke();
    }
  }
  if(e&&e.y<=p.y)crawler(e,t);
  hero(p,t);
  if(e&&e.y>p.y)crawler(e,t);
  if(e && e.action!=='wait') {
    local(e.x,e.y*.38-1.65,1);
    rect('#1c1717',-.66,-.045,1.32,.11);
    for(let i=0;i<e.hp;i++)rect('#f69464',-.63+.43*i,-.023,.39,.065);
    if(e.action==='wind'){oval('#33100d',0,-.36,.24,.24);rect('#ffe499',-.03,-.52,.06,.2);oval('#ffe499',0,-.24,.037,.037)}
    c.restore();
  }
  for(const f of sparks){
    f.v+=dt*6;f.x+=f.u*dt;f.y+=f.v*dt;f.life-=dt;
    if(f.life>0)path('#ffdc83',[f.x,f.y,f.x-f.u*.04,f.y-f.v*.04],.019);
  }
  sparks=sparks.filter(f=>f.life>0);
  c.restore();
  if(wave)rect('rgba(105,174,194,'+wave*.34+')',0,0,W,H);
  if(p.inv>.5 && !reduced)rect(grad(0,0,0,H,'#ae2d2444','#0000','#b6322955'),0,0,W,H);
  particles(t,false);
}
