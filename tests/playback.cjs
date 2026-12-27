// Optional offline browser regression. No server, credentials or real model calls.
const assert = require('node:assert/strict');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require('playwright');

async function exercise(browser, width) {
  const page = await browser.newPage({
    viewport: {width, height: 860}, hasTouch: true, reducedMotion: 'reduce'
  });
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.context().setOffline(true);
  await page.clock.install({time: new Date('2026-01-01T00:00:00Z')});
  await page.clock.pauseAt(new Date('2026-01-01T00:00:01Z'));
  const source = process.argv[2] || path.join(__dirname, '../web/index.html');
  await page.goto(pathToFileURL(path.resolve(source)).href);
  const click = selector => page.locator(selector).dispatchEvent('click');
  const check = async (visible, step) => {
    assert.equal(await page.locator('.pk-sector[data-revealed=true]').count(), visible);
    assert.equal(await page.locator('#step').textContent(), step);
    for (const id of ['#download', '#textReport'])
      assert.equal(await page.locator(id).isDisabled(), visible !== 5);
  };

  await check(0, '1 / 8');
  await click('#play');
  await page.clock.runFor(9100);
  await check(1, '4 / 8');
  await click('.pk-sector[data-index="4"]');
  await page.clock.runFor(3500);
  await check(1, '4 / 8');
  assert.equal(await page.locator('#decision').textContent(), 'Karar bekleniyor');
  await click('#chart');
  await click('#en');
  await click('#mapEvents button:first-child');
  await check(0, '1 / 8');
  await click('#home');
  assert.equal(await page.locator('#decision').textContent(), 'Decision pending');
  await page.selectOption('#speed', '4');
  await click('#play');
  await page.clock.runFor(6100);
  await check(5, '8 / 8');
  await click('#chart');
  assert.equal(await page.locator('#mapEvents [aria-pressed=true]').count(), 0);
  await click('#mapEvents button:last-child');
  await check(0, '3 / 8');
  await click('#play');
  await page.clock.runFor(800);
  await check(1, '4 / 8');
  await click('#rewind');
  await page.clock.runFor(4000);
  await check(0, '1 / 8');
  await click('#dusuk');
  await click('#tr');
  await check(0, '1 / 6');
  assert.equal(await page.locator('#vessel').textContent(), 'MV Marmara Yıldızı');
  assert.deepEqual(errors, []);
  await page.close();
  console.log(width, 'playback OK');
}

(async () => {
  const browser = await chromium.launch(process.platform === 'win32' ? {channel: 'msedge'} : {});
  try {
    await Promise.all([360, 1366].map(width => exercise(browser, width)));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
