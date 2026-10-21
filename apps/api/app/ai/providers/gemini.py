import asyncio
import base64
import json
from typing import AsyncIterator

import httpx

from .base import Generation, LLMProvider
from ...config import settings
from .retry import retryable, retry_delay
from ..json_response import parse_structured_json


class GeminiProvider(LLMProvider):
    name = "gemini"

    def __init__(self, api_key: str | None = None):
        resolved_key = api_key or settings.gemini_api_key
        if not resolved_key:
            raise RuntimeError(
                "GEMINI_API_KEY is required when LLM_PROVIDER=gemini"
            )

        self.base_url = "https://generativelanguage.googleapis.com/v1beta"
        self.headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": resolved_key,
        }

    @staticmethod
    def _generation_config(model: str, *, max_output_tokens: int) -> dict:
        config = {"maxOutputTokens": max_output_tokens}
        # Gemini 3.x enables thinking by default. A small maxOutputTokens value can
        # otherwise be consumed entirely by thought tokens, yielding an empty visible
        # response. Xeno uses Gemini primarily for fallback/structured/multimodal work,
        # so low thinking is the safer latency/reliability default and remains tunable.
        if model.startswith("gemini-3"):
            level = (settings.gemini_thinking_level or "low").strip().lower()
            if level not in {"low", "medium", "high"}:
                level = "low"
            config["thinkingConfig"] = {"thinkingLevel": level}
        return config

    @staticmethod
    def _safe_failure(exc: Exception | None) -> str:
        if isinstance(exc, httpx.HTTPStatusError):
            status = exc.response.status_code
            api_status = None
            try:
                body = exc.response.json()
                api_status = (body.get("error") or {}).get("status")
            except Exception:
                pass
            suffix = f" ({api_status})" if api_status else ""
            return f"HTTP {status}{suffix}"
        if isinstance(exc, httpx.TimeoutException):
            return "timeout"
        if isinstance(exc, httpx.HTTPError):
            return type(exc).__name__
        return type(exc).__name__ if exc else "unknown_error"

    async def _post(self, model: str, payload: dict) -> dict:
        url = f"{self.base_url}/models/{model}:generateContent"

        last_error = None

        for attempt in range(settings.gemini_max_retries + 1):
            try:
                async with httpx.AsyncClient(
                    timeout=settings.gemini_timeout_seconds
                ) as client:
                    response = await client.post(
                        url,
                        headers=self.headers,
                        json=payload,
                    )

                    if response.status_code in {
                        429,
                        500,
                        502,
                        503,
                        504,
                    }:
                        raise httpx.HTTPStatusError(
                            "retryable Gemini error",
                            request=response.request,
                            response=response,
                        )

                    response.raise_for_status()
                    return response.json()

            except (httpx.HTTPError, httpx.TimeoutException) as exc:
                last_error = exc

                if attempt >= settings.gemini_max_retries or not retryable(exc):
                    break

                await asyncio.sleep(retry_delay(exc,attempt))

        raise RuntimeError(
            f"Gemini provider request failed: {self._safe_failure(last_error)}"
        )

    @staticmethod
    def _extract_text(data: dict) -> str:
        candidates = data.get("candidates") or []

        if not candidates:
            return ""

        content = candidates[0].get("content") or {}

        parts = content.get("parts") or []

        texts = []

        for part in parts:
            if part.get("thought"):
                continue
            text = part.get("text")
            if text:
                texts.append(text)

        return "".join(texts)

    @staticmethod
    def _usage(data: dict) -> tuple[int, int]:
        usage = data.get("usageMetadata") or {}

        input_tokens = usage.get("promptTokenCount", 0)
        output_tokens = usage.get("candidatesTokenCount", 0)

        return input_tokens, output_tokens

    async def generate_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
        safety_identifier: str | None = None,
    ) -> Generation:
        chosen = model or settings.gemini_chat_model

        payload = {
            "systemInstruction": {
                "parts": [
                    {
                        "text": system_prompt
                    }
                ]
            },
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {
                            "text": user_prompt
                        }
                    ],
                }
            ],
            "generationConfig": self._generation_config(chosen, max_output_tokens=2048),
        }

        data = await self._post(chosen, payload)

        text = self._extract_text(data)

        input_tokens, output_tokens = self._usage(data)

        return Generation(
            text=text,
            provider=self.name,
            model=chosen,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )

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
        chosen = model or settings.gemini_classifier_model

        payload = {
            "systemInstruction": {
                "parts": [
                    {
                        "text": system_prompt
                    }
                ]
            },
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {
                            "text": user_prompt
                        }
                    ],
                }
            ],
            "generationConfig": {
                **self._generation_config(chosen, max_output_tokens=2048),
                "responseMimeType": "application/json",
                "responseJsonSchema": schema,
            },
        }

        data = await self._post(chosen, payload)

        text = self._extract_text(data)

        if not text:
            raise RuntimeError(
                f"Gemini returned empty structured response for {schema_name}"
            )

        parsed = parse_structured_json(text, source="Gemini")

        input_tokens, output_tokens = self._usage(data)

        generation = Generation(
            text=text,
            provider=self.name,
            model=chosen,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )

        return parsed, generation

    async def stream_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
        safety_identifier: str | None = None,
    ) -> AsyncIterator[str]:
        chosen = model or settings.gemini_chat_model

        url = (
            f"{self.base_url}/models/"
            f"{chosen}:streamGenerateContent?alt=sse"
        )

        payload = {
            "systemInstruction": {
                "parts": [
                    {
                        "text": system_prompt
                    }
                ]
            },
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {
                            "text": user_prompt
                        }
                    ],
                }
            ],
            "generationConfig": self._generation_config(chosen, max_output_tokens=2048),
        }

        async with httpx.AsyncClient(
            timeout=settings.gemini_timeout_seconds
        ) as client:
            async with client.stream(
                "POST",
                url,
                headers=self.headers,
                json=payload,
            ) as response:
                response.raise_for_status()

                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue

                    raw = line[5:].strip()

                    if not raw:
                        continue

                    try:
                        event = json.loads(raw)
                    except json.JSONDecodeError:
                        continue

                    text = self._extract_text(event)

                    if text:
                        yield text

    async def generate_multimodal(
        self,
        *,
        prompt: str,
        data_bytes: bytes,
        mime_type: str,
        model: str | None = None,
    ) -> Generation:
        """Interpret an image/audio/document and return normalized text.

        This keeps multimodal interpretation inside Gemini while Xeno's learner
        engine remains responsible for state updates and pedagogical decisions.
        """
        chosen = model or settings.gemini_multimodal_model
        encoded = base64.b64encode(data_bytes).decode("ascii")
        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {"text": prompt},
                        {"inlineData": {"mimeType": mime_type, "data": encoded}},
                    ],
                }
            ],
            "generationConfig": self._generation_config(chosen, max_output_tokens=2048),
        }
        data = await self._post(chosen, payload)
        text = self._extract_text(data)
        if not text:
            raise RuntimeError("Gemini returned empty multimodal output")
        inp, out = self._usage(data)
        return Generation(
            text=text,
            provider=self.name,
            model=chosen,
            input_tokens=inp,
            output_tokens=out,
        )
