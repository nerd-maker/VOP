"""
Celery simulation tasks.
Phase 2: Real 14-compartment PBPK engine with SciPy ODE solver.
"""
from datetime import datetime
import math

from app.workers.celery_app import celery
from app.database import sync_session
from app.models.simulation import Simulation
from app.models.drug import Drug
from app.models.population import IndianPopulationProfile
from app.pbpk.engine import IndianPBPKEngine, DrugProperties, SPECIES_PARAMS


def _sanitize_for_json(value):
    """Recursively replace non-finite floats so PostgreSQL JSON columns accept the payload."""
    if isinstance(value, dict):
        return {key: _sanitize_for_json(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_sanitize_for_json(item) for item in value]
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    return value


@celery.task(bind=True, max_retries=3, time_limit=300, default_retry_delay=30)
def run_simulation_task(self, simulation_id: str):
    """
    Phase 2 PBPK simulation task.
    Uses a real 14-compartment ODE solver with India-specific parameters.
    """
    try:
        with sync_session() as db:
            sim = db.query(Simulation).filter(
                Simulation.id == simulation_id
            ).first()
            if sim is None:
                raise ValueError(f"Simulation {simulation_id} not found")

            drug = db.query(Drug).filter(Drug.id == sim.drug_id).first()
            if drug is None:
                raise ValueError(f"Drug {sim.drug_id} not found")

            pop = None
            if sim.population_id:
                pop = db.query(IndianPopulationProfile).filter(
                    IndianPopulationProfile.id == sim.population_id
                ).first()

            # Mark as running
            sim.status = "running"
            db.commit()

            # Build drug properties from database record
            drug_props = DrugProperties(
                name=drug.name,
                molecular_weight=drug.molecular_weight or 300.0,
                logP=drug.logP or 2.0,
                protein_binding_fraction=(drug.protein_binding or 80) / 100.0,
                cyp3a4_substrate=drug.cyp3a4_substrate or False,
                cyp2c19_substrate=drug.cyp2c19_substrate or False,
                cyp3a5_substrate=drug.cyp3a5_substrate or False,
                nat2_substrate=drug.nat2_substrate or False,
                pgp_substrate=drug.pgp_substrate or False,
            )

            # Select engine based on species
            if sim.species == "human_indian" and pop:
                engine = IndianPBPKEngine.from_population_profile(
                    drug_props,
                    {
                        "mean_body_weight_kg": pop.mean_body_weight_kg,
                        "mean_body_fat_percent": pop.mean_body_fat_percent or 27.0,
                        "mean_lean_body_mass_kg": pop.mean_lean_body_mass_kg or 43.5,
                        "cyp2c19_pm_freq": pop.cyp2c19_pm_freq or 0.08,
                        "cyp3a5_expressor_freq": pop.cyp3a5_expressor_freq or 0.55,
                        "nat2_slow_acetylator_freq": pop.nat2_slow_acetylator_freq or 0.55,
                        "mean_gfr_mL_min": pop.mean_gfr_mL_min or 95.0,
                    },
                )
            elif sim.species in SPECIES_PARAMS:
                engine = IndianPBPKEngine(drug_props, SPECIES_PARAMS[sim.species])
            else:
                # Default to human_western if unknown species
                engine = IndianPBPKEngine(drug_props, SPECIES_PARAMS["human_western"])

            # Run the real PBPK simulation
            result = engine.run(
                dose_mg=sim.dose_mg,
                admin_route=sim.admin_route or "oral",
                duration_hr=sim.duration_hr or 24.0,
            )

            # Add population context to result
            if pop:
                result["indian_population_profile"] = pop.profile_name
                result["cyp_adjustment_applied"] = (
                    f"CYP2C19*2={pop.cyp2c19_star2_freq}, "
                    f"CYP3A5_exp={pop.cyp3a5_expressor_freq}, "
                    f"NAT2_slow={pop.nat2_slow_acetylator_freq}"
                )
                result["renal_adjustment_applied"] = True

            result = _sanitize_for_json(result)

            # Store in DB
            sim.result_data = result
            sim.status = "complete"
            sim.model_version = "pbpk_14compartment_v0.2"
            sim.completed_at = datetime.utcnow()
            db.commit()

            # Try to also upload to MinIO (non-blocking)
            try:
                from app.utils.storage import upload_simulation_result
                upload_simulation_result(str(simulation_id), result)
            except Exception:
                pass  # MinIO upload is best-effort — DB has the data

            return simulation_id

    except Exception as exc:
        # Record failure and retry
        try:
            with sync_session() as db:
                sim = db.query(Simulation).filter(
                    Simulation.id == simulation_id
                ).first()
                if sim:
                    sim.status = "failed"
                    sim.error_message = str(exc)[:500]
                    db.commit()
        except Exception:
            pass  # Avoid masking original exception
        raise self.retry(exc=exc, countdown=30)


# ─────────────────────────────────────────────────────────────────────────
# Phase 3: Batch simulation run task — processes a single SimulationRun
# ─────────────────────────────────────────────────────────────────────────
from app.models.simulation_run import SimulationRun
from app.models.simulation_result import SimulationResult
from app.models.simulation_batch import SimulationBatch
from app.models.drug_version import DrugVersion
from app.ml.species_translator import SpeciesTranslationEngine


def _get_indian_profile_dict(profile):
    return {
        "cyp2c19_pm_freq": profile.cyp2c19_pm_freq or 0.08,
        "cyp3a5_expressor_freq": profile.cyp3a5_expressor_freq or 0.55,
        "nat2_slow_acetylator_freq": profile.nat2_slow_acetylator_freq or 0.55,
        "mean_gfr_mL_min": profile.mean_gfr_mL_min or 95.0,
    }


def _create_translation_run(db, source_run: SimulationRun, source_result: dict, drug_version: DrugVersion):
    if source_run.species != "rat_wistar":
        return

    existing_translation = db.query(SimulationRun).filter(
        SimulationRun.batch_id == source_run.batch_id,
        SimulationRun.species == "human_indian_predicted",
        SimulationRun.population_profile_id == source_run.population_profile_id,
        SimulationRun.dose_mg == source_run.dose_mg,
    ).first()
    if existing_translation:
        return

    profile = None
    if source_run.population_profile_id:
        profile = db.query(IndianPopulationProfile).filter(
            IndianPopulationProfile.id == source_run.population_profile_id
        ).first()
    if profile is None:
        profile = db.query(IndianPopulationProfile).order_by(IndianPopulationProfile.profile_name.asc()).first()
    if profile is None:
        return

    drug_flags = dict((drug_version.parameters or {}).get("cyp_substrates", {}))
    drug_flags["renal_fraction"] = (drug_version.parameters or {}).get("renal_fraction", 0.3)

    translator = SpeciesTranslationEngine()
    translation = translator.translate_rat_to_indian_human(
        rat_result=source_result,
        drug_flags=drug_flags,
        indian_profile=_get_indian_profile_dict(profile),
    )

    translated_run = SimulationRun(
        batch_id=source_run.batch_id,
        population_profile_id=profile.id,
        dose_mg=source_run.dose_mg,
        admin_route=source_run.admin_route,
        duration_hr=source_run.duration_hr,
        species="human_indian_predicted",
        status="completed",
        created_at=datetime.utcnow(),
        completed_at=datetime.utcnow(),
    )
    db.add(translated_run)
    db.flush()

    translated_payload = {
        "time_hr": source_result.get("time_hr", []),
        "concentration_ug_mL": source_result.get("concentration_ug_mL", []),
        "Cmax": translation.predicted_Cmax,
        "Tmax": translation.predicted_Tmax,
        "AUC": translation.predicted_AUC,
        "T_half": translation.predicted_T_half,
        "CL": translation.predicted_CL_L_hr,
        "Vd": translation.predicted_Vd_L,
        "translation_confidence_score": translation.confidence_score,
        "scaling_method": translation.scaling_method,
        "indian_vs_western_delta_pct": translation.indian_vs_western_delta_pct,
        "translation_warnings": translation.warnings,
        "source_run_id": str(source_run.id),
        "target_population_profile": profile.profile_name,
        "model": "species_translation_v0.3",
    }

    db.add(
        SimulationResult(
            run_id=translated_run.id,
            pk_data=_sanitize_for_json(translated_payload),
            cmax_value=translation.predicted_Cmax,
            tmax_value=translation.predicted_Tmax,
            auc_value=translation.predicted_AUC,
            half_life_value=translation.predicted_T_half,
            model_version="species_translation_v0.3",
        )
    )


@celery.task(bind=True, max_retries=3, time_limit=300, default_retry_delay=30)
def run_simulation_run_task(self, run_id: str, drug_version_id: str):
    """
    Process a single SimulationRun within a batch.
    Loads drug parameters from the DrugVersion JSONB snapshot.
    """
    try:
        with sync_session() as db:
            run = db.query(SimulationRun).filter(SimulationRun.id == run_id).first()
            if not run:
                raise ValueError(f"SimulationRun {run_id} not found")

            dv = db.query(DrugVersion).filter(DrugVersion.id == drug_version_id).first()
            if not dv:
                raise ValueError(f"DrugVersion {drug_version_id} not found")

            pop = None
            if run.population_profile_id:
                pop = db.query(IndianPopulationProfile).filter(
                    IndianPopulationProfile.id == run.population_profile_id
                ).first()

            # Mark as running
            run.status = "running"
            db.commit()

            batch = db.query(SimulationBatch).filter(
                SimulationBatch.id == run.batch_id
            ).first()
            if batch and batch.status == "pending":
                batch.status = "running"
                db.commit()

            # Build DrugProperties from version snapshot
            params = dv.parameters or {}
            cyp = params.get("cyp_substrates", {})
            drug_props = DrugProperties(
                name=dv.drug.name if dv.drug else "Unknown",
                molecular_weight=params.get("molecular_weight", 300.0),
                logP=params.get("logP", 2.0),
                protein_binding_fraction=params.get("protein_binding_fraction", 0.8),
                cyp3a4_substrate=cyp.get("cyp3a4", False),
                cyp2c19_substrate=cyp.get("cyp2c19", False),
                cyp3a5_substrate=cyp.get("cyp3a5", False),
                nat2_substrate=cyp.get("nat2", False),
                pgp_substrate=cyp.get("pgp", False),
            )

            # Select engine based on species
            if run.species == "human_indian" and pop:
                engine = IndianPBPKEngine.from_population_profile(
                    drug_props,
                    {
                        "mean_body_weight_kg": pop.mean_body_weight_kg,
                        "mean_body_fat_percent": pop.mean_body_fat_percent or 27.0,
                        "mean_lean_body_mass_kg": pop.mean_lean_body_mass_kg or 43.5,
                        "cyp2c19_pm_freq": pop.cyp2c19_pm_freq or 0.08,
                        "cyp3a5_expressor_freq": pop.cyp3a5_expressor_freq or 0.55,
                        "nat2_slow_acetylator_freq": pop.nat2_slow_acetylator_freq or 0.55,
                        "mean_gfr_mL_min": pop.mean_gfr_mL_min or 95.0,
                    },
                )
            elif run.species in SPECIES_PARAMS:
                engine = IndianPBPKEngine(drug_props, SPECIES_PARAMS[run.species])
            else:
                engine = IndianPBPKEngine(drug_props, SPECIES_PARAMS["human_western"])

            # Run the PBPK simulation
            result = engine.run(
                dose_mg=run.dose_mg,
                admin_route=run.admin_route or "oral",
                duration_hr=run.duration_hr or 24.0,
            )

            result = _sanitize_for_json(result)

            # Store SimulationResult
            minio_path = None
            try:
                from app.utils.storage import upload_simulation_result
                minio_path = upload_simulation_result(f"workflow-run-{run.id}", result)
            except Exception:
                minio_path = None

            sim_result = db.query(SimulationResult).filter(SimulationResult.run_id == run.id).first()
            if sim_result is None:
                sim_result = SimulationResult(run_id=run.id, pk_data=result)
                db.add(sim_result)
            sim_result.pk_data = result
            sim_result.cmax_value = result.get("Cmax")
            sim_result.tmax_value = result.get("Tmax")
            sim_result.auc_value = result.get("AUC")
            sim_result.half_life_value = result.get("T_half")
            sim_result.model_version = "pbpk_14compartment_v0.2"
            sim_result.minio_path = minio_path

            run.status = "completed"
            run.completed_at = datetime.utcnow()
            _create_translation_run(db, run, result, dv)
            db.commit()

            # Check if all runs in batch are done → update batch status
            batch = db.query(SimulationBatch).filter(
                SimulationBatch.id == run.batch_id
            ).first()
            if batch:
                all_runs = db.query(SimulationRun).filter(
                    SimulationRun.batch_id == batch.id
                ).all()
                all_done = all(r.status in ("completed", "failed") for r in all_runs)
                if all_done:
                    any_failed = any(r.status == "failed" for r in all_runs)
                    batch.status = "failed" if any_failed else "completed"
                    batch.completed_at = datetime.utcnow()
                    db.commit()

            return run_id

    except Exception as exc:
        try:
            with sync_session() as db:
                run = db.query(SimulationRun).filter(SimulationRun.id == run_id).first()
                if run:
                    run.status = "failed"
                    run.error_message = str(exc)[:500]
                    db.commit()
        except Exception:
            pass
        raise self.retry(exc=exc, countdown=30)
