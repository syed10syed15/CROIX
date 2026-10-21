// @vitest-environment jsdom
import React,{act} from 'react';
import {createRoot} from 'react-dom/client';
import {MemoryRouter} from 'react-router-dom';
import {it,expect,vi} from 'vitest';
import {Sidebar} from '../App';
import {ToastProvider} from '../components/ui/Toast';
globalThis.IS_REACT_ACT_ENVIRONMENT=true;
for(const size of [10,100,1000])it(`browses ${size} chats through one scroll surface and offers both dock edges`,async()=>{
 const div=document.createElement('div');document.body.append(div);const root=createRoot(div);const dock=vi.fn();const rows=Array.from({length:size},(_,i)=>({id:i+1,title:'Chat '+(i+1),mode:'curious',updated_at:new Date().toISOString()}));
 await act(async()=>root.render(<MemoryRouter><ToastProvider><Sidebar collapsed={false} mobileOpen={false} setMobileOpen={()=>{}} rows={rows} setRows={()=>{}} onNewChat={()=>{}} onSearch={()=>{}} onDeleteChat={()=>{}} user={{email:'test@example.org'}} dock="left" setDock={dock}/></ToastProvider></MemoryRouter>));
 expect(div.querySelectorAll('.sidebar-scroll')).toHaveLength(1);expect(div.querySelector('.sidebar-scroll .sidebar-tools')).toBeTruthy();
 expect(div.querySelectorAll('.conversation-item')).toHaveLength(Math.min(100,size));
 for(let n=100;n<size;n+=100){const more=[...div.querySelectorAll('button')].find(b=>b.textContent.startsWith('Load 100 more'));expect(more).toBeTruthy();await act(async()=>more.click())}
 expect(div.querySelectorAll('.conversation-item')).toHaveLength(size);
 await act(async()=>div.querySelector('[aria-label="Dock sidebar right"]').click());expect(dock).toHaveBeenCalledWith('right');
 await act(async()=>root.unmount());div.remove();
});
