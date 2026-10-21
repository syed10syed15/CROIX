from __future__ import annotations

from .base import ProofVerificationResult
from .lean_adapter import LeanCLIAdapter
from .sympy_adapter import SymPyDerivationAdapter


class ProofService:
    def __init__(self):
        self.adapters = {
            "sympy": SymPyDerivationAdapter(),
            "lean": LeanCLIAdapter(),
        }

    def capabilities(self) -> dict:
        return {name: {"available": adapter.available(), "adapter": adapter.name} for name, adapter in self.adapters.items()}

    def verify(self, *, theorem: str, proof: str, adapter: str = "auto", timeout_seconds: float = 5.0) -> ProofVerificationResult:
        if adapter == "auto":
            # Formal Lean source is selected when explicitly shaped like a Lean theorem;
            # school-style line derivations use SymPy.
            if ("theorem " in theorem or "example " in theorem) and self.adapters["lean"].available():
                adapter = "lean"
            else:
                adapter = "sympy"
        if adapter not in self.adapters:
            return ProofVerificationResult(False, "unsupported", adapter, f"Unknown proof adapter: {adapter}")
        return self.adapters[adapter].verify(theorem=theorem, proof=proof, timeout_seconds=timeout_seconds)


proof_service = ProofService()
