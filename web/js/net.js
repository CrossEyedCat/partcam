// The page's side of the worker.
let worker = null, last = 0;
const wait = new Map();

function call(msg, move = []) {
  if (!worker) {
    worker = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' });
    worker.onmessage = ({ data }) => { const w = wait.get(data.id); wait.delete(data.id); data.error ? w.no(new Error(data.error)) : w.yes(data.ok); };
    worker.onerror = e => { for (const w of wait.values()) w.no(new Error(e.message || 'The recogniser did not start')); wait.clear(); };
  }
  return new Promise((yes, no) => { const id = ++last; wait.set(id, { yes, no }); worker.postMessage({ ...msg, id }, move); });
}

export const load = (model, info) => call({ type: 'load', model, info }, [model.buffer]);
/** Network outputs [{z, e}] for square windows [x, y, side] of a picture. The bitmap is used up. */
export const look = (bitmap, windows) => call({ type: 'look', bitmap, windows }, [bitmap]);

/** Decode a photo the right way up, at most `most` pixels wide or high. */
export async function photo(blob, most = 1600) {
  const im = await createImageBitmap(blob, { imageOrientation: 'from-image' }), k = most / Math.max(im.width, im.height);
  if (k >= 1) return im;
  const small = await createImageBitmap(im, { resizeWidth: Math.round(im.width * k), resizeHeight: Math.round(im.height * k), resizeQuality: 'high' });
  im.close();
  return small;
}
