"""Conservative diagnostic grading with an explicit abstention outcome."""
from __future__ import annotations
from dataclasses import dataclass, field
import re
from .question_bank import DiagnosticSpec
from ..math.verifier import verify_math


@dataclass
class Evaluation:
    passed: bool | None
    score: float | None
    confidence: float
    method: str
    misconception_code: str | None = None
    misconception_category: str = "conceptual_misunderstanding"
    feedback: str = ""
    verification: dict = field(default_factory=dict)

    @property
    def status(self):
        return "uncertain" if self.passed is None else "pass" if self.passed else "fail"


def text_form(text):
    return re.sub(r"\s+", " ", text.lower().strip().rstrip('.!'))


async def evaluate_diagnostic(spec: DiagnosticSpec, answer: str) -> Evaluation:
    if spec.answer_kind in {"numeric", "expression", "equation", "derivative", "integral"}:
        kind = spec.required_form or spec.answer_kind
        if kind == "numeric":
            kind = "numeric_result"
        elif kind == "equation" and not any(op in spec.expected for op in ("<", ">", "!=")):
            kind = "solved_equation"
        result = verify_math(answer, spec.expected, kind=kind,
            variable=spec.variable,
            original_expression=spec.source_expression if spec.answer_kind in {"derivative", "integral"} else None)
        passed = None if result.error else result.passed
        code = None
        if passed is False:
            for wrong, candidate in spec.error_answers:
                if verify_math(answer, wrong, kind=spec.answer_kind).passed:
                    code = candidate
                    break
        return Evaluation(passed, result.score if passed is not None else None,
            1.0 if passed is not None else 0.0, result.method, code,
            spec.misconception_category,
            result.error or ("Answer verified against this rubric." if passed else "This answer does not satisfy the question's rubric."),
            result.to_dict())
    normalized = text_form(answer)
    # Exact, authored short-answer rubrics only. Negations/keyword salads abstain.
    if normalized in {text_form(x) for x in spec.accepted_text}:
        return Evaluation(True, 1, .8, "authored_short_answer", feedback="Matched the authored short-answer rubric.",
                          verification={"scope": "short_answer_only", "reasoning_demonstrated": False})
    opposite = {"yes":"no", "no":"yes", "true":"false", "false":"true",
                "increasing":"decreasing", "maximum":"minimum", "negative":"positive"}
    if spec.accepted_text and normalized == opposite.get(spec.expected):
        return Evaluation(False, 0, .8, "authored_short_answer", feedback="Opposite of the authored answer.")
    return Evaluation(None, None, 0, "unverified_conceptual",
        feedback="I cannot reliably grade that explanation with the current rubric. Please show a concrete calculation or try another probe.")
