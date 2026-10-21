"""Persist and optionally log turn metadata; exclude learner text and credentials."""
import json
import logging
from ..config import settings
from ..models import LearningDecision

logger = logging.getLogger("xeno.turn")


def record_turn(db, prepared, generation, latency_ms):
    metadata = prepared.plan.metadata
    route = getattr(generation,"route_trace",[])
    verification = metadata.get("verification")
    summary = ({k:v for k,v in verification.items() if k in {"verified","method","scope"}}
               if isinstance(verification, dict) else {"scope":"curated_or_unavailable"})
    report = {"mode":prepared.conv.mode,"target_concept":prepared.conv.target_concept,
        "focus_concept":metadata.get("planner",{}).get("focus_concept"),
        "possible_prerequisite_gap":metadata.get("planner",{}).get("possible_prerequisite_gap"),
        "selected_action":metadata.get("selected_action",prepared.plan.intervention_type),
        "delivered_action":metadata.get("delivered_action",metadata.get("selected_action")),
        "evidence_used":metadata.get("evidence_ids",[]),"new_evidence_ids":metadata.get("new_evidence_ids",[]),
        "provider":getattr(generation,"provider","authored"),"model":getattr(generation,"model",None),
        "fallback_used":any(r.get("status")=="failed" for r in route),
        "route_trace":route,"verification":metadata.get("verification"),
        "verification_summary":summary,
        "latency_ms":round(latency_ms,1),"planner_confidence":metadata.get("planner_confidence"),
        "confidence_kind":"rule_coverage_not_calibrated_probability"}
    row = db.get(LearningDecision,metadata["decision_id"]) if metadata.get("decision_id") else None
    if row:
        trace = json.loads(row.trace_json);trace["execution"]=report;row.trace_json=json.dumps(trace,default=str)
    if settings.app_env in {"development","test"}:
        metadata["debug"] = report
        # Log no user IDs, source text, passwords, keys, tokens, expected answers or hidden reasoning.
        logger.info(json.dumps({"event":"xeno_turn",**{k:v for k,v in report.items() if k not in {"route_trace","verification"}}}))
    return report
