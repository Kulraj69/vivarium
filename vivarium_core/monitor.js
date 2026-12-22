(()=>{
'use strict';
const info={
 economy:{title:'Economy',short:'US initial claims',event:'Labor market shock',unit:'Initial claims',source:'US Department of Labor · FRED',url:'https://fred.stlouisfed.org/series/ICSA',color:'#89ceff',icon:'M3 20h18M5 16v-4m5 4V8m5 8v-6m5 6V4',question:r=>'Will weekly US jobless claims reach '+Math.ceil(r.limits[1]).toLocaleString('en-US')+'? That’s 15% above the four-week average at issue.'},
 geopolitics:{title:'Geopolitics',short:'Geopolitical risk',event:'Tension in the press',unit:'Weekly GPR index',source:'Caldara & Iacoviello · GPR',url:'https://www.matteoiacoviello.com/gpr.htm',color:'#d2a7ff',icon:'M12 2a10 10 0 1 1 0 20 10 10 0 0 1 0-20M2 12h20M12 2c-6 5-6 15 0 20 6-5 6-15 0-20',question:r=>'Will the weekly news-based risk index reach '+r.limits[1].toFixed(2)+'? That’s the 90th percentile of the prior 104 weeks.'},
 energy:{title:'Energy',short:'Brent crude oil',event:'Oil price shock',unit:'Brent · USD/bbl',source:'US EIA · Europe Brent FOB',url:'https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s=RBRTE&f=W',color:'#ffb46e',icon:'M14 2 4 14h7l-1 8 10-13h-7z',question:r=>'Will the weekly average Brent price move at least 10% either way from $'+r.latest.toFixed(2)+' per barrel?'},
 supply:{title:'Supply chains',short:'Global logistics',event:'Supply chain pressure',unit:'Global pressure · σ',source:'New York Fed · GSCPI',url:'https://www.newyorkfed.org/research/policy/gscpi',color:'#8affe1',icon:'M12 2 3 7v10l9 5 9-5V7zM3 7l9 5 9-5m-9 5v10M7.5 4.5l9 5',question:()=> 'Will global supply chain pressure be at least one standard deviation above its historical average?'}
};
const keys=Object.keys(info),url='https://raw.githubusercontent.com/Kulraj69/vivarium/forecast-data/stress.json';
const dt=d=>new Date(d+'T00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'});
const period=(key,r)=>key==='supply'?dt(r.target).split(' ').slice(1).join(' '):dt(r.start).split(' ').slice(0,2).join(' ')+' – '+dt(r.target);
const amount=(k,v)=>k==='economy'?v.toLocaleString('en-US'):k==='energy'?'$'+v.toFixed(2):v.toFixed(2);
const paths=(a,w,h,limits=[])=>{
 const values=a.map(t=>t[1]),nums=values.concat(limits.filter(Number.isFinite)),lo=Math.min(...nums),hi=Math.max(...nums);
 const Y=v=>4+(hi-v)*(h-8)/(hi-lo||1),X=i=>w*i/(a.length-1);
 return {Y,X,d:values.map((v,i)=>(i?'L':'M')+X(i).toFixed(2)+' '+Y(v).toFixed(2)).join('')};
};
let data=payload.stress,chosen='supply',savedOnly=true;
const anim=$('planet'),ctx=anim.getContext('2d'),PI=Math.PI,T=2*PI;
const motion=matchMedia('(prefers-reduced-motion: reduce)');
let angle=-.85,paused=motion.matches,pressed=null,prev=0;
const mask=atob(payload.land),dots=[];
for(let lat=-86;lat<=86;lat+=1.22){
 const phi=lat*PI/180,c=Math.cos(phi);
 for(let lon=-180;lon<180;lon+=1.22/c){
  const i=Math.floor(lat+90)*360+Math.floor(lon+180);
  if(mask.charCodeAt(i>>3)&(1<<(i%8))){
   const theta=lon*PI/180;dots.push([c*Math.sin(theta),Math.sin(phi),c*Math.cos(theta)])
  }
 }
}
const arc=(r,a,b,col,width)=>{ctx.beginPath();ctx.arc(0,0,r,a,b);ctx.strokeStyle=col;ctx.lineWidth=width;ctx.stroke()};
const dot=(x,y,r,col)=>{ctx.beginPath();ctx.arc(x,y,r,0,T);ctx.fillStyle=col;ctx.fill()};
const line=(r1,r2,t,col,width=1)=>{const x=Math.cos(t),y=Math.sin(t);ctx.beginPath();ctx.moveTo(r1*x,r1*y);ctx.lineTo(r2*x,r2*y);ctx.strokeStyle=col;ctx.lineWidth=width;ctx.stroke()};
function earth(){
 ctx.setTransform(1,0,0,1,500,500);ctx.clearRect(-500,-500,1000,1000);
 const R=343,cos=Math.cos(angle),sin=Math.sin(angle),tilt=.31,st=Math.sin(tilt),ct=Math.cos(tilt);
 const glow=ctx.createRadialGradient(0,0,300,0,0,489);
 glow.addColorStop(0,'#28637a60');glow.addColorStop(.28,'#17435268');glow.addColorStop(1,'#04131c00');
 ctx.fillStyle=glow;ctx.fillRect(-495,-495,990,990);
 for(let j=0;j<400;j++){let b=Math.sin(71*j)*475,a=Math.cos(191*j)*475;ctx.fillStyle=j%8?'#aacbd737':'#d9eeff77';ctx.fillRect(a,b,1+j%2,1+j%2)}
 const sea=ctx.createRadialGradient(-100,-125,10,0,0,R);
 sea.addColorStop(0,'#173443');sea.addColorStop(.58,'#0a1a27');sea.addColorStop(.96,'#07121c');sea.addColorStop(1,'#224451');
 ctx.fillStyle=sea;ctx.beginPath();ctx.arc(0,0,R,0,T);ctx.fill();
 const project=(x,y,z)=>[R*x,R*(st*z-ct*y),ct*z+st*y];
 ctx.beginPath();
 for(let k=0;k<35;k++){
  let pen=false;
  for(let j=0;j<=150;j++){
   const a=k<24?angle+T*k/24:T*j/150,b=k<24?PI*(j/150-.5):(k-29)*PI/12;
   const [x,y,z]=project(Math.cos(b)*Math.sin(a),Math.sin(b),Math.cos(b)*Math.cos(a));
   if(z<0){pen=false;continue} if(pen)ctx.lineTo(x,y);else ctx.moveTo(x,y);pen=true
  }
 }
 ctx.lineWidth=1;ctx.strokeStyle='#72b6cd3b';ctx.stroke();
 ctx.fillStyle='#c0eef5';
 for(const [a,b,c] of dots){
  const x=cos*a+sin*c,z=cos*c-sin*a,D=ct*z+st*b;
  if(D<0)continue;
  const size=1+2.9*Math.sqrt(D);
  ctx.globalAlpha=Math.min(1,Math.max(.21,.45+.4*D+.24*b-.18*x));
  ctx.fillRect(x*R-size/2,(st*z-ct*b)*R-size/2,size,size)
 }
 ctx.globalAlpha=1;
 arc(R,0,T,'#6ebbd79e',1.5);arc(355,0,T,'#95e6fa45',1);arc(396,0,T,'#9ac3ce42',1);
 for(let i=0;i<240;i++)line(365,i%10?369:378,i*T/240,'#9dd3e166',i%10?1:2);
 keys.forEach((k,i)=>{
  const start=-PI/2+i*PI/2+.038,end=start+PI/2-.076,f=data.feeds[k],r=f.rows.at(-1);
  if(!r)return;
  const col=info[k].color,sel=k===chosen;
  const current=start+(end-start)*r.p;
  ctx.globalAlpha=sel?1:.68;
  arc(413,start,end,col+'36',4);
  ctx.shadowBlur=sel?17:0;ctx.shadowColor=col;arc(413,start,current,col,sel?8:5);
  dot(Math.cos(current)*413,Math.sin(current)*413,sel?8:5,col);ctx.shadowBlur=0;
  const vals=f.history.slice(-40).map(a=>a[1]),min=Math.min(...vals),max=Math.max(...vals);
  vals.forEach((v,j)=>line(424,427+((v-min)/(max-min||1))*31,start+j*(end-start)/39,col+(sel?'c0':'74'),2));
  const center=start+(end-start)/2;
  ctx.font='21px monospace';ctx.fillStyle=col;ctx.textAlign='center';ctx.fillText('0'+(i+1),Math.cos(center)*477,Math.sin(center)*477+7);
  ctx.globalAlpha=1
 });
}
let running=false;
function animate(){
 if(running)return;running=true;
 const step=t=>{if(paused||document.hidden||$('monitor').hidden){running=false;return}
  if(!pressed&&t-prev>=50){angle+=Math.min(100,t-prev)*.000042;prev=t;earth()}
  requestAnimationFrame(step)};
 requestAnimationFrame(step)
}
function rotation(){
 const b=$('pauseOrbit');b.textContent=paused?'▶':'Ⅱ';b.setAttribute('aria-label',paused?'Resume rotation':'Pause rotation');earth();animate()
}
$('pauseOrbit').onclick=()=>{paused=!paused;rotation()};
anim.onpointerdown=e=>{pressed=[e.clientX,angle];anim.setPointerCapture(e.pointerId)};
anim.onpointermove=e=>{if(pressed){angle=pressed[1]+(e.clientX-pressed[0])*.009;earth()}};
anim.onlostpointercapture=()=>{pressed=null};
window.addEventListener('hashchange',()=>requestAnimationFrame(animate));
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
 $('net').parentNode.style.color=savedOnly||stale||healthy<4?'#ffb46e':'var(--lime)';
 put('polled','Last check '+stamp(data.checked)+' UTC');
 const f=data.feeds[chosen],r=f.rows.at(-1),m=info[chosen],box=$('brief');
 box.style.setProperty('--tone',m.color);
 const desc=el('div',''),chartBox=el('div','');
 desc.append(node('div','ms-label','0'+(1+keys.indexOf(chosen))+' / '+m.title),el('h2',m.event));
 if(r){
  desc.append(el('p',m.question(r)));
  const verdict=node('div','verdict'),periodText=el('span','Target period');periodText.append(el('br',''),document.createTextNode(period(chosen,r)));
  verdict.append(el('strong',pct(r.p)),periodText);desc.append(verdict);
  const a=f.history.slice(-36),w=302,h=92;
  const label=node('div','plot-label');label.append(el('span',m.unit),el('b',amount(chosen,a.at(-1)[1])));chartBox.append(label);
  const limits=r.limits.filter(Number.isFinite),{Y,X,d}=paths(a,w,h,limits);
  const graph=el('div','');
  graph.innerHTML='<svg class="ms-trend" viewBox="0 0 302 92" role="img" aria-label="Observed history with dashed forecast thresholds"><defs><linearGradient id="mist" x2="0" y2="1"><stop stop-color="var(--tone)" stop-opacity=".23"/><stop offset="1" stop-color="var(--tone)" stop-opacity="0"/></linearGradient></defs>'+
    [5,32,59,86].map(v=>'<path d="M0 '+v+'H302" stroke="#96bbd522"/>').join('')+
    limits.map(v=>'<path d="M0 '+Y(v)+'H302" stroke="#abb9c3" stroke-dasharray="3 5"/>').join('')+
    '<path d="'+d+'V92H0Z" fill="url(#mist)"/><path d="'+d+'" stroke="var(--tone)" fill="none" stroke-width="1.8" stroke-linejoin="round"/><circle cx="302" cy="'+Y(a.at(-1)[1])+'" r="3" fill="var(--tone)"/></svg>';
  const dates=node('div','plot-label');dates.append(el('span',dt(a[0][0])),el('span',dt(a.at(-1)[0])));
  chartBox.append(graph,dates,node('span','stamp','Dashed threshold · '+limits.map(v=>amount(chosen,v)).join(' / ')));
  if(f.status!=='ok'||savedOnly||stale||r.y!=null)chartBox.append(node('p','alarm note',f.status!=='ok'?'Last available forecast · '+f.status:r.y!=null?'Resolved · awaiting the next forecast':'Saved estimate · check the issue date'));
  if(f.drift)chartBox.append(node('p','alarm note','Model review triggered by sustained excess error.'));
  const detail=el('details','');detail.append(el('summary','Model breakdown'));
  detail.append(el('p','Issued '+stamp(r.issued)+' UTC using data through '+dt(r.asof)+'.'));
  ['History','Recent','Similar cases'].forEach((name,i)=>detail.append(node('p','note',name+' · '+pct(r.experts[i])+' estimate · '+pct(r.weights[i])+' weight')));
  detail.style.marginTop='12px';chartBox.append(detail)
 }else desc.append(el('p','Waiting for a complete release. No forecast issued.'));
 const link=el('a',m.source+' ↗');link.href=m.url;chartBox.append(link);
 const wasOpen=box.querySelector('details')?.open&&box.dataset.key===chosen;
 box.replaceChildren(desc,chartBox);box.dataset.key=chosen;
 if(wasOpen&&box.querySelector('details'))box.querySelector('details').open=true;
 const filter=$('filterDomain').value;
 $('msRows').replaceChildren(...entries.filter(([k])=>!filter||k===filter).sort((a,b)=>b[1].issued-a[1].issued).slice(0,24).map(([k,row])=>{
  const tr=el('tr','');const verdict=row.expired?'Unscored':row.y==null?'Pending':row.surprise?'Divergence':row.y?'Crossed':'Below trigger';
  for(const text of [info[k].title,stamp(row.issued),period(k,row),pct(row.p),row.y==null?'—':amount(k,row.actual),verdict])tr.append(el('td',text));
  tr.children[3].style.color=info[k].color;if(row.surprise)tr.lastChild.className='alarm';return tr
 }));
 $('msMetrics').innerHTML='<div class="scroll"><table><thead><tr><th>Domain</th><th>Resolved</th><th>Live loss</th><th>Baseline</th><th>Surprises</th><th>Replay cases</th><th>Replay loss</th><th>Replay baseline</th></tr></thead><tbody></tbody></table></div><p>Replay uses today’s revised history. It is shown separately from the live evaluation. Missing outcomes do not count as misses.</p>';
 $('msMetrics').querySelector('tbody').append(...metrics);
 earth()
}
keys.forEach((k,i)=>{
 const m=info[k],b=node('button','indicator');b.id='ch-'+k;
 b.innerHTML='<span class="ind-top"><svg viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.6" fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="'+m.icon+'"/></svg>'+m.title+'<b></b></span><span class="ind-base"><span></span><svg viewBox="0 0 95 26" aria-hidden="true"><path class="spark" stroke="var(--c)" stroke-width="1.6" fill="none"/></svg></span>';
 b.onclick=()=>{chosen=k;render()};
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
   if(!Array.isArray(f.rows)||!f.history.every(([d,v])=>Number.isFinite(v)&&Number.isFinite(Date.parse(d))))throw Error('bad series');
   if(!f.rows.every(r=>Number.isFinite(r.p)&&r.p>=0&&r.p<=1&&r.limits.every(v=>v==null||Number.isFinite(v))))throw Error('bad row')
  }
  data=next;savedOnly=false
 }catch{savedOnly=true}
 finally{$('resync').disabled=false;render()}
}
function clock(){put('utc',new Date().toISOString().slice(11,19)+' UTC')}
clock();setInterval(clock,1000);
$('resync').onclick=fetchStress;
render();rotation();
if(location.protocol!=='file:'){
 fetchStress();setInterval(()=>{if(!document.hidden)fetchStress()},300000);
 document.addEventListener('visibilitychange',()=>{if(!document.hidden){animate();fetchStress()}});
}
})();
