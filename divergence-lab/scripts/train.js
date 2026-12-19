const v=require('../src/engine'), f=require('../src/forecast');
function sample(seed,shifted){
  const rand=(k,a,b)=>a+Math.floor(v.draw(seed,0,0,100+k)*(b-a+1));
  const c={seed,cut:rand(1,15,95),duration:rand(2,14,56),feedback:shifted?rand(3,130,150):rand(3,50,115)};
  const series=v.simulate(c,'shock').series;
  const history=series.slice(0,21);
  return {x:f.features(history),history,y:+(series[34].short>=480),persistence:+(series[20].short>=480)};
}
const mean=xs=>xs.reduce((s,x)=>s+x,0)/xs.length;
function fit(rows){
  const mu=f.fields.map((_,j)=>mean(rows.map(r=>r.x[j])));
  const sd=mu.map((m,j)=>Math.sqrt(mean(rows.map(r=>(r.x[j]-m)**2)))||1);
  const data=rows.map(r=>[1,...r.x.map((x,j)=>(x-mu[j])/sd[j])]);
  const w=Array(mu.length+1).fill(0);
  for(let step=0;step<1500;step++){
    const g=w.map(()=>0);
    data.forEach((x,i)=>{
      const p=f.sigmoid(x.reduce((s,a,j)=>s+a*w[j],0));
      for(let j=0;j<w.length;j++) g[j]+=(p-rows[i].y)*x[j];
    });
    for(let j=0;j<w.length;j++) w[j]-=.15*(g[j]/rows.length+(j?.002*w[j]:0));
  }
  return {mu,sd,coef:w.slice(1),intercept:w[0]};
}
const generate=(first,n,shift=false)=>Array.from({length:n},(_,i)=>sample(i+first,shift));
const train=generate(10001,800), prevalence=mean(train.map(r=>r.y)),model=fit(train);
function evaluate(rows){
  const p=rows.map(r=>f.predict(model,r.history));
  const brier=fn=>mean(rows.map((r,i)=>(fn(r,i)-r.y)**2));
  const bins=Array.from({length:5},(_,i)=>{
    const ids=rows.map((_,j)=>j).filter(j=>Math.min(4,Math.floor(5*p[j]))===i);
    return {n:ids.length,pred:ids.length?mean(ids.map(j=>p[j])):null,observed:ids.length?mean(ids.map(j=>rows[j].y)):null};
  });
  return {n:rows.length,events:rows.filter(r=>r.y).length,model:brier((r,i)=>p[i]),
    constant:brier(()=>prevalence),persistence:brier(r=>r.persistence),bins};
}
console.log(JSON.stringify({version:v.VERSION,target:'shock: at least 480 households short on day 35, as of day 21',
  fields:f.fields,train:{n:train.length,prevalence},model,test:evaluate(generate(20001,300)),
  shifted:evaluate(generate(30001,300,true))},null,2));
