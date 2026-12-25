// Opens a .partcam file, see docs/PACK.md
import { unzip } from './zip.js';

export async function openPack(buffer) {
  const z = unzip(buffer);
  if (!z.has('pack.json')) throw new Error('This is not a .partcam file');
  const info = JSON.parse(new TextDecoder().decode(await z.get('pack.json')()));
  if (info.format !== 1) throw new Error('This set was made for a newer version of partcam');
  const n = info.parts?.length, ok = l => Array.isArray(l) && l.every(i => Number.isInteger(i) && i >= 0 && i < n);
  if (!(n > 1) || info.model?.none !== n || !z.has(info.model.file) || !info.parts.every(p => typeof p.name === 'string' && p.size?.length === 3 && ok(p.same) && ok(p.mirror) && ok(p.shape))) throw new Error('The file is damaged');
  const urls = [];
  return {
    info, parts: info.parts,
    model: () => z.get(info.model.file)(),
    /** Address of the picture of part i, made on first use. */
    async picture(i) {
      const f = z.get(info.parts[i].picture);
      return f ? urls[i] ??= URL.createObjectURL(new Blob([await f()], { type: 'image/webp' })) : '';
    },
    close() { for (const u of urls) if (u) URL.revokeObjectURL(u); }
  };
}
