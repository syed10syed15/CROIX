import React,{useEffect,useState} from 'react';
import {Activity,Brain,CheckCircle2,Search,TriangleAlert} from 'lucide-react';
import {api,getSessionReport,modelRoutes} from '../lib/api';
const pretty=value=>(value||'').replaceAll('_',' ').replaceAll('-',' ');
export default function DiagnosticsPage(){
  const [id,setId]=useState('');const [report,setReport]=useState(null);const [routes,setRoutes]=useState(null);const [progress,setProgress]=useState(null);const [err,setErr]=useState('');
  useEffect(()=>{api('/progress').then(setProgress).catch(()=>{});modelRoutes().then(setRoutes).catch(()=>{})},[]);
  async function load(){setErr('');try{setReport(await getSessionReport(id))}catch(e){setErr(e.message)}}
  const gaps=progress?.kind==='universal'?(progress.topics||[]).filter(t=>t.status==='needs_practice'||t.gap_summary):[];
  return <section className="dashboard-page page-enter"><header className="page-heading"><span className="gold-kicker">LEARNER INTELLIGENCE</span><h1>Diagnostic control room.</h1><p>See the personalized topics and likely knowledge gaps Croix has inferred from your conversations. These are guidance signals, not medical or psychological diagnostics.</p></header>
    <div className="diag-metrics universal-diag-metrics"><div><Brain/><small>Tracked topics</small><b>{progress?.topics_count??'—'}</b></div><div><Activity/><small>Learning domains</small><b>{progress?.domains_count??'—'}</b></div><div><TriangleAlert/><small>Need practice</small><b>{progress?.needs_practice_count??'—'}</b></div></div>
    <div className="diagnostic-console gold-glass"><h3>Personalized knowledge-gap signals</h3>{gaps.length?<div className="diagnostic-topic-grid">{gaps.slice(0,10).map(t=><article key={t.id}><span>{pretty(t.domain)}</span><b>{t.name}</b><p>{t.gap_summary||'Continue exploring this topic.'}</p><small>{pretty(t.status)} · {t.interaction_count} interactions</small></article>)}</div>:<p>Ask Croix a learning question and topic-level diagnostic signals will appear here.</p>}</div>
    <div className="diagnostic-console gold-glass session-inspector"><h3>Inspect a saved conversation</h3><div className="diag-search"><Search size={16}/><input value={id} onChange={e=>setId(e.target.value.replace(/\D/g,''))} placeholder="Conversation ID"/><button onClick={load} disabled={!id}>Load session</button></div>{err&&<div className="auth-error">{err}</div>}{report&&<div className="diag-metrics"><div><Brain/><small>Mode / phase</small><b>{report.engine} · {report.phase}</b></div><div><Activity/><small>Active topic</small><b>{pretty(report.target)||'—'}</b></div><div><CheckCircle2/><small>Gap signals</small><b>{report.diagnostics||0}</b></div></div>}{report&&<pre className="diag-json">{JSON.stringify(report,null,2)}</pre>}{routes&&<details><summary>Model routing policy</summary><pre className="diag-json">{JSON.stringify(routes,null,2)}</pre></details>}</div>
  </section>
}
