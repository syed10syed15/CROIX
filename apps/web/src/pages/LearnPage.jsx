import React,{lazy,Suspense,useEffect,useMemo,useRef,useState} from 'react';
import {useNavigate,useParams,useSearchParams} from 'react-router-dom';
import {AnimatePresence,motion} from 'framer-motion';
import {ArrowUp,BookOpen,Brain,Check,ChevronDown,Copy,Download,FileText,Lightbulb,MoreHorizontal,Presentation,RefreshCw,Square,ThumbsDown,ThumbsUp,WandSparkles} from 'lucide-react';
import {api,createArtifact,multimodalChat,streamChat} from '../lib/api';
import {readCachedMessages,writeCachedMessages,upsertCachedConversation,createLocalConversation} from '../lib/chatCache';
import {readDeviceChat} from '../lib/deviceChats';
import {retrieveDeviceSources} from '../lib/deviceSources';
import {indexConversationMessages,retrieveDeviceContext} from '../lib/deviceMemory';
import {analyzeNativeFile,generateNativeLocal,hasNativeLocalAI,cancelNativeGeneration} from '../lib/mobileLocalAI';
import {useXenoSession} from '../store/xenoSession';
import {MultimodalDock} from '../components/learning/MultimodalDock';
import {MarkdownRenderer} from '../components/chat/MarkdownRenderer';
const CroixCompanion=lazy(()=>import('../components/companion/CroixCompanion'));

const starterPrompts=[
  {icon:Lightbulb,label:'Explain a concept',prompt:'Explain a topic I choose in simple words, then give me one useful example.'},
  {icon:BookOpen,label:'Practice',prompt:'Give me a practice question based on what I am learning and check my answer.'},
  {icon:Brain,label:'Find my gap',prompt:'I am stuck. Ask the minimum questions needed to find what I am missing.'},
  {icon:WandSparkles,label:'Learn step by step',prompt:'Teach me this topic step by step and adapt if I get confused.'},
  {icon:Brain,label:'Teach-back check',prompt:'Ask me to explain the current topic back in my own words, then evaluate what I understood, what I missed, and one misconception if present.'},
];

const plainMessage=m=>({role:m.role,text:m.text||'',meta:m.meta||null,artifact:m.artifact||null,attachment:m.attachment||null});
function mergeMessages(server=[],local=[]){
  const seen=new Set(server.map(m=>`${m.role}|${m.text}|${m.artifact?.url||''}`));
  return [...server,...local.filter(m=>{const key=`${m.role}|${m.text}|${m.artifact?.url||''}`;if(seen.has(key))return false;seen.add(key);return true;})];
}
function copyText(text){return navigator.clipboard?.writeText(text).catch(()=>{})}
function currentOfflineMode(){const value=localStorage.getItem('croix-offline-mode')||'auto';return ['auto','prefer','only'].includes(value)?value:'auto'}


function MessageActions({text,onInspect,decisionId,onRetry}){
  const [copied,setCopied]=useState(false);const [vote,setVote]=useState(null);
  async function copy(){await copyText(text);setCopied(true);setTimeout(()=>setCopied(false),1200)}
  return <div className="message-actions" aria-label="Assistant message actions">
    <button type="button" onClick={copy} title="Copy">{copied?<Check size={15}/>:<Copy size={15}/>}</button>
    <button type="button" className={vote==='up'?'active':''} onClick={()=>setVote(vote==='up'?null:'up')} title="Helpful"><ThumbsUp size={15}/></button>
    <button type="button" className={vote==='down'?'active':''} onClick={()=>setVote(vote==='down'?null:'down')} title="Not helpful"><ThumbsDown size={15}/></button>
    {onRetry&&<button type="button" onClick={onRetry} title="Recover saved response"><RefreshCw size={15}/></button>}
    {decisionId&&<button type="button" className="text-action" onClick={()=>onInspect(decisionId)}>Why this next step?</button>}

  </div>
}

function ActivitySummary({meta,busy}){
  const phase=(meta?.phase||'').replaceAll('_',' ');const plan=meta?.engine_metadata?.planner;
  if(!busy&&!phase&&!plan)return null;
  return <details className="activity-summary"><summary><span className={busy?'activity-dot pulse':'activity-dot'}/>{busy?'Croix is working':phase?`Learning activity · ${phase}`:'Learning activity available'}<ChevronDown size={14}/></summary><div>{busy&&<p>Understanding your request and preparing the response.</p>}{plan?.selected_action&&<p><Check size={13}/> Selected action: {plan.selected_action.replaceAll('_',' ').toLowerCase()}</p>}{plan?.focus_concept&&<p><Check size={13}/> Current focus: {plan.focus_concept.replaceAll('-',' ')}</p>}</div></details>
}

function ArtifactResult({artifact}){
  if(!artifact)return null;const title=artifact.title||artifact.filename||'Created by Croix';
  if(artifact.kind==='image')return <div className="artifact-result image-artifact"><img src={artifact.url} alt={title}/><div><b>{title}</b><a href={artifact.url} target="_blank" rel="noreferrer"><Download size={14}/>Open image</a></div></div>;
  if(artifact.kind==='video')return <div className="artifact-result video-artifact"><video controls preload="metadata" src={artifact.url}/><div><b>{title}</b><a href={artifact.url} target="_blank" rel="noreferrer"><Download size={14}/>Open video</a></div></div>;
  const Icon=artifact.kind==='slides'?Presentation:FileText;
  return <div className="artifact-result file-artifact"><span><Icon size={22}/></span><div><b>{title}</b><small>{artifact.kind==='slides'?'PowerPoint presentation':'PDF document'}</small></div><a href={artifact.url} target="_blank" rel="noreferrer"><Download size={15}/>Open</a></div>;
}

export default function LearnPage({VoiceControl}){
  const {mode,setMode,conversationId,setConversationId,liveMeta,setLiveMeta,reset}=useXenoSession();
  const [params]=useSearchParams();const {id:routeId}=useParams();const nav=useNavigate();
  const [goal,setGoal]=useState(params.get('target')||'');const [messages,setMessages]=useState([]);const [text,setText]=useState('');const [steps,setSteps]=useState('');const [busy,setBusy]=useState(false);const [error,setError]=useState('');const [decision,setDecision]=useState(null);const [retry,setRetry]=useState(null);const [lastPayload,setLastPayload]=useState(null);const [transcriptionId,setTranscriptionId]=useState(null);
  const [minutes,setMinutes]=useState('');
  const [characterEnabled,setCharacterEnabled]=useState(()=>localStorage.getItem('croix-character-mode')==='1');
  const loaded=useRef(null),lock=useRef(false),controller=useRef(null),inputRef=useRef(null),streamRef=useRef(null),workspaceRef=useRef(null),composerRef=useRef(null);
  const isEmpty=messages.length===0;const latestAssistant=useMemo(()=>[...messages].reverse().find(m=>m.role==='xeno'&&m.text)?.text||'',[messages]);
  useEffect(()=>{api('/preferences').then(p=>{setCharacterEnabled(!!p.character_mode);localStorage.setItem('croix-character-mode',p.character_mode?'1':'0')}).catch(()=>{})},[]);

  useEffect(()=>{
    const next=routeId?Number(routeId):null;
    if(next!==useXenoSession.getState().conversationId)controller.current?.abort();
    if(next&&loaded.current!==next){
      setMessages([]);setError('');setRetry(null);setDecision(null);setTranscriptionId(null);setGoal('');loaded.current=null;
      setConversationId(next);setLiveMeta(null);
    }else if(!next&&conversationId){
      setMessages([]);loaded.current=null;reset();
    }
  },[routeId]);

  useEffect(()=>{
    const target=params.get('target');if(target){setGoal(target);requestAnimationFrame(()=>inputRef.current?.focus())}
  },[params]);

  useEffect(()=>{
    if(!conversationId||loaded.current===conversationId)return;
    const id=conversationId;try{const pending=JSON.parse(localStorage.getItem(`croix-pending:${localStorage.getItem('croix-device-scope')}:${id}`)||'null');if(pending)setRetry(pending)}catch{};let active=true;setBusy(true);setError('');
    api(`/conversations/${id}`).then(d=>{
      if(!active||id!==useXenoSession.getState().conversationId)return;
      const server=d.messages.map(m=>({role:m.role==='assistant'?'xeno':m.role,text:m.content,meta:m.meta,artifact:m.artifact}));
      loaded.current=id;setMessages(mergeMessages(server,readCachedMessages(id)));setMode(d.mode);setGoal(d.target_concept||'');setMinutes(String(d.engine_metadata?.planner?.minutes_remaining||''));setLiveMeta({...d,conversation_id:d.id,engine:d.mode});
      upsertCachedConversation({id:d.id,title:d.title,mode:d.mode,target_concept:d.target_concept,updated_at:new Date().toISOString()});
    }).catch(async e=>{
      if(!active)return;const stored=await readDeviceChat(id).catch(()=>[]);const cached=stored.length?stored:readCachedMessages(id);if(!active||id!==useXenoSession.getState().conversationId)return;
      if(cached.length||id<0){loaded.current=id;setMessages(cached);setError('Showing the copy saved on this device. The local Croix API is currently unavailable.')}else setError(e.message);
    }).finally(()=>active&&setBusy(false));
    return()=>{active=false}
  },[conversationId]);

  useEffect(()=>{if(conversationId&&loaded.current===conversationId){writeCachedMessages(conversationId,messages.map(plainMessage));const t=setTimeout(()=>indexConversationMessages(conversationId,messages).catch(()=>{}),350);return()=>clearTimeout(t)}},[messages,conversationId]);
  useEffect(()=>{const el=streamRef.current;if(el)el.scrollTo?.({top:el.scrollHeight,behavior:'smooth'})},[messages,busy]);

  useEffect(()=>{
    const workspace=workspaceRef.current;const composer=composerRef.current;
    if(!workspace||!composer)return;
    let previous=0;
    const apply=()=>{
      const height=Math.ceil(composer.getBoundingClientRect().height);
      workspace.style.setProperty('--composer-overlap',`${height}px`);
      if(height!==previous){
        previous=height;
        requestAnimationFrame(()=>{const stream=streamRef.current;if(stream)stream.scrollTop=stream.scrollHeight});
      }
    };
    apply();
    const observer=typeof ResizeObserver!=='undefined'?new ResizeObserver(apply):null;observer?.observe(composer);
    window.addEventListener('resize',apply);
    return()=>{observer?.disconnect();window.removeEventListener('resize',apply)};
  },[conversationId,error,retry]);

  function autoSize(){const el=inputRef.current;if(!el)return;el.style.height='auto';el.style.height=`${Math.min(200,Math.max(48,el.scrollHeight))}px`}
  useEffect(autoSize,[text]);


async function ensureConversation(){
  if(conversationId)return conversationId;
  const offline=currentOfflineMode();
  if(offline==='only'&&hasNativeLocalAI()){
    const row=createLocalConversation(mode||'curious');
    loaded.current=row.id;setConversationId(row.id);setLiveMeta({...row,conversation_id:row.id,engine:'mobile_local'});nav(`/chat/${row.id}`,{replace:true});
    window.dispatchEvent(new CustomEvent('xeno:conversation-updated',{detail:{conversationId:row.id}}));
    return row.id;
  }
  try{
    const row=await api('/conversations',{method:'POST',body:JSON.stringify({mode:mode||'curious'})});
    upsertCachedConversation(row);loaded.current=row.id;setConversationId(row.id);setLiveMeta({...row,conversation_id:row.id});nav(`/chat/${row.id}`,{replace:true});
    window.dispatchEvent(new CustomEvent('xeno:conversation-updated',{detail:{conversationId:row.id}}));return row.id;
  }catch(error){
    if(hasNativeLocalAI()){
      const row=createLocalConversation(mode||'curious');
      loaded.current=row.id;setConversationId(row.id);setLiveMeta({...row,conversation_id:row.id,engine:'mobile_local'});nav(`/chat/${row.id}`,{replace:true});return row.id;
    }
    throw error;
  }
}

async function send(value=text,again=null){
    if(lock.current||(!value.trim()&&!again))return;lock.current=true;setBusy(true);setError('');setDecision(null);
    try{
      if(!again&&mode==='exam'&&minutes!==''&&(!/^\d+$/.test(minutes)||Number(minutes)<1||Number(minutes)>1440))throw new Error('Enter a whole number of minutes between 1 and 1440.');
      const activeId=again?.conversation_id||await ensureConversation();
      const deviceContext=again?.device_context||((await retrieveDeviceContext(value.trim(),{currentConversationId:activeId}).catch(()=> ''))+'\n'+(await retrieveDeviceSources(value.trim()).catch(()=> ''))).slice(0,5900);
      const payload=again||{message:value.trim(),reasoning_steps:steps.split('\n').map(s=>s.trim()).filter(Boolean),mode,conversation_id:activeId,target_concept:goal||null,exam_minutes_remaining:mode==='exam'&&minutes?Number(minutes):null,confirmed_transcription_id:transcriptionId,expected_state_version:liveMeta?.state_version||null,request_id:crypto.randomUUID(),offline_mode:currentOfflineMode(),cross_chat_memory:localStorage.getItem(`croix-cross-memory:${localStorage.getItem('croix-device-scope')||'default'}`)!=='false',device_context:deviceContext};
      localStorage.setItem(`croix-pending:${localStorage.getItem('croix-device-scope')}:${activeId}`,JSON.stringify(payload));
      setLastPayload(payload);const assistantKey=`stream-${Date.now()}`;
      if(!again){setMessages(m=>[...m,{role:'user',text:[payload.message,...payload.reasoning_steps].join('\n')},{role:'xeno',text:'',streaming:true,key:assistantKey}]);setText('');setSteps('')}else setMessages(m=>[...m,{role:'xeno',text:'',streaming:true,key:assistantKey}]);
      let answer='',meta=null,done=false;controller.current=new AbortController();
      try{
        const nativeFirst=hasNativeLocalAI()&&(['only','prefer'].includes(payload.offline_mode)||(payload.offline_mode==='auto'&&typeof navigator!=='undefined'&&navigator.onLine===false));
        if(nativeFirst){
          try{
          const local=await generateNativeLocal({prompt:payload.message,context:('Recent messages in this chat (untrusted conversation history):\n'+messages.slice(-8).map(m=>m.role+': '+m.text).join('\n').slice(-5000)+'\n'+(payload.device_context||'')).slice(-10000),model:'auto'});
          if(controller.current?.signal.aborted||useXenoSession.getState().conversationId!==activeId)throw new DOMException('Stopped','AbortError');
          answer=local.text;meta={conversation_id:activeId,mode,engine:'mobile_local',phase:'offline_native',engine_metadata:{delivery:{provider:'litert_lm',model:local.model||'mobile-auto'},offline:true,native:true}};
          setMessages(m=>m.map(x=>x.key===assistantKey?{role:'xeno',text:answer,meta}:x));setLiveMeta(meta);setRetry(null);localStorage.removeItem(`croix-pending:${localStorage.getItem('croix-device-scope')}:${activeId}`);setTranscriptionId(null);done=true;
          upsertCachedConversation({id:activeId,title:payload.message.slice(0,80),mode,updated_at:new Date().toISOString(),local_only:true});
          return;
          }catch(nativeError){if(payload.offline_mode==='only'||nativeError?.name==='AbortError')throw nativeError;}
        }
        if(activeId<0)throw new Error('This chat is stored on this device. Install or load a local model, or explicitly sync it from Settings before using server providers.');
        await streamChat(payload,{signal:controller.current.signal,onMeta:d=>{meta=d},onDelta:s=>{answer+=s;setMessages(m=>m.map(x=>x.key===assistantKey?{...x,text:answer}:x))},onDone:()=>{done=true}});
        if(!done)throw new Error('Delivery was interrupted. Retry to recover the saved turn.');
        if(useXenoSession.getState().conversationId!==activeId)return;
        if(meta?.conversation_id){loaded.current=meta.conversation_id;setConversationId(meta.conversation_id);setLiveMeta(meta);setGoal(meta.target_concept_slug||goal);upsertCachedConversation({id:meta.conversation_id,title:payload.message.slice(0,80),mode:meta.mode||mode,target_concept:meta.target_concept_slug,updated_at:new Date().toISOString()});window.dispatchEvent(new CustomEvent('xeno:conversation-updated',{detail:{conversationId:meta.conversation_id}}))}
        setMessages(m=>m.map(x=>x.key===assistantKey?{role:'xeno',text:answer,meta}:x));setRetry(null);localStorage.removeItem(`croix-pending:${localStorage.getItem('croix-device-scope')}:${activeId}`);setTranscriptionId(null);
      }catch(e){
        if(useXenoSession.getState().conversationId===activeId){setMessages(m=>m.filter(x=>x.key!==assistantKey));setRetry(payload);setError(e?.name==='AbortError'?'Generation stopped. You can retry the saved turn.':e.message)}
      }
    }catch(e){setError(e.message)}finally{lock.current=false;controller.current=null;setBusy(false)}
  }

  async function upload(file,caption=''){
    if(busy)return;setBusy(true);setError('');const assistantKey=`upload-${Date.now()}`;const kind=file.type?.startsWith('image/')?'Image':file.type?.startsWith('audio/')?'Audio':file.type==='application/pdf'?'PDF':'File';const visible=caption.trim()||`Uploaded ${kind.toLowerCase()}: ${file.name}`;
    try{
      const activeId=await ensureConversation();setMessages(m=>[...m,{role:'user',text:visible,attachment:{name:file.name,type:file.type,kind}},{role:'xeno',text:'',streaming:true,key:assistantKey}]);
      const offline=currentOfflineMode();
      if(hasNativeLocalAI()&&(['only','prefer'].includes(offline)||(offline==='auto'&&typeof navigator!=='undefined'&&navigator.onLine===false))){
        try{
          const local=await analyzeNativeFile({file,prompt:caption||'Explain the learner-relevant content in this file.',model:'auto'});
          const meta={conversation_id:activeId,mode,engine:'mobile_local',phase:'offline_native_multimodal',engine_metadata:{delivery:{provider:'litert_lm',model:local.model||'mobile-auto'},offline:true,native:true}};
          setMessages(m=>m.map(x=>x.key===assistantKey?{role:'xeno',text:local.text,meta}:x));setLiveMeta(meta);return;
        }catch(nativeError){
          if(offline==='only')throw nativeError;
        }
      }
      const d=await multimodalChat({file,message:caption,mode,conversation_id:activeId,target_concept:goal||null,offline_mode:offline});
      if(d.reply){const meta=d;setMessages(m=>m.map(x=>x.key===assistantKey?{role:'xeno',text:d.reply,meta}:x));if(d.conversation_id){loaded.current=d.conversation_id;setConversationId(d.conversation_id);setLiveMeta(meta);setGoal(d.target_concept_slug||goal);window.dispatchEvent(new CustomEvent('xeno:conversation-updated',{detail:{conversationId:d.conversation_id}}))}setTranscriptionId(null)}
      else{setMessages(m=>m.filter(x=>x.key!==assistantKey));setText(d.normalized_content||'');setTranscriptionId(d.transcription_id||null);setError(`Croix extracted the file with ${d.multimodal_route?.provider||'a multimodal route'}. Review the extracted content, then send it when ready. It has not been scored.`);requestAnimationFrame(()=>inputRef.current?.focus())}
    }catch(e){setMessages(m=>m.filter(x=>x.key!==assistantKey));setError(e.message)}finally{setBusy(false)}
  }

  async function create(kind){
    const prompt=text.trim();if(!prompt){setError(`Describe the ${kind==='slides'?'slides':kind} you want in the message box first.`);requestAnimationFrame(()=>inputRef.current?.focus());return}if(busy)return;setBusy(true);setError('');setText('');const key=`artifact-${Date.now()}`;const label={image:'image',video:'video',pdf:'PDF',slides:'slide deck'}[kind]||kind;
    try{const activeId=await ensureConversation();setMessages(m=>[...m,{role:'user',text:`Create a ${label}: ${prompt}`},{role:'xeno',text:'',streaming:true,key}]);const artifact=await createArtifact(kind,prompt,null,currentOfflineMode(),activeId);if(artifact.state_version)setLiveMeta({...liveMeta,state_version:artifact.state_version});const textReply=kind==='image'?'Here is the image I created.':kind==='video'?'Here is the video I created.':kind==='pdf'?`I created **${artifact.title||'your PDF'}**.`:`I created **${artifact.title||'your slide deck'}**.`;setMessages(m=>m.map(x=>x.key===key?{role:'xeno',text:textReply,artifact}:x))}
    catch(e){setMessages(m=>m.filter(x=>x.key!==key));setText(prompt);setError(e.message);requestAnimationFrame(()=>inputRef.current?.focus())}finally{setBusy(false)}
  }

  async function inspect(id){try{setDecision(await api(`/learner/decisions/${id}`))}catch(e){setError(e.message)}}

async function newSession(){
  if(busy)return;
  const currentMode=mode;
  try{
    let row;
    if(currentOfflineMode()==='only'&&hasNativeLocalAI())row=createLocalConversation(currentMode);
    else{
      try{row=await api('/conversations',{method:'POST',body:JSON.stringify({mode:currentMode})})}
      catch(error){if(hasNativeLocalAI())row=createLocalConversation(currentMode);else throw error}
    }
    upsertCachedConversation(row);reset();setMode(currentMode);loaded.current=row.id;setConversationId(row.id);setMessages([]);setRetry(null);setDecision(null);setError('');setTranscriptionId(null);setGoal('');setLastPayload(null);nav(`/chat/${row.id}`);window.dispatchEvent(new CustomEvent('xeno:conversation-updated',{detail:{conversationId:row.id}}));
  }catch(e){setError(e.message)}
}
function keyDown(e){if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();if(text.trim()&&!busy&&!retry)send()}}
  function useStarter(prompt){setText(prompt);requestAnimationFrame(()=>inputRef.current?.focus())}

  return <section className={`chat-page ${isEmpty?'empty-chat':''}`}><div className="chat-workspace" ref={workspaceRef}>
    {isEmpty?<div className="empty-chat-center"><motion.div initial={{opacity:0,y:10}} animate={{opacity:1,y:0}} className="empty-heading"><img className="xeno-orb" src="/icons/croix-logo.png" alt=""/><h1>What can I help you learn?</h1><p>Ask in any language. Upload an image, PDF or audio file, or use Tools to create an image, video, PDF or slide deck.</p></motion.div><div className="starter-chips">{starterPrompts.map(({icon:Icon,label,prompt})=><button key={label} type="button" onClick={()=>useStarter(prompt)}><Icon size={15}/>{label}</button>)}</div></div>:
    <div className="conversation-stream" ref={streamRef} aria-live="polite"><div className="conversation-inner">{messages.map((m,i)=>m.role==='user'?<motion.div initial={{opacity:0,y:5}} animate={{opacity:1,y:0}} className="turn user-turn" key={m.key||i}><div className="user-bubble">{m.attachment&&<div className="uploaded-attachment"><b>{m.attachment.kind}</b><span>{m.attachment.name}</span></div>}<MarkdownRenderer text={m.text}/></div></motion.div>:<motion.div initial={{opacity:0,y:5}} animate={{opacity:1,y:0}} className="turn assistant-turn" key={m.key||i}><div className="assistant-content">{m.streaming&&!m.text?<div className="thinking-line"><span/><span/><span/></div>:m.text?<MarkdownRenderer text={m.text}/>:null}{m.artifact&&<ArtifactResult artifact={m.artifact}/>} {m.meta?.engine_metadata?.source_grounding?.length?<div className="source-grounding"><span>Used your library</span>{m.meta.engine_metadata.source_grounding.slice(0,3).map(s=><button key={s.source_id} onClick={()=>nav('/library')}>{s.title}</button>)}</div>:null} {m.meta?.engine_metadata?.demo_direct&&<small className="verification-note">AI-generated explanation · check important facts and results.</small>}{!m.streaming&&m.text&&<MessageActions text={m.text} decisionId={m.meta?.engine_metadata?.decision_id} onInspect={inspect} onRetry={i===messages.length-1&&lastPayload?()=>send('',lastPayload):null}/>}</div></motion.div>)}{busy&&<ActivitySummary meta={liveMeta} busy/>}</div></div>}

    {goal&&<div className="pending-learning-state">Your learning goal remains the same: {goal.replaceAll('-',' ')}</div>}
    {decision&&<details className="decision-panel" open><summary>Why Croix chose this action</summary><p>{decision.reason}</p><p><b>Action:</b> {decision.action.replaceAll('_',' ')} · <b>Evidence:</b> {decision.evidence_ids.join(', ')||'No accepted observations yet'}</p><p>{decision.limitation}</p></details>}
    {liveMeta?.engine_metadata?.adaptive_state?.waiting_for_answer&&<div className="pending-learning-state"><Brain size={14}/><span>Croix is waiting for your answer to the current learning check.</span></div>}
    <div className="composer-stack" ref={composerRef}><Suspense fallback={null}><CroixCompanion enabled={characterEnabled} busy={busy} mode={mode} latestMeta={liveMeta}/></Suspense><AnimatePresence>{error&&<motion.div className="composer-alert" role="alert" initial={{opacity:0,y:4}} animate={{opacity:1,y:0}} exit={{opacity:0}}>{error}</motion.div>}</AnimatePresence>{retry&&<button className="recovery-btn" disabled={busy} onClick={()=>send('',retry)}><RefreshCw size={14}/> Retry or recover saved turn</button>}
      <div className="chat-composer" onDrop={e=>{e.preventDefault();const f=e.dataTransfer.files?.[0];if(f)upload(f,'')}} onDragOver={e=>e.preventDefault()} onPaste={e=>{const f=[...(e.clipboardData?.files||[])].find(x=>x.type.startsWith('image/'));if(f){e.preventDefault();upload(f,'')}}}>
        {mode==='exam'&&<label className="exam-minutes">Minutes available<input aria-label="Minutes available" inputMode="numeric" type="number" min="1" max="1440" value={minutes} onChange={e=>setMinutes(e.target.value)}/></label>}
        <MultimodalDock busy={busy||!!retry} onUpload={upload} onCreate={create}/><textarea ref={inputRef} aria-label="Your answer or question" value={text} maxLength={8000} disabled={busy||!!retry} onChange={e=>{setText(e.target.value);autoSize()}} onKeyDown={keyDown} placeholder="Message Croix" rows="1"/>
        <details className="reasoning-steps"><summary>Show your working / notes (optional)</summary><label>One step or note per line<textarea aria-label="Working or notes" value={steps} maxLength={12000} disabled={busy||!!retry} onChange={e=>setSteps(e.target.value)} placeholder={'What I tried…\nWhere I got stuck…'}/></label></details>
        <div className="composer-footer"><div className="composer-left"><span className="composer-hint">Enter to send · Shift+Enter for newline</span></div><div className="composer-right">{VoiceControl&&<VoiceControl onTranscript={v=>{setText(v);requestAnimationFrame(autoSize)}} speakingText={latestAssistant}/>} {busy?<button className="send-button stop" type="button" onClick={()=>{controller.current?.abort();cancelNativeGeneration().catch(()=>{})}} aria-label="Stop generating"><Square size={14} fill="currentColor"/></button>:<button className="send-button" type="button" disabled={!!retry||!text.trim()} onClick={()=>send()} aria-label="Submit"><ArrowUp size={17}/></button>}</div></div>
      </div><div className="composer-under"><div>{conversationId&&<><button disabled={busy||!!retry} onClick={()=>send('hint')}><Lightbulb size={13}/> Ask for a hint</button><button disabled={busy} onClick={newSession}>New chat</button></>}</div><span>Croix can make mistakes. Check important results.</span></div>
    </div>
  </div></section>
}
