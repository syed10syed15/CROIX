from typing import Literal, Annotated

from pydantic import BaseModel, EmailStr, Field, field_validator


ModeName = Literal["curious", "exam", "rescue"]


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ResetRequestIn(BaseModel):
    email: EmailStr


class ResetConfirmIn(BaseModel):
    token: str
    password: str = Field(min_length=10, max_length=128)


class ChatIn(BaseModel):
    cross_chat_memory: bool = True
    message: str = Field(min_length=1, max_length=8000)
    # None means "preserve existing mode or classify once". Explicit UI selection wins.
    mode: ModeName | None = None
    conversation_id: int | None = None
    target_concept: str | None = Field(default=None, max_length=160)
    exam_minutes_remaining: int | None = Field(default=None, ge=1, le=10080)
    request_id: str | None = Field(default=None, min_length=8, max_length=80, pattern=r"^[A-Za-z0-9_-]+$")
    expected_state_version: int | None = Field(default=None, ge=1)
    confirmed_transcription_id: int | None = Field(default=None, ge=1)
    reasoning_steps: list[Annotated[str, Field(min_length=1, max_length=1000)]] = Field(default_factory=list, max_length=12)
    offline_mode: Literal["auto", "prefer", "only"] | None = None
    device_context: str | None = Field(default=None, max_length=6000)

    @field_validator("target_concept")
    @classmethod
    def known_target(cls, value):
        if value is None:
            return value
        from .config import settings
        if settings.xeno_demo_direct_llm:
            cleaned = value.strip()
            if not cleaned or len(cleaned) > 160 or not __import__("re").match(r"^[A-Za-z0-9][A-Za-z0-9_-]*$", cleaned):
                raise ValueError("Invalid personalized topic target")
            return cleaned
        from .knowledge import normalize
        if not normalize(value):
            raise ValueError("Unknown curriculum target")
        return value


class EvidenceSignal(BaseModel):
    concept_slug: str
    quote: str = Field(default="", max_length=1000)
    reason: str = Field(default="", max_length=600)
    signal: Literal["positive", "negative", "neutral"]
    strength: float = Field(ge=0, le=1)
    confidence: float = Field(ge=0, le=1)
    misconception: str | None = None
    misconception_code: str | None = None
    misconception_category: Literal[
        "procedural_error",
        "conceptual_misunderstanding",
        "notation_confusion",
        "transfer_failure",
        "none",
    ] = "none"


class EvidenceExtraction(BaseModel):
    target_concept: str | None = None
    signals: list[EvidenceSignal] = Field(default_factory=list)
    needs_diagnostic: bool = False
    confidence: float = Field(default=0.5, ge=0, le=1)
    user_still_confused: bool = False


class EvidenceIn(BaseModel):
    concept: str
    signal: Literal["positive", "negative", "neutral"]
    strength: float = Field(ge=0, le=1)
    confidence: float = Field(default=0.7, ge=0, le=1)
    source: str = "user_interaction"


class ModeSwitchIn(BaseModel):
    mode: ModeName


class TrainingOptIn(BaseModel):
    enabled: bool


class MathVerifyIn(BaseModel):
    student_answer: str = Field(min_length=1, max_length=4000)
    expected_answer: str = Field(min_length=1, max_length=4000)
    kind: Literal["numeric", "expression", "equation", "derivative", "integral", "proof_steps"] = "expression"
    variable: str = Field(default="x", pattern=r"^([A-Za-z]|theta)$")
    original_expression: str | None = Field(default=None, max_length=1000)
    proof_steps: list[Annotated[str, Field(max_length=1000)]] | None = Field(default=None, max_length=20)


class ProofVerifyIn(BaseModel):
    theorem: str = Field(min_length=1, max_length=50000)
    proof: str = Field(min_length=1, max_length=100000)
    adapter: Literal["auto", "sympy", "lean"] = "auto"
    timeout_seconds: float = Field(default=5.0, ge=0.25, le=30.0)


class ProviderCredentialIn(BaseModel):
    api_key: str = Field(min_length=4, max_length=5000)
    base_url: str = Field(default="", max_length=500)
    text_model: str = Field(default="", max_length=1600)
    image_models: str = Field(default="", max_length=1200)
    video_models: str = Field(default="", max_length=1200)
    media_provider: str = Field(default="auto", max_length=64)
    enabled: bool = True
    priority: int = Field(default=50, ge=1, le=999)


class CreateArtifactIn(BaseModel):
    conversation_id: int | None = None
    prompt: str = Field(min_length=2, max_length=8000)
    title: str | None = Field(default=None, max_length=160)
    offline_mode: Literal["auto", "prefer", "only"] | None = None
