#!/usr/bin/env python3
"""Start the actual API and Vite processes with a temporary, synthetic-only DB."""
import argparse,json,os,subprocess,sys,tempfile,time,uuid
from pathlib import Path
import httpx
ROOT=Path(__file__).resolve().parents[1]
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',default='artifacts/runtime-smoke.json');a=ap.parse_args();report={'validation':'local HTTP smoke with mock language provider','real_learners':0,'checks':{}}
 with tempfile.TemporaryDirectory(prefix='xeno-smoke-') as tmp:
  env={**os.environ,'APP_ENV':'test','LLM_PROVIDER':'mock','XENO_DEMO_DIRECT_LLM':'false','CROIX_OFFLINE_MODE':'only','ALLOW_DEMO_USER':'true','DATABASE_URL':'sqlite:///'+str(Path(tmp)/'synthetic.db'),'REDIS_URL':'','RATE_LIMIT_USER_DAY':'10000','GROQ_API_KEY':'','OPENAI_API_KEY':'','GEMINI_API_KEY':''}
  processes=[]
  try:
   with open(Path(tmp)/'api.log','w') as log:
    proc=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--app-dir','apps/api','--host','127.0.0.1','--port','8132'],cwd=ROOT,env=env,stdout=log,stderr=log);processes.append(proc)
    with httpx.Client(base_url='http://127.0.0.1:8132',timeout=30,trust_env=False) as c:
     for i in range(40):
      if proc.poll() is not None:raise RuntimeError('API stopped: '+Path(tmp,'api.log').read_text())
      try:
       if c.get('/ready').status_code==200:break
      except httpx.TransportError:pass
      time.sleep(.25)
     else:raise RuntimeError('API readiness timed out')
     report['checks']['ready']=c.get('/ready').status_code==200
     assert c.get('/api/v1/progress').json()['average_mastery'] is None
     def turn(message,cid=None,target='factoring'):
      payload={'message':message,'conversation_id':cid,'mode':'curious','target_concept':target,'request_id':str(uuid.uuid4())}
      r=c.post('/api/v1/chat',json=payload);r.raise_for_status();return r.json(),payload
     initial,_=turn('I want to learn factoring');cid=initial['conversation_id']
     probe,_=turn('Ready',cid);assert probe['engine_metadata']['diagnostic']['key']=='factor-1'
     repair,_=turn('0',cid);assert repair['phase']=='guided_discovery'
     post,_=turn('I will check the product',cid);assert post['engine_metadata']['diagnostic']['key']=='factor-2'
     success,payload=turn('(x+1)*(x+4)',cid)
     history=c.get('/api/v1/learner/concepts/factoring').json();assert history['evidence_count']==2
     assert c.post('/api/v1/chat',json=payload).json()==success
     assert c.get('/api/v1/learner/concepts/factoring').json()['evidence_count']==2
     report['checks'].update(cold_start_unknown=True,full_loop=True,retry_deduplicated=True)
     decision=c.get('/api/v1/learner/decisions/'+str(success['engine_metadata']['decision_id'])).json();assert len(decision['evidence_ids'])==2
     report['checks']['decision_evidence_links']=True
     stream=c.post('/api/v1/chat/stream',json=payload);assert 'event: done' in stream.text;report['checks']['committed_sse']=True
     p=c.get('/api/v1/progress').json();assert any(x['outcome']=='immediate_improvement_observed' for x in p['learning_outcomes']);assert p['reviews']
     report['checks'].update(followup_outcome=True,review_scheduled=True)
     why,_=turn("I know that 3(x + 4) = 3x + 12, but I don't really understand why multiplying 3 by both terms is allowed.",target=None)
     curious_id=why['conversation_id'];planned=why['engine_metadata']['planner']
     assert why['target_concept_slug']=='distributive-property'
     assert planned['target_concept']=='distributive-property' and planned['possible_prerequisite_gap'] is None
     assert planned['selected_action']=='TEACH_CONCEPT' and '(x+4)+(x+4)+(x+4)' in why['reply']
     assert c.get('/api/v1/learner/concepts/distributive-property').json()['evidence_count']==0
     report['checks']['curious_target_and_self_report_safety']=True
     detail=c.get('/api/v1/conversations/'+str(curious_id));detail.raise_for_status()
     saved=detail.json()['engine_metadata']['planner']
     assert saved['reason']==planned['reason'] and saved['target_concept']==planned['target_concept']
     assert not any(k in saved for k in ('chain_of_thought','thoughts','reasoning_content'))
     report['checks']['persisted_safe_why_metadata']=True
     demonstrated,_=turn("So 5(a + 2) means five copies of the whole quantity a + 2. That gives me five a's and five 2's, so 5a + 10.",curious_id,target=None)
     evidence=c.get('/api/v1/learner/concepts/distributive-property').json()
     assert evidence['evidence_count']==1
     assert evidence['evidence'][0]['evidence_kind']=='conceptual_explanation'
     assert demonstrated['engine_metadata']['planner']['evidence_ids']
     report['checks']['conceptual_evidence_through_http']=True
     harder,_=turn('Give me a slightly harder distributive-law problem so I can prove I understand.',curious_id,target=None)
     metadata=harder['engine_metadata']
     assert metadata['diagnostic']['generation_id'] and metadata['verification']['verified']
     assert metadata['probe_provenance']['provider'] and metadata['probe_provenance']['model']
     assert metadata['verification']['method'].startswith('independent_probe_')
     report['checks']['verified_generated_probe_through_http']=True
     returning,_=turn('What have I demonstrated that I understand, and what are you still uncertain about?',target=None)
     assert returning['conversation_id']!=curious_id
     assert returning['engine_metadata']['planner']['selected_action']=='REPORT_PROGRESS'
     assert returning['engine_metadata']['planner']['evidence_ids'] and 'Distributive Property' in returning['reply']
     report['checks']['cross_session_evidence_report']=True
   with open(Path(tmp)/'web.log','w') as log:
    web=subprocess.Popen(['node','node_modules/vite/bin/vite.js','--host','127.0.0.1','--port','5132','--strictPort'],cwd=ROOT/'apps/web',env=env,stdout=log,stderr=log);processes.append(web)
    with httpx.Client(timeout=2,trust_env=False) as c:
     for i in range(40):
      if web.poll() is not None:raise RuntimeError('Vite stopped: '+Path(tmp,'web.log').read_text())
      try:
       response=c.get('http://127.0.0.1:5132')
       if response.status_code==200:break
      except httpx.TransportError:pass
      time.sleep(.25)
     else:raise RuntimeError('Vite startup timed out')
     report['checks']['vite_serves_application']='id="root"' in response.text
  finally:
   for proc in processes:
    proc.terminate()
    try:proc.wait(timeout=5)
    except subprocess.TimeoutExpired:proc.kill();proc.wait()
 report['passed']=all(report['checks'].values());report['check_count']=len(report['checks']);out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
 return 0 if report['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
