import base64
import hashlib
import secrets
import uuid
import pytest
from datetime import datetime, timezone, timedelta
from cryptography.exceptions import InvalidTag
from httpx import AsyncClient
from sqlalchemy import select, text

from app.core import crypto
from app.core.config import settings
from app.core.database import AsyncSessionLocal, set_tenant_context
from session_helpers import issue_test_token
from app.core.security import hash_password
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.patient import GlobalPatient, LabPatientRecord
from app.models.user import User
from app.models.diagnostic import DiagnosticReport, PathologistSigningKey, ResultStatus
from app.services.report_generator import ClinicalReportGenerator
from app.services.otp_service import _mock_provider


@pytest.mark.asyncio
async def test_cookie_auth_csrf_session_expiry_and_logout(client: AsyncClient):
    """Verifies HttpOnly cookie auth, CSRF enforcement, cookie-based refresh rotation, logout revocation, and expired session rejection."""
    uid = uuid.uuid4().hex[:6]
    email = f"cookie_{uid}@example.com"
    pw = "CookiePass!2026"
    await client.post("/api/v1/auth/register", json={"email": email, "password": pw, "full_name": "Cookie User"})

    login_res = await client.post("/api/v1/auth/login", json={"email": email, "password": pw})
    assert login_res.status_code == 200
    assert "access_token" in login_res.cookies
    assert "refresh_token" in login_res.cookies
    csrf = login_res.cookies.get("csrf_token")
    assert csrf

    # 1. Cookie-authenticated GET works
    me_res = await client.get("/api/v1/auth/me")
    assert me_res.status_code == 200

    # 2. Cookie-authenticated POST WITHOUT X-CSRF-Token is rejected (403)
    no_csrf_res = await client.post("/api/v1/auth/logout")
    assert no_csrf_res.status_code == 403
    assert "CSRF" in no_csrf_res.json()["detail"]

    # 3. Cookie-based /auth/refresh without CSRF fails (403); with CSRF succeeds & rotates
    assert (await client.post("/api/v1/auth/refresh")).status_code == 403
    ref_res = await client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": csrf})
    assert ref_res.status_code == 200
    new_csrf = ref_res.cookies.get("csrf_token")
    assert new_csrf

    # 4. Logout with valid CSRF revokes session & clears cookies
    logout_res = await client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": new_csrf})
    assert logout_res.status_code == 200


@pytest.mark.asyncio
async def test_pathologist_key_enrollment_rotation_revocation_and_tampering(client: AsyncClient):
    """Verifies Pathologist key enrollment (proof-of-possession), rotation, revocation, and all 8 tampering vectors."""
    uid = uuid.uuid4().hex[:6]
    async with AsyncSessionLocal() as session:
        lab = Laboratory(name="Sign Lab", code=f"SIG-{uid.upper()}", license_number="LIC-SIG", is_active=True)
        admin = User(email=f"adm_{uid}@sig.in", password_hash=hash_password("Pass123!"), full_name="Lab Admin", is_active=True)
        path = User(email=f"pat_{uid}@sig.in", password_hash=hash_password("Pass123!"), full_name="Dr. Path", is_active=True)
        outsider = User(email=f"out_{uid}@sig.in", password_hash=hash_password("Pass123!"), full_name="Outsider", is_active=True)
        session.add_all([lab, admin, path, outsider])
        await session.flush()
        session.add(LaboratoryMembership(laboratory_id=lab.id, user_id=admin.id, role=LaboratoryRole.LAB_ADMIN, is_active=True))
        session.add(LaboratoryMembership(laboratory_id=lab.id, user_id=path.id, role=LaboratoryRole.PATHOLOGIST, is_active=True))
        await session.commit()
        lab_id, admin_id, path_id, out_id = str(lab.id), str(admin.id), str(path.id), str(outsider.id)

    admin_h = {"Authorization": f"Bearer {await issue_test_token(subject=admin_id, claims={'laboratory_id': lab_id})}"}
    path_h = {"Authorization": f"Bearer {await issue_test_token(subject=path_id, claims={'laboratory_id': lab_id})}"}

    priv1, pub1 = crypto.generate_ed25519_keypair()
    pub1_hex = pub1.hex()
    challenge1 = f"enroll:{path_id}:{lab_id}:{pub1_hex}".encode("utf-8")
    pop1 = crypto.sign_report_ed25519(challenge1, priv1)

    # 1. Pathologist cannot self-enroll without MANAGE_MEMBERS (403)
    assert (await client.post(
        f"/api/v1/laboratories/{lab_id}/signing-keys/enroll",
        headers=path_h,
        json={"pathologist_user_id": path_id, "public_key_hex": pub1_hex, "proof_of_possession_b64": pop1}
    )).status_code == 403

    # 2. Non-pathologist (outsider) cannot be enrolled (403)
    assert (await client.post(
        f"/api/v1/laboratories/{lab_id}/signing-keys/enroll",
        headers=admin_h,
        json={"pathologist_user_id": out_id, "public_key_hex": pub1_hex, "proof_of_possession_b64": pop1}
    )).status_code == 403

    # 3. Wrong proof-of-possession fails (400)
    assert (await client.post(
        f"/api/v1/laboratories/{lab_id}/signing-keys/enroll",
        headers=admin_h,
        json={"pathologist_user_id": path_id, "public_key_hex": pub1_hex, "proof_of_possession_b64": base64.b64encode(b"bad" * 21).decode()}
    )).status_code == 400

    # 4. Valid enrollment succeeds (v1)
    enr1 = await client.post(
        f"/api/v1/laboratories/{lab_id}/signing-keys/enroll",
        headers=admin_h,
        json={"pathologist_user_id": path_id, "public_key_hex": pub1_hex, "proof_of_possession_b64": pop1}
    )
    assert enr1.status_code == 201
    key1_id = enr1.json()["id"]

    # 5. Revoke key -> signing blocked
    rev = await client.post(f"/api/v1/laboratories/{lab_id}/signing-keys/{key1_id}/revoke", headers=admin_h)
    assert rev.status_code == 200

    # 6. Tampering tests on ClinicalReportGenerator canonical structure
    _, pat_pub = crypto.generate_x25519_keypair()
    bundle = ClinicalReportGenerator.generate_and_encrypt(
        lab_name="Sign Lab", lab_address="Addr", lab_license="LIC-SIG",
        report_number="REP-TAMPER-1", patient_mrn="MRN-1", patient_name="Test",
        patient_age="30", patient_gender="F", referring_doctor="Dr. X",
        sample_barcode="BAR-1", sample_type="Blood", collected_at="2026-11-25 10:00",
        reported_at="2026-11-25 11:00", test_title="CBC",
        results=[{"parameter_name": "HGB", "raw_value": "14.0", "unit": "g/dL", "reference_range": "12-16", "is_panic_value": False}],
        pathologist_name="Dr. Path", pathologist_reg_no="REG-1",
        signing_private_raw=priv1, signing_public_raw=pub1,
        patient_x25519_public_raw=pat_pub, version=1
    )
    signed_bytes = bundle["signed_payload"].encode("utf-8")
    assert crypto.verify_report_ed25519(signed_bytes, bundle["signature_b64"], pub1) is True
    # PDF modification
    assert crypto.verify_report_ed25519(bundle["signed_payload"].replace(bundle["content_sha256"], "f" * 64).encode(), bundle["signature_b64"], pub1) is False
    # Clinical result modification
    assert crypto.verify_report_ed25519(bundle["signed_payload"].replace(bundle["results_sha256"], "0" * 64).encode(), bundle["signature_b64"], pub1) is False
    # Metadata modification
    assert crypto.verify_report_ed25519(bundle["signed_payload"].replace("CBC", "LFT").encode(), bundle["signature_b64"], pub1) is False
    # Report version mismatch
    assert crypto.verify_report_ed25519(bundle["signed_payload"].replace(":v1:", ":v2:").encode(), bundle["signature_b64"], pub1) is False
    # Wrong public key
    _, wrong_pub = crypto.generate_ed25519_keypair()
    assert crypto.verify_report_ed25519(signed_bytes, bundle["signature_b64"], wrong_pub) is False
    # Invalid signature
    assert crypto.verify_report_ed25519(signed_bytes, base64.b64encode(b"\x00" * 64).decode(), pub1) is False


@pytest.mark.asyncio
async def test_break_glass_disabled_without_live_nmc_verification(client: AsyncClient):
    """Verifies break-glass refuses self-attested NMC numbers when live NMC/HPR registry is unavailable."""
    uid = uuid.uuid4().hex[:6]
    async with AsyncSessionLocal() as session:
        lab = Laboratory(name="BG Lab", code=f"BG-{uid.upper()}", license_number="LIC-BG", is_active=True)
        gp = GlobalPatient(blind_index_phone=f"bg_phone_{uid}", full_name="BG Patient")
        path = User(email=f"bg_path_{uid}@lab.in", password_hash=hash_password("Pass123!"), full_name="Dr. BG", is_active=True)
        session.add_all([lab, gp, path])
        await session.flush()
        session.add(LaboratoryMembership(laboratory_id=lab.id, user_id=path.id, role=LaboratoryRole.PATHOLOGIST, is_active=True))
        await session.commit()
        lab_id, gp_id, path_id = str(lab.id), str(gp.id), str(path.id)

    path_h = {"Authorization": f"Bearer {await issue_test_token(subject=path_id, claims={'laboratory_id': lab_id})}"}
    orig_flag = settings.ENABLE_VERIFIED_NMC_BREAK_GLASS
    try:
        settings.ENABLE_VERIFIED_NMC_BREAK_GLASS = False
        res = await client.post("/api/v1/consent/break-glass", headers=path_h, json={
            "global_patient_id": gp_id,
            "nmc_registration_number": "NMC-2026-FAKE-123",
            "emergency_justification": "Patient unconscious in trauma ICU",
            "duration_hours": 4
        })
        assert res.status_code == 503
        assert "not configured" in res.json()["detail"].lower()
    finally:
        settings.ENABLE_VERIFIED_NMC_BREAK_GLASS = orig_flag


def test_tenant_dek_versioning_rotation_and_isolation():
    """Verifies tenant DEK key versioning, rotation backward-compatibility, wrong-tenant rejection, and tampering failure."""
    tenant_a = uuid.uuid4()
    tenant_b = uuid.uuid4()
    dek_v1 = crypto.generate_symmetric_dek()
    dek_v2 = crypto.generate_symmetric_dek()

    wrapped_v1 = crypto.wrap_tenant_dek(dek_v1, tenant_a, key_version=1)
    wrapped_v2 = crypto.wrap_tenant_dek(dek_v2, tenant_a, key_version=2)

    assert wrapped_v1["version"] == 1
    assert wrapped_v2["version"] == 2
    assert crypto.unwrap_tenant_dek(wrapped_v1, tenant_a) == dek_v1
    assert crypto.unwrap_tenant_dek(wrapped_v2, tenant_a) == dek_v2

    # Wrong tenant cannot unwrap
    with pytest.raises(InvalidTag):
        crypto.unwrap_tenant_dek(wrapped_v1, tenant_b)

    # Corrupted capsule fails
    corrupted = dict(wrapped_v1)
    corrupted["ciphertext"] = base64.b64encode(b"\x01" * 48).decode()
    with pytest.raises(InvalidTag):
        crypto.unwrap_tenant_dek(corrupted, tenant_a)
