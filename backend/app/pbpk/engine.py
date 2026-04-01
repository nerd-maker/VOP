"""
14-Compartment PBPK Engine for VirtualPharma-India.
Uses SciPy solve_ivp (LSODA → Radau fallback) for ODE integration.
India-specific parameters from IndiGen, NFHS-5, and pharmacogenomics literature.
"""
import numpy as np
from scipy.integrate import solve_ivp
from dataclasses import dataclass
from typing import Optional


# ─────────────────────────────────────────────────────────────────────────
# DRUG PROPERTIES — what the user provides via the drug input form
# ─────────────────────────────────────────────────────────────────────────
@dataclass
class DrugProperties:
    name: str
    molecular_weight: float         # g/mol
    logP: float                     # lipophilicity — controls tissue distribution
    protein_binding_fraction: float  # 0-1 (e.g. 0.80 = 80% bound)
    pKa: Optional[float] = 7.4     # affects ionization at physiological pH
    # CYP substrate flags — determine which enzymes metabolize this drug
    cyp3a4_substrate: bool = False
    cyp2c19_substrate: bool = False  # Critical for Indian population
    cyp3a5_substrate: bool = False   # Critical — 55% Indians express this
    nat2_substrate: bool = False     # Critical for TB drugs (isoniazid)
    pgp_substrate: bool = False      # P-glycoprotein efflux
    # Bioavailability (0-1). If None, estimated from logP and MW.
    oral_bioavailability: Optional[float] = None
    # Renal clearance fraction (0-1). Fraction of total clearance via kidney.
    renal_fraction: float = 0.3


# ─────────────────────────────────────────────────────────────────────────
# SPECIES PARAMETERS — physiological parameters per species
# ─────────────────────────────────────────────────────────────────────────
SPECIES_PARAMS = {
    "rat_wistar": {
        "BW_kg": 0.25,
        "CO_L_hr": 0.74,
        "Vplasma_L": 0.0076,
        "Vliver_L": 0.010,
        "Vkidney_L": 0.0017,
        "Vgut_L": 0.0085,
        "Vlung_L": 0.00050,
        "Vbrain_L": 0.00200,
        "Vmuscle_L": 0.100,
        "Vfat_L": 0.025,
        "Vbone_L": 0.028,
        "Vspleen_L": 0.00060,
        "Vheart_L": 0.00100,
        "Vskin_L": 0.0190,
        "Qliver_frac": 0.25,
        "Qkidney_frac": 0.14,
        "Qgut_frac": 0.16,
        "Qlung_frac": 1.00,
        "Qbrain_frac": 0.02,
        "Qmuscle_frac": 0.36,
        "Qfat_frac": 0.07,
        "Qbone_frac": 0.05,
        "Qspleen_frac": 0.02,
        "Qheart_frac": 0.05,
        "Qskin_frac": 0.05,
        "cyp3a_activity_rel": 4.2,
        "cyp2c19_activity_rel": 0.0,
        "nat2_activity_rel": 0.8,
        "GFR_mL_min": 2.5,
    },
    "rabbit_nzw": {
        "BW_kg": 2.5,
        "CO_L_hr": 5.4,
        "Vplasma_L": 0.074,
        "Vliver_L": 0.077,
        "Vkidney_L": 0.013,
        "Vgut_L": 0.082,
        "Vlung_L": 0.0058,
        "Vbrain_L": 0.012,
        "Vmuscle_L": 1.05,
        "Vfat_L": 0.125,
        "Vbone_L": 0.29,
        "Vspleen_L": 0.0040,
        "Vheart_L": 0.0062,
        "Vskin_L": 0.135,
        "Qliver_frac": 0.248,
        "Qkidney_frac": 0.128,
        "Qgut_frac": 0.160,
        "Qlung_frac": 1.00,
        "Qbrain_frac": 0.018,
        "Qmuscle_frac": 0.350,
        "Qfat_frac": 0.076,
        "Qbone_frac": 0.050,
        "Qspleen_frac": 0.019,
        "Qheart_frac": 0.050,
        "Qskin_frac": 0.058,
        "cyp3a_activity_rel": 1.5,
        "cyp2c19_activity_rel": 0.6,
        "nat2_activity_rel": 0.9,
        "GFR_mL_min": 9.8,
    },
    "human_western": {
        "BW_kg": 70.0,
        "CO_L_hr": 310.0,
        "Vplasma_L": 3.0,
        "Vliver_L": 1.69,
        "Vkidney_L": 0.31,
        "Vgut_L": 1.65,
        "Vlung_L": 0.53,
        "Vbrain_L": 1.41,
        "Vmuscle_L": 29.0,
        "Vfat_L": 14.5,
        "Vbone_L": 10.5,
        "Vspleen_L": 0.19,
        "Vheart_L": 0.33,
        "Vskin_L": 3.71,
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
        "cyp3a_activity_rel": 1.0,
        "cyp2c19_activity_rel": 1.0,
        "nat2_activity_rel": 1.0,
        "GFR_mL_min": 120.0,
    },
}


# ─────────────────────────────────────────────────────────────────────────
# PARTITION COEFFICIENTS — Simplified Rodgers-Rowland method
# ─────────────────────────────────────────────────────────────────────────
def calculate_Kp(logP: float, tissue: str) -> float:
    """
    Simplified Rodgers-Rowland tissue:plasma partition coefficients.
    Phase 3 will use ML-predicted Kp values from SMILES.
    """
    LIPID_CONTENT = {
        "liver": 0.0348, "kidney": 0.0121, "gut": 0.0175,
        "lung": 0.0222, "brain": 0.0400, "muscle": 0.0100,
        "fat": 0.8500,
        "bone": 0.0740, "spleen": 0.0201, "heart": 0.0244, "skin": 0.0284,
    }
    lipid_frac = LIPID_CONTENT.get(tissue, 0.02)
    P = 10 ** logP
    Kp = 1.0 + lipid_frac * (P - 1.0)
    return max(Kp, 0.01)


# ─────────────────────────────────────────────────────────────────────────
# INDIAN PBPK ENGINE
# ─────────────────────────────────────────────────────────────────────────
class IndianPBPKEngine:
    """
    14-compartment PBPK engine with India-specific physiological parameters.
    Compartments: plasma, liver, kidney, gut, lung, brain, muscle, fat,
                  bone, spleen, heart, skin, portal_vein, rest
    """

    def __init__(self, drug: DrugProperties, species_params: dict):
        self.drug = drug
        self.sp = species_params
        self.Kp = {
            t: calculate_Kp(drug.logP, t)
            for t in [
                "liver", "kidney", "gut", "lung", "brain", "muscle",
                "fat", "bone", "spleen", "heart", "skin",
            ]
        }
        self.fu = 1.0 - drug.protein_binding_fraction

    @classmethod
    def from_population_profile(cls, drug: DrugProperties, profile: dict):
        """
        Build engine from an IndianPopulationProfile database record.
        This method makes the engine India-specific using actual population data.
        """
        BW = profile["mean_body_weight_kg"]
        CO_L_hr = 4.7 * 60  # Indian mean cardiac output ~4.7 L/min
        scale = BW / 70.0

        indian_params = {
            "BW_kg": BW,
            "CO_L_hr": CO_L_hr,
            # Organ volumes scaled to Indian body weight
            "Vplasma_L": 3.0 * scale,
            "Vliver_L": 1.69 * scale,
            "Vkidney_L": 0.31 * scale,
            "Vgut_L": 1.65 * scale,
            "Vlung_L": 0.53 * scale,
            "Vbrain_L": 1.41 * scale,
            "Vmuscle_L": 29.0 * (profile["mean_lean_body_mass_kg"] / 50.0),
            # FAT: Indian paradox — use actual fat% not allometric scale
            "Vfat_L": BW * (profile["mean_body_fat_percent"] / 100.0) / 0.9,
            "Vbone_L": 10.5 * scale,
            "Vspleen_L": 0.19 * scale,
            "Vheart_L": 0.33 * scale,
            "Vskin_L": 3.71 * scale,
            # Blood flow fractions — same as Western (anatomy, not weight)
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
            # CYP ENZYME ACTIVITY — INDIA-SPECIFIC
            "cyp2c19_activity_rel": 1.0 - (profile["cyp2c19_pm_freq"] - 0.05) * 2.0,
            "cyp3a_activity_rel": 1.0 + (profile["cyp3a5_expressor_freq"] - 0.25) * 0.5,
            "nat2_activity_rel": 1.0 - (profile["nat2_slow_acetylator_freq"] - 0.35) * 1.2,
            "GFR_mL_min": profile["mean_gfr_mL_min"],
        }
        return cls(drug, indian_params)

    def calculate_hepatic_clearance(self) -> float:
        """
        Well-Stirred hepatic clearance model:
        CLh = Qh * (fu * CLint) / (Qh + fu * CLint)
        CLint is scaled by India-specific CYP enzyme activity.
        """
        Qh = self.sp["CO_L_hr"] * self.sp["Qliver_frac"]
        # Baseline intrinsic clearance estimate from drug properties
        base_CLint = max(1.0, 50.0 * self.fu / (1.0 + 10 ** (self.drug.logP - 2)))

        # Apply India-specific CYP activity adjustments
        cyp_factor = 1.0
        if self.drug.cyp2c19_substrate:
            cyp_factor *= self.sp["cyp2c19_activity_rel"]
        if self.drug.cyp3a4_substrate or self.drug.cyp3a5_substrate:
            cyp_factor *= self.sp["cyp3a_activity_rel"]
        if self.drug.nat2_substrate:
            cyp_factor *= self.sp["nat2_activity_rel"]

        CLint = base_CLint * cyp_factor
        CLh = Qh * (self.fu * CLint) / (Qh + self.fu * CLint)
        return CLh

    def calculate_renal_clearance(self) -> float:
        """
        Renal clearance = GFR * fu * renal_fraction
        Indian GFR is 94.2 mL/min vs 120 mL/min Western.
        """
        GFR_L_hr = self.sp["GFR_mL_min"] * 0.060
        return GFR_L_hr * self.fu * self.drug.renal_fraction

    def estimate_bioavailability(self) -> float:
        """Estimate oral bioavailability if not provided."""
        if self.drug.oral_bioavailability is not None:
            return self.drug.oral_bioavailability
        F = 1.0
        if self.drug.logP > 3:
            F *= 0.8
        if self.drug.logP > 5:
            F *= 0.6
        if self.drug.molecular_weight > 500:
            F *= 0.7
        if self.drug.pgp_substrate:
            F *= 0.75
        return max(0.05, min(F, 0.95))

    def build_ode_system(self, dose_mg: float, admin_route: str):
        """
        Build the 14-compartment ODE system for solve_ivp.
        State vector y indices:
          0=venous_blood, 1=liver, 2=kidney, 3=gut, 4=lung, 5=brain,
          6=muscle, 7=fat, 8=bone, 9=spleen, 10=heart, 11=skin,
          12=portal_vein, 13=gut_lumen (oral absorption depot)

        Circulation: tissues → venous blood → lung → arterial blood → tissues
        """
        sp = self.sp
        CO = sp["CO_L_hr"]
        Kp = self.Kp
        CLh = self.calculate_hepatic_clearance()
        CLr = self.calculate_renal_clearance()
        F = self.estimate_bioavailability()
        ka = 1.2  # Absorption rate constant (hr^-1)

        # Blood flows L/hr
        Q = {
            t: CO * sp[f"Q{t}_frac"]
            for t in [
                "liver", "kidney", "gut", "lung", "brain",
                "muscle", "fat", "bone", "spleen", "heart", "skin",
            ]
        }

        Vven = sp["Vplasma_L"] * 0.7  # Venous blood pool ~70% of plasma volume
        V_pv = 0.05  # Portal vein volume (L)

        def dydt(t, y):
            # Unpack state vector (amounts in mg)
            A_ven = y[0]
            A_liv = y[1]
            A_kid = y[2]
            A_gut = y[3]
            A_lung = y[4]
            A_brain = y[5]
            A_musc = y[6]
            A_fat = y[7]
            A_bone = y[8]
            A_spl = y[9]
            A_hrt = y[10]
            A_skin = y[11]
            A_pv = y[12]
            A_lumen = y[13]

            # Concentrations (mg/L)
            C_ven = A_ven / Vven
            C_liv = A_liv / sp["Vliver_L"]
            C_kid = A_kid / sp["Vkidney_L"]
            C_gut = A_gut / sp["Vgut_L"]
            C_lung = A_lung / sp["Vlung_L"]
            C_brain = A_brain / sp["Vbrain_L"]
            C_musc = A_musc / sp["Vmuscle_L"]
            C_fat = A_fat / sp["Vfat_L"]
            C_bone = A_bone / sp["Vbone_L"]
            C_spl = A_spl / sp["Vspleen_L"]
            C_hrt = A_hrt / sp["Vheart_L"]
            C_skin = A_skin / sp["Vskin_L"]
            C_pv = A_pv / V_pv

            # Venous concentrations leaving each tissue
            Cv_liv = C_liv / Kp["liver"]
            Cv_kid = C_kid / Kp["kidney"]
            Cv_gut = C_gut / Kp["gut"]
            Cv_lung = C_lung / Kp["lung"]
            Cv_brain = C_brain / Kp["brain"]
            Cv_musc = C_musc / Kp["muscle"]
            Cv_fat = C_fat / Kp["fat"]
            Cv_bone = C_bone / Kp["bone"]
            Cv_spl = C_spl / Kp["spleen"]
            Cv_hrt = C_hrt / Kp["heart"]
            Cv_skin = C_skin / Kp["skin"]

            # Arterial concentration = lung output
            C_art = Cv_lung

            # Oral absorption from gut lumen
            oral_abs = ka * A_lumen if admin_route == "oral" else 0.0

            # === ODEs ===

            # Gut lumen: zero-order input, first-order absorption out
            dA_lumen = -oral_abs

            # Gut wall: receives arterial blood + absorbed drug, drains to portal vein
            dA_gut = oral_abs * F + Q["gut"] * C_art - Q["gut"] * Cv_gut

            # Portal vein: collects from gut, delivers to liver
            dA_pv = Q["gut"] * Cv_gut - Q["gut"] * C_pv

            # Liver: receives arterial + portal vein, metabolizes, drains to venous
            dA_liv = (
                Q["liver"] * C_art
                + Q["gut"] * C_pv
                - (Q["liver"] + Q["gut"]) * Cv_liv
                - CLh * Cv_liv
            )

            # Kidney: receives arterial, clears renally, drains to venous
            dA_kid = Q["kidney"] * C_art - Q["kidney"] * Cv_kid - CLr * Cv_kid

            # Other tissues: simple perfusion-limited
            dA_brain = Q["brain"] * (C_art - Cv_brain)
            dA_musc = Q["muscle"] * (C_art - Cv_musc)
            dA_fat = Q["fat"] * (C_art - Cv_fat)
            dA_bone = Q["bone"] * (C_art - Cv_bone)
            dA_spl = Q["spleen"] * (C_art - Cv_spl)
            dA_hrt = Q["heart"] * (C_art - Cv_hrt)
            dA_skin = Q["skin"] * (C_art - Cv_skin)

            # Venous blood pool: collects from all tissues (except lung)
            venous_return = (
                (Q["liver"] + Q["gut"]) * Cv_liv  # Liver drains gut+liver flow
                + Q["kidney"] * Cv_kid
                + Q["brain"] * Cv_brain
                + Q["muscle"] * Cv_musc
                + Q["fat"] * Cv_fat
                + Q["bone"] * Cv_bone
                + Q["spleen"] * Cv_spl
                + Q["heart"] * Cv_hrt
                + Q["skin"] * Cv_skin
            )
            dA_ven = venous_return - CO * C_ven

            # Lung: receives venous blood, outputs arterial blood
            dA_lung = CO * C_ven - CO * Cv_lung

            return [
                dA_ven, dA_liv, dA_kid, dA_gut, dA_lung, dA_brain,
                dA_musc, dA_fat, dA_bone, dA_spl, dA_hrt, dA_skin,
                dA_pv, dA_lumen,
            ]

        return dydt

    def run(self, dose_mg: float, admin_route: str, duration_hr: float) -> dict:
        """
        Run the PBPK simulation. Returns full PK result dict.
        """
        # Initial conditions: all compartments start at 0
        y0 = [0.0] * 14
        # IV bolus: dose goes into venous blood at t=0
        if admin_route == "iv":
            y0[0] = dose_mg
        # Oral: dose goes into gut lumen (compartment 13) for absorption
        elif admin_route == "oral":
            y0[13] = dose_mg

        dydt = self.build_ode_system(dose_mg, admin_route)

        # Solve ODE system — LSODA (auto-switching stiff/non-stiff)
        solution = solve_ivp(
            dydt,
            t_span=(0, duration_hr),
            y0=y0,
            method="LSODA",
            dense_output=True,
            rtol=1e-6,
            atol=1e-9,
            max_step=0.1,
        )

        if not solution.success:
            # Fallback to Radau for stiff systems
            solution = solve_ivp(
                dydt,
                t_span=(0, duration_hr),
                y0=y0,
                method="Radau",
                dense_output=True,
                rtol=1e-5,
                atol=1e-8,
            )

        t = solution.t
        y = solution.y

        # Venous plasma concentration (compartment 0 = venous blood)
        # This is what clinical blood draws measure
        Vven = self.sp["Vplasma_L"] * 0.7
        C_plasma = y[0] / Vven
        C_plasma = np.maximum(C_plasma, 0)

        # Calculate PK parameters
        Cmax = float(np.max(C_plasma))
        Tmax = float(t[np.argmax(C_plasma)])
        AUC = float(np.trapz(C_plasma, t))

        # Half-life from terminal phase (last 30% of time points)
        terminal_idx = int(len(t) * 0.7)
        if len(t) > terminal_idx + 5:
            terminal_C = C_plasma[terminal_idx:]
            valid = terminal_C > 1e-10
            if np.sum(valid) > 2:
                log_C = np.log(terminal_C[valid])
                t_valid = t[terminal_idx:][valid]
                slope, _ = np.polyfit(t_valid, log_C, 1)
                T_half = float(-0.693 / slope) if slope < 0 else float("nan")
            else:
                T_half = float("nan")
        else:
            T_half = float("nan")

        return {
            "time_hr": t.tolist(),
            "concentration_ug_mL": C_plasma.tolist(),
            "concentration_liver": (y[1] / self.sp["Vliver_L"]).tolist(),
            "concentration_kidney": (y[2] / self.sp["Vkidney_L"]).tolist(),
            "concentration_gut": (y[3] / self.sp["Vgut_L"]).tolist(),
            "Cmax": Cmax,
            "Tmax": Tmax,
            "AUC": AUC,
            "T_half": T_half,
            "model": "pbpk_14compartment_v0.2",
            "solver": solution.message,
            "note": "Phase 2 real PBPK engine with India-specific parameters",
        }

