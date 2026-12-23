import asyncio
import uuid
from datetime import date
import pytest
from httpx import AsyncClient
from app.core.database import AsyncSessionLocal
from app.models.user import User
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.patient import GlobalPatient, LabPatientRecord
from app.models.consent import ConsentStatus
from session_helpers import issue_test_token
from app.core.security import hash_password


@pytest.mark.asyncio
async def test_inventory_and_consent_workflows(client: AsyncClient):
    uid = uuid.uuid4().hex[:6]

    # Setup Lab A, Lab B, User
    async with AsyncSessionLocal() as session:
        lab_a = Laboratory(name="Inventory Lab A", code=f"INV-A-{uid.upper()}", license_number="LIC-INV-01", is_active=True)
        lab_b = Laboratory(name="Hospital Lab B", code=f"HOSP-B-{uid.upper()}", license_number="LIC-HOSP-02", is_active=True)
        gp = GlobalPatient(blind_index_phone=f"phone_hash_{uid}")
        session.add_all([lab_a, lab_b, gp])
        await session.flush()

        user = User(email=f"manager_{uid}@lab-a.in", password_hash=hash_password("Pass123!"), full_name="Pathologist", is_active=True)
        administrator = User(email=f"admin_{uid}@lab-a.in", password_hash=hash_password("Pass123!"), full_name="Inventory Administrator", is_active=True)
        technician = User(email=f"tech_{uid}@lab-a.in", password_hash=hash_password("Pass123!"), full_name="Laboratory Technician", is_active=True)
        session.add_all([user, administrator, technician])
        await session.flush()

        session.add(LaboratoryMembership(laboratory_id=lab_a.id, user_id=user.id, role=LaboratoryRole.PATHOLOGIST))
        session.add(LaboratoryMembership(laboratory_id=lab_a.id, user_id=administrator.id, role=LaboratoryRole.LAB_ADMIN))
        session.add(LaboratoryMembership(laboratory_id=lab_a.id, user_id=technician.id, role=LaboratoryRole.TECHNICIAN))
        from app.core.database import set_tenant_context
        await set_tenant_context(session, lab_a.id)
        session.add(LabPatientRecord(tenant_id=lab_a.id, global_patient_id=gp.id, lab_mrn=f"MRN-INV-{uid}", full_name_encrypted="enc:nonce", is_active=True))
        await session.commit()
        lab_a_id = str(lab_a.id)
        lab_b_id = str(lab_b.id)
        gp_id = str(gp.id)
        user_id = str(user.id)
        administrator_id = str(administrator.id)
        technician_id = str(technician.id)

    pathologist_headers = {"Authorization": f"Bearer {await issue_test_token(subject=user_id, claims={'laboratory_id': lab_a_id})}"}
    administrator_headers = {"Authorization": f"Bearer {await issue_test_token(subject=administrator_id, claims={'laboratory_id': lab_a_id})}"}
    technician_headers = {"Authorization": f"Bearer {await issue_test_token(subject=technician_id, claims={'laboratory_id': lab_a_id})}"}

    # 1. Add Reagent Item
    reagent_res = await client.post(
        f"/api/v1/laboratories/{lab_a_id}/reagents",
        headers=administrator_headers,
        json={
            "catalog_number": "SYS-CELLPACK-01",
            "name": "Cellpack DCL Diluent",
            "department": "Hematology",
            "unit": "Liters",
            "minimum_threshold": 20.0
        }
    )
    assert reagent_res.status_code == 201, reagent_res.text
    reagent = reagent_res.json()
    reagent_id = reagent["id"]

    # 2. Add Reagent Lot/Batch
    lot_res = await client.post(
        f"/api/v1/laboratories/{lab_a_id}/reagents/{reagent_id}/lots",
        headers=administrator_headers,
        json={
            "lot_number": "LOT-2026-99",
            "expiry_date": "2027-12-31",
            "quantity_received": 100.0
        }
    )
    assert lot_res.status_code == 201, lot_res.text
    lot = lot_res.json()
    lot_id = lot["id"]

    # 3. Check Inventory List
    list_res = await client.get(f"/api/v1/laboratories/{lab_a_id}/reagents", headers=administrator_headers)
    assert list_res.status_code == 200
    items = list_res.json()
    assert any(i["catalog_number"] == "SYS-CELLPACK-01" and i["current_stock"] == 100.0 for i in items)

    # 4. Consume Reagent
    consume_res = await client.post(
        f"/api/v1/laboratories/{lab_a_id}/reagents/consume",
        headers=technician_headers,
        json={
            "reagent_item_id": reagent_id,
            "lot_id": lot_id,
            "quantity_used": 15.0
        }
    )
    assert consume_res.status_code == 200
    assert consume_res.json()["remaining_lot_stock"] == 85.0

    # Two independent transactions must never spend the same lot twice.
    attempts = await asyncio.gather(*(
        client.post(
            f"/api/v1/laboratories/{lab_a_id}/reagents/consume",
            headers=technician_headers,
            json={"reagent_item_id": reagent_id, "lot_id": lot_id, "quantity_used": 80.0},
        )
        for _ in range(2)
    ))
    assert sorted(response.status_code for response in attempts) == [200, 400]
    for response in attempts:
        if response.status_code == 200:
            assert response.json()["remaining_lot_stock"] == 5.0
        else:
            assert response.json()["detail"] == "Insufficient stock in this lot"
    stock = await client.get(f"/api/v1/laboratories/{lab_a_id}/reagents", headers=administrator_headers)
    assert stock.status_code == 200
    assert [i["current_stock"] for i in stock.json() if i["catalog_number"] == "SYS-CELLPACK-01"] == [5.0]

    # 5. Create Cross-Laboratory Consent Grant
    consent_res = await client.post(
        "/api/v1/consent",
        headers=administrator_headers,
        json={
            "global_patient_id": gp_id,
            "requesting_tenant_id": lab_b_id,
            "scope": "FULL_HISTORY",
            "duration_hours": 24,
            "re_encrypted_key_capsule": {"capsule": "mock_encrypted_dek_capsule"}
        }
    )
    assert consent_res.status_code == 201, consent_res.text
    consent_data = consent_res.json()
    assert consent_data["status"] == "PENDING"
    consent_id = consent_data["id"]

    # 6. Revoke Consent Grant
    revoke_res = await client.post(f"/api/v1/consent/{consent_id}/revoke", headers=administrator_headers)
    assert revoke_res.status_code == 200

    # 7. Emergency Break-Glass Request (disabled by default without live NMC/HPR registry)
    bg_res = await client.post(
        "/api/v1/consent/break-glass",
        headers=pathologist_headers,
        json={
            "global_patient_id": gp_id,
            "nmc_registration_number": "NMC-2026-MUMB-4412",
            "emergency_justification": "Patient unconscious in trauma ICU following accident",
            "duration_hours": 4
        }
    )
    assert bg_res.status_code == 503
