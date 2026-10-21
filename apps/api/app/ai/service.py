import hashlib

from .model_router import model_router
from .providers.gemini import GeminiProvider
from .providers.groq import GroqProvider
from .providers.mock import MockProvider
from .providers.openai import OpenAIProvider
from ..config import settings


def provider():
    """Legacy provider accessor retained for backwards compatibility."""
    if settings.llm_provider == "groq":
        return GroqProvider()
    if settings.llm_provider == "gemini":
        return GeminiProvider()
    if settings.llm_provider == "openai":
        return OpenAIProvider()
    if settings.llm_provider == "router":
        # Old code expects one provider. Prefer Groq then Gemini.
        if settings.groq_api_key:
            return GroqProvider()
        if settings.gemini_api_key:
            return GeminiProvider()
    return MockProvider()


def safety_identifier(user_id: int) -> str:
    return hashlib.sha256(f"xeno:{user_id}".encode()).hexdigest()[:64]


__all__ = ["provider", "safety_identifier", "model_router"]
