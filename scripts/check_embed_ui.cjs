// Browser check for demo/embed.html, served from disk with the data URLs routed to the saved snapshots.
// NODE_PATH=... CHROMIUM_PATH=... node scripts/check_embed_ui.cjs
const assert = require('assert/strict');
const fs = require('fs');
const http = require('http');
const path = require('path');
const { chromium } = require('playwright');

const root = path.join(__dirname, '..', 'demo');
const read = f => JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'rehoboam_examples', f), 'utf8'));
const now = Math.floor(Date.now() / 1000);
const mood = { ...read('mood.json'), checked: now - 3 * 3600 };
const pulse = { ...read('pulse.json'), checked: now - 600 };
const MOOD = 'https://raw.githubusercontent.com/Kulraj69/vivarium/prediction-data/mood/latest.json';
const PULSE = 'https://raw.githubusercontent.com/Kulraj69/vivarium/forecast-data/pulse.json';

const server = http.createServer((req, res) => {
  const file = path.join(root, decodeURIComponent(req.url.split('?')[0]));
  if (!file.startsWith(root) || !fs.existsSync(file)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'content-type': { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript' }[path.extname(file)] || 'text/plain' });
  res.end(fs.readFileSync(file));
});

(async () => {
  await new Promise(r => server.listen(0, r));
  const base = `http://127.0.0.1:${server.address().port}/embed.html`;
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined });
  const errors = [];
  const open = async (query, routes, width = 520) => {
    const page = await browser.newPage({ viewport: { width, height: 260 } });
    page.on('pageerror', e => errors.push(String(e)));
    page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    for (const [url, body] of routes) await page.route(url, r => body ? r.fulfill({ json: body }) : r.fulfill({ status: 503, body: '' }));
    await page.goto(base + query);
    await page.waitForFunction(() => !/Loading/.test(document.getElementById('headline').textContent));
    return page;
  };
  try {
    let page = await open('', [[MOOD, mood]]);
    const o = mood.overall;
    assert.match(await page.textContent('h1'), o.shares.neutral >= 0.5 ? new RegExp('^Mostly neutral, leaning ' + o.dominant) : /^Mostly /);
    assert.equal(await page.locator('.mix span').count(), 7);
    assert.match(await page.textContent('#when'), /updated 3 h ago/);
    assert.equal(await page.getAttribute('#more', 'href'), 'https://kulraj69.github.io/vivarium/mood.html');
    assert.equal(await page.getAttribute('#more', 'rel'), 'noopener');
    await page.locator('#card').screenshot({ path: '/tmp/embed-mood.png' });
    await page.close();

    page = await open('?card=sources&theme=dark', [[PULSE, pulse]]);
    const feeds = Object.values(pulse.feeds);
    assert.equal(await page.textContent('h1'), `${feeds.filter(f => f.status === 'ok').length} of ${feeds.length} sources fresh`);
    const unusual = feeds.filter(f => f.status === 'ok' && f.unusual && typeof f.z === 'number').length;
    assert.equal(await page.locator('.rows li').count(), Math.max(1, Math.min(4, unusual)));
    assert.ok(await page.evaluate(() => document.documentElement.classList.contains('dark')));
    await page.locator('#card').screenshot({ path: '/tmp/embed-sources.png' });
    await page.close();

    page = await open('', [[MOOD, null]], 320);
    assert.equal(await page.textContent('h1'), 'Live data unavailable');
    assert.match(await page.textContent('#body'), /HTTP 503/);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'no sideways scrolling at 320 px');
    await page.close();
    const real = errors.filter(e => !/503/.test(e));
    assert.deepEqual(real, []);
    console.log('Embed UI checks passed');
  } finally {
    await browser.close();
    server.close();
  }
})().catch(e => { console.error(e); process.exit(1); });
