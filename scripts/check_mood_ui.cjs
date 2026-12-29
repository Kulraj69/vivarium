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
    assert.equal(await page.locator('#regions .region').count(), Object.keys(snapshot.regions).length);
    assert.equal(await page.locator('#timeline polyline').count(), 6);
    const chips = page.locator('#chips button');
    const second = chips.nth(1);
    const label = (await second.textContent()).trim();
    await second.click();
    const n = Number(label.split(' ').pop());
    assert.equal(await page.locator('#topicRows tr').count(), n);
    await page.selectOption('#geoFilter', 'US');
    assert.ok(await page.locator('#topicRows tr').count() <= n);
    assert.equal(await page.locator('#topicRows a[href^="javascript"]').count(), 0);
    await page.screenshot({ path: '/tmp/mood-desktop.png', fullPage: true });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({ path: '/tmp/mood-phone.png', fullPage: true });
    const wide = await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1);
    assert.ok(wide, 'no sideways scrolling on a phone');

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
