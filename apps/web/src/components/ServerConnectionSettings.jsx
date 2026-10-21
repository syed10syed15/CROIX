import React,{useState} from 'react';
import {API} from '../lib/api';
export default function ServerConnectionSettings(){
 const [value,setValue]=useState(API),[error,setError]=useState('');
 function save(){try{const url=new URL(value);if(url.username||url.password||!['http:','https:'].includes(url.protocol))throw new Error('Use an HTTP(S) API address without credentials.');localStorage.setItem('croix-api-url',url.href.replace(/\/$/,''));location.reload()}catch(e){setError(e.message)}}
 return <details className="server-connection"><summary>Server connection</summary><p>Enter your CROIX API address ending in /api/v1. On a phone, 127.0.0.1 refers to the phone. Use HTTPS for a hosted API; Android release builds reject cleartext HTTP.</p><label>API address<input type="url" value={value} onChange={e=>setValue(e.target.value)}/></label><button type="button" onClick={save}>Save and reload</button>{error&&<p role="alert">{error}</p>}</details>;
}
