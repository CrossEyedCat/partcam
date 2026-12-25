// Square crops of a picture for the network. Same arithmetic as partcam/crop.py; tests/evidence_cases.json checks it.
export const ZOOM = [1, 0.72, 0.5, 0.34];
const FILL = 128;

const cache = new Map();
/** Which source pixels, with what share, make up every output pixel: area average down, linear up. */
function weights(s, size) {
  const key = s * 4096 + size;
  let r = cache.get(key);
  if (r) return r;
  const k = s / size, at = new Int32Array(size + 1), first = new Int32Array(size), w = [];
  for (let o = 0; o < size; o++) {
    const row = [];
    if (k >= 1) {
      const a = o * k, b = (o + 1) * k, end = Math.min(s, Math.ceil(b));
      first[o] = Math.floor(a);
      for (let i = first[o]; i < end; i++) row.push(Math.min(b, i + 1) - Math.max(a, i));
    } else {
      const c = Math.min(Math.max((o + 0.5) * k - 0.5, 0), s - 1);
      first[o] = Math.floor(c);
      row.push(1 - (c - first[o]));
      if (c > first[o]) row.push(c - first[o]);
    }
    const sum = row.reduce((x, y) => x + y, 0);
    for (const v of row) w.push(v / sum);
    at[o + 1] = w.length;
  }
  r = { at, first, w: Float64Array.from(w) };
  if (cache.size > 64) cache.clear();
  cache.set(key, r);
  return r;
}

/** rgba of a w x h picture -> size x size x 3 bytes. (x, y) is the corner, s the side; outside the picture is grey. */
export function crop(rgba, w, h, x, y, s, size) {
  const { at, first, w: W } = weights(s, size);
  const mid = new Float64Array(s * size * 3);
  for (let r = 0; r < s; r++) {
    const sy = y + r, inside = sy >= 0 && sy < h;
    for (let o = 0; o < size; o++) {
      let R = 0, G = 0, B = 0;
      for (let j = at[o], sx = x + first[o]; j < at[o + 1]; j++, sx++) {
        const v = W[j];
        if (inside && sx >= 0 && sx < w) {
          const p = (sy * w + sx) * 4;
          R += v * rgba[p]; G += v * rgba[p + 1]; B += v * rgba[p + 2];
        } else { R += v * FILL; G += v * FILL; B += v * FILL; }
      }
      const q = (r * size + o) * 3;
      mid[q] = R; mid[q + 1] = G; mid[q + 2] = B;
    }
  }
  const out = new Uint8Array(size * size * 3), row = new Float64Array(size * 3);
  for (let o = 0; o < size; o++) {
    row.fill(0);
    for (let j = at[o], r = first[o]; j < at[o + 1]; j++, r++) {
      const v = W[j], base = r * size * 3;
      for (let i = 0; i < row.length; i++) row[i] += v * mid[base + i];
    }
    for (let i = 0; i < row.length; i++) out[o * size * 3 + i] = Math.max(0, Math.min(255, Math.floor(row[i] + 0.5)));
  }
  return out;
}

/** The four square windows [x, y, side] around a point; by default the middle and the whole short side. */
export function zooms(w, h, cx, cy, side) {
  side = side || Math.min(w, h);
  return ZOOM.map(z => {
    const s = Math.max(8, Math.trunc(side * z));
    return [cx == null ? Math.floor((w - s) / 2) : Math.floor(cx - s / 2), cy == null ? Math.floor((h - s) / 2) : Math.floor(cy - s / 2), s];
  });
}

/** Windows to look for a part that is not in the middle: four sizes, each moved by half its side. */
export function places(w, h) {
  const m = Math.min(w, h), out = [];
  for (const f of [1, 0.7, 0.5, 0.35]) {
    const s = Math.trunc(m * f), n = d => Math.ceil((d - s) / (s * 0.5)) + 1, nx = n(w), ny = n(h);
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
      out.push([nx > 1 ? Math.floor((w - s) * i / (nx - 1) + 0.5) : Math.floor((w - s) / 2), ny > 1 ? Math.floor((h - s) * j / (ny - 1) + 0.5) : Math.floor((h - s) / 2), s]);
    }
  }
  return out;
}
