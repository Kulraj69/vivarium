// Shared layout must also work on standalone files, with only the recorded data available.
const {chromium}=require('playwright');
const fs=require('node:fs'), assert=require('node:assert/strict');
const pages={
  'Rehoboam.html':'atlas','trends.html':'trends','mood.html':'mood','markets.html':'markets',
  'intelligence.html':'forecasts','brief.html':'brief','brief.html#performance':'record','handbook.html':'markets'
};
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||undefined});
  const errors=[];
  try{
    const p=await browser.newPage({reducedMotion:'reduce'});
    p.setDefaultTimeout(6500);
    p.on('pageerror',error=>errors.push(error.message));
    await p.route(/^https?:/,route=>{
      const key=new URL(route.request().url()).pathname.match(/\/prediction-data\/((?:research|attention|markets|intelligence|mood)\/latest\.json)$/);
      return key?route.fulfill({contentType:'application/json',body:fs.readFileSync(key[1].startsWith('mood/')?'rehoboam_examples/mood.json':'actual-observations/'+key[1])}):route.abort();
    });
    for(const width of [1440,1024,768,541,390,320]){
      await p.setViewportSize({width,height:900});
      let reference;
      for(const [page,active] of Object.entries(pages)){
        await p.goto('file://'+process.cwd()+'/demo/'+page);
        await p.waitForFunction(()=>!document.querySelector('#refresh:disabled'));
        await p.waitForSelector('.desk nav a[aria-current="page"][data-page="'+active+'"]');
        const layout=await p.evaluate(()=>{
          const rect=el=>el.getBoundingClientRect(),main=document.querySelector('body>main');
          const nav=document.querySelector('.desk nav'), current=nav.querySelectorAll('[aria-current=page]');
          const h=main.querySelector('h1'),style=getComputedStyle(h);
          return {
            navRows:new Set([...nav.children].map(a=>rect(a).top)).size,
            links:[...nav.children].map(a=>a.innerText),
            visible:current.length===1 && rect(current[0]).x>=rect(nav).x-1 && rect(current[0]).right<=rect(nav).right+1,
            overflow:document.documentElement.scrollWidth-innerWidth,
            offscreen:[...document.querySelectorAll('main *')].filter(e=>rect(e).right>innerWidth+1 && !e.closest('.scroll,.tablewrap,pre,[style*="overflow"]')).slice(0,8).map(e=>[e.tagName,e.id,e.className,rect(e).right]),
            measurements:[rect(document.querySelector('.desk')).height,rect(nav).left,rect(main).left,rect(main).width,
              style.fontFamily,style.fontSize,getComputedStyle(document.body).backgroundColor]
          };
        });
        console.log(width,page,layout.measurements);
        assert.deepEqual(layout.links,['Atlas','Trends','Mood','Markets','Forecasts','Daily brief','Track record']);
        assert(await p.locator('.desk nav').evaluate(e=>e.scrollWidth<=e.clientWidth+1),'Clipped destinations '+page+' '+width);
        assert.equal(layout.navRows,width<=640?2:1,'Navigation row count '+page+' '+width);
        assert(layout.visible,'Active link off screen '+page+' '+width);
        assert(layout.overflow<=1,'Overflow '+page+' '+width+' '+JSON.stringify(layout.offscreen));
        if(!reference)reference=layout.measurements;
        assert.deepEqual(layout.measurements,reference,'Shared layout drift '+page+' '+width);
        if(active==='record'){
          await p.waitForFunction(()=>document.querySelector('#performance').getBoundingClientRect().top<innerHeight&&scrollY>0);
        }
        if([1440,390].includes(width))await p.screenshot({path:'/tmp/desk-'+width+'-'+page.split('.')[0]+'-'+active+'.png'});
      }
    }
    assert.deepEqual(errors,[]);
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
