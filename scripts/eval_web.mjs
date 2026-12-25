// Runs photos through the site's own code in Chrome and writes the network outputs of every photo.
//   node scripts/eval_web.mjs <list.json: [[path under folder, truth]]> <folder> <out.json> [tabs]
import { readFileSync, writeFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { serve } from '../tests/web/server.mjs';

const [list, folder, out, tabs = 2] = process.argv.slice(2), L = JSON.parse(readFileSync(list)), s = await serve(0, folder);
const b = await chromium.launch({ channel: 'chrome', headless: true }), R = Array(L.length);
let next = 0;
const c = await b.newContext();
{ const p = await c.newPage(); await p.goto(s.url); await p.evaluate(() => navigator.serviceWorker.ready); await p.waitForFunction(() => navigator.serviceWorker.controller); await p.close(); }
await Promise.all(Array.from({ length: +tabs }, async () => {
  const p = await c.newPage(); await p.goto(s.url); await p.waitForSelector('html[data-ready]');
  const info = await p.evaluate(async () => {
    const [{ openPack }, net, photo] = await Promise.all([import('./js/pack.js'), import('./js/net.js'), import('./js/photo.js')]);
    const k = await openPack(await (await fetch('sample/thingiprint-80.partcam')).arrayBuffer());
    const { threads } = await net.load(await k.model(), { ...k.info.model, parts: k.parts.length });
    window.one = async u => {
      const f = await (await fetch(u)).blob(), t = performance.now(), im = await net.photo(f), r = await photo.analyse(im), ms = performance.now() - t;
      im.close();
      return { ms, windows: r.windows, z: r.looks.map(x => Array.from(x.z)), e: r.looks.map(x => Array.from(x.e)) };
    };
    return { threads, isolated: crossOriginIsolated, agent: navigator.userAgent.match(/Chrome\/\d+/)[0] };
  });
  console.log(info);
  while (next < L.length) { const i = next++; R[i] = await p.evaluate(u => window.one(u), 'photos/' + L[i][0]); }
}));
writeFileSync(out, JSON.stringify(R));
const ms = R.map(r => r.ms).sort((x, y) => x - y);
console.log(L.length, 'photos, ms per photo: median', ms[ms.length >> 1].toFixed(0), 'p90', ms[ms.length * .9 | 0].toFixed(0));
await b.close(); s.close();
