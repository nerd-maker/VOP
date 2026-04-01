from dataclasses import asdict

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.ml.admet_predictor import ADMETPredictor

router = APIRouter()
predictor = ADMETPredictor()


class ADMETRequest(BaseModel):
    smiles: str
    drug_version_id: str | None = None


def _get_highest_severity(result: dict) -> str:
    if result.get("india_nat2_risk") == "CRITICAL":
        return "CRITICAL"
    if result.get("india_cyp2c19_risk") == "HIGH" or result.get("india_ckd_risk") == "HIGH":
        return "HIGH"
    return "LOW"


@router.post("/predict", response_model=dict)
async def predict_admet(data: ADMETRequest):
    try:
        profile = predictor.predict(data.smiles)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    result = asdict(profile)
    result["india_risk_summary"] = {
        "highest_severity": _get_highest_severity(result),
        "flag_count": sum(
            1
            for value in [profile.india_cyp2c19_risk, profile.india_nat2_risk, profile.india_ckd_risk]
            if value is not None
        ),
        "action_required": len(profile.india_notes) > 0,
    }
    return result

