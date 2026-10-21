import json
from typing import AsyncIterator

from .base import Generation, LLMProvider


def _default_for_schema(schema: dict):
    t = schema.get("type")
    if isinstance(t, list):
        if "null" in t:
            return None
        t = t[0] if t else None
    if "enum" in schema:
        return schema["enum"][0]
    if t == "object":
        props = schema.get("properties", {})
        return {k: _default_for_schema(v) for k, v in props.items() if k in schema.get("required", props.keys())}
    if t == "array":
        return []
    if t == "boolean":
        return False
    if t == "number":
        return float(schema.get("minimum", 0.5))
    if t == "integer":
        return int(schema.get("minimum", 0))
    return ""


class MockProvider(LLMProvider):
    async def generate_text(self, *, system_prompt: str, user_prompt: str, model: str | None = None, safety_identifier: str | None = None) -> Generation:
        system = system_prompt.lower()
        if "curiousengine" in system:
            text = "Let's examine the idea rather than jump to the answer. What relationship do you notice in the smallest example?"
        elif "examengine" in system:
            text = "Exam shortcut: use the minimum reliable method for this pattern, apply it once, and keep the key rule visible."
        elif "rescueengine" in system:
            text = "Immediate help: focus on the exact operation in front of you, compute it directly, then use the result to continue."
        else:
            text = "Xeno mock mode is active. The local learner model and state machine are working; configure Groq/Gemini for richer generation."
        return Generation(text=text, provider="mock", model="mock")

    async def generate_structured(self, *, system_prompt: str, user_prompt: str, schema: dict, schema_name: str, model: str | None = None, safety_identifier: str | None = None):
        data = _default_for_schema(schema)
        # Useful conservative defaults for common Xeno schemas.
        if schema_name == "xeno_evidence":
            data.update({"target_concept": None, "signals": [], "needs_diagnostic": True, "confidence": .4, "user_still_confused": False})
        elif schema_name == "xeno_mode_intent":
            data.update({"mode": "curious", "confidence": .55, "reason": "mock fallback"})
        elif schema_name == "xeno_target_intent":
            data.update({"target": None, "confidence": .0, "explicit_change": False, "reason": "mock fallback"})
        elif schema_name == "xeno_diagnostic_evaluation":
            data.update({"passed": False, "score": .45, "confidence": .35, "misconception_code": None, "misconception_category": "none", "feedback": "mock conservative result"})
        elif schema_name == "xeno_teaching_content":
            response = await self.generate_text(system_prompt=system_prompt,user_prompt=user_prompt)
            data.update(explanation=response.text,worked_steps=[],question="Show one concrete mathematical step you would like to check.")
        return data, Generation(text=json.dumps(data), provider="mock", model="mock")

    async def stream_text(self, *, system_prompt: str, user_prompt: str, model: str | None = None, safety_identifier: str | None = None) -> AsyncIterator[str]:
        text = (await self.generate_text(system_prompt=system_prompt, user_prompt=user_prompt)).text
        for word in text.split(" "):
            yield word + " "

    async def generate_multimodal(self, *, prompt: str, data_bytes: bytes, mime_type: str, model: str | None = None) -> Generation:
        text = f"[mock multimodal normalization] mime={mime_type}; bytes={len(data_bytes)}. No real content was interpreted in mock mode."
        return Generation(text=text, provider="mock", model="mock-multimodal")
