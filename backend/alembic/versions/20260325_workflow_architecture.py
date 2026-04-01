"""workflow architecture

Revision ID: 20260325_workflow_architecture
Revises:
Create Date: 2026-03-25 17:30:00
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "20260325_workflow_architecture"
down_revision = "20260325_base_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "projects",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=300), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_projects_name"), "projects", ["name"], unique=False)
    op.create_index(op.f("ix_projects_owner_id"), "projects", ["owner_id"], unique=False)

    op.add_column("drugs", sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.create_foreign_key("fk_drugs_project_id_projects", "drugs", "projects", ["project_id"], ["id"])
    op.create_index(op.f("ix_drugs_project_id"), "drugs", ["project_id"], unique=False)

    op.create_table(
        "drug_versions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("drug_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("parameters", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("changelog", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["drug_id"], ["drugs.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_drug_versions_drug_id"), "drug_versions", ["drug_id"], unique=False)

    op.create_table(
        "simulation_batches",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("drug_version_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=300), nullable=True),
        sa.Column("batch_type", sa.String(length=50), nullable=True),
        sa.Column("species_list", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["drug_version_id"], ["drug_versions.id"]),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_simulation_batches_drug_version_id"), "simulation_batches", ["drug_version_id"], unique=False)
    op.create_index(op.f("ix_simulation_batches_project_id"), "simulation_batches", ["project_id"], unique=False)

    op.create_table(
        "simulation_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("batch_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("population_profile_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("dose_mg", sa.Float(), nullable=False),
        sa.Column("admin_route", sa.String(length=50), nullable=True),
        sa.Column("duration_hr", sa.Float(), nullable=True),
        sa.Column("species", sa.String(length=50), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=True),
        sa.Column("celery_task_id", sa.String(length=200), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["batch_id"], ["simulation_batches.id"]),
        sa.ForeignKeyConstraint(["population_profile_id"], ["indian_population_profiles.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_simulation_runs_batch_id"), "simulation_runs", ["batch_id"], unique=False)

    op.create_table(
        "simulation_results",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("pk_data", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("cmax_value", sa.Float(), nullable=True),
        sa.Column("tmax_value", sa.Float(), nullable=True),
        sa.Column("auc_value", sa.Float(), nullable=True),
        sa.Column("half_life_value", sa.Float(), nullable=True),
        sa.Column("minio_path", sa.String(length=500), nullable=True),
        sa.Column("model_version", sa.String(length=50), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["run_id"], ["simulation_runs.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("run_id"),
    )
    op.create_index(op.f("ix_simulation_results_run_id"), "simulation_results", ["run_id"], unique=True)


def downgrade() -> None:
    op.drop_index(op.f("ix_simulation_results_run_id"), table_name="simulation_results")
    op.drop_table("simulation_results")
    op.drop_index(op.f("ix_simulation_runs_batch_id"), table_name="simulation_runs")
    op.drop_table("simulation_runs")
    op.drop_index(op.f("ix_simulation_batches_project_id"), table_name="simulation_batches")
    op.drop_index(op.f("ix_simulation_batches_drug_version_id"), table_name="simulation_batches")
    op.drop_table("simulation_batches")
    op.drop_index(op.f("ix_drug_versions_drug_id"), table_name="drug_versions")
    op.drop_table("drug_versions")
    op.drop_index(op.f("ix_drugs_project_id"), table_name="drugs")
    op.drop_constraint("fk_drugs_project_id_projects", "drugs", type_="foreignkey")
    op.drop_column("drugs", "project_id")
    op.drop_index(op.f("ix_projects_owner_id"), table_name="projects")
    op.drop_index(op.f("ix_projects_name"), table_name="projects")
    op.drop_table("projects")
