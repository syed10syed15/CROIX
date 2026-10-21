"""Persistent evidence ledger and compatibility projection for all tutoring modes."""
from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone

from ..knowledge import GRAPH, ancestors
from ..models import Evidence, Mastery, MisconceptionProfile, LearnerSnapshot, Message, DiagnosticAttempt, Conversation
from .estimator import VERSION, estimate, utc
from .retention import update_review
from ..diagnostics.provenance import generated_provenance

MISCONCEPTION_REMEDIATION = {
    "procedural_error": "Compare the incorrect operation with a correct worked step, then try a new problem.",
    "conceptual_misunderstanding": "Use a counterexample and a contrasting representation, then check an independent application.",
    "notation_confusion": "Read the symbols aloud, identify their roles, then solve a fresh item.",
    "transfer_failure": "Compare two contexts with the same structure and test a third context.",
}


def evidence_dict(row):
    details = json.loads(row.details or "{}")
    return {**details, "id": row.id, "concept": row.concept_slug, "signal": row.signal,
        "accepted": row.accepted, "source": row.source, "strength": row.strength,
        "confidence": row.confidence, "created_at": utc(row.created_at).isoformat(),
        "message_id": row.message_id, "conversation_id": row.conversation_id}


def learner_states(db, user_id, now=None):
    now = utc(now or datetime.now(timezone.utc))
    grouped = {c: [] for c in GRAPH}
    for row in db.query(Evidence).filter_by(user_id=user_id).order_by(Evidence.id).all():
        if row.concept_slug in grouped: grouped[row.concept_slug].append(evidence_dict(row))
    return {c: estimate(rows, now) for c, rows in grouped.items()}


def _row(db, user_id, concept_slug):
    row = db.query(Mastery).filter_by(user_id=user_id, concept_slug=concept_slug).first()
    if not row:
        row = Mastery(user_id=user_id, concept_slug=concept_slug, mastery=None, confidence=0,
                      evidence_count=0, positive_evidence_count=0, negative_evidence_count=0)
        db.add(row)
        db.flush()
    return row


def apply_evidence(db, user_id, concept_slug, signal, strength, confidence, source,
                   conversation_id=None, message_id=None, misconception=None, *,
                   verified=False, details=None, now=None):
    """Append an observation. Only server-verified, linked work updates estimates.

    LLM suggestions, self-reports and legacy/manual writes stay inspectable with
    zero learning weight. Public API fields cannot select the trusted path.
    """
    if concept_slug not in GRAPH: raise ValueError("Unknown concept")
    if signal not in {"positive", "negative", "neutral"}: raise ValueError("Unknown evidence signal")
    if not all(type(x) in (int, float) and math.isfinite(x) and 0 <= x <= 1 for x in (strength, confidence)):
        raise ValueError("Evidence weights must be finite numbers from 0 to 1")
    now = utc(now or datetime.now(timezone.utc))
    detail = dict(details or {})
    key = hashlib.sha256(f"{user_id}|{message_id}|{concept_slug}".encode()).hexdigest() if message_id else None
    if key and db.query(Evidence).filter_by(observation_key=key).first():
        return _row(db, user_id, concept_slug)
    accepted = bool(verified and source == "server_verifier" and message_id and detail.get("attempt_id")
                    and signal != "neutral")
    if accepted:
        msg = db.get(Message, message_id)
        attempt = db.get(DiagnosticAttempt, detail["attempt_id"])
        conv = db.get(Conversation, conversation_id)
        if not msg or not attempt or not conv or msg.user_id != user_id or conv.user_id != user_id or attempt.user_id != user_id:
            raise ValueError("Evidence provenance does not belong to the learner")
        if msg.conversation_id != conversation_id or attempt.conversation_id != conversation_id:
            raise ValueError("Evidence provenance crosses conversations")
        if msg.role != "user":
            raise ValueError("Only learner-authored work can supply accepted evidence")
        scope = json.loads(attempt.spec_json or "{}").get("assessed_concepts", [])
        checked_transition = (detail.get("attribution_rule") == "anchored_algebra_transition_v1"
            and detail.get("verification", {}).get("method") == "proof_step_equivalence")
        allowed = {attempt.concept_slug, *scope}
        if checked_transition:
            allowed.update(ancestors(attempt.concept_slug))
        if concept_slug not in allowed:
            raise ValueError("Evidence concept is outside the checked attempt scope")
        if detail.get("quote") and detail["quote"] not in msg.content:
            raise ValueError("Evidence quote must occur in the source message")
        detail.setdefault("quote", msg.content)
        detail.setdefault("provenance", "server_owned_attempt")
        generated = generated_provenance(db, attempt)
        if generated:
            detail.update(generated)
    detail.setdefault("evidence_kind", "procedural")
    if detail["evidence_kind"] not in {"procedural", "conceptual_explanation", "transfer", "recall", "error_correction"}:
        raise ValueError("Unknown evidence kind")
    assistance = detail.get("assistance", 0)
    if type(assistance) is not int or not 0 <= assistance <= 6:
        raise ValueError("Assistance must be an integer from 0 to 6")
    if "difficulty" in detail and not (type(detail["difficulty"]) in (int, float)
            and math.isfinite(detail["difficulty"]) and 0 <= detail["difficulty"] <= 1):
        raise ValueError("Difficulty must be a finite number from 0 to 1")
    detail.update(assistance=assistance, algorithm_version=VERSION)
    weight = strength*confidence/(1+assistance) if accepted else 0.0
    # Repeated presentation of the same item is not independent evidence.
    prior = db.query(Evidence).filter_by(user_id=user_id, concept_slug=concept_slug, accepted=True).all()
    for old in prior:
        old_detail = json.loads(old.details or "{}")
        same_item = detail.get("item_key") and detail.get("item_key") == old_detail.get("item_key")
        same_prompt = detail.get("item_hash") and detail.get("item_hash") == old_detail.get("item_hash")
        if (same_item or same_prompt) and 0 <= (now-utc(old.created_at)).total_seconds() < 86400:
            weight = 0.0
            detail["discount_reason"] = "same_item_within_24_hours"
            correction_seen = any(json.loads(p.details or "{}").get("item_key") == detail.get("item_key")
                and json.loads(p.details or "{}").get("evidence_kind") == "error_correction" for p in prior)
            if signal == "positive" and old.signal == "negative" and detail.get("evidence_kind") == "error_correction" and not correction_seen:
                weight = strength*confidence/(1+assistance)*.25
                detail["discount_reason"] = "first_supported_correction_not_independent"
            break
    detail.update(weight=weight, validation="accepted" if accepted else "candidate_only",
                  confidence_basis="deterministic rubric/verifier coverage; not model self-confidence" if accepted else "unverified proposal")
    ev = Evidence(user_id=user_id, concept_slug=concept_slug, signal=signal,
        strength=strength, confidence=confidence, source=source,
        conversation_id=conversation_id, message_id=message_id, misconception=misconception,
        accepted=accepted, observation_key=key, details=json.dumps(detail, default=str), created_at=now)
    db.add(ev)
    db.flush()
    row = _row(db, user_id, concept_slug)
    if accepted and weight > 0:
        observations = [evidence_dict(e) for e in db.query(Evidence).filter_by(user_id=user_id, concept_slug=concept_slug).all()]
        state = estimate(observations, now)
        row.mastery, row.confidence = state["mastery"], state["confidence"]
        row.evidence_count = state["evidence_count"]
        row.positive_evidence_count, row.negative_evidence_count = state["positive_count"], state["negative_count"]
        row.last_evidence_at, row.hint_dependency = now, state["hint_dependency"] or 0
        db.add(LearnerSnapshot(user_id=user_id, concept_slug=concept_slug, evidence_id=ev.id,
            algorithm_version=VERSION, payload=json.dumps(state, default=str), created_at=now))
        update_review(db, ev, detail)
    return row


def apply_diagnostic_result(db, user_id, concept_slug, passed, score, confidence,
                            conversation_id, message_id, misconception=None, *, details=None, now=None):
    # None is an abstention, not a failure. Never give indirect prerequisite credit.
    return apply_evidence(db, user_id, concept_slug,
        "neutral" if passed is None else "positive" if passed else "negative", 1.0, confidence,
        "server_verifier", conversation_id, message_id, misconception,
        verified=passed is not None, details=details, now=now)


def concept_status(db, user_id, concept_slug):
    return learner_states(db, user_id).get(concept_slug, {}).get("status", "unknown")


def concept_passed(db, user_id, concept_slug):
    return concept_status(db, user_id, concept_slug) in {"demonstrated", "consistent_performance"}


def mastery_maps(db, user_id):
    states = learner_states(db, user_id)
    return ({c: s["mastery"] for c, s in states.items()}, {c: s["confidence"] for c, s in states.items()})


def record_misconception(db, user_id, concept_slug, code, category, confidence, *, evidence_id=None):
    """Track a specific error signature only when linked to accepted evidence."""
    ev = db.get(Evidence, evidence_id) if evidence_id else None
    if not code or not ev or ev.user_id != user_id or ev.concept_slug != concept_slug or not ev.accepted:
        return None
    detail = json.loads(ev.details or "{}")
    if ev.signal != "negative" or detail.get("weight", 0) <= 0: return None
    category = category if category in MISCONCEPTION_REMEDIATION else "conceptual_misunderstanding"
    row = db.query(MisconceptionProfile).filter_by(user_id=user_id, concept_slug=concept_slug, code=code).first()
    if not row:
        row = MisconceptionProfile(user_id=user_id, concept_slug=concept_slug, code=code, category=category,
            confidence=0, occurrences=0, status="suspected", remediation_strategy=MISCONCEPTION_REMEDIATION[category],
            evidence_json="{}")
        db.add(row)
    history = json.loads(row.evidence_json or "{}")
    supporting = history.setdefault("supporting", [])
    if evidence_id not in supporting: supporting.append(evidence_id)
    keys = {json.loads(db.get(Evidence, i).details).get("item_key") for i in supporting}
    row.occurrences = len(supporting)
    row.status = "supported" if len(keys) >= 2 else "suspected"
    row.confidence = 1 - 1/(len(keys)+1)  # evidence sufficiency index, not clinical/causal probability
    row.last_observed_at = ev.created_at
    history["confidence_kind"] = "distinct_item_support_index_uncalibrated"
    row.evidence_json = json.dumps(history)
    return row


def record_counterevidence(db, ev, codes):
    if not ev.accepted or ev.signal != "positive": return
    detail = json.loads(ev.details or "{}")
    if detail.get("weight", 0) <= 0 or detail.get("assistance", 0): return
    for row in db.query(MisconceptionProfile).filter_by(user_id=ev.user_id, concept_slug=ev.concept_slug).all():
        if row.code not in codes: continue
        history = json.loads(row.evidence_json or "{}")
        contrary = history.setdefault("counterevidence", [])
        if ev.id not in contrary: contrary.append(ev.id)
        recent = [db.get(Evidence, i) for i in contrary]
        recent = [e for e in recent if utc(e.created_at) > utc(row.last_observed_at)]
        keys = {json.loads(e.details).get("item_key") for e in recent}
        if len(keys) >= 2 and any((utc(e.created_at)-utc(row.last_observed_at)).total_seconds() >= 86400 for e in recent):
            row.status = "resolved"
        elif recent: row.status = "contested"
        row.evidence_json = json.dumps(history)
