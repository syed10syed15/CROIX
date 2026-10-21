from __future__ import annotations

import json
import math
import re
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from ..models import LearnerPreference, TopicLearningState, UniversalTopic


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, float(v)))


def _defaults(model, **identity):
    # SQLAlchemy column defaults normally run on INSERT. Materialize scalar
    # defaults without adding the object to a session on read-only paths.
    values = {column.key: column.default.arg for column in model.__table__.columns
              if column.default is not None and column.default.is_scalar}
    return model(**{**values, **identity})


def get_preferences(db: Session, user_id: int, *, persist: bool = False) -> LearnerPreference:
    row = db.query(LearnerPreference).filter_by(user_id=user_id).first()
    if row is None:
        row = _defaults(LearnerPreference, user_id=user_id)
        if persist:
            db.add(row)
    return row


def preferences_view(row: LearnerPreference) -> dict:
    try:
        extra = json.loads(row.profile_json or "{}")
    except Exception:
        extra = {}
    return {
        "preferred_language": row.preferred_language,
        "explanation_depth": row.explanation_depth,
        "examples_first": bool(row.examples_first),
        "visual_preference": float(row.visual_preference or 0),
        "code_preference": row.code_preference,
        "hint_style": row.hint_style,
        "practice_frequency": row.practice_frequency,
        "character_mode": bool(row.character_mode),
        "extra": extra,
    }


def get_topic_state(db: Session, user_id: int, topic_slug: str, *, persist: bool = False) -> TopicLearningState:
    row = db.query(TopicLearningState).filter_by(user_id=user_id, topic_slug=topic_slug).first()
    if row is None:
        row = _defaults(TopicLearningState, user_id=user_id, topic_slug=topic_slug)
        if persist:
            db.add(row)
    return row


def _safe_list(text: str) -> list[str]:
    try:
        val = json.loads(text or "[]")
        return [str(x) for x in val] if isinstance(val, list) else []
    except Exception:
        return []


def discover_root_gap(db: Session, user_id: int, topic: UniversalTopic | None) -> str | None:
    """Walk the learner's personalized prerequisite graph and return the weakest root candidate.

    Missing prerequisite nodes are deliberately treated as low-evidence candidates rather than as
    proven ignorance. The result is a teaching priority, not a mastery diagnosis.
    """
    if not topic:
        return None
    visited: set[str] = set()
    candidates: list[tuple[float, int, str]] = []

    def slugify(name: str) -> str:
        return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:160]

    def walk(row: UniversalTopic, depth: int) -> None:
        if depth > 4 or row.slug in visited:
            return
        visited.add(row.slug)
        prereqs = _safe_list(row.prerequisites_json)
        if not prereqs:
            gap_weight = 1.0 - float(row.stage_score or 0.0)
            gap_weight += min(0.35, float(row.confusion_count or 0) * 0.08)
            candidates.append((gap_weight, depth, row.slug))
            return
        for name in prereqs:
            slug = slugify(name)
            known = db.query(UniversalTopic).filter_by(user_id=user_id, slug=slug).first()
            if known:
                stage = float(known.stage_score or 0.0)
                confusion = float(known.confusion_count or 0)
                score = (1.0 - stage) + min(0.35, confusion * 0.08)
                candidates.append((score, depth + 1, known.slug))
                if stage < 0.6:
                    walk(known, depth + 1)
            else:
                candidates.append((1.05, depth + 1, slug or name))

    walk(topic, 0)
    if not candidates:
        return topic.slug if (topic.confusion_count or 0) > 0 else None
    # Prefer a weak prerequisite, then the deeper candidate when scores are similar.
    candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return candidates[0][2]


def select_strategy(*, mode: str, signal: str, prefs: LearnerPreference, state: TopicLearningState) -> str:
    if mode == "exam":
        if state.waiting_for_answer:
            return "evaluate_fast"
        return "exam_drill" if state.confidence >= 0.45 else "exam_repair"
    if mode == "rescue":
        return "tiny_example" if state.failed_attempts < 2 else "analogy_then_hint"
    if signal == "confusion":
        if float(prefs.visual_preference or 0) >= 0.7:
            return "visual_example"
        return "analogy_then_example"
    if state.waiting_for_answer:
        return "evaluate_answer"
    if state.confidence >= 0.72:
        return "challenge_transfer"
    if prefs.examples_first:
        return "example_then_explain"
    return "explain_then_check"


def retention_probability(state: TopicLearningState, now: datetime | None = None) -> float:
    now = now or datetime.now(timezone.utc)
    updated = state.updated_at
    if updated is None:
        return _clamp(state.retention_strength or 0.35)
    if updated.tzinfo is None:
        updated = updated.replace(tzinfo=timezone.utc)
    days = max(0.0, (now - updated).total_seconds() / 86400.0)
    stability_days = 1.0 + 18.0 * _clamp(state.retention_strength or 0.35)
    return _clamp(math.exp(-days / stability_days))


def next_review_time(state: TopicLearningState, signal: str) -> datetime:
    confidence = _clamp(state.confidence or 0.2)
    if signal == "confusion":
        days = 0.25
    elif signal == "demonstration":
        days = 2.0 + confidence * 12.0
    elif signal == "practice":
        days = 1.0 + confidence * 6.0
    else:
        days = 1.0 + confidence * 2.5
    return datetime.now(timezone.utc) + timedelta(days=days)


def sync_topic_state(db: Session, *, user_id: int, topic: UniversalTopic, signal: str, mode: str, learner_text: str) -> TopicLearningState:
    state = get_topic_state(db, user_id, topic.slug, persist=True)
    prefs = get_preferences(db, user_id)
    state.current_gap = topic.gap_summary or state.current_gap
    state.root_gap = discover_root_gap(db, user_id, topic)
    state.difficulty = _clamp(0.2 + float(topic.stage_score or 0.15) * 0.65)

    low = (learner_text or "").lower()
    if state.waiting_for_answer:
        if signal == "demonstration":
            state.successful_attempts += 1
            state.confidence = _clamp(float(state.confidence or 0.2) + 0.12)
            state.waiting_for_answer = False
            state.pending_answer = learner_text[:1200]
            state.stage = "feedback"
        elif signal == "confusion":
            state.failed_attempts += 1
            state.confidence = _clamp(float(state.confidence or 0.2) - 0.07)
            state.stage = "repair"
    else:
        if signal == "confusion":
            state.stage = "repair"
            state.confidence = _clamp(float(state.confidence or 0.2) - 0.04)
        elif signal == "demonstration":
            state.stage = "transfer"
            state.confidence = _clamp(float(state.confidence or 0.2) + 0.14)
        elif signal == "practice":
            state.stage = "guided_practice"
            state.confidence = _clamp(float(state.confidence or 0.2) + 0.06)
        else:
            state.stage = "explore" if state.confidence < 0.35 else "develop"

    state.last_strategy = select_strategy(mode=mode, signal=signal, prefs=prefs, state=state)
    state.retention_strength = _clamp(0.25 + 0.65 * state.confidence + 0.025 * state.successful_attempts - 0.02 * state.failed_attempts)
    state.next_review_at = next_review_time(state, signal)
    db.flush()
    return state


def state_view(state: TopicLearningState) -> dict:
    return {
        "topic_slug": state.topic_slug,
        "stage": state.stage,
        "current_gap": state.current_gap,
        "root_gap": state.root_gap,
        "difficulty": round(float(state.difficulty or 0), 3),
        "waiting_for_answer": bool(state.waiting_for_answer),
        "pending_question": state.pending_question,
        "last_strategy": state.last_strategy,
        "successful_attempts": state.successful_attempts,
        "failed_attempts": state.failed_attempts,
        "confidence": round(float(state.confidence or 0), 3),
        "retention_probability": round(retention_probability(state), 3),
        "next_review_at": state.next_review_at.isoformat() if state.next_review_at else None,
    }


def tutoring_context(db: Session, user_id: int, topic_slug: str | None, mode: str) -> str:
    prefs = get_preferences(db, user_id)
    lines = ["Learner preference profile:", json.dumps(preferences_view(prefs), ensure_ascii=False)]
    if topic_slug:
        state = get_topic_state(db, user_id, topic_slug)
        lines.extend([
            "Persistent tutoring state:",
            json.dumps(state_view(state), ensure_ascii=False),
            "Important: if waiting_for_answer is true, treat the learner's new message as an answer to the pending question before changing topic unless the learner clearly asks to switch.",
        ])
    lines.append(f"Mode policy: {mode}")
    return "\n".join(lines)


def review_dashboard(db: Session, user_id: int) -> list[dict]:
    rows = db.query(TopicLearningState).filter_by(user_id=user_id).order_by(TopicLearningState.updated_at.desc()).all()
    now = datetime.now(timezone.utc)
    out = []
    for state in rows:
        prob = retention_probability(state, now)
        due = bool(state.next_review_at and ((state.next_review_at.replace(tzinfo=timezone.utc) if state.next_review_at.tzinfo is None else state.next_review_at) <= now))
        out.append({**state_view(state), "due": due, "priority": round((1.0 - prob) + (0.35 if due else 0.0), 3)})
    out.sort(key=lambda x: x["priority"], reverse=True)
    return out
