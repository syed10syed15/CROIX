from __future__ import annotations

import asyncio
import base64
import time
from dataclasses import dataclass
from io import BytesIO
from typing import Iterable

import httpx
from huggingface_hub import InferenceClient
from sqlalchemy.orm import Session

from .providers.base import Generation
from .providers.gemini import GeminiProvider
from .providers.groq import GroqProvider
from ..config import settings
from ..models import ProviderCredential
from ..services.provider_credentials import decrypt_provider_key


def _hf_error_detail(exc: Exception) -> str:
    response = getattr(exc, "response", None)
    status = getattr(response, "status_code", None)
    body = ""
    try:
        body = (getattr(response, "text", "") or "").strip().replace("\n", " ")[:220]
    except Exception:
        body = ""
    message = str(exc).strip().replace("\n", " ")[:220]
    if status:
        return f"{type(exc).__name__} HTTP {status}: {body or message or 'request failed'}"
    return f"{type(exc).__name__}: {message or 'request failed'}"


@dataclass(frozen=True)
class ProviderDefinition:
    id: str
    name: str
    base_url: str
    text_model: str
    capabilities: tuple[str, ...]
    note: str = ""
    free_hint: str = "Provider limits and pricing apply."


PROVIDER_CATALOG: dict[str, ProviderDefinition] = {
    "openrouter": ProviderDefinition(
        "openrouter", "OpenRouter", "https://openrouter.ai/api/v1", "openrouter/free",
        ("text", "vision", "multilingual"),
        "Use openrouter/free for OpenRouter's free-model router or paste another model slug.",
        "Free models exist, but rate limits and model availability are finite.",
    ),
    "nvidia": ProviderDefinition(
        "nvidia", "NVIDIA NIM", "https://integrate.api.nvidia.com/v1", "nvidia/nemotron-3.5-lightning-30b-a3b,openai/gpt-oss-20b,google/gemma-4-31b-it",
        ("text", "reasoning", "vision", "multilingual"),
        "NVIDIA API Catalog uses an OpenAI-compatible endpoint for many NIMs.",
        "Developer-program endpoints are intended for prototyping; provider terms still apply.",
    ),
    "mistral": ProviderDefinition(
        "mistral", "Mistral", "https://api.mistral.ai/v1", "mistral-small-latest",
        ("text", "multilingual"),
        "Mistral supports an OpenAI-compatible chat endpoint.",
        "Free mode, when available to your account, has account-specific limits.",
    ),
    "deepseek": ProviderDefinition(
        "deepseek", "DeepSeek", "https://api.deepseek.com", "deepseek-flash",
        ("text", "reasoning", "multilingual"),
        "DeepSeek's API is OpenAI-compatible for chat completions.",
        "DeepSeek API usage is generally metered; granted balance/credits may apply.",
    ),
    "qwen": ProviderDefinition(
        "qwen", "Qwen / DashScope", "https://dashscope-intl.aliyuncs.com/compatible-mode/v1", "qwen-plus",
        ("text", "multilingual"),
        "DashScope exposes an OpenAI-compatible mode. Change the base URL for your region if needed.",
        "Free quotas, if available to your account, are account- and region-specific.",
    ),
    "huggingface": ProviderDefinition(
        "huggingface", "Hugging Face Inference Providers", "https://router.huggingface.co/v1", "openai/gpt-oss-120b:fastest",
        ("text", "image", "video", "multilingual"),
        "One token can route chat and media generation across supported inference providers.",
        "Free accounts receive limited inference credits; media generation can consume them quickly.",
    ),
    "groq": ProviderDefinition(
        "groq", "Groq", "https://api.groq.com/openai/v1", "openai/gpt-oss-120b",
        ("text", "reasoning", "speech", "transcription", "multilingual"),
        "Optional personal Groq key. Croix can also use the server GROQ_API_KEY when configured.",
        "Free-plan rate limits are finite and visible in your Groq account.",
    ),
    "gemini": ProviderDefinition(
        "gemini", "Google Gemini", "https://generativelanguage.googleapis.com/v1beta", "gemini-3.8-flash",
        ("text", "vision", "audio", "pdf", "multilingual"),
        "Optional personal Gemini key. Croix can also use the server GEMINI_API_KEY when configured.",
        "Gemini projects have quotas and can return 429/503 responses when exhausted or busy.",
    ),
    "custom": ProviderDefinition(
        "custom", "Custom OpenAI-compatible", "", "",
        ("text",),
        "Use any trusted OpenAI-compatible /v1 endpoint you control or are authorized to use.",
        "Pricing and limits depend entirely on your endpoint.",
    ),
}

RETRYABLE = {408, 409, 425, 429, 500, 502, 503, 504}



_INTERNET_CACHE = {"at": 0.0, "ok": True}

async def _internet_reachable() -> bool:
    """Fast best-effort connectivity check used only to avoid long cloud timeouts.

    Failure does not prove the whole internet is down, so callers should still permit
    local/offline routes rather than treating this as a security or billing signal.
    """
    now = time.monotonic()
    if now - float(_INTERNET_CACHE.get("at") or 0.0) < 8.0:
        return bool(_INTERNET_CACHE.get("ok"))
    urls = (
        "https://www.gstatic.com/generate_204",
        "https://www.cloudflare.com/cdn-cgi/trace",
    )
    ok = False
    for url in urls:
        try:
            async with httpx.AsyncClient(timeout=1.8, follow_redirects=True) as client:
                response = await client.get(url)
            if response.status_code < 500:
                ok = True
                break
        except Exception:
            continue
    _INTERNET_CACHE.update({"at": now, "ok": ok})
    return ok

def provider_catalog_view() -> list[dict]:
    return [{
        "id": p.id, "name": p.name, "base_url": p.base_url,
        "text_model": p.text_model, "capabilities": list(p.capabilities),
        "note": p.note, "free_hint": p.free_hint,
    } for p in PROVIDER_CATALOG.values()]


def _rows(db: Session, user_id: int) -> list[ProviderCredential]:
    return (
        db.query(ProviderCredential)
        .filter(ProviderCredential.user_id == user_id, ProviderCredential.enabled.is_(True))
        .order_by(ProviderCredential.priority.asc(), ProviderCredential.id.asc())
        .all()
    )


def _usage(data: dict) -> tuple[int, int]:
    usage = data.get("usage") or {}
    return int(usage.get("prompt_tokens", usage.get("input_tokens", 0)) or 0), int(
        usage.get("completion_tokens", usage.get("output_tokens", 0)) or 0
    )


def _message_text(data: dict) -> str:
    choices = data.get("choices") or []
    if not choices:
        return ""
    msg = choices[0].get("message") or {}
    content = msg.get("content")
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        return "".join(str(x.get("text") or "") for x in content if isinstance(x, dict) and x.get("type") in {"text", "output_text"}).strip()
    return ""


def _model_chain(value: str | None, default: str = "") -> list[str]:
    raw = (value or "").replace("\n", ",")
    values = [x.strip() for x in raw.split(",") if x.strip()]
    if not values and default.strip():
        values = [default.strip()]
    return list(dict.fromkeys(values))


def _offline_mode(value: str | None) -> str:
    from ..services.inference_context import effective_mode
    mode = effective_mode(value).strip().lower()
    return mode if mode in {"auto", "prefer", "only"} else "auto"


async def _openai_compatible_text(*, provider: str, api_key: str, base_url: str, model: str, system_prompt: str, user_prompt: str, timeout: float = 50.0) -> Generation:
    if not base_url or not model:
        raise RuntimeError(f"{provider} needs a base URL and model")
    url = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
        "temperature": 0.3, "max_tokens": 1800, "stream": False,
    }
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    if provider == "openrouter":
        headers["X-Title"] = "CROIX AI"
    last: Exception | None = None
    for attempt in range(2):
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                r = await client.post(url, headers=headers, json=payload)
                if r.status_code in RETRYABLE:
                    raise httpx.HTTPStatusError(f"HTTP {r.status_code}", request=r.request, response=r)
                r.raise_for_status(); data = r.json()
            text = _message_text(data)
            if not text:
                raise RuntimeError(f"{provider} returned an empty response")
            inp, out = _usage(data)
            return Generation(text=text, provider=provider, model=model, input_tokens=inp, output_tokens=out)
        except Exception as exc:
            last = exc
            if attempt == 0:
                await asyncio.sleep(0.5)
    raise RuntimeError(f"{provider} request failed: {type(last).__name__ if last else 'unknown'}")


async def _openai_compatible_vision(*, provider: str, api_key: str, base_url: str, model: str, prompt: str, data_bytes: bytes, mime_type: str, timeout: float = 90.0) -> Generation:
    if not mime_type.startswith("image/"):
        raise RuntimeError("Vision fallback accepts image files only")
    encoded = base64.b64encode(data_bytes).decode("ascii")
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{encoded}"}},
        ]}],
        "temperature": 0.2, "max_tokens": 1800, "stream": False,
    }
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    if provider == "openrouter":
        headers["X-Title"] = "CROIX AI"
    last: Exception | None = None
    for attempt in range(2):
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                r = await client.post(base_url.rstrip("/") + "/chat/completions", headers=headers, json=payload)
                if r.status_code in RETRYABLE:
                    raise httpx.HTTPStatusError(f"HTTP {r.status_code}", request=r.request, response=r)
                r.raise_for_status(); data = r.json()
            text = _message_text(data)
            if not text:
                raise RuntimeError(f"{provider} vision returned an empty response")
            inp, out = _usage(data)
            return Generation(text=text, provider=provider, model=model, input_tokens=inp, output_tokens=out)
        except Exception as exc:
            last = exc
            if attempt == 0:
                await asyncio.sleep(0.7)
    raise RuntimeError(f"{provider} vision failed: {type(last).__name__ if last else 'unknown'}")


async def _groq_transcribe_audio(*, api_key: str, base_url: str, model: str, data_bytes: bytes, mime_type: str, prompt: str = "") -> Generation:
    if not api_key:
        raise RuntimeError("Groq API key is missing")
    ext = {"audio/mpeg":".mp3", "audio/mp3":".mp3", "audio/wav":".wav", "audio/x-wav":".wav", "audio/webm":".webm", "audio/ogg":".ogg", "audio/mp4":".mp4", "audio/m4a":".m4a", "audio/x-m4a":".m4a", "audio/flac":".flac"}.get(mime_type.lower(), ".audio")
    files = {"file": (f"croix-upload{ext}", data_bytes, mime_type)}
    form = {"model": model, "response_format": "json", "temperature": "0"}
    if prompt.strip():
        form["prompt"] = prompt.strip()[:400]
    async with httpx.AsyncClient(timeout=90.0) as client:
        r = await client.post(base_url.rstrip("/") + "/audio/transcriptions", headers={"Authorization": f"Bearer {api_key}"}, files=files, data=form)
        if r.status_code in RETRYABLE:
            raise RuntimeError(f"Groq transcription HTTP {r.status_code}")
        r.raise_for_status(); data = r.json()
    text = str(data.get("text") or "").strip()
    if not text:
        raise RuntimeError("Groq Whisper returned no transcription")
    return Generation(text=text, provider="groq", model=model)


async def _local_transcribe_audio(*, data_bytes: bytes, mime_type: str, prompt: str = "") -> Generation:
    base = settings.local_whisper_base_url.rstrip("/")
    if not settings.local_whisper_enabled or not base:
        raise RuntimeError("Local Whisper is disabled")
    ext = {"audio/mpeg":".mp3", "audio/wav":".wav", "audio/webm":".webm", "audio/ogg":".ogg", "audio/mp4":".mp4", "audio/x-m4a":".m4a", "audio/flac":".flac"}.get(mime_type.lower(), ".audio")
    files = {"file": (f"croix-local{ext}", data_bytes, mime_type)}
    form = {"model": settings.local_whisper_model, "response_format": "json"}
    if prompt.strip(): form["prompt"] = prompt.strip()[:400]
    async with httpx.AsyncClient(timeout=settings.local_whisper_timeout_seconds) as client:
        r = await client.post(base + "/audio/transcriptions", files=files, data=form)
        r.raise_for_status(); data = r.json()
    text = str(data.get("text") or "").strip()
    if not text:
        raise RuntimeError("Local Whisper returned no transcription")
    return Generation(text=text, provider="local_whisper", model=settings.local_whisper_model)



async def _ollama_native_text(*, model: str, system_prompt: str, user_prompt: str, timeout: float = 90.0) -> Generation:
    """Use Ollama's native /api/chat endpoint. This avoids depending on OpenAI-compat support."""
    if not settings.ollama_enabled:
        raise RuntimeError("Ollama is disabled")
    base = settings.ollama_base_url.rstrip("/")
    if not base or not model:
        raise RuntimeError("Ollama needs OLLAMA_BASE_URL and OLLAMA_CHAT_MODEL")
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
        "options": {"temperature": 0.3, "num_ctx": 4096, "num_predict": 1200},
    }
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            r = await client.post(base + "/api/chat", json=payload)
            if r.status_code == 404:
                raise RuntimeError(f"Ollama model '{model}' is not installed. Run: ollama pull {model}")
            r.raise_for_status()
            data = r.json()
    except httpx.ConnectError as exc:
        raise RuntimeError("Ollama is not reachable. Start Ollama and keep it running on port 11434.") from exc
    text = str((data.get("message") or {}).get("content") or "").strip()
    if not text:
        raise RuntimeError("Ollama returned an empty response")
    return Generation(text=text, provider="ollama", model=model)


async def _ollama_models() -> list[str]:
    if not settings.ollama_enabled:
        return []
    try:
        async with httpx.AsyncClient(timeout=2.5) as client:
            r = await client.get(settings.ollama_base_url.rstrip("/") + "/api/tags")
            r.raise_for_status()
            data = r.json()
        out = []
        for item in data.get("models") or []:
            name = str(item.get("name") or item.get("model") or "").strip()
            if name:
                out.append(name)
        return out
    except Exception:
        return []


async def _ollama_vision(*, prompt: str, data_bytes: bytes, model: str) -> Generation:
    if not settings.ollama_enabled:
        raise RuntimeError("Ollama is disabled")
    encoded = base64.b64encode(data_bytes).decode("ascii")
    payload = {"model": model, "messages": [{"role": "user", "content": prompt, "images": [encoded]}], "stream": False}
    async with httpx.AsyncClient(timeout=settings.ollama_timeout_seconds) as client:
        r = await client.post(settings.ollama_base_url.rstrip("/") + "/api/chat", json=payload)
        r.raise_for_status(); data = r.json()
    text = str((data.get("message") or {}).get("content") or "").strip()
    if not text:
        raise RuntimeError("Ollama vision returned no response")
    return Generation(text=text, provider="ollama", model=model)


async def _local_sd_image(prompt: str) -> tuple[bytes, str, str]:
    if not settings.local_sd_enabled:
        raise RuntimeError("Local Stable Diffusion backend is disabled")
    base = settings.local_sd_base_url.rstrip("/")
    payload = {"prompt": prompt, "steps": 18, "width": 512, "height": 512, "cfg_scale": 6.5, "sampler_name": "Euler a"}
    try:
        async with httpx.AsyncClient(timeout=settings.local_sd_timeout_seconds) as client:
            r = await client.post(base + "/sdapi/v1/txt2img", json=payload)
            r.raise_for_status(); data = r.json()
    except httpx.ConnectError as exc:
        raise RuntimeError("Local Stable Diffusion is not reachable. Start AUTOMATIC1111/Forge with its API enabled.") from exc
    images = data.get("images") or []
    if not images:
        raise RuntimeError("Local Stable Diffusion returned no image")
    raw = str(images[0])
    if "," in raw and raw.startswith("data:"):
        raw = raw.split(",",1)[1]
    return base64.b64decode(raw), "local-stable-diffusion", "local_sd"


async def _local_video_generate(prompt: str) -> tuple[bytes, str, str]:
    if not settings.local_video_enabled or not settings.local_video_endpoint:
        raise RuntimeError("Local video backend is disabled")
    try:
        async with httpx.AsyncClient(timeout=settings.local_video_timeout_seconds) as client:
            r = await client.post(settings.local_video_endpoint, json={"prompt": prompt})
            r.raise_for_status()
            ctype = (r.headers.get("content-type") or "").lower()
            if "video/" in ctype or "application/octet-stream" in ctype:
                data = r.content
            else:
                obj = r.json(); raw = str(obj.get("base64") or obj.get("video_base64") or "")
                if not raw:
                    raise RuntimeError("Local video backend returned neither video bytes nor base64")
                if "," in raw and raw.startswith("data:"):
                    raw = raw.split(",",1)[1]
                data = base64.b64decode(raw)
    except httpx.ConnectError as exc:
        raise RuntimeError("Local video backend is not reachable") from exc
    if not data:
        raise RuntimeError("Local video backend returned an empty video")
    return data, "local-video", "local_video"


class ProviderMesh:
    """Cloud + BYOK + offline capability router.

    The mesh uses independent providers for ordinary failover. It does not rotate
    multiple keys to evade one provider's quota. Offline routes are local endpoints
    owned by the user (Ollama, llama.cpp, Whisper-compatible servers).
    """

    def _local_text_routes(self) -> list[tuple[str, str, str, str, float]]:
        routes: list[tuple[str, str, str, str, float]] = []
        if settings.ollama_enabled and settings.ollama_base_url and settings.ollama_chat_model:
            routes.append(("ollama", "", settings.ollama_base_url.rstrip("/") + "/v1", settings.ollama_chat_model, settings.ollama_timeout_seconds))
        if settings.llamacpp_enabled and settings.llamacpp_base_url and settings.llamacpp_chat_model:
            routes.append(("llama_cpp", "", settings.llamacpp_base_url, settings.llamacpp_chat_model, settings.model_call_timeout_seconds))
        if settings.xeno_local_enabled and settings.xeno_local_base_url and settings.xeno_local_model:
            routes.append(("croix_local", settings.xeno_local_api_key, settings.xeno_local_base_url, settings.xeno_local_model, settings.xeno_local_timeout_seconds))
        return routes

    async def _try_local_text(self, *, system_prompt: str, user_prompt: str, attempts: list[dict], errors: list[str]) -> Generation | None:
        for provider, key, base_url, model, timeout in self._local_text_routes():
            try:
                if provider == "ollama":
                    try:
                        g = await _ollama_native_text(model=model, system_prompt=system_prompt, user_prompt=user_prompt, timeout=timeout)
                    except httpx.HTTPStatusError as native_exc:
                        if native_exc.response.status_code not in {405, 501}: raise
                        attempts.append({"provider":"ollama","model":model,"status":"native_failed","source":"offline","error":str(native_exc)[:180]})
                        g = await _openai_compatible_text(provider=provider, api_key=key, base_url=base_url, model=model, system_prompt=system_prompt, user_prompt=user_prompt, timeout=timeout)
                else:
                    g = await _openai_compatible_text(provider=provider, api_key=key, base_url=base_url, model=model, system_prompt=system_prompt, user_prompt=user_prompt, timeout=timeout)
                g.route_trace = attempts + [{"provider": provider, "model": g.model, "status": "success", "source": "offline"}]
                return g
            except Exception as exc:
                attempts.append({"provider": provider, "model": model, "status": "failed", "source": "offline", "error_type": type(exc).__name__, "error": str(exc)[:220]})
                errors.append(f"{provider}/{model}/offline:{str(exc)[:180]}")
        return None

    async def generate_text(self, *, db: Session, user_id: int, system_prompt: str, user_prompt: str, safety_identifier: str | None = None, offline_mode: str | None = None) -> Generation:
        attempts: list[dict] = []; errors: list[str] = []
        mode = _offline_mode(offline_mode)
        deadline = time.monotonic() + max(settings.model_route_timeout_seconds, 120.0)
        internet_ok = True if mode == "only" else await _internet_reachable()

        # In auto mode, skip long cloud retries when the host is clearly offline.
        if mode == "auto" and not internet_ok:
            local = await self._try_local_text(system_prompt=system_prompt, user_prompt=user_prompt, attempts=attempts, errors=errors)
            if local:
                return local
            raise RuntimeError("Internet is unavailable and no local Croix text route is ready. Start Ollama and install the configured model.")

        if mode in {"prefer", "only"}:
            local = await self._try_local_text(system_prompt=system_prompt, user_prompt=user_prompt, attempts=attempts, errors=errors)
            if local: return local
            if mode == "only":
                raise RuntimeError("Offline-only mode could not reach a local text model: " + " | ".join(errors))

        # Personal BYOK cloud routes.
        for row in _rows(db, user_id):
            if time.monotonic() >= deadline: break
            key = decrypt_provider_key(row.encrypted_key)
            definition = PROVIDER_CATALOG.get(row.provider)
            base_url = (row.base_url or (definition.base_url if definition else "")).strip()
            models = _model_chain(row.text_model, definition.text_model if definition else "")
            for model in models:
                if time.monotonic() >= deadline: break
                try:
                    if row.provider == "gemini":
                        g = await GeminiProvider(api_key=key).generate_text(system_prompt=system_prompt, user_prompt=user_prompt, model=model or settings.gemini_chat_model, safety_identifier=safety_identifier)
                    else:
                        g = await _openai_compatible_text(provider=row.provider, api_key=key, base_url=base_url, model=model, system_prompt=system_prompt, user_prompt=user_prompt)
                    g.route_trace = attempts + [{"provider": row.provider, "model": g.model, "status": "success", "source": "byok"}]
                    return g
                except Exception as exc:
                    attempts.append({"provider": row.provider, "model": model or None, "status": "failed", "source": "byok", "error_type": type(exc).__name__})
                    errors.append(f"{row.provider}/{model or 'default'}/byok:{type(exc).__name__}")

        if settings.groq_api_key and time.monotonic() < deadline:
            for model in _model_chain(settings.groq_reasoning_model, "openai/gpt-oss-120b"):
                try:
                    g = await GroqProvider().generate_text(system_prompt=system_prompt, user_prompt=user_prompt, model=model, safety_identifier=safety_identifier)
                    g.route_trace = attempts + [{"provider":"groq","model":g.model,"status":"success","source":"server"}]; return g
                except Exception as exc:
                    attempts.append({"provider":"groq","model":model,"status":"failed","source":"server","error_type":type(exc).__name__}); errors.append(f"groq/{model}/server:{type(exc).__name__}")

        for provider, key, configured in [
            ("openrouter",settings.openrouter_api_key,settings.openrouter_text_model),
            ("nvidia",settings.nvidia_api_key,settings.nvidia_text_model),
            ("mistral",settings.mistral_api_key,settings.mistral_text_model),
            ("deepseek",settings.deepseek_api_key,settings.deepseek_text_model),
            ("qwen",settings.qwen_api_key,settings.qwen_text_model),
            ("huggingface",settings.huggingface_token,settings.huggingface_text_model),
        ]:
            if not key or time.monotonic() >= deadline: continue
            definition = PROVIDER_CATALOG[provider]
            for model in _model_chain(configured, definition.text_model):
                try:
                    g = await _openai_compatible_text(provider=provider, api_key=key, base_url=definition.base_url, model=model, system_prompt=system_prompt, user_prompt=user_prompt)
                    g.route_trace = attempts + [{"provider":provider,"model":g.model,"status":"success","source":"server"}]; return g
                except Exception as exc:
                    attempts.append({"provider":provider,"model":model,"status":"failed","source":"server","error_type":type(exc).__name__}); errors.append(f"{provider}/{model}/server:{type(exc).__name__}")

        if settings.gemini_api_key and time.monotonic() < deadline:
            for model in _model_chain(settings.gemini_chat_model, "gemini-3.8-flash"):
                try:
                    g = await GeminiProvider().generate_text(system_prompt=system_prompt, user_prompt=user_prompt, model=model, safety_identifier=safety_identifier)
                    g.route_trace = attempts + [{"provider":"gemini","model":g.model,"status":"success","source":"server"}]; return g
                except Exception as exc:
                    attempts.append({"provider":"gemini","model":model,"status":"failed","source":"server","error_type":type(exc).__name__}); errors.append(f"gemini/{model}/server:{type(exc).__name__}")

        if mode == "auto":
            local = await self._try_local_text(system_prompt=system_prompt, user_prompt=user_prompt, attempts=attempts, errors=errors)
            if local: return local
        raise RuntimeError("All provider-mesh routes failed: " + " | ".join(errors))

    async def _try_local_multimodal(self, *, prompt: str, data_bytes: bytes, mime_type: str, attempts: list[dict], errors: list[str]) -> tuple[Generation, dict] | None:
        if mime_type.startswith("image/"):
            if settings.ollama_enabled and settings.ollama_vision_model:
                try:
                    g = await _ollama_vision(prompt=prompt, data_bytes=data_bytes, model=settings.ollama_vision_model)
                    g.route_trace = attempts + [{"provider":"ollama","model":g.model,"status":"success","source":"offline"}]
                    return g, {"provider":"ollama","model":g.model,"source":"offline"}
                except Exception as exc:
                    attempts.append({"provider":"ollama","model":settings.ollama_vision_model,"status":"failed","source":"offline","error_type":type(exc).__name__}); errors.append(f"ollama/vision:{type(exc).__name__}")
            if settings.llamacpp_enabled and settings.llamacpp_vision_model:
                try:
                    g = await _openai_compatible_vision(provider="llama_cpp", api_key="", base_url=settings.llamacpp_base_url, model=settings.llamacpp_vision_model, prompt=prompt, data_bytes=data_bytes, mime_type=mime_type)
                    g.route_trace = attempts + [{"provider":"llama_cpp","model":g.model,"status":"success","source":"offline"}]
                    return g, {"provider":"llama_cpp","model":g.model,"source":"offline"}
                except Exception as exc:
                    attempts.append({"provider":"llama_cpp","model":settings.llamacpp_vision_model,"status":"failed","source":"offline","error_type":type(exc).__name__}); errors.append(f"llama_cpp/vision:{type(exc).__name__}")
        if mime_type.startswith("audio/") and settings.local_whisper_enabled:
            try:
                g = await _local_transcribe_audio(data_bytes=data_bytes, mime_type=mime_type, prompt=prompt)
                g.route_trace = attempts + [{"provider":"local_whisper","model":g.model,"status":"success","source":"offline"}]
                return g, {"provider":"local_whisper","model":g.model,"source":"offline","transcription":True}
            except Exception as exc:
                attempts.append({"provider":"local_whisper","model":settings.local_whisper_model,"status":"failed","source":"offline","error_type":type(exc).__name__}); errors.append(f"local_whisper:{type(exc).__name__}")
        return None

    async def analyze_multimodal(self, *, db: Session, user_id: int, prompt: str, data_bytes: bytes, mime_type: str, safety_identifier: str | None = None, offline_mode: str | None = None) -> tuple[Generation, dict]:
        attempts: list[dict] = []; errors: list[str] = []
        mode = _offline_mode(offline_mode)
        rows = _rows(db, user_id)
        internet_ok = True if mode == "only" else await _internet_reachable()
        if mode == "auto" and not internet_ok:
            local = await self._try_local_multimodal(prompt=prompt, data_bytes=data_bytes, mime_type=mime_type, attempts=attempts, errors=errors)
            if local:
                return local
            raise RuntimeError("Internet is unavailable and no matching local multimodal route is ready.")
        if mode in {"prefer", "only"}:
            local = await self._try_local_multimodal(prompt=prompt, data_bytes=data_bytes, mime_type=mime_type, attempts=attempts, errors=errors)
            if local: return local
            if mode == "only":
                raise RuntimeError("Offline-only multimodal route unavailable: " + " | ".join(errors))

        # Gemini BYOK then shared Gemini handles image/audio/PDF.
        for row in [r for r in rows if r.provider == "gemini"]:
            key = decrypt_provider_key(row.encrypted_key)
            for model in _model_chain(row.text_model, settings.gemini_multimodal_model):
                try:
                    g = await GeminiProvider(api_key=key).generate_multimodal(prompt=prompt, data_bytes=data_bytes, mime_type=mime_type, model=model)
                    g.route_trace = attempts + [{"provider":"gemini","model":g.model,"status":"success","source":"byok"}]
                    return g, {"provider":"gemini","model":g.model,"source":"byok"}
                except Exception as exc:
                    attempts.append({"provider":"gemini","model":model,"status":"failed","source":"byok","error_type":type(exc).__name__}); errors.append(f"gemini/{model}/byok:{type(exc).__name__}")
        if settings.gemini_api_key:
            try:
                g = await GeminiProvider().generate_multimodal(prompt=prompt, data_bytes=data_bytes, mime_type=mime_type, model=settings.gemini_multimodal_model)
                g.route_trace = attempts + [{"provider":"gemini","model":g.model,"status":"success","source":"server"}]
                return g, {"provider":"gemini","model":g.model,"source":"server"}
            except Exception as exc:
                attempts.append({"provider":"gemini","model":settings.gemini_multimodal_model,"status":"failed","source":"server","error_type":type(exc).__name__}); errors.append(f"gemini/server:{type(exc).__name__}")

        if mime_type.startswith("image/"):
            for row in [r for r in rows if r.provider == "openrouter"]:
                key = decrypt_provider_key(row.encrypted_key); base = row.base_url or PROVIDER_CATALOG["openrouter"].base_url
                for model in _model_chain(row.text_model, settings.openrouter_vision_models):
                    try:
                        g = await _openai_compatible_vision(provider="openrouter", api_key=key, base_url=base, model=model, prompt=prompt, data_bytes=data_bytes, mime_type=mime_type)
                        g.route_trace = attempts + [{"provider":"openrouter","model":g.model,"status":"success","source":"byok"}]
                        return g, {"provider":"openrouter","model":g.model,"source":"byok"}
                    except Exception as exc:
                        attempts.append({"provider":"openrouter","model":model,"status":"failed","source":"byok","error_type":type(exc).__name__}); errors.append(f"openrouter/{model}/byok:{type(exc).__name__}")
            if settings.openrouter_api_key:
                for model in _model_chain(settings.openrouter_vision_models, "openrouter/free"):
                    try:
                        g = await _openai_compatible_vision(provider="openrouter", api_key=settings.openrouter_api_key, base_url=PROVIDER_CATALOG["openrouter"].base_url, model=model, prompt=prompt, data_bytes=data_bytes, mime_type=mime_type)
                        g.route_trace = attempts + [{"provider":"openrouter","model":g.model,"status":"success","source":"server"}]
                        return g, {"provider":"openrouter","model":g.model,"source":"server"}
                    except Exception as exc:
                        attempts.append({"provider":"openrouter","model":model,"status":"failed","source":"server","error_type":type(exc).__name__}); errors.append(f"openrouter/{model}/server:{type(exc).__name__}")

            # NVIDIA NIM vision fallback. The hosted NIM API uses an OpenAI-compatible
            # chat-completions shape for VLMs. Personal NVIDIA keys are tried before
            # the optional server-owned key.
            for row in [r for r in rows if r.provider == "nvidia"]:
                key = decrypt_provider_key(row.encrypted_key)
                base = row.base_url or PROVIDER_CATALOG["nvidia"].base_url
                for model in _model_chain(settings.nvidia_vision_models, "nvidia/nemotron-nano-12b-v2-vl"):
                    try:
                        g = await _openai_compatible_vision(provider="nvidia", api_key=key, base_url=base, model=model, prompt=prompt, data_bytes=data_bytes, mime_type=mime_type)
                        g.route_trace = attempts + [{"provider":"nvidia","model":g.model,"status":"success","source":"byok"}]
                        return g, {"provider":"nvidia","model":g.model,"source":"byok"}
                    except Exception as exc:
                        attempts.append({"provider":"nvidia","model":model,"status":"failed","source":"byok","error_type":type(exc).__name__}); errors.append(f"nvidia/{model}/byok:{type(exc).__name__}")
            if settings.nvidia_api_key:
                for model in _model_chain(settings.nvidia_vision_models, "nvidia/nemotron-nano-12b-v2-vl"):
                    try:
                        g = await _openai_compatible_vision(provider="nvidia", api_key=settings.nvidia_api_key, base_url=PROVIDER_CATALOG["nvidia"].base_url, model=model, prompt=prompt, data_bytes=data_bytes, mime_type=mime_type)
                        g.route_trace = attempts + [{"provider":"nvidia","model":g.model,"status":"success","source":"server"}]
                        return g, {"provider":"nvidia","model":g.model,"source":"server"}
                    except Exception as exc:
                        attempts.append({"provider":"nvidia","model":model,"status":"failed","source":"server","error_type":type(exc).__name__}); errors.append(f"nvidia/{model}/server:{type(exc).__name__}")

        if mime_type.startswith("audio/"):
            for row in [r for r in rows if r.provider == "groq"]:
                key = decrypt_provider_key(row.encrypted_key)
                try:
                    g = await _groq_transcribe_audio(api_key=key, base_url=row.base_url or settings.groq_base_url, model=settings.groq_transcription_model, data_bytes=data_bytes, mime_type=mime_type, prompt=prompt)
                    g.route_trace = attempts + [{"provider":"groq","model":g.model,"status":"success","source":"byok"}]
                    return g, {"provider":"groq","model":g.model,"source":"byok","transcription":True}
                except Exception as exc:
                    attempts.append({"provider":"groq","model":settings.groq_transcription_model,"status":"failed","source":"byok","error_type":type(exc).__name__}); errors.append(f"groq/audio/byok:{type(exc).__name__}")
            if settings.groq_api_key:
                try:
                    g = await _groq_transcribe_audio(api_key=settings.groq_api_key, base_url=settings.groq_base_url, model=settings.groq_transcription_model, data_bytes=data_bytes, mime_type=mime_type, prompt=prompt)
                    g.route_trace = attempts + [{"provider":"groq","model":g.model,"status":"success","source":"server"}]
                    return g, {"provider":"groq","model":g.model,"source":"server","transcription":True}
                except Exception as exc:
                    attempts.append({"provider":"groq","model":settings.groq_transcription_model,"status":"failed","source":"server","error_type":type(exc).__name__}); errors.append(f"groq/audio/server:{type(exc).__name__}")

        if mode == "auto":
            local = await self._try_local_multimodal(prompt=prompt, data_bytes=data_bytes, mime_type=mime_type, attempts=attempts, errors=errors)
            if local: return local
        raise RuntimeError("All Croix multimodal routes failed: " + " | ".join(errors))

    async def test_credential(self, *, row: ProviderCredential) -> dict:
        key = decrypt_provider_key(row.encrypted_key); definition = PROVIDER_CATALOG.get(row.provider)
        models = _model_chain(row.text_model, definition.text_model if definition else "")
        base_url = (row.base_url or (definition.base_url if definition else "")).strip(); last = None
        for model in models:
            try:
                if row.provider == "gemini":
                    g = await GeminiProvider(api_key=key).generate_text(system_prompt="Reply with exactly OK.", user_prompt="Connectivity test", model=model or settings.gemini_chat_model)
                else:
                    g = await _openai_compatible_text(provider=row.provider, api_key=key, base_url=base_url, model=model, system_prompt="Reply with exactly OK.", user_prompt="Connectivity test")
                return {"ok": bool(g.text.strip()), "provider": g.provider, "model": g.model, "preview": g.text.strip()[:80]}
            except Exception as exc: last = exc
        raise RuntimeError(f"All configured text models failed: {type(last).__name__ if last else 'unknown'}")

    async def offline_status(self) -> dict:
        async def probe(name: str, url: str, enabled: bool, model: str):
            if not enabled:
                return {"id":name,"enabled":False,"reachable":False,"model":model,"installed":False}
            try:
                async with httpx.AsyncClient(timeout=2.0) as client:
                    r = await client.get(url); ok = r.is_success
                return {"id":name,"enabled":True,"reachable":ok,"model":model,"installed":None}
            except Exception as exc:
                return {"id":name,"enabled":True,"reachable":False,"model":model,"installed":False,"error":str(exc)[:160]}
        results = await asyncio.gather(
            probe("ollama", settings.ollama_base_url.rstrip("/") + "/api/tags", settings.ollama_enabled, settings.ollama_chat_model),
            probe("llama_cpp", settings.llamacpp_base_url.rstrip("/") + "/models", settings.llamacpp_enabled, settings.llamacpp_chat_model),
            probe("local_whisper", settings.local_whisper_base_url.rstrip("/") + "/models", settings.local_whisper_enabled, settings.local_whisper_model),
        )
        installed = await _ollama_models()
        loaded = []
        if settings.ollama_enabled:
            try:
                async with httpx.AsyncClient(timeout=2) as client:
                    response = await client.get(settings.ollama_base_url.rstrip("/") + "/api/ps")
                    response.raise_for_status()
                    loaded = [m.get("name") or m.get("model") for m in response.json().get("models", [])]
            except (httpx.HTTPError, ValueError):
                pass

        for row in results:
            if row["id"] == "ollama":
                row["installed_models"] = installed
                wanted = row.get("model") or ""
                row["installed"] = any(x == wanted or (":" not in wanted and x == wanted + ":latest") for x in installed) if wanted else False
                row["loaded_models"] = loaded
                row["loaded"] = wanted in loaded or (":" not in wanted and wanted + ":latest" in loaded)
                row["vision_model"] = settings.ollama_vision_model
                row["vision_installed"] = any(x == settings.ollama_vision_model for x in installed) if settings.ollama_vision_model else False
                if row["reachable"] and not row["installed"]:
                    row["fix"] = f"ollama pull {wanted}"
        ready = any(r.get("reachable") and (r.get("installed") is not False) for r in results)
        return {"mode": settings.croix_offline_mode, "ready": ready, "runtimes": results, "recommended_setup": [f"ollama pull {settings.ollama_chat_model}", f"ollama pull {settings.ollama_vision_model}"]}

    def _hf_row(self, db: Session, user_id: int) -> ProviderCredential | None:
        return db.query(ProviderCredential).filter_by(user_id=user_id, provider="huggingface").first()

    @staticmethod
    def _model_list(value: str, defaults: Iterable[str]) -> list[str]:
        models = [x.strip() for x in (value or "").replace("\n", ",").split(",") if x.strip()]
        return models or list(defaults)

    async def generate_image(self, *, db: Session, user_id: int, prompt: str, offline_mode: str | None = None) -> tuple[bytes, str, str]:
        mode = _offline_mode(offline_mode)
        local_errors: list[str] = []
        internet_ok = True if mode == "only" else await _internet_reachable()
        if mode == "auto" and not internet_ok:
            try:
                return await _local_sd_image(prompt)
            except Exception as exc:
                raise RuntimeError("Internet is unavailable and local image generation is not ready: " + str(exc)) from exc
        if mode in {"prefer", "only"}:
            try:
                return await _local_sd_image(prompt)
            except Exception as exc:
                local_errors.append(str(exc))
                if mode == "only":
                    raise RuntimeError("Offline-only image generation failed: " + " | ".join(local_errors)) from exc
        row = self._hf_row(db, user_id)
        token = decrypt_provider_key(row.encrypted_key) if row else settings.huggingface_token
        if not token:
            raise RuntimeError("Add a Hugging Face token with Inference Providers permission on the API Keys page to generate images")

        configured_provider = ((row.media_provider if row else settings.huggingface_media_provider) or "auto").strip()
        providers = []
        for candidate in (configured_provider, "auto"):
            if candidate and candidate not in providers:
                providers.append(candidate)

        models = self._model_list(
            row.image_models if row else settings.huggingface_image_models,
            ("black-forest-labs/FLUX.1-schnell", "ByteDance/Hyper-SD", "Qwen/Qwen-Image"),
        )
        errors: list[str] = []

        for provider in providers:
            for model in models:
                try:
                    def work():
                        client = InferenceClient(provider=provider, api_key=token, timeout=120)
                        image = client.text_to_image(prompt, model=model, width=512, height=512)
                        buf = BytesIO(); image.save(buf, format="PNG"); return buf.getvalue()
                    data = await asyncio.to_thread(work)
                    if data:
                        return data, model, provider
                except Exception as exc:
                    errors.append(f"{provider}/{model}: {_hf_error_detail(exc)}")

        # Final provider-managed fallback. Omitting the model lets Hugging Face
        # select its currently recommended text-to-image route when available.
        try:
            def recommended_work():
                client = InferenceClient(provider="auto", api_key=token, timeout=120)
                image = client.text_to_image(prompt, width=512, height=512)
                buf = BytesIO(); image.save(buf, format="PNG"); return buf.getvalue()
            data = await asyncio.to_thread(recommended_work)
            if data:
                return data, "huggingface/recommended", "auto"
        except Exception as exc:
            errors.append(f"auto/recommended: {_hf_error_detail(exc)}")

        # Keep the actionable HTTP status/message instead of hiding everything
        # behind the generic HfHubHTTPError class name.
        summary = " | ".join(errors[-4:])
        raise RuntimeError(
            "Image generation failed across Hugging Face routes. "
            + summary
            + " Check Inference Providers permission, monthly credits, and provider/model availability."
        )

    async def generate_video(self, *, db: Session, user_id: int, prompt: str, offline_mode: str | None = None) -> tuple[bytes, str, str]:
        mode = _offline_mode(offline_mode)
        local_errors: list[str] = []
        internet_ok = True if mode == "only" else await _internet_reachable()
        if mode == "auto" and not internet_ok:
            try:
                return await _local_video_generate(prompt)
            except Exception as exc:
                raise RuntimeError("Internet is unavailable and local video generation is not ready: " + str(exc)) from exc
        if mode in {"prefer", "only"}:
            try:
                return await _local_video_generate(prompt)
            except Exception as exc:
                local_errors.append(str(exc))
                if mode == "only":
                    raise RuntimeError("Offline-only video generation failed: " + " | ".join(local_errors)) from exc

        row = self._hf_row(db, user_id)
        token = decrypt_provider_key(row.encrypted_key) if row else settings.huggingface_token
        if not token:
            detail = ""
            if local_errors:
                detail = " Local video route also failed: " + " | ".join(local_errors)
            raise RuntimeError("Add a Hugging Face token on the API Keys page to generate video." + detail)

        configured_provider = ((row.media_provider if row else settings.huggingface_media_provider) or "auto").strip()
        providers: list[str] = []
        for candidate in (configured_provider, "auto"):
            if candidate and candidate not in providers:
                providers.append(candidate)
        models = self._model_list(
            row.video_models if row else settings.huggingface_video_models,
            ("Lightricks/LTX-Video-0.9.8-13B-distilled", "Wan-AI/Wan2.1-T2V-1.3B", "tencent/HunyuanVideo"),
        )
        errors: list[str] = []
        for provider in providers:
            for model in models:
                try:
                    def work():
                        client = InferenceClient(provider=provider, api_key=token, timeout=240)
                        return client.text_to_video(prompt, model=model)
                    data = await asyncio.to_thread(work)
                    if data:
                        return bytes(data), model, provider
                except Exception as exc:
                    errors.append(f"{provider}/{model}: {_hf_error_detail(exc)}")
        summary = " | ".join(errors[-4:])
        if local_errors:
            summary = ("local: " + " | ".join(local_errors) + " | " + summary).strip(" |")
        raise RuntimeError(
            "Video generation failed across configured routes. " + summary
            + " Check local video backend settings or Hugging Face credits/provider availability."
        )


provider_mesh = ProviderMesh()
