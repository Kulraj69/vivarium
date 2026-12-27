const {chromium}=require('playwright');
const assert=require('node:assert/strict'),fs=require('node:fs');
(async()=>{
 const data=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));assert(data.active.length>0,'No actual paired forecasts');
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH||undefined});
 try{
  let fail=false;const page=await browser.newPage({viewport:{width:1440,height:940}});const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('https://raw.githubusercontent.com/Kulraj69/vivarium/prediction-data/intelligence/latest.json',route=>route.fulfill(fail?{status:503,body:'unavailable'}:{status:200,contentType:'application/json',body:JSON.stringify(data)}));
  await page.goto('file://'+process.cwd()+'/demo/intelligence.html');
  await page.waitForFunction(n=>document.querySelectorAll('#pairs .forecast').length===n,data.active.length);
  assert.equal(await page.locator('#sources .source').count(),data.source_status.length);
  assert.equal(await page.locator('#native .native').count(),data.native.active.length);
  await page.selectOption('#domain',data.active[0].domain);assert.equal(await page.locator('#pairs .forecast').count(),data.active.filter(r=>r.domain===data.active[0].domain).length);
  await page.fill('#search',data.active[0].title);assert(await page.locator('#pairs .forecast').count()>0);
  await page.locator('#pairs details summary').first().click();assert.equal(await page.locator('#pairs details[open]').count(),1);
  await page.fill('#search','');await page.selectOption('#domain','All domains');
  await page.screenshot({path:'/tmp/intelligence.png'});
  await page.setViewportSize({width:390,height:844});assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'mobile overflow');
  await page.screenshot({path:'/tmp/intelligence-mobile.png',fullPage:true});
  fail=true;await page.click('#refresh');await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('unavailable'));
  assert.equal(await page.locator('#pairs .forecast').count(),0);assert.equal(await page.locator('#sources .source').count(),0);assert.deepEqual(errors,[]);
  console.log('PASS real paired forecast snapshot, sources, native forecast cards, filtering, evidence details, mobile and unavailable state.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)})
