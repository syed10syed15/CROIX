from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from ..knowledge import NAMES
from ..models import DiagnosticAttempt, LearnerProfile
from .question_bank import DiagnosticSpec, QUESTION_BANK


def fingerprint(prompt: str) -> str:
    normalized = " ".join((prompt or "").lower().split())
    return hashlib.sha256(normalized.encode()).hexdigest()[:32]


def recently_asked_concepts(db: Session, user_id: int, limit: int = 12) -> set[str]:
    rows = (
        db.query(DiagnosticAttempt)
        .filter(DiagnosticAttempt.user_id == user_id)
        .order_by(DiagnosticAttempt.id.desc())
        .limit(limit)
        .all()
    )
    return {r.concept_slug for r in rows}


def recently_passed_concepts(db: Session, user_id: int, limit: int = 30) -> set[str]:
    rows = (
        db.query(DiagnosticAttempt)
        .filter(DiagnosticAttempt.user_id == user_id, DiagnosticAttempt.status == "pass")
        .order_by(DiagnosticAttempt.id.desc())
        .limit(limit)
        .all()
    )
    return {r.concept_slug for r in rows}


def select_question(db: Session, user_id: int, concept_slug: str, *, allow_retest: bool = False) -> DiagnosticSpec:
    questions = QUESTION_BANK.get(concept_slug, [])
    used = {
        row.question_key
        for row in db.query(DiagnosticAttempt).filter_by(user_id=user_id, concept_slug=concept_slug).all()
    }
    for q in questions:
        if q.key not in used:
            return q
    if allow_retest and questions:
        # A delayed same-item check can inform retention, but cannot count as a
        # new independent item/family. Prefer unused items before this branch.
        from ..learner.estimator import utc
        from datetime import timedelta
        now = datetime.now(timezone.utc)
        for q in questions:
            latest = db.query(DiagnosticAttempt).filter_by(user_id=user_id, question_key=q.key).order_by(DiagnosticAttempt.id.desc()).first()
            if latest and now - utc(latest.created_at) >= timedelta(days=1):
                return q
        count = db.query(DiagnosticAttempt).filter_by(user_id=user_id, concept_slug=concept_slug).count()
        return DiagnosticSpec(
            key=f"transfer-retest-{concept_slug}-{count + 1}",
            concept_slug=concept_slug,
            prompt=(
                f"Without reusing the earlier example, explain the key idea of {NAMES.get(concept_slug, concept_slug)} "
                "and show how you would recognize when to use it."
            ),
            expected="conceptual transfer explanation",
            answer_kind="conceptual",
            difficulty=.6,
        )
    # Fallback conceptual diagnostic; generate a unique key once the generic prompt
    # has already appeared, preserving cross-session anti-repeat behavior.
    count = db.query(DiagnosticAttempt).filter_by(user_id=user_id, concept_slug=concept_slug).count()
    suffix = "" if count == 0 else f"-{count + 1}"
    return DiagnosticSpec(
        key=f"conceptual-{concept_slug}{suffix}",
        concept_slug=concept_slug,
        prompt=(f"Explain {NAMES.get(concept_slug, concept_slug)} in your own words and give one small example."
                if count == 0 else
                f"Describe a different example that shows you understand {NAMES.get(concept_slug, concept_slug)}, and explain why it works."),
        expected="conceptual explanation",
        answer_kind="conceptual",
        difficulty=.45 + min(.15, count * .03),
        expected_keywords=(),
    )


def create_attempt(db: Session, user_id: int, conversation_id: int, engine: str, spec: DiagnosticSpec) -> DiagnosticAttempt:
    row = DiagnosticAttempt(
        user_id=user_id,
        conversation_id=conversation_id,
        concept_slug=spec.concept_slug,
        question_key=spec.key,
        fingerprint=fingerprint(spec.prompt),
        prompt=spec.prompt,
        expected=spec.expected,
        status="pending",
        misconception_code=None,
        engine=engine,
    )
    row.spec_json = json.dumps(asdict(spec))
    db.add(row)
    profile = db.query(LearnerProfile).filter_by(user_id=user_id).first()
    if profile:
        profile.total_diagnostics += 1
    db.flush()
    return row


def pending_attempt(db: Session, conversation_id: int, question_key: str | None) -> DiagnosticAttempt | None:
    if not question_key:
        return None
    return (
        db.query(DiagnosticAttempt)
        .filter_by(conversation_id=conversation_id, question_key=question_key, status="pending")
        .order_by(DiagnosticAttempt.id.desc())
        .first()
    )


def resolve_attempt(row: DiagnosticAttempt, answer: str, *, passed: bool, score: float, method: str, misconception_code: str | None = None) -> None:
    row.answer = answer
    row.status = "uncertain" if passed is None else "pass" if passed else "fail"
    row.score = max(0.0, min(1.0, score)) if score is not None else None
    row.evaluation_method = method
    row.misconception_code = misconception_code
    row.resolved_at = datetime.now(timezone.utc)
