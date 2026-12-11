import hashlib
import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import Callable, Optional
from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user as get_auth_user
from app.core.config import INSECURE_DEFAULT_SECRET, settings
from app.core.database import get_db as platform_db
from app.models.diagnostic import DiagnosticReport, OrderStatus, ReportStatus, TestOrder
from app.models.laboratory import LaboratoryMembership, LaboratoryRole
from app.models.patient import GlobalPatient, LabPatientRecord
from app.models.user import User
from app.phr.models import (
    PHRAccessLog,
    PHRConsentGrant,
    PHRMedicalDocument,
    PHRMedicalRecord,
    PHRMedicalRecordVersion,
    PHRRecordSource,
    PHRVaultObject,
)
from app.phr.documents import active_lab_publisher, register_documents
from app.phr.vault import Vault


class LabReportLinkRequest(BaseModel):
    report_id: uuid.UUID
    laboratory_id: uuid.UUID
    branch_id: Optional[uuid.UUID] = None
    title: str = Field(min_length=2, max_length=255)


class DoctorRecordCreateRequest(BaseModel):
    category: str = Field(pattern="^(CONSULTATION|DIAGNOSIS|PRESCRIPTION|CLINICAL_NOTE|LAB_ORDER|FOLLOW_UP|REFERRAL|DISCHARGE_SUMMARY)$")
    title: str = Field(min_length=2, max_length=255)
    structured_summary: dict = Field(default_factory=dict)
    amend_record_id: Optional[uuid.UUID] = None
    change_reason: str = Field(default="Initial clinical entry", min_length=3, max_length=500)


class PHRConsentCreateRequest(BaseModel):
    grantee_user_id: uuid.UUID
    grantee_role: str = Field(pattern="^(DOCTOR|LABORATORY|GUARDIAN|EMERGENCY)$")
    laboratory_id: Optional[uuid.UUID] = None
    scope: str = Field(default="FULL_TIMELINE", pattern="^(FULL_TIMELINE|SINGLE_RECORD|EMERGENCY_SUMMARY)$")
    allowed_record_id: Optional[uuid.UUID] = None
    purpose: str = Field(min_length=5, max_length=255)
    duration_hours: int = Field(default=72, ge=1, le=720)


class PHRConsentRevokeRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=255)


class PHRVerifyRecordRequest(BaseModel):
    verification_status: str = Field(pattern="^(VERIFIED|REJECTED)$")


async def _set_patient_rls(session: AsyncSession, patient_id: uuid.UUID) -> None:
    await session.execute(
        text("SELECT set_config('app.current_patient_id', :pid, true)"),
        {"pid": str(patient_id)},
    )


def create_phr_app(
    session_factory: Callable[[], AsyncSession],
    audit_session_factory: Optional[Callable[[], AsyncSession]] = None,
    *, vault: Vault | None = None,
) -> FastAPI:
    """Isolated PHR-001 FastAPI application (uses real JWT/User auth; never mounted in production)."""
    if settings.ENVIRONMENT == "production" or (vault and settings.SECRET_KEY == INSECURE_DEFAULT_SECRET):
        raise ValueError("Sandbox environment and explicit token signing secret required")
    app = FastAPI(title="AAROGEN PHR-001 Longitudinal Record Sandbox", version="0.1.0-phr")
    denial_sf = audit_session_factory or session_factory

    async def get_db():
        async with session_factory() as s:
            try:
                yield s
            except Exception:
                await s.rollback()
                raise

    app.dependency_overrides[platform_db] = get_db

    async def _log_access(
        session: AsyncSession,
        *,
        patient_id: uuid.UUID,
        actor: User,
        actor_role: str,
        action: str,
        outcome: str,
        purpose: str,
        record_id: Optional[uuid.UUID] = None,
        document_id: Optional[uuid.UUID] = None,
        consent_id: Optional[uuid.UUID] = None,
        consent_version: Optional[int] = None,
        event_id: Optional[uuid.UUID] = None,
    ) -> None:
        session.add(
            PHRAccessLog(
                id=event_id or uuid.uuid4(),
                global_patient_id=patient_id,
                record_id=record_id,
                document_id=document_id,
                actor_user_id=actor.id,
                actor_role=actor_role,
                consent_id=consent_id,
                consent_version=consent_version,
                purpose=purpose,
                action=action,
                outcome=outcome,
            )
        )

    def lab_metadata_scope(consent):
        return (PHRMedicalRecord.laboratory_id == consent.laboratory_id,
                PHRRecordSource.laboratory_id == consent.laboratory_id, PHRRecordSource.source_type == "LAB",
                PHRMedicalRecord.branch_id.is_(None), PHRRecordSource.branch_id.is_(None),
                PHRMedicalRecord.released_at.is_not(None))

    async def _require_patient_or_consent(
        session: AsyncSession,
        patient_id: uuid.UUID,
        actor: User,
        record_id: Optional[uuid.UUID] = None,
        *, document_roles: set[str] | None = None, lab_id: uuid.UUID | None = None, lock: bool = False,
    ) -> tuple[str, Optional[PHRConsentGrant]]:
        if actor.global_patient_id == patient_id:
            return "PATIENT", None

        now = datetime.now(timezone.utc)
        stmt = select(PHRConsentGrant).where(
                    PHRConsentGrant.global_patient_id == patient_id,
                    PHRConsentGrant.grantee_user_id == actor.id,
                    PHRConsentGrant.status == "ACTIVE",
        ).execution_options(populate_existing=True)
        if lock:
            stmt = stmt.with_for_update(read=True)
        consents = (await session.scalars(stmt)).all()

        for c in consents:
            if c.grantee_role == "DOCTOR" and not (actor.is_doctor and actor.is_doctor_verified):
                continue
            if c.grantee_role == "LABORATORY" and document_roles is None:
                if not await active_lab_publisher(session, actor, c.laboratory_id, lock):
                    continue
                if record_id:
                    qualified = await session.scalar(select(PHRMedicalRecord.id).join(
                        PHRRecordSource, PHRRecordSource.id == PHRMedicalRecord.source_id
                    ).where(PHRMedicalRecord.id == record_id, *lab_metadata_scope(c)))
                    if not qualified:
                        continue
            if document_roles is not None and (c.grantee_role not in document_roles or
                    (c.grantee_role == "LABORATORY" and c.laboratory_id != lab_id)):
                continue
            if c.revoked_at is not None or (c.expires_at and c.expires_at <= now):
                continue
            if c.scope == "FULL_TIMELINE":
                return c.grantee_role, c
            if c.scope == "SINGLE_RECORD" and record_id and c.allowed_record_id == record_id:
                return c.grantee_role, c

        if document_roles is not None:
            raise HTTPException(status_code=403, detail="Active document consent required.")
        async with denial_sf() as ds:
            await _set_patient_rls(ds, patient_id)
            await _log_access(
                ds,
                patient_id=patient_id,
                actor=actor,
                actor_role="DOCTOR" if actor.is_doctor else "USER",
                action="ACCESS_DENIED",
                outcome="DENIED",
                purpose="Unauthorized record access attempt",
                record_id=record_id,
            )
            await ds.commit()
        raise HTTPException(status_code=403, detail="Explicit patient ownership or active consent required.")

    @app.get("/phr/patients/{patient_id}/timeline")
    async def get_patient_timeline(
        patient_id: uuid.UUID,
        category: Optional[str] = Query(default=None),
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        actor: User = Depends(get_auth_user),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_patient_rls(session, patient_id)
        role, consent = await _require_patient_or_consent(session, patient_id, actor)

        stmt = select(PHRMedicalRecord).where(PHRMedicalRecord.global_patient_id == patient_id)
        if role == "LABORATORY":
            stmt = stmt.join(PHRRecordSource, PHRRecordSource.id == PHRMedicalRecord.source_id).where(*lab_metadata_scope(consent))
        if category:
            stmt = stmt.where(PHRMedicalRecord.category == category)
        stmt = stmt.order_by(PHRMedicalRecord.record_date.desc()).limit(limit).offset(offset)
        records = (await session.execute(stmt)).scalars().all()

        await _log_access(
            session,
            patient_id=patient_id,
            actor=actor,
            actor_role=role,
            action="TIMELINE_VIEW",
            outcome="ALLOWED",
            purpose=consent.purpose if consent else "Patient timeline self-view",
            consent_id=consent.id if consent else None,
            consent_version=consent.consent_version if consent else None,
        )
        await session.commit()

        return {
            "patient_id": str(patient_id),
            "count": len(records),
            "items": [
                {
                    "record_id": str(r.id),
                    "date": r.record_date.isoformat(),
                    "category": r.category,
                    "title": r.title,
                    "verification_status": r.verification_status,
                    "current_version": r.current_version,
                    "laboratory_id": str(r.laboratory_id) if r.laboratory_id else None,
                }
                for r in records
            ],
        }

    @app.get("/phr/patients/{patient_id}/records/{record_id}")
    async def get_record_detail(
        patient_id: uuid.UUID,
        record_id: uuid.UUID,
        actor: User = Depends(get_auth_user),
        session: AsyncSession = Depends(get_db),
    ):
        await _set_patient_rls(session, patient_id)
        role, consent = await _require_patient_or_consent(session, patient_id, actor, record_id=record_id)
        rec = (
            await session.execute(
                select(PHRMedicalRecord).where(PHRMedicalRecord.id == record_id, PHRMedicalRecord.global_patient_id == patient_id)
            )
        ).scalar_one_or_none()
        if not rec:
            raise HTTPException(status_code=404, detail="Medical record not found.")

        versions = (
            await session.execute(
                select(PHRMedicalRecordVersion).where(PHRMedicalRecordVersion.record_id == rec.id).order_by(PHRMedicalRecordVersion.version_number.asc())
            )
        ).scalars().all()

        await _log_access(
            session,
            patient_id=patient_id,
            actor=actor,
            actor_role=role,
            action="RECORD_VIEW",
            outcome="ALLOWED",
            purpose=consent.purpose if consent else "Patient record detail view",
            record_id=rec.id,
            consent_id=consent.id if consent else None,
            consent_version=consent.consent_version if consent else None,
        )
        await session.commit()
        return {
            "record_id": str(rec.id),
            "permanent_patient_id": rec.permanent_patient_id,
            "category": rec.category,
            "title": rec.title,
            "verification_status": rec.verification_status,
            "current_version": rec.current_version,
            "versions": [
                {"version_number": v.version_number, "is_amendment": v.is_amendment, "sha256_digest": v.sha256_digest, "change_reason": v.change_reason}
                for v in versions
            ],
        }

    register_documents(app, vault, get_auth_user, get_db, _require_patient_or_consent, _log_access, _set_patient_rls)

    @app.post("/phr/patients/{patient_id}/records/laboratory", status_code=201)
    async def link_released_lab_report(
        patient_id: uuid.UUID,
        body: LabReportLinkRequest,
        actor: User = Depends(get_auth_user),
        session: AsyncSession = Depends(get_db),
    ):
        # Must be active Pathologist or Lab Admin at body.laboratory_id
        mem = (
            await session.execute(
                select(LaboratoryMembership).where(
                    LaboratoryMembership.user_id == actor.id,
                    LaboratoryMembership.laboratory_id == body.laboratory_id,
                    LaboratoryMembership.is_active == True,
                    LaboratoryMembership.role.in_([LaboratoryRole.PATHOLOGIST, LaboratoryRole.LAB_ADMIN]),
                )
            )
        ).scalar_one_or_none()
        if not mem:
            raise HTTPException(status_code=403, detail="Authorized laboratory publisher required.")

        await session.execute(text("SELECT set_config('app.current_tenant_id', :tid, true)"), {"tid": str(body.laboratory_id)})
        rep = await session.get(DiagnosticReport, body.report_id)
        if not rep or rep.tenant_id != body.laboratory_id:
            raise HTTPException(status_code=404, detail="Diagnostic report not found in laboratory.")
        order = await session.get(TestOrder, rep.order_id)
        if not order or order.status != OrderStatus.COMPLETED or rep.status not in {ReportStatus.FINAL, ReportStatus.AMENDED} or not rep.signature_ed25519:
            raise HTTPException(status_code=409, detail="Preliminary, rejected, or unreleased reports cannot be published to PHR.")
        owner = await session.get(LabPatientRecord, order.lab_patient_record_id)
        if not owner or owner.tenant_id != body.laboratory_id or owner.global_patient_id != patient_id:
            raise HTTPException(status_code=403, detail="Report patient and tenant must match.")

        gp = await session.get(GlobalPatient, patient_id)
        if not gp or not gp.permanent_patient_id:
            raise HTTPException(status_code=404, detail="Global patient not found.")

        await _set_patient_rls(session, patient_id)
        src = PHRRecordSource(
            source_type="LAB",
            provider_name="Verified Diagnostic Laboratory",
            laboratory_id=body.laboratory_id,
            branch_id=body.branch_id,
            author_user_id=actor.id,
        )
        session.add(src)
        await session.flush()

        rec = PHRMedicalRecord(
            global_patient_id=patient_id,
            permanent_patient_id=gp.permanent_patient_id,
            source_id=src.id,
            laboratory_id=body.laboratory_id,
            branch_id=body.branch_id,
            category="LAB_REPORT",
            title=body.title.strip(),
            record_date=rep.signed_at or datetime.now(timezone.utc),
            released_at=rep.signed_at or datetime.now(timezone.utc),
            verification_status="VERIFIED",
            linked_report_id=rep.id,
            linked_order_id=rep.order_id,
            is_locked=True,
        )
        session.add(rec)
        await session.flush()
        ver = PHRMedicalRecordVersion(
            record_id=rec.id,
            global_patient_id=patient_id,
            version_number=1,
            author_user_id=actor.id,
            change_reason="Released signed laboratory report",
            structured_summary={"report_id": str(rep.id), "order_id": str(rep.order_id)},
            sha256_digest=rep.content_sha256,
            signature_hex=rep.signature_ed25519,
        )
        session.add(ver)
        await session.commit()
        return {"record_id": str(rec.id), "verification_status": rec.verification_status, "sha256_digest": ver.sha256_digest}

    @app.post("/phr/patients/{patient_id}/records/doctor", status_code=201)
    async def create_or_amend_doctor_record(
        patient_id: uuid.UUID,
        body: DoctorRecordCreateRequest,
        actor: User = Depends(get_auth_user),
        session: AsyncSession = Depends(get_db),
    ):
        if not (actor.is_doctor and actor.is_doctor_verified):
            raise HTTPException(status_code=403, detail="Only authorized doctors may create doctor-originated clinical records.")
        gp = await session.get(GlobalPatient, patient_id)
        if not gp or not gp.permanent_patient_id:
            raise HTTPException(status_code=404, detail="Global patient not found.")

        await _set_patient_rls(session, patient_id)
        role, consent = await _require_patient_or_consent(session, patient_id, actor, record_id=body.amend_record_id,
                                                         document_roles={"DOCTOR"}, lock=True)
        if role != "DOCTOR":
            raise HTTPException(status_code=403, detail="Doctor consent required.")
        digest = hashlib.sha256(json.dumps(body.structured_summary, sort_keys=True).encode("utf-8")).hexdigest()

        if body.amend_record_id:
            rec = (
                await session.execute(
                    select(PHRMedicalRecord).where(PHRMedicalRecord.id == body.amend_record_id, PHRMedicalRecord.global_patient_id == patient_id).with_for_update()
                )
            ).scalar_one_or_none()
            if not rec:
                raise HTTPException(status_code=404, detail="Record to amend not found.")
            source = await session.get(PHRRecordSource, rec.source_id)
            if not source or source.source_type != "DOCTOR" or source.author_user_id != actor.id:
                raise HTTPException(status_code=403, detail="Only the original doctor may amend this source.")
            rec.current_version += 1
            ver = PHRMedicalRecordVersion(
                record_id=rec.id,
                global_patient_id=patient_id,
                version_number=rec.current_version,
                author_user_id=actor.id,
                change_reason=body.change_reason,
                structured_summary=body.structured_summary,
                sha256_digest=digest,
                is_amendment=True,
            )
            session.add(ver)
            await _log_access(session, patient_id=patient_id, actor=actor, actor_role="DOCTOR", action="DOCTOR_RECORD_AMEND",
                              outcome="ALLOWED", purpose="Clinical amendment", record_id=rec.id,
                              consent_id=consent.id if consent else None)
            await session.commit()
            return {"record_id": str(rec.id), "version_number": ver.version_number, "is_amendment": True}

        src = PHRRecordSource(source_type="DOCTOR", provider_name=actor.full_name, author_user_id=actor.id)
        session.add(src)
        await session.flush()
        now = datetime.now(timezone.utc)
        rec = PHRMedicalRecord(
            global_patient_id=patient_id,
            permanent_patient_id=gp.permanent_patient_id,
            source_id=src.id,
            category=body.category,
            title=body.title.strip(),
            record_date=now,
            released_at=now,
            verification_status="VERIFIED",
            is_locked=True,
        )
        session.add(rec)
        await session.flush()
        ver = PHRMedicalRecordVersion(
            record_id=rec.id,
            global_patient_id=patient_id,
            version_number=1,
            author_user_id=actor.id,
            change_reason=body.change_reason,
            structured_summary=body.structured_summary,
            sha256_digest=digest,
        )
        session.add(ver)
        await _log_access(
            session,
            patient_id=patient_id,
            actor=actor,
            actor_role="DOCTOR",
            action="DOCTOR_RECORD_CREATE",
            outcome="ALLOWED",
            purpose=consent.purpose if consent else "Authorized clinical documentation",
            record_id=rec.id,
            consent_id=consent.id if consent else None,
            consent_version=consent.consent_version if consent else None,
        )
        await session.commit()
        return {"record_id": str(rec.id), "version_number": 1, "verification_status": rec.verification_status}

    @app.post("/phr/patients/{patient_id}/consents", status_code=201)
    async def grant_phr_consent(
        patient_id: uuid.UUID,
        body: PHRConsentCreateRequest,
        actor: User = Depends(get_auth_user),
        session: AsyncSession = Depends(get_db),
    ):
        if actor.global_patient_id != patient_id:
            raise HTTPException(status_code=403, detail="Only the patient owner may grant PHR consent.")
        await _set_patient_rls(session, patient_id)
        c = PHRConsentGrant(
            global_patient_id=patient_id,
            grantee_user_id=body.grantee_user_id,
            grantee_role=body.grantee_role,
            laboratory_id=body.laboratory_id,
            scope=body.scope,
            allowed_record_id=body.allowed_record_id,
            purpose=body.purpose,
            granted_by_user_id=actor.id,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=body.duration_hours),
        )
        session.add(c)
        await session.flush()
        await _log_access(
            session,
            patient_id=patient_id,
            actor=actor,
            actor_role="PATIENT",
            action="CONSENT_GRANT",
            outcome="ALLOWED",
            purpose=body.purpose,
            consent_id=c.id,
            consent_version=c.consent_version,
        )
        await session.commit()
        return {"consent_id": str(c.id), "status": c.status}

    @app.post("/phr/patients/{patient_id}/consents/{consent_id}/revoke")
    async def revoke_phr_consent(
        patient_id: uuid.UUID,
        consent_id: uuid.UUID,
        body: PHRConsentRevokeRequest,
        actor: User = Depends(get_auth_user),
        session: AsyncSession = Depends(get_db),
    ):
        if actor.global_patient_id != patient_id:
            raise HTTPException(status_code=403, detail="Only the patient owner may revoke PHR consent.")
        await _set_patient_rls(session, patient_id)
        c = (
            await session.execute(
                select(PHRConsentGrant).where(PHRConsentGrant.id == consent_id, PHRConsentGrant.global_patient_id == patient_id)
            )
        ).scalar_one_or_none()
        if not c:
            raise HTTPException(status_code=404, detail="Consent grant not found.")
        c.status = "REVOKED"
        c.revoked_at = datetime.now(timezone.utc)
        c.revocation_reason = body.reason
        await _log_access(
            session,
            patient_id=patient_id,
            actor=actor,
            actor_role="PATIENT",
            action="CONSENT_REVOKE",
            outcome="ALLOWED",
            purpose=body.reason,
            consent_id=c.id,
            consent_version=c.consent_version,
        )
        await session.commit()
        return {"consent_id": str(c.id), "status": c.status}

    @app.post("/phr/patients/{patient_id}/records/{record_id}/verify")
    async def verify_uploaded_record(
        patient_id: uuid.UUID,
        record_id: uuid.UUID,
        body: PHRVerifyRecordRequest,
        actor: User = Depends(get_auth_user),
        session: AsyncSession = Depends(get_db),
    ):
        if not (actor.is_doctor and actor.is_doctor_verified):
            raise HTTPException(status_code=403, detail="Authorized clinician required to verify uploaded records.")
        await _set_patient_rls(session, patient_id)
        role, _ = await _require_patient_or_consent(session, patient_id, actor, record_id=record_id,
                                                   document_roles={"DOCTOR"}, lock=True)
        if role != "DOCTOR":
            raise HTTPException(status_code=403, detail="Doctor consent required.")
        rec = (
            await session.execute(
                select(PHRMedicalRecord).where(PHRMedicalRecord.id == record_id, PHRMedicalRecord.global_patient_id == patient_id)
            )
        ).scalar_one_or_none()
        if not rec:
            raise HTTPException(status_code=404, detail="Record not found.")
        source = await session.get(PHRRecordSource, rec.source_id)
        if not source or source.source_type != "PATIENT_UPLOAD":
            raise HTTPException(status_code=403, detail="Patient upload source required.")
        rec.verification_status = body.verification_status
        if body.verification_status == "VERIFIED":
            blocked = await session.scalar(select(PHRMedicalDocument.id).outerjoin(
                PHRVaultObject, PHRVaultObject.document_id == PHRMedicalDocument.id).where(
                PHRMedicalDocument.record_id == rec.id,
                PHRMedicalDocument.deleted_at.is_(None),
                (PHRMedicalDocument.malware_scan_status != "CLEAN") |
                (PHRMedicalDocument.wrapped_dek_b64 != "vault2") |
                PHRVaultObject.state.is_distinct_from("STORED"),
            ).limit(1))
            active_doc = await session.scalar(select(PHRMedicalDocument.id).where(
                PHRMedicalDocument.record_id == rec.id, PHRMedicalDocument.deleted_at.is_(None)).limit(1))
            if blocked or not active_doc:
                raise HTTPException(status_code=409, detail="Document security scan required.")
        await _log_access(
            session,
            patient_id=patient_id,
            actor=actor,
            actor_role="DOCTOR",
            action="VERIFY_RECORD",
            outcome="ALLOWED",
            purpose=f"Marked uploaded record {body.verification_status}",
            record_id=rec.id,
        )
        await session.commit()
        return {"record_id": str(rec.id), "verification_status": rec.verification_status}

    @app.get("/phr/patients/{patient_id}/access-history")
    async def get_phr_access_history(
        patient_id: uuid.UUID,
        actor: User = Depends(get_auth_user),
        session: AsyncSession = Depends(get_db),
    ):
        if actor.global_patient_id != patient_id:
            raise HTTPException(status_code=403, detail="Only the patient owner may view full PHR access history.")
        await _set_patient_rls(session, patient_id)
        logs = (
            await session.execute(
                select(PHRAccessLog).where(PHRAccessLog.global_patient_id == patient_id).order_by(PHRAccessLog.created_at.desc()).limit(100)
            )
        ).scalars().all()
        return [
            {"id": str(log_row.id), "action": log_row.action, "outcome": log_row.outcome, "actor_role": log_row.actor_role, "purpose": log_row.purpose}
            for log_row in logs
        ]

    return app
