import asyncio
import json
from typing import AsyncIterator

import httpx

from .base import Generation, LLMProvider
from ...config import settings
from .retry import retryable, retry_delay
from ..json_response import parse_structured_json


class GroqProvider(LLMProvider):
    """Groq OpenAI-compatible provider.

    GPT-OSS 120B is used for reasoning/pedagogy and Qwen 3.8 27B for
    high-throughput structured work. Model selection is normally performed by
    ModelRouter, but callers may explicitly pass a model ID.
    """

    name = "groq"

    def __init__(self):
        if not settings.groq_api_key:
            raise RuntimeError("GROQ_API_KEY is required for Groq provider")
        self.base_url = settings.groq_base_url.rstrip("/")
        self.headers = {
            "Authorization": f"Bearer {settings.groq_api_key}",
            "Content-Type": "application/json",
        }

    async def _post(self, path: str, payload: dict) -> dict:
        last_error: Exception | None = None
        for attempt in range(settings.groq_max_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=settings.groq_timeout_seconds) as client:
                    response = await client.post(
                        f"{self.base_url}/{path.lstrip('/')}",
                        headers=self.headers,
                        json=payload,
                    )
                    if response.status_code in {429, 500, 502, 503, 504}:
                        raise httpx.HTTPStatusError(
                            "retryable Groq error",
                            request=response.request,
                            response=response,
                        )
                    response.raise_for_status()
                    return response.json()
            except (httpx.HTTPError, httpx.TimeoutException) as exc:
                last_error = exc
                if attempt >= settings.groq_max_retries or not retryable(exc):
                    break
                await asyncio.sleep(retry_delay(exc,attempt))
        raise RuntimeError(f"Groq provider request failed: {type(last_error).__name__}")

    @staticmethod
    def _usage(data: dict) -> tuple[int, int]:
        usage = data.get("usage") or {}
        return int(usage.get("prompt_tokens", 0) or 0), int(usage.get("completion_tokens", 0) or 0)

    @staticmethod
    def _text(data: dict) -> str:
        choices = data.get("choices") or []
        if not choices:
            return ""
        return ((choices[0].get("message") or {}).get("content") or "").strip()

    async def generate_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
        safety_identifier: str | None = None,
    ) -> Generation:
        chosen = model or settings.groq_reasoning_model
        payload = {
            "model": chosen,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.35,
            "max_completion_tokens": settings.groq_max_output_tokens,
        }
        data = await self._post("chat/completions", payload)
        text = self._text(data)
        if not text:
            raise RuntimeError("Groq returned an empty response")
        inp, out = self._usage(data)
        return Generation(text=text, provider=self.name, model=chosen, input_tokens=inp, output_tokens=out)

    async def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema: dict,
        schema_name: str,
        model: str | None = None,
        safety_identifier: str | None = None,
    ) -> tuple[dict, Generation]:
        chosen = model or settings.groq_structured_model
        payload = {
            "model": chosen,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.05,
            "max_completion_tokens": min(settings.groq_max_output_tokens, 1000),
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": schema_name[:64],
                    "strict": True,
                    "schema": schema,
                },
            },
        }
        data = await self._post("chat/completions", payload)
        text = self._text(data)
        if not text:
            raise RuntimeError(f"Groq returned empty structured output for {schema_name}")
        parsed = parse_structured_json(text, source="Groq")
        inp, out = self._usage(data)
        generation = Generation(text=text, provider=self.name, model=chosen, input_tokens=inp, output_tokens=out)
        return parsed, generation

    async def stream_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
        safety_identifier: str | None = None,
    ) -> AsyncIterator[str]:
        chosen = model or settings.groq_reasoning_model
        payload = {
            "model": chosen,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.35,
            "max_completion_tokens": settings.groq_max_output_tokens,
            "stream": True,
        }
        async with httpx.AsyncClient(timeout=settings.groq_timeout_seconds) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload,
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    raw = line[5:].strip()
                    if not raw or raw == "[DONE]":
                        continue
                    try:
                        event = json.loads(raw)
                    except json.JSONDecodeError:
                        continue
                    choices = event.get("choices") or []
                    if not choices:
                        continue
                    content = ((choices[0].get("delta") or {}).get("content") or "")
                    if content:
                        yield content
