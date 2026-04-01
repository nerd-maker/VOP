"""
Analysis service for workflow comparisons and India-specific decision support.
"""
from __future__ import annotations

from statistics import mean
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project
from app.models.simulation_batch import SimulationBatch
from app.models.simulation_run import SimulationRun


def compute_pk_metrics(pk_curve: dict) -> dict:
    """Extract normalized PK metrics from a stored simulation payload."""
    return {
        "Cmax": pk_curve.get("Cmax"),
        "AUC": pk_curve.get("AUC"),
        "Tmax": pk_curve.get("Tmax"),
        "T_half": pk_curve.get("T_half"),
    }


def _mean_metric(metrics: list[dict], species: str, key: str) -> float | None:
    aliases = {species}
    if species == "human_indian":
        aliases.add("human_indian_predicted")
    values = [metric.get(key) for metric in metrics if metric.get("species") in aliases and metric.get(key) is not None]
    return round(mean(values), 2) if values else None


def _comparison_matrix(metrics: list[dict]) -> dict:
    species_order = []
    for metric in metrics:
        species = metric["species"]
        if species not in species_order:
            species_order.append(species)
    return {
        "Cmax": {species: _mean_metric(metrics, species, "cmax") for species in species_order},
        "AUC": {species: _mean_metric(metrics, species, "auc") for species in species_order},
        "T_half": {species: _mean_metric(metrics, species, "t_half") for species in species_order},
    }


def _indian_western_delta(metrics: list[dict]) -> dict | None:
    indian_cmax = _mean_metric(metrics, "human_indian", "cmax")
    western_cmax = _mean_metric(metrics, "human_western", "cmax")
    indian_auc = _mean_metric(metrics, "human_indian", "auc")
    western_auc = _mean_metric(metrics, "human_western", "auc")

    if not western_cmax or not western_auc or indian_cmax is None or indian_auc is None:
        return None

    cmax_delta = round(((indian_cmax - western_cmax) / western_cmax) * 100, 1)
    auc_delta = round(((indian_auc - western_auc) / western_auc) * 100, 1)
    flag = "INDIAN_POPULATION_REQUIRES_DOSE_ADJUSTMENT" if cmax_delta > 15 or auc_delta > 15 else "NO_MAJOR_POPULATION_SHIFT"
    significance = (
        "Indian population shows substantially higher exposure than Western trials suggest"
        if flag == "INDIAN_POPULATION_REQUIRES_DOSE_ADJUSTMENT"
        else "Indian and Western exposure are broadly aligned"
    )
    return {
        "Cmax_percent_higher": cmax_delta,
        "AUC_percent_higher": auc_delta,
        "clinical_significance": significance,
        "flag": flag,
    }


def _allometric_scaling_accuracy(metrics: list[dict]) -> float | None:
    rat_auc = _mean_metric(metrics, "rat_wistar", "auc")
    indian_auc = _mean_metric(metrics, "human_indian", "auc")
    rat_cmax = _mean_metric(metrics, "rat_wistar", "cmax")
    indian_cmax = _mean_metric(metrics, "human_indian", "cmax")
    if not rat_auc or not indian_auc or not rat_cmax or not indian_cmax:
        return None

    auc_error = abs(rat_auc - indian_auc) / max(indian_auc, 1e-6)
    cmax_error = abs(rat_cmax - indian_cmax) / max(indian_cmax, 1e-6)
    score = max(0.0, 1 - ((auc_error + cmax_error) / 2))
    return round(score, 2)


def _risk_flags(drug_parameters: dict, metrics: list[dict], indian_western_delta: dict | None) -> list[dict]:
    cyp = drug_parameters.get("cyp_substrates", {})
    flags: list[dict] = []

    if cyp.get("cyp2c19"):
        flags.append({
            "flag": "HIGH_CYP2C19_VARIABILITY",
            "severity": "HIGH",
            "detail": "Drug is CYP2C19 substrate. 8% of Indian population are poor metabolizers and may show 2-3x higher exposure.",
            "recommendation": "Consider dose reduction to 300mg for CYP2C19 poor metabolizer subgroup.",
        })
    if cyp.get("nat2"):
        flags.append({
            "flag": "NAT2_ACCUMULATION_RISK",
            "severity": "CRITICAL",
            "detail": "NAT2 slow acetylators account for roughly 55% of the Indian population and may show materially elevated AUC.",
            "recommendation": "Screen for NAT2 phenotype before dosing and use a lower maintenance dose for slow acetylators.",
        })
    if (drug_parameters.get("renal_fraction") or 0) >= 0.25:
        flags.append({
            "flag": "RENAL_DOSE_ADJUSTMENT",
            "severity": "MEDIUM",
            "detail": "CKD prevalence remains clinically relevant in Indian cohorts and the current renal clearance fraction increases accumulation risk.",
            "recommendation": "Reduce dose by 30% for patients with GFR < 60 and monitor creatinine clearance.",
        })
    if indian_western_delta and indian_western_delta.get("flag") == "INDIAN_POPULATION_REQUIRES_DOSE_ADJUSTMENT":
        flags.append({
            "flag": "INDIAN_TRIAL_DELTA",
            "severity": "HIGH",
            "detail": indian_western_delta["clinical_significance"],
            "recommendation": "Run a dedicated Indian dose-ranging arm before translating Western trial exposure targets.",
        })
    return flags


def generate_insights(metrics: list[dict], risk_flags: list[dict], indian_western_delta: dict | None) -> list[dict]:
    """Map structured risk flags into UI-friendly insight cards."""
    insights = [
        {
            "type": flag["flag"],
            "severity": flag["severity"].lower(),
            "message": flag["flag"].replace("_", " "),
            "detail": f"{flag['detail']} {flag['recommendation']}",
        }
        for flag in risk_flags
    ]
    if indian_western_delta:
        insights.append({
            "type": indian_western_delta["flag"] or "INDIAN_WESTERN_DELTA",
            "severity": "warning" if (indian_western_delta.get("AUC_percent_higher") or 0) > 15 else "info",
            "message": "Indian vs Western exposure overlay available",
            "detail": indian_western_delta["clinical_significance"],
        })
    if len({metric["species"] for metric in metrics}) > 1:
        insights.append({
            "type": "SPECIES_COMPARISON",
            "severity": "info",
            "message": "Cross-species batch comparison complete",
            "detail": "Rat, Indian, and Western runs can now be reviewed in a shared comparison matrix.",
        })
    return insights


def generate_insight_summary(metrics: list[dict], drug_parameters: dict, indian_western_delta: dict | None) -> dict:
    """Return structured decision-support output with India-specific flags."""
    preferred_metric = next((metric for metric in metrics if metric["species"] == "human_indian"), metrics[0] if metrics else {})
    flags = _risk_flags(drug_parameters, metrics, indian_western_delta)

    recommendation = "Maintain current dose"
    if any(flag["flag"] == "NAT2_ACCUMULATION_RISK" for flag in flags):
        recommendation = "Screen for NAT2 phenotype before dosing."
    elif any(flag["flag"] == "HIGH_CYP2C19_VARIABILITY" for flag in flags):
        recommendation = "Consider genotype-guided dose reduction in Indian poor metabolizers."
    elif indian_western_delta and indian_western_delta.get("flag") == "INDIAN_POPULATION_REQUIRES_DOSE_ADJUSTMENT":
        recommendation = "Rebase dose selection on Indian exposure rather than Western trial means."

    return {
        "Cmax": preferred_metric.get("cmax"),
        "AUC": preferred_metric.get("auc"),
        "T_half": preferred_metric.get("t_half"),
        "risk_flags": flags,
        "indian_vs_western_delta": indian_western_delta,
        "dose_recommendation": recommendation,
    }


async def compare_runs(db: AsyncSession, run_ids: list[UUID], owner_id: UUID) -> dict:
    """Compare runs with project ownership checks and India-specific overlays."""
    result = await db.execute(
        select(SimulationRun)
        .join(SimulationBatch, SimulationRun.batch_id == SimulationBatch.id)
        .join(Project, SimulationBatch.project_id == Project.id)
        .where(SimulationRun.id.in_(run_ids), Project.owner_id == owner_id)
    )
    runs = result.scalars().all()
    if len(runs) != len(set(run_ids)):
        raise ValueError("One or more runs were not found or are not accessible")

    metrics: list[dict] = []
    pk_curves: dict[str, dict] = {}
    drug_parameters = {}

    for run in runs:
        if not run.result:
            continue
        if run.batch and run.batch.drug_version:
            drug_parameters = run.batch.drug_version.parameters or {}
        metrics.append({
            "run_id": run.id,
            "dose_mg": run.dose_mg,
            "population": run.population_profile.profile_name if run.population_profile else None,
            "species": run.species,
            "cmax": run.result.cmax_value,
            "tmax": run.result.tmax_value,
            "auc": run.result.auc_value,
            "t_half": run.result.half_life_value,
        })
        pk_curves[str(run.id)] = {
            "time_hr": run.result.pk_data.get("time_hr", []),
            "concentration_ug_mL": run.result.pk_data.get("concentration_ug_mL", []),
        }

    indian_western_delta = _indian_western_delta(metrics)
    risk_flags = _risk_flags(drug_parameters, metrics, indian_western_delta)
    insights = generate_insights(metrics, risk_flags, indian_western_delta)
    insight_summary = generate_insight_summary(metrics, drug_parameters, indian_western_delta)

    return {
        "runs": metrics,
        "insights": insights,
        "pk_curves": pk_curves,
        "comparison_matrix": _comparison_matrix(metrics),
        "indian_western_delta": indian_western_delta,
        "allometric_scaling_accuracy": _allometric_scaling_accuracy(metrics),
        "insight_summary": insight_summary,
    }
