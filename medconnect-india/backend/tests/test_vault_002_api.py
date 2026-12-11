"""Real ASGI, PostgreSQL transactions, authorization and RLS. Providers are isolated doubles."""

import asyncio
import base64
from datetime import datetime, timedelta, timezone
import threading
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from sqlalchemy import event, select, text
from sqlalchemy.orm import Session

from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.patient import GlobalPatient
from app.models.user import User
from app.phr.app import _set_patient_rls
from app.phr.models import (
    PHRAccessLog,
    PHRMedicalDocument,
    PHRMedicalRecord,
    PHRMedicalRecordVersion,
    PHRRecordSource,
    PHRVaultObject,
)
from app.phr.scanning import Verdict
from app.phr.storage import (
    create_short_lived_download_token,
    store_encrypted_phr_object,
)
from app.phr.vault import sha
from app.phr.vault_maintenance import maintain
from app.services.patient_id_service import PatientIDService
from vault_fixtures import MemoryStore, headers, vault_env  # noqa: F401


from vault_fixtures import synthetic_pdf

DATA = synthetic_pdf("Synthetic custody fixture")


@pytest_asyncio.fixture
async def api(vault_env):  # noqa: F811
    e = vault_env
    async with e.sf() as s:
        patient = GlobalPatient(
            permanent_patient_id=PatientIDService.generate_permanent_patient_id(),
            full_name="Synthetic",
            is_mobile_verified=True,
        )
        s.add(patient)
        await s.flush()

        def user(**kw):
            return User(
                email=f"{uuid4().hex}@sandbox.invalid",
                full_name="Synthetic",
                password_hash="disabled",
                is_active=True,
                **kw,
            )

        owner, doctor, outsider = (
            user(global_patient_id=patient.id),
            user(is_doctor=True, is_doctor_verified=True),
            user(),
        )
        s.add_all([owner, doctor, outsider])
        await s.flush()
        ph, dh, oh = [await headers(s, u) for u in (owner, doctor, outsider)]
        await s.commit()
    root = f"/phr/patients/{patient.id}"

    async def upload(key=None, body=None, actor=None):
        return await e.client.post(
            root + "/documents/upload",
            headers={**(actor or ph), "Idempotency-Key": str(key or uuid4())},
            json={
                "title": "Synthetic PDF",
                "content_type": "application/pdf",
                "file_base64": base64.b64encode(DATA).decode(),
                **(body or {}),
            },
        )

    async def grant(doc, actor=None):
        return await e.client.post(
            root + f"/documents/{doc}/download-authorization", headers=actor or ph
        )

    async def download(doc, token, actor=None):
        return await e.client.get(
            root + f"/documents/{doc}/download",
            headers={**(actor or ph), "X-Document-Token": token},
        )

    async def consent(actor, role, **kw):
        r = await e.client.post(
            root + "/consents",
            headers=ph,
            json={
                "grantee_user_id": str(actor.id),
                "grantee_role": role,
                "purpose": "Synthetic review",
                **kw,
            },
        )
        assert r.status_code == 201, r.text
        return r.json()["consent_id"]

    return SimpleNamespace(
        **vars(e),
        patient=patient,
        owner=owner,
        doctor=doctor,
        outsider=outsider,
        ph=ph,
        dh=dh,
        oh=oh,
        root=root,
        upload=upload,
        grant=grant,
        download=download,
        consent=consent,
    )


@pytest.mark.asyncio
async def test_duplicate_concurrent_upload_and_download(api):
    a = api
    key = uuid4()
    results = await asyncio.gather(*(a.upload(key) for _ in range(3)))
    assert [r.status_code for r in results] == [201] * 3
    assert len({r.json()["document_id"] for r in results}) == 1
    doc = results[0].json()["document_id"]
    listed = await a.client.get(a.root + "/documents", headers=a.ph)
    assert listed.status_code == 200 and listed.headers["cache-control"] == "no-store"
    assert [item["document_id"] for item in listed.json()] == [doc]
    assert set(listed.json()[0]) == {
        "document_id", "record_id", "title", "record_date", "provenance",
        "verification_status", "scan_status", "content_type", "file_size_bytes",
    }
    assert listed.json()[0]["verification_status"] == "UNVERIFIED"
    assert (await a.client.get(a.root + "/documents", headers=a.oh)).status_code == 403
    assert (await a.client.get(a.root + "/documents")).status_code == 401
    assert (await a.upload(key, {"title": "Changed metadata"})).status_code == 409
    assert len(a.svc.stores[a.patient.id].objects) == 1
    token = (await a.grant(doc)).json()["token"]
    grants = [token] + [(await a.grant(doc)).json()["token"] for _ in range(2)]
    results = await asyncio.gather(*(a.download(doc, issued) for issued in grants))
    assert all(
        r.status_code == 200
        and r.content == DATA
        and r.headers["cache-control"] == "no-store"
        for r in results
    )
    assert (await a.download(doc, "")).status_code == 403
    expired = create_short_lived_download_token(UUID(doc), a.owner.id, ttl_seconds=-1)
    assert (await a.download(doc, expired)).status_code == 403
    assert (await a.download(doc, token, a.oh)).status_code == 403
    assert (
        await a.client.get(a.root + f"/documents/{doc}/download")
    ).status_code == 401
    assert (
        await a.client.get(
            f"/phr/patients/{a.patient.permanent_patient_id}/documents/{doc}/download",
            headers=a.oh,
        )
    ).status_code == 422


@pytest.mark.asyncio
async def test_withdrawal_during_read_withholds_bytes_and_audits(api):
    a = api
    doc = (await a.upload()).json()["document_id"]
    cid = await a.consent(a.doctor, "DOCTOR")
    grant = await a.grant(doc, a.dh)
    assert grant.status_code == 200
    entered, resume = threading.Event(), threading.Event()

    def pause():
        entered.set()
        assert resume.wait(10)

    a.svc.stores[a.patient.id].on_read = pause
    task = asyncio.create_task(a.download(doc, grant.json()["token"], a.dh))
    try:
        assert await asyncio.to_thread(entered.wait, 8)
        revoked = await a.client.post(
            a.root + f"/consents/{cid}/revoke",
            headers=a.ph,
            json={"reason": "Test withdrawal"},
        )
        assert revoked.status_code == 200
    finally:
        resume.set()
    response = await task
    assert response.status_code == 403 and DATA not in response.content
    async with a.sf() as s:
        await _set_patient_rls(s, a.patient.id)
        actions = (
            await s.scalars(
                select(PHRAccessLog.action).where(
                    PHRAccessLog.actor_user_id == a.doctor.id
                )
            )
        ).all()
        assert "DOCUMENT_DENIED" in actions and "DOCUMENT_DOWNLOAD" not in actions


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "initial,retry",
    [(Verdict.PENDING, Verdict.CLEAN), (Verdict.UNAVAILABLE, Verdict.INFECTED)],
)
async def test_scan_retry_and_quarantine(api, initial, retry):
    a = api
    object.__setattr__(a.svc.vault, "scanner", lambda _: initial)
    result = (await a.upload()).json()
    doc = result["document_id"]
    assert (
        result["scan_status"] == initial
        and result["verification_status"] == "UNVERIFIED"
    )
    assert (await a.grant(doc)).status_code == 409
    await a.consent(a.doctor, "DOCTOR")
    verify = await a.client.post(
        a.root + "/records/" + result["record_id"] + "/verify",
        headers=a.dh,
        json={"verification_status": "VERIFIED"},
    )
    assert verify.status_code == 409
    object.__setattr__(a.svc.vault, "scanner", lambda _: retry)
    response = await a.client.post(a.root + f"/documents/{doc}/rescan", headers=a.ph)
    assert response.json()["scan_status"] == retry
    assert (await a.grant(doc)).status_code == (200 if retry == Verdict.CLEAN else 403)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "fault", ["missing", "corrupt", "storage", "kms", "revoked", "missing_key"]
)
async def test_faults_release_no_document(api, fault):
    a = api
    doc = (await a.upload()).json()["document_id"]
    token = (await a.grant(doc)).json()["token"]
    store = a.svc.stores[a.patient.id]
    key = next(iter(store.objects))
    if fault == "missing":
        del store.objects[key]
    elif fault == "corrupt":
        store.objects[key] = bytes(len(store.objects[key]))
    elif fault == "storage":
        store.failure = "read"
    elif fault == "kms":
        a.svc.kms.timeout = True
    elif fault == "revoked":
        a.svc.kms.revoked.add((a.patient.id, 1))
    else:
        a.svc.kms.keys.clear()
    r = await a.download(doc, token)
    assert r.status_code == 503 and DATA not in r.content


@pytest.mark.asyncio
async def test_database_rollback_before_and_after_object_write(api):
    a = api
    key = uuid4()
    store = a.svc.vault.store_for(a.patient.id)

    def interrupt_stage(session, *_):
        if any(isinstance(obj, PHRVaultObject) for obj in session.new):
            raise RuntimeError("Injected outbox rollback")

    event.listen(Session, "before_flush", interrupt_stage)
    try:
        with pytest.raises(RuntimeError, match="Injected outbox rollback"):
            await a.upload(key)
    finally:
        event.remove(Session, "before_flush", interrupt_stage)
    assert not store.objects

    def interrupt_commit(session):
        if any(
            isinstance(obj, PHRVaultObject) and obj.state == "STORED"
            for obj in session.dirty
        ):
            raise RuntimeError("Injected publish rollback")

    event.listen(Session, "before_commit", interrupt_commit)
    try:
        with pytest.raises(RuntimeError, match="Injected publish rollback"):
            await a.upload(key)
    finally:
        event.remove(Session, "before_commit", interrupt_commit)
    async with a.sf() as s:
        await _set_patient_rls(s, a.patient.id)
        row = (await s.scalars(select(PHRVaultObject))).one()
        assert row.state == "STAGED" and DATA not in row.staged
        assert (await a.grant(str(row.document_id))).status_code == 409
    assert (await a.upload(key)).status_code == 201
    assert len(store.objects) == 1


@pytest.mark.asyncio
async def test_storage_timeout_after_put_and_delete_retry(api):
    a = api
    key = uuid4()
    store = a.svc.vault.store_for(a.patient.id)
    store.failure = "put"
    assert (await a.upload(key)).status_code == 503
    store.failure = ""
    doc = (await a.upload(key)).json()["document_id"]
    token = (await a.grant(doc)).json()["token"]
    url = a.root + f"/documents/{doc}"
    async with a.sf() as s:
        await _set_patient_rls(s, a.patient.id)
        row = await s.get(PHRVaultObject, UUID(doc))
        row.legal_hold = True
        await s.commit()
    assert (await a.client.delete(url, headers=a.ph)).status_code == 409
    async with a.sf() as s:
        await _set_patient_rls(s, a.patient.id)
        row = await s.get(PHRVaultObject, UUID(doc))
        row.legal_hold = False
        row.retain_until = datetime.now(timezone.utc) + timedelta(days=1)
        await s.commit()
    assert (await a.client.delete(url, headers=a.ph)).status_code == 409
    async with a.sf() as s:
        await _set_patient_rls(s, a.patient.id)
        row = await s.get(PHRVaultObject, UUID(doc))
        row.retain_until = datetime.now(timezone.utc)
        await s.commit()
    store.failure = "purge"
    assert (await a.client.delete(url, headers=a.ph)).status_code == 503
    assert (await a.download(doc, token)).status_code == 404 and store.objects
    store.failure = ""
    assert (await a.client.delete(url, headers=a.ph)).status_code == 204
    assert not store.objects and (await a.upload(key)).status_code == 409


@pytest.mark.asyncio
async def test_catalog_backup_restore_rotation_and_rls(api):
    a = api
    doc = UUID((await a.upload()).json()["document_id"])
    patient = a.patient.id
    backup = MemoryStore(patient)

    async def op(operation):
        async with a.sf() as s:
            await maintain(s, a.svc.vault, patient, doc, a.owner.id, operation, backup)

    await op("BACKUP")
    a.svc.kms.current[patient] = 2
    await op("REWRAP")
    a.svc.kms.revoked.add((patient, 1))
    a.svc.stores[patient].objects.clear()
    await op("RESTORE")
    assert (await a.download(doc, (await a.grant(doc)).json()["token"])).content == DATA
    async with a.sf() as s:
        await _set_patient_rls(s, uuid4())
        assert await s.get(PHRVaultObject, doc) is None
        assert await s.get(PHRMedicalDocument, doc) is None
        assert (
            await s.scalar(
                text(
                    "SELECT has_table_privilege(current_user,'phr_sandbox.record_access_logs','UPDATE')"
                )
            )
            is False
        )


@pytest.mark.asyncio
async def test_legacy_file_reauthorized_rescanned_and_not_rewritten(api):
    a = api
    record = UUID((await a.upload()).json()["record_id"])
    key, nonce, wrapped, digest = store_encrypted_phr_object(a.patient.id, DATA)
    from app.phr.storage import PHR_STORAGE_ROOT

    file = PHR_STORAGE_ROOT / key
    original = file.read_bytes()
    async with a.sf() as s:
        await _set_patient_rls(s, a.patient.id)
        doc = PHRMedicalDocument(
            id=uuid4(),
            record_id=record,
            global_patient_id=a.patient.id,
            version_number=1,
            object_key=key,
            nonce_b64=nonce,
            wrapped_dek_b64=wrapped,
            sha256_digest=digest,
            content_type="application/pdf",
            file_size_bytes=len(DATA),
            malware_scan_status="CLEAN",
            provenance="PATIENT_UPLOADED",
            verification_status="UNVERIFIED",
        )
        s.add(doc)
        await s.commit()
    token = (await a.grant(doc.id)).json()["token"]
    assert (await a.download(doc.id, token)).content == DATA
    object.__setattr__(a.svc.vault, "scanner", None)
    token = (await a.grant(doc.id)).json()["token"]
    assert (await a.download(doc.id, token)).status_code == 409
    assert file.read_bytes() == original


@pytest.mark.asyncio
async def test_doctor_and_lab_source_and_membership(api):
    a = api
    await a.consent(a.doctor, "DOCTOR")
    r = await a.client.post(
        a.root + "/records/doctor",
        headers=a.dh,
        json={"category": "PRESCRIPTION", "title": "Synthetic prescription"},
    )
    record = r.json()["record_id"]
    doctor_upload = await a.upload(body={"record_id": record}, actor=a.dh)
    assert (
        doctor_upload.status_code == 201
        and doctor_upload.json()["provenance"] == "DOCTOR_AUTHORED"
    )
    assert (await a.upload(body={"record_id": record}, actor=a.oh)).status_code == 403
    # Synthetic catalog row representing a previously released, patient-matched signed lab record.
    async with a.sf() as s:
        await _set_patient_rls(s, a.patient.id)
        lab = Laboratory(
            name="Synthetic Lab",
            code=uuid4().hex[:10],
            license_number="synthetic",
            is_active=True,
        )
        s.add(lab)
        await s.flush()
        member = LaboratoryMembership(
            user_id=a.outsider.id,
            laboratory_id=lab.id,
            is_active=True,
            role=LaboratoryRole.PATHOLOGIST,
        )
        src = PHRRecordSource(
            source_type="LAB",
            provider_name="Synthetic",
            laboratory_id=lab.id,
            author_user_id=a.outsider.id,
        )
        s.add_all([src, member])
        await s.flush()
        now = datetime.now(timezone.utc)
        rec = PHRMedicalRecord(
            global_patient_id=a.patient.id,
            permanent_patient_id=a.patient.permanent_patient_id,
            source_id=src.id,
            laboratory_id=lab.id,
            record_date=now,
            released_at=now,
            category="LAB_REPORT",
            title="Synthetic",
            is_locked=True,
            verification_status="VERIFIED",
            linked_report_id=uuid4(),
            linked_order_id=uuid4(),
        )
        s.add(rec)
        await s.flush()
        s.add(
            PHRMedicalRecordVersion(
                record_id=rec.id,
                global_patient_id=a.patient.id,
                version_number=1,
                author_user_id=a.outsider.id,
                change_reason="synthetic",
                sha256_digest=sha(DATA),
                signature_hex="fixture",
            )
        )
        await s.commit()
    await a.consent(a.outsider, "LABORATORY", laboratory_id=str(uuid4()))
    assert (
        await a.upload(body={"record_id": str(rec.id)}, actor=a.oh)
    ).status_code == 403
    await a.consent(a.outsider, "LABORATORY", laboratory_id=str(lab.id))
    other = base64.b64encode(DATA + b" amended").decode()
    assert (
        await a.upload(
            body={"record_id": str(rec.id), "file_base64": other}, actor=a.oh
        )
    ).status_code == 409
    uploaded = await a.upload(body={"record_id": str(rec.id)}, actor=a.oh)
    assert uploaded.status_code == 201
    doc = uploaded.json()["document_id"]
    token = (await a.grant(doc, a.oh)).json()["token"]
    assert (await a.download(doc, token, a.oh)).content == DATA
    assert (await a.grant(doctor_upload.json()["document_id"], a.oh)).status_code == 403
    token = (await a.grant(doc, a.oh)).json()["token"]
    timeline = await a.client.get(a.root + "/timeline", headers=a.oh)
    assert timeline.status_code == 200
    assert {item["record_id"] for item in timeline.json()["items"]} == {str(rec.id)}
    assert (await a.client.get(a.root + "/records/" + record, headers=a.oh)).status_code == 403
    # Branch-scoped records stay closed to a lab-wide member pending delegated branch integration.
    async with a.sf() as s:
        await _set_patient_rls(s, a.patient.id)
        current_record = await s.get(PHRMedicalRecord, rec.id)
        current_record.branch_id = uuid4()
        await s.commit()
    assert (await a.grant(doc, a.oh)).status_code == 403
    async with a.sf() as s:
        await _set_patient_rls(s, a.patient.id)
        current_record = await s.get(PHRMedicalRecord, rec.id)
        current_record.branch_id = None
        membership = await s.get(LaboratoryMembership, member.id)
        membership.is_active = False
        await s.commit()
    assert (await a.download(doc, token, a.oh)).status_code == 403
    assert (await a.client.get(a.root + "/timeline", headers=a.oh)).status_code == 403


@pytest.mark.asyncio
async def test_restore_encrypted_pg_snapshot_to_separate_database(api):
    import os
    import secrets
    import shutil
    import subprocess
    import psycopg
    from psycopg import sql
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from sqlalchemy.engine import make_url
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    a = api
    doc = UUID((await a.upload()).json()["document_id"])
    archive = MemoryStore(a.patient.id)
    async with a.sf() as s:
        await maintain(s, a.svc.vault, a.patient.id, doc, a.owner.id, "BACKUP", archive)
    admin = make_url(os.environ["VAULT_TEST_ADMIN_URL"])
    assert admin.host == "127.0.0.1" and admin.database == "aarogen_auth004_test"
    pg_env = os.environ | dict(
        PGHOST=admin.host,
        PGPORT=str(admin.port),
        PGUSER=admin.username,
        PGPASSWORD=admin.password,
    )

    def utility(tool, args, data=None):
        exe = shutil.which(tool, path=os.environ["PG_BINDIR"])
        result = subprocess.run(
            [exe, *args], input=data, capture_output=True, env=pg_env, check=False
        )
        assert result.returncode == 0, tool + " failed"
        return result.stdout

    snapshot = await asyncio.to_thread(
        utility, "pg_dump", ["-Fc", "-n", "phr_sandbox", "-d", admin.database]
    )
    # Metadata backup encryption uses an independent, ephemeral test backup key.
    cipher = AESGCM(AESGCM.generate_key(bit_length=256))
    nonce = secrets.token_bytes(12)
    sealed_snapshot = cipher.encrypt(nonce, snapshot, b"synthetic-catalog")
    del snapshot
    from cryptography.exceptions import InvalidTag
    with pytest.raises(InvalidTag):
        cipher.decrypt(nonce, sealed_snapshot[:-1], b"synthetic-catalog")
    restored_db = "vault_restore_" + uuid4().hex
    with psycopg.connect(
        host=admin.host,
        port=admin.port,
        dbname="postgres",
        user=admin.username,
        password=admin.password,
        autocommit=True,
    ) as pg:
        pg.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(restored_db)))
    await asyncio.to_thread(
        utility,
        "pg_restore",
        ["--exit-on-error", "-d", restored_db],
        cipher.decrypt(nonce, sealed_snapshot, b"synthetic-catalog"),
    )
    engine = create_async_engine(make_url(a.writer).set(database=restored_db))
    sf = async_sessionmaker(engine, expire_on_commit=False)
    try:
        # The destination bucket starts empty and uses independently restored PG metadata.
        destination = MemoryStore(a.patient.id)
        from dataclasses import replace
        from app.phr.documents import manifest

        restored_vault = replace(a.svc.vault, store_for=lambda tenant: destination)
        async with sf() as s:
            await maintain(
                s, restored_vault, a.patient.id, doc, a.owner.id, "RESTORE", archive
            )
            await _set_patient_rls(s, a.patient.id)
            d = await s.get(PHRMedicalDocument, doc)
            rec = await s.get(PHRMedicalRecord, d.record_id)
            row = await s.get(PHRVaultObject, doc)
            assert restored_vault.open(manifest(d, rec, row)) == DATA
            assert d.malware_scan_status == "CLEAN" and row.staged is None
    finally:
        await engine.dispose()
    # The runner discards both databases with the entire temporary cluster.


@pytest.mark.asyncio
async def test_grant_scope_actor_and_audit_commit_failure(api):
    a = api
    first = (await a.upload()).json()
    second = (await a.upload()).json()
    await a.consent(
        a.doctor, "DOCTOR", scope="SINGLE_RECORD", allowed_record_id=first["record_id"]
    )
    doc = first["document_id"]
    token = (await a.grant(doc, a.dh)).json()["token"]
    assert (await a.download(doc, token, a.ph)).status_code == 403
    assert (await a.grant(second["document_id"], a.dh)).status_code == 403

    def fail_audit(s):
        if any(
            isinstance(obj, PHRAccessLog) and obj.action == "DOCUMENT_DOWNLOAD"
            for obj in s.new
        ):
            from sqlalchemy.exc import OperationalError

            raise OperationalError("synthetic", {}, Exception("synthetic"))

    event.listen(Session, "before_commit", fail_audit)
    try:
        response = await a.download(doc, token, a.dh)
        assert response.status_code == 503 and DATA not in response.content
    finally:
        event.remove(Session, "before_commit", fail_audit)


@pytest.mark.asyncio
async def test_session_revocation_during_read(api):
    from app.models.auth import UserSession

    a = api
    doc = (await a.upload()).json()["document_id"]
    token = (await a.grant(doc)).json()["token"]
    entered, resume = threading.Event(), threading.Event()

    def pause():
        entered.set()
        assert resume.wait(10)

    a.svc.stores[a.patient.id].on_read = pause
    task = asyncio.create_task(a.download(doc, token))
    try:
        assert await asyncio.to_thread(entered.wait, 8)
        async with a.sf() as s:
            session = (
                await s.scalars(
                    select(UserSession).where(UserSession.user_id == a.owner.id)
                )
            ).one()
            session.is_revoked = True
            await s.commit()
    finally:
        resume.set()
    denied = await task
    assert denied.status_code == 401 and DATA not in denied.content
