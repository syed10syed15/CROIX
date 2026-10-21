"""Pure, replayable educational state. No LLM calls and no invented prior scores.

The estimate is weighted performance on observed probes, NOT a calibrated
probability that a learner has mastered a concept. Wilson bounds are conservative
engineering uncertainty bounds using fractional, discounted evidence counts.
"""
from __future__ import annotations

import math
from datetime import datetime, timezone

VERSION = "observed-performance-wilson-v2"
RECENCY_HALF_LIFE_DAYS = 30.0  # policy assumption; must be calibrated with learners


def utc(value):
    if isinstance(value, str): value = datetime.fromisoformat(value)
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def wilson(success, total):
    if total <= 0: return (0.0, 1.0)
    z = 1.959963984540054
    p = success / total
    denominator = 1 + z*z/total
    center = (p + z*z/(2*total)) / denominator
    margin = z * math.sqrt(p*(1-p)/total + z*z/(4*total*total)) / denominator
    return max(0.0, center-margin), min(1.0, center+margin)


def estimate(observations: list[dict], now: datetime) -> dict:
    now = utc(now)
    accepted = [o for o in observations if o.get("accepted") and o["signal"] in {"positive", "negative"}
                and utc(o["created_at"]) <= now and o.get("weight", 0) > 0]
    accepted.sort(key=lambda o: (utc(o["created_at"]), o["id"]))
    success = failure = assisted = 0.0
    days, items, families, ids = set(), set(), set(), []
    independent_passes = 0
    for o in accepted:
        age_days = max(0, (now-utc(o["created_at"])).total_seconds()/86400)
        weight = o["weight"] * 2**(-age_days/RECENCY_HALF_LIFE_DAYS)
        if o["signal"] == "positive": success += weight
        else: failure += weight
        assisted += weight * int(o.get("assistance", 0) > 0)
        ids.append(o["id"])
        days.add(utc(o["created_at"]).date().isoformat())
        items.add(o.get("item_key") or str(o["id"]))
        families.add(o.get("item_family") or o.get("item_key") or str(o["id"]))
        if o["signal"] == "positive" and o.get("assistance", 0) == 0:
            independent_passes += 1
    total = success + failure
    lower, upper = wilson(success, total)
    value = success / total if total > 1e-12 else None
    status = "unknown" if value is None else "uncertain"
    if value is not None and failure >= 1.5 and value < .5: status = "needs_practice"
    if value is not None and total >= 2.5 and independent_passes >= 3 and len(items) >= 3 and lower >= .4:
        status = "demonstrated"
    # This label concerns repeated observations only; retention is reported separately.
    if status == "demonstrated" and total >= 12 and lower >= .75 and len(days) >= 3 and len(families) >= 2:
        status = "consistent_performance"
    dimensions = {}
    for o in accepted:
        kind = o.get("evidence_kind", "procedural")
        summary = dimensions.setdefault(kind, {"positive":0,"negative":0,"evidence_ids":[]})
        summary[o["signal"]] += 1
        summary["evidence_ids"].append(o["id"])
    recent = accepted[-5:]
    recent_trend = "insufficient_observations"
    if len(recent)>=4:
        early = sum(o["signal"]=="positive" for o in recent[:2])/2
        late = sum(o["signal"]=="positive" for o in recent[-2:])/2
        recent_trend = "mixed_or_stable" if early==late else "recent_successes" if late>early else "recent_difficulty"
    return {
        "mastery": value, "estimate_kind": "weighted_observed_performance",
        "confidence": (1-(upper-lower)) if value is not None else 0.0,
        "interval": [lower, upper], "interval_kind": "Wilson_95_fractional_count_approximation",
        "effective_evidence": total, "evidence_count": len(accepted),
        "positive_count": sum(o["signal"] == "positive" for o in accepted),
        "negative_count": sum(o["signal"] == "negative" for o in accepted),
        "independent_passes": independent_passes, "distinct_items": len(items),
        "distinct_families": len(families), "distinct_days": len(days),
        "hint_dependency": assisted/total if total else None,
        "status": status, "evidence_ids": ids,
        "last_evidence_at": accepted[-1]["created_at"] if accepted else None,
        "as_of": now.isoformat(), "algorithm_version": VERSION,
        "calibrated_with_real_learners": False,
        "evidence_types": dimensions,
        "difficulty_levels_demonstrated": sorted({o["difficulty"] for o in accepted if o["signal"]=="positive" and "difficulty" in o}),
        "transfer_demonstrated": any(o.get("evidence_kind")=="transfer" and o["signal"]=="positive"
                                    and o.get("assistance",0)==0 for o in accepted),
        "recent_trend": recent_trend,
        "knowledge_status": "UNTESTED" if not accepted else "UNCERTAIN" if success and failure else "DEMONSTRATED_POSITIVE" if success else "DEMONSTRATED_NEGATIVE",
    }
