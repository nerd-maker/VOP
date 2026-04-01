"""
Comparison API endpoint — compare multiple simulation runs with insights.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.utils.auth import get_current_user
from app.schemas.batch import (
    ComparisonRequest,
    ComparisonResponse,
    RunMetric,
    InsightResponse,
    InsightSummaryResponse,
    ComparisonMatrixResponse,
    IndianWesternDeltaResponse,
)
from app.services.analysis import compare_runs

router = APIRouter()


@router.post("/compare", response_model=ComparisonResponse)
async def compare_simulation_runs(
    data: ComparisonRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Compare multiple simulation runs head-to-head.
    Returns merged PK metrics, overlay PK curves, and decision-support insights.
    """
    try:
        result = await compare_runs(db, data.run_ids, UUID(current_user["user_id"]))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return ComparisonResponse(
        runs=[RunMetric(**r) for r in result["runs"]],
        insights=[InsightResponse(**i) for i in result["insights"]],
        pk_curves=result.get("pk_curves"),
        insight_summary=InsightSummaryResponse(**result["insight_summary"]) if result.get("insight_summary") else None,
        comparison_matrix=ComparisonMatrixResponse(**result["comparison_matrix"]) if result.get("comparison_matrix") else None,
        indian_western_delta=IndianWesternDeltaResponse(**result["indian_western_delta"]) if result.get("indian_western_delta") else None,
        allometric_scaling_accuracy=result.get("allometric_scaling_accuracy"),
    )
