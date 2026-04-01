from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TranslationResult:
    predicted_Cmax: float
    predicted_AUC: float
    predicted_Tmax: float
    predicted_T_half: float
    predicted_CL_L_hr: float
    predicted_Vd_L: float
    confidence_score: float
    scaling_method: str
    cyp_correction_factor: float
    renal_correction_factor: float
    nat2_correction_factor: float
    indian_vs_western_delta_pct: dict
    warnings: list[str]


class AllometricScaler:
    EXPONENTS = {
        "clearance": 0.75,
        "volume": 1.00,
        "half_life": 0.25,
        "absorption": 0.00,
    }

    SPECIES_BW = {
        "rat_wistar": 0.250,
        "rabbit_nzw": 2.500,
        "human_western": 70.000,
        "human_indian": 60.000,
        "human_indian_predicted": 60.000,
    }

    def scale(self, value: float, param: str, source_species: str, target_species: str) -> float:
        exponent = self.EXPONENTS.get(param, 0.75)
        bw_source = self.SPECIES_BW[source_species]
        bw_target = self.SPECIES_BW[target_species]
        return value * ((bw_target / bw_source) ** exponent)


class IndianCorrectionLayer:
    def apply(self, western_pk: dict, drug_flags: dict, indian_profile: dict) -> dict:
        corrected = dict(western_pk)
        corrections = {"cyp": 1.0, "renal": 1.0, "nat2": 1.0}
        warnings: list[str] = []

        if drug_flags.get("cyp2c19_substrate") or drug_flags.get("cyp2c19"):
            indian_pm = indian_profile.get("cyp2c19_pm_freq", 0.08)
            western_pm = 0.025
            western_avg = (1.0 * (1 - western_pm)) + (4.0 * western_pm)
            indian_avg = (1.0 * (1 - indian_pm)) + (4.0 * indian_pm)
            cyp_factor = indian_avg / western_avg
            corrections["cyp"] *= cyp_factor
            warnings.append(
                f"CYP2C19 substrate: Indian PM freq {indian_pm:.0%} vs Western {western_pm:.0%}. Population AUC correction factor: {cyp_factor:.2f}x"
            )

        if drug_flags.get("cyp3a5_substrate") or drug_flags.get("cyp3a5"):
            indian_exp = indian_profile.get("cyp3a5_expressor_freq", 0.55)
            western_exp = 0.25
            cyp3a5_factor = 1.0 - ((indian_exp - western_exp) * 0.40)
            corrections["cyp"] *= cyp3a5_factor
            warnings.append(
                f"CYP3A5 substrate: Indian expressers {indian_exp:.0%} vs Western {western_exp:.0%}. Correction factor: {cyp3a5_factor:.2f}x"
            )

        if drug_flags.get("nat2_substrate") or drug_flags.get("nat2"):
            indian_slow = indian_profile.get("nat2_slow_acetylator_freq", 0.55)
            western_slow = 0.40
            western_avg = (2.5 * western_slow) + (1.0 * (1 - western_slow))
            indian_avg = (2.5 * indian_slow) + (1.0 * (1 - indian_slow))
            nat2_factor = indian_avg / western_avg
            corrections["nat2"] = nat2_factor
            warnings.append(
                f"NAT2 substrate: Indian slow acetylators {indian_slow:.0%} vs Western {western_slow:.0%}. AUC correction: {nat2_factor:.2f}x. Hepatotoxicity risk elevated in Indian population."
            )

        renal_fraction = drug_flags.get("renal_fraction", 0.3)
        if renal_fraction > 0.3:
            indian_gfr = indian_profile.get("mean_gfr_mL_min", 94.2)
            western_gfr = 120.0
            renal_factor = 1.0 / ((1 - renal_fraction) + (renal_fraction * (indian_gfr / western_gfr)))
            corrections["renal"] = renal_factor
            warnings.append(
                f"Renally cleared drug: Indian GFR {indian_gfr} vs Western {western_gfr} mL/min. Exposure correction: {renal_factor:.2f}x. CKD prevalence 17%."
            )

        total_exposure_factor = corrections["cyp"] * corrections["nat2"] * corrections["renal"]
        corrected["AUC"] = western_pk["AUC"] * total_exposure_factor
        corrected["Cmax"] = western_pk["Cmax"] * total_exposure_factor
        corrected["Vd"] = western_pk.get("Vd", 30.0) * (60.0 / 70.0)
        corrected["CL"] = western_pk.get("CL", 5.0) / total_exposure_factor

        delta = {
            "Cmax_pct": round(((corrected["Cmax"] / western_pk["Cmax"]) - 1) * 100, 1),
            "AUC_pct": round(((corrected["AUC"] / western_pk["AUC"]) - 1) * 100, 1),
        }
        return {
            "corrected_pk": corrected,
            "corrections": corrections,
            "delta_vs_western": delta,
            "warnings": warnings,
        }


class SpeciesTranslationEngine:
    def __init__(self):
        self.scaler = AllometricScaler()
        self.corrector = IndianCorrectionLayer()

    def translate_rat_to_indian_human(self, rat_result: dict, drug_flags: dict, indian_profile: dict) -> TranslationResult:
        western_pk = {
            "Cmax": self.scaler.scale(rat_result["Cmax"], "clearance", "rat_wistar", "human_western"),
            "AUC": self.scaler.scale(rat_result["AUC"], "clearance", "rat_wistar", "human_western"),
            "CL": self.scaler.scale(rat_result.get("CL", rat_result["AUC"] / max(rat_result.get("dose_mg", 1), 1)), "clearance", "rat_wistar", "human_western"),
            "Vd": self.scaler.scale(rat_result.get("Vd", 30.0), "volume", "rat_wistar", "human_western"),
            "Tmax": rat_result.get("Tmax", 1.0),
            "T_half": self.scaler.scale(rat_result.get("T_half", 2.0), "half_life", "rat_wistar", "human_western"),
        }
        correction_result = self.corrector.apply(western_pk, drug_flags, indian_profile)
        indian_pk = correction_result["corrected_pk"]

        correction_count = sum(1 for value in correction_result["corrections"].values() if abs(value - 1.0) > 0.05)
        confidence = max(0.3, 0.90 - (correction_count * 0.15))
        if drug_flags.get("nat2_substrate") or drug_flags.get("nat2"):
            confidence -= 0.10

        return TranslationResult(
            predicted_Cmax=round(indian_pk["Cmax"], 3),
            predicted_AUC=round(indian_pk["AUC"], 3),
            predicted_Tmax=round(western_pk["Tmax"], 2),
            predicted_T_half=round(western_pk["T_half"], 2),
            predicted_CL_L_hr=round(indian_pk["CL"], 3),
            predicted_Vd_L=round(indian_pk["Vd"], 2),
            confidence_score=round(max(0.0, min(confidence, 1.0)), 2),
            scaling_method="allometric_indian_corrected_v1",
            cyp_correction_factor=round(correction_result["corrections"]["cyp"], 3),
            renal_correction_factor=round(correction_result["corrections"]["renal"], 3),
            nat2_correction_factor=round(correction_result["corrections"]["nat2"], 3),
            indian_vs_western_delta_pct=correction_result["delta_vs_western"],
            warnings=correction_result["warnings"],
        )

