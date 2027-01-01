// Browser check for demo/mood.html, served from disk with the data URL routed to a snapshot.
// NODE_PATH=... CHROMIUM_PATH=... node scripts/check_mood_ui.cjs [snapshot.json]
const assert = require('assert/strict');
const fs = require('fs');
const http = require('http');
const path = require('path');
const { chromium } = require('playwright');

const root = path.join(__dirname, '..', 'demo');
const snapshot = JSON.parse(fs.readFileSync(process.argv[2] || path.join(__dirname, '..', 'rehoboam_examples', 'mood.json'), 'utf8'));
const DATA = 'https://raw.githubusercontent.com/Kulraj69/vivarium/prediction-data/mood/latest.json';

const server = http.createServer((req, res) => {
  const file = path.join(root, decodeURIComponent(req.url.split('?')[0]) === '/' ? 'mood.html' : decodeURIComponent(req.url.split('?')[0]));
  if (!file.startsWith(root) || !fs.existsSync(file)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'content-type': { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript' }[path.extname(file)] || 'text/plain' });
  res.end(fs.readFileSync(file));
});

(async () => {
  await new Promise(r => server.listen(0, r));
  const base = `http://127.0.0.1:${server.address().port}/mood.html`;
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined });
  const errors = [];
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
    page.on('pageerror', e => errors.push(String(e)));
    const fresh = { ...snapshot, checked: Math.floor(Date.now() / 1000) - 600,
      history: [1, 2, 3].map(i => ({ t: `2026-12-2${i}T00:00:00Z`, overall: snapshot.overall.shares, polarity: snapshot.overall.polarity })) };
    await page.route(DATA, r => r.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(fresh) }));
    await page.goto(base);
    await page.waitForFunction(() => document.getElementById('status').textContent.startsWith('Updated'));
    assert.match(await page.textContent('#dominant'), /^Mostly /);
    assert.equal(await page.locator('#sources .card').count(), Object.keys(snapshot.sources).length);
    assert.equal(await page.locator('#topicRows tr').count(), snapshot.topics.length);
    const countries=new Set([...Object.keys(snapshot.regions),...Object.keys(snapshot.stories||{}).filter(k=>snapshot.stories[k].n)]);
    assert.equal(await page.locator('#regions .region').count(), countries.size);
    assert.equal(await page.locator('#regions .mix.stories').count(), Object.values(snapshot.stories||{}).filter(s=>s.n).length);
    assert.match(await page.textContent('#shifts'), /Collecting history: 3 of 8 runs/);
    assert.equal(await page.locator('#bsky li').count(), Math.min(15, snapshot.bluesky_trends.topics.length));
    assert.equal(await page.locator('#bsky a[href^="https://bsky.app/"]').count(), snapshot.bluesky_trends.topics.slice(0,15).filter(t=>t.url).length);
    assert.equal(await page.locator('#timeline polyline').count(), 6);
    assert.equal(await page.locator('#signal option').count(),27);
    assert.equal(await page.locator('#psychChart .psy-row').count(),
      Object.values(snapshot.psychology.sources).filter(r=>r.means).length);
    assert.equal(await page.inputValue('#signal'),'curiosity');
    assert.match(await page.textContent('#psychRead'), /points\.|nearly identical|At least two/);
    const pairs=snapshot.topics.flatMap(a=>snapshot.topics.filter(b=>a.signals&&b.signals&&
      a.geo===b.geo&&a.value>0&&b.value>0&&a.value>b.value).map(b=>a.signals.curiosity>b.signals.curiosity));
    if(pairs.length)assert.equal(await page.textContent('.psy-share span'),pairs.filter(Boolean).length+' of '+pairs.length+' pairs');
    const selectedShade = () => page.locator('.psy-presets button').evaluateAll(nodes => {
      const selected=nodes.filter(n=>n.getAttribute('aria-pressed')==='true');
      return selected.length===1 && nodes.filter(n=>n!==selected[0]).every(n=>
        getComputedStyle(n).backgroundColor!==getComputedStyle(selected[0]).backgroundColor);
    });
    assert(await selectedShade(),'Selected signal must be visually distinct');
    await page.screenshot({ path:'/tmp/mood-psychology.png' });
    await page.click('[data-signal="confusion"]');
    assert.equal(await page.inputValue('#signal'),'confusion');
    assert(await selectedShade());
    await page.selectOption('#signal','optimism');
    await page.click('[data-kind="regions"]');
    assert.equal(await page.locator('.psy-row').count(),Object.values(snapshot.psychology.regions).filter(r=>r.means).length);
    await page.selectOption('#psychGeo','IN');
    assert.equal(await page.inputValue('#geoFilter'),'IN');
    assert.equal(await page.locator('#topicRows tr').count(),snapshot.topics.filter(r=>r.geo==='IN').length);
    const india=snapshot.topics.filter(t=>t.geo==='IN'&&t.signals).sort((a,b)=>b.signals.optimism-a.signals.optimism);
    await page.locator('.psy-pick').first().click();
    assert.equal(await page.innerText('#psychFocus h4'),india[0].topic);
    assert.equal(new URL(await page.getAttribute('#psychFocus a','href'),base).searchParams.get('topic'),india[0].id);
    await page.reload();
    await page.waitForSelector('#psychFocus h4');
    assert.equal(await page.inputValue('#signal'),'optimism');
    assert.equal(await page.inputValue('#psychGeo'),'IN');
    assert.equal(await page.innerText('#psychFocus h4'),india[0].topic);
    await page.goto(base+'?topic=retired&geo=IN#psychology');
    await page.waitForSelector('#psychFocus p');
    assert.match(await page.textContent('#psychFocus'),/missing from the scored sample/);
    await page.click('.psy-clear');
    await page.selectOption('#geoFilter','ALL');
    assert.equal(await page.inputValue('#psychGeo'),'ALL');
    const chips = page.locator('#chips button');
    const second = chips.nth(1);
    const label = (await second.textContent()).trim();
    await second.click();
    const n = Number(label.split(' ').pop());
    assert.equal(await page.locator('#topicRows tr').count(), n);
    await page.selectOption('#geoFilter', 'US');
    assert.equal(await page.locator('#topicRows tr').count(),snapshot.topics.filter(t=>t.geo==='US').length);
    assert.equal(await page.locator('#chips button').first().innerText(), 'All '+snapshot.topics.filter(t=>t.geo==='US').length);
    assert.equal(await page.inputValue('#psychGeo'),'US');
    assert.equal(await page.locator('#topicRows a[href^="javascript"]').count(), 0);
    await page.screenshot({ path: '/tmp/mood-desktop.png', fullPage: true });
    const shifted = await browser.newPage({ viewport: { width: 1280, height: 900 } });
    await shifted.route(DATA, r => r.fulfill({ json: { ...fresh, shifts: { status: 'ok', runs: 40, needed: 8, threshold: 3.5, items: [
      { scope: 'stories', key: 'IN', emotion: 'fear', now: 0.12, usual: 0.04, z: 5.2, runs: 40 },
      { scope: 'source', key: 'bluesky', emotion: 'joy', now: 0.05, usual: 0.14, z: -4.1, runs: 40 }] } } }));
    await shifted.goto(base);
    await shifted.waitForSelector('.shift');
    assert.equal(await shifted.locator('.shift').count(), 2);
    assert.match(await shifted.innerText('.shift.rise'), /Fear unusually high[\s\S]*India · top stories[\s\S]*12% now · usually 4%/);
    assert.match(await shifted.innerText('.shift.fall'), /Joy unusually low[\s\S]*Bluesky posts/);
    await shifted.locator('#shifts').screenshot({ path: '/tmp/mood-shifts.png' });
    await shifted.route(DATA, r => r.fulfill({ json: { ...fresh, shifts: { status: 'ok', runs: 9, needed: 8, checked: 14, pending: ['source:bluesky', 'source:lemmy'], items: [] } } }));
    await shifted.reload();
    await shifted.waitForFunction(() => /groups with enough/.test(document.getElementById('shifts').textContent));
    assert.match(await shifted.innerText('#shifts'), /No unusual shifts among the 14 groups with enough history \(up to 9 runs\)\. 2 groups are still collecting/);
    await shifted.close();
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(base);
    await page.waitForSelector('.psy-row');
    await page.screenshot({ path: '/tmp/mood-phone.png' });
    await page.setViewportSize({width:320,height:780});
    const wide = await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1);
    assert.ok(wide, 'no sideways scrolling on a phone');

    const legacy = await browser.newPage();
    await legacy.route(DATA, r => r.fulfill({json:{...fresh,psychology:undefined}}));
    await legacy.goto(base);
    await legacy.waitForSelector('#sources .card');
    assert(await legacy.isHidden('#psychology'));
    const thin = await browser.newPage();
    const limited={...fresh,psychology:{...fresh.psychology,sources:{hn:{n:1}}},topics:[]};
    await thin.route(DATA,r=>r.fulfill({json:limited}));
    await thin.goto(base);
    await thin.waitForSelector('#psychRead');
    assert.match(await thin.innerText('#psychRead'),/At least two/);
    assert.match(await thin.innerText('#psychAttention'),/needs two/);

    const trends=await browser.newPage();
    const matching = {id:india[0].id,title:india[0].topic,value:10,label:'10+',rank:2,news:[]};
    await trends.route('**/attention/latest.json', r=>r.fulfill({json:{
      schema:1, published_at:new Date().toISOString(),regions:[{geo:'IN',name:'India'}],
      feeds:[{source:'google',geo:'IN',status:'ok',rows:[{...matching,id:'other',title:'Different topic',rank:1},matching]}]
    }}));
    const target=new URL('trends.html?source=google&geo=IN&from=mood',base);
    target.searchParams.set('topic',india[0].id);
    await trends.goto(target.href);
    await trends.waitForSelector('#detail h2');
    assert.equal(await trends.innerText('#detail h2'),india[0].topic);
    assert.equal(new URL(await trends.getByText('Explore psychology').getAttribute('href'),base).searchParams.get('topic'),india[0].id);
    target.searchParams.set('topic','expired');
    await trends.goto(target.href);
    await trends.waitForSelector('#detail h2');
    assert.equal(await trends.innerText('#detail h2'),'Coverage changed');
    assert.equal(await trends.locator('.topic[aria-pressed=true]').count(),0);
    const missing = await browser.newPage();
    await missing.route(DATA, r => r.fulfill({ status: 404, body: '404' }));
    await missing.goto(base);
    await missing.waitForFunction(() => /published yet/.test(document.getElementById('status').textContent));
    assert.deepEqual(errors, []);
    console.log('Mood UI checks passed');
  } finally {
    await browser.close();
    server.close();
  }
})().catch(e => { console.error(e); process.exit(1); });
