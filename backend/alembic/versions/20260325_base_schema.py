"""base schema

Revision ID: 20260325_base_schema
Revises:
Create Date: 2026-03-25 17:00:00
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "20260325_base_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=200), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=True),
        sa.Column("is_superuser", sa.Boolean(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)

    op.create_table(
        "indian_population_profiles",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("profile_name", sa.String(length=100), nullable=False),
        sa.Column("region", sa.String(length=100), nullable=True),
        sa.Column("state", sa.String(length=100), nullable=True),
        sa.Column("age_group", sa.String(length=50), nullable=True),
        sa.Column("sex", sa.String(length=10), nullable=True),
        sa.Column("mean_body_weight_kg", sa.Float(), nullable=True),
        sa.Column("mean_bmi", sa.Float(), nullable=True),
        sa.Column("mean_body_fat_percent", sa.Float(), nullable=True),
        sa.Column("mean_lean_body_mass_kg", sa.Float(), nullable=True),
        sa.Column("mean_visceral_fat_index", sa.Float(), nullable=True),
        sa.Column("mean_total_body_water_L", sa.Float(), nullable=True),
        sa.Column("cyp2c19_star2_freq", sa.Float(), nullable=True),
        sa.Column("cyp2c19_star17_freq", sa.Float(), nullable=True),
        sa.Column("cyp2c19_pm_freq", sa.Float(), nullable=True),
        sa.Column("cyp2d6_star4_freq", sa.Float(), nullable=True),
        sa.Column("cyp2d6_star10_freq", sa.Float(), nullable=True),
        sa.Column("cyp2d6_pm_freq", sa.Float(), nullable=True),
        sa.Column("cyp3a5_star3_freq", sa.Float(), nullable=True),
        sa.Column("cyp3a5_expressor_freq", sa.Float(), nullable=True),
        sa.Column("nat2_slow_acetylator_freq", sa.Float(), nullable=True),
        sa.Column("gastric_pH_fasted", sa.Float(), nullable=True),
        sa.Column("gastric_emptying_time_min", sa.Float(), nullable=True),
        sa.Column("intestinal_transit_time_hr", sa.Float(), nullable=True),
        sa.Column("pgp_expression_level", sa.String(length=20), nullable=True),
        sa.Column("diet_type", sa.String(length=50), nullable=True),
        sa.Column("mean_gfr_mL_min", sa.Float(), nullable=True),
        sa.Column("ckd_prevalence_fraction", sa.Float(), nullable=True),
        sa.Column("albumin_g_dL", sa.Float(), nullable=True),
        sa.Column("alpha1_agp_mg_dL", sa.Float(), nullable=True),
        sa.Column("t2dm_prevalence", sa.Float(), nullable=True),
        sa.Column("tb_prevalence", sa.Float(), nullable=True),
        sa.Column("malnutrition_prevalence", sa.Float(), nullable=True),
        sa.Column("mean_cardiac_output_L_min", sa.Float(), nullable=True),
        sa.Column("mean_hepatic_blood_flow_mL_min", sa.Float(), nullable=True),
        sa.Column("data_sources", sa.JSON(), nullable=True),
        sa.Column("confidence_score", sa.Float(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("profile_name"),
    )

    op.create_table(
        "drugs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("smiles", sa.Text(), nullable=True),
        sa.Column("molecular_weight", sa.Float(), nullable=True),
        sa.Column("logP", sa.Float(), nullable=True),
        sa.Column("pKa", sa.Float(), nullable=True),
        sa.Column("protein_binding", sa.Float(), nullable=True),
        sa.Column("cyp3a4_substrate", sa.Boolean(), nullable=True),
        sa.Column("cyp2c19_substrate", sa.Boolean(), nullable=True),
        sa.Column("cyp2d6_substrate", sa.Boolean(), nullable=True),
        sa.Column("cyp3a5_substrate", sa.Boolean(), nullable=True),
        sa.Column("nat2_substrate", sa.Boolean(), nullable=True),
        sa.Column("pgp_substrate", sa.Boolean(), nullable=True),
        sa.Column("drug_class", sa.String(length=100), nullable=True),
        sa.Column("admin_routes", sa.JSON(), nullable=True),
        sa.Column("therapeutic_area", sa.String(length=200), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_drugs_name"), "drugs", ["name"], unique=False)

    op.create_table(
        "simulations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("drug_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("population_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("species", sa.String(length=50), nullable=True),
        sa.Column("dose_mg", sa.Float(), nullable=False),
        sa.Column("admin_route", sa.String(length=50), nullable=True),
        sa.Column("duration_hr", sa.Float(), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=True),
        sa.Column("celery_task_id", sa.String(length=200), nullable=True),
        sa.Column("result_data", sa.JSON(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("model_version", sa.String(length=50), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["drug_id"], ["drugs.id"]),
        sa.ForeignKeyConstraint(["population_id"], ["indian_population_profiles.id"]),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("simulations")
    op.drop_index(op.f("ix_drugs_name"), table_name="drugs")
    op.drop_table("drugs")
    op.drop_table("indian_population_profiles")
    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")
