import asyncio
import uuid
from decimal import Decimal

import pytest

from app.core.database import AsyncSessionLocal, set_tenant_context
from app.models.diagnostic import TestCatalog as Catalog
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.patient import GlobalPatient
from app.models.user import User
from session_helpers import issue_test_token


@pytest.mark.asyncio
async def test_patient_booking_and_invoice_collection(client):
    ref = uuid.uuid4().hex[:10]
    async with AsyncSessionLocal() as db:
        lab = Laboratory(name="Finance lab", code=ref, license_number=ref)
        other_lab = Laboratory(
            name="Other lab", code="X" + ref, license_number="X" + ref
        )
        patient = GlobalPatient(full_name="Booking Patient", blind_index_phone=ref)
        db.add_all([lab, other_lab, patient])
        await db.flush()
        users = [
            User(email=f"{k}-{ref}@example.in", full_name=k, password_hash="unused")
            for k in ("patient", "reception", "other")
        ]
        users[0].global_patient_id = patient.id
        db.add_all(users)
        await db.flush()
        db.add(
            LaboratoryMembership(
                user_id=users[1].id,
                laboratory_id=lab.id,
                role=LaboratoryRole.RECEPTIONIST,
            )
        )
        admin = User(
            email=f"admin-{ref}@example.in", full_name="Admin", password_hash="unused"
        )
        db.add(admin)
        await db.flush()
        db.add(
            LaboratoryMembership(
                user_id=admin.id, laboratory_id=lab.id, role=LaboratoryRole.LAB_ADMIN
            )
        )
        await set_tenant_context(db, lab.id)
        db.add(
            Catalog(
                tenant_id=lab.id,
                code="CBC",
                name="Test",
                department="Haem",
                specimen_type="Blood",
                price=Decimal("150.50"),
            )
        )
        await db.commit()
    admin_h = {"Authorization": f"Bearer {await issue_test_token(str(admin.id))}"}
    patient_h, staff_h, other_h = [
        {"Authorization": f"Bearer {await issue_test_token(str(u.id))}"} for u in users
    ]
    booking = f"/api/v1/patients/me/booking/{lab.id}"
    payload = {"request_id": str(uuid.uuid4()), "test_codes": ["CBC"]}
    assert (await client.get(booking, headers=patient_h)).json()[0]["code"] == "CBC"
    booked = await client.post(booking, json=payload, headers=patient_h)
    assert booked.status_code == 200, booked.text
    assert (
        await client.post(booking, json=payload, headers=patient_h)
    ).json() == booked.json()
    base = f"/api/v1/laboratories/{lab.id}/billing"
    assert (await client.get(base, headers=patient_h)).status_code == 403
    assert (
        await client.get(
            f"/api/v1/laboratories/{other_lab.id}/billing", headers=staff_h
        )
    ).status_code == 403
    unbilled = (await client.get(base, headers=staff_h)).json()["unbilled"]
    assert len(unbilled) == 1
    order = {"order_id": unbilled[0]["id"], "discount": "10.50", "tax": "5.00"}
    response = await client.post(base + "/invoices", headers=staff_h, json=order)
    assert response.status_code == 200, response.text
    invoice = response.json()["id"]
    assert (await client.post(base + "/invoices", headers=staff_h, json=order)).json()[
        "id"
    ] == invoice
    pay = base + "/invoices/" + invoice + "/payments"
    payment = {"amount": "100", "mode": "UPI", "request_id": str(uuid.uuid4())}
    responses = await asyncio.gather(
        *(client.post(pay, headers=staff_h, json=payment) for _ in range(2))
    )
    assert all(r.status_code == 200 for r in responses), [r.text for r in responses]
    assert responses[0].json() == responses[1].json()
    assert (
        await client.post(
            pay, headers=staff_h, json={**payment, "request_id": str(uuid.uuid4())}
        )
    ).status_code == 422
    bills = "/api/v1/patients/me/bills"
    own = (await client.get(bills, headers=patient_h)).json()
    assert len(own) == 1 and float(own[0]["due"]) == 45 and len(own[0]["receipts"]) == 1
    assert (await client.get(bills, headers=other_h)).json() == []
    expense = {
        "request_id": str(uuid.uuid4()),
        "amount": "40.25",
        "description": "Courier",
        "spent_on": "2026-01-15",
    }
    assert (
        await client.post(base + "/expenses", json=expense, headers=staff_h)
    ).status_code == 403
    assert (
        await client.post(base + "/expenses", json=expense, headers=admin_h)
    ).status_code == 200
    assert (
        await client.post(base + "/expenses", json=expense, headers=admin_h)
    ).status_code == 200
    assert (
        len(
            (
                await client.get(base + "/expenses?day=2026-01-15", headers=admin_h)
            ).json()
        )
        == 1
    )
    catalog_url = f"/api/v1/laboratories/{lab.id}/catalog"
    second = await client.post(
        catalog_url,
        headers=admin_h,
        json={
            "code": "TC2",
            "name": "Second test",
            "department": "Haem",
            "specimen_type": "Blood",
            "price": 10,
        },
    )
    assert second.status_code == 201, second.text
    profile = {
        "code": "PACK",
        "name": "Two tests",
        "department": "Haem",
        "price": "125",
        "tests": ["CBC", "TC2"],
    }
    created = await client.post(
        catalog_url + "/profiles", headers=admin_h, json=profile
    )
    assert created.status_code == 201, created.text
    assert (
        await client.patch(
            catalog_url + "/" + created.json()["id"],
            headers=admin_h,
            json={"price": "120.50", "department": "Profiles"},
        )
    ).status_code == 200
    assert (
        await client.post(
            booking,
            json={"request_id": str(uuid.uuid4()), "test_codes": ["PACK"]},
            headers=patient_h,
        )
    ).status_code == 200
    new_order = (await client.get(base, headers=staff_h)).json()["unbilled"][0]
    assert new_order["booked_items"][0]["price"] == "120.50"
    assert (
        len(
            (
                await client.get("/api/v1/patients/me/test-orders", headers=patient_h)
            ).json()
        )
        == 3
    )
    cancelled = await client.post(
        base + "/invoices", headers=staff_h, json={"order_id": new_order["id"]}
    )
    cancelled_id = cancelled.json()["id"]
    cancel_url = base + "/invoices/" + cancelled_id + "/cancel"
    assert (
        await client.post(
            cancel_url, headers=staff_h, json={"reason": "Booking cancelled"}
        )
    ).status_code == 403
    assert (
        await client.post(
            cancel_url, headers=admin_h, json={"reason": "Booking cancelled"}
        )
    ).status_code == 200
    assert (
        await client.post(
            base + "/invoices/" + cancelled_id + "/payments",
            headers=staff_h,
            json=payment,
        )
    ).status_code == 422
    assert (
        await client.post(
            base + "/invoices/" + invoice + "/cancel",
            headers=admin_h,
            json={"reason": "Ref requested"},
        )
    ).status_code == 409
