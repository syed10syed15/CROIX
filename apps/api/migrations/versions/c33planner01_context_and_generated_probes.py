"""Add reported context and independently verified probe provenance; preserve v3.2."""
from alembic import op
import sqlalchemy as sa

revision = "c33planner01"
down_revision = "b32evidence01"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("learner_context_records",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("conversation_id", sa.Integer(), sa.ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("message_id", sa.Integer(), sa.ForeignKey("messages.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("target_concept", sa.String(120)), sa.Column("authority", sa.String(32), nullable=False),
        sa.Column("payload", sa.Text(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_learner_context_records_user_id", "learner_context_records", ["user_id"])
    op.create_table("generated_probes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("conversation_id", sa.Integer(), sa.ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_key", sa.String(160), nullable=False, unique=True),
        sa.Column("concept_slug", sa.String(120), nullable=False), sa.Column("spec_json", sa.Text(), nullable=False),
        sa.Column("provenance_json", sa.Text(), nullable=False), sa.Column("verification_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_generated_probes_user_id", "generated_probes", ["user_id"])


def downgrade():
    raise RuntimeError("Restore a backup to downgrade; do not discard learner context or probe provenance")
