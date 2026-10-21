from __future__ import annotations

import asyncio
import json
import time
from jsonschema import Draft202012Validator, ValidationError
from dataclasses import dataclass
from enum import Enum
from typing import AsyncIterator

from .providers.base import Generation, LLMProvider
from .providers.gemini import GeminiProvider
from .providers.groq import GroqProvider
from .providers.mock import MockProvider
from .providers.openai import OpenAIProvider
from .providers.xeno_local import XenoLocalProvider
from ..config import settings
from ..services.inference_context import current_inference, release_for_inference, effective_mode
from .model_registry import local_model_eligible


class ModelTask(str, Enum):
    PEDAGOGICAL_CONTENT = "pedagogical_content"
    PEDAGOGICAL_PLANNING = "pedagogical_planning"
    MODE_CLASSIFICATION = "mode_classification"
    TARGET_EXTRACTION = "target_extraction"
    EVIDENCE_EXTRACTION = "evidence_extraction"
    TOPIC_DECOMPOSITION = "topic_decomposition"
    GAP_ANALYSIS = "gap_analysis"
    DIAGNOSTIC_EVALUATION = "diagnostic_evaluation"
    DIAGNOSTIC_GENERATION = "diagnostic_generation"
    SOCRATIC_STRATEGY = "socratic_strategy"
    INSTRUCTION = "instruction"
    EXAM_REPAIR = "exam_repair"
    DIRECT_ANSWER = "direct_answer"
    REPORT = "report"
    BATCH = "batch"
    MULTIMODAL = "multimodal"


@dataclass(frozen=True)
class RouteDecision:
    task: ModelTask
    provider: str
    model: str
    reason: str


@dataclass(frozen=True)
class TaskProfile:
    complexity: str
    latency_priority: str
    structured: bool
    multimodal: bool = False
    cost_sensitivity: str = "medium"


class ModelRouter:
    """Central policy for model selection and graceful degradation.

    Policy:
    - GPT-OSS 120B: complex reasoning, pedagogy, gap strategy, direct tutoring.
    - Qwen 3.8 27B: schema-constrained evidence/classification/batch work.
    - Gemini 3.8 Flash: multimodal first; fallback when Groq is unavailable.
    """

    STRUCTURED_TASKS = {
        ModelTask.MODE_CLASSIFICATION,
        ModelTask.TARGET_EXTRACTION,
        ModelTask.EVIDENCE_EXTRACTION,
        ModelTask.DIAGNOSTIC_EVALUATION,
        ModelTask.DIAGNOSTIC_GENERATION,
        ModelTask.BATCH,
    }
    REASONING_TASKS = {
        ModelTask.TOPIC_DECOMPOSITION,
        ModelTask.GAP_ANALYSIS,
        ModelTask.SOCRATIC_STRATEGY,
        ModelTask.INSTRUCTION,
        ModelTask.EXAM_REPAIR,
        ModelTask.DIRECT_ANSWER,
        ModelTask.REPORT,
    }

    # Explicit task profiles make routing explainable and testable. The current
    # provider mix is intentionally simple: schema-heavy/high-throughput work goes
    # to Qwen; open-ended/high-complexity pedagogy goes to GPT-OSS; multimodal
    # normalization goes to Gemini. Fallback order is handled below.
    TASK_PROFILES = {
        ModelTask.PEDAGOGICAL_CONTENT: TaskProfile("high", "medium", True, cost_sensitivity="medium"),
        ModelTask.PEDAGOGICAL_PLANNING: TaskProfile("high", "medium", True, cost_sensitivity="medium"),
        ModelTask.MODE_CLASSIFICATION: TaskProfile("low", "high", True, cost_sensitivity="high"),
        ModelTask.TARGET_EXTRACTION: TaskProfile("low", "high", True, cost_sensitivity="high"),
        ModelTask.EVIDENCE_EXTRACTION: TaskProfile("medium", "high", True, cost_sensitivity="high"),
        ModelTask.TOPIC_DECOMPOSITION: TaskProfile("high", "medium", False, cost_sensitivity="medium"),
        ModelTask.GAP_ANALYSIS: TaskProfile("high", "medium", False, cost_sensitivity="medium"),
        ModelTask.DIAGNOSTIC_EVALUATION: TaskProfile("medium", "high", True, cost_sensitivity="high"),
        ModelTask.DIAGNOSTIC_GENERATION: TaskProfile("medium", "high", True, cost_sensitivity="high"),
        ModelTask.SOCRATIC_STRATEGY: TaskProfile("high", "medium", False, cost_sensitivity="medium"),
        ModelTask.INSTRUCTION: TaskProfile("high", "medium", False, cost_sensitivity="medium"),
        ModelTask.EXAM_REPAIR: TaskProfile("high", "high", False, cost_sensitivity="medium"),
        ModelTask.DIRECT_ANSWER: TaskProfile("high", "high", False, cost_sensitivity="medium"),
        ModelTask.REPORT: TaskProfile("medium", "low", False, cost_sensitivity="high"),
        ModelTask.BATCH: TaskProfile("medium", "low", True, cost_sensitivity="high"),
        ModelTask.MULTIMODAL: TaskProfile("medium", "medium", False, multimodal=True, cost_sensitivity="medium"),
    }

    async def _local_generation(self, system_prompt, user_prompt, offline_mode=None):
        mode = effective_mode(offline_mode)
        if settings.llm_provider == "mock":
            return None
        if mode not in {"only", "prefer"}:
            return None
        from .provider_mesh import provider_mesh
        errors, attempts = [], []
        result = await provider_mesh._try_local_text(system_prompt=system_prompt, user_prompt=user_prompt, attempts=attempts, errors=errors)
        if result is None and mode == "only":
            raise RuntimeError("Local model unavailable: " + " | ".join(errors))
        return result

    def profile(self, task: ModelTask) -> TaskProfile:
        return self.TASK_PROFILES[task]

    def _providers(self) -> dict[str, LLMProvider]:
        result: dict[str, LLMProvider] = {}
        if settings.llm_provider == "mock":
            return {"mock": MockProvider()}
        if settings.xeno_local_enabled and settings.xeno_local_base_url and local_model_eligible():
            result["xeno_local"] = XenoLocalProvider()
        if settings.groq_api_key:
            result["groq"] = GroqProvider()
        if settings.gemini_api_key:
            result["gemini"] = GeminiProvider()
        if settings.openai_api_key:
            result["openai"] = OpenAIProvider()
        if not result and settings.llm_provider == "mock":
            result["mock"] = MockProvider()
        return result

    def route(self, task: ModelTask) -> list[RouteDecision]:
        providers = self._providers()
        profile = self.profile(task)
        if "mock" in providers and len(providers) == 1:
            return [RouteDecision(task, "mock", "mock", "No external provider configured")]

        decisions: list[RouteDecision] = []
        profile_reason = (
            f"complexity={profile.complexity}, latency={profile.latency_priority}, "
            f"structured={profile.structured}, cost_sensitivity={profile.cost_sensitivity}"
        )

        if profile.multimodal:
            if "gemini" in providers:
                decisions.append(RouteDecision(
                    task, "gemini", settings.gemini_multimodal_model,
                    f"Gemini multimodal normalization; {profile_reason}",
                ))
            return decisions

        if profile.structured:
            if settings.llm_provider == "xeno_local" and "xeno_local" in providers:
                decisions.append(RouteDecision(task, "xeno_local", settings.xeno_local_model, f"Explicit Xeno local model selection; {profile_reason}"))
            if "groq" in providers:
                decisions.append(RouteDecision(
                    task, "groq", settings.groq_reasoning_model if task in {ModelTask.PEDAGOGICAL_CONTENT,ModelTask.PEDAGOGICAL_PLANNING} else settings.groq_structured_model,
                    f"Reasoning model for pedagogical content; structured model for extraction; {profile_reason}",
                ))
                decisions.append(RouteDecision(
                    task, "groq", settings.groq_reasoning_model,
                    f"GPT-OSS strict-structure fallback; {profile_reason}",
                ))
            if "gemini" in providers:
                decisions.append(RouteDecision(
                    task, "gemini", settings.gemini_classifier_model,
                    f"Cross-provider structured fallback; {profile_reason}",
                ))
        else:
            if settings.llm_provider == "xeno_local" and "xeno_local" in providers:
                decisions.append(RouteDecision(task, "xeno_local", settings.xeno_local_model, f"Explicit Xeno local model selection; {profile_reason}"))
            if "groq" in providers:
                decisions.append(RouteDecision(
                    task, "groq", settings.groq_reasoning_model,
                    f"GPT-OSS selected for open-ended reasoning/pedagogy; {profile_reason}",
                ))
            if "gemini" in providers:
                decisions.append(RouteDecision(
                    task, "gemini", settings.gemini_chat_model,
                    f"Cross-provider reasoning fallback; {profile_reason}",
                ))

        if "openai" in providers:
            model = settings.openai_classifier_model if profile.structured else settings.openai_chat_model
            decisions.append(RouteDecision(task, "openai", model, f"Optional compatibility fallback; {profile_reason}"))
        if settings.llm_provider in {"openai", "gemini", "groq", "xeno_local"}:
            primary = settings.llm_provider
            decisions.sort(key=lambda d: d.provider != primary)
        # Remove identical provider/model retries; adapters already perform bounded transient retries.
        seen = set()
        return [d for d in decisions if (d.provider,d.model) not in seen and not seen.add((d.provider,d.model))]

    def _provider(self, name: str) -> LLMProvider:
        return self._providers()[name]

    async def generate_text(self, task: ModelTask, *, system_prompt: str, user_prompt: str, safety_identifier: str | None = None, offline_mode: str | None = None) -> tuple[Generation, RouteDecision]:
        release_for_inference()
        local = await self._local_generation(system_prompt, user_prompt, offline_mode)
        if local is not None:
            return local, RouteDecision(task, local.provider, local.model, "local policy")
        errors: list[str] = []
        attempts = []
        deadline = time.monotonic() + settings.model_route_timeout_seconds
        for decision in self.route(task):
            if time.monotonic() >= deadline: break
            try:
                generation = await asyncio.wait_for(self._provider(decision.provider).generate_text(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    model=None if decision.provider == "mock" else decision.model,
                    safety_identifier=safety_identifier,
                ), timeout=min(settings.model_call_timeout_seconds, max(.01, deadline-time.monotonic())))
                if not generation.text.strip() or len(generation.text) > 20000:
                    raise ValueError("Invalid text response size")
                generation.route_trace = attempts + [{"provider": decision.provider, "model": decision.model, "status": "success", "reason": decision.reason}]
                return generation, decision
            except Exception as exc:  # route-level graceful degradation
                errors.append(f"{decision.provider}/{decision.model}: {type(exc).__name__}")
                if "attempts" in locals(): attempts.append({"provider": decision.provider, "model": decision.model, "status": "failed", "error_type": type(exc).__name__})
        if effective_mode(offline_mode) == "auto":
            local = await self._local_generation(system_prompt, user_prompt, "prefer")
            if local is not None:
                return local, RouteDecision(task, local.provider, local.model, "local fallback")
        raise RuntimeError("All routed models failed: " + " | ".join(errors))

    async def generate_demo_direct_text(self, *, system_prompt: str, user_prompt: str, safety_identifier: str | None = None) -> tuple[Generation, RouteDecision]:
        """Demo-only direct generation restricted to Groq -> Gemini.

        Deliberately ignores OpenAI/Xeno-local even when configured so the demo
        switch has a simple, auditable provider contract. No planner output is
        used to author or rewrite the learner-facing response.
        """
        release_for_inference()
        local = await self._local_generation(system_prompt, user_prompt)
        if local is not None:
            return local, RouteDecision(ModelTask.DIRECT_ANSWER, local.provider, local.model, "local policy")
        decisions = [d for d in self.route(ModelTask.DIRECT_ANSWER) if d.provider in {"groq", "gemini"}]
        # Force Groq first and Gemini second regardless of an explicit provider preference.
        decisions.sort(key=lambda d: 0 if d.provider == "groq" else 1)
        if not decisions:
            raise RuntimeError("Demo direct mode requires GROQ_API_KEY or GEMINI_API_KEY")
        errors: list[str] = []
        attempts = []
        deadline = time.monotonic() + settings.model_route_timeout_seconds
        for decision in decisions:
            if time.monotonic() >= deadline:
                break
            try:
                generation = await asyncio.wait_for(
                    self._provider(decision.provider).generate_text(
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        model=decision.model,
                        safety_identifier=safety_identifier,
                    ),
                    timeout=min(settings.model_call_timeout_seconds, max(.01, deadline-time.monotonic())),
                )
                generation.route_trace = attempts + [{"provider": decision.provider, "model": decision.model, "status": "success", "reason": "demo_direct"}]
                return generation, decision
            except Exception as exc:
                errors.append(f"{decision.provider}/{decision.model}: {type(exc).__name__}")
                attempts.append({"provider": decision.provider, "model": decision.model, "status": "failed", "error_type": type(exc).__name__})
        raise RuntimeError("All demo direct models failed: " + " | ".join(errors))


    async def generate_structured(self, task: ModelTask, *, system_prompt: str, user_prompt: str, schema: dict, schema_name: str, safety_identifier: str | None = None, offline_mode: str | None = None) -> tuple[dict, Generation, RouteDecision]:
        release_for_inference()
        errors: list[str] = []
        attempts = []
        local = await self._local_generation(system_prompt + "\nReturn only a JSON object matching this schema: " + json.dumps(schema), user_prompt, offline_mode)
        if local is not None:
            from .json_response import parse_structured_json
            try:
                data = parse_structured_json(local.text)
                Draft202012Validator(schema).validate(data)
                return data, local, RouteDecision(task, local.provider, local.model, "local structured policy")
            except (ValueError, RuntimeError, ValidationError) as exc:
                if effective_mode(offline_mode) == 'only':
                    raise RuntimeError('The local model returned invalid structured output; no cloud route was used') from exc
                errors.append(f'{local.provider}/{local.model}: {type(exc).__name__}')
                attempts.append({'provider':local.provider,'model':local.model,'status':'failed','error_type':type(exc).__name__})
        deadline = time.monotonic() + settings.model_route_timeout_seconds
        for decision in self.route(task):
            if time.monotonic() >= deadline: break
            try:
                data, generation = await asyncio.wait_for(self._provider(decision.provider).generate_structured(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    schema=schema,
                    schema_name=schema_name,
                    model=None if decision.provider == "mock" else decision.model,
                    safety_identifier=safety_identifier,
                ), timeout=min(settings.model_call_timeout_seconds, max(.01, deadline-time.monotonic())))
                if len(json.dumps(data, allow_nan=False)) > 32000: raise ValueError("Structured output too large")
                Draft202012Validator(schema).validate(data)
                generation.route_trace = attempts + [{"provider": decision.provider, "model": decision.model, "status": "success", "reason": decision.reason}]
                return data, generation, decision
            except Exception as exc:
                errors.append(f"{decision.provider}/{decision.model}: {type(exc).__name__}")
                if "attempts" in locals(): attempts.append({"provider": decision.provider, "model": decision.model, "status": "failed", "error_type": type(exc).__name__})
        if effective_mode(offline_mode) == "auto":
            local = await self._local_generation(system_prompt + "\nReturn only JSON matching: " + json.dumps(schema), user_prompt, "prefer")
            if local is not None:
                from .json_response import parse_structured_json
                data = parse_structured_json(local.text)
                Draft202012Validator(schema).validate(data)
                return data, local, RouteDecision(task, local.provider, local.model, "local structured fallback")
        raise RuntimeError("All routed structured models failed: " + " | ".join(errors))

    async def stream_text(self, task: ModelTask, *, system_prompt: str, user_prompt: str, safety_identifier: str | None = None) -> AsyncIterator[str]:
        release_for_inference()
        local = await self._local_generation(system_prompt, user_prompt)
        if local is not None:
            yield local.text
            return
        decisions = self.route(task)
        if not decisions:
            raise RuntimeError(f"No model route available for {task.value}")
        # Streaming cannot safely fail over after bytes have been emitted. Probe routes in order;
        # if a provider fails before yielding, move to the next provider.
        errors: list[str] = []
        for decision in decisions:
            emitted = False
            try:
                async with asyncio.timeout(settings.model_route_timeout_seconds):
                    async for chunk in self._provider(decision.provider).stream_text(
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        model=None if decision.provider == "mock" else decision.model,
                        safety_identifier=safety_identifier,
                    ):
                        emitted = True
                        yield chunk
                return
            except Exception as exc:
                if emitted:
                    raise
                errors.append(f"{decision.provider}/{decision.model}: {type(exc).__name__}")
                if "attempts" in locals(): attempts.append({"provider": decision.provider, "model": decision.model, "status": "failed", "error_type": type(exc).__name__})
        raise RuntimeError("All streaming routes failed: " + " | ".join(errors))

    async def analyze_multimodal(self, *, prompt: str, data_bytes: bytes, mime_type: str) -> tuple[Generation, RouteDecision]:
        release_for_inference()
        if effective_mode() == "only" and settings.llm_provider != "mock":
            raise RuntimeError("Use the local capability mesh for offline multimodal input")
        decisions = self.route(ModelTask.MULTIMODAL)
        if not decisions:
            raise RuntimeError("Gemini multimodal provider is not configured")
        decision = decisions[0]
        provider = self._provider(decision.provider)
        fn = getattr(provider, "generate_multimodal", None)
        if not fn:
            raise RuntimeError(f"Provider {decision.provider} does not implement multimodal input")
        generation = await asyncio.wait_for(fn(prompt=prompt, data_bytes=data_bytes, mime_type=mime_type, model=decision.model), timeout=min(settings.model_route_timeout_seconds, max(settings.model_call_timeout_seconds, settings.gemini_timeout_seconds)))
        generation.route_trace = [{"provider": decision.provider, "model": decision.model, "status": "success", "reason": decision.reason}]
        if not generation.text.strip() or len(generation.text) > 12000: raise ValueError("Invalid transcription length")
        return generation, decision


model_router = ModelRouter()
