"""
Report generation, RegCheck bridge, and audit trail endpoints.
"""
from __future__ import annotations

import datetime as dt
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.audit import AuditLog
from app.models.drug_version import DrugVersion
from app.models.project import Project
from app.models.simulation_batch import SimulationBatch
from app.services.audit_service import AuditService
from app.services.regcheck_bridge import RegCheckBridgeService
from app.services.report_generator import CDSCOReportGenerator, ReportConfig
from app.utils.auth import get_current_user


router = APIRouter()
generator = CDSCOReportGenerator()
audit_service = AuditService()


async def _get_batch_for_owner(db: AsyncSession, batch_id: str, user_id: UUID) -> SimulationBatch:
    try:
        batch_uuid = UUID(batch_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Simulation batch not found") from exc

    result = await db.execute(
        select(SimulationBatch)
        .join(Project, SimulationBatch.project_id == Project.id)
        .where(SimulationBatch.id == batch_uuid, Project.owner_id == user_id)
    )
    batch = result.scalar_one_or_none()
    if not batch:
        raise HTTPException(status_code=404, detail="Simulation batch not found")
    return batch


def _report_config(batch: SimulationBatch, drug_version: DrugVersion, project: Project | None, sponsor_name: str) -> ReportConfig:
    result_data = batch.result_data or {}
    return ReportConfig(
        drug_name=result_data.get("drug_name") or drug_version.parameters.get("name", "Unknown Drug"),
        drug_version=f"v{drug_version.version_number}",
        project_name=project.name if project else "Unknown Project",
        sponsor_name=sponsor_name,
        report_date=dt.date.today().isoformat(),
        population_profile_name=result_data.get("population_profile", "Indian Population"),
        dose_mg=result_data.get("dose_mg", 100),
        admin_route=result_data.get("admin_route", "oral"),
        n_patients=result_data.get("n_patients", 1000),
        simulation_id=str(batch.id),
        model_version=result_data.get("model_version", "pbpk_14compartment_v0.2"),
    )


@router.get("/simulation-batches/{batch_id}/report/docx")
async def download_cdsco_report(
    batch_id: str,
    sponsor_name: str = "Not Specified",
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    request: Request = None,
):
    batch = await _get_batch_for_owner(db, batch_id, UUID(current_user["user_id"]))
    if batch.status != "completed":
        raise HTTPException(status_code=425, detail=f"Simulation {batch.status} - report not ready")
    if not batch.result_data:
        raise HTTPException(status_code=404, detail="No simulation result data found")

    drug_version = await db.get(DrugVersion, batch.drug_version_id)
    project = await db.get(Project, batch.project_id)
    if not drug_version:
        raise HTTPException(status_code=404, detail="Drug version not found")

    config = _report_config(batch, drug_version, project, sponsor_name)
    docx_bytes = generator.generate(batch.result_data, config)
    await audit_service.log_action(
        db,
        action="REPORT_GENERATED",
        entity_type="SimulationBatch",
        entity_id=str(batch.id),
        user_id=UUID(current_user["user_id"]),
        result_summary={"format": "docx", "n_patients": batch.result_data.get("n_patients")},
        model_version=config.model_version,
        ip=request.client.host if request and request.client else None,
        notes="CDSCO DOCX report generated",
    )
    filename = f"CDSCO_Report_{config.drug_name}_{dt.date.today().isoformat()}.docx"
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/simulation-batches/{batch_id}/report/pdf")
async def download_pdf_report(
    batch_id: str,
    sponsor_name: str = "Not Specified",
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    request: Request = None,
):
    batch = await _get_batch_for_owner(db, batch_id, UUID(current_user["user_id"]))
    if batch.status != "completed":
        raise HTTPException(status_code=425, detail=f"Simulation {batch.status} - report not ready")
    if not batch.result_data:
        raise HTTPException(status_code=404, detail="No simulation result data found")

    drug_version = await db.get(DrugVersion, batch.drug_version_id)
    project = await db.get(Project, batch.project_id)
    if not drug_version:
        raise HTTPException(status_code=404, detail="Drug version not found")

    config = _report_config(batch, drug_version, project, sponsor_name)
    pdf_bytes = generator.generate_pdf(batch.result_data, config)
    await audit_service.log_action(
        db,
        action="REPORT_GENERATED",
        entity_type="SimulationBatch",
        entity_id=str(batch.id),
        user_id=UUID(current_user["user_id"]),
        result_summary={"format": "pdf", "n_patients": batch.result_data.get("n_patients")},
        model_version=config.model_version,
        ip=request.client.host if request and request.client else None,
        notes="CDSCO PDF report generated",
    )
    filename = f"CDSCO_Report_{config.drug_name}_{dt.date.today().isoformat()}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/simulation-batches/{batch_id}/push-to-regcheck")
async def push_to_regcheck(
    batch_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
    request: Request = None,
):
    batch = await _get_batch_for_owner(db, batch_id, UUID(current_user["user_id"]))
    if batch.status != "completed":
        raise HTTPException(status_code=425, detail="Simulation not complete")
    if not batch.result_data:
        raise HTTPException(status_code=404, detail="No simulation result data found")

    drug_version = await db.get(DrugVersion, batch.drug_version_id)
    project = await db.get(Project, batch.project_id)
    if not drug_version:
        raise HTTPException(status_code=404, detail="Drug version not found")

    bridge = RegCheckBridgeService()
    result = await bridge.push_simulation_result(
        drug_name=batch.result_data.get("drug_name") or drug_version.parameters.get("name", "Unknown"),
        project_name=project.name if project else "VirtualPharma Project",
        pk_result=batch.result_data,
        simulation_id=str(batch.id),
        population_profile=batch.result_data.get("population_profile", "Indian Population"),
    )
    await audit_service.log_action(
        db,
        action="REGCHECK_PUSH_TRIGGERED",
        entity_type="SimulationBatch",
        entity_id=str(batch.id),
        user_id=UUID(current_user["user_id"]),
        result_summary=result,
        model_version=batch.result_data.get("model_version", "pbpk_14compartment_v0.2"),
        ip=request.client.host if request and request.client else None,
        notes="Manual RegCheck bridge push",
    )
    return result


@router.get("/simulation-batches/{batch_id}/audit")
async def get_audit_trail(
    batch_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    batch = await _get_batch_for_owner(db, batch_id, UUID(current_user["user_id"]))
    result = await db.execute(
        select(AuditLog)
        .where(AuditLog.entity_type == "SimulationBatch", AuditLog.entity_id == str(batch.id))
        .order_by(desc(AuditLog.timestamp))
    )
    logs = result.scalars().all()
    return [
        {
            "id": str(log.id),
            "timestamp": log.timestamp.isoformat() if log.timestamp else None,
            "action": log.action,
            "entity_type": log.entity_type,
            "entity_id": log.entity_id,
            "model_version": log.model_version,
            "platform_version": log.platform_version,
            "random_seed": log.random_seed,
            "notes": log.notes,
        }
        for log in logs
    ]


@router.post("/simulation-batches/{batch_id}/verify-integrity")
async def verify_integrity(
    batch_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    batch = await _get_batch_for_owner(db, batch_id, UUID(current_user["user_id"]))
    if not batch.result_data:
        raise HTTPException(status_code=404, detail="No simulation result data found")
    return await audit_service.verify_integrity(db, str(batch.id), batch.result_data)
