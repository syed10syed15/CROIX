"""add encrypted BYOK provider credentials

Revision ID: d35providers01
Revises: c33planner01
Create Date: 2026-09-24
"""
from alembic import op
import sqlalchemy as sa

revision = 'd35providers01'
down_revision = 'c33planner01'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'provider_credentials',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('provider', sa.String(length=48), nullable=False),
        sa.Column('encrypted_key', sa.Text(), nullable=False),
        sa.Column('base_url', sa.String(length=500), nullable=False, server_default=''),
        sa.Column('text_model', sa.Text(), nullable=False, server_default=''),
        sa.Column('image_models', sa.Text(), nullable=False, server_default=''),
        sa.Column('video_models', sa.Text(), nullable=False, server_default=''),
        sa.Column('media_provider', sa.String(length=64), nullable=False, server_default='auto'),
        sa.Column('enabled', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('priority', sa.Integer(), nullable=False, server_default='50'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('user_id','provider'),
    )
    op.create_index('ix_provider_credentials_user_id','provider_credentials',['user_id'])
    op.create_index('ix_provider_credentials_provider','provider_credentials',['provider'])


def downgrade():
    op.drop_index('ix_provider_credentials_provider', table_name='provider_credentials')
    op.drop_index('ix_provider_credentials_user_id', table_name='provider_credentials')
    op.drop_table('provider_credentials')
