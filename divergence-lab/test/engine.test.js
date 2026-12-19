const test=require('node:test'),assert=require('node:assert/strict');
const v=require('../src/engine'), f=require('../src/forecast');
const learned=require('../examples/forecast.json'), input=require('../examples/default.json');
const r=v.run(input,{trace:1,frames:true});
test('published defaults and reproducible summary',()=>{
  assert.deepEqual(input,v.defaults);
  assert.deepEqual(v.summary(r),{seed:42,selected:461,baseline:6,shock:25167,response:1795,
    excess:25161,avoided:23372,cost:1441020,serviceExcess:8524,peak:768});
  assert.deepEqual(v.simulate(input).series,r.shock.series);
  assert.notDeepEqual(v.simulate({seed:43}).series,r.shock.series);
});
test('common history and lagged policy',()=>{
  assert.deepEqual(r.shock.series.slice(0,14),r.baseline.series.slice(0,14));
  assert.deepEqual(r.shock.series.slice(0,21),r.response.series.slice(0,21));
  assert.equal(r.response.series[21].flow>0,true);
  assert.equal(r.response.series[55].flow>0,true);
  assert.equal(r.response.series[56].flow,0);
});
test('dose zero and late support leave shock unchanged',()=>{
  assert.deepEqual(v.simulate({support:0},'response').series,r.shock.series);
  assert.deepEqual(v.simulate({delay:42},'response').series,r.shock.series);
});
test('no shock or immediate full replacement recovers baseline household outcomes',()=>{
  const a=v.run({cut:0});
  assert.deepEqual(a.baseline.series,a.shock.series);
  assert.deepEqual(a.baseline.series,a.response.series);
  const b=v.run({support:100,delay:0});
  for (const field of ['short','volume','balance','district','shifted','gap']){
    assert.deepEqual(b.response.series.map(o=>o[field]),b.baseline.series.map(o=>o[field]));
  }
});
test('disabling the spending link removes service spillover',()=>{
  const a=v.run({feedback:0});
  assert.equal(v.summary(a).serviceExcess,0);
  assert.ok(a.shock.series.every(row=>row.shifted===0));
});
test('cash accounting, hours bounds, cumulative counts and frame totals',()=>{
  for(const branch of v.arms){
    let cumulative=0;
    for(const [i,row] of r[branch].series.entries()){
      assert.equal(row.short,row.district.reduce((s,x)=>s+x,0));
      assert.equal(row.short,r[branch].frames[i].filter(x=>x===3).length);
      assert.ok(row.hours.every(x=>x>=.35&&x<=1));
      cumulative+=row.short;
      assert.equal(cumulative,row.cumulative);
      const h=r[branch].trace[i];
      assert.equal(h.previous+h.income+h.relief-h.essential-h.purchase,h.cash);
      assert.equal(h.expense-h.essential,h.missing);
      assert.ok(h.cash>=0);
    }
  }
});
test('unsubsidized household 2 indirect effect',()=>{
  assert.deepEqual(v.arms.map(a=>r[a].trace[44].missing),[0,28,0]);
  assert.equal(r.response.trace[44].relief,0);
});
test('invalid scenarios and unknown fields rejected',()=>{
  for(const bad of [{cut:101},{duration:0},{seed:1.1},{foo:0},{seed:'3'},null,[]])assert.throws(()=>v.config(bad));
  assert.throws(()=>v.simulate({},'other'));
  assert.throws(()=>v.simulate({},'shock',{trace:v.N}));
});
test('forecast cannot read past day 21 and repeats test fixture',()=>{
  const history=r.shock.series.slice(0,21);
  assert.throws(()=>f.features(r.shock.series));
  assert.throws(()=>f.features(history.slice().reverse()));
  assert.ok(Math.abs(f.predict(learned.model,history)-.5406659268553257)<1e-8);
  assert.equal(learned.version,v.VERSION);
});
test('nearest rank paired quantiles',()=>{
  assert.deepEqual(v.distribution([5,1,4,2,3]),{p10:1,median:3,p90:5,mean:3});
});
test('edge settings do not break accounting',()=>{
  for(const seed of [1,1000000000]){
    const a=v.run({seed,feedback:150,cut:100,support:0,duration:70,delay:0});
    assert.ok(a.shock.series.every(o=>o.short<=v.N&&o.balance>=0));
  }
});
