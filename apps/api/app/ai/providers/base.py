from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import AsyncIterator


@dataclass
class Generation:
    text: str
    provider: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    route_trace: list[dict] = field(default_factory=list)


class LLMProvider(ABC):
    @abstractmethod
    async def generate_text(self, *, system_prompt: str, user_prompt: str, model: str | None = None, safety_identifier: str | None = None) -> Generation: ...

    @abstractmethod
    async def generate_structured(self, *, system_prompt: str, user_prompt: str, schema: dict, schema_name: str, model: str | None = None, safety_identifier: str | None = None) -> tuple[dict, Generation]: ...

    @abstractmethod
    async def stream_text(self, *, system_prompt: str, user_prompt: str, model: str | None = None, safety_identifier: str | None = None) -> AsyncIterator[str]: ...
