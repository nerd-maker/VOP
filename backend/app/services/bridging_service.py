from __future__ import annotations

from dataclasses import dataclass

from app.ml.species_translator import IndianCorrectionLayer


@dataclass
class WesternPKInput:
    drug_name: str
    drug_version_id: str
    western_Cmax_ug_mL: float
    western_AUC_ug_hr_mL: float
    western_T_half_hr: float
    western_CL_L_hr: float
    western_Vd_L: float
    western_population: str = "Caucasian"
    western_mean_bw_kg: float = 70.0
    dose_mg: float = 100.0
    admin_route: str = "oral"


@dataclass
class IndianBridgingReport:
    indian_Cmax_ug_mL: float
    indian_AUC_ug_hr_mL: float
    indian_T_half_hr: float
    indian_CL_L_hr: float
    Cmax_delta_pct: float
    AUC_delta_pct: float
    clinical_significance: str
    risk_flags: list[dict]
    dose_recommendation: str
    cdsco_bridging_statement: str
    ich_e5_assessment: str
    requires_local_pk_study: bool
    confidence_score: float
    subgroup_analysis: dict


class WesternToIndianBridgingService:
    def __init__(self):
        self.corrector = IndianCorrectionLayer()

    def generate_report(self, western_input: WesternPKInput, drug_flags: dict, indian_profile: dict) -> IndianBridgingReport:
        western_pk = {
            "Cmax": western_input.western_Cmax_ug_mL,
            "AUC": western_input.western_AUC_ug_hr_mL,
            "CL": western_input.western_CL_L_hr,
            "Vd": western_input.western_Vd_L,
        }
        correction = self.corrector.apply(western_pk, drug_flags, indian_profile)
        indian_pk = correction["corrected_pk"]
        delta = correction["delta_vs_western"]
        warnings = correction["warnings"]

        max_delta = max(abs(delta["Cmax_pct"]), abs(delta["AUC_pct"]))
        if max_delta < 10:
            significance = "NOT_SIGNIFICANT"
        elif max_delta < 25:
            significance = "MODERATE"
        elif max_delta < 50:
            significance = "SIGNIFICANT"
        else:
            significance = "CRITICAL"

        risk_flags = [
            {
                "flag": warning[:50].upper().replace(" ", "_"),
                "detail": warning,
                "severity": "CRITICAL" if "hepatotox" in warning.lower() or "nat2" in warning.lower() else "HIGH",
            }
            for warning in warnings
        ]

        dose_recommendation = self._dose_recommendation(delta, western_input.dose_mg)
        subgroup_analysis = self._subgroup_analysis(drug_flags)
        cdsco_statement = self._cdsco_statement(western_input, delta, significance, dose_recommendation)
        ich_e5_assessment = self._ich_e5_assessment(significance)

        confidence = 0.75 - (0.1 if significance == "CRITICAL" else 0.0)
        if drug_flags.get("nat2_substrate") or drug_flags.get("nat2"):
            confidence -= 0.10

        return IndianBridgingReport(
            indian_Cmax_ug_mL=round(indian_pk["Cmax"], 3),
            indian_AUC_ug_hr_mL=round(indian_pk["AUC"], 3),
            indian_T_half_hr=round(western_input.western_T_half_hr, 2),
            indian_CL_L_hr=round(indian_pk["CL"], 3),
            Cmax_delta_pct=delta["Cmax_pct"],
            AUC_delta_pct=delta["AUC_pct"],
            clinical_significance=significance,
            risk_flags=risk_flags,
            dose_recommendation=dose_recommendation,
            cdsco_bridging_statement=cdsco_statement,
            ich_e5_assessment=ich_e5_assessment,
            requires_local_pk_study=significance in {"SIGNIFICANT", "CRITICAL"},
            confidence_score=round(max(0.0, min(confidence, 1.0)), 2),
            subgroup_analysis=subgroup_analysis,
        )

    def _dose_recommendation(self, delta: dict, original_dose: float) -> str:
        auc_delta = delta["AUC_pct"]
        if auc_delta > 40:
            new_dose = round(original_dose * (1 / (1 + (auc_delta / 100))), 0)
            return f"REDUCE dose to {new_dose}mg (from {original_dose}mg) for Indian population. AUC {auc_delta:.0f}% higher than Western."
        if auc_delta > 20:
            return f"CONSIDER dose reduction or closer monitoring. AUC {auc_delta:.0f}% higher in Indians."
        if auc_delta < -20:
            return f"CONSIDER dose increase. AUC {abs(auc_delta):.0f}% lower in Indians and may require higher dose for efficacy."
        return f"Western dose appropriate for Indian population. AUC delta {auc_delta:.0f}% within acceptable range."

    def _subgroup_analysis(self, drug_flags: dict) -> dict:
        renal_fraction = drug_flags.get("renal_fraction", 0.3)
        return {
            "ckd_moderate": {
                "GFR": 45,
                "AUC_multiplier": 1.4 if renal_fraction > 0.4 else 1.1,
                "recommendation": "Dose reduction 25-50% for GFR 30-60 mL/min",
            },
            "geriatric_65plus": {
                "GFR": 72,
                "AUC_multiplier": 1.25,
                "recommendation": "Start at 50% adult dose and titrate clinically",
            },
            "t2dm": {
                "GFR": 82,
                "AUC_multiplier": 1.15,
                "recommendation": "Monitor for disease-state and co-medication interaction effects",
            },
        }

    def _cdsco_statement(self, inp: WesternPKInput, delta: dict, significance: str, dose_rec: str) -> str:
        return (
            f"Computational pharmacokinetic bridging analysis for {inp.drug_name} in Indian population "
            f"(VirtualPharma-India v0.3). Based on IndiGen-derived pharmacogenomic parameters including "
            f"CYP2C19, CYP3A5, and NAT2 frequency differences. Predicted Indian population Cmax: "
            f"{inp.western_Cmax_ug_mL * (1 + (delta['Cmax_pct'] / 100)):.2f} ug/mL ({delta['Cmax_pct']:+.1f}% vs Western). "
            f"AUC: {inp.western_AUC_ug_hr_mL * (1 + (delta['AUC_pct'] / 100)):.2f} ug.hr/mL ({delta['AUC_pct']:+.1f}% vs Western). "
            f"Clinical significance: {significance}. {dose_rec}"
        )

    def _ich_e5_assessment(self, significance: str) -> str:
        if significance == "NOT_SIGNIFICANT":
            return "ICH E5: Ethnic factors are not expected to alter the benefit-risk profile materially. A dedicated bridging study may not be required."
        if significance == "MODERATE":
            return "ICH E5: Moderate ethnic sensitivity. An Indian population PK substudy is recommended."
        return "ICH E5: Significant ethnic sensitivity detected. A local clinical pharmacology study in Indian participants is recommended before CDSCO filing."

