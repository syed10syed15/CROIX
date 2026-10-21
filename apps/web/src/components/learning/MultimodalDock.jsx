import React,{useEffect,useRef,useState} from 'react';
import {FileAudio,FileDown,FileText,Image as ImageIcon,ImagePlus,Paperclip,Presentation,Upload,Video,X} from 'lucide-react';

const UPLOAD_OPTIONS=[
  {label:'Upload image',accept:'image/png,image/jpeg,image/webp',icon:ImageIcon},
  {label:'Upload PDF',accept:'application/pdf',icon:FileText},
  {label:'Upload audio',accept:'audio/wav,audio/mpeg,audio/mp4,audio/x-m4a,audio/ogg,audio/webm',icon:FileAudio},
];
const CREATE_OPTIONS=[
  {label:'Generate image',kind:'image',icon:ImagePlus},
  {label:'Generate video',kind:'video',icon:Video},
  {label:'Create PDF',kind:'pdf',icon:FileDown},
  {label:'Create slides',kind:'slides',icon:Presentation},
];

export function MultimodalDock({onUpload,onCreate,busy}){
  const ref=useRef();const [file,setFile]=useState(null);const [caption,setCaption]=useState('');const [preview,setPreview]=useState('');const [menu,setMenu]=useState(false);const [accept,setAccept]=useState(UPLOAD_OPTIONS.map(x=>x.accept).join(','));
  useEffect(()=>{
    if(!file?.type?.startsWith('image/')){setPreview('');return}
    const url=URL.createObjectURL(file);setPreview(url);return()=>URL.revokeObjectURL(url)
  },[file]);
  function choose(nextAccept){setAccept(nextAccept);setMenu(false);requestAnimationFrame(()=>ref.current?.click())}
  async function create(kind){setMenu(false);await onCreate?.(kind)}
  async function go(){if(!file||busy)return;await onUpload(file,caption);setFile(null);setCaption('');if(ref.current)ref.current.value=''}
  function clear(){setFile(null);setCaption('');if(ref.current)ref.current.value=''}
  const Icon=file?.type?.startsWith('image/')?ImageIcon:file?.type?.startsWith('audio/')?FileAudio:FileText;
  return <div className="multimodal-dock">
    <input ref={ref} hidden type="file" accept={accept} onChange={e=>setFile(e.target.files?.[0]||null)}/>
    {!file?<div className="attachment-picker-wrap">
      <button type="button" className="attachment-btn" disabled={busy} onClick={()=>setMenu(v=>!v)} aria-expanded={menu}><Paperclip size={15}/><span>Tools</span></button>
      {menu&&<div className="attachment-picker" role="menu">
        <small className="attachment-menu-label">ADD TO CHAT</small>
        {UPLOAD_OPTIONS.map(({label,accept:kind,icon:OptionIcon})=><button type="button" role="menuitem" key={label} onClick={()=>choose(kind)}><OptionIcon size={16}/><span>{label}</span></button>)}
        <span className="attachment-menu-separator"/>
        <small className="attachment-menu-label">CREATE</small>
        {CREATE_OPTIONS.map(({label,kind,icon:OptionIcon})=><button type="button" role="menuitem" key={kind} onClick={()=>create(kind)}><OptionIcon size={16}/><span>{label}</span></button>)}
      </div>}
    </div>:
    <div className="attachment-ready">
      <span className="attachment-file">{preview?<img src={preview} alt="Upload preview"/>:<span className="attachment-type"><Icon size={15}/></span>}<span><b>{file.name}</b><small>{Math.ceil(file.size/1024)} KB · {file.type||'file'}</small></span></span>
      <input value={caption} onChange={e=>setCaption(e.target.value)} placeholder="Ask something about this file (optional)…"/>
      <button type="button" onClick={go} disabled={busy}><Upload size={14}/>{busy?'Analyzing…':'Send'}</button>
      <button type="button" className="attachment-clear" onClick={clear} aria-label="Remove attachment"><X size={14}/></button>
    </div>}
  </div>
}
