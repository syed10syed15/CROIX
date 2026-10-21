import asyncio
import json
import time
from typing import AsyncIterator
import httpx
from .base import Generation, LLMProvider
from ...config import settings
from ..json_response import parse_structured_json


class OpenAIProvider(LLMProvider):
    name = "openai"

    def __init__(self):
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")
        self.headers = {"Authorization": f"Bearer {settings.openai_api_key}", "Content-Type": "application/json"}

    async def _post(self, payload: dict) -> dict:
        last = None
        for attempt in range(settings.openai_max_retries + 1):
            try:
                async with httpx.AsyncClient(timeout=settings.openai_timeout_seconds) as client:
                    r = await client.post("https://api.openai.com/v1/responses", headers=self.headers, json=payload)
                    if r.status_code in {429, 500, 502, 503, 504}:
                        raise httpx.HTTPStatusError("retryable", request=r.request, response=r)
                    r.raise_for_status()
                    return r.json()
            except (httpx.HTTPError, httpx.TimeoutException) as exc:
                last = exc
                if attempt >= settings.openai_max_retries:
                    break
                await asyncio.sleep(.5 * (2 ** attempt))
        raise RuntimeError(f"AI provider request failed: {last}")

    @staticmethod
    def _text(data: dict) -> str:
        for item in data.get("output", []):
            if item.get("type") == "message":
                for content in item.get("content", []):
                    if content.get("type") == "output_text":
                        return content.get("text", "")
        return data.get("output_text", "") or ""

    async def generate_text(self, *, system_prompt: str, user_prompt: str, model: str | None = None, safety_identifier: str | None = None) -> Generation:
        chosen = model or settings.openai_chat_model
        payload = {"model": chosen, "instructions": system_prompt, "input": user_prompt, "max_output_tokens": 900}
        if safety_identifier:
            payload["safety_identifier"] = safety_identifier
        data = await self._post(payload)
        usage = data.get("usage") or {}
        return Generation(text=self._text(data), provider=self.name, model=chosen, input_tokens=usage.get("input_tokens", 0), output_tokens=usage.get("output_tokens", 0))

    async def generate_structured(self, *, system_prompt: str, user_prompt: str, schema: dict, schema_name: str, model: str | None = None, safety_identifier: str | None = None):
        chosen = model or settings.openai_classifier_model
        payload = {"model": chosen, "instructions": system_prompt, "input": user_prompt, "max_output_tokens": 700, "text": {"format": {"type": "json_schema", "name": schema_name, "schema": schema, "strict": True}}}
        if safety_identifier:
            payload["safety_identifier"] = safety_identifier
        data = await self._post(payload)
        text = self._text(data)
        parsed = parse_structured_json(text, source="OpenAI")
        usage = data.get("usage") or {}
        return parsed, Generation(text=text, provider=self.name, model=chosen, input_tokens=usage.get("input_tokens", 0), output_tokens=usage.get("output_tokens", 0))

    async def stream_text(self, *, system_prompt: str, user_prompt: str, model: str | None = None, safety_identifier: str | None = None) -> AsyncIterator[str]:
        chosen = model or settings.openai_chat_model
        payload = {"model": chosen, "instructions": system_prompt, "input": user_prompt, "max_output_tokens": 900, "stream": True}
        if safety_identifier:
            payload["safety_identifier"] = safety_identifier
        async with httpx.AsyncClient(timeout=settings.openai_timeout_seconds) as client:
            async with client.stream("POST", "https://api.openai.com/v1/responses", headers=self.headers, json=payload) as r:
                r.raise_for_status()
                async for line in r.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    raw = line[6:]
                    if raw == "[DONE]":
                        break
                    try:
                        event = json.loads(raw)
                    except json.JSONDecodeError:
                        continue
                    if event.get("type") == "response.output_text.delta":
                        yield event.get("delta", "")
                    elif event.get("type") == "error":
                        raise RuntimeError(event.get("message", "OpenAI streaming error"))
