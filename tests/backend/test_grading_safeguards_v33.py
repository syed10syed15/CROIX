"""Release regressions for evidence authority and completed learner work."""
import asyncio
import json
import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base
from app.diagnostics.engine import create_attempt
from app.diagnostics.evaluator import evaluate_diagnostic
from app.diagnostics.generation import obtain_probe, parameter_candidate, validate_candidate
from app.diagnostics.question_bank import QUESTION_BY_KEY
from app.learner.evidence_engine import apply_evidence, learner_states
from app.main import execute_chat
from app.math.verifier import verify_math
from app.models import Conversation, DiagnosticAttempt, Evidence, GeneratedProbe, Message, User
from app.schemas import ChatIn


def turn(db, user, message, cid=None, **kwargs):
    return asyncio.run(execute_chat(db, user.id, ChatIn(
        message=message, conversation_id=cid, request_id=str(uuid.uuid4()), **kwargs)))


@pytest.mark.parametrize('key,unfinished,complete', [
    ('mul-1', '14*8', '112'),
    ('add-1', '38+27', '65'),
    ('lin-1', '3*x+5=20', 'x=5'),
    ('lin-1', '3*x=15', '5'),
    ('quadroot-1', '(x-2)*(x-3)=0', 'x=2 or x=3'),
    ('dist-1', '3*(x+2)', '3*x+6'),
])
def test_correct_but_unfinished_work_abstains(key, unfinished, complete):
    spec = QUESTION_BY_KEY[key]
    partial = asyncio.run(evaluate_diagnostic(spec, unfinished))
    assert partial.passed is None and partial.score is None
    assert partial.misconception_code is None
    assert asyncio.run(evaluate_diagnostic(spec, complete)).passed is True


def test_equation_equivalence_tool_still_accepts_valid_intermediate_steps():
    assert verify_math('3*x=15', '3*x+5=20', kind='equation').passed
    assert verify_math('5', '15/3', kind='numeric').passed


@pytest.mark.parametrize('concept', ['distributive-property', 'multiplication', 'linear-equations'])
def test_generator_cannot_submit_the_unsolved_source_as_its_answer(concept):
    candidate = parameter_candidate(concept, 3, .45)
    assert validate_candidate(candidate, concept)['verified']
    echoed = candidate.model_copy(update={'expected_answer': candidate.source})
    assert not validate_candidate(echoed, concept)['verified']


def test_transfer_requires_a_changed_representation():
    simple = parameter_candidate('distributive-property', 4, .45)
    assert not validate_candidate(simple.model_copy(update={'difficulty': .8}), 'distributive-property')['verified']
    assert validate_candidate(parameter_candidate('distributive-property', 4, .8), 'distributive-property')['verified']


def test_unfinished_answer_creates_no_positive_or_negative_mastery(dbuser):
    db, user = dbuser
    first = turn(db, user, 'Test me on multiplication', mode='curious', target_concept='multiplication')
    turn(db, user, '14*8', first['conversation_id'])
    state = learner_states(db, user.id)['multiplication']
    assert state['mastery'] is None and state['positive_count'] == state['negative_count'] == 0
    assert db.query(Evidence).filter_by(accepted=True).count() == 0


def generated_attempt(db, user):
    conv = Conversation(user_id=user.id, mode='curious', target_concept='multiplication')
    db.add(conv); db.flush()
    spec, _ = asyncio.run(obtain_probe(db, user.id, conv.id, 'multiplication', force_dynamic=True))
    attempt = create_attempt(db, user.id, conv.id, 'curious', spec)
    conv.active_diagnostic_key = spec.key
    return conv, spec, attempt, db.get(GeneratedProbe, spec.generation_id)


@pytest.mark.parametrize('corruption', ['unverified', 'missing', 'wrong_answer', 'foreign_owner'])
def test_unverified_or_mismatched_generated_attempt_never_scores(dbuser, corruption):
    db, user = dbuser
    conv, spec, attempt, generated = generated_attempt(db, user)
    if corruption == 'unverified':
        generated.verification_json = json.dumps({'verified': False})
    elif corruption == 'missing':
        db.delete(generated)
    elif corruption == 'wrong_answer':
        changed = json.loads(attempt.spec_json); changed['expected'] = '999'
        attempt.spec_json = json.dumps(changed)
    else:
        other = User(email='foreign@example.com', password_hash='test')
        db.add(other); db.flush(); generated.user_id = other.id
    db.flush()
    result = turn(db, user, spec.expected, conv.id)
    assert db.query(Evidence).filter_by(accepted=True).count() == 0
    assert learner_states(db, user.id)['multiplication']['mastery'] is None
    assert result['reply'] and 'no more unused' not in result['reply'].lower()


def test_ledger_rejects_unverified_generated_provenance(dbuser):
    db, user = dbuser
    conv, spec, attempt, generated = generated_attempt(db, user)
    generated.verification_json = '{}'
    msg = Message(user_id=user.id, conversation_id=conv.id, role='user', content=spec.expected)
    db.add(msg); db.flush()
    with pytest.raises(ValueError, match='generated'):
        apply_evidence(db, user.id, 'multiplication', 'positive', 1, 1,
            'server_verifier', conv.id, msg.id, verified=True,
            details={'attempt_id': attempt.id, 'quote': msg.content})
    assert db.query(Evidence).count() == 0


def test_generated_evidence_retains_problem_and_answer_verification(dbuser):
    db, user = dbuser
    conv, spec, attempt, generated = generated_attempt(db, user)
    turn(db, user, spec.expected, conv.id)
    evidence = db.query(Evidence).filter_by(accepted=True).one()
    detail = json.loads(evidence.details)
    assert detail['generation_id'] == generated.id
    assert detail['problem_verification']['verified']
    assert detail['generator']['provider'] == 'deterministic'
    assert detail['generator']['model']
    assert detail['verification']['passed']


def test_restatement_after_hint_does_not_become_independent_evidence(dbuser):
    db, user = dbuser
    first = turn(db, user, 'Test me on distribution', mode='curious', target_concept='distributive-property')
    cid = first['conversation_id']
    turn(db, user, 'Give me a hint', cid)
    turn(db, user, '3(x+2)=3x+6', cid)
    evidence = db.query(Evidence).filter_by(accepted=True, signal='positive', concept_slug='distributive-property').one()
    assert json.loads(evidence.details)['assistance'] >= 1
    assert learner_states(db, user.id)['distributive-property']['independent_passes'] == 0


def test_full_source_correction_remains_assisted(dbuser):
    db, user = dbuser
    first = turn(db, user, '4(x+3)=4x+3', mode='curious', target_concept='distributive-property')
    turn(db, user, '4*(x+3)=4*x+12', first['conversation_id'])
    evidence = db.query(Evidence).filter_by(accepted=True, signal='positive').one()
    detail = json.loads(evidence.details)
    assert detail['evidence_kind'] == 'error_correction' and detail['assistance'] >= 1
    assert detail['discount_reason'] == 'first_supported_correction_not_independent'


@pytest.mark.parametrize('hinted', [False, True])
def test_verified_transfer_evidence_respects_assistance(dbuser, hinted):
    db, user = dbuser
    first = turn(db, user, 'Give me a harder distribution problem without an explanation first',
        mode='curious', target_concept='distributive-property')
    cid = first['conversation_id']
    attempt = db.query(DiagnosticAttempt).filter_by(conversation_id=cid, status='pending').one()
    if hinted:
        turn(db, user, 'Give me a hint', cid)
    turn(db, user, attempt.expected, cid)
    evidence = db.query(Evidence).filter_by(accepted=True).one()
    assert json.loads(evidence.details)['evidence_kind'] == 'transfer'
    state = learner_states(db, user.id)['distributive-property']
    assert state['transfer_demonstrated'] is (not hinted)
    assert state['independent_passes'] == (0 if hinted else 1)
    assert state['status'] == 'uncertain'


def test_equivalent_source_formatting_does_not_create_an_independent_item(dbuser):
    db, user = dbuser
    first = turn(db, user, '4(x+3)=4x+12', mode='curious', target_concept='distributive-property')
    turn(db, user, '4*(x+3)=4*x+12', first['conversation_id'])
    state = learner_states(db, user.id)['distributive-property']
    assert state['independent_passes'] == state['distinct_items'] == 1


def test_all_quadratic_roots_survive_answer_extraction(dbuser):
    db, user = dbuser
    first = turn(db, user, 'Test me on quadratic roots', mode='curious', target_concept='quadratic-roots')
    turn(db, user, 'x=2 or x=3', first['conversation_id'])
    evidence = db.query(Evidence).filter_by(accepted=True).one()
    assert evidence.signal == 'positive' and evidence.concept_slug == 'quadratic-roots'


@pytest.mark.parametrize('details', [{'assistance': -1}, {'assistance': 1.5}, {'assistance': True},
    {'difficulty': float('nan')}, {'difficulty': 2}])
def test_invalid_evidence_dimensions_are_rejected(dbuser, details):
    db, user = dbuser
    with pytest.raises(ValueError):
        apply_evidence(db, user.id, 'addition', 'positive', 1, 1, 'llm_proposal', details=details)
    assert not db.query(Evidence).count()


@pytest.mark.parametrize('field,value', [('strength', True), ('confidence', float('nan')),
    ('confidence', float('inf')), ('confidence', -0.1), ('confidence', 1.1)])
def test_ledger_rejects_invalid_weight_types_and_bounds(dbuser, field, value):
    db, user = dbuser
    args = {'strength': .5, 'confidence': .5}; args[field] = value
    with pytest.raises(ValueError):
        apply_evidence(db, user.id, 'addition', 'positive', source='llm_proposal', **args)
    assert not db.query(Evidence).count()


def test_unknown_concept_and_unsupported_evidence_kind_rejected(dbuser):
    db, user = dbuser
    with pytest.raises(ValueError, match='Unknown concept'):
        apply_evidence(db, user.id, 'unofficial-algebra', 'positive', 1, 1, 'server_verifier', verified=True)
    with pytest.raises(ValueError, match='Unknown evidence kind'):
        apply_evidence(db, user.id, 'addition', 'positive', 1, 1, 'llm_proposal', details={'evidence_kind': 'SELF_REPORTED_MASTERY'})
    assert not db.query(Evidence).count()


def test_one_failure_remains_uncertain(dbuser, observe):
    db, user = dbuser
    observe(passed=False)
    state = learner_states(db, user.id)['factoring']
    assert state['negative_count'] == 1 and state['status'] == 'uncertain'
    assert state['interval'][1] > .7


def test_assisted_successes_cannot_establish_consistent_independent_performance(dbuser, observe):
    from datetime import timedelta
    db, user = dbuser
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    for i in range(30):
        observe(assistance=1, key=f'assisted-{i}', family=f'family-{i%3}', now=start+timedelta(days=i%3))
    state = learner_states(db, user.id, start+timedelta(days=3))['factoring']
    assert state['independent_passes'] == 0 and state['status'] == 'uncertain'


def test_persistence_survives_engine_and_session_restart(tmp_path, monkeypatch):
    path = tmp_path/'restart.db'
    engine = create_engine('sqlite:///'+str(path))
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        user = User(email='returning@example.com', password_hash='unused')
        db.add(user); db.flush()
        first = turn(db, user, 'Test me on linear equations', mode='exam')
        turn(db, user, 'x=5', first['conversation_id'])
        uid = user.id
        evidence_ids = [e.id for e in db.query(Evidence).filter_by(accepted=True)]
        db.commit()
    engine.dispose()
    # No previous Session or identity map; old conversation replay is unavailable.
    import app.ai.pipelines.learning as pipeline
    monkeypatch.setattr(pipeline, 'recent_history', lambda *a, **k: '')
    engine = create_engine('sqlite:///'+str(path))
    with Session(engine) as db:
        result = turn(db, db.get(User, uid),
            'What have I demonstrated that I understand, and what are you still uncertain about?', mode='curious')
        assert result['conversation_id'] != first['conversation_id']
        assert set(evidence_ids) <= set(result['engine_metadata']['planner']['evidence_ids'])
        assert 'Linear Equations' in result['reply']
    engine.dispose()
def test_unprompted_quadratic_root_alternatives_are_not_an_invalid_derivation(dbuser):
    db, user = dbuser
    turn(db, user, 'x² - 5x + 6 = 0, so x = 2 or x = 3.', mode='curious')
    evidence = db.query(Evidence).filter_by(accepted=True, concept_slug='quadratics').all()
    assert len(evidence) == 1 and evidence[0].signal == 'positive'
    assert learner_states(db, user.id)['quadratics']['status'] == 'uncertain'
