// Static files for the tests: node tests/web/server.mjs [port] [folder at /photos/]
import http from 'node:http';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../../web/', import.meta.url));
const TYPES = { html: 'text/html', js: 'text/javascript', mjs: 'text/javascript', css: 'text/css', svg: 'image/svg+xml', png: 'image/png', jpg: 'image/jpeg', wasm: 'application/wasm', json: 'application/json', webmanifest: 'application/manifest+json', woff2: 'font/woff2' };
export function serve(port = 0, photos = null) {
  const sent = {}; // how often the content of each file went out
  const s = http.createServer(async (q, r) => {
    let p = decodeURIComponent(new URL(q.url, 'http://x').pathname);
    const base = photos && p.startsWith('/photos/') ? (p = p.slice(8), path.resolve(photos)) : root;
    if (p.endsWith('/')) p += 'index.html';
    const f = path.join(base, p);
    if (!f.startsWith(path.resolve(base))) { r.writeHead(403).end(); return; }
    try { const b = await readFile(f), etag = `"${createHash('md5').update(b).digest('hex')}"`, head = { etag, 'cache-control': 'max-age=600' }; if (q.headers['if-none-match'] === etag) { r.writeHead(304, head).end(); return; } sent[p] = (sent[p] || 0) + 1; r.writeHead(200, { ...head, 'content-type': TYPES[f.split('.').pop()] || 'application/octet-stream' }).end(b); } catch { r.writeHead(404).end(); }
  });
  return new Promise(yes => s.listen(port, '127.0.0.1', () => yes({ url: `http://localhost:${s.address().port}/`, sent, close: () => { s.close(); s.closeAllConnections(); } })));
}
if (process.argv[1] === fileURLToPath(import.meta.url)) console.log((await serve(+process.argv[2] || 8080, process.argv[3])).url);
