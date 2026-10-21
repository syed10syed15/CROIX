import React from 'react';
import {MotionConfig} from 'framer-motion';
import ReactDOM from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import App from './App';
import {ToastProvider} from './components/ui/Toast';
import './styles/globals.css';
ReactDOM.createRoot(document.getElementById('root')).render(<React.StrictMode><MotionConfig reducedMotion="user"><BrowserRouter><ToastProvider><App/></ToastProvider></BrowserRouter></MotionConfig></React.StrictMode>);

if ('serviceWorker' in navigator && import.meta.env.PROD) {
 window.addEventListener('load',async()=>{try{
  const registration=await navigator.serviceWorker.register('/sw.js');
  const offer=()=>{
   const button=document.createElement('button');button.className='pwa-update';button.textContent='Update ready · save your work and reload';
   button.onclick=()=>{registration.waiting?.postMessage({type:'ACTIVATE_UPDATE'});button.remove()};document.body.appendChild(button);
  };
  if(registration.waiting)offer();
  registration.addEventListener('updatefound',()=>{const worker=registration.installing;worker?.addEventListener('statechange',()=>{if(worker.state==='installed'&&navigator.serviceWorker.controller)offer()})});
  let refreshing=false;navigator.serviceWorker.addEventListener('controllerchange',()=>{if(!refreshing&&navigator.serviceWorker.controller){refreshing=true;location.reload()}});
 }catch(e){console.warn('Offline shell unavailable',e.message)}});
}
