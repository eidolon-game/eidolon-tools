'use strict';
// Metres from the left wall. Depth zero follows the central passage.
const clamp = (v, min, max) => Math.min(max, Math.max(min, v));
const distance = (a,b) => Math.hypot(a.x-b.x,a.y-b.y);
const alcove = {x:13, y:7.6}, stairs = {x:30.9, y:0}, anomaly = {x:25,y:0};
function bounds(x) {
  if (x<6) return [-1,3];
  if (x>=10 && x<20) return [-5, x>=12 && x<16 ? 9 : 7];
  if (x>=22 && x<28) return [-3,3];
  return [-1,1];
}
function walkable(x,y,gate) {
  if (x<.32 || x>(gate?31.65:19.65)) return false;
  return [x-.3,x+.3].every(s=>{
    const [a,b]=bounds(s);
    return y>=a+.3 && y<=b-.3;
  });
}
function translate(p,dx,dy,gate) {
  // Substeps also keep a dash inside the walkable outline.
  const n=Math.max(1,Math.ceil(Math.hypot(dx,dy)/.18));
  for (let i=0;i<n;i++) {
    if (walkable(p.x+dx/n,p.y,gate)) p.x+=dx/n;
    if (walkable(p.x,p.y+dy/n,gate)) p.y+=dy/n;
  }
}
function createWorld(emit=()=>{}) {
  const w={mode:'menu', kills:0, seen:false, found:false, time:0, effect:0, steps:0};
  function spawn() {
    w.foe=w.kills===2?null:{id:w.kills+1,x:w.kills?17:15,y:w.kills?2:0,
      hp:3, action:'wait', cd:0, hurt:0, face:-1, stride:0};
  }
  w.start=(retry=false)=>{
    if(!retry) Object.assign(w,{kills:0,seen:false,found:false, time:0});
    w.mode='play'; w.effect=0;
    w.p={x:w.seen?25:w.kills===2?18:w.kills?10.6:1,y:0,
      hp:4,face:1,inv:0,attack:0,dash:0,dodgeCD:0,stride:0,walking:false};
    spawn();
    emit(retry?'restore':'start');
  };
  w.prompt=()=> {
    if(w.mode!=='play' || w.effect>0) return '';
    if(!w.found && distance(w.p,alcove)<1.65) return 'inspect';
    if(w.seen && distance(w.p,stairs)<1.6) return 'exit';
    return '';
  };
  w.use=()=>{
    const action=w.prompt();
    if(action==='inspect'){ w.found=true; w.p.hp=4; emit(action); }
    if(action==='exit'){ w.mode='surface'; emit(action); }
  };
  w.step=(dt,input={})=>{
    if(w.mode!=='play') return;
    const p=w.p, e=w.foe;
    w.time+=dt;
    for(const k of ['attack','inv','dash','dodgeCD']) p[k]=Math.max(0,p[k]-dt);
    let {x=0,y=0}=input;
    const len=Math.hypot(x,y);
    x/=Math.max(1,len); y/=Math.max(1,len);
    // Guide a nearly horizontal approach into a narrow doorway.
    const approach=x>0 && ((p.x>=4 && p.x<6) || (w.kills===2 && (
      (p.x>=17 && p.x<20) || (p.x>=23 && p.x<28))));
    if(approach && Math.abs(y)<.22 && Math.abs(p.y)<1.9)
      y=-Math.sign(p.y)*Math.min(.78,Math.abs(p.y)*3);
    if(input.dodge && !p.dodgeCD) {
      p.dash=.25; p.inv=Math.max(p.inv,.43); p.dodgeCD=1.05;
      p.dx=len>.2?x:(e && e.action!=='wait'?-p.face:p.face); p.dy=len>.2?y:0;
      emit('dodge');
    }
    const before={x:p.x,y:p.y};
    if(p.dash) translate(p,p.dx*9*dt,p.dy*9*dt,w.kills===2);
    else translate(p,x*4.2*dt,y*4.2*dt,w.kills===2);
    p.walking=distance(before,p)>.0001;
    if(p.walking) p.stride+=distance(before,p)*4;
    if(Math.abs(x)>.05) p.face=Math.sign(x);
    if(e && distance(p,e)<3 && !p.dash) p.face=e.x>=p.x?1:-1;
    if(input.hit && !p.attack && !p.dash) {
      p.attack=.46;
      if(e && distance(p,e)<=2.35) {
        e.hp--; e.hurt=.18;
        emit('strike',e);
        if(!e.hp) {
          w.kills++; spawn(); emit(w.kills===1?'first':'gate');
          return;
        }
      } else emit('swing');
    }
    if(e) {
      e.cd=Math.max(0,e.cd-dt); e.hurt=Math.max(0,e.hurt-dt);
      const d=distance(p,e);
      if(e.action==='wait' && p.x>=9.6) e.action='hunt';
      if(e.action==='hunt') {
        e.face=p.x>=e.x?1:-1;
        if(d>1.65) {
          const pace=dt*(w.kills?2.45:2.05);
          translate(e,(p.x-e.x)/d*pace,(p.y-e.y)/d*pace,false);
          e.x=Math.max(e.x,9.42); e.stride+=pace*5;
        } else {
          e.action='wind'; e.cd=w.kills?.65:.92;
          e.target={x:p.x,y:p.y}; emit('warn');
        }
      } else if(e.action==='wind' && !e.cd) {
        const d=distance(e.target,e);
        if(d>.15) translate(e,(e.target.x-e.x)*.55,(e.target.y-e.y)*.55,false);
        e.x=Math.max(9.42,e.x);
        e.action='recover'; e.cd=.95;
        if(distance(p,e.target)<1.15 && !p.inv) {
          p.hp--; p.inv=1.1; emit('hurt');
          if(!p.hp){w.mode='dead'; emit('dead'); return;}
        } else emit('miss');
      } else if(e.action==='recover' && !e.cd) e.action='hunt';
      // Keep the fighters legible even when walking directly into a foe.
      if(d<1.17 && !p.dash) {
        const nx=d>.001?(p.x-e.x)/d:-e.face, ny=d>.001?(p.y-e.y)/d:0;
        translate(p,nx*(1.17-d),ny*(1.17-d),false);
      }
    }
    if(w.kills===2 && !w.seen) {
      if(w.effect>0) {
        w.effect=Math.max(0,w.effect-dt);
        if(!w.effect){w.seen=true; emit('quiet');}
      } else if(distance(p,anomaly)<1.42) {w.effect=3.2; emit('voice');}
      // Crossing at the far edge of the chamber cannot skip the event.
      if(!w.effect && !w.seen) p.x=Math.min(p.x,25.9);
    }
  };
  return w;
}
if(typeof module!=='undefined') module.exports={createWorld,walkable,translate};
