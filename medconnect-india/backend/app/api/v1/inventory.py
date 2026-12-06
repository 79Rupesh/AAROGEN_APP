import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.api.deps import TenantSecurityDependency, Permission, TenantContext
from app.models.inventory import ReagentItem, ReagentLot
from app.schemas.inventory import (
    ReagentItemCreate,
    ReagentItemResponse,
    ReagentLotAdd,
    ReagentLotResponse,
    ReagentConsumeRequest,
)

router = APIRouter()


@router.post(
    "/{laboratory_id}/reagents",
    response_model=ReagentItemResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a reagent to the laboratory catalog (Protected by RLS)"
)
async def create_reagent(
    laboratory_id: uuid.UUID,
    data: ReagentItemCreate,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_INVENTORY)),
    session: AsyncSession = Depends(get_db)
) -> ReagentItemResponse:
    item = ReagentItem(
        tenant_id=laboratory_id,
        catalog_number=data.catalog_number.upper().strip(),
        name=data.name.strip(),
        department=data.department.strip(),
        unit=data.unit.strip(),
        minimum_threshold=data.minimum_threshold,
        current_stock=0.0
    )
    session.add(item)
    await session.commit()
    return ReagentItemResponse(
        id=item.id,
        tenant_id=item.tenant_id,
        catalog_number=item.catalog_number,
        name=item.name,
        department=item.department,
        unit=item.unit,
        minimum_threshold=item.minimum_threshold,
        current_stock=item.current_stock,
        is_low_stock=True,
        lots=[],
    )


@router.get(
    "/{laboratory_id}/reagents",
    response_model=List[ReagentItemResponse],
    summary="List laboratory reagents with stock levels & low-stock alerts (Protected by RLS)"
)
async def list_reagents(
    laboratory_id: uuid.UUID,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_INVENTORY)),
    session: AsyncSession = Depends(get_db)
) -> List[ReagentItemResponse]:
    stmt = select(ReagentItem).options(selectinload(ReagentItem.lots)).order_by(ReagentItem.name)
    res = await session.execute(stmt)
    items = res.scalars().all()

    response_items = []
    for item in items:
        resp = ReagentItemResponse.model_validate(item)
        resp.is_low_stock = item.current_stock <= item.minimum_threshold
        response_items.append(resp)
    return response_items


@router.post(
    "/{laboratory_id}/reagents/{reagent_id}/lots",
    response_model=ReagentLotResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Receive a new reagent lot/batch into inventory"
)
async def add_reagent_lot(
    laboratory_id: uuid.UUID,
    reagent_id: uuid.UUID,
    data: ReagentLotAdd,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_INVENTORY)),
    session: AsyncSession = Depends(get_db)
) -> ReagentLotResponse:
    # 1. Fetch reagent
    r_stmt = select(ReagentItem).where(ReagentItem.id == reagent_id).with_for_update()
    r_res = await session.execute(r_stmt)
    reagent = r_res.scalar_one_or_none()
    if not reagent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reagent item not found")

    lot = ReagentLot(
        tenant_id=laboratory_id,
        reagent_item_id=reagent.id,
        lot_number=data.lot_number.upper().strip(),
        expiry_date=data.expiry_date,
        quantity_received=data.quantity_received,
        quantity_remaining=data.quantity_received,
        is_active=True
    )
    session.add(lot)

    # 2. Update parent reagent total stock
    reagent.current_stock = float(reagent.current_stock) + float(data.quantity_received)
    await session.commit()
    return lot


@router.post(
    "/{laboratory_id}/reagents/consume",
    summary="Log reagent consumption from test runs"
)
async def consume_reagent(
    laboratory_id: uuid.UUID,
    data: ReagentConsumeRequest,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.ENTER_RESULT)),
    session: AsyncSession = Depends(get_db)
):
    lot_stmt = select(ReagentLot).where(ReagentLot.id == data.lot_id, ReagentLot.reagent_item_id == data.reagent_item_id).with_for_update()
    lot_res = await session.execute(lot_stmt)
    lot = lot_res.scalar_one_or_none()
    if not lot:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lot not found")

    if float(lot.quantity_remaining) < data.quantity_used:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Insufficient stock in this lot")

    lot.quantity_remaining = float(lot.quantity_remaining) - data.quantity_used

    # Update item total
    await session.execute(
        update(ReagentItem)
        .where(ReagentItem.id == data.reagent_item_id)
        .values(current_stock=ReagentItem.current_stock - data.quantity_used)
    )
    await session.commit()
    return {"message": "Reagent consumed successfully", "remaining_lot_stock": float(lot.quantity_remaining)}
