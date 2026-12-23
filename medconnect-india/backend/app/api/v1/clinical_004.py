"""CLINICAL-004: Consultations, versioning, prescriptions, PDFs, Ed25519 signing, and doctor appointments."""
import base64
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import secrets
from typing import Annotated, Literal
import uuid
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import and_, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.api.doctor_access import require_doctor_session
from app.api.v1.clinical_entries import authorized_grant, prior_receipt, set_actor
from app.core import crypto
from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limit import check_rate_limit
from app.core.security import extract_client_ip
from app.models.clinical_004 import (
    ClinicalConsultation,
    ClinicalPrescription,
    DoctorAppointment,
    DoctorAvailabilitySlot,
    DoctorSigningKey,
)
from app.models.consent import ConsentGrant, ConsentScope, ConsentStatus
from app.models.patient import GlobalPatient
from app.models.user import User
from app.services.audit import record_audit_event
from app.services.prescription_pdf import PrescriptionPDFService

router = APIRouter()

ReqStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
OptStr = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
ShortReqStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
ShortOptStr = Annotated[str, StringConstraints(strip_whitespace=True, max_length=255)]


class ConsultationPayload(BaseModel):
    chief_complaint: ReqStr
    clinical_findings: ReqStr
    diagnosis_text: OptStr = ""
    diagnosis_code: ShortOptStr = ""
    diagnosis_catalog_version: ShortOptStr = ""
    clinical_assessment: OptStr = ""
    treatment_notes: OptStr = ""
    follow_up_instructions: OptStr = ""


class ConsultationCreate(BaseModel):
    request_id: uuid.UUID | None = None
    consent_id: uuid.UUID
    organization_name: ShortOptStr = ""
    consultation_date: datetime | None = None
    payload: ConsultationPayload


class ConsultationUpdate(BaseModel):
    expected_version: int = Field(ge=1)
    payload: ConsultationPayload


class ConsultationFinalize(BaseModel):
    expected_version: int = Field(ge=1)
    explicit_confirm: bool = True


class ConsultationAmend(BaseModel):
    amendment_reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=500)]
    payload: ConsultationPayload


class MedicineEntry(BaseModel):
    name: ShortReqStr
    strength: ShortOptStr = ""
    dosage: ShortReqStr
    route: ShortOptStr = "Oral"
    frequency: ShortReqStr
    duration: ShortReqStr
    quantity: ShortOptStr = ""
    instructions: OptStr = ""


class PrescriptionContent(BaseModel):
    medicines: list[MedicineEntry] = Field(min_length=1, max_length=32)
    clinical_notes: OptStr = ""
    follow_up_instructions: OptStr = ""


class PrescriptionCreate(BaseModel):
    request_id: uuid.UUID | None = None
    consent_id: uuid.UUID
    consultation_id: uuid.UUID | None = None
    content: PrescriptionContent


class PrescriptionUpdate(BaseModel):
    expected_version: int = Field(ge=1)
    content: PrescriptionContent


class PrescriptionIssue(BaseModel):
    reviewed_confirm: bool
    signing_key_id: uuid.UUID | None = None
    signature_ed25519: str | None = None
    allow_unsigned: bool = False


class PrescriptionAmend(BaseModel):
    amendment_reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=500)]
    content: PrescriptionContent


class PrescriptionCancellation(BaseModel):
    expected_version: int = Field(ge=1)
    reason: Annotated[str, StringConstraints(strip_whitespace=True,min_length=5,max_length=240)]


class DoctorSigningKeyChallengeRequest(BaseModel):
    public_key_hex: Annotated[str, StringConstraints(strip_whitespace=True, min_length=64, max_length=64)]


class DoctorSigningKeyEnrollRequest(BaseModel):
    public_key_hex: Annotated[str, StringConstraints(strip_whitespace=True, min_length=64, max_length=64)]
    challenge_token: Annotated[str, StringConstraints(strip_whitespace=True, min_length=16, max_length=512)]
    proof_of_possession_b64: Annotated[str, StringConstraints(strip_whitespace=True, min_length=32, max_length=256)]


class DoctorSigningKeyRevokeRequest(BaseModel):
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=255)]


class AvailabilitySlotCreate(BaseModel):
    slot_start: datetime
    slot_end: datetime
    timezone_name: ShortOptStr = "Asia/Kolkata"
    organization_name: ShortOptStr = ""


class AppointmentBookRequest(BaseModel):
    slot_id: uuid.UUID
    reason: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""
    idempotency_key: Annotated[str, StringConstraints(strip_whitespace=True, max_length=128)] | None = None


class AppointmentCancelRequest(BaseModel):
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]


class AppointmentRescheduleRequest(BaseModel):
    new_slot_id: uuid.UUID
    reason: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""


def _canonical_rx_signing_payload(rx: ClinicalPrescription, pdf_sha256: str) -> str:
    return (
        f"RX|{rx.prescription_number}|v{rx.version}|{pdf_sha256}|"
        f"{rx.doctor_user_id}|{rx.global_patient_id}"
    )


def _serialize_consultation(c: ClinicalConsultation, doctor_name: str | None = None, patient_name: str | None = None) -> dict:
    return {
        "id": str(c.id),
        "consent_id": str(c.consent_id),
        "global_patient_id": str(c.global_patient_id),
        "doctor_user_id": str(c.doctor_user_id),
        "doctor_name": doctor_name,
        "patient_name": patient_name,
        "organization_name": c.organization_name,
        "consultation_date": c.consultation_date.isoformat(),
        "status": c.status,
        "version": c.version,
        "parent_consultation_id": str(c.parent_consultation_id) if c.parent_consultation_id else None,
        "root_consultation_id": str(c.root_consultation_id) if c.root_consultation_id else None,
        "amendment_reason": c.amendment_reason,
        "payload": json.loads(crypto.unwrap_tenant_dek(c.encrypted_payload, c.consent_id)),
        "finalized_at": c.finalized_at.isoformat() if c.finalized_at else None,
        "cancelled_at": c.cancelled_at.isoformat() if c.cancelled_at else None,
        "created_at": c.created_at.isoformat(),
        "updated_at": c.updated_at.isoformat(),
    }


def _serialize_prescription(rx: ClinicalPrescription, doctor_name: str | None = None, patient_name: str | None = None) -> dict:
    return {
        "id": str(rx.id),
        "prescription_number": rx.prescription_number,
        "consent_id": str(rx.consent_id),
        "consultation_id": str(rx.consultation_id) if rx.consultation_id else None,
        "global_patient_id": str(rx.global_patient_id),
        "doctor_user_id": str(rx.doctor_user_id),
        "doctor_name": doctor_name,
        "patient_name": patient_name,
        "version": rx.version,
        "parent_prescription_id": str(rx.parent_prescription_id) if rx.parent_prescription_id else None,
        "root_prescription_id": str(rx.root_prescription_id) if rx.root_prescription_id else None,
        "amendment_reason": rx.amendment_reason,
        "status": rx.status,
        "content": json.loads(crypto.unwrap_tenant_dek(rx.encrypted_content, rx.consent_id)),
        "pdf_sha256": rx.pdf_sha256,
        "signing_key_id": str(rx.signing_key_id) if rx.signing_key_id else None,
        "signature_ed25519": rx.signature_ed25519,
        "verification_code": rx.verification_code,
        "issued_at": rx.issued_at.isoformat() if rx.issued_at else None,
        "signed_at": rx.signed_at.isoformat() if rx.signed_at else None,
        "created_at": rx.created_at.isoformat(),
        "updated_at": rx.updated_at.isoformat(),
    }


async def _verify_rx_crypto(db: AsyncSession, rx: ClinicalPrescription) -> tuple[str, bytes | None]:
    if not rx.pdf_encrypted:
        return ("DRAFT" if rx.status == "DRAFT" else "UNSIGNED"), None
    pdf_bytes = crypto.unwrap_tenant_dek(rx.pdf_encrypted, rx.consent_id)
    actual_sha = hashlib.sha256(pdf_bytes).hexdigest()
    if rx.pdf_sha256 and actual_sha != rx.pdf_sha256:
        return "INVALID_SIGNATURE", pdf_bytes
    if rx.status in ("UNSIGNED_ISSUED", "DRAFT", "CANCELLED"):
        return ("DRAFT" if rx.status == "DRAFT" else "UNSIGNED"), pdf_bytes
    if not rx.signature_ed25519 or not rx.signing_key_id:
        return "INVALID_SIGNATURE", pdf_bytes
    key = await db.get(DoctorSigningKey, rx.signing_key_id)
    if not key or key.user_id != rx.doctor_user_id:
        return "INVALID_SIGNATURE", pdf_bytes
    # If key was revoked before signing, invalid; if revoked after signing, still check policy/validity
    if key.status == "REVOKED" and key.revoked_at and rx.signed_at and key.revoked_at <= rx.signed_at:
        return "INVALID_SIGNATURE", pdf_bytes
    canonical = _canonical_rx_signing_payload(rx, actual_sha)
    ok = crypto.verify_report_ed25519(canonical.encode(), rx.signature_ed25519, bytes.fromhex(key.public_key_hex))
    if not ok:
        return "INVALID_SIGNATURE", pdf_bytes
    return ("AMENDED" if rx.status == "AMENDED" else "VERIFIED_SIGNATURE"), pdf_bytes


# ----------------- CONSULTATIONS & VERSIONING -----------------


@router.post("/doctors/consultations", status_code=201)
async def create_consultation_draft(
    data: ConsultationCreate,
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    grant = await authorized_grant(db, user, data.consent_id)
    await set_actor(db, user)
    previous, receipt = await prior_receipt(db, user, data, "CONSULTATION_DRAFT_CREATED")
    if previous:
        existing = await db.get(ClinicalConsultation, uuid.UUID(previous["consultation_id"]))
        if existing:
            return _serialize_consultation(existing, user.full_name)
    cid = uuid.uuid4()
    c = ClinicalConsultation(
        id=cid,
        consent_id=grant.id,
        global_patient_id=grant.global_patient_id,
        doctor_user_id=user.id,
        organization_name=(data.organization_name or user.doctor_clinic_name or "AAROGEN Clinic").strip(),
        consultation_date=data.consultation_date or datetime.now(timezone.utc),
        status="DRAFT",
        version=1,
        root_consultation_id=cid,
        encrypted_payload=crypto.wrap_tenant_dek(data.payload.model_dump_json().encode(), grant.id),
    )
    db.add(c)
    await db.flush()
    await record_audit_event(
        db, "CONSULTATION_DRAFT_CREATED", user_id=user.id, laboratory_id=grant.disclosing_tenant_id,
        details={"consultation_id": str(c.id), "consent_id": str(grant.id), **receipt},
    )
    res = _serialize_consultation(c, user.full_name)
    await db.commit()
    return res


@router.get("/doctors/consultations")
async def list_doctor_consultations(
    consent_id: uuid.UUID | None = None,
    status_filter: str | None = None,
    offset: int = 0,
    limit: int = 25,
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    if offset < 0 or not 1 <= limit <= 100:
        raise HTTPException(422, "Invalid pagination bounds")
    if not user.is_doctor_verified:
        raise HTTPException(403, "Verified doctor registration is required.")
    await set_actor(db, user)
    q = (
        select(ClinicalConsultation, GlobalPatient.full_name)
        .join(ConsentGrant, ClinicalConsultation.consent_id == ConsentGrant.id)
        .join(GlobalPatient, ClinicalConsultation.global_patient_id == GlobalPatient.id)
        .where(
            ClinicalConsultation.doctor_user_id == user.id,
            ConsentGrant.status == ConsentStatus.ACTIVE,
            ConsentGrant.scope == ConsentScope.FULL_HISTORY,
            ConsentGrant.clinical_access.is_(True),
            ConsentGrant.expires_at > datetime.now(timezone.utc),
        )
    )
    if consent_id:
        await authorized_grant(db, user, consent_id)
        q = q.where(ClinicalConsultation.consent_id == consent_id)
    if status_filter:
        q = q.where(ClinicalConsultation.status == status_filter.upper())
    rows = (await db.execute(q.order_by(ClinicalConsultation.created_at.desc()).offset(offset).limit(limit))).all()
    return [_serialize_consultation(c, user.full_name, pname) for c, pname in rows]


@router.get("/doctors/consultations/{consultation_id}")
async def get_doctor_consultation(
    consultation_id: uuid.UUID,
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    await set_actor(db, user)
    c = await db.get(ClinicalConsultation, consultation_id)
    if not c or c.doctor_user_id != user.id:
        raise HTTPException(404, "Consultation not found")
    await authorized_grant(db, user, c.consent_id)
    return _serialize_consultation(c, user.full_name)


@router.put("/doctors/consultations/{consultation_id}")
async def update_consultation_draft(
    consultation_id: uuid.UUID,
    data: ConsultationUpdate,
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    await set_actor(db, user)
    c = await db.get(ClinicalConsultation, consultation_id, with_for_update=True)
    if not c or c.doctor_user_id != user.id:
        raise HTTPException(404, "Consultation not found")
    grant = await authorized_grant(db, user, c.consent_id)
    if c.status != "DRAFT":
        raise HTTPException(409, "Finalized or amended consultations are immutable; create an amendment instead.")
    if c.version != data.expected_version:
        raise HTTPException(409, "Consultation draft was modified concurrently; refresh before saving.")
    c.encrypted_payload = crypto.wrap_tenant_dek(data.payload.model_dump_json().encode(), grant.id)
    c.version += 1
    await record_audit_event(
        db, "CONSULTATION_DRAFT_UPDATED", user_id=user.id, laboratory_id=grant.disclosing_tenant_id,
        details={"consultation_id": str(c.id), "version": c.version},
    )
    res = _serialize_consultation(c, user.full_name)
    await db.commit()
    return res


@router.post("/doctors/consultations/{consultation_id}/finalize")
async def finalize_consultation(
    consultation_id: uuid.UUID,
    data: ConsultationFinalize,
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    if not data.explicit_confirm:
        raise HTTPException(400, "Explicit confirmation is required to finalize a consultation.")
    await set_actor(db, user)
    c = await db.get(ClinicalConsultation, consultation_id, with_for_update=True)
    if not c or c.doctor_user_id != user.id:
        raise HTTPException(404, "Consultation not found")
    grant = await authorized_grant(db, user, c.consent_id)
    if c.status != "DRAFT":
        raise HTTPException(409, f"Cannot finalize consultation in {c.status} state.")
    if c.version != data.expected_version:
        raise HTTPException(409, "Version mismatch; refresh draft before finalizing.")
    c.status = "FINALIZED"
    c.finalized_at = datetime.now(timezone.utc)
    await record_audit_event(
        db, "CONSULTATION_FINALIZED", user_id=user.id, laboratory_id=grant.disclosing_tenant_id,
        details={"consultation_id": str(c.id), "version": c.version},
    )
    res = _serialize_consultation(c, user.full_name)
    await db.commit()
    return res


@router.post("/doctors/consultations/{consultation_id}/discard")
async def discard_consultation_draft(
    consultation_id: uuid.UUID,
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    await set_actor(db, user)
    c = await db.get(ClinicalConsultation, consultation_id, with_for_update=True)
    if not c or c.doctor_user_id != user.id:
        raise HTTPException(404, "Consultation not found")
    grant = await authorized_grant(db, user, c.consent_id)
    if c.status != "DRAFT":
        raise HTTPException(409, "Only DRAFT consultations may be discarded.")
    c.status = "CANCELLED"
    c.cancelled_at = datetime.now(timezone.utc)
    await record_audit_event(
        db, "CONSULTATION_DRAFT_DISCARDED", user_id=user.id, laboratory_id=grant.disclosing_tenant_id,
        details={"consultation_id": str(c.id)},
    )
    res = _serialize_consultation(c, user.full_name)
    await db.commit()
    return res


@router.post("/doctors/consultations/{consultation_id}/amend", status_code=201)
async def amend_consultation(
    consultation_id: uuid.UUID,
    data: ConsultationAmend,
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    await set_actor(db, user)
    prev = await db.get(ClinicalConsultation, consultation_id, with_for_update=True)
    if not prev or prev.doctor_user_id != user.id:
        raise HTTPException(404, "Consultation not found")
    grant = await authorized_grant(db, user, prev.consent_id)
    if prev.status != "FINALIZED":
        raise HTTPException(409, "Only FINALIZED consultations can be amended.")
    prev.status = "AMENDED"
    now = datetime.now(timezone.utc)
    amended = ClinicalConsultation(
        id=uuid.uuid4(),
        consent_id=prev.consent_id,
        global_patient_id=prev.global_patient_id,
        doctor_user_id=user.id,
        organization_name=prev.organization_name,
        consultation_date=prev.consultation_date,
        status="FINALIZED",
        version=prev.version + 1,
        parent_consultation_id=prev.id,
        root_consultation_id=prev.root_consultation_id or prev.id,
        amendment_reason=data.amendment_reason,
        encrypted_payload=crypto.wrap_tenant_dek(data.payload.model_dump_json().encode(), grant.id),
        finalized_at=now,
    )
    db.add(amended)
    await db.flush()
    await record_audit_event(
        db, "CONSULTATION_AMENDED", user_id=user.id, laboratory_id=grant.disclosing_tenant_id,
        details={"previous_id": str(prev.id), "amended_id": str(amended.id), "version": amended.version},
    )
    res = _serialize_consultation(amended, user.full_name)
    await db.commit()
    return res


@router.get("/patients/me/consultations")
async def patient_consultations(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not user.global_patient_id:
        return []
    await set_actor(db, user)
    rows = (
        await db.execute(
            select(ClinicalConsultation, User.full_name)
            .join(User, ClinicalConsultation.doctor_user_id == User.id)
            .where(
                ClinicalConsultation.global_patient_id == user.global_patient_id,
                ClinicalConsultation.status.in_(("FINALIZED", "AMENDED")),
            )
            .order_by(ClinicalConsultation.consultation_date.desc(), ClinicalConsultation.version.desc())
        )
    ).all()
    return [_serialize_consultation(c, dname, user.full_name) for c, dname in rows]


# ----------------- DOCTOR ED25519 SIGNING KEYS -----------------


@router.post("/doctors/signing-keys/challenge")
async def create_signing_key_challenge(
    data: DoctorSigningKeyChallengeRequest,
    user: User = Depends(require_doctor_session),
):
    if not user.is_doctor_verified:
        raise HTTPException(403, "Verified doctor registration is required.")
    try:
        pub_raw = bytes.fromhex(data.public_key_hex)
    except ValueError as exc:
        raise HTTPException(422, "Invalid Ed25519 public key hex.") from exc
    if len(pub_raw) != 32:
        raise HTTPException(422, "Ed25519 public key must be 32 bytes.")
    exp = int((datetime.now(timezone.utc) + timedelta(minutes=5)).timestamp())
    nonce = secrets.token_hex(8)
    body = f"DOCSIGN|{user.id}|{data.public_key_hex.lower()}|{exp}|{nonce}"
    mac = hmac.new(settings.SECRET_KEY.encode(), body.encode(), hashlib.sha256).hexdigest()
    return {"challenge_token": f"{body}|{mac}", "expires_at": exp}


@router.post("/doctors/signing-keys/enroll", status_code=201)
async def enroll_doctor_signing_key(
    data: DoctorSigningKeyEnrollRequest,
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    if not user.is_doctor_verified:
        raise HTTPException(403, "Verified doctor registration is required.")
    parts = data.challenge_token.split("|")
    if len(parts) != 6 or parts[0] != "DOCSIGN" or parts[1] != str(user.id):
        raise HTTPException(400, "Invalid signing key challenge token.")
    if parts[2] != data.public_key_hex.lower():
        raise HTTPException(400, "Challenge public key mismatch.")
    if not parts[3].isascii() or not parts[3].isdigit() or len(parts[3]) > 12 or int(parts[3]) < int(datetime.now(timezone.utc).timestamp()):
        raise HTTPException(400, "Signing key challenge expired.")
    expected_mac = hmac.new(settings.SECRET_KEY.encode(), "|".join(parts[:5]).encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_mac, parts[5]):
        raise HTTPException(400, "Invalid signing key challenge MAC.")
    pub_raw = bytes.fromhex(data.public_key_hex)
    if not crypto.verify_report_ed25519(data.challenge_token.encode(), data.proof_of_possession_b64, pub_raw):
        raise HTTPException(400, "Invalid Ed25519 proof-of-possession signature.")

    await set_actor(db, user)
    # Serialize proof consumption and never replace a signing identity on login.
    await db.execute(select(User.id).where(User.id == user.id).with_for_update())
    prior_keys = (
        await db.scalars(
            select(DoctorSigningKey).where(DoctorSigningKey.user_id == user.id)
        )
    ).all()
    if any(k.status == "ACTIVE" or k.public_key_hex == data.public_key_hex.lower() for k in prior_keys):
        raise HTTPException(409, "Existing signing key requires separate lifecycle management.")
    next_ver = 1 + max((k.key_version for k in prior_keys), default=0)

    new_key = DoctorSigningKey(
        id=uuid.uuid4(),
        user_id=user.id,
        public_key_hex=data.public_key_hex.lower(),
        key_fingerprint=hashlib.sha256(pub_raw).hexdigest(),
        key_version=next_ver,
        status="ACTIVE",
        created_at=datetime.now(timezone.utc),
    )
    db.add(new_key)
    await db.flush()
    await record_audit_event(
        db, "DOCTOR_SIGNING_KEY_ENROLLED", user_id=user.id,
        details={"key_id": str(new_key.id), "key_version": new_key.key_version, "fingerprint": new_key.key_fingerprint},
    )
    await db.commit()
    return {
        "id": str(new_key.id),
        "key_version": new_key.key_version,
        "key_fingerprint": new_key.key_fingerprint,
        "status": new_key.status,
    }


@router.get("/doctors/signing-keys")
async def list_doctor_signing_keys(
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    await set_actor(db, user)
    keys = (
        await db.scalars(
            select(DoctorSigningKey).where(DoctorSigningKey.user_id == user.id).order_by(DoctorSigningKey.key_version.desc())
        )
    ).all()
    return [
        {
            "id": str(k.id),
            "public_key_hex": k.public_key_hex,
            "key_fingerprint": k.key_fingerprint,
            "key_version": k.key_version,
            "status": k.status,
            "revoked_at": k.revoked_at.isoformat() if k.revoked_at else None,
            "revocation_reason": k.revocation_reason,
            "created_at": k.created_at.isoformat(),
        }
        for k in keys
    ]


@router.post("/doctors/signing-keys/{key_id}/revoke")
async def revoke_doctor_signing_key(
    key_id: uuid.UUID,
    data: DoctorSigningKeyRevokeRequest,
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    await set_actor(db, user)
    k = await db.get(DoctorSigningKey, key_id, with_for_update=True)
    if not k or k.user_id != user.id:
        raise HTTPException(404, "Signing key not found")
    if k.status == "REVOKED":
        return {"id": str(k.id), "status": "REVOKED"}
    k.status = "REVOKED"
    k.revoked_at = datetime.now(timezone.utc)
    k.revocation_reason = data.reason
    await record_audit_event(
        db, "DOCTOR_SIGNING_KEY_REVOKED", user_id=user.id,
        details={"key_id": str(k.id), "reason": data.reason},
    )
    await db.commit()
    return {"id": str(k.id), "status": "REVOKED"}


# ----------------- PRESCRIPTIONS, PDF, SIGNING & AMENDMENTS -----------------


@router.post("/doctors/prescriptions", status_code=201)
async def create_prescription_draft(
    data: PrescriptionCreate,
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    grant = await authorized_grant(db, user, data.consent_id)
    await set_actor(db, user)
    previous, receipt = await prior_receipt(db, user, data, "PRESCRIPTION_DRAFT_CREATED")
    if previous:
        existing = await db.get(ClinicalPrescription, uuid.UUID(previous["prescription_id"]))
        if existing:
            return _serialize_prescription(existing, user.full_name)
    if data.consultation_id:
        cons = await db.get(ClinicalConsultation, data.consultation_id)
        if not cons or cons.doctor_user_id != user.id or cons.consent_id != grant.id:
            raise HTTPException(404, "Associated consultation not found for this consent.")
    rx_id = uuid.uuid4()
    rx_num = f"RX-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"
    rx = ClinicalPrescription(
        id=rx_id,
        prescription_number=rx_num,
        consent_id=grant.id,
        consultation_id=data.consultation_id,
        global_patient_id=grant.global_patient_id,
        doctor_user_id=user.id,
        version=1,
        root_prescription_id=rx_id,
        status="DRAFT",
        encrypted_content=crypto.wrap_tenant_dek(data.content.model_dump_json().encode(), grant.id),
    )
    db.add(rx)
    await db.flush()
    await record_audit_event(
        db, "PRESCRIPTION_DRAFT_CREATED", user_id=user.id, laboratory_id=grant.disclosing_tenant_id,
        details={"prescription_id": str(rx.id), "prescription_number": rx_num, **receipt},
    )
    res = _serialize_prescription(rx, user.full_name)
    await db.commit()
    return res


@router.put("/doctors/prescriptions/{prescription_id}")
async def update_prescription_draft(
    prescription_id: uuid.UUID,
    data: PrescriptionUpdate,
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    await set_actor(db, user)
    rx = await db.get(ClinicalPrescription, prescription_id, with_for_update=True)
    if not rx or rx.doctor_user_id != user.id:
        raise HTTPException(404, "Prescription not found")
    grant = await authorized_grant(db, user, rx.consent_id)
    if rx.status != "DRAFT":
        raise HTTPException(409, "Issued prescriptions are immutable; create an amendment instead.")
    if rx.version != data.expected_version:
        raise HTTPException(409, "Prescription draft modified concurrently.")
    rx.encrypted_content = crypto.wrap_tenant_dek(data.content.model_dump_json().encode(), grant.id)
    rx.version += 1
    rx.pdf_encrypted = None
    rx.pdf_sha256 = None
    await record_audit_event(
        db, "PRESCRIPTION_DRAFT_UPDATED", user_id=user.id, laboratory_id=grant.disclosing_tenant_id,
        details={"prescription_id": str(rx.id), "version": rx.version},
    )
    res = _serialize_prescription(rx, user.full_name)
    await db.commit()
    return res


@router.get("/doctors/prescriptions")
async def list_doctor_prescriptions(
    consent_id: uuid.UUID | None = None,
    status_filter: str | None = None,
    offset: int = 0,
    limit: int = 25,
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    if offset < 0 or not 1 <= limit <= 100:
        raise HTTPException(422, "Invalid pagination bounds")
    if not user.is_doctor_verified:
        raise HTTPException(403, "Verified doctor registration is required.")
    await set_actor(db, user)
    q = (
        select(ClinicalPrescription, GlobalPatient.full_name)
        .join(ConsentGrant, ClinicalPrescription.consent_id == ConsentGrant.id)
        .join(GlobalPatient, ClinicalPrescription.global_patient_id == GlobalPatient.id)
        .where(
            ClinicalPrescription.doctor_user_id == user.id,
            ConsentGrant.status == ConsentStatus.ACTIVE,
            ConsentGrant.scope == ConsentScope.FULL_HISTORY,
            ConsentGrant.clinical_access.is_(True),
            ConsentGrant.expires_at > datetime.now(timezone.utc),
        )
    )
    if consent_id:
        await authorized_grant(db, user, consent_id)
        q = q.where(ClinicalPrescription.consent_id == consent_id)
    if status_filter:
        q = q.where(ClinicalPrescription.status == status_filter.upper())
    rows = (await db.execute(q.order_by(ClinicalPrescription.created_at.desc()).offset(offset).limit(limit))).all()
    return [_serialize_prescription(rx, user.full_name, pname) for rx, pname in rows]


async def _render_rx_pdf(db: AsyncSession, rx: ClinicalPrescription, doctor: User, status_override: str | None = None, sig_preview: str | None = None, vcode: str | None = None) -> bytes:
    patient = await db.get(GlobalPatient, rx.global_patient_id)
    content = json.loads(crypto.unwrap_tenant_dek(rx.encrypted_content, rx.consent_id))
    return PrescriptionPDFService.generate_pdf(
        prescription_number=rx.prescription_number,
        version=rx.version,
        status=status_override or rx.status,
        doctor_name=doctor.full_name,
        doctor_nmc_number=doctor.doctor_nmc_number,
        doctor_qualification=None,
        doctor_specialization=doctor.doctor_specialization,
        organization_name=doctor.doctor_clinic_name or "AAROGEN Clinic",
        patient_name=patient.full_name if patient else "Patient",
        patient_health_id=patient.permanent_patient_id if patient else None,
        consultation_date=rx.created_at,
        medicines=content.get("medicines", []),
        clinical_notes=content.get("clinical_notes", ""),
        follow_up_instructions=content.get("follow_up_instructions", ""),
        verification_code=vcode or rx.verification_code,
        signature_ed25519=sig_preview or rx.signature_ed25519,
    )


@router.post("/doctors/prescriptions/{prescription_id}/prepare-issue")
async def prepare_prescription_issue(
    prescription_id: uuid.UUID,
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    await set_actor(db, user)
    rx = await db.get(ClinicalPrescription, prescription_id, with_for_update=True)
    if not rx or rx.doctor_user_id != user.id:
        raise HTTPException(404, "Prescription not found")
    grant = await authorized_grant(db, user, rx.consent_id)
    if rx.status != "DRAFT":
        raise HTTPException(409, "Only DRAFT prescriptions can be prepared for issuance.")
    vcode = rx.verification_code or f"RXV-{secrets.token_urlsafe(12)}"
    pdf_bytes = await _render_rx_pdf(db, rx, user, status_override="SIGNED", sig_preview="PENDING-ED25519", vcode=vcode)
    pdf_sha = hashlib.sha256(pdf_bytes).hexdigest()
    rx.pdf_encrypted = crypto.wrap_tenant_dek(pdf_bytes, grant.id)
    rx.pdf_sha256 = pdf_sha
    rx.verification_code = vcode
    await db.commit()
    return {
        "prescription_id": str(rx.id),
        "prescription_number": rx.prescription_number,
        "version": rx.version,
        "pdf_sha256": pdf_sha,
        "verification_code": vcode,
        "canonical_signing_payload": _canonical_rx_signing_payload(rx, pdf_sha),
    }


@router.post("/doctors/prescriptions/{prescription_id}/issue")
async def issue_prescription(
    prescription_id: uuid.UUID,
    data: PrescriptionIssue,
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    if not data.reviewed_confirm:
        raise HTTPException(400, "Explicit review confirmation is required before issuance.")
    if data.allow_unsigned and (data.signature_ed25519 is not None or data.signing_key_id is not None):
        raise HTTPException(422,"Submit a single issuance mode")
    await set_actor(db, user)
    rx = await db.get(ClinicalPrescription, prescription_id, with_for_update=True)
    if not rx or rx.doctor_user_id != user.id:
        raise HTTPException(404, "Prescription not found")
    grant = await authorized_grant(db, user, rx.consent_id)
    if rx.status != "DRAFT":
        raise HTTPException(409, "Prescription already issued or cancelled.")
    if rx.consultation_id:
        linked = await db.get(ClinicalConsultation,rx.consultation_id,with_for_update=True)
        if (not linked or linked.status!="FINALIZED" or linked.doctor_user_id!=user.id
                or linked.global_patient_id!=rx.global_patient_id or linked.consent_id!=rx.consent_id):
            raise HTTPException(409,"Current finalized consultation required")
    now = datetime.now(timezone.utc)

    if data.signature_ed25519:
        if not rx.pdf_sha256 or not rx.pdf_encrypted:
            raise HTTPException(400, "Call prepare-issue before submitting a digital signature.")
        if not data.signing_key_id:
            raise HTTPException(400, "signing_key_id is required when submitting a signature.")
        key = await db.get(DoctorSigningKey, data.signing_key_id, with_for_update=True)
        if not key or key.user_id != user.id or key.status != "ACTIVE":
            await record_audit_event(
                db, "PRESCRIPTION_SIGNATURE_FAILED", user_id=user.id,
                details={"prescription_id": str(rx.id), "reason": "invalid_or_revoked_key"},
            )
            await db.commit()
            raise HTTPException(403, "An active personal Doctor signing key is required.")
        canonical = _canonical_rx_signing_payload(rx, rx.pdf_sha256)
        if not crypto.verify_report_ed25519(canonical.encode(), data.signature_ed25519, bytes.fromhex(key.public_key_hex)):
            await record_audit_event(
                db, "PRESCRIPTION_SIGNATURE_FAILED", user_id=user.id,
                details={"prescription_id": str(rx.id), "reason": "signature_verification_failed"},
            )
            await db.commit()
            raise HTTPException(400, "Ed25519 signature verification failed for this prescription digest.")
        rx.status = "SIGNED"
        rx.signing_key_id = key.id
        rx.signature_ed25519 = data.signature_ed25519
        rx.signed_payload_hash = hashlib.sha256(canonical.encode()).hexdigest()
        rx.signed_at = now
        rx.issued_at = now
    elif data.allow_unsigned:
        pdf_bytes = await _render_rx_pdf(db, rx, user, status_override="UNSIGNED_ISSUED")
        rx.pdf_encrypted = crypto.wrap_tenant_dek(pdf_bytes, grant.id)
        rx.pdf_sha256 = hashlib.sha256(pdf_bytes).hexdigest()
        rx.status = "UNSIGNED_ISSUED"
        rx.issued_at = now
    else:
        raise HTTPException(400, "Digital signature is required unless unsigned issuance is explicitly confirmed.")

    if rx.parent_prescription_id:
        parent = await db.get(ClinicalPrescription, rx.parent_prescription_id, with_for_update=True)
        if (not parent or parent.status not in ("SIGNED","UNSIGNED_ISSUED") or parent.doctor_user_id!=user.id
                or parent.global_patient_id!=rx.global_patient_id or parent.consent_id!=rx.consent_id):
            raise HTTPException(409,"Current issued parent required")
        parent.status = "AMENDED"

    await record_audit_event(
        db, "PRESCRIPTION_ISSUED", user_id=user.id, laboratory_id=grant.disclosing_tenant_id,
        details={"prescription_id": str(rx.id), "status": rx.status, "version": rx.version, "pdf_sha256": rx.pdf_sha256},
    )
    res = _serialize_prescription(rx, user.full_name)
    await db.commit()
    return res


@router.post("/doctors/prescriptions/{prescription_id}/amend", status_code=201)
async def amend_prescription(
    prescription_id: uuid.UUID,
    data: PrescriptionAmend,
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    await set_actor(db, user)
    prev = await db.get(ClinicalPrescription, prescription_id, with_for_update=True)
    if not prev or prev.doctor_user_id != user.id:
        raise HTTPException(404, "Prescription not found")
    grant = await authorized_grant(db, user, prev.consent_id)
    if prev.status not in ("SIGNED", "UNSIGNED_ISSUED"):
        raise HTTPException(409, "Only issued prescriptions may be amended.")
    if await db.scalar(select(ClinicalPrescription.id).where(
        ClinicalPrescription.parent_prescription_id==prev.id, ClinicalPrescription.status=="DRAFT")):
        raise HTTPException(409,"Amendment already pending")
    rx_num = f"{prev.prescription_number.split('-V')[0]}-V{prev.version + 1}"
    amended = ClinicalPrescription(
        id=uuid.uuid4(),
        prescription_number=rx_num,
        consent_id=prev.consent_id,
        consultation_id=prev.consultation_id,
        global_patient_id=prev.global_patient_id,
        doctor_user_id=user.id,
        version=prev.version + 1,
        parent_prescription_id=prev.id,
        root_prescription_id=prev.root_prescription_id or prev.id,
        amendment_reason=data.amendment_reason,
        status="DRAFT",
        encrypted_content=crypto.wrap_tenant_dek(data.content.model_dump_json().encode(), grant.id),
    )
    db.add(amended)
    await db.flush()
    await record_audit_event(
        db, "PRESCRIPTION_AMENDMENT_DRAFTED", user_id=user.id, laboratory_id=grant.disclosing_tenant_id,
        details={"previous_id": str(prev.id), "amended_id": str(amended.id), "version": amended.version},
    )
    res = _serialize_prescription(amended, user.full_name)
    await db.commit()
    return res


@router.post("/doctors/prescriptions/{prescription_id}/cancel")
async def cancel_prescription(prescription_id:uuid.UUID,data:PrescriptionCancellation,
                              user:User=Depends(require_doctor_session),db:AsyncSession=Depends(get_db)):
    await set_actor(db,user)
    rx=await db.get(ClinicalPrescription,prescription_id,with_for_update=True)
    if not rx or rx.doctor_user_id!=user.id:
        raise HTTPException(404,"Prescription unavailable")
    grant=await authorized_grant(db,user,rx.consent_id)
    if rx.version!=data.expected_version or rx.status not in ("DRAFT","SIGNED","UNSIGNED_ISSUED"):
        raise HTTPException(409,"Current draft or issued prescription required")
    previous=rx.status
    rx.status="CANCELLED"
    await record_audit_event(db,"PRESCRIPTION_CANCELLED",user.id,grant.disclosing_tenant_id,
        details={"prescription_id":str(rx.id),"version":rx.version,"prior":previous,
                 "reason_encrypted":crypto.wrap_tenant_dek(data.reason.encode(),grant.id)})
    await db.commit()
    return {"id":prescription_id,"status":"CANCELLED"}


@router.get("/doctors/prescriptions/{prescription_id}/pdf")
async def get_doctor_prescription_pdf(
    prescription_id: uuid.UUID,
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    await set_actor(db, user)
    rx = await db.get(ClinicalPrescription, prescription_id)
    if not rx or rx.doctor_user_id != user.id:
        raise HTTPException(404, "Prescription not found")
    await authorized_grant(db, user, rx.consent_id)
    if rx.status=="CANCELLED":
        raise HTTPException(409,"Cancelled prescription unavailable for use")
    sig_status, pdf_bytes = await _verify_rx_crypto(db, rx)
    if sig_status in ("INVALID_SIGNATURE", "DRAFT"):
        raise HTTPException(409, "Issued document verification required.")
    if pdf_bytes is None:
        raise HTTPException(404, "Prescription PDF not generated.")
    signer = await db.get(DoctorSigningKey, rx.signing_key_id) if rx.signing_key_id else None
    await record_audit_event(
        db, "PRESCRIPTION_PDF_VIEWED", user_id=user.id,
        details={"prescription_id": str(rx.id), "signature_status": sig_status},
    )
    await db.commit()
    return {
        "prescription_id": str(rx.id),
        "prescription_number": rx.prescription_number,
        "version": rx.version,
        "status": rx.status,
        "signature_status": sig_status,
        "signer_public_key_hex": signer.public_key_hex if signer else None,
        "pdf_sha256": hashlib.sha256(pdf_bytes).hexdigest(),
        "verification_code": rx.verification_code,
        "pdf_b64": base64.b64encode(pdf_bytes).decode(),
    }


@router.get("/patients/me/prescriptions")
async def list_patient_prescriptions(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not user.global_patient_id:
        return []
    await set_actor(db, user)
    rows = (
        await db.execute(
            select(ClinicalPrescription, User.full_name)
            .join(User, ClinicalPrescription.doctor_user_id == User.id)
            .where(
                ClinicalPrescription.global_patient_id == user.global_patient_id,
                ClinicalPrescription.status.in_(("UNSIGNED_ISSUED", "SIGNED", "AMENDED")),
            )
            .order_by(ClinicalPrescription.issued_at.desc(), ClinicalPrescription.version.desc())
        )
    ).all()
    return [_serialize_prescription(rx, dname, user.full_name) for rx, dname in rows]


@router.get("/patients/me/prescriptions/{prescription_id}/pdf")
async def get_patient_prescription_pdf(
    prescription_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not user.global_patient_id:
        raise HTTPException(403, "Patient identity required.")
    await set_actor(db, user)
    rx = await db.get(ClinicalPrescription, prescription_id)
    if not rx or rx.global_patient_id != user.global_patient_id or rx.status in ("DRAFT", "CANCELLED"):
        raise HTTPException(404, "Prescription not found")
    sig_status, pdf_bytes = await _verify_rx_crypto(db, rx)
    if sig_status == "INVALID_SIGNATURE":
        raise HTTPException(409, "Document verification failed.")
    signer = await db.get(DoctorSigningKey, rx.signing_key_id) if rx.signing_key_id else None
    if pdf_bytes is None:
        raise HTTPException(404, "Prescription PDF not generated.")
    await record_audit_event(
        db, "PATIENT_PRESCRIPTION_PDF_VIEWED", user_id=user.id,
        details={"prescription_id": str(rx.id), "signature_status": sig_status},
    )
    await db.commit()
    return {
        "prescription_id": str(rx.id),
        "prescription_number": rx.prescription_number,
        "version": rx.version,
        "status": rx.status,
        "signature_status": sig_status,
        "signer_public_key_hex": signer.public_key_hex if signer else None,
        "pdf_sha256": hashlib.sha256(pdf_bytes).hexdigest(),
        "verification_code": rx.verification_code,
        "pdf_b64": base64.b64encode(pdf_bytes).decode(),
    }


@router.get("/prescriptions/verify/{verification_code}")
async def verify_prescription_qr_code(
    verification_code: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    ip = extract_client_ip(request)
    rl = await check_rate_limit(f"rx-qr-verify-{ip}", 30, 60, session=db, fail_closed_on_redis_outage=False)
    if not rl.allowed:
        raise HTTPException(429, "Verification rate limit exceeded")
    await db.execute(
        text("SELECT set_config('app.rx_verify_code', :code, true)"),
        {"code": verification_code.strip()},
    )
    row = (
        await db.execute(
            text("SELECT * FROM clinical_verify_rx_lookup(:code)"),
            {"code": verification_code.strip()},
        )
    ).mappings().first()
    if not row:
        raise HTTPException(404, "Verification code not found")
    sig_status = "INVALID_SIGNATURE"
    if row["signature_ed25519"] and row["public_key_hex"] and row["pdf_sha256"]:
        if not (row["key_status"] == "REVOKED" and row["key_revoked_at"] and row["signed_at"] and row["key_revoked_at"] <= row["signed_at"]):
            canonical = (
                f"RX|{row['prescription_number']}|v{row['version']}|{row['pdf_sha256']}|"
                f"{row['doctor_user_id']}|{row['global_patient_id']}"
            )
            if crypto.verify_report_ed25519(
                canonical.encode(), row["signature_ed25519"], bytes.fromhex(row["public_key_hex"])
            ):
                sig_status = "AMENDED" if row["status"] == "AMENDED" else "VERIFIED_SIGNATURE"
    return {
        "valid": sig_status == "VERIFIED_SIGNATURE" and row["status"] == "SIGNED",
        "status": row["status"],
        "signature_status": sig_status,
        "prescription_number": row["prescription_number"],
        "version": row["version"],
        "issued_at": row["issued_at"].isoformat() if row["issued_at"] else None,
        "doctor_name": row["doctor_name"],
        "doctor_nmc_number": row["doctor_nmc_number"],
    }


# ----------------- DOCTOR AVAILABILITY & APPOINTMENTS -----------------


@router.post("/doctors/availability", status_code=201)
async def create_doctor_availability(
    data: AvailabilitySlotCreate,
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    if not user.is_doctor_verified:
        raise HTTPException(403, "Verified doctor registration is required.")
    if data.slot_end <= data.slot_start:
        raise HTTPException(422, "slot_end must be after slot_start.")
    try:
        ZoneInfo(data.timezone_name)
    except ZoneInfoNotFoundError as exc:
        raise HTTPException(422, "Invalid IANA timezone_name.") from exc
    await set_actor(db, user)
    overlap = await db.scalar(
        select(DoctorAvailabilitySlot.id).where(
            DoctorAvailabilitySlot.doctor_user_id == user.id,
            DoctorAvailabilitySlot.status != "CANCELLED",
            and_(
                DoctorAvailabilitySlot.slot_start < data.slot_end,
                DoctorAvailabilitySlot.slot_end > data.slot_start,
            ),
        )
    )
    if overlap:
        raise HTTPException(409, "Slot overlaps an existing availability window.")
    slot = DoctorAvailabilitySlot(
        id=uuid.uuid4(),
        doctor_user_id=user.id,
        organization_name=(data.organization_name or user.doctor_clinic_name or "AAROGEN Clinic").strip(),
        slot_start=data.slot_start,
        slot_end=data.slot_end,
        timezone_name=data.timezone_name,
        status="AVAILABLE",
    )
    db.add(slot)
    await db.flush()
    await record_audit_event(
        db, "DOCTOR_AVAILABILITY_CREATED", user_id=user.id,
        details={"slot_id": str(slot.id), "slot_start": data.slot_start.isoformat()},
    )
    await db.commit()
    return {
        "id": str(slot.id),
        "doctor_user_id": str(slot.doctor_user_id),
        "organization_name": slot.organization_name,
        "slot_start": slot.slot_start.isoformat(),
        "slot_end": slot.slot_end.isoformat(),
        "timezone_name": slot.timezone_name,
        "status": slot.status,
    }


@router.get("/doctors/availability")
async def list_own_availability(
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    await set_actor(db, user)
    slots = (
        await db.scalars(
            select(DoctorAvailabilitySlot)
            .where(DoctorAvailabilitySlot.doctor_user_id == user.id)
            .order_by(DoctorAvailabilitySlot.slot_start.asc())
        )
    ).all()
    return [
        {
            "id": str(s.id),
            "organization_name": s.organization_name,
            "slot_start": s.slot_start.isoformat(),
            "slot_end": s.slot_end.isoformat(),
            "timezone_name": s.timezone_name,
            "status": s.status,
        }
        for s in slots
    ]


@router.get("/doctors/{doctor_id}/availability")
async def list_doctor_public_availability(
    doctor_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    doc = await db.get(User, doctor_id)
    if not doc or not doc.is_doctor or not doc.is_doctor_verified or not doc.is_active:
        raise HTTPException(404, "Verified doctor not found")
    await set_actor(db, user)
    slots = (
        await db.scalars(
            select(DoctorAvailabilitySlot)
            .where(
                DoctorAvailabilitySlot.doctor_user_id == doctor_id,
                DoctorAvailabilitySlot.status == "AVAILABLE",
                DoctorAvailabilitySlot.slot_end > datetime.now(timezone.utc),
            )
            .order_by(DoctorAvailabilitySlot.slot_start.asc())
        )
    ).all()
    return [
        {
            "id": str(s.id),
            "doctor_user_id": str(s.doctor_user_id),
            "doctor_name": doc.full_name,
            "organization_name": s.organization_name,
            "slot_start": s.slot_start.isoformat(),
            "slot_end": s.slot_end.isoformat(),
            "timezone_name": s.timezone_name,
            "status": s.status,
        }
        for s in slots
    ]


@router.post("/appointments/doctors", status_code=201)
async def book_doctor_appointment(
    data: AppointmentBookRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not user.global_patient_id:
        raise HTTPException(403, "Patient identity is required to book an appointment.")
    await set_actor(db, user)
    if data.idempotency_key:
        existing = await db.scalar(
            select(DoctorAppointment).where(
                DoctorAppointment.patient_user_id == user.id,
                DoctorAppointment.idempotency_key == data.idempotency_key,
            )
        )
        if existing:
            return {
                "id": str(existing.id),
                "slot_id": str(existing.slot_id),
                "doctor_user_id": str(existing.doctor_user_id),
                "status": existing.status,
            }
    slot = await db.get(DoctorAvailabilitySlot, data.slot_id, with_for_update=True)
    if not slot or slot.status != "AVAILABLE" or slot.slot_end <= datetime.now(timezone.utc):
        raise HTTPException(409, "Selected slot is no longer available.")
    slot.status = "BOOKED"
    appt = DoctorAppointment(
        id=uuid.uuid4(),
        slot_id=slot.id,
        doctor_user_id=slot.doctor_user_id,
        global_patient_id=user.global_patient_id,
        patient_user_id=user.id,
        status="CONFIRMED",
        reason=data.reason or None,
        idempotency_key=data.idempotency_key,
    )
    db.add(appt)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, "Slot already reserved.") from exc
    await record_audit_event(
        db, "DOCTOR_APPOINTMENT_BOOKED", user_id=user.id,
        details={"appointment_id": str(appt.id), "slot_id": str(slot.id), "doctor_user_id": str(slot.doctor_user_id)},
    )
    await db.commit()
    return {
        "id": str(appt.id),
        "slot_id": str(appt.slot_id),
        "doctor_user_id": str(appt.doctor_user_id),
        "status": appt.status,
        "slot_start": slot.slot_start.isoformat(),
        "slot_end": slot.slot_end.isoformat(),
    }


@router.get("/patients/me/appointments")
async def list_patient_appointments(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not user.global_patient_id:
        return []
    await set_actor(db, user)
    rows = (
        await db.execute(
            select(DoctorAppointment, DoctorAvailabilitySlot, User.full_name)
            .join(DoctorAvailabilitySlot, DoctorAppointment.slot_id == DoctorAvailabilitySlot.id)
            .join(User, DoctorAppointment.doctor_user_id == User.id)
            .where(DoctorAppointment.patient_user_id == user.id)
            .order_by(DoctorAvailabilitySlot.slot_start.desc())
        )
    ).all()
    return [
        {
            "id": str(a.id),
            "slot_id": str(a.slot_id),
            "doctor_user_id": str(a.doctor_user_id),
            "doctor_name": dname,
            "organization_name": s.organization_name,
            "slot_start": s.slot_start.isoformat(),
            "slot_end": s.slot_end.isoformat(),
            "timezone_name": s.timezone_name,
            "status": a.status,
            "reason": a.reason,
            "cancellation_reason": a.cancellation_reason,
        }
        for a, s, dname in rows
    ]


@router.get("/doctors/appointments")
async def list_doctor_appointments(
    user: User = Depends(require_doctor_session),
    db: AsyncSession = Depends(get_db),
):
    await set_actor(db, user)
    rows = (
        await db.execute(
            select(DoctorAppointment, DoctorAvailabilitySlot, GlobalPatient.full_name)
            .join(DoctorAvailabilitySlot, DoctorAppointment.slot_id == DoctorAvailabilitySlot.id)
            .join(GlobalPatient, DoctorAppointment.global_patient_id == GlobalPatient.id)
            .where(DoctorAppointment.doctor_user_id == user.id)
            .order_by(DoctorAvailabilitySlot.slot_start.asc())
        )
    ).all()
    return [
        {
            "id": str(a.id),
            "slot_id": str(a.slot_id),
            "patient_name": pname,
            "organization_name": s.organization_name,
            "slot_start": s.slot_start.isoformat(),
            "slot_end": s.slot_end.isoformat(),
            "timezone_name": s.timezone_name,
            "status": a.status,
            "reason": a.reason,
            "cancellation_reason": a.cancellation_reason,
        }
        for a, s, pname in rows
    ]


@router.post("/appointments/doctors/{appointment_id}/cancel")
async def cancel_doctor_appointment(
    appointment_id: uuid.UUID,
    data: AppointmentCancelRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await set_actor(db, user)
    appt = await db.get(DoctorAppointment, appointment_id, with_for_update=True)
    if not appt or (appt.patient_user_id != user.id and appt.doctor_user_id != user.id):
        raise HTTPException(404, "Appointment not found")
    if appt.status != "CONFIRMED":
        raise HTTPException(409, f"Cannot cancel appointment in {appt.status} state.")
    slot = await db.get(DoctorAvailabilitySlot, appt.slot_id, with_for_update=True)
    appt.status = "CANCELLED"
    appt.cancellation_reason = data.reason
    if slot and slot.slot_start > datetime.now(timezone.utc):
        slot.status = "AVAILABLE"
    await record_audit_event(
        db, "DOCTOR_APPOINTMENT_CANCELLED", user_id=user.id,
        details={"appointment_id": str(appt.id), "reason": data.reason},
    )
    await db.commit()
    return {"id": str(appt.id), "status": appt.status}


@router.post("/appointments/doctors/{appointment_id}/reschedule", status_code=201)
async def reschedule_doctor_appointment(
    appointment_id: uuid.UUID,
    data: AppointmentRescheduleRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await set_actor(db, user)
    old = await db.get(DoctorAppointment, appointment_id, with_for_update=True)
    if not old or (old.patient_user_id != user.id and old.doctor_user_id != user.id):
        raise HTTPException(404, "Appointment not found")
    if old.status != "CONFIRMED":
        raise HTTPException(409, "Only CONFIRMED appointments may be rescheduled.")
    new_slot = await db.get(DoctorAvailabilitySlot, data.new_slot_id, with_for_update=True)
    if not new_slot or new_slot.status != "AVAILABLE" or new_slot.slot_end <= datetime.now(timezone.utc):
        raise HTTPException(409, "New slot is not available.")
    old_slot = await db.get(DoctorAvailabilitySlot, old.slot_id, with_for_update=True)
    old.status = "RESCHEDULED"
    if old_slot and old_slot.slot_start > datetime.now(timezone.utc):
        old_slot.status = "AVAILABLE"
    new_slot.status = "BOOKED"
    new_appt = DoctorAppointment(
        id=uuid.uuid4(),
        slot_id=new_slot.id,
        doctor_user_id=new_slot.doctor_user_id,
        global_patient_id=old.global_patient_id,
        patient_user_id=old.patient_user_id,
        status="CONFIRMED",
        reason=data.reason or old.reason,
        rescheduled_from_id=old.id,
    )
    db.add(new_appt)
    await db.flush()
    await record_audit_event(
        db, "DOCTOR_APPOINTMENT_RESCHEDULED", user_id=user.id,
        details={"old_id": str(old.id), "new_id": str(new_appt.id), "new_slot_id": str(new_slot.id)},
    )
    await db.commit()
    return {"id": str(new_appt.id), "slot_id": str(new_slot.id), "status": new_appt.status}
