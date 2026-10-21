"""Evaluate explicit actions against evidence, context, resources and mode limits."""
import json
from datetime import datetime, timezone

from ..config import settings
from ..diagnostics.generation import curated_available, supports
from ..knowledge import GRAPH, NAMES, ancestors
from ..learner.evidence_engine import learner_states, evidence_dict
from ..learner.estimator import utc
from ..learner.session_state import read_session_data, write_session_data
from ..models import DiagnosticAttempt, Evidence, MisconceptionProfile, ReviewSchedule
from .contracts import Action, Candidate, PlannerDecision
from .context import interpret


def select(ctx):
    conv = ctx.conv
    intent = ctx.input_context or interpret(ctx.message, ctx.user_message_id or 0, ctx.exam_minutes_remaining)
    state = learner_states(ctx.db, ctx.user_id)
    target = conv.target_concept
    data = read_session_data(conv)
    relevant = {target, *(ancestors(target) if target else [])} - {None}
    if intent.wants_report:
        relevant.update(c for c,s in state.items() if s["evidence_count"])
    # A composite item may assess an operation that is not a prerequisite of every
    # instance of the target (e.g. distribution in some, but not all, linear equations).
    for attempt in ctx.db.query(DiagnosticAttempt).filter_by(user_id=ctx.user_id, concept_slug=target):
        relevant.update(c for c in json.loads(attempt.spec_json or "{}").get("assessed_concepts",[]) if c in GRAPH)
    rows = [r for r in ctx.db.query(Evidence).filter_by(user_id=ctx.user_id, accepted=True).order_by(Evidence.id)
            if r.concept_slug in relevant and json.loads(r.details or "{}").get("weight", 0) > 0]
    recent_errors = [r for r in rows if r.signal == "negative" and (datetime.now(timezone.utc)-utc(r.created_at)).days <= 30]
    # An old prerequisite error does not outrank a direct conceptual request.
    patterns = list(ctx.db.query(MisconceptionProfile).filter_by(user_id=ctx.user_id).all())
    last = ctx.last_diagnostic_result or (ctx.observations[-1] if ctx.observations else None)
    latest_error = next((o for o in ctx.observations if o.get("passed") is False), None)
    if latest_error: last = latest_error
    gap = (last.get("attributed_gap") or last.get("concept")) if last and last.get("passed") is False else None
    gap = gap if gap in relevant else None
    if intent.wants_revision and recent_errors:
        gap = max(recent_errors, key=lambda r: (sum(e.concept_slug==r.concept_slug for e in recent_errors), r.id)).concept_slug
    # Every prerequisite hypothesis cites concrete work; unknown ancestors remain unknown.
    gap_ids = [r.id for r in recent_errors if r.concept_slug == gap]
    if gap and not gap_ids: gap = None
    conv.root_gap = gap if gap else (conv.root_gap if data.get("repair_delivered") and conv.root_gap in relevant else None)
    if last and last.get("passed") is True: conv.root_gap = None
    candidates = []
    def add(action, utility, reason, concept=None, ids=None):
        candidates.append(Candidate(action=action, concept=concept if concept is not None else target,
            utility=utility, reason=reason, evidence_ids=ids or []))
    focus = gap or target
    evidence_ids = [r.id for r in rows]
    add(Action.ASK_FOR_EXPLANATION, 25, "Your own worked example can show what is clear and what still needs checking.")
    add(Action.TEACH_CONCEPT, 30, "A focused explanation can help even before there is enough evidence to estimate understanding.")
    if target:
        add(Action.DIAGNOSTIC_PROBE, 45, "Check the requested concept directly before inferring any prerequisite gap.")
    if intent.wants_report or intent.asks_mastery:
        add(Action.REPORT_PROGRESS, 100, "Report only saved demonstrations and remaining uncertainty; self-report cannot establish mastery.", ids=evidence_ids)
    if intent.wants_revision:
        add(Action.REPAIR_MISCONCEPTION if gap else Action.SUMMARIZE, 94,
            "Prioritize the specific difficulty shown in your work, while preserving demonstrated strengths." if gap else "There is no demonstrated weakness to prioritize yet; explain what evidence is still needed.", concept=focus, ids=gap_ids)
    if intent.wants_why:
        add(Action.TEACH_CONCEPT, 98, "You asked why the idea works; use a representation that explains it, then invite your explanation.")
    if intent.wants_challenge:
        add(Action.CHALLENGE, 99, "You requested a harder independent application without an explanation first.")
    if intent.wants_hint:
        add(Action.GIVE_HINT, 99, "You requested support; keep the problem open and record assistance, without treating the request as an error.", concept=conv.active_concept or target)
    if gap:
        add(Action.REPAIR_MISCONCEPTION, 88, "A checked mathematical error suggests a focused repair; the misconception remains a hypothesis.", concept=gap, ids=gap_ids)
        if gap != target:
            add(Action.CHECK_PREREQUISITE, 72, "The latest work implicated this prerequisite; check it without changing your learning goal.", concept=gap, ids=gap_ids)
    if last and last.get("passed") is True:
        add(Action.VERIFY_UNDERSTANDING, 64, "That application was correct. A new independent item can test whether understanding transfers.", ids=last.get("evidence_ids", []))
    if last and last.get("passed") is None:
        add(Action.ASK_FOR_EXPLANATION, 68, "The last response could not be reliably graded; ask for a concrete mathematical step without lowering the estimate.")
    if data.get("repair_delivered") and not gap:
        add(Action.RETEST, 75, "Check whether the repair helped using a different problem, without claiming that learning has already occurred.", concept=data.get("repair_concept") or target)
    if intent.wants_diagnostic and data.get("repair_delivered"):
        add(Action.RETEST, 99, "You requested a fresh check of the repaired difficulty; preserve the main learning goal.", concept=data.get("repair_concept") or target)
    if target:
        due = ctx.db.query(ReviewSchedule).filter_by(user_id=ctx.user_id, concept_slug=target).first()
        if due and utc(due.due_at) <= datetime.now(timezone.utc):
            add(Action.REVIEW, 70, "A review of this goal is due; an unaided response will provide retention evidence.", ids=[due.source_evidence_id])
    if conv.mode == "curious":
        if conv.phase == "initial_probe" and not (intent.wants_why or intent.wants_diagnostic or intent.wants_challenge or intent.wants_report or intent.asks_mastery):
            add(Action.ASK_CONCEPTUAL_QUESTION, 55, "Clarify which part of the goal needs attention; reported comfort is context, not mastery.")
        if intent.wants_diagnostic: add(Action.DIAGNOSTIC_PROBE, 96, "You asked to demonstrate your understanding; use a fresh checked problem.")
    elif conv.mode == "exam":
        if intent.wants_diagnostic and target in {"linear-equations", "multi-step-equations", "algebraic-expressions"}:
            if not data.get("exam_scan"):
                last_attempt = ctx.db.query(DiagnosticAttempt).filter_by(conversation_id=conv.id).order_by(DiagnosticAttempt.id.desc()).first()
                data["scan_start_attempt_id"] = last_attempt.id if last_attempt else 0
            data["exam_scan"] = True
        attempts = list(ctx.db.query(DiagnosticAttempt).filter_by(conversation_id=conv.id).all())
        scans = [a for a in attempts if a.purpose == "exam_scan" and a.id > data.get("scan_start_attempt_id",0)]
        if data.get("exam_scan") and len(scans) < 3 and not intent.wants_revision and not intent.asks_mastery:
            add(Action.DIAGNOSTIC_PROBE, 95, "A short mixed diagnostic separates equation isolation from distribution before choosing revision.")
        elif data.get("exam_scan") and len(scans) >= 3 and not intent.wants_revision:
            add(Action.SUMMARIZE, 80, "The short diagnostic is complete; summarize observed strengths and the specific error before revision.", ids=evidence_ids)
        elif not data.get("exam_scan"):
            if gap and not data.get("repair_delivered"):
                add(Action.REPAIR_MISCONCEPTION, 93, "Use one compact repair for this verified exam blocker.", concept=gap, ids=gap_ids)
            elif conv.diagnostic_count and (data.get("repair_delivered") or (last and last.get("passed"))):
                add(Action.GIVE_EXAMPLE, 82, "Keep the exam response compact; an independent retest is available when you request it.")
        if intent.minutes_remaining is not None and intent.minutes_remaining <= 2 and not intent.wants_challenge:
            add(Action.SUMMARIZE, 97, "With at most two minutes reported, prioritize the observed error and one concise takeaway.", ids=evidence_ids)
    elif conv.mode == "rescue":
        if target in {"linear-equations", "multi-step-equations", "algebraic-expressions"}:
            arithmetic = all(state[c]["positive_count"] > 0 for c in ("addition", "multiplication"))
            if intent.symbolic_confusion_reported and arithmetic:
                add(Action.GIVE_EXAMPLE, 96, "Your arithmetic examples checked out. Bridge the unfamiliar symbol using a box, while keeping the equation goal.", ids=[r.id for r in rows if r.concept_slug in {"addition", "multiplication"}])
            elif intent.overwhelmed_reported and not gap and not arithmetic:
                add(Action.DECREASE_DIFFICULTY, 90, "Feeling lost does not imply missing arithmetic. Use a small boundary check to find a starting point.")
            if "divide" in ctx.message.lower() and "first" in ctx.message.lower() and "+" in data.get("rescue_equation", "3*x+5=20"):
                add(Action.GIVE_HINT, 95, "Check how an operation affects the whole equation; isolate the variable term one step at a time.", ids=evidence_ids)
        else:
            add(Action.GIVE_EXAMPLE, 84, "Give immediate focused help and invite one manageable next step; avoid an unnecessary diagnostic sequence.")
    selected = max(candidates, key=lambda c: c.utility)
    probe_action = selected.action.value
    difficulty = .7 if selected.action == Action.CHALLENGE else .25 if selected.action == Action.DECREASE_DIFFICULTY else .45
    probe_actions = {Action.DIAGNOSTIC_PROBE, Action.CHALLENGE, Action.RETEST, Action.REVIEW, Action.VERIFY_UNDERSTANDING, Action.CHECK_PREREQUISITE}
    resources = {"curated_available": len(curated_available(ctx.db, ctx.user_id, selected.concept, difficulty if difficulty>=.6 else None)),
        "safe_dynamic_generation": supports(selected.concept), "deterministic_verifier": "bounded_sympy_real_polynomials",
        "assessment_budget": settings.curious_diagnostic_budget if conv.mode=="curious" else 3 if data.get("exam_scan") else 1}
    resources["assessment_blueprint_available"] = bool(conv.mode=="exam" and data.get("exam_scan") and len(scans)<3)
    if selected.action in probe_actions and resources["curated_available"] == 0 and not resources["assessment_blueprint_available"]:
        action = Action.GENERATE_PROBE if resources["safe_dynamic_generation"] else Action.TEACH_CONCEPT
        reason = "The curated bank has no suitable unused item; generate and independently verify a fresh exercise." if resources["safe_dynamic_generation"] else "A reliable graded item is unavailable; continue teaching and invite concrete work without assigning a score."
        selected = Candidate(action=action, concept=selected.concept, utility=selected.utility, reason=reason, evidence_ids=selected.evidence_ids)
        candidates.append(selected)
    if conv.mode == "curious" and conv.diagnostic_count >= settings.curious_diagnostic_budget and not (intent.wants_diagnostic or intent.wants_challenge) and selected.action in probe_actions | {Action.GENERATE_PROBE}:
        selected = Candidate(action=Action.TEACH_CONCEPT, concept=target, utility=99,
            reason="The assessment budget is reached; continue with an explanation instead of another graded question.")
        candidates.append(selected); resources["assessment_limit"] = True
    observed = state.get(target, {})
    summary = f"{observed.get('positive_count',0)} positive and {observed.get('negative_count',0)} negative accepted observations on the goal; status {observed.get('status','unknown')}."
    decision = PlannerDecision(target_concept=target, focus_concept=selected.concept,
        possible_prerequisite_gap=gap if gap != target else None, learner_state_summary=summary,
        evidence_needed="A new unaided application and, where supported, an explanation or changed representation.",
        candidate_actions=candidates, selected_action=selected.action, reason=selected.reason,
        confidence=.9 if selected.utility>=88 else .65, verification_required=selected.action in probe_actions | {Action.GENERATE_PROBE, Action.TEACH_CONCEPT, Action.GIVE_EXAMPLE, Action.REPAIR_MISCONCEPTION},
        evidence_ids=evidence_ids, context_ids=[ctx.context_id] if ctx.context_id else [], difficulty=difficulty,
        minutes_remaining=intent.minutes_remaining,
        uncertainty=["Unobserved concepts are untested, not weaknesses", "Rule priorities and difficulty levels are not learner-calibrated",
            "Misconceptions remain hypotheses until supported by varied evidence"])
    write_session_data(conv, data)
    inputs = {"learner_states": {c: state[c] for c in sorted(relevant)}, "reported_context": intent.model_dump(),
        "resources": resources, "probe_action": probe_action, "recent_actions": data.get("recent_actions", [])[-8:],
        "prerequisites": GRAPH.get(target, []), "misconceptions": [{"concept": p.concept_slug, "code": p.code, "status": p.status, "evidence": json.loads(p.evidence_json or "{}")} for p in patterns if p.concept_slug in relevant],
        "used_probe_keys": [r.question_key for r in ctx.db.query(DiagnosticAttempt).filter_by(user_id=ctx.user_id).order_by(DiagnosticAttempt.id.desc()).limit(20)]}
    return decision, inputs


async def plan_turn(ctx):
    from .executor import execute
    from .advisor import advise
    decision, inputs = select(ctx)
    from ..services.inference_context import release_for_inference
    release_for_inference()
    decision, advisory = await advise(decision,inputs)
    from ..services.inference_context import release_for_inference
    release_for_inference()
    plan = await execute(ctx, decision, inputs)
    plan.metadata.update(planner=decision.model_dump(mode="json"), planner_inputs=inputs,
        selected_action=decision.selected_action.value, decision_reason=decision.reason,
        planner_confidence=decision.confidence, planner_advisor=advisory, assessment_limit=inputs["resources"].get("assessment_limit", False))
    if advisory.get("used"):
        from ..models import ApiUsage
        ctx.db.add(ApiUsage(user_id=ctx.user_id,provider=advisory['provider'],model=advisory['model'],request_type='pedagogical_planning',
            input_tokens=advisory['input_tokens'],output_tokens=advisory['output_tokens'],estimated_cost_usd=None,success=True))
    data = read_session_data(ctx.conv)
    data["recent_actions"] = (data.get("recent_actions", [])+[decision.selected_action.value])[-12:]
    write_session_data(ctx.conv, data)
    return plan
