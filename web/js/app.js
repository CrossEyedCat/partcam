// The page: camera and photos on one side, the answer on the other, and the list of sets.
import { Evidence } from './evidence.js';
import { zooms } from './crop.js';
import { analyse } from './photo.js';
import { openPack } from './pack.js';
import { zip } from './zip.js';
import * as net from './net.js';
import * as store from './store.js';

const SAMPLE = 'sample/thingiprint-80.partcam', SLOTS = 3;
const $ = id => document.getElementById(id);
/** h('b', {class: 'x', onclick}, 'text', node): builds nodes, text is never read as HTML */
function h(tag, props, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) if (v != null && v !== false) k.startsWith('on') ? e[k] = v : e.setAttribute(k, v === true ? '' : v);
  e.append(...kids.flat().filter(k => k != null && k !== false));
  return e;
}
function icon(name) {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), u = document.createElementNS('http://www.w3.org/2000/svg', 'use');
  u.setAttribute('href', 'icons/ui.svg#' + name); s.setAttribute('aria-hidden', 'true'); s.append(u);
  return s;
}
const mm = v => String(Math.round(v * 10) / 10), size = p => p.size.map(v => v < 9.95 ? mm(v) : String(Math.round(v))).join(' × ');
const WORDS = ['No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten'], word = n => WORDS[n] || String(n);

let pack = null, packId = '', E = null, found = [], sets = [], ready = null;
let mode = '', stream = null, track = null, busy = false, zoom = 0, beat = 0, run = 0;
let photos = [], shown = 0;            // photo mode: [{bitmap, looks, windows, b}]
let chosen = null, asking = null, typed = '', confirmed = null, seen = null;

let toastTimer = 0;
function toast(text) { const t = $('toast'); t.textContent = text; t.hidden = false; clearTimeout(toastTimer); toastTimer = setTimeout(() => { t.hidden = true; }, 5000); }

/* ---------- sets ---------- */
async function idOf(buffer) {
  const d = new Uint8Array(await crypto.subtle.digest('SHA-256', buffer));
  return Array.from(d.slice(0, 8), v => v.toString(16).padStart(2, '0')).join('');
}
async function addPack(blob, keep = true) {
  const buffer = await blob.arrayBuffer(), p = await openPack(buffer), id = await idOf(buffer), loaded = net.load(await p.model(), conf(p));
  await loaded.catch(() => { p.close(); throw new Error('The file is damaged'); }); // the old network stays until the new one works
  if (keep) { await store.savePack({ id, name: p.info.name, count: p.parts.length, time: Date.now(), blob: new Blob([buffer]) }); sets = await store.packs(); }
  await use(id, p, loaded);
}
const conf = p => ({ ...p.info.model, parts: p.parts.length });
async function use(id, p, loaded = null) {
  close(); pack?.close();
  pack = p; packId = id; E = new Evidence(p.parts, p.info.sure);
  try { localStorage.set = id; } catch { /* private mode */ }
  try { found = await store.found(id); } catch { found = []; }
  for (const f of found) for (const e of f.views) E.shots.push({ i: f.part, e });
  ready = loaded; boot().catch(() => {});
  $('setname').firstElementChild.textContent = p.info.name;
  drawSets(); drawFound(); draw();
}
function boot() {
  const p = pack;
  return ready ??= (async () => { await net.load(await p.model(), conf(p)); })().catch(e => { ready = null; toast('The recogniser did not start: ' + e.message); throw e; });
}
async function openFile(f) {
  try { await addPack(f); toast(`${pack.info.name} is open`); location.hash = 'sets'; }
  catch (e) { toast(e.message || 'The file did not open'); }
}
async function switchTo(id) {
  try {
    const s = sets.find(x => x.id === id);
    if (s) await use(id, await openPack(await s.blob.arrayBuffer()));
    else await addPack(await sample(), false);
  } catch (e) { toast(e.message); }
}
const sample = async () => { const r = await fetch(SAMPLE); if (!r.ok) throw new Error('The sample set did not load'); return r.blob(); };

function pictureOf(i, alt = '') { const im = h('img', { alt, loading: 'lazy' }), p = pack; p.picture(i).then(u => { if (u) im.src = u; }); return im; }
const web = u => /^https?:\/\//.test(u || '') ? u : null;
function note(p) {
  const names = l => l.map(i => pack.parts[i].name).join(', ');
  if (p.mirror.length) return ['Has a mirrored twin', names(p.mirror)];
  if (p.shape.length) return ['Same shape, other size', names(p.shape)];
  if (p.same.length) return ['Same as', names(p.same)];
  return null;
}
function drawSets() {
  const q = $('q').value.trim().toLowerCase(), P = pack.parts;
  const hit = P.map((_, i) => i).filter(i => !q || (P[i].name + ' ' + (P[i].about?.title || '')).toLowerCase().includes(q));
  $('title').textContent = pack.info.name;
  $('count').textContent = q ? `${hit.length} of ${P.length} parts` : `${P.length} parts, ready offline`;
  $('rows').replaceChildren(...hit.map(i => {
    const p = P[i], a = p.about, n = note(p), check = [...(p.copies > 1 ? [`${p.copies} loose copies, learned as one`] : []), ...(p.check || []).filter(c => !/loose copies/.test(c)).map(c => c === 'open mesh' ? 'Open mesh, still usable' : c)];
    const by = a && h('small', {}, a.title && web(a.source) ? h('a', { href: a.source, target: '_blank', rel: 'noopener' }, a.title) : a.title, a.author ? ` by ${a.author}` : '', a.license ? ', ' : '', a.license && (web(a.license_url) ? h('a', { href: a.license_url, target: '_blank', rel: 'noopener' }, short(a.license)) : short(a.license)));
    return h('div', { class: 'tr', role: 'row' },
      h('div', { class: 'part', role: 'cell' }, pictureOf(i), h('div', {}, h('b', {}, p.name), by)),
      h('div', { role: 'cell' }, size(p)), h('div', { role: 'cell', class: p.copies > 1 ? '' : 'one' }, String(p.copies)),
      h('div', { role: 'cell', class: n || check.length ? '' : 'ready' }, n && h('span', { class: 'note', title: n[1] }, n[0]), n && check.length ? h('br') : null, check.join('. ') || (n ? '' : 'Ready')));
  }));
  $('credit').textContent = pack.info.note || '';
  const known = sets.some(s => s.id === packId), card = (id, name, sub, on, kill) => h('div', { class: 'set' + (on ? ' on' : '') }, h('button', { type: 'button', 'aria-pressed': String(on), onclick: () => on || switchTo(id) }, h('b', {}, name), h('span', {}, sub)), kill && h('button', { type: 'button', 'aria-label': 'Remove ' + name, onclick: kill }, icon('close')));
  $('list').replaceChildren(...sets.map(s => card(s.id, s.name, `${s.count} parts`, s.id === packId, async () => {
    if (!confirm(`Remove ${s.name} from this browser? The file itself is not touched.`)) return;
    await store.removePack(s.id); sets = await store.packs();
    if (s.id === packId) await switchTo(''); else drawSets();
  })), card('', 'ThingiPrint 80', 'Sample, 80 parts', !known, null));
}
function short(l) {
  const t = l.toLowerCase();
  if (/public domain|cc0/.test(t)) return 'public domain';
  if (/share ?alike|by-sa/.test(t)) return 'CC BY-SA';
  return /attribution|cc by/.test(t) ? 'CC BY' : l;
}

/* ---------- pictures ---------- */
const canRun = () => pack && E;
function close() {
  run++; mode = ''; track = null; stream?.getTracks().forEach(t => t.stop()); stream = null; $('video').srcObject = null;
  for (const p of photos) p.bitmap.close();
  photos = []; shown = 0; fresh();
}
function fresh() { E?.clear(); chosen = asking = confirmed = seen = null; typed = ''; zoom = 0; beat = 0; }

async function camera() {
  close();
  const me = run;
  if (!navigator.mediaDevices?.getUserMedia) return refuse('The camera needs a page address that starts with https. Photos work everywhere.');
  let s;
  try { s = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: 'environment', width: { ideal: 1920 }, height: { ideal: 1080 } } }); }
  catch (e) { return refuse(e.name === 'NotFoundError' ? 'There is no camera here. Use a photo instead.' : 'The camera is blocked. Allow it for this page, or use a photo.'); }
  if (me !== run) { s.getTracks().forEach(t => t.stop()); return; }
  stream = s; mode = 'camera'; track = stream.getVideoTracks()[0];
  $('video').srcObject = stream; await $('video').play().catch(() => {});
  draw(); say('Starting');
  try { await boot(); } catch { return; }
  while (me === run) { await frame(me); await new Promise(r => setTimeout(r, 120)); }
}
function refuse(text) { $('intro').textContent = text; mode = ''; draw(); }

async function frame(me) {
  const v = $('video');
  if (busy || document.hidden || !v.videoWidth || confirmed || asking) return;
  busy = true;
  try {
    // the middle square is enough, at most 1200 pixels
    const s = Math.min(v.videoWidth, v.videoHeight), k = Math.min(1200, s);
    const bm = await createImageBitmap(v, (v.videoWidth - s) >> 1, (v.videoHeight - s) >> 1, s, s, { resizeWidth: k, resizeHeight: k, resizeQuality: 'medium' });
    const all = !E.views.length || beat % 5 === 0, near = zoom + (beat % 2 ? 1 : -1), Z = zooms(k, k);
    const ix = all ? [0, 1, 2, 3] : [zoom, Z[near] ? near : zoom ? zoom - 1 : 1];
    beat++;
    const keep = await createImageBitmap(bm), looks = await net.look(bm, ix.map(i => Z[i]));
    if (me !== run || confirmed || asking) { keep.close(); return; }
    const had = E.views.length, b = E.look(looks, true), q = Z[ix[b.i]];
    zoom = ix[b.i];
    if (E.views.length < had) chosen = null;
    if (b.view && !b.view.pic) b.view.pic = snap(keep, q);
    keep.close();
    seen = b.none ? null : { x: q[0] / k, y: q[1] / k, s: q[2] / k };
    draw(b);
  } catch (e) { if (me === run) toast('This picture did not work: ' + e.message); } finally { busy = false; }
}
/** A small and a full square picture of what the network looked at. */
function snap(bm, [x, y, s]) {
  const cut = n => { const c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d'); g.fillStyle = '#808080'; g.fillRect(0, 0, n, n); g.imageSmoothingQuality = 'high'; g.drawImage(bm, x, y, s, s, 0, 0, n, n); return c; };
  return { url: cut(168).toDataURL('image/jpeg', .8), blob: new Promise(r => cut(Math.min(1024, s)).toBlob(r, 'image/jpeg', .9)) };
}

async function addPhotos(files) {
  files = [...files].filter(f => f && (!f.type || f.type.startsWith('image/')));
  if (!files.length || !canRun()) return;
  if (mode !== 'photo' || confirmed) { close(); mode = 'photo'; }
  const me = run;
  location.hash = 'scan';
  for (const f of files) {
    say(files.length > 1 ? 'Looking at the photos' : 'Looking at the photo');
    let bm;
    try { bm = await net.photo(f); } catch { toast('This file did not open as a photo. Try JPEG or PNG.'); continue; }
    if (me !== run) return bm.close();
    photos.push({ bitmap: bm, looks: null, windows: null, b: null }); shown = photos.length - 1;
    draw();
    try { await boot(); if (me !== run) return; const p = photos[photos.length - 1]; Object.assign(p, await analyse(p.bitmap)); } catch (e) { toast('This photo did not work: ' + e.message); }
    if (me !== run) return;
  }
  replay();
}
/** Photos can be looked at again at another place, so the evidence is always built from all of them. */
function replay() {
  const { length, rejected } = E;
  E.clear(); E.length = length; E.rejected = rejected;
  for (const p of photos) if (p.looks) { p.b = E.look(p.looks); const v = p.b.view; if (v && !v.pic) v.pic = snap(p.bitmap, p.windows[p.b.i]); }
  chosen = null; draw();
}
$('photo').onclick = async e => {
  const p = photos[shown];
  if (mode !== 'photo' || !p || busy || confirmed) return;
  const r = fit(p.bitmap.width, p.bitmap.height, false), x = (e.offsetX - r.x) / r.k, y = (e.offsetY - r.y) / r.k;
  if (x < 0 || y < 0 || x > p.bitmap.width || y > p.bitmap.height) return;
  busy = true; const me = run;
  try { await boot(); Object.assign(p, await analyse(p.bitmap, { x, y, side: Math.min(p.bitmap.width, p.bitmap.height) * .6 })); if (me === run) replay(); } catch (err) { toast(err.message); } finally { busy = false; }
};

/* ---------- drawing ---------- */
/** Where a w x h picture lies on the stage. */
function fit(w, H, cover) {
  const s = $('stage'), k = (cover ? Math.max : Math.min)(s.clientWidth / w, s.clientHeight / H);
  return { k, x: (s.clientWidth - w * k) / 2, y: (s.clientHeight - H * k) / 2 };
}
const say = t => { $('live').textContent = t; };

function draw(b) {
  if (!canRun()) return;
  const a = E.answer(mode === 'camera');
  drawStage(a, b); drawAnswer(a, b);
}
function drawStage(a) {
  $('start').hidden = !!mode; $('stage').classList.toggle('idle', !mode); $('video').hidden = mode !== 'camera'; $('photo').hidden = mode !== 'photo'; $('stop').hidden = !mode; $('more').hidden = !mode;
  $('more').lastElementChild.textContent = mode === 'photo' ? 'Add a photo' : 'Use a photo'; $('more').setAttribute('aria-label', $('more').lastElementChild.textContent);
  $('light').hidden = !(mode === 'camera' && track?.getCapabilities?.().torch);
  let box = null;
  if (mode === 'camera' && seen) {
    const v = $('video'), r = fit(v.videoWidth, v.videoHeight, true), s = Math.min(v.videoWidth, v.videoHeight);
    box = [r.x + ((v.videoWidth - s) / 2 + seen.x * s) * r.k, r.y + ((v.videoHeight - s) / 2 + seen.y * s) * r.k, seen.s * s * r.k];
  }
  const p = photos[shown];
  if (mode === 'photo' && p) {
    const c = $('photo'), d = Math.min(2, devicePixelRatio || 1), W = $('stage').clientWidth, H = $('stage').clientHeight, r = fit(p.bitmap.width, p.bitmap.height, false);
    c.width = W * d; c.height = H * d; c.setAttribute('aria-label', `Photo ${shown + 1}. Tap the part if the frame is in the wrong place.`);
    const g = c.getContext('2d'); g.scale(d, d); g.imageSmoothingQuality = 'high'; g.drawImage(p.bitmap, r.x, r.y, p.bitmap.width * r.k, p.bitmap.height * r.k);
    if (p.b && !p.b.none) { const [x, y, s] = p.windows[p.b.i]; box = [r.x + x * r.k, r.y + y * r.k, s * r.k]; }
  }
  const f = $('frame');
  f.hidden = !box;
  if (box) {
    const i = 5, W = $('stage').clientWidth, H = $('stage').clientHeight, x0 = Math.max(i, box[0]), y0 = Math.max(i, box[1]), x1 = Math.min(W - i, box[0] + box[2]), y1 = Math.min(H - i, box[1] + box[2]);
    f.className = confirmed ? 'sure' : a?.state || ''; Object.assign(f.style, { left: x0 + 'px', top: y0 + 'px', width: x1 - x0 + 'px', height: y1 - y0 + 'px' });
  }
  const tiles = [];
  if (mode === 'photo') photos.forEach((q, i) => tiles.push(h('button', { type: 'button', 'aria-label': `Show photo ${i + 1}`, 'aria-pressed': String(i === shown), onclick: () => { shown = i; draw(); } }, h('img', { alt: '', src: tiny(q) }))));
  if (mode === 'camera') E.views.forEach((v, i) => v.pic && tiles.push(h('button', { type: 'button', disabled: true, style: 'opacity:1', 'aria-label': `View ${i + 1}` }, h('img', { alt: '', src: v.pic.url }))));
  if (mode && !confirmed && a?.state !== 'sure') for (let i = tiles.length; i < SLOTS; i++) tiles.push(h('span', { 'aria-hidden': 'true' }, String(i + 1)));
  $('views').replaceChildren(...tiles);
}
function tiny(q) { if (!q.tiny) { const c = document.createElement('canvas'), s = Math.min(q.bitmap.width, q.bitmap.height); c.width = c.height = 168; c.getContext('2d').drawImage(q.bitmap, (q.bitmap.width - s) / 2, (q.bitmap.height - s) / 2, s, s, 0, 0, 168, 168); q.tiny = c.toDataURL('image/jpeg', .8); } return q.tiny; }

let last = '';
function block(state, chip, title, why, ...more) {
  const part = pack.parts.find(p => p.name === title);
  return [h('span', { class: 'chip ' + state }, state === 'sure' && icon('check'), chip), h('div', {}, h('h1', {}, title), part?.about?.title && h('p', { class: 'about' }, part.about.title), h('p', { class: 'why' }, why)), ...more];
}
function drawAnswer(a, b) {
  const R = $('result'), P = pack.parts;
  if (confirmed) {
    const p = P[confirmed.part];
    return show('c' + confirmed.id, () => block('sure', 'Confirmed', p.name, 'Saved on this device. These views help next time.', h('div', { class: 'acts' }, h('button', { class: 'ink', type: 'button', onclick: next }, mode === 'camera' ? 'Next part' : 'Another part'), h('button', { class: 'line', type: 'button', onclick: undo }, 'Undo'))), `Confirmed: ${p.name}`);
  }
  if (asking && a) return drawLength(a);
  if (!mode) return show('idle', () => [h('span', { class: 'chip' }, 'Ready'), h('div', {}, h('h1', {}, 'Show one part'), h('p', { class: 'why' }, `It is compared with the ${P.length} parts of ${pack.info.name}. Two or three sides make the answer safer.`))]);
  if (!a) {
    if (E.rejected.size) return show('none left', () => block('', 'Not sure yet', 'No part left', 'You ruled out every part of this set.', again()));
    const p = photos[shown], none = mode === 'photo' ? p?.b?.none : b?.none;
    if (E.skip.length && mode === 'camera') return show('next', () => block('', 'Ready', 'Next part', 'Put another part in front of the camera.'));
    return show('wait' + none + mode, () => none ? block('', 'No part seen', mode === 'photo' ? 'Tap the part' : 'Move closer', mode === 'photo' ? 'Tap the place in the photo where the part is.' : 'One part should fill about half of the picture.') : block('', 'Looking', mode === 'photo' ? 'One moment' : 'Hold it in the middle', 'The network runs on this device.'));
  }
  const pick = chosen ?? a.top, p = P[pick], same = [...E.twins(a.top)], many = a.order.filter(i => a.post[i] > .1 && !E.rejected.has(i)).length;
  const own = chosen !== null && !same.includes(chosen), state = own ? '' : a.state === 'unsure' ? '' : a.state;
  const counted = photos.filter(q => q.b && !q.b.none).length;
  const sides = a.views === 1 ? (mode === 'photo' && counted > 1 ? `${word(counted)} photos of one side agree` : 'One clear view') : `${word(a.views)} views agree`;
  const chip = own ? 'Your choice' : { sure: 'Sure', likely: 'Likely', unsure: 'Not sure yet' }[a.state];
  const title = own || a.state !== 'unsure' ? p.name : !a.seen ? 'Show it closer' : mode === 'photo' ? 'Show another side' : 'Turn it a little';
  const fits = many > 1 ? `${word(many)} parts still fit` : 'No part fits well';
  const why = own ? `${size(p)} mm` : a.state === 'sure' ? `${size(p)} mm. ${sides}` : a.state === 'likely' ? `${size(p)} mm. ${E.rejected.size ? 'Check the picture' : 'One more side will settle it'}` : !a.seen ? 'It may not be a part of this set' : mode === 'photo' ? `${fits}. Add a photo from another side` : `${fits} this view`;
  const cands = [a.top, a.second].filter(i => i !== null), alike = same.filter(i => i !== a.top);
  const tag = i => i === a.top ? (alike.length ? 'Same as ' + alike.map(k => P[k].name).join(', ') : '') : P[a.top].mirror.includes(i) ? 'Mirrored twin' : P[a.top].shape.includes(i) ? 'Other size' : '';
  const key = ['a', chip, title, why, pick, cands, E.length, a.ask, mode].join('|');
  show(key, () => block(state, chip, title, why,
    h('div', { class: 'cands' }, cands.map(i => h('button', { class: 'cand', type: 'button', 'aria-pressed': String(i === pick), onclick: () => { chosen = i; draw(); } }, pictureOf(i), h('span', {}, h('span', { class: 'n' }, h('span', {}, P[i].name), h('i', {}, tag(i))), P[i].about?.title && h('small', {}, P[i].about.title), h('span', { class: 'meter' }, h('i')))))),
    h('div', { class: 'acts' }, h('button', { class: 'ink', type: 'button', onclick: () => yes(chosen ?? E.answer(mode === 'camera').top) }, own || a.state !== 'unsure' ? 'This is it' : `It is ${p.name}`), h('button', { class: 'line', type: 'button', onclick: () => { E.reject(); chosen = null; draw(); } }, 'Not this')),
    h('div', { class: 'links' }, a.ask.length > 0 && h('button', { class: 'link', type: 'button', onclick: () => { asking = a.ask.slice(0, 2); chosen = asking[0]; typed = ''; draw(); } }, 'Measure it'), E.length > 0 && h('button', { class: 'link', type: 'button', onclick: () => { E.length = 0; draw(); } }, `Forget ${mm(E.length)} mm`), again())),
    a.state === 'unsure' && !own ? `${chip}. ${title}` : `${chip}: ${p.name}`);
  const pc = i => i === a.top ? a.p : a.post[i];
  R.querySelectorAll('.meter i').forEach((e, k) => { e.style.width = Math.round(pc(cands[k]) * 100) + '%'; });
}
const again = () => h('button', { class: 'link', type: 'button', onclick: () => { if (mode === 'photo') close(); else fresh(); draw(); } }, 'Start over');
function show(key, make, spoken) { if (key === last) return; last = key; $('result').replaceChildren(...make().filter(Boolean)); if (spoken) say(spoken); }

function drawLength() {
  const P = pack.parts, [x, y] = asking, same = P[x].shape.includes(y);
  const v = parseFloat(typed.replace(',', '.')), given = v > 0 && v < 2000;
  if (given) { const n = asking.reduce((m, i) => Math.abs(P[i].size[0] - v) < Math.abs(P[m].size[0] - v) ? i : m); chosen = Math.abs(P[n].size[0] - v) <= 2 * (.7 + .006 * P[n].size[0]) ? n : null; }
  const span = Math.max(...asking.map(i => P[i].picture_mm)), tall = innerWidth <= 860 ? 92 : 110;
  const label = chosen !== null ? `It is ${P[chosen].name}` : given ? `Use ${mm(v)} mm` : 'Pick a size';
  show('len' + asking, () => [h('div', {}, h('h1', {}, 'How long is it?'), h('p', { class: 'why' }, (same ? 'Two parts have the same shape. ' : 'Two parts still fit. ') + 'Measure the longest side.')),
    h('div', { class: 'sizes' }, asking.map(i => { const im = pictureOf(i); im.style.width = im.style.height = Math.round(tall * P[i].picture_mm / span) + 'px'; return h('button', { type: 'button', 'data-i': i, onclick: () => { chosen = i; typed = ''; $('mm').value = ''; draw(); } }, h('span', { class: 'pic' }, im), h('b', {}, mm(P[i].size[0]) + ' mm'), h('small', {}, P[i].name)); })),
    h('label', { class: 'mm' }, h('span', {}, 'Or type what you measured'), h('input', { id: 'mm', inputmode: 'decimal', placeholder: 'mm', autocomplete: 'off', oninput: e => { typed = e.target.value; chosen = null; draw(); } })),
    h('div', { class: 'acts' }, h('button', { class: 'ink', type: 'button', id: 'sizeok', onclick: () => { const c = chosen, t = parseFloat(typed.replace(',', '.')); asking = null; if (c !== null) yes(c); else { E.length = t; draw(); } } }), h('button', { class: 'line', type: 'button', onclick: () => { asking = chosen = null; draw(); } }, 'Back'))], 'How long is it?');
  document.querySelectorAll('.sizes button').forEach(e => e.setAttribute('aria-pressed', String(+e.dataset.i === chosen)));
  $('sizeok').textContent = label; $('sizeok').disabled = chosen === null && !given;
}

/* ---------- confirmed parts ---------- */
async function yes(i) {
  const pics = E.views.slice(-4).map(v => v.pic?.blob).filter(Boolean), views = E.confirm(i).map(e => Float32Array.from(e));
  const rec = { pack: packId, part: i, name: pack.parts[i].name, time: Date.now(), views, photos: [] };
  confirmed = rec; chosen = asking = null; seen = null;
  rec.photos = (await Promise.all(pics)).filter(Boolean);
  try { rec.id = await store.saveFound(rec); } catch { toast('Saved for now only: this browser does not keep data'); }
  found.push(rec); draw(); drawFound();
}
async function forget(rec) {
  found = found.filter(f => f !== rec); E.shots = found.flatMap(f => f.views.map(e => ({ i: f.part, e })));
  if (rec.id != null) await store.removeFound(rec.id).catch(() => {});
  drawFound();
}
async function undo() { const r = confirmed; confirmed = null; E.skip = []; await forget(r); if (mode === 'photo') replay(); else draw(); }
function next() { confirmed = null; if (mode === 'photo') { close(); $('files').click(); } draw(); }
function drawFound() {
  const box = $('found'), kinds = [...new Set(found.map(f => f.part))], all = pack.parts.length;
  box.hidden = !found.length;
  if (!found.length) return;
  const slots = kinds.map(i => { const n = found.filter(f => f.part === i).length, name = pack.parts[i].name; return h('button', { type: 'button', title: `${name}. Tap to remove`, 'aria-label': `${name}, ${n} found. Remove`, onclick: () => { if (confirm(`Remove ${name} from the found parts, with its photos?`)) found.filter(f => f.part === i).reduce((p, f) => p.then(() => forget(f)), Promise.resolve()); } }, pictureOf(i), n > 1 && h('b', {}, '×' + n)); });
  while (slots.length < Math.min(all, 14)) slots.push(h('span'));
  box.replaceChildren(h('div', { class: 't' }, h('span', {}, `Found in ${pack.info.name}`), h('span', {}, `${kinds.length} of ${all}`)), h('div', { class: 'slots' }, slots), h('button', { class: 'link', type: 'button', onclick: save }, 'Save the confirmed photos'));
}
async function save() {
  const files = [], rows = [], clean = s => s.replace(/[\\/:*?"<>|]/g, '_');
  for (const [k, f] of found.entries()) {
    const names = [];
    for (const [j, b] of f.photos.entries()) { const n = `${clean(f.name)}/${k + 1}-${j + 1}.jpg`; names.push(n); files.push([n, new Uint8Array(await b.arrayBuffer())]); }
    rows.push({ part: f.name, time: new Date(f.time).toISOString(), photos: names });
  }
  files.unshift(['confirmed.json', new TextEncoder().encode(JSON.stringify({ set: pack.info.name, confirmed: rows }, null, 1))]);
  const a = h('a', { href: URL.createObjectURL(zip(files)), download: clean(pack.info.name) + ' photos.zip' });
  a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 60000);
}

/* ---------- wiring ---------- */
function route() {
  const p = location.hash === '#sets' ? 'sets' : 'scan';
  $('scan').hidden = p !== 'scan'; $('sets').hidden = p !== 'sets';
  document.querySelectorAll('nav a').forEach(a => a.dataset.page === p ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  if (p === 'sets' && mode === 'camera') { close(); }
  if (canRun()) draw();
}
addEventListener('hashchange', route); addEventListener('resize', () => { if (mode) draw(); });
$('camera').onclick = camera; $('stop').onclick = () => { close(); draw(); };
document.querySelectorAll('[data-photo]').forEach(b => { b.onclick = () => $('files').click(); });
$('files').onchange = e => { const f = [...e.target.files]; e.target.value = ''; addPhotos(f); };
$('open').onclick = $('open2').onclick = () => $('packfile').click();
$('packfile').onchange = e => { const f = e.target.files[0]; e.target.value = ''; if (f) openFile(f); };
$('q').oninput = drawSets;
$('light').onclick = async () => { const on = $('light').getAttribute('aria-pressed') !== 'true'; try { await track.applyConstraints({ advanced: [{ torch: on }] }); $('light').setAttribute('aria-pressed', String(on)); } catch { toast('The light did not turn on'); } };
$('phone').onclick = async () => {
  const url = location.href.split('#')[0], { default: qrcode } = await import('../vendor/qrcode.mjs'), q = qrcode(0, 'M');
  q.addData(url); q.make(); $('code').replaceChildren(h('img', { src: q.createDataURL(6, 12), alt: 'Code with the address of this page' })); $('link').textContent = url; $('qr').showModal();
};
$('qr').onclick = e => { if (e.target === $('qr') || e.target.closest('[data-close]')) $('qr').close(); };
const take = l => { const f = [...l], p = f.find(x => /\.partcam$/i.test(x.name)); if (p) openFile(p); else addPhotos(f); };
addEventListener('dragover', e => e.preventDefault());
addEventListener('drop', e => { e.preventDefault(); take(e.dataTransfer.files); });
addEventListener('paste', e => { if (e.clipboardData.files.length) take(e.clipboardData.files); });
document.addEventListener('visibilitychange', () => { if (!document.hidden && mode === 'camera' && track?.readyState === 'ended') camera(); });

async function tries() {
  const d = await (await fetch('sample/photos/photos.json')).json();
  $('try').querySelector('.tries').replaceChildren(...d.sets.map((s, i) => h('button', { type: 'button', 'aria-label': `Try part ${i + 1}`, onclick: async () => {
    const f = await Promise.all(s.files.map(async n => new File([await (await fetch('sample/photos/' + n)).blob()], n, { type: 'image/jpeg' })));
    addPhotos(f);
  } }, h('img', { alt: '', src: 'sample/photos/' + s.files[0] }))));
  const c = d.credit.split(', CC BY 4.0');
  $('try').append(h('p', { class: 'credit', style: 'font-size:13px;margin-top:10px' }, h('a', { href: d.source, target: '_blank', rel: 'noopener' }, c[0]), ', ', h('a', { href: d.license, target: '_blank', rel: 'noopener' }, 'CC BY 4.0'), c[1] || ''));
}

route();
/** The offline copy starts first, so that it can keep the large files as they are loaded. Without it the page works too. */
async function offline() {
  const s = navigator.serviceWorker;
  if (!s || !isSecureContext) return;
  const mine = s.controller || new Promise(y => s.addEventListener('controllerchange', y, { once: true }));
  await s.register('sw.js');
  await mine;
}
(async () => {
  await Promise.race([offline().catch(() => {}), new Promise(y => setTimeout(y, 6000))]);
  try { sets = await store.packs(); } catch { sets = []; }
  let want = ''; try { want = localStorage.set || ''; } catch { /* private mode */ }
  await switchTo(want);
  const own = () => { $('try').hidden = sets.some(s => s.id === packId); };
  await tries().catch(() => {}); own();
  new MutationObserver(own).observe($('list'), { childList: true });
  document.documentElement.dataset.ready = '1';
})();
