'use strict';
const V=Vivarium, $=id=>document.getElementById(id);
const colours={baseline:'#b1c3d5',shock:'#ff795f',response:'#8be9cc'};
const titles={baseline:'Baseline',shock:'Shock',response:'Support'};
const fmt=n=>Math.round(n).toLocaleString('en-US');
const percent=x=>(100*x).toFixed(1)+'%';
const levers=[
  ['cut','BPO jobs suspended','%',5],['duration','Suspension',' days',1],
  ['support','Wage replacement','%',5],['delay','Support delay',' days',1],
  ['feedback','Spending feedback','%',5]
];
let c=V.defaults, r, people, arm='shock', day=45, timer, revision=0;
for(const [key,label,unit,step] of levers){
  const [min,max]=V.bounds[key];
  $('levers').insertAdjacentHTML('beforeend',`<div class="lever"><div class="row"><label for="${key}">${label}</label><output id="o${key}" for="${key}"></output></div>
    <input id="${key}" type="range" min="${min}" max="${max}" step="${step}" style="--fill:${key==='cut'||key==='duration'?colours.shock:colours.response}"></div>`);
  $(key).oninput=dirty;
}
$('seed').oninput=dirty;
function dirty(){
  let changed=+$('seed').value!==c.seed;
  for(const [key,label,unit] of levers){
    const el=$(key);
    $('o'+key).textContent=el.value+unit;
    el.style.setProperty('--pos',100*(+el.value-el.min)/(el.max-el.min)+'%');
    if(+el.value!==c[key])changed=true;
  }
  $('changed').textContent=changed?'Pending edits. Run to update all charts.':'';
}
function setScenario(input){
  pause();
  c=V.config(input);
  for(const k in c) $(k).value=c[k];
  dirty();
  revision++;
  r=V.run(c,{frames:true});
  people=V.city(c).agents;
  $('trials').innerHTML='';
  $('repeat').disabled=false;
  $('repeat').innerHTML='Run 20 seeds <span>↗</span>';
  repaint();
}
$('reset').onclick=()=>{day=45;arm='shock';setScenario(V.defaults)};
$('run').onclick=()=>{
  const data=Object.fromEntries(Object.keys(c).map(k=>[k,+$(k).value]));
  if(!$('seed').checkValidity() || !data.seed){
    $('changed').textContent='Use a whole seed between 1 and 1,000,000,000.';return;
  }
  setScenario(data);
};
document.querySelectorAll('[data-arm]').forEach(b=>b.onclick=()=>{arm=b.dataset.arm;repaint()});
function canvas(id){
  const el=$(id),w=el.clientWidth,h=el.clientHeight;
  const pixel=Math.max(1,Math.min(3,window.devicePixelRatio||1));
  if(el.width!==Math.round(w*pixel)||el.height!==Math.round(h*pixel)){
    el.width=Math.round(w*pixel);el.height=Math.round(h*pixel);
  }
  const ctx=el.getContext('2d');
  ctx.setTransform(pixel,0,0,pixel,0,0);ctx.clearRect(0,0,w,h);
  return [ctx,w,h];
}
function drawRing(){
  const [g,w,h]=canvas('ring');
  if(!w||!h)return;
  const s=Math.min(w,h)/2,tau=2*Math.PI;
  g.translate(w/2,h/2);
  const arc=(rad,a,b,stroke,l=1)=>{
    g.beginPath();g.arc(0,0,rad,a,b);g.strokeStyle=stroke;g.lineWidth=l;g.stroke();
  };
  const ray=(a,u,v,stroke,l=.65)=>{
    g.beginPath();g.moveTo(u*Math.cos(a),u*Math.sin(a));g.lineTo(v*Math.cos(a),v*Math.sin(a));
    g.strokeStyle=stroke;g.lineWidth=l;g.stroke();
  };
  const start=-Math.PI/2;
  const frame=r[arm].frames[day-1];
  const palette=['#b4c8d18c','#edba76c9','#f0bc74','#ff785f'];
  for (const rad of [.495,.55,.62,.76,.9]) arc(s*rad,0,tau,'#273138',.7);
  for(let j=0;j<180;j++){
    const a=tau*j/180;ray(a,s*.51,s*(j%5===0?.54:.521),'#69808c',j%5===0?1:.55);
  }
  for(let d=0;d<6;d++){
    const a0=start+d*tau/6;
    const phi=a0+tau/12;
    arc(.59*s,a0+.024,a0+tau/6-.024,'#8a9ca5',1.2);
    ray(a0,s*.54,s*.94,'#4a565e',.9);
    const base=.635*s;
    for(let j=0;j<400;j++){
      const i=d*400+j, a=a0+.018+(j+.5)/400*(tau/6-.036);
      const z=frame[i],extra=[.035,.09,.145,.26][z];
      const rad=base+s*extra*(.42+.58*V.draw(6,i,1,2));
      ray(a,base,rad,palette[z],z===3?1:.55);
    }
    g.beginPath();
    for(let j=0;j<40;j++){
      let short=0;
      for(let k=0;k<10;k++) short+=+(frame[d*400+j*10+k]===3);
      const a=a0+.018+(j+.5)/40*(tau/6-.036),rad=s*(.70+.26*short/10);
      if(!j)g.moveTo(rad*Math.cos(a),rad*Math.sin(a));else g.lineTo(rad*Math.cos(a),rad*Math.sin(a));
    }
    g.strokeStyle=r[arm].series[day-1].district[d]?'#ff977fb3':'#8fabb575';g.lineWidth=1.15;g.stroke();
    const x=.957*s*Math.cos(phi),y=.957*s*Math.sin(phi);
    g.font='11px monospace';g.textAlign='center';g.textBaseline='middle';g.fillStyle='#b7c2c7';g.fillText('0'+(d+1),x,y);
  }
}
function drawChart(){
  const [g,w,h]=canvas('chart');
  if(!w||!h)return;
  const max=Math.ceil(Math.max(1,...V.arms.flatMap(k=>r[k].series.map(o=>o.short)))/100)*100;
  const X=d=>40+(w-50)*(d-1)/89,Y=z=>h-23-(h-34)*z/max;
  const line=(x,y,x1,y1,stroke)=>{
    g.beginPath();g.moveTo(x,y);g.lineTo(x1,y1);g.strokeStyle=stroke;g.lineWidth=1;g.stroke();
  };
  g.fillStyle='#ff795f0b';g.fillRect(X(15),9,X(15+c.duration)-X(15),h-32);
  g.font='11px monospace';g.textAlign='right';g.fillStyle='#91a2aa';
  for(let i=0;i<=2;i++){
    const n=max*i/2;g.fillText(n,31,Y(n)+3);line(40,Y(n),w-10,Y(n),'#283137');
  }
  g.textAlign='center';
  for(const d of (w<440?[1,15,45,75,90]:[1,15,30,45,60,75,90]))g.fillText(d,X(d),h-4);
  for(const k of ['shock','response','baseline']){
    const series=r[k].series;
    g.beginPath();
    series.forEach((row,i)=>i?g.lineTo(X(row.day),Y(row.short)):g.moveTo(X(row.day),Y(row.short)));
    g.strokeStyle=colours[k];g.lineWidth=k==='baseline'?1.2:2;g.stroke();
    if(k==='shock'){
      g.lineTo(X(90),Y(0));g.lineTo(X(1),Y(0));g.closePath();
      const fill=g.createLinearGradient(0,5,0,h-22);fill.addColorStop(0,'#ff795f40');fill.addColorStop(1,'#ff795f05');
      g.fillStyle=fill;g.fill();
    }
  }
  line(X(day),4,X(day),h-20,'#c1cdd5');
  for(const k of V.arms){
    g.beginPath();g.arc(X(day),Y(r[k].series[day-1].short),4,0,2*Math.PI);
    g.fillStyle=colours[k];g.fill();g.strokeStyle='#12171a';g.lineWidth=1.5;g.stroke();
  }
}
function inspectDistrict(d){
  pause();
  const inDistrict=a=>d==null||a.d===d;
  const short=a=>r[arm].frames[day-1][a.i]===3;
  const agent=people.find(a=>inDistrict(a)&&short(a)&&a.job==='Services')||
    people.find(a=>inDistrict(a)&&short(a))||people.find(inDistrict);
  $('hid').value=agent.i+1;
  ledger();
  $('detail').showModal();
}
function ledger(){
  const id=+$('hid').value-1;
  if(!Number.isInteger(id)||!people[id]){
    $('who').textContent='Choose an ID from 1 to 2400';$('facts').textContent='';$('trace').innerHTML='';return;
  }
  const a=people[id];
  $('who').textContent=V.DISTRICTS[a.d]+'  /  Day '+day;
  $('facts').textContent=`${a.job} · Normal wage ${a.wage} credits · ${a.selected?'Selected for suspension':'Outside the direct suspension'}`;
  const detail=V.run(c,{trace:id});
  const metrics={previous:'Opening cash',income:'Pay',relief:'Transfer',expense:'Bill due',essential:'Bill paid',purchase:'Other spending',cash:'Closing cash',missing:'Shortfall'};
  $('trace').innerHTML=table(['Credits','Baseline','Shock','Support'],Object.entries(metrics).map(([k,label])=>[label,...V.arms.map(b=>detail[b].trace[day-1][k])]));
}
$('hid').onchange=ledger;$('inspect').onclick=()=>inspectDistrict(null);
$('close').onclick=()=>$('detail').close();
for(const [i,d] of V.DISTRICTS.entries()){
  const button=document.createElement('button');
  button.className='district';button.onclick=()=>inspectDistrict(i);
  button.title='Inspect a synthetic household in '+d;
  button.innerHTML=`<div class="row"><span><span class="code">0${i+1}</span>${d}</span><span id="n${i}"></span></div><div class="track"><div id="b${i}"></div></div>`;
  $('districts').append(button);
}
function repaint(){
  const now=r[arm].series[day-1];
  $('coreday').textContent='DAY '+String(day).padStart(2,'0');
  $('date').textContent=`Day ${String(day).padStart(2,'0')} / 90`;
  $('time').value=day;
  $('rate').innerHTML=(100*now.short/V.N).toFixed(1)+'<small>%</small>';
  $('count').textContent=fmt(now.short)+' of 2,400';
  $('count').style.color=colours[arm];
  document.querySelectorAll('[data-arm]').forEach(b=>{
    const chosen=b.dataset.arm===arm;
    b.classList.toggle('chosen',chosen);b.setAttribute('aria-pressed',chosen);
  });
  now.district.forEach((n,i)=>{$('n'+i).textContent=n;$('b'+i).style.width=(100*n/400)+'%'});
  const s=r.shock.series[day-1],p=r.response.series[day-1];
  let note;
  if(arm==='baseline'||day<15) note=`No wages are suspended here. <strong>${fmt(now.short)} households</strong> cannot cover today’s bills with their pay and savings.`;
  else if(arm==='response')note=`Support has paid <strong>${fmt(p.budget)} credits</strong> so far. The difference from the shock alone is <strong>${fmt(s.cumulative-p.cumulative)} household-days</strong> of shortfall avoided.`;
  else note=`<strong>${fmt(s.spill)} of ${fmt(s.short)}</strong> shortfalls today are in service households. ${day<15+c.duration?fmt(r.shock.selected)+' call-centre wages are suspended.':'Call-centre pay has resumed.'} Local spending is <strong>${percent(now.volume/r.baseline.series[day-1].volume)}</strong> of baseline.`;
  $('explain').innerHTML=`<h2>${arm==='response'?'Support to date':arm==='baseline'||day<15?'Normal activity':'Ripple effects'}</h2><p>${note}</p>`;
  $('keys').innerHTML=V.arms.map(k=>`<span><i style="background:${colours[k]}"></i>${titles[k]}<b>${fmt(r[k].series[day-1].short)}</b></span>`).join('');
  drawRing();drawChart();
}
function pause(){
  clearInterval(timer);timer=null;$('play').textContent='▶';$('play').setAttribute('aria-label','Play timeline');
}
$('play').onclick=()=>{
  if(timer){pause();return}
  if(day===90)day=1;repaint();
  $('play').textContent='Ⅱ';$('play').setAttribute('aria-label','Pause timeline');
  timer=setInterval(()=>{day++;repaint();if(day===90)pause()},200);
};
$('time').oninput=()=>{pause();day=+$('time').value;repaint()};
function table(head,rows){
  return '<table><thead><tr>'+head.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
}
function experiments(){
  $('settings').textContent=`Last run · Seed ${c.seed} · ${c.cut}% suspended for ${c.duration} days · ${c.support}% replacement after ${c.delay} days · ${c.feedback}% feedback`;
  const s=V.summary(r);
  $('snap').innerHTML=[['Shock alone',s.shock,'household-days short'],['With support',s.response,'household-days short'],['Avoided',s.avoided,'household-days vs. shock'],['Support cost',s.cost,'fictional credits']].map(([a,n,u])=>`<div><div class="eyebrow">${a.toUpperCase()}</div><div class="big">${fmt(n)}</div><p>${u}</p></div>`).join('');
  const off=V.summary(V.run({...c,feedback:0}));
  $('ablation').innerHTML=table(['Household-days','Current','Off'],[['Shock − baseline',fmt(s.excess),fmt(off.excess)],['Services only, excess',fmt(s.serviceExcess),fmt(off.serviceExcess)]])+`<p>The difference is <strong>${fmt(s.excess-off.excess)}</strong> household-days in this world. It depends on the wage rule.</p>`;
  const ok=c.cut>=15&&c.cut<=95&&c.duration>=14&&c.duration<=56&&c.feedback>=50&&c.feedback<=115;
  const score=Forecast.predict(learned.model,r.shock.series.slice(0,21));
  $('forecast').innerHTML=`<p>In the shock branch, will at least 480 households be short on day 35? The classifier sees only city totals through day 21. It never sees the planned duration.</p>
  <div class="big">${ok?percent(score):'Outside training range'}</div>
  <p>${ok?'Estimated probability in the synthetic training setting.':'Score withheld. Train with a wider scenario range to use these settings.'} On day 35 this simulation recorded <strong>${fmt(r.shock.series[34].short)} shortfalls</strong>.</p>`+
  table(['Brier loss ↓','Model','Base rate','Persistence'],[['300 test cities',...['model','constant','persistence'].map(k=>learned.test[k].toFixed(3))],['300 harder cities',...['model','constant','persistence'].map(k=>learned.shifted[k].toFixed(3))]])+
  '<p class="note">Lower loss is better. The model learned from 800 synthetic cities. The harder set uses stronger spending feedback. Scores describe this simulator only. Estimates are imperfectly calibrated.</p>';
}
$('repeat').onclick=async()=>{
  const tag=revision, first=Math.min(c.seed,999999981), data=[];
  $('repeat').disabled=true;$('trials').innerHTML='';
  for(let i=0;i<20;i++){
    $('repeat').textContent='Running city '+(i+1)+' of 20';
    await new Promise(resolve=>setTimeout(resolve,15));
    if(tag!==revision)return;
    data.push(V.summary(V.run({...c,seed:first+i})));
  }
  $('repeat').disabled=false;$('repeat').textContent='Repeat same seeds ↗';
  $('trials').innerHTML=table(['Metric','P10','Median','P90'],[['Avoided days','avoided'],['Peak short','peak'],['Cost','cost']].map(([title,key])=>{
    const d=V.distribution(data.map(row=>row[key]));return [title,fmt(d.p10),fmt(d.median),fmt(d.p90)];
  }))+`<p class="note">Seeds ${first}–${first+19}. Avoided days are paired differences in household-days. Peak counts households in the shock branch. Cost is in credits.</p>`;
};
function page(id){
  pause();
  for(const k of ['lab','test','model'])$(k).hidden=k!==id;
  document.querySelectorAll('[data-page]').forEach(b=>b.classList.toggle('active',b.dataset.page===id));
  if(id==='test')experiments();else if(id==='lab')repaint();
  window.scrollTo(0,0);
}
document.querySelectorAll('[data-page]').forEach(b=>b.onclick=()=>page(b.dataset.page));
document.querySelectorAll('.back').forEach(b=>b.onclick=()=>page('lab'));
$('download').onclick=()=>{
  const json=JSON.stringify(r,(k,v)=>k==='frames'?undefined:v);
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([json],{type:'application/json'}));
  a.download='vivarium-'+c.seed+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
window.addEventListener('resize',()=>{if(!$('lab').hidden)repaint()});
new ResizeObserver(()=>{if(r&&!$('lab').hidden){drawRing();drawChart()}}).observe($('radial'));
setScenario(V.defaults);
