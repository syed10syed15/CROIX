import asyncio
import sys

sys.path.insert(0, "apps/api")

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.ai.pipelines.learning import generate_plan_text, prepare_turn
from app.database import Base
from app.models import DiagnosticAttempt, User
from app.schemas import ChatIn


def make_db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    user = User(email="student@example.com", password_hash="x", is_verified=True)
    db.add(user)
    db.commit()
    db.refresh(user)
    return db, user


def run(coro):
    return asyncio.run(coro)


def test_three_engines_have_distinct_control_policies():
    db, user = make_db()
    curious = run(prepare_turn(db, user.id, ChatIn(message="I don't understand chain rule", mode="curious")))
    assert curious.plan.engine == "curious"
    assert curious.plan.intervention_type == "self_assessment"
    assert curious.conv.diagnostic_count == 0

    exam = run(prepare_turn(db, user.id, ChatIn(message="I don't understand chain rule and my exam is soon", mode="exam")))
    assert exam.plan.engine == "exam"
    assert exam.plan.intervention_type == "diagnostic"
    assert exam.conv.diagnostic_count == 1
    assert "one-diagnostic/one-repair/direct-answer" in exam.plan.metadata["policy"]

    rescue = run(prepare_turn(db, user.id, ChatIn(message="Rescue: explain chain rule now", mode="rescue")))
    assert rescue.plan.engine == "rescue"
    assert rescue.plan.intervention_type == "rescue_direct"
    assert rescue.conv.diagnostic_count == 0
    assert rescue.plan.metadata["fast_path"] is True


def test_goal_clarification_is_never_repeated_in_a_loop():
    db, user = make_db()
    first = run(prepare_turn(db, user.id, ChatIn(message="I need help with math", mode="curious")))
    assert first.plan.metadata.get("routing_clarification") is True
    cid = first.conv.id
    assert first.conv.goal_prompt_count == 1

    second = run(prepare_turn(db, user.id, ChatIn(message="I still need help", conversation_id=cid)))
    assert second.conv.goal_prompt_count == 1
    assert second.plan.metadata.get("routing_clarification") is not True
    assert "What math topic or problem are you working on?" not in (second.plan.static_reply or "")


def test_original_target_survives_diagnostic_answers():
    db, user = make_db()
    first = run(prepare_turn(db, user.id, ChatIn(message="I don't understand chain rule", mode="curious")))
    cid = first.conv.id
    assert first.conv.target_concept == "chain-rule"

    second = run(prepare_turn(db, user.id, ChatIn(message="I am comfortable with functions but unsure about composition", conversation_id=cid)))
    assert second.conv.target_concept == "chain-rule"

    # Whatever diagnostic follows, an answer mentioning a prerequisite must not
    # overwrite the original Chain Rule target.
    third = run(prepare_turn(db, user.id, ChatIn(message="A variable is a symbol that can store a value", conversation_id=cid)))
    assert third.conv.target_concept == "chain-rule"


def test_exam_policy_moves_from_one_diagnostic_to_one_repair_then_direct():
    db, user = make_db()
    first = run(prepare_turn(db, user.id, ChatIn(message="Chain rule exam help", mode="exam")))
    cid = first.conv.id
    assert first.plan.intervention_type == "diagnostic"
    initial_attempts = db.query(DiagnosticAttempt).filter_by(conversation_id=cid).count()
    assert initial_attempts == 1

    second = run(prepare_turn(db, user.id, ChatIn(message="0", conversation_id=cid, exam_minutes_remaining=10)))
    assert second.plan.intervention_type == "exam_repair"
    assert second.conv.exam_repair_count == 1
    assert db.query(DiagnosticAttempt).filter_by(conversation_id=cid).count() == 1

    third = run(prepare_turn(db, user.id, ChatIn(message="I still don't understand", conversation_id=cid, exam_minutes_remaining=8)))
    assert third.plan.metadata["selected_action"] == "GIVE_EXAMPLE"
    assert db.query(DiagnosticAttempt).filter_by(conversation_id=cid).count() == 1


def test_mock_outputs_express_different_tone_profiles():
    db, user = make_db()
    rescue = run(prepare_turn(db, user.id, ChatIn(message="Rescue: chain rule urgent", mode="rescue")))
    rescue_text, _ = run(generate_plan_text(db, user.id, rescue.plan))
    assert "Immediate help" in rescue_text
    assert "concrete mathematical step" in rescue_text

    exam = run(prepare_turn(db, user.id, ChatIn(message="Chain rule exam", mode="exam")))
    # First exam response is a static diagnostic by policy, unlike Rescue.
    exam_text, _ = run(generate_plan_text(db, user.id, exam.plan))
    assert "Quick exam check" in exam_text

    curious = run(prepare_turn(db, user.id, ChatIn(message="I want to deeply understand chain rule", mode="curious")))
    curious_text, _ = run(generate_plan_text(db, user.id, curious.plan))
    assert "self-check" in curious_text


def test_curious_anti_repeat_uses_distinct_diagnostic_items():
    db, user = make_db()
    first = run(prepare_turn(db, user.id, ChatIn(message="I want to deeply understand chain rule", mode="curious")))
    cid = first.conv.id

    second = run(prepare_turn(db, user.id, ChatIn(message="I am unsure about composition", conversation_id=cid)))
    assert second.plan.intervention_type == "diagnostic"
    first_key = second.plan.metadata["diagnostic"]["key"]

    third = run(prepare_turn(db, user.id, ChatIn(message="I think you add the functions", conversation_id=cid)))
    assert third.plan.intervention_type == "ask_for_explanation"
    third = run(prepare_turn(db, user.id, ChatIn(message="Test me again", conversation_id=cid)))
    assert third.plan.intervention_type == "diagnostic"
    second_key = third.plan.metadata["diagnostic"]["key"]

    assert first_key != second_key
    keys = [a.question_key for a in db.query(DiagnosticAttempt).filter_by(conversation_id=cid).all()]
    assert len(keys) == len(set(keys))


def test_mode_target_and_phase_survive_database_reload():
    db, user = make_db()
    prepared = run(prepare_turn(db, user.id, ChatIn(message="I want to understand chain rule", mode="curious")))
    cid = prepared.conv.id
    target = prepared.conv.target_concept
    phase = prepared.conv.phase
    version = prepared.conv.state_version

    db.commit()
    db.expire_all()
    from app.models import Conversation
    reloaded = db.query(Conversation).filter_by(id=cid, user_id=user.id).one()

    assert reloaded.mode == "curious"
    assert reloaded.target_concept == target == "chain-rule"
    assert reloaded.phase == phase
    assert reloaded.state_version == version


def test_shared_learner_intelligence_transfers_across_engines():
    from app.learner.evidence_engine import apply_evidence

    db, user = make_db()
    row = apply_evidence(
        db, user.id, "function-composition", "positive", 1.0, 0.95,
        "cross_engine_test",
    )
    db.commit()
    learned_mastery = row.mastery

    exam = run(prepare_turn(db, user.id, ChatIn(message="Chain rule exam help", mode="exam")))
    rescue = run(prepare_turn(db, user.id, ChatIn(message="Rescue: explain chain rule now", mode="rescue")))

    assert exam.state["mastery"]["function-composition"] == learned_mastery
    assert rescue.state["mastery"]["function-composition"] == learned_mastery
    assert exam.plan.engine == "exam"
    assert rescue.plan.engine == "rescue"


def test_rescue_panic_detection_changes_metadata_without_creating_diagnostic():
    db, user = make_db()
    rescue = run(prepare_turn(
        db,
        user.id,
        ChatIn(message="I'm panicking, my exam starts now! Rescue: what is the chain rule?", mode="rescue"),
    ))
    assert rescue.plan.engine == "rescue"
    assert rescue.plan.metadata["panic_score"] > 0.5
    assert rescue.plan.metadata["diagnostic_budget"] == 0
    assert db.query(DiagnosticAttempt).filter_by(conversation_id=rescue.conv.id).count() == 0
