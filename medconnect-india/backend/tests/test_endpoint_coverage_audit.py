import uuid
from datetime import datetime, timedelta, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy import select, text

from app.core.database import AsyncSessionLocal
from session_helpers import issue_test_token
from app.core.security import hash_password, generate_secure_token, hash_token
from app.models.user import User
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole


@pytest.mark.asyncio
async def test_password_reset_confirm_flow(client: AsyncClient, reset_outbox):
    email = f"pwreset_{uuid.uuid4().hex[:8]}@example.in"
    reg = await client.post("/api/v1/auth/register", json={
        "email": email,
        "password": "OldStrongPassword123!",
        "full_name": "Reset Tester",
    })
    assert reg.status_code == 201

    req = await client.post("/api/v1/auth/password-reset/request", json={"email": email})
    assert req.status_code == 200
    assert "reset_token" not in req.json()  # Token must never be exposed in API response

    recipient, raw_token = reset_outbox[-1]
    assert recipient == email

    # Invalid token rejected
    bad = await client.post("/api/v1/auth/password-reset/confirm", json={
        "token": "invalid-token-1234567890",
        "new_password": "NewStrongPassword123!",
    })
    assert bad.status_code == 400

    # Valid token succeeds
    ok = await client.post("/api/v1/auth/password-reset/confirm", json={
        "token": raw_token,
        "new_password": "NewStrongPassword123!",
    })
    assert ok.status_code == 200

    # Token reuse rejected
    reuse = await client.post("/api/v1/auth/password-reset/confirm", json={
        "token": raw_token,
        "new_password": "AnotherPassword123!",
    })
    assert reuse.status_code == 400

    # New password works for login
    login_ok = await client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "NewStrongPassword123!",
    })
    assert login_ok.status_code == 200


@pytest.mark.asyncio
async def test_doctor_me_laboratories_and_notifications(client: AsyncClient):
    # Unauthenticated rejected
    assert (await client.get("/api/v1/doctors/me")).status_code == 401
    assert (await client.get("/api/v1/doctors/laboratories")).status_code == 401
    assert (await client.get("/api/v1/doctors/notifications")).status_code == 401

    async with AsyncSessionLocal() as session:
        user = User(
            email=f"doc_audit_{uuid.uuid4().hex[:8]}@example.in",
            password_hash=hash_password("DocPass123!"),
            full_name="Dr. Audit Tester",
            is_active=True,
        )
        session.add(user)
        await session.commit()
        token = await issue_test_token(subject=str(user.id))

    headers = {"Authorization": f"Bearer {token}"}

    # Non-doctor returns 200 with is_doctor=False
    pre_me = await client.get("/api/v1/doctors/me", headers=headers)
    assert pre_me.status_code == 200
    assert pre_me.json()["is_doctor"] is False

    # Enroll doctor profile
    enroll = await client.post("/api/v1/doctors/profile/enroll", headers=headers, json={
        "nmc_number": f"NMC-{uuid.uuid4().hex[:6].upper()}",
        "specialization": "Pathology",
        "clinic_name": "Audit Clinic",
    })
    assert enroll.status_code == 200

    from session_helpers import activate_test_factor
    await activate_test_factor(client, headers, "DocPass123!")
    # Enrollment and MFA do not constitute independent clinical verification.
    # AUTH-004 also exercises this test on the historical pre-admin schema.
    async with AsyncSessionLocal() as db:
        review_required = await db.scalar(text(
            "SELECT to_regclass('public.admin_doctor_verifications') IS NOT NULL"))
    if review_required:
        for endpoint in ("me", "laboratories", "notifications"):
            assert (await client.get("/api/v1/doctors/" + endpoint, headers=headers)).status_code == 403
        await _review_enrolled_doctor(client, user.id, headers)
    me_res = await client.get("/api/v1/doctors/me", headers=headers)
    assert me_res.status_code == 200
    assert me_res.json()["is_doctor"] is True
    if review_required:
        assert me_res.json()["is_doctor_verified"] is True

    labs_res = await client.get("/api/v1/doctors/laboratories", headers=headers)
    assert labs_res.status_code == 200
    assert isinstance(labs_res.json(), list)

    notif_res = await client.get("/api/v1/doctors/notifications", headers=headers)
    assert notif_res.status_code == 200
    assert isinstance(notif_res.json(), list)


async def _review_enrolled_doctor(client, doctor_id, applicant):
    """TEST ONLY. Use the real MFA-protected application and decision endpoints."""
    from app.core.config import settings
    from session_helpers import activate_test_factor
    assert settings.ENVIRONMENT == "testing"
    password = uuid.uuid4().hex + "Qa!"
    async with AsyncSessionLocal() as db, db.begin():
        grantor, reviewer = [
            User(email=f"{uuid.uuid4().hex}@example.com", is_platform_admin=True,
                 full_name="TEST ONLY " + role, password_hash=hash_password(password))
            for role in ("grantor", "independent reviewer")
        ]
        db.add_all([grantor, reviewer])
        await db.flush()
        reviewer_id = reviewer.id
        await db.execute(text("""
            INSERT INTO admin_role_grants (user_id, capability, granted_by, reason)
            VALUES (:reviewer, 'DOCTOR_VERIFICATION', :grantor, 'TEST ONLY independent review')
        """), {"reviewer": reviewer_id, "grantor": grantor.id})
    auth = {"Authorization": "Bearer " + await issue_test_token(str(reviewer_id))}
    await activate_test_factor(client, auth, password)
    route = "/api/v1/admin/doctors/applications"
    submitted = await client.post(route, headers=applicant, json={
        "doctor_user_id": str(doctor_id), "nmc_registration_ref": "TEST ONLY registration",
        "qualification_ref": "TEST ONLY qualification", "evidence_ref": "TEST ONLY evidence",
    })
    assert submitted.status_code == 200
    decision = route + "/" + submitted.json()["id"] + "/decide"
    body = {"action": "VERIFIED", "decision_note": "TEST ONLY independent review",
            "review_due": (datetime.now(timezone.utc) + timedelta(hours=4)).isoformat()}
    assert (await client.post(decision, headers=applicant, json=body)).status_code == 403
    approved = await client.post(decision, headers=auth, json=body)
    assert approved.status_code == 200 and approved.json()["status"] == "VERIFIED"


@pytest.mark.asyncio
async def test_member_update_patient_get_and_resource_get(client: AsyncClient):
    async with AsyncSessionLocal() as session:
        lab_a = Laboratory(
            name="Audit Lab A",
            code=f"AUD-A-{uuid.uuid4().hex[:6].upper()}",
            license_number="LIC-AUD-A",
            is_active=True,
        )
        lab_b = Laboratory(
            name="Audit Lab B",
            code=f"AUD-B-{uuid.uuid4().hex[:6].upper()}",
            license_number="LIC-AUD-B",
            is_active=True,
        )
        admin_a = User(
            email=f"admin_a_{uuid.uuid4().hex[:6]}@example.in",
            password_hash=hash_password("AdminPass123!"),
            full_name="Lab A Admin",
            is_active=True,
        )
        staff_a = User(
            email=f"staff_a_{uuid.uuid4().hex[:6]}@example.in",
            password_hash=hash_password("StaffPass123!"),
            full_name="Lab A Tech",
            is_active=True,
        )
        session.add_all([lab_a, lab_b, admin_a, staff_a])
        await session.flush()

        session.add_all([
            LaboratoryMembership(user_id=admin_a.id, laboratory_id=lab_a.id, role=LaboratoryRole.LAB_ADMIN, is_active=True),
            LaboratoryMembership(user_id=staff_a.id, laboratory_id=lab_a.id, role=LaboratoryRole.TECHNICIAN, is_active=True),
        ])
        await session.commit()

        admin_token = await issue_test_token(subject=str(admin_a.id), claims={"laboratory_id": str(lab_a.id)})
        staff_token = await issue_test_token(subject=str(staff_a.id), claims={"laboratory_id": str(lab_a.id)})

    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    staff_headers = {"Authorization": f"Bearer {staff_token}"}

    # 1. PATCH member: non-admin forbidden, admin succeeds
    deny_patch = await client.patch(
        f"/api/v1/laboratories/{lab_a.id}/members/{staff_a.id}",
        headers=staff_headers,
        json={"role": "PATHOLOGIST"},
    )
    assert deny_patch.status_code == 403

    ok_patch = await client.patch(
        f"/api/v1/laboratories/{lab_a.id}/members/{staff_a.id}",
        headers=admin_headers,
        json={"role": "PATHOLOGIST", "is_active": True},
    )
    assert ok_patch.status_code == 200
    assert ok_patch.json()["role"] == "PATHOLOGIST"

    # 2. Patient create + GET /{lab_id}/patients/{patient_id}
    pat_create = await client.post(
        f"/api/v1/laboratories/{lab_a.id}/patients",
        headers=admin_headers,
        json={
            "full_name": "Audit Patient",
            "phone_number": "+919876543210",
            "gender": "M",
            "age": 32,
        },
    )
    assert pat_create.status_code == 201
    patient_id = pat_create.json()["id"]

    pat_get = await client.get(
        f"/api/v1/laboratories/{lab_a.id}/patients/{patient_id}",
        headers=admin_headers,
    )
    assert pat_get.status_code == 200
    assert pat_get.json()["id"] == patient_id

    # Cross-tenant access blocked
    assert (await client.get(f"/api/v1/laboratories/{lab_b.id}/patients/{patient_id}", headers=admin_headers)).status_code == 403

    # 3. Resource create + GET /{lab_id}/resources/{resource_id}
    res_create = await client.post(
        f"/api/v1/laboratories/{lab_a.id}/resources",
        headers=admin_headers,
        json={"name": "Audit Centrifuge", "resource_type": "EQUIPMENT", "data": {"rpm": 4000}},
    )
    assert res_create.status_code == 201
    resource_id = res_create.json()["id"]

    res_get = await client.get(
        f"/api/v1/laboratories/{lab_a.id}/resources/{resource_id}",
        headers=admin_headers,
    )
    assert res_get.status_code == 200
    assert res_get.json()["id"] == resource_id

    # Nonexistent resource -> 404
    assert (await client.get(f"/api/v1/laboratories/{lab_a.id}/resources/{uuid.uuid4()}", headers=admin_headers)).status_code == 404
