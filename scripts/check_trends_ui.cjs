const {chromium}=require('playwright');
const assert=require('node:assert/strict'),fs=require('node:fs');
(async()=>{
 const data=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
 const feed=g=>data.feeds.find(f=>f.geo===g&&f.source==='google'&&f.status==='ok');
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH||undefined});
 try{
  const p=await browser.newPage({viewport:{width:1440,height:970}});
  p.setDefaultTimeout(5000);
  const errors=[],requests=[];
  p.on('pageerror',e=>errors.push(e.message));
  p.on('request',r=>{if(r.url().startsWith('http'))requests.push(r.url())});
  let fail=false;
  await p.route('https://raw.githubusercontent.com/Kulraj69/vivarium/prediction-data/attention/latest.json',r=>r.fulfill(
    fail?{status:503,body:'unavailable'}:{status:200,contentType:'application/json',body:JSON.stringify(data)}));
  await p.goto('file://'+process.cwd()+'/demo/trends.html');
  await p.waitForFunction(()=>!document.querySelector('#refresh').disabled);
  assert.equal(await p.locator('#geo option').count(),data.regions.length+1);
  assert.equal(await p.locator('#list .topic').count(),feed('IN')?.rows.length||0);
  await p.screenshot({path:'/tmp/trends-desktop.png'});
  if(feed('IN')?.rows.length){
    assert.equal(await p.locator('[data-activity=all] strong').innerText(),String(feed('IN').rows.length));
    for(const tile of await p.locator('.activity:enabled').all()){
      const n=Number(await tile.locator('strong').innerText());
      await tile.click();
      assert.equal(await p.locator('.topic').count(),n);
    }
    await p.fill('#q','test-nonexistent-filter-439198');
    assert(await p.locator('#highlights').isHidden());
    await p.fill('#q','');
    assert.equal(await p.locator('.activity[aria-pressed=true]').getAttribute('data-activity'),'all');
  }
  await p.selectOption('#geo','US');
  if(feed('US')){
    const rows=feed('US').rows;
    assert.equal(await p.locator('#list .topic').count(),rows.length);
    await p.locator('#list .topic').last().click();
    assert.equal(await p.locator('#detail h2').innerText(),rows.at(-1).title);
    await p.selectOption('#sort','value');
    assert.equal(await p.locator('#detail h2').innerText(),[...rows].sort((a,b)=>(b.value??-1)-(a.value??-1))[0].title);
    await p.fill('#q','super-unlikely-11a2-xxxx');assert.equal(await p.locator('#list .topic').count(),0);
    await p.fill('#q','');
  }
  await p.selectOption('#geo','ALL');
  assert.equal(await p.locator('#list .topic').count(),Math.min(25,data.feeds.filter(f=>f.source==='google').flatMap(f=>f.rows).length));
  await p.click('[data-source="x"]');
  if(!data.feeds.some(f=>f.source==='x'&&f.status==='ok')){
    assert.equal(await p.locator('#list .topic').count(),0);
    assert.match(await p.locator('#list').innerText(),/Trends24|unavailable/);
  }
  for(const s of ['hn','mastodon']){
    await p.click('[data-source="'+s+'"]');
    assert.equal(await p.inputValue('#geo'),'GLOBAL');
    assert.equal(await p.locator('#list .topic').count(),data.feeds.find(f=>f.source===s).rows.length);
  }
  await p.screenshot({path:'/tmp/trends-social.png'});
  await p.selectOption('#geo','IN');
  await p.click('#openImport');
  assert.equal(await p.inputValue('#fileGeo'),'IN');
  const file=async (s,type='utf8')=>p.setInputFiles('#file',{name:'planner.csv',mimeType:'text/csv',buffer:Buffer.from(s,type)});
  await file('Keyword,Region,Avg. monthly searches\nOTHER,US,250');
  await p.click('#apply');await p.waitForFunction(()=>document.querySelector('#importMsg').textContent.length>0);assert.match(await p.innerText('#importMsg'),/mismatch/);
  const term=feed('IN')?.rows[0].title||'a keyword';
  await file('\uFEFFKeyword Stats\r\nDecember\r\nKeyword\tCurrency\tAvg. monthly searches\tCompetition\tTop of page bid (low range)\tTop of page bid (high range)\r\n'+term+'\tINR\t1,200\tMedium\t1.50\t7.50\r\n<em>Private_test</em>\tINR\t10\tHigh\t0.20\t3.00','utf16le');
  await p.click('#apply');
  await p.locator('#importer').waitFor({state:'hidden'});
  assert.equal(await p.locator('#list .topic').count(),2);
  assert.match(await p.innerText('#detail'),/7\.50/);
  assert.equal(await p.locator('#list em').count(),0);
  assert.equal(requests.length,1,'No network transmission of private imports');
  await p.click('[data-source="google"]');
  if(feed('IN'))assert.match(await p.innerText('#detail'),/1,200/);
  await p.selectOption('#geo','US');
  assert.doesNotMatch(await p.innerText('#detail'),/Private import/);
  await p.selectOption('#geo','IN');
  for(const width of [390,320,795,1012]){
    await p.setViewportSize({width,height:850});
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'overflow '+width);
    if(width===390)await p.screenshot({path:'/tmp/trends-mobile.png'});
  }
  await p.setViewportSize({width:390,height:844});
  if(feed('IN')){
    await p.locator('#list .topic').first().click();
    assert(await p.locator('#detail').evaluate(e=>e.getBoundingClientRect().top<innerHeight));
  }
  fail=true;await p.click('#refresh');await p.waitForFunction(()=>document.querySelector('#status').textContent.includes('failed'));
  await p.reload();await p.waitForFunction(()=>document.querySelector('#status').textContent.includes('unavailable'));
  assert.equal(await p.locator('#list .topic').count(),0);
  assert.deepEqual(errors,[]);
  console.log('PASS real snapshot, country isolation, source switch, sort, detail, import privacy, mobile, error states.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
