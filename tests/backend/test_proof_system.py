import sys
sys.path.insert(0, "apps/api")

from app.proofs.service import ProofService


def test_sympy_derivation_adapter():
    service = ProofService()
    result = service.verify(theorem="x=3", proof="2*x + 4 = 10\n2*x = 6\nx = 3", adapter="sympy")
    assert result.passed
    bad = service.verify(theorem="x=3", proof="2*x + 4 = 10\n2*x = 14\nx = 7", adapter="sympy")
    assert not bad.passed


def test_lean_adapter_fails_safely_when_unavailable():
    service = ProofService()
    result = service.verify(theorem="theorem t : 1 = 1 := by", proof="  rfl", adapter="lean", timeout_seconds=.5)
    if not service.adapters["lean"].available():
        assert result.status == "unavailable"
        assert not result.passed
