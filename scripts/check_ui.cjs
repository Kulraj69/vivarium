const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{
 const b=await chromium.launch({headless:true})
 try {
 const p=await b.newPage({viewport:{width:1320,height:960}}),errors=[];
 p.setDefaultTimeout(12000);p.on('pageerror',e=>errors.push(e.message));
 const base='http://127.0.0.1:8790';
 await p.goto('file://'+process.cwd()+'/demo/Rehoboam.html#challenge/42/3');
 assert(await p.locator('#challenge').isVisible());
 await p.locator('#choices button').first().click();assert.match(await p.locator('#score').textContent(),/Rehoboam wins/);
 await p.click('#retry');
 await p.goto('file://'+process.cwd()+'/demo/Rehoboam.html#challenge/42/4');
 await p.locator('#choices button').nth(2).click();
 assert.match(await p.locator('#score').textContent(),/tie/);
 await p.click('#alternate');assert.match(await p.locator('#twist').textContent(),/false alarm/);
 await p.click('#review');await p.waitForSelector('#evidence');assert.equal(await p.locator('#rows tr').count(),4);
 await p.selectOption('#policy','cash');await p.selectOption('#draw','0');assert.match(await p.locator('#wins').textContent(),/^3 of 10/);
 await p.locator('nav a[href="#guide"]').click();await p.fill('#search','Wilson');assert.equal(await p.locator('#topics button').count(),1);
 await p.fill('#search','unknownzzz');assert.match(await p.locator('#article').textContent(),/No topics/);
 await p.goto(base);await p.waitForSelector('#watch');
 await p.screenshot({path:'/tmp/watchweb.png',fullPage:true});
 for(const width of [375,768,1366]){
 await p.setViewportSize({width,height:845});await p.goto(base);
 if(width===375)await p.screenshot({path:'/tmp/watchsmall.png',fullPage:true});
 for(const id of ['watch','challenge','guide']){
 await p.click('nav a[href="#'+id+'"]');await p.waitForSelector('#'+id);
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),'overflow '+id+' '+width);
 }}
 await p.goto(base);await p.click('#new');await p.selectOption('#shock','none');await p.click('#run');
 await p.waitForFunction(()=>document.querySelector('#notice').textContent==='Watch complete.',null,{timeout:60000});
 assert.equal(await p.locator('#analysis').isVisible(),false);await p.click('#restore');assert.equal(await p.locator('#analysis').isVisible(),true);
 await p.route('**/api/rehoboam/watch',route=>route.fulfill({status:429,json:{detail:'busy'}}));
 await p.click('#run');await p.waitForFunction(()=>document.querySelector('#notice').textContent.includes('busy'));
 assert.equal(await p.locator('#analysis').isVisible(),true);
 await p.click('#futures');await p.waitForSelector('#chart');assert.deepEqual(errors,[]);console.log('UI checks passed')
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
