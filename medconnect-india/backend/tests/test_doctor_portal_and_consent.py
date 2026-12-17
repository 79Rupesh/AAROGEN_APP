import base64
import hashlib
import secrets
import uuid
import pytest
from datetime import datetime, timezone, timedelta
from httpx import AsyncClient
from sqlalchemy import select

from app.core import crypto
from app.core.database import AsyncSessionLocal, set_tenant_context
from session_helpers import issue_test_token
from app.core.security import hash_password
from app.models.audit import AuditEvent
from app.models.consent import ConsentGrant, ConsentScope, ConsentStatus
from app.models.diagnostic import DiagnosticReport, OrderStatus, ReportStatus, TestOrder
from app.models.laboratory import Laboratory
from app.models.patient import GlobalPatient, LabPatientRecord
from app.models.user import User
from app.services.otp_service import _mock_provider
from app.services.report_generator import ClinicalReportGenerator
from app.services.storage import save_encrypted_report_payload


@pytest.mark.asyncio
async def test_doctor_portal_and_patient_consent_full_lifecycle(client: AsyncClient):
    """Comprehensive test for Doctor enrollment (unverified), consent request, patient approval/rejection,
    scoped report access, signature verification, expiry, revocation, cross-tenant denial, and audit logs.
    """
    uid = uuid.uuid4().hex[:6]
    pat_phone = f"96{secrets.randbelow(89999999) + 10000000}"
    pat_email = f"pat_doc_{uid}@example.com"
    pat_pw = "PatientPass!2026"

    # 1. Patient registers with OTP
    await client.post("/api/v1/patients/otp/request", json={"phone_number": pat_phone, "purpose": "REGISTRATION"})
    otp = _mock_provider.sent_history[-1]["_dev_otp"]
    reg_res = await client.post("/api/v1/patients/register", json={
        "full_name": "Meera Nair",
        "phone_number": pat_phone,
        "otp_code": otp,
        "email": pat_email,
        "password": pat_pw,
    })
    assert reg_res.status_code == 201
    pat_pid = reg_res.json()["permanent_patient_id"]

    pat_login = await client.post("/api/v1/auth/login", json={"email": pat_email, "password": pat_pw})
    pat_h = {"Authorization": f"Bearer {pat_login.json()['access_token']}"}

    # 2. Setup Lab A (2 orders: ord_1, ord_2) and Lab B (1 order: ord_b), plus Doctor & Outsider
    async with AsyncSessionLocal() as session:
        gp = (await session.execute(select(GlobalPatient).where(GlobalPatient.permanent_patient_id == pat_pid))).scalar_one()
        lab_a = Laboratory(name="City Path Lab A", code=f"CPA-{uid.upper()}", license_number="LIC-CPA", is_active=True)
        lab_b = Laboratory(name="Other Path Lab B", code=f"OPB-{uid.upper()}", license_number="LIC-OPB", is_active=True)
        doc = User(email=f"doc_{uid}@clinic.in", password_hash=hash_password("DocPass!2026"), full_name="Vikram Mehta", is_active=True)
        outsider = User(email=f"out_{uid}@evil.in", password_hash=hash_password("OutPass!2026"), full_name="Outsider", is_active=True)
        session.add_all([lab_a, lab_b, doc, outsider])
        await session.flush()

        # Generate signed & encrypted report for Lab A Order 1, Lab A Order 2, and Lab B Order B
        priv_s, pub_s = crypto.generate_ed25519_keypair()
        doc.ed25519_public_key_hex = None  # Doctor is NOT pathologist
        _, pat_pub = crypto.generate_x25519_keypair()

        await set_tenant_context(session, lab_a.id)
        lpr_a = LabPatientRecord(tenant_id=lab_a.id, global_patient_id=gp.id, lab_mrn=f"MRN-A-{uid}", full_name_encrypted="enc:n", is_active=True)
        session.add(lpr_a)
        await session.flush()
        ord_1 = TestOrder(tenant_id=lab_a.id, lab_patient_record_id=lpr_a.id, order_number=f"ORD-1-{uid}", status=OrderStatus.COMPLETED)
        ord_2 = TestOrder(tenant_id=lab_a.id, lab_patient_record_id=lpr_a.id, order_number=f"ORD-2-{uid}", status=OrderStatus.COMPLETED)
        session.add_all([ord_1, ord_2])
        await session.flush()

        bundle1 = ClinicalReportGenerator.generate_and_encrypt(
            lab_name=lab_a.name, lab_address="Addr", lab_license="LIC-CPA",
            report_number=f"REP-1-{uid}", patient_mrn=lpr_a.lab_mrn, patient_name="Meera Nair",
            patient_age="30", patient_gender="F", referring_doctor="Dr. Vikram Mehta",
            sample_barcode=f"BAR-1-{uid}", sample_type="Blood", collected_at="2026-11-25 10:00",
            reported_at="2026-11-25 11:00", test_title="CBC",
            results=[{"parameter_name": "HGB", "raw_value": "13.5", "unit": "g/dL", "reference_range": "12-16", "is_panic_value": False}],
            pathologist_name="Dr. Path", pathologist_reg_no="KMC-1",
            signing_private_raw=priv_s, signing_public_raw=pub_s, patient_x25519_public_raw=pat_pub, version=1
        )
        rep1_id = uuid.uuid4()
        key1 = save_encrypted_report_payload(rep1_id, bundle1["ciphertext_bundle"]["ciphertext"], bundle1["ciphertext_bundle"]["nonce"], bundle1["public_key_hex"], bundle1["signed_payload"])
        rep1 = DiagnosticReport(
            id=rep1_id, tenant_id=lab_a.id, order_id=ord_1.id, version=1, status=ReportStatus.FINAL,
            content_sha256=bundle1["content_sha256"], signature_ed25519=bundle1["signature_b64"],
            signer_user_id=outsider.id, signed_at=datetime.now(timezone.utc), s3_storage_key=key1
        )
        rep2_id = uuid.uuid4()
        rep2 = DiagnosticReport(
            id=rep2_id, tenant_id=lab_a.id, order_id=ord_2.id, version=1, status=ReportStatus.FINAL,
            content_sha256="b" * 64, signature_ed25519="sig2",
            signer_user_id=outsider.id, signed_at=datetime.now(timezone.utc), s3_storage_key=key1
        )
        session.add_all([rep1, rep2])
        await session.flush()

        await set_tenant_context(session, lab_b.id)
        lpr_b = LabPatientRecord(tenant_id=lab_b.id, global_patient_id=gp.id, lab_mrn=f"MRN-B-{uid}", full_name_encrypted="enc:n", is_active=True)
        session.add(lpr_b)
        await session.flush()
        ord_b = TestOrder(tenant_id=lab_b.id, lab_patient_record_id=lpr_b.id, order_number=f"ORD-B-{uid}", status=OrderStatus.COMPLETED)
        session.add(ord_b)
        await session.flush()
        rep_b_id = uuid.uuid4()
        rep_b = DiagnosticReport(
            id=rep_b_id, tenant_id=lab_b.id, order_id=ord_b.id, version=1, status=ReportStatus.FINAL,
            content_sha256="c" * 64, signature_ed25519="sigb",
            signer_user_id=outsider.id, signed_at=datetime.now(timezone.utc), s3_storage_key=key1
        )
        session.add(rep_b)
        await session.commit()

        doc_h = {"Authorization": f"Bearer {await issue_test_token(subject=str(doc.id))}"}
        out_h = {"Authorization": f"Bearer {await issue_test_token(subject=str(outsider.id))}"}
        lab_a_id, ord_1_id = str(lab_a.id), str(ord_1.id)

    # 3. Doctor enrolls profile -> MUST remain is_doctor_verified=False!
    enr = await client.post("/api/v1/doctors/profile/enroll", headers=doc_h, json={
        "nmc_number": "KMC-2026-9991", "specialization": "Internal Medicine", "clinic_name": "Metro Clinic"
    })
    assert enr.status_code == 200
    assert enr.json()["is_doctor"] is True
    assert enr.json()["is_doctor_verified"] is False

    from session_helpers import activate_test_factor
    await activate_test_factor(client, doc_h, "DocPass!2026")
    # 4. Doctor cannot access reports BEFORE consent (403)
    assert (await client.get(f"/api/v1/doctors/reports/{rep1_id}/encrypted", headers=doc_h)).status_code == 403
    assert (await client.get("/api/v1/doctors/patients", headers=doc_h)).json() == []

    # 5. Doctor submits SINGLE_ORDER consent request for Order 1 at Lab A
    req_res = await client.post("/api/v1/doctors/consent-requests", headers=doc_h, json={
        "permanent_patient_id": pat_pid,
        "disclosing_laboratory_id": lab_a_id,
        "scope": "SINGLE_ORDER",
        "order_id": ord_1_id,
        "purpose": "Review CBC report for anemia",
        "duration_hours": 24,
    })
    assert req_res.status_code == 201
    consent_id = req_res.json()["id"]
    assert req_res.json()["status"] == "PENDING"

    # 6. Doctor CANNOT approve their own request; Outsider CANNOT approve (403)
    assert (await client.post(f"/api/v1/consent/{consent_id}/approve", headers=doc_h)).status_code == 403
    assert (await client.post(f"/api/v1/consent/{consent_id}/approve", headers=out_h)).status_code == 403

    # 7. Patient views pending request and approves it
    my_consents = (await client.get("/api/v1/consent/me", headers=pat_h)).json()
    assert any(c["id"] == consent_id and c["status"] == "PENDING" and c["requesting_doctor_verified"] is False for c in my_consents)

    app_res = await client.post(f"/api/v1/consent/{consent_id}/approve", headers=pat_h)
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "ACTIVE"

    # 8. Doctor sees ONLY authorized patient and ONLY Order 1 report (Order 2 & Lab B remain 403!)
    auth_pats = (await client.get("/api/v1/doctors/patients", headers=doc_h)).json()
    assert len(auth_pats) == 1
    assert auth_pats[0]["permanent_patient_id"] == pat_pid

    shared_reps = (await client.get("/api/v1/doctors/reports", headers=doc_h)).json()
    assert [r["report_id"] for r in shared_reps] == [str(rep1_id)]

    # Access Order 1 report -> 200 + valid Ed25519 signature
    rep1_res = await client.get(f"/api/v1/doctors/reports/{rep1_id}/encrypted", headers=doc_h)
    assert rep1_res.status_code == 200
    rep1_data = rep1_res.json()
    assert crypto.verify_report_ed25519(
        rep1_data["metadata_payload"].encode("utf-8"),
        rep1_data["signature_ed25519"],
        bytes.fromhex(rep1_data["signer_public_key_hex"]),
    ) is True

    # Out-of-scope Order 2 -> 403; Cross-tenant Lab B -> 403
    assert (await client.get(f"/api/v1/doctors/reports/{rep2_id}/encrypted", headers=doc_h)).status_code == 403
    assert (await client.get(f"/api/v1/doctors/reports/{rep_b_id}/encrypted", headers=doc_h)).status_code == 403

    # 9. Patient revokes consent -> future access immediately blocked (403)
    assert (await client.post(f"/api/v1/consent/{consent_id}/revoke", headers=pat_h)).status_code == 200
    assert (await client.get(f"/api/v1/doctors/reports/{rep1_id}/encrypted", headers=doc_h)).status_code == 403
    assert (await client.get("/api/v1/doctors/patients", headers=doc_h)).json() == []

    # 10. Patient can reject a second request, and expired consent denies access
    req2 = await client.post("/api/v1/doctors/consent-requests", headers=doc_h, json={
        "permanent_patient_id": pat_pid, "disclosing_laboratory_id": lab_a_id,
        "scope": "FULL_HISTORY", "purpose": "Second request", "duration_hours": 1,
    })
    c2_id = req2.json()["id"]
    rej = await client.post(f"/api/v1/consent/{c2_id}/reject", headers=pat_h)
    assert rej.status_code == 200 and rej.json()["status"] == "REJECTED"

    # Expired active grant denies access
    async with AsyncSessionLocal() as session:
        exp_grant = ConsentGrant(
            global_patient_id=gp.id, requesting_doctor_user_id=doc.id,
            disclosing_tenant_id=lab_a.id, scope=ConsentScope.FULL_HISTORY,
            status=ConsentStatus.ACTIVE, expires_at=datetime.now(timezone.utc) - timedelta(minutes=5)
        )
        session.add(exp_grant)
        await session.commit()
    assert (await client.get(f"/api/v1/doctors/reports/{rep1_id}/encrypted", headers=doc_h)).status_code == 403

    # 11. Verify patient consent history & audit trail
    hist = (await client.get("/api/v1/consent/me/history", headers=pat_h)).json()
    ev_types = {h["event_type"] for h in hist}
    assert {"DOCTOR_CONSENT_REQUESTED", "CONSENT_GRANT_APPROVED", "DOCTOR_REPORT_ACCESSED", "CONSENT_GRANT_REVOKED", "CONSENT_GRANT_REJECTED"}.issubset(ev_types)
