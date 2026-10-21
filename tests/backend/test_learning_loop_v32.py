import asyncio,json,uuid
from datetime import datetime,timezone
import pytest
from app.ai.pipelines.learning import prepare_turn,complete_turn,generate_plan_text
from app.models import Evidence,DiagnosticAttempt,LearningDecision,LearningOutcome,Message,Conversation,TurnReceipt
from app.schemas import ChatIn
from app.learner.evidence_engine import learner_states

def run(coro):return asyncio.run(coro)
def turn(db,user,cid=None,message='I want to learn factoring',target=None,steps=None,mode=None):
 p=run(prepare_turn(db,user.id,ChatIn(message=message,conversation_id=cid,target_concept=target,mode=mode,reasoning_steps=steps or [])))
 text,g=run(generate_plan_text(db,user.id,p.plan));run(complete_turn(db,user.id,p.conv,p.plan,text,g,message));db.flush();return p

def test_full_loop_error_hint_new_item_outcome_and_evidence(dbuser):
 db,u=dbuser;p=turn(db,u,target='factoring-trinomials',mode='curious');cid=p.conv.id
 p=turn(db,u,cid,'I am unsure');a=db.query(DiagnosticAttempt).filter_by(conversation_id=cid,status='pending').one()
 p=turn(db,u,cid,'0');assert p.plan.intervention_type=='socratic_repair'
 negative=db.query(Evidence).filter_by(accepted=True).one();assert negative.signal=='negative'
 p=turn(db,u,cid,'I will check the factors');b=db.query(DiagnosticAttempt).filter_by(conversation_id=cid,status='pending').one();assert a.question_key!=b.question_key
 p=turn(db,u,cid,b.expected);states=learner_states(db,u.id)
 assert states['factoring-trinomials']['evidence_count']==2
 assert states['quadratics']['mastery'] is None
 outcome=db.query(LearningOutcome).filter_by(pre_evidence_id=negative.id).one()
 assert outcome.outcome=='immediate_improvement_observed' and outcome.intervention_id
 trace=json.loads(db.get(LearningDecision,p.plan.metadata['decision_id']).trace_json)
 assert trace['evidence_ids'] and not trace['optimality_validated']
 assert set(trace['evidence_ids']) <= {r.id for r in db.query(Evidence).filter_by(accepted=True)}

def test_hint_does_not_resolve_attempt_and_discounts_result(dbuser):
 db,u=dbuser;p=turn(db,u,target='factoring',mode='curious');p=turn(db,u,p.conv.id,'Ready')
 attempt=db.query(DiagnosticAttempt).filter_by(status='pending').one();cid=p.conv.id
 p=turn(db,u,cid,'hint');assert p.plan.intervention_type=='hint' and attempt.status=='pending'
 assert not db.query(Evidence).filter_by(accepted=True).count()
 turn(db,u,cid,attempt.expected)
 ev=db.query(Evidence).filter_by(accepted=True).one();assert json.loads(ev.details)['weight']==.5

def test_prerequisite_reasoning_error_is_not_parent_failure(dbuser):
 db,u=dbuser;p=turn(db,u,target='quadratics',mode='curious');p=turn(db,u,p.conv.id,'Ready')
 a=db.query(DiagnosticAttempt).filter_by(status='pending').one();spec=json.loads(a.spec_json)
 assert spec['source_expression']
 turn(db,u,p.conv.id,'0',steps=[spec['source_expression'],'(x+1)*(x+4)=0'])
 evidence=db.query(Evidence).filter_by(accepted=True).all()
 assert [(e.concept_slug,e.signal) for e in evidence]==[('factoring-trinomials','negative')]
 assert learner_states(db,u.id)['quadratics']['mastery'] is None

def test_unanchored_steps_cannot_award_prerequisite_credit(dbuser):
 db,u=dbuser;p=turn(db,u,target='quadratics',mode='curious');p=turn(db,u,p.conv.id,'Ready')
 a=db.query(DiagnosticAttempt).filter_by(status='pending').one()
 turn(db,u,p.conv.id,a.expected,steps=['x+x','2*x'])
 assert not db.query(Evidence).filter_by(concept_slug='factoring-trinomials',accepted=True).count()

def test_explicit_new_target_cancels_old_question(dbuser):
 db,u=dbuser;p=turn(db,u,target='factoring',mode='curious');p=turn(db,u,p.conv.id,'Ready');a=db.query(DiagnosticAttempt).filter_by(status='pending').one()
 p=turn(db,u,p.conv.id,'Start a new goal',target='linear-equations');assert a.status=='cancelled'
 assert not db.query(Evidence).filter_by(accepted=True).count();assert p.conv.target_concept=='linear-equations'

def test_coverage_exhaustion_recovers_with_verified_dynamic_probe(dbuser):
 db,u=dbuser;p=turn(db,u,target='zero-product-property',mode='curious');p=turn(db,u,p.conv.id,'Ready')
 assert p.plan.intervention_type=='diagnostic'
 assert p.plan.metadata['verification']['verified']
 assert db.query(DiagnosticAttempt).count()==1

def test_assessment_budget_is_bounded(dbuser,monkeypatch):
 from app.config import settings
 monkeypatch.setattr(settings,'curious_diagnostic_budget',1)
 db,u=dbuser;p=turn(db,u,target='factoring',mode='curious');p=turn(db,u,p.conv.id,'Ready');a=db.query(DiagnosticAttempt).filter_by(status='pending').one()
 p=turn(db,u,p.conv.id,a.expected);assert p.plan.metadata['assessment_limit'];assert db.query(DiagnosticAttempt).count()==1

def test_atomic_json_and_sse_receipt_replay(api_client):
 c=api_client;payload={'message':'Learn factoring','mode':'curious','target_concept':'factoring','request_id':str(uuid.uuid4())}
 first=c.post('/api/v1/chat',json=payload);assert first.status_code==200,first.text
 replay=c.post('/api/v1/chat',json=payload);assert replay.json()==first.json()
 stream=c.post('/api/v1/chat/stream',json=payload);assert stream.status_code==200 and 'event: done' in stream.text
 cid=first.json()['conversation_id'];assert len(c.get(f'/api/v1/conversations/{cid}').json()['messages'])==2
 assert c.post('/api/v1/chat',json={**payload,'message':'Different'}).status_code==409
 assert c.post('/api/v1/chat',json={'message':'Ready','conversation_id':cid,'expected_state_version':99999}).status_code==409

def test_generation_failure_rolls_back_entire_turn(dbuser,monkeypatch):
 from app.main import execute_chat
 import app.main as main
 from fastapi import HTTPException
 db,u=dbuser;db.commit()
 async def fail(*a,**k):raise HTTPException(503,'unavailable')
 monkeypatch.setattr(main,'generate_plan_text',fail)
 with pytest.raises(HTTPException):run(execute_chat(db,u.id,ChatIn(message='Help factoring',mode='rescue',request_id='failed-turn-1')))
 assert db.query(Conversation).count()==0 and db.query(Message).count()==0 and db.query(LearningDecision).count()==0 and db.query(TurnReceipt).count()==0

def test_duplicate_requests_from_threads_commit_once(api_client):
 from concurrent.futures import ThreadPoolExecutor
 payload={'message':'Learn factoring','mode':'curious','request_id':str(uuid.uuid4())}
 with ThreadPoolExecutor(max_workers=2) as pool:responses=list(pool.map(lambda _:api_client.post('/api/v1/chat',json=payload),range(2)))
 assert all(r.status_code==200 for r in responses)
 assert responses[0].json()==responses[1].json()
 cid=responses[0].json()['conversation_id'];assert len(api_client.get(f'/api/v1/conversations/{cid}').json()['messages'])==2
