// Sets and confirmed parts, kept in this browser only.
let open = null;
const db = () => open ??= new Promise((yes, no) => {
  const r = indexedDB.open('partcam', 1);
  r.onupgradeneeded = () => { r.result.createObjectStore('packs', { keyPath: 'id' }); r.result.createObjectStore('found', { keyPath: 'id', autoIncrement: true }).createIndex('pack', 'pack'); };
  r.onsuccess = () => yes(r.result); r.onerror = () => { open = null; no(r.error); };
});
const run = async (store, mode, f) => { const t = (await db()).transaction(store, mode), r = f(t.objectStore(store)); return new Promise((yes, no) => { t.oncomplete = () => yes(r.result); t.onerror = t.onabort = () => no(t.error); }); };

export const packs = () => run('packs', 'readonly', s => s.getAll());
export const savePack = p => run('packs', 'readwrite', s => s.put(p));
export const removePack = id => run('packs', 'readwrite', s => s.delete(id));
export const found = pack => run('found', 'readonly', s => s.index('pack').getAll(pack));
export const saveFound = f => run('found', 'readwrite', s => s.add(f));
export const removeFound = id => run('found', 'readwrite', s => s.delete(id));
