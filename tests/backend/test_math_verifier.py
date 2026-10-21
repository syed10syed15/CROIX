import sys
sys.path.insert(0, "apps/api")

from app.math.verifier import verify_math


def test_symbolic_equivalence():
    assert verify_math("(x+1)^2", "x^2+2x+1", kind="expression").passed


def test_equation_solution_equivalence():
    assert verify_math("x=5", "x=5", kind="equation").passed
    assert verify_math("5", "x=5", kind="equation").passed


def test_linear_equation_regression_rejects_wrong_values():
    # Regression for v2 symbol-assumption bug: parsed x and solved x must be same object.
    assert verify_math("x=5", "x=5", kind="equation").passed
    assert not verify_math("x=25", "x=5", kind="equation").passed
    assert not verify_math("x=15", "x=5", kind="equation").passed
    assert not verify_math("25", "x=5", kind="equation").passed


def test_equation_multiple_solutions():
    assert verify_math("x=2, x=3", "{2,3}", kind="equation").passed
    assert verify_math("2 or 3", "x=2, x=3", kind="equation").passed
    assert not verify_math("x=-2, x=3", "x=2, x=3", kind="equation").passed


def test_inequality_solution_equivalence():
    assert verify_math("x > 2", "2 < x", kind="equation").passed
    assert not verify_math("x >= 2", "x > 2", kind="equation").passed


def test_derivative_answer():
    assert verify_math("6*x*(x^2+1)^2", "6*x*(x^2+1)^2", kind="derivative").passed
    assert not verify_math("3*(x^2+1)^2", "6*x*(x^2+1)^2", kind="derivative").passed
    assert verify_math("2*x", "2*x", kind="derivative", original_expression="x^2").passed
    assert not verify_math("x", "x", kind="derivative", original_expression="x^2").passed


def test_antiderivative_ignores_constant():
    assert verify_math("x^3/3 + 7", "x^3/3", kind="integral").passed


def test_proof_steps_are_labeled_non_formal():
    result = verify_math("x+x\n2*x", "", kind="proof_steps", proof_steps=["x+x", "2*x"])
    assert result.passed
    assert "not full formal" in result.details["warning"]


def test_equation_steps_preserve_solution_set():
    result = verify_math("", "", kind="proof_steps", proof_steps=["2*x + 4 = 10", "2*x = 6", "x = 3"])
    assert result.passed
    bad = verify_math("", "", kind="proof_steps", proof_steps=["2*x + 4 = 10", "2*x = 14", "x = 7"])
    assert not bad.passed
