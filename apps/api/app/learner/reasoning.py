"""Extract narrowly scoped, machine-checkable evidence from learner steps.

Only a derivation anchored to the server's active item can contribute. Attribution
uses a small explicit algebra rubric; arbitrary prose and inferred prerequisites
remain candidate evidence. It does not recover hidden learner reasoning.
"""
from ..math.verifier import verify_math


def submission_parts(message, supplied_steps=None):
    if supplied_steps:
        return message.strip(), list(supplied_steps)
    lines = [line.strip() for line in message.splitlines() if line.strip()]
    if len(lines) >= 2:
        return lines[-1], lines
    return message.strip(), []


def check_steps(spec, steps):
    if len(steps) < 2 or not spec.source_expression: return []
    kind = "equation" if "=" in spec.source_expression else "expression"
    if not verify_math(steps[0], spec.source_expression, kind=kind, variable=spec.variable).passed: return []
    observations = []
    for index, (before, after) in enumerate(zip(steps, steps[1:])):
        result = verify_math("", "", kind="proof_steps", proof_steps=[before, after], variable=spec.variable)
        concept = None
        if spec.concept_slug in {"quadratics", "quadratic-roots"} and "(" in after and ("^2" in before or "**2" in before):
            concept = "factoring-trinomials"
        elif spec.concept_slug in {"linear-equations", "multi-step-equations", "equations-with-fractions"}:
            concept = "distributive-property" if "(" in before and "(" not in after else "equation-balance"
        elif spec.concept_slug in {"factoring", "factoring-trinomials", "distributive-property"}:
            concept = spec.concept_slug
        if concept:
            observations.append({"concept": concept,
                "passed": None if result.error else result.passed,
                "quote": before+"\n"+after, "step_index": index,
                "verification": result.to_dict(), "attribution_rule": "anchored_algebra_transition_v1"})
        if not result.passed: break  # do not grade downstream work built on an invalid line
    # A concept contributes once per message; conflicting signs become neutral.
    grouped = {}
    for observation in observations:
        concept = observation["concept"]
        if concept in grouped and grouped[concept]["passed"] != observation["passed"]:
            observation = {**observation, "passed": None, "attribution_rule": "conflicting_transitions_abstain"}
        grouped[concept] = observation
    return list(grouped.values())
