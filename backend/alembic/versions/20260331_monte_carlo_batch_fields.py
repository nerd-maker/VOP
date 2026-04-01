"""monte carlo batch fields

Revision ID: 20260331_mc_batch_fields
Revises: 20260325_workflow_architecture
Create Date: 2026-03-31 14:45:00
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "20260331_mc_batch_fields"
down_revision = "20260325_workflow_architecture"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("simulation_batches", sa.Column("celery_task_id", sa.String(length=200), nullable=True))
    op.add_column("simulation_batches", sa.Column("result_data", postgresql.JSONB(astext_type=sa.Text()), nullable=True))


def downgrade() -> None:
    op.drop_column("simulation_batches", "result_data")
    op.drop_column("simulation_batches", "celery_task_id")
