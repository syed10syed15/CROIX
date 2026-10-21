import React,{lazy,Suspense,useCallback,useEffect,useMemo,useRef,useState} from 'react';

const CatScene=lazy(()=>import('./CatScene'));

function Cat({state,tilt,blink}){
  const happy=['celebrating','happy','purring'].includes(state);
  const thinking=state==='thinking';
  const concerned=state==='rescue'||state==='confused';
  const listening=state==='listening';
  const pointing=state==='pointing';
  return <div className="croix-cat3d" style={{'--rx':`${tilt.y}deg`,'--ry':`${tilt.x}deg`}}>
    <div className="cat-shadow"/>
    <svg viewBox="0 0 180 200" aria-hidden="true" className="cat-model">
      <defs>
        <linearGradient id="catFur" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#f1a34b"/><stop offset=".48" stopColor="#c96a2a"/><stop offset="1" stopColor="#6f2e1d"/></linearGradient>
        <linearGradient id="catHood" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#222833"/><stop offset="1" stopColor="#080b0e"/></linearGradient>
        <radialGradient id="catFaceGlow"><stop offset="0" stopColor="#ffd99d"/><stop offset="1" stopColor="#de7c33"/></radialGradient>
        <filter id="softShadow"><feDropShadow dx="0" dy="9" stdDeviation="7" floodOpacity=".28"/></filter>
      </defs>
      <g filter="url(#softShadow)">
        <path d="M35 82 Q20 110 31 163 Q57 193 90 190 Q124 192 150 162 Q159 112 144 83 Q125 65 90 65 Q53 65 35 82Z" fill="url(#catHood)"/>
        <path d="M54 70 L36 29 L73 48 Q90 36 108 48 L144 29 L128 71 Q143 84 140 113 Q137 146 110 157 Q90 166 69 157 Q42 146 39 113 Q36 85 54 70Z" fill="url(#catFur)"/>
        <path d="M53 70 Q90 45 128 70 Q123 53 108 48 Q90 36 73 48 Q58 53 53 70Z" fill="url(#catFaceGlow)" opacity=".72"/>
        <path d="M48 53 L39 34 L65 48Z" fill="#9e4729"/><path d="M132 53 L141 34 L115 48Z" fill="#9e4729"/>
        <g className={blink?'cat-eyes blink':'cat-eyes'}>
          <ellipse cx="69" cy="96" rx="10" ry="12" fill="#15191d"/><ellipse cx="111" cy="96" rx="10" ry="12" fill="#15191d"/>
          <circle cx={69+tilt.x*.22} cy={96+tilt.y*.10} r="4" fill="#f7e56d"/><circle cx={111+tilt.x*.22} cy={96+tilt.y*.10} r="4" fill="#f7e56d"/>
        </g>
        <path d="M84 115 Q90 120 96 115 Q90 126 84 115Z" fill="#3f1d20"/>
        {happy?<path d="M70 128 Q90 145 110 128" fill="none" stroke="#3f1d20" strokeWidth="5" strokeLinecap="round"/>:concerned?<path d="M73 137 Q90 124 107 137" fill="none" stroke="#3f1d20" strokeWidth="5" strokeLinecap="round"/>:<path d="M78 132 Q90 139 102 132" fill="none" stroke="#3f1d20" strokeWidth="4" strokeLinecap="round"/>}
        <path d="M49 119 Q25 122 19 112 M48 129 Q25 135 18 132 M131 119 Q155 122 162 112 M132 129 Q156 135 164 132" stroke="#6b3325" strokeWidth="2" fill="none" opacity=".75"/>
        <path className={pointing?'cat-arm pointing':'cat-arm'} d="M127 151 Q156 142 164 113" stroke="#10151a" strokeWidth="15" strokeLinecap="round" fill="none"/>
        <path d="M53 151 Q29 149 20 131" stroke="#10151a" strokeWidth="15" strokeLinecap="round" fill="none"/>
        <path d="M144 164 Q174 167 163 188" stroke="#b85a29" strokeWidth="11" strokeLinecap="round" fill="none" className="cat-tail"/>
        <text x="90" y="176" textAnchor="middle" fill="#d6f2e5" fontSize="18" fontWeight="800" letterSpacing="1">C</text>
      </g>
      {thinking&&<g className="cat-thought"><circle cx="148" cy="52" r="5" fill="var(--accent)"/><circle cx="159" cy="38" r="7" fill="var(--accent)"/><circle cx="171" cy="20" r="10" fill="var(--accent-soft)"/></g>}
      {listening&&<path d="M151 73 q14 10 0 20" fill="none" stroke="var(--accent)" strokeWidth="4" strokeLinecap="round" className="cat-listen-wave"/>}
    </svg>
  </div>
}

export default function CroixCompanion({enabled,busy,mode='curious',latestMeta}){
  const [fallback,setFallback]=useState(false);const fail=useCallback(()=>setFallback(true),[]);
  const [state,setState]=useState('idle');const [focus,setFocus]=useState(false);const [tilt,setTilt]=useState({x:0,y:0});const [blink,setBlink]=useState(false);const [bubble,setBubble]=useState('');const root=useRef(null);
  const waiting=!!latestMeta?.engine_metadata?.adaptive_state?.waiting_for_answer;
  const hasSources=!!latestMeta?.engine_metadata?.source_grounding?.length;
  const blocks=latestMeta?.engine_metadata?.semantic_blocks||[];
  const hasTeachingTarget=blocks.some(b=>['example','important','code','step','visual'].includes(b.type));
  const hasQuestion=blocks.some(b=>b.type==='question');
  useEffect(()=>{if(!enabled||matchMedia('(prefers-reduced-motion: reduce)').matches)return;const move=e=>{const x=(e.clientX/window.innerWidth-.5)*14;const y=(e.clientY/window.innerHeight-.5)*-10;setTilt({x:Math.max(-8,Math.min(8,x)),y:Math.max(-6,Math.min(6,y))})};window.addEventListener('pointermove',move,{passive:true});return()=>window.removeEventListener('pointermove',move)},[enabled]);
  useEffect(()=>{if(!enabled||matchMedia('(prefers-reduced-motion: reduce)').matches)return;let stopped=false;function schedule(){const t=setTimeout(()=>{if(stopped)return;setBlink(true);setTimeout(()=>setBlink(false),170);schedule()},2600+Math.random()*3200);return t}const t=schedule();return()=>{stopped=true;clearTimeout(t)}},[enabled]);
  useEffect(()=>{
    if(!enabled)return;
    if(busy){setState('thinking');setBubble('Thinking…');setFocus(false);return}
    if(waiting||hasQuestion){setState('listening');setBubble('Your turn — I’m listening.');setFocus(false);return}
    if(mode==='rescue'){setState('rescue');setBubble('We can make this smaller.');return}
    if(hasSources||hasTeachingTarget){setState('pointing');setBubble(hasSources?'I found something useful in your library.':'Look at this part.');setFocus(true);const t=setTimeout(()=>{setState('idle');setFocus(false);setBubble('')},4300);return()=>clearTimeout(t)}
    setState('idle');setBubble('Ready when you are.');const t=setTimeout(()=>{setState('idle');setBubble('')},1900);return()=>clearTimeout(t)
  },[enabled,busy,waiting,mode,hasSources,hasTeachingTarget,hasQuestion,latestMeta]);
  const label=useMemo(()=>state==='thinking'?'Croix is thinking':state==='listening'?'Croix is waiting for your answer':state==='pointing'?'Croix is connecting your sources':state==='rescue'?'Croix is simplifying the lesson':'Croix companion',[state]);
  if(!enabled)return null;
  function react(){setState('purring');setBubble('Purr… ready when you are.');setTimeout(()=>{setState('idle');setBubble('')},1700)}
  return <div ref={root} className={`croix-companion croix-companion-3d ${state} ${focus?'focus':''}`} role="button" tabIndex={0} onKeyDown={e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();react()}}} aria-label={label} onPointerEnter={()=>{if(!busy&&!waiting){setState('curious');setBubble('Hi! Move around — I’m watching.')}}} onPointerLeave={()=>{if(state==='curious'){setState('idle');setBubble('')}}} onClick={react} title="Pet Croix">{fallback?<Cat state={state} tilt={tilt} blink={blink}/>:<Suspense fallback={<Cat state={state} tilt={tilt} blink={false}/>}><CatScene state={state} onFallback={fail}/></Suspense>}{bubble&&<span className="companion-bubble">{bubble}</span>}</div>
}
