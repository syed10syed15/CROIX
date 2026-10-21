import React,{useEffect,useState} from 'react';
import {api} from '../lib/api';
import {readDeviceChat} from '../lib/deviceChats';
import {getCachedConversations,readCachedMessages,writeCachedMessages,deleteCachedConversation,upsertCachedConversation} from '../lib/chatCache';
import {indexConversationMessages,deleteConversationMemory} from '../lib/deviceMemory';
import {inspectDeviceMemory,clearDeviceMemory} from '../lib/deviceMemory';
export default function MemorySettings(){
 const scope=localStorage.getItem('croix-device-scope')||'default';
 const [rows,setRows]=useState([]),[enabled,setEnabled]=useState(()=>localStorage.getItem(`croix-memory-enabled:${scope}`)!=='false'),[cross,setCross]=useState(()=>localStorage.getItem(`croix-cross-memory:${scope}`)!=='false'),[error,setError]=useState(''),[syncing,setSyncing]=useState(false);
 const refresh=()=>inspectDeviceMemory().then(setRows).catch(e=>setError(e.message));
 useEffect(()=>{refresh()},[]);
 function toggle(kind,value){localStorage.setItem(`croix-${kind}:${scope}`,String(value));kind==='memory-enabled'?setEnabled(value):setCross(value)}
 function download(){const url=URL.createObjectURL(new Blob([JSON.stringify(rows,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='croix-device-memory.json';a.click();URL.revokeObjectURL(url)}
 async function sync(){
  setSyncing(true);setError('');let count=0;
  try{for(const row of getCachedConversations().filter(r=>r.local_only)){
   if(localStorage.getItem(`croix-pending:${scope}:${row.id}`))throw new Error('Finish or recover the pending turn in '+row.title+' before syncing.');
   const stored=await readDeviceChat(row.id);const messages=stored.length?stored:readCachedMessages(row.id);if(!messages.length)continue;
   const result=await api('/conversations/import',{method:'POST',body:JSON.stringify({device_key:row.device_key||`legacy-device-${scope}-${row.id}`,title:row.title,mode:row.mode||'curious',archived:!!row.archived,pinned:!!row.pinned,messages:messages.map(m=>({role:m.role,text:m.text||''}))})});
   writeCachedMessages(result.id,messages);await indexConversationMessages(result.id,messages);upsertCachedConversation(result);deleteCachedConversation(row.id);await deleteConversationMemory(row.id);count++;
  }setError(`${count} device chats copied to separate server conversations. Imported text does not change learner mastery.`);window.dispatchEvent(new CustomEvent('xeno:conversation-updated'));refresh()}
  catch(e){setError(e.message)}finally{setSyncing(false)}
 }
 return <section className="settings-section"><h2>Memory & Device Knowledge</h2><p>{rows.length} chunks saved for this account on this device. Assistant text remains unverified model output.</p>{error&&<p role="alert">{error}</p>}<label className="memory-switch"><input type="checkbox" checked={enabled} onChange={e=>toggle('memory-enabled',e.target.checked)}/>Save and retrieve local conversation context</label><label className="memory-switch"><input type="checkbox" checked={cross} onChange={e=>toggle('cross-memory',e.target.checked)}/>Retrieve relevant context from other chats</label><div className="map-controls"><button disabled={syncing} onClick={sync} className="secondary-button">{syncing?'Syncing…':'Sync device chats to my server account'}</button><button onClick={download} className="secondary-button">Export local context</button><button className="secondary-button" onClick={async()=>{if(confirm('Clear the local context for this account?')){await clearDeviceMemory();refresh()}}}>Clear local context</button></div><details><summary>Inspect recent chunks</summary>{rows.slice(-12).map(r=><p key={r.id}><small>Chat {r.conversationId} · {r.role}</small><br/>{r.text.slice(0,300)}</p>)}</details></section>
}
