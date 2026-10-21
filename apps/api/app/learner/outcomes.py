"""Measure observed before/after performance without asserting causal learning."""
import json
from datetime import datetime, timezone
from .estimator import utc
from ..models import Evidence, LearningOutcome


def measure_outcome(db, attempt, post, spec):
    detail = json.loads(post.details or "{}")
    if not post.accepted or detail.get("weight", 0) <= 0: return None
    if db.query(LearningOutcome).filter_by(post_evidence_id=post.id).first(): return None
    pre = db.get(Evidence, attempt.pre_evidence_id) if attempt.pre_evidence_id else None
    if pre and (pre.user_id != post.user_id or pre.concept_slug != post.concept_slug):
        raise ValueError("Outcome evidence does not belong to the same learner/concept")
    delay = (utc(post.created_at)-utc(pre.created_at)).total_seconds()/3600 if pre else 0.0
    previous = json.loads(pre.details or "{}") if pre else {}
    independent = detail.get("assistance", 0) == 0 and previous.get("item_key") != detail.get("item_key")
    result = "performance_observed"
    if post.signal == "negative": result = "difficulty_persists" if pre else "difficulty_observed"
    elif not independent: result = "assisted_or_repeated_performance"
    elif pre and delay >= 24: result = "delayed_success_observed"
    elif pre and pre.signal == "negative": result = "immediate_improvement_observed"
    elif pre: result = "independent_success_observed"
    comparable = pre and previous.get("item_family") == detail.get("item_family")
    row = LearningOutcome(user_id=post.user_id, concept_slug=post.concept_slug,
        pre_evidence_id=pre.id if pre else None, post_evidence_id=post.id,
        intervention_id=attempt.intervention_id, outcome=result, delay_hours=delay,
        created_at=post.created_at, details=json.dumps({"comparable_item_family": bool(comparable),
            "pre": pre.id if pre else None, "post": post.id,
            "learning_gain": None, "causal_learning_claim": False,
            "limitation": "Observed performance change; no control condition and no calibrated item difficulty."}))
    db.add(row)
    return row
