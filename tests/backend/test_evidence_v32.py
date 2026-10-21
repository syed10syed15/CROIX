from datetime import datetime, timedelta, timezone
import json
import pytest
from app.learner.estimator import estimate, VERSION
from app.learner.evidence_engine import learner_states, apply_evidence, evidence_dict, record_misconception, record_counterevidence
from app.models import Evidence, LearnerSnapshot, ReviewSchedule

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


def test_cold_start_has_no_invented_mastery(dbuser):
    db, u = dbuser
    assert all(s['mastery'] is None and s['confidence'] == 0 for s in learner_states(db,u.id).values())


@pytest.mark.parametrize('signal', ['neutral','positive','negative'])
def test_manual_and_llm_signals_never_change_mastery(dbuser, signal):
    db,u = dbuser
    apply_evidence(db,u.id,'factoring',signal,1,1,'llm_proposal')
    db.flush()
    assert learner_states(db,u.id)['factoring']['mastery'] is None
    assert db.query(Evidence).count() == 1
    assert not db.query(Evidence).first().accepted


def test_one_correct_answer_is_not_mastery(dbuser,observe):
    db,u=dbuser; ev=observe(now=NOW)
    s=learner_states(db,u.id,NOW)['factoring']
    assert s['mastery']==1 and s['status']=='uncertain'
    assert s['interval'][0] < .25 and s['evidence_ids']==[ev.id]


def test_neutral_is_not_failure_or_confidence_gain(dbuser,observe):
    db,u=dbuser; observe(now=NOW); before=learner_states(db,u.id,NOW)['factoring']
    observe(passed=None,now=NOW)
    assert learner_states(db,u.id,NOW)['factoring']==before


def test_parent_success_never_invents_prerequisite_credit(dbuser,observe):
    db,u=dbuser;observe(concept='quadratics',now=NOW)
    assert learner_states(db,u.id,NOW)['factoring']['mastery'] is None
    assert learner_states(db,u.id,NOW)['factoring-trinomials']['mastery'] is None


def test_repeat_item_does_not_inflate_confidence(dbuser,observe):
    db,u=dbuser;observe(key='same',now=NOW);before=learner_states(db,u.id,NOW)['factoring']
    ev=observe(key='same',now=NOW)
    assert json.loads(ev.details)['weight']==0
    assert learner_states(db,u.id,NOW)['factoring']==before


def test_assistance_discounts_evidence(dbuser,observe):
    db,u=dbuser
    observe(concept='factoring',assistance=3,now=NOW)
    observe(concept='linear-equations',assistance=0,now=NOW)
    states=learner_states(db,u.id,NOW)
    assert states['factoring']['confidence'] < states['linear-equations']['confidence']
    assert states['factoring']['independent_passes']==0


def test_exact_replay_matches_persisted_snapshot(dbuser,observe):
    db,u=dbuser
    observe(now=NOW);observe(passed=False,now=NOW+timedelta(hours=1));observe(now=NOW+timedelta(days=1))
    snap=db.query(LearnerSnapshot).order_by(LearnerSnapshot.id.desc()).first()
    rows=[evidence_dict(e) for e in db.query(Evidence).all()]
    assert estimate(rows,NOW+timedelta(days=1))==json.loads(snap.payload)
    assert estimate(list(reversed(rows)),NOW+timedelta(days=1))==json.loads(snap.payload)


def test_time_widens_uncertainty_without_fabricating_failure(dbuser,observe):
    db,u=dbuser;observe(now=NOW)
    early=learner_states(db,u.id,NOW)['factoring'];late=learner_states(db,u.id,NOW+timedelta(days=60))['factoring']
    assert late['confidence'] < early['confidence']
    assert late['mastery']==early['mastery'] and late['negative_count']==0


def test_review_interval_requires_delayed_independent_success(dbuser,observe):
    db,u=dbuser;observe(now=NOW)
    schedule=db.query(ReviewSchedule).one();due=schedule.due_at
    observe(now=NOW+timedelta(hours=2)); assert schedule.due_at==due
    observe(now=NOW+timedelta(days=1),assistance=1); assert schedule.delayed_passes==0
    observe(now=NOW+timedelta(days=2));assert schedule.delayed_passes==1 and schedule.interval_days==2
    observe(now=NOW+timedelta(days=5),passed=False);assert schedule.interval_days==1 and schedule.lapses==1


def test_misconception_requires_signature_evidence_and_can_be_contested(dbuser,observe):
    db,u=dbuser
    assert record_misconception(db,u.id,'factoring','factor-signs','procedural_error',1) is None
    a=observe(now=NOW,passed=False)
    row=record_misconception(db,u.id,'factoring','factor-signs','procedural_error',1,evidence_id=a.id)
    assert row.status=='suspected'
    b=observe(now=NOW+timedelta(hours=1),passed=False)
    record_misconception(db,u.id,'factoring','factor-signs','procedural_error',1,evidence_id=b.id)
    assert row.status=='supported'
    c=observe(now=NOW+timedelta(hours=2));record_counterevidence(db,c,['factor-signs']);assert row.status=='contested'
    d=observe(now=NOW+timedelta(days=2));record_counterevidence(db,d,['factor-signs']);assert row.status=='resolved'


@pytest.mark.parametrize('value', [float('nan'), float('inf'), -1, 2])
def test_nonfinite_or_out_of_range_weights_are_rejected(dbuser,value):
    db,u=dbuser
    with pytest.raises(ValueError): apply_evidence(db,u.id,'factoring','positive',value,1,'fake')
