'use strict';
const DATA='https://raw.githubusercontent.com/Kulraj69/vivarium/prediction-data/mood/latest.json';
const EMOTIONS=['joy','sadness','anger','fear','disgust','surprise','neutral'];
const COLOR=Object.fromEntries(EMOTIONS.map(e=>[e,`var(--${e})`]));
const NS='http://www.w3.org/2000/svg';
const MEASURES={consumer_sentiment:'Consumer sentiment',policy_uncertainty:'Economic policy uncertainty',crypto_fear_greed:'Crypto Fear & Greed',news_tone:'News tone (GDELT)'};
const cap=s=>s?s[0].toUpperCase()+s.slice(1):s;
const $=id=>document.getElementById(id);
let data=null,filter='all',geo='ALL',busy=false;

function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e}
function svg(tag,attrs){const e=document.createElementNS(NS,tag);for(const[k,v]of Object.entries(attrs))e.setAttribute(k,v);return e}
function pct(v){return Number.isFinite(v)?Math.round(v*100)+'%':'—'}
function num(v){return Number.isFinite(v)?v.toLocaleString('en-US',{maximumFractionDigits:Math.abs(v)<10?2:1}):'—'}
function safe(url){try{const u=new URL(url);return u.protocol==='https:'?u.href:null}catch{return null}}
function link(text,url){const a=el('a','',text);const h=safe(url);if(h){a.href=h;a.rel='noopener noreferrer'}return a}
function swatch(e){const s=el('span','sw');s.style.background=COLOR[e];return s}
function mix(shares,small){
 const bar=el('div','mix'+(small?' small':''));bar.setAttribute('role','img');
 if(!shares)return bar;
 bar.setAttribute('aria-label',EMOTIONS.map(e=>e+' '+pct(shares[e])).join(', '));
 for(const e of EMOTIONS){const s=el('span');s.style.width=(100*shares[e]).toFixed(2)+'%';s.style.background=COLOR[e];s.title=e+' '+pct(shares[e]);bar.append(s)}
 return bar;
}
function polarityText(p){
 if(!Number.isFinite(p))return '';
 const tone=p>0.05?'more positive than negative':p<-0.05?'more negative than positive':'balanced between positive and negative';
 return 'Polarity '+(p>0?'+':'')+p.toFixed(2)+': '+tone+'.';
}
function valid(d){
 return d&&d.version==='mood-v1'&&Number.isFinite(d.checked)&&d.overall&&typeof d.sources==='object'&&Array.isArray(d.topics)&&typeof d.indicators==='object';
}

function renderTop(){
 const o=data.overall;
 const calm=o.n&&o.shares.neutral>=0.5;
 $('dominant').textContent=!o.n?'No text scored':calm?'Mostly neutral':'Mostly '+o.dominant;
 $('polarity').textContent=o.n?(calm?'The strongest feeling is '+o.dominant+' ('+pct(o.shares[o.dominant])+' of the mix; '+pct(1-o.shares.neutral)+' of all text carries a feeling). ':'')+polarityText(o.polarity)+' '+num(o.texts)+' texts scored.':'';
 $('overallMix').replaceWith(Object.assign(mix(o.shares),{id:'overallMix'}));
 $('legend').replaceChildren(...EMOTIONS.map(e=>{const li=el('li');li.append(swatch(e),el('span','',e[0].toUpperCase()+e.slice(1)+' '+pct(o.shares?.[e])));return li}));
}
function renderSources(){
 $('sources').replaceChildren(...Object.values(data.sources).map(s=>{
  const c=el('section','panel card');c.append(el('h3','',s.name));
  if(!s.n){c.append(el('p','muted',s.status==='no text'?'No text this run':'Unavailable: '+s.status));return c}
  c.append(el('div','big',s.dominant),mix(s.shares,true),el('p','muted',num(s.n)+' texts · polarity '+(s.polarity>0?'+':'')+s.polarity.toFixed(2)));
  return c;
 }));
}
function renderRegions(){
 const rows=Object.entries(data.regions||{});
 if(!rows.length){$('regions').replaceChildren(el('p','empty','No country could be scored this run.'));return}
 rows.sort((a,b)=>a[1].polarity-b[1].polarity);
 $('regions').replaceChildren(...rows.map(([code,r])=>{
  const d=el('div','region');const a=link(r.name,'https://kulraj69.github.io/vivarium/trends.html?geo='+code);
  d.append(a,mix(r.shares,true),el('small','',cap(r.dominant)+' · '+r.topics+' topics · polarity '+(r.polarity>0?'+':'')+r.polarity.toFixed(2)));
  return d;
 }));
}
function renderChips(){
 const counts={};for(const t of data.topics)counts[t.dominant]=(counts[t.dominant]||0)+1;
 const make=(key,label)=>{const b=el('button');b.setAttribute('aria-pressed',String(filter===key));if(key!=='all')b.append(swatch(key));b.append(el('span','',label));b.onclick=()=>{filter=key;renderChips();renderTopics()};return b};
 $('chips').replaceChildren(make('all','All '+data.topics.length),...EMOTIONS.filter(e=>counts[e]).map(e=>make(e,e+' '+counts[e])));
}
function renderTopics(){
 const rows=data.topics.filter(t=>(filter==='all'||t.dominant===filter)&&(geo==='ALL'||t.geo===geo))
  .sort((a,b)=>filter==='all'?(a.polarity-b.polarity):(b.shares[filter]-a.shares[filter]));
 if(!rows.length){const tr=el('tr');const td=el('td','empty','No topics match.');td.colSpan=5;tr.append(td);$('topicRows').replaceChildren(tr);return}
 const names=data.regions||{};
 $('topicRows').replaceChildren(...rows.map(t=>{
  const tr=el('tr');
  const name=el('td');name.append(link(t.topic,'https://kulraj69.github.io/vivarium/trends.html?geo='+t.geo+'&topic='+encodeURIComponent(t.topic)));
  const feel=el('td');const p=el('span','pill');p.append(swatch(t.dominant),el('span','',t.dominant+' '+pct(t.shares[t.dominant])));feel.append(p);
  const bar=el('td');bar.append(mix(t.shares,true));
  tr.append(name,el('td','',names[t.geo]?.name||t.geo),feel,bar,el('td','',String(t.n)));
  return tr;
 }));
}
function renderTimeline(){
 const h=(data.history||[]).filter(x=>x.overall);
 const box=$('timeline');
 if(h.length<2){box.replaceChildren(el('p','empty','The history starts with the first scheduled run. Lines appear after two runs.'));$('timeNote').textContent='';return}
 const W=720,H=220,L=36,R=12,T=10,B=26,keys=EMOTIONS.filter(e=>e!=='neutral');
 const max=Math.max(0.05,...h.flatMap(x=>keys.map(k=>x.overall[k])));
 const X=i=>L+(W-L-R)*i/(h.length-1),Y=v=>T+(H-T-B)*(1-v/max);
 const s=svg('svg',{viewBox:`0 0 ${W} ${H}`,role:'img','aria-label':'Emotion shares over time'});
 for(const f of [0,.5,1]){const y=Y(max*f);s.append(svg('line',{x1:L,x2:W-R,y1:y,y2:y,stroke:'#dce4e3'}));const t=svg('text',{x:L-6,y:y+4,'text-anchor':'end','font-size':11,fill:'#5b6e70'});t.textContent=pct(max*f);s.append(t)}
 for(const k of keys){s.append(svg('polyline',{points:h.map((x,i)=>X(i).toFixed(1)+','+Y(x.overall[k]).toFixed(1)).join(' '),fill:'none',stroke:getComputedStyle(document.documentElement).getPropertyValue('--'+k).trim(),'stroke-width':2}))}
 for(const[i,anchor]of [[0,'start'],[h.length-1,'end']]){const t=svg('text',{x:X(i),y:H-6,'text-anchor':anchor,'font-size':11,fill:'#5b6e70'});t.textContent=h[i].t.slice(5,16).replace('T',' ');s.append(t)}
 box.replaceChildren(s);
 $('timeNote').textContent=h.length+' runs since '+h[0].t.slice(0,10)+'. Shares of the overall mix; neutral is left out so the feelings are readable.';
}
function spark(values){
 const s=svg('svg',{viewBox:'0 0 200 34','aria-hidden':'true'});
 const v=(values||[]).filter(Number.isFinite);if(v.length<2)return s;
 const lo=Math.min(...v),hi=Math.max(...v),span=hi-lo||1;
 s.append(svg('polyline',{points:v.map((x,i)=>(i*200/(v.length-1)).toFixed(1)+','+(31-28*(x-lo)/span).toFixed(1)).join(' '),fill:'none',stroke:'currentColor','stroke-width':1.4}));
 return s;
}
function renderIndicators(){
 $('indicators').replaceChildren(...Object.entries(data.indicators).map(([key,i])=>{
  const d=el('div','ind');
  if(!i.name){d.append(el('p','late',(MEASURES[key]||key)+': unavailable this run ('+(i.status==='HTTPError'?'the provider refused or rate-limited the request':i.status)+').'));return d}
  const row=el('div','row');const a=link(i.name,i.info);row.append(a,el('strong','',num(i.value)+(i.label?' · '+i.label:'')));
  d.append(row,spark(i.series),el('p','',i.note));
  const st=el('p',i.status==='ok'?'':'late',(i.status==='ok'?'':'Late · ')+'as of '+i.asof+' · '+i.source);d.append(st);
  return d;
 }));
}
function renderWiki(){
 const c=data.curiosity||{};
 $('wikiDay').textContent=c.status==='ok'?'Most-read English Wikipedia pages on '+c.day+'. Top lists can include automated traffic.':'Unavailable this run.';
 $('wiki').replaceChildren(...(c.articles||[]).map(a=>{const li=el('li');li.append(link(a.title,a.url),el('span','',num(a.views)+' views'));return li}));
}
function render(){
 const age=(Date.now()/1000-data.checked)/3600;
 $('dot').className='dot '+(age<=6?'ok':'stale');
 $('status').textContent='Updated '+new Date(data.checked*1000).toISOString().slice(0,16).replace('T',' ')+' UTC'+(age>6?' · over six hours old':'');
 const sel=$('geoFilter');
 if(sel.options.length===1)for(const[code,r]of Object.entries(data.regions||{})){const o=el('option','',r.name);o.value=code;sel.append(o)}
 renderTop();renderSources();renderRegions();renderChips();renderTopics();renderTimeline();renderIndicators();renderWiki();
}
async function load(){
 if(busy)return;busy=true;$('refresh').disabled=true;
 try{
  const r=await fetch(DATA,{cache:'no-store',signal:AbortSignal.timeout(18000)});
  if(r.status===404)throw Error('No mood snapshot has been published yet.');
  if(!r.ok)throw Error('The mood snapshot is unavailable (HTTP '+r.status+').');
  const d=await r.json();
  if(!valid(d))throw Error('The mood snapshot has an unexpected format.');
  data=d;render();
 }catch(e){
  $('dot').className='dot stale';
  $('status').textContent=(e.name==='TimeoutError'?'The snapshot took too long to load.':e.message)+(data?' Showing the last loaded copy.':'');
 }finally{busy=false;$('refresh').disabled=false}
}
$('refresh').onclick=load;
$('geoFilter').onchange=e=>{geo=e.target.value;renderTopics()};
load();
