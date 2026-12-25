// Just enough zip: read stored and deflated entries, write stored ones.
const table = new Uint32Array(256).map((_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n >>> 0; });
const crc = b => { let c = ~0; for (const v of b) c = table[(c ^ v) & 255] ^ (c >>> 8); return ~c >>> 0; };

/** Map of name -> async () => Uint8Array */
export function unzip(buffer) {
  const v = new DataView(buffer), u = new Uint8Array(buffer), out = new Map();
  let e = buffer.byteLength - 22;
  while (e >= 0 && v.getUint32(e, true) !== 0x06054b50) e--;
  if (e < 0) throw new Error('This is not a .partcam file');
  let p = v.getUint32(e + 16, true);
  for (let i = v.getUint16(e + 10, true); i--;) {
    if (v.getUint32(p, true) !== 0x02014b50) throw new Error('The file is damaged');
    const how = v.getUint16(p + 10, true), size = v.getUint32(p + 20, true), nl = v.getUint16(p + 28, true), at = v.getUint32(p + 42, true);
    const name = new TextDecoder().decode(u.subarray(p + 46, p + 46 + nl));
    p += 46 + nl + v.getUint16(p + 30, true) + v.getUint16(p + 32, true);
    out.set(name, async () => {
      const start = at + 30 + v.getUint16(at + 26, true) + v.getUint16(at + 28, true), raw = u.subarray(start, start + size);
      if (how === 0) return raw.slice();
      if (how !== 8) throw new Error('The file is packed in a way this page cannot read');
      return new Uint8Array(await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer());
    });
  }
  return out;
}

/** files: [[name, Uint8Array]] -> Blob */
export function zip(files) {
  const parts = [], dir = [];
  let at = 0;
  for (const [name, data] of files) {
    const n = new TextEncoder().encode(name), h = new DataView(new ArrayBuffer(30)), c = crc(data);
    h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x800, true); h.setUint16(12, 0x5a21, true);
    h.setUint32(14, c, true); h.setUint32(18, data.length, true); h.setUint32(22, data.length, true); h.setUint16(26, n.length, true);
    const d = new DataView(new ArrayBuffer(46));
    d.setUint32(0, 0x02014b50, true); d.setUint16(4, 20, true); d.setUint16(6, 20, true); d.setUint16(8, 0x800, true); d.setUint16(14, 0x5a21, true);
    d.setUint32(16, c, true); d.setUint32(20, data.length, true); d.setUint32(24, data.length, true); d.setUint16(28, n.length, true); d.setUint32(42, at, true);
    parts.push(h, n, data); dir.push(d, n);
    at += 30 + n.length + data.length;
  }
  const size = dir.reduce((s, x) => s + x.byteLength, 0), e = new DataView(new ArrayBuffer(22));
  e.setUint32(0, 0x06054b50, true); e.setUint16(8, files.length, true); e.setUint16(10, files.length, true); e.setUint32(12, size, true); e.setUint32(16, at, true);
  return new Blob([...parts, ...dir, e], { type: 'application/zip' });
}
