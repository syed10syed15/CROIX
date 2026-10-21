"""Narrow, auditable extraction of concrete math from the newest learner turn.

This is not general semantic grading. Algebraic assertions are verified from
their source; a repeated-groups rubric additionally checks counts/representation.
Unsupported or ambiguous prose produces no accepted evidence.
"""
import hashlib
import json
import re
from dataclasses import replace

from ..diagnostics.engine import create_attempt, resolve_attempt
from ..diagnostics.generation import ProbeCandidate, candidate_spec
from ..knowledge import ancestors
from ..math.verifier import verify_math
from ..models import Evidence, DiagnosticAttempt, InterventionRecord
from .evidence_engine import apply_diagnostic_result, record_misconception, record_counterevidence
from .session_state import read_session_data, write_session_data
from .reasoning import check_steps

NUMBERS = dict(zip("zero one two three four five six seven eight nine ten eleven twelve".split(), range(13)))
TOKEN = r"(?:\d+(?:\.\d+)?|[a-z](?![a-z])|[()+*/^=\-])"
MATH = re.compile(r"(?<![a-z])"+TOKEN+r"(?:\s*"+TOKEN+r")*")
GROUP = re.compile(r"^(-?\d+)\*?\(([a-z])\+(-?\d+)\)$")


def clean(text):
    return text.lower().replace("’", "'").replace("×", "*").replace("²", "^2").replace("³", "^3").replace("−", "-")


def fragments(text):
    return [m.group().strip().rstrip(".") for m in MATH.finditer(clean(text))
            if any(c in m.group() for c in "+-*/^=()") and any(c.isdigit() for c in m.group())]


def canonical_source(source):
    return re.sub(r"\s+", "", clean(source).replace("**", "^")).replace("*", "")


def references_source(message, source):
    if not source:
        return False
    expected = canonical_source(source)
    return any(canonical_source(part if "=" in source else part.split("=", 1)[0]) == expected
               for part in fragments(message))


def repeated_groups(message, source, answer):
    compact = source.replace(" ", "")
    match = GROUP.fullmatch(compact)
    if not match: return False
    n, variable, constant = int(match[1]), match[2], int(match[3])
    text = clean(message)
    for word, number in NUMBERS.items(): text = re.sub(r"\b"+word+r"\b", str(number), text)
    # Negated, reported-other-person, quoted and hypothetical claims are not assertions.
    if any(x in text for x in ("not ", "teacher said", "someone said", "suppose", "what if")): return False
    groups = re.search(rf"\b{n}\s+(?:copies|groups)\s+of\s+(?:the\s+)?(?:whole\s+)?(?:quantity\s+)?", text)
    explicit_terms = re.search(rf"\b{n}\s+{variable}'?s?\b", text) and re.search(rf"\b{n}\s+{constant}'?s?\b", text)
    repeated = "+".join([f"({variable}+{constant})"]*n) if 1 <= n <= 12 else ""
    has_sum = bool(repeated and repeated in text.replace(" ", ""))
    return bool(groups and (explicit_terms or has_sum) and verify_math(answer, source, variable=variable).passed)


def first_term_only(source, answer, variable="x"):
    match = GROUP.fullmatch(source.replace(" ", ""))
    if not match: return False
    wrong = f"{match[1]}*{match[2]}+{match[3]}"
    return verify_math(answer, wrong, variable=variable).passed


def inferred_target(message):
    parts = fragments(message)
    if any("^2" in p and "=" in p for p in parts): return "quadratics"
    if any("(" in p and ")" in p and re.search(r"\d\s*\*?\s*\(", p) for p in parts):
        if any("=" in p and not re.search(r"[a-z]", p.split("=", 1)[1]) for p in parts): return "linear-equations"
        return "distributive-property"
    if any("=" in p and re.search(r"[a-z]", p) for p in parts): return "linear-equations"
    return None


def _record(db, user_id, conv, message_id, source, answer, concept, operation, *,
            quote, evidence_kind="procedural", assistance=0, variable="x", steps=None, now=None):
    result = verify_math(answer, "", kind="probe_"+operation, variable=variable, original_expression=source)
    if result.error or result.normalized_expected is None: return None
    context = read_session_data(conv)
    if (result.passed and context.get("repair_delivered") and context.get("repair_concept") == concept
            and canonical_source(context.get("last_math_source", "")) == canonical_source(source)):
        evidence_kind, assistance = "error_correction", max(1, assistance)
    # A source and independently computed answer define a rubric, including for a wrong learner answer.
    candidate = ProbeCandidate(target_concept=concept, operation=operation, source=source,
        expected_answer=result.normalized_expected, variable=variable, difficulty=.4)
    key = "learner-example-"+hashlib.sha256((concept+"|"+canonical_source(source)).encode()).hexdigest()[:24]
    spec = replace(candidate_spec(candidate, key), evidence_kind=evidence_kind)
    attempt = create_attempt(db, user_id, conv.id, conv.mode, spec)
    attempt.assistance = assistance
    attempt.purpose = evidence_kind
    prior = db.query(Evidence).filter_by(user_id=user_id,concept_slug=concept,accepted=True).order_by(Evidence.id.desc()).first()
    intervention = db.query(InterventionRecord).filter_by(user_id=user_id,conversation_id=conv.id,concept_slug=concept).order_by(InterventionRecord.id.desc()).first()
    if prior: attempt.pre_evidence_id=prior.id
    if intervention: attempt.intervention_id=intervention.id
    reasoning = check_steps(spec, steps or [])
    errors = [item for item in reasoning if item["passed"] is False]
    # A correct endpoint cannot validate an invalid derivation. Keep the parent
    # uncertain and attribute only the independently checked failing transition.
    passed = None if errors else result.passed
    resolve_attempt(attempt, answer, passed=passed, score=None if passed is None else float(passed), method=result.method)
    code = "distribution-first-term-only" if concept == "distributive-property" and not result.passed and first_term_only(source, answer, variable) else None
    # Concrete learner-provided assertions receive lower strength than independent server challenges.
    details={"attempt_id": attempt.id, "item_key": key, "item_hash": attempt.fingerprint, "item_family": spec.family,
            "evidence_kind": evidence_kind, "difficulty": spec.difficulty, "assistance": assistance,
            "quote": quote, "verification": result.to_dict(), "source_expression": source,
            "provenance": "learner_concrete_assertion_independently_checked", "rubric_version": "concrete-math-v1",
            "reasoning_checks": reasoning}
    apply_diagnostic_result(db, user_id, concept, passed, None if passed is None else float(passed), .9 if evidence_kind=="conceptual_explanation" else .6, conv.id, message_id,
        details=details, now=now)
    ev = db.query(Evidence).filter_by(message_id=message_id, concept_slug=concept).first()
    for error in errors:
        if error["concept"] == concept:
            # The same concept's conflicting signals remain neutral for this turn.
            continue
        apply_diagnostic_result(db, user_id, error["concept"], False, 0, .8, conv.id, message_id,
            details={**details,"verification":error["verification"],"checked_transition":error["quote"],
                "attribution_rule":error["attribution_rule"]}, now=now)
    if errors:
        return {"concept": concept,"passed":False,"evidence_ids":[e.id for e in db.query(Evidence).filter_by(message_id=message_id)],
            "attempt_id":attempt.id,"source":source,"answer":answer,"attributed_gap":errors[0]["concept"],
            "evidence_kind":evidence_kind,"reasoning_checks":reasoning}
    if code: record_misconception(db, user_id, concept, code, "conceptual_misunderstanding", .8, evidence_id=ev.id)
    if ev and result.passed: record_counterevidence(db, ev, ("distribution-first-term-only",))
    if ev:
        from .outcomes import measure_outcome
        measure_outcome(db,attempt,ev,spec)
    return {"concept": concept, "passed": result.passed, "evidence_ids": [ev.id], "attempt_id": attempt.id,
            "source": source, "answer": answer, "misconception_code": code, "evidence_kind": evidence_kind,
            "verification": result.to_dict(), "attributed_gap": None}


def observe_concrete(db, user_id, conv, message, message_id, context, *, now=None):
    # Requests to explain an example are instructional context, not a demonstration.
    if context.wants_why or context.wants_diagnostic or context.wants_challenge or context.wants_report:
        return []
    text = clean(message)
    if any(p in text for p in ("my teacher is doing", "teacher said", "someone said", "suppose", "what if", "for example, would")):
        return []
    parts = fragments(message)
    data = read_session_data(conv)
    observations = []
    relevant = {conv.target_concept, *(ancestors(conv.target_concept) if conv.target_concept else [])}
    for attempt in db.query(DiagnosticAttempt).filter_by(user_id=user_id,concept_slug=conv.target_concept):
        relevant.update(json.loads(attempt.spec_json or "{}").get("assessed_concepts",[]))
    seen = {r.concept_slug for r in db.query(Evidence).filter_by(message_id=message_id)}
    def add(source, answer, concept, operation, kind="procedural", assistance=0, variable="x", steps=None):
        if concept not in relevant or concept in seen: return
        row = _record(db, user_id, conv, message_id, source, answer, concept, operation,
            quote=message, evidence_kind=kind, assistance=assistance, variable=variable, steps=steps, now=now)
        if row:
            observations.append(row); seen.add(concept)
            if concept in {"distributive-property", "linear-equations", "quadratics"}:
                data["last_math_source"] = source
                data["last_math_concept"] = concept
    # Distribution identities or a group expression followed by a computed expansion.
    source = next((p.split("=",1)[0] for p in parts if "(" in p and GROUP.fullmatch(p.split("=",1)[0].replace(" ",""))), None)
    if source and not any("=" in p and "(" in p and not re.search(r"[a-z]", p.split("=",1)[1]) for p in parts):
        containing = next(p for p in parts if source in p)
        answer = containing.split("=",1)[1] if "=" in containing else next((p for p in reversed(parts) if p != containing and "(" not in p and re.search(r"[a-z]", p)), "")
        if answer:
            variable = GROUP.fullmatch(source.replace(" ",""))[2]
            kind = "conceptual_explanation" if repeated_groups(message, source, answer) else "procedural"
            add(source, answer, "distributive-property", "expand", kind, variable=variable)
    elif data.get("last_math_concept") == "distributive-property" and parts:
        source = data["last_math_source"]
        answer = next((p for p in reversed(parts) if re.search(r"[a-z]", p) and "=" not in p), "")
        if answer:
            add(source, answer, "distributive-property", "expand", "error_correction", assistance=1)
    # Concrete arithmetic equalities in a rescue boundary check can show the foundation.
    for part in parts[:8]:
        if part.count("=") == 1 and not re.search(r"[a-z]", part):
            left, right = part.split("=")
            concept = "multiplication" if "*" in left else "addition" if "+" in left else "subtraction" if "-" in left else None
            if concept: add(left, right, concept, "evaluate")
    # A stated equation plus its proposed solution is checked against that source.
    equation = next((p for p in parts if p.count("=") == 1 and re.search(r"\d\s*\*?\s*x|x\s*\^", p.split("=")[0])), None)
    if not equation and data.get("last_math_concept") in {"linear-equations", "quadratics"}:
        equation = data.get("last_math_source")
    solutions = [p for p in parts if re.fullmatch(r"x\s*=\s*[-\d+*/ .]+", p)]
    alternatives = len(solutions) > 1 and bool(re.search(r"\bor\b|,", message))
    answer = ", ".join(solutions) if alternatives else solutions[-1] if solutions else None
    if equation and answer and equation != answer:
        concept = "quadratics" if "^2" in equation else "linear-equations"
        kind = "error_correction" if data.get("repair_delivered") else "procedural"
        equation_steps = [p for p in parts if p.count("=")==1 and "x" in p]
        if not equation_steps or equation_steps[0] != equation:
            equation_steps = [equation, *equation_steps]
        if alternatives:
            # A set of alternative roots is one endpoint, not x=2 -> x=3.
            # Preserve any earlier algebraic transitions for their own checks.
            equation_steps = [p for p in equation_steps if p not in solutions]
        add(equation, answer, concept, "solve", kind, assistance=int(kind=="error_correction"), steps=equation_steps)
    write_session_data(conv, data)
    return observations


def answer_from_message(message, spec):
    """Strip surrounding prose only when a unique appropriate mathematical span exists."""
    parts = fragments(message)
    if spec.answer_kind == "equation":
        answers = [p for p in parts if re.match(rf"{spec.variable}\s*=", p)]
        if len(answers) > 1 and re.search(r"\bor\b|,", message):
            return ", ".join(answers)
        if answers: return answers[-1]
    if spec.answer_kind == "expression":
        identities = [p.split("=", 1)[1] for p in parts if p.count("=") == 1
                      and spec.source_expression and canonical_source(p.split("=", 1)[0]) == canonical_source(spec.source_expression)]
        if identities:
            return identities[-1]
        answers = [p for p in parts if p != spec.source_expression and "=" not in p]
        if answers: return answers[-1]
    return message.strip()
