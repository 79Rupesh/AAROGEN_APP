"""Document operations registered only on the explicitly constructed PHR sandbox."""

import asyncio
import time
import base64
import binascii
import hashlib
from datetime import datetime, timezone
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.security import decode_access_token
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.patient import GlobalPatient
from app.models.user import User
from app.models.auth import UserSession
from app.phr.models import (
    PHRMedicalDocument,
    PHRAccessLog,
    PHRMedicalRecord,
    PHRMedicalRecordVersion,
    PHRRecordSource,
    PHRVaultObject,
)
from app.phr.file_validation import InvalidDocument
from app.phr.grants import ReleaseScope
from app.phr.scanning import Verdict, scan
from app.phr.storage import (
    load_and_verify_phr_object,
    validate_upload_bytes,
)
from app.phr.vault import DocumentBinding, Envelope, Vault, sha


class Upload(BaseModel):
    category: str = Field(default="PATIENT_UPLOAD", max_length=48)
    title: str = Field(min_length=2, max_length=255)
    content_type: str = Field(min_length=3, max_length=64)
    filename: str | None = Field(default=None, max_length=255)
    file_base64: str
    record_date: datetime | None = None
    record_id: UUID | None = (
        None  # Optional attachment to an existing authorized provider record.
    )


class LimitUploads:
    def __init__(
        self,
        app,
        limit: int,
        max_active: int = 4,
        per_minute: int = 120,
        body_timeout: float = 15,
    ):
        self.app, self.limit = app, limit
        self.max_active, self.per_minute, self.body_timeout = (
            max_active,
            per_minute,
            body_timeout,
        )
        self.active = 0
        self.window = -1
        self.peers: dict[str, int] = {}

    async def __call__(self, scope, receive, send):
        if (
            scope["type"] != "http"
            or not scope["path"].startswith("/phr/patients/")
            or "/documents/" not in scope["path"]
        ):
            return await self.app(scope, receive, send)
        window = int(time.monotonic() // 60)
        if window != self.window:
            self.window = window
            self.peers.clear()
        peer = (scope.get("client") or ("local",))[0]
        if (
            self.active >= self.max_active
            or self.peers.get(peer, 0) >= self.per_minute
            or (peer not in self.peers and len(self.peers) >= 2048)
        ):
            return await Response(status_code=429, headers={"Retry-After": "1"})(
                scope, receive, send
            )
        self.peers[peer] = self.peers.get(peer, 0) + 1
        self.active += 1
        try:
            await self.handle(scope, receive, send)
        finally:
            self.active -= 1

    async def handle(self, scope, receive, send):
        if not scope["path"].rstrip("/").endswith("/documents/upload"):
            return await self.app(scope, receive, send)
        chunks = bytearray()
        deadline = asyncio.get_running_loop().time() + self.body_timeout
        while True:
            try:
                async with asyncio.timeout_at(deadline):
                    part = await receive()
            except TimeoutError:
                return await Response(status_code=408)(scope, receive, send)
            if part["type"] == "http.disconnect":
                return
            chunk = part.get("body", b"")
            if len(chunks) + len(chunk) > self.limit:
                return await Response(status_code=413)(scope, receive, send)
            chunks.extend(chunk)
            if not part.get("more_body"):
                break

        async def replay():
            if chunks:
                data = bytes(chunks)
                chunks.clear()
                return {"type": "http.request", "body": data, "more_body": False}
            return {"type": "http.disconnect"}

        return await self.app(scope, replay, send)


def manifest(doc, rec, row) -> Envelope:
    if (
        doc.encryption_alg != "AES-256-GCM"
        or doc.wrapped_dek_b64 != "vault2"
        or row.global_patient_id != rec.global_patient_id
    ):
        raise ValueError("Invalid envelope metadata")
    binding = DocumentBinding(
        rec.laboratory_id or rec.global_patient_id,
        rec.global_patient_id,
        doc.id,
        rec.id,
        doc.version_number,
        doc.provenance,
        doc.content_type,
        doc.file_size_bytes,
        doc.sha256_digest,
    )
    return Envelope(
        binding, doc.object_key, doc.nonce_b64, row.capsule, row.cipher_digest
    )


async def io(call, *args):
    try:
        return await run_in_threadpool(call, *args)
    except InvalidDocument:
        raise HTTPException(
            422, "Document structure is invalid or unsupported."
        ) from None
    except Exception:
        raise HTTPException(503, "Document operation unavailable.") from None


async def active_lab_publisher(s, actor, lab, lock):
    stmt = (
        select(LaboratoryMembership.id)
        .join(Laboratory)
        .where(
            Laboratory.id == lab,
            Laboratory.is_active.is_(True),
            LaboratoryMembership.user_id == actor.id,
            LaboratoryMembership.is_active.is_(True),
            LaboratoryMembership.role.in_(
                [LaboratoryRole.LAB_ADMIN, LaboratoryRole.PATHOLOGIST]
            ),
        )
    )
    return (
        lab is not None
        and await s.scalar(stmt.with_for_update(read=True) if lock else stmt)
        is not None
    )


def register_documents(
    app: FastAPI, vault: Vault | None, auth, db, require_consent, log, rls
) -> None:
    app.add_middleware(
        LimitUploads, limit=4 * (((vault.max_bytes if vault else 0) + 2) // 3) + 8192
    )

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request, exc):
        return JSONResponse({"detail": "Invalid request fields."}, status_code=422)

    @app.exception_handler(SQLAlchemyError)
    async def unavailable(request, exc):
        # SQLAlchemy exceptions may carry bound parameters.
        return JSONResponse(
            {"detail": "Document repository unavailable."}, status_code=503
        )

    def configured() -> Vault:
        if vault is None:
            raise HTTPException(503, "Document vault is unconfigured.")
        return vault

    async def audit(
        s,
        patient,
        actor,
        action,
        doc=None,
        role="PATIENT",
        consent=None,
        outcome="ALLOWED",
        document_id=None,
        event_id=None,
    ):
        await log(
            s,
            patient_id=patient,
            actor=actor,
            actor_role=role,
            action=action,
            event_id=event_id,
            outcome=outcome,
            purpose="Document custody",
            record_id=doc.record_id if doc else None,
            document_id=doc.id if doc else document_id,
            consent_id=consent.id if consent else None,
            consent_version=consent.consent_version if consent else None,
        )

    async def source_access(s, actor, patient, rec, src, lock):
        roles = {"DOCTOR"} if actor.is_doctor and actor.is_doctor_verified else set()
        provenance = {
            "PATIENT_UPLOAD": "PATIENT_UPLOADED",
            "LAB": "LAB_SIGNED",
            "DOCTOR": "DOCTOR_AUTHORED",
        }.get(src.source_type)
        if (
            not provenance
            or rec.verification_status == "REJECTED"
            or src.global_patient_id != patient
            or src.branch_id != rec.branch_id
            or src.laboratory_id != rec.laboratory_id
        ):
            raise HTTPException(403, "Invalid document source.")
        if src.source_type != "PATIENT_UPLOAD" and not rec.released_at:
            raise HTTPException(403, "Unreleased source.")
        if src.source_type == "LAB":
            if (
                not rec.laboratory_id
                or not rec.linked_report_id
                or not rec.linked_order_id
            ):
                raise HTTPException(403, "Invalid laboratory source.")
            if rec.branch_id is None and await active_lab_publisher(
                s, actor, rec.laboratory_id, lock
            ):
                roles.add("LABORATORY")
        role, consent = await require_consent(
            s,
            patient,
            actor,
            rec.id,
            document_roles=roles,
            lab_id=rec.laboratory_id,
            lock=lock,
        )
        return provenance, role, consent

    async def context(s, patient, document, actor, lock=False):
        await rls(s, patient)
        fresh = await s.get(
            User,
            actor.id,
            populate_existing=True,
            with_for_update={"read": True} if lock else None,
        )
        if not fresh or not fresh.is_active:
            raise HTTPException(403, "Inactive account.")
        stmt = (
            select(PHRMedicalDocument, PHRMedicalRecord, PHRRecordSource)
            .join(PHRMedicalRecord, PHRMedicalDocument.record_id == PHRMedicalRecord.id)
            .join(PHRRecordSource, PHRMedicalRecord.source_id == PHRRecordSource.id)
            .where(
                PHRMedicalDocument.id == document,
                PHRMedicalDocument.global_patient_id == patient,
                PHRMedicalRecord.global_patient_id == patient,
                PHRMedicalDocument.deleted_at.is_(None),
            )
            .execution_options(populate_existing=True)
        )
        result = (
            await s.execute(
                stmt.with_for_update(
                    read=True, of=(PHRMedicalDocument, PHRMedicalRecord)
                )
                if lock
                else stmt
            )
        ).one_or_none()
        if not result:
            raise HTTPException(404, "Document unavailable.")
        doc, rec, src = result
        provenance, role, consent = await source_access(
            s, fresh, patient, rec, src, lock
        )
        if provenance != doc.provenance or doc.verification_status == "REJECTED":
            raise HTTPException(403, "Invalid document provenance.")
        row = await s.get(
            PHRVaultObject,
            document,
            populate_existing=True,
            with_for_update={"read": True} if lock else None,
        )
        if row and row.state != "STORED":
            raise HTTPException(409, "Document storage is pending.")
        if not row and (
            doc.wrapped_dek_b64 == "vault2" or doc.object_key.startswith("vault2/")
        ):
            raise HTTPException(409, "Document envelope unavailable.")
        if doc.malware_scan_status != Verdict.CLEAN:
            raise HTTPException(409, "Clean scan required.")
        return doc, rec, row, role, consent

    async def authorized(s, patient, document, actor, lock=False):
        try:
            return await context(s, patient, document, actor, lock)
        except HTTPException:
            await audit(
                s,
                patient,
                actor,
                "DOCUMENT_DENIED",
                role="USER",
                outcome="DENIED",
                document_id=document,
            )
            await s.commit()
            raise

    async def publish(s, patient, document, actor):
        v = configured()
        await rls(s, patient)
        row = await s.get(
            PHRVaultObject, document, populate_existing=True, with_for_update=True
        )
        doc = await s.get(PHRMedicalDocument, document, populate_existing=True)
        if not row or not doc or doc.deleted_at:
            raise HTTPException(409, "Upload unavailable.")
        if row.state == "STAGED" and row.staged is not None:
            rec = await s.get(PHRMedicalRecord, doc.record_id)
            env = manifest(doc, rec, row)
            if sha(row.staged) != env.cipher_digest:
                raise HTTPException(409, "Invalid staged ciphertext.")
            await io(lambda: v.store_for(env.binding.tenant).put(env.key, row.staged))
            row.state, row.staged = "STORED", None
        if row.state != "STORED":
            raise HTTPException(409, "Upload awaiting reconciliation.")
        receipt = {
            "document_id": str(doc.id),
            "record_id": str(doc.record_id),
            "provenance": doc.provenance,
            "sha256_digest": doc.sha256_digest,
            "verification_status": doc.verification_status,
            "scan_status": doc.malware_scan_status,
        }
        await s.commit()
        return receipt

    @app.get("/phr/patients/{patient_id}/documents")
    async def list_own_documents(
        patient_id: UUID,
        response: Response,
        offset: int = Query(0, ge=0),
        actor: User = Depends(auth),
        s: AsyncSession = Depends(db),
    ):
        configured()
        if actor.global_patient_id != patient_id:
            raise HTTPException(403, "Patient ownership required.")
        await rls(s, patient_id)
        doc = PHRMedicalDocument
        record = PHRMedicalRecord
        selected = await s.execute(
            select(
                doc.id.label("document_id"), doc.record_id, record.title,
                record.record_date, doc.provenance, doc.verification_status,
                doc.malware_scan_status.label("scan_status"), doc.content_type,
                doc.file_size_bytes,
            )
            .join(record, record.id == doc.record_id)
            .where(doc.global_patient_id == patient_id,
                   record.global_patient_id == patient_id, doc.deleted_at.is_(None),
                   record.current_version == doc.version_number)
            .order_by(record.record_date.desc(), doc.id)
            .offset(offset).limit(25)
        )
        items = [dict(row) for row in selected.mappings()]
        await audit(s, patient_id, actor, "DOCUMENT_LIST", role="PATIENT")
        await s.commit()
        response.headers["Cache-Control"] = "no-store"
        return items

    @app.post("/phr/patients/{patient_id}/documents/upload", status_code=201)
    async def upload(
        patient_id: UUID,
        body: Upload,
        idempotency_key: UUID = Header(),
        actor: User = Depends(auth),
        s: AsyncSession = Depends(db),
    ):
        v = configured()
        await rls(s, patient_id)
        gp = await s.get(GlobalPatient, patient_id)
        if not gp or (body.record_id is None and actor.global_patient_id != patient_id):
            raise HTTPException(403, "Patient ownership required.")
        rec = None
        provenance = "PATIENT_UPLOADED"
        if body.record_id:
            rec = await s.get(
                PHRMedicalRecord, body.record_id, with_for_update={"read": True}
            )
            if not rec or rec.global_patient_id != patient_id:
                raise HTTPException(404, "Source unavailable.")
            src = await s.get(PHRRecordSource, rec.source_id)
            if not src:
                raise HTTPException(404, "Source unavailable.")
            provenance, role, _ = await source_access(
                s, actor, patient_id, rec, src, True
            )
            if not (
                (
                    role == "DOCTOR"
                    and provenance == "DOCTOR_AUTHORED"
                    and src.author_user_id == actor.id
                )
                or (role == "LABORATORY" and provenance == "LAB_SIGNED")
            ):
                raise HTTPException(403, "Source publisher required.")
        if len(body.file_base64) > 4 * ((v.max_bytes + 2) // 3):
            raise HTTPException(413, "Document exceeds configured limit.")
        try:
            data = base64.b64decode(body.file_base64, validate=True)
        except (ValueError, binascii.Error):
            raise HTTPException(422, "Invalid document encoding.") from None
        mime = body.content_type.lower().strip()
        if body.filename is not None:
            suffixes = {
                "application/pdf": (".pdf",),
                "image/jpeg": (".jpg", ".jpeg"),
                "image/png": (".png",),
            }
            if not body.filename.lower().endswith(suffixes.get(mime, ())):
                raise HTTPException(422, "Filename extension and content type differ.")
        digest = validate_upload_bytes(mime, data, v.max_bytes)
        if rec is not None and provenance == "LAB_SIGNED":
            signed = await s.scalar(
                select(PHRMedicalRecordVersion).where(
                    PHRMedicalRecordVersion.record_id == rec.id,
                    PHRMedicalRecordVersion.version_number == rec.current_version,
                )
            )
            if not signed or not signed.signature_hex or signed.sha256_digest != digest:
                raise HTTPException(
                    409, "Attachment must match the released signed report."
                )
        fingerprint = sha(
            (body.model_dump_json(exclude={"file_base64"}) + digest).encode()
        )
        lock_id = int.from_bytes(
            hashlib.sha256(
                patient_id.bytes + actor.id.bytes + idempotency_key.bytes
            ).digest()[:8],
            signed=True,
        )
        await s.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": lock_id})
        old = await s.scalar(
            select(PHRVaultObject).where(
                PHRVaultObject.global_patient_id == patient_id,
                PHRVaultObject.actor_id == actor.id,
                PHRVaultObject.request_id == idempotency_key,
            )
        )
        if old:
            if old.request_digest != fingerprint:
                raise HTTPException(
                    409, "Idempotency key already used for different content."
                )
            return await publish(s, patient_id, old.document_id, actor)
        verdict = await io(scan, v.scanner, data)
        if verdict == Verdict.INFECTED:
            await audit(
                s, patient_id, actor, "DOCUMENT_INFECTED", role="USER", outcome="DENIED"
            )
            await s.commit()
            raise HTTPException(422, "Document rejected by scanner.")
        if rec is None:
            src = PHRRecordSource(
                source_type="PATIENT_UPLOAD",
                provider_name="Patient Self-Upload",
                author_user_id=actor.id,
            )
            s.add(src)
            await s.flush()
            rec = PHRMedicalRecord(
                global_patient_id=patient_id,
                permanent_patient_id=gp.permanent_patient_id,
                source_id=src.id,
                category=body.category,
                title=body.title.strip(),
                record_date=body.record_date or datetime.now(timezone.utc),
                verification_status="UNVERIFIED",
            )
            s.add(rec)
            await s.flush()
            s.add(
                PHRMedicalRecordVersion(
                    record_id=rec.id,
                    global_patient_id=patient_id,
                    version_number=1,
                    author_user_id=actor.id,
                    change_reason="Patient document upload",
                    structured_summary={"provenance": provenance},
                    sha256_digest=digest,
                )
            )
        document = uuid4()
        binding = DocumentBinding(
            rec.laboratory_id or patient_id,
            patient_id,
            document,
            rec.id,
            rec.current_version,
            provenance,
            mime,
            len(data),
            digest,
        )
        env, ciphertext = await io(v.seal, binding, data)
        doc = PHRMedicalDocument(
            id=document,
            global_patient_id=patient_id,
            record_id=rec.id,
            version_number=rec.current_version,
            object_key=env.key,
            content_type=mime,
            file_size_bytes=len(data),
            sha256_digest=digest,
            nonce_b64=env.nonce,
            wrapped_dek_b64="vault2",
            malware_scan_status=verdict,
            provenance=provenance,
            verification_status="UNVERIFIED",
        )
        s.add(doc)
        await s.flush()
        s.add(
            PHRVaultObject(
                document_id=document,
                global_patient_id=patient_id,
                actor_id=actor.id,
                request_id=idempotency_key,
                request_digest=fingerprint,
                capsule=env.capsule,
                cipher_digest=env.cipher_digest,
                staged=ciphertext,
                state="STAGED",
                retain_until=datetime.now(timezone.utc) + v.retention,
            )
        )
        await audit(
            s,
            patient_id,
            actor,
            "DOCUMENT_UPLOAD",
            doc,
            role="PATIENT" if not body.record_id else role,
        )
        await s.commit()  # Durable encrypted outbox precedes every external write.
        return await publish(s, patient_id, document, actor)

    def release_scope(request, doc, rec, actor, role, consent):
        return ReleaseScope(
            doc.global_patient_id,
            rec.laboratory_id or doc.global_patient_id,
            doc.id,
            actor.id,
            request.state.session_id,
            role,
            consent.id if consent else None,
            consent.consent_version if consent else None,
            consent.purpose if consent else "Patient self-download",
        )

    @app.post(
        "/phr/patients/{patient_id}/documents/{document_id}/download-authorization"
    )
    async def grant(
        request: Request,
        patient_id: UUID,
        document_id: UUID,
        response: Response,
        actor: User = Depends(auth),
        s: AsyncSession = Depends(db),
    ):
        configured()
        doc, rec, _, role, consent = await authorized(
            s, patient_id, document_id, actor, True
        )
        token = release_scope(request, doc, rec, actor, role, consent).issue()
        await audit(s, patient_id, actor, "DOWNLOAD_AUTHORIZATION", doc, role, consent)
        await s.commit()
        response.headers["Cache-Control"] = "no-store"
        return {"token": token, "expires_in": 60}

    @app.get("/phr/patients/{patient_id}/documents/{document_id}/download")
    async def download(
        request: Request,
        patient_id: UUID,
        document_id: UUID,
        x_document_token: str = Header(default=""),
        actor: User = Depends(auth),
        s: AsyncSession = Depends(db),
    ):
        v = configured()
        doc, rec, row, role, consent = await authorized(
            s, patient_id, document_id, actor
        )
        try:

            def require_token(doc, rec, role, consent):
                if (
                    consent
                    and consent.expires_at
                    and consent.expires_at <= datetime.now(timezone.utc)
                ):
                    raise HTTPException(403, "Document consent expired.")
                try:
                    return release_scope(
                        request, doc, rec, actor, role, consent
                    ).verify(x_document_token)
                except ValueError:
                    raise HTTPException(403, "Valid document grant required.") from None

            grant_id = require_token(doc, rec, role, consent)
            if await s.get(PHRAccessLog, grant_id):
                raise HTTPException(403, "Download grant already used.")
            legacy_metadata = (
                doc.object_key,
                doc.nonce_b64,
                doc.wrapped_dek_b64,
                doc.sha256_digest,
                doc.content_type,
                doc.file_size_bytes,
                doc.version_number,
                doc.provenance,
            )
            if row:
                original = manifest(doc, rec, row)
                plaintext = await io(v.open, original)
            else:
                if (
                    doc.encryption_alg != "AES-256-GCM"
                    or not 0 < doc.file_size_bytes <= v.max_bytes
                ):
                    raise HTTPException(409, "Invalid legacy metadata.")
                plaintext = await io(
                    load_and_verify_phr_object,
                    patient_id,
                    doc.object_key,
                    doc.wrapped_dek_b64,
                    doc.sha256_digest,
                    doc.nonce_b64,
                )
                if (
                    len(plaintext) != doc.file_size_bytes
                    or validate_upload_bytes(doc.content_type, plaintext, v.max_bytes)
                    != doc.sha256_digest
                    or await io(scan, v.scanner, plaintext) != Verdict.CLEAN
                ):
                    raise HTTPException(409, "Legacy document verification required.")
            # READ COMMITTED fresh snapshots, then shared row locks through the audit commit.
            final, latest, current, role, consent = await context(
                s, patient_id, document_id, actor, True
            )
            # Serialize only redemption of this grant, including the append-only audit commit.
            await s.execute(
                text("SELECT pg_advisory_xact_lock(:key)"),
                {"key": int.from_bytes(grant_id.bytes[:8], signed=True)},
            )
            if await s.get(PHRAccessLog, grant_id):
                raise HTTPException(403, "Download grant already used.")
            session_expires = await s.scalar(
                select(UserSession.expires_at)
                .where(
                    UserSession.id == request.state.session_id,
                    UserSession.user_id == actor.id,
                    UserSession.is_revoked.is_(False),
                    UserSession.expires_at > datetime.now(timezone.utc),
                )
                .with_for_update(read=True)
            )
            bearer = request.headers.get("authorization", "")
            access_token = (
                bearer[7:]
                if bearer.lower().startswith("bearer ")
                else request.cookies.get("access_token", "")
            )
            if (
                not session_expires
                or session_expires <= datetime.now(timezone.utc)
                or decode_access_token(access_token) is None
            ):
                raise HTTPException(401, "Session expired.")
            if row and (not current or manifest(final, latest, current) != original):
                raise HTTPException(409, "Document changed during retrieval.")
            if not row and (
                current
                or legacy_metadata
                != (
                    final.object_key,
                    final.nonce_b64,
                    final.wrapped_dek_b64,
                    final.sha256_digest,
                    final.content_type,
                    final.file_size_bytes,
                    final.version_number,
                    final.provenance,
                )
            ):
                raise HTTPException(409, "Legacy metadata changed during retrieval.")
            if sha(plaintext) != final.sha256_digest:
                raise HTTPException(409, "Document digest changed.")
            require_token(final, latest, role, consent)
            await audit(
                s,
                patient_id,
                actor,
                "DOCUMENT_DOWNLOAD",
                final,
                role,
                consent,
                event_id=grant_id,
            )
            await s.commit()
            return Response(
                plaintext,
                media_type=final.content_type,
                headers={
                    "Cache-Control": "no-store",
                    "Content-Disposition": "attachment",
                    "X-Content-Type-Options": "nosniff",
                },
            )
        except (HTTPException, ValueError) as exc:
            await audit(
                s, patient_id, actor, "DOCUMENT_DENIED", doc, role, consent, "DENIED"
            )
            await s.commit()
            if isinstance(exc, HTTPException):
                raise
            raise HTTPException(409, "Document verification failed.") from None

    @app.post("/phr/patients/{patient_id}/documents/{document_id}/rescan")
    async def rescan(
        patient_id: UUID,
        document_id: UUID,
        actor: User = Depends(auth),
        s: AsyncSession = Depends(db),
    ):
        v = configured()
        if actor.global_patient_id != patient_id:
            raise HTTPException(403, "Patient owner required.")
        await rls(s, patient_id)
        doc = await s.get(PHRMedicalDocument, document_id, with_for_update=True)
        row = await s.get(PHRVaultObject, document_id)
        if not doc or doc.deleted_at or not row or row.state != "STORED":
            raise HTTPException(404, "Document unavailable.")
        if doc.malware_scan_status in (Verdict.PENDING, Verdict.UNAVAILABLE):
            rec = await s.get(PHRMedicalRecord, doc.record_id)
            data = await io(v.open, manifest(doc, rec, row))
            doc.malware_scan_status = await io(scan, v.scanner, data)
            if doc.malware_scan_status == Verdict.INFECTED:
                doc.verification_status = "REJECTED"
            await audit(s, patient_id, actor, "DOCUMENT_RESCAN", doc)
        await s.commit()
        return {"scan_status": doc.malware_scan_status}

    @app.delete("/phr/patients/{patient_id}/documents/{document_id}")
    async def delete(
        patient_id: UUID,
        document_id: UUID,
        actor: User = Depends(auth),
        s: AsyncSession = Depends(db),
    ):
        v = configured()
        if actor.global_patient_id != patient_id:
            raise HTTPException(403, "Patient owner required.")
        await rls(s, patient_id)
        doc = await s.get(PHRMedicalDocument, document_id, with_for_update=True)
        row = await s.get(PHRVaultObject, document_id, with_for_update=True)
        if not row or not doc:
            raise HTTPException(404, "Document unavailable.")
        if (
            doc.provenance != "PATIENT_UPLOADED"
            or row.legal_hold
            or row.retain_until > datetime.now(timezone.utc)
        ):
            raise HTTPException(409, "Document retention prevents deletion.")
        if row.state != "PURGED":
            doc.deleted_at = doc.deleted_at or datetime.now(timezone.utc)
            row.state, row.staged = "DELETE_PENDING", None
            await audit(s, patient_id, actor, "DOCUMENT_DELETE_REQUEST", doc)
            await s.commit()
            await rls(s, patient_id)
            row = await s.get(
                PHRVaultObject,
                document_id,
                with_for_update=True,
                populate_existing=True,
            )
            if row is None:
                raise HTTPException(409, "Missing deletion intent.")
            if row.state != "PURGED":
                if row.legal_hold or row.retain_until > datetime.now(timezone.utc):
                    raise HTTPException(409, "Document retention prevents deletion.")
                await io(lambda: v.store_for(patient_id).purge(doc.object_key))
                row.state, row.capsule = "PURGED", {}
                await audit(s, patient_id, actor, "DOCUMENT_PURGE", doc)
                await s.commit()
        return Response(status_code=204)
