// The same module runs in Node and in the bundled offline console.
const Vivarium = (() => {
  'use strict';
  const VERSION = '0.1.0', DISTRICTS = ['Northbank','Foundry','Lakeview','Midtown','Orchard','West End'];
  const SIZE = 400, N = SIZE * DISTRICTS.length, DAYS = 90, START = 15;
  const defaults = {seed:42,cut:65,duration:42,support:85,delay:7,feedback:100};
  const bounds = {seed:[1,1000000000],cut:[0,100],duration:[7,70],support:[0,100],delay:[0,42],feedback:[0,150]};
  const arms = ['baseline','shock','response'];
  const clamp = (x, lo, hi) => Math.min(hi,Math.max(lo,x));
  function config(input={}) {
    if (!input || typeof input!=='object' || Array.isArray(input)) throw Error('Expected a scenario object');
    for (const k of Object.keys(input)) {
      const v=input[k];
      if (!Object.hasOwn(bounds,k) || !Number.isInteger(v) || v<bounds[k][0] || v>bounds[k][1]) {
        throw RangeError('Invalid scenario parameter: '+k);
      }
    }
    return {...defaults,...input};
  }
  // Stateless draws preserve the noise pairing even if a branch skips an action.
  function draw(seed,i,t,k) {
    let a=seed ^ Math.imul(i+1,0x9e3779b1) ^ Math.imul(t+1,0x85ebca77) ^ Math.imul(k+1,0xc2b2ae3d);
    a=Math.imul(a^(a>>>16),0x7feb352d);
    a=Math.imul(a^(a>>>15),0x846ca68b);
    return ((a^(a>>>16))>>>0)/4294967296;
  }
  function city(input={}) {
    const c=config(input);
    const demand=Array(6).fill(0);
    const agents=Array.from({length:N},(_,i)=>{
      const d=Math.floor(i/SIZE), u=k=>draw(c.seed,i,0,k);
      const p=[.54,.43,.28,.34,.14,.22][d];
      const job=u(0)<p?'BPO':u(0)<p+.32?'Services':'Other';
      const wage=Math.round((job==='BPO'?105:job==='Services'?79:96)*(.8+.4*u(1)));
      const need=Math.round(wage*(.60+.25*u(2)));
      const want=Math.max(1,wage-need-2);
      const cash=Math.round(need*(.35+19*u(3)**2));
      const selected=job==='BPO' && u(4)<c.cut/100;
      demand[d]+=want;
      return {i,d,job,wage,need,want,cash,selected};
    });
    return {agents,demand,selected:agents.filter(h=>h.selected).length};
  }
  // District service hours follow a lagged demand signal. Same-day spending
  // never changes same-day pay. A district sees 20% of citywide activity.
  function simulate(input={},arm='shock',opts={}) {
    const c=config(input);
    if(!arms.includes(arm)) throw Error('Unknown branch');
    if(opts.trace!=null && (!Number.isInteger(opts.trace)||opts.trace<0||opts.trace>=N)) throw Error('Unknown household');
    const {agents,demand,selected}=city(c);
    const series=[],trace=[],frames=[];
    const memory=Array(6).fill(1);
    let cumulative=0, budget=0, indirect=0, initial=agents.reduce((s,h)=>s+h.cash,0);
    for(let t=1;t<=DAYS;t++) {
      const live=arm!=='baseline' && t>=START && t<START+c.duration;
      const paying=live && arm==='response' && t>=START+c.delay;
      const district=Array(6).fill(0),sales=Array(6).fill(0);
      const hours=memory.map(x=>clamp(1-c.feedback/100*1.10*Math.max(0,.90-x),.35,1));
      const frame=opts.frames?new Uint8Array(N):null;
      let short=0, shifted=0, flow=0, gap=0, incomes=0, paid=0, balance=0, spill=0;
      for(const a of agents) {
        const suspended=live && a.selected;
        const rate=a.job==='Services'?hours[a.d]:1;
        const income=suspended?0:Math.round(rate*a.wage);
        const relief=suspended&&paying?Math.round(a.wage*c.support/100):0;
        const expense=a.need+(draw(c.seed,a.i,t,5)<.035?Math.round(.85*a.need):0);
        const previous=a.cash, available=previous+income+relief;
        const essential=Math.min(available,expense), missing=expense-essential;
        const free=available-essential;
        // Precautionary spending depends on liquid reserves and current income.
        const target=Math.round(a.want*(.88+.24*draw(c.seed,a.i,t,6)));
        const purchase=Math.min(free,Math.round(target*clamp(free/(3*a.need),0,1)*(.25+.75*(income+relief)/a.wage)));
        a.cash=free-purchase;
        if (missing>0) {
          short++; district[a.d]++;
          if(a.job==='Services') spill++;
        }
        if(a.job==='Services' && income<a.wage) shifted++;
        sales[a.d]+=purchase; flow+=relief; gap+=missing;
        incomes+=income;paid+=essential;balance+=a.cash;
        if(frame) frame[a.i]=missing?3:suspended?2:income<a.wage?1:0;
        if(a.i===opts.trace) trace.push({day:t,previous,income,relief,expense,essential,purchase,cash:a.cash,missing});
      }
      const volume=sales.reduce((s,v)=>s+v,0);
      if (balance!==initial+incomes+flow-paid-volume) throw Error('Household ledger drift');
      initial=balance;
      const activity=volume/demand.reduce((s,v)=>s+v,0);
      for(let d=0;d<6;d++) memory[d]=.8*memory[d]+.2*(.8*sales[d]/demand[d]+.2*activity);
      cumulative+=short; budget+=flow; indirect+=spill;
      series.push({day:t,short,district,shifted,spill,indirect,volume,gap,flow,budget,cumulative,balance,incomes,paid,hours});
      if(frame) frames.push(frame);
    }
    return {arm,selected,series,trace,frames};
  }
  function run(input={},opts={}) {
    const c=config(input);
    const result={version:VERSION,config:c};
    for(const arm of arms) result[arm]=simulate(c,arm,opts);
    return result;
  }
  function summary(r) {
    const ends=arms.map(a=>r[a].series.at(-1));
    const [b,s,p]=ends;
    return {seed:r.config.seed,selected:r.shock.selected,baseline:b.cumulative,
      shock:s.cumulative,response:p.cumulative,excess:s.cumulative-b.cumulative,
      avoided:s.cumulative-p.cumulative,cost:p.budget,
      serviceExcess:s.indirect-b.indirect,peak:Math.max(...r.shock.series.map(x=>x.short))};
  }
  function distribution(xs) {
    if(!xs.length) throw Error('Empty sample');
    const sorted=xs.slice().sort((a,b)=>a-b);
    const q=p=>sorted[Math.max(0,Math.ceil(p*xs.length)-1)];
    return {p10:q(.1),median:q(.5),p90:q(.9),mean:xs.reduce((a,b)=>a+b,0)/xs.length};
  }
  return {VERSION,N,SIZE,DAYS,START,DISTRICTS,defaults,bounds,arms,config,city,draw,simulate,run,summary,distribution};
})();
if(typeof module!=='undefined') module.exports=Vivarium;
