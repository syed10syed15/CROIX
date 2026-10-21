const DB_NAME = 'croix-device-context-v1';
const DB_VERSION = 1;
const STORE = 'chunks';
const SCOPE_KEY = 'croix-device-scope';
function currentScope(){ return localStorage.getItem(SCOPE_KEY) || 'default'; }

function openDb() {
  return new Promise((resolve, reject) => {
    if (!('indexedDB' in globalThis)) return resolve(null);
    const req = indexedDB.open(DB_NAME, DB_VERSION);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(STORE)) {
        const store = db.createObjectStore(STORE, { keyPath: 'id' });
        store.createIndex('conversationId', 'conversationId', { unique: false });
        store.createIndex('updatedAt', 'updatedAt', { unique: false });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

function terms(text = '') {
  return [...new Set(String(text).toLowerCase().match(/[\p{L}\p{N}_+#.-]{2,}/gu) || [])].slice(0, 180);
}

function hash(text = '') {
  let h = 2166136261;
  for (let i = 0; i < text.length; i += 1) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return (h >>> 0).toString(36);
}

function chunkText(text, size = 900, overlap = 120) {
  const src = String(text || '').trim();
  if (!src) return [];
  const out = [];
  let start = 0;
  while (start < src.length) {
    let end = Math.min(src.length, start + size);
    if (end < src.length) {
      const cut = Math.max(src.lastIndexOf('\n', end), src.lastIndexOf('. ', end));
      if (cut > start + size / 2) end = cut + 1;
    }
    const part = src.slice(start, end).trim();
    if (part) out.push(part);
    if (end >= src.length) break;
    start = Math.max(start + 1, end - overlap);
  }
  return out;
}

async function putMany(rows) {
  const owner = rows[0]?.scope;
  const db = await openDb();
  if (!db) return;
  await new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, 'readwrite');
    const store = tx.objectStore(STORE);
    rows.forEach((row) => store.put(row));
    const query=store.getAll();query.onsuccess=()=>{const mine=(query.result||[]).filter(r=>r.scope===owner).sort((a,b)=>b.updatedAt-a.updatedAt);mine.slice(10000).forEach(r=>store.delete(r.id))};
    tx.oncomplete = ()=>{db.close();resolve()};
    tx.onerror = () => reject(tx.error);
  });
}

export async function indexConversationMessages(conversationId, messages = []) {
  if (!conversationId) return;
  const rows = [];
  const now = Date.now();
  for (const msg of messages) {
    if (msg.streaming || !msg.text || !['user', 'xeno', 'assistant'].includes(msg.role)) continue;
    const normalizedRole = msg.role === 'xeno' ? 'assistant' : msg.role;
    chunkText(msg.text).forEach((text, ordinal) => {
      rows.push({
        id: `${currentScope()}:${conversationId}:${normalizedRole}:${hash(msg.text)}:${ordinal}`,
        scope: currentScope(),
        conversationId: Number(conversationId),
        role: normalizedRole,
        ordinal,
        text,
        terms: terms(text),
        updatedAt: now,
      });
    });
  }
  const learnerStatements=messages.filter(m=>m.role==='user'&&!m.streaming&&m.text).map(m=>m.text.trim().split(/[.!?]\s/)[0]).filter(Boolean);
  if(learnerStatements.length>8){const text='Extractive index of learner statements (not verified facts): '+[...new Set(learnerStatements)].slice(-16).join(' • ').slice(0,1800);rows.push({id:`${currentScope()}:${conversationId}:summary`,scope:currentScope(),conversationId:Number(conversationId),role:'user',kind:'extractive_summary',text,terms:terms(text),updatedAt:now})}
  if (rows.length && localStorage.getItem(`croix-memory-enabled:${currentScope()}`)!=='false') await putMany(rows);
}

export async function retrieveDeviceContext(query, { limit = 6, currentConversationId = null } = {}) {
  const owner = currentScope();
  const db = await openDb();
  if (!db || !query?.trim()) return '';
  const q = terms(query);
  if (!q.length) return '';
  const rows = await new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, 'readonly');
    const req = tx.objectStore(STORE).getAll();
    req.onsuccess = () => resolve(req.result || []);
    req.onerror = () => reject(req.error);
  });
  db.close();
  if(owner !== currentScope())return "";
  const qset = new Set(q);
  if(localStorage.getItem(`croix-memory-enabled:${owner}`)==='false')return '';
  const cross=localStorage.getItem(`croix-cross-memory:${owner}`)!=='false';
  const scopedRows = rows.filter((row) => row.scope === owner && (cross||row.conversationId===Number(currentConversationId)));
  const scored = scopedRows
    .map((row) => {
      const overlap = (row.terms || []).reduce((n, term) => n + (qset.has(term) ? 1 : 0), 0);
      const same = row.conversationId === Number(currentConversationId) ? 0.15 : 0;
      const recency = Math.max(0, 1 - (Date.now() - (row.updatedAt || 0)) / (1000 * 60 * 60 * 24 * 45));
      return { row, overlap, score: overlap / Math.max(2, q.length) + same + recency * 0.08 };
    })
    .filter((item) => item.overlap > 0 && item.score > 0.02)
    .sort((a, b) => b.score - a.score)
    .slice(0, limit);
  if (!scored.length) return '';
  return scored
    .map(({ row }) => `[Device memory · chat ${row.conversationId} · ${row.role}${row.role==='assistant'?' (unverified generated text)':' (learner statement)'}]\n${row.text.slice(0, 1200)}`)
    .join('\n\n')
    .slice(0, 5600);
}

export async function clearDeviceMemory() {
  const owner = currentScope();
  const db = await openDb();
  if (!db) return;
  const rows = await new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, 'readonly');
    const req = tx.objectStore(STORE).getAll();
    req.onsuccess = () => resolve(req.result || []);
    req.onerror = () => reject(req.error);
  });
  const keys = rows.filter((row) => row.scope === owner).map((row) => row.id);
  if (!keys.length) {db.close();return;}
  await new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, 'readwrite');
    const store = tx.objectStore(STORE);
    keys.forEach((key) => store.delete(key));
    tx.oncomplete = ()=>{db.close();resolve()};
    tx.onerror = () => reject(tx.error);
  });
}

export async function deleteConversationMemory(conversationId) {
  const owner = currentScope();
  const db = await openDb();
  if (!db || !conversationId) return;
  const rows = await new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, 'readonly');
    const index = tx.objectStore(STORE).index('conversationId');
    const req = index.getAll(Number(conversationId));
    req.onsuccess = () => resolve(req.result || []);
    req.onerror = () => reject(req.error);
  });
  const keys = rows.filter((row) => row.scope === owner).map((row) => row.id);
  if (!keys.length) {db.close();return;}
  await new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, 'readwrite');
    const store = tx.objectStore(STORE);
    keys.forEach((key) => store.delete(key));
    tx.oncomplete = ()=>{db.close();resolve()};
    tx.onerror = () => reject(tx.error);
  });
}

export async function inspectDeviceMemory(){
  const owner = currentScope();
  const db=await openDb();if(!db)return [];
  return new Promise((resolve,reject)=>{const req=db.transaction(STORE,'readonly').objectStore(STORE).getAll();req.onsuccess=()=>{resolve(owner===currentScope()?(req.result||[]).filter(x=>x.scope===owner):[]);db.close()};req.onerror=()=>reject(req.error)});
}
