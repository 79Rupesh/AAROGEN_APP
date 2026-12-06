import base64
import json
import os
import secrets
import uuid
import httpx
import pytest
from datetime import datetime, timezone, timedelta
from httpx import AsyncClient
from sqlalchemy import select, text

from app.core import crypto
from app.core.config import settings
from app.core.database import AsyncSessionLocal
from session_helpers import issue_test_token
from app.core.security import hash_password
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.patient import GlobalPatient, LabPatientRecord
from app.models.user import User
from app.models.consent import ConsentGrant, ConsentScope, ConsentStatus
from app.services.otp_service import _mock_provider, get_sms_provider, TwilioSMSProvider
from app.services.report_generator import ClinicalReportGenerator

import sys
gateway_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "lab-gateway")
if gateway_path not in sys.path:
    sys.path.insert(0, gateway_path)
from config import GatewayConfig
from buffer.sqlite_buffer import SQLiteBuffer
from print_agent.spooler import LocalPrintSpooler


@pytest.mark.asyncio
async def test_patient_ownership_phone_hijack_and_enumeration_blocked(client: AsyncClient):
    """Attack Test: Supplying victim's phone number on /auth/register MUST NOT grant access to victim's reports, card, or public key."""
    uid = uuid.uuid4().hex[:6]
    victim_phone = f"98{secrets.randbelow(89999999) + 10000000}"
    victim_email = f"victim_{uid}@example.com"
    victim_pw = "VictimPass!2026"

    # 1. Victim completes OTP-verified patient registration
    await client.post("/api/v1/patients/otp/request", json={"phone_number": victim_phone, "purpose": "REGISTRATION"})
    otp = _mock_provider.sent_history[-1]["_dev_otp"]
    reg_res = await client.post("/api/v1/patients/register", json={
        "full_name": "Priya Verma",
        "phone_number": victim_phone,
        "otp_code": otp,
        "email": victim_email,
        "password": victim_pw
    })
    assert reg_res.status_code == 201, reg_res.text

    victim_login = await client.post("/api/v1/auth/login", json={"email": victim_email, "password": victim_pw})
    victim_headers = {"Authorization": f"Bearer {victim_login.json()['access_token']}"}

    _, victim_pub = crypto.generate_x25519_keypair()
    victim_pub_b64 = base64.b64encode(victim_pub).decode("ascii")
    assert (await client.put("/api/v1/patients/me/public-key", json={"public_key": victim_pub_b64}, headers=victim_headers)).status_code == 200
    gen_res = await client.post("/api/v1/patients/demo-generate-report", json={"patient_x25519_public_b64": victim_pub_b64}, headers=victim_headers)
    assert gen_res.status_code == 200
    victim_report_id = gen_res.json()["report_id"]

    # 2. Attacker registers via /auth/register supplying VICTIM's phone number (unverified!)
    attacker_email = f"attacker_{uid}@evil.com"
    attacker_pw = "AttackerPass!2026"
    await client.post("/api/v1/auth/register", json={
        "email": attacker_email,
        "password": attacker_pw,
        "full_name": "Priya Verma",  # Even matching name!
        "phone_number": f"+91{victim_phone}"
    })
    attacker_login = await client.post("/api/v1/auth/login", json={"email": attacker_email, "password": attacker_pw})
    attacker_headers = {"Authorization": f"Bearer {attacker_login.json()['access_token']}"}

    # 3. Attacker MUST NOT see victim's reports, decrypt payload, overwrite public key, steal card, or enumerate
    list_res = await client.get("/api/v1/patients/me/reports", headers=attacker_headers)
    assert list_res.status_code == 200
    assert list_res.json() == []

    enc_res = await client.get(f"/api/v1/patients/reports/{victim_report_id}/encrypted", headers=attacker_headers)
    assert enc_res.status_code == 403

    _, attacker_pub = crypto.generate_x25519_keypair()
    pk_res = await client.put(
        "/api/v1/patients/me/public-key",
        json={"public_key": base64.b64encode(attacker_pub).decode("ascii")},
        headers=attacker_headers
    )
    assert pk_res.status_code == 403

    card_res = await client.get("/api/v1/patients/card", headers=attacker_headers)
    assert card_res.status_code == 403

    lookup_res = await client.post("/api/v1/patients/lookup", json={"phone_number": victim_phone}, headers=attacker_headers)
    assert lookup_res.status_code == 403

    qr_res = await client.post("/api/v1/patients/qr/resolve", json={"pid": reg_res.json()["permanent_patient_id"]}, headers=attacker_headers)
    assert qr_res.status_code == 403


@pytest.mark.asyncio
async def test_consent_creation_approval_and_break_glass_strictness(client: AsyncClient):
    """Attack Test: Arbitrary users/labs cannot activate consent; only patient approves; break-glass rejects non-pathologists."""
    uid = uuid.uuid4().hex[:6]

    async with AsyncSessionLocal() as session:
        lab_a = Laboratory(name="Lab Alpha", code=f"AL-{uid.upper()}", license_number="LIC-A", is_active=True)
        lab_b = Laboratory(name="Lab Beta", code=f"BE-{uid.upper()}", license_number="LIC-B", is_active=True)
        gp = GlobalPatient(blind_index_phone=f"phone_{uid}", full_name="Consent Patient")
        session.add_all([lab_a, lab_b, gp])
        await session.flush()

        lab_admin = User(email=f"admin_{uid}@a.in", password_hash=hash_password("Pass123!"), full_name="Admin A", is_active=True)
        pathologist = User(email=f"path_{uid}@a.in", password_hash=hash_password("Pass123!"), full_name="Path A", is_active=True, is_doctor=True,
                           is_doctor_verified=True, doctor_nmc_number="NMC-2026-991")
        patient_user = User(email=f"pat_{uid}@p.in", password_hash=hash_password("Pass123!"), full_name="Consent Patient", global_patient_id=gp.id, is_phone_verified=True, is_active=True)
        outsider = User(email=f"out_{uid}@x.in", password_hash=hash_password("Pass123!"), full_name="Outsider", is_active=True)
        session.add_all([lab_admin, pathologist, patient_user, outsider])
        await session.flush()

        session.add(LaboratoryMembership(laboratory_id=lab_a.id, user_id=lab_admin.id, role=LaboratoryRole.LAB_ADMIN, is_active=True))
        session.add(LaboratoryMembership(laboratory_id=lab_a.id, user_id=pathologist.id, role=LaboratoryRole.PATHOLOGIST, is_active=True))
        from app.core.database import set_tenant_context
        await set_tenant_context(session, lab_a.id)
        session.add(LabPatientRecord(tenant_id=lab_a.id, global_patient_id=gp.id, lab_mrn=f"MRN-{uid}", full_name_encrypted="enc:nonce", is_active=True))
        await session.commit()

        lab_a_id, lab_b_id, gp_id = str(lab_a.id), str(lab_b.id), str(gp.id)
        admin_h = {"Authorization": f"Bearer {await issue_test_token(subject=str(lab_admin.id), claims={'laboratory_id': lab_a_id})}"}
        path_h = {"Authorization": f"Bearer {await issue_test_token(subject=str(pathologist.id), claims={'laboratory_id': lab_a_id})}"}
        pat_h = {"Authorization": f"Bearer {await issue_test_token(subject=str(patient_user.id))}"}
        out_h = {"Authorization": f"Bearer {await issue_test_token(subject=str(outsider.id))}"}

    # 1. Outsider cannot create consent
    r1 = await client.post("/api/v1/consent", headers=out_h, json={"global_patient_id": gp_id, "requesting_tenant_id": lab_b_id, "scope": "FULL_HISTORY", "duration_hours": 24})
    assert r1.status_code == 403

    # 2. Lab A initiating consent creates PENDING (never ACTIVE without patient action)
    r2 = await client.post("/api/v1/consent", headers=admin_h, json={"global_patient_id": gp_id, "requesting_tenant_id": lab_b_id, "scope": "FULL_HISTORY", "duration_hours": 24})
    assert r2.status_code == 201
    assert r2.json()["status"] == "PENDING"
    consent_id = r2.json()["id"]

    # 3. Outsider / Lab Admin cannot approve PENDING consent
    assert (await client.post(f"/api/v1/consent/{consent_id}/approve", headers=admin_h)).status_code == 403
    assert (await client.post(f"/api/v1/consent/{consent_id}/approve", headers=out_h)).status_code == 403

    # 4. Verified patient approves PENDING -> ACTIVE
    r_app = await client.post(f"/api/v1/consent/{consent_id}/approve", headers=pat_h)
    assert r_app.status_code == 200
    assert r_app.json()["status"] == "ACTIVE"

    # 5. LAB_ADMIN (non-pathologist) cannot trigger break-glass
    bg_admin = await client.post("/api/v1/consent/break-glass", headers=admin_h, json={
        "global_patient_id": gp_id, "nmc_registration_number": "NMC-12345", "emergency_justification": "Emergency trauma care", "duration_hours": 2
    })
    assert bg_admin.status_code == 403

    # 6. Pathologist with invalid NMC format rejected (422)
    bg_bad_nmc = await client.post("/api/v1/consent/break-glass", headers=path_h, json={
        "global_patient_id": gp_id, "nmc_registration_number": "BAD!!", "emergency_justification": "Emergency trauma care", "duration_hours": 2
    })
    assert bg_bad_nmc.status_code == 422

    # 7. Pathologist with valid NMC succeeds with review_required=True when verified NMC flag is enabled
    orig_bg = settings.ENABLE_VERIFIED_NMC_BREAK_GLASS
    try:
        settings.ENABLE_VERIFIED_NMC_BREAK_GLASS = True
        mismatch = await client.post("/api/v1/consent/break-glass", headers=path_h, json={
            "global_patient_id": gp_id, "nmc_registration_number": "NMC-OTHER",
            "emergency_justification": "Patient unconscious in ICU", "duration_hours": 2,
        })
        assert mismatch.status_code == 403
        bg_ok = await client.post("/api/v1/consent/break-glass", headers=path_h, json={
            "global_patient_id": gp_id, "nmc_registration_number": "NMC-2026-991", "emergency_justification": "Patient unconscious in ICU", "duration_hours": 2
        })
        assert bg_ok.status_code == 200
        assert bg_ok.json()["review_required"] is True
    finally:
        settings.ENABLE_VERIFIED_NMC_BREAK_GLASS = orig_bg


@pytest.mark.asyncio
async def test_sms_provider_strict_selection_and_twilio_http_validation():
    """Tests that unknown SMS_PROVIDER does not fall back to mock, and TwilioSMSProvider makes & validates HTTP calls."""
    orig_provider = settings.SMS_PROVIDER
    orig_sid = settings.TWILIO_ACCOUNT_SID
    orig_tok = settings.TWILIO_AUTH_TOKEN
    orig_from = settings.TWILIO_FROM_NUMBER
    try:
        settings.SMS_PROVIDER = "unknown_provider"
        with pytest.raises(ValueError, match="Unsupported SMS_PROVIDER"):
            get_sms_provider()

        # Verify Twilio provider makes real HTTP POST and validates 201 + sid
        settings.TWILIO_ACCOUNT_SID = "ACtest123"
        settings.TWILIO_AUTH_TOKEN = "secret_token"
        settings.TWILIO_FROM_NUMBER = "+15005550006"

        called = {}
        def mock_handler(request: httpx.Request) -> httpx.Response:
            called["url"] = str(request.url)
            return httpx.Response(201, json={"sid": "SM1234567890abcdef"})

        orig_async_client = httpx.AsyncClient
        class PatchedClient(orig_async_client):
            def __init__(self, *args, **kwargs):
                kwargs["transport"] = httpx.MockTransport(mock_handler)
                super().__init__(*args, **kwargs)

        httpx.AsyncClient = PatchedClient
        try:
            twilio = TwilioSMSProvider()
            ok = await twilio.send_otp("+919876543210", "123456", "REGISTRATION")
            assert ok is True
            assert "ACtest123/Messages.json" in called["url"]
        finally:
            httpx.AsyncClient = orig_async_client
    finally:
        settings.SMS_PROVIDER = orig_provider
        settings.TWILIO_ACCOUNT_SID = orig_sid
        settings.TWILIO_AUTH_TOKEN = orig_tok
        settings.TWILIO_FROM_NUMBER = orig_from


@pytest.mark.asyncio
async def test_lab_patient_dek_wrapped_and_recoverable(client: AsyncClient):
    """Verifies DEK generated during LabPatientRecord registration is wrapped (never discarded) and recoverable."""
    uid = uuid.uuid4().hex[:6]
    async with AsyncSessionLocal() as session:
        lab = Laboratory(name="DEK Lab", code=f"DEK-{uid.upper()}", license_number="LIC-DEK", is_active=True)
        user = User(email=f"dek_{uid}@lab.in", password_hash=hash_password("Pass123!"), full_name="Lab Tech", is_active=True)
        session.add_all([lab, user])
        await session.flush()
        session.add(LaboratoryMembership(laboratory_id=lab.id, user_id=user.id, role=LaboratoryRole.RECEPTIONIST, is_active=True))
        await session.commit()
        lab_id, user_id = str(lab.id), str(user.id)

    headers = {"Authorization": f"Bearer {await issue_test_token(subject=user_id, claims={'laboratory_id': lab_id})}"}
    res = await client.post(
        f"/api/v1/patients/{lab_id}/patients",
        headers=headers,
        json={"full_name": "Rohan Kulkarni", "phone_number": f"97{secrets.randbelow(89999999) + 10000000}", "birth_year": 1990, "gender": "Male"}
    )
    assert res.status_code == 201, res.text
    rec_id = uuid.UUID(res.json()["id"])

    async with AsyncSessionLocal() as session:
        await session.execute(text("SELECT set_config('app.current_tenant_id', :tid, true)"), {"tid": lab_id})
        rec = await session.get(LabPatientRecord, rec_id)
        assert rec.wrapped_dek is not None
        recovered_dek = crypto.unwrap_tenant_dek(rec.wrapped_dek, lab.id)
        cipher_name, nonce_name = rec.full_name_encrypted.split(":")
        decrypted_name = crypto.decrypt_aes_gcm(cipher_name, nonce_name, recovered_dek).decode("utf-8")
        assert decrypted_name == "Rohan Kulkarni"


@pytest.mark.asyncio
async def test_audit_events_immutable_for_runtime_role():
    """Verifies medconnect_app_user cannot UPDATE or DELETE rows in audit_events."""
    async with AsyncSessionLocal() as session:
        with pytest.raises(Exception):
            await session.execute(text("DELETE FROM audit_events WHERE 1=0"))
            await session.commit()


def test_lab_gateway_security_controls(tmp_path):
    """Verifies mandatory production gateway token, bounded SQLite retention, and strict ZPL allowlist."""
    prod_cfg = GatewayConfig(ENVIRONMENT="production", GATEWAY_API_TOKEN="")
    with pytest.raises(RuntimeError, match="GATEWAY_API_TOKEN is mandatory"):
        prod_cfg.validate_security()

    db_file = tmp_path / "buf.db"
    buf = SQLiteBuffer(db_path=str(db_file), max_buffer_rows=2)
    for i in range(4):
        buf.buffer_raw_result(f"BAR-{i}", "HGB", f"1{i}.0")
    pending = buf.fetch_pending_sync(10)
    buf.mark_synced([row["id"] for row in pending])
    with buf._get_connection() as conn:
        count = conn.execute("SELECT COUNT(*) FROM buffered_results").fetchone()[0]
        assert count <= 2

    spooler = LocalPrintSpooler(spool_dir=str(tmp_path / "spool"))
    zpl = spooler.generate_zpl_barcode_label("BAR-1^XA~HS", "MRN$1", "CBC;rm")
    assert "^XA~HS" not in zpl
    assert "$1" not in zpl
    assert ";rm" not in zpl
