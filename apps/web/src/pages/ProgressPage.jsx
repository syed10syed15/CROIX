import React,{useEffect,useMemo,useState} from 'react';
import {Link} from 'react-router-dom';
import {ArrowRight,BookOpen,Brain,Layers3,TrendingUp} from 'lucide-react';
import {api} from '../lib/api';
import {percent,trendFor} from '../lib/learnerView';
import {ConceptBars,MasteryTrendChart, SimplePieChart, LineMiniChart} from '../components/ui/Charts';

const pretty=value=>(value||'').replaceAll('_',' ').replaceAll('-',' ');
const pct=value=>value==null?'—':`${Math.round(Number(value)*100)}%`;

function UniversalProgress({p,next}){
  const active=[...(p.topics||[])].sort((a,b)=>(b.interaction_count||0)-(a.interaction_count||0));
  const domainChart=(p.domain_summary||[]).map(d=>({label:pretty(d.domain),value:d.topics}));
  const stageTrend=(active||[]).slice(0,8).map(t=>({label:(t.name||'').slice(0,8),value:Math.round((t.stage_score||0)*100)}));
  return <section className="dashboard-page page-enter progress-universal">
    <p className="kicker">YOUR GENERAL LEARNING PROGRESS</p><h1 className="page-title">A learning record built around you.</h1>
    <p className="page-subtitle">Croix tracks the subjects and topics you actually ask about. The stage indicator shows learning activity and demonstrated signals; it is not a certified mastery percentage.</p>
    <div className="metric-grid">
      <article className="metric-card glass-panel"><span>Topics explored</span><strong>{p.topics_count}</strong></article>
      <article className="metric-card glass-panel"><span>Learning domains</span><strong>{p.domains_count}</strong></article>
      <article className="metric-card glass-panel"><span>Need practice</span><strong>{p.needs_practice_count}</strong></article>
      <article className="metric-card glass-panel"><span>Average learning stage</span><strong>{pct(p.average_stage)}</strong></article>
    </div>
    {!active.length?<div className="empty-state surface-card universal-empty"><Brain size={28}/><h3>Your progress starts with a question</h3><p>Ask Croix about any subject. Your topics, gaps, and follow-up learning activity will appear here.</p><Link to="/">Ask Croix something <ArrowRight size={14}/></Link></div>:<>
      <div className="knowledge-visual-grid">
        <SimplePieChart items={domainChart} title="Domains by topic count" subtitle="Pie chart"/>
        <LineMiniChart points={stageTrend} title="Topic stage graph" subtitle="Line graph"/>
        <ConceptBars items={active.slice(0,6).map(t=>({name:t.name, value:t.stage_score}))}/>
      </div>
      <div className="dashboard-grid lower">
        <div className="glass-panel insight-panel"><h3><Layers3 size={16}/> Personalized topics</h3><div className="topic-progress-list">{active.slice(0,8).map(t=><div key={t.id} className="topic-progress-row"><div><b>{t.name}</b><small>{pretty(t.domain)} · {pretty(t.status)}</small></div><div className="stage-track"><i style={{width:`${Math.max(4,Math.round((t.stage_score||0)*100))}%`}}/></div><strong>{pct(t.stage_score)}</strong></div>)}</div></div>
        <div className="glass-panel insight-panel"><h3><TrendingUp size={16}/> What to focus on next</h3>{next.length?next.slice(0,5).map(n=><div className="recommendation-item" key={n.concept}><b>{n.name}</b><small>{pretty(n.domain)}</small><p>{n.reason}</p><Link to={`/?target=${encodeURIComponent(n.concept)}`}>Continue this topic <ArrowRight size={12}/></Link></div>):<p>Keep learning and Croix will build personalized recommendations.</p>}</div>
      </div>
      <div className="glass-panel insight-panel activity-timeline"><h3><BookOpen size={16}/> Recent learning activity</h3>{p.history?.length?p.history.slice(-12).reverse().map(x=><div key={x.id}><span className={`activity-state ${x.status||'exploring'}`}/><div><b>{x.name||pretty(x.topic)}</b><small>{pretty(x.signal)} · {pretty(x.status)} · {new Date(x.at).toLocaleString()}</small></div></div>):<p>No tracked learning activity yet.</p>}</div>
    </>}
  </section>
}

function LegacyProgress({p,next}){
  const [concept,setConcept]=useState(()=>p.history.at(-1)?.concept||'');
  const trend=useMemo(()=>trendFor(p?.history,concept),[p,concept]);
  return <section className="dashboard-page page-enter"><p className="kicker">YOUR LEARNING RECORD</p><h1 className="page-title">Progress grounded in your work.</h1><p className="page-subtitle">Performance estimates describe the work checked so far. They are not a percentage of mathematics mastered.</p>
  <div className="metric-grid">{[['Observed concepts',p.measured_concepts],['Not yet observed',p.unknown_concepts],['Reviews due',p.reviews.filter(r=>r.due).length],['Average observed performance',percent(p.average_mastery)]].map(([label,value])=><article key={label} className="metric-card glass-panel"><span>{label}</span><strong>{value}</strong></article>)}</div>
  <label>Concept history <select aria-label="Concept history" value={concept} onChange={e=>setConcept(e.target.value)}><option value="">Choose a concept</option>{[...new Set(p.history.map(x=>x.concept))].map(c=><option key={c}>{c}</option>)}</select></label>
  <MasteryTrendChart points={trend}/><div className="dashboard-grid lower"><ConceptBars items={p.weakest}/><div className="glass-panel insight-panel"><h3>What to study next</h3>{next.slice(0,3).map(n=><div key={n.concept}><b>{n.name}</b><p>{n.reason}</p><Link to={`/?target=${encodeURIComponent(n.concept)}`}>Practice this concept</Link></div>)}</div></div></section>
}

export default function ProgressPage(){
  const [p,setP]=useState(null),[next,setNext]=useState([]),[error,setError]=useState('');
  useEffect(()=>{let live=true;Promise.all([api('/progress'),api('/learner/next')]).then(([a,b])=>{if(live){setP(a);setNext(b.recommendations||[])}}).catch(e=>live&&setError(e.message));return()=>{live=false}},[]);
  if(error)return <section className="dashboard-page"><p role="alert">{error}</p></section>;if(!p)return <section className="dashboard-page"><p>Loading your learning record…</p></section>;
  return p.kind==='universal'?<UniversalProgress p={p} next={next}/>:<LegacyProgress p={p} next={next}/>;
}
