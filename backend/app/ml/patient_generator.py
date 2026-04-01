from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np


@dataclass
class VirtualPatient:
    patient_id: str
    age: int
    sex: str
    state: str
    body_weight_kg: float
    bmi: float
    body_fat_percent: float
    lean_body_mass_kg: float
    total_body_water_L: float
    cyp2c19_phenotype: str
    cyp3a5_expressor: bool
    nat2_phenotype: str
    cyp2d6_phenotype: str
    gfr_mL_min: float
    has_ckd: bool
    gastric_pH: float
    albumin_g_dL: float
    alpha1_agp_mg_dL: float
    cardiac_output_L_hr: float
    has_t2dm: bool
    is_malnourished: bool
    cyp2c19_activity: float
    cyp3a5_activity: float
    nat2_activity: float


class IndianPatientGenerator:
    CYP2C19_FREQ = {"PM": 0.08, "IM": 0.22, "NM": 0.56, "RM": 0.14}
    CYP3A5_EXPRESSOR_FREQ = 0.55
    NAT2_FREQ = {"slow": 0.55, "intermediate": 0.30, "rapid": 0.15}
    CYP2D6_FREQ = {"PM": 0.02, "NM": 0.77, "UM": 0.21}
    CYP2C19_ACTIVITY = {"PM": 0.05, "IM": 0.50, "NM": 1.00, "RM": 1.80}
    NAT2_ACTIVITY = {"slow": 0.20, "intermediate": 0.80, "rapid": 1.80}
    STATES = [
        "Maharashtra",
        "Tamil Nadu",
        "West Bengal",
        "Gujarat",
        "Uttar Pradesh",
        "Punjab",
        "Karnataka",
        "Rajasthan",
    ]

    def generate_cohort(
        self,
        n: int = 1000,
        population_profile: Optional[dict] = None,
        seed: int = 42,
        demographics_filter: Optional[dict] = None,
    ) -> list[VirtualPatient]:
        rng = np.random.default_rng(seed)
        params = population_profile or self._defaults()
        patients: list[VirtualPatient] = []

        for index in range(n):
            sex = demographics_filter.get("sex") if demographics_filter else ("male" if rng.random() < 0.50 else "female")
            age = self._sample_age(demographics_filter, rng)
            bw, bmi, fat, lbm, tbw = self._body_composition(sex, age, params, rng)
            cyp2c19 = str(rng.choice(list(self.CYP2C19_FREQ.keys()), p=list(self.CYP2C19_FREQ.values())))
            cyp3a5 = bool(rng.random() < params.get("cyp3a5_expressor_freq", self.CYP3A5_EXPRESSOR_FREQ))
            nat2 = str(rng.choice(list(self.NAT2_FREQ.keys()), p=list(self.NAT2_FREQ.values())))
            cyp2d6 = str(rng.choice(list(self.CYP2D6_FREQ.keys()), p=list(self.CYP2D6_FREQ.values())))

            ckd_probability = params.get("ckd_prevalence_fraction", 0.17)
            if age > 60:
                ckd_probability = min(0.45, ckd_probability * 2.5)

            has_ckd = bool(rng.random() < ckd_probability)
            has_t2dm = bool(rng.random() < params.get("t2dm_prevalence", 0.11))
            malnutrition = bool(rng.random() < params.get("malnutrition_prevalence", 0.08))

            if has_ckd:
                gfr = float(np.clip(rng.normal(38.0, 12.0), 10.0, 60.0))
            elif age > 60:
                gfr = float(np.clip(rng.normal(72.0, 12.0), 45.0, 110.0))
            else:
                gfr = float(np.clip(rng.normal(params.get("mean_gfr_mL_min", 94.2), 14.0), 60.0, 140.0))

            albumin = float(np.clip(rng.normal(params.get("albumin_g_dL", 4.1), 0.3), 2.5, 5.0))
            if malnutrition:
                albumin = max(2.5, albumin - 0.8)

            patients.append(
                VirtualPatient(
                    patient_id=f"VP-{index + 1:04d}",
                    age=int(age),
                    sex=str(sex),
                    state=str(rng.choice(self.STATES)),
                    body_weight_kg=round(float(bw), 1),
                    bmi=round(float(bmi), 1),
                    body_fat_percent=round(float(fat), 1),
                    lean_body_mass_kg=round(float(lbm), 1),
                    total_body_water_L=round(float(tbw), 1),
                    cyp2c19_phenotype=cyp2c19,
                    cyp3a5_expressor=cyp3a5,
                    nat2_phenotype=nat2,
                    cyp2d6_phenotype=cyp2d6,
                    gfr_mL_min=round(gfr, 1),
                    has_ckd=has_ckd,
                    gastric_pH=round(float(np.clip(rng.normal(params.get("gastric_pH_fasted", 1.8), 0.4), 1.0, 4.0)), 2),
                    albumin_g_dL=round(albumin, 2),
                    alpha1_agp_mg_dL=round(float(np.clip(rng.normal(params.get("alpha1_agp_mg_dL", 92.0), 18.0), 40.0, 200.0)), 1),
                    cardiac_output_L_hr=round(float(rng.normal(4.7, 0.5)) * 60, 1),
                    has_t2dm=has_t2dm,
                    is_malnourished=malnutrition,
                    cyp2c19_activity=float(self.CYP2C19_ACTIVITY[cyp2c19]),
                    cyp3a5_activity=float(1.0 if cyp3a5 else 0.0),
                    nat2_activity=float(self.NAT2_ACTIVITY[nat2]),
                )
            )
        return patients

    def _defaults(self) -> dict:
        return {
            "mean_body_weight_kg": 60.2,
            "cyp3a5_expressor_freq": 0.55,
            "ckd_prevalence_fraction": 0.17,
            "t2dm_prevalence": 0.11,
            "malnutrition_prevalence": 0.08,
            "mean_gfr_mL_min": 94.2,
            "gastric_pH_fasted": 1.8,
            "albumin_g_dL": 4.1,
            "alpha1_agp_mg_dL": 92.0,
        }

    def _sample_age(self, demographics_filter: Optional[dict], rng) -> int:
        if demographics_filter and demographics_filter.get("age_group"):
            ranges = {
                "pediatric": (5, 17),
                "adult_18_40": (18, 40),
                "adult_40_60": (40, 60),
                "geriatric_60plus": (60, 85),
            }
            low, high = ranges.get(demographics_filter["age_group"], (18, 65))
            return int(rng.integers(low, high))
        return int(rng.integers(18, 75))

    def _body_composition(self, sex: str, age: int, params: dict, rng) -> tuple[float, float, float, float, float]:
        mean_bw = params.get("mean_body_weight_kg", 60.2)
        if sex == "female":
            mean_bw -= 8.0
        if age > 60:
            mean_bw -= 1.0
        bw = float(np.clip(rng.normal(mean_bw, 6.0), 40.0, 69.9))
        bmi = float(np.clip(rng.normal(22.4, 3.2), 14.0, 40.0))
        base_fat = 24.0 if sex == "male" else 34.0
        fat = float(np.clip(rng.normal(base_fat + ((bmi - 22) * 0.5), 4.0), 10.0, 55.0))
        lbm = bw * (1 - (fat / 100))
        tbw = lbm * (0.73 if sex == "male" else 0.60)
        return bw, bmi, fat, round(lbm, 1), round(tbw, 1)

    def validate_cohort(self, patients: list[VirtualPatient]) -> bool:
        body_weights = [patient.body_weight_kg for patient in patients]
        pm_count = sum(1 for patient in patients if patient.cyp2c19_phenotype == "PM")
        slow_count = sum(1 for patient in patients if patient.nat2_phenotype == "slow")
        ckd_count = sum(1 for patient in patients if patient.has_ckd)
        total = len(patients)

        issues: list[str] = []
        if not (55 <= np.mean(body_weights) <= 66):
            issues.append(f"Mean body weight {np.mean(body_weights):.1f} outside Indian range 55-66kg")
        if not (0.04 <= (pm_count / total) <= 0.14):
            issues.append(f"CYP2C19 PM freq {pm_count / total:.2%} outside expected range 4-14%")
        if not (0.45 <= (slow_count / total) <= 0.65):
            issues.append(f"NAT2 slow freq {slow_count / total:.2%} outside expected range 45-65%")
        if not (0.10 <= (ckd_count / total) <= 0.25):
            issues.append(f"CKD prevalence {ckd_count / total:.2%} outside expected range 10-25%")
        if issues:
            raise ValueError("Cohort validation failed: " + "; ".join(issues))
        return True
