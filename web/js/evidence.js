// Evidence over several looks at one part. Port of partcam/evidence.py; tests/evidence_cases.json checks both.
const FLOOR = Math.log(3e-4), NONE = 0.5, MERGE = 0.9, LIKELY = 0.55;
const KNN_WEIGHT = 4, KNN_FROM = 0.85, SWAP_P = 0.6, SWAP_POST = 0.02, SWAP_LOOKS = 4, MOST_VIEWS = 10, LEAST_FRAMES = 3;
const EMPTY = 0.02; // most "nothing in frame" that "Likely" and "Sure" allow, when the pack does not say

export const dot = (a, b) => { let s = 0; for (let i = 0; i < a.length; i++) s += a[i] * b[i]; return s; };
const top = a => { let k = 0; for (let i = 1; i < a.length; i++) if (a[i] > a[k]) k = i; return k; };

export function softmax(z) {
  let m = -Infinity, s = 0;
  for (const v of z) if (v > m) m = v;
  const p = Array.from(z, v => Math.exp(v - m));
  for (const v of p) s += v;
  return p.map(v => v / s);
}

/** Of several crops of one picture keep the one with the most certain part. looks: [{z, e}] */
export function surest(looks) {
  let best = null, lone = 1;
  looks.forEach(({ z, e }, i) => {
    const p = softmax(z), n = p.pop(), m = p[top(p)];
    lone = Math.min(lone, n);
    if (!best || m > best.m) { const s = Math.max(p.reduce((a, b) => a + b, 0), 1e-9); best = { i, m, n, p: p.map(v => v / s), e }; }
  });
  best.none = lone > NONE;
  return best;
}

export class Evidence {
  /** parts: [{size, same, mirror, shape}], sure: {"1", "2", "3", "none"} */
  constructor(parts, sure) { this.parts = parts; this.sure = sure; this.shots = []; this.clear(); }

  clear() { this.views = []; this.none = 0; this.odd = []; this.length = 0; this.rejected = new Set(); this.skip = []; }

  /** Adds one picture. The result has .view when it was counted. */
  look(looks, camera = false) {
    const b = surest(looks);
    if (b.none) {
      this.none++;
      if (camera && this.none >= 3) this.clear();
      return b;
    }
    this.none = 0;
    if (camera && this.skip.length) {              // the part that was just confirmed is still there
      if (this.skip.some(e => dot(e, b.e) > MERGE)) { b.skipped = true; return b; }
      this.skip = [];
    }
    const lp = b.p.map(v => Math.max(Math.log(Math.max(v, 1e-30)), FLOOR)), no = Math.log(Math.max(b.n, 1e-9)), fresh = { e: b.e, lp, no, n: 1 };
    if (camera && this.views.length) {             // another part was put down without an empty frame between
      if (b.m > SWAP_P && this.posterior(false)[top(b.p)] < SWAP_POST) {
        this.odd.push(fresh);
        if (this.odd.length >= SWAP_LOOKS) { this.clear(); this.views = [fresh]; b.view = fresh; }
        return b;
      }
      this.odd = [];
    }
    let near = null, c = MERGE;
    for (const v of this.views) { const d = dot(v.e, b.e); if (d > c) { c = d; near = v; } }
    if (near) {                                    // the same side again: average, do not count twice
      near.n++;
      const k = Math.min(near.n, 6);
      near.lp = near.lp.map((v, i) => v + (lp[i] - v) / k);
      near.no += (no - near.no) / k;
    } else { this.views.push(fresh); if (this.views.length > MOST_VIEWS) this.views.shift(); }
    b.view = near || fresh;
    return b;
  }

  sum(length, confirmed) {
    const s = new Array(this.parts.length).fill(0);
    for (const v of this.views) {
      for (let i = 0; i < s.length; i++) s[i] += v.lp[i];
      if (confirmed) {
        const near = new Map();
        for (const q of this.shots) near.set(q.i, Math.max(near.has(q.i) ? near.get(q.i) : -1, dot(q.e, v.e)));
        for (const [i, d] of near) s[i] += KNN_WEIGHT * Math.max(0, (d - KNN_FROM) / (1 - KNN_FROM));
      }
    }
    if (length && this.length) this.parts.forEach((p, i) => { const g = 0.7 + 0.006 * p.size[0]; s[i] += Math.max(-12, -0.5 * ((p.size[0] - this.length) / g) ** 2); });
    for (const i of this.rejected) s[i] = -1e9;
    return s;
  }

  posterior(length = true) { return softmax(this.sum(length, true)); }
  twins(i) { return new Set([i, ...this.parts[i].same]); }

  /** null without a view, else {state: sure|likely|unsure, seen, top, p, gap, second, views, ask, order, post} */
  answer(camera = false) {
    const all = this.parts.length, n = this.views.length;
    if (!n || this.rejected.size >= all) return null;
    const post = this.posterior(), net = this.sum(true, false), order = post.map((_, i) => i).sort((a, b) => post[b] - post[a] || a - b);
    const first = order[0], same = this.twins(first);
    const second = order.find(i => !same.has(i) && !this.rejected.has(i)) ?? null;
    let p = 0, own = -Infinity, rest = -Infinity;
    for (let i = 0; i < all; i++) {
      if (same.has(i)) { p += post[i]; own = Math.max(own, net[i]); } else if (!this.rejected.has(i)) rest = Math.max(rest, net[i]);
    }
    const gap = rest > -Infinity ? (own - rest) / n : 0;
    // "nothing in frame" of the chosen crops, geometric mean over the views: a room or a stranger is no part of the set
    const seen = Math.exp(this.views.reduce((a, v) => a + v.no, 0) / n) <= (this.sure.none ?? EMPTY);
    const sure = seen && gap >= this.sure[String(Math.min(n, 3))] && !this.rejected.size && (!camera || this.views.reduce((a, v) => a + v.n, 0) >= LEAST_FRAMES);
    const state = sure ? 'sure' : seen && p > LIKELY ? 'likely' : 'unsure';
    let ask = [];
    if (!this.length && !sure) {                   // a picture has no scale, a ruler has
      ask = this.parts[first].shape.filter(i => !this.rejected.has(i) && post[i] > 0.02);
      if (!ask.length && second !== null && post[second] > 0.1) {
        const a = this.parts[first].size[0], b = this.parts[second].size[0];
        if (Math.abs(a - b) > Math.max(2, 0.08 * Math.max(a, b))) ask = [second];
      }
    }
    return { state, seen, top: first, p, gap, second, views: n, ask: ask.length ? [first, ...ask] : [], order, post };
  }

  reject() { const a = this.answer(); if (a) for (const i of this.twins(a.top)) this.rejected.add(i); }

  /** Remember up to four views of part i as examples and start over. Returns their embeddings. */
  confirm(i) {
    const e = this.views.slice(-4).map(v => v.e);
    for (const x of e) this.shots.push({ i, e: x });
    this.clear();
    this.skip = e;
    return e;
  }
}
