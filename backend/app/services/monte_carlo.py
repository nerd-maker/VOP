from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np


@dataclass
class PopulationPKResult:
    n_patients: int
    Cmax_median: float
    Cmax_mean: float
    Cmax_sd: float
    Cmax_p5: float
    Cmax_p25: float
    Cmax_p75: float
    Cmax_p95: float
    AUC_median: float
    AUC_mean: float
    AUC_sd: float
    AUC_p5: float
    AUC_p95: float
    T_half_median: float
    T_half_p5: float
    T_half_p95: float
    subgroup_Cmax: dict
    subgroup_AUC: dict
    pct_exceeding_tox_threshold: float
    pct_below_efficacy_threshold: float
    indian_risk_flags: list
    dose_recommendation: str
    Cmax_distribution: list
    AUC_distribution: list
    mean_concentration_time_curve: dict


def aggregate_population_results(
    raw_results: list[dict],
    tox_threshold: float | None = None,
    efficacy_threshold: float | None = None,
) -> dict:
    valid = [result for result in raw_results if "Cmax" in result and result.get("Cmax", 0) > 0]
    if not valid:
        raise ValueError("No successful Monte Carlo patient simulations were returned")

    cmax_arr = np.array([result["Cmax"] for result in valid], dtype=float)
    auc_arr = np.array([result["AUC"] for result in valid], dtype=float)
    thalf_arr = np.array([result["T_half"] for result in valid if result.get("T_half") and not np.isnan(result["T_half"])], dtype=float)

    def subgroup_metric(metric_key: str, predicate) -> float | None:
        values = [result[metric_key] for result in valid if predicate(result["patient_meta"])]
        if not values:
            return None
        return round(float(np.median(values)), 3)

    subgroup_cmax = {
        "CYP2C19_PM": subgroup_metric("Cmax", lambda meta: meta.get("cyp2c19") == "PM"),
        "CYP2C19_IM": subgroup_metric("Cmax", lambda meta: meta.get("cyp2c19") == "IM"),
        "CYP2C19_NM": subgroup_metric("Cmax", lambda meta: meta.get("cyp2c19") == "NM"),
        "CYP2C19_RM": subgroup_metric("Cmax", lambda meta: meta.get("cyp2c19") == "RM"),
        "NAT2_slow": subgroup_metric("Cmax", lambda meta: meta.get("nat2") == "slow"),
        "NAT2_intermediate": subgroup_metric("Cmax", lambda meta: meta.get("nat2") == "intermediate"),
        "NAT2_rapid": subgroup_metric("Cmax", lambda meta: meta.get("nat2") == "rapid"),
        "CKD": subgroup_metric("Cmax", lambda meta: meta.get("ckd") is True),
        "no_CKD": subgroup_metric("Cmax", lambda meta: meta.get("ckd") is False),
        "T2DM": subgroup_metric("Cmax", lambda meta: meta.get("t2dm") is True),
        "elderly_60plus": subgroup_metric("Cmax", lambda meta: meta.get("age", 0) >= 60),
    }
    subgroup_auc = {
        "CYP2C19_PM": subgroup_metric("AUC", lambda meta: meta.get("cyp2c19") == "PM"),
        "CYP2C19_IM": subgroup_metric("AUC", lambda meta: meta.get("cyp2c19") == "IM"),
        "CYP2C19_NM": subgroup_metric("AUC", lambda meta: meta.get("cyp2c19") == "NM"),
        "CYP2C19_RM": subgroup_metric("AUC", lambda meta: meta.get("cyp2c19") == "RM"),
        "NAT2_slow": subgroup_metric("AUC", lambda meta: meta.get("nat2") == "slow"),
        "NAT2_intermediate": subgroup_metric("AUC", lambda meta: meta.get("nat2") == "intermediate"),
        "NAT2_rapid": subgroup_metric("AUC", lambda meta: meta.get("nat2") == "rapid"),
        "CKD": subgroup_metric("AUC", lambda meta: meta.get("ckd") is True),
        "no_CKD": subgroup_metric("AUC", lambda meta: meta.get("ckd") is False),
        "T2DM": subgroup_metric("AUC", lambda meta: meta.get("t2dm") is True),
        "elderly_60plus": subgroup_metric("AUC", lambda meta: meta.get("age", 0) >= 60),
    }

    indian_risk_flags = []
    pm_cmax = subgroup_cmax.get("CYP2C19_PM")
    nm_cmax = subgroup_cmax.get("CYP2C19_NM")
    if pm_cmax and nm_cmax and pm_cmax > (nm_cmax * 1.5):
        indian_risk_flags.append(
            {
                "flag": "HIGH_CYP2C19_VARIABILITY",
                "severity": "HIGH",
                "detail": f"CYP2C19 PM subgroup Cmax {pm_cmax:.2f} is {pm_cmax / nm_cmax:.1f}x higher than NM. 8% of Indian population affected.",
                "recommendation": "Consider genotype-guided dosing or a lower starting dose for Indian patients.",
            }
        )
    nat2_slow = subgroup_cmax.get("NAT2_slow")
    nat2_rapid = subgroup_cmax.get("NAT2_rapid")
    if nat2_slow and nat2_rapid and nat2_slow > (nat2_rapid * 1.3):
        indian_risk_flags.append(
            {
                "flag": "NAT2_ACCUMULATION_RISK",
                "severity": "CRITICAL",
                "detail": f"NAT2 slow acetylators (55% of Indians): Cmax {nat2_slow:.2f} vs rapid {nat2_rapid:.2f}. Hepatotoxicity risk elevated.",
                "recommendation": "NAT2 phenotyping is recommended before dosing Indian patients.",
            }
        )
    ckd_cmax = subgroup_cmax.get("CKD")
    no_ckd_cmax = subgroup_cmax.get("no_CKD")
    if ckd_cmax and no_ckd_cmax and ckd_cmax > (no_ckd_cmax * 1.2):
        indian_risk_flags.append(
            {
                "flag": "CKD_DOSE_ADJUSTMENT_REQUIRED",
                "severity": "HIGH",
                "detail": f"CKD subgroup (17% of Indians): Cmax {ckd_cmax:.2f} vs non-CKD {no_ckd_cmax:.2f}. Dose reduction required.",
                "recommendation": "Reduce dose 25-50% for GFR < 60 mL/min.",
            }
        )

    pct_tox = float(np.mean(cmax_arr > tox_threshold) * 100) if tox_threshold is not None else 0.0
    pct_sub = float(np.mean(cmax_arr < efficacy_threshold) * 100) if efficacy_threshold is not None else 0.0

    time_grid = valid[0]["concentration_time"]["time_hr"]
    aligned_concs = np.array(
        [
            result["concentration_time"]["conc"]
            for result in valid
            if len(result["concentration_time"]["conc"]) == len(time_grid)
        ],
        dtype=float,
    )
    mean_curve = {
        "time_hr": time_grid,
        "conc_mean": np.mean(aligned_concs, axis=0).tolist(),
        "conc_p5": np.percentile(aligned_concs, 5, axis=0).tolist(),
        "conc_p95": np.percentile(aligned_concs, 95, axis=0).tolist(),
    }

    result = PopulationPKResult(
        n_patients=len(valid),
        Cmax_median=round(float(np.median(cmax_arr)), 3),
        Cmax_mean=round(float(np.mean(cmax_arr)), 3),
        Cmax_sd=round(float(np.std(cmax_arr)), 3),
        Cmax_p5=round(float(np.percentile(cmax_arr, 5)), 3),
        Cmax_p25=round(float(np.percentile(cmax_arr, 25)), 3),
        Cmax_p75=round(float(np.percentile(cmax_arr, 75)), 3),
        Cmax_p95=round(float(np.percentile(cmax_arr, 95)), 3),
        AUC_median=round(float(np.median(auc_arr)), 3),
        AUC_mean=round(float(np.mean(auc_arr)), 3),
        AUC_sd=round(float(np.std(auc_arr)), 3),
        AUC_p5=round(float(np.percentile(auc_arr, 5)), 3),
        AUC_p95=round(float(np.percentile(auc_arr, 95)), 3),
        T_half_median=round(float(np.median(thalf_arr)), 2) if len(thalf_arr) else 0.0,
        T_half_p5=round(float(np.percentile(thalf_arr, 5)), 2) if len(thalf_arr) else 0.0,
        T_half_p95=round(float(np.percentile(thalf_arr, 95)), 2) if len(thalf_arr) else 0.0,
        subgroup_Cmax={key: value for key, value in subgroup_cmax.items() if value is not None},
        subgroup_AUC={key: value for key, value in subgroup_auc.items() if value is not None},
        pct_exceeding_tox_threshold=round(pct_tox, 1),
        pct_below_efficacy_threshold=round(pct_sub, 1),
        indian_risk_flags=indian_risk_flags,
        dose_recommendation=indian_risk_flags[0]["recommendation"] if indian_risk_flags else "Western dose appropriate for Indian population mean.",
        Cmax_distribution=cmax_arr.tolist(),
        AUC_distribution=auc_arr.tolist(),
        mean_concentration_time_curve=mean_curve,
    )
    return asdict(result)

