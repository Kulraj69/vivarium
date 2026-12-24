(()=>{
'use strict';
const url='https://raw.githubusercontent.com/Kulraj69/vivarium/forecast-data/energy-ledger.json';
const arms=['storage','flows'],labels={storage:'Storage',flows:'Oil flows',context:'Context'};
const fmt=v=>v.toLocaleString('en-US',{maximumFractionDigits:4});
const day=d=>new Date(d+'T00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'});
const iso=d=>typeof d==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(d)&&Number.isFinite(Date.parse(d));
const prob=p=>Number.isFinite(p)&&p>=0&&p<=1;
let state=payload.oil, mode='Saved copy', busy=false;
const sourceKeys=Object.keys(payload.oil.sources);
function valid(data){
 if(data.version!==state.version||!Number.isFinite(data.checked)||data.checked<state.checked||data.checked>Date.now()/1000+300)return false;
 for(const k of sourceKeys){
  const v=data.sources[k];
  if(!v||v.code!==payload.oil.sources[k].code||typeof v.status!=='string')return false;
  if(v.status==='ok'&&(!iso(v.asof)||!iso(v.previous)||![v.value,v.change].every(Number.isFinite)))return false
 }
 for(const key of arms){
  const arm=data.arms[key];
  if(typeof arm.status!=='string'||!Array.isArray(arm.rows))return false;
  for(const r of [...arm.rows,...(arm.replay||[])]){
   if(!iso(r.origin)||!iso(r.target)||!prob(r.control)||!prob(r.candidate))return false;
   if(r.y!=null&&(![0,1].includes(r.y)||!Number.isFinite(r.actual)))return false
  }
  if(!arm.rows.every(r=>iso(r.start)&&[r.issued,r.primary_issued,...r.limits].every(Number.isFinite)))return false;
  if(!(arm.replay||[]).every(r=>r.y!=null))return false
 }
 return true
}
function sources(){
 const filter=$('oilFilter').value,rows=[];
 let available=0;
 for(const k of sourceKeys){
  const v=state.sources[k],meta=payload.oil.sources[k],ok=v.status==='ok';
  if(ok)available++;
  const role=['us','cushing'].includes(k)?'storage':meta.provider==='FRED'?'context':'flows';
  if(filter&&filter!==role)continue;
  const tr=el('tr','');
  for(const val of [meta.name,labels[role],ok?day(v.asof):v.status,ok?fmt(v.value)+' '+meta.unit:'—',
   ok?(v.change>0?'+':'')+fmt(v.change)+(meta.unit==='%'?' pp':''):'—',ok?day(v.previous):'—'])tr.append(el('td',val));
  const cell=el('td',''),a=el('a',meta.provider+' · '+meta.code);a.href=meta.url;cell.append(a);tr.append(cell);rows.push(tr)
 }
 $('oilInputs').replaceChildren(...rows);
 put('oilCount',available+' of '+sourceKeys.length+' public inputs available')
}
function forecasts(){
 const all=arms.flatMap(k=>state.arms[k].rows);
 const ref=all.sort((a,b)=>b.target.localeCompare(a.target))[0];
 $('oilLink').hidden=!ref;
 if(!ref){
  put('oilWindow','Waiting for an aligned forecast window');
  $('oilModels').replaceChildren();put('oilTerms','');put('oilOutcome','');return
 }
 $('oilLink').href='#monitor/energy/'+ref.target;
 put('oilWindow','Weekly Brent average  /  '+day(ref.start)+' – '+day(ref.target));
 const map=arms.map(k=>state.arms[k].rows.find(r=>r.target===ref.target));
 const cards=['Original forecast','With storage','With oil flows'].map((name,i)=>{
  const card=node('div','oil-model'),entry=i?map[i-1]:ref;
  const p=i?entry?.candidate:ref.control;
  const time=i?entry?.issued:ref.primary_issued;
  const label=['Brent price history','Cushing and US commercial stocks','Spread, crude balance and utilization'][i];
  card.append(el('h3',name),el('strong',p==null?'—':pct(p)),el('small',label),
    el('small',time?'Issued '+stamp(time)+' UTC':'No matched forecast'));
  return card
 });
 $('oilModels').replaceChildren(...cards);
 put('oilTerms','Threshold met at $'+ref.limits[0].toFixed(2)+' or less, or $'+ref.limits[1].toFixed(2)+' or more per barrel.');
 put('oilOutcome',ref.expired?'Unscored':ref.y==null?'Outcome pending':(ref.y?'Met':'Missed')+' · $'+ref.actual.toFixed(2))
}
function rows(){
 const year=$('oilPeriod').value;
 return (state.arms[$('oilArm').value].replay||[]).filter(r=>!year||r.target.startsWith(year))
}
function plot(data,key){
 const graph=$('oilGraph');graph.replaceChildren();
 if(!data.length){put('oilSpan','');return}
 const w=760,h=186,X=i=>48+(w-58)*i/Math.max(1,data.length-1),Y=p=>h-155*p;
 const tone=key==='storage'?'#27554d':'#8c3020';
 $('oil').querySelector('.oil-key b').style.color=tone;
 const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');
 svg.setAttribute('viewBox','0 0 760 204');svg.setAttribute('role','img');
 svg.setAttribute('aria-label','Reconstructed Brent probabilities for '+data.length+' weeks. Diamonds mark realized threshold events.');
 function add(tag,attrs,txt){
  const n=document.createElementNS(ns,tag);
  for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);
  if(txt)n.textContent=txt;
  svg.append(n);return n
 }
 for(const p of [0,.25,.5,.75,1]){
  add('line',{x1:47,x2:754,y1:Y(p),y2:Y(p),stroke:'#bdab8b'});
  add('text',{x:41,y:Y(p)+5,'text-anchor':'end','font-size':14,fill:'#695237'},Math.round(p*100)+'%')
 }
 for(const [field,color] of [['control','#695237'],['candidate',tone]]){
  add('polyline',{points:data.map((r,i)=>X(i)+','+Y(r[field])).join(' '),stroke:color,fill:'none','stroke-width':2,'stroke-linejoin':'round'})
 }
 data.forEach((r,i)=>{
  const x=X(i);
  if(r.y)add('path',{d:'M'+x+' 6l4 5-4 5-4-5Z',fill:'#987637'});
  const bar=add('rect',{x:x-3,y:2,width:7,height:192,fill:'transparent'});
  const title=document.createElementNS(ns,'title');title.textContent=day(r.target)+' · original '+pct(r.control)+' · experiment '+pct(r.candidate)+' · observed $'+r.actual.toFixed(2);bar.append(title)
 });
 graph.append(svg);
 put('oilSpan',day(data[0].target)+' – '+day(data.at(-1).target))
}
function scores(){
 const key=$('oilArm').value,arm=state.arms[key],data=rows();
 const live=arm.rows.filter(r=>r.y!=null);
 const loss=(a,k)=>a.reduce((sum,r)=>sum+(r[k]-r.y)**2,0)/a.length;
 const score=(a,k)=>a.length?loss(a,k).toFixed(5):'—';
 const pairs=[['Replayed weeks',String(data.length)],['Original Brier loss',score(data,'control')],[labels[key]+' Brier loss',score(data,'candidate')]];
 $('oilRecord').replaceChildren(...pairs.map(([label,v])=>{
  const line=node('div','row');line.append(el('span',label),el('b',v));return line
 }));
 const diff=loss(data,'control')-loss(data,'candidate');
 put('oilVerdict',data.length?'Replay loss was '+Math.abs(diff).toFixed(5)+(diff>0?' lower':diff<0?' higher':' different')+' with '+labels[key].toLowerCase()+'. Lower loss is better.':'No historical matches.');
 put('oilLive',(live.length?live.length+' matched outcomes · original '+score(live,'control')+' · experiment '+score(live,'candidate'):'No matched outcomes yet. Live performance is unknown.')+(arm.status==='ok'?'':' '+arm.status+'.'));
 put('oilCaution','Rebuilt from revised observations'+(arm.replay_asof?' through '+day(arm.replay_asof):'')+'. These are historical simulations. Only forecasts published before their target week enter the live comparison.');
 $('oilCsv').disabled=!data.length;plot(data,key)
}
function periods(){
 const current=$('oilPeriod').value;
 const years=[...new Set((state.arms[$('oilArm').value].replay||[]).map(r=>r.target.slice(0,4)))].sort().reverse();
 $('oilPeriod').replaceChildren(new Option('All weeks',''),...years.map(y=>new Option(y,y)));
 if(years.includes(current))$('oilPeriod').value=current;
 scores()
}
function render(){
 const stale=Date.now()/1000-state.checked>43200;
 put('oilStatus',(stale?'Delayed · ':'')+mode+' · '+stamp(state.checked)+' UTC');
 forecasts();periods();sources()
}
$('oilFilter').onchange=sources;$('oilArm').onchange=periods;$('oilPeriod').onchange=scores;
$('oilCsv').onclick=()=>{
 const fields=['origin','target','control','candidate','actual','y'];
 const csv=[fields.join(','),...rows().map(r=>fields.map(k=>r[k]).join(','))].join('\r\n');
 const a=el('a','');a.download='brent-'+$('oilArm').value+'-replay.csv';
 a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
};
async function refresh(){
 if(busy||document.hidden||$('oil').hidden||location.protocol==='file:')return;
 busy=true;
 try{
  const res=await fetch(url,{credentials:'omit',cache:'no-store',signal:AbortSignal.timeout(14000)});
  if(!res.ok)throw Error();
  const next=await res.json();
  if(!valid(next))throw Error();
  state=next;mode='Published ledger'
 }catch{mode='Saved copy · refresh failed'}
 finally{busy=false;render()}
}
render();refresh();window.addEventListener('hashchange',refresh);document.addEventListener('visibilitychange',refresh);setInterval(refresh,300000)
})();
