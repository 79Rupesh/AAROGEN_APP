import base64
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fastapi import Body, APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import literal_column, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db, set_tenant_context
from app.api.deps import get_current_user
from app.models.audit import AuditEvent
from app.models.user import User
from app.models.laboratory import Laboratory, LaboratoryRole
from app.models.patient import GlobalPatient, LabPatientRecord
from app.models.diagnostic import DiagnosticReport, TestOrder
from app.models.consent import (
    ConsentGrant,
    ConsentStatus,
    ConsentScope,
    DoctorEncryptionKey,
    DoctorReportKeyCapsule,
)
from app.schemas.consent import (
    ConsentCreateRequest,
    ConsentResponse,
    PatientConsentDetailResponse,
    ConsentSharedReportItem,
    ConsentCapsulesUploadRequest,
    BreakGlassRequest,
)
from app.services.audit import record_audit_event
from app.core.security import extract_client_ip
from app.core.crypto import compute_blind_index, build_doctor_capsule_aad

router = APIRouter()


@router.post(
    "",
    response_model=ConsentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a consent-based cross-laboratory record sharing grant"
)
async def create_consent_grant(
    data: ConsentCreateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
) -> ConsentResponse:
    # 1. Verify target GlobalPatient exists
    gp = await session.get(GlobalPatient, data.global_patient_id)
    if not gp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Global patient identity not found")

    # 2. Verify requesting laboratory exists and is active
    req_lab = await session.get(Laboratory, data.requesting_tenant_id)
    if not req_lab or not req_lab.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Requesting laboratory not found or inactive")

    is_verified_patient = (
        current_user.global_patient_id is not None and
        current_user.global_patient_id == data.global_patient_id
    )

    active_memberships = [m for m in (current_user.memberships or []) if m.is_active and m.laboratory.is_active]
    clinical_lab_ids = [
        m.laboratory_id for m in active_memberships
        if m.role in {LaboratoryRole.LAB_ADMIN, LaboratoryRole.PATHOLOGIST}
    ]

    disclosing_lab: Optional[uuid.UUID] = None
    initial_status = ConsentStatus.PENDING

    if is_verified_patient:
        # Verified patient directly authorizes ACTIVE consent
        initial_status = ConsentStatus.ACTIVE
        # Find a disclosing lab where patient has a record (excluding requesting lab if possible)
        labs_res = await session.execute(select(Laboratory).where(Laboratory.is_active == True))
        for lab in labs_res.scalars().all():
            if lab.id == data.requesting_tenant_id:
                continue
            await set_tenant_context(session, lab.id)
            records = select(LabPatientRecord.id).where(LabPatientRecord.global_patient_id == gp.id)
            if data.order_id:
                records = records.join(TestOrder).where(TestOrder.id == data.order_id)
            rec_res = await session.execute(records.limit(1))
            if rec_res.scalar_one_or_none():
                disclosing_lab = lab.id
                break
        if not disclosing_lab:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No disclosing laboratory record found for this patient"
            )
    elif clinical_lab_ids:
        # Lab admin or pathologist may only initiate a PENDING consent request for a patient registered in their lab
        disclosing_lab = clinical_lab_ids[0]
        if disclosing_lab == data.requesting_tenant_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Requesting and disclosing laboratories must be distinct"
            )
        await set_tenant_context(session, disclosing_lab)
        rec_res = await session.execute(
            select(LabPatientRecord.id).where(LabPatientRecord.global_patient_id == data.global_patient_id).limit(1)
        )
        if not rec_res.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot initiate consent: patient has no record in your laboratory"
            )
        if data.order_id and not await session.scalar(select(TestOrder.id).join(LabPatientRecord).where(
            TestOrder.id == data.order_id, LabPatientRecord.global_patient_id == gp.id
        )):
            raise HTTPException(status_code=404, detail="Order unavailable for this patient and laboratory.")
        initial_status = ConsentStatus.PENDING
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the verified patient or an authorized disclosing laboratory clinician may initiate consent"
        )

    expires = datetime.now(timezone.utc) + timedelta(hours=data.duration_hours)
    grant = ConsentGrant(
        global_patient_id=data.global_patient_id,
        requesting_tenant_id=data.requesting_tenant_id,
        disclosing_tenant_id=disclosing_lab,
        scope=data.scope,
        order_id=data.order_id,
        re_encrypted_key_capsule=data.re_encrypted_key_capsule,
        status=initial_status,
        expires_at=expires
    )
    session.add(grant)
    await session.flush()

    await record_audit_event(
        session,
        event_type="CONSENT_GRANT_CREATED",
        user_id=current_user.id,
        laboratory_id=disclosing_lab,
        ip_address=extract_client_ip(request),
        user_agent=request.headers.get("user-agent"),
        details={
            "consent_id": str(grant.id),
            "global_patient_id": str(data.global_patient_id),
            "requesting_tenant_id": str(data.requesting_tenant_id),
            "status": initial_status.value,
            "scope": data.scope.value if hasattr(data.scope, "value") else str(data.scope),
        }
    )
    await session.commit()
    return grant


@router.get(
    "/me",
    response_model=List[PatientConsentDetailResponse],
    summary="List all consent requests and active/historical grants for the authenticated patient"
)
async def list_my_consents(
    response: Response,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
) -> List[PatientConsentDetailResponse]:
    response.headers["Cache-Control"] = "no-store"
    if not current_user.global_patient_id:
        return []

    now = datetime.now(timezone.utc)
    res = await session.execute(
        select(ConsentGrant)
        .where(ConsentGrant.global_patient_id == current_user.global_patient_id)
        .order_by(ConsentGrant.created_at.desc())
    )
    grants = res.scalars().all()

    items: List[PatientConsentDetailResponse] = []
    for g in grants:
        effective_status = g.status
        if g.status == ConsentStatus.ACTIVE and g.expires_at <= now:
            effective_status = ConsentStatus.EXPIRED

        disclosing_lab = await session.get(Laboratory, g.disclosing_tenant_id)
        requesting_lab = await session.get(Laboratory, g.requesting_tenant_id) if g.requesting_tenant_id else None
        doctor = await session.get(User, g.requesting_doctor_user_id) if g.requesting_doctor_user_id else None

        doc_key = None
        if doctor:
            dk_res = await session.execute(
                select(DoctorEncryptionKey)
                .where(DoctorEncryptionKey.user_id == doctor.id)
                .order_by(
                    (DoctorEncryptionKey.status == "ACTIVE").desc(),
                    DoctorEncryptionKey.key_version.desc(),
                )
                .limit(1)
            )
            doc_key = dk_res.scalar_one_or_none()

        shared_reports: List[ConsentSharedReportItem] = []
        if g.requesting_doctor_user_id and effective_status in {ConsentStatus.PENDING, ConsentStatus.ACTIVE}:
            await set_tenant_context(session, g.disclosing_tenant_id)
            rq = (
                select(DiagnosticReport, TestOrder)
                .join(TestOrder, DiagnosticReport.order_id == TestOrder.id)
                .join(LabPatientRecord, TestOrder.lab_patient_record_id == LabPatientRecord.id)
                .where(LabPatientRecord.global_patient_id == current_user.global_patient_id)
                .order_by(DiagnosticReport.signed_at.desc())
            )
            if g.scope != ConsentScope.FULL_HISTORY:
                rq = rq.where(TestOrder.id == g.order_id)
            r_rows = (await session.execute(rq)).all()

            existing_cap_report_ids = set()
            if doc_key and doc_key.status == "ACTIVE":
                cap_res = await session.execute(
                    select(DoctorReportKeyCapsule.report_id).where(
                        DoctorReportKeyCapsule.consent_grant_id == g.id,
                        DoctorReportKeyCapsule.doctor_key_id == doc_key.id,
                        DoctorReportKeyCapsule.is_revoked == False,
                    )
                )
                existing_cap_report_ids = set(cap_res.scalars().all())

            for rep, ord_obj in r_rows:
                shared_reports.append(
                    ConsentSharedReportItem(
                        report_id=rep.id,
                        order_id=ord_obj.id,
                        report_number=f"REP-{rep.id.hex[:8].upper()}",
                        order_number=ord_obj.order_number,
                        reported_at=rep.signed_at,
                        has_doctor_capsule=rep.id in existing_cap_report_ids,
                    )
                )

        items.append(
            PatientConsentDetailResponse(
                id=g.id,
                global_patient_id=g.global_patient_id,
                requesting_tenant_id=g.requesting_tenant_id,
                requesting_lab_name=requesting_lab.name if requesting_lab else None,
                requesting_doctor_user_id=g.requesting_doctor_user_id,
                requesting_doctor_name=doctor.full_name if doctor else None,
                requesting_doctor_verified=bool(doctor.is_doctor_verified) if doctor else False,
                requesting_doctor_clinic=doctor.doctor_clinic_name if doctor else None,
                requesting_doctor_public_key_b64=doc_key.public_key_b64 if (doc_key and doc_key.status == "ACTIVE") else None,
                requesting_doctor_key_fingerprint=doc_key.key_fingerprint if doc_key else None,
                requesting_doctor_key_version=doc_key.key_version if doc_key else None,
                requesting_doctor_key_id=doc_key.id if (doc_key and doc_key.status == "ACTIVE") else None,
                requesting_doctor_key_status=doc_key.status if doc_key else "NONE",
                shared_reports=shared_reports,
                disclosing_tenant_id=g.disclosing_tenant_id,
                disclosing_lab_name=disclosing_lab.name if disclosing_lab else "Unknown Laboratory",
                scope=g.scope,
                order_id=g.order_id,
                purpose=g.purpose,
                clinical_access=g.clinical_access,
                status=effective_status,
                expires_at=g.expires_at,
                revoked_at=g.revoked_at,
                rejected_at=g.rejected_at,
                created_at=g.created_at,
            )
        )
    return items


@router.get(
    "/me/history",
    summary="Retrieve auditable consent & doctor access history for the authenticated patient"
)
async def get_my_consent_history(
    response: Response,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    response.headers["Cache-Control"] = "no-store"
    if not current_user.global_patient_id:
        return []

    target_types = {
        "CONSENT_GRANT_CREATED",
        "CONSENT_GRANT_APPROVED",
        "CONSENT_GRANT_REJECTED",
        "CONSENT_GRANT_REVOKED",
        "DOCTOR_CONSENT_REQUESTED",
        "DOCTOR_REPORT_ACCESSED",
        "DOCTOR_KEY_CAPSULES_SHARED",
    }
    res = await session.execute(
        select(AuditEvent)
        .where(AuditEvent.event_type.in_(target_types),
               AuditEvent.details.op("->>")(literal_column("'global_patient_id'")) == str(current_user.global_patient_id))
        .order_by(AuditEvent.created_at.desc())
        .limit(100)
    )
    events = res.scalars().all()
    filtered = [
        {
            "id": str(ev.id),
            "event_type": ev.event_type,
            "created_at": ev.created_at.isoformat(),
            "details": ev.details or {},
        }
        for ev in events
    ]
    return filtered


@router.post(
    "/{consent_id}/approve",
    response_model=ConsentResponse,
    summary="Patient approval to activate a PENDING cross-laboratory or doctor consent grant"
)
async def approve_consent_grant(
    consent_id: uuid.UUID,
    request: Request,
    clinical_access: bool = Body(default=False, embed=True),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
) -> ConsentResponse:
    grant = await session.get(ConsentGrant, consent_id, with_for_update=True)
    if not grant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consent grant not found")

    if grant.requesting_doctor_user_id and grant.requesting_doctor_user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="A requesting doctor cannot approve their own consent request."
        )

    if not current_user.global_patient_id or current_user.global_patient_id != grant.global_patient_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the verified patient may approve and activate a consent grant"
        )

    if grant.status != ConsentStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot approve consent grant in status {grant.status.value}"
        )

    if grant.expires_at <= datetime.now(timezone.utc):
        grant.status = ConsentStatus.EXPIRED
        await session.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Consent request has expired")

    if clinical_access and (not grant.requesting_doctor_user_id or grant.scope != ConsentScope.FULL_HISTORY):
        raise HTTPException(status_code=422, detail="Clinical care requires a full-history doctor consent.")
    grant.clinical_access = clinical_access
    grant.status = ConsentStatus.ACTIVE
    await record_audit_event(
        session,
        event_type="CONSENT_GRANT_APPROVED",
        user_id=current_user.id,
        ip_address=extract_client_ip(request),
        user_agent=request.headers.get("user-agent"),
        details={
            "consent_id": str(grant.id),
            "global_patient_id": str(grant.global_patient_id),
            "requesting_doctor_user_id": str(grant.requesting_doctor_user_id) if grant.requesting_doctor_user_id else None,
        }
    )
    await session.commit()
    return grant


@router.post(
    "/{consent_id}/reject",
    response_model=ConsentResponse,
    summary="Patient rejection of a PENDING consent request"
)
async def reject_consent_grant(
    consent_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
) -> ConsentResponse:
    grant = await session.get(ConsentGrant, consent_id, with_for_update=True)
    if not grant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consent grant not found")

    if not current_user.global_patient_id or current_user.global_patient_id != grant.global_patient_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the verified patient may reject this consent request"
        )

    if grant.status != ConsentStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot reject consent grant in status {grant.status.value}"
        )

    grant.status = ConsentStatus.REJECTED
    grant.rejected_at = datetime.now(timezone.utc)
    await record_audit_event(
        session,
        event_type="CONSENT_GRANT_REJECTED",
        user_id=current_user.id,
        ip_address=extract_client_ip(request),
        user_agent=request.headers.get("user-agent"),
        details={
            "consent_id": str(grant.id),
            "global_patient_id": str(grant.global_patient_id),
            "requesting_doctor_user_id": str(grant.requesting_doctor_user_id) if grant.requesting_doctor_user_id else None,
        }
    )
    await session.commit()
    return grant


@router.post(
    "/{consent_id}/revoke",
    summary="Revoke cross-laboratory sharing consent"
)
async def revoke_consent_grant(
    consent_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    grant = await session.get(ConsentGrant, consent_id, with_for_update=True)
    if not grant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Consent grant not found"
        )

    # Verify authorization: user must be platform admin, active member of disclosing/requesting lab, or the patient
    is_authorized = current_user.is_platform_admin

    if not is_authorized and current_user.memberships:
        user_lab_ids = {m.laboratory_id for m in current_user.memberships if m.is_active and m.laboratory.is_active}
        if grant.disclosing_tenant_id in user_lab_ids or grant.requesting_tenant_id in user_lab_ids:
            is_authorized = True

    if not is_authorized:
        if current_user.global_patient_id and current_user.global_patient_id == grant.global_patient_id:
            is_authorized = True

    if not is_authorized:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to revoke this consent grant"
        )

    grant.status = ConsentStatus.REVOKED
    grant.revoked_at = datetime.now(timezone.utc)

    # Immediately revoke all doctor key capsules bound to this consent grant
    await session.execute(
        update(DoctorReportKeyCapsule)
        .where(DoctorReportKeyCapsule.consent_grant_id == grant.id)
        .values(is_revoked=True)
    )

    client_ip = extract_client_ip(request)
    user_agent = request.headers.get("user-agent")
    await record_audit_event(
        session,
        event_type="CONSENT_GRANT_REVOKED",
        user_id=current_user.id,
        ip_address=client_ip,
        user_agent=user_agent,
        details={
            "consent_id": str(grant.id),
            "global_patient_id": str(grant.global_patient_id),
            "revoked_by_admin": current_user.is_platform_admin
        }
    )
    await session.commit()
    return {"message": "Consent grant successfully revoked"}


@router.post(
    "/{consent_id}/capsules",
    summary="Upload patient-wrapped zero-knowledge key capsules for an approved doctor consent grant"
)
async def upload_doctor_key_capsules(
    consent_id: uuid.UUID,
    data: ConsentCapsulesUploadRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Stores recipient-specific encrypted DEK capsules created in the patient's browser.
    
    Zero-Knowledge Guarantee:
    - Backend never receives plaintext DEKs or patient private keys.
    - Capsules are cryptographically bound via AES-GCM AAD to consent, patient, doctor, report, and key version.
    """
    grant = await session.get(ConsentGrant, consent_id, with_for_update=True)
    if not grant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Consent grant not found")

    if not current_user.global_patient_id or current_user.global_patient_id != grant.global_patient_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the verified patient owner may upload key capsules for this consent grant.",
        )

    if not grant.requesting_doctor_user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This consent grant is not associated with a requesting doctor.",
        )

    now = datetime.now(timezone.utc)
    if grant.status != ConsentStatus.ACTIVE or grant.expires_at <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Consent grant must be ACTIVE and non-expired before sharing key capsules.",
        )

    await set_tenant_context(session, grant.disclosing_tenant_id)
    stored_count = 0

    for item in data.capsules:
        doc_key = await session.get(DoctorEncryptionKey, item.doctor_key_id)
        if (
            not doc_key
            or doc_key.user_id != grant.requesting_doctor_user_id
            or doc_key.status != "ACTIVE"
            or doc_key.key_version != item.doctor_key_version
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Doctor encryption key is missing, revoked, rotated, or version-mismatched.",
            )

        row = (
            await session.execute(
                select(DiagnosticReport, TestOrder, LabPatientRecord)
                .join(TestOrder, DiagnosticReport.order_id == TestOrder.id)
                .join(LabPatientRecord, TestOrder.lab_patient_record_id == LabPatientRecord.id)
                .where(
                    DiagnosticReport.id == item.report_id,
                    DiagnosticReport.tenant_id == grant.disclosing_tenant_id,
                    LabPatientRecord.global_patient_id == grant.global_patient_id,
                )
            )
        ).first()
        if not row:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Report does not belong to this patient and disclosing laboratory.",
            )
        rep, order, _ = row
        from app.booking.versioning import visibility
        await visibility(session,rep.tenant_id,rep.order_id,rep.id,protect=True)

        if grant.scope != ConsentScope.FULL_HISTORY and (grant.scope != ConsentScope.SINGLE_ORDER or order.id != grant.order_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Report is outside the authorized SINGLE_ORDER consent scope.",
            )

        try:
            enc_dek_bytes = base64.b64decode(item.encrypted_dek, validate=True)
            nonce_bytes = base64.b64decode(item.nonce, validate=True)
            eph_pub_bytes = base64.b64decode(item.ephemeral_public_key, validate=True)
        except Exception:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid base64 encoding in key capsule.")

        if len(enc_dek_bytes) != 48 or len(nonce_bytes) != 12 or len(eph_pub_bytes) != 32:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Malformed key capsule field lengths (expected 48-byte encrypted DEK, 12-byte nonce, 32-byte ephemeral key).",
            )

        expected_aad = build_doctor_capsule_aad(
            consent_id=grant.id,
            global_patient_id=grant.global_patient_id,
            doctor_user_id=grant.requesting_doctor_user_id,
            report_id=rep.id,
            doctor_key_version=doc_key.key_version,
            doctor_key_fingerprint=doc_key.key_fingerprint,
        )
        if item.aad_context != expected_aad:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Key capsule AAD context does not match canonical authorization binding.",
            )

        existing = (
            await session.execute(
                select(DoctorReportKeyCapsule).where(
                    DoctorReportKeyCapsule.consent_grant_id == grant.id,
                    DoctorReportKeyCapsule.report_id == rep.id,
                    DoctorReportKeyCapsule.doctor_key_id == doc_key.id,
                )
            )
        ).scalar_one_or_none()

        if existing:
            existing.encrypted_dek = item.encrypted_dek
            existing.nonce = item.nonce
            existing.ephemeral_public_key = item.ephemeral_public_key
            existing.aad_context = expected_aad
            existing.doctor_key_version = doc_key.key_version
            existing.patient_key_version = item.patient_key_version
            existing.is_revoked = False
        else:
            session.add(
                DoctorReportKeyCapsule(
                    consent_grant_id=grant.id,
                    report_id=rep.id,
                    global_patient_id=grant.global_patient_id,
                    doctor_user_id=grant.requesting_doctor_user_id,
                    doctor_key_id=doc_key.id,
                    doctor_key_version=doc_key.key_version,
                    patient_key_version=item.patient_key_version,
                    encrypted_dek=item.encrypted_dek,
                    nonce=item.nonce,
                    ephemeral_public_key=item.ephemeral_public_key,
                    aad_context=expected_aad,
                    is_revoked=False,
                )
            )
        stored_count += 1

    await record_audit_event(
        session,
        event_type="DOCTOR_KEY_CAPSULES_SHARED",
        user_id=current_user.id,
        laboratory_id=grant.disclosing_tenant_id,
        ip_address=extract_client_ip(request),
        user_agent=request.headers.get("user-agent"),
        details={
            "consent_id": str(grant.id),
            "global_patient_id": str(grant.global_patient_id),
            "requesting_doctor_user_id": str(grant.requesting_doctor_user_id),
            "capsules_count": stored_count,
        },
    )
    await session.commit()
    return {"message": "Encrypted key capsules stored securely.", "capsules_stored": stored_count}


@router.post(
    "/break-glass",
    summary="Emergency Break-Glass access for unconscious or acute medical emergencies"
)
async def emergency_break_glass(
    data: BreakGlassRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    client_ip = extract_client_ip(request)
    user_agent = request.headers.get("user-agent")

    # Verify clinical authorization: active PATHOLOGIST in an active laboratory (or platform admin)
    active_path_memberships = [
        m for m in (current_user.memberships or [])
        if m.is_active and m.laboratory.is_active and m.role == LaboratoryRole.PATHOLOGIST
    ]
    if not current_user.is_platform_admin and not active_path_memberships:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Emergency break-glass access requires verified clinical credentials (Pathologist)."
        )

    # Validate NMC registration number format and patient existence
    if not re.match(r"^[A-Za-z0-9\-/]{5,32}$", data.nmc_registration_number.strip()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid NMC registration number format."
        )

    gp = await session.get(GlobalPatient, data.global_patient_id)
    if not gp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Target patient identity not found."
        )

    # Do NOT treat a syntax-valid NMC string as proof of genuine medical registration
    if not settings.ENABLE_VERIFIED_NMC_BREAK_GLASS:
        await record_audit_event(
            session,
            event_type="EMERGENCY_BREAK_GLASS_BLOCKED_UNVERIFIED_NMC",
            user_id=current_user.id,
            ip_address=client_ip,
            user_agent=user_agent,
            details={
                "global_patient_id": str(data.global_patient_id),
                "submitted_nmc_id": data.nmc_registration_number.strip(),
                "reason": "live_nmc_hpr_verification_not_configured",
            }
        )
        await session.commit()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Emergency break-glass access is disabled: live NMC/HPR practitioner verification is not configured."
        )

    if (not current_user.is_doctor_verified or not active_path_memberships
            or data.nmc_registration_number.strip() != current_user.doctor_nmc_number):
        await record_audit_event(session, "EMERGENCY_CREDENTIAL_CHECK_DENIED", user_id=current_user.id,
                                 ip_address=client_ip, user_agent=user_agent)
        await session.commit()
        raise HTTPException(403, "Verified medical registration and an active pathologist membership are required.")

    audit_ref = f"BG-{uuid.uuid4().hex[:12].upper()}"
    requesting_lab_id = active_path_memberships[0].laboratory_id if active_path_memberships else None

    # Record mandatory high-priority statutory audit event
    await record_audit_event(
        session,
        event_type="EMERGENCY_BREAK_GLASS_TRIGGERED",
        user_id=current_user.id,
        laboratory_id=requesting_lab_id,
        ip_address=client_ip,
        user_agent=user_agent,
        details={
            "audit_reference": audit_ref,
            "global_patient_id": str(data.global_patient_id),
            "doctor_nmc_id": data.nmc_registration_number.strip(),
            "justification": data.emergency_justification,
            "duration_hours": data.duration_hours,
            "post_event_review_required": True,
            "statutory_report_required_within_hours": 24
        }
    )
    await session.commit()

    return {
        "status": "EMERGENCY_ACCESS_GRANTED",
        "scope": "EMERGENCY_SUMMARY_ONLY",
        "permitted_fields": ["blood_group", "recent_72h_critical_diagnostics", "known_allergies"],
        "expires_in_hours": data.duration_hours,
        "review_required": True,
        "audit_reference": audit_ref
    }
