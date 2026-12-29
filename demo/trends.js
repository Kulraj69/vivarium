'use strict';
const DATA='https://raw.githubusercontent.com/Kulraj69/vivarium/prediction-data/attention/latest.json';
const GUIDE='https://github.com/Kulraj69/vivarium/blob/main/docs/TRENDS.md';
const $=id=>document.getElementById(id);
function el(tag,cls,text){
  const e=document.createElement(tag);
  if(cls)e.className=cls;
  if(text!==undefined)e.textContent=text;
  return e;
}
function button(cls,label,fn){const b=el('button',cls,label);b.onclick=fn;return b}
function link(label,url,cls='secondary'){
  const a=el('a',cls,label);
  try{
    const u=new URL(url,location.href);
    if(u.protocol==='https:'||url.startsWith('markets.html?')){
      a.href=u.href;a.rel='noopener noreferrer';a.target='_blank';
    }
  }catch{}
  return a;
}
function option(value,text){const o=el('option','',text);o.value=value;return o}
function key(s){return String(s||'').normalize('NFKC').toLowerCase().trim().replace(/^#+/,'').replace(/\s+/g,' ')}
function count(n){return Number.isFinite(n)?n.toLocaleString('en-US'):'—'}
const date=window.rehoboamUTC;
function when(s){const hours=(Date.now()-Date.parse(s))/3600000;if(!Number.isFinite(hours)||hours<0||hours>36)return date(s);return hours<1?Math.floor(hours*60)+'m ago':Math.floor(hours)+'h ago'}
const labels={google:'Google Trends',x:'X / Twitter',mastodon:'Mastodon',hn:'Hacker News',ads:'Google Ads'};
const units={google:'Est. searches',x:'Posts',mastodon:'Tag uses',hn:'Comments',ads:'Avg. monthly'};
const logos={google:'G',x:'X',mastodon:'M',hn:'Y',ads:'A'};
const info={
 google:'Approximate search traffic from the Google Trends RSS feed. Positions follow feed order. Rank changes compare two successful snapshots in the same country.',
 x:'Regional X topics in provider order. Reported post counts may cover a wider audience than the selected country.',
 mastodon:'Hashtags trending on mastodon.social. Uses and accounts refer to the latest reported UTC day, which can be incomplete. No country breakdown is available.',
 hn:'A sample of top Hacker News threads. Each count represents comments on that thread. No country breakdown is available.',
 ads:'Private Keyword Planner estimates from your import. The targeting, date range and currency come from your export. Google may group close variants.'
};
const globalSources=['mastodon','hn'];
const params=new URLSearchParams(location.search);
let source=Object.hasOwn(labels,params.get('source'))?params.get('source'):'google';
let geo=params.get('geo')||'IN',current=params.get('topic'),limit=25,activity="all";
let snapshot=null,planner=[],fileRegion='',loadError=false;
const nameOf=g=>snapshot?.regions.find(r=>r.geo===g)?.name||g;
const feeds=()=>snapshot?.feeds||[];
const feed=(s,g)=>feeds().find(f=>f.source===s&&f.geo===g);
const globalView=()=>globalSources.includes(source);
function rowData(s=source,g=geo){
  if(s==='ads')return g==='ALL'||g===fileRegion?planner:[];
  return feeds().filter(f=>f.source===s&&f.status==='ok'&&(g==='ALL'||f.geo===g||globalSources.includes(s)))
    .flatMap(f=>f.rows.map(r=>({...r,geo:f.geo,source:s,compared:f.compared_at})));
}
function value(r){
  if(r.source==='google')return r.label||'—';
  if(r.source==='ads')return r.volume||'—';
  return count(r.value);
}
function icon(s){return el('span','icon '+s,logos[s])}
function badge(s,title){const e=el('div','kicker');e.append(icon(s),el('span','',title));return e}
function highest(rows){return rows.slice().sort((a,b)=>(b.value??-1)-(a.value??-1))[0]}
function route(){
  if(location.protocol==='file:')return;
  const p=new URLSearchParams({source,geo});
  if(current&&source!=='ads')p.set('topic',current);
  history.replaceState(null,'',location.pathname+'?'+p.toString());
}
function choose(s,id=null){
  source=s;current=id;limit=25;activity='all';$('q').value='';
  controls();render();
}
function controls(){
  const g=$('geo');
  g.replaceChildren(option('ALL','All countries'));
  for(const r of snapshot?.regions||[])g.append(option(r.geo,r.name));
  if(!snapshot&&geo!=='ALL')g.append(option(geo,geo));
  if(globalView()){g.prepend(option('GLOBAL','Global discussion'));g.value='GLOBAL'}else g.value=geo;
  $('sort').replaceChildren(option('rank',source==='ads'?'File order':'Feed order'),option('value',units[source]),option('az','A to Z'));
  if(['google','hn'].includes(source))$('sort').append(option('recent','Most recent'));
  if(source!=='ads')$('sort').append(option('rising','Rank gain'));
  if(source==='ads')$('sort').append(option('bid','High bid'));
  if(!rowData().some(r=>r.compared))$('sort').querySelector('[value=rising]')?.remove();
  $('q').placeholder=source==='google'?'Search topics…':source==='ads'?'Find a keyword…':'Search topics…';
  for(const b of $('tabs').children){
    const s=b.dataset.source;
    b.setAttribute('aria-pressed',s===source);
    b.replaceChildren(labels[s]);
    if(snapshot&&s==='x'&&!rowData(s).length)b.append(el('span','availability','Unavailable'));
    if(s==='ads'&&!planner.length)b.append(el('span','availability','Import'));
    if(s===source){
      const nav=$('tabs');
      nav.scrollLeft+=b.getBoundingClientRect().left-nav.getBoundingClientRect().left-(nav.clientWidth-b.offsetWidth)/2;
    }
  }
}
// Rank changes only make sense when the provider returned a prior regional sample.
function highlights(rows){
  const box=$('highlights');box.replaceChildren();
  box.hidden=!rows.length||source==='ads';
  if(box.hidden){activity='all';return rows}
  const choices=[['all',geo==='ALL'&&!globalView()?'All entries':'All topics',rows]];
  if(rows.some(r=>r.compared)){
    choices.push(['new','New entries',rows.filter(r=>r.compared&&diff(r)===null)],
                 ['up','Climbing',rows.filter(r=>r.compared&&diff(r)>0)]);
  }
  if(!globalView()){
    const countries=new Map();
    for(const r of rowData(source,'ALL')){
      const title=key(r.title);
      if(!countries.has(title))countries.set(title,new Set());
      countries.get(title).add(r.geo);
    }
    choices.push(['multi','Multi-country',rows.filter(r=>countries.get(key(r.title)).size>1)]);
  }
  box.hidden=choices.length===1;
  if(!choices.some(([id,,list])=>id===activity&&list.length))activity='all';
  for(const [id,label,list] of choices){
    const b=button('activity','',()=>{
      activity=id;current=null;limit=25;render();
      box.querySelector('[aria-pressed=true]')?.focus({preventScroll:true});
    });
    b.dataset.activity=id;b.setAttribute('aria-pressed',id===activity);b.disabled=!list.length;
    b.append(el('span','',label),el('strong','',count(list.length)));box.append(b);
  }
  return choices.find(([id])=>id===activity)[2];
}
function regionSelect(){
  $('fileGeo').replaceChildren(...(snapshot?.regions||[]).map(r=>option(r.geo,r.name)));
  if(!snapshot)$('fileGeo').append(option('IN','India'),option('US','United States'),option('GB','United Kingdom'));
  $('fileGeo').value=geo==='ALL'?'IN':geo;
  if(!$('fileGeo').value)$('fileGeo').selectedIndex=0;
}
function openImport(){
  regionSelect();$('file').value='';$('importMsg').textContent='';$('importer').showModal();
}
function xLink(term){return link('Search X ↗','https://x.com/search?f=live&q='+encodeURIComponent(term))}
function directory(g){
  const url=snapshot?.regions.find(r=>r.geo===g)?.directory;
  return link(g==='ALL'?'Worldwide X trends ↗':nameOf(g)+' X trends ↗',url||'https://trends24.in/','primary');
}
function emptyState(){
  const e=el('div','empty'),q=$('q').value.trim();
  if(source==='ads'&&!rowData().length){
    e.append(el('h2','','Keyword Planner'),el('p','',planner.length?'Your current export covers '+nameOf(fileRegion)+'. Switch regions or import another file.':'Load a country-specific export to see monthly search estimates, competition and bid ranges alongside trending keywords.'),
             button('primary','Import CSV or TSV',openImport),link('Google Ads API setup ↗',GUIDE+'#google-ads'));
    if(planner.length)e.append(button('secondary','Show '+nameOf(fileRegion),()=>{geo=fileRegion;choose('ads')}));
  }else if(source==='x'&&!rowData().length){
    const f=feeds().filter(f=>f.source==='x'&&(geo==='ALL'||f.geo===geo));
    const why=f.find(r=>r.status==='unavailable')?.reason;
    e.append(el('h2','','Explore X / Twitter'),el('p','',why?'X reported '+why+'. The regional list is unavailable.':'The official X feed is off for this selection. Open the independent Trends24 directory for regional rankings or search X for a topic.'),
             directory(geo),q?xLink(q):link('Explore on X ↗','https://x.com/explore'),link('Configure the X API ↗',GUIDE+'#x--twitter'));
  }else if(loadError&&source!=='ads'){
    e.append(el('h2','','Feeds unavailable'),el('p','','The latest public snapshot could not be loaded.'),button('primary','Try again',refresh));
  }else if(q){
    e.append(el('h2','','No matching topics'),button('secondary','Clear search',()=>{$('q').value='';render()}));
    if(source!=='ads')e.append(xLink(q));
  }else{
    e.append(el('h2','','No current topics'),el('p','',feed(source,geo)?.reason||'Choose a different region or source.'));
  }
  $('list').append(e);
  const p=$('detail');p.replaceChildren(el('h3','','Other public discussion'));
  for(const s of ['mastodon','hn','google']){
    if(s===source)continue;
    const r=highest(rowData(s));
    if(r){const b=button('story',r.title,()=>choose(s,r.id));b.prepend(el('small','',labels[s]));p.append(b)}
  }
  p.hidden=p.children.length===1;
}
function diff(r){return Number.isFinite(r.prior_rank)?r.prior_rank-r.rank:null}
function render(){
  const q=key($('q').value),sort=$('sort').value;
  const matches=rowData().filter(r=>!q||key(r.title).includes(q)||r.news?.some(n=>key(n.title).includes(q)));
  const rows=highlights(matches);
  const withRank=rows.some(r=>r.compared);
  rows.sort((a,b)=>{
    if(sort==='az')return a.title.localeCompare(b.title);
    if(sort==='recent')return Date.parse(b.started_at)-Date.parse(a.started_at);
    if(sort==='rising')return (diff(b)??-Infinity)-(diff(a)??-Infinity);
    if(sort==='value')return (b.value??-1)-(a.value??-1);
    if(sort==='bid')return (b.highNumber??-1)-(a.highNumber??-1);
    return a.rank-b.rank;
  });
  $('count').textContent=rows.length.toLocaleString('en-US')+' '+(source==='ads'?'keywords':rows.length===1?'topic':'topics');
  $('scope').textContent=info[source];
  if(source==='ads'&&planner.length)$('scope').append(' ',button('secondary','Clear import',()=>{planner=[];fileRegion='';choose('ads')}));
  const last=source==='ads'?'Comp.':withRank?'Change':globalView()?(source==='hn'?'Points':'Accounts'):'Region';
  $('headings').replaceChildren(...['#',source==='ads'?'Keyword':'Topic',units[source],last].map(t=>el('span','',t)));
  const list=$('list');list.replaceChildren();$('more').replaceChildren();
  $('headings').hidden=!rows.length;
  if(!rows.length){current=null;emptyState();route();return}
  const expired=params.get('from')==='mood'&&current&&current===params.get('topic')&&!rows.some(r=>r.id===current);
  let active=rows.find(r=>r.id===current)||(expired?null:rows[0]);current=active?.id||null;
  limit=Math.max(limit,Math.ceil((rows.indexOf(active)+1)/25)*25);
  const max=rows.reduce((m,r)=>Math.max(m,r.value||0),0);
  for(const r of rows.slice(0,limit)){
    const b=button('topic columns','',()=>{
      current=r.id;
      for(const o of list.children)o.setAttribute('aria-pressed',o===b);
      detail(r);route();
      if(matchMedia('(max-width:790px)').matches)$('detail').scrollIntoView({block:'start'});
    });
    b.setAttribute('aria-pressed',current===r.id);
    const title=el('span',''),v=el('span','value',value(r));
    title.style.minWidth='0';
    const sub=source==='google'?[geo==='ALL'?nameOf(r.geo):'',r.news[0]?.publisher,when(r.started_at)].filter(Boolean).join(' · '):
      source==='hn'?count(r.points)+' points · '+when(r.started_at):source==='mastodon'?count(r.accounts)+' accounts · mastodon.social':
      source==='x'?nameOf(r.geo)+' · X Trends':nameOf(r.geo)+' · '+(r.currency||'Account currency');
    title.append(el('span','title',r.title),el('span','subtitle',sub));
    if(max&&Number.isFinite(r.value)&&source!=='ads'){
      const meter=el('span','meter'),fill=el('i');fill.style.width=(100*r.value/max)+'%';meter.append(fill);v.append(meter);
    }
    const delta=diff(r);
    let end=source==='ads'?r.competition||'—':!withRank?(source==='hn'?count(r.points):source==='mastodon'?count(r.accounts):r.geo):
       !r.compared?'—':delta===null?'New':delta>0?'↑ '+delta:delta<0?'↓ '+(-delta):'—';
    const change=el('span','change '+(delta>0?'up':delta<0?'down':''),end);
    if(r.compared)change.title='Compared with '+date(r.compared);
    b.append(el('span','rank',r.rank),title,v,change);list.append(b);
  }
  if(rows.length>limit)$('more').append(button('secondary','Show more',()=>{limit+=25;render()}));
  if(expired){
    const p=$('detail');p.hidden=false;
    p.replaceChildren(el('h2','','Coverage changed'),el('p','note','This topic is missing from the current feed. Select a current topic or return to Mood.'));
    const back=el('a','secondary','Back to Mood');
    back.href='mood.html?'+new URLSearchParams({geo,topic:params.get('topic')})+'#psychology';p.append(back);
  }else detail(active);
  route();
}
function stat(label,v){const e=el('div');e.append(el('b','',v),el('span','',label));return e}
function section(name){const e=el('section','block');e.append(el('h3','',name));return e}
function place(label,value){const e=el('div','place');e.append(el('span','',label),el('strong','',value));return e}
function detail(r){
  const p=$('detail');p.hidden=false;p.replaceChildren();
  const t=el('div','topicTop'),s=r.source;
  t.append(badge(s,labels[s]),el('span','muted',r.geo==='ALL'?'Global discussion':nameOf(r.geo)));p.append(t,el('h2','',r.title));
  const m=el('div','metrics');
  m.append(stat(units[s],value(r)));
  if(s==='google')m.append(stat('Related headlines',r.news.length));
  if(s==='hn')m.append(stat('Points',count(r.points)));
  if(s==='mastodon')m.append(stat('Accounts',count(r.accounts)));
  if(s==='x')m.append(stat('Regional rank','#'+r.rank));
  if(s==='ads')m.append(stat('Competition',r.competition||'—'));
  p.append(m);
  if(r.started_at)p.append(el('p','meta',(s==='hn'?'Posted ':'Feed timestamp ')+date(r.started_at)));
  if(r.compared)p.append(el('p','meta',(r.prior_rank?'Previous position #'+r.prior_rank:'Absent from prior sample')+' · '+date(r.compared)));
  if(r.days?.length){
    const b=section('Daily hashtag uses'),chart=el('div','barChart');
    const max=Math.max(1,...r.days.map(d=>d.uses));
    for(const day of r.days){const bar=el('div');bar.style.height=day.uses/max*100+'%';bar.title=day.day+' · '+count(day.uses)+' uses';chart.append(bar)}
    b.append(chart,place(r.days[0].day,r.days.at(-1).day),el('p','note','Latest UTC day may be incomplete.'));p.append(b);
  }
  if(r.news?.length){
    const b=section('Related coverage');
    for(const n of r.news){const a=link(n.title,n.url,'story');a.prepend(el('small','',(n.publisher||'Source')+' ↗'));b.append(a)}
    p.append(b);
  }
  if(['google','x','ads'].includes(s)){
    const related=rowData(s==='ads'?'google':s,'ALL').filter(o=>key(o.title)===key(r.title)&&o.id!==r.id);
    if(related.length){
      const b=section(s==='ads'?'Same search in Google Trends':'Across countries');
      const others=s==='ads'?related:[r,...related.filter(o=>o.geo!==r.geo)];
      const max=Math.max(1,...others.map(o=>o.value||0));
      for(const o of others.sort((a,b)=>(b.value||0)-(a.value||0))){
        const item=button('country','',()=>{geo=o.geo;choose(o.source,o.id);$('detail').scrollIntoView({block:'nearest'})});
        item.append(el('span','',nameOf(o.geo)),el('strong','',value(o)+' · #'+o.rank));
        if(s!=='x'&&o.value){
          const meter=el('span','meter'),fill=el('i');
          fill.style.width=(100*o.value/max)+'%';meter.append(fill);item.append(meter);
        }
        if(o===r){item.setAttribute('aria-current','true');item.disabled=true}
        b.append(item);
      }
      p.append(b);
    }
    const ad=s==='ads'?r:planner.find(a=>a.geo===r.geo&&key(a.title)===key(r.title));
    if(ad){
      const b=section('Keyword Planner · '+nameOf(ad.geo));
      b.append(place('Avg. monthly searches',ad.volume||'—'),place('Competition',ad.competition||'—'),place('Top of page bid · low',ad.low||'—'),place('Top of page bid · high',ad.high||'—'),el('p','note','Currency '+(ad.currency||'as exported')+' · Private import'));
      p.append(b);
    }
  }
  const links=el('div','buttonRow');
  if(s!=='ads')links.append(link({google:'Google Trends ↗',x:'Read posts on X ↗',hn:'Read discussion ↗',mastodon:'Read posts ↗'}[s],r.url,'primary'));
  if(s==='hn'&&r.article)links.append(link('Original article ↗',r.article));
  if(s==='ads')links.append(link('Keyword Planner ↗','https://ads.google.com/aw/keywordplanner/home','primary'));
  if(s==='google'||s==='mastodon')links.append(xLink(r.title));
  if(s==='google'||s==='x')links.append(link('Find markets ↗','markets.html?q='+encodeURIComponent(r.title)+'#questions'));
  if(s==='google'){
    const psych=el('a','secondary','Explore psychology');
    psych.href='mood.html?'+new URLSearchParams({geo:r.geo,topic:r.id})+'#psychology';links.append(psych);
  }
  if(s==='google'&&!planner.length)links.append(button('secondary','Add ad metrics',()=>{openImport();$('fileGeo').value=r.geo}));
  p.append(links);
  if(matchMedia('(max-width:790px)').matches)p.append(button('story','↑ Back to topics',()=>$('tabs').scrollIntoView({block:'start'})));
}
function parseTable(text,delimiter){
  const lines=[];let row=[],field='',quote=false;
  for(let i=0;i<text.length;i++){
    const c=text[i];
    if(c==='"'){
      if(quote&&text[i+1]==='"'){field+='"';i++}
      else quote=!quote;
    }else if(!quote&&(c===delimiter||c==='\n'||c==='\r')){
      row.push(field.trim());field='';
      if(row.length>400)throw Error('Too many columns.');
      if(c!==delimiter){if(row.some(Boolean))lines.push(row);row=[];if(c==='\r'&&text[i+1]==='\n')i++}
      if(lines.length>10010)throw Error('Use a file with up to 10,000 rows.');
    }else field+=c;
  }
  if(quote)throw Error('A quoted field is incomplete.');
  if(field||row.length){row.push(field.trim());lines.push(row)}
  return lines;
}
function parseAds(text,g){
  const line=text.replace(/^\uFEFF/,'').split(/\r?\n/,10).find(l=>/keyword/i.test(l)&&/monthly searches/i.test(l));
  if(!line)throw Error('Expected Keyword and Avg. monthly searches in the header. Use an English Keyword Planner export.');
  const delim=line.includes('\t')?'\t':line.includes(';')?';':',';
  const lines=parseTable(text.replace(/^\uFEFF/,''),delim);
  const start=lines.findIndex(row=>row.some(t=>key(t)==='keyword')&&row.some(t=>key(t).includes('monthly searches')));
  if(start<0)throw Error('Unrecognized Keyword Planner columns.');
  const header=lines[start].map(key),col=(row,pattern)=>row[header.findIndex(v=>pattern.test(v))]||'';
  const result=[],seen=new Set();
  for(const row of lines.slice(start+1)){
    const term=col(row,/^keyword$/).replace(/^'(?=[=+@-])/,'').trim();
    if(!term||term.length>200)continue;
    const region=col(row,/^(region|country code)$/).toUpperCase();
    if(region&&region!==g)throw Error('Region mismatch. Import a single country and select its target region.');
    if(seen.has(key(term)))continue;
    seen.add(key(term));
    const volume=col(row,/^(avg\.?|average) monthly searches/),high=col(row,/top of page bid.*high/);
    const numeric=s=>/^\d+(?:,\d{3})*(?:\.\d+)?$/.test(s)?Number(s.replaceAll(',','')):null;
    if(volume.length>28||high.length>28)throw Error('Check the numeric columns and file delimiter.');
    result.push({id:'local-'+result.length,geo:g,source:'ads',rank:result.length+1,title:term,volume,value:numeric(volume),
      currency:col(row,/^currency$/).slice(0,8),competition:col(row,/^competition$/).slice(0,10),
      low:col(row,/top of page bid.*low/).slice(0,28),high,highNumber:numeric(high)});
  }
  if(!result.length||result.length>10000)throw Error('Expected 1–10,000 keyword rows.');
  return result;
}
async function importFile(){
  const file=$('file').files[0],g=$('fileGeo').value;
  $('apply').disabled=true;$('importMsg').textContent='';
  try{
    if(!file||!file.size||file.size>5*1024*1024)throw Error('Choose a CSV or TSV up to 5 MB.');
    const bytes=new Uint8Array(await file.arrayBuffer());
    const encoding=bytes[0]===255&&bytes[1]===254?'utf-16le':bytes[0]===254&&bytes[1]===255?'utf-16be':'utf-8';
    const rows=parseAds(new TextDecoder(encoding,{fatal:true}).decode(bytes),g);
    if(!$('importer').open||$('file').files[0]!==file||$('fileGeo').value!==g)return;
    planner=rows;fileRegion=g;geo=g;$('importer').close();choose('ads');
  }catch(e){$('importMsg').textContent=e.message}finally{$('apply').disabled=false}
}
async function refresh(){
  $('refresh').disabled=true;
  try{
    const r=await fetch(DATA,{cache:'no-store',signal:AbortSignal.timeout(18000)});
    if(!r.ok)throw Error('feed error');
    const data=await r.json();
    if(data.schema!==1||!Array.isArray(data.regions)||!data.regions.length||!Array.isArray(data.feeds)||
      !data.feeds.every(f=>Array.isArray(f.rows))||!Number.isFinite(Date.parse(data.published_at)))throw Error('schema');
    snapshot=data;loadError=false;
    if(geo!=='ALL'&&!data.regions.some(r=>r.geo===geo))geo='IN';
    const stale=Date.now()-Date.parse(data.published_at)>6*3600000;
    $('status').textContent=(stale?'Stale snapshot · ':'Updated ')+date(data.published_at);
    $('dot').className='dot '+(stale?'stale':'ok');
    const ok=s=>feeds().filter(f=>f.source===s&&f.status==='ok').length;
    $('health').textContent='Google Trends '+ok('google')+'/'+data.regions.length+' countries · X '+(ok('x')?ok('x')+' countries':feeds().some(f=>f.source==='x'&&f.status==='unavailable')?'unavailable':'off')+
      ' · Mastodon '+(ok('mastodon')?'available':'unavailable')+' · Hacker News '+(ok('hn')?'available':'unavailable')+' · Scheduled every 2 hours';
  }catch{
    loadError=true;$('dot').className='dot stale';
    $('status').textContent=snapshot?'Refresh failed · Showing '+date(snapshot.published_at):'Public feeds unavailable';
    $('health').textContent='Unable to refresh source status. You can still use a local Google Ads file.';
  }finally{$('refresh').disabled=false}
  const sort=$('sort').value;controls();
  if([...$('sort').options].some(o=>o.value===sort))$('sort').value=sort;
  render();
}
$('geo').onchange=()=>{if($('geo').value!=='GLOBAL'){geo=$('geo').value;choose(globalView()?'google':source)}};
$('tabs').onclick=e=>{const b=e.target.closest('[data-source]');if(b)choose(b.dataset.source)};
$('q').oninput=()=>{activity='all';limit=25;current=null;render()};
$('sort').onchange=()=>{limit=25;current=null;render()};
$('openImport').onclick=openImport;$('apply').onclick=importFile;$('dismiss').onclick=()=>$('importer').close();
$('refresh').onclick=refresh;
refresh();
