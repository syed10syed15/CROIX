import React,{useEffect,useMemo,useState} from 'react';
import {Link} from 'react-router-dom';
import {ArrowRight,BookOpen,Network,Search} from 'lucide-react';
import {api} from '../lib/api';
import {KnowledgeGraphMini, SimplePieChart, ConceptBars} from '../components/ui/Charts';

const pretty=value=>(value||'').replaceAll('_',' ').replaceAll('-',' ');
const stage=value=>value==null?'Not measured':`${Math.round(Number(value)*100)}% learning stage`;

export default function KnowledgeMapPage(){
  const [data,setData]=useState(null),[query,setQuery]=useState(''),[filter,setFilter]=useState('all'),[selected,setSelected]=useState(null),[error,setError]=useState('');
  useEffect(()=>{api('/knowledge-map').then(d=>{setData(d);setSelected((d.nodes||[]).find(n=>n.status!=='prerequisite')||d.nodes?.[0]||null)}).catch(e=>setError(e.message))},[]);
  const nodes=useMemo(()=>{
    const q=query.trim().toLowerCase();
    return (data?.nodes||[]).filter(n=>{
      const matches=!q||`${n.name} ${n.domain||''} ${n.gap_summary||''}`.toLowerCase().includes(q);
      const state=String(n.status||'').replaceAll('_',' ');
      return matches&&(filter==='all'||state===filter);
    });
  },[data,query,filter]);
  const personalized=useMemo(()=> (data?.nodes||[]).filter(n=>n.status!=='prerequisite'),[data]);
  const statusBreakdown=useMemo(()=>{
    const tally={};
    personalized.forEach(n=>{const key=pretty(n.status||'exploring'); tally[key]=(tally[key]||0)+1;});
    return Object.entries(tally).map(([label,value])=>({label,value}));
  },[personalized]);
  if(error)return <section className="dashboard-page"><p role="alert">{error}</p></section>;
  if(!data)return <section className="dashboard-page"><p>Building your personalized learning map…</p></section>;
  const filters=['all','exploring','developing','needs practice','demonstrated','prerequisite'];
  return <section className="dashboard-page page-enter knowledge-page">
    <Link className="secondary-button" to="/learning-map">Open full Learning Map</Link><p className="kicker">PERSONALIZED KNOWLEDGE GAPS</p>
    <h1 className="page-title">Explore what connects.</h1>
    <p>{personalized.length?`${personalized.length} personalized topic${personalized.length===1?'':'s'} from your own conversations. Croix identifies likely gaps and useful prerequisites across any subject.`:'Ask Croix a learning question and your personalized topic map will appear here automatically.'}</p>
    <div className="map-toolbar glass-panel">
      <label className="map-search"><Search size={16}/><input aria-label="Search personalized topics" placeholder="Search your topics, subjects, or gaps" value={query} onChange={e=>setQuery(e.target.value)}/></label>
      <div className="filter-tabs">{filters.map(f=><button key={f} className={filter===f?'active':''} onClick={()=>setFilter(f)}>{f}</button>)}</div>
    </div>
    {!data.nodes?.length?<div className="empty-state surface-card universal-empty"><Network size={28}/><h3>No learning topics yet</h3><p>Start a chat about coding, science, maths, language, history, or anything else you want to learn. Croix will build this map from your questions.</p><Link to="/">Start learning <ArrowRight size={14}/></Link></div>:
    <>
      <div className="knowledge-visual-grid">
        <KnowledgeGraphMini nodes={nodes} edges={data.edges||[]} selected={selected} onSelect={setSelected}/>
        <SimplePieChart items={statusBreakdown} title="Gap status mix" subtitle="Synced from Knowledge Gaps"/>
        <ConceptBars items={personalized.slice(0,6).map(n=>({name:n.name,value:n.stage_score}))}/>
      </div>
      <div className="map-layout">
        <div className="concept-matrix glass-panel">{nodes.map(n=><button className={`concept-tile universal-topic-tile ${selected?.id===n.id?'selected':''}`} key={n.id} onClick={()=>setSelected(n)}>
          <div className="concept-copy"><span className="domain-chip">{pretty(n.domain)||'general'}</span><b>{n.name}</b><span>{pretty(n.status)} · {n.interaction_count||0} interaction{(n.interaction_count||0)===1?'':'s'}</span>{n.gap_summary&&<em>{n.gap_summary}</em>}</div>
          <strong>{n.status==='prerequisite'?'Prereq':n.stage_score==null?'—':`${Math.round(n.stage_score*100)}%`}</strong>
        </button>)}</div>
        <aside className="concept-inspector glass-panel">{selected?<>
          <span className="domain-chip">{pretty(selected.domain)||'general'}</span><h2>{selected.name}</h2>
          <p className="status-line"><b>Status:</b> {pretty(selected.status)}{selected.status!=='prerequisite'&&<> · {stage(selected.stage_score)}</>}</p>
          <h3>Current knowledge gap</h3><p>{selected.gap_summary||'Croix has not identified a specific gap yet.'}</p>
          {selected.learning_summary&&<><h3>What Croix noticed</h3><p>{selected.learning_summary}</p></>}
          <h3>Useful prerequisites</h3>{selected.prerequisites?.length?<div className="prerequisite-list">{selected.prerequisites.map(x=><span key={x}><BookOpen size={12}/>{x}</span>)}</div>:<p>No prerequisite has been suggested yet.</p>}
          {selected.status!=='prerequisite'&&<><div className="topic-facts"><span><b>{selected.question_count||0}</b> questions</span><span><b>{selected.confusion_count||0}</b> confusion signals</span><span><b>{selected.demonstration_count||0}</b> demonstrations</span></div><Link className="practice-link" to={`/?target=${encodeURIComponent(selected.id)}`}>Continue learning {selected.name} <ArrowRight size={13}/></Link></>}
          <p className="map-disclaimer">Topic gaps and learning stages are AI-inferred guidance, not certified mastery scores.</p>
        </>:<p>Select a personalized topic to inspect its current gap and suggested prerequisites.</p>}</aside>
      </div>
    </>}
  </section>
}
