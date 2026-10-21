from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from ..config import settings
from ..knowledge import explicit_target_change, normalize
from ..learner.session_state import default_phase, reset_mode_state
from ..models import Conversation
from .intent import classify_mode, detect_target


@dataclass
class RoutingOutcome:
    mode: str
    target: str | None
    clarification: str | None
    mode_changed: bool = False
    target_changed: bool = False
    reason: str = ""


async def resolve_route(
    db: Session,
    conv: Conversation,
    message: str,
    requested_mode: str | None,
    requested_target: str | None = None,
) -> RoutingOutcome:
    """Deterministic routing with persistence and one-time ambiguity recovery.

    Critical invariant: once a target is locked, ordinary diagnostic answers never
    overwrite it. A target changes only through an explicit target field or clear
    language such as "switch to ..." / "new topic".
    """
    mode_changed = False
    target_changed = False
    reasons = []

    # 1) Explicit UI/API mode choice wins.
    if requested_mode in {"curious", "exam", "rescue"}:
        if conv.mode != requested_mode:
            reset_mode_state(conv, requested_mode)
            mode_changed = True
        conv.mode_confidence = 1.0
        reasons.append("explicit mode selection")
    # 2) Existing session mode is sticky. Only strong explicit language changes it.
    elif conv.mode:
        explicit_phrase = any(p in message.lower() for p in ("switch to exam", "exam mode", "rescue mode", "curious mode"))
        from ..services.inference_context import release_for_inference
        release_for_inference()
        intent = await classify_mode(message) if explicit_phrase else None
        if intent and intent.confidence >= .85 and intent.mode != conv.mode:
            reset_mode_state(conv, intent.mode)
            conv.mode_confidence = intent.confidence
            mode_changed = True
            reasons.append("explicit in-message mode change")
    else:
        from ..services.inference_context import release_for_inference
        release_for_inference()
        intent = await classify_mode(message)
        conv.mode = intent.mode if intent.confidence >= settings.routing_confidence_threshold else "curious"
        conv.mode_confidence = intent.confidence
        conv.phase = default_phase(conv.mode)
        reasons.append(intent.reason)

    # Explicit target field is authoritative if valid.
    if requested_target:
        resolved = normalize(requested_target)
        if resolved:
            target_changed = conv.target_concept != resolved
            if target_changed:
                reset_mode_state(conv, conv.mode)
            conv.target_concept = resolved
            conv.target_locked = True
            conv.clarification_pending = False
            reasons.append("explicit target field")

    # Existing target is sticky unless the user explicitly changes topic.
    if conv.target_concept and conv.target_locked and not requested_target:
        if explicit_target_change(message):
            from ..services.inference_context import release_for_inference
            release_for_inference()
            target_intent = await detect_target(message)
            if target_intent.target and target_intent.confidence >= settings.target_confidence_threshold:
                target_changed = conv.target_concept != target_intent.target
                if target_changed:
                    reset_mode_state(conv, conv.mode)
                conv.target_concept = target_intent.target
                conv.root_gap = None
                conv.active_concept = None
                conv.active_diagnostic_key = None
                conv.diagnostic_count = 0
                conv.hint_level = 0
                conv.phase = default_phase(conv.mode)
                conv.clarification_pending = False
                reasons.append("explicit target change")
        db.flush()
        return RoutingOutcome(conv.mode, conv.target_concept, None, mode_changed, target_changed, "; ".join(reasons))

    # No target yet: infer from the current learner message.
    if not conv.target_concept:
        from ..planning.context import interpret
        if interpret(message,0).wants_report:
            return RoutingOutcome(conv.mode or "curious",None,None,mode_changed,False,"requested evidence-based progress report")
        from ..services.inference_context import release_for_inference
        release_for_inference()
        target_intent = await detect_target(message)
        if target_intent.target and target_intent.confidence >= settings.target_confidence_threshold:
            conv.target_concept = target_intent.target
            conv.target_locked = True
            conv.clarification_pending = False
            target_changed = True
            reasons.append(target_intent.reason)
        elif conv.mode == "rescue":
            # Rescue can answer a concrete raw math question without making the
            # learner first name a curriculum objective.
            conv.clarification_pending = False
            reasons.append("rescue raw-query fast path")
        elif conv.goal_prompt_count < 1:
            conv.goal_prompt_count += 1
            conv.clarification_pending = True
            db.flush()
            return RoutingOutcome(
                conv.mode,
                None,
                "What math topic or problem are you working on? You can paste the exact question too.",
                mode_changed,
                target_changed,
                "one-time target clarification",
            )
        else:
            # Recovery protocol: never loop on "what is your goal?". Continue with
            # the learner's current message as a raw math problem and let the mode
            # engine help directly until a target becomes inferable.
            conv.clarification_pending = False
            reasons.append("ambiguous target recovered without repeating goal question")

    db.flush()
    return RoutingOutcome(conv.mode or "curious", conv.target_concept, None, mode_changed, target_changed, "; ".join(reasons))
