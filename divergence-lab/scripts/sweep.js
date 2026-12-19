// Paired policy sweep. Dominance uses average costs and avoided household-days.
const v=require('../src/engine');
const n=Number(process.argv[2]||20);
if(!Number.isInteger(n)||n<1||n>1000) throw Error('Pass 1 to 1000 paired worlds');
const rows=[];
for(const feedback of [0,75,100,125]){
  const base=Array.from({length:n},(_,i)=>v.simulate({seed:42+i,feedback},'shock').series.at(-1));
  for(const support of [0,50,70,85,100]) for(const delay of (support?[0,7,14]:[0])){
    const worlds=base.map((s,i)=>{
      const p=v.simulate({seed:42+i,feedback,support,delay},'response').series.at(-1);
      return {cost:p.budget,avoided:s.cumulative-p.cumulative};
    });
    const stats=v.distribution(worlds.map(x=>x.avoided));
    rows.push({feedback,support,delay,cost:v.distribution(worlds.map(x=>x.cost)).mean,
       avoided:stats.mean,p10:stats.p10,p90:stats.p90});
  }
}
console.log('worlds,feedback,support,delay,meanCost,meanAvoided,p10,p90,frontier');
for(const x of rows){
  const dominated=rows.some(y=>x.feedback===y.feedback && y.cost<=x.cost && y.avoided>=x.avoided &&
    (y.cost<x.cost || y.avoided>x.avoided));
  console.log([n,...Object.values(x),!dominated].join(','));
}
