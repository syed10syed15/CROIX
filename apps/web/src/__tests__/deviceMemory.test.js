// @vitest-environment jsdom
import 'fake-indexeddb/auto';
import {beforeEach,it,expect} from 'vitest';
import {indexConversationMessages,retrieveDeviceContext,inspectDeviceMemory,clearDeviceMemory,deleteConversationMemory} from '../lib/deviceMemory';
import {saveDeviceChat,readDeviceChat,removeDeviceChat} from '../lib/deviceChats';
import {saveDeviceSource,listDeviceSources,removeDeviceSource} from '../lib/deviceSources';
import {reconcileCachedConversations,getCachedConversations,upsertCachedConversation} from '../lib/chatCache';
beforeEach(async()=>{localStorage.clear();localStorage.setItem('croix-device-scope','learner-a');await clearDeviceMemory()});
it('retrieves relevant chunks, preserves provenance and isolates accounts',async()=>{
 await indexConversationMessages(1,[{role:'user',text:'Fourier transforms decompose signals into frequencies.'},{role:'assistant',text:'Fourier transform examples may contain errors.'}]);
 const text=await retrieveDeviceContext('Fourier transform',{currentConversationId:1});expect(text).toContain('unverified generated text');expect(text).toContain('learner statement');
 expect(await retrieveDeviceContext('unrelatedbotany')).toBe('');
 localStorage.setItem('croix-device-scope','learner-b');expect(await retrieveDeviceContext('Fourier')).toBe('');
});
it('respects opt out, cross-chat scope, deduplication and deletion',async()=>{
 const messages=[{role:'user',text:'Recursion uses a base case.'}];await indexConversationMessages(8,messages);await indexConversationMessages(8,messages);expect((await inspectDeviceMemory()).length).toBe(1);
 localStorage.setItem('croix-cross-memory:learner-a','false');expect(await retrieveDeviceContext('Recursion',{currentConversationId:9})).toBe('');expect(await retrieveDeviceContext('Recursion',{currentConversationId:8})).toContain('Recursion');
 localStorage.setItem('croix-memory-enabled:learner-a','false');expect(await retrieveDeviceContext('Recursion',{currentConversationId:8})).toBe('');await deleteConversationMemory(8);expect(await inspectDeviceMemory()).toHaveLength(0);
});
it('keeps raw device history isolated and removes deleted server indexes',async()=>{
 await saveDeviceChat(-1,[{role:'user',text:'my saved chat'}]);expect((await readDeviceChat(-1))[0].text).toBe('my saved chat');localStorage.setItem('croix-device-scope','learner-b');expect(await readDeviceChat(-1)).toEqual([]);localStorage.setItem('croix-device-scope','learner-a');await removeDeviceChat(-1);expect(await readDeviceChat(-1)).toEqual([]);
 upsertCachedConversation({id:1,title:'deleted on server'});upsertCachedConversation({id:-1,title:'device only',local_only:true});reconcileCachedConversations([{id:2,title:'server'}]);expect(getCachedConversations().map(r=>r.id).sort()).toEqual([-1,2]);
});
it('keeps in-flight device writes bound to the account that started them',async()=>{
 const chat=saveDeviceChat(-900,[{role:'user',text:'only learner a'}]);
 const source=saveDeviceSource({id:900,title:'Only learner a',chunks:[]});
 localStorage.setItem('croix-device-scope','learner-b');
 await Promise.all([chat,source]);
 expect(await readDeviceChat(-900)).toEqual([]);
 expect((await listDeviceSources()).some(s=>s.id===900)).toBe(false);
 localStorage.setItem('croix-device-scope','learner-a');
 expect((await readDeviceChat(-900))[0].text).toBe('only learner a');
 expect((await listDeviceSources()).some(s=>s.id===900)).toBe(true);
 await removeDeviceChat(-900);await removeDeviceSource(900);
});
