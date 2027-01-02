// Live card for iframes: embed.html?card=mood|sources&theme=light|dark
const RAW='https://raw.githubusercontent.com/Kulraj69/vivarium/';
const SITE='https://kulraj69.github.io/vivarium/';
const EMOTIONS=['joy','surprise','sadness','fear','anger','disgust','neutral'];
const q=new URLSearchParams(location.search);
const card=q.get('card')==='sources'?'sources':'mood';
if(q.get('theme')==='dark')document.documentElement.classList.add('dark');
const $=id=>document.getElementById(id);
const el=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!=null)e.textContent=text;return e};
const pct=x=>Math.round(100*(x||0))+'%';
const cap=s=>s?s[0].toUpperCase()+s.slice(1):s;
function ago(seconds){
 const h=(Date.now()/1000-seconds)/3600;
 return h<1?'updated under an hour ago':h<48?'updated '+Math.round(h)+' h ago':'updated '+Math.round(h/24)+' days ago';
}
async function json(path){
 const r=await fetch(RAW+path,{cache:'no-store',signal:AbortSignal.timeout(15000)});
 if(!r.ok)throw Error('HTTP '+r.status);
 return r.json();
}
function moodCard(d){
 const o=d.overall;
 $('kicker').textContent='World mood · public writing';
 if(!o||!o.n)throw Error('no mood scored this run');
 $('headline').textContent=o.shares.neutral>=0.5?'Mostly neutral, leaning '+o.dominant:'Mostly '+o.dominant;
 const bar=el('div','mix');bar.setAttribute('role','img');
 bar.setAttribute('aria-label',EMOTIONS.map(e=>e+' '+pct(o.shares[e])).join(', '));
 for(const e of EMOTIONS){const s=el('span');s.style.width=(100*o.shares[e]).toFixed(2)+'%';s.style.background=`var(--${e})`;bar.append(s)}
 const legend=el('ul','legend');
 for(const e of EMOTIONS.filter(e=>e!=='neutral').sort((a,b)=>o.shares[b]-o.shares[a]).slice(0,4)){
  const li=el('li');const i=el('i');i.style.background=`var(--${e})`;li.append(i,cap(e)+' '+pct(o.shares[e]));legend.append(li)}
 const n=el('p','legend',(o.texts||o.n)+' headlines and posts scored from '+Object.values(d.sources||{}).filter(s=>s.n).length+' sources');
 $('body').replaceChildren(bar,legend,n);
 $('when').textContent=ago(d.checked);
 $('more').href=SITE+'mood.html';
}
function sourcesCard(d){
 const feeds=Object.values(d.feeds||{});
 const fresh=feeds.filter(f=>f.status==='ok').length;
 $('kicker').textContent='Live world signals';
 $('headline').textContent=fresh+' of '+feeds.length+' sources fresh';
 const unusual=feeds.filter(f=>f.status==='ok'&&f.unusual&&typeof f.z==='number').sort((a,b)=>Math.abs(b.z)-Math.abs(a.z)).slice(0,4);
 const list=el('ul','rows');
 if(!unusual.length)list.append(el('li','err','Nothing unusual in the latest readings.'));
 for(const f of unusual){
  const li=el('li');const b=el('b','',f.name);
  const unit=!f.unit?'':f.unit==='%'?'%':' '+f.unit;
  li.append(b,el('span','',f.value+unit+' · '+(f.z>0?'+':'')+f.z.toFixed(1)+' SD'));list.append(li)}
 $('body').replaceChildren(el('p','legend','Most unusual fresh readings against their own history'),list);
 $('when').textContent=ago(d.checked);
 $('more').href=SITE+'#source-health';
}
(async()=>{
 try{
  if(card==='sources')sourcesCard(await json('forecast-data/pulse.json'));
  else moodCard(await json('prediction-data/mood/latest.json'));
 }catch(e){
  $('headline').textContent='Live data unavailable';
  $('body').replaceChildren(el('p','err',(e.name==='TimeoutError'?'The data took too long to load.':e.message)+' Try again later.'));
 }
})();
