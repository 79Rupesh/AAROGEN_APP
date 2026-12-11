import base64
import hashlib
import json
import uuid
from datetime import datetime, timezone, timedelta
from typing import List, Optional
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status, Request
from sqlalchemy import select, or_, and_, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.public_keys import public_vault_key
from app.core.database import get_db, set_tenant_context
from app.api.deps import TenantSecurityDependency, Permission, TenantContext, get_current_user
from app.models.user import User
from app.models.laboratory import Laboratory
from app.models.patient import GlobalPatient, LabPatientRecord, OTPVerification, PatientRecoveryEvent
from app.models.diagnostic import (
    Sample,
    TestOrder,
    DiagnosticReport,
    PathologistSigningKey,
    ReportKeyCapsule,
    ReportStatus,
    OrderStatus,
)
from app.models.consent import ConsentGrant, ConsentStatus, ConsentScope
from app.schemas.patient import (
    PatientCreate,
    PatientResponse,
    PatientProfile,
    PatientLookupRequest,
    PatientPublicKeyUpdate,
    PatientReportListItem,
    EncryptedReportResponse,
    KeyCapsuleSchema,
    DemoReportGenerateRequest,
    OTPRequestSchema,
    OTPRequestResponse,
    OTPVerifySchema,
    PatientSelfRegister,
    PatientCardResponse,
    PatientRecoveryRequest,
    PatientRecoveryResponse,
    QRResolveRequest,
    QRResolveResponse,
)
from app.services.audit import record_audit_event
from app.services.patient_id_service import PatientIDService
from app.services.otp_service import OTPFailure, OTPResult, OTPService, normalize_indian_mobile
from app.core.security import hash_password, extract_client_ip
from app.core.crypto import (
    compute_blind_index,
    encrypt_aes_gcm,
    generate_symmetric_dek,
    wrap_tenant_dek,
    unwrap_tenant_dek,
    generate_ed25519_keypair,
    generate_x25519_keypair,
)
from app.services.report_generator import ClinicalReportGenerator
from app.services.storage import save_encrypted_report_payload, load_encrypted_report_payload

router = APIRouter()


@router.get("/me/profile", response_model=PatientProfile)
async def read_my_profile(user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db)):
    profile = await session.scalar(select(User.profile_encrypted).where(User.id == user.id))
    if not profile:
        return PatientProfile()
    return PatientProfile.model_validate_json(unwrap_tenant_dek(profile, user.id))


@router.put("/me/profile", response_model=PatientProfile)
async def save_my_profile(data: PatientProfile, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db)):
    user.profile_encrypted = wrap_tenant_dek(data.model_dump_json().encode(), user.id)
    await session.commit()
    return data


@router.get("/sharing-laboratories")
async def list_sharing_labs(user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db)):
    rows = await session.execute(select(Laboratory.id, Laboratory.name, Laboratory.code, Laboratory.is_active)
                                 .where(Laboratory.is_active.is_(True)).order_by(Laboratory.name))
    return rows.mappings().all()


def new_lab_record(laboratory_id: uuid.UUID, data: PatientCreate, global_patient: GlobalPatient | None):
    # 2. Generate local unique MRN (e.g. MRN-A1B2C3)
    lab_mrn = f"MRN-{uuid.uuid4().hex[:8].upper()}"

    # 3. Encrypt demographic payload and wrap DEK with tenant KEK (never discard DEK)
    dek = generate_symmetric_dek()
    enc_name = encrypt_aes_gcm(data.full_name.strip().encode("utf-8"), dek)
    demo_dict = {
        "birth_year": data.birth_year,
        "dob": data.dob.isoformat() if data.dob else None,
        "mobile": data.phone_number,
        "gender": data.gender,
        "address": data.address
    }
    enc_demo = encrypt_aes_gcm(json.dumps(demo_dict).encode("utf-8"), dek)
    wrapped_dek = wrap_tenant_dek(dek, laboratory_id)

    # 4. Save LabPatientRecord (Protected by RLS)
    record = LabPatientRecord(
        tenant_id=laboratory_id,
        global_patient_id=global_patient.id if global_patient else None,
        lab_mrn=lab_mrn,
        full_name_encrypted=f"{enc_name['ciphertext']}:{enc_name['nonce']}",
        demographics_encrypted=enc_demo,
        wrapped_dek=wrapped_dek,
        blood_group=data.blood_group.upper().strip() if data.blood_group else None,
        is_active=True
    )
    return record


# ----------------- LABORATORY-ISOLATED PATIENT MANAGEMENT -----------------

@router.post(
    "/{laboratory_id}/patients",
    response_model=PatientResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new patient within a laboratory tenant (Encrypted Demographics)"
)
async def register_patient(
    laboratory_id: uuid.UUID,
    data: PatientCreate,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.REGISTER_PATIENT)),
    session: AsyncSession = Depends(get_db)
) -> PatientResponse:
    # 1. Generate or link GlobalPatient if phone number provided
    global_patient: Optional[GlobalPatient] = None
    if data.permanent_patient_id:
        global_patient = await session.scalar(select(GlobalPatient).where(
            PatientIDService.matches_reference(data.permanent_patient_id)).with_for_update())
        if not global_patient or (global_patient.full_name or "").strip().casefold() != data.full_name.strip().casefold():
            raise HTTPException(status_code=422, detail="Health ID and patient name do not match.")
    elif data.phone_number:
        try:
            canonical_phone = normalize_indian_mobile(data.phone_number)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        blind_idx = compute_blind_index(canonical_phone)
        await session.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key,0))"), {"key": blind_idx})
        stmt = select(GlobalPatient).where(GlobalPatient.blind_index_phone.in_({blind_idx, compute_blind_index(data.phone_number)}))
        res = await session.execute(stmt)
        existing_gps = res.scalars().all()
        clean_name = data.full_name.strip().lower()
        matches = [gp for gp in existing_gps if (gp.full_name or "").strip().lower() == clean_name
                   and (not gp.birth_year or not data.birth_year or gp.birth_year == data.birth_year)]
        if len(matches) > 1 or any(gp.permanent_patient_id and not gp.is_mobile_verified for gp in matches):
            raise HTTPException(status_code=409, detail="Ask the patient for their Health ID to link this record.")
        global_patient = matches[0] if matches else None

        if not global_patient:
            global_patient = GlobalPatient(
                blind_index_phone=blind_idx,
                full_name=data.full_name.strip(),
                birth_year=data.birth_year,
                recovery_capsule=None
            )
            session.add(global_patient)
            await session.flush()

    if global_patient:
        await session.scalar(select(GlobalPatient.id).where(GlobalPatient.id == global_patient.id).with_for_update())
        matches = (await session.scalars(select(LabPatientRecord).where(
            LabPatientRecord.global_patient_id == global_patient.id, LabPatientRecord.is_active.is_(True)).limit(2))).all()
        if len(matches) > 1:
            raise HTTPException(409, "Multiple existing records require laboratory review.")
        if matches:
            return matches[0]
    record = new_lab_record(laboratory_id, data, global_patient)
    session.add(record)
    await session.commit()
    return record


@router.get(
    "/{laboratory_id}/patients",
    response_model=List[PatientResponse],
    summary="List patients registered in the laboratory (Protected by PostgreSQL RLS)"
)
async def list_patients(
    laboratory_id: uuid.UUID,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.VIEW_PATIENT)),
    session: AsyncSession = Depends(get_db)
) -> List[PatientResponse]:
    stmt = select(LabPatientRecord).order_by(LabPatientRecord.created_at.desc())
    res = await session.execute(stmt)
    records = res.scalars().all()
    return list(records)


@router.get(
    "/{laboratory_id}/patients/{patient_id}",
    response_model=PatientResponse,
    summary="Fetch patient record by ID"
)
async def get_patient(
    laboratory_id: uuid.UUID,
    patient_id: uuid.UUID,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.VIEW_PATIENT)),
    session: AsyncSession = Depends(get_db)
) -> PatientResponse:
    stmt = select(LabPatientRecord).where(LabPatientRecord.id == patient_id)
    res = await session.execute(stmt)
    record = res.scalar_one_or_none()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found in this laboratory tenant"
        )
    return record


@router.post(
    "/lookup",
    summary="Privacy-preserving patient blind-index lookup (Authorized lab staff only)"
)
async def lookup_patient_by_phone(
    data: PatientLookupRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    is_lab_staff = any(
        m.is_active and m.laboratory.is_active for m in (current_user.memberships or [])
    )
    if not is_lab_staff:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Patient lookup is restricted to authorized laboratory personnel."
        )

    try:
        canonical_phone = normalize_indian_mobile(data.phone_number)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    indices = {compute_blind_index(canonical_phone), compute_blind_index(data.phone_number)}
    stmt = select(GlobalPatient).where(GlobalPatient.blind_index_phone.in_(indices))
    res = await session.execute(stmt)
    gps = res.scalars().all()
    if not gps:
        return {"found": False}
    if len(gps) > 1:
        return {
            "found": True,
            "ambiguous": True,
            "match_count": len(gps),
            "detail": "Multiple patient identities share this phone number; scan Patient QR or Permanent Patient ID."
        }
    return {
        "found": True,
        "ambiguous": False,
        "global_patient_id": str(gps[0].id)
    }


def resolve_patient_for_user(gps: List[GlobalPatient], user: User) -> Optional[GlobalPatient]:
    """Resolves matching GlobalPatient from a list of records sharing a blind index phone.
    
    Never falls back to an arbitrary record on ambiguity (returns None if unresolved).
    """
    if not gps:
        return None
    if user.global_patient_id:
        for gp in gps:
            if gp.id == user.global_patient_id:
                return gp
        return None
    if len(gps) == 1:
        gp = gps[0]
        if gp.full_name and user.full_name and gp.full_name.strip().lower() != user.full_name.strip().lower():
            return None
        return gp
    user_name = (user.full_name or "").strip().lower()
    if not user_name:
        return None
    matches = [gp for gp in gps if gp.full_name and gp.full_name.strip().lower() == user_name]
    if len(matches) == 1:
        return matches[0]
    return None


async def get_verified_patient_for_user(
    user: User,
    session: AsyncSession,
    create_if_absent: bool = False
) -> Optional[GlobalPatient]:
    """Resolves the authenticated user's verified GlobalPatient identity.
    
    Security Guarantee:
    - Unverified phone numbers on User accounts CANNOT claim ownership of existing GlobalPatient records.
    - Shared phone ambiguity never falls back to another family member's identity.
    """
    if user.global_patient_id:
        return await session.get(GlobalPatient, user.global_patient_id)

    identifier = user.phone_number or user.email
    if not identifier:
        return None
    try:
        canonical = normalize_indian_mobile(identifier)
    except ValueError:
        canonical = identifier
    blind_idx = compute_blind_index(canonical)
    if user.is_phone_verified and create_if_absent:
        await session.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key,0))"), {"key": blind_idx})
    stmt = select(GlobalPatient).where(GlobalPatient.blind_index_phone.in_({blind_idx, compute_blind_index(identifier)}))
    res = await session.execute(stmt)
    gps = res.scalars().all()

    if gps:
        if not user.is_phone_verified:
            if create_if_absent:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="This mobile number is already associated with an existing patient identity. OTP verification is required to establish ownership."
                )
            return None
        return resolve_patient_for_user(gps, user)

    if create_if_absent:
        gp = GlobalPatient(
            blind_index_phone=blind_idx if user.is_phone_verified else compute_blind_index(f"account:{user.id}"),
            full_name=user.full_name,
            is_mobile_verified=user.is_phone_verified,
        )
        session.add(gp)
        await session.flush()
        user.global_patient_id = gp.id
        return gp

    return None


# ----------------- PATIENT PUBLIC KEY & VAULT MANAGEMENT -----------------

@router.put(
    "/me/public-key",
    summary="Register or update authenticated patient's X25519 public key"
)
async def update_patient_public_key(
    data: PatientPublicKeyUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    """Associates an X25519 public key with the patient's global identity.
    
    Zero-Knowledge Guarantee: The backend NEVER receives or requests private keys.
    """
    gp = await get_verified_patient_for_user(current_user, session, create_if_absent=True)
    if not gp:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Verified patient identity is required to register a public key."
        )
    key = public_vault_key(data.public_key)
    if key is None:
        raise HTTPException(status_code=422, detail="Expected a Base64-encoded 32-byte X25519 public key.")
    # Refresh the value under the row lock, including when ownership resolution
    # already loaded this instance into the session.
    await session.refresh(gp, with_for_update=True)
    if data.create_only and gp.patient_public_key and public_vault_key(gp.patient_public_key) != key:
        raise HTTPException(status_code=409, detail="A patient encryption key is already registered.")
    gp.patient_public_key = key

    await session.commit()
    return {"message": "Public key registered successfully", "global_patient_id": str(gp.id)}


# ----------------- ZERO-KNOWLEDGE PATIENT REPORT RETRIEVAL -----------------

@router.get("/me/test-orders")
async def track_patient_samples(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if not user.global_patient_id:
        return []
    labs = (await db.execute(select(Laboratory.id, Laboratory.name).where(Laboratory.is_active.is_(True)))).all()
    samples = []
    for lab_id, lab_name in labs:
        await set_tenant_context(db, lab_id)
        rows = await db.execute(select(Sample.id, Sample.specimen_type, Sample.status.label("sample_status"),
            TestOrder.status.label("order_status"), TestOrder.order_number, TestOrder.created_at)
            .join(TestOrder, Sample.order_id == TestOrder.id)
            .join(LabPatientRecord, TestOrder.lab_patient_record_id == LabPatientRecord.id)
            .where(LabPatientRecord.global_patient_id == user.global_patient_id)
            .order_by(TestOrder.created_at.desc(), Sample.id).limit(100))
        samples.extend({**row, "laboratory_name": lab_name} for row in rows.mappings())
    return sorted(samples, key=lambda row: row["created_at"], reverse=True)[:100]


@router.get(
    "/me/reports",
    response_model=List[PatientReportListItem],
    summary="List all diagnostic reports available for the authenticated patient"
)
async def list_patient_reports(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
) -> List[PatientReportListItem]:
    """Returns metadata for reports belonging to the authenticated patient across all laboratory tenants."""
    # 1. Resolve verified GlobalPatient record (never via unverified phone)
    gp = await get_verified_patient_for_user(current_user, session, create_if_absent=False)

    if not gp:
        return []

    # 2. Iterate across active laboratories, setting tenant context to query RLS-protected records
    labs_res = await session.execute(select(Laboratory).where(Laboratory.is_active == True))
    labs = labs_res.scalars().all()

    items = []
    for lab in labs:
        await set_tenant_context(session, lab.id)

        has_capsule = select(ReportKeyCapsule.id).where(
            ReportKeyCapsule.report_id == DiagnosticReport.id,
            ReportKeyCapsule.recipient_type == "PATIENT",
        ).exists()
        query = (
            select(DiagnosticReport.id, DiagnosticReport.order_id, DiagnosticReport.signed_at,
                   DiagnosticReport.status, TestOrder.order_number, has_capsule.label("has_capsule"))
            .join(TestOrder, DiagnosticReport.order_id == TestOrder.id)
            .join(LabPatientRecord, TestOrder.lab_patient_record_id == LabPatientRecord.id)
            .where(LabPatientRecord.global_patient_id == gp.id)
        )
        for report in await session.execute(query):
            items.append(
                PatientReportListItem(
                    report_id=report.id,
                    order_id=report.order_id,
                    tenant_id=lab.id,
                    report_number=f"REP-{report.id.hex[:8].upper()}",
                    test_title=f"Order {report.order_number}",
                    laboratory_name=lab.name,
                    reported_at=report.signed_at,
                    status=report.status.value if hasattr(report.status, "value") else str(report.status),
                    has_patient_capsule=report.has_capsule
                )
            )

    return sorted(items, key=lambda report: report.reported_at, reverse=True)


@router.get(
    "/reports/{report_id}/encrypted",
    response_model=EncryptedReportResponse,
    summary="Retrieve Zero-Knowledge encrypted PDF payload & key capsule for browser decryption"
)
async def get_encrypted_report(
    report_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
) -> EncryptedReportResponse:
    """Delivers ciphertext bundle and patient key capsule for browser-side decryption.
    
    Security & Zero-Knowledge Enforcement:
    1. Authenticates current user.
    2. Verifies patient ownership or active consent grant.
    3. Prevents unauthorized cross-tenant discovery.
    4. Never transmits, holds, or logs private keys.
    """
    verified_gp = await get_verified_patient_for_user(current_user, session, create_if_absent=False)

    # 1. Search for DiagnosticReport across active laboratories with tenant context
    labs_res = await session.execute(select(Laboratory).where(Laboratory.is_active == True))
    labs = labs_res.scalars().all()

    target_report = None
    target_order = None
    target_patient_rec = None
    target_lab = None

    for lab in labs:
        await set_tenant_context(session, lab.id)
        report_stmt = (
            select(DiagnosticReport, TestOrder, LabPatientRecord)
            .join(TestOrder, DiagnosticReport.order_id == TestOrder.id)
            .join(LabPatientRecord, TestOrder.lab_patient_record_id == LabPatientRecord.id)
            .where(DiagnosticReport.id == report_id)
        )
        report_res = await session.execute(report_stmt)
        row = report_res.first()
        if row:
            target_report, target_order, target_patient_rec = row
            target_lab = lab
            break

    if not target_report or not target_order or not target_patient_rec or not target_lab:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Diagnostic report not found."
        )

    # 2. Strict Authorization Check
    is_owner = (
        verified_gp is not None and
        target_patient_rec.global_patient_id is not None and
        verified_gp.id == target_patient_rec.global_patient_id
    )

    if not is_owner:
        # Check if caller's active laboratory holds an active ConsentGrant from disclosing lab for this patient
        has_consent = False
        user_active_lab_ids = [
            m.laboratory_id for m in (current_user.memberships or []) if m.is_active and m.laboratory.is_active
        ]
        if user_active_lab_ids and target_patient_rec.global_patient_id:
            now = datetime.now(timezone.utc)
            consent_stmt = select(ConsentGrant).where(
                ConsentGrant.global_patient_id == target_patient_rec.global_patient_id,
                ConsentGrant.disclosing_tenant_id == target_lab.id,
                ConsentGrant.requesting_tenant_id.in_(user_active_lab_ids),
                or_(
                    ConsentGrant.order_id == target_order.id,
                    ConsentGrant.scope == ConsentScope.FULL_HISTORY
                ),
                ConsentGrant.status == ConsentStatus.ACTIVE,
                ConsentGrant.expires_at > now
            )
            consent_res = await session.execute(consent_stmt)
            if consent_res.first():
                has_consent = True

        if not has_consent:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: You are neither the authorized patient nor hold an active medical consent grant."
            )

    # 3. Retrieve Key Capsule for Recipient
    capsule_stmt = select(ReportKeyCapsule).where(
        ReportKeyCapsule.report_id == report_id,
        ReportKeyCapsule.recipient_type == "PATIENT"
    )
    capsule_res = await session.execute(capsule_stmt)
    capsule = capsule_res.scalar_one_or_none()

    if not capsule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No recipient cryptographic key capsule found for this report."
        )

    # 4. Load ciphertext payload from storage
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

    # Verify signer public key provenance against trusted User registry if registered
    signer_user = await session.get(User, target_report.signer_user_id)
    payload_pub_hex = payload.get("signer_public_key_hex") or ""
    signer_key_status = None
    if target_report.s3_storage_key.startswith("db:"):
        # This envelope was authenticated against the tenant's active key at release.
        trusted_pub_hex = payload_pub_hex
        signer_key_status = await session.scalar(
            select(PathologistSigningKey.status)
            .where(
                PathologistSigningKey.laboratory_id == target_lab.id,
                PathologistSigningKey.user_id == target_report.signer_user_id,
                PathologistSigningKey.public_key_hex == trusted_pub_hex,
            )
            .order_by(PathologistSigningKey.key_version.desc())
            .limit(1)
        )
    elif signer_user and signer_user.ed25519_public_key_hex:
        if payload_pub_hex and payload_pub_hex != signer_user.ed25519_public_key_hex:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Report signer public key does not match trusted pathologist registry."
            )
        trusted_pub_hex = signer_user.ed25519_public_key_hex
    else:
        trusted_pub_hex = payload_pub_hex

    report_num = f"REP-{target_report.id.hex[:8].upper()}"
    test_title = f"Diagnostic Order {target_order.order_number}"
    reported_str = target_report.signed_at.strftime("%Y-%m-%d %H:%M UTC")
    metadata_payload = payload.get("signed_payload") or (
        f"{report_num}:v{target_report.version}:{target_patient_rec.lab_mrn}:{test_title}:{reported_str}:{target_report.content_sha256}"
    )

    return EncryptedReportResponse(
        report_id=target_report.id,
        report_number=report_num,
        test_title=test_title,
        laboratory_name=target_lab.name,
        ciphertext=payload["ciphertext"],
        nonce=payload["nonce"],
        key_capsule=KeyCapsuleSchema(
            encrypted_dek=capsule.encrypted_dek,
            nonce=capsule.nonce,
            ephemeral_public_key=capsule.ephemeral_public_key
        ),
        content_sha256=target_report.content_sha256,
        signature_ed25519=target_report.signature_ed25519,
        signer_public_key_hex=trusted_pub_hex,
        metadata_payload=metadata_payload,
        reported_at=target_report.signed_at,
        report_version=target_report.version,
        signer_key_status=signer_key_status,
    )


# ----------------- DEMO / TESTING REPORT PROVISIONING -----------------

@router.post(
    "/demo-generate-report",
    summary="Generate and encrypt a real clinical diagnostic report for the patient's public key"
)
async def demo_generate_encrypted_report(
    data: DemoReportGenerateRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    """Provisions a realistic diagnostic report encrypted with AES-256-GCM and X25519 KEM.
    
    Used for end-to-end browser decryption verification and security test suites.
    Strictly blocked in production environments.
    """
    if settings.ENVIRONMENT not in {"development", "testing"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Synthetic report generation is strictly disabled in production environments."
        )

    # 1. Find or create verified GlobalPatient
    gp = await get_verified_patient_for_user(current_user, session, create_if_absent=True)
    if not gp:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Verified patient identity is required."
        )
    recipient_pub_b64 = public_vault_key(gp.patient_public_key)
    if data.patient_x25519_public_b64:
        supplied = public_vault_key(data.patient_x25519_public_b64)
        if not supplied:
            raise HTTPException(status_code=422, detail="Invalid patient public key.")
        if gp.patient_public_key and supplied != recipient_pub_b64:
            raise HTTPException(status_code=409, detail="Use the enrolled key to generate a demo report.")
        if not gp.patient_public_key:
            gp.patient_public_key = supplied
        recipient_pub_b64 = supplied
    if not recipient_pub_b64:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Patient public key is required. Please register a key first."
        )

    patient_pub_raw = base64.b64decode(recipient_pub_b64)

    # 2. Find or create a demo Laboratory
    lab_stmt = select(Laboratory).limit(1)
    lab_res = await session.execute(lab_stmt)
    lab = lab_res.scalar_one_or_none()

    if not lab:
        lab = Laboratory(
            name="Metro Central Pathology & Diagnostics",
            code=f"LAB-{uuid.uuid4().hex[:6].upper()}",
            license_number="NABL-MED-99214",
            is_active=True
        )
        session.add(lab)
        await session.flush()

    # 3. Set tenant context for Lab to comply with PostgreSQL RLS
    await set_tenant_context(session, lab.id)

    # 4. Create or link LabPatientRecord
    rec_stmt = select(LabPatientRecord).where(
        LabPatientRecord.tenant_id == lab.id,
        LabPatientRecord.global_patient_id == gp.id
    )
    rec_res = await session.execute(rec_stmt)
    patient_rec = rec_res.scalar_one_or_none()

    if not patient_rec:
        dek = generate_symmetric_dek()
        enc_name = encrypt_aes_gcm(current_user.full_name.encode("utf-8"), dek)
        patient_rec = LabPatientRecord(
            tenant_id=lab.id,
            global_patient_id=gp.id,
            lab_mrn=f"MRN-{uuid.uuid4().hex[:8].upper()}",
            full_name_encrypted=f"{enc_name['ciphertext']}:{enc_name['nonce']}",
            demographics_encrypted={"gender": "Other", "blood_group": "B+"},
            blood_group="B+",
            is_active=True
        )
        session.add(patient_rec)
        await session.flush()

    # 5. Create TestOrder
    order = TestOrder(
        tenant_id=lab.id,
        lab_patient_record_id=patient_rec.id,
        order_number=f"ORD-{uuid.uuid4().hex[:8].upper()}",
        status=OrderStatus.COMPLETED
    )
    session.add(order)
    await session.flush()

    # 6. Generate Pathologist signing keys and generate PDF
    signing_priv_raw, signing_pub_raw = generate_ed25519_keypair()
    now_utc = datetime.now(timezone.utc)
    reported_str = now_utc.strftime("%Y-%m-%d %H:%M UTC")
    report_num = f"REP-{uuid.uuid4().hex[:8].upper()}"

    test_results = [
        {
            "parameter_name": "Hemoglobin",
            "parameter_code": "HGB",
            "raw_value": "13.8",
            "unit": "g/dL",
            "reference_range": "13.0 - 17.0",
            "is_panic_value": False
        },
        {
            "parameter_name": "Total Leukocyte Count (TLC)",
            "parameter_code": "WBC",
            "raw_value": "7,400",
            "unit": "/cumm",
            "reference_range": "4,000 - 11,000",
            "is_panic_value": False
        },
        {
            "parameter_name": "Platelet Count",
            "parameter_code": "PLT",
            "raw_value": "240,000",
            "unit": "/cumm",
            "reference_range": "150,000 - 450,000",
            "is_panic_value": False
        }
    ]

    bundle = ClinicalReportGenerator.generate_and_encrypt(
        lab_name=lab.name,
        lab_address="12 MG Road, Bengaluru, Karnataka",
        lab_license=lab.license_number,
        report_number=report_num,
        patient_mrn=patient_rec.lab_mrn,
        patient_name=current_user.full_name,
        patient_age="32 Yrs",
        patient_gender="Adult",
        referring_doctor="Dr. K. S. Rao, MD",
        sample_barcode=f"BAR-{uuid.uuid4().hex[:6].upper()}",
        sample_type="Whole Blood (EDTA)",
        collected_at=reported_str,
        reported_at=reported_str,
        test_title=data.test_title or "Complete Blood Count (CBC) with Differential",
        results=test_results,
        pathologist_name="Dr. Arvind Deshmukh",
        pathologist_reg_no="KMC-48192-2012",
        signing_private_raw=signing_priv_raw,
        signing_public_raw=signing_pub_raw,
        patient_x25519_public_raw=patient_pub_raw
    )

    report_id = uuid.uuid4()
    ciphertext_bundle = bundle["ciphertext_bundle"]
    capsule_data = bundle["patient_key_capsule"]

    # 7. Save encrypted PDF payload to storage (including canonical signed_payload for consistent verification)
    storage_key = save_encrypted_report_payload(
        report_id=report_id,
        ciphertext_b64=ciphertext_bundle["ciphertext"],
        nonce_b64=ciphertext_bundle["nonce"],
        signer_public_key_hex=bundle["public_key_hex"],
        signed_payload=bundle["signed_payload"]
    )

    # 8. Create DiagnosticReport and KeyCapsule
    pdf_sha256 = hashlib.sha256(bundle["raw_pdf_bytes"]).hexdigest()
    report = DiagnosticReport(
        id=report_id,
        tenant_id=lab.id,
        order_id=order.id,
        version=1,
        status=ReportStatus.FINAL,
        content_sha256=pdf_sha256,
        signature_ed25519=bundle["signature_b64"],
        signer_user_id=current_user.id,
        signed_at=now_utc,
        s3_storage_key=storage_key
    )
    session.add(report)
    await session.flush()

    capsule = ReportKeyCapsule(
        report_id=report.id,
        recipient_type="PATIENT",
        encrypted_dek=capsule_data["encrypted_dek"],
        nonce=capsule_data["nonce"],
        ephemeral_public_key=capsule_data["ephemeral_public_key"]
    )
    session.add(capsule)
    await session.commit()

    return {
        "message": "Encrypted diagnostic report created successfully",
        "report_id": str(report.id),
        "report_number": report_num,
        "test_title": data.test_title,
        "laboratory_name": lab.name,
        "pdf_size_bytes": bundle["pdf_size_bytes"]
    }


# =========================================================================
# PHASE 5: PATIENT IDENTITY, MOBILE OTP, RECOVERY & DIGITAL CARD APIS
# =========================================================================

def require_otp_success(result: OTPResult) -> None:
    if result.failure is None:
        return
    code = {
        OTPFailure.COOLDOWN: 429,
        OTPFailure.THROTTLED: 429,
        OTPFailure.UNAVAILABLE: 503,
        OTPFailure.DELIVERY: 503,
    }.get(result.failure, 400)
    headers = {"X-Aarogen-Error-Code": result.failure.value}
    if result.retry_after is not None:
        headers["Retry-After"] = str(result.retry_after)
    raise HTTPException(status_code=code, detail=result.message, headers=headers)


@router.post(
    "/otp/request",
    response_model=OTPRequestResponse,
    responses={429: {"description": "Request limit or resend cooldown"},
               503: {"description": "Request or delivery acceptance unavailable"}},
    description="Recovery uses the same successful acknowledgement and resend cooldown for registered and unknown numbers.",
    summary="Request a 6-digit verification OTP for registration, recovery, or consent"
)
async def request_mobile_otp(
    request: Request,
    data: OTPRequestSchema,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_db)
):
    """Generates and dispatches a 6-digit cryptographic OTP.
    
    Anti-enumeration protection: Returns uniform generic responses for recovery queries.
    """
    try:
        norm_phone = normalize_indian_mobile(data.phone_number)
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(ve))

    # Anti-enumeration check for recovery: only dispatch if account actually exists
    deliver = True
    if data.purpose == "ID_RECOVERY":
        blind_idx = compute_blind_index(norm_phone)
        stmt = select(GlobalPatient.id).where(GlobalPatient.blind_index_phone == blind_idx,
                                             GlobalPatient.permanent_patient_id.is_not(None)).limit(1)
        deliver = bool(await session.scalar(stmt))

    client_ip = extract_client_ip(request)
    result = await OTPService.request_otp(
        norm_phone, data.purpose, session, client_ip=client_ip, deliver=deliver,
        defer=background_tasks.add_task if data.purpose == "ID_RECOVERY" else None,
    )
    require_otp_success(result)
    message = ("If this mobile number is registered, check your SMS for a verification code."
               if data.purpose == "ID_RECOVERY" else result.message)
    return OTPRequestResponse(message=message, resend_after_seconds=settings.OTP_RESEND_COOLDOWN_SECONDS)


@router.post(
    "/otp/verify",
    summary="Verify a submitted mobile verification OTP"
)
async def verify_mobile_otp(
    data: OTPVerifySchema,
    session: AsyncSession = Depends(get_db)
):
    """Verifies a 6-digit OTP against HMAC-SHA256 verifier with brute-force lockout."""
    try:
        norm_phone = normalize_indian_mobile(data.phone_number)
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(ve))

    result = await OTPService.verify_otp(norm_phone, data.otp_code, data.purpose, session)
    require_otp_success(result)
    return {"success": True, "message": result.message}


@router.post(
    "/register",
    response_model=PatientCardResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        409: {"description": "Existing account or unresolved patient match requires verification"},
        503: {"description": "Temporary failure to allocate a unique Health ID"},
    },
    summary="Register a new patient, verify mobile OTP, and issue a permanent Patient ID"
)
async def register_patient_with_id(
    data: PatientSelfRegister,
    request: Request,
    session: AsyncSession = Depends(get_db)
) -> PatientCardResponse:
    """Verify the registration OTP and issue the permanent numeric card for this identity."""
    try:
        norm_phone = normalize_indian_mobile(data.phone_number)
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(ve))

    # 1. Verify OTP atomically for REGISTRATION
    require_otp_success(await OTPService.verify_otp(norm_phone, data.otp_code, "REGISTRATION", session))

    blind_idx = compute_blind_index(norm_phone)
    now = datetime.now(timezone.utc)

    if data.email and await session.scalar(select(User.id).where(User.email == data.email.lower())):
        raise HTTPException(status_code=409, detail="Email already registered. Sign in with your existing account.")

    # Serialize identity decisions with laboratory intake for the same verified number.
    await session.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key,0))"), {"key": blind_idx})
    # 2. Check for existing patient registration under this verified phone
    stmt = select(GlobalPatient).where(GlobalPatient.blind_index_phone == blind_idx).with_for_update()
    res = await session.execute(stmt)
    existing_patients = res.scalars().all()

    req_name_clean = data.full_name.strip().lower()
    matches = [p for p in existing_patients if (p.full_name or "").strip().lower() == req_name_clean
               and (not data.birth_year or not p.birth_year or p.birth_year == data.birth_year)]
    if len(matches) > 1:
        raise HTTPException(status_code=409, detail="Multiple matching records. Contact your laboratory to verify the correct identity.")
    matched_gp = matches[0] if matches else None

    if matched_gp and matched_gp.permanent_patient_id:
        if data.email:
            raise HTTPException(status_code=409, detail="Patient card already exists. Use account recovery or contact your laboratory.")
        # Returning patient requested their card without portal credentials.
        qr_payload = PatientIDService.generate_qr_payload(matched_gp.permanent_patient_id, matched_gp.full_name)
        return PatientCardResponse(
            permanent_patient_id=matched_gp.permanent_patient_id,
            full_name=matched_gp.full_name,
            card_status=matched_gp.card_status,
            card_issued_at=matched_gp.card_issued_at,
            qr_payload=qr_payload
        )

    if matched_gp:
        # A shared/recycled phone and matching name alone cannot claim a lab record.
        if not matched_gp.birth_year or data.birth_year != matched_gp.birth_year:
            raise HTTPException(409, "Laboratory identity verification is required before issuing this card.")
        gp = matched_gp
    else:
        gp = GlobalPatient(blind_index_phone=blind_idx, full_name=data.full_name.strip(), birth_year=data.birth_year)
        session.add(gp)
    await PatientIDService.issue(gp, session)
    gp.is_mobile_verified = True
    gp.card_issued_at = now
    gp.card_status = "ACTIVE"
    await session.flush()

    # 5. Create User login credentials if email and password provided, bound to verified GlobalPatient
    new_user = None
    if data.email and data.password:
        new_user = User(
            email=data.email.strip().lower(),
            password_hash=hash_password(data.password),
            full_name=data.full_name.strip(),
            phone_number=norm_phone,
            is_phone_verified=True,
            global_patient_id=gp.id,
            is_active=True,
            is_platform_admin=False
        )
        session.add(new_user)

    try:
        if new_user is not None:
            await session.flush()
            await record_audit_event(session, "PATIENT_ACCOUNT_VERIFIED", user_id=new_user.id,
                                     ip_address=extract_client_ip(request), user_agent=request.headers.get("user-agent"))
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise HTTPException(status_code=409, detail="Registration already exists. Please sign in.") from exc
        raise
    await session.refresh(gp)

    qr_payload = PatientIDService.generate_qr_payload(gp.permanent_patient_id, gp.full_name)
    return PatientCardResponse(
        permanent_patient_id=gp.permanent_patient_id,
        full_name=gp.full_name,
        card_status=gp.card_status,
        card_issued_at=gp.card_issued_at,
        qr_payload=qr_payload
    )


@router.get(
    "/card",
    response_model=PatientCardResponse,
    responses={403: {"description": "Patient identity cannot be linked to this account"},
               503: {"description": "Temporary failure to allocate a unique Health ID"}},
    summary="Fetch the authenticated patient's Digital Card and verified QR payload"
)
async def get_patient_digital_card(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
) -> PatientCardResponse:
    """Returns the patient's permanent Digital Card. Generates a permanent ID if absent."""
    await session.refresh(current_user, ["global_patient_id"], with_for_update=True)
    gp = await get_verified_patient_for_user(current_user, session, create_if_absent=True)
    if not gp:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Verified patient identity is required to access a Digital Patient Card."
        )
    await PatientIDService.issue(gp, session, user_id=current_user.id)
    if not gp.card_issued_at:
        gp.card_issued_at = datetime.now(timezone.utc)
    if not gp.full_name:
        gp.full_name = current_user.full_name
    current_user.global_patient_id = gp.id
    await session.commit()

    qr_payload = PatientIDService.generate_qr_payload(gp.permanent_patient_id, gp.full_name or current_user.full_name)
    return PatientCardResponse(
        permanent_patient_id=gp.permanent_patient_id,
        full_name=gp.full_name or current_user.full_name,
        card_status=gp.card_status,
        card_issued_at=gp.card_issued_at,
        qr_payload=qr_payload
    )


@router.post(
    "/recover",
    response_model=PatientRecoveryResponse,
    description="A valid recovery OTP is single use. Supply all known challenges together. "
                "If another challenge is required, submit it with a fresh OTP.",
    summary="Recover an existing permanent Patient ID using verified mobile OTP"
)
async def recover_patient_id(
    request: Request,
    data: PatientRecoveryRequest,
    session: AsyncSession = Depends(get_db)
) -> PatientRecoveryResponse:
    """Self-service Patient ID retrieval.
    
    IMPORTANT SECURITY BOUNDARY:
    Identity recovery retrieves the permanent Patient ID string ONLY.
    It does NOT reset or unlock private encryption keys.
    """
    try:
        norm_phone = normalize_indian_mobile(data.phone_number)
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(ve))

    client_ip = extract_client_ip(request)
    user_agent = request.headers.get("user-agent", "unknown")[:255]

    # 0. Check for repeated failed recovery attempts from this IP address (Brute-force / Enumeration Lockout)
    is_test_env = settings.ENVIRONMENT in {"development", "testing"} and client_ip in {"127.0.0.1", "::1", "localhost", "testclient"}
    if not is_test_env:
        recent_cutoff = datetime.now(timezone.utc) - timedelta(minutes=15)
        fail_stmt = (
            select(PatientRecoveryEvent)
            .where(
                and_(
                    PatientRecoveryEvent.ip_address == client_ip,
                    PatientRecoveryEvent.status == "FAILED",
                    PatientRecoveryEvent.created_at >= recent_cutoff
                )
            )
        )
        fail_res = await session.execute(fail_stmt)
        if len(fail_res.scalars().all()) >= 5:
            return PatientRecoveryResponse(
                found=False,
                requires_challenge=False,
                message="Too many failed verification attempts. Automated recovery is temporarily locked for this network. Please visit an authorized diagnostic centre with government photo ID for assisted recovery."
            )

    # 1. Verify OTP atomically for ID_RECOVERY
    require_otp_success(await OTPService.verify_otp(norm_phone, data.otp_code, "ID_RECOVERY", session))

    # 2. Recycled SIM Secondary Demographic Challenge Policy
    # If the user did not provide legal_name_challenge or birth_year_challenge, challenge them.
    # CRITICAL ANTI-ENUMERATION GUARANTEE:
    # Always challenge first, regardless of whether accounts exist or not.
    if not data.legal_name_challenge and not data.birth_year_challenge:
        return PatientRecoveryResponse(
            found=False,
            requires_challenge=True,
            challenge_type="LEGAL_NAME",
            message="Security Notice: To verify account ownership and protect privacy against recycled mobile numbers, please enter your registered legal name to complete recovery."
        )

    # 3. Look up global patients registered with this phone
    blind_idx = compute_blind_index(norm_phone)
    stmt = select(GlobalPatient).where(GlobalPatient.blind_index_phone == blind_idx)
    res = await session.execute(stmt)
    records = res.scalars().all()

    # 4. Strict Exact-Normalized Matching against registered records
    matched_records = []
    if data.legal_name_challenge:
        clean_challenge = " ".join(data.legal_name_challenge.strip().lower().split())
        for rec in records:
            if rec.full_name:
                clean_rec = " ".join(rec.full_name.strip().lower().split())
                if clean_challenge == clean_rec:
                    matched_records.append(rec)

    if data.birth_year_challenge:
        candidates = matched_records if data.legal_name_challenge else records
        matched_records = [rec for rec in candidates if rec.birth_year == data.birth_year_challenge]

    # 5. Handle Ambiguity (Multiple accounts matching on the same phone)
    if len(matched_records) > 1:
        audit_ambiguous = PatientRecoveryEvent(
            global_patient_id=matched_records[0].id,
            event_type="RECOVERY_AMBIGUITY_DETECTED",
            ip_address=client_ip,
            user_agent=user_agent,
            status="FAILED"
        )
        session.add(audit_ambiguous)
        await session.commit()

        if not data.birth_year_challenge:
            return PatientRecoveryResponse(
                found=False,
                requires_challenge=True,
                challenge_type="BIRTH_YEAR",
                message="Multiple registered accounts match this name. Please enter your birth year to resolve account ownership."
            )
        else:
            return PatientRecoveryResponse(
                found=False,
                requires_challenge=False,
                message="Multiple accounts with identical demographic records detected. For patient privacy and clinical safety, automated recovery is disabled. Please visit an authorized diagnostic centre with government photo ID for assisted recovery."
            )

    # 6. If challenge failed (0 matches) or no account exists:
    if len(matched_records) == 0 or not matched_records[0].permanent_patient_id:
        if records:
            session.add(PatientRecoveryEvent(
                global_patient_id=records[0].id,
                event_type="SUSPECTED_RECYCLED_SIM_CHALLENGE_FAILED",
                ip_address=client_ip, user_agent=user_agent, status="FAILED",
            ))
        else:
            await record_audit_event(session, "HEALTH_ID_RECOVERY_UNMATCHED",
                                     ip_address=client_ip, user_agent=user_agent)
        await session.commit()

        return PatientRecoveryResponse(
            found=False,
            requires_challenge=False,
            message="Identity verification failed. The provided details do not match the account registered to this mobile number. For patient privacy, automated recovery is blocked. Please visit an authorized diagnostic centre with government photo ID for assisted recovery."
        )

    matched_gp = matched_records[0]

    # 7. Challenge passed: log audit and return permanent ID
    recovery_event = PatientRecoveryEvent(
        global_patient_id=matched_gp.id,
        event_type="SELF_SERVICE_VERIFIED_RECOVERY",
        ip_address=client_ip,
        user_agent=user_agent,
        status="SUCCESS"
    )
    session.add(recovery_event)
    await session.commit()

    # Mask full name for privacy preservation
    def mask_name(name: Optional[str]) -> str:
        if not name:
            return "Verified Patient"
        parts = name.strip().split()
        masked_parts = []
        for p in parts:
            if len(p) <= 2:
                masked_parts.append(p[0] + "*")
            else:
                masked_parts.append(p[0] + "*" * (len(p) - 2) + p[-1])
        return " ".join(masked_parts)

    return PatientRecoveryResponse(
        found=True,
        requires_challenge=False,
        permanent_patient_id=matched_gp.permanent_patient_id,
        full_name=mask_name(matched_gp.full_name),
        card_status=matched_gp.card_status,
        message="Patient identity resolved successfully. Please record your permanent Patient ID."
    )


@router.post(
    "/qr/resolve",
    response_model=QRResolveResponse,
    summary="Resolve a scanned patient QR payload for authorized medical and laboratory staff"
)
async def resolve_patient_qr(
    request: Request,
    data: QRResolveRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
) -> QRResolveResponse:
    """Validates patient QR code, verifies format and checksum, and confirms identity.
    
    SECURITY GUARANTEE: Restricted to authorized medical/laboratory staff. Does NOT return medical records!
    Accessing medical data requires separate verified patient consent.
    """
    is_lab_staff = current_user.is_platform_admin or any(
        m.is_active and m.laboratory.is_active for m in (current_user.memberships or [])
    )
    if not is_lab_staff:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="QR resolution is restricted to authorized medical and laboratory personnel."
        )

    pid = data.pid.strip().upper()
    if not PatientIDService.validate_patient_id(pid):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Malformed or invalid MedConnect QR payload: checksum validation failed."
        )

    stmt = select(GlobalPatient).where(PatientIDService.matches_reference(pid))
    res = await session.execute(stmt)
    gp = res.scalar_one_or_none()

    if not gp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient identity not registered in MedConnect National Network."
        )

    # Audit log the staff QR resolution event
    client_ip = extract_client_ip(request)
    user_agent = request.headers.get("user-agent", "unknown")[:255]
    audit_event = PatientRecoveryEvent(
        global_patient_id=gp.id,
        event_type="STAFF_QR_SCAN_RESOLUTION",
        ip_address=client_ip,
        user_agent=user_agent,
        status="SUCCESS"
    )
    session.add(audit_event)
    await session.commit()

    return QRResolveResponse(
        valid=True,
        permanent_patient_id=gp.permanent_patient_id,
        patient_name=gp.full_name or "Verified MedConnect Patient",
        card_status=gp.card_status,
        consent_required=True,
        message="Patient identity confirmed. Explicit patient consent is required to access diagnostic test history."
    )
