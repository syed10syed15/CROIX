"""Separate model language generation from checked mathematical worked steps."""
from ..ai.model_router import ModelTask, model_router
from ..math.verifier import verify_math
from ..learner.demonstrations import fragments

CONTENT_SCHEMA = {"type":"object","additionalProperties":False,"properties":{
    "explanation":{"type":"string","maxLength":2400},
    "worked_steps":{"type":"array","maxItems":8,"items":{"type":"string","maxLength":400}},
    "question":{"type":"string","maxLength":600}},"required":["explanation","worked_steps","question"]}


def check_content(data):
    checks = []
    steps = data["worked_steps"]
    if len(steps) >= 2:
        checks.append(verify_math("","",kind="proof_steps",proof_steps=steps).to_dict())
    # Validate every displayed constant equality or claimed polynomial identity.
    # Statements like x=5 are not globally true identities and need a source derivation.
    for fragment in fragments(data["explanation"]+"\n"+data["question"]+"\n"+"\n".join(steps))[:12]:
        if fragment.count("=") == 1:
            left,right=fragment.split("=")
            if "x" not in fragment or ("x" in left and "x" in right and "(" in left):
                checks.append(verify_math(left,right).to_dict())
    bad = any(not c["passed"] or c.get("error") for c in checks)
    return {"verified":bool(checks) and not bad,"method":"independent_worked_step_checks",
        "checks_performed":len(checks),"rejected":bad,"scope":"supported_displayed_identities_and_step_equivalence_only",
        "language_verified":False,"general_proof_verified":False}


async def generate_content(plan, safety_identifier):
    data,generation,_=await model_router.generate_structured(ModelTask.PEDAGOGICAL_CONTENT,
        system_prompt=plan.system_prompt,user_prompt=plan.user_prompt,
        schema=CONTENT_SCHEMA,schema_name="xeno_teaching_content",safety_identifier=safety_identifier)
    verification=check_content(data)
    if verification["rejected"]:
        # Do not repeat unsafe math or treat cross-model agreement as proof.
        return ("Let's use a concrete step we can check. Write the original expression and the next step you would try; explain which operation you used.",
                generation,{**verification,"delivery":"safe_ungraded_recovery"})
    text="\n\n".join(s for s in [data["explanation"],"\n".join(data["worked_steps"]),data["question"]] if s.strip())
    if not text: raise RuntimeError("Empty teaching content")
    return text,generation,verification
