const assert=require('node:assert/strict'),E=require('./dist/engine.js');
let a=E.newWorld({seed:42}),b=E.newWorld({seed:42});
E.advance(a,112);E.advance(b,112);assert.deepEqual(a,b);
const saved=JSON.parse(JSON.stringify(a));
E.advance(a,200);E.advance(saved,200);assert.deepEqual(a,saved);
const mira=a.agents[0];E.assign(a,mira,'fish');assert.equal(mira.progress,0);
mira.advice={action:'farm',reason:'Need food'};mira.hunger=95;mira.energy=90;E.plan(a,mira);
assert.equal(mira.task.model,true);assert.equal(mira.task.k,'farm');
mira.advice={action:'invalid',reason:'invalid'};E.plan(a,mira);assert.equal(mira.task.model,false);
for(let region=0;region<6;region++){
 const w=E.newWorld({region,seed:42});
 for(let i=0;i<120;i++){
  E.advance(w,288);assert(w.food>=0&&w.wood>=0&&w.agents.length<=24);
  assert(w.events.length<=400);
  for(let x of w.agents){
   assert(x.mem.length<=36);assert(E.position(x,w.t).slice(0,2).every(Number.isFinite));
   assert(!isNaN(x.health)&&x.hunger>=0&&x.hunger<=100);
  }
 }
 console.log(E.regions[region][0],E.day(w),'days',w.generation,'generations',w.births,'births',w.deaths,'deaths');
 assert(w.generation>1&&w.deaths>0&&w.completed>0)
}
const trial=E.advance(E.newWorld({seed:42}),112);
const hold=JSON.stringify(trial),results=E.compare(trial,'drought');
assert.equal(JSON.stringify(trial),hold);assert.notDeepEqual(...results);
console.log('Drought trial',results)
const economy=E.newWorld();
assert(E.make(economy,'tools'));
assert.equal(economy.stone,6);assert.equal(economy.tools,4);
assert(!E.make(economy,'well'));
economy.stone=25;
assert(E.make(economy,'well'));assert(!E.make(economy,'well'));
E.advance(economy,2880);
console.log('Inventories',Object.keys(E.supplies).map(k=>[k,economy[k]]));
for(let k of Object.keys(E.supplies))assert(economy[k]>=0);
const large=E.newWorld({count:20,seed:42});
assert.equal(large.agents.length,20);
let crossed=new Set();
for(let i=0;i<1500;i++){
 let a=large.agents[0];crossed.add(E.position(a,large.t)[0]>=1536);E.advance(large,1)
}
assert.equal(crossed.size,2)
