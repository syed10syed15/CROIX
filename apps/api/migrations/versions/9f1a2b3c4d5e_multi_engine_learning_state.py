"""multi-engine learning state

Revision ID: 9f1a2b3c4d5e
Revises: 6aef807fc1ec
Create Date: 2026-09-05
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "9f1a2b3c4d5e"
down_revision: Union[str, None] = "6aef807fc1ec"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("training_opt_in", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("concepts", sa.Column("domain", sa.String(length=64), nullable=False, server_default="mathematics"))
    op.add_column("concepts", sa.Column("difficulty", sa.Float(), nullable=False, server_default="0.5"))

    op.add_column("mastery", sa.Column("positive_evidence_count", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("mastery", sa.Column("negative_evidence_count", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("mastery", sa.Column("hint_dependency", sa.Float(), nullable=False, server_default="0"))

    op.add_column("conversations", sa.Column("mode_confidence", sa.Float(), nullable=False, server_default="1"))
    op.add_column("conversations", sa.Column("target_locked", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("conversations", sa.Column("phase", sa.String(length=64), nullable=False, server_default="initial_probe"))
    op.add_column("conversations", sa.Column("active_concept", sa.String(length=120), nullable=True))
    op.add_column("conversations", sa.Column("active_diagnostic_key", sa.String(length=160), nullable=True))
    op.add_column("conversations", sa.Column("diagnostic_count", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("conversations", sa.Column("exam_repair_count", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("conversations", sa.Column("goal_prompt_count", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("conversations", sa.Column("clarification_pending", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("conversations", sa.Column("curiosity_score", sa.Float(), nullable=False, server_default="0.5"))
    op.add_column("conversations", sa.Column("engagement_score", sa.Float(), nullable=False, server_default="0.5"))
    op.add_column("conversations", sa.Column("panic_score", sa.Float(), nullable=False, server_default="0"))
    op.add_column("conversations", sa.Column("branch_depth", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("conversations", sa.Column("state_version", sa.Integer(), nullable=False, server_default="1"))
    op.add_column("conversations", sa.Column("session_data", sa.Text(), nullable=False, server_default="{}"))

    op.create_table(
        "learner_profiles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("curiosity_score", sa.Float(), nullable=False, server_default="0.5"),
        sa.Column("engagement_score", sa.Float(), nullable=False, server_default="0.5"),
        sa.Column("preferred_pacing", sa.String(length=32), nullable=False, server_default="adaptive"),
        sa.Column("total_sessions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_diagnostics", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("user_id"),
    )
    op.create_index("ix_learner_profiles_user_id", "learner_profiles", ["user_id"], unique=True)

    op.create_table(
        "diagnostic_attempts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("conversation_id", sa.Integer(), sa.ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("concept_slug", sa.String(length=120), nullable=False),
        sa.Column("question_key", sa.String(length=160), nullable=False),
        sa.Column("fingerprint", sa.String(length=64), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("expected", sa.Text(), nullable=True),
        sa.Column("answer", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="pending"),
        sa.Column("score", sa.Float(), nullable=True),
        sa.Column("evaluation_method", sa.String(length=40), nullable=True),
        sa.Column("misconception_code", sa.String(length=120), nullable=True),
        sa.Column("engine", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
    )
    for col in ("user_id", "conversation_id", "concept_slug", "question_key", "fingerprint", "status"):
        op.create_index(f"ix_diagnostic_attempts_{col}", "diagnostic_attempts", [col])

    op.create_table(
        "misconception_profiles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("concept_slug", sa.String(length=120), nullable=False),
        sa.Column("code", sa.String(length=120), nullable=False),
        sa.Column("category", sa.String(length=40), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0.5"),
        sa.Column("occurrences", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="active"),
        sa.Column("remediation_strategy", sa.Text(), nullable=False, server_default=""),
        sa.Column("last_observed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("user_id", "concept_slug", "code"),
    )
    for col in ("user_id", "concept_slug", "code"):
        op.create_index(f"ix_misconception_profiles_{col}", "misconception_profiles", [col])

    op.create_table(
        "intervention_records",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("conversation_id", sa.Integer(), sa.ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("concept_slug", sa.String(length=120), nullable=True),
        sa.Column("engine", sa.String(length=32), nullable=False),
        sa.Column("intervention_type", sa.String(length=48), nullable=False),
        sa.Column("fingerprint", sa.String(length=64), nullable=False),
        sa.Column("outcome", sa.String(length=32), nullable=False, server_default="unknown"),
        sa.Column("payload", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    for col in ("user_id", "conversation_id", "concept_slug", "engine", "intervention_type", "fingerprint"):
        op.create_index(f"ix_intervention_records_{col}", "intervention_records", [col])

    op.create_table(
        "training_examples",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("conversation_id", sa.Integer(), sa.ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True),
        sa.Column("engine", sa.String(length=32), nullable=False),
        sa.Column("task_type", sa.String(length=64), nullable=False),
        sa.Column("concept_slug", sa.String(length=120), nullable=True),
        sa.Column("input_json", sa.Text(), nullable=False),
        sa.Column("output_text", sa.Text(), nullable=False),
        sa.Column("quality_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("success", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("consented", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("annotation_status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    for col in ("user_id", "conversation_id", "engine", "task_type", "concept_slug"):
        op.create_index(f"ix_training_examples_{col}", "training_examples", [col])


def downgrade() -> None:
    for table in ("training_examples", "intervention_records", "misconception_profiles", "diagnostic_attempts", "learner_profiles"):
        op.drop_table(table)

    for col in (
        "session_data", "state_version", "branch_depth", "panic_score", "engagement_score", "curiosity_score",
        "clarification_pending", "goal_prompt_count", "exam_repair_count", "diagnostic_count", "active_diagnostic_key",
        "active_concept", "phase", "target_locked", "mode_confidence",
    ):
        op.drop_column("conversations", col)
    for col in ("hint_dependency", "negative_evidence_count", "positive_evidence_count"):
        op.drop_column("mastery", col)
    op.drop_column("concepts", "difficulty")
    op.drop_column("concepts", "domain")
    op.drop_column("users", "training_opt_in")
