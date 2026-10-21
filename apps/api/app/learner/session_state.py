from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from ..models import Conversation, LearnerProfile


CURIOUS_PHASES = {
    "initial_probe",
    "skill_assessment",
    "misconception_hunt",
    "guided_discovery",
    "synthesis_check",
    "target_synthesis",
}
EXAM_PHASES = {"quick_diagnostic", "targeted_repair", "await_repair_application", "direct_answer", "complete"}
RESCUE_PHASES = {"rescue_fast_path", "complete"}


class InvalidSessionState(ValueError):
    """Stored session data cannot safely drive a teaching decision."""


def default_phase(mode: str) -> str:
    if mode == "exam":
        return "quick_diagnostic"
    if mode == "rescue":
        return "rescue_fast_path"
    return "initial_probe"


def read_session_data(conv: Conversation) -> dict[str, Any]:
    try:
        data = json.loads(conv.session_data or "{}")
    except (ValueError, TypeError) as exc:
        raise InvalidSessionState("Invalid stored session data") from exc
    if not isinstance(data, dict):
        raise InvalidSessionState("Stored session data must be an object")
    return data


def write_session_data(conv: Conversation, data: dict[str, Any]) -> None:
    conv.session_data = json.dumps(data, separators=(",", ":"), default=str)
    conv.state_version = (conv.state_version or 0) + 1


def reset_mode_state(conv: Conversation, mode: str) -> None:
    conv.mode = mode
    conv.phase = default_phase(mode)
    conv.active_concept = None
    conv.active_diagnostic_key = None
    conv.exam_repair_count = 0
    conv.hint_level = 0
    conv.clarification_pending = False
    conv.root_gap = None
    conv.diagnostic_count = 0
    data = read_session_data(conv)
    # Evidence survives a mode/goal change, but a previous task's plan must not.
    for key in ("repair_delivered", "repair_concept", "exam_scan", "scan_start_attempt_id",
                "last_math_source", "last_math_concept", "rescue_equation",
                "boundary_check_offered", "recent_actions"):
        data.pop(key, None)
    data["last_diagnostic_result"] = None
    data["mode_transition_count"] = int(data.get("mode_transition_count", 0)) + 1
    write_session_data(conv, data)


def get_or_create_profile(db: Session, user_id: int) -> LearnerProfile:
    row = db.query(LearnerProfile).filter_by(user_id=user_id).first()
    if not row:
        row = LearnerProfile(user_id=user_id)
        db.add(row)
        db.flush()
    return row


def update_engagement(db: Session, conv: Conversation, user_id: int, message: str) -> None:
    profile = get_or_create_profile(db, user_id)
    text = (message or "").lower()
    curiosity_delta = 0.0
    engagement_delta = 0.0
    if any(k in text for k in ("why", "how does", "what if", "explain", "understand")):
        curiosity_delta += .035
    if len(text.split()) >= 12:
        engagement_delta += .02
    if any(k in text for k in ("don't care", "dont care", "just answer", "hurry")):
        curiosity_delta -= .025
    if any(k in text for k in ("i tried", "my answer", "i think", "because")):
        engagement_delta += .035
    conv.curiosity_score = min(1.0, max(0.0, (conv.curiosity_score or .5) + curiosity_delta))
    conv.engagement_score = min(1.0, max(0.0, (conv.engagement_score or .5) + engagement_delta))
    profile.curiosity_score = .8 * profile.curiosity_score + .2 * conv.curiosity_score
    profile.engagement_score = .8 * profile.engagement_score + .2 * conv.engagement_score


PANIC_PHRASES = {
    "panic": .35,
    "urgent": .30,
    "exam starts": .40,
    "test starts": .40,
    "i can't do this": .28,
    "i cant do this": .28,
    "i'm freaking": .40,
    "im freaking": .40,
    "help now": .30,
    "running out of time": .35,
    "please just help": .20,
    "stuck": .12,
}


def panic_score(message: str, mode: str | None = None) -> float:
    text = (message or "").lower()
    score = .12 if mode == "rescue" else 0.0
    for phrase, value in PANIC_PHRASES.items():
        if phrase in text:
            score += value
    if text.count("!") >= 3:
        score += .10
    return min(1.0, score)
