"""phase 5 audit trail and snapshots

Revision ID: 20260401_phase5_audit
Revises: 20260331_mc_batch_fields
Create Date: 2026-04-01 11:20:00
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "20260401_phase5_audit"
down_revision = "20260331_mc_batch_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("timestamp", sa.DateTime(), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("entity_type", sa.String(length=50), nullable=True),
        sa.Column("entity_id", sa.String(length=200), nullable=True),
        sa.Column("model_version", sa.String(length=100), nullable=True),
        sa.Column("platform_version", sa.String(length=100), nullable=True),
        sa.Column("random_seed", sa.String(length=20), nullable=True),
        sa.Column("input_params", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("result_summary", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("ip_address", sa.String(length=45), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_audit_logs_timestamp", "audit_logs", ["timestamp"], unique=False)
    op.create_index("ix_audit_logs_user_id", "audit_logs", ["user_id"], unique=False)
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"], unique=False)
    op.create_index("ix_audit_logs_entity_type", "audit_logs", ["entity_type"], unique=False)
    op.create_index("ix_audit_logs_entity_id", "audit_logs", ["entity_id"], unique=False)

    op.create_table(
        "simulation_snapshots",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("simulation_batch_id", sa.String(length=200), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("drug_params_snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("population_params_snapshot", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("simulation_config", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("model_version", sa.String(length=100), nullable=False),
        sa.Column("platform_version", sa.String(length=100), nullable=False),
        sa.Column("result_checksum", sa.String(length=64), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_simulation_snapshots_simulation_batch_id", "simulation_snapshots", ["simulation_batch_id"], unique=False)
    op.create_index("ix_simulation_snapshots_created_at", "simulation_snapshots", ["created_at"], unique=False)
    op.create_index("ix_simulation_snapshots_result_checksum", "simulation_snapshots", ["result_checksum"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_simulation_snapshots_result_checksum", table_name="simulation_snapshots")
    op.drop_index("ix_simulation_snapshots_created_at", table_name="simulation_snapshots")
    op.drop_index("ix_simulation_snapshots_simulation_batch_id", table_name="simulation_snapshots")
    op.drop_table("simulation_snapshots")
    op.drop_index("ix_audit_logs_entity_id", table_name="audit_logs")
    op.drop_index("ix_audit_logs_entity_type", table_name="audit_logs")
    op.drop_index("ix_audit_logs_action", table_name="audit_logs")
    op.drop_index("ix_audit_logs_user_id", table_name="audit_logs")
    op.drop_index("ix_audit_logs_timestamp", table_name="audit_logs")
    op.drop_table("audit_logs")
