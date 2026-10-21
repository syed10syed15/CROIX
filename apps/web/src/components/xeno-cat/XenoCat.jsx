import React,{useEffect,useRef,useState} from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { ChevronDown, Cookie, Sparkles } from 'lucide-react';

let listeners=[];
export const emitCat=(event)=>listeners.forEach(fn=>fn(event));

const bubbles={
  thinking:'Thinking in layers…', happy:'Purrfect ✦', confused:'Let me trace that.', point:'Start here ↑', typing:'I’m listening…',
  curious:'What’s that?', excited:'Ooh!', sleepy:'Zzz…', surprised:'Whoa!', annoyed:'Easy, human.', treat:'Crunch ✦', chase:'Catch me!'
};

export function XenoCat(){
  const wrapRef=useRef(null); const eyeL=useRef(null); const eyeR=useRef(null); const raf=useRef(0); const last=useRef({x:0,y:0,t:performance.now()});
  const [state,setState]=useState('curious'); const [show,setShow]=useState(false); const [collapsed,setCollapsed]=useState(false); const [menu,setMenu]=useState(false);
  const idleTimer=useRef(); const stateTimer=useRef(); const aggressive=useRef({count:0,since:0});

  const react=(next,duration=2200)=>{setState(next);setShow(true);clearTimeout(stateTimer.current);stateTimer.current=setTimeout(()=>{setState('curious');setShow(false)},duration)};
  const resetIdle=()=>{clearTimeout(idleTimer.current);idleTimer.current=setTimeout(()=>react('sleepy',5000),28000)};

  useEffect(()=>{
    const external=e=>react(e==='sleep'?'sleepy':e); listeners.push(external); resetIdle();
    const onMove=e=>{
      const now=performance.now(),dx=e.clientX-last.current.x,dy=e.clientY-last.current.y,dt=Math.max(now-last.current.t,8),speed=Math.hypot(dx,dy)/dt;
      last.current={x:e.clientX,y:e.clientY,t:now}; resetIdle();
      cancelAnimationFrame(raf.current); raf.current=requestAnimationFrame(()=>{
        const el=wrapRef.current;if(!el)return;const r=el.getBoundingClientRect();const cx=r.left+r.width/2,cy=r.top+r.height/2;
        const nx=Math.max(-1,Math.min(1,(e.clientX-cx)/240)),ny=Math.max(-1,Math.min(1,(e.clientY-cy)/180));
        [eyeL.current,eyeR.current].forEach(eye=>{if(eye)eye.style.transform=`translate(${nx*2.4}px,${ny*1.7}px)`});
        el.style.setProperty('--cat-head-x',`${nx*2.2}deg`);el.style.setProperty('--cat-head-y',`${ny*1.4}px`);
      });
      const el=wrapRef.current;if(el){const r=el.getBoundingClientRect();const d=Math.hypot(e.clientX-(r.left+r.width/2),e.clientY-(r.top+r.height/2));if(d<115&&state==='curious')react('excited',900)}
      if(speed>2.2) react('surprised',700); else if(speed>1.25&&Math.random()<.045) react('chase',900);
      if(wrapRef.current){const r=wrapRef.current.getBoundingClientRect();if(e.clientX>r.left-15&&e.clientX<r.right+15&&e.clientY>r.top-15&&e.clientY<r.bottom+15){const n=performance.now(); if(n-aggressive.current.since<1700) aggressive.current.count++; else aggressive.current={count:1,since:n}; if(aggressive.current.count>16){react('annoyed',1500);aggressive.current={count:0,since:n}}}}
    };
    addEventListener('pointermove',onMove,{passive:true});
    return()=>{listeners=listeners.filter(x=>x!==external);removeEventListener('pointermove',onMove);cancelAnimationFrame(raf.current);clearTimeout(idleTimer.current);clearTimeout(stateTimer.current)};
  },[state]);

  if(collapsed)return <button className="cat-collapsed" onClick={()=>setCollapsed(false)} aria-label="Open CROIX companion"><span>🐈</span><i/></button>;
  return <div ref={wrapRef} className={`xeno-cat-wrap state-${state}`}>
    <AnimatePresence>{show&&<motion.div className="cat-bubble gold-glass" initial={{opacity:0,y:8,scale:.96}} animate={{opacity:1,y:0,scale:1}} exit={{opacity:0,y:5}}>{bubbles[state]||'…'}</motion.div>}</AnimatePresence>
    <div className="cat-actions"><button onClick={()=>setMenu(v=>!v)} aria-label="Cat actions"><ChevronDown size={13}/></button>{menu&&<motion.div className="cat-menu gold-glass" initial={{opacity:0,y:6}} animate={{opacity:1,y:0}}><button onClick={()=>{react('treat');setMenu(false)}}><Cookie size={14}/> Give treat</button><button onClick={()=>{react('happy');setMenu(false)}}><Sparkles size={14}/> Pet CROIX</button><button onClick={()=>{setCollapsed(true);setMenu(false)}}>Hide companion</button></motion.div>}</div>
    <button className="pixel-cat" onClick={()=>react('happy',2500)} aria-label={`CROIX cat is ${state}`} title="Pet CROIX">
      <span className="cat-shadow"/><span className="cat-tail"/><span className="cat-body"/><span className="cat-paw p1"/><span className="cat-paw p2"/>
      <span className="cat-head"><i className="cat-ear l"/><i className="cat-ear r"/><i ref={eyeL} className="cat-eye l"/><i ref={eyeR} className="cat-eye r"/><i className="cat-nose"/><i className="cat-mouth"/></span>
      {state==='happy'&&<span className="purr-ring"/>}
    </button>
  </div>;
}
