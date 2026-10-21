"""Evidence ledger, replayable estimates and durable turn receipts. Legacy evidence stays unverified."""
from alembic import op
import sqlalchemy as sa

revision = "b32evidence01"
down_revision = "9f1a2b3c4d5e"
branch_labels = None
depends_on = None

def upgrade():
    with op.batch_alter_table("mastery") as batch:
        batch.alter_column("mastery", existing_type=sa.Float(), nullable=True)
    op.add_column("evidence", sa.Column("accepted", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("evidence", sa.Column("observation_key", sa.String(64), nullable=True))
    op.add_column("evidence", sa.Column("details", sa.Text(), nullable=False, server_default="{}"))
    with op.batch_alter_table("evidence") as batch:
        batch.create_unique_constraint("uq_evidence_observation_key", ["observation_key"])
    op.add_column("misconception_profiles", sa.Column("evidence_json", sa.Text(), nullable=False, server_default="{}"))
    op.add_column("diagnostic_attempts", sa.Column("spec_json", sa.Text(), nullable=False, server_default="{}"))
    op.add_column("diagnostic_attempts", sa.Column("assistance", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("diagnostic_attempts", sa.Column("purpose", sa.String(32), nullable=False, server_default="diagnostic"))
    op.add_column("diagnostic_attempts", sa.Column("pre_evidence_id", sa.Integer(), nullable=True))
    op.add_column("diagnostic_attempts", sa.Column("intervention_id", sa.Integer(), nullable=True))
    op.create_table('learner_snapshots',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=False, nullable=False),
        sa.Column('concept_slug', sa.String(length=120), primary_key=False, nullable=False),
        sa.Column('evidence_id', sa.Integer(), sa.ForeignKey('evidence.id', ondelete='CASCADE'), primary_key=False, nullable=False),
        sa.Column('algorithm_version', sa.String(length=64), primary_key=False, nullable=False),
        sa.Column('payload', sa.Text(), primary_key=False, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), primary_key=False, nullable=False),
        sa.UniqueConstraint('evidence_id'),
    )
    op.create_index('ix_learner_snapshots_concept_slug', 'learner_snapshots', ['concept_slug'], unique=False)
    op.create_index('ix_learner_snapshots_user_id', 'learner_snapshots', ['user_id'], unique=False)
    op.create_table('review_schedules',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=False, nullable=False),
        sa.Column('concept_slug', sa.String(length=120), primary_key=False, nullable=False),
        sa.Column('due_at', sa.DateTime(timezone=True), primary_key=False, nullable=False),
        sa.Column('last_observed_at', sa.DateTime(timezone=True), primary_key=False, nullable=False),
        sa.Column('interval_days', sa.Float(), primary_key=False, nullable=False),
        sa.Column('delayed_passes', sa.Integer(), primary_key=False, nullable=False),
        sa.Column('lapses', sa.Integer(), primary_key=False, nullable=False),
        sa.Column('source_evidence_id', sa.Integer(), sa.ForeignKey('evidence.id', ondelete='CASCADE'), primary_key=False, nullable=False),
        sa.Column('policy_version', sa.String(length=64), primary_key=False, nullable=False),
        sa.UniqueConstraint('user_id','concept_slug'),
    )
    op.create_index('ix_review_schedules_due_at', 'review_schedules', ['due_at'], unique=False)
    op.create_index('ix_review_schedules_user_id', 'review_schedules', ['user_id'], unique=False)
    op.create_table('learning_decisions',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=False, nullable=False),
        sa.Column('conversation_id', sa.Integer(), sa.ForeignKey('conversations.id', ondelete='CASCADE'), primary_key=False, nullable=False),
        sa.Column('message_id', sa.Integer(), sa.ForeignKey('messages.id', ondelete='CASCADE'), primary_key=False, nullable=False),
        sa.Column('action', sa.String(length=64), primary_key=False, nullable=False),
        sa.Column('concept_slug', sa.String(length=120), primary_key=False, nullable=True),
        sa.Column('policy_version', sa.String(length=64), primary_key=False, nullable=False),
        sa.Column('graph_version', sa.String(length=64), primary_key=False, nullable=False),
        sa.Column('trace_json', sa.Text(), primary_key=False, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), primary_key=False, nullable=False),
        sa.UniqueConstraint('message_id'),
    )
    op.create_index('ix_learning_decisions_conversation_id', 'learning_decisions', ['conversation_id'], unique=False)
    op.create_index('ix_learning_decisions_user_id', 'learning_decisions', ['user_id'], unique=False)
    op.create_table('learning_outcomes',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=False, nullable=False),
        sa.Column('concept_slug', sa.String(length=120), primary_key=False, nullable=False),
        sa.Column('pre_evidence_id', sa.Integer(), sa.ForeignKey('evidence.id', ondelete='CASCADE'), primary_key=False, nullable=True),
        sa.Column('post_evidence_id', sa.Integer(), sa.ForeignKey('evidence.id', ondelete='CASCADE'), primary_key=False, nullable=False),
        sa.Column('intervention_id', sa.Integer(), sa.ForeignKey('intervention_records.id', ondelete='SET NULL'), primary_key=False, nullable=True),
        sa.Column('outcome', sa.String(length=64), primary_key=False, nullable=False),
        sa.Column('delay_hours', sa.Float(), primary_key=False, nullable=False),
        sa.Column('details', sa.Text(), primary_key=False, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), primary_key=False, nullable=False),
        sa.UniqueConstraint('post_evidence_id'),
    )
    op.create_index('ix_learning_outcomes_user_id', 'learning_outcomes', ['user_id'], unique=False)
    op.create_table('turn_receipts',
        sa.Column('id', sa.Integer(), primary_key=True, nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=False, nullable=False),
        sa.Column('request_key', sa.String(length=80), primary_key=False, nullable=False),
        sa.Column('request_hash', sa.String(length=64), primary_key=False, nullable=False),
        sa.Column('response_json', sa.Text(), primary_key=False, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), primary_key=False, nullable=False),
        sa.UniqueConstraint('user_id','request_key'),
    )
    op.create_index('ix_turn_receipts_user_id', 'turn_receipts', ['user_id'], unique=False)

def downgrade():
    raise RuntimeError("This migration preserves evidence history. Restore a verified backup instead of destructive downgrade.")
