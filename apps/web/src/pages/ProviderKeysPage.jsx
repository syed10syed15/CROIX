import React,{useEffect,useMemo,useState} from 'react';
import {CheckCircle2,Cpu,Eye,EyeOff,HardDrive,KeyRound,PlugZap,Save,Trash2,Zap} from 'lucide-react';
import {api} from '../lib/api';

const EMPTY={api_key:'',base_url:'',text_model:'',image_models:'',video_models:'',media_provider:'auto',enabled:true,priority:50};

function ProviderCard({item,onChanged}){
  const [form,setForm]=useState(()=>({...EMPTY,base_url:item.saved_base_url||item.base_url||'',text_model:item.saved_text_model||item.text_model||'',image_models:item.image_models||'',video_models:item.video_models||'',media_provider:item.media_provider||'auto',enabled:item.configured?item.enabled:true,priority:item.priority||50}));
  const [show,setShow]=useState(false);const [busy,setBusy]=useState('');const [status,setStatus]=useState('');
  function set(k,v){setForm(f=>({...f,[k]:v}));setStatus('')}
  async function save(){if(!form.api_key.trim()){setStatus('Paste a key before saving.');return}setBusy('save');try{await api(`/provider-keys/${item.id}`,{method:'PUT',body:JSON.stringify(form)});setForm(f=>({...f,api_key:''}));await onChanged();setStatus('Saved securely.')}catch(e){setStatus(e.message)}finally{setBusy('')}}
  async function test(){setBusy('test');try{const d=await api(`/provider-keys/${item.id}/test`,{method:'POST'});setStatus(`Connected · ${d.model}`)}catch(e){setStatus(e.message)}finally{setBusy('')}}
  async function remove(){setBusy('delete');try{await api(`/provider-keys/${item.id}`,{method:'DELETE'});setStatus('Removed.');await onChanged()}catch(e){setStatus(e.message)}finally{setBusy('')}}
  return <article className="provider-card">
    <header><div className="provider-icon"><KeyRound size={17}/></div><div><h3>{item.name}</h3><p>{item.note}</p></div><span className={`provider-state ${(item.configured&&item.enabled)||item.server_configured?'connected':''}`}>{item.configured&&item.enabled?'Personal key':item.server_configured?'Built-in route':'Not connected'}</span></header>
    <div className="capability-row">{item.capabilities.map(x=><span key={x}>{x}</span>)}</div>
    <p className="provider-free-note">{item.free_hint}</p>
    <div className="provider-form">
      <label>API key<div className="secret-field"><input type={show?'text':'password'} autoComplete="off" value={form.api_key} onChange={e=>set('api_key',e.target.value)} placeholder={item.configured?'Paste a new key only to replace the saved key':'Paste provider API key'}/><button type="button" onClick={()=>setShow(v=>!v)}>{show?<EyeOff size={15}/>:<Eye size={15}/>}</button></div></label>
      <div className="provider-grid"><label>Base URL<input value={form.base_url} onChange={e=>set('base_url',e.target.value)} placeholder={item.base_url||'https://your-endpoint/v1'}/></label><label>Text model chain <small>comma separated; CROIX tries the next model before the next provider</small><input value={form.text_model} onChange={e=>set('text_model',e.target.value)} placeholder={item.text_model||'model-id, fallback-model-id'}/></label></div>
      <div className="provider-grid"><label>Fallback priority <small>Lower numbers are tried first among your personal keys</small><input type="number" min="1" max="999" value={form.priority} onChange={e=>set('priority',Number(e.target.value)||50)}/></label><span/></div>{item.id==='huggingface'&&<><div className="provider-grid"><label>Image models <small>comma separated; CROIX tries the next model if one fails</small><input value={form.image_models} onChange={e=>set('image_models',e.target.value)} placeholder="black-forest-labs/FLUX.1-schnell, Qwen/Qwen-Image"/></label><label>Video models <small>comma separated</small><input value={form.video_models} onChange={e=>set('video_models',e.target.value)} placeholder="Lightricks/LTX-Video-0.9.8-13B-distilled"/></label></div><label>Media provider<input value={form.media_provider} onChange={e=>set('media_provider',e.target.value)} placeholder="auto, fal-ai, replicate, wavespeed, hf-inference"/></label></>}
      <div className="provider-actions"><label className="provider-enabled"><input type="checkbox" checked={form.enabled} onChange={e=>set('enabled',e.target.checked)}/> Use in automatic fallback</label><div><button type="button" className="secondary-button" disabled={!item.configured||!!busy} onClick={test}><PlugZap size={14}/>{busy==='test'?'Testing…':'Test'}</button><button type="button" className="primary-button" disabled={!!busy} onClick={save}><Save size={14}/>{busy==='save'?'Saving…':'Save key'}</button>{item.configured&&<button type="button" className="icon-danger" disabled={!!busy} onClick={remove} title="Remove provider"><Trash2 size={15}/></button>}</div></div>
      {status&&<div className="provider-status"><CheckCircle2 size={13}/>{status}</div>}
    </div>
  </article>
}

function OfflineModelCard({item}){
  return <article className="provider-card offline-card"><header><div className="provider-icon"><HardDrive size={17}/></div><div><h3>{item.name}</h3><p>{item.summary}</p></div><span className="provider-state connected">Offline</span></header><div className="capability-row">{(item.capabilities||[]).map(x=><span key={x}>{x}</span>)}</div><p className="provider-free-note">Runs locally · {item.ram}</p><div className="offline-meta"><div><b>Best for</b><small>{item.best_for}</small></div><div><b>Backend</b><small>{item.runtime}</small></div></div></article>;
}

export default function ProviderKeysPage(){
  const [data,setData]=useState(null);const [error,setError]=useState(''); const [offline,setOffline]=useState([]);
  async function load(){try{const [providers,offlineModels]=await Promise.all([api('/provider-keys'),api('/system/offline-models')]);setData(providers);setOffline(offlineModels.models||[]);setError('')}catch(e){setError(e.message)}}
  useEffect(()=>{load()},[]);
  const connected=useMemo(()=>data?.providers?.filter(x=>x.configured&&x.enabled).length||0,[data]);
  return <section className="dashboard-page page-enter provider-page"><header className="page-heading"><span className="eyebrow">BRING YOUR OWN API KEY</span><h1>Connect your model providers.</h1><p>Add your own provider credentials so CROIX can fail over across independent services when one provider is unavailable or rate-limited.</p></header>
    <div className="provider-callout"><Zap size={20}/><div><b>{connected} personal provider{connected===1?'':'s'} connected</b><p>Keys are encrypted on the backend and are never returned to the browser. Provider quotas, pricing and terms still apply; CROIX does not bypass provider limits.</p></div></div>
    {error&&<div className="composer-alert">{error}</div>}
    <div className="provider-list">{data?.providers?.map(item=><ProviderCard key={item.id} item={item} onChanged={load}/>)||<div className="surface-card provider-loading">Loading provider catalog…</div>}</div>
    <header className="page-heading" style={{marginTop:24}}><span className="eyebrow">OFFLINE MODEL CATALOG</span><h1>Local models for no-internet mode.</h1><p>These curated models can be wired into your offline Croix runtime so students can keep learning even without a connection.</p></header>
    <div className="provider-list offline-grid">{offline.length?offline.map(item=><OfflineModelCard key={item.id} item={item}/>):<div className="surface-card provider-loading">Loading offline model suggestions…</div>}</div>
  </section>
}
