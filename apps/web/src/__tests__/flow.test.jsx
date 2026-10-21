// @vitest-environment jsdom
import React,{act} from 'react';
import {createRoot} from 'react-dom/client';
import {MemoryRouter,Routes,Route} from 'react-router-dom';
import {it,expect,vi,beforeEach,afterEach} from 'vitest';
import ProgressPage from '../pages/ProgressPage';
import LearnPage from '../pages/LearnPage';
import {useXenoSession} from '../store/xenoSession';
import {api,streamChat,multimodalChat} from '../lib/api';
vi.mock('../lib/api',()=>({api:vi.fn(),streamChat:vi.fn(),multimodalChat:vi.fn()}));
vi.mock('../components/learning/MultimodalDock',()=>({MultimodalDock:({onUpload})=><button onClick={()=>onUpload({name:'math.png'})}>Upload fixture</button>}));
let div,root;globalThis.IS_REACT_ACT_ENVIRONMENT=true;
beforeEach(()=>{vi.clearAllMocks();localStorage.clear();useXenoSession.getState().reset();div=document.createElement('div');document.body.appendChild(div);root=createRoot(div)});
afterEach(async()=>{await act(async()=>root.unmount());div.remove()});
async function render(c,path="/"){await act(async()=>root.render(<MemoryRouter initialEntries={[path]}><Routes><Route path="/*" element={c}/><Route path="/chat/:id" element={c}/></Routes></MemoryRouter>))}
async function click(label){const btn=[...div.querySelectorAll('button')].find(b=>b.textContent.trim()===label||b.getAttribute("aria-label")===label);expect(btn).toBeTruthy();await act(async()=>btn.click())}
it('cold progress displays no invented percentages or trend',async()=>{
 api.mockImplementation(path=>Promise.resolve(path==='/progress'?{measured_concepts:0,unknown_concepts:207,average_mastery:null,history:[],reviews:[],weakest:[],learning_outcomes:[],active_misconceptions:[]}:{recommendations:[]}));await render(<ProgressPage/>);expect(div.textContent).toContain('Not yet observed');expect(div.textContent).toContain('No recorded observations');expect(div.textContent).not.toContain('58%');
});
it('retry reuses the exact request and does not duplicate saved messages',async()=>{
 api.mockImplementation(path=>Promise.resolve(path==='/conversations'?{id:5,mode:'curious'}:{nodes:[]}));streamChat.mockRejectedValueOnce(new Error('Connection lost')).mockImplementationOnce(async(payload,events)=>{events.onMeta({conversation_id:5,state_version:2,engine_metadata:{decision_id:1},target_concept_slug:'factoring'});events.onDelta('Try a fresh problem');events.onDone()});await render(<LearnPage/>);
 const input=div.querySelector('[aria-label="Your answer or question"]');await act(async()=>{const setter=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;setter.call(input,'Learn factoring');input.dispatchEvent(new Event('input',{bubbles:true}))});
 await click('Submit');expect(div.textContent).toContain('Connection lost');await click('Retry or recover saved turn');expect(streamChat.mock.calls[0][0]).toEqual(streamChat.mock.calls[1][0]);expect(div.textContent).toContain('Try a fresh problem');expect(useXenoSession.getState().conversationId).toBe(5);
});
it('uploads populate a confirmation draft and never silently submit it',async()=>{
 api.mockImplementation(path=>Promise.resolve(path==='/conversations'?{id:5,mode:'curious'}:{nodes:[]}));multimodalChat.mockResolvedValue({requires_confirmation:true,normalized_content:'2*x+1=7'});await render(<LearnPage/>);await click('Upload fixture');expect(div.querySelector('[aria-label="Your answer or question"]').value).toBe('2*x+1=7');expect(streamChat).not.toHaveBeenCalled();expect(div.textContent).toContain('It has not been scored');
});

async function enter(selector,value){
 const input=div.querySelector(selector);expect(input).toBeTruthy();
 await act(async()=>{const proto=input.tagName==='TEXTAREA'?window.HTMLTextAreaElement.prototype:window.HTMLInputElement.prototype;Object.getOwnPropertyDescriptor(proto,'value').set.call(input,value);input.dispatchEvent(new Event('input',{bubbles:true}))});
}
it('resumed conversation restores the goal and stored Why rationale',async()=>{
 const plan={target_concept:'linear-equations',focus_concept:'distributive-property',selected_action:'REPAIR_MISCONCEPTION',reason:'A verified expansion needs attention.',evidence_needed:'Fresh expansion',minutes_remaining:15};
 useXenoSession.setState({conversationId:42});
 api.mockImplementation(path=>Promise.resolve(path==='/knowledge-map'?{nodes:[{id:'linear-equations',name:'Linear equations'}]}:path==='/learner/decisions/7'?{reason:plan.reason,action:plan.selected_action,evidence_ids:[3],limitation:'Not calibrated'}:{id:42,mode:'exam',target_concept:'linear-equations',engine_metadata:{planner:plan},messages:[{role:'xeno',content:'Count both terms',meta:{engine_metadata:{decision_id:7}}}]}));
 await render(<LearnPage/>,'/chat/42');expect(div.textContent).toContain('Your learning goal remains the same');expect(div.querySelector('[aria-label="Minutes available"]').value).toBe('15');
 await click('Why this next step?');expect(api).toHaveBeenCalledWith('/learner/decisions/7');expect(div.textContent).toContain('Evidence: 3');
});
it('confirmed transcription and exam minutes reach the normal evidence turn only on submit',async()=>{
 api.mockImplementation(path=>Promise.resolve(path==='/conversations'?{id:5,mode:'curious'}:{nodes:[]}));useXenoSession.setState({mode:'exam'});
 multimodalChat.mockResolvedValue({requires_confirmation:true,normalized_content:'3x+5=20, so x=5',transcription_id:123});
 streamChat.mockImplementation(async(payload,events)=>{events.onMeta({conversation_id:5,state_version:2,engine_metadata:{}});events.onDelta('One checked example');events.onDone()});
 await render(<LearnPage/>);await enter('[aria-label="Minutes available"]','15');await click('Upload fixture');expect(streamChat).not.toHaveBeenCalled();await click('Submit');
 expect(streamChat.mock.calls[0][0]).toEqual(expect.objectContaining({mode:'exam',exam_minutes_remaining:15,confirmed_transcription_id:123}));
 await enter('[aria-label="Your answer or question"]','What next?');await click('Submit');expect(streamChat.mock.calls[1][0].confirmed_transcription_id).toBeNull();
 await click('New chat');expect(useXenoSession.getState().mode).toBe('exam');expect(useXenoSession.getState().conversationId).toBe(5);
});
it('invalid time constraint is explained without submitting a turn',async()=>{
 api.mockImplementation(path=>Promise.resolve(path==='/conversations'?{id:5,mode:'curious'}:{nodes:[]}));useXenoSession.setState({mode:'exam'});await render(<LearnPage/>);
 await enter('[aria-label="Minutes available"]','0');await enter('[aria-label="Your answer or question"]','Test me');await click('Submit');
 expect(streamChat).not.toHaveBeenCalled();expect(div.textContent).toContain('Enter a whole number of minutes');
});
