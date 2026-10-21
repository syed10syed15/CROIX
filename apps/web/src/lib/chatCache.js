import {saveDeviceChat,removeDeviceChat} from './deviceChats';
const SCOPE_KEY='croix-device-scope';

function scope(){return localStorage.getItem(SCOPE_KEY)||'default'}
function indexKey(){return `croix:${scope()}:conversations:v1`}
function chatKey(id){return `croix:${scope()}:chat:${id}`}

export function setChatCacheScope(value){
  if(value!==undefined&&value!==null&&String(value).trim())localStorage.setItem(SCOPE_KEY,String(value));
}

export function getCachedConversations(){
  try{return JSON.parse(localStorage.getItem(indexKey())||'[]')}catch{return []}
}

export function setCachedConversations(rows=[]){
  const clean=(rows||[]).filter(x=>x&&x.id!=null);
  localStorage.setItem(indexKey(),JSON.stringify(clean));
  return clean;
}

export function mergeCachedConversations(rows=[]){
  const map=new Map(getCachedConversations().map(x=>[String(x.id),x]));
  for(const row of rows||[])map.set(String(row.id),{...(map.get(String(row.id))||{}),...row});
  const merged=[...map.values()].sort((a,b)=>new Date(b.updated_at||b.created_at||0)-new Date(a.updated_at||a.created_at||0));
  setCachedConversations(merged);return merged;
}

export function upsertCachedConversation(row){
  if(!row?.id)return;
  mergeCachedConversations([row]);
}

export function readCachedMessages(id){
  if(id==null)return [];
  try{return JSON.parse(localStorage.getItem(chatKey(id))||'[]')}catch{return []}
}

export function writeCachedMessages(id,messages=[]){
  if(id==null)return;
  const safe=(messages||[]).filter(m=>!m.streaming&&(m.text||m.artifact||m.attachment)).map(m=>({role:m.role,text:m.text||'',meta:m.meta||null,artifact:m.artifact||null,attachment:m.attachment||null}));
  saveDeviceChat(id,safe).catch(()=>{});
  try{localStorage.setItem(chatKey(id),JSON.stringify(safe.slice(-40)))}catch{window.dispatchEvent(new CustomEvent('croix:storage-warning'))}
}

export function deleteCachedConversation(id){
  removeDeviceChat(id).catch(()=>{});
  localStorage.removeItem(chatKey(id));
  localStorage.removeItem(`croix-pending:${scope()}:${id}`);
  const next=getCachedConversations().filter(x=>String(x.id)!==String(id));
  setCachedConversations(next);
}

export function createLocalConversation(mode='curious'){
  const id=-Date.now();const row={id,title:'Offline chat',mode,created_at:new Date().toISOString(),updated_at:new Date().toISOString(),local_only:true,device_key:crypto.randomUUID()};upsertCachedConversation(row);return row;
}
export function reconcileCachedConversations(server=[]){
  const local=getCachedConversations().filter(r=>r.local_only);
  return setCachedConversations([...server,...local].sort((a,b)=>new Date(b.updated_at)-new Date(a.updated_at)));
}
