"""Original source bytes and single-use OAuth attempts; preserves existing data."""
from alembic import op
import sqlalchemy as sa
revision = 'f44release01'
down_revision = 'e40advanced01'
branch_labels = None
depends_on = None

def upgrade():
    # v4.3 development create_all included this model, but historical Alembic
    # revisions omitted it. Preserve existing rows when repairing that lineage.
    if 'universal_topics' not in sa.inspect(op.get_bind()).get_table_names():
        op.create_table('universal_topics',
            sa.Column('id',sa.Integer(),primary_key=True),
            sa.Column('user_id',sa.Integer(),sa.ForeignKey('users.id',ondelete='CASCADE'),nullable=False,index=True),
            sa.Column('slug',sa.String(160),nullable=False,index=True),
            sa.Column('name',sa.String(180),nullable=False),
            sa.Column('domain',sa.String(100),nullable=False,server_default='general'),
            sa.Column('status',sa.String(32),nullable=False,server_default='exploring'),
            sa.Column('gap_summary',sa.Text(),nullable=False,server_default=''),
            sa.Column('learning_summary',sa.Text(),nullable=False,server_default=''),
            sa.Column('prerequisites_json',sa.Text(),nullable=False,server_default='[]'),
            sa.Column('stage_score',sa.Float(),nullable=False,server_default='0.15'),
            sa.Column('classification_confidence',sa.Float(),nullable=False,server_default='0.5'),
            sa.Column('interaction_count',sa.Integer(),nullable=False,server_default='0'),
            sa.Column('question_count',sa.Integer(),nullable=False,server_default='0'),
            sa.Column('confusion_count',sa.Integer(),nullable=False,server_default='0'),
            sa.Column('demonstration_count',sa.Integer(),nullable=False,server_default='0'),
            sa.Column('last_message',sa.Text(),nullable=False,server_default=''),
            sa.Column('created_at',sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
            sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
            sa.UniqueConstraint('user_id','slug'))

    op.create_table('source_originals', sa.Column('source_id', sa.Integer(), sa.ForeignKey('learning_sources.id', ondelete='CASCADE'), primary_key=True), sa.Column('data', sa.LargeBinary(), nullable=False))
    op.create_table('oauth_attempts', sa.Column('state_hash', sa.String(64), primary_key=True), sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False), sa.Column('encrypted_verifier', sa.Text(), nullable=False), sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False))

def downgrade():
    op.drop_table('oauth_attempts')
    op.drop_table('source_originals')
