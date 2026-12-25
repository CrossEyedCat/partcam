// node --test tests/web/unit.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { Evidence } from '../../web/js/evidence.js';
import { crop, zooms, places } from '../../web/js/crop.js';
import { zip, unzip } from '../../web/js/zip.js';
import { openPack } from '../../web/js/pack.js';

const C = JSON.parse(readFileSync(new URL('../evidence_cases.json', import.meta.url)));

C.cases.forEach((c, k) => test(`evidence case ${k}`, () => {
  const E = new Evidence(C.parts, C.sure);
  c.steps.forEach(([what, v], i) => {
    if (what === 'look') E.look(v.map(([z, e]) => ({ z, e })), c.camera);
    else if (what === 'length') E.length = v;
    else if (what === 'reject') E.reject();
    else E.confirm(v);
    const a = E.answer(c.camera), w = c.expect[i];
    if (!w) return assert.equal(a, null);
    for (const q of ['state', 'seen', 'top', 'second', 'views', 'ask']) assert.deepEqual(a[q], w[q], `step ${i} ${q}`);
    assert.ok(Math.abs(a.p - w.p) < 1e-5 && Math.abs(a.gap - w.gap) < 1e-5);
  });
}));

test('crops and windows', () => {
  const { w, h, rgb } = C.picture, rgba = new Uint8ClampedArray(w * h * 4).fill(255);
  for (let i = 0; i < w * h; i++) for (let k = 0; k < 3; k++) rgba[i * 4 + k] = rgb[i * 3 + k];
  for (const q of C.crops) assert.deepEqual([...crop(rgba, w, h, ...q.window, q.size)], q.expect);
  for (const q of C.windows) { assert.deepEqual(zooms(q.w, q.h, ...(q.at || [])), q.zooms); assert.deepEqual(places(q.w, q.h), q.places); }
});

test('zip round trip', async () => {
  const b = await zip([['a/ü.txt', new TextEncoder().encode('hello')], ['b', new Uint8Array(0)]]).arrayBuffer(), z = unzip(b);
  assert.deepEqual([...z.keys()], ['a/ü.txt', 'b']);
  assert.equal(new TextDecoder().decode(await z.get('a/ü.txt')()), 'hello');
});

test('sample pack opens, other files do not', async () => {
  const f = readFileSync(new URL('../../web/sample/thingiprint-80.partcam', import.meta.url)), p = await openPack(f.buffer.slice(f.byteOffset, f.byteOffset + f.length));
  assert.equal(p.parts.length, 80);
  assert.ok(p.parts.every(q => q.about.author && q.about.source && q.about.license && !/non-?commercial|gnu/i.test(q.about.license)));
  assert.ok((await p.model()).length > 5e6);
  await assert.rejects(openPack(new ArrayBuffer(100)), /not a .partcam/);
});
