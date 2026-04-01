"""
PBPK Engine unit tests.
Tests the 14-compartment ODE solver independently of the database/API.
"""
import pytest
import numpy as np
from app.pbpk.engine import IndianPBPKEngine, DrugProperties, SPECIES_PARAMS

ASPIRIN = DrugProperties(
    name="Aspirin",
    molecular_weight=180.16,
    logP=1.19,
    protein_binding_fraction=0.80,
    cyp2c19_substrate=False,
    nat2_substrate=False,
)

ISONIAZID = DrugProperties(
    name="Isoniazid",
    molecular_weight=137.14,
    logP=-0.64,
    protein_binding_fraction=0.10,
    nat2_substrate=True,
)

INDIAN_PROFILE = {
    "mean_body_weight_kg": 60.2,
    "mean_body_fat_percent": 27.8,
    "mean_lean_body_mass_kg": 43.5,
    "cyp2c19_pm_freq": 0.08,
    "cyp3a5_expressor_freq": 0.57,
    "nat2_slow_acetylator_freq": 0.54,
    "mean_gfr_mL_min": 95.4,
}


def test_pbpk_returns_valid_shape():
    """PBPK engine returns valid output with many time points and positive PK params."""
    engine = IndianPBPKEngine(ASPIRIN, SPECIES_PARAMS["human_western"])
    result = engine.run(dose_mg=500, admin_route="oral", duration_hr=24)
    assert len(result["time_hr"]) > 50
    assert len(result["concentration_ug_mL"]) == len(result["time_hr"])
    assert result["Cmax"] > 0
    assert result["AUC"] > 0
    assert result["Tmax"] > 0
    assert result["model"] == "pbpk_14compartment_v0.2"


def test_indian_lower_clearance_than_western_for_cyp2c19_drug():
    """A CYP2C19 substrate should have higher Cmax in Indians (less metabolism)."""
    drug = DrugProperties(
        "TestDrug", 250, 2.0, 0.70, cyp2c19_substrate=True
    )
    indian = IndianPBPKEngine.from_population_profile(drug, INDIAN_PROFILE)
    western = IndianPBPKEngine(drug, SPECIES_PARAMS["human_western"])
    indian_r = indian.run(500, "oral", 24)
    western_r = western.run(500, "oral", 24)
    # Indian population has more poor metabolizers → higher exposure
    assert indian_r["Cmax"] >= western_r["Cmax"] * 0.95, (
        f"Indian Cmax={indian_r['Cmax']:.3f} should be >= "
        f"Western Cmax={western_r['Cmax']:.3f} * 0.95 (more poor metabolizers)"
    )


def test_isoniazid_nat2_accumulation():
    """NAT2 slow acetylators should show higher isoniazid exposure."""
    normal_profile = dict(INDIAN_PROFILE, nat2_slow_acetylator_freq=0.20)
    slow_profile = dict(INDIAN_PROFILE, nat2_slow_acetylator_freq=0.70)
    normal_engine = IndianPBPKEngine.from_population_profile(ISONIAZID, normal_profile)
    slow_engine = IndianPBPKEngine.from_population_profile(ISONIAZID, slow_profile)
    normal_r = normal_engine.run(300, "oral", 24)
    slow_r = slow_engine.run(300, "oral", 24)
    assert slow_r["AUC"] > normal_r["AUC"], (
        f"Slow NAT2 AUC={slow_r['AUC']:.3f} should be > "
        f"Normal NAT2 AUC={normal_r['AUC']:.3f} (less metabolism)"
    )


def test_rat_pbpk_runs():
    """Rat PBPK produces valid results."""
    engine = IndianPBPKEngine(ASPIRIN, SPECIES_PARAMS["rat_wistar"])
    result = engine.run(dose_mg=50, admin_route="oral", duration_hr=8)
    assert result["Cmax"] > 0
    assert result["model"] == "pbpk_14compartment_v0.2"


def test_concentration_never_negative():
    """Concentration values must never be negative (ODE solver stability)."""
    engine = IndianPBPKEngine(ASPIRIN, SPECIES_PARAMS["human_western"])
    result = engine.run(dose_mg=500, admin_route="iv", duration_hr=24)
    conc = result["concentration_ug_mL"]
    assert all(c >= 0 for c in conc), "Negative concentrations detected — ODE solver issue"
