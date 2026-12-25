// The site in a real Chrome: node --test tests/web/browser.test.mjs
// SHOTS=folder also writes a screenshot of every screen.
import test, { before, after } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync, mkdtempSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { chromium } from 'playwright-core';
import { serve } from './server.mjs';
import { zip, unzip } from '../../web/js/zip.js';

const web = new URL('../../web/', import.meta.url), tmp = mkdtempSync(path.join(os.tmpdir(), 'partcam-')), shots = process.env.SHOTS;
const photo = n => path.join(web.pathname.replace(/^\/(\w:)/, '$1'), 'sample/photos', n);
let server, browser;

/** The sample set under another name, with two parts marked as one shape in two sizes. `broken`: its network is noise. */
async function secondPack(broken = false) {
  const f = readFileSync(new URL('sample/thingiprint-80.partcam', web)), z = unzip(f.buffer.slice(f.byteOffset, f.byteOffset + f.length)), files = [];
  for (const [n, get] of z) {
    let b = await get();
    if (n === 'pack.json') {
      const j = JSON.parse(new TextDecoder().decode(b)), at = k => j.parts.findIndex(p => p.name === k), a = at('37966'), c = at('37969');
      j.name = 'Two sizes';
      Object.assign(j.parts[a], { mirror: [], shape: [c] }); Object.assign(j.parts[c], { mirror: [], shape: [a], size: [55, 42, 16], picture_mm: 58 });
      j.sure = { 1: 99, 2: 99, 3: 99 };
      b = new TextEncoder().encode(JSON.stringify(j));
    }
    if (n === 'model.onnx' && broken) b = b.slice(0, 5000);
    files.push([n, b]);
  }
  const p = path.join(tmp, broken ? 'broken.partcam' : 'two sizes.partcam');
  writeFileSync(p, Buffer.from(await zip(files).arrayBuffer()));
  return p;
}

before(async () => {
  server = await serve();
  // the fake camera shows the same part from three sides, over and over; Chrome wants an even picture size
  const video = path.join(tmp, 'camera.mjpeg'), channel = process.env.CHROME_CHANNEL || 'chrome';
  const helper = await chromium.launch({ channel, headless: true }), hp = await helper.newPage();
  const frames = [];
  for (const i of [1, 2, 3]) {
    const u = 'data:image/jpeg;base64,' + readFileSync(photo(`37384-${i}.jpg`)).toString('base64');
    const j = await hp.evaluate(async u => { const im = new Image(); im.src = u; await im.decode(); const c = document.createElement('canvas'); c.width = 1280; c.height = 720; const g = c.getContext('2d'); g.fillStyle = '#5b6480'; g.fillRect(0, 0, 1280, 720); g.drawImage(im, 280, 0, 720, 720); return c.toDataURL('image/jpeg', .92).split(',')[1]; }, u);
    frames.push(...Array(60).fill(Buffer.from(j, 'base64')));
  }
  await helper.close();
  writeFileSync(video, Buffer.concat(frames));
  browser = await chromium.launch({ channel, headless: true, args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', `--use-file-for-fake-video-capture=${video}`] });
});
after(async () => { await browser?.close(); server?.close(); });

async function open(size = { width: 1440, height: 900 }) {
  const c = await browser.newContext({ viewport: size, deviceScaleFactor: shots ? 2 : 1, permissions: ['camera'], acceptDownloads: true }), p = await c.newPage(), log = { foreign: [], errors: [] };
  c.on('request', r => { if (!/^(http:\/\/localhost|blob:|data:)/.test(r.url())) log.foreign.push(r.url()); });
  p.on('pageerror', e => log.errors.push(e.message));
  p.on('console', m => { if (m.type() === 'error') log.errors.push(m.text()); });
  await p.goto(server.url);
  await p.waitForSelector('html[data-ready]');
  return { c, p, log };
}
const answered = p => p.waitForFunction(() => /^(Sure|Likely|Not sure yet)/.test(document.querySelector('#live').textContent), null, { timeout: 90000 });
const shot = async (p, n) => { if (shots) { await p.evaluate(() => { document.querySelector('#toast').hidden = true; }); await p.waitForTimeout(400); await p.screenshot({ path: path.join(shots, n + '.jpg'), type: 'jpeg', quality: 86 }); } };
const chip = p => p.innerText('.chip');

test('photos, confirm, undo, export, reload', async () => {
  const { c, p, log } = await open();
  await shot(p, 'site-start');
  await p.setInputFiles('#files', [1, 2, 3].map(i => photo(`37304-${i}.jpg`)));
  await answered(p);
  await p.waitForFunction(() => document.querySelectorAll('.views button').length === 3);
  assert.equal(await p.innerText('#result h1'), '37304');
  assert.equal(await chip(p), 'Sure');
  await shot(p, 'site-scan-sure');
  await p.click('text=This is it');
  await p.waitForSelector('text=Confirmed');
  assert.ok(await p.isVisible('#frame.sure'));
  assert.match(await p.innerText('#found'), /1 of 80/);
  await p.click('text=Undo');
  await answered(p);
  assert.ok(await p.isHidden('#found'));
  await p.click('text=This is it');
  await p.waitForSelector('#found img');
  const [d] = await Promise.all([p.waitForEvent('download'), p.click('text=Save the confirmed photos')]);
  const b = readFileSync(await d.path()), z = unzip(b.buffer.slice(b.byteOffset, b.byteOffset + b.length));
  assert.ok(z.has('confirmed.json') && [...z.keys()].some(k => /^37304\/1-1\.jpg$/.test(k)));
  await p.reload(); await p.waitForSelector('html[data-ready]');
  assert.match(await p.innerText('#found'), /1 of 80/);
  assert.deepEqual(log, { foreign: [], errors: [] });
  await c.close();
});

test('likely answer, not this, choose the other part', async () => {
  const { c, p, log } = await open();
  await p.setInputFiles('#files', photo('37966-1.jpg'));
  await answered(p);
  const first = await p.innerText('.cand:first-child .n span'), second = await p.innerText('.cand:nth-child(2) .n span');
  assert.deepEqual([first, second].sort(), ['37966', '37969']);
  await shot(p, 'site-scan-likely');
  await p.click('.cand:nth-child(2)');
  assert.equal(await chip(p), 'Your choice');
  await p.click('.cand:nth-child(1)');
  await p.click('text=Not this');
  await p.waitForFunction(f => document.querySelector('.cand .n span').textContent !== f, first);
  assert.equal(await p.innerText('.cand:first-child .n span'), second);
  assert.notEqual(await chip(p), 'Sure');
  assert.deepEqual(log, { foreign: [], errors: [] });
  await c.close();
});

test('open a second set, length question, remove the set', async () => {
  const { c, p, log } = await open();
  await p.click('nav a[data-page=sets]');
  await shot(p, 'site-set');
  await p.setInputFiles('#packfile', await secondPack());
  await p.waitForFunction(() => document.querySelector('#title').textContent === 'Two sizes');
  await p.fill('#q', '3796');
  assert.match(await p.innerText('#count'), /of 80 parts/);
  await p.click('nav a[data-page=scan]');
  await p.setInputFiles('#files', photo('37966-1.jpg'));
  await answered(p);
  await p.click('text=Measure it');
  await shot(p, 'site-length');
  assert.match(await p.innerText('#result'), /same shape/);
  await p.fill('#mm', '54,6');
  assert.equal(await p.innerText('#sizeok'), 'It is 37969');
  await p.fill('#mm', '71');
  assert.equal(await p.innerText('#sizeok'), 'Use 71 mm');
  await p.click('#sizeok');
  await p.click('text=Forget 71 mm');
  await p.click('text=Measure it');
  await p.click('.sizes button >> nth=0');
  await p.click('#sizeok');
  await p.waitForSelector('text=Confirmed');
  p.on('dialog', d => d.accept());
  await p.click('nav a[data-page=sets]');
  await p.click('[aria-label="Remove Two sizes"]');
  await p.waitForFunction(() => document.querySelector('#title').textContent === 'ThingiPrint 80');
  await p.setInputFiles('#packfile', photo('37966-1.jpg'));
  await p.waitForSelector('text=This is not a .partcam file');
  assert.deepEqual(log, { foreign: [], errors: [] });
  await c.close();
});

test('a set with a broken network is refused, the old one goes on', async () => {
  const { c, p, log } = await open();
  await p.click('nav a[data-page=sets]');
  await p.setInputFiles('#packfile', await secondPack(true));
  await p.waitForSelector('text=The file is damaged');
  assert.equal(await p.innerText('#title'), 'ThingiPrint 80');
  assert.equal(await p.locator('[aria-label="Remove Two sizes"]').count(), 0);
  await p.click('nav a[data-page=scan]');
  await p.setInputFiles('#files', photo('37384-1.jpg'));
  await answered(p);
  assert.match(await p.innerText('#result'), /37384/);
  assert.deepEqual(log.foreign, []);
  await c.close();
});

test('camera', async () => {
  const { c, p, log } = await open({ width: 412, height: 892 });
  await shot(p, 'site-phone-start');
  await p.click('text=Start the camera');
  await p.waitForFunction(() => document.querySelector('.chip')?.textContent === 'Sure', null, { timeout: 40000 });
  assert.equal(await p.innerText('#result h1'), '37384');
  assert.ok(await p.isVisible('#frame.sure'));
  await shot(p, 'site-phone-camera');
  await p.click('text=This is it');
  await p.waitForSelector('text=Next part');
  await p.click('nav a[data-page=sets]');
  await shot(p, 'site-phone-set');
  await p.waitForFunction(() => document.querySelector('#video').srcObject === null, null, { timeout: 5000 }); // the camera is off on the other page
  assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'no sideways scrolling');
  assert.deepEqual(log, { foreign: [], errors: [] });
  await c.close();
});

test('works offline after the first visit', async () => {
  const { c, p } = await open();
  await p.evaluate(() => navigator.serviceWorker.ready);
  await p.waitForFunction(() => navigator.serviceWorker.controller);
  await c.setOffline(true);
  server.close();
  await p.reload(); await p.waitForSelector('html[data-ready]');
  assert.equal(await p.evaluate(() => crossOriginIsolated), true);
  await p.click('.tries button >> nth=1');
  await answered(p);
  assert.equal(await p.innerText('.cand:first-child .n span'), '37743');
  await c.close();
  server = await serve();
});

test('small phones: nothing covers the start text', async () => {
  for (const [width, height] of [[390, 844], [320, 568]]) {
    const { c, p } = await open({ width, height });
    const r = await p.evaluate(() => {
      const box = e => e.getBoundingClientRect(), S = box(document.querySelector('#stage')), top = box(document.querySelector('#setname')).bottom;
      return { side: document.documentElement.scrollWidth <= innerWidth, top, all: [...document.querySelectorAll('#start h2, #start p, #start button')].map(e => { const b = box(e); return [b.top - top, S.bottom - 28 - b.bottom, b.left, innerWidth - b.right].every(v => v >= 0); }) };
    });
    assert.ok(r.side); assert.ok(r.all.length >= 9 && r.all.every(Boolean), `${width}: ${JSON.stringify(r)}`);
    if (width === 320) await shot(p, 'site-phone-small');
    await c.close();
  }
});

test('the first visit loads every file once', async () => {
  const s = await serve(), c = await browser.newContext(), p = await c.newPage();
  await p.goto(s.url); await p.waitForSelector('html[data-ready]');
  await p.evaluate(() => navigator.serviceWorker.ready);
  await p.waitForFunction(async () => (await (await caches.open('partcam-big')).keys()).length === 2);
  const twice = Object.entries(s.sent).filter(([f, n]) => n > 1 && f !== '/index.html');
  assert.deepEqual(twice, []);
  assert.ok(s.sent['/sample/thingiprint-80.partcam'] === 1 && s.sent['/vendor/ort/ort-wasm-simd-threaded.wasm'] === 1);
  await c.close(); s.close();
});
