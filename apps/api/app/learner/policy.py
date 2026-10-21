"""Explainable rule policy. Priority numbers are utilities, not probabilities."""
from datetime import datetime, timezone
import json

from ..knowledge import GRAPH, NAMES, ancestors, prerequisite_path, CURRICULUM_VERSION
from ..models import LearningDecision, MisconceptionProfile, ReviewSchedule
from .evidence_engine import learner_states
from .retention import review_view

VERSION = "pedagogy-evidence-first-v1"
DEMONSTRATED = {"demonstrated", "consistent_performance"}


def recommendations(db, user_id, target=None, now=None):
    now = now or datetime.now(timezone.utc)
    states = learner_states(db, user_id, now)
    relevant = set([target]+ancestors(target)) if target in GRAPH else set(GRAPH)
    if target in GRAPH and states[target]["status"] in DEMONSTRATED:
        relevant.update(c for c, prerequisites in GRAPH.items() if target in prerequisites and all(states[p]["status"] in DEMONSTRATED for p in prerequisites))
    reviews = {r.concept_slug: review_view(r, now) for r in db.query(ReviewSchedule).filter_by(user_id=user_id)}
    supported_patterns = {r.concept_slug for r in db.query(MisconceptionProfile).filter(
        MisconceptionProfile.user_id == user_id, MisconceptionProfile.status == "supported")}
    choices = []
    for concept in sorted(relevant):
        state = states[concept]
        path = prerequisite_path(target, concept) if target else [concept]
        distance = len(path)-1
        review = reviews.get(concept)
        if review and review["due"]:
            action, priority, reason = "spaced_review", 6.0, "A review is due after recorded practice; check retention without assistance."
        elif concept in supported_patterns:
            action, priority, reason = "targeted_repair", 5.0, "A specific error pattern recurred on distinct items."
        elif state["negative_count"] and state["status"] not in DEMONSTRATED:
            action, priority, reason = "diagnostic", 4.0, "Verified errors warrant a focused check; prerequisite causality remains a hypothesis."
        elif target in GRAPH and target in GRAPH[concept] and states[target]["status"] in DEMONSTRATED:
            action, priority, reason = "diagnostic", 3.5, "The current goal and prerequisites have demonstrated performance; assess a connected next concept."
        elif concept == target:
            action, priority = "transfer_check" if state["status"] in DEMONSTRATED else "diagnostic", 3.0
            reason = "Check the target directly on a new item before inferring a prerequisite weakness."
        else:
            parents_ready = all(states[p]["status"] in DEMONSTRATED for p in GRAPH[concept])
            action, priority = "diagnostic", 2.0 if parents_ready else 1.0
            reason = "Prerequisites have demonstrated performance; assess this next concept." if parents_ready else "No verified weakness; this is an unobserved prerequisite candidate."
        choices.append({"concept": concept, "name": NAMES[concept], "action": action,
            "priority": priority-0.05*max(0, distance), "reason": reason,
            "evidence_ids": state["evidence_ids"], "prerequisite_path": path,
            "status": state["status"], "mastery": state["mastery"],
            "interval": state["interval"], "review": review,
            "unverified_prerequisites": [p for p in GRAPH[concept] if states[p]["status"] not in DEMONSTRATED],
            "causal_status": "hypothesis" if state["negative_count"] else "not_established"})
    choices.sort(key=lambda c: (-c["priority"], c["concept"]))
    return choices


def record_decision(db, user_id, conv, message, plan, route_reason, now=None):
    now = now or datetime.now(timezone.utc)
    choices = recommendations(db, user_id, conv.target_concept, now)
    concept = conv.active_concept or conv.root_gap or conv.target_concept
    states = learner_states(db, user_id, now)
    relevant = set([conv.target_concept]+ancestors(conv.target_concept)) if conv.target_concept else set()
    if concept: relevant.add(concept)
    planner = plan.metadata.get("planner")
    trace = {
        "trigger_message_id": message.id, "as_of": now.isoformat(),
        "mode": conv.mode, "phase": plan.phase, "action": planner["selected_action"] if planner else plan.intervention_type,
        "reason": plan.metadata.get("decision_reason") or route_reason or "Preserve requested mode and advance the saved teaching phase.",
        "evidence_ids": planner["evidence_ids"] if planner else sorted({i for c in relevant if c in states for i in states[c]["evidence_ids"]}),
        "inputs": {c: {k: states[c][k] for k in ("mastery", "confidence", "interval", "status", "evidence_ids")} for c in sorted(relevant) if c in states},
        "alternatives": planner["candidate_actions"] if planner else choices[:5], "selected_concept": planner["focus_concept"] if planner else concept,
        "target_concept": conv.target_concept, "planner": planner,
        "planner_inputs": plan.metadata.get("planner_inputs"),
        "policy_version": planner["version"] if planner else VERSION, "graph_version": CURRICULUM_VERSION,
        "phase_metadata": dict(plan.metadata), "optimality_validated": False,
        "limitation": "Transparent rule policy; optimal teaching actions require real-learner comparative evaluation.",
    }
    row = LearningDecision(user_id=user_id, conversation_id=conv.id, message_id=message.id,
        action=trace["action"], concept_slug=trace["selected_concept"], policy_version=planner["version"] if planner else VERSION,
        graph_version=CURRICULUM_VERSION, trace_json=json.dumps(trace, default=str), created_at=now)
    db.add(row); db.flush()
    plan.metadata.update(decision_id=row.id, decision_reason=trace["reason"], evidence_ids=trace["evidence_ids"],
                         policy_version=trace["policy_version"], graph_version=CURRICULUM_VERSION)
    return row
