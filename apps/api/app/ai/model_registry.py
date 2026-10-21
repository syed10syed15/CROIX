from __future__ import annotations
import json, os
from pathlib import Path

DEFAULT_REGISTRY = Path(__file__).resolve().parents[4] / 'ml' / 'registry' / 'models.json'

def load_model_registry(path: str | None = None) -> dict:
    p=Path(path or os.getenv('XENO_MODEL_REGISTRY', str(DEFAULT_REGISTRY)))
    if not p.exists(): return {"schema_version":1,"models":[],"active_model":None}
    try: return json.loads(p.read_text(encoding='utf-8'))
    except Exception: return {"schema_version":1,"models":[],"active_model":None,"error":"registry_unreadable"}


def local_model_eligible() -> bool:
    from ..config import settings
    if not settings.xeno_local_require_evaluation and settings.app_env != "production":
        return True
    registry = load_model_registry()
    return any(m.get("name") == registry.get("active_model") == settings.xeno_local_model
               and m.get("status") == "active" and m.get("evaluation", {}).get("gates_passed") is True
               and m.get("evaluation", {}).get("human_reviewed") is True
               and m.get("evaluation", {}).get("benchmark_sha256")
               and m.get("artifact_sha256")
               for m in registry.get("models", []))
