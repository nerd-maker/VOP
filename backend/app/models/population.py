"""
Indian Population Profile ORM model.
Contains >40 India-specific physiological and pharmacogenomic parameters
sourced from IndiGen Programme, NFHS-5, and peer-reviewed literature.
"""
import uuid

from sqlalchemy import Column, String, Float, JSON
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base


class IndianPopulationProfile(Base):
    __tablename__ = "indian_population_profiles"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    profile_name = Column(String(100), unique=True, nullable=False)
    region = Column(String(100))   # North / South / East / West / Northeast
    state = Column(String(100))    # Maharashtra, Tamil Nadu, UP, Bengal, Gujarat, Punjab
    age_group = Column(String(50)) # pediatric / adult_18_40 / adult_40_60 / geriatric_60plus
    sex = Column(String(10))       # male / female

    # ── Body composition — INDIA-SPECIFIC (NOT Western 70 kg defaults) ──
    mean_body_weight_kg = Column(Float)      # Indian male: ~60 kg, female: ~50 kg
    mean_bmi = Column(Float)                  # Indian mean: 22.9
    mean_body_fat_percent = Column(Float)     # Indian paradox: higher fat at lower BMI
    mean_lean_body_mass_kg = Column(Float)
    mean_visceral_fat_index = Column(Float)   # 1.8 vs 1.2 Western
    mean_total_body_water_L = Column(Float)

    # ── CYP Enzyme Allele Frequencies — IndiGen Programme data ──
    cyp2c19_star2_freq = Column(Float)        # 0.29 South Asian — poor metabolizer allele
    cyp2c19_star17_freq = Column(Float)       # 0.18 — rapid metabolizer allele
    cyp2c19_pm_freq = Column(Float)           # 0.08 — poor metabolizer phenotype freq
    cyp2d6_star4_freq = Column(Float)         # 0.06
    cyp2d6_star10_freq = Column(Float)        # 0.21 — high in South Asians
    cyp2d6_pm_freq = Column(Float)            # 0.02
    cyp3a5_star3_freq = Column(Float)         # 0.45 — non-expressor allele
    cyp3a5_expressor_freq = Column(Float)     # 0.55 — MUCH higher than Caucasians (0.25)
    nat2_slow_acetylator_freq = Column(Float) # 0.55 — critical for isoniazid dosing

    # ── GI Parameters — affects oral bioavailability ──
    gastric_pH_fasted = Column(Float)          # 1.8 Indian baseline
    gastric_emptying_time_min = Column(Float)  # 28 min
    intestinal_transit_time_hr = Column(Float) # 5.2 hr
    pgp_expression_level = Column(String(20))  # low / normal / elevated
    diet_type = Column(String(50))             # vegetarian / non-veg / mixed / high_spice

    # ── Renal Parameters ──
    mean_gfr_mL_min = Column(Float)            # 94.2 — lower than Western baseline
    ckd_prevalence_fraction = Column(Float)    # 0.17 — 17% Indian adult population

    # ── Plasma proteins ──
    albumin_g_dL = Column(Float)               # 4.1
    alpha1_agp_mg_dL = Column(Float)           # affects basic drug binding

    # ── Comorbidity prevalence ──
    t2dm_prevalence = Column(Float)            # Type 2 diabetes — 0.11 (77 M patients)
    tb_prevalence = Column(Float)              # Active TB — critical for drug interaction
    malnutrition_prevalence = Column(Float)    # Affects Vd and protein binding

    # ── Cardiac parameters ──
    mean_cardiac_output_L_min = Column(Float)          # 4.7 L/min
    mean_hepatic_blood_flow_mL_min = Column(Float)     # 1300 mL/min

    # ── Metadata ──
    data_sources = Column(JSON)                # List of citations for each parameter
    confidence_score = Column(Float)           # 0–1: how well validated is this profile

    def __repr__(self):
        return f"<IndianPopulationProfile(name={self.profile_name!r}, region={self.region!r})>"
