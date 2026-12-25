// Keeps the whole site on the device, so that it works without a network after the first visit.
importScripts('files.js'); // VERSION, FILES and BIG {name: hash}, written by scripts/stamp_web.py
const NAME = 'partcam-' + VERSION, LARGE = 'partcam-big';
const key = f => `${new URL(f, registration.scope).pathname}?${BIG[f]}`;

self.addEventListener('install', e => e.waitUntil((async () => {
  const c = await caches.open(NAME);
  // no-cache: ask the server whether the browser's copy is current, load only what changed
  await c.addAll(FILES.map(f => new Request(f, { cache: 'no-cache' })));
  // The large files are kept when the page first asks for them, so nothing is loaded twice. An update replaces changed ones here.
  const big = await caches.open(LARGE), have = (await big.keys()).map(r => new URL(r.url));
  for (const f of Object.keys(BIG)) {
    const k = new URL(key(f), location.origin), old = have.filter(u => u.pathname === k.pathname);
    if (old.length && !old.some(u => u.search === k.search)) await keep(big, f, await fetch(f, { cache: 'no-cache' }));
  }
  await self.skipWaiting();
})()));
self.addEventListener('activate', e => e.waitUntil((async () => {
  for (const k of await caches.keys()) if (k.startsWith('partcam-') && k !== NAME && k !== LARGE) await caches.delete(k);
  const big = await caches.open(LARGE), now = new Set(Object.keys(BIG).map(f => new URL(key(f), location.origin).href));
  for (const r of await big.keys()) if (!now.has(r.url)) await big.delete(r);
  await self.clients.claim();
})()));
async function keep(big, f, r) { if (!r.ok) throw new Error(`${f}: ${r.status}`); await big.put(key(f), r); }

self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  let stored;
  e.respondWith((async () => {
    const f = Object.keys(BIG).find(f => new URL(f, registration.scope).pathname === u.pathname);
    let r;
    if (f) {
      const big = await caches.open(LARGE);
      r = await big.match(key(f));
      if (!r) { r = await fetch(f, { cache: 'no-cache' }); if (r.ok) stored = keep(big, f, r.clone()).catch(() => {}); }
    } else {
      const c = await caches.open(NAME);
      r = await c.match(e.request.mode === 'navigate' ? './' : e.request, { ignoreSearch: true }) || await fetch(e.request);
    }
    if (r.type === 'opaqueredirect' || !r.ok) return r;
    // these two headers allow several threads, which makes the network about three times faster
    const h = new Headers(r.headers);
    h.set('Cross-Origin-Opener-Policy', 'same-origin'); h.set('Cross-Origin-Embedder-Policy', 'require-corp'); h.set('Cross-Origin-Resource-Policy', 'same-origin');
    return new Response(r.body, { status: r.status, statusText: r.statusText, headers: h });
  })().finally(() => stored && e.waitUntil(stored)));
});
