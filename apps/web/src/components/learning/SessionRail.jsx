import React from 'react';
import {Brain,Clock3,ShieldCheck,Zap} from 'lucide-react';
const POLICY={
  curious:['Explain why','Explore','Check transfer'],
  exam:['Short diagnosis','Focused repair','Fresh retest'],
  rescue:['Find a starting point','Small steps','Check progress']
};
export function SessionRail({meta,mode}){
  const p=POLICY[mode]||POLICY.curious;
  return <div className={`session-rail ${mode}`}>
    <div><span className="rail-icon"><Brain size={16}/></span><small>ENGINE</small><b>{meta?.engine||`${mode}Engine`}</b></div>
    <div><span className="rail-icon"><Clock3 size={16}/></span><small>PHASE</small><b>{(meta?.phase||'ready').replaceAll('_',' ')}</b></div>
    <div><span className="rail-icon"><ShieldCheck size={16}/></span><small>TARGET</small><b>{meta?.target_concept||'Locks after detection'}</b></div>
    <div><span className="rail-icon"><Zap size={16}/></span><small>POLICY</small><b>{p.join(' · ')}</b></div>
  </div>
}
