from __future__ import annotations

from dataclasses import dataclass

from ..ai.model_router import ModelTask, model_router
from ..config import settings
from ..knowledge import GRAPH, NAMES, explicit_target_change, normalize


@dataclass
class ModeIntent:
    mode: str
    confidence: float
    reason: str


@dataclass
class TargetIntent:
    target: str | None
    confidence: float
    explicit_change: bool = False
    reason: str = ""


MODE_PATTERNS = {
    "rescue": (
        "just give me the answer", "just answer", "urgent", "emergency", "rescue",
        "answer now", "quick answer", "i'm panicking", "im panicking", "help now",
    ),
    "exam": (
        "exam", "test tomorrow", "quiz", "revision", "revise", "marks", "score",
        "test today", "exam tomorrow", "minutes left", "hours left", "for my test",
    ),
    "curious": (
        "why", "deeply", "understand", "intuition", "how does", "curious",
        "teach me from", "conceptually", "what if",
    ),
}


def deterministic_mode(message: str) -> ModeIntent | None:
    text = (message or "").lower()
    hits = []
    for mode, patterns in MODE_PATTERNS.items():
        count = sum(1 for p in patterns if p in text)
        if count:
            confidence = min(.98, .82 + .06 * count)
            hits.append(ModeIntent(mode, confidence, f"matched {count} deterministic {mode} intent signal(s)"))
    if not hits:
        return None
    return max(hits, key=lambda x: x.confidence)


MODE_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "mode": {"type": "string", "enum": ["curious", "exam", "rescue"]},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "reason": {"type": "string"},
    },
    "required": ["mode", "confidence", "reason"],
}


async def classify_mode(message: str) -> ModeIntent:
    deterministic = deterministic_mode(message)
    if deterministic:
        return deterministic
    try:
        data, _, _ = await model_router.generate_structured(
            ModelTask.MODE_CLASSIFICATION,
            system_prompt=(
                "Classify the learner's desired tutoring mode. Curious means deep understanding/exploration; "
                "Exam means time-bounded exam preparation; Rescue means immediate direct help. Return JSON only."
            ),
            user_prompt=f"Learner message: {message}",
            schema=MODE_SCHEMA,
            schema_name="xeno_mode_intent",
        )
        return ModeIntent(str(data["mode"]), float(data["confidence"]), str(data["reason"]))
    except Exception:
        # Safe default: Curious is pedagogically conservative and avoids emergency assumptions.
        return ModeIntent("curious", .55, "defaulted after ambiguous/failed classification")


TARGET_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "target": {"type": ["string", "null"]},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "explicit_change": {"type": "boolean"},
        "reason": {"type": "string"},
    },
    "required": ["target", "confidence", "explicit_change", "reason"],
}


async def detect_target(message: str) -> TargetIntent:
    from ..learner.demonstrations import inferred_target
    structured_math = inferred_target(message)
    local = normalize(message)
    if structured_math and (not local or local in {"multiplication", "algebraic-expressions", "arithmetic"}):
        return TargetIntent(structured_math, .92, explicit_target_change(message), "recognized bounded mathematical structure in the goal request")
    if local:
        return TargetIntent(local, .96, explicit_target_change(message), "matched Xeno math graph alias")
    try:
        allowed = ", ".join(GRAPH.keys())
        data, _, _ = await model_router.generate_structured(
            ModelTask.TARGET_EXTRACTION,
            system_prompt=(
                "Identify the learner's intended mathematics target. Choose only from supplied Xeno skill slugs. "
                "A diagnostic answer about a prerequisite is not automatically a new target. Return null if truly ambiguous."
            ),
            user_prompt=f"Allowed skills: {allowed}\nLearner message: {message}",
            schema=TARGET_SCHEMA,
            schema_name="xeno_target_intent",
        )
        target = data.get("target")
        if target not in GRAPH:
            target = None
        return TargetIntent(target, float(data.get("confidence", .0)), bool(data.get("explicit_change")), str(data.get("reason", "")))
    except Exception:
        return TargetIntent(None, .0, explicit_target_change(message), "target extraction failed")
