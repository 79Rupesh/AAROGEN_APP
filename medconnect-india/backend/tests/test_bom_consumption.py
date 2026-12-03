import uuid
from datetime import date
import pytest
from app.core.database import AsyncSessionLocal, set_tenant_context
from app.models.laboratory import Laboratory
from app.models.inventory import ReagentItem, ReagentLot
from app.services.bom_consumption import BOMConsumptionService


@pytest.mark.asyncio
async def test_bom_reagent_consumption_fifo():
    uid = uuid.uuid4().hex[:6]

    async with AsyncSessionLocal() as session:
        # Create Laboratory
        lab = Laboratory(name="BOM Test Lab", code=f"BOM-{uid.upper()}", license_number="LIC-BOM", is_active=True)
        session.add(lab)
        await session.flush()
        lab_id = lab.id

        # Set tenant context to satisfy PostgreSQL Row-Level Security
        await set_tenant_context(session, lab_id)

        # Create Reagent Item: Sysmex Cellpack Diluent (Target consumption: 0.030 Liters per CBC)
        diluent = ReagentItem(
            tenant_id=lab_id,
            catalog_number="SYS-DILUENT",
            name="Sysmex Cellpack Diluent",
            department="Hematology",
            unit="Liters",
            minimum_threshold=5.0,
            current_stock=20.0
        )
        session.add(diluent)
        await session.flush()

        # Create 2 Lots for FIFO: Lot 1 (Expires soon, 0.050L), Lot 2 (Expires later, 10.0L)
        lot1 = ReagentLot(
            tenant_id=lab_id,
            reagent_item_id=diluent.id,
            lot_number=f"LOT-DIL-EARLY-{uid}",
            expiry_date=date(2026, 12, 1),
            quantity_received=0.050,
            quantity_remaining=0.050,
            is_active=True
        )
        lot2 = ReagentLot(
            tenant_id=lab_id,
            reagent_item_id=diluent.id,
            lot_number=f"LOT-DIL-LATE-{uid}",
            expiry_date=date(2027, 6, 1),
            quantity_received=10.0,
            quantity_remaining=10.0,
            is_active=True
        )
        session.add_all([lot1, lot2])
        await session.commit()

    # Execute BOM consumption for CBC test
    async with AsyncSessionLocal() as session:
        await set_tenant_context(session, lab_id)
        deductions = await BOMConsumptionService.consume_reagents_for_test(
            session=session,
            tenant_id=lab_id,
            test_code="CBC"
        )
        assert len(deductions) > 0
        diluent_record = next(d for d in deductions if d["catalog_number"] == "SYS-DILUENT")
        assert diluent_record["status"] == "DEDUCTED"
        assert diluent_record["consumed"] == 0.030
        assert diluent_record["current_stock_remaining"] == 19.97

    # Verify Lot 1 quantity was reduced from 0.050 to 0.020 (FIFO applied)
    async with AsyncSessionLocal() as session:
        await set_tenant_context(session, lab_id)
        from sqlalchemy import select
        res = await session.execute(select(ReagentLot).where(ReagentLot.lot_number == f"LOT-DIL-EARLY-{uid}"))
        updated_lot1 = res.scalar_one()
        assert round(float(updated_lot1.quantity_remaining), 3) == 0.020
