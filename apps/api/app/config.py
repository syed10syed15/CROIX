from functools import lru_cache
from pathlib import Path
import os
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Croix API"
    app_env: str = "development"
    api_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./croix.db"
    sqlite_busy_timeout_seconds: float = 15.0
    redis_url: str = ""
    cors_origins: str = "http://localhost:5173"
    public_web_url: str = "http://localhost:5173"

    jwt_secret: str = "dev-only-change-me-please-32-bytes-minimum"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 15
    refresh_token_days: int = 30
    cookie_secure: bool = False
    cookie_samesite: str = "lax"
    allow_demo_user: bool = True

    # AI routing. `mock` is safe for local/tests without keys. Use `router` in real dev/prod.
    llm_provider: str = "mock"  # mock | router | groq | gemini | openai | xeno_local

    # Optional future fine-tuned Xeno Math adapter served behind an OpenAI-compatible API.
    # Disabled by default until a trained adapter passes evaluation gates.
    xeno_local_enabled: bool = False
    xeno_local_base_url: str = ""
    xeno_local_api_key: str = ""
    xeno_local_model: str = "xeno-math"
    xeno_local_timeout_seconds: float = 30.0
    xeno_local_require_evaluation: bool = True
    model_call_timeout_seconds: float = 65.0
    model_route_timeout_seconds: float = 100.0
    auto_create_schema: bool = True
    planner_advisor_enabled: bool = True
    # Demo-only bypass: generate the learner-facing reply directly with Groq, then Gemini fallback.
    # This preserves the normal Xeno intelligence pipeline when disabled.
    xeno_demo_direct_llm: bool = False
    universal_learning_enabled: bool = True
    # BYOK keys are encrypted at rest. Set a stable dedicated secret in production.
    provider_key_encryption_secret: str = ""
    # Hugging Face Inference Providers power XENO's pluggable image/video path.
    # Optional server-owned keys. User BYOK credentials remain separate and encrypted per account.
    openrouter_api_key: str = ""
    openrouter_text_model: str = "openrouter/free"
    openrouter_vision_models: str = "openrouter/free"
    nvidia_api_key: str = ""
    nvidia_text_model: str = "nvidia/nemotron-3.5-lightning-30b-a3b,openai/gpt-oss-20b,google/gemma-4-31b-it"
    nvidia_vision_models: str = "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning,nvidia/nemotron-nano-12b-v2-vl"
    mistral_api_key: str = ""
    mistral_text_model: str = "mistral-small-latest"
    deepseek_api_key: str = ""
    deepseek_text_model: str = "deepseek-flash"
    qwen_api_key: str = ""
    qwen_text_model: str = "qwen-plus"
    huggingface_token: str = ""
    huggingface_text_model: str = "openai/gpt-oss-120b:fastest"
    huggingface_media_provider: str = "auto"
    huggingface_image_models: str = "black-forest-labs/FLUX.1-schnell,ByteDance/Hyper-SD,Qwen/Qwen-Image"
    huggingface_video_models: str = "Lightricks/LTX-Video-0.9.8-13B-distilled,Wan-AI/Wan2.1-T2V-1.3B,tencent/HunyuanVideo"
    generated_artifact_dir: str = "generated_artifacts"

    # Offline Capability Router. `auto` uses cloud first and local models as a fallback;
    # `prefer` tries local models first; `only` never calls cloud providers.
    croix_offline_mode: str = "auto"  # auto | prefer | only
    ollama_enabled: bool = True
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_chat_model: str = "qwen2.5:7b"
    ollama_vision_model: str = "qwen2.5vl:3b"
    ollama_timeout_seconds: float = 90.0
    llamacpp_enabled: bool = False
    llamacpp_base_url: str = "http://127.0.0.1:8080/v1"
    llamacpp_chat_model: str = "local-model"
    llamacpp_vision_model: str = "local-model"
    local_whisper_enabled: bool = False
    local_whisper_base_url: str = "http://127.0.0.1:8081/v1"
    local_whisper_model: str = "whisper-1"
    local_whisper_timeout_seconds: float = 120.0
    local_sd_enabled: bool = False
    local_sd_base_url: str = "http://127.0.0.1:7860"
    local_sd_timeout_seconds: float = 180.0
    local_video_enabled: bool = False
    local_video_endpoint: str = ""
    local_video_timeout_seconds: float = 300.0
    planner_advisor_timeout_seconds: float = 12.0
    auth_rate_limit_hour: int = 20

    groq_api_key: str = ""
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_reasoning_model: str = "openai/gpt-oss-120b"
    groq_structured_model: str = "qwen/qwen3.8-27b"
    groq_transcription_model: str = "whisper-large-v3-turbo"
    groq_timeout_seconds: float = 30.0
    groq_max_retries: int = 2
    groq_max_output_tokens: int = 1200

    gemini_api_key: str = ""
    gemini_chat_model: str = "gemini-3.8-flash"
    gemini_classifier_model: str = "gemini-3.8-flash"
    gemini_multimodal_model: str = "gemini-3.8-flash"
    gemini_timeout_seconds: float = 60.0
    gemini_max_retries: int = 4
    gemini_thinking_level: str = "low"

    openai_api_key: str = ""
    openai_chat_model: str = "gpt-5.6-terra"
    openai_classifier_model: str = "gpt-5.6-luna"
    openai_fallback_model: str = "gpt-5.6-luna"
    openai_timeout_seconds: float = 30.0
    openai_max_retries: int = 2

    monthly_ai_budget_usd: float = 25.0

    # Tutoring policy defaults.
    routing_confidence_threshold: float = 0.75
    target_confidence_threshold: float = 0.70
    curious_diagnostic_budget: int = 5
    curious_repair_cycles: int = 2
    exam_diagnostics_per_gap: int = 1
    exam_repair_attempts: int = 1
    max_history_messages: int = 10
    multimodal_max_bytes: int = 10 * 1024 * 1024

    # Training data is opt-in only.
    training_capture_enabled: bool = False

    # Optional Google Classroom / Drive connector.
    google_client_id: str = ""
    google_client_secret: str = ""
    google_oauth_redirect_url: str = "http://127.0.0.1:8000/api/v1/connected-apps/google/callback"

    email_provider: str = "console"
    resend_api_key: str = ""
    email_from: str = "Croix <noreply@example.com>"

    sentry_dsn: str = ""
    sentry_traces_sample_rate: float = 0.05

    rate_limit_anon_hour: int = 5
    rate_limit_user_day: int = 100

    model_config = SettingsConfigDict(env_file=(Path(__file__).resolve().parents[3] / ".env", Path(__file__).resolve().parents[1] / ".env"), extra="ignore", case_sensitive=False)

    @model_validator(mode="after")
    def validate_production(self):
        if self.app_env == "production":
            if len(self.jwt_secret) < 32 or any(x in self.jwt_secret.lower() for x in ("dev-", "change", "replace")):
                raise ValueError("Production requires a generated JWT_SECRET of at least 32 characters")
            if self.allow_demo_user or not self.cookie_secure:
                raise ValueError("Production requires ALLOW_DEMO_USER=false and COOKIE_SECURE=true")
            if "*" in self.cors_list or not self.public_web_url.startswith("https://"):
                raise ValueError("Production requires explicit CORS origins and an HTTPS public URL")
            if not self.redis_url:
                raise ValueError("Production requires shared Redis rate limiting")
            if self.email_provider == "console" or not self.resend_api_key:
                raise ValueError("Production requires a configured email delivery service")
            if self.llm_provider == "mock":
                raise ValueError("Mock models are for development/test only")
            self.auto_create_schema = False
        return self

    @property
    def cors_list(self) -> list[str]:
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
