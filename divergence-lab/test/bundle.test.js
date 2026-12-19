// Lightweight contract check with stand-in DOM nodes. No browser required.
const test=require('node:test'), assert=require('node:assert/strict'), fs=require('node:fs');
const html=fs.readFileSync(require.resolve('../index.html'),'utf8');
const {createCanvas}=process.env.VIVARIUM_RENDER?require('@napi-rs/canvas'):{};
const nodes=new Map();
const ctx=new Proxy({createLinearGradient:()=>({addColorStop(){}})},{get:(o,k)=>o[k]??(()=>{})});
function make(id){
  const n={id,style:{setProperty(){}},value:'',classList:{toggle(){}},checkValidity:()=>true,
    setAttribute(){},append(){},showModal(){this.shown=true},close(){this.shown=false},
    insertAdjacentHTML(_,s){register(s)},set innerHTML(s){this.content=s;register(s)},get innerHTML(){return this.content||''}};
  if(['ring','chart'].includes(id)){
    n.clientWidth=id==='ring'?680:1240;n.clientHeight=id==='ring'?460:144;
    const canvas=createCanvas?.(n.clientWidth*2,n.clientHeight*2);
    n.getContext=()=>canvas?canvas.getContext('2d'):ctx;
    n.image=()=>canvas.toBuffer('image/png');
  }
  nodes.set(id,n);return n;
}
function register(h){
  for(const match of h.matchAll(/ id="([^"]+)"([^>]*)/g)){
    const n=make(match[1]);
    for(const attr of match[2].matchAll(/(min|max|value)="([^"]+)"/g))n[attr[1]]=attr[2];
  }
}
register(html.split('<script>')[0]);
const get=id=>{assert.ok(nodes.has(id),'Missing element '+id);return nodes.get(id)};
const sandbox={window:{devicePixelRatio:2,addEventListener(){},scrollTo(){}},
  document:{getElementById:get,createElement:()=>make('button'),querySelectorAll:()=>[]},
  ResizeObserver:class{observe(){}},clearInterval,setInterval,setTimeout};
test('offline bundle boots, renders, inspects, changes settings and repeats',async()=>{
  const scripts=Array.from(html.matchAll(/<script>([\s\S]*?)<\/script>/g));
  assert.equal(scripts.length,4);
  const init=new Function(...Object.keys(sandbox),'module',scripts.map(s=>s[1]).join('\n')+'\nreturn page');
  const page=init(...Object.values(sandbox),undefined);
  assert.equal(get('count').textContent,'626 of 2,400');
  if(createCanvas) for(const k of ['ring','chart'])fs.writeFileSync('../'+k+'.png',get(k).image());
  get('inspect').onclick();
  assert.equal(get('detail').shown,true);assert.match(get('trace').innerHTML,/<td>28<\/td>/);
  get('close').onclick();
  get('time').value=56;get('time').oninput();
  assert.equal(get('count').textContent,'768 of 2,400');
  get('feedback').value=0;get('feedback').oninput();get('run').onclick();
  assert.equal(get('count').textContent,'461 of 2,400');
  page('test');assert.match(get('forecast').innerHTML,/Outside training range/);
  get('reset').onclick();page('test');
  assert.match(get('forecast').innerHTML,/54.1%/);
  await get('repeat').onclick();
  assert.match(get('trials').innerHTML,/Peak short/);
});
