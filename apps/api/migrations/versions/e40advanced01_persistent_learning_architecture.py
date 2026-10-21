"""Croix 4.0 persistent learning architecture.

Revision ID: e40advanced01
Revises: d35providers01
"""
from alembic import op
import sqlalchemy as sa

revision = "e40advanced01"
down_revision = "d35providers01"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "learning_sources",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("kind", sa.String(40), nullable=False, server_default="document"),
        sa.Column("mime_type", sa.String(160), nullable=False, server_default="text/plain"),
        sa.Column("original_name", sa.String(260)),
        sa.Column("source_uri", sa.Text()),
        sa.Column("content_hash", sa.String(64), nullable=False, index=True),
        sa.Column("status", sa.String(32), nullable=False, server_default="ready"),
        sa.Column("meta_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "source_chunks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source_id", sa.Integer(), sa.ForeignKey("learning_sources.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("ordinal", sa.Integer(), nullable=False),
        sa.Column("compressed_b64", sa.Text(), nullable=False),
        sa.Column("preview", sa.Text(), nullable=False, server_default=""),
        sa.Column("terms_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("char_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("source_id", "ordinal"),
    )
    op.create_table(
        "learning_goals",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("title", sa.String(220), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(32), nullable=False, server_default="active"),
        sa.Column("target_date", sa.DateTime(timezone=True)),
        sa.Column("progress", sa.Float(), nullable=False, server_default="0"),
        sa.Column("plan_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "learner_preferences",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True),
        sa.Column("preferred_language", sa.String(40), nullable=False, server_default="auto"),
        sa.Column("explanation_depth", sa.String(24), nullable=False, server_default="adaptive"),
        sa.Column("examples_first", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("visual_preference", sa.Float(), nullable=False, server_default="0.5"),
        sa.Column("code_preference", sa.String(24), nullable=False, server_default="adaptive"),
        sa.Column("hint_style", sa.String(32), nullable=False, server_default="small_hints"),
        sa.Column("practice_frequency", sa.String(24), nullable=False, server_default="adaptive"),
        sa.Column("character_mode", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("profile_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "topic_learning_states",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("topic_slug", sa.String(160), nullable=False, index=True),
        sa.Column("stage", sa.String(40), nullable=False, server_default="explore"),
        sa.Column("current_gap", sa.Text(), nullable=False, server_default=""),
        sa.Column("root_gap", sa.String(180)),
        sa.Column("difficulty", sa.Float(), nullable=False, server_default="0.35"),
        sa.Column("waiting_for_answer", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("pending_question", sa.Text(), nullable=False, server_default=""),
        sa.Column("pending_answer", sa.Text(), nullable=False, server_default=""),
        sa.Column("last_strategy", sa.String(64), nullable=False, server_default="explain"),
        sa.Column("successful_attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failed_attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0.2"),
        sa.Column("retention_strength", sa.Float(), nullable=False, server_default="0.35"),
        sa.Column("next_review_at", sa.DateTime(timezone=True)),
        sa.Column("state_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("user_id", "topic_slug"),
    )
    op.create_table(
        "source_topic_links",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("source_id", sa.Integer(), sa.ForeignKey("learning_sources.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("topic_slug", sa.String(160), nullable=False, index=True),
        sa.Column("relevance", sa.Float(), nullable=False, server_default="0.5"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("user_id", "source_id", "topic_slug"),
    )
    op.create_table(
        "connected_apps",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("provider", sa.String(64), nullable=False, index=True),
        sa.Column("encrypted_access_token", sa.Text(), nullable=False),
        sa.Column("encrypted_refresh_token", sa.Text(), nullable=False, server_default=""),
        sa.Column("token_expires_at", sa.DateTime(timezone=True)),
        sa.Column("scopes_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("meta_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("user_id", "provider"),
    )
    op.create_table(
        "universal_observations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("conversation_id", sa.Integer(), sa.ForeignKey("conversations.id", ondelete="SET NULL"), index=True),
        sa.Column("topic_slug", sa.String(160), nullable=False, index=True),
        sa.Column("kind", sa.String(40), nullable=False),
        sa.Column("strength", sa.Float(), nullable=False, server_default="0.3"),
        sa.Column("independence", sa.Float(), nullable=False, server_default="0.5"),
        sa.Column("misconception", sa.Text(), nullable=False, server_default=""),
        sa.Column("source", sa.String(64), nullable=False, server_default="chat"),
        sa.Column("details_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade():
    for table in ["universal_observations", "connected_apps", "source_topic_links", "topic_learning_states", "learner_preferences", "learning_goals", "source_chunks", "learning_sources"]:
        op.drop_table(table)
