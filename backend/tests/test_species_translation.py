from app.ml.species_translator import AllometricScaler, SpeciesTranslationEngine


engine = SpeciesTranslationEngine()
scaler = AllometricScaler()

RAT_PK = {"Cmax": 8.4, "AUC": 62.1, "Tmax": 0.5, "T_half": 2.1, "CL": 1.2}
INDIAN_PROFILE = {
    "cyp2c19_pm_freq": 0.08,
    "cyp3a5_expressor_freq": 0.57,
    "nat2_slow_acetylator_freq": 0.54,
    "mean_gfr_mL_min": 95.4,
}


def test_allometric_clearance_scaling():
    rat_cl = 1.2
    human_cl = scaler.scale(rat_cl, "clearance", "rat_wistar", "human_western")
    assert human_cl > rat_cl
    assert 50 < (human_cl / rat_cl) < 150


def test_indian_vs_western_body_weight():
    western_vd = scaler.scale(5.0, "volume", "rat_wistar", "human_western")
    indian_vd = scaler.scale(5.0, "volume", "rat_wistar", "human_indian")
    assert indian_vd < western_vd
    ratio = indian_vd / western_vd
    assert abs(ratio - (60 / 70)) < 0.01


def test_cyp2c19_drug_higher_in_indian():
    flags = {"cyp2c19_substrate": True, "nat2_substrate": False, "renal_fraction": 0.2}
    result = engine.translate_rat_to_indian_human(RAT_PK, flags, INDIAN_PROFILE)
    assert result.indian_vs_western_delta_pct["AUC_pct"] > 0
    assert result.cyp_correction_factor > 1.0


def test_nat2_drug_critical_warning():
    flags = {"nat2_substrate": True, "cyp2c19_substrate": False, "renal_fraction": 0.3}
    result = engine.translate_rat_to_indian_human(RAT_PK, flags, INDIAN_PROFILE)
    assert result.nat2_correction_factor > 1.0
    assert any("hepatotoxic" in warning.lower() or "acetylator" in warning.lower() for warning in result.warnings)


def test_nat2_slow_profile_auc_exceeds_rapid_profile():
    flags = {"nat2_substrate": True, "cyp2c19_substrate": False, "renal_fraction": 0.3}
    slow = engine.translate_rat_to_indian_human(RAT_PK, flags, {**INDIAN_PROFILE, "nat2_slow_acetylator_freq": 0.65})
    rapid = engine.translate_rat_to_indian_human(RAT_PK, flags, {**INDIAN_PROFILE, "nat2_slow_acetylator_freq": 0.20})
    assert slow.predicted_AUC > rapid.predicted_AUC


def test_confidence_score_range():
    flags = {"cyp2c19_substrate": False, "nat2_substrate": False, "renal_fraction": 0.2}
    result = engine.translate_rat_to_indian_human(RAT_PK, flags, INDIAN_PROFILE)
    assert 0.0 <= result.confidence_score <= 1.0


def test_result_values_positive():
    flags = {"cyp2c19_substrate": True, "nat2_substrate": True, "renal_fraction": 0.5}
    result = engine.translate_rat_to_indian_human(RAT_PK, flags, INDIAN_PROFILE)
    assert result.predicted_Cmax > 0
    assert result.predicted_AUC > 0
    assert result.predicted_T_half > 0
