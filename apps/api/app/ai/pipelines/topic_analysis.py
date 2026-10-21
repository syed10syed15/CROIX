from __future__ import annotations

from ...knowledge import GRAPH, NAMES, ancestors
from ..model_router import ModelTask, model_router


SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "target": {"type": "string"},
        "explanation": {"type": "string"},
        "probable_gaps": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "concept": {"type": "string"},
                    "reason": {"type": "string"},
                    "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                },
                "required": ["concept", "reason", "confidence"],
            },
        },
        "foundational_concepts": {"type": "array", "items": {"type": "string"}},
        "common_misconceptions": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["target", "explanation", "probable_gaps", "foundational_concepts", "common_misconceptions"],
}


async def analyze_topic(target: str, mastery: dict[str, float | None], confidence: dict[str, float]) -> dict:
    """Reasoning-model curriculum analysis; Xeno validates every returned slug."""
    if target not in GRAPH:
        return {"target": target, "explanation": "", "probable_gaps": [], "foundational_concepts": [], "common_misconceptions": []}
    allowed = [target] + ancestors(target)
    state = [
        {"concept": c, "mastery": round(mastery[c], 2) if mastery.get(c) is not None else None,
         "confidence": round(confidence.get(c, 0), 2)}
        for c in allowed[:30]
    ]
    try:
        data, _, _ = await model_router.generate_structured(
            ModelTask.TOPIC_DECOMPOSITION,
            system_prompt=(
                "You are Xeno Math's curriculum reasoning component. Analyze the target into causally relevant prerequisite skills, "
                "probable gap hypotheses, foundational concepts, and common misconceptions. Do not teach the learner. "
                "Use only the allowed Xeno slugs. Prefer close/high-impact prerequisites rather than unnecessarily basic concepts."
            ),
            user_prompt=f"Target: {target} ({NAMES.get(target, target)})\nAllowed slugs: {', '.join(allowed)}\nLearner state: {state}",
            schema=SCHEMA,
            schema_name="xeno_topic_decomposition",
        )
    except Exception:
        return {"target": target, "explanation": "", "probable_gaps": [], "foundational_concepts": [], "common_misconceptions": []}

    valid = set(allowed)
    data["target"] = target
    data["probable_gaps"] = [x for x in data.get("probable_gaps", []) if x.get("concept") in valid]
    data["foundational_concepts"] = [x for x in data.get("foundational_concepts", []) if x in valid]
    return data
