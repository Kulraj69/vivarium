(()=>{
'use strict';
const info={
 economy:{title:'Economy',short:'US initial claims',event:'Labor market shock',unit:'Initial claims',source:'US Department of Labor · FRED',url:'https://fred.stlouisfed.org/series/ICSA',color:'#325c52',icon:'M3 20h18M5 16v-4m5 4V8m5 8v-6m5 6V4',question:r=>'Will weekly US jobless claims reach '+Math.ceil(r.limits[1]).toLocaleString('en-US')+'? That’s 15% above the four-week average at issue.'},
 geopolitics:{title:'Geopolitics',short:'Geopolitical risk',event:'Tension in the press',unit:'Weekly GPR index',source:'Caldara & Iacoviello · GPR',url:'https://www.matteoiacoviello.com/gpr.htm',color:'#4e5069',icon:'M12 2a10 10 0 1 1 0 20 10 10 0 0 1 0-20M2 12h20M12 2c-6 5-6 15 0 20 6-5 6-15 0-20',question:r=>'Will the weekly news-based risk index reach '+r.limits[1].toFixed(2)+'? That’s the 90th percentile of the prior 104 weeks.'},
 energy:{title:'Energy',short:'Brent crude oil',event:'Oil price shock',unit:'Brent · USD/bbl',source:'US EIA · Europe Brent FOB',url:'https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=RBRTE&f=W',color:'#8c3020',icon:'M14 2 4 14h7l-1 8 10-13h-7z',question:r=>'Will the weekly average Brent price move at least 10% either way from $'+r.latest.toFixed(2)+' per barrel?'},
 supply:{title:'Supply chains',short:'Global logistics',event:'Supply chain pressure',unit:'Global pressure · σ',source:'New York Fed · GSCPI',url:'https://www.newyorkfed.org/research/policy/gscpi',color:'#896022',icon:'M12 2 3 7v10l9 5 9-5V7zM3 7l9 5 9-5m-9 5v10M7.5 4.5l9 5',question:()=> 'Will global supply chain pressure be at least one standard deviation above its historical average?'}
};
const keys=Object.keys(info),url='https://raw.githubusercontent.com/Kulraj69/vivarium/forecast-data/stress.json';
const dt=d=>new Date(d+'T00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'});
const period=(key,r)=>key==='supply'?dt(r.target).split(' ').slice(1).join(' '):(r.start.slice(0,4)===r.target.slice(0,4)?dt(r.start).split(' ').slice(0,2).join(' '):dt(r.start))+' – '+dt(r.target);
const amount=(k,v)=>k==='economy'?v.toLocaleString('en-US'):k==='energy'?'$'+v.toFixed(2):v.toFixed(2);
const paths=(a,w,h,limits=[])=>{
 const values=a.map(t=>t[1]),nums=values.concat(limits.filter(Number.isFinite)),lo=Math.min(...nums),hi=Math.max(...nums);
 const Y=v=>4+(hi-v)*(h-8)/(hi-lo||1),X=i=>w*i/(a.length-1);
 return {Y,X,d:values.map((v,i)=>(i?'L':'M')+X(i).toFixed(2)+' '+Y(v).toFixed(2)).join('')};
};
let data=payload.stress,chosen='energy',savedOnly=true;
const anim=$('planet'),ctx=anim.getContext('2d'),PI=Math.PI,T=2*PI;
const motion=matchMedia('(prefers-reduced-motion: reduce)');
let angle=-.56,paused=motion.matches,pressed=null,prev=0;
const roman=['I','II','III','IV'],ink='#47301d',gold='#997136',red='#892f25';
const R=348,tilt=.34,st=Math.sin(tilt),ct=Math.cos(tilt);
const arc=(r,a,b,col,width=1)=>{ctx.beginPath();ctx.arc(0,0,r,a,b);ctx.strokeStyle=col;ctx.lineWidth=width;ctx.stroke()};
const dot=(x,y,r,col)=>{ctx.beginPath();ctx.arc(x,y,r,0,T);ctx.fillStyle=col;ctx.fill()};
const line=(r1,r2,t,col,width=1)=>{const x=Math.cos(t),y=Math.sin(t);ctx.beginPath();ctx.moveTo(r1*x,r1*y);ctx.lineTo(r2*x,r2*y);ctx.strokeStyle=col;ctx.lineWidth=width;ctx.stroke()};
const label=(s,x,y,size,col=ink)=>{
 ctx.textAlign='center';ctx.font=size+'px Atlas, Georgia, serif';ctx.fillStyle=col;ctx.fillText(s,x,y+size*.33)
};
// Rasterize Natural Earth polygons once. Longitude shifts reuse the same inverse orthographic projection.
function engraving(){
 const W=2400,H=W/2,map=document.createElement('canvas');
 map.width=W;map.height=H;
 const c=map.getContext('2d');
 for(const ring of payload.coasts){
  c.beginPath();
  for(let i=0;i<ring.length;i+=2)c.lineTo(W/2+ring[i]*W/36000,H/2-ring[i+1]*H/18000);
  c.closePath();c.fillStyle='#888';c.fill();c.strokeStyle='#fff';c.lineWidth=2.2;c.stroke()
 }
 const rgba=c.getImageData(0,0,W,H).data,mask=new Uint8Array(W*H);
 for(let i=0;i<mask.length;i++)mask[i]=rgba[i*4]>160?2:rgba[i*4+3]>120?1:0;
 const w=R*2,img=ctx.createImageData(w,w),pixels=new Uint32Array(img.data.buffer);
 const pos=new Int32Array(w*w),ocean=new Uint32Array(w*w),land=new Uint32Array(w*w);
 function rgb(r,g,b){return (255<<24)|(b<<16)|(g<<8)|r}
 let seed=739;
 for(let y=0;y<w;y++)for(let x=0;x<w;x++){
  const i=y*w+x,a=(x-R+.5)/R,b=(y-R+.5)/R,z=Math.sqrt(1-a*a-b*b);
  if(!Number.isFinite(z)){pos[i]=-1;continue}
  const phi=Math.asin(st*z-ct*b),theta=Math.atan2(a,ct*z+st*b);
  pos[i]=Math.floor(H*(.5-phi/PI))*W+Math.floor(W*(.5+theta/T));
  seed=seed*16807%2147483647;
  const shade=Math.floor(38*(1-z)+23*(a+b)+seed/2147483647*28);
  const hatch=(x+y)%6<2?37:0, waves=(y+Math.round(1.1*Math.cos(x*.06)))%7===0?29:0;
  const v=Math.max(0,shade+waves),u=Math.max(0,shade+hatch);
  ocean[i]=rgb(245-v,234-v,199-v);land[i]=rgb(202-u,163-u,Math.max(25,102-u))
 }
 return ()=>{
  const offset=(Math.round(-angle*W/T)%W+W)%W;
  for(let i=0;i<pos.length;i++){
   const p=pos[i];if(p<0)continue;
   const val=mask[p+offset-(p%W+offset>=W?W:0)];
   pixels[i]=val===2?rgb(90,62,31):val?land[i]:ocean[i]
  }
  ctx.putImageData(img,500-R,500-R)
 }
}
const paint=engraving();
function rose(x,y,r){
 ctx.save();ctx.translate(x,y);ctx.lineWidth=1.3;
 for(let i=0;i<16;i++){
  const h=i%2?r*.39:i%4?r*.65:r;
  ctx.rotate(PI/8);
  for(const side of [-1,1]){
   ctx.beginPath();ctx.moveTo(0,0);ctx.lineTo(side*r*.1,-r*.12);ctx.lineTo(0,-h);ctx.closePath();
   ctx.strokeStyle=gold;ctx.stroke();ctx.fillStyle=side>0?ink:'#f3dfb2';ctx.fill()
  }
 }
 dot(0,0,r*.085,red);ctx.restore()
}
function earth(){
 ctx.setTransform(1,0,0,1,500,500);ctx.clearRect(-500,-500,1000,1000);
 paint();
 const project=(a,b)=>{
  const x=Math.cos(b)*Math.sin(a),y=Math.sin(b),z=Math.cos(b)*Math.cos(a);
  return [R*x,R*(st*z-ct*y),ct*z+st*y]
 };
 for(let k=0;k<35;k++){
  let pen=false;ctx.beginPath();
  for(let j=0;j<=144;j++){
   const [x,y,z]=project(k<24?angle+T*k/24:T*j/144,k<24?PI*(j/144-.5):(k-29)*PI/12);
   if(z<0){pen=false;continue}
   if(pen)ctx.lineTo(x,y);else ctx.moveTo(x,y);pen=true
  }
  ctx.lineWidth=k===29?2:1.25;ctx.strokeStyle=k===29?'#832d2288':'#51361276';ctx.stroke()
 }
 for(const [lon,lat,name] of [[17,11,'A F R I C A'],[22,51,'E U R O P A'],[82,42,'A S I A'],[-58,-13,'A M E R I C A'],[-100,43,'A M E R I C A'],[134,-26,'A U S T R A L I A'],[72,-14,'I N D I C U S'],[-149,8,'P A C I F I C U S'],[-34,21,'A T L A N T I C U S']]){
  const [x,y,z]=project(angle+lon*PI/180,lat*PI/180);
  if(z<.56)continue;
  ctx.save();ctx.translate(x,y);ctx.rotate(.19*x/R);ctx.globalAlpha=Math.min(1,(z-.56)*6);
  ctx.shadowBlur=4;ctx.shadowColor='#fff7de';label(name,0,0,20,'#311e0c');ctx.restore()
 }
 for(const r of [348,353,363,382,389,414,422,436,440])arc(r,0,T,r%2?gold:ink,r===348||r===440?3:1.4);
 for(let j=0;j<360;j++){
  const t=j*T/360;
  line(364,j%5?372:382,t,ink,j%5?1.1:2.4);
  if(j%10===0)arc(429,t,t+T/72,gold,11);
  if(j%30===0&&j%90)label(''+j,462*Math.sin(t),-462*Math.cos(t),21)
 }
 keys.forEach((k,i)=>{
  const start=-PI/2+i*PI/2+.012,end=start+PI/2-.024,r=data.feeds[k].rows.at(-1);
  const col=info[k].color,center=(start+end)/2;
  if(r){
   const a=start+(end-start)*r.p;
   arc(401,start,end,col+'23',19);arc(401,start,a,col,17);
   dot(Math.cos(a)*401,Math.sin(a)*401,7,'#fae9c1')
  }
  const x=464*Math.cos(center),y=464*Math.sin(center);
  dot(x,y,27,ink);dot(x,y,25,k===chosen?red:'#f3e5c7');
  label(roman[i],x,y,26,k===chosen?'#fff0d6':ink)
 });
 ['N','E','S','W'].forEach((s,i)=>{
  const a=i*PI/2;rose(409*Math.sin(a),-409*Math.cos(a),43);
  label(s,477*Math.sin(a),-477*Math.cos(a),33,red)
 });
}
document.fonts.ready.then(earth);
let running=false;
function animate(){
 if(running)return;running=true;
 const step=t=>{if(paused||document.hidden||$('monitor').hidden){running=false;return}
  if(!pressed&&t-prev>=80){angle+=Math.min(100,t-prev)*.000022;prev=t;earth()}
  requestAnimationFrame(step)};
 requestAnimationFrame(step)
}
function rotation(){
 const b=$('pauseOrbit');b.dataset.paused=String(paused);b.setAttribute('aria-label',paused?'Resume rotation':'Pause rotation');earth();animate()
}
$('pauseOrbit').onclick=()=>{paused=!paused;rotation()};
anim.onpointerdown=e=>{pressed=[e.clientX,angle];anim.setPointerCapture(e.pointerId)};
anim.onpointermove=e=>{if(pressed){angle=pressed[1]+(e.clientX-pressed[0])*.009;earth()}};
anim.onlostpointercapture=()=>{pressed=null};
window.addEventListener('hashchange',()=>requestAnimationFrame(animate));
const site='https://kulraj69.github.io/vivarium/';
const routeTo=(k,r)=>'#monitor/'+k+'/'+r.target;
let target='',archive=null;
async function readRoute(){
 const [section,k,date]=location.hash.split('/');
 if(section&&section!=='#monitor')return;
 if(keys.includes(k))chosen=k;
 target=keys.includes(k)&&/^\d{4}-\d{2}-\d{2}$/.test(date)?date:'';
 render();
 if(target&&!data.feeds[chosen].rows.some(r=>r.target===target)&&!archive&&location.protocol!=='file:'){
  try{
   const response=await fetch(url.replace('stress.json','stress-ledger.json'),{credentials:'omit',signal:AbortSignal.timeout(14000)});
   if(response.ok)archive=(await response.json()).feeds;
  }catch{}
  render()
 }
}
window.addEventListener('hashchange',readRoute);
async function copyText(button,txt){
 const old=button.textContent;
 try{
  await navigator.clipboard.writeText(txt);button.textContent='Copied ✓';
  setTimeout(()=>button.textContent=old,1800)
 }catch{window.prompt('Copy this text',txt)}
}
$('follow').onclick=()=>$('subscribe').showModal();
$('closeFeed').onclick=()=>$('subscribe').close();
$('copyFeed').onclick=e=>copyText(e.currentTarget,$('feedURL').value);
$('feedURL').onclick=e=>e.target.select();
$('csv').onclick=()=>{
 const lines=['domain,issued_utc,start,target,probability,observed,threshold_met,brier_loss'];
 for(const k of keys){
  if($('filterDomain').value&&$('filterDomain').value!==k)continue;
  for(const r of data.feeds[k].rows){
   const fields=[k,stamp(r.issued),r.start,r.target,r.p,r.actual,r.y,r.loss];
   if(fields.every(v=>v==null||Number.isFinite(v)||/^[a-z]+$|^\d{4}-\d{2}-\d{2}( \d{2}:\d{2})?$/.test(v)))lines.push(fields.join(','))
  }
 }
 const a=el('a','');a.download='rehoboam-forecasts.csv';
 a.href=URL.createObjectURL(new Blob([lines.join('\r\n')],{type:'text/csv'}));
 a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
};
function render(){
 const entries=[],metrics=[];
 keys.forEach((k,i)=>{
  const f=data.feeds[k],r=f.rows.at(-1),m=info[k],btn=$('ch-'+k);
  btn.style.setProperty('--c',m.color);btn.setAttribute('aria-pressed',String(k===chosen));
  btn.querySelector('b').textContent=r?pct(r.p):'—';
  btn.querySelector('.ind-base span').textContent=f.status==='ok'?m.short:'Data delayed';
  if(f.history.length>1)btn.querySelector('.spark').setAttribute('d',paths(f.history.slice(-26),95,26).d);
  for(const row of f.rows)entries.push([k,row]);
  if(f.replay){
   const tr=el('tr','');
   for(const txt of [m.title,f.n,f.loss?.toFixed(3)??'—',f.baseline?.toFixed(3)??'—',f.surprises,f.replay.n,f.replay.loss.toFixed(4),f.replay.baseline.toFixed(4)])tr.append(el('td',txt));
   metrics.push(tr)
  }
 });
 const stale=Date.now()/1000-data.checked>43200||Date.now()/1000<data.checked-300;
 const healthy=keys.filter(k=>data.feeds[k].status==='ok').length;
 put('net',savedOnly?'Saved report':stale?'Updates delayed':healthy===4?'Monitoring · 4 sources':healthy+' of 4 sources current');
 $('net').parentNode.style.color=savedOnly||stale||healthy<4?'var(--hot)':'#315848';
 put('polled',dt(stamp(data.checked).slice(0,10))+' · '+stamp(data.checked).slice(-5)+' UTC');
 const feed=data.feeds[chosen],m=info[chosen],box=$('brief');
 const f=target&&!feed.rows.some(row=>row.target===target)&&archive?.[chosen]||feed;
 const index=target?f.rows.findIndex(row=>row.target===target):f.rows.length-1;
 const r=f.rows[index],prior=f.rows[index-1],compare=$('compare');
 compare.replaceChildren();compare.hidden=!r;
 box.style.setProperty('--tone',m.color);
 const desc=el('div',''),chartBox=el('div','');
 desc.append(node('div','ms-label',roman[keys.indexOf(chosen)]+'   ·   '+m.title+'   /   '+(target?'Dated forecast':'Latest forecast')),el('h2',m.event));
 if(r){
  desc.append(el('p',m.question(r)));
  const verdict=node('div','verdict'),periodText=el('span','Target period');periodText.append(el('br',''),document.createTextNode(period(chosen,r)));
  verdict.append(el('strong',pct(r.p)),periodText);desc.append(verdict);
  const a=f.history.filter(v=>v[0]<=r.asof).slice(-36),w=302,h=92;
  const copy=node('button','primary','Copy brief'),linkButton=el('button','Copy link');
  const direct=site+routeTo(chosen,r);
  let change='No earlier issue in the loaded records.';
  if(prior){
   const delta=(r.p-prior.p)*100;
   change=pct(prior.p)+' for '+period(chosen,prior)+' to '+pct(r.p)+' for '+period(chosen,r)+' ('+(delta>0?'+':'')+delta.toFixed(1)+' percentage points). Different target periods.'
  }
  compare.append(node('span','ms-label',prior?'Across issues':'Comparison'),el('span',change));
  const status=r.expired?'Unscored':r.y==null?'Pending result':(r.y?'Threshold met':'Threshold missed')+' · '+amount(chosen,r.actual);
  const txt=['Rehoboam · '+m.short+' · '+period(chosen,r),m.question(r),
   'Experimental estimate: '+pct(r.p)+' · Issued '+stamp(r.issued)+' UTC · '+status,change,
   'Source: '+m.source+' · '+m.url,direct].join('\n');
  copy.onclick=()=>copyText(copy,txt);linkButton.onclick=()=>copyText(linkButton,direct);
  const actions=node('div','brief-actions');actions.append(copy,linkButton);
  if(target){
   const back=el('a','Latest');back.href='#monitor/'+chosen;actions.append(back)
  }
  if(r.expired||r.y!=null)desc.append(node('strong','note',status));
  chartBox.append(actions);
  const share=el('a','Share on X');
  share.href='https://twitter.com/intent/tweet?text='+encodeURIComponent(
   m.question(r)+' '+period(chosen,r)+' · Rehoboam estimated '+pct(r.p)+' on '+stamp(r.issued).slice(0,10)+'. Experimental forecast. '+direct
  );
  share.target='_blank';share.rel='noopener noreferrer';compare.append(share);
  if(index===f.rows.length-1&&a.length>=2){
  const label=node('div','plot-label');label.append(el('span',m.unit),el('b',amount(chosen,a.at(-1)[1])));chartBox.append(label);
  const limits=r.limits.filter(Number.isFinite),{Y,X,d}=paths(a,w,h,limits);
  const graph=el('div','');
  graph.innerHTML='<svg class="ms-trend" viewBox="0 0 302 92" role="img" aria-label="Observed history with dashed forecast thresholds"><defs><linearGradient id="mist" x2="0" y2="1"><stop stop-color="var(--tone)" stop-opacity=".23"/><stop offset="1" stop-color="var(--tone)" stop-opacity="0"/></linearGradient></defs>'+
    [5,32,59,86].map(v=>'<path d="M0 '+v+'H302" stroke="#92744740"/>').join('')+
    limits.map(v=>'<path d="M0 '+Y(v)+'H302" stroke="#705531" stroke-dasharray="3 5"/>').join('')+
    '<path d="'+d+'V92H0Z" fill="url(#mist)"/><path d="'+d+'" stroke="var(--tone)" fill="none" stroke-width="1.8" stroke-linejoin="round"/><circle cx="302" cy="'+Y(a.at(-1)[1])+'" r="3" fill="var(--tone)"/></svg>';
  const dates=node('div','plot-label');dates.append(el('span',dt(a[0][0])),el('span',dt(a.at(-1)[0])));
  chartBox.append(graph,dates,node('span','stamp','Dashed threshold · '+limits.map(v=>amount(chosen,v)).join(' / ')));
  }else chartBox.append(node('p','note','Archived issue · initial reading '+amount(chosen,r.latest)+' on '+dt(r.asof)+'. See the ledger for the original source hash.'));
  if(feed.status!=='ok'||savedOnly||stale)chartBox.append(node('p','alarm note',feed.status!=='ok'?'Latest source status · '+feed.status:'Saved estimate · check the issue date'));
  if(f.drift)chartBox.append(node('p','alarm note','Model review triggered by sustained excess error.'));
  const detail=el('details','');detail.append(el('summary','Model breakdown'));
  detail.append(el('p','Issued '+stamp(r.issued)+' UTC using data through '+dt(r.asof)+'.'));
  ['History','Recent','Similar cases'].forEach((name,i)=>detail.append(node('p','note',name+' · '+pct(r.experts[i])+' estimate · '+pct(r.weights[i])+' weight')));
  detail.style.marginTop='12px';chartBox.append(detail)
 }else{
  desc.append(el('p',target?'This date is unavailable in the loaded records. Check the full public ledger or return to the latest issue.':'Waiting for a complete release. No forecast issued.'));
  const back=el('a','Latest forecast');back.href='#monitor/'+chosen;desc.append(back)
 }
 const link=el('a',m.source);link.href=m.url;link.className='origin';chartBox.append(link);
 if(chosen==='energy'){
  const research=node('a','oil-door','Compare storage and flow models');research.href='#oil';chartBox.append(research)
 }
 const wasOpen=box.querySelector('details')?.open&&box.dataset.key===chosen;
 box.replaceChildren(desc,chartBox);box.dataset.key=chosen;
 if(wasOpen&&box.querySelector('details'))box.querySelector('details').open=true;
 const filter=$('filterDomain').value;
 $('msRows').replaceChildren(...entries.filter(([k])=>!filter||k===filter).sort((a,b)=>b[1].issued-a[1].issued).slice(0,96).map(([k,row])=>{
  const tr=el('tr','');const verdict=row.expired?'Unscored':row.y==null?'Pending':row.surprise?'Divergence':row.y?'Crossed':'Not crossed';
  for(const text of [info[k].title,stamp(row.issued),period(k,row),pct(row.p),row.y==null?'—':amount(k,row.actual),verdict])tr.append(el('td',text));
  const anchor=el('a',info[k].title+'');anchor.href=routeTo(k,row);tr.children[0].replaceChildren(anchor);
  tr.children[3].style.color=info[k].color;if(row.surprise)tr.lastChild.className='alarm';return tr
 }));
 $('msMetrics').innerHTML='<div class="scroll"><table><thead><tr><th>Domain</th><th>Resolved</th><th>Live loss</th><th>Baseline</th><th>Surprises</th><th>Replay cases</th><th>Replay loss</th><th>Replay baseline</th></tr></thead><tbody></tbody></table></div><p>Replay uses today’s revised history. It is shown separately from the live evaluation. Missing outcomes do not count as misses.</p>';
 $('msMetrics').querySelector('tbody').append(...metrics);
 earth()
}
keys.forEach((k,i)=>{
 const m=info[k],b=node('button','indicator');b.id='ch-'+k;
 b.innerHTML='<span class="book-no">'+roman[i]+'</span><span class="ind-top">'+m.title+'<b></b></span><span class="ind-base"><span></span><svg viewBox="0 0 95 26" aria-hidden="true"><path class="spark" stroke="var(--c)" stroke-width="1.8" fill="none"/></svg></span>';
 b.onclick=()=>{
  chosen=k;target='';
  history.replaceState(null,'','#monitor/'+k);render();
  if(innerWidth<760)$('brief').scrollIntoView({block:'start'})
 };
 $('channels').append(b);$('filterDomain').append(new Option(m.title,k))
});
$('filterDomain').onchange=render;
async function fetchStress(){
 if($('resync').disabled)return;
 $('resync').disabled=true;
 try{
  const res=await fetch(url,{credentials:'omit',cache:'no-store',signal:AbortSignal.timeout(14000)});
  if(!res.ok)throw Error('unavailable');
  const next=await res.json();
  if(next.version!==data.version||!Number.isFinite(next.checked)||next.checked<data.checked)throw Error('old snapshot');
  for(const k of keys){
   const f=next.feeds[k];
   if(!Array.isArray(f.rows)||!Array.isArray(f.history??[])||!(f.history??[]).every(([d,v])=>Number.isFinite(v)&&Number.isFinite(Date.parse(d))))throw Error('bad series');
   f.history??=[];
   if(!f.rows.every(r=>[r.issued,r.p,r.latest,...r.experts,...r.weights].every(Number.isFinite)&&[r.start,r.target,r.asof].every(d=>/^\d{4}-\d{2}-\d{2}$/.test(d))&&r.p>=0&&r.p<=1&&r.limits.every(v=>v==null||Number.isFinite(v))))throw Error('bad row')
  }
  data=next;savedOnly=false
 }catch{savedOnly=true}
 finally{$('resync').disabled=false;render()}
}
$('resync').onclick=fetchStress;
if(!location.hash||location.hash.startsWith('#monitor'))readRoute();else render();rotation();
if(location.protocol!=='file:'){
 fetchStress();setInterval(()=>{if(!document.hidden)fetchStress()},300000);
 document.addEventListener('visibilitychange',()=>{if(!document.hidden){animate();fetchStress()}});
}
})();
