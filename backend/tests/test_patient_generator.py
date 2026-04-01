import numpy as np

from app.ml.patient_generator import IndianPatientGenerator


generator = IndianPatientGenerator()


def test_cohort_size():
    patients = generator.generate_cohort(n=100, seed=42)
    assert len(patients) == 100


def test_body_weight_indian_range():
    patients = generator.generate_cohort(n=500, seed=42)
    weights = [patient.body_weight_kg for patient in patients]
    assert 55 <= np.mean(weights) <= 66
    assert all(weight < 70 for weight in weights)


def test_cyp2c19_pm_frequency():
    patients = generator.generate_cohort(n=1000, seed=42)
    pm_count = sum(1 for patient in patients if patient.cyp2c19_phenotype == "PM")
    pm_freq = pm_count / len(patients)
    assert 0.04 <= pm_freq <= 0.14


def test_nat2_slow_frequency():
    patients = generator.generate_cohort(n=1000, seed=42)
    slow_count = sum(1 for patient in patients if patient.nat2_phenotype == "slow")
    assert 0.45 <= (slow_count / len(patients)) <= 0.65


def test_ckd_patients_have_low_gfr():
    patients = generator.generate_cohort(n=500, seed=42)
    ckd_gfrs = [patient.gfr_mL_min for patient in patients if patient.has_ckd]
    if ckd_gfrs:
        assert all(gfr <= 60 for gfr in ckd_gfrs)


def test_reproducibility():
    cohort_a = generator.generate_cohort(n=100, seed=42)
    cohort_b = generator.generate_cohort(n=100, seed=42)
    assert cohort_a[0].body_weight_kg == cohort_b[0].body_weight_kg


def test_validation_passes():
    patients = generator.generate_cohort(n=1000, seed=42)
    assert generator.validate_cohort(patients) is True

