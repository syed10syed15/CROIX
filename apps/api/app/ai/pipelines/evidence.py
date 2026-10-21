from __future__ import annotations

from pydantic import ValidationError

from ...knowledge import GRAPH, normalize, ancestors
from ...schemas import EvidenceExtraction
from ..model_router import ModelTask, model_router


SYSTEM = """You are Xeno Math's evidence extraction worker. Do not teach.
Analyze the newest learner message in context. Map evidence only to supplied concept slugs. Include an EXACT quote from the NEWEST learner message and a short evidence justification; never quote the tutor or prior turns.
A positive signal means demonstrated understanding; negative means demonstrated confusion/error; neutral means insufficient evidence.
Self-reports such as 'I know fractions' are weak evidence unless the learner demonstrates the skill.
A diagnostic answer is evidence about the active diagnostic concept, not automatically a new learning target.
Only mark user_still_confused true when the learner explicitly remains confused, fails an active task, or asks for the same explanation again.
Be conservative and never invent mastery percentages."""

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "target_concept": {"type": ["string", "null"]},
        "signals": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "concept_slug": {"type": "string"},
                    "quote": {"type": "string", "maxLength": 1000},
                    "reason": {"type": "string", "maxLength": 600},
                    "signal": {"type": "string", "enum": ["positive", "negative", "neutral"]},
                    "strength": {"type": "number", "minimum": 0, "maximum": 1},
                    "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                    "misconception": {"type": ["string", "null"]},
                    "misconception_code": {"type": ["string", "null"]},
                    "misconception_category": {
                        "type": "string",
                        "enum": ["procedural_error", "conceptual_misunderstanding", "notation_confusion", "transfer_failure", "none"],
                    },
                },
                "required": ["quote", "reason", "concept_slug", "signal", "strength", "confidence", "misconception", "misconception_code", "misconception_category"],
            },
        },
        "needs_diagnostic": {"type": "boolean"},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "user_still_confused": {"type": "boolean"},
    },
    "required": ["target_concept", "signals", "needs_diagnostic", "confidence", "user_still_confused"],
}


async def extract(
    message: str,
    *,
    active_concept: str | None = None,
    target_concept: str | None = None,
    history: str = "",
) -> tuple[EvidenceExtraction, object | None]:
    try:
        data, generation, _ = await model_router.generate_structured(
            ModelTask.EVIDENCE_EXTRACTION,
            system_prompt=SYSTEM,
            user_prompt=(
                f"Allowed concept slugs: {', '.join(GRAPH.keys())}\n"
                f"Original learning target: {target_concept or 'unresolved'}\n"
                f"Active diagnostic/repair concept: {active_concept or 'none'}\n"
                f"Recent conversation:\n{history or 'none'}\n"
                f"Newest learner message: {message}"
            ),
            schema=SCHEMA,
            schema_name="xeno_evidence",
        )
        parsed = EvidenceExtraction.model_validate(data)
        if parsed.target_concept not in GRAPH:
            parsed.target_concept = normalize(message)
        allowed = set([active_concept, target_concept]) | set(ancestors(target_concept))
        parsed.signals = [s for s in parsed.signals if s.concept_slug in GRAPH and s.concept_slug in allowed
                          and s.quote and s.quote in message][:10]
        return parsed, generation
    except (ValidationError, ValueError, RuntimeError, KeyError):
        # Conservative local fallback: only infer target aliases; do not invent evidence.
        return EvidenceExtraction(
            target_concept=normalize(message),
            signals=[],
            needs_diagnostic=True,
            confidence=.25,
            user_still_confused=any(p in message.lower() for p in ("still don't", "still dont", "don't understand", "dont understand", "confused")),
        ), None
