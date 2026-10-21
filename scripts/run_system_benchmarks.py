#!/usr/bin/env python3
"""Offline subsystem scenarios. All predictions here are fixtures, never a model score."""
import argparse,asyncio,hashlib,json,sys,time,tempfile
from pathlib import Path
from datetime import datetime,timezone,timedelta
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'apps'/'api'))
from app.math.verifier import verify_math
from app.learner.estimator import estimate
from app.learner.reasoning import check_steps
from app.knowledge import validate_curriculum,GRAPH,CURRICULUM_VERSION,prerequisite_path
from app.diagnostics.question_bank import DiagnosticSpec,QUESTION_BANK
from app.diagnostics.evaluator import evaluate_diagnostic
from app.learner.evidence_engine import apply_diagnostic_result,learner_states,record_misconception
from app.learner.policy import recommendations
from app.learner.retention import review_view
from app.models import User,Conversation,Message,DiagnosticAttempt,Evidence,ReviewSchedule
from app.database import Base
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

def run():
 cases_path=ROOT/'benchmarks'/'system_cases_v1.json';cases=json.loads(cases_path.read_text());results=[]
 def check(subsystem,name,fn):
  start=time.perf_counter()
  try:passed,detail=fn();error=None
  except Exception as exc:passed,detail,error=False,{},type(exc).__name__+': '+str(exc)
  results.append({'subsystem':subsystem,'case':name,'passed':bool(passed),'milliseconds':round(1000*(time.perf_counter()-start),3),'detail':detail,'error':error})
 for c in cases['mathematics']:
  def f(c=c):
   v=verify_math(c['answer'],c['expected'],kind=c['kind'],original_expression=c.get('source'));return v.status==c['status'],{'expected_status':c['status'],'actual':v.to_dict()}
  check('mathematical_verification',c['id'],f)
 for c in cases['reasoning']:
  def f(c=c):
   spec=DiagnosticSpec(key=c['id'],concept_slug=c['concept'],prompt='fixture',expected='0',answer_kind='solution_set',source_expression=c['source']);observations=check_steps(spec,c['steps']);actual=observations[0]['passed'] if observations else None;return actual is c['signal'],{'observations':observations}
  check('reasoning_evidence',c['id'],f)
 check('graph','structure',lambda:(bool(validate_curriculum()),{'nodes':len(GRAPH),'edges':sum(map(len,GRAPH.values())),'version':CURRICULUM_VERSION,'probe_concepts':len(QUESTION_BANK),'probes':sum(map(len,QUESTION_BANK.values()))}))
 check('graph','quadratics-factorization-path',lambda:(bool(prerequisite_path('quadratics','factoring-trinomials')),{'path':prerequisite_path('quadratics','factoring-trinomials')}))
 now=datetime(2026,1,1,tzinfo=timezone.utc)
 def obs(i,positive=True,assisted=0):return {'id':i,'signal':'positive' if positive else 'negative','accepted':True,'weight':1/(1+assisted),'created_at':now.isoformat(),'item_key':f'probe-{i}','item_family':f'family-{i%2}','assistance':assisted}
 check('estimation','cold-start-abstains',lambda:(estimate([],now)['mastery'] is None,estimate([],now)))
 check('estimation','one-correct-is-uncertain',lambda:(estimate([obs(1)],now)['status']=='uncertain',estimate([obs(1)],now)))
 for n in (1,3,10,30):
  check('memory_replay',f'{n}-observations-order-invariant',lambda n=n:(estimate([obs(i) for i in range(n)],now)==estimate([obs(i) for i in reversed(range(n))],now),{'count':n}))
 check('forgetting','age-widens-uncertainty-without-negative-evidence',lambda:(estimate([obs(i) for i in range(8)],now+timedelta(days=120))['confidence']<estimate([obs(i) for i in range(8)],now)['confidence'],{'before':estimate([obs(i) for i in range(8)],now),'after':estimate([obs(i) for i in range(8)],now+timedelta(days=120))}))
 engine=create_engine('sqlite://');Base.metadata.create_all(engine)
 with Session(engine) as db:
  u=User(email='synthetic@example.com',password_hash='fixture');db.add(u);db.flush();conv=Conversation(user_id=u.id,mode='curious');db.add(conv);db.flush()
  for i,passed in enumerate([False,False,True]):
   msg=Message(user_id=u.id,conversation_id=conv.id,role='user',content='synthetic answer');db.add(msg);db.flush();a=DiagnosticAttempt(user_id=u.id,conversation_id=conv.id,concept_slug='distributive-property',question_key=f'dist-case-{i}',fingerprint=f'dist-case-{i}',prompt='fixture',engine='curious');db.add(a);db.flush()
   apply_diagnostic_result(db,u.id,'distributive-property',passed,int(passed),1,conv.id,msg.id,details={'attempt_id':a.id,'item_key':a.question_key,'item_family':'distribution','quote':msg.content},now=now+timedelta(days=i*2))
   ev=db.query(Evidence).filter_by(message_id=msg.id).one()
   if not passed:record_misconception(db,u.id,ev.concept_slug,'partial-distribution','procedural_error',1,evidence_id=ev.id)
  db.flush()
  from app.models import MisconceptionProfile
  check('misconceptions','specific-repeated-signature',lambda:(db.query(MisconceptionProfile).one().status=='supported',{'supporting_ids':json.loads(db.query(MisconceptionProfile).one().evidence_json)['supporting']}))
  check('pedagogy','due-review-priority-with-evidence',lambda:(recommendations(db,u.id,'multi-step-equations',now+timedelta(days=10))[0]['action']=='spaced_review',{'choice':recommendations(db,u.id,'multi-step-equations',now+timedelta(days=10))[0]}))
  check('retention','delayed-success-extents-interval',lambda:(db.query(ReviewSchedule).one().delayed_passes==1,review_view(db.query(ReviewSchedule).one(),now+timedelta(days=10))))
 # Router and custom serving are contract tested in backend suite, no model calls here.
 summary={}
 for r in results:
  bucket=summary.setdefault(r['subsystem'],{'passed':0,'cases':0,'milliseconds':0});bucket['passed']+=int(r['passed']);bucket['cases']+=1;bucket['milliseconds']+=r['milliseconds']
 return {'benchmark_version':'system-cases-v1','case_sha256':hashlib.sha256(cases_path.read_bytes()).hexdigest(),'validation_type':'offline_synthetic_software_scenarios','live_model_calls':0,'real_learners':0,'summary':summary,'passed':all(r['passed'] for r in results),'results':results}

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',default='artifacts/system-benchmarks.json');a=ap.parse_args();report=run();out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2,default=str));print(json.dumps({k:v for k,v in report.items() if k!='results'},indent=2));raise SystemExit(0 if report['passed'] else 1)
if __name__=='__main__':main()
