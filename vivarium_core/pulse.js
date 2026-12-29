(()=>{
'use strict';
const url='https://raw.githubusercontent.com/Kulraj69/vivarium/forecast-data/pulse.json';
const NS='http://www.w3.org/2000/svg';
let state=payload.pulse,busy=false;
function valid(d){
 if(!d||d.version!==state.version||!Number.isFinite(d.checked)||d.checked<state.checked||d.checked>Date.now()/1000+300)return false;
 if(!d.feeds||typeof d.feeds!=='object')return false;
 return Object.values(d.feeds).every(f=>typeof f.name==='string'&&typeof f.status==='string'&&
  (f.value==null||Number.isFinite(f.value))&&(f.spark==null||(Array.isArray(f.spark)&&f.spark.every(Number.isFinite))));
}
function number(v,unit){
 if(v==null)return '—';
 const a=Math.abs(v);
 const text=a!==0&&(a<1e-3||a>=1e7)?v.toExponential(1):v.toLocaleString('en-US',{maximumFractionDigits:a<10?2:a<1000?1:0});
 return unit&&unit!=='index'?text+' '+unit:text;
}
function spark(values){
 const svg=document.createElementNS(NS,'svg');svg.setAttribute('viewBox','0 0 120 28');svg.setAttribute('aria-hidden','true');
 if(!values||values.length<2)return svg;
 const lo=Math.min(...values),hi=Math.max(...values),span=hi-lo||1;
 const pts=values.map((v,i)=>(i*120/(values.length-1)).toFixed(1)+','+(25-22*(v-lo)/span).toFixed(1)).join(' ');
 const line=document.createElementNS(NS,'polyline');
 line.setAttribute('points',pts);line.setAttribute('fill','none');line.setAttribute('stroke','currentColor');line.setAttribute('stroke-width','1.2');
 svg.append(line);return svg;
}
function versus(f){
 if(f.z==null)return ['Not enough history','quiet'];
 if(f.unusual)return [(f.z>0?'Unusually high':'Unusually low')+' ('+f.z.toFixed(1)+')','flag'];
 return ['Within its usual range','quiet'];
}
function render(data,saved){
 const feeds=Object.values(data.feeds).sort((a,b)=>a.domain.localeCompare(b.domain)||a.name.localeCompare(b.name));
 const ok=feeds.filter(f=>f.status==='ok').length,odd=feeds.filter(f=>f.status==='ok'&&f.unusual).length;
 const when=new Date(data.checked*1000).toISOString().slice(0,16).replace('T',' ');
 put('pulseStatus',(saved?'Saved copy · ':'')+ok+' of '+feeds.length+' live feeds current · '+odd+' unusual '+(odd===1?'reading':'readings')+' · '+data.registered+' sources registered · checked '+when+' UTC');
 $('pulseRows').replaceChildren(...feeds.map(f=>{
  const tr=document.createElement('tr');
  const name=document.createElement('td'),link=document.createElement('a');
  if(/^https:\/\//.test(f.info))link.href=f.info;link.rel='noopener';link.textContent=f.name;
  name.append(link,el('small',f.domain+' · '+f.provider));
  const trend=document.createElement('td');trend.append(spark(f.spark));
  const [label,tone]=f.status==='ok'?versus(f):['—','quiet'];
  const cmp=el('td',label);cmp.className=tone;
  const status=el('td',f.status==='ok'?'Current':f.status==='late'?'Late':'Failed: '+f.status);
  if(f.status!=='ok')status.className='flag';
  tr.append(name,el('td',number(f.value,f.unit)),trend,cmp,el('td',f.asof?f.asof.replace('T',' ').replace(':00Z',':00'):'—'),status);
  return tr;
 }));
}
async function sync(){
 if(busy||location.protocol==='file:')return;busy=true;
 try{
  const res=await fetch(url,{credentials:'omit',cache:'no-store',signal:AbortSignal.timeout(14000)});
  if(!res.ok)throw Error('unavailable');
  const d=await res.json();
  if(!valid(d))throw Error('unexpected data');
  state=d;render(d,false);
 }catch{render(state,true)}
 finally{busy=false}
}
render(state,true);sync();
document.addEventListener('visibilitychange',()=>{if(!document.hidden)sync()});
})();
