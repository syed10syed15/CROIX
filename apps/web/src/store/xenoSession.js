import {create} from 'zustand';

const saved=()=>{try{return JSON.parse(sessionStorage.getItem('xeno-learning-session')||'{}')}catch{return {}}};
const persist=(s)=>{try{sessionStorage.setItem('xeno-learning-session',JSON.stringify({mode:s.mode,conversationId:s.conversationId,liveMeta:s.liveMeta}))}catch{}};
export const useXenoSession=create((set,get)=>({
  mode:saved().mode||'curious', conversationId:saved().conversationId||null, liveMeta:saved().liveMeta||null,
  setMode:(mode)=>set(s=>{const n={...s,mode};queueMicrotask(()=>persist(get()));return {mode}}),
  setConversationId:(conversationId)=>set(()=>{queueMicrotask(()=>persist(get()));return {conversationId}}),
  setLiveMeta:(liveMeta)=>set(()=>{queueMicrotask(()=>persist(get()));return {liveMeta}}),
  reset:()=>set(()=>{sessionStorage.removeItem('xeno-learning-session');return {mode:'curious',conversationId:null,liveMeta:null}}),
}));
