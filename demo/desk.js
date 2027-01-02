// The brief and its scorecard share a document. Keep deep links visible on narrow screens.
(() => {
  const utc = new Intl.DateTimeFormat('en-GB', {
    timeZone:'UTC', day:'numeric', month:'short', year:'numeric', hour:'2-digit', minute:'2-digit'
  });
  window.rehoboamUTC = value => {
    const date = new Date(value);
    return value != null && Number.isFinite(date.getTime()) ? utc.format(date)+' UTC' : '—';
  };
  function update() {
    const nav = document.querySelector('.desk nav');
    if (!nav) return;
    if (document.body.dataset.view === 'brief') {
      const page = location.hash === '#performance' ? 'record' : 'brief';
      for (const item of nav.children) {
        if (item.dataset.page === page) item.setAttribute('aria-current', 'page');
        else item.removeAttribute('aria-current');
      }
    }
    for (const container of document.querySelectorAll('.desk nav, #atlasSections')) {
      const item = container.querySelector('[aria-current="page"]');
      if (item && container.scrollWidth > container.clientWidth) {
        const delta = item.getBoundingClientRect().left - container.getBoundingClientRect().left;
        container.scrollLeft += delta - (container.clientWidth - item.offsetWidth) / 2;
      }
    }
  }
  window.addEventListener('DOMContentLoaded', update);
  window.addEventListener('hashchange', () => requestAnimationFrame(update));
  window.addEventListener('resize', update);
})();

// One workspace for every page, including the two standalone reports.
window.addEventListener('DOMContentLoaded', () => {
  const get = id => document.getElementById('rh-'+id);
  const desk = document.querySelector('.desk .code');
  if (!desk) return;
  const host = 'https://rehoboam-my-desk.kulraj-1343.chatgpt.site';
  const site = 'https://kulraj69.github.io/vivarium/';
  const view = document.body.dataset.view;
  const surface = () => view==='brief' && location.hash==='#performance'?'record':view;
  const read = key => {try{return localStorage.getItem('rh:'+key)}catch{return null}};
  const write = (key,v) => {try{localStorage.setItem('rh:'+key,v);return true}catch{return false}};
  const sharing = () => location.origin===new URL(site).origin && read('analytics')==='yes';
  function count(event) {
    if (sharing()) fetch(host+'/event',{method:'POST',body:surface()+'.'+event,credentials:'omit',
      referrerPolicy:'no-referrer',keepalive:true}).catch(()=>{});
  }
  const feeds = [
    ['Forecast ledger','forecast-data/stress.json','Targets, thresholds and recorded outcomes'],
    ['Regional trends','prediction-data/attention/latest.json','Search interest and public discussion by region'],
    ['Mood','prediction-data/mood/latest.json','Language and sentiment indicators'],
    ['Prediction markets','prediction-data/markets/latest.json','Market questions and prices'],
    ['Independent forecasts','prediction-data/intelligence/latest.json','Model estimates and source status'],
    ['Brief and performance','prediction-data/research/latest.json','Daily research and forecast results'],
    ['Forecast alerts','forecast-data/atlas.atom','New forecasts and outcomes in your feed reader'],
    ['Daily dispatch','prediction-data/research/daily/feed.atom','Published briefings in your feed reader']
  ];
  desk.outerHTML=`<div id="rh-tools"><button type="button" data-rh="guide">Start here</button><button type="button" data-rh="data">Integrate</button><button type="button" data-rh="account">My desk</button></div>`;
  const welcome = view==='atlas' && !read('started') && (!location.hash || location.hash==='#monitor');
  if(welcome)document.querySelector('.ms-head')?.insertAdjacentHTML('afterend',`
    <div id="rh-welcome"><div><b>New to Rehoboam?</b><span>Pick a starting point.</span></div>
    <a href="${site}brief.html">Read the daily brief</a>
    <a href="${site}trends.html">Explore trends</a>
    <button type="button" data-rh="data">Connect a feed</button>
    <button type="button" id="rh-dismiss" aria-label="Dismiss introduction">×</button></div>`);
  const closeWelcome=()=>{write('started','yes');get('welcome')?.remove()};
  get('welcome')?.addEventListener('click',e=>{
    if(e.target.closest('a')){count('explore');write('started','yes')}
    if(e.target.closest('#rh-dismiss'))closeWelcome();
  });
  const modal=document.createElement('dialog');
  modal.id='rh-dialog';
  modal.setAttribute('aria-labelledby','rh-title');
  modal.innerHTML=`
  <div id="rh-bar"><b>Rehoboam</b><button type="button" id="rh-close" aria-label="Close workspace">×</button></div>
  <div id="rh-switch"><button data-rh="guide">Start here</button><button data-rh="data">Integrate</button><button data-rh="account">My desk</button></div>
  <div id="rh-content"><h2 id="rh-title"></h2>
  <div id="rh-guide">
    <p>Choose a question. Every view is open without signing in.</p>
    <a class="rh-route" href="${site}brief.html"><b>What changed today?</b><span>Read the daily brief and check its publication time.</span></a>
    <a class="rh-route" href="${site}#monitor"><b>How likely is a disruption?</b><span>Choose an indicator on the Atlas. Check its deadline and the threshold that would count as a hit.</span></a>
    <a class="rh-route" href="${site}trends.html"><b>What are people talking about?</b><span>Pick a region and source, then open a topic for context.</span></a>
    <a class="rh-route" href="${site}brief.html#performance"><b>How accurate were the forecasts?</b><span>Compare past estimates with resolved outcomes.</span></a>
    <button class="rh-main" data-rh="data">Use the data in my app</button>
    <a class="rh-alt" href="https://github.com/Kulraj69/vivarium">GitHub</a>
  </div>
  <div id="rh-data" hidden>
    <p>Public snapshots. No API key needed.</p>
    <label for="rh-feed">Choose a feed</label><select id="rh-feed"></select>
    <p id="rh-description"></p>
    <div id="rh-modes"></div>
    <pre tabindex="0" aria-label="Integration snippet" id="rh-code"></pre>
    <div class="rh-actions"><button class="rh-main" id="rh-copy">Copy code</button><button id="rh-test">Test feed</button><a id="rh-raw" target="_blank" rel="noreferrer">Open raw</a></div>
    <p role="status" id="rh-status"></p>
  </div>
  <div id="rh-account" hidden>
    <p>Keep this view on your device or sign in with ChatGPT to reopen it elsewhere.</p>
    <div class="rh-current"><b id="rh-label"></b><div class="rh-actions">
    <button class="rh-main" id="rh-save">Save on device</button><a class="rh-alt" id="rh-sync" target="_top">Save to account</a></div></div>
    <p role="status" id="rh-result"></p>
    <a id="rh-login" target="_top">Sign in or open saved views</a>
    <h3>On this device</h3><div id="rh-list"></div>
    <details id="rh-privacy"><summary>Usage analytics · <span id="rh-state"></span></summary>
    <p>Share page names and action counts to improve Rehoboam. This includes feed tests, login returns and saves. Analytics excludes searches, topic names, emails and account IDs. Change this choice anytime.</p>
    <label><input type="checkbox" id="rh-share"> Share usage counts</label></details>
  </div></div>`;
  document.body.append(modal);
  const feed=get('feed'), modes=get('modes'), code=get('code'), status=get('status');
  feeds.forEach(([name],i)=>feed.add(new Option(name,i)));
  feed.value=String(({trends:1,mood:2,markets:3,forecasts:4,brief:5,handbook:3})[view]||0);
  let mode='cURL',activeTest;
  const url=()=> 'https://raw.githubusercontent.com/Kulraj69/vivarium/'+feeds[feed.value][1];
  function example() {
    activeTest?.abort();
    get('test').disabled=false;
    const endpoint=url(), atom=endpoint.endsWith('.atom');
    const snippets=atom?{'Feed URL':endpoint,cURL:'curl -fsSL "'+endpoint+'"'}:{
      cURL:'curl -fsSL "'+endpoint+'"',
      Python:'import json\nfrom urllib.request import urlopen\n\nurl = "'+endpoint+'"\nwith urlopen(url, timeout=20) as response:\n    data = json.load(response)\nprint(data.keys())',
      JavaScript:'const res = await fetch("'+endpoint+'");\nif (!res.ok) throw Error(res.status);\nconst data = await res.json();\nconsole.log(Object.keys(data));',
      URL:endpoint
    };
    if(!Object.hasOwn(snippets,mode))mode=Object.keys(snippets)[0];
    modes.replaceChildren();
    for(const key of Object.keys(snippets)){
      const button=document.createElement('button');button.textContent=key;
      button.setAttribute('aria-pressed',String(key===mode));
      button.onclick=()=>{mode=key;example();modes.children[Object.keys(snippets).indexOf(key)].focus()};
      modes.append(button);
    }
    get('description').textContent=feeds[feed.value][2]+(atom?'. Paste the URL into your reader.':'.');
    code.textContent=snippets[mode];get('raw').href=endpoint;
    get('copy').textContent=mode.endsWith('URL')?'Copy URL':'Copy code';
    status.textContent='';
  }
  feed.onchange=()=>{if(url().endsWith('.atom'))mode='Feed URL';example()};
  get('copy').onclick=async()=>{
    try{await navigator.clipboard.writeText(code.textContent);status.textContent='Copied to clipboard.';count('copy')}
    catch{const r=document.createRange();r.selectNodeContents(code);const s=window.getSelection();s.removeAllRanges();s.addRange(r);status.textContent='Selected. Use your device’s Copy command.'}
  };
  get('test').onclick=async()=>{
    const controller=activeTest=new AbortController(),endpoint=url();
    const timer=setTimeout(()=>controller.abort(),15000);
    status.textContent='Checking the published feed…';get('test').disabled=true;
    try{
      const res=await fetch(endpoint,{cache:'no-store',signal:controller.signal,credentials:'omit'});
      if(!res.ok)throw Error('HTTP '+res.status);
      let info;
      if(endpoint.endsWith('.atom')){
        const xml=new DOMParser().parseFromString(await res.text(),'application/xml');
        if(xml.documentElement.localName!=='feed')throw Error('Expected Atom');
        info=xml.querySelectorAll('entry').length+' entries';
      }else{
        const data=await res.json();
        if(!data||typeof data!=='object'||Array.isArray(data)||!Object.keys(data).length)throw Error('Expected a JSON object');
        info='JSON fields · '+Object.keys(data).slice(0,5).join(', ');
      }
      if(activeTest===controller){status.textContent='Connected · '+info;count('test_ok')}
    }catch(e){
      if(activeTest===controller){status.textContent='Could not verify the feed. '+(controller.signal.aborted?'Request timed out.':e.message)+'. Try Open raw.';count('test_failed')}
    }finally{clearTimeout(timer);if(activeTest===controller)get('test').disabled=false}
  };
  example();
  const files={atlas:'',trends:'trends.html',mood:'mood.html',markets:'markets.html',brief:'brief.html',forecasts:'intelligence.html',handbook:'handbook.html'};
  function current(){
    const input=new URLSearchParams(location.search),params=new URLSearchParams();
    for(const key of ['source','geo','topic','signal','compare','date','market']){
      const value=input.get(key);
      if(value&&/^[\w-]{1,65}$/.test(value))params.set(key,value);
    }
    const hash=/^#[\w\/-]+$/.test(location.hash)?location.hash:(view==='atlas'?'#monitor':'');
    const path=files[view]+(params.size?'?'+params:'')+hash;
    const name=document.querySelector('.desk [aria-current="page"]')?.textContent||'Atlas';
    const extra=document.querySelector('#detail h2')?.textContent||[...params.values()].slice(0,2).join(' ')||hash.slice(1).replaceAll('/',' · ');
    return {path,label:(name+(extra?' · '+extra:'')).slice(0,90)};
  }
  function saved(){
    try{
      return JSON.parse(read('views')||'[]').filter(v=>typeof v?.label==='string'&&typeof v.path==='string'&&/^(?:[a-z]+\.html)?(?:\?[\w=&-]+)?(?:#[\w\/-]+)?$/.test(v.path)).slice(0,50)
    }catch{return []}
  }
  function account(){
    const {label,path}=current(),rows=saved();
    const share=sharing()?'1':'0';
    get('sync').href=host+'/?'+new URLSearchParams({view:path,share});
    get('login').href=host+'/?share='+share;
    get('label').textContent=label;
    get('share').checked=sharing();get('state').textContent=sharing()?'On':'Off';
    get('list').replaceChildren();
    get('save').disabled=rows.some(r=>r.path===path);
    get('save').textContent=get('save').disabled?'Saved on device':'Save on device';
    if(!rows.length)get('list').textContent='No local views saved yet.';
    for(const item of rows){
      const row=document.createElement('div'),a=document.createElement('a'),btn=document.createElement('button');
      a.textContent=item.label;a.href=site+item.path;
      btn.textContent='Remove';btn.setAttribute('aria-label','Remove '+item.label);
      btn.onclick=()=>{
        const done=write('views',JSON.stringify(saved().filter(x=>x.path!==item.path)));
        account();get('result').textContent=done?'Removed from this browser.':'Browser storage is unavailable.';
      };
      row.append(a,btn);get('list').append(row);
    }
  }
  get('save').onclick=()=>{
    const rows=saved();
    if(rows.length>=50){get('result').textContent='Remove a local view to make space for another.';return}
    if(write('views',JSON.stringify([current(),...rows]))){get('result').textContent='Saved in this browser.';account()}
    else get('result').textContent='Browser storage unavailable. Try Save to account.';
  };
  get('sync').onclick=()=>count('save_intent');
  get('share').onchange=e=>{
    const done=write('analytics',e.target.checked?'yes':'no');account();
    if(!done)get('result').textContent='Browser storage unavailable.';
    else if(sharing())count('visit');
  };
  get('privacy').hidden=location.origin!==new URL(site).origin;
  get('close').onclick=()=>modal.close();
  modal.addEventListener('click',e=>{if(e.target===modal&&e.clientX<modal.getBoundingClientRect().left)modal.close()});
  get('guide').addEventListener('click',e=>{if(e.target.closest('a')){count('explore');modal.close()}});
  function openPanel(name){
    get('title').textContent={guide:'Where do you want to start?',data:'Connect a feed',account:'My desk'}[name];
    for(const k of ['guide','data','account'])get(k).hidden=k!==name;
    for(const b of get('switch').children)b.setAttribute('aria-pressed',String(b.dataset.rh===name));
    if(name==='account'){account();get('result').textContent=''}
    count({guide:'start',data:'connect',account:'desk_open'}[name]);
    if(!modal.open)modal.showModal();
    modal.scrollTop=0;
  }
  document.addEventListener('click',e=>{
    const choice=e.target.closest('[data-rh]')?.dataset.rh;
    if(choice){closeWelcome();openPanel(choice)}
  });
  count('visit');
  const panel=new URLSearchParams(location.search).get('panel');
  if(['guide','data','account'].includes(panel))openPanel(panel);
});
