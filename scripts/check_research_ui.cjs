const {chromium}=require('playwright');
const assert=require('node:assert/strict'),fs=require('node:fs');
(async()=>{
 const data=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));assert(data.editions.length>0,'No actual daily edition');
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH||undefined});
 try{
  let fail=false;const page=await browser.newPage({viewport:{width:1440,height:1000}});const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('https://raw.githubusercontent.com/Kulraj69/vivarium/prediction-data/research/latest.json',route=>route.fulfill(fail?{status:503,body:'unavailable'}:{status:200,contentType:'application/json',body:JSON.stringify(data)}));
  await page.goto('file://'+process.cwd()+'/demo/brief.html');await page.locator('#content').waitFor({state:'visible'});
  assert.equal(await page.locator('#models .model').count(),data.specialists.active.length);
  assert.equal(await page.locator('#contracts .model').count(),data.market_specialists.active.length);
  assert.equal(await page.locator('#sources .source').count(),data.daily.sources.length);
  assert.equal(await page.locator('#edition option').count(),data.editions.length);
  for(const [k,c] of Object.entries(data.performance)){
   await page.selectOption('#lane',k);assert((await page.locator('#kpis .kpi').first().textContent()).includes(String(c.metrics.n)));
   assert.equal(await page.locator('#calibration svg').count(),c.metrics.n?1:0);
   assert.equal(await page.locator('#cumulative svg').count(),c.metrics.n?1:0);
  }
  await page.selectOption('#lane','native_specialists');
  await page.screenshot({path:'/tmp/research-brief.png',fullPage:true});
  await page.locator('#performance').screenshot({path:'/tmp/research-performance.png'});
  await page.setViewportSize({width:390,height:844});assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'mobile overflow');
  await page.screenshot({path:'/tmp/research-mobile.png',fullPage:true});
  fail=true;await page.click('#refresh');await page.locator('#unavailable').waitFor({state:'visible'});assert(await page.locator('#content').isHidden());assert.deepEqual(errors,[]);
  console.log('PASS published real daily edition, source cards, specialist desk, four scorecards, no fabricated charts, mobile and unavailable state.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)})
