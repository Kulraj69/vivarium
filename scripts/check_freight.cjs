const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('node:fs');
(async()=>{
 const data=JSON.parse(fs.readFileSync('observations/freight.json'));
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH});
 try{
  const p=await browser.newPage({reducedMotion:'reduce'});
  const errors=[];p.on('pageerror',e=>errors.push(e.message));
  let unavailable=false;
  await p.route(/^https?:/,route=>route.request().url().endsWith('/freight.json')&&!unavailable?route.fulfill({json:data,headers:{'access-control-allow-origin':'*'}}):route.abort());
  const base='file://'+process.cwd()+'/demo/Rehoboam.html';
  p.setDefaultTimeout(6500);
  await p.clock.setFixedTime(new Date(data.checked));
  await p.goto(base+'#fuel/NUS');
  await p.waitForSelector('#ftPlot svg');
  assert.equal(await p.locator('#ftRegion option').count(),Object.keys(data.regions).length);
  for(const width of [1400,768,390,320]){
    await p.setViewportSize({width,height:940});
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'overflow at '+width);
    await p.screenshot({path:'/tmp/freight-'+width+'.png',fullPage:true});
  }
  for(const [k,r] of Object.entries(data.regions)){
   await p.selectOption('#ftRegion',k);
   const last=r.issued.at(-1);
   if(!last||r.status!=='ok'||last.target<=data.checked.slice(0,10)){
    assert(await p.isDisabled('#ftExport'));continue;
   }
   await p.fill('#ftQty','2000');await p.fill('#ftLimit','100');
   assert.match(await p.innerText('#ftAction'),/exceeds/);
   const dl=p.waitForEvent('download');await p.click('#ftExport');
   const csv=fs.readFileSync(await (await dl).path(),'utf8').trim().split('\n')[1].split(',');
   assert.equal(csv[0],k);assert.equal(csv[8],(last.price*2000).toFixed(2));
   await p.fill('#ftQty','-1');assert(await p.isDisabled('#ftExport'));
  }
  unavailable=true;await p.reload();await p.waitForSelector('#ftUnavailable');
  assert(await p.isHidden('#ftData'));
  assert.deepEqual(errors,[]);
  console.log('Budget tests passed with the published EIA feed.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
