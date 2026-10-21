"""Public Lean execution requires a separately isolated verifier service."""
from .base import ProofAdapter, ProofVerificationResult

class LeanCLIAdapter(ProofAdapter):
    name = "lean4"
    def __init__(self, executable=None):
        self.executable = executable
    def available(self):
        return False
    def verify(self, *, theorem, proof, timeout_seconds=5.0):
        return ProofVerificationResult(False, "unavailable", self.name, "Lean execution is disabled until an isolated verifier service is integrated and tested.")
