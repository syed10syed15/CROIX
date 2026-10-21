"""Optional bounded model ranking of already-safe candidates in ambiguous cases."""
import asyncio
import json
from ..ai.model_router import ModelTask, model_router
from ..config import settings
from .contracts import Action


async def advise(decision, inputs):
    if not settings.planner_advisor_enabled or settings.llm_provider=="mock" or decision.confidence>=.8:
        return decision, {"used":False,"reason":"deterministic decision sufficient"}
    maximum=max(c.utility for c in decision.candidate_actions)
    candidates=[c for c in decision.candidate_actions if c.utility>=maximum-12 and c.concept==decision.focus_concept]
    if len(candidates)<2 or not decision.evidence_ids:
        return decision,{"used":False,"reason":"insufficient competing safe alternatives"}
    schema={"type":"object","additionalProperties":False,"properties":{
        "candidate_index":{"type":"integer","minimum":0,"maximum":len(candidates)-1}},"required":["candidate_index"]}
    try:
        data,generation,_=await asyncio.wait_for(model_router.generate_structured(ModelTask.PEDAGOGICAL_PLANNING,
            system_prompt="Rank the supplied pedagogical alternatives using demonstrated evidence, uncertainty and session constraints. Choose only an index. Do not write learner state or private reasoning.",
            user_prompt=json.dumps({"candidates":[c.model_dump(mode="json") for c in candidates],"evidence_state":inputs['learner_states'],
                "context":inputs['reported_context'],"recent_actions":inputs['recent_actions'],"resources":inputs['resources']}),
            schema=schema,schema_name="xeno_bounded_planner_advice"),timeout=settings.planner_advisor_timeout_seconds)
        index=data['candidate_index']
        if type(index) is not int or not 0<=index<len(candidates):raise ValueError('Invalid candidate index')
        candidate=candidates[index]
        # The model selects an approved candidate. Rationale stays server-authored.
        payload=decision.model_dump()
        payload.update(selected_action=candidate.action,reason=candidate.reason,
            verification_required=candidate.action not in {
                Action.REPORT_PROGRESS, Action.SUMMARIZE, Action.ASK_CLARIFICATION,
                Action.ASK_FOR_EXPLANATION, Action.ASK_CONCEPTUAL_QUESTION})
        revised=type(decision).model_validate(payload)
        return revised,{"used":True,"provider":generation.provider,"model":generation.model,"candidate_index":index,
            "route_trace":generation.route_trace,"input_tokens":generation.input_tokens,"output_tokens":generation.output_tokens,
            "authority":"candidate_ranking_only"}
    except (RuntimeError, ValueError, TimeoutError, KeyError, TypeError) as exc:
        return decision,{"used":False,"reason":"advisor unavailable; keep deterministic selection","error_type":type(exc).__name__}
