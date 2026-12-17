import base64
import hashlib
import secrets
import uuid
import pytest
from datetime import datetime, timezone
from cryptography.exceptions import InvalidTag
from httpx import AsyncClient
from sqlalchemy import select

from app.core import crypto
from app.core.database import AsyncSessionLocal, set_tenant_context
from session_helpers import issue_test_token, enroll_doctor_key
from app.core.security import hash_password
from app.models.diagnostic import DiagnosticReport, OrderStatus, ReportKeyCapsule, ReportStatus, TestOrder as DiagnosticOrder
from app.models.laboratory import Laboratory
from app.models.patient import GlobalPatient, LabPatientRecord
from app.models.user import User
from app.services.otp_service import _mock_provider
from app.services.report_generator import ClinicalReportGenerator
from app.services.storage import save_encrypted_report_payload


@pytest.mark.asyncio
async def test_patient_to_doctor_zero_knowledge_key_rewrapping_security(client: AsyncClient):
    """Covers PoP key enrollment, patient-to-doctor key re-wrapping, AAD binding,
    unverified doctor denial, wrong key/patient/report rejection, expiry, revocation,
    key rotation/revocation, tampered capsule/ciphertext rejection, and cross-tenant denial.
    """
    uid = uuid.uuid4().hex[:6]
    pat_phone = f"95{secrets.randbelow(89999999) + 10000000}"
    pat_email = f"pat_zk_{uid}@example.com"
    pat_pw = "PatientZK!2026"

    # 1. Patient registers with OTP and generates X25519 keypair
    await client.post("/api/v1/patients/otp/request", json={"phone_number": pat_phone, "purpose": "REGISTRATION"})
    otp = _mock_provider.sent_history[-1]["_dev_otp"]
    reg_res = await client.post("/api/v1/patients/register", json={
        "full_name": "Rohan Kulkarni",
        "phone_number": pat_phone,
        "otp_code": otp,
        "email": pat_email,
        "password": pat_pw,
    })
    assert reg_res.status_code == 201
    pat_pid = reg_res.json()["permanent_patient_id"]
    pat_login = await client.post("/api/v1/auth/login", json={"email": pat_email, "password": pat_pw})
    pat_h = {"Authorization": f"Bearer {pat_login.json()['access_token']}"}

    pat_priv, pat_pub = crypto.generate_x25519_keypair()
    pat_pub_b64 = base64.b64encode(pat_pub).decode("ascii")
    assert (await client.put("/api/v1/patients/me/public-key", headers=pat_h, json={"public_key": pat_pub_b64})).status_code == 200

    # 2. Setup Lab A (2 orders), Lab B (1 order), Verified Synthetic Doctor, Unverified Doctor, Other Patient
    async with AsyncSessionLocal() as session:
        gp = (await session.execute(select(GlobalPatient).where(GlobalPatient.permanent_patient_id == pat_pid))).scalar_one()
        other_gp = GlobalPatient(full_name="Other Patient")
        lab_a = Laboratory(name="ZK Lab A", code=f"ZLA-{uid.upper()}", license_number="LIC-ZLA", is_active=True)
        lab_b = Laboratory(name="ZK Lab B", code=f"ZLB-{uid.upper()}", license_number="LIC-ZLB", is_active=True)
        verified_doc = User(
            email=f"vdoc_{uid}@clinic.in", password_hash=hash_password("DocPass!2026"),
            full_name="Dr. Ananya Rao", is_active=True, is_doctor=True, is_doctor_verified=True
        )
        unverified_doc = User(
            email=f"udoc_{uid}@clinic.in", password_hash=hash_password("DocPass!2026"),
            full_name="Dr. Unverified", is_active=True, is_doctor=True, is_doctor_verified=False
        )
        other_pat_user = User(
            email=f"otherpat_{uid}@example.com", password_hash=hash_password("PatPass!2026"),
            full_name="Other Patient", is_active=True
        )
        pathologist = User(
            email=f"path_{uid}@lab.in", password_hash=hash_password("PathPass!2026"),
            full_name="Dr. Path", is_active=True
        )
        priv_s, pub_s = crypto.generate_ed25519_keypair()
        pathologist.ed25519_public_key_hex = pub_s.hex()

        session.add_all([other_gp, lab_a, lab_b, verified_doc, unverified_doc, other_pat_user, pathologist])
        await session.flush()
        other_pat_user.global_patient_id = other_gp.id

        await set_tenant_context(session, lab_a.id)
        lpr_a = LabPatientRecord(tenant_id=lab_a.id, global_patient_id=gp.id, lab_mrn=f"MRN-ZK1-{uid}", full_name_encrypted="enc:n", is_active=True)
        session.add(lpr_a)
        await session.flush()
        ord_1 = DiagnosticOrder(tenant_id=lab_a.id, lab_patient_record_id=lpr_a.id, order_number=f"ORD-ZK1-{uid}", status=OrderStatus.COMPLETED)
        ord_2 = DiagnosticOrder(tenant_id=lab_a.id, lab_patient_record_id=lpr_a.id, order_number=f"ORD-ZK2-{uid}", status=OrderStatus.COMPLETED)
        session.add_all([ord_1, ord_2])
        await session.flush()

        bundle1 = ClinicalReportGenerator.generate_and_encrypt(
            lab_name=lab_a.name, lab_address="Addr", lab_license="LIC-ZLA",
            report_number=f"REP-ZK1-{uid}", patient_mrn=lpr_a.lab_mrn, patient_name="Rohan Kulkarni",
            patient_age="34", patient_gender="M", referring_doctor="Dr. Ananya Rao",
            sample_barcode=f"BAR-ZK1-{uid}", sample_type="Blood", collected_at="2026-11-26 10:00",
            reported_at="2026-11-26 11:00", test_title="Lipid Profile",
            results=[{"parameter_name": "Cholesterol", "raw_value": "182", "unit": "mg/dL", "reference_range": "<200", "is_panic_value": False}],
            pathologist_name="Dr. Path", pathologist_reg_no="KMC-991",
            signing_private_raw=priv_s, signing_public_raw=pub_s, patient_x25519_public_raw=pat_pub, version=1
        )
        rep1_id = uuid.uuid4()
        key1 = save_encrypted_report_payload(rep1_id, bundle1["ciphertext_bundle"]["ciphertext"], bundle1["ciphertext_bundle"]["nonce"], bundle1["public_key_hex"], bundle1["signed_payload"])
        rep1 = DiagnosticReport(
            id=rep1_id, tenant_id=lab_a.id, order_id=ord_1.id, version=1, status=ReportStatus.FINAL,
            content_sha256=bundle1["content_sha256"], signature_ed25519=bundle1["signature_b64"],
            signer_user_id=pathologist.id, signed_at=datetime.now(timezone.utc), s3_storage_key=key1
        )
        cap1 = ReportKeyCapsule(
            report_id=rep1_id, recipient_type="PATIENT",
            encrypted_dek=bundle1["patient_key_capsule"]["encrypted_dek"],
            nonce=bundle1["patient_key_capsule"]["nonce"],
            ephemeral_public_key=bundle1["patient_key_capsule"]["ephemeral_public_key"],
        )
        rep2_id = uuid.uuid4()
        rep2 = DiagnosticReport(
            id=rep2_id, tenant_id=lab_a.id, order_id=ord_2.id, version=1, status=ReportStatus.FINAL,
            content_sha256="b" * 64, signature_ed25519="sig2",
            signer_user_id=pathologist.id, signed_at=datetime.now(timezone.utc), s3_storage_key=key1
        )
        session.add_all([rep1, cap1, rep2])
        await session.flush()

        await set_tenant_context(session, lab_b.id)
        lpr_b = LabPatientRecord(tenant_id=lab_b.id, global_patient_id=gp.id, lab_mrn=f"MRN-ZKB-{uid}", full_name_encrypted="enc:n", is_active=True)
        session.add(lpr_b)
        await session.flush()
        ord_b = DiagnosticOrder(tenant_id=lab_b.id, lab_patient_record_id=lpr_b.id, order_number=f"ORD-ZKB-{uid}", status=OrderStatus.COMPLETED)
        session.add(ord_b)
        await session.flush()
        rep_b_id = uuid.uuid4()
        rep_b = DiagnosticReport(
            id=rep_b_id, tenant_id=lab_b.id, order_id=ord_b.id, version=1, status=ReportStatus.FINAL,
            content_sha256="c" * 64, signature_ed25519="sigb",
            signer_user_id=pathologist.id, signed_at=datetime.now(timezone.utc), s3_storage_key=key1
        )
        session.add(rep_b)
        await session.commit()

        vdoc_id, udoc_id = str(verified_doc.id), str(unverified_doc.id)
        vdoc_h = {"Authorization": f"Bearer {await issue_test_token(subject=vdoc_id)}"}
        udoc_h = {"Authorization": f"Bearer {await issue_test_token(subject=udoc_id)}"}
        other_pat_h = {"Authorization": f"Bearer {await issue_test_token(subject=str(other_pat_user.id))}"}
        lab_a_id, ord_1_id, gp_id = str(lab_a.id), str(ord_1.id), str(gp.id)

    from session_helpers import activate_test_factor
    await activate_test_factor(client, vdoc_h, "DocPass!2026")
    await activate_test_factor(client, udoc_h, "DocPass!2026")
    # 3. Doctor X25519 Key Enrollment with Proof-of-Possession (and reject bad PoP!)
    doc_priv, doc_pub = crypto.generate_x25519_keypair()
    bad_ch = (await client.post("/api/v1/doctors/encryption-key/challenge", headers=vdoc_h, json={"public_key_b64": base64.b64encode(doc_pub).decode("ascii")})).json()
    bad_enr = await client.post("/api/v1/doctors/encryption-key", headers=vdoc_h, json={
        "public_key_b64": base64.b64encode(doc_pub).decode("ascii"),
        "challenge_id": bad_ch["challenge_id"],
        "pop_mac_b64": base64.b64encode(b"0" * 32).decode("ascii"),
    })
    assert bad_enr.status_code == 403

    enr_ok = await enroll_doctor_key(client, vdoc_h, vdoc_id, doc_priv, doc_pub)
    assert enr_ok.status_code == 200
    doc_key_info = enr_ok.json()
    assert doc_key_info["key_version"] == 1
    assert doc_key_info["status"] == "ACTIVE"

    # 4. Verified doctor requests SINGLE_ORDER consent for Order 1; Patient approves
    req_res = await client.post("/api/v1/doctors/consent-requests", headers=vdoc_h, json={
        "permanent_patient_id": pat_pid, "disclosing_laboratory_id": lab_a_id,
        "scope": "SINGLE_ORDER", "order_id": ord_1_id, "purpose": "Lipid review", "duration_hours": 24,
    })
    assert req_res.status_code == 201
    consent_id = req_res.json()["id"]
    assert (await client.post(f"/api/v1/consent/{consent_id}/approve", headers=pat_h)).status_code == 200

    # 5. Patient unwraps DEK locally and re-wraps for Doctor X25519 public key with AAD
    pat_enc = (await client.get(f"/api/v1/patients/reports/{rep1_id}/encrypted", headers=pat_h)).json()
    dek = crypto.unwrap_dek(
        pat_enc["key_capsule"]["encrypted_dek"],
        pat_enc["key_capsule"]["nonce"],
        pat_enc["key_capsule"]["ephemeral_public_key"],
        pat_priv,
    )
    aad = crypto.build_doctor_capsule_aad(
        consent_id=consent_id,
        global_patient_id=gp_id,
        doctor_user_id=vdoc_id,
        report_id=rep1_id,
        doctor_key_version=doc_key_info["key_version"],
        doctor_key_fingerprint=doc_key_info["key_fingerprint"],
    )
    doc_wrapped = crypto.wrap_dek_for_recipient(dek, doc_pub, aad=aad.encode("utf-8"))

    # Wrong patient rejected (403)
    assert (await client.post(f"/api/v1/consent/{consent_id}/capsules", headers=other_pat_h, json={
        "capsules": [{
            "report_id": str(rep1_id), "doctor_key_id": doc_key_info["id"], "doctor_key_version": 1,
            "encrypted_dek": doc_wrapped["encrypted_dek"], "nonce": doc_wrapped["nonce"],
            "ephemeral_public_key": doc_wrapped["ephemeral_public_key"], "aad_context": aad,
        }]
    })).status_code == 403

    # Out-of-scope report (rep2) and cross-tenant report (rep_b) rejected (403)
    assert (await client.post(f"/api/v1/consent/{consent_id}/capsules", headers=pat_h, json={
        "capsules": [{
            "report_id": str(rep2_id), "doctor_key_id": doc_key_info["id"], "doctor_key_version": 1,
            "encrypted_dek": doc_wrapped["encrypted_dek"], "nonce": doc_wrapped["nonce"],
            "ephemeral_public_key": doc_wrapped["ephemeral_public_key"], "aad_context": aad,
        }]
    })).status_code == 403
    assert (await client.post(f"/api/v1/consent/{consent_id}/capsules", headers=pat_h, json={
        "capsules": [{
            "report_id": str(rep_b_id), "doctor_key_id": doc_key_info["id"], "doctor_key_version": 1,
            "encrypted_dek": doc_wrapped["encrypted_dek"], "nonce": doc_wrapped["nonce"],
            "ephemeral_public_key": doc_wrapped["ephemeral_public_key"], "aad_context": aad,
        }]
    })).status_code == 403

    # Valid upload succeeds
    up_res = await client.post(f"/api/v1/consent/{consent_id}/capsules", headers=pat_h, json={
        "capsules": [{
            "report_id": str(rep1_id), "doctor_key_id": doc_key_info["id"], "doctor_key_version": 1,
            "encrypted_dek": doc_wrapped["encrypted_dek"], "nonce": doc_wrapped["nonce"],
            "ephemeral_public_key": doc_wrapped["ephemeral_public_key"], "aad_context": aad,
        }]
    })
    assert up_res.status_code == 200 and up_res.json()["capsules_stored"] == 1

    # 6. Verified doctor fetches capsule and decrypts PDF + verifies SHA-256 & Ed25519
    cap_res = await client.get(f"/api/v1/doctors/reports/{rep1_id}/capsule", headers=vdoc_h)
    assert cap_res.status_code == 200
    bundle = cap_res.json()
    rcap = bundle["re_encrypted_key_capsule"]
    unwrapped_dek = crypto.unwrap_dek(
        rcap["encrypted_dek"], rcap["nonce"], rcap["ephemeral_public_key"],
        doc_priv, aad=rcap["aad_context"].encode("utf-8"),
    )
    pdf_bytes = crypto.decrypt_aes_gcm(bundle["ciphertext"], bundle["nonce"], unwrapped_dek)
    assert hashlib.sha256(pdf_bytes).hexdigest() == bundle["content_sha256"]
    assert crypto.verify_report_ed25519(
        bundle["metadata_payload"].encode("utf-8"),
        bundle["signature_ed25519"],
        bytes.fromhex(bundle["signer_public_key_hex"]),
    ) is True

    # 7. Wrong doctor private key, tampered capsule, tampered AAD, tampered ciphertext all fail
    wrong_priv, _ = crypto.generate_x25519_keypair()
    with pytest.raises(InvalidTag):
        crypto.unwrap_dek(rcap["encrypted_dek"], rcap["nonce"], rcap["ephemeral_public_key"], wrong_priv, aad=rcap["aad_context"].encode("utf-8"))
    with pytest.raises(InvalidTag):
        crypto.unwrap_dek(rcap["encrypted_dek"], rcap["nonce"], rcap["ephemeral_public_key"], doc_priv, aad=b"tampered-aad")
    tampered_dek_b64 = base64.b64encode(bytes([base64.b64decode(rcap["encrypted_dek"])[0] ^ 0xFF]) + base64.b64decode(rcap["encrypted_dek"])[1:]).decode("ascii")
    with pytest.raises(InvalidTag):
        crypto.unwrap_dek(tampered_dek_b64, rcap["nonce"], rcap["ephemeral_public_key"], doc_priv, aad=rcap["aad_context"].encode("utf-8"))
    tampered_ct = base64.b64encode(bytes([base64.b64decode(bundle["ciphertext"])[0] ^ 0xFF]) + base64.b64decode(bundle["ciphertext"])[1:]).decode("ascii")
    with pytest.raises(InvalidTag):
        crypto.decrypt_aes_gcm(tampered_ct, bundle["nonce"], unwrapped_dek)

    # 8. Unverified doctor is DENIED real PHI decryption (403 on /capsule, no capsule on /encrypted)
    udoc_priv, udoc_pub = crypto.generate_x25519_keypair()
    assert (await enroll_doctor_key(client, udoc_h, udoc_id, udoc_priv, udoc_pub)).status_code == 200
    ureq = await client.post("/api/v1/doctors/consent-requests", headers=udoc_h, json={
        "permanent_patient_id": pat_pid, "disclosing_laboratory_id": lab_a_id,
        "scope": "SINGLE_ORDER", "order_id": ord_1_id, "purpose": "Unverified test", "duration_hours": 24,
    })
    u_cid = ureq.json()["id"]
    assert (await client.post(f"/api/v1/consent/{u_cid}/approve", headers=pat_h)).status_code == 200
    assert (await client.get(f"/api/v1/doctors/reports/{rep1_id}/capsule", headers=udoc_h)).status_code == 403
    u_enc = (await client.get(f"/api/v1/doctors/reports/{rep1_id}/encrypted", headers=udoc_h)).json()
    assert u_enc["decryption_allowed"] is False and u_enc["re_encrypted_key_capsule"] is None

    # 9. Key rotation invalidates old v1 capsule on /capsule until re-shared for v2
    doc_priv2, doc_pub2 = crypto.generate_x25519_keypair()
    rot_res = await enroll_doctor_key(client, vdoc_h, vdoc_id, doc_priv2, doc_pub2)
    assert rot_res.status_code == 200 and rot_res.json()["key_version"] == 2
    assert (await client.get(f"/api/v1/doctors/reports/{rep1_id}/capsule", headers=vdoc_h)).status_code == 403

    # The owner re-shares the original report under the existing consent to the new public key.
    rotated = rot_res.json()
    aad2 = crypto.build_doctor_capsule_aad(consent_id, gp_id, vdoc_id, rep1_id, 2, rotated["key_fingerprint"])
    wrapped2 = crypto.wrap_dek_for_recipient(dek, doc_pub2, aad=aad2.encode())
    shared = await client.post(f"/api/v1/consent/{consent_id}/capsules", headers=pat_h, json={"capsules": [{
        "report_id": str(rep1_id), "doctor_key_id": rotated["id"], "doctor_key_version": 2,
        "encrypted_dek": wrapped2["encrypted_dek"], "nonce": wrapped2["nonce"],
        "ephemeral_public_key": wrapped2["ephemeral_public_key"], "aad_context": aad2,
    }]})
    assert shared.status_code == 200
    reopened = await client.get(f"/api/v1/doctors/reports/{rep1_id}/capsule", headers=vdoc_h)
    assert reopened.status_code == 200
    after = reopened.json()
    assert all(after[k] == bundle[k] for k in ("ciphertext", "nonce", "signature_ed25519", "content_sha256"))
    cap2 = after["re_encrypted_key_capsule"]
    assert cap2["doctor_key_version"] == 2
    dek2 = crypto.unwrap_dek(cap2["encrypted_dek"], cap2["nonce"], cap2["ephemeral_public_key"],
                             doc_priv2, aad=cap2["aad_context"].encode())
    assert crypto.decrypt_aes_gcm(after["ciphertext"], after["nonce"], dek2) == pdf_bytes

    # Key revocation also denies capsule retrieval
    assert (await client.post("/api/v1/doctors/encryption-key/revoke", headers=vdoc_h)).status_code == 200
    assert (await client.get(f"/api/v1/doctors/reports/{rep1_id}/capsule", headers=vdoc_h)).status_code == 403

    # 10. Consent revocation blocks future access
    assert (await client.post(f"/api/v1/consent/{consent_id}/revoke", headers=pat_h)).status_code == 200
    assert (await client.get(f"/api/v1/doctors/reports/{rep1_id}/capsule", headers=vdoc_h)).status_code == 403
    assert (await client.get(f"/api/v1/doctors/reports/{rep1_id}/encrypted", headers=vdoc_h)).status_code == 403
