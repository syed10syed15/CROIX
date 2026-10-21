from __future__ import annotations

import time

from .base import ProofAdapter, ProofVerificationResult
from ..math.verifier import verify_math


class SymPyDerivationAdapter(ProofAdapter):
    """Checks equality-preserving algebraic derivations.

    This is intentionally not advertised as a theorem prover. It is useful for
    school algebra/calculus derivations where every line should remain equivalent.
    """

    name = "sympy_derivation"

    def available(self) -> bool:
        return True

    def verify(self, *, theorem: str, proof: str, timeout_seconds: float = 5.0) -> ProofVerificationResult:
        started = time.perf_counter()
        steps = [x.strip() for x in proof.splitlines() if x.strip()]
        result = verify_math(proof, theorem, kind="proof_steps", proof_steps=steps, timeout_seconds=timeout_seconds)
        return ProofVerificationResult(
            passed=result.passed,
            status="verified" if result.passed else "unknown" if result.error else "invalid",
            adapter=self.name,
            message="All transitions preserve equivalence and the final line matches the requested statement." if result.passed else result.error or "A transition or the final statement could not be verified.",
            score=result.score,
            elapsed_ms=(time.perf_counter() - started) * 1000,
            details=result.details,
        )
