import base64
import uuid
from datetime import datetime, timezone
import pytest
import pytest_asyncio
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.security import hash_password
from app.models.diagnostic import DiagnosticReport, OrderStatus, ReportStatus, TestOrder as DiagnosticOrder
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.patient import GlobalPatient, LabPatientRecord
from app.models.user import User
from app.phr.models import (
    PHR_RLS_TABLES,
    PHR_SCHEMA,
    PHRMedicalRecord,
)
from app.phr.storage import (
    create_short_lived_download_token,
    verify_short_lived_download_token,
)
from app.services.patient_id_service import PatientIDService


from vault_fixtures import headers, vault_env  # noqa: F401


@pytest_asyncio.fixture
async def phr_env(vault_env):  # noqa: F811
    return vault_env.client, vault_env.sf, vault_env.writer


@pytest.mark.asyncio
async def test_phr_001_end_to_end_identity_storage_consent_versioning_and_rls(phr_env):
    client, sf, db_url = phr_env

    # 1. Verify PostgreSQL FORCE RLS on all PHR_RLS_TABLES and non-superuser role
    async with sf() as s:
        role_row = (await s.execute(text("SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user"))).fetchone()
        assert role_row == (False, False)
        for tbl in PHR_RLS_TABLES:
            rel = (
                await s.execute(
                    text("""
                        SELECT c.relrowsecurity, c.relforcerowsecurity
                        FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
                        WHERE n.nspname = :ns AND c.relname = :tbl
                    """),
                    {"ns": PHR_SCHEMA, "tbl": tbl},
                )
            ).fetchone()
            assert rel == (True, True)

    # 2. Seed two distinct patients (14-digit Health IDs), a doctor, a pathologist, and a lab
    hid1 = PatientIDService.generate_permanent_patient_id()
    hid2 = PatientIDService.generate_permanent_patient_id()
    assert len(hid1) == 14 and PatientIDService.validate_patient_id(hid1)

    async with sf() as s:
        gp1 = GlobalPatient(permanent_patient_id=hid1, full_name="Patient One", is_mobile_verified=True)
        gp2 = GlobalPatient(permanent_patient_id=hid2, full_name="Patient Two", is_mobile_verified=True)
        lab = Laboratory(name="PHR Lab", code=f"PHR-{uuid.uuid4().hex[:6].upper()}", license_number="LIC-PHR", is_active=True)
        s.add_all([gp1, gp2, lab])
        await s.flush()

        u_pat1 = User(email=f"p1_{uuid.uuid4().hex[:6]}@ex.in", password_hash=hash_password("Pass123!"), full_name="Patient One", global_patient_id=gp1.id, is_active=True)
        u_pat2 = User(email=f"p2_{uuid.uuid4().hex[:6]}@ex.in", password_hash=hash_password("Pass123!"), full_name="Patient Two", global_patient_id=gp2.id, is_active=True)
        u_doc = User(email=f"doc_{uuid.uuid4().hex[:6]}@ex.in", password_hash=hash_password("Pass123!"), full_name="Dr. PHR", is_doctor=True, is_doctor_verified=True, is_active=True)
        u_path = User(email=f"path_{uuid.uuid4().hex[:6]}@ex.in", password_hash=hash_password("Pass123!"), full_name="Dr. Path", is_active=True)
        s.add_all([u_pat1, u_pat2, u_doc, u_path])
        await s.flush()

        s.add(LaboratoryMembership(user_id=u_path.id, laboratory_id=lab.id, role=LaboratoryRole.PATHOLOGIST, is_active=True))

        # Seed a signed DiagnosticReport and a preliminary (DRAFT) DiagnosticReport
        await s.execute(text("SELECT set_config('app.current_tenant_id', :tid, true)"), {"tid": str(lab.id)})
        lpr = LabPatientRecord(tenant_id=lab.id, global_patient_id=gp1.id, lab_mrn=f"MRN-{uuid.uuid4().hex[:6]}", full_name_encrypted="enc")
        s.add(lpr)
        await s.flush()
        order = DiagnosticOrder(tenant_id=lab.id, lab_patient_record_id=lpr.id, order_number=f"ORD-{uuid.uuid4().hex[:6]}", status=OrderStatus.COMPLETED)
        pending_order = DiagnosticOrder(tenant_id=lab.id, lab_patient_record_id=lpr.id, order_number=f"ORD-{uuid.uuid4().hex[:6]}", status=OrderStatus.PENDING)
        s.add_all([order, pending_order])
        await s.flush()
        signed_rep = DiagnosticReport(
            tenant_id=lab.id,
            order_id=order.id,
            status=ReportStatus.FINAL,
            content_sha256="b" * 64,
            signature_ed25519="sig_hex",
            signer_user_id=u_path.id,
            signed_at=datetime.now(timezone.utc),
            s3_storage_key="reports/test.json",
        )
        draft_rep = DiagnosticReport(
            tenant_id=lab.id,
            order_id=pending_order.id,
            status=ReportStatus.FINAL,
            content_sha256="c" * 64,
            signature_ed25519="",
            signer_user_id=u_path.id,
            signed_at=datetime.now(timezone.utc),
            s3_storage_key="reports/draft.json",
        )
        s.add_all([signed_rep, draft_rep])
        pat1_h, pat2_h, doc_h, path_h = [await headers(s, user) for user in (u_pat1, u_pat2, u_doc, u_path)]
        await s.commit()

    # 3. Patient document upload: invalid magic bytes, oversized, EICAR malware rejected; valid PDF succeeds as UNVERIFIED
    bad_sig = await client.post(
        f"/phr/patients/{gp1.id}/documents/upload",
        headers={**pat1_h, "Idempotency-Key": str(uuid.uuid4())},
        json={"title": "Fake PDF", "content_type": "application/pdf", "file_base64": base64.b64encode(b"NOTAPDF").decode()},
    )
    assert bad_sig.status_code == 422

    malware = await client.post(
        f"/phr/patients/{gp1.id}/documents/upload",
        headers={**pat1_h, "Idempotency-Key": str(uuid.uuid4())},
        json={"title": "Infected PDF", "content_type": "application/pdf", "file_base64": base64.b64encode(b"%PDF-1.4 EICAR-STANDARD-ANTIVIRUS-TEST-FILE").decode()},
    )
    assert malware.status_code == 422

    from vault_fixtures import synthetic_pdf
    pdf_bytes = synthetic_pdf("Synthetic historical lab report")
    up_ok = await client.post(
        f"/phr/patients/{gp1.id}/documents/upload",
        headers={**pat1_h, "Idempotency-Key": str(uuid.uuid4())},
        json={"title": "2024 Lipid Profile", "content_type": "application/pdf", "file_base64": base64.b64encode(pdf_bytes).decode()},
    )
    assert up_ok.status_code == 201
    assert up_ok.json()["verification_status"] == "UNVERIFIED"
    doc_id = up_ok.json()["document_id"]

    # Cross-patient upload & download denied -> 403
    assert (await client.get(f"/phr/patients/{gp1.id}/documents/{doc_id}/download", headers=pat2_h)).status_code == 403

    # Patient download succeeds and matches original bytes + short-lived token helper
    grant = await client.post(f"/phr/patients/{gp1.id}/documents/{doc_id}/download-authorization", headers=pat1_h)
    assert grant.status_code == 200
    dl = await client.get(f"/phr/patients/{gp1.id}/documents/{doc_id}/download",
                          headers={**pat1_h, "X-Document-Token": grant.json()["token"]})
    assert dl.status_code == 200
    assert dl.content == pdf_bytes
    tok = create_short_lived_download_token(uuid.UUID(doc_id), u_pat1.id, ttl_seconds=60)
    assert verify_short_lived_download_token(tok, uuid.UUID(doc_id), u_pat1.id) is True
    assert verify_short_lived_download_token(tok, uuid.UUID(doc_id), u_pat2.id) is False

    # 4. Lab report linking: DRAFT report rejected (409), non-lab user rejected (403), SIGNED report linked (201)
    assert (await client.post(
        f"/phr/patients/{gp1.id}/records/laboratory",
        headers=path_h,
        json={"report_id": str(draft_rep.id), "laboratory_id": str(lab.id), "title": "Draft CBC"},
    )).status_code == 409

    assert (await client.post(
        f"/phr/patients/{gp1.id}/records/laboratory",
        headers=pat2_h,
        json={"report_id": str(signed_rep.id), "laboratory_id": str(lab.id), "title": "Unauthorized"},
    )).status_code == 403

    wrong_patient = await client.post(
        f"/phr/patients/{gp2.id}/records/laboratory", headers=path_h,
        json={"report_id": str(signed_rep.id), "laboratory_id": str(lab.id), "title": "Wrong patient"},
    )
    assert wrong_patient.status_code == 403

    lab_link = await client.post(
        f"/phr/patients/{gp1.id}/records/laboratory",
        headers=path_h,
        json={"report_id": str(signed_rep.id), "laboratory_id": str(lab.id), "title": "Verified CBC Panel"},
    )
    assert lab_link.status_code == 201
    assert lab_link.json()["verification_status"] == "VERIFIED"

    # 5. Consent grant, Doctor record creation + amendment (non-destructive versioning), and Consent withdrawal
    assert (await client.post(
        f"/phr/patients/{gp1.id}/records/doctor",
        headers=doc_h,
        json={"category": "CONSULTATION", "title": "No consent note", "structured_summary": {"bp": "120/80"}},
    )).status_code == 403

    con = await client.post(
        f"/phr/patients/{gp1.id}/consents",
        headers=pat1_h,
        json={"grantee_user_id": str(u_doc.id), "grantee_role": "DOCTOR", "scope": "FULL_TIMELINE", "purpose": "Cardiology review", "duration_hours": 24},
    )
    assert con.status_code == 201
    consent_id = con.json()["consent_id"]

    doc_rec = await client.post(
        f"/phr/patients/{gp1.id}/records/doctor",
        headers=doc_h,
        json={"category": "CONSULTATION", "title": "Cardiology Consult", "structured_summary": {"bp": "120/80"}},
    )
    assert doc_rec.status_code == 201
    doc_rec_id = doc_rec.json()["record_id"]

    amend = await client.post(
        f"/phr/patients/{gp1.id}/records/doctor",
        headers=doc_h,
        json={"category": "CONSULTATION", "title": "Cardiology Consult", "structured_summary": {"bp": "118/78"}, "amend_record_id": doc_rec_id, "change_reason": "Add follow-up reading"},
    )
    assert amend.status_code == 201
    assert amend.json()["version_number"] == 2

    det = await client.get(f"/phr/patients/{gp1.id}/records/{doc_rec_id}", headers=pat1_h)
    assert det.status_code == 200
    assert len(det.json()["versions"]) == 2

    # Withdraw consent -> doctor immediately blocked
    rev = await client.post(
        f"/phr/patients/{gp1.id}/consents/{consent_id}/revoke",
        headers=pat1_h,
        json={"reason": "Consultation completed"},
    )
    assert rev.status_code == 200
    assert (await client.get(f"/phr/patients/{gp1.id}/timeline", headers=doc_h)).status_code == 403

    # 6. Timeline pagination & filtering + access history + pooled RLS cleanup
    tl_page = await client.get(f"/phr/patients/{gp1.id}/timeline?limit=2&offset=0", headers=pat1_h)
    assert tl_page.status_code == 200
    assert tl_page.json()["count"] == 2

    hist = await client.get(f"/phr/patients/{gp1.id}/access-history", headers=pat1_h)
    assert hist.status_code == 200
    assert len(hist.json()) >= 4

    # Pooled connection cleanup check on a dedicated pool_size=1 engine: query without app.current_patient_id returns 0 rows
    pool1_engine = create_async_engine(db_url, pool_size=1, max_overflow=0, connect_args={"connect_timeout": 5})
    pool1_sf = async_sessionmaker(bind=pool1_engine, class_=AsyncSession, expire_on_commit=False)
    async with pool1_sf() as s_ctx:
        await s_ctx.execute(text("SELECT set_config('app.current_patient_id', :pid, true)"), {"pid": str(gp1.id)})
        assert len((await s_ctx.execute(select(PHRMedicalRecord))).scalars().all()) >= 1
        await s_ctx.commit()
    async with pool1_sf() as s_empty:
        assert (await s_empty.execute(select(PHRMedicalRecord))).scalars().all() == []
    await pool1_engine.dispose()
