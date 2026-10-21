import React,{useEffect,useRef} from 'react';

export function AmbientFx(){
  const ref=useRef(null); const cursor=useRef(null); const trail=useRef([]); const raf=useRef(0);
  useEffect(()=>{
    if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;
    const onMove=e=>{cursor.current={x:e.clientX,y:e.clientY};document.documentElement.style.setProperty('--mx',`${e.clientX}px`);document.documentElement.style.setProperty('--my',`${e.clientY}px`);trail.current.push({x:e.clientX,y:e.clientY,t:performance.now()});if(trail.current.length>8)trail.current.shift()};
    const draw=()=>{const c=ref.current;if(c){const ctx=c.getContext('2d');const dpr=Math.min(devicePixelRatio||1,2),w=innerWidth,h=innerHeight;if(c.width!==w*dpr||c.height!==h*dpr){c.width=w*dpr;c.height=h*dpr;c.style.width=w+'px';c.style.height=h+'px';ctx.scale(dpr,dpr)}ctx.clearRect(0,0,w,h);const now=performance.now();trail.current=trail.current.filter(p=>now-p.t<420);trail.current.forEach((p,i)=>{const a=(1-(now-p.t)/420)*((i+1)/trail.current.length)*.45;ctx.beginPath();ctx.arc(p.x,p.y,2+i*.22,0,Math.PI*2);ctx.fillStyle=`rgba(255,215,0,${Math.max(0,a)})`;ctx.fill()})}raf.current=requestAnimationFrame(draw)};
    addEventListener('pointermove',onMove,{passive:true});raf.current=requestAnimationFrame(draw);return()=>{removeEventListener('pointermove',onMove);cancelAnimationFrame(raf.current)};
  },[]);
  return <><div className="ambient-light"/><div className="luxury-particles" aria-hidden="true">{Array.from({length:16},(_,i)=><i key={i} style={{'--i':i}}/>)}</div><canvas ref={ref} className="cursor-trail" aria-hidden="true"/></>;
}
