from __future__ import annotations

from dataclasses import dataclass, asdict
import os
import re
from typing import Iterable

import sympy as sp
from .safe_parser import parse_math, symbols


@dataclass
class VerificationResult:
    passed: bool
    score: float
    method: str
    normalized_student: str | None = None
    normalized_expected: str | None = None
    error: str | None = None
    details: dict | None = None

    @property
    def status(self) -> str:
        return "unknown" if self.error else "verified" if self.passed else "incorrect"

    def to_dict(self) -> dict:
        return {**asdict(self), "status": self.status}


def _clean(s: str) -> str:
    s = (s or "").strip()
    s = s.replace("×", "*").replace("÷", "/").replace("−", "-")
    s = s.replace("²", "^2").replace("³", "^3")
    s = s.replace("π", "pi")
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"^(answer\s*[:=]\s*)", "", s, flags=re.I)
    return s


def _local_dict(variable: str = "x") -> dict:
    return symbols(variable)


def _expr(s: str, *, local_dict: dict | None = None):
    return parse_math(_clean(s), local_dict or _local_dict())


def _relational(s: str, *, local_dict: dict):
    s = _clean(s)
    for op in ("<=", ">=", "!=", "<", ">", "="):
        if op in s:
            left, right = s.split(op, 1)
            a, b = _expr(left, local_dict=local_dict), _expr(right, local_dict=local_dict)
            ctor = {"=": sp.Eq, "!=": sp.Ne, "<": sp.Lt, ">": sp.Gt, "<=": sp.Le, ">=": sp.Ge}[op]
            return ctor(a, b, evaluate=False)
    return None


def _equivalent_expr(a: str, b: str, *, variable: str = "x") -> bool:
    local = _local_dict(variable)
    ea, eb = _expr(a, local_dict=local), _expr(b, local_dict=local)
    difference = sp.cancel(ea - eb) if ea.is_rational_function() and eb.is_rational_function() else sp.simplify(ea - eb)
    if difference == 0: return True
    verdict = difference.equals(0)
    if verdict is None: raise ValueError("Symbolic equivalence is undecidable within this verifier scope")
    return bool(verdict)


def _split_solution_tokens(text: str, variable: str) -> list[str] | None:
    """Parse common learner solution-list notation without using unsafe eval.

    Supported examples: `x=2 or x=3`, `x=2, x=3`, `{2, 3}`, `2,3`.
    Returns None when the answer is better interpreted as one relational/expression.
    """
    s = _clean(text)
    lower = s.lower()
    if any(op in s for op in ("<=", ">=", "<", ">")):
        return None
    s = s.strip("{}[]() ")
    s = re.sub(r"\b(or|and)\b", ",", s, flags=re.I)
    if "," not in s:
        return None
    parts = [p.strip() for p in s.split(",") if p.strip()]
    if len(parts) < 2:
        return None
    out = []
    for part in parts:
        if "=" in part:
            lhs, rhs = [p.strip() for p in part.split("=", 1)]
            if lhs == variable:
                out.append(rhs)
            elif rhs == variable:
                out.append(lhs)
            else:
                return None
        else:
            out.append(part)
    return out


def _solution_set(text: str, *, variable: str, domain=sp.S.Reals):
    local = _local_dict(variable)
    x = local[variable]
    tokens = _split_solution_tokens(text, variable)
    if tokens:
        return sp.FiniteSet(*[_expr(t, local_dict=local) for t in tokens])

    rel = _relational(text, local_dict=local)
    if rel is None:
        # Bare numeric/expression response means x = expression.
        return sp.FiniteSet(_expr(text, local_dict=local))

    if isinstance(rel, sp.Equality):
        result = sp.solveset(rel, x, domain=domain)
        if result.has(sp.ConditionSet):
            raise ValueError("Equation could not be resolved")
        return result
    if isinstance(rel, sp.Unequality):
        return sp.solve_univariate_inequality(rel, x, relational=False, domain=domain)
    return sp.solve_univariate_inequality(rel, x, relational=False, domain=domain)


def _equivalent_relational(a: str, b: str, variable: str) -> tuple[bool, object, object]:
    sa = _solution_set(a, variable=variable)
    sb = _solution_set(b, variable=variable)
    try:
        equivalent = bool(sa == sb or sp.simplify(sp.SymmetricDifference(sa, sb)) == sp.EmptySet)
    except Exception:
        equivalent = bool(sa == sb)
    return equivalent, sa, sb


def _proof_step_equivalence(steps: Iterable[str], variable: str = "x") -> tuple[list[bool], list[dict]]:
    checks: list[bool] = []
    details: list[dict] = []
    local = _local_dict(variable)
    for left, right in zip(steps, list(steps)[1:]):
        ok = False
        reason = "not equivalent"
        unsupported = False
        try:
            lrel = _relational(left, local_dict=local)
            rrel = _relational(right, local_dict=local)
            if lrel is not None or rrel is not None:
                ok, lset, rset = _equivalent_relational(left, right, variable)
                reason = f"solution sets: {lset} vs {rset}"
            else:
                ok = _equivalent_expr(left, right, variable=variable)
                reason = "symbolically equivalent" if ok else "symbolically non-equivalent"
        except Exception as exc:
            reason = str(exc)
            unsupported = True
            ok = False
        checks.append(ok)
        details.append({"from": left, "to": right, "passed": ok, "reason": reason, "unsupported": unsupported})
    return checks, details


def _verify_math(
    student_answer: str,
    expected_answer: str,
    *,
    kind: str = "expression",
    variable: str = "x",
    original_expression: str | None = None,
    proof_steps: list[str] | None = None,
) -> VerificationResult:
    try:
        local = _local_dict(variable)
        if kind in {"numeric_result", "solved_equation"}:
            base_kind = "numeric" if kind == "numeric_result" else "equation"
            result = _verify_math(student_answer, expected_answer, kind=base_kind, variable=variable)
            if result.error or not result.passed:
                return result
            answer = _clean(student_answer)
            if kind == "numeric_result":
                numeral = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)"
                complete = bool(re.fullmatch(rf"{numeral}(?:\s*/\s*{numeral})?", answer.strip("() ")))
            else:
                tokens = _split_solution_tokens(answer, variable)
                if tokens is not None:
                    complete = all(not _expr(token, local_dict=local).free_symbols for token in tokens)
                elif "=" in answer:
                    left, right = (part.strip() for part in answer.split("=", 1))
                    complete = ((left == variable and not _expr(right, local_dict=local).free_symbols)
                                or (right == variable and not _expr(left, local_dict=local).free_symbols))
                else:
                    complete = not _expr(answer, local_dict=local).free_symbols
            result.details = {**(result.details or {}), "task_complete": complete,
                              "mathematically_equivalent": True}
            if not complete:
                result.passed, result.score = False, 0.0
                result.error = ("The work is equivalent but unfinished. Give the calculated value."
                                if kind == "numeric_result" else
                                "The equation is equivalent but unfinished. Isolate the variable and give all solutions.")
            return result
        if kind.startswith("probe_"):
            # Independent solution of a bounded source, not generator self-agreement.
            operation = kind[6:]
            x = local[variable]
            source = original_expression or ""
            for side in source.split("="):
                unevaluated = parse_math(_clean(side), local, evaluate=False)
                if any(isinstance(node,sp.Pow) and node.exp.is_negative and node.base.free_symbols for node in sp.preorder_traversal(unevaluated)):
                    raise ValueError("Generated probes cannot hide variable-domain restrictions")
            answer_check = None
            if operation == "solve":
                rel = _relational(source, local_dict=local)
                if not isinstance(rel, sp.Equality): raise ValueError("An equation is required")
                expr = rel.lhs - rel.rhs
            else:
                expr = _expr(source, local_dict=local)
            if expr.free_symbols - {x} or not expr.is_polynomial(x):
                raise ValueError("Generated probes require univariate polynomials with real numeric coefficients")
            poly = sp.Poly(expr, x)
            if poly.degree() > 5 or any(not c.is_Rational or abs(c) > 100000 for c in poly.all_coeffs()):
                raise ValueError("Generated probe exceeds polynomial scope")
            if operation == "solve":
                if not 1 <= poly.degree() <= 2: raise ValueError("Only linear/quadratic solve probes are supported")
                solution = sp.solveset(expr, x, domain=sp.S.Reals)
                if not isinstance(solution, sp.FiniteSet) or not solution: raise ValueError("Probe must have finite real solutions")
                expected = ", ".join(str(v) for v in sorted(solution, key=sp.default_sort_key))
                answer_check = _verify_math(student_answer, expected, kind="solved_equation", variable=variable)
                passed = answer_check.passed
            elif operation == "expand":
                if poly.degree() > 3 or "(" not in source: raise ValueError("Expansion requires a product with brackets")
                expected = str(sp.expand(expr))
                answer_check = _verify_math(student_answer, expected, kind="expanded", variable=variable)
                passed = answer_check.passed
            elif operation == "factor":
                if not 2 <= poly.degree() <= 3: raise ValueError("Factoring requires degree 2 or 3")
                expected = str(sp.factor(expr))
                passed = _verify_math(student_answer, expected, kind="factored", variable=variable).passed
            elif operation == "evaluate":
                if expr.free_symbols: raise ValueError("Arithmetic evaluation cannot contain variables")
                expected = str(sp.cancel(expr))
                answer_check = _verify_math(student_answer, expected, kind="numeric_result", variable=variable)
                passed = answer_check.passed
            elif operation == "derivative":
                expected = str(sp.diff(expr, x))
                passed = _equivalent_expr(student_answer, expected, variable=variable)
            else:
                raise ValueError("Unsupported generated probe operation")
            return VerificationResult(passed, float(passed), "independent_"+kind,
                normalized_expected=expected,
                error=answer_check.error if answer_check else None,
                details={"source": source, "domain": "real", "source_solved_independently": True,
                         "polynomial_degree": int(poly.degree()) if expr != 0 else 0})
        if kind == "numeric" and (_expr(student_answer, local_dict=local).free_symbols or _expr(expected_answer, local_dict=local).free_symbols):
            raise ValueError("Numeric answer must not contain variables")
        if kind == "numeric":
            passed = _equivalent_expr(student_answer, expected_answer, variable=variable)
            return VerificationResult(passed, 1.0 if passed else 0.0, "sympy_numeric", str(_expr(student_answer, local_dict=local)), str(_expr(expected_answer, local_dict=local)))

        if kind in {"expression", "derivative", "factored", "expanded"}:
            passed = _equivalent_expr(student_answer, expected_answer, variable=variable)
            details = {"domain_policy": "common_real_domain", "limitation": "Expression equivalence on the common real domain; excluded points are not a domain-completeness proof."}
            if kind == "factored":
                form = _expr(student_answer, local_dict=local)
                if len(form.free_symbols) > 1 or not form.is_polynomial(local[variable]):
                    raise ValueError("Factored-form rubric supports univariate polynomials only")
                passed = passed and isinstance(form, (sp.Mul, sp.Pow)) and sp.factor(form) == form
                details["required_form"] = "factored"
            if kind == "expanded":
                raw = parse_math(_clean(student_answer), local, evaluate=False)
                # Inspect before simplification: automatically distributing a
                # numeric coefficient must not count as learner work.
                unexpanded = any(
                    (isinstance(node, sp.Mul) and any(isinstance(arg, sp.Add) and arg.free_symbols for arg in node.args))
                    or (isinstance(node, sp.Pow) and isinstance(node.base, sp.Add) and node.base.free_symbols and node.exp != 1)
                    for node in sp.preorder_traversal(raw))
                details["required_form"] = "expanded"
                if passed and unexpanded:
                    return VerificationResult(False, 0, "sympy_expanded",
                        error="The expression is equivalent but still needs to be expanded.",
                        details={**details, "mathematically_equivalent": True, "task_complete": False})
                passed = passed and not unexpanded
            if kind == "derivative" and original_expression:
                expected_from_source = sp.diff(_expr(original_expression, local_dict=local), local[variable])
                source_ok = bool(sp.simplify(_expr(student_answer, local_dict=local) - expected_from_source) == 0)
                passed = passed and source_ok
                details = {"verified_against_original_expression": True, "source_derivative": str(expected_from_source)}
            return VerificationResult(passed, 1.0 if passed else 0.0, f"sympy_{kind}", str(_expr(student_answer, local_dict=local)), str(_expr(expected_answer, local_dict=local)), details=details)

        if kind == "equation":
            passed, sa, sb = _equivalent_relational(student_answer, expected_answer, variable)
            return VerificationResult(
                passed,
                1.0 if passed else 0.0,
                "sympy_solution_set",
                _clean(student_answer),
                _clean(expected_answer),
                details={"student_solution_set": str(sa), "expected_solution_set": str(sb)},
            )

        if kind == "integral":
            x = local[variable]
            sa, ea = _expr(student_answer, local_dict=local), _expr(expected_answer, local_dict=local)
            passed = bool(sp.simplify(sp.diff(sa, x) - sp.diff(ea, x)) == 0)
            if original_expression:
                passed = passed and bool(sp.simplify(sp.diff(sa, x) - _expr(original_expression, local_dict=local)) == 0)
            return VerificationResult(passed, 1.0 if passed else 0.0, "sympy_antiderivative", str(sa), str(ea))

        if kind == "proof_steps":
            steps = proof_steps or [line.strip() for line in student_answer.splitlines() if line.strip()]
            if len(steps) < 2:
                return VerificationResult(False, 0.0, "proof_step_equivalence", error="At least two proof/algebra steps are required")
            if len(steps) > 20:
                raise ValueError("At most 20 proof steps are supported")
            checks, step_details = _proof_step_equivalence(steps, variable)
            if expected_answer.strip():
                goal_checks, goal_details = _proof_step_equivalence([steps[-1], expected_answer], variable)
                checks.extend(goal_checks)
                step_details.extend(goal_details)
            if any(step.get("unsupported") for step in step_details):
                return VerificationResult(False, 0, "proof_step_equivalence", error="At least one transition is outside the supported notation or verification scope", details={"steps": step_details})
            score = sum(checks) / len(checks)
            return VerificationResult(
                passed=all(checks),
                score=score,
                method="proof_step_equivalence",
                details={
                    "step_checks": checks,
                    "steps": step_details,
                    "warning": "This verifies algebraic/equation equivalence of steps, not full formal logical proof validity. The first line is an assumed premise. Formal Lean execution is disabled.",
                },
            )

        return VerificationResult(False, 0.0, "unsupported", error=f"Unsupported verification kind: {kind}")
    except Exception as exc:
        return VerificationResult(False, 0.0, "sympy_error", error=str(exc))


def _worker_timeout(timeout_seconds: float | None, platform_name: str | None = None) -> float:
    """Return a bounded verifier worker deadline with a Windows startup allowance."""
    platform_ceiling = 10.0 if (platform_name or os.name) == "nt" else 5.0
    requested = platform_ceiling if timeout_seconds is None else float(timeout_seconds)
    return max(.1, min(platform_ceiling, requested))


def verify_math(student_answer: str, expected_answer: str, *, kind: str = "expression",
                variable: str = "x", original_expression: str | None = None,
                proof_steps: list[str] | None = None, timeout_seconds: float | None = None) -> VerificationResult:
    """Verify in a disposable process with a wall deadline and Unix resource caps."""
    import json
    import subprocess
    import sys
    from pathlib import Path
    payload = dict(student_answer=student_answer, expected_answer=expected_answer, kind=kind,
                   variable=variable, original_expression=original_expression, proof_steps=proof_steps)
    raw = json.dumps(payload)
    if len(raw) > 24000:
        return VerificationResult(False, 0, "input_limit", error="Verification input too large")
    # Windows process startup can occasionally exceed the Unix-tuned 5s wall clock,
    # especially under Defender/OneDrive during a long pytest run. Keep verification
    # bounded, but allow a slightly larger platform-specific ceiling so simple, valid
    # checks do not fail nondeterministically. Explicitly smaller caller deadlines win.
    worker_timeout = _worker_timeout(timeout_seconds)
    try:
        result = subprocess.run([sys.executable, str(Path(__file__).with_name("worker.py"))],
                                input=raw, text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                timeout=worker_timeout, check=False)
        if result.returncode != 0:
            return VerificationResult(False, 0, "worker_error", error="Verification resource limit or worker failure")
        data = json.loads(result.stdout)
        data.pop("status", None)
        return VerificationResult(**data)
    except subprocess.TimeoutExpired:
        return VerificationResult(False, 0, "timeout", error="Mathematical verification timed out")
    except (ValueError, OSError):
        return VerificationResult(False, 0, "worker_error", error="Verifier unavailable")
