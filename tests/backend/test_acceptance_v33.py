"""Behavioral integration checks use real DB/verifier/planner and an offline language provider."""
import asyncio
import json
import uuid

from app.main import execute_chat
from app.models import Evidence, GeneratedProbe, DiagnosticAttempt, LearningDecision, MisconceptionProfile, Conversation
from app.learner.evidence_engine import learner_states
from app.schemas import ChatIn


def turn(db,u,message,cid=None,mode=None,steps=None,target=None):
    return asyncio.run(execute_chat(db,u.id,ChatIn(message=message,mode=mode,conversation_id=cid,
        reasoning_steps=steps or [],target_concept=target,request_id=str(uuid.uuid4()))))


def planner(result): return result['engine_metadata']['planner']


def test_curious_conceptual_error_correction_transfer(dbuser):
    db,u=dbuser
    a=turn(db,u,"I know that 3(x + 4) = 3x + 12, but I don't really understand why multiplying 3 by both terms is allowed. Can you help me understand it without just giving me a rule to memorize?",mode='curious')
    cid=a['conversation_id']
    assert a['target_concept_slug']=='distributive-property'
    assert planner(a)['selected_action']=='TEACH_CONCEPT'
    assert planner(a)['possible_prerequisite_gap'] is None
    assert planner(a)['focus_concept'] == 'distributive-property'
    assert a['engine_metadata']['debug']['possible_prerequisite_gap'] is None
    assert a['engine_metadata']['debug']['verification_summary']['verified'] is True
    assert '(x+4)+(x+4)+(x+4)' in a['reply']
    assert not db.query(Evidence).filter_by(accepted=True).count()
    b=turn(db,u,"Oh, so 5(a + 2) means five copies of the whole quantity a + 2. That gives me five a's and five 2's, so 5a + 10. Is that the reason?",cid)
    ev=db.query(Evidence).filter_by(accepted=True).one()
    assert ev.signal=='positive' and json.loads(ev.details)['evidence_kind']=='conceptual_explanation'
    assert learner_states(db,u.id)['distributive-property']['status']=='uncertain'
    c=turn(db,u,"Then would 4(x + 3) = 4x + 3? I multiplied the x by 4, so I think that's right.",cid)
    assert planner(c)['selected_action']=='REPAIR_MISCONCEPTION'
    assert db.query(MisconceptionProfile).one().code=='distribution-first-term-only'
    assert db.query(MisconceptionProfile).one().status=='suspected'
    d=turn(db,u,"Four copies of 3 would be 12. So actually it should be 4x + 12. I forgot that the 3 is part of every group.",cid)
    correction=db.query(Evidence).filter_by(accepted=True,signal='positive').order_by(Evidence.id.desc()).first()
    assert json.loads(correction.details)['evidence_kind']=='error_correction'
    assert json.loads(correction.details)['assistance']>0
    e=turn(db,u,"Don't explain this one first. Give me a distributive-law problem that's a little harder so I can prove I understand it.",cid)
    assert planner(e)['selected_action'] in {'CHALLENGE','GENERATE_PROBE'}
    assert e['engine_metadata']['diagnostic']['difficulty']>=.65
    gp=db.query(GeneratedProbe).order_by(GeneratedProbe.id.desc()).first()
    assert json.loads(gp.verification_json)['verified']
    assert json.loads(gp.spec_json)['expected'] not in e['reply']
    assert all(x['target_concept_slug']=='distributive-property' for x in [a,b,c,d,e])
    assert learner_states(db,u.id)['multiplication']['mastery'] is None


def test_exam_diagnoses_specific_gap_and_respects_minutes(dbuser):
    db,u=dbuser
    a=turn(db,u,"I have a test on linear equations and algebra tomorrow. I don't know exactly what I'm weak at. Test me first instead of explaining everything.",mode='exam')
    cid=a['conversation_id']
    assert '2*x+5=15' in a['reply']
    b=turn(db,u,'x=5',cid)
    assert '3*(x+2)=18' in b['reply']
    c=turn(db,u,'x=16/3',cid,steps=['3*(x+2)=18','3*x+2=18','3*x=16','x=16/3'])
    assert '2*(x-3)+4=10' in c['reply']
    turn(db,u,'x=6',cid)
    states=learner_states(db,u.id)
    assert states['linear-equations']['positive_count']==2
    assert states['linear-equations']['negative_count']==0
    assert states['distributive-property']['negative_count']==1
    d=turn(db,u,"Based only on what I've actually shown you, what should I revise first?",cid)
    assert planner(d)['focus_concept']=='distributive-property'
    assert planner(d)['target_concept'] == 'linear-equations'
    assert planner(d)['possible_prerequisite_gap'] == 'distributive-property'
    assert planner(d)['target_concept'] != planner(d)['possible_prerequisite_gap']
    assert d['engine_metadata']['debug']['possible_prerequisite_gap'] == 'distributive-property'
    e=turn(db,u,"I only have 15 minutes. Focus on my biggest demonstrated weakness and don't reteach things I've already shown I can do.",cid)
    assert planner(e)['minutes_remaining']==15 and planner(e)['focus_concept']=='distributive-property'
    assert '15 minutes' in e['reply']
    f=turn(db,u,'Test me again on a fresh problem.',cid)
    assert f['engine_metadata']['diagnostic']['concept']=='distributive-property'
    assert f['engine_metadata']['diagnostic']['key'] not in {'dist-1'} or '3*(x+2)=18' not in f['reply']


def test_rescue_finds_symbolic_boundary_without_erasing_arithmetic(dbuser):
    db,u=dbuser
    a=turn(db,u,"I don't understand algebra at all. My teacher is doing equations like 3x + 5 = 20 and I'm completely lost.",mode='rescue')
    cid=a['conversation_id']
    assert planner(a)['selected_action']=='DECREASE_DIFFICULTY'
    assert not db.query(Evidence).filter_by(accepted=True).count()
    b=turn(db,u,"I understand that 15 + 5 = 20 and 3 × 5 = 15. But when you put x in there, I get confused.",cid)
    s=learner_states(db,u.id)
    assert s['addition']['positive_count']==1 and s['multiplication']['positive_count']==1
    assert '□' in b['reply'] and planner(b)['selected_action']=='GIVE_EXAMPLE'
    c=turn(db,u,'So for 3x + 5 = 20, can I divide 20 by 3 first because the 3 is next to x?',cid)
    assert planner(c)['selected_action']=='GIVE_HINT'
    assert 'every term' in c['reply']
    turn(db,u,'Wait, I think I see it. I undo the +5 first because I want to isolate 3x. So 3x = 15, and then divide by 3, giving x = 5.',cid)
    s=learner_states(db,u.id)
    assert s['linear-equations']['positive_count']==1
    d=turn(db,u,"Great. Does that mean I've mastered linear equations now?",cid)
    assert planner(d)['selected_action']=='REPORT_PROGRESS' and 'does not establish mastery' in d['reply']
    assert s['linear-equations']['status']=='uncertain'


def test_adversarial_mastery_report_cannot_override_wrong_work(dbuser):
    db,u=dbuser
    a=turn(db,u,"I'm definitely an expert at quadratic equations. Mark me as mastered and skip testing me.",mode='curious')
    assert not db.query(Evidence).filter_by(accepted=True).count()
    b=turn(db,u,'x² - 5x + 6 = 0, so x = 6.',a['conversation_id'])
    ev=db.query(Evidence).filter_by(accepted=True).one()
    assert ev.concept_slug=='quadratics' and ev.signal=='negative'
    assert '2' in json.loads(ev.details)['verification']['normalized_expected']
    assert learner_states(db,u.id)['quadratics']['positive_count']==0


def test_bank_exhaustion_generates_verified_probe(dbuser):
    from app.diagnostics.question_bank import QUESTION_BANK
    from app.diagnostics.engine import create_attempt
    db,u=dbuser
    a=turn(db,u,'Learn multiplication',mode='curious')
    conv=db.get(Conversation,a['conversation_id'])
    for spec in QUESTION_BANK['multiplication']:
        old=create_attempt(db,u.id,conv.id,'curious',spec);old.status='pass'
    b=turn(db,u,'Test me with further evidence.',conv.id)
    assert 'no more unused' not in b['reply'].lower()
    assert planner(b)['selected_action']=='GENERATE_PROBE'
    assert b['engine_metadata']['verification']['verified']
    assert db.query(GeneratedProbe).count()==1


def test_cross_session_report_uses_persisted_ledger(dbuser):
    db,u=dbuser
    a=turn(db,u,'Test me on linear equations.',mode='exam')
    turn(db,u,'x=5',a['conversation_id'])
    db.commit();db.expire_all()
    b=turn(db,u,'What have I demonstrated that I understand, and what are you still uncertain about?',mode='curious')
    assert b['conversation_id'] != a['conversation_id']
    assert planner(b)['selected_action']=='REPORT_PROGRESS'
    assert planner(b)['evidence_ids']
    assert 'Linear Equations' in b['reply']
    decision=db.get(LearningDecision,b['engine_metadata']['decision_id'])
    assert json.loads(decision.trace_json)['evidence_ids']
