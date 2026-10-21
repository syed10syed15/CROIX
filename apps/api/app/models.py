from sqlalchemy import LargeBinary, Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .database import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String(320), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)
    training_opt_in = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    token_hash = Column(String(128), unique=True, index=True, nullable=False)
    family_id = Column(String(64), index=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class EmailToken(Base):
    __tablename__ = "email_tokens"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    token_hash = Column(String(128), unique=True, index=True, nullable=False)
    purpose = Column(String(32), index=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Concept(Base):
    __tablename__ = "concepts"
    id = Column(Integer, primary_key=True)
    slug = Column(String(120), unique=True, index=True, nullable=False)
    name = Column(String(160), nullable=False)
    subject = Column(String(100), default="mathematics", nullable=False)
    description = Column(Text, default="")
    domain = Column(String(64), default="mathematics", nullable=False)
    difficulty = Column(Float, default=.5, nullable=False)


class Prerequisite(Base):
    __tablename__ = "prerequisites"
    id = Column(Integer, primary_key=True)
    concept_slug = Column(String(120), index=True, nullable=False)
    prerequisite_slug = Column(String(120), index=True, nullable=False)
    weight = Column(Float, default=1.0, nullable=False)
    __table_args__ = (UniqueConstraint("concept_slug", "prerequisite_slug"),)


class Mastery(Base):
    __tablename__ = "mastery"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    concept_slug = Column(String(120), index=True, nullable=False)
    mastery = Column(Float, nullable=True)
    confidence = Column(Float, default=0.0, nullable=False)
    evidence_count = Column(Integer, default=0, nullable=False)
    positive_evidence_count = Column(Integer, default=0, nullable=False)
    negative_evidence_count = Column(Integer, default=0, nullable=False)
    hint_dependency = Column(Float, default=0.0, nullable=False)
    last_evidence_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    __table_args__ = (UniqueConstraint("user_id", "concept_slug"),)


class LearnerProfile(Base):
    __tablename__ = "learner_profiles"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False)
    curiosity_score = Column(Float, default=.5, nullable=False)
    engagement_score = Column(Float, default=.5, nullable=False)
    preferred_pacing = Column(String(32), default="adaptive", nullable=False)
    total_sessions = Column(Integer, default=0, nullable=False)
    total_diagnostics = Column(Integer, default=0, nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class UniversalTopic(Base):
    """Personalized cross-subject learning topic discovered from the learner's own chats.

    stage_score is a learning-stage indicator, not a validated mastery probability.
    """
    __tablename__ = "universal_topics"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    slug = Column(String(160), index=True, nullable=False)
    name = Column(String(180), nullable=False)
    domain = Column(String(100), default="general", nullable=False)
    status = Column(String(32), default="exploring", nullable=False)
    gap_summary = Column(Text, default="", nullable=False)
    learning_summary = Column(Text, default="", nullable=False)
    prerequisites_json = Column(Text, default="[]", nullable=False)
    stage_score = Column(Float, default=.15, nullable=False)
    classification_confidence = Column(Float, default=.5, nullable=False)
    interaction_count = Column(Integer, default=0, nullable=False)
    question_count = Column(Integer, default=0, nullable=False)
    confusion_count = Column(Integer, default=0, nullable=False)
    demonstration_count = Column(Integer, default=0, nullable=False)
    last_message = Column(Text, default="", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    __table_args__ = (UniqueConstraint("user_id", "slug"),)


class Conversation(Base):
    __tablename__ = "conversations"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    title = Column(String(200), default="New learning session")
    mode = Column(String(32), default="curious", nullable=False)
    mode_confidence = Column(Float, default=1.0, nullable=False)
    target_concept = Column(String(120), nullable=True)
    target_locked = Column(Boolean, default=False, nullable=False)
    root_gap = Column(String(120), nullable=True)
    phase = Column(String(64), default="initial_probe", nullable=False)
    active_concept = Column(String(120), nullable=True)
    active_diagnostic_key = Column(String(160), nullable=True)
    diagnostic_count = Column(Integer, default=0, nullable=False)
    exam_repair_count = Column(Integer, default=0, nullable=False)
    hint_level = Column(Integer, default=0, nullable=False)
    goal_prompt_count = Column(Integer, default=0, nullable=False)
    clarification_pending = Column(Boolean, default=False, nullable=False)
    curiosity_score = Column(Float, default=.5, nullable=False)
    engagement_score = Column(Float, default=.5, nullable=False)
    panic_score = Column(Float, default=0.0, nullable=False)
    branch_depth = Column(Integer, default=0, nullable=False)
    state_version = Column(Integer, default=1, nullable=False)
    session_data = Column(Text, default="{}", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    messages = relationship("Message", cascade="all, delete-orphan", order_by="Message.created_at")


class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="CASCADE"), index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    provider = Column(String(32), nullable=True)
    model = Column(String(80), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Evidence(Base):
    __tablename__ = "evidence"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    concept_slug = Column(String(120), index=True, nullable=False)
    signal = Column(String(32), nullable=False)
    strength = Column(Float, nullable=False)
    confidence = Column(Float, default=0.5, nullable=False)
    source = Column(String(80), nullable=False)
    misconception = Column(String(240), nullable=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True)
    message_id = Column(Integer, ForeignKey("messages.id", ondelete="SET NULL"), nullable=True)
    accepted = Column(Boolean, default=False, nullable=False)
    observation_key = Column(String(64), unique=True, nullable=True)
    details = Column(Text, default="{}", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class DiagnosticQuestion(Base):
    __tablename__ = "diagnostic_questions"
    id = Column(Integer, primary_key=True)
    concept_slug = Column(String(120), index=True, nullable=False)
    prompt = Column(Text, nullable=False)
    expected = Column(Text, nullable=False)
    misconception = Column(String(240), nullable=True)
    difficulty = Column(Float, default=0.5)


class DiagnosticAttempt(Base):
    __tablename__ = "diagnostic_attempts"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="CASCADE"), index=True, nullable=False)
    concept_slug = Column(String(120), index=True, nullable=False)
    question_key = Column(String(160), index=True, nullable=False)
    fingerprint = Column(String(64), index=True, nullable=False)
    prompt = Column(Text, nullable=False)
    expected = Column(Text, nullable=True)
    answer = Column(Text, nullable=True)
    status = Column(String(24), default="pending", index=True, nullable=False)  # pending/pass/fail/uncertain
    score = Column(Float, nullable=True)
    evaluation_method = Column(String(40), nullable=True)
    misconception_code = Column(String(120), nullable=True)
    engine = Column(String(32), nullable=False)
    spec_json = Column(Text, default="{}", nullable=False)
    assistance = Column(Integer, default=0, nullable=False)
    purpose = Column(String(32), default="diagnostic", nullable=False)
    pre_evidence_id = Column(Integer, nullable=True)
    intervention_id = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    resolved_at = Column(DateTime(timezone=True), nullable=True)


class MisconceptionProfile(Base):
    __tablename__ = "misconception_profiles"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    concept_slug = Column(String(120), index=True, nullable=False)
    code = Column(String(120), index=True, nullable=False)
    category = Column(String(40), nullable=False)
    confidence = Column(Float, default=.5, nullable=False)
    occurrences = Column(Integer, default=1, nullable=False)
    status = Column(String(32), default="active", nullable=False)
    remediation_strategy = Column(Text, default="", nullable=False)
    evidence_json = Column(Text, default="{}", nullable=False)
    last_observed_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    __table_args__ = (UniqueConstraint("user_id", "concept_slug", "code"),)


class InterventionRecord(Base):
    __tablename__ = "intervention_records"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="CASCADE"), index=True, nullable=False)
    concept_slug = Column(String(120), index=True, nullable=True)
    engine = Column(String(32), index=True, nullable=False)
    intervention_type = Column(String(48), index=True, nullable=False)
    fingerprint = Column(String(64), index=True, nullable=False)
    outcome = Column(String(32), default="unknown", nullable=False)
    payload = Column(Text, default="{}", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class LearningEvent(Base):
    __tablename__ = "learning_events"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True)
    event_type = Column(String(80), index=True, nullable=False)
    payload = Column(Text, default="{}")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class ApiUsage(Base):
    __tablename__ = "api_usage"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True)
    provider = Column(String(32), nullable=False)
    model = Column(String(80), nullable=False)
    request_type = Column(String(64), nullable=False)
    input_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    estimated_cost_usd = Column(Float, default=0.0)
    latency_ms = Column(Integer, default=0)
    success = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class TrainingExample(Base):
    __tablename__ = "training_examples"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="SET NULL"), index=True, nullable=True)
    engine = Column(String(32), index=True, nullable=False)
    task_type = Column(String(64), index=True, nullable=False)
    concept_slug = Column(String(120), index=True, nullable=True)
    input_json = Column(Text, nullable=False)
    output_text = Column(Text, nullable=False)
    quality_score = Column(Float, default=0.0, nullable=False)
    success = Column(Boolean, default=False, nullable=False)
    consented = Column(Boolean, default=False, nullable=False)
    annotation_status = Column(String(32), default="pending", nullable=False)
    metadata_json = Column(Text, default="{}", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class LearnerSnapshot(Base):
    __tablename__ = "learner_snapshots"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    concept_slug = Column(String(120), nullable=False, index=True)
    evidence_id = Column(Integer, ForeignKey("evidence.id", ondelete="CASCADE"), nullable=False, unique=True)
    algorithm_version = Column(String(64), nullable=False)
    payload = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)


class ReviewSchedule(Base):
    __tablename__ = "review_schedules"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    concept_slug = Column(String(120), nullable=False)
    due_at = Column(DateTime(timezone=True), nullable=False, index=True)
    last_observed_at = Column(DateTime(timezone=True), nullable=False)
    interval_days = Column(Float, nullable=False, default=1.0)
    delayed_passes = Column(Integer, nullable=False, default=0)
    lapses = Column(Integer, nullable=False, default=0)
    source_evidence_id = Column(Integer, ForeignKey("evidence.id", ondelete="CASCADE"), nullable=False)
    policy_version = Column(String(64), nullable=False)
    __table_args__ = (UniqueConstraint("user_id", "concept_slug"),)


class LearningDecision(Base):
    __tablename__ = "learning_decisions"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    message_id = Column(Integer, ForeignKey("messages.id", ondelete="CASCADE"), nullable=False, unique=True)
    action = Column(String(64), nullable=False)
    concept_slug = Column(String(120), nullable=True)
    policy_version = Column(String(64), nullable=False)
    graph_version = Column(String(64), nullable=False)
    trace_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)


class LearningOutcome(Base):
    __tablename__ = "learning_outcomes"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    concept_slug = Column(String(120), nullable=False)
    pre_evidence_id = Column(Integer, ForeignKey("evidence.id", ondelete="CASCADE"), nullable=True)
    post_evidence_id = Column(Integer, ForeignKey("evidence.id", ondelete="CASCADE"), nullable=False, unique=True)
    intervention_id = Column(Integer, ForeignKey("intervention_records.id", ondelete="SET NULL"), nullable=True)
    outcome = Column(String(64), nullable=False)
    delay_hours = Column(Float, nullable=False)
    details = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)


class TurnReceipt(Base):
    __tablename__ = "turn_receipts"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    request_key = Column(String(80), nullable=False)
    request_hash = Column(String(64), nullable=False)
    response_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)
    __table_args__ = (UniqueConstraint("user_id", "request_key"),)


class LearnerContextRecord(Base):
    __tablename__ = "learner_context_records"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    message_id = Column(Integer, ForeignKey("messages.id", ondelete="CASCADE"), nullable=False, unique=True)
    target_concept = Column(String(120), nullable=True)
    authority = Column(String(32), nullable=False, default="SELF_REPORTED")
    payload = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)


class GeneratedProbe(Base):
    __tablename__ = "generated_probes"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    question_key = Column(String(160), nullable=False, unique=True)
    concept_slug = Column(String(120), nullable=False)
    spec_json = Column(Text, nullable=False)
    provenance_json = Column(Text, nullable=False)
    verification_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)


class ProviderCredential(Base):
    """Per-user bring-your-own-provider configuration.

    API keys are encrypted before persistence; this table never stores plaintext keys.
    Model fields are intentionally user-editable because provider model catalogs change often.
    """
    __tablename__ = "provider_credentials"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    provider = Column(String(48), index=True, nullable=False)
    encrypted_key = Column(Text, nullable=False)
    base_url = Column(String(500), default="", nullable=False)
    text_model = Column(Text, default="", nullable=False)
    image_models = Column(Text, default="", nullable=False)
    video_models = Column(Text, default="", nullable=False)
    media_provider = Column(String(64), default="auto", nullable=False)
    enabled = Column(Boolean, default=True, nullable=False)
    priority = Column(Integer, default=50, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    __table_args__ = (UniqueConstraint("user_id", "provider"),)


# ---------------------------------------------------------------------------
# CROIX 4.0 persistent learning architecture
# ---------------------------------------------------------------------------

class LearningSource(Base):
    __tablename__ = "learning_sources"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    title = Column(String(240), nullable=False)
    kind = Column(String(40), default="document", nullable=False)
    mime_type = Column(String(160), default="text/plain", nullable=False)
    original_name = Column(String(260), nullable=True)
    source_uri = Column(Text, nullable=True)
    content_hash = Column(String(64), index=True, nullable=False)
    status = Column(String(32), default="ready", nullable=False)
    meta_json = Column(Text, default="{}", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class SourceChunk(Base):
    __tablename__ = "source_chunks"
    id = Column(Integer, primary_key=True)
    source_id = Column(Integer, ForeignKey("learning_sources.id", ondelete="CASCADE"), index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    ordinal = Column(Integer, nullable=False)
    compressed_b64 = Column(Text, nullable=False)
    preview = Column(Text, default="", nullable=False)
    terms_json = Column(Text, default="[]", nullable=False)
    char_count = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    __table_args__ = (UniqueConstraint("source_id", "ordinal"),)


class LearningGoal(Base):
    __tablename__ = "learning_goals"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    title = Column(String(220), nullable=False)
    description = Column(Text, default="", nullable=False)
    status = Column(String(32), default="active", nullable=False)
    target_date = Column(DateTime(timezone=True), nullable=True)
    progress = Column(Float, default=0.0, nullable=False)
    plan_json = Column(Text, default="[]", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class LearnerPreference(Base):
    __tablename__ = "learner_preferences"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False)
    preferred_language = Column(String(40), default="auto", nullable=False)
    explanation_depth = Column(String(24), default="adaptive", nullable=False)
    examples_first = Column(Boolean, default=True, nullable=False)
    visual_preference = Column(Float, default=0.5, nullable=False)
    code_preference = Column(String(24), default="adaptive", nullable=False)
    hint_style = Column(String(32), default="small_hints", nullable=False)
    practice_frequency = Column(String(24), default="adaptive", nullable=False)
    character_mode = Column(Boolean, default=False, nullable=False)
    profile_json = Column(Text, default="{}", nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class TopicLearningState(Base):
    __tablename__ = "topic_learning_states"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    topic_slug = Column(String(160), index=True, nullable=False)
    stage = Column(String(40), default="explore", nullable=False)
    current_gap = Column(Text, default="", nullable=False)
    root_gap = Column(String(180), nullable=True)
    difficulty = Column(Float, default=0.35, nullable=False)
    waiting_for_answer = Column(Boolean, default=False, nullable=False)
    pending_question = Column(Text, default="", nullable=False)
    pending_answer = Column(Text, default="", nullable=False)
    last_strategy = Column(String(64), default="explain", nullable=False)
    successful_attempts = Column(Integer, default=0, nullable=False)
    failed_attempts = Column(Integer, default=0, nullable=False)
    confidence = Column(Float, default=0.2, nullable=False)
    retention_strength = Column(Float, default=0.35, nullable=False)
    next_review_at = Column(DateTime(timezone=True), nullable=True)
    state_json = Column(Text, default="{}", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    __table_args__ = (UniqueConstraint("user_id", "topic_slug"),)


class SourceTopicLink(Base):
    __tablename__ = "source_topic_links"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    source_id = Column(Integer, ForeignKey("learning_sources.id", ondelete="CASCADE"), index=True, nullable=False)
    topic_slug = Column(String(160), index=True, nullable=False)
    relevance = Column(Float, default=0.5, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    __table_args__ = (UniqueConstraint("user_id", "source_id", "topic_slug"),)


class ConnectedApp(Base):
    __tablename__ = "connected_apps"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    provider = Column(String(64), index=True, nullable=False)
    encrypted_access_token = Column(Text, nullable=False)
    encrypted_refresh_token = Column(Text, default="", nullable=False)
    token_expires_at = Column(DateTime(timezone=True), nullable=True)
    scopes_json = Column(Text, default="[]", nullable=False)
    meta_json = Column(Text, default="{}", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    __table_args__ = (UniqueConstraint("user_id", "provider"),)


class UniversalObservation(Base):
    __tablename__ = "universal_observations"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="SET NULL"), index=True, nullable=True)
    topic_slug = Column(String(160), index=True, nullable=False)
    kind = Column(String(40), nullable=False)
    strength = Column(Float, default=0.3, nullable=False)
    independence = Column(Float, default=0.5, nullable=False)
    misconception = Column(Text, default="", nullable=False)
    source = Column(String(64), default="chat", nullable=False)
    details_json = Column(Text, default="{}", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class SourceOriginal(Base):
    __tablename__ = "source_originals"
    source_id = Column(Integer, ForeignKey("learning_sources.id", ondelete="CASCADE"), primary_key=True)
    data = Column(LargeBinary, nullable=False)


class OAuthAttempt(Base):
    __tablename__ = "oauth_attempts"
    state_hash = Column(String(64), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    encrypted_verifier = Column(Text, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
