"""CLINICAL-004 comprehensive backend, cryptography, RLS, and concurrency tests."""
import asyncio
import base64
from datetime import datetime, timedelta, timezone
import hashlib
import os
import sys
from pathlib import Path
import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core import crypto
from app.core.database import get_db
from app.core.mfa import _totp_at_step, encrypt_totp_secret, generate_totp_secret
from app.core.security import hash_password
from app.services import health_id_v1
from app.main import app
from app.models.consent import ConsentGrant, ConsentScope, ConsentStatus
from app.models.laboratory import Laboratory
from app.models.patient import GlobalPatient
from app.models.user import User


def _db_url() -> str:
    return os.environ["DATABASE_URL"]


@pytest.mark.asyncio
async def test_clinical_004_end_to_end_lifecycle_and_security():
    engine = create_async_engine(_db_url(), future=True)
    SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def override_get_db():
        async with SessionLocal() as s:
            yield s

    app.dependency_overrides[get_db] = override_get_db
    try:
        async with SessionLocal() as db:
            has_0026 = await db.scalar(text("SELECT to_regclass('public.clinical_consultations') IS NOT NULL"))
            if not has_0026:
                pytest.skip("Requires 0026_clinical_004 schema (skipped in 0019 historical regression)")
            # Create Lab, Patient A, Patient B, Verified Doctor, Unverified Doctor
            lab = Laboratory(
                id=uuid.uuid4(),
                name="CLINICAL-004 Test Lab",
                code=f"LAB-{uuid.uuid4().hex[:8]}",
                license_number=f"LIC-{uuid.uuid4().hex[:8]}",
                is_active=True,
            )
            p_a = GlobalPatient(
                id=uuid.uuid4(),
                permanent_patient_id=health_id_v1.generate(),
                full_name="Patient Alpha",
            )
            p_b = GlobalPatient(
                id=uuid.uuid4(),
                permanent_patient_id=health_id_v1.generate(),
                full_name="Patient Beta",
            )
            db.add_all([lab, p_a, p_b])
            await db.flush()

            doc_verified = User(
                id=uuid.uuid4(),
                email=f"doc_ver_{uuid.uuid4().hex[:6]}@example.com",
                password_hash=hash_password("TestPass123!"),
                full_name="Dr. Verified",
                account_type="DOCTOR",
                is_doctor=True,
                is_doctor_verified=True,
                doctor_nmc_number="NMC-2026-001",
                doctor_specialization="Internal Medicine",
                doctor_clinic_name="AAROGEN Clinic",
                is_active=True,
            )
            doc_unverified = User(
                id=uuid.uuid4(),
                email=f"doc_unv_{uuid.uuid4().hex[:6]}@example.com",
                password_hash=hash_password("TestPass123!"),
                full_name="Dr. Unverified",
                account_type="DOCTOR",
                is_doctor=True,
                is_doctor_verified=False,
                doctor_nmc_number="NMC-UNV-001",
                is_active=True,
            )
            pat_user_a = User(
                id=uuid.uuid4(),
                email=f"pat_a_{uuid.uuid4().hex[:6]}@example.com",
                password_hash=hash_password("TestPass123!"),
                full_name="Patient Alpha",
                account_type="PATIENT",
                global_patient_id=p_a.id,
                is_active=True,
            )
            pat_user_b = User(
                id=uuid.uuid4(),
                email=f"pat_b_{uuid.uuid4().hex[:6]}@example.com",
                password_hash=hash_password("TestPass123!"),
                full_name="Patient Beta",
                account_type="PATIENT",
                global_patient_id=p_b.id,
                is_active=True,
            )
            db.add_all([doc_verified, doc_unverified, pat_user_a, pat_user_b])
            await db.flush()

            # Enable MFA for both doctors
            totp_secret = generate_totp_secret()
            for u in (doc_verified, doc_unverified):
                await db.execute(
                    text(
                        "INSERT INTO user_mfa_factors (user_id, secret_encrypted, recovery_hashes, is_enabled) "
                        "VALUES (:uid, :sec, '[]'::jsonb, true)"
                    ),
                    {"uid": u.id, "sec": encrypt_totp_secret(totp_secret)},
                )

            grant_a = ConsentGrant(
                id=uuid.uuid4(),
                global_patient_id=p_a.id,
                requesting_doctor_user_id=doc_verified.id,
                disclosing_tenant_id=lab.id,
                scope=ConsentScope.FULL_HISTORY,
                clinical_access=True,
                purpose="CLINICAL-004 test consultation",
                status=ConsentStatus.ACTIVE,
                expires_at=datetime.now(timezone.utc) + timedelta(days=2),
            )
            db.add(grant_a)
            await db.commit()

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://localhost") as client:
            async def login_headers(email: str, with_mfa: bool = False) -> dict[str, str]:
                r_login = await client.post("/api/v1/auth/login", json={"email": email, "password": "TestPass123!"})
                assert r_login.status_code == 200, r_login.text
                tok = r_login.json()["access_token"]
                hdr = {"Authorization": f"Bearer {tok}"}
                if with_mfa:
                    step = int(datetime.now(timezone.utc).timestamp()) // 30
                    code = _totp_at_step(totp_secret, step)
                    r_mfa = await client.post("/api/v1/auth/mfa/verify", headers=hdr, json={"code": code})
                    assert r_mfa.status_code == 200, r_mfa.text
                return hdr

            h_doc = await login_headers(doc_verified.email, with_mfa=True)
            h_unv = await login_headers(doc_unverified.email, with_mfa=True)
            h_pa = await login_headers(pat_user_a.email)
            h_pb = await login_headers(pat_user_b.email)

            # 1. Unverified doctor denied
            r = await client.post(
                "/api/v1/doctors/consultations",
                headers=h_unv,
                json={
                    "consent_id": str(grant_a.id),
                    "payload": {"chief_complaint": "Fever", "clinical_findings": "38C"},
                },
            )
            assert r.status_code == 403

            # 2. Consultation draft create, optimistic update, finalize, immutable check, amend
            req_id = str(uuid.uuid4())
            r = await client.post(
                "/api/v1/doctors/consultations",
                headers=h_doc,
                json={
                    "request_id": req_id,
                    "consent_id": str(grant_a.id),
                    "payload": {
                        "chief_complaint": "Synthetic test complaint",
                        "clinical_findings": "Synthetic test findings",
                        "diagnosis_text": "Synthetic assessment",
                    },
                },
            )
            assert r.status_code == 201, r.text
            cons = r.json()
            assert cons["status"] == "DRAFT"
            assert cons["version"] == 1

            # Idempotent replay
            r_dup = await client.post(
                "/api/v1/doctors/consultations",
                headers=h_doc,
                json={
                    "request_id": req_id,
                    "consent_id": str(grant_a.id),
                    "payload": {
                        "chief_complaint": "Synthetic test complaint",
                        "clinical_findings": "Synthetic test findings",
                        "diagnosis_text": "Synthetic assessment",
                    },
                },
            )
            assert r_dup.json()["id"] == cons["id"]

            # Draft hidden from patient
            r_pat_cons = await client.get("/api/v1/patients/me/consultations", headers=h_pa)
            assert r_pat_cons.status_code == 200
            assert len(r_pat_cons.json()) == 0

            # Update draft -> version 2
            r = await client.put(
                f"/api/v1/doctors/consultations/{cons['id']}",
                headers=h_doc,
                json={
                    "expected_version": 1,
                    "payload": {
                        "chief_complaint": "Synthetic test complaint updated",
                        "clinical_findings": "Synthetic test findings updated",
                        "diagnosis_text": "Synthetic assessment v2",
                    },
                },
            )
            assert r.status_code == 200
            assert r.json()["version"] == 2

            # Stale version conflict
            r_stale = await client.put(
                f"/api/v1/doctors/consultations/{cons['id']}",
                headers=h_doc,
                json={
                    "expected_version": 1,
                    "payload": {"chief_complaint": "Stale", "clinical_findings": "Stale"},
                },
            )
            assert r_stale.status_code == 409

            # Finalize
            r = await client.post(
                f"/api/v1/doctors/consultations/{cons['id']}/finalize",
                headers=h_doc,
                json={"expected_version": 2, "explicit_confirm": True},
            )
            assert r.status_code == 200
            assert r.json()["status"] == "FINALIZED"

            # Finalized record immutable
            r_imm = await client.put(
                f"/api/v1/doctors/consultations/{cons['id']}",
                headers=h_doc,
                json={
                    "expected_version": 2,
                    "payload": {"chief_complaint": "Overwrite", "clinical_findings": "Overwrite"},
                },
            )
            assert r_imm.status_code == 409

            # Amend consultation -> v3
            r_amend = await client.post(
                f"/api/v1/doctors/consultations/{cons['id']}/amend",
                headers=h_doc,
                json={
                    "amendment_reason": "Clarify follow-up note",
                    "payload": {
                        "chief_complaint": "Synthetic test complaint amended",
                        "clinical_findings": "Synthetic test findings amended",
                    },
                },
            )
            assert r_amend.status_code == 201
            assert r_amend.json()["version"] == 3
            assert r_amend.json()["parent_consultation_id"] == cons["id"]

            # 3. Doctor Ed25519 signing key enrollment
            priv_ed, pub_ed = crypto.generate_ed25519_keypair()
            pub_hex = pub_ed.hex()
            r_ch = await client.post(
                "/api/v1/doctors/signing-keys/challenge",
                headers=h_doc,
                json={"public_key_hex": pub_hex},
            )
            assert r_ch.status_code == 200
            ch_tok = r_ch.json()["challenge_token"]
            pop_sig = crypto.sign_report_ed25519(ch_tok.encode(), priv_ed)
            r_enr = await client.post(
                "/api/v1/doctors/signing-keys/enroll",
                headers=h_doc,
                json={
                    "public_key_hex": pub_hex,
                    "challenge_token": ch_tok,
                    "proof_of_possession_b64": pop_sig,
                },
            )
            assert r_enr.status_code == 201
            signing_key_id = r_enr.json()["id"]

            # 4. Prescription draft -> prepare-issue (PDF) -> bad signature rejected -> valid signature -> PDF + QR verify -> amend
            r_rx = await client.post(
                "/api/v1/doctors/prescriptions",
                headers=h_doc,
                json={
                    "consent_id": str(grant_a.id),
                    "consultation_id": r_amend.json()["id"],
                    "content": {
                        "medicines": [
                            {
                                "name": "Synthetic Tablet A",
                                "strength": "10 mg",
                                "dosage": "1 tab",
                                "route": "Oral",
                                "frequency": "Once daily",
                                "duration": "5 days",
                                "instructions": "Test only",
                            }
                        ],
                        "follow_up_instructions": "Review in 7 days",
                    },
                },
            )
            assert r_rx.status_code == 201
            rx = r_rx.json()

            r_prep = await client.post(f"/api/v1/doctors/prescriptions/{rx['id']}/prepare-issue", headers=h_doc)
            assert r_prep.status_code == 200
            prep = r_prep.json()

            # Wrong signature rejected
            bad_sig = base64.b64encode(b"0" * 64).decode()
            r_bad = await client.post(
                f"/api/v1/doctors/prescriptions/{rx['id']}/issue",
                headers=h_doc,
                json={"reviewed_confirm": True, "signing_key_id": signing_key_id, "signature_ed25519": bad_sig},
            )
            assert r_bad.status_code == 400

            # Valid Ed25519 signature accepted
            good_sig = crypto.sign_report_ed25519(prep["canonical_signing_payload"].encode(), priv_ed)
            r_iss = await client.post(
                f"/api/v1/doctors/prescriptions/{rx['id']}/issue",
                headers=h_doc,
                json={"reviewed_confirm": True, "signing_key_id": signing_key_id, "signature_ed25519": good_sig},
            )
            assert r_iss.status_code == 200
            assert r_iss.json()["status"] == "SIGNED"

            # Patient A views PDF + verified signature; Patient B denied (404)
            r_pdf_a = await client.get(f"/api/v1/patients/me/prescriptions/{rx['id']}/pdf", headers=h_pa)
            assert r_pdf_a.status_code == 200
            pdf_data = r_pdf_a.json()
            assert pdf_data["signature_status"] == "VERIFIED_SIGNATURE"
            raw_pdf = base64.b64decode(pdf_data["pdf_b64"])
            assert raw_pdf.startswith(b"%PDF")
            assert hashlib.sha256(raw_pdf).hexdigest() == prep["pdf_sha256"]

            r_pdf_b = await client.get(f"/api/v1/patients/me/prescriptions/{rx['id']}/pdf", headers=h_pb)
            assert r_pdf_b.status_code == 404

            # Minimal-data QR verify (no PHI)
            r_qr = await client.get(f"/api/v1/prescriptions/verify/{prep['verification_code']}")
            assert r_qr.status_code == 200
            qr_json = r_qr.json()
            assert qr_json["valid"] is True
            assert "Patient Alpha" not in str(qr_json)
            assert "Synthetic Tablet A" not in str(qr_json)

            # Amend prescription -> v2 draft -> issue -> v1 becomes AMENDED
            r_rx_am = await client.post(
                f"/api/v1/doctors/prescriptions/{rx['id']}/amend",
                headers=h_doc,
                json={
                    "amendment_reason": "Update synthetic duration",
                    "content": {
                        "medicines": [
                            {
                                "name": "Synthetic Tablet A",
                                "strength": "10 mg",
                                "dosage": "1 tab",
                                "route": "Oral",
                                "frequency": "Once daily",
                                "duration": "7 days",
                            }
                        ]
                    },
                },
            )
            assert r_rx_am.status_code == 201
            rx2 = r_rx_am.json()
            assert rx2["version"] == 2
            r_iss2 = await client.post(
                f"/api/v1/doctors/prescriptions/{rx2['id']}/issue",
                headers=h_doc,
                json={"reviewed_confirm": True, "allow_unsigned": True},
            )
            assert r_iss2.status_code == 200
            assert r_iss2.json()["status"] == "UNSIGNED_ISSUED"
            # Begin a new doctor-write window without changing production throttles.
            await asyncio.sleep(61)
            base = f"/api/v1/doctors/prescriptions/{rx2['id']}"
            reason = {"expected_version": 2, "reason": "TEST ONLY independent cancellation check"}
            assert (await client.post(base+"/cancel", headers=h_unv, json=reason)).status_code == 403
            assert (await client.post(base+"/cancel", headers=h_doc, json=dict(reason, expected_version=1))).status_code == 409
            assert (await client.post(base+"/cancel", headers=h_doc, json=reason)).status_code == 200
            assert (await client.post(base+"/cancel", headers=h_doc, json=reason)).status_code == 409
            assert (await client.get(base+"/pdf", headers=h_doc)).status_code == 409

            # 5. Appointments: create slot, overlap check, concurrent double-booking prevention, reschedule, cancel
            start = datetime.now(timezone.utc) + timedelta(days=1)
            end = start + timedelta(minutes=30)
            r_slot = await client.post(
                "/api/v1/doctors/availability",
                headers=h_doc,
                json={"slot_start": start.isoformat(), "slot_end": end.isoformat(), "timezone_name": "Asia/Kolkata"},
            )
            assert r_slot.status_code == 201
            slot_id = r_slot.json()["id"]

            r_slot2 = await client.post(
                "/api/v1/doctors/availability",
                headers=h_doc,
                json={
                    "slot_start": (start + timedelta(minutes=30)).isoformat(),
                    "slot_end": (end + timedelta(minutes=30)).isoformat(),
                    "timezone_name": "Asia/Kolkata",
                },
            )
            assert r_slot2.status_code == 201
            slot2_id = r_slot2.json()["id"]

            # Overlap rejected
            r_ov = await client.post(
                "/api/v1/doctors/availability",
                headers=h_doc,
                json={"slot_start": start.isoformat(), "slot_end": end.isoformat()},
            )
            assert r_ov.status_code == 409

            # Concurrent booking race: Patient A vs Patient B
            res_a, res_b = await asyncio.gather(
                client.post("/api/v1/appointments/doctors", headers=h_pa, json={"slot_id": slot_id, "reason": "Checkup"}),
                client.post("/api/v1/appointments/doctors", headers=h_pb, json={"slot_id": slot_id, "reason": "Checkup"}),
            )
            codes = sorted([res_a.status_code, res_b.status_code])
            assert codes == [201, 409], f"Expected [201, 409], got {codes}"
            winner_headers = h_pa if res_a.status_code == 201 else h_pb
            loser_headers = h_pb if res_a.status_code == 201 else h_pa
            appt_id = (res_a if res_a.status_code == 201 else res_b).json()["id"]

            # Loser cannot cancel winner's appointment
            r_bad_cancel = await client.post(
                f"/api/v1/appointments/doctors/{appt_id}/cancel",
                headers=loser_headers,
                json={"reason": "Unauthorized attempt"},
            )
            assert r_bad_cancel.status_code == 404

            # Winner reschedules to slot2_id
            r_resched = await client.post(
                f"/api/v1/appointments/doctors/{appt_id}/reschedule",
                headers=winner_headers,
                json={"new_slot_id": slot2_id, "reason": "Need later time"},
            )
            assert r_resched.status_code == 201
            new_appt_id = r_resched.json()["id"]

            # Winner cancels rescheduled appointment
            r_cancel = await client.post(
                f"/api/v1/appointments/doctors/{new_appt_id}/cancel",
                headers=winner_headers,
                json={"reason": "Schedule changed"},
            )
            assert r_cancel.status_code == 200

        # 6. PostgreSQL RLS check under non-superuser medconnect_app_user
        app_url = os.environ.get("APP_DATABASE_URL", _db_url())
        app_engine = create_async_engine(app_url, future=True)
        AppSession = async_sessionmaker(app_engine, class_=AsyncSession, expire_on_commit=False)
        try:
            async with AppSession() as db:
                # Without app.clinical_user, clinical_consultations must return 0 rows
                cnt = await db.scalar(text("SELECT count(*) FROM clinical_consultations"))
                assert cnt == 0
                # With Patient B actor, Patient A's consultation is invisible
                await db.execute(text("SELECT set_config('app.clinical_user', :u, true)"), {"u": str(pat_user_b.id)})
                cnt_b = await db.scalar(text("SELECT count(*) FROM clinical_consultations"))
                assert cnt_b == 0
                # With Patient A actor, finalized/amended consultations are visible
                await db.execute(text("SELECT set_config('app.clinical_user', :u, true)"), {"u": str(pat_user_a.id)})
                cnt_a = await db.scalar(text("SELECT count(*) FROM clinical_consultations"))
                assert cnt_a >= 2
                await db.rollback()
        finally:
            await app_engine.dispose()
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()
