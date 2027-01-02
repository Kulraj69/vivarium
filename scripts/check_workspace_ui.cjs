const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('node:fs');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH});
 const base='https://kulraj69.github.io/vivarium/',host='https://rehoboam-my-desk.kulraj-1343.chatgpt.site';
 try{
 for(const width of [1440,390,320]){
  const p=await browser.newPage({viewport:{width,height:880},permissions:['clipboard-read','clipboard-write'],reducedMotion:'reduce'});
  p.setDefaultTimeout(5000);
  const events=[],errors=[];
  p.on('pageerror',e=>errors.push(e.message));
  await p.route('**/*',r=>{
   const u=r.request().url(),path=new URL(u).pathname;
   if(u.startsWith(base)){
     const name=path.slice(10)||'Rehoboam.html';
     return fs.existsSync('demo/'+name)?r.fulfill({path:'demo/'+name}):r.abort();
   }
   if(u===host+'/event'){events.push(r.request().postData());return r.fulfill({status:204,headers:{'access-control-allow-origin':'*'}})}
   if(path.endsWith('/attention/latest.json'))return r.fulfill({path:'actual-observations/attention/latest.json',headers:{'access-control-allow-origin':'*'}});
   return r.abort();
  });
  await p.goto(base);
  await p.locator('#rh-welcome').waitFor();
  await p.click('#rh-dismiss');
  await p.reload();
  assert.equal(await p.locator('#rh-welcome').count(),0);
  await p.click('#rh-tools [data-rh=guide]');
  await p.screenshot({path:'/tmp/workspace-'+width+'-start.png'});
  await p.keyboard.press('Escape');
  await p.goto(base+'trends.html?source=google&geo=IN');
  await p.waitForFunction(()=>!document.querySelector('#refresh:disabled'));
  await p.click('#rh-tools [data-rh=account]');
  await p.click('#rh-save');
  assert.match(await p.locator('#rh-sync').getAttribute('href'),/view=trends.html%3Fsource%3Dgoogle%26geo%3DIN/);
  assert.equal(await p.locator('#rh-list a').count(),1);
  assert.deepEqual(events,[]);
  await p.click('#rh-privacy summary');
  await p.check('#rh-share');
  await p.screenshot({path:'/tmp/workspace-'+width+'-desk.png'});
  await p.click('#rh-switch [data-rh=data]');
  await p.getByRole('button',{name:'Python',exact:true}).click();
  await p.click('#rh-test');
  await p.waitForFunction(()=>document.querySelector('#rh-status').textContent.startsWith('Connected'));
  await p.screenshot({path:'/tmp/workspace-'+width+'-data.png'});
  await p.click('#rh-copy');
  await p.waitForFunction(()=>document.querySelector('#rh-status').textContent.startsWith('Copied'));
  assert.match(await p.evaluate(()=>navigator.clipboard.readText()),/urlopen/);
  assert.ok(events.includes('trends.test_ok'));
  assert.ok(events.every(e=>/^trends\.[a-z_]+$/.test(e)));
  assert.ok(await p.locator('#rh-dialog').evaluate(el=>el.scrollWidth<=el.clientWidth+1));
  await p.selectOption('#rh-feed','0');await p.click('#rh-test');
  await p.waitForFunction(()=>document.querySelector('#rh-status').textContent.startsWith('Could not'));
  await p.reload();await p.click('#rh-tools [data-rh=account]');
  await p.click('#rh-list button');assert.equal(await p.locator('#rh-list a').count(),0);
  assert.deepEqual(errors,[]);
  await p.close();
  console.log('PASS workspace',width);
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
