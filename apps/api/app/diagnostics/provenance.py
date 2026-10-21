"""Check the persisted generation/verification contract before accepting work."""
import json
from ..models import GeneratedProbe


def generated_provenance(db, attempt):
    """Return verified generator metadata, or raise for an unusable generated item.

    Curated and independently checked learner examples return None. This checks
    integrity/ownership of a server-created record, not a cryptographic proof.
    """
    try:
        spec = json.loads(attempt.spec_json or "{}")
        if not isinstance(spec, dict):
            raise ValueError("Invalid attempt specification")
        generation_id = spec.get("generation_id")
        if generation_id is None and not attempt.question_key.startswith("generated-"):
            return None
        if type(generation_id) is not int:
            raise ValueError("Missing generation identity")
        row = db.get(GeneratedProbe, generation_id)
        if not row or (row.user_id, row.conversation_id, row.question_key, row.concept_slug) != (
                attempt.user_id, attempt.conversation_id, attempt.question_key, attempt.concept_slug):
            raise ValueError("Generated item ownership or identity mismatch")
        saved = json.loads(row.spec_json)
        verification = json.loads(row.verification_json)
        generator = json.loads(row.provenance_json)
        fields = ("key", "concept_slug", "prompt", "expected", "source_expression",
                  "answer_kind", "required_form", "variable", "difficulty", "generation_id")
        if any(saved.get(key) != spec.get(key) for key in fields):
            raise ValueError("Generated item specification changed after verification")
        result = verification.get("result", {})
        if (verification.get("verified") is not True or result.get("passed") is not True
                or result.get("error") or not verification.get("method", "").startswith("independent_probe_")
                or result.get("method") != verification.get("method")
                or result.get("details", {}).get("source_solved_independently") is not True
                or result.get("details", {}).get("source") != saved.get("source_expression")
                or not result.get("normalized_expected")
                or not all(generator.get(key) for key in ("source", "provider", "model"))):
            raise ValueError("Missing independent problem verification or generator metadata")
        return {"generation_id": row.id, "generator": generator,
                "problem_verification": verification}
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("Unverified or inconsistent generated probe") from exc
