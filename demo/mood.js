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
 return 'Polarity '+(p>0?'+':'')+p.toFixed(2)+' · '+tone+'.';
}
function valid(d){
 return d&&d.version==='mood-v1'&&Number.isFinite(d.checked)&&d.overall&&typeof d.sources==='object'&&Array.isArray(d.topics)&&typeof d.indicators==='object';
}

// Individual multi-label scores are separate from the seven normalized tone shares.
const query=new URLSearchParams(location.search);
let signal=query.get('signal')||'curiosity',kind=query.get('compare')==='regions'?'regions':'sources';
let focusId=query.get('topic'),expanded=false;
const prompts={
  curiosity:'Questions, interest and attempts to find out more.',
  confusion:'Uncertainty, difficulty understanding or conflicting explanations.',
  optimism:'Hope or an expectation of a favorable outcome.',
  disapproval:'Criticism or rejection of an action or idea.',
  nervousness:'Apprehension or tension about what might happen next.',
  admiration:'Praise or respect expressed toward a person, object or idea.',
  excitement:'Enthusiasm or eagerness about an event or prospect.',
  fear:'Language about danger or perceived threat.',
  relief:'Language suggesting that a worry has passed.',
  desire:'Expressions of wanting something.',
  realization:'A change in understanding or a moment of recognition.'
};
const presets=['curiosity','confusion','optimism','fear','admiration','disapproval'];
const sourceNames={news:'Trending-search headlines',stories:'Top news stories',hn:'Hacker News titles',mastodon:'Mastodon posts',bluesky:'Bluesky posts',lemmy:'Lemmy posts'};
const score=v=>v>0&&v<0.00005?'<0.01':(100*v).toFixed(2);
const selected=t=>geo==='ALL'||geo===t.geo;
const country=code=>data.regions?.[code]?.name||code;
function psychButton(label,action,cls=''){
 const b=el('button',cls,label);b.type='button';b.onclick=action;return b;
}
function trendURL(t){
 const params=new URLSearchParams({source:'google',geo:t.geo});
 if(t.id){params.set('topic',t.id);params.set('from','mood')}
 return 'trends.html?'+params;
}
function rememberView(){
 if(location.protocol==='file:')return;
 const p=new URLSearchParams({signal,compare:kind,geo});
 if(focusId)p.set('topic',focusId);
 history.replaceState(null,'',location.pathname+'?'+p+'#psychology');
}
function pickSignal(next){
 signal=next;expanded=false;renderPsych();rememberView();
}
function setGeo(next){
 geo=next;filter='all';focusId=null;expanded=false;
 for(const id of ['geoFilter','psychGeo'])$(id).value=geo;
 renderPsych();renderChips();renderTopics();rememberView();
}
function setupPsych(){
 const p=data.psychology;
 $('psychology').hidden=!(p?.version===1&&p.labels?.length&&p.sources&&p.regions);
 if(!$('psychology').hidden){
  if(!p.labels.includes(signal))signal='curiosity';
  $('signal').replaceChildren(...[...p.labels].sort().map(k=>new Option(cap(k),k)));
  document.querySelector('.psy-presets').replaceChildren(...presets.map(k=>{
   const b=psychButton(cap(k),()=>pickSignal(k));b.dataset.signal=k;return b;
  }));
  renderPsych();
 }
}
function renderPsych(){
 if($('psychology').hidden)return;
 $('signal').value=signal;
 for(const b of document.querySelectorAll('[data-signal]'))b.setAttribute('aria-pressed',String(b.dataset.signal===signal));
 for(const b of document.querySelectorAll('[data-kind]'))b.setAttribute('aria-pressed',String(b.dataset.kind===kind));
 $('psychHead').textContent=cap(signal);
 const unit=kind==='regions'?'Regional headline samples':'Public writing by source';
 $('psychMeaning').textContent=(prompts[signal]||'Language associated with '+signal+'.')+' '+unit+' · 0–100 model score.';
 const pool=Object.entries(data.psychology[kind]);
 const rows=pool.filter(([,p])=>Number.isFinite(p.means?.[signal])&&p.omit_one?.[signal]?.length===2)
  .map(([code,p])=>({code,name:kind==='regions'?country(code):sourceNames[code]||code,n:p.n,value:p.means[signal],range:p.omit_one[signal]}))
  .sort((a,b)=>b.value-a.value);
 const chart=$('psychChart');chart.replaceChildren();
 const max=Math.max(0.01,Math.ceil(Math.max(0,...rows.map(r=>r.range[1]))*100)/100);
 const axis=el('div','psy-line');
 axis.append(el('span','','0'),el('span','','Mean and range with one text removed'),el('span','',String(Math.round(max*100))));
 if(rows.length)chart.append(axis);
 for(const r of rows){
  const row=el('div','psy-row'),head=el('div','psy-row-top'),bar=el('div','psy-track');
  head.append(el('b','',r.name),el('span','',num(r.n)+' texts'),el('strong','',score(r.value)));
  const fill=el('i'),whisker=el('span'),dot=el('b');
  fill.style.width=dot.style.left=100*r.value/max+'%';
  whisker.style.left=100*r.range[0]/max+'%';whisker.style.width=100*(r.range[1]-r.range[0])/max+'%';
  bar.setAttribute('role','img');
  bar.title='After one omission, '+score(r.range[0])+' to '+score(r.range[1]);
  bar.setAttribute('aria-label',r.name+' · '+bar.title);
  bar.append(fill,whisker,dot);row.append(head,bar);
  const previous=[...(data.history||[])].reverse().find(h=>{
   const old=h.psychology;
   if(!old||old.revision!==data.model.revision||old.version!==1||!(Date.parse(h.t)<data.checked*1000))return false;
   if(kind!=='sources'||r.code!=='mastodon'){
    if(!old.attention||!(Date.parse(old.attention)<Date.parse(data.attention_published)))return false;
   }
   return Number.isFinite(old[kind]?.[r.code]?.means?.[signal]);
  });
  if(previous){
   const old=previous.psychology[kind][r.code],delta=100*(r.value-old.means[signal]);
   row.append(el('div','psy-delta',(Math.abs(delta)<.005?'No change at this precision':(delta>0?'+':'')+delta.toFixed(2)+' points')+
    ' vs '+window.rehoboamUTC(previous.t)+' · '+old.n+' texts'));
  }
  chart.append(row);
 }
 const missing=pool.filter(([,v])=>!Number.isFinite(v.means?.[signal])).map(([code,v])=>(kind==='regions'?country(code):sourceNames[code]||code)+' ('+v.n+')');
 if(missing.length)chart.append(el('p','note','Below five texts or unavailable · '+missing.join(', ')));
 const box=$('psychRead');box.replaceChildren();
 if(rows.length>=2){
  const [a,b]=rows,delta=a.value-b.value;
  const stable=a.range[0]>Math.max(...rows.slice(1).map(r=>r.range[1]));
  const title=delta<0.0001?'The top two scores are nearly identical.':a.name+' led '+b.name+' by '+score(delta)+' points.';
  box.append(el('strong','',title),el('span','',stable?
   'The lead holds when any one text is removed from each group.':
   'Removing one text per group could erase the lead.'));
 }else box.textContent='At least two samples of five distinct texts are needed for a comparison.';
 renderPsychTopics();
}
// Compare only unequal Google traffic buckets within a single country.
// Pairs reuse topics, so their count is not a number of independent observations.
function renderAttention(rows){
 const counts=new Map();
 for(const a of rows){
  if(!Number.isFinite(a.value)||a.value<=0)continue;
  for(const b of rows){
   if(a.geo!==b.geo||!Number.isFinite(b.value)||b.value<=0||a.value<=b.value)continue;
   if(!counts.has(a.geo))counts.set(a.geo,{higher:0,lower:0,tied:0});
   const diff=a.signals[signal]-b.signals[signal];
   counts.get(a.geo)[diff>0?'higher':diff<0?'lower':'tied']++;
  }
 }
 const box=$('psychAttention');box.replaceChildren();
 const title=el('div','psy-ask');
 title.append(el('div','eyebrow','Search behavior'),el('h3','','Does '+signal+' track search interest?'));
 box.append(title);
 const higher=[...counts.values()].reduce((sum,r)=>sum+r.higher,0);
 const lower=[...counts.values()].reduce((sum,r)=>sum+r.lower,0);
 const tied=[...counts.values()].reduce((sum,r)=>sum+r.tied,0);
 const total=higher+lower+tied;
 if(!total){
  box.append(el('p','muted','A comparison needs two scored topics from the same country with different search traffic estimates.'));
  return;
 }
 const value=el('div','psy-share'),copy=el('div','psy-explain');
 value.append(el('strong','',pct(higher/total)),el('span','',higher+' of '+total+' pairs'));
 const bar=el('div','psy-ratio'),fill=el('div');
 fill.style.width=higher/total*100+'%';bar.append(fill);
 value.append(bar);
 const short=total<10?'Only '+total+' pairs available. ':'';
 copy.append(el('p','',short+'The topic in the higher Google search bucket also scored higher for '+signal+' in '+higher+' pairs, lower in '+lower+' and the same in '+tied+'.'));
 const more=el('details','psy-key');
 more.append(el('summary','','View comparisons by country'));
 for(const [code,c] of [...counts].sort(([a],[b])=>country(a).localeCompare(country(b)))){
  const line=el('div','psy-line');
  line.append(el('span','',country(code)),el('strong','',c.higher+' of '+(c.higher+c.lower+c.tied)+' higher'));
  more.append(line);
 }
 copy.append(el('p','muted','Each pair comes from one country. Topics recur across pairs, so this snapshot cannot establish cause or predict future searches.'),more);
 box.append(value,copy);
}

function renderPsychTopics(){
 const all=data.topics.filter(selected);
 const rows=all.filter(t=>Number.isFinite(t.signals?.[signal])).sort((a,b)=>b.signals[signal]-a.signals[signal]);
 renderAttention(rows);
 $('psychSample').textContent=rows.length+' of '+all.length+' topics have at least two headlines. Ranked by '+signal+' score.';
 const focus=$('psychFocus');focus.replaceChildren();
 const item=focusId&&all.find(t=>t.id===focusId);
 if(focusId){
  const clear=psychButton('×',()=>{focusId=null;renderPsychTopics();rememberView()},'psy-clear');
  clear.setAttribute('aria-label','Close topic');focus.append(clear);
  if(!item)focus.append(el('p','','This topic is missing from the scored sample. The feeds refresh separately and some headlines fail the language filter.'));
  else{
   focus.append(el('h4','',item.topic),el('p','muted',country(item.geo)+' · '+item.n+' headline'+(item.n===1?'':'s')));
   if(item.signals){
    const top=Object.entries(item.signals).sort((a,b)=>b[1]-a[1]).slice(0,3);
    focus.append(el('p','',cap(signal)+' score · '+score(item.signals[signal])),el('p','','Highest labels · '+top.map(([k,v])=>cap(k)+' '+score(v)).join(' · ')));
   }else focus.append(el('p','','One headline is too little for a topic score.'));
   const a=el('a','','Check current coverage ↗');a.href=trendURL(item);focus.append(a);
  }
 }
 const list=$('psychRank');list.replaceChildren();
 if(!rows.length)list.append(el('p','empty','No eligible topics in this feed. Try another country.'));
 for(const t of rows.slice(0,expanded?rows.length:4)){
  const b=psychButton('',()=>{
   focusId=t.id;renderPsychTopics();rememberView();
   focus.scrollIntoView({block:'nearest'});focus.querySelector('button')?.focus({preventScroll:true});
  },'psy-pick');
  const name=el('span','',t.topic);
  name.append(el('small','',country(t.geo)+' · '+t.n+' headlines'));
  b.append(name,el('strong','',score(t.signals[signal])));b.disabled=!t.id;list.append(b);
 }
 if(rows.length>4)list.append(psychButton(expanded?'Show fewer':'All '+rows.length+' topics',()=>{
  expanded=!expanded;renderPsychTopics();
 },'psy-show'));
 $('psychDate').textContent='Headlines collected '+window.rehoboamUTC(data.attention_published)+'.';
}
$('signal').onchange=e=>pickSignal(e.target.value);
$('psychGeo').onchange=e=>setGeo(e.target.value);
for(const b of document.querySelectorAll('[data-kind]'))b.onclick=()=>{kind=b.dataset.kind;renderPsych();rememberView()};

function renderTop(){
 const o=data.overall;
 const calm=o.n&&o.shares.neutral>=0.5;
 $('dominant').textContent=!o.n?'No text scored':calm?'Mostly neutral':'Mostly '+o.dominant;
 $('polarity').textContent=o.n?'Leading non-neutral group · '+cap(o.dominant)+' ('+pct(o.shares[o.dominant])+'). '+polarityText(o.polarity)+' '+num(o.texts)+' distinct texts.':'';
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
 const stories=data.stories||{};
 const codes=[...new Set([...Object.keys(data.regions||{}),...Object.keys(stories).filter(k=>stories[k].n)])];
 if(!codes.length){$('regions').replaceChildren(el('p','empty','No country could be scored this run.'));return}
 const pol=code=>(data.regions?.[code]||stories[code]||{}).polarity??0;
 codes.sort((a,b)=>pol(a)-pol(b));
 const sign=p=>(p>0?'+':'')+p.toFixed(2);
 $('regions').replaceChildren(...codes.map(code=>{
  const r=data.regions?.[code],s=stories[code];
  const d=el('div','region');
  d.append(link(r?.name||s?.name||code,'https://kulraj69.github.io/vivarium/trends.html?geo='+code));
  if(r){d.append(mix(r.shares,true),el('small','','Trending searches · '+cap(r.dominant)+' · '+r.topics+' topics · polarity '+sign(r.polarity)))}
  if(s?.n){
   if(r)d.append(el('span'));
   d.append(Object.assign(mix(s.shares,true),{className:'mix small stories'}),el('small','','Top stories · '+cap(s.dominant)+' · '+s.n+' headlines · polarity '+sign(s.polarity)));
  }
  return d;
 }));
}
function renderChips(){
 const matching=data.topics.filter(selected);
 const counts={};for(const t of matching)counts[t.dominant]=(counts[t.dominant]||0)+1;
 const make=(key,label)=>{const b=el('button');b.setAttribute('aria-pressed',String(filter===key));if(key!=='all')b.append(swatch(key));b.append(el('span','',label));b.onclick=()=>{filter=key;renderChips();renderTopics()};return b};
 $('chips').replaceChildren(make('all','All '+matching.length),...EMOTIONS.filter(e=>counts[e]).map(e=>make(e,e+' '+counts[e])));
}
function renderTopics(){
 const rows=data.topics.filter(t=>(filter==='all'||t.dominant===filter)&&(geo==='ALL'||t.geo===geo))
  .sort((a,b)=>filter==='all'?(a.polarity-b.polarity):(b.shares[filter]-a.shares[filter]));
 if(!rows.length){const tr=el('tr');const td=el('td','empty','No topics match.');td.colSpan=5;tr.append(td);$('topicRows').replaceChildren(tr);return}
 const names=data.regions||{};
 $('topicRows').replaceChildren(...rows.map(t=>{
  const tr=el('tr');
  const name=el('td');const a=el('a','',t.topic);a.href=trendURL(t);name.append(a);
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
 $('timeNote').textContent=h.length+' runs since '+h[0].t.slice(0,10)+'. The chart omits neutral for readability.';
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
function scopeName(i){
 if(i.scope==='overall')return 'All sources';
 if(i.scope==='source')return sourceNames[i.key]||data.sources?.[i.key]?.name||i.key;
 const name=data.regions?.[i.key]?.name||data.stories?.[i.key]?.name||i.key;
 return i.scope==='stories'?name+' · top stories':name+' · trending searches';
}
function renderShifts(){
 const s=data.shifts,box=$('shifts');
 if(!s){box.replaceChildren(el('p','empty','Shift detection starts with the next scheduled run.'));return}
 if(s.status==='collecting'){
  box.replaceChildren(el('p','empty','Collecting history: '+s.runs+' of '+s.needed+' runs so far. Each run compares every source and country with its own recent range.'));return}
 const waiting=s.pending?.length?' '+s.pending.length+(s.pending.length===1?' group is':' groups are')+' still collecting enough history to compare.':'';
 if(!s.items.length){
  box.replaceChildren(el('p','empty',(s.checked===0?'No group has enough history to compare yet.':'No unusual shifts among the '+s.checked+' groups with enough history (up to '+s.runs+' runs).')+waiting));return}
 box.replaceChildren(...s.items.map(i=>{
  const d=el('div','shift '+(i.z>0?'rise':'fall'));
  const head=el('div','shiftHead');head.append(swatch(i.emotion),el('b','',cap(i.emotion)+(i.z>0?' unusually high':' unusually low')));
  d.append(head,el('span','',scopeName(i)),el('small','',pct(i.now)+' now · usually '+pct(i.usual)+' · '+Math.abs(i.z).toFixed(1)+' robust SDs over '+i.runs+' runs'));
  return d;
 }));
 if(waiting)box.append(el('p','empty',waiting.trim()));
}
function renderBluesky(){
 const b=data.bluesky_trends;
 const section=$('bskyPanel');section.hidden=!b;
 if(!b)return;
 if(b.status!=='ok'||!b.topics.length){$('bsky').replaceChildren(el('li','empty','Unavailable this run.'));return}
 $('bsky').replaceChildren(...b.topics.slice(0,15).map(t=>{
  const li=el('li');li.append(t.url?link(t.topic,t.url):el('span','',t.topic));
  li.append(el('span','',[t.posts?num(t.posts)+' posts':null,t.category?cap(t.category):null].filter(Boolean).join(' · ')));
  return li;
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
 $('status').textContent='Updated '+window.rehoboamUTC(data.checked*1000)+(age>6?' · over six hours old':'');
 const available=Object.entries(data.regions||{}).sort((a,b)=>a[1].name.localeCompare(b[1].name));
 if(!available.some(([k])=>k===geo))geo='ALL';
 if(!data.topics.some(t=>selected(t)&&t.dominant===filter))filter='all';
 for(const id of ['geoFilter','psychGeo']){
  $(id).replaceChildren(new Option('All countries','ALL'),...available.map(([code,r])=>new Option(r.name,code)));
  $(id).value=geo;
 }
 setupPsych();
 renderTop();renderShifts();renderSources();renderRegions();renderBluesky();renderChips();renderTopics();renderTimeline();renderIndicators();renderWiki();
}
async function load(){
 if(busy)return;busy=true;$('refresh').disabled=true;
 try{
  const r=await fetch(DATA,{cache:'no-store',signal:AbortSignal.timeout(18000)});
  if(r.status===404)throw Error('No mood snapshot has been published yet.');
  if(!r.ok)throw Error('The mood snapshot is unavailable (HTTP '+r.status+').');
  const d=await r.json();
  if(!valid(d))throw Error('The mood snapshot has an unexpected format.');
  const first=!data;data=d;render();
  if(first&&location.hash==='#psychology'&&!$('psychology').hidden)$('psychology').scrollIntoView({block:'start'});
 }catch(e){
  $('dot').className='dot stale';
  $('status').textContent=(e.name==='TimeoutError'?'The snapshot took too long to load.':e.message)+(data?' Showing the last loaded copy.':'');
 }finally{busy=false;$('refresh').disabled=false}
}
$('refresh').onclick=load;
$('geoFilter').onchange=e=>setGeo(e.target.value);
geo=query.get('geo')||'ALL';
load();
