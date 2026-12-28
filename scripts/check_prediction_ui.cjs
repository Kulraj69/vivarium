const {chromium}=require('playwright');
const assert=require('node:assert/strict'),fs=require('node:fs');
(async()=>{
 const snapshot=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
 assert(snapshot.markets.length>0,'No actual observations in test data');
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH||undefined});
 try{
 const page=await browser.newPage({viewport:{width:1360,height:950},acceptDownloads:true});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 let fail=false;
 await page.route('https://raw.githubusercontent.com/Kulraj69/vivarium/prediction-data/markets/latest.json',route=>route.fulfill(fail?{status:503,body:'unavailable'}:{status:200,contentType:'application/json',body:JSON.stringify(snapshot)}));
 await page.goto('file://'+process.cwd()+'/demo/markets.html');
 await page.waitForFunction(n=>document.querySelectorAll('.market').length===n,snapshot.markets.length);
 assert.equal(await page.locator('.source').count(),3);
 assert.equal(await page.locator('#lockCount').textContent(),snapshot.locked.toLocaleString());
 const provider=snapshot.markets[0].provider;
 await page.selectOption('#provider',provider);
 assert.equal(await page.locator('.market').count(),snapshot.markets.filter(x=>x.provider===provider).length);
 const question=snapshot.markets.find(x=>x.provider===provider);
 await page.fill('#search',question.title);
 assert((await page.locator('.market').count())>=1);
 await page.locator('.market').first().click();
 assert.match(await page.locator('#detail h3').textContent(),new RegExp(question.title.replace(/[.*+?^$\x7b\x7d()|[\]\\]/g,'\\$&')));
 const download=page.waitForEvent('download');await page.click('#csv');
 const csv=fs.readFileSync(await (await download).path(),'utf8');
 assert.match(csv,/observed_at/);assert(csv.includes(provider));
 await page.fill('#search','');await page.selectOption('#provider','All providers');
 await page.screenshot({path:'/tmp/prediction-markets.png'});
 await page.setViewportSize({width:390,height:844});
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'Mobile horizontal overflow');
 await page.screenshot({path:'/tmp/prediction-markets-mobile.png',fullPage:true});
 fail=true;await page.click('#refresh');await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('unavailable'));
 assert.equal(await page.locator('.market').count(),0);
 assert.deepEqual(errors,[]);
 console.log('PASS real-snapshot desktop/mobile, filters, details, CSV and unavailable state');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)})
