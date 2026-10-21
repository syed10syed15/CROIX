from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ..knowledge import GRAPH


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Action(str, Enum):
    TEACH_CONCEPT = "TEACH_CONCEPT"
    ASK_CONCEPTUAL_QUESTION = "ASK_CONCEPTUAL_QUESTION"
    DIAGNOSTIC_PROBE = "DIAGNOSTIC_PROBE"
    GENERATE_PROBE = "GENERATE_PROBE"
    GIVE_HINT = "GIVE_HINT"
    GIVE_EXAMPLE = "GIVE_EXAMPLE"
    ASK_FOR_EXPLANATION = "ASK_FOR_EXPLANATION"
    REPAIR_MISCONCEPTION = "REPAIR_MISCONCEPTION"
    CHECK_PREREQUISITE = "CHECK_PREREQUISITE"
    RETEST = "RETEST"
    INCREASE_DIFFICULTY = "INCREASE_DIFFICULTY"
    DECREASE_DIFFICULTY = "DECREASE_DIFFICULTY"
    CHALLENGE = "CHALLENGE"
    REVIEW = "REVIEW"
    SUMMARIZE = "SUMMARIZE"
    VERIFY_UNDERSTANDING = "VERIFY_UNDERSTANDING"
    ADVANCE_CONCEPT = "ADVANCE_CONCEPT"
    ASK_CLARIFICATION = "ASK_CLARIFICATION"
    USE_MULTIMODAL_ANALYSIS = "USE_MULTIMODAL_ANALYSIS"
    REPORT_PROGRESS = "REPORT_PROGRESS"


class EvidenceKind(str, Enum):
    PROCEDURAL = "procedural"
    CONCEPTUAL = "conceptual_explanation"
    TRANSFER = "transfer"
    RECALL = "recall"
    CORRECTION = "error_correction"


class InputContext(Contract):
    source_message_id: int
    self_reported: bool = False
    procedural_familiarity_reported: bool = False
    conceptual_uncertainty_reported: bool = False
    wants_why: bool = False
    wants_diagnostic: bool = False
    wants_challenge: bool = False
    wants_hint: bool = False
    wants_report: bool = False
    asks_mastery: bool = False
    overwhelmed_reported: bool = False
    symbolic_confusion_reported: bool = False
    wants_revision: bool = False
    minutes_remaining: int | None = Field(default=None, ge=1, le=10080)
    interpretation_method: str = "bounded_intent_rules_v1"
    authority: Literal["SELF_REPORTED"] = "SELF_REPORTED"


class Candidate(Contract):
    action: Action
    concept: str | None
    utility: float = Field(ge=0, le=100, strict=True)
    reason: str = Field(min_length=1, max_length=500)
    evidence_ids: list[int] = Field(default_factory=list)
    @field_validator("concept")
    @classmethod
    def known_concept(cls, value):
        if value is not None and value not in GRAPH:
            raise ValueError("Concept must belong to the official curriculum")
        return value


class PlannerDecision(Contract):
    target_concept: str | None
    focus_concept: str | None
    possible_prerequisite_gap: str | None = None
    learner_state_summary: str
    evidence_needed: str
    candidate_actions: list[Candidate] = Field(min_length=1, max_length=24)
    selected_action: Action
    reason: str = Field(min_length=1, max_length=500)
    confidence: float = Field(ge=0, le=1, strict=True)
    confidence_kind: Literal["rule_coverage_not_calibrated_probability"] = "rule_coverage_not_calibrated_probability"
    verification_required: bool
    evidence_ids: list[int]
    context_ids: list[int]
    difficulty: float = Field(ge=0, le=1)
    minutes_remaining: int | None = None
    uncertainty: list[str]
    may_update_mastery: Literal[False] = False
    version: str = "evidence-planner-v1"

    @field_validator("target_concept", "focus_concept", "possible_prerequisite_gap")
    @classmethod
    def known_concept(cls, value):
        return Candidate.known_concept(value)

    @model_validator(mode="after")
    def selected_is_candidate(self):
        if not any(c.action == self.selected_action and c.concept == self.focus_concept for c in self.candidate_actions):
            raise ValueError("Selected action must be an evaluated candidate")
        if self.possible_prerequisite_gap and not self.evidence_ids:
            raise ValueError("A prerequisite gap requires cited demonstrated evidence")
        if self.possible_prerequisite_gap and self.possible_prerequisite_gap == self.target_concept:
            raise ValueError("Target concept and prerequisite gap must remain separate")
        return self


class ProbeCandidate(Contract):
    target_concept: str
    operation: Literal["expand", "solve", "evaluate", "factor", "derivative"]
    source: str = Field(min_length=1, max_length=180)
    expected_answer: str = Field(min_length=1, max_length=500)
    variable: str = Field(default="x", pattern=r"^[a-z]$")
    difficulty: float = Field(ge=0, le=1)
    @field_validator("target_concept")
    @classmethod
    def known_concept(cls, value):
        return Candidate.known_concept(value)


class Verification(Contract):
    verified: bool
    method: str
    confidence: float = Field(ge=0, le=1)
    details: str
    scope: str = "bounded_exact_real_mathematics"
