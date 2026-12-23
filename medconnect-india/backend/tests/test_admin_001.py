"""ADMIN-001: Central Platform Administration Security, MFA, Verification, Support, Privacy & Audit E2E Tests."""

from __future__ import annotations

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.models.audit import AuditEvent
from app.models.laboratory import Laboratory
from app.models.user import User
from session_helpers import issue_test_token


async def _setup_admin_fixture():
    async with AsyncSessionLocal() as db:
        async with db.begin():
            granter = User(
                email=f"adm_granter_{uuid.uuid4().hex[:8]}@example.in",
                password_hash=hash_password("AdminPass123!"),
                full_name="Root Provisioner",
                is_active=True,
                is_platform_admin=True,
            )
            admin_user = User(
                email=f"adm_op_{uuid.uuid4().hex[:8]}@example.in",
                password_hash=hash_password("AdminPass123!"),
                full_name="Platform Reviewer",
                is_active=True,
                is_platform_admin=True,
            )
            patient_user = User(
                email=f"adm_pat_{uuid.uuid4().hex[:8]}@example.in",
                password_hash=hash_password("Pass123!"),
                full_name="Ordinary Patient",
                is_active=True,
                is_platform_admin=False,
            )
            doctor_user = User(
                email=f"adm_doc_{uuid.uuid4().hex[:8]}@example.in",
                password_hash=hash_password("Pass123!"),
                full_name="Doctor Applicant",
                is_doctor=True,
                is_doctor_verified=False,
                is_active=True,
                is_platform_admin=False,
            )
            lab = Laboratory(
                name="=FormulaLab",
                code=f"ADM{uuid.uuid4().hex[:5]}",
                license_number=f"LIC-ADM-{uuid.uuid4().hex[:6]}",
                is_active=False,
            )
            db.add_all([granter, admin_user, patient_user, doctor_user, lab])
            await db.flush()

            # Enable TOTP MFA factor for admin_user
            await db.execute(
                text(
                    """
                    INSERT INTO user_mfa_factors (user_id, secret_encrypted, is_enabled)
                    VALUES (:uid, 'TEST_ONLY_ENCRYPTED_SECRET', true)
                    """
                ),
                {"uid": admin_user.id},
            )
            for cap in (
                "PLATFORM_OVERVIEW",
                "LAB_VERIFICATION",
                "DOCTOR_VERIFICATION",
                "USER_MANAGEMENT",
                "FINANCE_OVERSIGHT",
                "SUPPORT_OPERATIONS",
                "PRIVACY_GOVERNANCE",
                "SECURITY_OPERATIONS",
                "AUDIT_REVIEW",
                "SYSTEM_HEALTH",
            ):
                await db.execute(
                    text(
                        """
                        INSERT INTO admin_role_grants (user_id, capability, granted_by, reason)
                        VALUES (:uid, :cap, :granter, 'ADMIN-001 test provisioning')
                        """
                    ),
                    {"uid": admin_user.id, "cap": cap, "granter": granter.id},
                )

        admin_no_mfa = await issue_test_token(subject=str(admin_user.id))
        admin_with_mfa = await issue_test_token(subject=str(admin_user.id))
        # Decode session_id from user_sessions for admin_with_mfa and record MFA_VERIFIED audit event
        async with AsyncSessionLocal() as db:
            async with db.begin():
                sid = await db.scalar(
                    text(
                        "SELECT id FROM user_sessions WHERE user_id = :uid ORDER BY created_at DESC LIMIT 1"
                    ),
                    {"uid": admin_user.id},
                )
                db.add(
                    AuditEvent(
                        event_type="MFA_VERIFIED",
                        user_id=admin_user.id,
                        details={"session_id": str(sid)},
                    )
                )

        pat_tok = await issue_test_token(subject=str(patient_user.id))
        doc_tok = await issue_test_token(subject=str(doctor_user.id))
        granter_tok = await issue_test_token(subject=str(granter.id))
        return {
            "admin_no_mfa": admin_no_mfa,
            "admin_mfa": admin_with_mfa,
            "patient": pat_tok,
            "doctor": doc_tok,
            "granter": granter_tok,
            "patient_id": patient_user.id,
            "doctor_id": doctor_user.id,
            "lab_id": lab.id,
            "admin_id": admin_user.id,
        }


@pytest.mark.asyncio
async def test_admin_001_mfa_isolation_verification_support_privacy_and_audit(client: AsyncClient):
    async with AsyncSessionLocal() as chk:
        has_admin = await chk.scalar(text("SELECT to_regclass('public.admin_audit_logs') IS NOT NULL"))
        if not has_admin:
            pytest.skip("Requires 0031_admin_001 migration")

    fx = await _setup_admin_fixture()
    adm_h = {"Authorization": f"Bearer {fx['admin_mfa']}"}
    no_mfa_h = {"Authorization": f"Bearer {fx['admin_no_mfa']}"}
    pat_h = {"Authorization": f"Bearer {fx['patient']}"}
    doc_h = {"Authorization": f"Bearer {fx['doctor']}"}

    # 1. Non-admins & admins without MFA are denied
    assert (await client.get("/api/v1/admin/overview")).status_code == 401
    assert (await client.get("/api/v1/admin/overview", headers=pat_h)).status_code == 403
    assert (await client.get("/api/v1/admin/overview", headers=doc_h)).status_code == 403
    assert (await client.get("/api/v1/admin/overview", headers=no_mfa_h)).status_code == 403

    # 2. Authorized MFA admin loads overview & honest blocked infra status
    ov = await client.get("/api/v1/admin/overview", headers=adm_h)
    assert ov.status_code == 200
    assert ov.json()["infrastructure"]["wsl_status"] == "BLOCKED"
    assert ov.json()["infrastructure"]["docker_runtime"] == "BLOCKED"

    # 3. Independent laboratory verification (owner/granter submits, admin reviews; self-review blocked)
    granter_h = {"Authorization": f"Bearer {fx['granter']}"}
    lab_app = await client.post(
        "/api/v1/admin/laboratories/applications",
        json={"laboratory_id": str(fx["lab_id"]), "evidence_ref": "NABL-TEST-ONLY-001"},
        headers=granter_h,
    )
    assert lab_app.status_code == 200
    lab_app_id = lab_app.json()["id"]

    dec_ok = await client.post(
        f"/api/v1/admin/laboratories/applications/{lab_app_id}/decide",
        json={"action": "APPROVED", "decision_note": "Verified synthetic NABL evidence"},
        headers=adm_h,
    )
    assert dec_ok.status_code == 200 and dec_ok.json()["status"] == "APPROVED"

    # Self-submitted application cannot be approved by same admin
    self_lab = await client.post(
        "/api/v1/admin/laboratories/applications",
        json={"laboratory_id": str(fx["lab_id"]), "evidence_ref": "SELF-SUBMIT-001"},
        headers=adm_h,
    )
    self_dec = await client.post(
        f"/api/v1/admin/laboratories/applications/{self_lab.json()['id']}/decide",
        json={"action": "APPROVED", "decision_note": "Self approve attempt"},
        headers=adm_h,
    )
    assert self_dec.status_code == 403

    # 4. Doctor verification workflow
    doc_app = await client.post(
        "/api/v1/admin/doctors/applications",
        json={"doctor_user_id": str(fx["doctor_id"]), "nmc_registration_ref": "NMC-TEST-9988"},
        headers=doc_h,
    )
    assert doc_app.status_code == 200
    doc_dec = await client.post(
        f"/api/v1/admin/doctors/applications/{doc_app.json()['id']}/decide",
        json={"action": "VERIFIED", "decision_note": "Synthetic NMC verification passed"},
        headers=adm_h,
    )
    assert doc_dec.status_code == 200 and doc_dec.json()["status"] == "VERIFIED"

    # 5. Support ticket & Privacy governance
    tkt = await client.post(
        "/api/v1/admin/support/tickets",
        json={"requester_role": "PATIENT", "category": "BILLING", "priority": "HIGH", "subject": "Receipt check"},
        headers=pat_h,
    )
    assert tkt.status_code == 200
    tkt_res = await client.post(
        f"/api/v1/admin/support/tickets/{tkt.json()['id']}/resolve",
        json={"status": "RESOLVED", "resolution_note": "Receipt verified via finance endpoint"},
        headers=adm_h,
    )
    assert tkt_res.status_code == 200

    priv = await client.post(
        "/api/v1/admin/privacy/requests",
        json={"request_type": "ACCESS", "reason": "Synthetic data access request"},
        headers=pat_h,
    )
    assert priv.status_code == 200
    priv_dec = await client.post(
        f"/api/v1/admin/privacy/requests/{priv.json()['id']}/decide",
        json={"status": "APPROVED", "decision_note": "Approved privacy access export"},
        headers=adm_h,
    )
    assert priv_dec.status_code == 200
    decision = f"/api/v1/admin/privacy/requests/{priv.json()['id']}/decide"
    close = {"status":"COMPLETED","decision_note":"TEST ONLY review completed"}
    assert (await client.post(decision, headers=doc_h, json=close)).status_code == 403
    assert (await client.post(decision, headers=adm_h, json=close)).status_code == 200
    assert (await client.post(decision, headers=adm_h, json=close)).status_code == 409
    for kind in ("DUPLICATE_IDENTITY","GRIEVANCE","DELETION"):
        receipt = await client.post("/api/v1/admin/privacy/requests", headers=pat_h,
                                    json={"request_type":kind,"reason":"TEST ONLY independent review"})
        assert receipt.status_code == 200
        assert receipt.json()["status"] == "PENDING"

    # 6. User suspension revokes live session immediately
    susp = await client.post(
        f"/api/v1/admin/users/{fx['patient_id']}/status",
        json={"is_active": False, "reason": "Synthetic suspension test"},
        headers=adm_h,
    )
    assert susp.status_code == 200
    assert (await client.get("/api/v1/patients/me/bills", headers=pat_h)).status_code in (401, 403)

    # 7. Formula-injection-safe CSV export & immutable admin audit log
    csv_res = await client.get("/api/v1/admin/export/summary.csv", headers=adm_h)
    assert csv_res.status_code == 200
    assert "'=FormulaLab" in csv_res.text

    audit_res = await client.get("/api/v1/admin/audit", headers=adm_h)
    assert audit_res.status_code == 200
    actions = {e["action"] for e in audit_res.json()["entries"]}
    assert "LAB_VERIFICATION_APPROVED" in actions
    assert "DOCTOR_VERIFICATION_VERIFIED" in actions
    assert "USER_SUSPENDED" in actions
    assert "ADMIN_CSV_EXPORT" in actions
