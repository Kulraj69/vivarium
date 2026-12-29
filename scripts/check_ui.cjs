const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{
 const b=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH || undefined})
 try {
 const p=await b.newPage({viewport:{width:1320,height:960}}),errors=[];
 p.setDefaultTimeout(12000);p.on('pageerror',e=>errors.push(e.message));
 const base='http://127.0.0.1:8790';
 await p.goto('file://'+process.cwd()+'/demo/Rehoboam.html');
 await p.waitForSelector('#monitor');
 assert.equal(await p.locator('#channels button').count(),4);
 assert((await p.locator('#msRows tr').count())>=4);
 await p.click('#ch-energy');
 assert.match(await p.locator('#brief').textContent(),/Brent/);
 await p.click('#brief summary');
 await p.selectOption('#filterDomain','energy');
 assert((await p.locator('#msRows tr').count())>=1);
 await p.click('#follow');await p.waitForSelector('#subscribe');
 assert.match(await p.inputValue('#feedURL'),/atlas\.atom$/);await p.keyboard.press('Escape');
 const dl=p.waitForEvent('download');await p.click('#csv');
 const csv=require('node:fs').readFileSync(await (await dl).path(),'utf8');
 assert.match(csv,/energy,/);assert.doesNotMatch(csv,/economy,/);
 await p.locator('#msRows tr:last-child a').click();
 await p.waitForFunction(()=>document.querySelector('#brief').textContent.includes('Archived issue'));
 assert.match(p.url(),/#monitor\/energy\/2027-01-01$/);
 assert.match(await p.locator('#brief').textContent(),/25\.8%/);
 await p.evaluate(()=>Object.defineProperty(navigator,'clipboard',{value:{writeText:async t=>window.copied=t}}));
 await p.getByText('Copy brief',{exact:true}).click();
 assert.match(await p.evaluate(()=>window.copied),/25\.8%[\s\S]*#monitor\/energy\/2027-01-01$/);
 await p.getByText('Copy link',{exact:true}).click();
 assert.equal(await p.evaluate(()=>window.copied),'https://kulraj69.github.io/vivarium/#monitor/energy/2027-01-01');
 await p.click('#pauseOrbit');
 await p.click('nav a[href="#oil"]');
 await p.waitForSelector('#oilModels strong');
 assert.equal(await p.locator('#oilModels strong').count(),3);
 assert.equal(await p.locator('#oilInputs tr').count(),10);
 await p.selectOption('#oilFilter','context');
 assert.equal(await p.locator('#oilInputs tr').count(),2);
 await p.selectOption('#oilArm','flows');
 await p.selectOption('#oilPeriod','2025');
 assert.match(await p.locator('#oilRecord').textContent(),/52/);
 const exportOil=p.waitForEvent('download');await p.click('#oilCsv');
 const history=require('node:fs').readFileSync(await (await exportOil).path(),'utf8');
 assert.equal(history.trim().split('\n').length,53);
 await p.screenshot({path:'/tmp/oil.png'});
 await p.setViewportSize({width:390,height:844});await p.screenshot({path:"/tmp/oil-mobile.png",fullPage:true});await p.setViewportSize({width:1320,height:960});
 await p.click('nav a[href="#live"]');
 await p.waitForSelector('#live');assert.match(await p.locator('#sync').textContent(),/Saved copy/);
 assert.equal(await p.locator('.signal').count(),2);
 assert.equal(await p.locator('#pulseRows tr').count(),36);assert.match(await p.locator('#pulseStatus').textContent(),/^Saved copy · \d+ of 36 live feeds current/);
 await p.locator('#source-health').scrollIntoViewIfNeeded();await p.screenshot({path:'/tmp/pulse.png'});
 await p.click('nav a[href="#architecture"]');
 await p.waitForSelector('#architecture');
 await p.locator('#layers button').nth(4).click();
 assert.match(await p.locator('#detail').textContent(),/step 42/);
 await p.click('nav a[href="#learning"]');
 assert.equal(await p.locator('#bins tr').count(),4);
 await p.goto('file://'+process.cwd()+'/demo/Rehoboam.html#unknown/42/3');
 await p.waitForSelector('#architecture');
 await p.click('nav a[href="#watch"]');
 assert.equal(await p.locator('#new').isVisible(),false);
 assert.equal(await p.locator('#rows tr').count(),4);
 await p.selectOption('#policy','cash');await p.selectOption('#draw','0');assert.match(await p.locator('#wins').textContent(),/^3 of 10/);
 await p.locator('nav a[href="#guide"]').click();await p.fill('#search','Wilson');assert.equal(await p.locator('#topics button').count(),1);
 await p.fill('#search','unknownzzz');assert.match(await p.locator('#article').textContent(),/No topics/);
 await p.goto('file://'+process.cwd()+'/demo/handbook.html');
 assert.equal(await p.locator('article svg').count(),4);
 const sections=await p.locator('article h2').evaluateAll(nodes=>nodes.map(n=>'#'+n.id));
 assert(sections.length>=7);
 assert.deepEqual(await p.locator('main nav a').evaluateAll(nodes=>nodes.map(n=>n.hash)),sections);
 assert((await p.locator('main nav a[href="#next-phase-exchange-research"]').count())===1);
 assert.match(await p.locator('#reading').textContent(),/0\.2670/);
 await p.locator('#delay').press('End');
 await p.selectOption('#horizon','1000');
 assert.match(await p.locator('#reading').textContent(),/1\.8110/);
 await p.setViewportSize({width:375,height:800});
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),'handbook mobile overflow');
 await p.setViewportSize({width:1320,height:960});
 await p.goto(base+'/#watch');await p.waitForSelector('#watch');
 await p.screenshot({path:'/tmp/watchweb.png',fullPage:true});
 for(const width of [375,768,1366]){
 await p.setViewportSize({width,height:845});await p.goto(base);
 await p.waitForSelector('#planet');
 if(width===375)await p.screenshot({path:'/tmp/watchsmall.png',fullPage:true});
 for(const id of ['monitor','oil','live','architecture','watch','learning','guide']){
 await p.click('nav a[href="#'+id+'"]');await p.waitForSelector('#'+id);
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),'overflow '+id+' '+width);
 }}
 await p.goto(base+'/#watch');await p.click('#new');await p.selectOption('#shock','none');await p.click('#run');
 await p.waitForFunction(()=>document.querySelector('#notice').textContent==='Watch complete.',null,{timeout:60000});
 assert.equal(await p.locator('#analysis').isVisible(),false);await p.click('#restore');assert.equal(await p.locator('#analysis').isVisible(),true);
 await p.route('**/api/rehoboam/watch',route=>route.fulfill({status:429,json:{detail:'busy'}}));
 await p.click('#run');await p.waitForFunction(()=>document.querySelector('#notice').textContent.includes('busy'));
 assert.equal(await p.locator('#analysis').isVisible(),true);
 await p.click('#futures');await p.waitForSelector('#chart');assert.deepEqual(errors,[]);console.log('UI checks passed')
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
