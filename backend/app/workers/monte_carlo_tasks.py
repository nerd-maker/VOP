from __future__ import annotations

import asyncio
from dataclasses import asdict, fields
import hashlib
import json
import logging

from celery import group

from app.config import settings
from app.database import sync_session
from app.ml.patient_generator import IndianPatientGenerator, VirtualPatient
from app.models.audit import AuditLog, SimulationSnapshot
from app.pbpk.engine import DrugProperties, IndianPBPKEngine
from app.services.monte_carlo import aggregate_population_results
from app.services.regcheck_bridge import RegCheckBridgeService
from app.utils.storage import upload_simulation_result
from app.workers.celery_app import celery


logger = logging.getLogger(__name__)


@celery.task(bind=True, max_retries=2, time_limit=30)
def run_single_patient_pbpk(self, patient_dict: dict, drug_dict: dict, dose_mg: float, admin_route: str, duration_hr: float):
    try:
        allowed_fields = {field.name for field in fields(VirtualPatient)}
        patient = VirtualPatient(**{key: value for key, value in patient_dict.items() if key in allowed_fields})
        drug = DrugProperties(**drug_dict)
        patient_params = {
            "BW_kg": patient.body_weight_kg,
            "CO_L_hr": patient.cardiac_output_L_hr,
            "Vplasma_L": 3.0 * (patient.body_weight_kg / 70.0),
            "Vliver_L": 1.69 * (patient.body_weight_kg / 70.0),
            "Vkidney_L": 0.31 * (patient.body_weight_kg / 70.0),
            "Vgut_L": 1.65 * (patient.body_weight_kg / 70.0),
            "Vlung_L": 0.53 * (patient.body_weight_kg / 70.0),
            "Vbrain_L": 1.41 * (patient.body_weight_kg / 70.0),
            "Vmuscle_L": patient.lean_body_mass_kg * 0.55,
            "Vfat_L": patient.body_weight_kg * (patient.body_fat_percent / 100) / 0.9,
            "Vbone_L": 10.5 * (patient.body_weight_kg / 70.0),
            "Vspleen_L": 0.19 * (patient.body_weight_kg / 70.0),
            "Vheart_L": 0.33 * (patient.body_weight_kg / 70.0),
            "Vskin_L": 3.71 * (patient.body_weight_kg / 70.0),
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
        engine = IndianPBPKEngine(drug, patient_params)
        result = engine.run(dose_mg=dose_mg, admin_route=admin_route, duration_hr=duration_hr)
        return {
            "patient_id": patient.patient_id,
            "Cmax": result["Cmax"],
            "AUC": result["AUC"],
            "Tmax": result["Tmax"],
            "T_half": result["T_half"],
            "concentration_time": {
                "time_hr": result["time_hr"][:50],
                "conc": result["concentration_ug_mL"][:50],
            },
            "patient_meta": {
                "cyp2c19": patient.cyp2c19_phenotype,
                "nat2": patient.nat2_phenotype,
                "ckd": patient.has_ckd,
                "gfr": patient.gfr_mL_min,
                "age": patient.age,
                "bw": patient.body_weight_kg,
                "t2dm": patient.has_t2dm,
            },
        }
    except Exception as exc:
        return {"patient_id": patient_dict.get("patient_id", "unknown"), "error": str(exc)}


@celery.task(bind=True, max_retries=2, time_limit=600)
def run_monte_carlo_simulation(
    self,
    simulation_batch_id: str,
    drug_dict: dict,
    population_profile_dict: dict,
    dose_mg: float,
    admin_route: str,
    duration_hr: float,
    n_patients: int = 1000,
    seed: int = 42,
    tox_threshold: float | None = None,
    efficacy_threshold: float | None = None,
):
    from app.models.simulation_batch import SimulationBatch

    with sync_session() as db:
        batch = db.query(SimulationBatch).filter(SimulationBatch.id == simulation_batch_id).first()
        if batch:
            batch.status = "running"
            db.add(
                AuditLog(
                    action="MONTE_CARLO_STARTED",
                    entity_type="SimulationBatch",
                    entity_id=str(simulation_batch_id),
                    model_version="pbpk_14compartment_v0.2",
                    platform_version=settings.PLATFORM_VERSION,
                    random_seed=str(seed),
                    input_params={
                        "dose_mg": dose_mg,
                        "admin_route": admin_route,
                        "duration_hr": duration_hr,
                        "n_patients": n_patients,
                    },
                    notes="Monte Carlo simulation worker started",
                )
            )
            db.commit()

    try:
        generator = IndianPatientGenerator()
        patients = generator.generate_cohort(n=n_patients, population_profile=population_profile_dict, seed=seed)
        generator.validate_cohort(patients)

        job = group(
            run_single_patient_pbpk.s(asdict(patient), drug_dict, dose_mg, admin_route, duration_hr)
            for patient in patients
        )
        async_result = job.apply_async()
        raw_results = async_result.get(timeout=540, disable_sync_subtasks=False)
        aggregated = aggregate_population_results(raw_results, tox_threshold, efficacy_threshold)
        aggregated.update(
            {
                "drug_name": drug_dict.get("name", "Unknown"),
                "population_profile": population_profile_dict.get("profile_name", "Indian Population"),
                "dose_mg": dose_mg,
                "admin_route": admin_route,
                "duration_hr": duration_hr,
                "seed": seed,
                "model_version": "pbpk_14compartment_v0.2",
                "platform_version": settings.PLATFORM_VERSION,
            }
        )

        upload_simulation_result(f"mc_{simulation_batch_id}", aggregated)
        result_checksum = hashlib.sha256(json.dumps(aggregated, sort_keys=True, default=str).encode()).hexdigest()

        with sync_session() as db:
            batch = db.query(SimulationBatch).filter(SimulationBatch.id == simulation_batch_id).first()
            if batch:
                batch.status = "completed"
                batch.result_data = aggregated
                db.add(
                    SimulationSnapshot(
                        simulation_batch_id=str(simulation_batch_id),
                        drug_params_snapshot=drug_dict,
                        population_params_snapshot=population_profile_dict,
                        simulation_config={
                            "dose_mg": dose_mg,
                            "admin_route": admin_route,
                            "duration_hr": duration_hr,
                            "n_patients": n_patients,
                            "seed": seed,
                            "tox_threshold": tox_threshold,
                            "efficacy_threshold": efficacy_threshold,
                        },
                        model_version="pbpk_14compartment_v0.2",
                        platform_version=settings.PLATFORM_VERSION,
                        result_checksum=result_checksum,
                    )
                )
                db.add(
                    AuditLog(
                        action="MONTE_CARLO_COMPLETED",
                        entity_type="SimulationBatch",
                        entity_id=str(simulation_batch_id),
                        model_version="pbpk_14compartment_v0.2",
                        platform_version=settings.PLATFORM_VERSION,
                        random_seed=str(seed),
                        result_summary={
                            "n_patients": aggregated.get("n_patients"),
                            "Cmax_median": aggregated.get("Cmax_median"),
                            "AUC_median": aggregated.get("AUC_median"),
                        },
                        notes="Monte Carlo simulation completed and snapshot stored",
                    )
                )
                db.commit()

        bridge = RegCheckBridgeService()
        if bridge.is_configured:
            try:
                bridge_result = asyncio.run(
                    bridge.push_simulation_result(
                        drug_name=drug_dict.get("name", "Unknown"),
                        project_name="VirtualPharma Project",
                        pk_result=aggregated,
                        simulation_id=str(simulation_batch_id),
                        population_profile=population_profile_dict.get("profile_name", "Indian Population"),
                    )
                )
                logger.info("RegCheck push result: %s", bridge_result)
            except Exception as exc:
                logger.warning("RegCheck push failed (non-fatal): %s", exc)
        return aggregated
    except Exception as exc:
        logger.exception("Monte Carlo simulation failed for batch %s", simulation_batch_id)
        with sync_session() as db:
            batch = db.query(SimulationBatch).filter(SimulationBatch.id == simulation_batch_id).first()
            if batch:
                batch.status = "failed"
                batch.result_data = {"error": str(exc)}
                db.add(
                    AuditLog(
                        action="MONTE_CARLO_FAILED",
                        entity_type="SimulationBatch",
                        entity_id=str(simulation_batch_id),
                        model_version="pbpk_14compartment_v0.2",
                        platform_version=settings.PLATFORM_VERSION,
                        random_seed=str(seed),
                        notes=str(exc),
                    )
                )
                db.commit()
        raise
