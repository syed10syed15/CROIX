from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, asdict


@dataclass
class ProofVerificationResult:
    passed: bool
    status: str
    adapter: str
    message: str
    score: float = 0.0
    stdout: str = ""
    stderr: str = ""
    elapsed_ms: float = 0.0
    details: dict | None = None

    def to_dict(self) -> dict:
        return asdict(self)


class ProofAdapter(ABC):
    name: str

    @abstractmethod
    def available(self) -> bool: ...

    @abstractmethod
    def verify(self, *, theorem: str, proof: str, timeout_seconds: float = 5.0) -> ProofVerificationResult: ...
