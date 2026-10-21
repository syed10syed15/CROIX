import React,{useMemo,useState} from 'react';

const clamp=(n,min,max)=>Math.max(min,Math.min(max,n));

export function MasteryTrendChart({points=[]}){
  const [hover,setHover]=useState(null);
  const data=points.filter(p=>Number.isFinite(p.value));
  const geom=useMemo(()=>{
    const w=720,h=230,p=26; const xs=data.map((_,i)=>p+(i*(w-p*2))/Math.max(1,data.length-1));
    const ys=data.map(d=>h-p-(clamp(Number(d.value)||0,0,100)*(h-p*2))/100);
    const line=xs.map((x,i)=>`${i?'L':'M'}${x},${ys[i]}`).join(' ');
    const area=`${line} L${xs[xs.length-1]},${h-p} L${xs[0]},${h-p} Z`;
    return {w,h,p,xs,ys,line,area};
  },[data]);
  if(!data.length)return <div className="chart-shell"><p className="empty-copy">No recorded observations for this concept yet.</p></div>;
  return <div className="chart-shell"><div className="chart-heading"><div><span className="chart-kicker">OBSERVED PERFORMANCE</span><h3>Recorded concept history</h3></div><span>Saved observations</span></div><div className="chart-canvas"><svg viewBox={`0 0 ${geom.w} ${geom.h}`} role="img" aria-label="Observed performance history"><defs><linearGradient id="trendFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="currentColor" stopOpacity=".24"/><stop offset="100%" stopColor="currentColor" stopOpacity="0"/></linearGradient></defs>{[25,50,75].map(v=>{const y=geom.h-geom.p-(v*(geom.h-geom.p*2))/100;return <g key={v}><line className="chart-gridline" x1={geom.p} x2={geom.w-geom.p} y1={y} y2={y}/><text className="chart-axis" x={2} y={y+4}>{v}</text></g>})}<path className="chart-area" d={geom.area} fill="url(#trendFill)"/><path className="chart-line" d={geom.line}/>{data.map((d,i)=><circle key={i} className="chart-point" cx={geom.xs[i]} cy={geom.ys[i]} r={hover===i?6:4} onMouseEnter={()=>setHover(i)} onMouseLeave={()=>setHover(null)}/>)}</svg>{hover!==null&&<div className="chart-tooltip" style={{left:`${(geom.xs[hover]/geom.w)*100}%`,top:`${(geom.ys[hover]/geom.h)*100}%`}}><strong>{Math.round(data[hover].value)}%</strong><span>{data[hover].label||`Session ${hover+1}`}</span></div>}</div></div>
}

export function ConceptBars({items=[]}){
  const rows=items.length?items.slice(0,6):[];
  return <div className="chart-shell"><div className="chart-heading"><div><span className="chart-kicker">OBSERVED CONCEPTS</span><h3>Priority concepts</h3></div></div><div className="bar-list">{rows.length?rows.map((item,i)=>{const raw=item.mastery??item.value; const value=raw==null?null:Math.round(raw*100);return <div className="bar-row" key={item.id||item.name||i}><div className="bar-meta"><span>{item.name||item.id}</span><b>{value==null?'Not yet observed':`${value}%`}</b></div><div className="bar-track"><span style={{width:`${clamp(value??0,0,100)}%`}}/></div></div>}):<p className="empty-copy">Start a learning session to populate concept signals.</p>}</div></div>
}

export function DonutGauge({value=0,label='Mastery'}){
  const pct=clamp(Math.round(value*100),0,100); const r=48,c=2*Math.PI*r; const dash=(pct/100)*c;
  return <div className="donut-wrap"><svg viewBox="0 0 120 120"><circle className="donut-track" cx="60" cy="60" r={r}/><circle className="donut-progress" cx="60" cy="60" r={r} strokeDasharray={`${dash} ${c-dash}`}/></svg><div className="donut-label"><strong>{pct}%</strong><span>{label}</span></div></div>
}

export function SimplePieChart({items=[],title='Overview',subtitle=''}){
  const data=(items||[]).filter(x=>Number(x?.value)>0);
  const total=data.reduce((sum,x)=>sum+Number(x.value||0),0);
  const palette=['var(--accent)','var(--accent-2)','var(--accent-soft)','var(--accent-soft-2)','var(--surface-hover)','var(--muted-foreground)'];
  let angle=-Math.PI/2;
  const arcs=data.map((item,index)=>{
    const value=Number(item.value||0);
    const size=(value/Math.max(total,1))*Math.PI*2;
    const start=angle,end=angle+size; angle=end;
    const large=size>Math.PI?1:0; const r=52,cx=64,cy=64;
    const x1=cx+r*Math.cos(start), y1=cy+r*Math.sin(start);
    const x2=cx+r*Math.cos(end), y2=cy+r*Math.sin(end);
    const d=`M ${cx} ${cy} L ${x1} ${y1} A ${r} ${r} 0 ${large} 1 ${x2} ${y2} Z`;
    return {...item,color:palette[index%palette.length],d,percent:Math.round((value/Math.max(total,1))*100)};
  });
  return <div className="chart-shell compact"><div className="chart-heading"><div><span className="chart-kicker">DISTRIBUTION</span><h3>{title}</h3></div>{subtitle&&<span>{subtitle}</span>}</div><div className="pie-shell">{data.length?<><svg viewBox="0 0 128 128" className="pie-chart" role="img" aria-label={title}>{arcs.map((arc,i)=><path key={i} d={arc.d} fill={arc.color}/>)}</svg><div className="pie-legend">{arcs.map((arc,i)=><div key={i}><span style={{background:arc.color}}/><b>{arc.label}</b><small>{arc.value} · {arc.percent}%</small></div>)}</div></>:<p className="empty-copy">Not enough data yet.</p>}</div></div>
}

export function LineMiniChart({points=[],title='Trend',subtitle=''}){
  const data=(points||[]).filter(p=>Number.isFinite(Number(p.value)));
  if(!data.length)return <div className="chart-shell compact"><div className="chart-heading"><div><span className="chart-kicker">TREND</span><h3>{title}</h3></div></div><p className="empty-copy">Not enough data yet.</p></div>;
  const w=360,h=160,p=18;
  const xs=data.map((_,i)=>p+(i*(w-p*2))/Math.max(1,data.length-1));
  const values=data.map(d=>Number(d.value));
  const min=Math.min(...values,0); const max=Math.max(...values,1);
  const ys=values.map(v=>h-p-(((v-min)/(Math.max(max-min,.001)))*(h-p*2)));
  const line=xs.map((x,i)=>`${i?'L':'M'}${x},${ys[i]}`).join(' ');
  return <div className="chart-shell compact"><div className="chart-heading"><div><span className="chart-kicker">TREND</span><h3>{title}</h3></div>{subtitle&&<span>{subtitle}</span>}</div><div className="chart-canvas mini"><svg viewBox={`0 0 ${w} ${h}`} role="img" aria-label={title}><path className="chart-line" d={line}/>{xs.map((x,i)=><circle key={i} className="chart-point" cx={x} cy={ys[i]} r="3.5"/> )}</svg></div><div className="mini-label-row">{data.map((item,i)=><span key={i}>{item.label||`#${i+1}`}</span>)}</div></div>
}

export function KnowledgeGraphMini({nodes=[],edges=[],selected=null,onSelect}){
  const focused=(nodes||[]).slice(0,16);
  if(!focused.length)return <div className="chart-shell compact"><div className="chart-heading"><div><span className="chart-kicker">KNOWLEDGE GRAPH</span><h3>Topic network</h3></div></div><p className="empty-copy">Ask a learning question to build your graph.</p></div>;
  const W=560,H=290;
  const domains=[...new Set(focused.map(n=>(n.domain||'general').replaceAll('_',' ')))];
  const hubs=Object.fromEntries(domains.map((domain,index)=>{
    const cols=Math.min(3,Math.max(1,domains.length));
    const rows=Math.ceil(domains.length/cols);
    const col=index%cols,row=Math.floor(index/cols);
    return [domain,{x:90+(col*(W-180))/Math.max(1,cols-1),y:80+(row*(H-150))/Math.max(1,rows-1)}];
  }));
  const perDomain={};
  focused.forEach(n=>{const d=(n.domain||'general').replaceAll('_',' ');(perDomain[d]??=[]).push(n)});
  const positions=[];
  Object.entries(perDomain).forEach(([domain,list])=>{
    const hub=hubs[domain];
    list.forEach((node,index)=>{
      const angle=(Math.PI*2*index)/Math.max(1,list.length)-Math.PI/2;
      const radius=list.length===1?0:Math.min(62,34+list.length*4);
      positions.push({node,x:hub.x+radius*Math.cos(angle),y:hub.y+radius*Math.sin(angle),domain});
    });
  });
  const posById=Object.fromEntries(positions.map(p=>[p.node.id,p]));
  const map=new Map(focused.map(n=>[n.id,n]));
  const filteredEdges=(edges||[]).filter(e=>map.has(e.source)&&map.has(e.target));
  const statusClass=node=>String(node.status||'exploring').replaceAll('_','-').replaceAll(' ','-');
  return <div className="chart-shell compact graph-card"><div className="chart-heading"><div><span className="chart-kicker">KNOWLEDGE GRAPH</span><h3>Connected learning topics</h3></div><span>{focused.length} topics · {domains.length} domains</span></div>
    <div className="knowledge-graph-svg"><svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Personalized knowledge graph"><defs><marker id="kgArrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" className="kg-arrow"/></marker></defs>
      {Object.entries(hubs).map(([domain,hub])=><g key={`hub-${domain}`} className="kg-domain-hub"><circle cx={hub.x} cy={hub.y} r="31"/><text x={hub.x} y={hub.y+4} textAnchor="middle">{domain.slice(0,15)}</text></g>)}
      {positions.map(({node,x,y,domain})=>{const hub=hubs[domain];return <line key={`domain-${node.id}`} x1={hub.x} y1={hub.y} x2={x} y2={y} className="kg-domain-edge"/>})}
      {filteredEdges.map((edge,i)=>{const a=posById[edge.source],b=posById[edge.target];if(!a||!b)return null;const mx=(a.x+b.x)/2,my=(a.y+b.y)/2-18;return <path key={`edge-${i}`} d={`M ${a.x} ${a.y} Q ${mx} ${my} ${b.x} ${b.y}`} className="kg-edge" markerEnd="url(#kgArrow)"/>})}
      {positions.map(({node,x,y})=>{const active=selected?.id===node.id;const r=10+Math.min(8,Number(node.interaction_count||0));return <g key={node.id} onClick={()=>onSelect?.(node)} className={`kg-node ${statusClass(node)} ${active?'active':''}`}><title>{node.name} · {(node.status||'exploring').replaceAll('_',' ')}</title><circle cx={x} cy={y} r={active?r+4:r} className="kg-node-dot"/><text x={x} y={y+r+14} textAnchor="middle">{(node.name||node.id).length>18?`${(node.name||node.id).slice(0,17)}…`:(node.name||node.id)}</text></g>})}
    </svg></div><div className="kg-legend"><span><i className="exploring"/>Exploring</span><span><i className="developing"/>Developing</span><span><i className="needs-practice"/>Needs practice</span><span><i className="demonstrated"/>Demonstrated</span><span><i className="prerequisite"/>Prerequisite</span></div></div>
}
