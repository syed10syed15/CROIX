"""A transparent interval policy, not a learned forgetting curve."""
from datetime import datetime, timedelta, timezone
from .estimator import utc
from ..models import ReviewSchedule

VERSION = "review-interval-v1"


def update_review(db, evidence, details):
    if not evidence.accepted or details.get("weight", 0) <= 0: return
    now = utc(evidence.created_at)
    row = db.query(ReviewSchedule).filter_by(user_id=evidence.user_id, concept_slug=evidence.concept_slug).first()
    independent = details.get("assistance", 0) == 0
    if not row:
        row = ReviewSchedule(user_id=evidence.user_id, concept_slug=evidence.concept_slug,
            due_at=now+timedelta(days=1), last_observed_at=now, interval_days=1,
            delayed_passes=0, lapses=0, source_evidence_id=evidence.id, policy_version=VERSION)
        db.add(row)
        return
    delayed = now >= utc(row.due_at)
    if evidence.signal == "negative":
        row.interval_days = 1.0
        row.lapses += int(delayed)
    elif independent and delayed:
        row.interval_days = min(90.0, row.interval_days*2)
        row.delayed_passes += 1
    else:
        # Cramming or assisted responses cannot keep postponing a due review.
        return
    row.last_observed_at = now
    row.due_at = now + timedelta(days=row.interval_days)
    row.source_evidence_id = evidence.id
    row.policy_version = VERSION


def review_view(row, now=None):
    now = utc(now or datetime.now(timezone.utc))
    age = max(0, (now-utc(row.last_observed_at)).total_seconds()/86400)
    return {"concept": row.concept_slug, "due_at": utc(row.due_at).isoformat(),
        "due": now >= utc(row.due_at), "interval_days": row.interval_days,
        "review_priority": min(1.0, age/max(1, row.interval_days)),
        "delayed_passes": row.delayed_passes, "lapses": row.lapses,
        "evidence_id": row.source_evidence_id, "policy_version": row.policy_version,
        "retention_status": "delayed_performance_observed" if row.delayed_passes else "not_yet_measured",
        "recall_probability": None, "calibration_status": "uncalibrated_policy"}
