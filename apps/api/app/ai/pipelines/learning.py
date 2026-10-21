from __future__ import annotations

from ...services.inference_context import release_for_inference

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from ...ai.model_router import ModelTask, model_router
from ...config import settings
from ...diagnostics.engine import pending_attempt, resolve_attempt
from ...diagnostics.evaluator import evaluate_diagnostic, Evaluation
from ...diagnostics.provenance import generated_provenance
from ...diagnostics.question_bank import get_spec, DiagnosticSpec
from ...knowledge import NAMES, rank_gaps
from ...learner.evidence_engine import (
    apply_diagnostic_result,
    apply_evidence,
    mastery_maps,
    record_misconception,
    record_counterevidence,
)
from ...learner.session_state import get_or_create_profile, read_session_data, update_engagement, write_session_data
from ...models import (
    ApiUsage,
    DiagnosticAttempt, Evidence,
    Conversation,
    InterventionRecord,
    LearningEvent,
    Message,
    TrainingExample,
    User,
)
from ...modes import ENGINES
from ...modes.base import TurnContext, TurnPlan
from ...routing.mode_router import RoutingOutcome, resolve_route
from ...schemas import ChatIn
from ...training.quality import deidentify, quality_score
from ..service import safety_identifier
from .evidence import extract
from ...learner.reasoning import submission_parts, check_steps
from ...learner.outcomes import measure_outcome
from ...learner.policy import record_decision
from ...learner.evidence_engine import learner_states
from fastapi import HTTPException
from ...planning.context import record_context
from ...learner.demonstrations import observe_concrete, answer_from_message, fragments, first_term_only, references_source, repeated_groups


@dataclass
class PreparedTurn:
    conv: Conversation
    user_message: Message
    plan: TurnPlan
    route: RoutingOutcome
    state: dict


PRICE_PER_M = {
    # Estimates only; keep operational billing authoritative in provider dashboards.
    "openai/gpt-oss-120b": (.15, .60),
}


def estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float | None:
    if model not in PRICE_PER_M:
        return None
    inp, out = PRICE_PER_M[model]
    return (input_tokens * inp + output_tokens * out) / 1_000_000


def log_usage(db: Session, user_id: int | None, generation, request_type: str, latency_ms: int = 0, success: bool = True):
    if not generation:
        return
    db.add(ApiUsage(
        user_id=user_id,
        provider=generation.provider,
        model=generation.model,
        request_type=request_type,
        input_tokens=generation.input_tokens,
        output_tokens=generation.output_tokens,
        estimated_cost_usd=estimate_cost(generation.model, generation.input_tokens, generation.output_tokens),
        latency_ms=latency_ms,
        success=success,
    ))


def recent_history(db: Session, conversation_id: int, limit: int | None = None) -> str:
    rows = (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(Message.id.desc())
        .limit(limit or settings.max_history_messages)
        .all()
    )
    rows.reverse()
    return "\n".join(f"{'Learner' if r.role == 'user' else 'CROIX'}: {r.content}" for r in rows)


async def _evaluate_pending_diagnostic(db, user_id, conv, message, message_id, steps=None, now=None):
    attempt = pending_attempt(db, conv.id, conv.active_diagnostic_key)
    if not attempt:
        return None
    spec = DiagnosticSpec(**json.loads(attempt.spec_json)) if attempt.spec_json and attempt.spec_json != "{}" else get_spec(attempt.question_key, attempt.concept_slug, attempt.prompt, attempt.expected or "")
    answer, reasoning_steps = submission_parts(message, steps)
    answer = answer_from_message(answer, spec)
    try:
        generated_provenance(db, attempt)
    except ValueError:
        evaluation = Evaluation(None, None, 0, "unverified_generated_probe",
            feedback="This problem's verification record is unavailable. I will use a fresh checked task.")
        observations = []
    else:
        release_for_inference()
        evaluation = await evaluate_diagnostic(spec, answer)
        observations = check_steps(spec, reasoning_steps)
    errors = [o for o in observations if o["passed"] is False]
    if evaluation.passed is False and spec.concept_slug == "distributive-property" and spec.source_expression and first_term_only(spec.source_expression, answer, spec.variable):
        evaluation.misconception_code = "distribution-first-term-only"
    resolve_attempt(attempt, message, passed=None if errors else evaluation.passed,
        score=None if errors else evaluation.score, method=evaluation.method,
        misconception_code=evaluation.misconception_code)
    details = {"attempt_id": attempt.id, "item_key": attempt.question_key, "item_family": spec.family,
        "item_hash": attempt.fingerprint, "rubric_version": spec.rubric_version,
        "rubric_review_status": spec.review_status, "assistance": attempt.assistance,
        "quote": message, "submitted_answer": answer, "verification": evaluation.verification,
        "method": evaluation.method, "feedback": evaluation.feedback, "purpose": attempt.purpose,
        "evidence_kind": spec.evidence_kind, "difficulty": spec.difficulty, "generation_id": spec.generation_id,
        "source_expression": spec.source_expression}
    if (evaluation.passed and spec.source_expression
            and repeated_groups(message, spec.source_expression, answer)):
        details["evidence_kind"] = "conceptual_explanation"
    written = set()
    for observation in observations:
        concept = observation["concept"]
        passed = observation["passed"]
        if concept == spec.concept_slug and passed != evaluation.passed:
            passed = None  # conflicting answer and reasoning must not be counted twice
        apply_diagnostic_result(db, user_id, concept, passed, None, 1 if passed is not None else 0,
            conv.id, message_id, details={**details, **observation}, now=now)
        if concept == "distributive-property" and passed is False:
            before, after = observation["quote"].split("\n",1)
            if first_term_only(before.split("=")[0], after.split("=")[0]):
                step_ev = db.query(Evidence).filter_by(message_id=message_id,concept_slug=concept).first()
                record_misconception(db,user_id,concept,"distribution-first-term-only","conceptual_misunderstanding",1,evidence_id=step_ev.id)
        written.add(concept)
    if spec.concept_slug not in written:
        # A known prerequisite error can explain failed composite work. Do not also
        # mark the entire parent concept weak from the same invalid transition.
        result = None if errors else evaluation.passed
        apply_diagnostic_result(db, user_id, spec.concept_slug, result, evaluation.score,
            evaluation.confidence, conv.id, message_id, evaluation.feedback, details=details, now=now)
    ev = db.query(Evidence).filter_by(message_id=message_id, concept_slug=spec.concept_slug).first()
    if ev:
        if evaluation.misconception_code:
            record_misconception(db, user_id, spec.concept_slug, evaluation.misconception_code,
                evaluation.misconception_category, evaluation.confidence, evidence_id=ev.id)
        record_counterevidence(db, ev, spec.probes_codes)
        measure_outcome(db, attempt, ev, spec)
    result = {"attempt_id": attempt.id, "concept": attempt.concept_slug, "question_key": attempt.question_key,
        "passed": False if errors else evaluation.passed, "final_answer_passed": evaluation.passed,
        "score": evaluation.score, "confidence": evaluation.confidence, "status": evaluation.status,
        "method": evaluation.method, "misconception_code": evaluation.misconception_code,
        "attributed_gap": errors[0]["concept"] if errors else None,
        "evidence_ids": [e.id for e in db.query(Evidence).filter_by(message_id=message_id)],
        "reasoning_checks": observations}
    data = read_session_data(conv)
    data["last_diagnostic_result"] = result
    if errors and errors[0]["concept"] == "distributive-property":
        data["last_math_source"] = errors[0]["quote"].split("\n")[0].split("=")[0]
        data["last_math_concept"] = "distributive-property"
    write_session_data(conv, data)
    conv.active_diagnostic_key = None
    return result


async def prepare_turn(db: Session, user_id: int, payload: ChatIn, *, now=None) -> PreparedTurn:
    now = now or datetime.now(timezone.utc)
    conv = None
    if payload.conversation_id:
        conv = db.query(Conversation).filter_by(id=payload.conversation_id, user_id=user_id).first()
        if not conv:
            raise HTTPException(404, "Conversation not found")
        if payload.expected_state_version is not None and payload.expected_state_version != conv.state_version:
            raise HTTPException(409, "Conversation changed; reload its current state before submitting")
    created_new = False
    if not conv:
        created_new = True
        conv = Conversation(
            user_id=user_id,
            title=payload.message[:80],
            mode=payload.mode or "",
            phase="initial_probe",
            target_concept=None,
            target_locked=False,
        )
        db.add(conv)
        db.flush()
        profile = get_or_create_profile(db, user_id)
        profile.total_sessions += 1

    release_for_inference()
    route = await resolve_route(db, conv, payload.message, payload.mode, payload.target_concept)
    if route.mode_changed or route.target_changed:
        for pending in db.query(DiagnosticAttempt).filter_by(conversation_id=conv.id, status="pending").all():
            pending.status = "cancelled"
            pending.resolved_at = now
        conv.active_diagnostic_key = None
    user_message = Message(conversation_id=conv.id, user_id=user_id, role="user", content=payload.message + ("\n" + "\n".join(payload.reasoning_steps) if payload.reasoning_steps else ""), created_at=now)
    db.add(user_message)
    db.flush()
    if payload.confirmed_transcription_id:
        draft = db.get(LearningEvent,payload.confirmed_transcription_id)
        if not draft or draft.user_id != user_id or draft.event_type != "MULTIMODAL_DRAFT" or (draft.conversation_id and draft.conversation_id != conv.id):
            raise HTTPException(404,"Transcription draft not found for this learner/session")
        provenance=json.loads(draft.payload)
        if provenance.get("confirmed"): raise HTTPException(409,"Transcription has already been submitted")
        provenance.update(confirmed=True,confirmation_message_id=user_message.id)
        draft.payload=json.dumps(provenance)
    input_context, context_record = record_context(db,user_id,conv,user_message.id,payload.message,payload.exam_minutes_remaining)

    history = recent_history(db, conv.id)
    update_engagement(db, conv, user_id, payload.message)

    if route.clarification:
        plan = TurnPlan(
            engine=conv.mode or "curious",
            phase=conv.phase,
            static_reply=route.clarification,
            metadata={"routing_clarification": True, "will_not_repeat_goal_prompt": True},
            intervention_type="routing_clarification",
        )
        state = _state(db, user_id, conv, history, None)
        db.add(LearningEvent(user_id=user_id, conversation_id=conv.id, event_type="ROUTING_CLARIFICATION", payload=json.dumps({"reason": route.reason})))
        record_decision(db, user_id, conv, user_message, plan, route.reason, now)
        db.flush()
        return PreparedTurn(conv, user_message, plan, route, state)

    # Context requests never become failed answers. Concrete work has a separate checked path.
    attempt = pending_attempt(db, conv.id, conv.active_diagnostic_key)
    context_request = any((input_context.wants_hint,input_context.wants_why,input_context.wants_diagnostic,
        input_context.wants_challenge,input_context.wants_report,input_context.asks_mastery,input_context.wants_revision))
    observations = []
    has_source = any("(" in p or "^2" in p or ("=" in p and len(p.split("=")[0])>3) for p in fragments(payload.message))
    same_task, invalid_pending = False, False
    if attempt:
        try:
            generated_provenance(db, attempt)
            pending_spec = json.loads(attempt.spec_json or "{}")
            same_task = references_source(payload.message, pending_spec.get("source_expression"))
        except ValueError:
            invalid_pending = True
    if not context_request and not payload.reasoning_steps and not invalid_pending and not same_task and (not attempt or has_source):
        observations = observe_concrete(db,user_id,conv,payload.message,user_message.id,input_context,now=now)
    if attempt and (observations or input_context.wants_challenge or input_context.wants_why or input_context.wants_revision):
        attempt.status = "superseded"; attempt.resolved_at = now
        conv.active_diagnostic_key = None; attempt = None
    diagnostic_result = None
    if attempt and not context_request and not (input_context.self_reported and not fragments(payload.message)):
        release_for_inference()
        diagnostic_result = await _evaluate_pending_diagnostic(db,user_id,conv,payload.message,user_message.id,payload.reasoning_steps,now)
    if observations:
        diagnostic_result = next((o for o in observations if o['passed'] is False), observations[-1])
    # Avoid paid extraction for facts the deterministic paths already handled.
    from ...schemas import EvidenceExtraction
    extraction, generation = EvidenceExtraction(target_concept=conv.target_concept), None
    if not observations and not diagnostic_result and not context_request and len(payload.message.split())>8:
        release_for_inference()
        extraction, generation = await extract(payload.message,active_concept=conv.active_concept,target_concept=conv.target_concept,history=history)
        log_usage(db,user_id,generation,"evidence_extraction")

    # Never allow an ordinary diagnostic answer to replace a locked target.
    if not conv.target_concept and extraction.target_concept:
        conv.target_concept = extraction.target_concept
        conv.target_locked = True

    for signal in extraction.signals:
        # LLM proposals are an observation queue, never a source of mastery.
        apply_evidence(db, user_id, signal.concept_slug, signal.signal, signal.strength,
            signal.confidence, "llm_proposal", conv.id, user_message.id, signal.misconception,
            details={"quote": signal.quote, "reason": signal.reason,
                     "provider": getattr(generation, "provider", None),
                     "model": getattr(generation, "model", None)}, now=now)
    # Engines only receive verified diagnostic evidence. Unverified proposals are
    # inspectable but cannot trigger repair success or progression.
    extraction.signals = []

    mastery, confidence = mastery_maps(db, user_id)
    engine = ENGINES.get(conv.mode or "curious", ENGINES["curious"])
    context = TurnContext(
        db=db,
        user_id=user_id,
        conv=conv,
        message=payload.message,
        history=history,
        mastery=mastery,
        confidence=confidence,
        extraction=extraction,
        last_diagnostic_result=diagnostic_result,
        exam_minutes_remaining=payload.exam_minutes_remaining,
        input_context=input_context, context_id=context_record.id, observations=observations,
        user_message_id=user_message.id,
    )
    release_for_inference()
    plan = await engine.plan(context)
    plan.metadata["new_evidence_ids"] = [e.id for e in db.query(Evidence).filter_by(message_id=user_message.id)]
    if payload.confirmed_transcription_id:
        for ev in db.query(Evidence).filter_by(message_id=user_message.id):
            detail=json.loads(ev.details or "{}");detail.update(input_origin="learner_confirmed_transcription",transcription_id=payload.confirmed_transcription_id);ev.details=json.dumps(detail)
    record_decision(db, user_id, conv, user_message, plan, route.reason, now)
    write_session_data(conv, read_session_data(conv))

    state = _state(db, user_id, conv, history, diagnostic_result)
    db.add(LearningEvent(
        user_id=user_id,
        conversation_id=conv.id,
        event_type=f"ENGINE_{engine.name.upper()}_{plan.phase.upper()}",
        payload=json.dumps({
            "mode": conv.mode,
            "target": conv.target_concept,
            "root_gap": conv.root_gap,
            "active_concept": conv.active_concept,
            "diagnostic_result": diagnostic_result,
            "plan": plan.metadata,
        }, default=str),
    ))
    db.flush()
    return PreparedTurn(conv, user_message, plan, route, state)


def _state(db: Session, user_id: int, conv: Conversation, history: str, diagnostic_result: dict | None) -> dict:
    mastery, confidence = mastery_maps(db, user_id)
    ranked = rank_gaps(conv.target_concept, mastery, confidence)[:5] if conv.target_concept else []
    return {
        "mode": conv.mode,
        "phase": conv.phase,
        "target": conv.target_concept,
        "target_name": NAMES.get(conv.target_concept, conv.target_concept) if conv.target_concept else None,
        "gap": conv.root_gap,
        "gap_name": NAMES.get(conv.root_gap, conv.root_gap) if conv.root_gap else None,
        "active_concept": conv.active_concept,
        "diagnostic_count": conv.diagnostic_count,
        "hint_level": conv.hint_level,
        "mastery": mastery,
        "confidence": confidence,
        "ranked": ranked,
        "history": history,
        "last_diagnostic_result": diagnostic_result,
        "state_version": conv.state_version,
        "curiosity_score": conv.curiosity_score,
        "engagement_score": conv.engagement_score,
        "panic_score": conv.panic_score,
    }


async def generate_plan_text(db: Session, user_id: int, plan: TurnPlan):
    if plan.static_reply is not None:
        return plan.static_reply, None
    if not plan.needs_generation:
        return "I’m ready to continue with the next math step.", None
    try:
        if plan.metadata.get("controlled_content"):
            from ...planning.content import generate_content
            release_for_inference()
            text, generation, verification = await generate_content(plan, safety_identifier(user_id))
            plan.metadata["verification"] = verification
            log_usage(db,user_id,generation,"instruction")
            return text, generation
        release_for_inference()
        generation, _ = await model_router.generate_text(
            plan.task,
            system_prompt=plan.system_prompt or "",
            user_prompt=plan.user_prompt or "",
            safety_identifier=safety_identifier(user_id),
        )
        log_usage(db, user_id, generation, plan.task.value)
        return generation.text, generation
    except Exception as exc:
        raise HTTPException(503, "Reasoning service unavailable; your response is pending. Retry with the same request ID to resume its saved plan.") from exc


async def complete_turn(db: Session, user_id: int, conv: Conversation, plan: TurnPlan, text: str, generation=None, learner_input: str = "") -> Message:
    plan.metadata["model_route"] = getattr(generation, "route_trace", [])
    plan.metadata["response_verification"] = "authored" if generation is None else "unverified_language"
    msg = Message(
        conversation_id=conv.id,
        user_id=user_id,
        role="xeno",
        content=text,
        provider=getattr(generation, "provider", None),
        model=getattr(generation, "model", None),
    )
    db.add(msg)

    fp = hashlib.sha256((plan.intervention_type + "|" + text.strip().lower()).encode()).hexdigest()[:32]
    db.add(InterventionRecord(
        user_id=user_id,
        conversation_id=conv.id,
        concept_slug=conv.active_concept or conv.root_gap or conv.target_concept,
        engine=plan.engine,
        intervention_type=plan.intervention_type,
        fingerprint=fp,
        outcome="unknown",
        payload=json.dumps(plan.metadata, default=str),
    ))

    user = db.get(User, user_id)
    if settings.training_capture_enabled and user and user.training_opt_in:
        score = quality_score(
            input_text=learner_input,
            output_text=text,
            success=bool(plan.metadata.get("verified_learning_outcome")),
            has_concept=bool(conv.active_concept or conv.target_concept),
            has_outcome=False,
        )
        db.add(TrainingExample(
            user_id=user_id,
            conversation_id=conv.id,
            engine=plan.engine,
            task_type=plan.intervention_type,
            concept_slug=conv.active_concept or conv.root_gap or conv.target_concept,
            input_json=json.dumps({"learner_message": deidentify(learner_input), "metadata": plan.metadata}, default=str),
            output_text=deidentify(text),
            quality_score=score,
            success=False,
            consented=True,
            annotation_status="pending",
            metadata_json=json.dumps({"state_version": conv.state_version, "decision_id": plan.metadata.get("decision_id"), "output_mathematics": "not_verified"}),
        ))

    db.flush()
    return msg


# Compatibility exports used by existing API endpoints/tests.
def prompt_for_turn(message: str, mode: str, state: dict, hint_level: int):
    return "CROIX multi-engine orchestration owns prompting.", message
