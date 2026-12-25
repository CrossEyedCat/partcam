// Runs the network away from the page, so that the camera picture stays smooth.
import * as ort from '../vendor/ort/ort.wasm.min.mjs';
import { crop } from './crop.js';

ort.env.wasm.wasmPaths = new URL('../vendor/ort/', import.meta.url).href;
ort.env.wasm.numThreads = self.crossOriginIsolated ? Math.max(1, Math.min(4, (navigator.hardwareConcurrency || 2) >> 1)) : 1;

let session = null, conf = null, canvas = null;

async function load({ model, info }) {
  const old = session, before = conf;
  let next = null;
  try {
    next = await ort.InferenceSession.create(model, { executionProviders: ['wasm'], graphOptimizationLevel: 'all' });
    session = next; conf = info;
    const [r] = await run([new Uint8Array(info.input ** 2 * 3)]);
    if (r.z.length !== info.parts + 1) throw new Error('The network does not fit the parts');
  } catch (e) {
    session = old; conf = before;
    if (next) await next.release();
    throw e;
  }
  if (old) await old.release();
  return { threads: ort.env.wasm.numThreads };
}

async function run(crops) {
  const n = conf.input, a = n * n, x = new Float32Array(crops.length * 3 * a);
  crops.forEach((c, k) => {
    for (let ch = 0; ch < 3; ch++) {
      const m = conf.mean[ch], s = conf.std[ch], o = (k * 3 + ch) * a;
      for (let i = 0; i < a; i++) x[o + i] = (c[i * 3 + ch] / 255 - m) / s;
    }
  });
  const r = await session.run({ image: new ort.Tensor('float32', x, [crops.length, 3, n, n]) });
  const cut = t => { const w = t.dims[1]; return crops.map((_, k) => t.data.slice(k * w, (k + 1) * w)); };
  const z = cut(r.logits), e = cut(r.embedding);
  return z.map((v, i) => ({ z: v, e: e[i] }));
}

async function look({ bitmap, windows }) {
  const w = bitmap.width, h = bitmap.height;
  if (!canvas || canvas.width !== w || canvas.height !== h) canvas = new OffscreenCanvas(w, h);
  const g = canvas.getContext('2d', { willReadFrequently: true });
  g.drawImage(bitmap, 0, 0);
  bitmap.close();
  const d = g.getImageData(0, 0, w, h).data, out = [];
  for (let i = 0; i < windows.length; i += 4) out.push(...await run(windows.slice(i, i + 4).map(q => crop(d, w, h, ...q, conf.input))));
  return out;
}

let queue = Promise.resolve();
self.onmessage = ({ data }) => {
  queue = queue.then(async () => {
    try { self.postMessage({ id: data.id, ok: await (data.type === 'load' ? load : look)(data) }); }
    catch (e) { self.postMessage({ id: data.id, error: String(e?.message || e) }); }
  });
};
