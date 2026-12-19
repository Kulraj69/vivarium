const E=require('./dist/engine.js'),fs=require('node:fs');
const w=E.newWorld({count:14,seed:42});
fs.mkdirSync('data',{recursive:true});
let events=[...w.events].reverse();
for(let d=0;d<120;d++){
 let last=w.serial;
 E.advance(w,288);
 let batch=w.events.filter(e=>e.id>last).reverse();
 if(batch.length!==w.serial-last)throw Error('Missing events');
 events.push(...batch)
}
const keys=Object.keys(w.history[0]);
fs.writeFileSync('data/history.csv',[keys.join(','),...w.history.map(h=>keys.map(k=>h[k]).join(','))].join('\n'));
fs.writeFileSync('data/events.jsonl',events.map(e=>JSON.stringify(e)).join('\n'));
fs.writeFileSync('data/world.json',JSON.stringify(w));
console.log(events.length,'events',w.generation,'generations',w.agents.length,'alive')
