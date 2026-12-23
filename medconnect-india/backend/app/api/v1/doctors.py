import base64
import hmac
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import String, cast, func, literal_column, select, or_, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import crypto
from app.core.config import settings
from app.core.database import get_db, set_tenant_context
from app.core.security import extract_client_ip
from app.api.doctor_access import require_doctor_session
from app.api.deps import get_current_user, require_platform_admin
from app.models.audit import AuditEvent
from app.models.user import User
from app.models.laboratory import Laboratory
from app.models.patient import GlobalPatient, LabPatientRecord
from app.models.diagnostic import PathologistSigningKey, DiagnosticReport, TestOrder, ReportKeyCapsule
from app.models.consent import (
    ConsentGrant,
    ConsentScope,
    ConsentStatus,
    DoctorEncryptionKey,
    DoctorKeyChallenge,
    DoctorReportKeyCapsule,
)
from app.schemas.consent import ScopedConsent
from app.services.audit import record_audit_event
from app.services.patient_id_service import PatientIDService
from app.services.storage import load_encrypted_report_payload

router = APIRouter()


class DoctorProfileEnrollRequest(BaseModel):
    nmc_number: str = Field(min_length=4, max_length=64)
    specialization: str = Field(min_length=2, max_length=128)
    clinic_name: str = Field(min_length=2, max_length=255)


class DoctorKeyChallengeRequest(BaseModel):
    public_key_b64: str = Field(min_length=40, max_length=128)


class DoctorKeyEnrollRequest(BaseModel):
    create_only: bool = False
    public_key_b64: str = Field(min_length=40, max_length=128)
    challenge_id: uuid.UUID
    pop_mac_b64: str = Field(min_length=32, max_length=128)


class DoctorConsentRequestCreate(ScopedConsent):
    permanent_patient_id: str = Field(min_length=10, max_length=64, description="14-digit Health ID or printed legacy card ID")
    disclosing_laboratory_id: uuid.UUID
    scope: ConsentScope = ConsentScope.FULL_HISTORY
    purpose: str = Field(min_length=5, max_length=255)
    duration_hours: int = Field(default=72, ge=1, le=720)


def _require_doctor(user: User) -> None:
    if not user.is_doctor:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Doctor profile enrollment is required to access Doctor Portal endpoints."
        )


class VerificationDecision(BaseModel):
    nmc_number: str = Field(min_length=4, max_length=64)
    reviewed_at_version: datetime
    verified: bool
    reference: str = Field(min_length=5, max_length=255)


@router.get("/verification-queue")
async def verification_queue(admin: User = Depends(require_platform_admin), session: AsyncSession = Depends(get_db)):
    if settings.ENVIRONMENT!="testing" or await session.scalar(select(func.to_regclass("public.admin_doctor_verifications"))):
        raise HTTPException(403,"Use the MFA protected verification queue")
    rows = await session.execute(select(User.id, User.full_name, User.doctor_nmc_number, User.doctor_clinic_name,
                                        User.is_doctor_verified, User.updated_at)
                                 .where(User.is_doctor.is_(True), User.is_active.is_(True)).order_by(User.full_name))
    return rows.mappings().all()


@router.post("/{doctor_id}/verification")
async def review_credentials(doctor_id: uuid.UUID, decision: VerificationDecision,
                             admin: User = Depends(require_platform_admin), session: AsyncSession = Depends(get_db)):
    if settings.ENVIRONMENT!="testing" or await session.scalar(select(func.to_regclass("public.admin_doctor_verifications"))):
        raise HTTPException(403,"Use independent credential review in the administration portal")
    if doctor_id == admin.id:
        raise HTTPException(403, "A separate reviewer must verify your credentials.")
    doctor = await session.get(User, doctor_id, with_for_update=True)
    if not doctor or not doctor.is_active or not doctor.is_doctor:
        raise HTTPException(404, "Doctor profile unavailable.")
    if doctor.doctor_nmc_number != decision.nmc_number or doctor.updated_at != decision.reviewed_at_version:
        raise HTTPException(409, "Profile changed. Refresh and review the current credentials.")
    doctor.is_doctor_verified = decision.verified
    await record_audit_event(session, "DOCTOR_CREDENTIAL_REVIEW", user_id=admin.id, details={
        "doctor_id": str(doctor.id), "verified": decision.verified, "registry_reference": decision.reference.strip(),
    })
    await session.commit()
    return {"verified": doctor.is_doctor_verified}


@router.post(
    "/profile/enroll",
    summary="Enroll or update doctor profile (marked unverified until external NMC/HPR verification)"
)
async def enroll_doctor_profile(
    data: DoctorProfileEnrollRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    current_user.is_doctor = True
    # NEVER trust self-entered NMC number as verified identity
    current_user.is_doctor_verified = False
    current_user.doctor_nmc_number = data.nmc_number.strip()
    current_user.doctor_specialization = data.specialization.strip()
    current_user.doctor_clinic_name = data.clinic_name.strip()

    await record_audit_event(
        session,
        event_type="DOCTOR_PROFILE_UPDATED",
        user_id=current_user.id,
        ip_address=extract_client_ip(request),
        user_agent=request.headers.get("user-agent"),
        details={"is_doctor_verified": False, "specialization": current_user.doctor_specialization}
    )
    await session.commit()
    return {
        "is_doctor": True,
        "is_doctor_verified": False,
        "nmc_number": current_user.doctor_nmc_number,
        "specialization": current_user.doctor_specialization,
        "clinic_name": current_user.doctor_clinic_name,
        "verification_notice": "Profile saved. Medical registration remains unverified until external NMC/HPR verification."
    }


@router.post(
    "/encryption-key/challenge",
    summary="Issue a single-use X25519 Proof-of-Possession challenge for doctor public-key enrollment"
)
async def create_doctor_key_challenge(
    data: DoctorKeyChallengeRequest,
    current_user: User = Depends(require_doctor_session),
    session: AsyncSession = Depends(get_db),
):
    _require_doctor(current_user)
    try:
        pub_raw = base64.b64decode(data.public_key_b64.strip(), validate=True)
        if len(pub_raw) != 32:
            raise ValueError("Invalid key length")
    except Exception:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid 32-byte base64 X25519 public key.")

    srv_priv, srv_pub = crypto.generate_x25519_keypair()
    srv_pub_b64 = base64.b64encode(srv_pub).decode("ascii")
    nonce_b64 = base64.b64encode(secrets.token_bytes(16)).decode("ascii")
    wrapped_priv = crypto.wrap_tenant_dek(srv_priv, current_user.id)

    challenge = DoctorKeyChallenge(
        user_id=current_user.id,
        public_key_b64=data.public_key_b64.strip(),
        server_ephemeral_public_b64=srv_pub_b64,
        server_ephemeral_private_wrapped=wrapped_priv,
        challenge_nonce_b64=nonce_b64,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
    )
    session.add(challenge)
    await session.commit()
    return {
        "challenge_id": str(challenge.id),
        "server_ephemeral_public_key_b64": srv_pub_b64,
        "challenge_nonce_b64": nonce_b64,
        "expires_at": challenge.expires_at.isoformat(),
    }


@router.post(
    "/encryption-key",
    summary="Enroll or rotate doctor X25519 public key after Proof-of-Possession verification"
)
async def enroll_doctor_encryption_key(
    data: DoctorKeyEnrollRequest,
    request: Request,
    current_user: User = Depends(require_doctor_session),
    session: AsyncSession = Depends(get_db),
):
    _require_doctor(current_user)
    now = datetime.now(timezone.utc)
    clean_pub_b64 = data.public_key_b64.strip()

    try:
        pub_raw = base64.b64decode(clean_pub_b64, validate=True)
        if len(pub_raw) != 32:
            raise ValueError("Invalid key length")
    except Exception:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid 32-byte base64 X25519 public key.")

    await session.scalar(select(User.id).where(User.id == current_user.id).with_for_update())
    ch = await session.get(DoctorKeyChallenge, data.challenge_id, with_for_update=True)
    if (
        not ch
        or ch.user_id != current_user.id
        or ch.used_at is not None
        or ch.expires_at <= now
        or ch.public_key_b64 != clean_pub_b64
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid, expired, or mismatched key enrollment challenge.")

    srv_priv = crypto.unwrap_tenant_dek(ch.server_ephemeral_private_wrapped, current_user.id)
    expected_mac = crypto.compute_doctor_key_pop_mac(
        private_raw=srv_priv,
        peer_public_raw=pub_raw,
        user_id=current_user.id,
        doctor_public_b64=clean_pub_b64,
        challenge_nonce_b64=ch.challenge_nonce_b64,
    )
    if not hmac.compare_digest(expected_mac, data.pop_mac_b64.strip()):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Proof-of-possession verification failed for X25519 key.")

    ch.used_at = now

    existing_keys = (
        await session.execute(
            select(DoctorEncryptionKey)
            .where(DoctorEncryptionKey.user_id == current_user.id)
            .order_by(DoctorEncryptionKey.key_version.desc())
        )
    ).scalars().all()

    if data.create_only and existing_keys:
        raise HTTPException(409, "Use the existing key or a reviewed key rotation.")
    next_version = (existing_keys[0].key_version + 1) if existing_keys else 1
    for ek in existing_keys:
        if ek.status == "ACTIVE":
            ek.status = "ROTATED"

    fingerprint = crypto.compute_x25519_fingerprint(pub_raw)
    new_key = DoctorEncryptionKey(
        user_id=current_user.id,
        public_key_b64=clean_pub_b64,
        key_fingerprint=fingerprint,
        key_version=next_version,
        status="ACTIVE",
    )
    session.add(new_key)
    await session.flush()

    await record_audit_event(
        session,
        event_type="DOCTOR_ENCRYPTION_KEY_ENROLLED",
        user_id=current_user.id,
        ip_address=extract_client_ip(request),
        user_agent=request.headers.get("user-agent"),
        details={
            "doctor_key_id": str(new_key.id),
            "key_version": next_version,
            "key_fingerprint": fingerprint,
        },
    )
    await session.commit()
    return {
        "id": str(new_key.id),
        "public_key_b64": new_key.public_key_b64,
        "key_fingerprint": new_key.key_fingerprint,
        "key_version": new_key.key_version,
        "status": new_key.status,
    }


@router.post(
    "/encryption-key/revoke",
    summary="Revoke the doctor's active X25519 encryption key and invalidate bound capsules"
)
async def revoke_doctor_encryption_key(
    request: Request,
    current_user: User = Depends(require_doctor_session),
    session: AsyncSession = Depends(get_db),
):
    _require_doctor(current_user)
    now = datetime.now(timezone.utc)
    active_keys = (
        await session.execute(
            select(DoctorEncryptionKey).where(
                DoctorEncryptionKey.user_id == current_user.id,
                DoctorEncryptionKey.status == "ACTIVE",
            )
        )
    ).scalars().all()

    if not active_keys:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active doctor encryption key found.")

    revoked_ids = []
    for k in active_keys:
        k.status = "REVOKED"
        k.revoked_at = now
        revoked_ids.append(k.id)

    await session.execute(
        update(DoctorReportKeyCapsule)
        .where(DoctorReportKeyCapsule.doctor_key_id.in_(revoked_ids))
        .values(is_revoked=True)
    )

    await record_audit_event(
        session,
        event_type="DOCTOR_ENCRYPTION_KEY_REVOKED",
        user_id=current_user.id,
        ip_address=extract_client_ip(request),
        user_agent=request.headers.get("user-agent"),
        details={"revoked_key_ids": [str(kid) for kid in revoked_ids]},
    )
    await session.commit()
    return {"message": "Doctor encryption key revoked. All capsules bound to this key are now invalidated."}


@router.get(
    "/me",
    summary="Doctor portal overview, verification status, and live authorized counts"
)
async def get_doctor_overview(
    request: Request, response: Response,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    response.headers["Cache-Control"] = "no-store"
    if current_user.is_doctor:
        await require_doctor_session(request, current_user, session)
    now = datetime.now(timezone.utc)

    res = await session.execute(
        select(ConsentGrant).where(ConsentGrant.requesting_doctor_user_id == current_user.id)
    )
    grants = res.scalars().all()

    active_grants = [g for g in grants if g.status == ConsentStatus.ACTIVE and g.expires_at > now]
    pending_grants = [g for g in grants if g.status == ConsentStatus.PENDING and g.expires_at > now]
    authorized_patient_ids = {g.global_patient_id for g in active_grants}

    # Count real accessible reports under active grants
    shared_report_ids = set()
    for g in active_grants:
        await set_tenant_context(session, g.disclosing_tenant_id)
        q = (
            select(DiagnosticReport.id)
            .join(TestOrder, DiagnosticReport.order_id == TestOrder.id)
            .join(LabPatientRecord, TestOrder.lab_patient_record_id == LabPatientRecord.id)
            .where(LabPatientRecord.global_patient_id == g.global_patient_id)
        )
        if g.scope != ConsentScope.FULL_HISTORY:
            q = q.where(TestOrder.id == g.order_id)
        r_res = await session.execute(q)
        shared_report_ids.update(r_res.scalars().all())

    active_key = (
        await session.execute(
            select(DoctorEncryptionKey)
            .where(
                DoctorEncryptionKey.user_id == current_user.id,
                DoctorEncryptionKey.status == "ACTIVE",
            )
            .order_by(DoctorEncryptionKey.key_version.desc())
            .limit(1)
        )
    ).scalar_one_or_none()

    return {
        "user_id": str(current_user.id),
        "full_name": current_user.full_name,
        "email": current_user.email,
        "is_doctor": current_user.is_doctor,
        "is_doctor_verified": current_user.is_doctor_verified,
        "nmc_number": current_user.doctor_nmc_number,
        "specialization": current_user.doctor_specialization,
        "clinic_name": current_user.doctor_clinic_name,
        "encryption_key": (
            {
                "id": str(active_key.id),
                "public_key_b64": active_key.public_key_b64,
                "key_fingerprint": active_key.key_fingerprint,
                "key_version": active_key.key_version,
                "status": active_key.status,
            }
            if active_key
            else None
        ),
        "counts": {
            "authorized_patients": len(authorized_patient_ids),
            "active_consents": len(active_grants),
            "pending_requests": len(pending_grants),
            "total_requests": len(grants),
            "shared_reports": len(shared_report_ids),
        }
    }


@router.get(
    "/laboratories",
    summary="List active laboratories for doctor consent requests"
)
async def list_active_laboratories_for_doctor(
    response: Response,
    current_user: User = Depends(require_doctor_session),
    session: AsyncSession = Depends(get_db)
):
    response.headers["Cache-Control"] = "no-store"
    _require_doctor(current_user)
    res = await session.execute(select(Laboratory).where(Laboratory.is_active == True).order_by(Laboratory.name))
    labs = res.scalars().all()
    return [{"id": str(lab.id), "name": lab.name, "code": lab.code} for lab in labs]


@router.post(
    "/consent-requests",
    status_code=status.HTTP_201_CREATED,
    summary="Submit a PENDING consent request to a patient by Permanent Patient ID"
)
async def request_patient_consent(
    data: DoctorConsentRequestCreate,
    request: Request,
    current_user: User = Depends(require_doctor_session),
    session: AsyncSession = Depends(get_db)
):
    _require_doctor(current_user)

    pid = data.permanent_patient_id.strip().upper()
    if not PatientIDService.validate_patient_id(pid):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid Permanent Patient ID checksum.")

    gp_res = await session.execute(select(GlobalPatient).where(PatientIDService.matches_reference(pid)))
    gp = gp_res.scalar_one_or_none()
    if not gp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unable to submit consent request for the specified patient and laboratory."
        )

    if current_user.global_patient_id and current_user.global_patient_id == gp.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot request doctor consent from your own patient identity."
        )

    lab = await session.get(Laboratory, data.disclosing_laboratory_id)
    if not lab or not lab.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unable to submit consent request for the specified patient and laboratory."
        )

    # Verify patient has a record at disclosing laboratory (without leaking patient details on failure)
    await set_tenant_context(session, lab.id)
    rec_res = await session.execute(
        select(LabPatientRecord.id).where(LabPatientRecord.global_patient_id == gp.id).limit(1)
    )
    if not rec_res.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unable to submit consent request for the specified patient and laboratory."
        )

    if data.order_id:
        order = await session.scalar(select(TestOrder.id).join(LabPatientRecord).where(
            TestOrder.id == data.order_id, LabPatientRecord.global_patient_id == gp.id
        ))
        if not order:
            raise HTTPException(status_code=404, detail="Order unavailable for the selected patient and laboratory.")

    await session.scalar(select(User.id).where(User.id == current_user.id).with_for_update())
    duplicate = await session.scalar(select(ConsentGrant.id).where(
        ConsentGrant.requesting_doctor_user_id == current_user.id,
        ConsentGrant.global_patient_id == gp.id,
        ConsentGrant.disclosing_tenant_id == lab.id,
        ConsentGrant.scope == data.scope,
        ConsentGrant.order_id == data.order_id,
        ConsentGrant.status == ConsentStatus.PENDING,
        ConsentGrant.purpose == data.purpose.strip(),
        ConsentGrant.expires_at > datetime.now(timezone.utc),
    ).limit(1))
    if duplicate:
        raise HTTPException(409, "A consent request is already pending")
    expires = datetime.now(timezone.utc) + timedelta(hours=data.duration_hours)
    grant = ConsentGrant(
        global_patient_id=gp.id,
        requesting_tenant_id=None,
        requesting_doctor_user_id=current_user.id,
        disclosing_tenant_id=lab.id,
        scope=data.scope,
        order_id=data.order_id,
        purpose=data.purpose.strip(),
        status=ConsentStatus.PENDING,
        expires_at=expires,
    )
    session.add(grant)
    await session.flush()

    await record_audit_event(
        session,
        event_type="DOCTOR_CONSENT_REQUESTED",
        user_id=current_user.id,
        laboratory_id=lab.id,
        ip_address=extract_client_ip(request),
        user_agent=request.headers.get("user-agent"),
        details={
            "consent_id": str(grant.id),
            "global_patient_id": str(gp.id),
            "disclosing_tenant_id": str(lab.id),
            "scope": data.scope.value,
            "doctor_verified": current_user.is_doctor_verified,
        }
    )
    await session.commit()
    return {
        "id": str(grant.id),
        "status": grant.status.value,
        "disclosing_lab_name": lab.name,
        "scope": grant.scope.value,
        "purpose": grant.purpose,
        "expires_at": grant.expires_at.isoformat(),
    }


@router.get(
    "/consent-requests",
    summary="List all consent requests submitted by the authenticated doctor"
)
async def list_doctor_consent_requests(
    response: Response,
    current_user: User = Depends(require_doctor_session),
    session: AsyncSession = Depends(get_db)
):
    response.headers["Cache-Control"] = "no-store"
    _require_doctor(current_user)
    now = datetime.now(timezone.utc)

    res = await session.execute(
        select(ConsentGrant)
        .where(ConsentGrant.requesting_doctor_user_id == current_user.id)
        .order_by(ConsentGrant.created_at.desc())
    )
    grants = res.scalars().all()
    items = []
    for g in grants:
        effective = ConsentStatus.EXPIRED if (g.status in (ConsentStatus.ACTIVE, ConsentStatus.PENDING) and g.expires_at <= now) else g.status
        lab = await session.get(Laboratory, g.disclosing_tenant_id)
        gp = await session.get(GlobalPatient, g.global_patient_id)
        items.append({
            "id": str(g.id),
            "permanent_patient_id": gp.permanent_patient_id if (gp and effective == ConsentStatus.ACTIVE) else "PROTECTED-UNTIL-APPROVED",
            "patient_name": (gp.full_name if (gp and effective == ConsentStatus.ACTIVE) else "Pending Patient Approval"),
            "disclosing_lab_name": lab.name if lab else "Unknown Lab",
            "scope": g.scope.value,
            "order_id": str(g.order_id) if g.order_id else None,
            "purpose": g.purpose,
            "status": effective.value,
            "expires_at": g.expires_at.isoformat(),
            "created_at": g.created_at.isoformat(),
        })
    return items


@router.get(
    "/patients",
    summary="List ONLY patients with ACTIVE non-expired consent for this doctor"
)
async def list_authorized_patients(
    response: Response,
    current_user: User = Depends(require_doctor_session),
    session: AsyncSession = Depends(get_db)
):
    response.headers["Cache-Control"] = "no-store"
    _require_doctor(current_user)
    now = datetime.now(timezone.utc)

    res = await session.execute(
        select(ConsentGrant)
        .where(
            ConsentGrant.requesting_doctor_user_id == current_user.id,
            ConsentGrant.status == ConsentStatus.ACTIVE,
            ConsentGrant.expires_at > now,
        )
        .order_by(ConsentGrant.expires_at.desc())
    )
    grants = res.scalars().all()
    patients = []
    for g in grants:
        gp = await session.get(GlobalPatient, g.global_patient_id)
        lab = await session.get(Laboratory, g.disclosing_tenant_id)
        if gp:
            patients.append({
                "global_patient_id": str(gp.id),
                "permanent_patient_id": gp.permanent_patient_id,
                "full_name": gp.full_name or "Verified Patient",
                "disclosing_lab_name": lab.name if lab else "Unknown Lab",
                "clinical_access": g.clinical_access,
                "laboratory_id": str(g.disclosing_tenant_id),
                "consent_id": str(g.id),
                "scope": g.scope.value,
                "expires_at": g.expires_at.isoformat(),
            })
    return patients


@router.get(
    "/reports",
    summary="List diagnostic reports within the doctor's ACTIVE consent scope"
)
async def list_authorized_reports(
    response: Response,
    consent_id: uuid.UUID | None = None,
    current_user: User = Depends(require_doctor_session),
    session: AsyncSession = Depends(get_db)
):
    response.headers["Cache-Control"] = "no-store"
    _require_doctor(current_user)
    now = datetime.now(timezone.utc)

    res = await session.execute(
        select(ConsentGrant)
        .where(
            ConsentGrant.requesting_doctor_user_id == current_user.id,
            ConsentGrant.status == ConsentStatus.ACTIVE,
            ConsentGrant.id == consent_id if consent_id else True,
            ConsentGrant.expires_at > now,
        )
    )
    grants = res.scalars().all()

    reports = []
    seen_ids = set()
    for g in grants:
        lab = await session.get(Laboratory, g.disclosing_tenant_id)
        gp = await session.get(GlobalPatient, g.global_patient_id)
        await set_tenant_context(session, g.disclosing_tenant_id)
        q = (
            select(DiagnosticReport, TestOrder)
            .join(TestOrder, DiagnosticReport.order_id == TestOrder.id)
            .join(LabPatientRecord, TestOrder.lab_patient_record_id == LabPatientRecord.id)
            .where(LabPatientRecord.global_patient_id == g.global_patient_id)
            .order_by(DiagnosticReport.signed_at.desc())
        )
        if g.scope != ConsentScope.FULL_HISTORY:
            q = q.where(TestOrder.id == g.order_id)

        r_res = await session.execute(q)
        for rep, order in r_res.all():
            if rep.id in seen_ids:
                continue
            seen_ids.add(rep.id)
            from app.booking.versioning import visibility
            version_info = await visibility(session,rep.tenant_id,rep.order_id,rep.id)
            reports.append({
                **version_info,
                "report_id": str(rep.id),
                "order_id": str(order.id),
                "tenant_id": str(g.disclosing_tenant_id),
                "version": rep.version,
                "status": rep.status.value,
                "report_number": f"REP-{rep.id.hex[:8].upper()}",
                "order_number": order.order_number,
                "patient_name": gp.full_name if gp else "Authorized Patient",
                "permanent_patient_id": gp.permanent_patient_id if gp else None,
                "laboratory_name": lab.name if lab else "Unknown Lab",
                "signed_at": rep.signed_at.isoformat(),
                "content_sha256": rep.content_sha256,
                "consent_id": str(g.id),
                "consent_expires_at": g.expires_at.isoformat(),
            })
    return reports


@router.get(
    "/reports/{report_id}/encrypted",
    summary="Fetch encrypted report & Ed25519 signature for an authorized doctor"
)
async def get_doctor_authorized_report(
    report_id: uuid.UUID,
    request: Request,
    response: Response,
    consent_id: uuid.UUID | None = None,
    current_user: User = Depends(require_doctor_session),
    session: AsyncSession = Depends(get_db)
):
    response.headers["Cache-Control"] = "no-store"
    _require_doctor(current_user)
    now = datetime.now(timezone.utc)

    # 1. Locate report across active laboratories
    labs_res = await session.execute(select(Laboratory).where(Laboratory.is_active == True))
    target_report = None
    target_order = None
    target_patient_rec = None
    target_lab = None

    for lab in labs_res.scalars().all():
        await set_tenant_context(session, lab.id)
        row = (
            await session.execute(
                select(DiagnosticReport, TestOrder, LabPatientRecord)
                .join(TestOrder, DiagnosticReport.order_id == TestOrder.id)
                .join(LabPatientRecord, TestOrder.lab_patient_record_id == LabPatientRecord.id)
                .where(DiagnosticReport.id == report_id)
            )
        ).first()
        if row:
            target_report, target_order, target_patient_rec = row
            target_lab = lab
            break

    if not target_report or not target_order or not target_patient_rec or not target_lab:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Diagnostic report not found")

    if not target_patient_rec.global_patient_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied: no valid patient consent")

    # 2. Authoritative Consent Check bound to this doctor, disclosing lab, patient, and scope
    has_report_capsule = select(DoctorReportKeyCapsule.id).join(
        DoctorEncryptionKey, DoctorEncryptionKey.id == DoctorReportKeyCapsule.doctor_key_id
    ).where(
        DoctorReportKeyCapsule.consent_grant_id == ConsentGrant.id,
        DoctorReportKeyCapsule.report_id == target_report.id,
        DoctorReportKeyCapsule.doctor_user_id == current_user.id,
        DoctorReportKeyCapsule.is_revoked.is_(False),
        DoctorEncryptionKey.status == "ACTIVE",
        DoctorEncryptionKey.key_version == DoctorReportKeyCapsule.doctor_key_version,
    ).exists()
    consent_res = await session.execute(
        select(ConsentGrant).where(
            ConsentGrant.requesting_doctor_user_id == current_user.id,
            ConsentGrant.global_patient_id == target_patient_rec.global_patient_id,
            ConsentGrant.disclosing_tenant_id == target_lab.id,
            ConsentGrant.status == ConsentStatus.ACTIVE,
            ConsentGrant.id == consent_id if consent_id else True,
            ConsentGrant.expires_at > now,
            or_(
                ConsentGrant.scope == ConsentScope.FULL_HISTORY,
                ConsentGrant.order_id == target_order.id,
            ),
        ).order_by(has_report_capsule.desc(), ConsentGrant.expires_at.desc()).limit(1)
    )
    grant = consent_res.scalars().first()
    if not grant:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: no active consent grant covers this report."
        )

    from app.booking.versioning import protected_access
    version_info = await protected_access(session,target_lab.id,target_order.id,target_report.id,current_user)
    if target_report.s3_storage_key.startswith("db:"):
        await session.refresh(target_report, ["encrypted_payload"])
        payload = target_report.encrypted_payload
    else:
        payload = load_encrypted_report_payload(target_report.s3_storage_key)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Encrypted document storage payload is unavailable."
        )

    signer_user = await session.get(User, target_report.signer_user_id)
    signer_status = None
    payload_pub_hex = payload.get("signer_public_key_hex") or ""
    if target_report.s3_storage_key.startswith("db:"):
        # This envelope was authenticated against the tenant's active key at release.
        trusted_pub_hex = payload_pub_hex
        signer_status = await session.scalar(select(PathologistSigningKey.status).where(
            PathologistSigningKey.laboratory_id == target_lab.id,
            PathologistSigningKey.user_id == target_report.signer_user_id,
            PathologistSigningKey.public_key_hex == trusted_pub_hex,
        ).order_by(PathologistSigningKey.key_version.desc()).limit(1))
    elif signer_user and signer_user.ed25519_public_key_hex:
        if payload_pub_hex and payload_pub_hex != signer_user.ed25519_public_key_hex:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Signer key mismatch.")
        trusted_pub_hex = signer_user.ed25519_public_key_hex
    else:
        trusted_pub_hex = payload_pub_hex

    report_num = f"REP-{target_report.id.hex[:8].upper()}"
    test_title = f"Diagnostic Order {target_order.order_number}"
    reported_str = target_report.signed_at.strftime("%Y-%m-%d %H:%M UTC")
    metadata_payload = payload.get("signed_payload") or (
        f"{report_num}:v{target_report.version}:{target_patient_rec.lab_mrn}:{test_title}:{reported_str}:{target_report.content_sha256}"
    )

    await record_audit_event(
        session,
        event_type="DOCTOR_REPORT_ACCESSED",
        user_id=current_user.id,
        laboratory_id=target_lab.id,
        ip_address=extract_client_ip(request),
        user_agent=request.headers.get("user-agent"),
        details={
            "report_id": str(target_report.id),
            "consent_id": str(grant.id),
            "global_patient_id": str(target_patient_rec.global_patient_id),
        }
    )
    await session.commit()

    doctor_capsule_payload = None
    decryption_blocked_reason = None

    if not current_user.is_doctor_verified:
        decryption_blocked_reason = "Doctor identity is unverified. External NMC/HPR verification is required before decrypting patient PHI."
    else:
        cap_row = (
            await session.execute(
                select(DoctorReportKeyCapsule, DoctorEncryptionKey)
                .join(DoctorEncryptionKey, DoctorReportKeyCapsule.doctor_key_id == DoctorEncryptionKey.id)
                .where(
                    DoctorReportKeyCapsule.consent_grant_id == grant.id,
                    DoctorReportKeyCapsule.report_id == target_report.id,
                    DoctorReportKeyCapsule.doctor_user_id == current_user.id,
                    DoctorReportKeyCapsule.is_revoked == False,
                    DoctorEncryptionKey.status == "ACTIVE",
                    DoctorEncryptionKey.key_version == DoctorReportKeyCapsule.doctor_key_version,
                )
                .order_by(DoctorReportKeyCapsule.created_at.desc())
                .limit(1)
            )
        ).first()
        if cap_row:
            cap_obj, doc_key_obj = cap_row
            doctor_capsule_payload = {
                "id": str(cap_obj.id),
                "encrypted_dek": cap_obj.encrypted_dek,
                "nonce": cap_obj.nonce,
                "ephemeral_public_key": cap_obj.ephemeral_public_key,
                "aad_context": cap_obj.aad_context,
                "doctor_key_id": str(doc_key_obj.id),
                "doctor_key_version": cap_obj.doctor_key_version,
                "doctor_key_fingerprint": doc_key_obj.key_fingerprint,
            }
        else:
            decryption_blocked_reason = "No active re-encrypted key capsule available for your current active encryption key."

    can_release_ciphertext = bool(current_user.is_doctor_verified and doctor_capsule_payload)

    return {
        **version_info,
        "report_id": str(target_report.id),
        "report_number": report_num,
        "consent_id": str(grant.id),
        "order_id": str(target_order.id),
        "tenant_id": str(target_lab.id),
        "report_version": target_report.version,
        "signer_key_status": signer_status,
        "patient_public_key": await session.scalar(select(GlobalPatient.patient_public_key).where(
            GlobalPatient.id == target_patient_rec.global_patient_id
        )) if can_release_ciphertext else None,
        "test_title": test_title,
        "laboratory_name": target_lab.name,
        "content_sha256": target_report.content_sha256,
        "signature_ed25519": target_report.signature_ed25519,
        "signer_public_key_hex": trusted_pub_hex,
        "metadata_payload": metadata_payload,
        "reported_at": target_report.signed_at.isoformat(),
        "decryption_allowed": bool(current_user.is_doctor_verified and doctor_capsule_payload is not None),
        "decryption_blocked_reason": decryption_blocked_reason,
        "has_re_encrypted_capsule": doctor_capsule_payload is not None,
        "re_encrypted_key_capsule": doctor_capsule_payload,
        "ciphertext": payload["ciphertext"] if can_release_ciphertext else None,
        "nonce": payload["nonce"] if can_release_ciphertext else None,
    }


@router.get(
    "/reports/{report_id}/capsule",
    summary="Fail-closed endpoint to fetch encrypted report + verified doctor key capsule for browser decryption"
)
async def get_doctor_decryption_capsule(
    report_id: uuid.UUID,
    request: Request,
    response: Response,
    consent_id: uuid.UUID | None = None,
    current_user: User = Depends(require_doctor_session),
    session: AsyncSession = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    _require_doctor(current_user)
    if not current_user.is_doctor_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unverified doctor identity cannot decrypt patient PHI. External NMC/HPR verification is required.",
        )

    bundle = await get_doctor_authorized_report(
        report_id=report_id, consent_id=consent_id,
        request=request,
        response=response,
        current_user=current_user,
        session=session,
    )
    if not bundle.get("has_re_encrypted_capsule") or not bundle.get("re_encrypted_key_capsule"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=bundle.get("decryption_blocked_reason") or "No active re-encrypted key capsule available.",
        )
    return bundle


@router.get(
    "/notifications",
    summary="List real consent status notifications for this doctor"
)
async def list_doctor_notifications(
    response: Response,
    current_user: User = Depends(require_doctor_session),
    session: AsyncSession = Depends(get_db)
):
    response.headers["Cache-Control"] = "no-store"
    _require_doctor(current_user)
    owned_consents = select(cast(ConsentGrant.id, String)).where(
        ConsentGrant.requesting_doctor_user_id == current_user.id
    )
    res = await session.execute(
        select(AuditEvent)
        .where(
            AuditEvent.event_type.in_({
                "CONSENT_GRANT_APPROVED",
                "CONSENT_GRANT_REJECTED",
                "CONSENT_GRANT_REVOKED",
                "DOCTOR_CONSENT_REQUESTED",
            }),
            or_(
                AuditEvent.user_id == current_user.id,
                AuditEvent.details.op("->>")(literal_column("'requesting_doctor_user_id'")) == str(current_user.id),
                AuditEvent.details.op("->>")(literal_column("'consent_id'")).in_(owned_consents),
            )
        )
        .order_by(AuditEvent.created_at.desc())
        .limit(50)
    )
    events = res.scalars().all()
    feed = [
        {
            "id": str(ev.id),
            "event_type": ev.event_type,
            "created_at": ev.created_at.isoformat(),
            "details": ev.details or {},
        }
        for ev in events
    ]
    if session.info.get("clinical005"):
        from app.booking.versioning import report_notices
        reports = await list_authorized_reports(response, None, current_user, session)
        authorized = ((r["tenant_id"],r["report_id"]) for r in reports)
        for change in await report_notices(session, authorized):
            feed.append({"id":str(change["id"]), "event_type":"REPORT_"+change["kind"],
                         "created_at":change["at"].isoformat(), "details":{}})
        feed.sort(key=lambda event:event["created_at"], reverse=True)
    return feed[:50]
