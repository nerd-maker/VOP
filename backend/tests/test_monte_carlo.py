from dataclasses import asdict
from uuid import uuid4

import numpy as np
import pytest
from sqlalchemy import select

import app.routers.simulations as simulations_router
from app.ml.patient_generator import IndianPatientGenerator
from app.models.drug_version import DrugVersion
from app.models.population import IndianPopulationProfile
from app.models.simulation_batch import SimulationBatch
from app.pbpk.engine import DrugProperties, IndianPBPKEngine


generator = IndianPatientGenerator()
ASPIRIN = DrugProperties(
    name="Aspirin",
    molecular_weight=180.16,
    logP=1.19,
    protein_binding_fraction=0.80,
)
ISONIAZID = DrugProperties(
    name="Isoniazid",
    molecular_weight=137.14,
    logP=-0.64,
    protein_binding_fraction=0.10,
    nat2_substrate=True,
)


def _run_small_mc(drug: DrugProperties, n: int = 50, seed: int = 42):
    patients = generator.generate_cohort(n=n, seed=seed)
    results = []
    for patient in patients:
        try:
            params = {
                "BW_kg": patient.body_weight_kg,
                "CO_L_hr": patient.cardiac_output_L_hr,
                "Vplasma_L": 3.0 * (patient.body_weight_kg / 70),
                "Vliver_L": 1.69 * (patient.body_weight_kg / 70),
                "Vkidney_L": 0.31 * (patient.body_weight_kg / 70),
                "Vgut_L": 1.65 * (patient.body_weight_kg / 70),
                "Vlung_L": 0.53 * (patient.body_weight_kg / 70),
                "Vbrain_L": 1.41 * (patient.body_weight_kg / 70),
                "Vmuscle_L": patient.lean_body_mass_kg * 0.55,
                "Vfat_L": patient.body_weight_kg * (patient.body_fat_percent / 100) / 0.9,
                "Vbone_L": 10.5 * (patient.body_weight_kg / 70),
                "Vspleen_L": 0.19 * (patient.body_weight_kg / 70),
                "Vheart_L": 0.33 * (patient.body_weight_kg / 70),
                "Vskin_L": 3.71 * (patient.body_weight_kg / 70),
                "Qliver_frac": 0.215,
                "Qkidney_frac": 0.190,
                "Qgut_frac": 0.181,
                "Qlung_frac": 1.00,
                "Qbrain_frac": 0.114,
                "Qmuscle_frac": 0.170,
                "Qfat_frac": 0.050,
                "Qbone_frac": 0.050,
                "Qspleen_frac": 0.030,
                "Qheart_frac": 0.040,
                "Qskin_frac": 0.058,
                "cyp2c19_activity_rel": patient.cyp2c19_activity,
                "cyp3a_activity_rel": 1.0 + (patient.cyp3a5_activity * 0.30),
                "nat2_activity_rel": patient.nat2_activity,
                "GFR_mL_min": patient.gfr_mL_min,
            }
            engine = IndianPBPKEngine(drug, params)
            result = engine.run(500, "oral", 24)
            results.append(
                {
                    "Cmax": result["Cmax"],
                    "AUC": result["AUC"],
                    "cyp2c19": patient.cyp2c19_phenotype,
                    "nat2": patient.nat2_phenotype,
                    "ckd": patient.has_ckd,
                }
            )
        except Exception:
            pass
    return results


def test_population_produces_distribution():
    results = _run_small_mc(ASPIRIN, n=50)
    cmax_values = [result["Cmax"] for result in results]
    assert len(cmax_values) >= 40
    assert np.std(cmax_values) > 0
    assert min(cmax_values) < (max(cmax_values) * 0.5)


def test_pm_higher_cmax_than_nm():
    cyp_drug = DrugProperties(
        name="CYPdrug",
        molecular_weight=250,
        logP=2.0,
        protein_binding_fraction=0.70,
        cyp2c19_substrate=True,
    )
    results = _run_small_mc(cyp_drug, n=100)
    pm_cmax = [result["Cmax"] for result in results if result["cyp2c19"] == "PM"]
    nm_cmax = [result["Cmax"] for result in results if result["cyp2c19"] == "NM"]
    if pm_cmax and nm_cmax:
        assert np.median(pm_cmax) > np.median(nm_cmax)


def test_isoniazid_nat2_variability():
    results = _run_small_mc(ISONIAZID, n=100)
    slow = [result["Cmax"] for result in results if result["nat2"] == "slow"]
    rapid = [result["Cmax"] for result in results if result["nat2"] == "rapid"]
    if slow and rapid:
        assert np.median(slow) > np.median(rapid)


def test_ckd_higher_exposure():
    renal_drug = DrugProperties(
        name="RenalDrug",
        molecular_weight=150,
        logP=-0.5,
        protein_binding_fraction=0.30,
        renal_fraction=0.80,
    )
    results = _run_small_mc(renal_drug, n=100)
    ckd = [result["Cmax"] for result in results if result["ckd"]]
    no_ckd = [result["Cmax"] for result in results if not result["ckd"]]
    if ckd and no_ckd:
        assert np.median(ckd) > np.median(no_ckd)


async def _create_monte_carlo_fixture_data(client, auth_headers, db_session):
    project_response = await client.post("/api/v1/projects/", headers=auth_headers, json={"name": "MC Project"})
    assert project_response.status_code == 201
    project_id = project_response.json()["id"]

    drug_response = await client.post(
        f"/api/v1/projects/{project_id}/drugs",
        headers=auth_headers,
        json={
            "name": "MC Drug",
            "smiles": "CC(=O)Oc1ccccc1C(=O)O",
            "molecular_weight": 180.16,
            "logP": 1.19,
            "protein_binding": 80,
            "admin_routes": ["oral"],
        },
    )
    assert drug_response.status_code == 201
    drug_id = drug_response.json()["id"]

    version_response = await client.post(
        f"/api/v1/drugs/{drug_id}/versions",
        headers=auth_headers,
        json={
            "parameters": {
                "molecular_weight": 180.16,
                "logP": 1.19,
                "protein_binding_fraction": 0.80,
                "pKa": 3.5,
                "cyp_substrates": {"cyp3a4": False, "cyp2c19": False, "cyp3a5": False, "nat2": False, "pgp": False},
                "admin_routes": ["oral"],
                "oral_bioavailability": 0.85,
                "renal_fraction": 0.3,
                "smiles": "CC(=O)Oc1ccccc1C(=O)O",
                "version_note": "Monte Carlo baseline",
            }
        },
    )
    assert version_response.status_code == 201
    version_id = version_response.json()["id"]

    profile = IndianPopulationProfile(
        id=uuid4(),
        profile_name="mc_profile",
        region="West",
        state="Maharashtra",
        age_group="adult_18_40",
        sex="male",
        mean_body_weight_kg=60.2,
        cyp3a5_expressor_freq=0.55,
        ckd_prevalence_fraction=0.17,
        t2dm_prevalence=0.11,
        malnutrition_prevalence=0.08,
        mean_gfr_mL_min=94.2,
        gastric_pH_fasted=1.8,
        albumin_g_dL=4.1,
        alpha1_agp_mg_dL=92.0,
    )
    db_session.add(profile)
    await db_session.commit()

    return {
        "project_id": project_id,
        "version_id": version_id,
        "profile_id": str(profile.id),
    }


@pytest.mark.asyncio
async def test_monte_carlo_api_dispatch(client, auth_headers, db_session, monkeypatch):
    ids = await _create_monte_carlo_fixture_data(client, auth_headers, db_session)

    class FakeAsyncResult:
        id = "fake-monte-carlo-task"

    class FakeDispatcher:
        @staticmethod
        def delay(*args, **kwargs):
            return FakeAsyncResult()

    monkeypatch.setattr(simulations_router, "run_monte_carlo_simulation", FakeDispatcher())

    response = await client.post(
        "/api/v1/simulations/monte-carlo",
        headers=auth_headers,
        json={
            "project_id": ids["project_id"],
            "drug_version_id": ids["version_id"],
            "population_profile_id": ids["profile_id"],
            "dose_mg": 300,
            "admin_route": "oral",
            "duration_hr": 24,
            "n_patients": 50,
            "seed": 42,
        },
    )
    assert response.status_code == 202
    assert "batch_id" in response.json()


@pytest.mark.asyncio
async def test_monte_carlo_result_polling_path(client, auth_headers, db_session, monkeypatch):
    ids = await _create_monte_carlo_fixture_data(client, auth_headers, db_session)

    class FakeAsyncResult:
        id = "fake-monte-carlo-polling-task"

    class FakeDispatcher:
        @staticmethod
        def delay(*args, **kwargs):
            return FakeAsyncResult()

    monkeypatch.setattr(simulations_router, "run_monte_carlo_simulation", FakeDispatcher())

    dispatch_response = await client.post(
        "/api/v1/simulations/monte-carlo",
        headers=auth_headers,
        json={
            "project_id": ids["project_id"],
            "drug_version_id": ids["version_id"],
            "population_profile_id": ids["profile_id"],
            "dose_mg": 300,
            "admin_route": "oral",
            "duration_hr": 24,
            "n_patients": 50,
            "seed": 42,
            "tox_threshold_ug_mL": 8.0,
            "efficacy_threshold_ug_mL": 2.0,
        },
    )
    assert dispatch_response.status_code == 202
    batch_id = dispatch_response.json()["batch_id"]

    pending_response = await client.get(f"/api/v1/simulations/monte-carlo/{batch_id}", headers=auth_headers)
    assert pending_response.status_code == 425
    assert "Poll again" in pending_response.json()["detail"]

    batch = (
        await db_session.execute(select(SimulationBatch).where(SimulationBatch.id == batch_id))
    ).scalar_one()
    batch.status = "completed"
    batch.result_data = {
        "n_patients": 50,
        "Cmax_median": 4.1,
        "Cmax_mean": 4.3,
        "Cmax_sd": 1.2,
        "Cmax_p5": 2.1,
        "Cmax_p25": 3.2,
        "Cmax_p75": 5.0,
        "Cmax_p95": 9.8,
        "AUC_median": 38.7,
        "AUC_mean": 39.1,
        "AUC_sd": 6.4,
        "AUC_p5": 24.5,
        "AUC_p95": 61.2,
        "T_half_median": 5.1,
        "T_half_p5": 3.8,
        "T_half_p95": 7.9,
        "subgroup_Cmax": {"CYP2C19_PM": 8.3, "CYP2C19_NM": 4.0, "CKD": 6.1},
        "subgroup_AUC": {"CYP2C19_PM": 54.2, "CYP2C19_NM": 34.8, "CKD": 49.5},
        "pct_exceeding_tox_threshold": 6.0,
        "pct_below_efficacy_threshold": 4.0,
        "indian_risk_flags": [
            {
                "flag": "HIGH_CYP2C19_VARIABILITY",
                "severity": "HIGH",
                "detail": "PM subgroup shows materially higher exposure.",
                "recommendation": "Consider genotype-guided dosing.",
            }
        ],
        "dose_recommendation": "Consider genotype-guided dosing.",
        "Cmax_distribution": [2.1, 4.0, 4.1, 5.2, 9.8],
        "AUC_distribution": [24.5, 34.8, 38.7, 49.5, 61.2],
        "mean_concentration_time_curve": {
            "time_hr": [0, 1, 2, 4, 8],
            "conc_mean": [0.0, 2.3, 4.3, 3.1, 1.2],
            "conc_p5": [0.0, 1.1, 2.1, 1.7, 0.5],
            "conc_p95": [0.0, 4.5, 9.8, 6.0, 2.4],
        },
    }
    await db_session.commit()

    completed_response = await client.get(f"/api/v1/simulations/monte-carlo/{batch_id}", headers=auth_headers)
    assert completed_response.status_code == 200
    payload = completed_response.json()
    assert payload["batch_id"] == batch_id
    assert payload["status"] == "completed"
    assert payload["result"]["n_patients"] == 50
    assert payload["result"]["Cmax_p95"] == 9.8
    assert payload["result"]["indian_risk_flags"][0]["flag"] == "HIGH_CYP2C19_VARIABILITY"
