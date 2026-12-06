import uuid
import os
import hashlib
import pytest
from httpx import AsyncClient
from app.core.database import AsyncSessionLocal
from app.models.user import User
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.patient import GlobalPatient, LabPatientRecord
from app.models.consent import ConsentGrant, ConsentStatus, ConsentScope
from session_helpers import issue_test_token
from app.core.security import hash_password
from app.core.config import settings
from app.core import crypto
from app.services.report_generator import ClinicalReportGenerator
from app.api.v1.patients import resolve_patient_for_user

# Import spooler directly from lab-gateway
import sys
gateway_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "lab-gateway")
if gateway_path not in sys.path:
    sys.path.insert(0, gateway_path)
from print_agent.spooler import LocalPrintSpooler


@pytest.mark.asyncio
async def test_consent_revocation_and_break_glass_authorization(client: AsyncClient):
    uid = uuid.uuid4().hex[:6]

    async with AsyncSessionLocal() as session:
        lab_a = Laboratory(name="Consent Lab A", code=f"CL-A-{uid.upper()}", license_number=f"LIC-CLA-{uid}", is_active=True)
        lab_b = Laboratory(name="Consent Lab B", code=f"CL-B-{uid.upper()}", license_number=f"LIC-CLB-{uid}", is_active=True)
        gp = GlobalPatient(blind_index_phone=f"phone_hash_consent_{uid}")
        session.add_all([lab_a, lab_b, gp])
        await session.flush()

        # Lab A Pathologist
        pathologist = User(email=f"path_{uid}@lab-a.in", password_hash=hash_password("Pass123!"), full_name="Pathologist Dr.", is_active=True, is_doctor=True,
                           is_doctor_verified=True, doctor_nmc_number="NMC-99999")
        # Unaffiliated outsider
        outsider = User(email=f"outsider_{uid}@example.com", password_hash=hash_password("Pass123!"), full_name="Outsider Patient", is_active=True)
        session.add_all([pathologist, outsider])
        await session.flush()

        session.add(LaboratoryMembership(laboratory_id=lab_a.id, user_id=pathologist.id, role=LaboratoryRole.PATHOLOGIST))
        from app.core.database import set_tenant_context
        await set_tenant_context(session, lab_a.id)
        session.add(LabPatientRecord(tenant_id=lab_a.id, global_patient_id=gp.id, lab_mrn=f"MRN-AUD-{uid}", full_name_encrypted="enc:nonce", is_active=True))
        await session.commit()

        lab_a_id = str(lab_a.id)
        lab_b_id = str(lab_b.id)
        gp_id = str(gp.id)
        pathologist_id = str(pathologist.id)
        outsider_id = str(outsider.id)

    pathologist_headers = {"Authorization": f"Bearer {await issue_test_token(subject=pathologist_id, claims={'laboratory_id': lab_a_id})}"}
    outsider_headers = {"Authorization": f"Bearer {await issue_test_token(subject=outsider_id)}"}

    # 1. Create a consent grant as Pathologist in Lab A
    create_res = await client.post(
        "/api/v1/consent",
        headers=pathologist_headers,
        json={
            "global_patient_id": gp_id,
            "requesting_tenant_id": lab_b_id,
            "scope": "FULL_HISTORY",
            "duration_hours": 48
        }
    )
    assert create_res.status_code == 201
    consent_id = create_res.json()["id"]

    # 2. Unauthorized outsider tries to revoke the consent grant -> 403 FORBIDDEN
    unauth_revoke = await client.post(
        f"/api/v1/consent/{consent_id}/revoke",
        headers=outsider_headers
    )
    assert unauth_revoke.status_code == 403
    assert "not authorized" in unauth_revoke.json()["detail"].lower()

    # 3. Authorized lab member (Lab A) revokes the consent grant -> 200 OK
    auth_revoke = await client.post(
        f"/api/v1/consent/{consent_id}/revoke",
        headers=pathologist_headers
    )
    assert auth_revoke.status_code == 200
    assert auth_revoke.json()["message"] == "Consent grant successfully revoked"

    # 4. Emergency break-glass by unauthorized outsider -> 403 FORBIDDEN
    unauth_bg = await client.post(
        "/api/v1/consent/break-glass",
        headers=outsider_headers,
        json={
            "global_patient_id": gp_id,
            "nmc_registration_number": "NMC-99999",
            "emergency_justification": "Patient unconscious in trauma bay",
            "duration_hours": 4
        }
    )
    assert unauth_bg.status_code == 403
    assert "clinical" in unauth_bg.json()["detail"].lower()

    # 5. Emergency break-glass by verified clinical Pathologist (when live NMC verification enabled) -> 200 OK
    orig_bg = settings.ENABLE_VERIFIED_NMC_BREAK_GLASS
    try:
        settings.ENABLE_VERIFIED_NMC_BREAK_GLASS = True
        auth_bg = await client.post(
            "/api/v1/consent/break-glass",
            headers=pathologist_headers,
            json={
                "global_patient_id": gp_id,
                "nmc_registration_number": "NMC-99999",
                "emergency_justification": "Patient unconscious in trauma bay",
                "duration_hours": 4
            }
        )
        assert auth_bg.status_code == 200
        assert auth_bg.json()["status"] == "EMERGENCY_ACCESS_GRANTED"
    finally:
        settings.ENABLE_VERIFIED_NMC_BREAK_GLASS = orig_bg


def test_spooler_path_traversal_and_zpl_sanitization(tmp_path):
    spooler = LocalPrintSpooler(spool_dir=str(tmp_path / "spool"))

    # Test ZPL sanitization removes ^ and ~ control characters
    malicious_barcode = "BAR^XA^FO0,0^FDHACK^FS123"
    zpl = spooler.generate_zpl_barcode_label(
        barcode=malicious_barcode,
        patient_mrn="MRN~123",
        test_code="TEST^XZ"
    )
    assert "^XA^FO0,0^FDHACK^FS" not in zpl
    assert "BARXAFO00FDHACKFS123" in zpl
    assert "MRN123" in zpl
    assert "TESTXZ" in zpl

    # Test spool job path traversal is sanitized safely
    safe_path = spooler.spool_print_job("../../etc/passwd", "^XA^XZ")
    assert os.path.exists(safe_path)
    # File must be created inside spool_dir, not outside
    assert os.path.dirname(os.path.abspath(safe_path)) == spooler.spool_dir
    assert os.path.basename(safe_path) == "etcpasswd.prn"


def test_report_generator_content_hash_binding():
    signing_priv_raw, signing_pub_raw = crypto.generate_ed25519_keypair()
    patient_priv_raw, patient_pub_raw = crypto.generate_x25519_keypair()

    bundle = ClinicalReportGenerator.generate_and_encrypt(
        lab_name="Test Pathology",
        lab_address="123 Test St",
        lab_license="LIC-TEST-01",
        report_number="REP-AUDIT-001",
        patient_mrn="MRN-AUDIT-001",
        patient_name="Audit Patient",
        patient_age="28 Yrs",
        patient_gender="Male",
        referring_doctor="Dr. Test",
        sample_barcode="BAR-AUDIT-01",
        sample_type="Serum",
        collected_at="2026-11-24 10:00 UTC",
        reported_at="2026-11-24 12:00 UTC",
        test_title="Lipid Profile",
        results=[{"parameter_name": "Cholesterol", "raw_value": "180", "unit": "mg/dL", "reference_range": "<200", "is_panic_value": False}],
        pathologist_name="Dr. Path",
        pathologist_reg_no="REG-12345",
        signing_private_raw=signing_priv_raw,
        signing_public_raw=signing_pub_raw,
        patient_x25519_public_raw=patient_pub_raw
    )

    expected_sha256 = hashlib.sha256(bundle["raw_pdf_bytes"]).hexdigest()
    assert bundle["content_sha256"] == expected_sha256
    assert len(bundle["content_sha256"]) == 64


@pytest.mark.asyncio
async def test_password_reset_token_suppression_in_production(client: AsyncClient, reset_outbox):
    uid = uuid.uuid4().hex[:6]
    test_email = f"reset_test_{uid}@example.com"

    async with AsyncSessionLocal() as session:
        user = User(email=test_email, password_hash=hash_password("Pass123!"), full_name="Reset User", is_active=True)
        session.add(user)
        await session.commit()

    # Simulate production environment
    original_env = settings.ENVIRONMENT
    try:
        settings.ENVIRONMENT = "production"
        res_prod = await client.post("/api/v1/auth/password-reset/request", json={"email": test_email})
        assert res_prod.status_code == 200
        assert "dev_reset_token" not in res_prod.json(), "dev_reset_token must never be returned in production"

        # Simulate development environment
        settings.ENVIRONMENT = "development"
        res_dev = await client.post("/api/v1/auth/password-reset/request", json={"email": test_email})
        assert res_dev.status_code == 200
        assert "dev_reset_token" not in res_dev.json()
        assert reset_outbox[-1][0] == test_email
    finally:
        settings.ENVIRONMENT = original_env


def test_multi_patient_shared_phone_resolution():
    gp1 = GlobalPatient(
        id=uuid.uuid4(),
        blind_index_phone="blind_index_12345",
        full_name="Rajesh Sharma",
        patient_public_key="pubkey_1"
    )
    gp2 = GlobalPatient(
        id=uuid.uuid4(),
        blind_index_phone="blind_index_12345",
        full_name="Pooja Sharma",
        patient_public_key="pubkey_2"
    )

    shared_phone_patients = [gp1, gp2]

    user_pooja = User(email="pooja@family.in", full_name="Pooja Sharma")
    user_rajesh = User(email="rajesh@family.in", full_name="Rajesh Sharma")
    user_unknown = User(email="unknown@family.in", full_name="Aarav Sharma")

    # Match Pooja
    matched_pooja = resolve_patient_for_user(shared_phone_patients, user_pooja)
    assert matched_pooja.id == gp2.id

    # Match Rajesh
    matched_rajesh = resolve_patient_for_user(shared_phone_patients, user_rajesh)
    assert matched_rajesh.id == gp1.id

    # If no exact name match, must return None (never fall back to another family member)
    fallback = resolve_patient_for_user(shared_phone_patients, user_unknown)
    assert fallback is None
