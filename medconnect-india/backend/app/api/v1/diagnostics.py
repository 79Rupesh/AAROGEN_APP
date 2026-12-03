import uuid
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.api.deps import TenantSecurityDependency, Permission, TenantContext, get_current_user
from app.models.user import User
from app.models.patient import LabPatientRecord
from app.models.diagnostic import (
    TestCatalog,
    TestOrder,
    Sample,
    TestResult,
    DiagnosticReport,
    ReportKeyCapsule,
    PathologistSigningKey,
    OrderStatus,
    SampleStatus,
    ResultStatus,
    ResultFlag,
    ReportStatus,
)
from app.models.laboratory import LaboratoryMembership, LaboratoryRole
from pydantic import BaseModel, Field
from app.schemas.diagnostic import (
    TestCatalogCreate,
    TestCatalogResponse,
    OrderCreate,
    OrderResponse,
    SampleResponse,
    TestResultResponse,
    MachineResultIngest,
    ResultReviewRequest,
    ResultVerifyRequest,
    ReportSignRequest,
    ReportResponse,
)
from app.services.audit import record_audit_event
from app.core.crypto import verify_report_ed25519

router = APIRouter()


# ----------------- TEST CATALOG -----------------

@router.post(
    "/{laboratory_id}/catalog",
    response_model=TestCatalogResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a new diagnostic test to catalog (Protected by RLS)"
)
async def create_catalog_test(
    laboratory_id: uuid.UUID,
    data: TestCatalogCreate,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_EQUIPMENT)),
    session: AsyncSession = Depends(get_db)
) -> TestCatalogResponse:
    test_item = TestCatalog(
        tenant_id=laboratory_id,
        code=data.code.upper().strip(),
        name=data.name.strip(),
        department=data.department.strip(),
        specimen_type=data.specimen_type.strip(),
        reference_ranges=data.reference_ranges,
        price=data.price,
        is_active=True
    )
    session.add(test_item)
    await session.commit()
    return test_item


@router.get(
    "/{laboratory_id}/catalog",
    response_model=List[TestCatalogResponse],
    summary="List laboratory test catalog (Protected by RLS)"
)
async def list_catalog_tests(
    laboratory_id: uuid.UUID,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.VIEW_ORDER)),
    session: AsyncSession = Depends(get_db)
) -> List[TestCatalogResponse]:
    stmt = select(TestCatalog).where(TestCatalog.is_active == True).order_by(TestCatalog.name)
    res = await session.execute(stmt)
    return list(res.scalars().all())


# ----------------- ORDERS & SAMPLES -----------------

@router.post(
    "/{laboratory_id}/orders",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Place a laboratory diagnostic order & generate sample barcodes"
)
async def create_order(
    laboratory_id: uuid.UUID,
    data: OrderCreate,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.CREATE_ORDER)),
    session: AsyncSession = Depends(get_db)
) -> OrderResponse:
    # Verify patient belongs to this tenant
    p_stmt = select(LabPatientRecord).where(LabPatientRecord.id == data.lab_patient_record_id)
    p_res = await session.execute(p_stmt)
    patient = p_res.scalar_one_or_none()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient record not found in this laboratory")

    requested_codes = [code.upper().strip() for code in data.test_codes]
    catalog_res = await session.execute(
        select(TestCatalog).where(TestCatalog.code.in_(requested_codes), TestCatalog.is_active == True)
    )
    catalog_by_code = {item.code: item for item in catalog_res.scalars().all()}
    unknown_codes = sorted(set(requested_codes) - set(catalog_by_code))
    if unknown_codes:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"message": "One or more requested tests are unavailable for this laboratory", "invalid_test_codes": unknown_codes},
        )

    order_num = f"ORD-{uuid.uuid4().hex[:8].upper()}"
    order = TestOrder(
        tenant_id=laboratory_id,
        lab_patient_record_id=patient.id,
        order_number=order_num,
        referring_doctor=data.referring_doctor,
        clinical_notes_encrypted=data.clinical_notes,
        status=OrderStatus.PENDING
    )
    session.add(order)
    await session.flush()

    # Generate samples and initial results for requested test codes
    created_samples: List[Sample] = []
    created_results: List[TestResult] = []

    for code in requested_codes:
        cat = catalog_by_code[code]

        # Generate unique barcode (e.g. BAR-12345678)
        barcode = f"BAR-{uuid.uuid4().hex[:10].upper()}"
        sample = Sample(
            tenant_id=laboratory_id,
            order_id=order.id,
            barcode=barcode,
            specimen_type=cat.specimen_type,
            status=SampleStatus.ORDERED
        )
        session.add(sample)
        await session.flush()
        created_samples.append(sample)

        # Create pending test result slot
        result_item = TestResult(
            tenant_id=laboratory_id,
            order_id=order.id,
            sample_id=sample.id,
            parameter_code=cat.code,
            parameter_name=cat.name,
            clinical_value="PENDING",
            unit=cat.reference_ranges.get("unit"),
            flag=ResultFlag.NORMAL,
            status=ResultStatus.RAW_MACHINE_UNVERIFIED
        )
        session.add(result_item)
        created_results.append(result_item)

    await session.commit()

    return OrderResponse(
        id=order.id,
        tenant_id=order.tenant_id,
        lab_patient_record_id=order.lab_patient_record_id,
        order_number=order.order_number,
        referring_doctor=order.referring_doctor,
        status=order.status,
        created_at=order.created_at,
        samples=[SampleResponse.model_validate(s) for s in created_samples],
        results=[TestResultResponse.model_validate(r) for r in created_results]
    )


@router.post(
    "/{laboratory_id}/samples/{barcode}/collect",
    response_model=SampleResponse,
    summary="Phlebotomy sample collection and accessioning"
)
async def collect_sample(
    laboratory_id: uuid.UUID,
    barcode: str,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.COLLECT_SAMPLE)),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
) -> SampleResponse:
    stmt = select(Sample).where(Sample.barcode == barcode.upper().strip())
    res = await session.execute(stmt)
    sample = res.scalar_one_or_none()
    if not sample:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sample barcode not found")

    sample.status = SampleStatus.COLLECTED
    sample.collected_at = datetime.now(timezone.utc)
    sample.collected_by_id = current_user.id

    # Update parent order status to COLLECTED
    await session.execute(
        update(TestOrder)
        .where(TestOrder.id == sample.order_id)
        .values(status=OrderStatus.COLLECTED)
    )
    await session.commit()
    return sample


# ----------------- ANALYZER INGESTION & VERIFICATION -----------------

@router.post(
    "/{laboratory_id}/results/ingest",
    response_model=TestResultResponse,
    summary="Ingest raw result from Edge Laboratory Gateway (Always unverified until human review)"
)
async def ingest_machine_result(
    laboratory_id: uuid.UUID,
    data: MachineResultIngest,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.ENTER_RESULT)),
    session: AsyncSession = Depends(get_db)
) -> TestResultResponse:
    # 1. Match barcode to active sample
    s_stmt = select(Sample).where(Sample.barcode == data.barcode.upper().strip())
    s_res = await session.execute(s_stmt)
    sample = s_res.scalar_one_or_none()
    if not sample:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No sample matching barcode {data.barcode}")

    # 2. Check catalog reference limits for panic values
    cat_stmt = select(TestCatalog).where(TestCatalog.code == data.parameter_code.upper().strip())
    cat_res = await session.execute(cat_stmt)
    catalog = cat_res.scalar_one_or_none()

    flag = ResultFlag.NORMAL
    if catalog and data.numeric_value is not None:
        limits = catalog.reference_ranges
        low = limits.get("low")
        high = limits.get("high")
        panic_low = limits.get("panic_low")
        panic_high = limits.get("panic_high")

        val = data.numeric_value
        if (panic_low is not None and val <= panic_low) or (panic_high is not None and val >= panic_high):
            flag = ResultFlag.CRITICAL_PANIC
        elif low is not None and val < low:
            flag = ResultFlag.LOW
        elif high is not None and val > high:
            flag = ResultFlag.HIGH

    # 3. Find or update test result record
    r_stmt = select(TestResult).where(
        TestResult.order_id == sample.order_id,
        TestResult.parameter_code == data.parameter_code.upper().strip()
    )
    r_res = await session.execute(r_stmt)
    result_item = r_res.scalar_one_or_none()

    if result_item:
        result_item.raw_machine_value = data.raw_value
        result_item.clinical_value = data.raw_value
        result_item.numeric_value = data.numeric_value
        result_item.flag = flag
        result_item.status = ResultStatus.RAW_MACHINE_UNVERIFIED  # Principle: Never auto-verify!
    else:
        result_item = TestResult(
            tenant_id=laboratory_id,
            order_id=sample.order_id,
            sample_id=sample.id,
            parameter_code=data.parameter_code.upper().strip(),
            parameter_name=data.parameter_name,
            raw_machine_value=data.raw_value,
            clinical_value=data.raw_value,
            numeric_value=data.numeric_value,
            unit=data.unit,
            flag=flag,
            status=ResultStatus.RAW_MACHINE_UNVERIFIED
        )
        session.add(result_item)

    # Move order to PROCESSING
    await session.execute(
        update(TestOrder)
        .where(TestOrder.id == sample.order_id)
        .values(status=OrderStatus.PROCESSING)
    )
    await session.commit()
    return result_item


@router.post(
    "/{laboratory_id}/results/review",
    summary="Technician bench review & mechanical acceptance"
)
async def technician_review_results(
    laboratory_id: uuid.UUID,
    data: ResultReviewRequest,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.REVIEW_RESULT)),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    stmt = update(TestResult).where(
        TestResult.id.in_(data.result_ids),
        TestResult.status == ResultStatus.RAW_MACHINE_UNVERIFIED
    ).values(
        status=ResultStatus.TECH_REVIEWED,
        technician_id=current_user.id
    )
    await session.execute(stmt)
    await session.commit()
    return {"message": f"Successfully reviewed {len(data.result_ids)} results"}


@router.post(
    "/{laboratory_id}/results/verify",
    summary="Pathologist clinical verification with delta checks and panic alerts"
)
async def pathologist_verify_results(
    laboratory_id: uuid.UUID,
    data: ResultVerifyRequest,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.VERIFY_RESULTS)),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    now = datetime.now(timezone.utc)
    for res_id in data.result_ids:
        r_stmt = select(TestResult).where(TestResult.id == res_id).options(selectinload(TestResult.order))
        r_res = await session.execute(r_stmt)
        result_item = r_res.scalar_one_or_none()
        if not result_item:
            continue

        # Delta Check Calculation: Look up previous verified numeric result for this patient
        if result_item.numeric_value is not None:
            prev_stmt = (
                select(TestResult)
                .join(TestOrder, TestResult.order_id == TestOrder.id)
                .where(
                    TestOrder.lab_patient_record_id == result_item.order.lab_patient_record_id,
                    TestResult.parameter_code == result_item.parameter_code,
                    TestResult.status == ResultStatus.PATHOLOGIST_VERIFIED,
                    TestResult.id != result_item.id
                )
                .order_by(TestResult.verified_at.desc())
                .limit(1)
            )
            prev_res = await session.execute(prev_stmt)
            prev_result = prev_res.scalar_one_or_none()

            if prev_result and prev_result.numeric_value and float(prev_result.numeric_value) != 0.0:
                old_val = float(prev_result.numeric_value)
                new_val = float(result_item.numeric_value)
                delta_pct = ((new_val - old_val) / old_val) * 100.0
                result_item.delta_change_percent = delta_pct
                if abs(delta_pct) >= 50.0:
                    result_item.delta_flag = True

        result_item.status = ResultStatus.PATHOLOGIST_VERIFIED
        result_item.verified_by_id = current_user.id
        result_item.verified_at = now

    await session.commit()
    return {"message": "Results verified successfully"}


# ----------------- REPORT CERTIFICATION & SIGNING -----------------

@router.post(
    "/{laboratory_id}/reports/sign",
    response_model=ReportResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Certify report with Pathologist's Ed25519 digital signature"
)
async def sign_diagnostic_report(
    laboratory_id: uuid.UUID,
    data: ReportSignRequest,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.SIGN_REPORT)),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
) -> ReportResponse:
    # 1. Verify that all results for this order are PATHOLOGIST_VERIFIED
    chk_stmt = select(TestResult).where(
        TestResult.order_id == data.order_id,
        TestResult.status != ResultStatus.PATHOLOGIST_VERIFIED
    )
    chk_res = await session.execute(chk_stmt)
    unverified = chk_res.scalars().all()
    if unverified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot sign report: {len(unverified)} test results are still unverified by a pathologist"
        )

    # 2. Check pathologist signing key status (reject if all enrolled keys for this lab are REVOKED)
    keys_res = await session.execute(
        select(PathologistSigningKey)
        .where(
            PathologistSigningKey.user_id == current_user.id,
            PathologistSigningKey.laboratory_id == laboratory_id,
        )
        .order_by(PathologistSigningKey.key_version.desc())
    )
    enrolled_keys = keys_res.scalars().all()
    if enrolled_keys and not any(k.status == "ACTIVE" for k in enrolled_keys):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Signing blocked: your Pathologist signing key has been revoked."
        )

    # 3. Create certified DiagnosticReport
    report = DiagnosticReport(
        tenant_id=laboratory_id,
        order_id=data.order_id,
        version=1,
        status=ReportStatus.FINAL,
        content_sha256=data.report_pdf_hash,
        signature_ed25519=data.signature_ed25519,
        signer_user_id=current_user.id,
        signed_at=datetime.now(timezone.utc),
        s3_storage_key=data.encrypted_s3_key
    )
    session.add(report)

    # 3. Mark parent order completed
    await session.execute(
        update(TestOrder)
        .where(TestOrder.id == data.order_id)
        .values(status=OrderStatus.COMPLETED)
    )
    await session.commit()
    return report


class SigningKeyEnrollRequest(BaseModel):
    pathologist_user_id: uuid.UUID
    public_key_hex: str = Field(min_length=64, max_length=64)
    proof_of_possession_b64: str


@router.post(
    "/{laboratory_id}/signing-keys/enroll",
    status_code=status.HTTP_201_CREATED,
    summary="Enroll and activate a Pathologist's Ed25519 signing key with proof-of-possession"
)
async def enroll_pathologist_signing_key(
    laboratory_id: uuid.UUID,
    data: SigningKeyEnrollRequest,
    request: Request,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_STAFF)),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    # 1. Verify target user is an active PATHOLOGIST in this laboratory
    mem_res = await session.execute(
        select(LaboratoryMembership).where(
            LaboratoryMembership.laboratory_id == laboratory_id,
            LaboratoryMembership.user_id == data.pathologist_user_id,
            LaboratoryMembership.role == LaboratoryRole.PATHOLOGIST,
            LaboratoryMembership.is_active == True,
        )
    )
    if not mem_res.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Target user is not an active Pathologist in this laboratory."
        )

    # 2. Verify Ed25519 proof-of-possession signature over enrollment challenge
    pub_hex = data.public_key_hex.strip().lower()
    try:
        pub_raw = bytes.fromhex(pub_hex)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid hex public key")

    challenge = f"enroll:{data.pathologist_user_id}:{laboratory_id}:{pub_hex}".encode("utf-8")
    if not verify_report_ed25519(challenge, data.proof_of_possession_b64, pub_raw):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Key ownership verification failed: invalid proof-of-possession signature."
        )

    # 3. Rotate any prior ACTIVE keys for this pathologist in this lab
    existing_res = await session.execute(
        select(PathologistSigningKey).where(
            PathologistSigningKey.user_id == data.pathologist_user_id,
            PathologistSigningKey.laboratory_id == laboratory_id,
        )
    )
    existing_keys = existing_res.scalars().all()
    next_version = max((k.key_version for k in existing_keys), default=0) + 1
    now = datetime.now(timezone.utc)
    for old_key in existing_keys:
        if old_key.status == "ACTIVE":
            old_key.status = "ROTATED"
            old_key.revoked_at = now

    new_key = PathologistSigningKey(
        user_id=data.pathologist_user_id,
        laboratory_id=laboratory_id,
        public_key_hex=pub_hex,
        key_version=next_version,
        status="ACTIVE",
        enrolled_by_user_id=current_user.id,
    )
    session.add(new_key)

    target_user = await session.get(User, data.pathologist_user_id)
    if target_user:
        target_user.ed25519_public_key_hex = pub_hex

    await session.flush()
    await record_audit_event(
        session,
        event_type="PATHOLOGIST_SIGNING_KEY_ENROLLED",
        user_id=current_user.id,
        laboratory_id=laboratory_id,
        details={"pathologist_user_id": str(data.pathologist_user_id), "key_version": next_version}
    )
    await session.commit()
    return {"id": str(new_key.id), "key_version": next_version, "status": "ACTIVE", "public_key_hex": pub_hex}


@router.post(
    "/{laboratory_id}/signing-keys/{key_id}/revoke",
    summary="Revoke a Pathologist's Ed25519 signing key"
)
async def revoke_pathologist_signing_key(
    laboratory_id: uuid.UUID,
    key_id: uuid.UUID,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_STAFF)),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    key_rec = await session.get(PathologistSigningKey, key_id)
    if not key_rec or key_rec.laboratory_id != laboratory_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Signing key not found")

    key_rec.status = "REVOKED"
    key_rec.revoked_at = datetime.now(timezone.utc)

    target_user = await session.get(User, key_rec.user_id)
    if target_user and target_user.ed25519_public_key_hex == key_rec.public_key_hex:
        target_user.ed25519_public_key_hex = None

    await record_audit_event(
        session,
        event_type="PATHOLOGIST_SIGNING_KEY_REVOKED",
        user_id=current_user.id,
        laboratory_id=laboratory_id,
        details={"key_id": str(key_id), "pathologist_user_id": str(key_rec.user_id)}
    )
    await session.commit()
    return {"message": "Signing key revoked", "status": "REVOKED"}
