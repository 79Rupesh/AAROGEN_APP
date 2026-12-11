import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.api.deps import TenantSecurityDependency, Permission, TenantContext
from app.models.qc import QualityControlLot, QualityControlRun
from app.schemas.qc import QCLotCreate, QCLotResponse, QCRunCreate, QCRunResponse
from app.services.qc_engine import WestgardQCEngine

router = APIRouter()


@router.post(
    "/{laboratory_id}/qc/lots",
    response_model=QCLotResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new Quality Control Lot material (Target Mean & SD)"
)
async def create_qc_lot(
    laboratory_id: uuid.UUID,
    data: QCLotCreate,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_QC)),
    session: AsyncSession = Depends(get_db)
) -> QCLotResponse:
    lot = QualityControlLot(
        tenant_id=laboratory_id,
        analyzer_serial=data.analyzer_serial.strip(),
        parameter_code=data.parameter_code.upper().strip(),
        control_level=data.control_level.upper().strip(),
        lot_number=data.lot_number.strip(),
        target_mean=data.target_mean,
        target_sd=data.target_sd,
        unit=data.unit.strip(),
        is_active=True
    )
    session.add(lot)
    await session.commit()
    return QCLotResponse(
        id=lot.id,
        tenant_id=lot.tenant_id,
        analyzer_serial=lot.analyzer_serial,
        parameter_code=lot.parameter_code,
        control_level=lot.control_level,
        lot_number=lot.lot_number,
        target_mean=lot.target_mean,
        target_sd=lot.target_sd,
        unit=lot.unit,
        is_active=lot.is_active,
        created_at=lot.created_at
    )


@router.get(
    "/{laboratory_id}/qc/lots",
    response_model=List[QCLotResponse],
    summary="List Quality Control lots for an active laboratory"
)
async def list_qc_lots(
    laboratory_id: uuid.UUID,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.VIEW_QC)),
    session: AsyncSession = Depends(get_db)
) -> List[QCLotResponse]:
    stmt = (
        select(QualityControlLot)
        .where(QualityControlLot.tenant_id == laboratory_id)
        .order_by(QualityControlLot.parameter_code.asc())
    )
    res = await session.execute(stmt)
    return list(res.scalars().all())


@router.post(
    "/{laboratory_id}/qc/runs",
    response_model=QCRunResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record daily QC run and evaluate against Westgard Multirules"
)
async def record_qc_run(
    laboratory_id: uuid.UUID,
    data: QCRunCreate,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_QC)),
    session: AsyncSession = Depends(get_db)
) -> QCRunResponse:
    run = await evaluate_qc_run(laboratory_id, data, session)
    await session.commit()
    return run


async def evaluate_qc_run(
    laboratory_id: uuid.UUID, data: QCRunCreate, session: AsyncSession, *, branch_id: uuid.UUID | None = None
) -> QCRunResponse:
    # 1. Fetch QC lot
    lot_stmt = select(QualityControlLot).where(
        QualityControlLot.tenant_id == laboratory_id,
        QualityControlLot.id == data.qc_lot_id,
        QualityControlLot.is_active.is_(True),
    ).with_for_update()
    lot_res = await session.execute(lot_stmt)
    lot = lot_res.scalar_one_or_none()
    if not lot:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quality control lot not found.")

    # 2. Fetch last 15 historical runs for Westgard trend analysis
    hist_stmt = (
        select(QualityControlRun.z_score)
        .where(
            QualityControlRun.tenant_id == laboratory_id,
            QualityControlRun.qc_lot_id == lot.id
        )
        .order_by(QualityControlRun.run_timestamp.desc(), QualityControlRun.id.desc())
        .limit(15)
    )
    if branch_id is not None:
        hist_stmt = hist_stmt.where(text("""
            EXISTS (SELECT FROM booking_sandbox.quality_run_source source
                WHERE source.run=qc_runs.id AND source.lab=qc_runs.tenant_id
                AND source.site=:branch AND source.serial=:serial)
            """).bindparams(branch=branch_id, serial=lot.analyzer_serial))
    hist_res = await session.execute(hist_stmt)
    historical_z_scores = [row[0] for row in reversed(hist_res.all())]

    # 3. Evaluate Westgard Rules
    status_str, violations = WestgardQCEngine.evaluate_rules(
        current_value=data.observed_value,
        mean=lot.target_mean,
        sd=lot.target_sd,
        historical_z_scores=historical_z_scores
    )

    z_score = WestgardQCEngine.calculate_z_score(data.observed_value, lot.target_mean, lot.target_sd)

    # 4. Save QC run
    run = QualityControlRun(
        tenant_id=laboratory_id,
        qc_lot_id=lot.id,
        observed_value=data.observed_value,
        z_score=z_score,
        status=status_str,
        violated_rules=", ".join(violations),
        operator_notes=data.operator_notes
    )
    session.add(run)
    await session.flush()
    return QCRunResponse(
        id=run.id,
        tenant_id=run.tenant_id,
        qc_lot_id=run.qc_lot_id,
        observed_value=run.observed_value,
        z_score=run.z_score,
        status=run.status,
        violated_rules=run.violated_rules,
        operator_notes=run.operator_notes,
        run_timestamp=run.run_timestamp
    )


@router.get(
    "/{laboratory_id}/qc/lots/{qc_lot_id}/runs",
    response_model=List[QCRunResponse],
    summary="Fetch Levey-Jennings historical run data for a specific QC material"
)
async def get_levey_jennings_runs(
    laboratory_id: uuid.UUID,
    qc_lot_id: uuid.UUID,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.VIEW_QC)),
    session: AsyncSession = Depends(get_db)
) -> List[QCRunResponse]:
    stmt = (
        select(QualityControlRun)
        .where(
            QualityControlRun.tenant_id == laboratory_id,
            QualityControlRun.qc_lot_id == qc_lot_id
        )
        .order_by(QualityControlRun.run_timestamp.asc())
    )
    res = await session.execute(stmt)
    return list(res.scalars().all())
