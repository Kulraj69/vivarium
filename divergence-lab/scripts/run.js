// node scripts/run.js [scenario.json] [number of seeds] [full|summary]
const fs=require('node:fs'), v=require('../src/engine');
const c=v.config(process.argv[2]?JSON.parse(fs.readFileSync(process.argv[2],'utf8')):{});
const count=Number(process.argv[3]||1);
if(!Number.isInteger(count)||count<1||count>10000||c.seed+count-1>v.bounds.seed[1]) throw Error('Bad seed range');
if(process.argv[4]==='full'){
  if(count!==1) throw Error('Full export needs one seed');
  console.log(JSON.stringify(v.run(c)));
} else {
  const rows=Array.from({length:count},(_,i)=>v.summary(v.run({...c,seed:c.seed+i})));
  const stats={};
  for (const key of Object.keys(rows[0]).filter(k=>k!=='seed')) stats[key]=v.distribution(rows.map(r=>r[key]));
  console.log(JSON.stringify({version:v.VERSION,config:c,count,stats,rows},null,2));
}
