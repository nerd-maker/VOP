"""
Bridge service for sending simulation outputs to RegCheck-India.
"""
from __future__ import annotations

import logging

import httpx

from app.config import settings


logger = logging.getLogger(__name__)


class RegCheckBridgeService:
    def __init__(self) -> None:
        self.base_url = settings.REGCHECK_API_URL or "https://regcheck-india.vercel.app/api"
        self.api_key = settings.REGCHECK_API_KEY or ""
        self.headers = {"X-API-Key": self.api_key, "Content-Type": "application/json"}

    @property
    def is_configured(self) -> bool:
        return bool(self.base_url and self.api_key and self.api_key != "your-regcheck-api-key-here")

    async def push_simulation_result(
        self,
        drug_name: str,
        project_name: str,
        pk_result: dict,
        simulation_id: str,
        population_profile: str,
    ) -> dict:
        if not self.is_configured:
            return {
                "status": "bridge_disabled",
                "detail": "RegCheck bridge is not configured. Set REGCHECK_API_URL and REGCHECK_API_KEY.",
                "local_id": simulation_id,
            }

        payload = {
            "source": "VirtualPharma-India",
            "source_simulation_id": simulation_id,
            "drug_name": drug_name,
            "project_name": project_name,
            "submission_type": "PBPK_INDIAN_BRIDGING",
            "pk_data": {
                "cmax_median_ug_mL": pk_result.get("Cmax_median"),
                "cmax_p5_ug_mL": pk_result.get("Cmax_p5"),
                "cmax_p95_ug_mL": pk_result.get("Cmax_p95"),
                "auc_median_ug_hr_mL": pk_result.get("AUC_median"),
                "auc_p5_ug_hr_mL": pk_result.get("AUC_p5"),
                "auc_p95_ug_hr_mL": pk_result.get("AUC_p95"),
                "t_half_median_hr": pk_result.get("T_half_median"),
                "n_patients": pk_result.get("n_patients"),
                "population_profile": population_profile,
            },
            "risk_flags": pk_result.get("indian_risk_flags", []),
            "dose_recommendation": pk_result.get("dose_recommendation", ""),
            "schedule_y_sections": {
                "section_4_pk": self._build_schedule_y_pk_section(pk_result),
                "section_4_special_populations": self._build_special_pop_section(pk_result),
                "ich_e5_statement": self._build_ich_e5_text(pk_result),
            },
            "compliance_checks": self._build_compliance_checks(pk_result),
        }
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    f"{self.base_url}/v1/submissions/pbpk",
                    json=payload,
                    headers=self.headers,
                )
                response.raise_for_status()
                return response.json()
        except httpx.HTTPError as exc:
            logger.error("RegCheck bridge error: %s", exc)
            return {"status": "push_failed", "error": str(exc), "local_id": simulation_id}

    def _build_schedule_y_pk_section(self, pk_result: dict) -> str:
        return (
            f"Population pharmacokinetic analysis in virtual Indian population "
            f"(n={pk_result.get('n_patients', 0)}) using PBPK modeling. "
            f"Cmax: {pk_result.get('Cmax_median', 0):.2f} ug/mL (median), "
            f"90% CI [{pk_result.get('Cmax_p5', 0):.2f}, {pk_result.get('Cmax_p95', 0):.2f}]. "
            f"AUC: {pk_result.get('AUC_median', 0):.2f} ug.hr/mL (median), "
            f"90% CI [{pk_result.get('AUC_p5', 0):.2f}, {pk_result.get('AUC_p95', 0):.2f}]. "
            f"T1/2: {pk_result.get('T_half_median', 0):.1f} hr. "
            f"Simulation platform: VirtualPharma-India incorporating IndiGen pharmacogenomic data."
        )

    def _build_special_pop_section(self, pk_result: dict) -> str:
        subgroup_cmax = pk_result.get("subgroup_Cmax", {})
        lines = []
        if subgroup_cmax.get("CKD"):
            lines.append(f"CKD (GFR<60): Cmax {subgroup_cmax['CKD']:.2f} ug/mL (Indian CKD prevalence 17%)")
        if subgroup_cmax.get("CYP2C19_PM"):
            lines.append(f"CYP2C19 PM (8% Indians): Cmax {subgroup_cmax['CYP2C19_PM']:.2f} ug/mL")
        if subgroup_cmax.get("elderly_60plus"):
            lines.append(f"Elderly >65: Cmax {subgroup_cmax['elderly_60plus']:.2f} ug/mL")
        return " | ".join(lines) if lines else "Subgroup data not available"

    def _build_ich_e5_text(self, pk_result: dict) -> str:
        flags = pk_result.get("indian_risk_flags", [])
        severity = "SIGNIFICANT" if len(flags) >= 2 else "MODERATE" if len(flags) == 1 else "MINIMAL"
        return f"ICH E5 Ethnic Sensitivity: {severity}. {len(flags)} pharmacogenomic risk factor(s) identified in Indian population."

    def _build_compliance_checks(self, pk_result: dict) -> list[dict]:
        checks: list[dict] = []
        if pk_result.get("Cmax_median"):
            checks.append(
                {
                    "item": "SCHEDULE_Y_PK_DATA",
                    "status": "SATISFIED",
                    "evidence": f"PBPK Cmax {pk_result['Cmax_median']:.2f} ug/mL (n={pk_result['n_patients']})",
                }
            )
        if pk_result.get("subgroup_Cmax", {}).get("CKD"):
            checks.append(
                {
                    "item": "RENAL_IMPAIRMENT_STUDY",
                    "status": "PARTIALLY_SATISFIED",
                    "evidence": "In silico CKD subgroup analysis available. Clinical study may still be required.",
                }
            )
        if pk_result.get("indian_risk_flags"):
            for flag in pk_result["indian_risk_flags"]:
                checks.append(
                    {
                        "item": "PHARMACOGENOMIC_RISK_ASSESSMENT",
                        "status": "ACTION_REQUIRED",
                        "evidence": flag.get("detail", ""),
                        "action": flag.get("recommendation", ""),
                    }
                )
        return checks
