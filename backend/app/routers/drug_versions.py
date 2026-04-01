"""
DrugVersion API endpoints — create and view immutable version snapshots.
"""
from dataclasses import asdict
import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.utils.auth import get_current_user
from app.models.drug import Drug
from app.models.drug_version import DrugVersion
from app.models.project import Project
from app.ml.admet_predictor import ADMETPredictor
from app.schemas.drug_version import DrugVersionCreate, DrugVersionResponse

router = APIRouter()
predictor = ADMETPredictor()
logger = logging.getLogger(__name__)


@router.post("/{drug_id}/versions", response_model=DrugVersionResponse, status_code=status.HTTP_201_CREATED)
async def create_version(
    drug_id: UUID,
    data: DrugVersionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Create a new immutable version snapshot of a drug's parameters."""
    result = await db.execute(
        select(Drug)
        .join(Project, Drug.project_id == Project.id)
        .where(Drug.id == drug_id, Project.owner_id == UUID(current_user["user_id"]))
    )
    drug = result.scalar_one_or_none()
    if not drug:
        raise HTTPException(status_code=404, detail="Drug not found")

    # Get next version number
    max_ver = await db.execute(
        select(func.coalesce(func.max(DrugVersion.version_number), 0))
        .where(DrugVersion.drug_id == drug_id)
    )
    next_version = max_ver.scalar() + 1

    params = data.parameters.model_dump()
    smiles = params.get("smiles")
    if smiles:
        try:
            admet = predictor.predict(smiles)
            params["admet"] = asdict(admet)
            params["cyp_substrates"] = {
                **params.get("cyp_substrates", {}),
                "cyp3a4": admet.cyp3a4_substrate,
                "cyp2c19": admet.cyp2c19_substrate,
                "cyp2d6": admet.cyp2d6_substrate,
                "cyp1a2": admet.cyp1a2_substrate,
                "cyp2c9": admet.cyp2c9_substrate,
                "nat2": admet.nat2_substrate,
                "pgp": admet.pgp_substrate_predicted,
            }
            params["predicted_bioavailability"] = admet.predicted_oral_bioavailability
            params["oral_bioavailability"] = params.get("oral_bioavailability") or admet.predicted_oral_bioavailability
            params["renal_fraction"] = params.get("renal_fraction", admet.predicted_renal_fraction)
            params["india_risk_flags"] = {
                "cyp2c19": admet.india_cyp2c19_risk,
                "nat2": admet.india_nat2_risk,
                "ckd": admet.india_ckd_risk,
                "notes": admet.india_notes,
            }
        except Exception as exc:
            logger.warning("ADMET prediction failed for drug version %s: %s", drug_id, exc)

    version = DrugVersion(
        drug_id=drug_id,
        version_number=next_version,
        parameters=params,
        changelog=data.changelog or data.parameters.version_note,
    )
    db.add(version)
    await db.commit()
    await db.refresh(version)
    return version


@router.get("/{drug_id}/versions", response_model=list[DrugVersionResponse])
async def list_versions(
    drug_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """List all versions for a drug, ordered by version number."""
    drug_result = await db.execute(
        select(Drug)
        .join(Project, Drug.project_id == Project.id)
        .where(Drug.id == drug_id, Project.owner_id == UUID(current_user["user_id"]))
    )
    if drug_result.scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail="Drug not found")
    result = await db.execute(
        select(DrugVersion)
        .where(DrugVersion.drug_id == drug_id)
        .order_by(DrugVersion.version_number.desc())
    )
    return list(result.scalars().all())
