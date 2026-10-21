const API = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api/v1';
let accessToken = sessionStorage.getItem('xeno-access') || '';

export const setAccessToken = (token='') => {
  accessToken = token;
  token ? sessionStorage.setItem('xeno-access', token) : sessionStorage.removeItem('xeno-access');
};
export const getAccessToken = () => accessToken;

function friendlyTransportError(error, fallback='The server returned an unreadable response. Please retry.') {
  const text = String(error?.message || error || '');
  if (/json|parse|unexpected token|decode|unterminated|structured output/i.test(text)) return fallback;
  return text || fallback;
}

async function readBody(response) {
  if (response.status === 204) return null;
  const text = await response.text();
  if (!text.trim()) return null;
  try { return JSON.parse(text); }
  catch (error) {
    throw new Error(friendlyTransportError(error));
  }
}

export async function api(path, options={}) {
  if(localStorage.getItem('croix-offline-workspace')==='1'&&!path.startsWith('/auth/'))throw new Error('This feature needs the local Croix API or a connected server account. On-device chat and saved materials remain available.');
  const headers = new Headers(options.headers || {});
  headers.set('X-Croix-Offline',localStorage.getItem('croix-offline-mode')||'auto');
  if (!headers.has('Content-Type') && options.body) headers.set('Content-Type', 'application/json');
  if (accessToken) headers.set('Authorization', `Bearer ${accessToken}`);
  let response;
  try {
    response = await fetch(`${API}${path}`, {...options, headers, credentials:'include'});
  } catch (error) {
    throw new Error(error?.name === 'AbortError' ? 'Request cancelled.' : 'Cannot reach the Croix API. Make sure the backend is running on port 8000.');
  }
  if (response.status === 401 && path !== '/auth/refresh' && !options.__retried) {
    const refreshed = await refreshSession();
    if (refreshed) return api(path, {...options, __retried:true});
  }
  let body = null;
  try { body = await readBody(response); }
  catch (error) {
    if (!response.ok) throw Object.assign(new Error('The API returned an unreadable error response. Please retry.'), {status:response.status});
    throw error;
  }
  if (!response.ok) {
    const detail = body?.detail ?? body?.message ?? 'Request failed';
    throw Object.assign(new Error(typeof detail==='string'?detail:JSON.stringify(detail)),{status:response.status});
  }
  return body;
}

let refreshPromise=null;
export function refreshSession() {
  if(!refreshPromise)refreshPromise=doRefreshSession().finally(()=>{refreshPromise=null});
  return refreshPromise;
}
async function doRefreshSession() {
  try {
    const r = await fetch(`${API}/auth/refresh`, {method:'POST', credentials:'include'});
    if (!r.ok) { setAccessToken(''); return null; }
    const d = await readBody(r);
    if (!d?.access_token) { setAccessToken(''); return null; }
    setAccessToken(d.access_token);
    return d;
  } catch {
    setAccessToken('');
    return null;
  }
}

function parseSseBlock(block) {
  let event='message';
  const dataLines=[];
  for (const rawLine of block.split('\n')) {
    const line = rawLine.replace(/\r$/, '');
    if (line.startsWith('event:')) event=line.slice(6).trim();
    else if (line.startsWith('data:')) dataLines.push(line.slice(5).trimStart());
  }
  const data=dataLines.join('\n').trim();
  if (!data || data==='[DONE]') return null;
  try { return {event, parsed:JSON.parse(data)}; }
  catch { return {event:'malformed', parsed:null}; }
}

function dispatchSse(block, {onMeta,onDelta,onDone}) {
  const item=parseSseBlock(block);
  if (!item) return;
  if (item.event==='malformed') return; // Ignore a malformed transport fragment; committed-turn recovery remains available.
  const {event,parsed}=item;
  if (event==='meta') onMeta?.(parsed);
  else if (event==='delta') onDelta?.(parsed?.text||'');
  else if (event==='done') onDone?.(parsed);
}

export async function streamChat(payload, {onMeta,onDelta,onDone,signal}={}, retried=false) {
  const headers = {'Content-Type':'application/json'};
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`;
  let r;
  try {
    r = await fetch(`${API}/chat/stream`, {method:'POST', headers, body:JSON.stringify(payload), credentials:'include', signal});
  } catch (error) {
    if (error?.name === 'AbortError') throw error;
    throw Object.assign(new Error('Cannot reach the Croix API. Check that the backend is running; your pending message can be retried.'),{code:'network_unavailable'});
  }
  if (r.status === 401 && !retried) {
    const ok = await refreshSession();
    if (ok) return streamChat(payload, {onMeta,onDelta,onDone,signal}, true);
  }
  if (!r.ok) {
    let body=null;
    try { body=await readBody(r); } catch {}
    const detail=body?.detail;
    const message=typeof detail==='string'?detail:(detail?.message||`Croix API returned HTTP ${r.status}. Check the backend log and retry the saved message.`);
    throw Object.assign(new Error(message),{status:r.status,code:body?.code||'api_error'});
  }
  if (!r.body) throw new Error('The browser did not receive a live response stream. Please retry.');
  const reader = r.body.getReader();
  const decoder = new TextDecoder();
  let buffer='';
  while (true) {
    const {value,done} = await reader.read();
    if (done) break;
    buffer += decoder.decode(value,{stream:true}).replace(/\r\n/g,'\n');
    const blocks = buffer.split('\n\n');
    buffer = blocks.pop() || '';
    for (const block of blocks) dispatchSse(block,{onMeta,onDelta,onDone});
  }
  buffer += decoder.decode().replace(/\r\n/g,'\n');
  if (buffer.trim()) dispatchSse(buffer,{onMeta,onDelta,onDone});
}

export { API };

export async function multimodalChat({file,message='',mode='curious',conversation_id=null,target_concept=null,offline_mode='auto'}, retried=false) {
  const form = new FormData();
  form.append('file', file);
  form.append('message', message);
  form.append('mode', mode);
  if (conversation_id) form.append('conversation_id', String(conversation_id));
  if (target_concept) form.append('target_concept', target_concept);
  form.append('offline_mode', offline_mode || 'auto');
  const headers = new Headers();
  if (accessToken) headers.set('Authorization', `Bearer ${accessToken}`);
  let r;
  try {
    r = await fetch(`${API}/chat/multimodal`, {method:'POST', headers, body:form, credentials:'include'});
  } catch {
    throw new Error('Multimodal analysis could not reach the Croix API.');
  }
  if (r.status === 401 && !retried) {
    const ok = await refreshSession();
    if (ok) return multimodalChat({file,message,mode,conversation_id,target_concept,offline_mode}, true);
  }
  let body=null;
  try { body=await readBody(r); } catch {}
  if (!r.ok) throw new Error(body?.detail || 'Multimodal analysis failed');
  if (!body) throw new Error('Multimodal analysis returned no usable result.');
  return body;
}

export async function getSessionReport(conversationId) { return api(`/conversations/${conversationId}/report`); }
export async function verifyProof(payload) { return api('/proof/verify',{method:'POST',body:JSON.stringify(payload)}); }
export async function proofCapabilities() { return api('/proof/capabilities'); }
export async function modelRoutes() { return api('/system/model-routes'); }

export async function createArtifact(kind,prompt,title=null,offline_mode='auto',conversation_id=null) {
  if(!['image','video','pdf','slides'].includes(kind)) throw new Error('Unsupported creation type');
  return api(`/create/${kind}`,{method:'POST',body:JSON.stringify({prompt,title,offline_mode,conversation_id})});
}

