from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from ..ai.model_router import ModelTask
from ..models import Conversation
from ..schemas import EvidenceExtraction


@dataclass
class TurnContext:
    db: Session
    user_id: int
    conv: Conversation
    message: str
    history: str
    mastery: dict[str, float]
    confidence: dict[str, float]
    extraction: EvidenceExtraction
    last_diagnostic_result: dict[str, Any] | None = None
    exam_minutes_remaining: int | None = None
    input_context: Any = None
    context_id: int | None = None
    observations: list[dict] = field(default_factory=list)
    user_message_id: int | None = None


@dataclass
class TurnPlan:
    engine: str
    phase: str
    static_reply: str | None = None
    task: ModelTask | None = None
    system_prompt: str | None = None
    user_prompt: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    intervention_type: str = "response"

    @property
    def needs_generation(self) -> bool:
        return bool(self.task and self.system_prompt is not None and self.user_prompt is not None)


class BaseEngine:
    name = "base"

    async def plan(self, ctx: TurnContext) -> TurnPlan:
        raise NotImplementedError
