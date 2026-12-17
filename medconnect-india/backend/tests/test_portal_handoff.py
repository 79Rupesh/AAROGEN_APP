import uuid
from datetime import datetime, timedelta, timezone
import pytest
from sqlalchemy import select
from app.core.database import AsyncSessionLocal, set_tenant_context
from app.models.diagnostic import TestCatalog as CatalogItem
from app.models.clinical_entry import ClinicalEntry
from app.models.consent import ConsentGrant, ConsentScope, ConsentStatus
from app.models.user import User
from app.models.laboratory import Laboratory
from app.models.patient import GlobalPatient, LabPatientRecord
from session_helpers import issue_test_token


@pytest.mark.asyncio
async def test_clinical_history_requires_explicit_consent_and_independent_verification(
    client,
):
    ref = uuid.uuid4().hex[:10]
    async with AsyncSessionLocal() as db:
        lab = Laboratory(name="Care lab", code=ref, license_number=ref)
        identity = GlobalPatient(full_name="Care patient", blind_index_phone=ref)
        db.add_all([lab, identity])
        await db.flush()
        patient, doctor, reviewer, other = [
            User(
                email=f"{name}-{ref}@example.in", full_name=name, password_hash="unused"
            )
            for name in ["Patient", "Doctor", "Reviewer", "Other"]
        ]
        patient.global_patient_id = identity.id
        from app.core.security import hash_password
        doctor.password_hash = hash_password("TEST-ONLY-Doctor!23")
        doctor.is_doctor = True
        doctor.doctor_nmc_number = ref
        reviewer.is_platform_admin = True
        db.add_all([patient, doctor, reviewer, other])
        await db.flush()
        grant = ConsentGrant(
            global_patient_id=identity.id,
            requesting_doctor_user_id=doctor.id,
            disclosing_tenant_id=lab.id,
            scope=ConsentScope.FULL_HISTORY,
            status=ConsentStatus.PENDING,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=2),
        )
        await set_tenant_context(db, lab.id)
        db.add_all(
            [
                LabPatientRecord(
                    tenant_id=lab.id,
                    global_patient_id=identity.id,
                    lab_mrn=ref,
                    full_name_encrypted="fixture",
                ),
                CatalogItem(
                    tenant_id=lab.id,
                    code="HGB",
                    name="Haemoglobin",
                    department="Haematology",
                    specimen_type="Blood",
                ),
            ]
        )
        db.add(grant)
        await db.commit()

    async def headers(user):
        return {"Authorization": f"Bearer {await issue_test_token(str(user.id))}"}

    patient_h, doctor_h, admin_h, other_h = [
        await headers(u) for u in (patient, doctor, reviewer, other)
    ]
    from session_helpers import activate_test_factor
    await activate_test_factor(client, doctor_h, "TEST-ONLY-Doctor!23")
    queue = "/api/v1/doctors/verification-queue"
    assert (await client.get(queue, headers=doctor_h)).status_code == 403
    profile = next(
        row
        for row in (await client.get(queue, headers=admin_h)).json()
        if row["id"] == str(doctor.id)
    )
    decision = {
        "verified": True,
        "reference": "Test registry record",
        "nmc_number": ref,
        "reviewed_at_version": profile["updated_at"],
    }
    assert (
        await client.post(
            f"/api/v1/doctors/{doctor.id}/verification", json=decision, headers=admin_h
        )
    ).status_code == 200
    url = "/api/v1/doctors/clinical-entries"
    entry = {
        "consent_id": str(grant.id),
        "details": {"kind": "Clinical note", "assessment": "Test observation"},
    }
    assert (await client.post(url, json=entry, headers=doctor_h)).status_code == 403
    assert (
        await client.post(
            f"/api/v1/consent/{grant.id}/approve",
            json={"clinical_access": True},
            headers=patient_h,
        )
    ).status_code == 200
    assert (await client.post(url, json=entry, headers=other_h)).status_code == 403
    assert (await client.post(url, json=entry, headers=doctor_h)).status_code == 201
    order_url = "/api/v1/doctors/test-orders"
    order = {
        "consent_id": str(grant.id),
        "test_codes": ["HGB"],
        "indication": "Follow-up",
    }
    catalog = await client.get(
        f"/api/v1/doctors/consents/{grant.id}/catalog", headers=doctor_h
    )
    assert [row["test_code"] for row in catalog.json()] == ["HGB"]
    assert (
        await client.post(order_url, json=order, headers=other_h)
    ).status_code == 403
    response = await client.post(order_url, json=order, headers=doctor_h)
    assert response.status_code == 201, response.text
    assert (
        response.json()["tenant_id"] == str(lab.id)
        and response.json()["samples"][0]["barcode"]
    )
    samples = "/api/v1/patients/me/test-orders"
    assert (await client.get(samples, headers=patient_h)).json()[0][
        "sample_status"
    ] == "ORDERED"
    assert (await client.get(samples, headers=other_h)).json() == []
    history = "/api/v1/patients/me/medical-history"
    assert (await client.get(history, headers=other_h)).json() == []
    assert (await client.get(history, headers=patient_h)).json()[0]["details"][
        "assessment"
    ] == "Test observation"
    async with AsyncSessionLocal() as db:
        assert (
            await db.scalar(
                select(ClinicalEntry.id).where(ClinicalEntry.consent_id == grant.id)
            )
            is None
        )
    assert (
        await client.post(f"/api/v1/consent/{grant.id}/revoke", headers=patient_h)
    ).status_code == 200
    assert (await client.get(url, headers=doctor_h)).json() == []
    assert (await client.post(url, json=entry, headers=doctor_h)).status_code == 403
    assert (
        await client.post(order_url, json=order, headers=doctor_h)
    ).status_code == 403
    assert len((await client.get(history, headers=patient_h)).json()) == 1


@pytest.mark.asyncio
async def test_cookie_profile_and_role_onboarding(client):
    account = {
        "email": f"staff-{uuid.uuid4().hex}@example.in",
        "full_name": "Staff member",
        "password": "TestPassword123",
        "account_type": "STAFF",
    }
    assert (await client.post("/api/v1/auth/register", json=account)).status_code == 201
    login = await client.post(
        "/api/v1/auth/login",
        json=account,
        headers={"Accept": "application/vnd.aarogen.cookie-session+json"},
    )
    assert login.json() == {"authenticated": True}
    me = (await client.get("/api/v1/auth/me")).json()
    assert (
        me["account_type"] == "STAFF"
        and not me["memberships"]
        and not me["is_platform_admin"]
    )
    url = "/api/v1/patients/me/profile"
    details = {
        "dob": "1994-03-17",
        "gender": None,
        "address": "Test address",
        "emergency_contact": "9876543210",
    }
    assert (await client.put(url, json=details)).status_code == 403
    csrf = {"X-CSRF-Token": client.cookies.get("csrf_token")}
    assert (await client.put(url, json=details, headers=csrf)).json() == details
    response = await client.get(url)
    assert (
        response.json() == details and response.headers["cache-control"] == "no-store"
    )
    async with AsyncSessionLocal() as db:
        stored = await db.scalar(
            select(User.profile_encrypted).where(User.id == uuid.UUID(me["id"]))
        )
        assert "Test address" not in str(stored) and "ciphertext" in stored
    assert (await client.post("/api/v1/auth/refresh", headers=csrf)).json() == {
        "authenticated": True
    }


@pytest.mark.asyncio
async def test_sign_out_other_device_is_scoped_to_owner(client):
    account = {
        "email": f"devices-{uuid.uuid4().hex}@example.in",
        "password": "TestPassword123",
        "full_name": "Test user",
    }
    await client.post("/api/v1/auth/register", json=account)
    tokens = []
    for _ in range(2):
        login = await client.post("/api/v1/auth/login", json=account)
        tokens.append(login.json()["access_token"])
    headers = [{"Authorization": f"Bearer {token}"} for token in tokens]
    sessions = (await client.get("/api/v1/auth/sessions", headers=headers[1])).json()
    assert len(sessions) == 2 and sum(s["current"] for s in sessions) == 1
    other_id = next(s["id"] for s in sessions if not s["current"])
    unrelated = {**account, "email": f"other-{uuid.uuid4().hex}@example.in"}
    await client.post("/api/v1/auth/register", json=unrelated)
    outsider = (await client.post("/api/v1/auth/login", json=unrelated)).json()[
        "access_token"
    ]
    url = f"/api/v1/auth/sessions/{other_id}"
    assert (
        await client.delete(url, headers={"Authorization": f"Bearer {outsider}"})
    ).status_code == 404
    assert (await client.delete(url, headers=headers[1])).status_code == 204
    assert (await client.get("/api/v1/auth/me", headers=headers[0])).status_code == 401
    history = await client.get("/api/v1/auth/login-history", headers=headers[1])
    assert [r["event_type"] for r in history.json()] == [
        "LOGIN_SUCCESS",
        "LOGIN_SUCCESS",
    ]
