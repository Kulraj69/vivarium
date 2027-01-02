;(()=>{
 const endpoint='https://raw.githubusercontent.com/Kulraj69/vivarium/forecast-data/freight.json';
 const sub=id=>$('ft'+id), out=(id,value)=>put('ft'+id,value);
 const price=n=>'$'+n.toFixed(4).replace(/0$/,''), cash=n=>n.toLocaleString('en-US',{style:'currency',currency:'USD',maximumFractionDigits:2,minimumFractionDigits:0});
 const cents=n=>(100*n).toFixed(2)+'¢';
 const region=sub('Region'),qty=sub('Qty'),limit=sub('Limit');
 const areas=['NUS','R10','R20','R30','R40','R50'];
 let reports=null,requesting=false,plan=null;
 sub('Json').href=endpoint;
 function draw(rows){
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
  function add(tag,attrs){const n=document.createElementNS(svg.namespaceURI,tag);for(const k in attrs)n.setAttribute(k,attrs[k]);svg.append(n);return n}
  svg.setAttribute('viewBox','0 0 620 196');svg.setAttribute('role','img');
  const values=rows.flatMap(r=>[r.price,r.actual]);
  const lo=Math.floor(Math.min(...values)*10)/10,hi=Math.max(lo+.1,Math.ceil(Math.max(...values)*10)/10);
  svg.setAttribute('aria-label','Last 26 weeks of reported diesel prices and historical estimates between '+price(lo)+' and '+price(hi)+' per gallon');
  const y=n=>180-164*(n-lo)/(hi-lo);
  for(let i=0;i<=4;i++){
   const n=lo+(hi-lo)*i/4;
   add('line',{x1:65,x2:616,y1:y(n),y2:y(n),stroke:'#d9e3e0'});
   add('text',{x:0,y:y(n)+6,fill:'#526867','font-size':18}).textContent='$'+n.toFixed(2);
  }
  for(const field of ['price','actual']){
   const actual=field==='actual',color=actual?'#046952':'#ae7024';
   const coords=rows.map((r,i)=>[66+i*546/(rows.length-1),y(r[field])]);
   add('polyline',{points:coords.join(' '),fill:'none',stroke:color,'stroke-width':3,'stroke-dasharray':actual?'none':'7 4'});
   coords.forEach(([cx,cy],i)=>{
    const c=add('circle',{cx,cy,r:3,fill:color}),t=document.createElementNS(svg.namespaceURI,'title');
    t.textContent=rows[i].target+' · '+field+' '+price(rows[i][field]);c.append(t)
   });
  }
  sub('Plot').replaceChildren(svg);
  sub('Dates').replaceChildren(el('span',rows[0].target),el('span',rows.at(-1).target));
 }
 function budget(){
  const r=reports?.regions[region.value],f=r?.issued.at(-1);
  const n=qty.valueAsNumber,cap=limit.valueAsNumber,now=Date.now();
  const fresh=r&&r.status==='ok'&&f&&!('actual' in f)&&f.target>new Date(now).toISOString().slice(0,10)
   &&Date.parse(f.issued)<=now+300000&&now-Date.parse(r.observed)<36*3600e3&&Date.parse(r.observed)<=now+300000;
  const valid=qty.checkValidity()&&limit.checkValidity()&&Number.isFinite(n)&&Number.isFinite(cap);
  plan=null;sub('Export').disabled=true;
  out('Base',r?price(r.observations.at(-1)[1]):'—');
  out('For',(r?.area||'Region')+(fresh?' · Week of '+f.target:' · No active estimate'));
  sub('Action').dataset.review='true';
  if(!fresh||!valid){
   for(const k of ['Total','Price','Range'])out(k,'—');
   out('Change','');out('Note','');
   out('Action',!fresh?'Waiting for a fresh EIA release or an eligible forecast. Check the latest publication below.':'Enter whole gallons from 1 to 100 million and a non-negative budget up to $10 billion.');
   return;
  }
  const total=n*f.price,delta=total-n*f.base,low=n*Math.max(0,f.price-f.radius),high=n*(f.price+f.radius);
  out('Total',cash(total));
  out('Change',delta===0?'Unchanged from the prior price':cash(Math.abs(delta))+(delta>0?' more':' less')+' than using the '+f.origin+' price');
  out('Price',price(f.price));out('Range',cash(low)+' – '+cash(high));
  const action=total>cap?'Review the budget. The estimate exceeds it by '+cash(total-cap)+'.':
     high>cap?'Check the fuel quote. The estimate fits, but the upper range exceeds budget by '+cash(high-cap)+'.':
     'Within budget across this range, with '+cash(cap-high)+' left at the upper end.';
  sub('Action').dataset.review=String(high>cap);
  out('Action',action);
  out('Note','This range covered '+(r.historical.coverage*100).toFixed(1)+'% of the last 104 historical observations. Actual costs can fall outside it.');
  plan={area:region.value,issued_utc:f.issued,price_date:f.origin,target_monday:f.target,us_gallons:n,budget_usd:cap,latest_usd_gal:f.base,estimate_usd_gal:f.price,cost_usd:total.toFixed(2),low_usd:low.toFixed(2),high_usd:high.toFixed(2),margin_usd:(cap-total).toFixed(2),historical_coverage:r.historical.coverage,live_scored:r.forward.n,source:r.source,source_sha256:f.source_hash};
  sub('Export').disabled=false;
 }
 function render(){
  const r=reports.regions[region.value];
  sub('Data').hidden=!r;sub('Unavailable').hidden=!!r;
  if(!r)return;
  out('Stamp','Observed '+r.origin+' · Checked '+window.rehoboamUTC(r.observed));
  sub('Source').href=r.source;
  const score=r.historical,values=r.observations.map(x=>x[1]);
  const simple=r.replay.reduce((s,row,j)=>{
    const i=values.length-r.replay.length+j;
    return s+Math.abs(row.actual-(values[i-1]+(values[i-1]-values[i-2])/2));
  },0)/r.replay.length;
  const models=[['Rehoboam',score.mae],['Repeat last price',score.flat_mae],['Always add half the last move',simple]];
  const worst=Math.max(.00001,...models.map(x=>x[1]));
  sub('Scores').replaceChildren(...models.map(([name,v])=>{
    const line=el('div',''),title=el('div',''),bar=el('i','');
    title.className='ft-between';title.append(el('span',name),el('b',cents(v)));
    bar.style.width=(100*v/worst)+'%';line.append(title,bar);return line
  }));
  const best=Math.min(...models.map(x=>x[1]));
  out('Compare','Lowest mean absolute error per gallon: '+models.filter(x=>Math.abs(x[1]-best)<1e-8).map(x=>x[0]).join(' and ')+'. Results use revised history.');
  const f=r.issued.at(-1);
  out('Rule',f?'For '+f.target+', the previous 52 weeks selected '+(f.rule==='unchanged'?'the last reported price.':'the last price plus half its latest weekly change.'):'No forecast issued yet.');
  draw(r.replay.slice(-26));
  const live=r.forward;
  out('Live',live.n?live.n+' settled · Mean absolute error '+cents(live.mae)+' vs '+cents(live.flat_mae)+' for the last price.':'No settled forecasts yet. Results appear when the target observation arrives.');
  sub('Rows').replaceChildren(...r.issued.slice(-26).reverse().map(row=>{
    const tr=el('tr',''),a=row.actual;
    for(const value of [window.rehoboamUTC(row.issued),row.target,price(row.price),price(row.base),a==null?'Pending':price(a),a==null?'—':cents(Math.abs(a-row.price))])tr.append(el('td',value));
    return tr;
  }));
  budget();
 }
 function select(){
  const wanted=location.hash.split('/')[1]||'NUS';
  region.value=areas.includes(wanted)&&reports.regions[wanted]?wanted:region.options[0].value;
  render();
 }
 async function load(){
  if(requesting)return;
  requesting=true;sub('Retry').disabled=true;
  try{
   const res=await fetch(endpoint,{credentials:'omit',cache:'no-store',signal:AbortSignal.timeout(15000)});
   if(!res.ok)throw Error();
   const data=await res.json();
   if(data.version!=='diesel-v1')throw Error();
   const options=[];
   for(const k of areas){
    const r=data.regions[k];if(!r)continue;
    if(r.source!=='https://www.eia.gov/dnav/pet/hist_xls/EMD_EPD2D_PTE_'+k+'_DPGw.xls'||r.replay.length!==104||r.observations.length<212||
       !r.issued.every(v=>[v.price,v.base,v.radius].every(Number.isFinite)&&v.radius>=0&&v.issued.slice(0,10)<v.target))throw Error();
    options.push(new Option(r.area,k));
   }
   if(!options.length)throw Error();
   region.replaceChildren(...options);reports=data;select();
  }catch{
   reports=null;plan=null;sub('Data').hidden=true;sub('Unavailable').hidden=false;out('Stamp','Feed unavailable');
  }finally{requesting=false;sub('Retry').disabled=false}
 }
 const active=()=>location.hash.split('/')[0]==='#fuel';
 function enter(){if(active()){if(reports)select();else load()}}
 region.onchange=()=>{history.replaceState(null,'','#fuel/'+region.value);render()};
 qty.oninput=limit.oninput=budget;
 sub('Retry').onclick=load;
 sub('Export').onclick=()=>{
  budget();if(!plan)return;
  const csv=[Object.keys(plan),Object.values(plan)].map(row=>row.join(',')).join('\n')+'\n';
  const a=el('a','');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.download='diesel-'+region.value+'-'+plan.target_monday+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500);
 };
 window.addEventListener('hashchange',enter);
 document.addEventListener('visibilitychange',()=>{if(!document.hidden&&active())load()});
 setInterval(()=>{if(active()&&!document.hidden)load()},900000);
 enter();
})();
