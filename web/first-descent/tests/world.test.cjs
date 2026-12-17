const test=require('node:test');
const assert=require('node:assert/strict');
const {createWorld,walkable,translate}=require('../src/world.js');
const run=(w,t,input={})=>{for(let i=0;i<Math.ceil(t*60);i++)w.step(1/60,input)};
test('52 cells and a solid gate including corners and dash',()=>{
  let cells=0;
  for(let x=1;x<32;x+=2)for(let y=-6;y<=10;y+=2)cells+=walkable(x,y,true);
  assert.equal(cells,52);
  for(let y=-4;y<6;y+=.1){
    const p={x:19,y};translate(p,8,0,false);assert.ok(p.x<20);
  }
  assert.ok(walkable(20.3,0,true));
});
test('arrival, ordered encounters, gate, anomaly, exit, reset',()=>{
  const events=[],w=createWorld(e=>events.push(e));
  w.start(); w.use(); assert.equal(w.mode,'play');
  run(w,3.8,{x:1,hit:true});
  assert.equal(w.kills,1);
  w.start(true);assert.equal(w.foe.id,2);assert.equal(w.p.hp,4);
  run(w,4.2,{x:1,hit:true});
  assert.equal(w.kills,2);assert.equal(w.foe,null);
  w.start(true); assert.equal(w.foe,null); assert.equal(w.seen,false);
  run(w,3.4,{x:1}); assert.ok(w.effect>0); w.use();assert.equal(w.mode,'play');
  run(w,3); assert.ok(w.seen);w.start(true);assert.equal(w.p.x,25);
  run(w,1.8,{x:1});assert.equal(w.prompt(),'exit'); w.use();assert.equal(w.mode,'surface');
  for(const name of ['first','gate','voice','quiet','exit'])assert.equal(events.filter(x=>x===name).length,1);
  w.start();assert.equal(w.kills,0);assert.equal(w.seen,false);
});
test('defeat, recovery and well-timed dodge',()=>{
  const w=createWorld();w.start();run(w,3,{x:1});
  assert.equal(w.foe.action,'wind');run(w,.8,{dodge:true,y:1});assert.equal(w.p.hp,4);
  run(w,16);assert.equal(w.mode,'dead');
  w.start(true);assert.equal(w.p.hp,4);assert.equal(w.foe.id,1);
});
test('cannot bypass anomaly, optional healing is single-use',()=>{
  const w=createWorld(); w.kills=2;w.start(true);
  w.p.x=13;w.p.y=7;w.p.hp=2;
  assert.equal(w.prompt(),'inspect');w.use();assert.equal(w.p.hp,4);
  assert.equal(w.prompt(),'');
  w.p.x=23;w.p.y=-2.4;run(w,2,{x:1});w.use();assert.equal(w.seen,false);assert.equal(w.mode,'play');
  assert.ok(w.p.x<26);
});
test('touch-like horizontal drift stays on route, even with irregular frame times',()=>{
  for(const dt of [1/60,1/83,.013,.012]){
    const w=createWorld();w.start();
    for(let i=0;i<16/dt;i++)w.step(dt,{x:1,hit:true});
    assert.equal(w.prompt(),'exit');
  }
});
