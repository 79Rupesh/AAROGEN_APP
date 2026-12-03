import uuid
from typing import List, Dict, Any, Optional
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.inventory import ReagentItem, ReagentLot


# Standard Laboratory Test Bill of Materials (BOM)
TEST_BOM_RECIPES: Dict[str, List[Dict[str, Any]]] = {
    "CBC": [
        {"catalog_number": "SYS-DILUENT", "name": "Sysmex Cellpack Diluent", "quantity": 0.030, "unit": "Liters"},
        {"catalog_number": "SYS-LYSE", "name": "Stromatolyser Lyse", "quantity": 0.001, "unit": "Liters"},
        {"catalog_number": "SYS-CLEAN", "name": "Cellclean Solution", "quantity": 0.0005, "unit": "Liters"},
    ],
    "GLU": [
        {"catalog_number": "ROCHE-GLU-R1", "name": "Glucose HK Gen.3 Reagent", "quantity": 0.001, "unit": "Liters"},
    ],
    "LIPID": [
        {"catalog_number": "ROCHE-CHOL-R1", "name": "Cholesterol Gen.2 Reagent", "quantity": 0.001, "unit": "Liters"},
        {"catalog_number": "ROCHE-TRIG-R1", "name": "Triglycerides Reagent", "quantity": 0.001, "unit": "Liters"},
        {"catalog_number": "ROCHE-HDL-R1", "name": "HDL-Cholesterol 4th Gen", "quantity": 0.001, "unit": "Liters"},
    ],
    "KFT": [
        {"catalog_number": "ROCHE-CREAT-R1", "name": "Creatinine Jaffé Gen.2", "quantity": 0.001, "unit": "Liters"},
        {"catalog_number": "ROCHE-UREA-R1", "name": "Urea / BUN Reagent", "quantity": 0.001, "unit": "Liters"},
    ]
}


class BOMConsumptionService:
    """Automated Laboratory Reagent Bill-of-Materials Deduction Engine (FIFO by Expiry)."""

    @classmethod
    async def consume_reagents_for_test(
        cls,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        test_code: str
    ) -> List[Dict[str, Any]]:
        """Deducts reagents per test recipe using FIFO on active lots."""
        normalized_code = test_code.upper().strip()
        recipe = TEST_BOM_RECIPES.get(normalized_code, [])
        if not recipe:
            return []

        deduction_log = []

        for ingredient in recipe:
            cat_num = ingredient["catalog_number"]
            required_qty = ingredient["quantity"]

            # 1. Fetch reagent item
            item_stmt = select(ReagentItem).where(
                ReagentItem.tenant_id == tenant_id,
                ReagentItem.catalog_number == cat_num
            )
            item_res = await session.execute(item_stmt)
            item = item_res.scalar_one_or_none()

            if not item:
                # Reagent not cataloged in this lab, record note
                deduction_log.append({
                    "catalog_number": cat_num,
                    "consumed": 0.0,
                    "status": "NOT_CATALOGED_IN_TENANT"
                })
                continue

            # 2. Fetch active lots FIFO by earliest expiry
            lot_stmt = (
                select(ReagentLot)
                .where(
                    ReagentLot.tenant_id == tenant_id,
                    ReagentLot.reagent_item_id == item.id,
                    ReagentLot.is_active.is_(True),
                    ReagentLot.quantity_remaining > 0
                )
                .order_by(ReagentLot.expiry_date.asc())
            )
            lot_res = await session.execute(lot_stmt)
            lots = lot_res.scalars().all()

            qty_to_deduct = float(required_qty)
            for lot in lots:
                if qty_to_deduct <= 0:
                    break
                lot_remaining = float(lot.quantity_remaining)
                deduct = min(lot_remaining, qty_to_deduct)
                lot.quantity_remaining = lot_remaining - deduct
                qty_to_deduct -= deduct

            actual_deducted = float(required_qty) - qty_to_deduct
            item.current_stock = max(0.0, float(item.current_stock) - actual_deducted)

            deduction_log.append({
                "catalog_number": cat_num,
                "reagent_name": item.name,
                "consumed": round(actual_deducted, 4),
                "current_stock_remaining": round(item.current_stock, 4),
                "is_low_stock": item.current_stock <= item.minimum_threshold,
                "status": "DEDUCTED" if qty_to_deduct == 0 else "PARTIAL_STOCKOUT"
            })

        await session.commit()
        return deduction_log
