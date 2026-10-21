import React, {createContext, useCallback, useContext, useMemo, useState} from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { CheckCircle2, Info, AlertTriangle, X } from 'lucide-react';

const ToastContext = createContext({toast:()=>{}});

export function ToastProvider({children}){
  const [items,setItems]=useState([]);
  const toast=useCallback((message,kind='info',timeout=3200)=>{
    const id=crypto?.randomUUID?.() || `${Date.now()}-${Math.random()}`;
    setItems(v=>[...v,{id,message,kind}]);
    if(timeout) setTimeout(()=>setItems(v=>v.filter(x=>x.id!==id)),timeout);
    return id;
  },[]);
  const value=useMemo(()=>({toast}),[toast]);
  return <ToastContext.Provider value={value}>{children}<div className="toast-viewport" aria-live="polite"><AnimatePresence>{items.map(item=><ToastItem key={item.id} item={item} dismiss={()=>setItems(v=>v.filter(x=>x.id!==item.id))}/>)}</AnimatePresence></div></ToastContext.Provider>
}

function ToastItem({item,dismiss}){
  const Icon=item.kind==='success'?CheckCircle2:item.kind==='warning'?AlertTriangle:Info;
  return <motion.div className={`toast toast-${item.kind}`} initial={{opacity:0,y:18,scale:.96}} animate={{opacity:1,y:0,scale:1}} exit={{opacity:0,y:10,scale:.96}} transition={{duration:.2}}><span className="toast-icon"><Icon size={17}/></span><span>{item.message}</span><button aria-label="Dismiss notification" onClick={dismiss}><X size={15}/></button></motion.div>
}

export const useToast=()=>useContext(ToastContext);
