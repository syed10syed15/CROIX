import sys
sys.path.insert(0, "apps/api")

from app.ai.model_router import ModelRouter, ModelTask
from app.config import settings


def test_model_router_policy():
    old_provider, old_groq, old_gemini = settings.llm_provider, settings.groq_api_key, settings.gemini_api_key
    try:
        settings.llm_provider = "router"
        settings.groq_api_key = "dummy"
        settings.gemini_api_key = "dummy"
        router = ModelRouter()

        evidence = router.route(ModelTask.EVIDENCE_EXTRACTION)
        assert evidence[0].provider == "groq"
        assert evidence[0].model == "qwen/qwen3.8-27b"

        reasoning = router.route(ModelTask.INSTRUCTION)
        assert reasoning[0].provider == "groq"
        assert reasoning[0].model == "openai/gpt-oss-120b"

        multimodal = router.route(ModelTask.MULTIMODAL)
        assert multimodal[0].provider == "gemini"
        assert multimodal[0].model == "gemini-3.8-flash"

        assert router.profile(ModelTask.EVIDENCE_EXTRACTION).structured is True
        assert router.profile(ModelTask.EVIDENCE_EXTRACTION).cost_sensitivity == "high"
        assert router.profile(ModelTask.INSTRUCTION).complexity == "high"
        assert router.profile(ModelTask.EXAM_REPAIR).latency_priority == "high"
        assert router.profile(ModelTask.MULTIMODAL).multimodal is True
    finally:
        settings.llm_provider, settings.groq_api_key, settings.gemini_api_key = old_provider, old_groq, old_gemini
