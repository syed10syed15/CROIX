"""Regression gates for evidence integrity, recovery and persisted decisions."""
import asyncio
import json
import uuid
from types import SimpleNamespace

import pytest
from app.ai.providers.base import Generation
from app.config import settings
from app.diagnostics.engine import create_attempt
from app.diagnostics.question_bank import QUESTION_BANK
from app.knowledge import GRAPH
from app.learner.evidence_engine import learner_states
from app.main import execute_chat, conversation_detail
from app.models import Conversation, DiagnosticAttempt, Evidence, LearningDecision
from app.planning.advisor import advise
from app.planning.contracts import Action, Candidate, PlannerDecision
from app.schemas import ChatIn


def turn(db, user, text, cid=None, **kw):
    return asyncio.run(execute_chat(db, user.id, ChatIn(message=text, conversation_id=cid,
        request_id=str(uuid.uuid4()), **kw)))


def decision():
    return PlannerDecision(target_concept='distributive-property',focus_concept='distributive-property',
        learner_state_summary='One positive application',evidence_needed='Independent transfer',
        candidate_actions=[Candidate(action=Action.REVIEW,concept='distributive-property',utility=70,reason='Review is due',evidence_ids=[1]),
            Candidate(action=Action.TEACH_CONCEPT,concept='distributive-property',utility=65,reason='Explain the representation',evidence_ids=[1])],
        selected_action=Action.REVIEW,reason='Review is due',confidence=.65,verification_required=True,
        evidence_ids=[1],context_ids=[2],difficulty=.45,uncertainty=['Uncalibrated'])


@pytest.mark.parametrize('reply',[{'candidate_index':1},{'candidate_index':99},{'candidate_index':True},{},'timeout'])
def test_advisor_cannot_escape_safe_candidates(monkeypatch,reply):
    import app.planning.advisor as module
    monkeypatch.setattr(settings,'llm_provider','router')
    async def fake(*a,**kw):
        if reply=='timeout': raise TimeoutError('synthetic')
        return reply,Generation('json','groq','reasoning-test'),None
    monkeypatch.setattr(module.model_router,'generate_structured',fake)
    original=decision()
    revised,meta=asyncio.run(advise(original,{'learner_states':{},'reported_context':{},'recent_actions':[],'resources':{}}))
    if reply=={'candidate_index':1} and type(reply['candidate_index']) is int:
        assert revised.selected_action==Action.TEACH_CONCEPT and meta['used'] and revised.verification_required
    else:
        assert revised==original and not meta['used']
    assert not revised.may_update_mastery


def test_curious_why_survives_prior_multiplication_error_and_exhaustion(dbuser,observe):
    db,u=dbuser
    observe(concept='multiplication',passed=False,key='historical-multiplication')
    old=Conversation(user_id=u.id,mode='curious',target_concept='multiplication');db.add(old);db.flush()
    for spec in QUESTION_BANK['multiplication']:
        create_attempt(db,u.id,old.id,'curious',spec).status='fail'
    a=turn(db,u,"I know 3(x+4)=3x+12, but why must both terms be multiplied?",mode='curious')
    b=turn(db,u,"I feel comfortable expanding simple expressions. What I'm uncertain about is why the 3 has to multiply both x and 4. I want to understand the reason, not memorize the rule.",a['conversation_id'])
    for item in (a,b):
        p=item['engine_metadata']['planner']
        assert item['target_concept_slug']=='distributive-property'
        assert p['focus_concept']=='distributive-property' and p['selected_action']=='TEACH_CONCEPT'
        assert 'no more unused' not in item['reply'].lower()
    assert learner_states(db,u.id)['distributive-property']['mastery'] is None


def test_replacing_pending_probe_does_not_mark_it_wrong(dbuser):
    db,u=dbuser
    a=turn(db,u,'Test me on multiplication',mode='curious',target_concept='multiplication')
    previous=db.query(DiagnosticAttempt).filter_by(status='pending').one()
    b=turn(db,u,'Test me again',a['conversation_id'])
    assert previous.status=='superseded'
    assert db.query(DiagnosticAttempt).filter_by(status='pending').count()==1
    assert not db.query(Evidence).filter_by(accepted=True).count()
    assert a['engine_metadata']['diagnostic']['key']!=b['engine_metadata']['diagnostic']['key']


def test_free_derivation_cannot_hide_wrong_step_behind_correct_endpoint(dbuser):
    db,u=dbuser
    turn(db,u,'3x+5=20, so 3x=20, then x=5.',mode='exam',target_concept='linear-equations')
    states=learner_states(db,u.id)
    assert states['linear-equations']['positive_count']==0
    assert states['equation-balance']['negative_count']==1


def test_prompted_correct_endpoint_with_wrong_distribution_is_not_positive_parent(dbuser):
    db,u=dbuser
    a=turn(db,u,'Test me on linear equations',mode='exam',target_concept='linear-equations')
    b=turn(db,u,'x=5',a['conversation_id'])
    c=turn(db,u,'x=4',a['conversation_id'],reasoning_steps=['3*(x+2)=18','3*x+2=18','x=4'])
    state=learner_states(db,u.id)
    assert state['linear-equations']['positive_count']==1
    assert state['distributive-property']['negative_count']==1


def test_challenge_after_budget_keeps_transfer_dimension(dbuser):
    db,u=dbuser
    a=turn(db,u,'Why does 3(x+4)=3x+12?',mode='curious')
    conv=db.get(Conversation,a['conversation_id']);conv.diagnostic_count=100;db.flush()
    b=turn(db,u,'Give me a harder problem without explaining first',conv.id)
    spec=json.loads(db.query(DiagnosticAttempt).filter_by(status='pending').one().spec_json)
    assert spec['evidence_kind']=='transfer' and spec['difficulty']>=.65
    assert b['engine_metadata']['planner']['selected_action'] in {'CHALLENGE','GENERATE_PROBE'}


def test_unsupported_grading_recovers_into_instruction(dbuser):
    from app.diagnostics.generation import supports
    db,u=dbuser
    concept=next(c for c in sorted(GRAPH) if not supports(c) and c not in QUESTION_BANK)
    a=turn(db,u,'Test me on this goal',mode='curious',target_concept=concept)
    assert a['reply'] and 'no more unused' not in a['reply'].lower()
    assert a['engine_metadata']['planner']['selected_action']=='TEACH_CONCEPT'
    assert not db.query(Evidence).filter_by(accepted=True).count()


def test_history_restores_same_decision_and_goal(dbuser):
    db,u=dbuser
    a=turn(db,u,'Why does 3(x+4)=3x+12?',mode='curious')
    saved=conversation_detail(a['conversation_id'],user=u,db=db)
    assert saved['messages'][-1]['meta']['engine_metadata']['decision_id']==a['engine_metadata']['decision_id']
    assert saved['engine_metadata']['planner']==a['engine_metadata']['planner']
    row=db.query(LearningDecision).one()
    assert row.policy_version==json.loads(row.trace_json)['policy_version']==a['engine_metadata']['policy_version']


def test_explicit_new_goal_clears_old_repair_focus_and_keeps_evidence(dbuser):
    db,u=dbuser
    a=turn(db,u,'4(x+3)=4x+3.',mode='curious',target_concept='distributive-property')
    assert a['engine_metadata']['planner']['selected_action']=='REPAIR_MISCONCEPTION'
    b=turn(db,u,'Test me on factoring',a['conversation_id'],target_concept='factoring')
    assert b['target_concept_slug']=='factoring'
    assert b['engine_metadata']['planner']['focus_concept']=='factoring'
    assert learner_states(db,u.id)['distributive-property']['negative_count']==1


def test_corrupt_session_fails_visibly_without_discarding_evidence(api_client):
    from app.database import SessionLocal
    a=api_client.post('/api/v1/chat',json={'message':'Why does 3(x+4)=3x+12?','mode':'curious'}).json()
    with SessionLocal() as db:
        conv=db.get(Conversation,a['conversation_id']);conv.session_data='[]';db.commit()
    result=api_client.get('/api/v1/conversations/'+str(a['conversation_id']))
    assert result.status_code==503 and 'saved evidence is preserved' in result.json()['detail']


def test_compatibility_topic_analysis_preserves_unknowns(monkeypatch):
    import app.ai.pipelines.topic_analysis as module
    async def fake(*args,**kwargs):
        assert "'mastery': None" in kwargs['user_prompt']
        assert "'mastery': 0.5" not in kwargs['user_prompt']
        return {'target':'factoring','explanation':'','probable_gaps':[],'foundational_concepts':[],'common_misconceptions':[]},None,None
    monkeypatch.setattr(module.model_router,'generate_structured',fake)
    assert asyncio.run(module.analyze_topic('factoring',{'factoring':None},{}))['target']=='factoring'
