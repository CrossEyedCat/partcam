// Keeps the whole site on the device, so that it works without a network after the first visit.
importScripts('files.js'); // VERSION and FILES, written by scripts/stamp_web.py
const NAME = 'partcam-' + VERSION;

self.addEventListener('install', e => e.waitUntil((async () => {
  const c = await caches.open(NAME);
  await c.addAll(FILES.map(f => new Request(f, { cache: 'reload' })));
  await self.skipWaiting();
})()));
self.addEventListener('activate', e => e.waitUntil((async () => {
  for (const k of await caches.keys()) if (k.startsWith('partcam-') && k !== NAME) await caches.delete(k);
  await self.clients.claim();
})()));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  e.respondWith((async () => {
    const c = await caches.open(NAME), home = e.request.mode === 'navigate';
    const r = await c.match(home ? './' : e.request, { ignoreSearch: true }) || await fetch(e.request);
    if (r.type === 'opaqueredirect' || !r.ok) return r;
    // these two headers allow several threads, which makes the network about three times faster
    const h = new Headers(r.headers);
    h.set('Cross-Origin-Opener-Policy', 'same-origin'); h.set('Cross-Origin-Embedder-Policy', 'require-corp'); h.set('Cross-Origin-Resource-Policy', 'same-origin');
    return new Response(r.body, { status: r.status, statusText: r.statusText, headers: h });
  })());
});
