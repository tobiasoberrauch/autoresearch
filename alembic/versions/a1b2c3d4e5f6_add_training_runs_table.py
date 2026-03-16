"""add training_runs table

Revision ID: a1b2c3d4e5f6
Revises: 9b59ac8cd4d3
Create Date: 2026-03-15 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = '9b59ac8cd4d3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('training_runs',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('model_path', sa.String(length=512), nullable=False),
        sa.Column('material_domain', sa.String(length=255), nullable=True),
        sa.Column('epochs_completed', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('epochs_requested', sa.Integer(), nullable=False),
        sa.Column('batch_size', sa.Integer(), nullable=False, server_default='32'),
        sa.Column('learning_rate', sa.Float(), nullable=False),
        sa.Column('critic_loss_final', sa.Float(), nullable=True),
        sa.Column('generator_loss_final', sa.Float(), nullable=True),
        sa.Column('dataset_size', sa.Integer(), nullable=False),
        sa.Column('ingredient_count', sa.Integer(), nullable=False),
        sa.Column('ingredient_names', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='training'),
        sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )


def downgrade() -> None:
    op.drop_table('training_runs')
