const atlas='https://kulraj69.github.io/vivarium/';
const pages={'':'Atlas','trends.html':'Trends','mood.html':'Mood','markets.html':'Markets','intelligence.html':'Forecasts','brief.html':'Daily brief','handbook.html':'Field guide'};
const signals=['visit','start','explore','connect','copy','test_ok','test_failed','desk_open','save_intent'];
const surfaces=['atlas','trends','mood','markets','forecasts','brief','record','handbook'];
const esc=s=>String(s).replace(/[&<>"']/g,x=>'&#'+x.charCodeAt(0)+';');
const safeView=v=>{
  if(!v||v.length>320||!/^([a-z]+\.html)?(\?[a-zA-Z0-9_=&-]+)?(#[a-zA-Z0-9_\/-]+)?$/.test(v))return '';
  const u=new URL(v,atlas),file=u.pathname.slice('/vivarium/'.length);
  if(!Object.hasOwn(pages,file))return '';
  for(const [k,t] of u.searchParams)if(!['source','topic','signal','compare','geo','date','market'].includes(k)||t.length>65)return '';
  return v;
};
function reply(body,status=200,headers={}){
  return new Response(body,{status,headers:{'content-type':'text/html; charset=utf-8','cache-control':'private, no-store','referrer-policy':'no-referrer','x-content-type-options':'nosniff','content-security-policy':"default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'",...headers}});
}
const back=path=>reply(null,303,{location:path});
const stat=(db,page,event)=>db.prepare("INSERT INTO totals(day,surface,event) VALUES(date('now'),?,?) ON CONFLICT(day,surface,event) DO UPDATE SET n=n+1").bind(page,event);
const shell=(title,bar,body)=>reply(`<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${title} · Rehoboam</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f7f6;color:#142c2d;font:16px/1.5 system-ui,sans-serif}header{background:#102b29;color:white}nav,main{width:min(960px,92%);margin:auto}nav,.row{display:flex;align-items:center;gap:16px;flex-wrap:wrap}nav{padding:17px 0}nav a{color:inherit;font-size:14px}nav a:first-child{margin-right:auto;font:27px Georgia;letter-spacing:-1px}nav b{color:#e8c77d}a{color:#03664f;text-decoration:none}a:hover{text-decoration:underline}main{padding:46px 0}h1,h2{font:normal clamp(38px,6vw,56px)/1.1 Georgia;letter-spacing:-.045em;margin:0 0 12px}h2{font-size:28px}p{color:#526867;max-width:65ch;margin:8px 0 18px}article,.card{background:white;border:1px solid #d5e2dd;border-radius:14px;padding:24px;margin:24px 0}.banner{background:#e6f4ed;border-color:#b1dac9}.row{border-top:1px solid #dce6e2;padding:16px 0;justify-content:space-between}.row:last-child{padding-bottom:0}.row a{flex:1;min-width:0;overflow-wrap:anywhere;font-weight:600}small{display:block;color:#526867;font:14px/1.5 system-ui;margin:4px 0;overflow-wrap:anywhere}button,.cta,input{background:#046952;color:white;cursor:pointer;border-radius:8px;border:1px solid transparent;padding:11px 15px;font:600 15px system-ui;display:inline-block}.muted,input{background:white;color:#142c2d;border-color:#c7d7cf}input{font-weight:400;cursor:text;width:min(100%,480px);margin:6px 6px 6px 0}label{display:block;font-size:14px}table{border-collapse:collapse;width:100%;text-align:left;font-size:14px}td,th{padding:9px 3px;border-bottom:1px solid #dce6e2}td:last-child{text-align:right}strong{font:32px Georgia;display:block}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(125px,1fr));gap:14px;margin-top:18px}.bar{background:#e6f4ed;height:8px;border-radius:8px;overflow:hidden}.bar i{display:block;background:#046952;height:100%}@media(max-width:570px){main{padding-top:26px}nav{gap:10px}article{padding:16px}nav a:first-child{width:100%}td,th{font-size:12px}}
</style></head><body><header><nav><a href="${atlas}"><b>☀</b> Rehoboam</a>${bar}</nav></header><main><h1>${title}</h1>${body}</main></body></html>`);
async function report(db,nav,csv){
  const {results}=await db.prepare("SELECT day,surface,event,n FROM totals WHERE day >= date('now','-29 days') ORDER BY day DESC,surface,event").all();
  if(csv)return reply(['day,surface,event,count',...results.map(r=>[r.day,r.surface,r.event,r.n].join(','))].join('\n'),200,{'content-type':'text/csv','content-disposition':'attachment; filename="rehoboam-30d.csv"'});
  const sum=(key,s)=>results.filter(r=>r.event===key&&(!s||r.surface===s)).reduce((v,r)=>v+r.n,0);
  const visits=surfaces.map(s=>[s,sum('visit',s)]).sort((a,b)=>b[1]-a[1]);
  const accounts=await db.prepare('SELECT COUNT(DISTINCT owner) AS users, COUNT(*) AS saves FROM bookmarks').first();
  return shell('Usage report',nav,`<p>Last 30 days in UTC. Voluntary event counts include repeat actions and may include bots. Login returns count visits after sign-in, not unique users.</p>
  <a class="cta" href="/report.csv">Download CSV</a>
  <article><h2>Activity</h2><section>${Object.entries({visit:'Page views',start:'Guide opens',connect:'Integrations',test_ok:'Feed tests passed',login_return:'Login returns',save:'Views saved'}).map(([e,label])=>`<div><strong>${sum(e)}</strong>${label}</div>`).join('')}</section></article>
  <article><h2>Views by page</h2>${visits.map(([s,n])=>`<div>${s} · ${n}<div class="bar"><i style="width:${100*n/(visits[0][1]||1)}%"></i></div></div>`).join('')}</article>
  <article><h2>Current library</h2><p>${accounts.saves} saved views across ${accounts.users} accounts with saves. These inventory totals include all saved views.</p>
  <table><thead><tr><th>Day</th><th>Page</th><th>Event</th><th>Total</th></tr></thead><tbody>${results.map(r=>`<tr><td>${r.day}</td><td>${r.surface}</td><td>${r.event}</td><td>${r.n}</td></tr>`).join('')}</tbody></table>${results.length?'':'<p>No events recorded yet.</p>'}</article>`);
}
async function handle(req,env){
 const url=new URL(req.url),path=url.pathname,q=url.searchParams,db=env.DB;
 const origin=req.headers.get('origin'),method=req.method;
 if(path==='/event'){
   if(method!=='POST'||origin!==new URL(atlas).origin||!req.headers.get('content-type')?.startsWith('text/plain'))return reply('',403);
   if(Number(req.headers.get('content-length')||0)>90)return reply('',413);
   const raw=await req.text(),[surface,event]=raw.split('.');
   if(raw!==surface+'.'+event||!surfaces.includes(surface)||!signals.includes(event))return reply('',400);
   await stat(db,surface,event).run();
   return reply(null,204,{'access-control-allow-origin':origin});
 }
 const user=req.headers.get('oai-authenticated-user-id'),email=req.headers.get('oai-authenticated-user-email');
 const admin=!!(user&&email&&env.REPORT_OWNER&&email.toLowerCase()===env.REPORT_OWNER.toLowerCase());
 const view=safeView(q.get('view')),opt=q.get('share')==='1';
 const params=new URLSearchParams();
 if(view)params.set('view',view);
 if(opt)params.set('share','1');
 const next='/?'+params.toString(),login='/signin-with-chatgpt?return_to='+encodeURIComponent(next+(params.size?'&':'')+'joined=1');
 const nav='<a href="/">My desk</a>'+(admin?'<a href="/report">Analytics</a>':'')+(user&&email?'<a target="_top" href="/signout-with-chatgpt?return_to=/">Sign out</a>':'');
 if(path==='/report'||path==='/report.csv')return admin&&method==='GET'?report(db,nav,path.endsWith('.csv')):reply('Owner access required',403);
 if(method==='POST'){
   if(!user||!email||origin!==url.origin||!req.headers.get('content-type')?.startsWith('application/x-www-form-urlencoded'))return reply('Sign in again to save changes.',403);
   const body=await req.formData(),v=safeView(body.get('view'));
   if(!v)return reply('Invalid link',400);
   if(path==='/remove'){
     await db.prepare('DELETE FROM bookmarks WHERE owner=? AND view=?').bind(user,v).run();
     return back('/?removed=1');
   }
   if(path!=='/save')return reply('',404);
   const label=String(body.get('label')||'').trim().slice(0,84);
   if(!label)return reply('Add a name for this view.',400);
   const saved=await db.prepare('INSERT OR REPLACE INTO bookmarks(owner,view,label) SELECT ?,?,? WHERE (SELECT COUNT(*) FROM bookmarks WHERE owner=?)<100 OR EXISTS(SELECT 1 FROM bookmarks WHERE owner=? AND view=?)').bind(user,v,label,user,user,v).run();
   if(!saved.meta.changes)return back('/?full=1');
   if(body.get('share')==='1')await stat(db,'desk','save').run().catch(()=>{});
   return back('/?saved=1');
 }
 if(path!=='/'||method!=='GET')return reply('Not found',404);
 const label=view?pages[view.split(/[?#]/)[0]]+' '+[...new URL(view,atlas).searchParams.values()].slice(0,2).join(' '):'';
 if(!user||!email)return shell('Keep your research together',nav,`<p>Save regional trends and forecast links, then reopen them on another device. Browsing the Atlas is free and needs no account.</p><article class="banner"><h2>${view?'Save '+esc(label):'Your personal desk'}</h2><p>Use your ChatGPT account to continue. You can name a view before saving it.</p><a target="_top" class="cta" href="${esc(login)}">Sign in with ChatGPT</a></article><a href="${atlas+esc(view)}">Continue without signing in</a>`);
 if(q.has('joined')){
   if(opt)await stat(db,'desk','login_return').run().catch(()=>{});
   return back(next);
 }
 const {results}=await db.prepare('SELECT view,label,updated FROM bookmarks WHERE owner=? ORDER BY updated DESC,view').bind(user).all();
 const current=results.find(r=>r.view===view);
 const notice=q.has('saved')?'View saved.':q.has('removed')?'View removed.':q.has('full')?'Your desk has 100 views. Remove one before saving another.':'';
 return shell('My desk',nav,`<small>Signed in as ${esc(email)}</small><p>${notice}</p>${view?`<article class="banner"><h2>${current?'Rename saved view':'Save this view'}</h2><p><a href="${atlas+esc(view)}">${esc(view)}</a></p><form action="/save" method="post"><input type="hidden" name="share" value="${opt?'1':'0'}"><input type="hidden" name="view" value="${esc(view)}"><label for="label">Name</label><input required id="label" name="label" maxlength="84" value="${esc(current?.label||label.trim())}"><button>Save view</button></form></article>`:''}
 <article><h2>Saved views · ${results.length}</h2><p>These links reopen the latest data. A topic may drop out of a live feed.</p>
 ${results.map(r=>`<div class="row"><a href="${atlas+esc(r.view)}">${esc(r.label)}<small>${esc(r.view)} · ${r.updated.slice(0,10)}</small></a><form method="post" action="/remove"><input type="hidden" name="view" value="${esc(r.view)}"><button class="muted" aria-label="Remove ${esc(r.label)}">Remove</button></form></div>`).join('')||'<p>Choose a forecast or a regional trend, open My desk in the header and select Save this view.</p>'}</article>
 <div class="row"><a href="${atlas}#monitor">Explore forecasts</a><a href="${atlas}trends.html">Regional trends</a><a href="${atlas}brief.html">Daily brief</a></div><p><small>Saved links and their names are stored with your account ID until you remove them. Your email is used for display and access checks.</small></p>`);
}
export default {async fetch(req,env){try{return await handle(req,env)}catch{return reply('The desk is temporarily unavailable. Please reload or <a href="'+atlas+'">return to the Atlas</a>.',503)}}};
