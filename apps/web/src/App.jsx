import React,{lazy,Suspense,useEffect,useMemo,useRef,useState} from 'react';
import {Routes,Route,NavLink,Navigate,useLocation,useNavigate,useSearchParams,Link} from 'react-router-dom';
import {AnimatePresence,motion} from 'framer-motion';
import {Activity,Archive,BookOpen,CalendarClock,Check,CheckCircle2,ChevronDown,ChevronRight,Eye,EyeOff,Flag,History,KeyRound,LayoutDashboard,LockKeyhole,LogOut,Mail,Menu,Mic,MicOff,Moon,MoreHorizontal,Network,PanelLeftClose,PanelLeftOpen,Pencil,Plus,Search,Settings,Share2,ShieldCheck,Sparkles,Sun,UserRoundSearch,Volume2,VolumeX,Trash2} from 'lucide-react';
import {Skeleton} from './components/ui/Skeleton';
import {useToast} from './components/ui/Toast';
import {api,refreshSession,setAccessToken} from './lib/api';
import {deleteCachedConversation,getCachedConversations,mergeCachedConversations,setChatCacheScope,upsertCachedConversation,createLocalConversation,reconcileCachedConversations} from './lib/chatCache';
import {clearDeviceMemory,deleteConversationMemory} from './lib/deviceMemory';
import {hasNativeLocalAI} from './lib/mobileLocalAI';
import MobileLocalModelSettings from './components/MobileLocalModelSettings';
import ServerConnectionSettings from './components/ServerConnectionSettings';
import MemorySettings from './components/MemorySettings';
import {useXenoSession} from './store/xenoSession';

const LearningMapPage=lazy(()=>import('./pages/LearningMapPage'));
const KnowledgeMapPage=lazy(()=>import('./pages/KnowledgeMapPage'));
const Learn=lazy(()=>import('./pages/LearnPage'));
const ProgressPage=lazy(()=>import('./pages/ProgressPage'));
const DiagnosticsPage=lazy(()=>import('./pages/DiagnosticsPage'));
const ProofLabPage=lazy(()=>import('./pages/ProofLabPage'));
const ProviderKeysPage=lazy(()=>import('./pages/ProviderKeysPage'));
const LibraryPage=lazy(()=>import('./pages/LibraryPage'));
const GoalsPage=lazy(()=>import('./pages/GoalsPage'));
const UnderstandMePage=lazy(()=>import('./pages/UnderstandMePage'));
const ReviewsPage=lazy(()=>import('./pages/ReviewsPage'));
const OpenBooksPage=lazy(()=>import('./pages/OpenBooksPage'));

const navItems=[
  {to:'/library',label:'Learning Library',icon:BookOpen},
  {to:'/open-books',label:'Open Books',icon:BookOpen},
  {to:'/goals',label:'Goals',icon:Flag},
  {to:'/understand-me',label:'Understand Me',icon:UserRoundSearch},
  {to:'/reviews',label:'Review Plan',icon:CalendarClock},
  {to:'/learning-map',label:'Learning Map',icon:Network},
  {to:'/knowledge',label:'Knowledge Gaps',icon:Network},
  {to:'/progress',label:'Learning Progress',icon:LayoutDashboard},
  {to:'/diagnostics',label:'Diagnostics',icon:Activity},
  {to:'/proofs',label:'Math Proof Lab',icon:ShieldCheck},
  {to:'/providers',label:'API Keys',icon:KeyRound},
];
const modeInfo={curious:['Curious','Explore concepts deeply'],exam:['Exam','Focused, time-aware help'],rescue:['Rescue','Small steps when you are stuck']};

function safeJson(key,fallback){try{return JSON.parse(localStorage.getItem(key)||JSON.stringify(fallback))}catch{return fallback}}
function initials(email=''){return (email.split('@')[0]?.slice(0,2)||'CR').toUpperCase()}
function displayName(email=''){const raw=email.split('@')[0]||'Learner';return raw.replace(/[._-]+/g,' ').replace(/\b\w/g,c=>c.toUpperCase())}
function groupConversations(rows){
  const now=new Date();const day=24*60*60*1000;
  const startToday=new Date(now.getFullYear(),now.getMonth(),now.getDate()).getTime();
  const groups={Today:[],Yesterday:[],'Previous 7 days':[],Older:[]};
  for(const row of rows){const t=new Date(row.updated_at||row.created_at||0).getTime();const diff=startToday-t;if(diff<=0)groups.Today.push(row);else if(diff<=day)groups.Yesterday.push(row);else if(diff<=7*day)groups['Previous 7 days'].push(row);else groups.Older.push(row)}
  return Object.entries(groups).filter(([,items])=>items.length);
}

function ThemeToggle({theme,setTheme}){
  const prefersDark=typeof window!=='undefined'&&typeof window.matchMedia==='function'&&window.matchMedia('(prefers-color-scheme: dark)').matches;
  const resolved=theme==='system'?(prefersDark?'dark':'light'):theme;
  return <button className="icon-button" onClick={()=>setTheme(resolved==='dark'?'light':'dark')} aria-label="Toggle theme" title={`Theme: ${theme}`}>{resolved==='dark'?<Sun size={17}/>:<Moon size={17}/>}</button>
}
function RouteLoader(){return <div className="route-loader"><span/><p>Loading Croix…</p></div>}
function speechLanguage(text=''){
  if(/[\u0B80-\u0BFF]/.test(text))return 'ta-IN';
  if(/[\u0900-\u097F]/.test(text))return 'hi-IN';
  if(/[\u0C00-\u0C7F]/.test(text))return 'te-IN';
  if(/[\u0980-\u09FF]/.test(text))return 'bn-IN';
  if(/[\u0D00-\u0D7F]/.test(text))return 'ml-IN';
  if(/[\u0600-\u06FF]/.test(text))return 'ar-SA';
  if(/[\u4E00-\u9FFF]/.test(text))return 'zh-CN';
  if(/[\u3040-\u30FF]/.test(text))return 'ja-JP';
  if(/[\uAC00-\uD7AF]/.test(text))return 'ko-KR';
  return navigator.language||document.documentElement.lang||'en-US';
}
function VoiceControl({onTranscript,speakingText}){
  const {toast}=useToast();const [listening,setListening]=useState(false);const [speaking,setSpeaking]=useState(false);const recognition=useRef(null);
  const supported=typeof window!=='undefined'&&('SpeechRecognition' in window||'webkitSpeechRecognition' in window);
  function listen(){if(localStorage.getItem('croix-offline-mode')==='only')return toast('Use Tools → Record audio for the installed local transcription or on-device model. Browser speech recognition is disabled in Offline Only.','info');if(!supported)return toast('Voice recognition is not available in this browser. Try Chrome or Edge.','warning');const R=window.SpeechRecognition||window.webkitSpeechRecognition;const r=new R();r.lang=navigator.language||document.documentElement.lang||'en-US';r.interimResults=false;r.onstart=()=>setListening(true);r.onend=()=>setListening(false);r.onerror=()=>setListening(false);r.onresult=e=>onTranscript(e.results[0][0].transcript);recognition.current=r;r.start()}
  function speak(){if(!('speechSynthesis' in window))return toast('Speech output is unavailable in this browser.','warning');if(speaking){speechSynthesis.cancel();setSpeaking(false);return}if(!speakingText)return toast('There is no Croix response to read yet.','info');const u=new SpeechSynthesisUtterance(speakingText);u.lang=speechLanguage(speakingText);u.rate=.96;u.onend=()=>setSpeaking(false);setSpeaking(true);speechSynthesis.speak(u)}
  return <div className="voice-controls"><button type="button" onClick={listen} className={listening?'active':''} title="Voice input" aria-label="Voice input">{listening?<MicOff size={16}/>:<Mic size={16}/>}</button><button type="button" onClick={speak} className={speaking?'active':''} title="Read latest response" aria-label="Read latest response">{speaking?<VolumeX size={16}/>:<Volume2 size={16}/>}</button></div>
}
function PasswordMeter({value}){const checks=[/[a-z]/.test(value),/[A-Z]/.test(value),/\d/.test(value),/[^A-Za-z0-9]/.test(value),value.length>=10];const score=checks.filter(Boolean).length;return <div className="password-meter"><div>{Array.from({length:5},(_,i)=><i className={i<score?'on':''} key={i}/>)}</div><small>{score<=2?'Use a stronger password':score<5?'Almost strong':'Strong password'}</small></div>}

function AuthLayout({children,title,subtitle}){
  return <main className="auth-page">
    <section className="auth-brand-panel">
      <Link className="brand" to="/auth/login"><img src="/icons/croix-logo.png" alt=""/><b>CROIX</b></Link>
      <div className="auth-brand-copy"><span className="eyebrow">ADAPTIVE LEARNING INTELLIGENCE</span><h1>{title}</h1><p>{subtitle}</p><div className="auth-proof"><div><Check size={15}/><span>Persistent learner history</span></div><div><Check size={15}/><span>Evidence-guided next steps</span></div><div><Check size={15}/><span>Secure account sessions</span></div></div></div>
      <p className="auth-brand-foot">Croix keeps the tutoring engine and learner evidence behind your authenticated account.</p>
    </section>
    <section className="auth-form-panel">{children}</section>
  </main>
}

function LoginPage({onAuth}){
  const {toast}=useToast();const nav=useNavigate();
  const [email,setEmail]=useState('');const [password,setPassword]=useState('');const [show,setShow]=useState(false);const [remember,setRemember]=useState(true);const [busy,setBusy]=useState(false);const [error,setError]=useState('');
  async function submit(e){e.preventDefault();setBusy(true);setError('');try{
    const d=await api('/auth/login',{method:'POST',body:JSON.stringify({email:email.trim(),password})});
    setAccessToken(d.access_token);sessionStorage.setItem('xeno-session-active','1');remember?localStorage.setItem('xeno-remember-device','1'):localStorage.removeItem('xeno-remember-device');setChatCacheScope(d.user?.id||d.user?.email);useXenoSession.getState().reset();localStorage.removeItem('croix-offline-workspace');localStorage.setItem('croix-last-profile',JSON.stringify(d.user));onAuth(d.user);toast('Signed in successfully','success');nav('/');
  }catch(err){setError(err.message)}finally{setBusy(false)}}
  return <AuthLayout title="Welcome back to Croix." subtitle="Sign in to continue your learning trail, conversations, progress and evidence-backed recommendations.">
    <motion.div className="auth-card" initial={{opacity:0,y:10}} animate={{opacity:1,y:0}}>
      <div className="auth-card-head"><span className="eyebrow">SIGN IN</span><h2>Continue learning</h2><p>Use the account you created for Croix.</p></div>
      <form onSubmit={submit}>
        <label>Email address<div className="input-shell"><Mail size={17}/><input autoComplete="email" type="email" required value={email} onChange={e=>setEmail(e.target.value)} placeholder="you@example.com"/></div></label>
        <label>Password<div className="input-shell"><LockKeyhole size={17}/><input autoComplete="current-password" type={show?'text':'password'} required value={password} onChange={e=>setPassword(e.target.value)} placeholder="Your password"/><button type="button" onClick={()=>setShow(v=>!v)} aria-label="Show password">{show?<EyeOff size={17}/>:<Eye size={17}/>}</button></div></label>
        <div className="auth-options"><label className="checkbox"><input type="checkbox" checked={remember} onChange={e=>setRemember(e.target.checked)}/><span><Check size={12}/></span>Remember this device</label><Link to="/forgot-password">Forgot password?</Link></div>
        {error&&<div className="auth-error" role="alert">{error}</div>}
        <button className="primary-button auth-submit" disabled={busy}>{busy?<span className="button-loader"/>:'Sign in'}<ChevronRight size={17}/></button>
      </form>
      {hasNativeLocalAI()&&<button className="primary-button" onClick={()=>{const saved=JSON.parse(localStorage.getItem('croix-last-profile')||'null');const profile=saved||{id:'device-local',email:'Device workspace'};setChatCacheScope(profile.id);localStorage.setItem('croix-offline-workspace','1');localStorage.setItem('croix-offline-mode','only');setAccessToken('');onAuth({...profile,offlineDevice:true});nav('/')}}>Open on-device workspace</button>}
      <p className="auth-switch">New to Croix? <Link to="/auth/signup">Create an account</Link></p>
      <ServerConnectionSettings/><small className="security-note"><ShieldCheck size={14}/> Authentication uses the existing Croix API, short-lived access tokens, and HttpOnly refresh cookies.</small>
    </motion.div>
  </AuthLayout>
}

function RegisterPage({onAuth}){
  const {toast}=useToast();const nav=useNavigate();const [email,setEmail]=useState('');const [password,setPassword]=useState('');const [confirm,setConfirm]=useState('');const [show,setShow]=useState(false);const [busy,setBusy]=useState(false);const [error,setError]=useState('');
  const valid=useMemo(()=>password.length>=10&&/[A-Z]/.test(password)&&/[a-z]/.test(password)&&/\d/.test(password)&&/[^A-Za-z0-9]/.test(password)&&password===confirm,[password,confirm]);
  async function submit(e){e.preventDefault();if(!valid){setError('Use 10+ characters with uppercase, lowercase, number, special character, and matching confirmation.');return}setBusy(true);setError('');try{const d=await api('/auth/register',{method:'POST',body:JSON.stringify({email:email.trim(),password})});setAccessToken(d.access_token);sessionStorage.setItem('xeno-session-active','1');localStorage.setItem('xeno-remember-device','1');setChatCacheScope(d.user?.id||d.user?.email);useXenoSession.getState().reset();localStorage.removeItem('croix-offline-workspace');localStorage.setItem('croix-last-profile',JSON.stringify(d.user));onAuth(d.user);toast('Account created','success');nav('/')}catch(err){setError(err.message)}finally{setBusy(false)}}
  return <AuthLayout title="Create your Croix account." subtitle="Your account keeps conversations, learner evidence and progress connected to the same private workspace."><motion.div className="auth-card" initial={{opacity:0,y:10}} animate={{opacity:1,y:0}}><div className="auth-card-head"><span className="eyebrow">CREATE ACCOUNT</span><h2>Start your workspace</h2><p>Registration connects directly to Croix's existing authentication backend.</p></div><form onSubmit={submit}><label>Email address<div className="input-shell"><Mail size={17}/><input autoComplete="email" type="email" required value={email} onChange={e=>setEmail(e.target.value)} placeholder="you@example.com"/></div></label><label>Create password<div className="input-shell"><LockKeyhole size={17}/><input autoComplete="new-password" type={show?'text':'password'} required value={password} onChange={e=>setPassword(e.target.value)} placeholder="10+ strong characters"/><button type="button" onClick={()=>setShow(v=>!v)} aria-label="Show password">{show?<EyeOff size={17}/>:<Eye size={17}/>}</button></div><PasswordMeter value={password}/></label><label>Confirm password<div className={`input-shell ${confirm&&confirm===password?'valid':''}`}><CheckCircle2 size={17}/><input autoComplete="new-password" type="password" required value={confirm} onChange={e=>setConfirm(e.target.value)} placeholder="Repeat password"/></div></label>{error&&<div className="auth-error" role="alert">{error}</div>}<button className="primary-button auth-submit" disabled={busy}>{busy?<span className="button-loader"/>:'Create account'}<ChevronRight size={17}/></button></form><p className="auth-switch">Already have an account? <Link to="/auth/login">Sign in</Link></p></motion.div></AuthLayout>
}

function ForgotPage(){const {toast}=useToast();const [email,setEmail]=useState('');const [sent,setSent]=useState(false);const [busy,setBusy]=useState(false);async function submit(e){e.preventDefault();setBusy(true);try{await api('/auth/password-reset/request',{method:'POST',body:JSON.stringify({email})});setSent(true);toast('Recovery request accepted','success')}catch(e){toast(e.message,'warning')}finally{setBusy(false)}}return <AuthLayout title="Recover your Croix account." subtitle="If the address belongs to an account, Croix sends a time-limited password reset link."><div className="auth-card"><div className="auth-card-head"><span className="eyebrow">ACCOUNT RECOVERY</span><h2>{sent?'Check your inbox':'Reset password'}</h2><p>{sent?'If the account exists, a recovery link has been sent.':'Enter the email connected to your workspace.'}</p></div>{!sent&&<form onSubmit={submit}><label>Email address<div className="input-shell"><Mail size={17}/><input type="email" required value={email} onChange={e=>setEmail(e.target.value)} placeholder="you@example.com"/></div></label><button className="primary-button auth-submit" disabled={busy}>Send recovery link<ChevronRight size={17}/></button></form>}<p className="auth-switch"><Link to="/auth/login">Back to sign in</Link></p></div></AuthLayout>}
function ResetPage(){const [params]=useSearchParams();const nav=useNavigate();const {toast}=useToast();const [password,setPassword]=useState('');const [confirm,setConfirm]=useState('');const [busy,setBusy]=useState(false);const token=params.get('token');async function submit(e){e.preventDefault();if(password!==confirm||password.length<10)return toast('Passwords must match and contain at least 10 characters','warning');setBusy(true);try{await api('/auth/password-reset/confirm',{method:'POST',body:JSON.stringify({token,password})});toast('Password reset complete','success');nav('/auth/login')}catch(e){toast(e.message,'warning')}finally{setBusy(false)}}return <AuthLayout title="Choose a new password." subtitle="A successful reset revokes existing refresh sessions for the account."><div className="auth-card"><div className="auth-card-head"><span className="eyebrow">SECURE RESET</span><h2>New password</h2></div><form onSubmit={submit}><label>New password<div className="input-shell"><LockKeyhole size={17}/><input type="password" value={password} onChange={e=>setPassword(e.target.value)} required/></div><PasswordMeter value={password}/></label><label>Confirm password<div className="input-shell"><CheckCircle2 size={17}/><input type="password" value={confirm} onChange={e=>setConfirm(e.target.value)} required/></div></label><button className="primary-button auth-submit" disabled={busy||!token}>Update password<ChevronRight size={17}/></button></form></div></AuthLayout>}
function VerifyPage(){const [p]=useSearchParams();const [state,setState]=useState('Verifying…');useEffect(()=>{const t=p.get('token');if(t)api(`/auth/verify?token=${encodeURIComponent(t)}`,{method:'POST'}).then(()=>setState('Verified. Your workspace is ready.')).catch(e=>setState(e.message));else setState('Verification token missing.')},[]);return <AuthLayout title="Verify your Croix account." subtitle="Email verification helps protect persistent learning history."><div className="auth-card verify-card"><ShieldCheck size={34}/><h2>{state}</h2><p className="auth-switch"><Link to="/auth/login">Return to sign in</Link></p></div></AuthLayout>}

function ConversationMenu({row,onClose,onRename,onArchive,onDelete}){
  const {toast}=useToast();const nav=useNavigate();
  async function share(){const url=`${location.origin}/chat/${row.id}`;try{await navigator.clipboard.writeText(url);toast('Private link copied. Sign in to your account to open it.','success')}catch{toast('Could not copy the link','warning')}onClose()}
  return <div className="conversation-menu" onClick={e=>e.stopPropagation()}>
    <button onClick={()=>{nav(`/chat/${row.id}`);onClose()}}><Sparkles size={14}/>Open</button>
    <button onClick={()=>{onRename(row);onClose()}}><Pencil size={14}/>Rename</button>
    <button onClick={share}><Share2 size={14}/>Share</button>
    <button onClick={()=>{onArchive(row.id);onClose()}}><Archive size={14}/>Archive</button>
    <button className="danger-menu-item" onClick={()=>{onDelete(row);onClose()}}><Trash2 size={14}/>Delete</button>
  </div>
}

export function Sidebar({collapsed,mobileOpen,setMobileOpen,rows,setRows,onNewChat,onSearch,onDeleteChat,user,dock,setDock}){
  const nav=useNavigate();const loc=useLocation();const {toast}=useToast();
  const [menu,setMenu]=useState(null),[showArchived,setShowArchived]=useState(false),[limit,setLimit]=useState(100);
  const visible=rows.filter(r=>!!r.archived===showArchived);
  const pinned=visible.filter(r=>r.pinned),rest=visible.filter(r=>!r.pinned);
  const groups=[...(pinned.length?[['Pinned',pinned]]:[]),...groupConversations(rest.slice(0,limit))];
  async function update(row,changes){try{
    const next=row.local_only?{...row,...changes}:await api(`/conversations/${row.id}`,{method:'PATCH',body:JSON.stringify({...changes,expected_state_version:row.state_version})});
    upsertCachedConversation({...row,...next});setRows(getCachedConversations());
  }catch(e){toast(e.message,'warning')}}
  function rename(row){const title=prompt('Rename conversation',row.title);if(title?.trim())update(row,{title:title.trim()})}
  return <>
    <aside aria-label="Main navigation" className={`app-sidebar ${collapsed?'collapsed':''} ${mobileOpen?'mobile-open':''}`}>
      <div className="sidebar-top"><button className="brand sidebar-brand" onClick={onNewChat}><img src="/icons/croix-logo.png" alt=""/><b>CROIX</b></button>
      {!collapsed&&<button className="icon-button" onClick={()=>setDock(dock==='left'?'right':'left')} aria-label={`Dock sidebar ${dock==='left'?'right':'left'}`} title={`Dock sidebar ${dock==='left'?'right':'left'}`}><PanelLeftOpen size={17}/></button>}</div>
      <div className="sidebar-scroll" tabIndex={0} aria-label="Navigation and chat history">
        <div className="sidebar-primary"><button className="sidebar-action" onClick={onNewChat}><Plus size={18}/><span>New chat</span></button><button className="sidebar-action" onClick={onSearch}><Search size={18}/><span>Search chats</span><kbd>⌘K</kbd></button></div>
        <details className={`sidebar-tools ${collapsed?'compact':''}`} open><summary>Learning tools</summary>{navItems.map(({to,label,icon:Icon})=><NavLink key={to} to={to} title={label}><Icon size={17}/><span>{label}</span></NavLink>)}</details>
        {!collapsed&&<button className="sidebar-action archive-toggle" onClick={()=>setShowArchived(v=>!v)}><Archive size={16}/>{showArchived?'Show active chats':'Archived chats'}</button>}
        {!collapsed&&groups.map(([label,items])=><section className="history-section" key={label}><h3>{label}</h3>{items.map(row=><div className={`conversation-item-wrap ${loc.pathname===`/chat/${row.id}`?'active':''}`} key={row.id}><button className="conversation-item" onClick={()=>{useXenoSession.getState().setMode(row.mode);useXenoSession.getState().setLiveMeta(null);nav(`/chat/${row.id}`)}} title={row.title}><span>{row.title||'Untitled chat'}</span></button><button className="conversation-more" onClick={()=>setMenu(menu===row.id?null:row.id)} aria-label={`Actions for ${row.title}`} aria-expanded={menu===row.id}><MoreHorizontal size={15}/></button>{menu===row.id&&<div className="conversation-menu"><button onClick={()=>{rename(row);setMenu(null)}}>Rename</button><button onClick={()=>{update(row,{pinned:!row.pinned});setMenu(null)}}>{row.pinned?'Unpin':'Pin'}</button><button onClick={()=>{update(row,{archived:!row.archived});setMenu(null)}}>{row.archived?'Restore':'Archive'}</button><button className="danger-menu-item" onClick={()=>{onDeleteChat(row);setMenu(null)}}>Delete</button></div>}</div>)}</section>)}
        {!collapsed&&rest.length>limit&&<button className="sidebar-action" onClick={()=>setLimit(n=>n+100)}>Load 100 more chats ({rest.length-limit} remaining)</button>}
      </div>
      <div className="sidebar-footer"><NavLink to="/settings" className="sidebar-action"><Settings size={18}/><span>Settings</span></NavLink><div className="sidebar-user"><span className="avatar">{initials(user?.email)}</span><div><b>{displayName(user?.email)}</b><small>{user?.email}</small></div></div></div>
    </aside>
    {mobileOpen&&<button className="sidebar-backdrop" onClick={()=>setMobileOpen(false)} aria-label="Close sidebar"/>}
  </>
}

function SearchModal({open,onClose,rows,onOpen}){
  const [query,setQuery]=useState('');const [index,setIndex]=useState(0);const aliases=safeJson('xeno-conversation-aliases',{});
  const results=useMemo(()=>rows.filter(r=>(aliases[r.id]||r.title||'').toLowerCase().includes(query.toLowerCase())).slice(0,12),[rows,query]);
  useEffect(()=>{setIndex(0)},[query]);
  function key(e){if(e.key==='Escape')onClose();if(e.key==='ArrowDown'){e.preventDefault();setIndex(i=>Math.min(results.length-1,i+1))}if(e.key==='ArrowUp'){e.preventDefault();setIndex(i=>Math.max(0,i-1))}if(e.key==='Enter'&&results[index])onOpen(results[index])}
  return <AnimatePresence>{open&&<motion.div className="modal-backdrop" initial={{opacity:0}} animate={{opacity:1}} exit={{opacity:0}} onMouseDown={onClose}><motion.div className="search-modal" initial={{opacity:0,y:-8,scale:.99}} animate={{opacity:1,y:0,scale:1}} exit={{opacity:0,y:-8}} onMouseDown={e=>e.stopPropagation()}><div className="search-input"><Search size={18}/><input autoFocus value={query} onChange={e=>setQuery(e.target.value)} onKeyDown={key} placeholder="Search conversation titles"/><kbd>ESC</kbd></div><div className="search-results">{results.length?results.map((r,i)=><button className={i===index?'active':''} key={r.id} onMouseEnter={()=>setIndex(i)} onClick={()=>onOpen(r)}><History size={15}/><span><b>{aliases[r.id]||r.title}</b><small>{new Date(r.updated_at||r.created_at).toLocaleDateString()}</small></span><ChevronRight size={14}/></button>):<div className="search-empty">No matching conversations.</div>}</div><footer><span>↑ ↓ navigate</span><span>Enter open</span><span>Esc close</span></footer></motion.div></motion.div>}</AnimatePresence>
}

function Topbar({theme,setTheme,user,onLogout,onOpenSidebar,collapsed,onToggleSidebar}){
  const {mode,setMode,conversationId}=useXenoSession();const [modes,setModes]=useState(false);const [profile,setProfile]=useState(false);const {toast}=useToast();
  const current=modeInfo[mode]||modeInfo.curious;
  async function share(){if(!conversationId)return toast('Start a conversation before sharing it.','info');try{await navigator.clipboard.writeText(`${location.origin}/chat/${conversationId}`);toast('Private link copied. Sign in to your account to open it.','success')}catch{toast('Could not copy the link','warning')}}
  return <header className="app-topbar">
    <div className="topbar-left"><button className="mobile-menu icon-button" onClick={onOpenSidebar} aria-label="Open navigation"><Menu size={18}/></button><button className="desktop-sidebar-toggle icon-button" onClick={onToggleSidebar} aria-label={collapsed?'Expand sidebar':'Collapse sidebar'} title={collapsed?'Expand sidebar':'Collapse sidebar'}>{collapsed?<PanelLeftOpen size={18}/>:<PanelLeftClose size={18}/>}</button><div className="model-selector-wrap"><button className="model-selector" onClick={()=>setModes(v=>!v)}><span><b>Croix</b><small>{current[0]}</small></span><ChevronDown size={14}/></button>{modes&&<div className="model-menu">{Object.entries(modeInfo).map(([key,[label,desc]])=><button key={key} className={mode===key?'active':''} onClick={()=>{setMode(key);setModes(false)}}><span className="model-dot"/><span><b>{label}</b><small>{desc}</small></span>{mode===key&&<Check size={14}/>}</button>)}</div>}</div></div>
    <div className="topbar-actions"><button className="topbar-text-button" onClick={share}><Share2 size={15}/><span>Copy link</span></button><ThemeToggle theme={theme} setTheme={setTheme}/><div className="profile-wrap"><button className="profile-button" onClick={()=>setProfile(v=>!v)}>{initials(user?.email)}</button>{profile&&<div className="profile-menu"><div className="profile-summary"><span className="avatar">{initials(user?.email)}</span><div><b>{displayName(user?.email)}</b><small>{user?.email}</small></div></div><NavLink to="/settings" onClick={()=>setProfile(false)}><Settings size={15}/>Settings</NavLink><button onClick={onLogout}><LogOut size={15}/>Log out</button></div>}</div></div>
  </header>
}

function Shell({theme,setTheme,user,onLogout,children}){
  const [dock,setDock]=useState(()=>localStorage.getItem('croix-sidebar-dock')||'left');
  useEffect(()=>{localStorage.setItem('croix-sidebar-dock',dock);document.documentElement.dataset.dock=dock},[dock]);
  const [collapsed,setCollapsed]=useState(()=>localStorage.getItem('xeno-sidebar')==='collapsed');const [mobileOpen,setMobileOpen]=useState(false);const [search,setSearch]=useState(false);const [rows,setRows]=useState(()=>getCachedConversations());const nav=useNavigate();const loc=useLocation();const {toast}=useToast();
  async function load(){try{const server=await api('/conversations');setRows(reconcileCachedConversations(server))}catch{setRows(getCachedConversations())}}
  useEffect(()=>{load();const h=()=>load();window.addEventListener('xeno:conversation-updated',h);return()=>window.removeEventListener('xeno:conversation-updated',h)},[]);
  useEffect(()=>{localStorage.setItem('xeno-sidebar',collapsed?'collapsed':'open')},[collapsed]);
  useEffect(()=>{setMobileOpen(false)},[loc.pathname]);
  useEffect(()=>{const h=e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();setSearch(true)}if((e.ctrlKey||e.metaKey)&&e.shiftKey&&e.key.toLowerCase()==='o'){e.preventDefault();newChat()}if(e.key==='Escape'){setSearch(false);setMobileOpen(false)}};addEventListener('keydown',h);return()=>removeEventListener('keydown',h)});
  async function newChat(){
    const currentMode=useXenoSession.getState().mode||'curious';
    try{
      let row;
      if(hasNativeLocalAI()&&localStorage.getItem('croix-offline-mode')==='only')row=createLocalConversation(currentMode);
      else try{row=await api('/conversations',{method:'POST',body:JSON.stringify({mode:currentMode})})}catch(error){if(hasNativeLocalAI())row=createLocalConversation(currentMode);else throw error}

      upsertCachedConversation(row);setRows(mergeCachedConversations([row]));
      useXenoSession.getState().reset();useXenoSession.getState().setMode(currentMode);
      nav(`/chat/${row.id}`);
      window.dispatchEvent(new CustomEvent('croix:new-chat',{detail:{conversationId:row.id}}));
    }catch(e){toast(e.message||'Could not create a new chat','warning')}
  }
  async function deleteChat(row){
    if(!confirm(`Delete "${row.title||'this chat'}"? This removes the saved chat from Croix and this device.`))return;
    try{if(!row.local_only)await api(`/conversations/${row.id}`,{method:'DELETE'})}catch(e){if(e.status!==404)return toast(e.message,'warning')}
    deleteCachedConversation(row.id);await deleteConversationMemory(row.id).catch(()=>{});setRows(getCachedConversations());
    if(loc.pathname===`/chat/${row.id}`){useXenoSession.getState().reset();await newChat()}
    toast('Chat deleted','success');
  }
  function openConversation(row){useXenoSession.getState().setMode(row.mode);useXenoSession.getState().setLiveMeta(null);setSearch(false);nav(`/chat/${row.id}`)}
  return <div className={`app-shell dock-${dock} ${collapsed?'sidebar-is-collapsed':''}`}><Sidebar dock={dock} setDock={setDock} collapsed={collapsed} setCollapsed={setCollapsed} mobileOpen={mobileOpen} setMobileOpen={setMobileOpen} rows={rows} setRows={setRows} onNewChat={newChat} onSearch={()=>setSearch(true)} onDeleteChat={deleteChat} user={user}/><div className="app-main"><Topbar theme={theme} setTheme={setTheme} user={user} onLogout={onLogout} onOpenSidebar={()=>setMobileOpen(true)} collapsed={collapsed} onToggleSidebar={()=>setCollapsed(v=>!v)}/><main className="app-content">{user?.offlineDevice&&<p className="offline-workspace-banner">On-device workspace · server account is not connected. <button onClick={onLogout}>Sign in to reconnect</button></p>}<Suspense fallback={<RouteLoader/>}>{children}</Suspense></main></div><SearchModal open={search} onClose={()=>setSearch(false)} rows={rows} onOpen={openConversation}/></div>
}

function HistoryPage(){const nav=useNavigate();const {setConversationId,setMode,setLiveMeta}=useXenoSession();const [rows,setRows]=useState(null);useEffect(()=>{api('/conversations').then(setRows).catch(()=>setRows([]))},[]);return <section className="dashboard-page page-enter"><header className="page-heading"><span className="eyebrow">CONVERSATION HISTORY</span><h1>Your learning trail</h1><p>Open a previous conversation to continue from the learner state saved by Croix.</p></header><div className="history-grid">{rows===null?Array.from({length:5},(_,i)=><div className="history-card surface-card" key={i}><Skeleton className="skeleton-xs"/><Skeleton className="skeleton-lg"/><Skeleton className="skeleton-sm"/></div>):rows.length?rows.map(r=><button onClick={()=>{setMode(r.mode);setLiveMeta(null);nav(`/chat/${r.id}`)}} className="history-card surface-card" key={r.id}><div><span className="history-mode">{r.mode}</span><h3>{r.title}</h3><p>{r.target_concept?.replaceAll('-',' ')||'Open exploration'}</p></div><ChevronRight size={18}/></button>):<div className="empty-state surface-card"><History size={26}/><h3>No saved conversations yet</h3><p>Your conversations appear here after you send the first message.</p></div>}</div></section>}



function SettingsPage({user,theme,setTheme,accent,setAccent,onLogout}){
  const [tab,setTab]=useState('general');
  const [training,setTraining]=useState(false);
  const [saving,setSaving]=useState(false);
  const [memory,setMemory]=useState(null);
  const [offline,setOffline]=useState([]);
  const [offlineMode,setOfflineMode]=useState(()=>localStorage.getItem('croix-offline-mode')||'auto');
  const [offlineStatus,setOfflineStatus]=useState(null);
  const [installPrompt,setInstallPrompt]=useState(null);
  useEffect(()=>{Promise.allSettled([api('/memory'),api('/system/offline-models'),api('/system/offline-status')]).then(([m,o,s])=>{if(m.status==='fulfilled')setMemory(m.value);if(o.status==='fulfilled')setOffline(o.value.models||[]);if(s.status==='fulfilled')setOfflineStatus(s.value)})},[]);
  useEffect(()=>{localStorage.setItem('croix-offline-mode',offlineMode)},[offlineMode]);
  useEffect(()=>{const h=e=>{e.preventDefault();setInstallPrompt(e)};window.addEventListener('beforeinstallprompt',h);return()=>window.removeEventListener('beforeinstallprompt',h)},[]);
  const palettes=[
    ['xeno','Croix Forest','#408A71'],['plum','Plum','#853953'],['earth','Earth','#412D15'],['olive','Olive','#628141'],['crimson','Crimson','#D84040'],
    ['indigo','Indigo','#495579'],['scarlet','Scarlet','#FF0000'],['aqua','Aqua','#A2D5C6'],['teal','Teal','#1DCD9F'],['lime','Lime','#08CB00'],
    ['sagepaper','Sage Paper','#97A07A'],['ochresand','Ochre Sand','#C69E46'],['seafoam','Seafoam','#39A58D'],['neongrove','Neon Grove','#D9DE00'],['embermist','Ember Mist','#DF1A1A']
  ];
  async function setTrainingOptIn(enabled){setSaving(true);try{const d=await api('/privacy/training-opt-in',{method:'PATCH',body:JSON.stringify({enabled})});setTraining(!!d.training_opt_in)}catch{}finally{setSaving(false)}}
  const memoryTopics=memory?.topics?.slice(0,5)||[];
  return <section className="dashboard-page page-enter"><header className="page-heading"><span className="eyebrow">SETTINGS</span><h1>Workspace settings</h1><p>Personalize Croix's appearance, memory and offline behavior without changing your learner data.</p></header><div className="settings-layout"><nav className="settings-nav"><button className={tab==='general'?'active':''} onClick={()=>setTab('general')}>General</button><button className={tab==='personalization'?'active':''} onClick={()=>setTab('personalization')}>Personalization</button><button className={tab==='data'?'active':''} onClick={()=>setTab('data')}>Data controls</button><button className={tab==='security'?'active':''} onClick={()=>setTab('security')}>Security</button><button className={tab==='account'?'active':''} onClick={()=>setTab('account')}>Account</button><NavLink to="/providers">API keys</NavLink></nav><div className="settings-content">
    {tab==='general'&&<><section className="settings-section"><h2>General</h2><div className="setting-row"><div><b>Cross-chat memory</b><p>Croix keeps lightweight learner memory from your conversations so it can reuse main context across chats.</p></div><span className="status-pill">{memory?.profile?.topic_count||0} topics remembered</span></div><div className="setting-row"><div><b>Device conversation context</b><p>Completed chat messages are chunked into IndexedDB on this device. Relevant chunks can be reused as private local context even when older chats are not open.</p></div><button className="secondary-button" onClick={async()=>{await clearDeviceMemory();alert('Device conversation context cleared.')}}>Clear device memory</button></div><div className="setting-row"><div><b>Offline preference</b><p>Prefer local models when available, so Croix can still work when the internet is unavailable.</p></div><div className="segmented-control">{[['auto','Auto'],['prefer','Prefer local'],['only','Offline only']].map(([id,label])=><button key={id} className={offlineMode===id?'active':''} onClick={()=>setOfflineMode(id)}>{label}</button>)}</div><div className="setting-row"><div><b>Install Croix app</b><p>Install the responsive PWA on Android, iPhone/iPad, Windows or macOS for an app-like full-screen experience.</p></div><button className="secondary-button" disabled={!installPrompt} onClick={async()=>{if(!installPrompt)return;await installPrompt.prompt();setInstallPrompt(null)}}>{installPrompt?'Install app':'Use browser install menu'}</button></div></div></section><MemorySettings/><section className="settings-section"><h2>Memory snapshot</h2>{memoryTopics.length?<div className="mini-memory-list">{memoryTopics.map(item=><div key={item.id||item.slug} className="memory-pill"><b>{item.name}</b><small>{item.domain} · {item.status}</small></div>)}</div>:<p className="empty-copy">Your cross-chat memory will appear here after a few conversations.</p>}</section><section className="settings-section"><h2>Offline capability router</h2>{offlineStatus?.runtimes?.length?<div className="offline-runtime-status">{offlineStatus.runtimes.map(r=><span key={r.id} className={r.reachable?'online':''}><i/>{r.id.replaceAll('_',' ')} · {r.reachable?(r.installed===false?'model missing':r.loaded?'loaded':'available'):r.enabled?'not reachable':'disabled'}</span>)}</div>:null}<h3>Offline model suggestions</h3>{offline.length?<div className="offline-mini-grid">{offline.slice(0,4).map(item=><div key={item.id} className="surface-card"><b>{item.name}</b><small>{item.best_for}</small></div>)}</div>:<p className="empty-copy">Open API Keys to view the full offline model catalog.</p>}</section><ServerConnectionSettings/><MobileLocalModelSettings/></>}
    {tab==='personalization'&&<><section className="settings-section"><h2>Personalization</h2><div className="setting-row"><div><b>Theme</b><p>Use your system theme or select one manually.</p></div><div className="segmented-control">{['system','light','dark'].map(t=><button key={t} className={theme===t?'active':''} onClick={()=>setTheme(t)}>{t}</button>)}</div></div><div className="setting-row accent-setting"><div><b>Accent color</b><p>Use any of your supplied palettes in both light and dark mode.</p></div><div className="accent-swatches">{palettes.map(([id,label,color])=><button key={id} className={accent===id?'active':''} onClick={()=>setAccent(id)} title={label} aria-label={`Use ${label} accent`} style={{'--swatch':color}}><span/>{accent===id&&<Check size={12}/>}</button>)}</div></div><div className="setting-row"><div><b>Response language</b><p>Croix automatically replies in the learner's latest language or natural language mix.</p></div><span className="status-pill">Auto · multilingual</span></div></section></>}
    {tab==='data'&&<><section className="settings-section"><h2>Data controls</h2><div className="setting-row"><div><b>Training data opt-in</b><p>Keep this off if you do not want your learning data used for future training examples.</p></div><div className="segmented-control"><button className={!training?'active':''} disabled={saving} onClick={()=>setTrainingOptIn(false)}>Off</button><button className={training?'active':''} disabled={saving} onClick={()=>setTrainingOptIn(true)}>On</button></div></div><div className="setting-row"><div><b>Conversation memory</b><p>Knowledge-gap topics and recent learning context are stored so Croix can continue across chats.</p></div><span className="status-pill">Enabled</span></div></section></>}
    {tab==='security'&&<><section className="settings-section"><h2>Security</h2><div className="setting-row"><div><b>Session security</b><p>Your account uses access and refresh tokens with protected browser storage.</p></div><span className="status-pill">Protected</span></div><div className="setting-row"><div><b>Provider keys</b><p>Personal model provider keys are encrypted at rest on the backend.</p></div><NavLink className="secondary-button" to="/providers"><KeyRound size={15}/>Manage API keys</NavLink></div></section></>}
    {tab==='account'&&<><section className="settings-section"><h2>Account</h2><div className="setting-row"><div><b>Signed in as</b><p>{user?.email}</p></div><span className="status-pill">Protected</span></div><div className="setting-row danger-row"><div><b>Sign out</b><p>End this browser session. Your saved learning memory remains in your account.</p></div><button className="secondary-button" onClick={onLogout}><LogOut size={15}/>Sign out</button></div></section></>}
  </div></div></section>
}

export default function App(){
  const [theme,setTheme]=useState(()=>localStorage.getItem('xeno-theme')||'system');const [accent,setAccent]=useState(()=>localStorage.getItem('xeno-accent')||'xeno');const [user,setUser]=useState(undefined);const loc=useLocation();const requireAuth=import.meta.env.VITE_REQUIRE_AUTH!=='false';
  useEffect(()=>{if(user)setChatCacheScope(user.id||user.email)},[user]);
  useEffect(()=>{localStorage.setItem('xeno-theme',theme);const canMatch=typeof window.matchMedia==='function';const resolve=()=>theme==='system'?((canMatch&&window.matchMedia('(prefers-color-scheme:dark)').matches)?'dark':'light'):theme;document.documentElement.dataset.theme=resolve();if(!canMatch)return undefined;const mq=window.matchMedia('(prefers-color-scheme:dark)');const h=()=>{if(theme==='system')document.documentElement.dataset.theme=resolve()};mq.addEventListener?.('change',h);return()=>mq.removeEventListener?.('change',h)},[theme]);
  useEffect(()=>{localStorage.setItem('xeno-accent',accent);document.documentElement.dataset.accent=accent},[accent]);
  useEffect(()=>{if(hasNativeLocalAI()&&localStorage.getItem('croix-offline-workspace')==='1'){const p=JSON.parse(localStorage.getItem('croix-last-profile')||'null')||{id:'device-local',email:'Device workspace'};setUser({...p,offlineDevice:true});return}const remembered=localStorage.getItem('xeno-remember-device')==='1';const active=sessionStorage.getItem('xeno-session-active')==='1';if(!remembered&&!active){api('/auth/logout',{method:'POST'}).catch(()=>{}).finally(()=>setUser(null));return}refreshSession().then(d=>{if(d?.user)sessionStorage.setItem('xeno-session-active','1');setUser(d?.user||null)})},[]);
  async function logout(){try{await api('/auth/logout',{method:'POST'})}catch{}setAccessToken('');useXenoSession.getState().reset();sessionStorage.removeItem('xeno-session-active');localStorage.removeItem('xeno-remember-device');localStorage.removeItem('croix-offline-workspace');localStorage.removeItem('croix-last-profile');setUser(null)}
  const authRoute=['/auth/login','/auth/signup','/login','/register','/forgot-password','/reset','/verify'].includes(loc.pathname);
  if(user===undefined&&!authRoute)return <div className="boot-screen"><img className="xeno-orb" src="/icons/croix-logo.png" alt="CROIX"/><div className="boot-progress"><i/></div><small>Opening Croix</small></div>;
  return <Routes>
    <Route path="/auth/login" element={user?<Navigate to="/" replace/>:<LoginPage onAuth={setUser}/>}/>
    <Route path="/auth/signup" element={user?<Navigate to="/" replace/>:<RegisterPage onAuth={setUser}/>}/>
    <Route path="/login" element={<Navigate to="/auth/login" replace/>}/>
    <Route path="/register" element={<Navigate to="/auth/signup" replace/>}/>
    <Route path="/forgot-password" element={<ForgotPage/>}/>
    <Route path="/reset" element={<ResetPage/>}/>
    <Route path="/verify" element={<VerifyPage/>}/>
    <Route path="*" element={(!user&&requireAuth)?<Navigate to="/auth/login" replace/>:<Shell theme={theme} setTheme={setTheme} user={user} onLogout={logout}>
      <Routes>
        <Route path="/" element={<Learn VoiceControl={VoiceControl}/>}/>
        <Route path="/chat/:id" element={<Learn VoiceControl={VoiceControl}/>}/>
        <Route path="/knowledge" element={<KnowledgeMapPage/>}/><Route path="/learning-map" element={<LearningMapPage/>}/>
        <Route path="/progress" element={<ProgressPage/>}/>
        <Route path="/diagnostics" element={<DiagnosticsPage/>}/>
        <Route path="/proofs" element={<ProofLabPage/>}/>
        <Route path="/providers" element={<ProviderKeysPage/>}/>
        <Route path="/library" element={<LibraryPage/>}/>
        <Route path="/open-books" element={<OpenBooksPage/>}/>
        <Route path="/goals" element={<GoalsPage/>}/>
        <Route path="/understand-me" element={<UnderstandMePage/>}/>
        <Route path="/reviews" element={<ReviewsPage/>}/>
        <Route path="/history" element={<HistoryPage/>}/>
        <Route path="/settings" element={<SettingsPage user={user} theme={theme} setTheme={setTheme} accent={accent} setAccent={setAccent} onLogout={logout}/>}/>
        <Route path="*" element={<Navigate to="/" replace/>}/>
      </Routes>
    </Shell>}/>
  </Routes>
}
