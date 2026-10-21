import React,{useEffect,useMemo,useState} from 'react';
import {ReactFlow,Background,Controls,MiniMap} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import {Link} from 'react-router-dom';
import {api} from '../lib/api';

const pretty=s=>String(s||'Exploring').replaceAll('_',' ').replaceAll('-',' ');
export default function LearningMapPage(){
  const [data,setData]=useState(null),[sources,setSources]=useState(null),[states,setStates]=useState([]),[query,setQuery]=useState(''),[layer,setLayer]=useState('combined'),[domain,setDomain]=useState('all'),[status,setStatus]=useState('all'),[selected,setSelected]=useState(null),[error,setError]=useState(''),[collapsed,setCollapsed]=useState([]);
  useEffect(()=>{Promise.all([api('/knowledge-map'),api('/source-graph'),api('/reviews/advanced')]).then(([a,b,c])=>{setData(a);setSources(b);setStates(c.reviews||[])}).catch(e=>setError(e.message))},[]);
  const domains=useMemo(()=>[...new Set((data?.nodes||[]).map(n=>n.domain||'general'))],[data]);
  const graph=useMemo(()=>{
    const enriched=(data?.nodes||[]).map(n=>({...n,kind:'learner',...(states.find(s=>s.topic_slug===n.id)||{})}));
    const sourceNodes=(sources?.source_nodes||[]).map(n=>({...n,kind:'source',domain:'sources',status:'Source material'}));
    let all=[...(layer==='sources'?[]:enriched),...(layer==='learner'?[]:sourceNodes)];
    all=all.filter(n=>(!query||`${n.name} ${n.domain}`.toLowerCase().includes(query.toLowerCase()))&&(domain==='all'||n.domain===domain)&&(status==='all'||(status==='due'?n.due:status==='gaps'?n.root_gap||n.confusion_count>0:n.status===status))&&!collapsed.includes(n.domain));
    const groups={};all.forEach(n=>{(groups[n.domain||'general']||=[]).push(n)});
    const nodes=Object.entries(groups).flatMap(([group,items],column)=>items.map((n,index)=>({id:String(n.id),data:{label:<div><small>{n.kind==='source'?'SOURCE':pretty(n.status)}</small><b>{n.name}</b><small>{n.due?'Review due':`${n.evidence_count??n.demonstration_count??0} evidence signals`}</small></div>,record:n},position:{x:column*270,y:index*125},style:{width:230,borderRadius:16,borderColor:n.root_gap?'#d58f41':'var(--border-strong)',background:n.kind==='source'?'var(--accent-soft-2)':'var(--surface)',color:'var(--foreground)'},ariaLabel:`${n.name}, ${pretty(n.status)}`})));
    const ids=new Set(nodes.map(n=>n.id));
    const raw=[...(layer==='sources'?[]:[...(data?.edges||[]),...(data?.related_edges||[])]),...(layer==='combined'?(sources?.edges||[]).map(e=>({...e,target:e.target.replace(/^topic:/,''),type:'source'})):[])];
    const edges=raw.filter(e=>ids.has(String(e.source))&&ids.has(String(e.target))).map((e,i)=>({id:`${e.source}:${e.target}:${i}`,source:String(e.source),target:String(e.target),label:e.type||'related',style:{stroke:e.type==='source'?'#408a71':'#809087'},type:'smoothstep'}));
    return {nodes,edges};
  },[data,sources,states,query,domain,status,collapsed,layer]);
  return <section className="learning-map-page page-enter"><header className="page-heading"><span className="eyebrow">YOUR LEARNING, CONNECTED</span><h1>Learning Map</h1><p>Explore concepts, prerequisites and your own sources. Source material is separate from demonstrated understanding.</p></header>
    {error&&<p role="alert">{error}</p>}
    <div className="map-controls"><input aria-label="Search concepts" placeholder="Find a concept or source…" value={query} onChange={e=>setQuery(e.target.value)}/><select aria-label="Graph layer" value={layer} onChange={e=>setLayer(e.target.value)}><option value="combined">Combined view</option><option value="learner">Learner knowledge</option><option value="sources">Source knowledge</option></select><select aria-label="Domain" value={domain} onChange={e=>setDomain(e.target.value)}><option value="all">All domains</option>{[...domains,'sources'].map(d=><option key={d}>{d}</option>)}</select><select aria-label="Concept status" value={status} onChange={e=>setStatus(e.target.value)}><option value="all">All stages</option><option value="due">Review due</option><option value="gaps">Root gaps</option><option value="developing">Developing</option><option value="demonstrated">Demonstrated</option></select></div>
    <div className="cluster-toggles">{domains.map(d=><button key={d} aria-pressed={!collapsed.includes(d)} onClick={()=>setCollapsed(xs=>xs.includes(d)?xs.filter(x=>x!==d):[...xs,d])}>{collapsed.includes(d)?'+':'−'} {d}</button>)}</div>
    <div className="learning-map-layout"><div className="learning-map-canvas" aria-label="Interactive learning graph">
      {data?<ReactFlow nodes={graph.nodes} edges={graph.edges} fitView minZoom={.1} maxZoom={2} nodesDraggable={false} onNodeClick={(_,n)=>setSelected(n.data.record)} onNodeFocus={(_,n)=>setSelected(n.data.record)}><Background gap={24}/><MiniMap pannable zoomable/><Controls showInteractive={false}/></ReactFlow>:<p>Loading your map…</p>}
      {data&&!graph.nodes.length&&<div className="map-empty">No matching concepts yet. <Link to="/">Start a learning chat</Link> or <Link to="/library">add a source</Link>.</div>}
    </div><aside className="map-detail" aria-live="polite">{selected?<><button className="map-detail-close" onClick={()=>setSelected(null)}>Close details</button><span className="eyebrow">{selected.kind==='source'?'SOURCE KNOWLEDGE':'LEARNER KNOWLEDGE'}</span><h2>{selected.name}</h2><p>{pretty(selected.status)}</p><p>{selected.gap_summary||selected.learning_summary||'Select related topics to explore their connections.'}</p><dl><dt>Evidence signals</dt><dd>{selected.evidence_count??selected.demonstration_count??0}</dd><dt>Confidence</dt><dd>{selected.confidence!=null?`${Math.round(selected.confidence*100)}% (estimate)`:'Not measured'}</dd><dt>Root gap</dt><dd>{selected.root_gap||'Not identified'}</dd><dt>Next review</dt><dd>{selected.next_review_at?new Date(selected.next_review_at).toLocaleDateString():'Not scheduled'}</dd></dl><Link to={selected.kind==='source'?'/library':`/?target=${encodeURIComponent(selected.id)}`}>{selected.kind==='source'?'Open Learning Library':'Continue learning'}</Link></>:<><span className="eyebrow">CONCEPT INSPECTOR</span><h2>Follow a connection.</h2><p>Select a node to see its evidence, current gap and review schedule. Drag the canvas to pan; pinch or use the controls to zoom.</p></>}</aside></div>
    <p className="map-disclaimer">Learning stages and confidence are estimates. Uploading material does not increase mastery.</p>
  </section>
}
