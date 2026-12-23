import json
import hashlib
from decimal import Decimal
from sqlalchemy.exc import IntegrityError
import uuid
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import Query, APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.api.deps import TenantSecurityDependency, Permission, TenantContext, get_current_user
from app.models.user import User
from app.models.patient import GlobalPatient, LabPatientRecord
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
from app.core.crypto import verify_report_ed25519, wrap_tenant_dek

router = APIRouter()


class AssignedBookingContext(TenantContext):
    """Internal context supplied after branch-scoped booking authorization."""


async def require_legacy_order(session, context, *, order_id=None, result_ids=None):
    if isinstance(context, AssignedBookingContext):
        return
    if not await session.scalar(text("SELECT to_regclass('branch_sandbox.branch_record_origins') IS NOT NULL")):
        return
    protected = await session.scalar(text("""
        SELECT EXISTS (
          SELECT FROM branch_sandbox.branch_record_origins o
          WHERE o.laboratory_id=:lab AND o.record_type='ORDER'
          AND (o.record_id=CAST(:order AS uuid) OR EXISTS (
            SELECT FROM test_results r WHERE r.tenant_id=o.laboratory_id AND r.order_id=o.record_id
            AND r.id=ANY(CAST(:results AS uuid[]))
          ))
        )
    """), {"lab": context.laboratory_id, "order": order_id, "results": result_ids or []})
    if protected:
        raise HTTPException(403, "Use the assigned branch clinical workflow for this order.")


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


class ProfileCreate(BaseModel):
    code: str = Field(pattern=r"^[A-Za-z0-9_-]{2,32}$")
    name: str = Field(min_length=2,max_length=150)
    department: str = Field(min_length=1,max_length=64)
    price: Decimal = Field(ge=0,max_digits=10,decimal_places=2)
    tests: list[str] = Field(min_length=2,max_length=60)


@router.post("/{laboratory_id}/catalog/profiles",status_code=201)
async def add_profile(laboratory_id: uuid.UUID,data: ProfileCreate,
                      ctx: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_ORDER)),
                      user: User = Depends(get_current_user),db: AsyncSession = Depends(get_db)):
    codes = [c.strip().upper() for c in data.tests]
    found=(await db.scalars(select(TestCatalog.code).where(TestCatalog.code.in_(codes),TestCatalog.is_active.is_(True),
                                                          TestCatalog.component_codes.is_(None)))).all()
    if len(found)!=len(codes):
        raise HTTPException(422,"Choose distinct active individual tests.")
    profile=TestCatalog(tenant_id=laboratory_id,code=data.code.upper(),name=data.name,department=data.department,
                        specimen_type="Per component",price=data.price,component_codes=codes,reference_ranges={})
    db.add(profile)
    try:
        await db.flush()
    except IntegrityError:
        raise HTTPException(409,"Catalog code already exists.")
    await record_audit_event(db,"PROFILE_CREATED",laboratory_id=laboratory_id,user_id=user.id,details={"profile":str(profile.id)})
    await db.commit()
    return {"id":profile.id}


class CatalogRate(BaseModel):
    department: str = Field(min_length=1,max_length=64)
    price: Decimal = Field(ge=0,max_digits=10,decimal_places=2)


@router.patch("/{laboratory_id}/catalog/{item_id}")
async def update_rate(laboratory_id: uuid.UUID,item_id: uuid.UUID,data: CatalogRate,
                      ctx: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_ORDER)),
                      user: User = Depends(get_current_user),db: AsyncSession = Depends(get_db)):
    item=await db.get(TestCatalog,item_id,with_for_update=True)
    if not item:
        raise HTTPException(404,"Catalog item not found.")
    item.price=data.price
    item.department=data.department.strip()
    await record_audit_event(db,"CATALOG_RATE_UPDATED",laboratory_id=laboratory_id,user_id=user.id,details={"item":str(item_id)})
    await db.commit()
    return {"id":item.id}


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
    return await place_order(session, laboratory_id, data)


async def place_order(session: AsyncSession, laboratory_id: uuid.UUID, data: OrderCreate,
                      order_id: uuid.UUID | None = None, *, confirmed_items: list[dict] | None = None,
                      collection_fee: Decimal = Decimal("0"), commit: bool = True) -> OrderResponse:
    """Place an order inside the caller's authorized tenant transaction."""
    # Verify patient belongs to this tenant
    p_stmt = select(LabPatientRecord).where(LabPatientRecord.id == data.lab_patient_record_id)
    p_res = await session.execute(p_stmt)
    patient = p_res.scalar_one_or_none()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient record not found in this laboratory")

    requested_codes = list(dict.fromkeys(code.upper().strip() for code in data.test_codes))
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

    if confirmed_items is None:
        booked_items = [{"code": code, "name": catalog_by_code[code].name, "price": str(catalog_by_code[code].price)}
                        for code in requested_codes]
    else:
        if [i["code"] for i in confirmed_items] != requested_codes or any(
            (catalog_by_code[i["code"]].component_codes or [i["code"]]) != i["components"] for i in confirmed_items
        ):
            raise HTTPException(409, "The booked package has changed. Review the appointment before intake.")
        booked_items = [{k: i[k] for k in ("code", "name", "price")} for i in confirmed_items]
        if collection_fee:
            booked_items.append({"code": "@HOME", "name": "Home collection", "price": str(collection_fee)})
    order_num = f"ORD-{uuid.uuid4().hex[:8].upper()}"
    order = TestOrder(
        id=order_id or uuid.uuid4(),
        tenant_id=laboratory_id,
        lab_patient_record_id=patient.id,
        order_number=order_num,
        booked_items=booked_items,
        referring_doctor=data.referring_doctor,
        clinical_notes_encrypted=json.dumps(wrap_tenant_dek(data.clinical_notes.encode(), laboratory_id)) if data.clinical_notes else None,
        status=OrderStatus.PENDING
    )
    session.add(order)
    await session.flush()

    created_samples: List[Sample] = []
    created_results: List[TestResult] = []
    components = {code for item in catalog_by_code.values() for code in (item.component_codes or [])}
    if components:
        leaves = (await session.scalars(select(TestCatalog).where(TestCatalog.code.in_(components),
                                      TestCatalog.is_active.is_(True),TestCatalog.component_codes.is_(None)))).all()
        if len(leaves) != len(components):
            raise HTTPException(409,"A booked profile contains an unavailable test.")
        catalog_by_code.update({item.code:item for item in leaves})
    ordered = {}
    for requested in requested_codes:
        for code in catalog_by_code[requested].component_codes or [requested]:
            if code in ordered:
                raise HTTPException(422,"Selected tests and packages overlap.")
            ordered[code] = requested if requested != code else None

    for code, profile in ordered.items():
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
            parameter_code=cat.code, profile_code=profile,
            parameter_name=cat.name,
            clinical_value="PENDING",
            unit=cat.reference_ranges.get("unit"),
            flag=ResultFlag.NORMAL,
            status=ResultStatus.RAW_MACHINE_UNVERIFIED
        )
        session.add(result_item)
        created_results.append(result_item)

    if commit:
        await session.commit()
    else:
        await session.flush()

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
    stmt = select(Sample).where(Sample.barcode == barcode.upper().strip()).with_for_update()
    res = await session.execute(stmt)
    sample = res.scalar_one_or_none()
    if not sample:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sample barcode not found")

    await require_legacy_order(session, context, order_id=sample.order_id)
    if sample.status != SampleStatus.ORDERED:
        raise HTTPException(status_code=409, detail="Sample has already been collected or closed.")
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


@router.post("/{laboratory_id}/samples/{barcode}/receive", response_model=SampleResponse)
async def receive_sample(laboratory_id: uuid.UUID, barcode: str,
                         context: TenantContext = Depends(TenantSecurityDependency(Permission.RECEIVE_SAMPLE)),
                         session: AsyncSession = Depends(get_db)):
    sample = await session.scalar(select(Sample).where(Sample.barcode == barcode.strip().upper()).with_for_update())
    if not sample:
        raise HTTPException(status_code=404, detail="Sample barcode not found")
    await require_legacy_order(session, context, order_id=sample.order_id)
    if sample.status != SampleStatus.COLLECTED:
        raise HTTPException(status_code=409, detail="Only a collected sample can be received.")
    sample.status = SampleStatus.RECEIVED_LAB
    await session.commit()
    return sample


# ----------------- ANALYZER INGESTION & VERIFICATION -----------------

class RejectSample(BaseModel):
    reason: str = Field(min_length=3,max_length=255)


@router.post("/{laboratory_id}/samples/{barcode}/reject")
async def reject_sample(laboratory_id: uuid.UUID, barcode: str, data: RejectSample,
                        ctx: TenantContext = Depends(TenantSecurityDependency(Permission.REJECT_SAMPLE)),
                        user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    sample = await db.scalar(select(Sample).where(Sample.barcode==barcode.strip().upper()).with_for_update())
    if not sample:
        raise HTTPException(404,"Sample not found.")
    await require_legacy_order(db, ctx, order_id=sample.order_id)
    order = await db.get(TestOrder,sample.order_id,with_for_update=True)
    if order.status==OrderStatus.COMPLETED or sample.status not in (SampleStatus.COLLECTED,SampleStatus.RECEIVED_LAB):
        raise HTTPException(409,"Only collected, unreleased samples can be rejected.")
    results=(await db.scalars(select(TestResult).where(TestResult.sample_id==sample.id).with_for_update())).all()
    if any(r.clinical_value!="PENDING" or r.status!=ResultStatus.RAW_MACHINE_UNVERIFIED for r in results):
        raise HTTPException(409,"Results have already been recorded. Seek a pathologist review.")
    sample.status=SampleStatus.REJECTED
    sample.rejection_reason=data.reason.strip()
    replacement=Sample(order_id=order.id,tenant_id=laboratory_id,specimen_type=sample.specimen_type,
                       barcode="BAR-"+uuid.uuid4().hex[:10].upper(),replaces_sample_id=sample.id,status=SampleStatus.ORDERED)
    db.add(replacement)
    await db.flush()
    for result in results:
        result.sample_id=replacement.id
    await record_audit_event(db,"SAMPLE_RECOLLECTION_REQUESTED",user_id=user.id,laboratory_id=laboratory_id,
                             details={"sample":str(sample.id),"replacement":str(replacement.id)})
    await db.commit()
    return {"barcode":replacement.barcode,"rejected_barcode":sample.barcode}


@router.get("/{laboratory_id}/samples")
async def sample_worklist(laboratory_id: uuid.UUID, page: int = Query(default=1, ge=1),
                          context: TenantContext = Depends(TenantSecurityDependency(Permission.VIEW_ORDER)),
                          session: AsyncSession = Depends(get_db)):
    query = (select(Sample.id, Sample.barcode, Sample.specimen_type, Sample.status, Sample.rejection_reason, Sample.replaces_sample_id, TestOrder.order_number)
             .join(TestOrder, Sample.order_id == TestOrder.id)
             .order_by(TestOrder.created_at.desc(), Sample.id).offset((page - 1) * 50).limit(51))
    rows = (await session.execute(query)).mappings().all()
    return {"items": rows[:50], "has_more": len(rows) > 50}


@router.get("/{laboratory_id}/worklist")
async def lab_worklist(laboratory_id: uuid.UUID, page: int = Query(default=1, ge=1),
                       context: TenantContext = Depends(TenantSecurityDependency(Permission.VIEW_ORDER)),
                       session: AsyncSession = Depends(get_db)):
    if not context.has_permission(Permission.REVIEW_RESULT):
        raise HTTPException(403, "Result review permission is required for the clinical worklist.")
    query = (select(TestOrder.id.label("order_id"), TestOrder.order_number, Sample.barcode, TestResult.id.label("result_id"),
                    TestResult.parameter_name, TestResult.clinical_value, TestResult.unit, TestResult.status)
             .join(TestResult, TestResult.order_id == TestOrder.id).join(Sample, Sample.id == TestResult.sample_id)
             .where(TestOrder.status != OrderStatus.COMPLETED)
             .order_by(TestOrder.created_at.desc(), TestResult.id))
    if context.user_role == LaboratoryRole.PATHOLOGIST:
        query = query.where(TestResult.status.in_([ResultStatus.TECH_REVIEWED, ResultStatus.PATHOLOGIST_VERIFIED]))
    rows = await session.execute(query.limit(51).offset((page - 1) * 50))
    items = rows.mappings().all()
    return {"items": items[:50], "has_more": len(items) > 50}


@router.post(
    "/{laboratory_id}/results/ingest",
    response_model=TestResultResponse,
    summary="Ingest raw result from Edge Laboratory Gateway (Always unverified until human review)"
)
async def ingest_machine_result(
    laboratory_id: uuid.UUID,
    data: MachineResultIngest,
    context: TenantContext = Depends(TenantSecurityDependency(Permission.ENTER_RESULT)),
    session: AsyncSession = Depends(get_db),
    actor: User = Depends(get_current_user),
) -> TestResultResponse:
    # 1. Match barcode to active sample
    s_stmt = select(Sample).where(Sample.barcode == data.barcode.upper().strip()).with_for_update()
    s_res = await session.execute(s_stmt)
    sample = s_res.scalar_one_or_none()
    if not sample:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No sample matching barcode {data.barcode}")

    await require_legacy_order(session, context, order_id=sample.order_id)
    order = await session.get(TestOrder, sample.order_id, with_for_update=True)
    if not order or order.status in (OrderStatus.CANCELLED,OrderStatus.COMPLETED):
        raise HTTPException(status_code=409, detail="Order has been closed.")
    if sample.status not in (SampleStatus.COLLECTED, SampleStatus.RECEIVED_LAB):
        raise HTTPException(status_code=409, detail="Sample must first be collected.")

    # 2. Check catalog reference limits for panic values
    cat_stmt = select(TestCatalog).where(TestCatalog.code == data.parameter_code.upper().strip())
    cat_res = await session.execute(cat_stmt)
    catalog = cat_res.scalar_one_or_none()

    from app.services.reference_intervals import match_interval
    if not catalog or not catalog.is_active:
        raise HTTPException(422,"An active catalogue entry is required")
    from app.core.crypto import unwrap_tenant_dek, decrypt_aes_gcm
    config = catalog.reference_ranges if catalog else {}
    if not data.raw_value.strip() or data.raw_value.strip()!=data.raw_value:
        raise HTTPException(422,"Exact observed value required")
    if data.numeric_value is not None:
        from decimal import InvalidOperation
        try:
            numeric=Decimal(data.raw_value)
            if not numeric.is_finite() or numeric!=Decimal(str(data.numeric_value)):
                raise InvalidOperation
        except InvalidOperation:
            raise HTTPException(422,"Numeric value must match the source") from None
    # No cross-method inference. A scoped interval needs a known matching source.
    if config.get("method") or (config.get("analyzer_serial") and config["analyzer_serial"]!=data.analyzer_serial):
        raise HTTPException(409,"Approved method and source binding required for this interval")
    demographics = {}
    if config.get("strata"):
        record=await session.get(LabPatientRecord,order.lab_patient_record_id)
        if record and record.wrapped_dek and record.demographics_encrypted:
            enc=record.demographics_encrypted
            demographics=json.loads(decrypt_aes_gcm(enc["ciphertext"],enc["nonce"],unwrap_tenant_dek(record.wrapped_dek,laboratory_id)))
    limits = match_interval(config,demographics,order.created_at.date())
    if config.get("strata") and not limits:
        raise HTTPException(409,"A single approved patient-context interval is required")
    flag = ResultFlag.UNASSESSED
    if data.numeric_value is not None and any(limits.get(k) is not None for k in ("low","high","panic_low","panic_high")):
        if not limits.get("unit") or data.unit!=limits["unit"]:
            raise HTTPException(422,"Use the configured unit for this reference interval.")
        flag = ResultFlag.NORMAL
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
        TestResult.sample_id == sample.id,
        TestResult.parameter_code == data.parameter_code.upper().strip()
    )
    r_res = await session.execute(r_stmt)
    result_item = r_res.scalar_one_or_none()

    new_alert = flag == ResultFlag.CRITICAL_PANIC and (not result_item or result_item.flag != flag or result_item.clinical_value != data.raw_value)
    if result_item:
        if result_item.status != ResultStatus.RAW_MACHINE_UNVERIFIED:
            raise HTTPException(status_code=409, detail="Reviewed results require a separate review.")
        if result_item.raw_machine_value is not None and not isinstance(context, AssignedBookingContext):
            raise HTTPException(409,"An attributed correction is required before replacement.")
        result_item.entry_remark = data.remark
        result_item.applied_range = limits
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
            raw_machine_value=data.raw_value, entry_remark=data.remark, applied_range=limits,
            clinical_value=data.raw_value,
            numeric_value=data.numeric_value,
            unit=data.unit,
            flag=flag,
            status=ResultStatus.RAW_MACHINE_UNVERIFIED
        )
        session.add(result_item)

    if not isinstance(context, AssignedBookingContext):
        from app.core.crypto import wrap_tenant_dek
        await session.flush()
        await record_audit_event(session,"OBSERVATION_RECORDED",actor.id,laboratory_id,
            details={"result":result_item.id,"order":order.id,"sample":sample.id,
                     "source_encrypted":wrap_tenant_dek(data.model_dump_json().encode(),laboratory_id)})
    if new_alert:
        await session.flush()
        await record_audit_event(session,"CRITICAL_VALUE_ALERT",laboratory_id=laboratory_id,
                                 details={"result_id":str(result_item.id),"order":order.order_number,"parameter":result_item.parameter_name})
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
    await require_legacy_order(session, context, result_ids=data.result_ids)
    stmt = update(TestResult).where(
        TestResult.raw_machine_value.is_not(None),
        TestResult.id.in_(data.result_ids),
        TestResult.status == ResultStatus.RAW_MACHINE_UNVERIFIED
    ).values(
        status=ResultStatus.TECH_REVIEWED,
        technician_id=current_user.id
    )
    changed = (await session.execute(stmt.returning(TestResult.id))).scalars().all()
    if not changed or len(changed) != len(set(data.result_ids)):
        raise HTTPException(status_code=409, detail="Select results with a recorded value awaiting review.")
    await record_audit_event(session,"RESULTS_REVIEWED",user_id=current_user.id,laboratory_id=laboratory_id,details={"results":[str(r) for r in changed]})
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
    await require_legacy_order(session, context, result_ids=data.result_ids)
    now = datetime.now(timezone.utc)
    for res_id in sorted(set(data.result_ids)):
        r_stmt = select(TestResult).where(TestResult.id == res_id).with_for_update().options(selectinload(TestResult.order))
        r_res = await session.execute(r_stmt)
        result_item = r_res.scalar_one_or_none()
        if not result_item:
            raise HTTPException(status_code=404, detail="Result unavailable in this laboratory.")
        if result_item.status != ResultStatus.TECH_REVIEWED:
            raise HTTPException(status_code=409, detail="Result requires technician review before verification.")

        # Delta Check Calculation: Look up previous verified numeric result for this patient
        if result_item.numeric_value is not None:
            prev_stmt = (
                select(TestResult)
                .join(TestOrder, TestResult.order_id == TestOrder.id)
                .where(
                    TestOrder.lab_patient_record_id == result_item.order.lab_patient_record_id,
                    TestResult.parameter_code == result_item.parameter_code,
                    TestResult.unit == result_item.unit,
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
                # A numeric comparison alone is not an approved clinical alert policy.

        result_item.status = ResultStatus.PATHOLOGIST_VERIFIED
        result_item.verified_by_id = current_user.id
        result_item.verified_at = now

    await record_audit_event(session,"RESULTS_VERIFIED",user_id=current_user.id,laboratory_id=laboratory_id,details={"results":[str(r) for r in data.result_ids]})
    await session.commit()
    return {"message": "Results verified successfully"}


# ----------------- REPORT CERTIFICATION & SIGNING -----------------

async def get_order_recipient(session, order_id):
    recipient = await session.scalar(select(GlobalPatient.patient_public_key)
        .join(LabPatientRecord, LabPatientRecord.global_patient_id == GlobalPatient.id)
        .join(TestOrder, TestOrder.lab_patient_record_id == LabPatientRecord.id)
        .where(TestOrder.id == order_id).with_for_update(of=GlobalPatient))
    if not recipient:
        raise HTTPException(status_code=409, detail="Order requires a linked patient with an enrolled report key.")
    return recipient


@router.get("/{laboratory_id}/orders/{order_id}/recipient")
async def order_recipient(laboratory_id: uuid.UUID, order_id: uuid.UUID,
                          context: TenantContext = Depends(TenantSecurityDependency(Permission.SIGN_REPORT)),
                          session: AsyncSession = Depends(get_db)):
    return {"public_key": await get_order_recipient(session, order_id)}


@router.get("/{laboratory_id}/orders/{order_id}/entry")
async def entry_sheet(laboratory_id: uuid.UUID,order_id: uuid.UUID,ctx: TenantContext=Depends(TenantSecurityDependency(Permission.REVIEW_RESULT)),
                      user: User=Depends(get_current_user),db: AsyncSession=Depends(get_db)):
    from app.core.crypto import unwrap_tenant_dek, decrypt_aes_gcm
    from sqlalchemy import text
    order=await db.get(TestOrder,order_id)
    if not order:
        raise HTTPException(404,"Order not found.")
    record=await db.get(LabPatientRecord,order.lab_patient_record_id)
    gp=await db.get(GlobalPatient,record.global_patient_id) if record.global_patient_id else None
    demographics={}
    name=gp.full_name if gp else None
    if record.wrapped_dek:
        dek=unwrap_tenant_dek(record.wrapped_dek,laboratory_id)
        if record.demographics_encrypted:
            enc=record.demographics_encrypted
            demographics=json.loads(decrypt_aes_gcm(enc["ciphertext"],enc["nonce"],dek))
        if not name:
            ciphertext,nonce=record.full_name_encrypted.split(":",1)
            name=decrypt_aes_gcm(ciphertext,nonce,dek).decode()
    rows=(await db.execute(select(TestResult,Sample.barcode,TestCatalog.department,User.full_name)
          .join(Sample,TestResult.sample_id==Sample.id).outerjoin(TestCatalog,TestCatalog.code==TestResult.parameter_code)
          .outerjoin(User,User.id==TestResult.verified_by_id).where(TestResult.order_id==order_id).order_by(TestResult.parameter_code))).all()
    bill_date=await db.scalar(text("SELECT created_at FROM lab_invoices WHERE order_id=:order"),{"order":order_id})
    await record_audit_event(db,"REPORT_ENTRY_OPENED",user_id=user.id,laboratory_id=laboratory_id,details={"order":str(order_id)})
    await db.commit()
    return {"order":order.order_number,"name":name,"mrn":record.lab_mrn,"health_id":gp.permanent_patient_id if gp else None,
            "bill_date":bill_date,"referrer":order.referring_doctor,"mobile":demographics.get("mobile"),"gender":demographics.get("gender"),
            "dob":demographics.get("dob"),"birth_year":demographics.get("birth_year"),
            "items":[{"id":r.id,"barcode":barcode,"code":r.parameter_code,"name":r.parameter_name,"value":r.clinical_value,
                      "unit":r.unit,"status":r.status,"flag":r.flag,"reference":r.applied_range,"remark":r.entry_remark,
                      "profile":r.profile_code,"department":dept,"pathologist":verifier} for r,barcode,dept,verifier in rows]}


class ClearDraft(BaseModel):
    reason: str=Field(min_length=3,max_length=200)


@router.post("/{laboratory_id}/results/{result_id}/clear-draft")
async def clear_draft(laboratory_id: uuid.UUID,result_id: uuid.UUID,data:ClearDraft,
                      ctx:TenantContext=Depends(TenantSecurityDependency(Permission.ENTER_RESULT)),
                      user:User=Depends(get_current_user),db:AsyncSession=Depends(get_db)):
    result=await db.get(TestResult,result_id,with_for_update=True)
    if not result:
        raise HTTPException(404,"Result not found.")
    await require_legacy_order(db, ctx, order_id=result.order_id)
    if result.status!=ResultStatus.RAW_MACHINE_UNVERIFIED:
        raise HTTPException(409,"Only unreviewed drafts can be cleared.")
    if not result.raw_machine_value or len(data.reason.strip())<3:
        raise HTTPException(409,"An existing draft and reason are required.")
    from app.core.crypto import wrap_tenant_dek
    prior=wrap_tenant_dek(json.dumps(dict(value=result.raw_machine_value,unit=result.unit,
        reason=data.reason.strip(),remark=result.entry_remark)).encode(),laboratory_id)
    result.raw_machine_value=None
    result.clinical_value="PENDING"
    result.numeric_value=None
    result.entry_remark=None
    result.applied_range=None
    result.flag=ResultFlag.UNASSESSED
    await record_audit_event(db,"RESULT_DRAFT_CLEARED",user_id=user.id,laboratory_id=laboratory_id,
                             details={"result":str(result_id),"prior_encrypted":prior})
    await db.commit()
    return {"cleared":True}


@router.get("/{laboratory_id}/orders/{order_id}/verified-pdf")
async def verified_pdf(laboratory_id: uuid.UUID, order_id: uuid.UUID,
                       ctx: TenantContext = Depends(TenantSecurityDependency(Permission.SIGN_REPORT)),
                       user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await require_legacy_order(db, ctx, order_id=order_id)
    response = await render_verified_pdf(laboratory_id, order_id, user, db)
    await record_audit_event(db,"VERIFIED_PDF_PREPARED",user_id=user.id,laboratory_id=laboratory_id,details={"order":str(order_id)})
    await db.commit()
    return response


async def render_verified_pdf(laboratory_id, order_id, user, db, *, branch_name=None, version=None, amendment=None):
    from io import BytesIO
    from xml.sax.saxutils import escape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table
    from fastapi.responses import Response
    from app.models.laboratory import Laboratory
    row = (await db.execute(select(TestOrder,LabPatientRecord,GlobalPatient.full_name,GlobalPatient.permanent_patient_id)
            .join(LabPatientRecord, TestOrder.lab_patient_record_id==LabPatientRecord.id)
            .outerjoin(GlobalPatient, LabPatientRecord.global_patient_id==GlobalPatient.id)
            .where(TestOrder.id==order_id))).first()
    if not row:
        raise HTTPException(404,"Order not found.")
    results=(await db.scalars(select(TestResult).where(TestResult.order_id==order_id).order_by(TestResult.parameter_code,TestResult.id))).all()
    if not results or any(r.status!=ResultStatus.PATHOLOGIST_VERIFIED for r in results):
        raise HTTPException(409,"All results require pathologist verification.")
    lab=await db.get(Laboratory,laboratory_id)
    styles=getSampleStyleSheet()
    def para(value,style="Normal"):
        display = str(value or "")
        if amendment:
            # ReportLab's standard fonts cannot faithfully represent every script.
            # Refuse lossy substitutions before the workstation can sign.
            try:
                display.encode("cp1252", errors="strict")
            except UnicodeEncodeError:
                raise HTTPException(422,"Unsupported PDF characters. A reviewed font is required.") from None
            if len(display)>2048 or any(ord(c)<32 or ord(c)==127 for c in display):
                raise HTTPException(422,"Unsafe PDF text")
        return Paragraph(escape(display),styles[style])
    order,record,name,health_id=row
    story=[para(lab.name,"Title"),para("Diagnostic laboratory report","Heading1"),para(order.order_number),
           para(f"{name or ''} · MRN {record.lab_mrn}"),para("Prepared for release by "+user.full_name),Spacer(1,16)]
    if amendment:
        story.extend([
            para("AAROGEN | Corrected report - TEST ONLY", "Heading2"),
            para(f"Family {order.id} / version {version} / report {amendment['id']}"),
            para(f"Replaces {amendment['source']} / original {amendment['original']}"),
            para(f"Issue time (UTC) {amendment['issued']}"),
            para(f"Verification reference {amendment['challenge']} / signing key {amendment['key']}"),
            para("Use this version in place of the superseded report."),
            para(amendment['notice']),
        ])
    table=[[para(label,"Heading4") for label in ("Test","Result","Unit","Flag")]]
    if branch_name is not None:
        samples = (await db.scalars(select(Sample).where(
            Sample.order_id == order.id,
            Sample.id.in_([r.sample_id for r in results]),
        ).order_by(Sample.barcode))).all()
        if not health_id or {s.id for s in samples} != {r.sample_id for r in results}:
            raise HTTPException(409,"Verified patient and sample provenance required")
        if any(s.status != SampleStatus.RECEIVED_LAB or not s.collected_at for s in samples):
            raise HTTPException(409,"Collected and received specimens required")
        report_date = max(r.verified_at for r in results if r.verified_at).date() if all(r.verified_at for r in results) else None
        story.extend([para(f"Health ID: {health_id}"),para(f"Branch: {branch_name}"),para(f"Report version: {version}")])
        if report_date:
            story.append(para(f"Report date (clinical verification): {report_date.isoformat()}"))
        for sample in samples:
            story.append(para(f"Sample {sample.barcode} · {sample.specimen_type} · Collected {sample.collected_at.isoformat()}"))
        for result in results:
            verifier=await db.get(User,result.verified_by_id)
            if not verifier or not result.verified_at:
                raise HTTPException(409,"Verified result provenance required")
            story.append(para(f"{result.parameter_code} verified by {verifier.full_name} at {result.verified_at.isoformat()}"))
    for result in results:
        change = amendment and amendment["changes"].get(str(result.id))
        value = change["value"] if change else result.clinical_value
        flag = change["flag"] if change else result.flag.value
        table.append([para(result.parameter_name),para(value),para(result.unit),para(flag)])
    story.append(Table(table,colWidths=[165,105,65,100],repeatRows=1))
    for result in results:
        interval=result.applied_range or {}
        if interval.get("low") is not None or interval.get("high") is not None:
            story.append(para(f"{result.parameter_name} reference limits: {interval.get('low','—')} to {interval.get('high','—')} {interval.get('unit','')}"))
        if result.profile_code or result.entry_remark:
            story.append(para(f"{result.parameter_name} · {result.profile_code or ''} · {result.entry_remark or ''}"))
    out=BytesIO()
    SimpleDocTemplate(out,title="Diagnostic laboratory report",invariant=1).build(story)
    return Response(out.getvalue(),media_type="application/pdf")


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
    await require_legacy_order(session, context, order_id=data.order_id)
    report = await persist_signed_report(laboratory_id,data,current_user,session)
    await session.commit()
    return report


async def persist_signed_report(laboratory_id, data, current_user, session, *, issuance=None, provenance=None):
    order = await session.get(TestOrder, data.order_id, with_for_update=True)
    if not order:
        raise HTTPException(status_code=404, detail="Order unavailable in this laboratory")
    previous = await session.scalar(select(DiagnosticReport).where(DiagnosticReport.order_id == order.id)
                                    .order_by(DiagnosticReport.version.desc()).limit(1))
    reason = (data.amendment_reason or "").strip()
    if previous:
        if data.supersedes != previous.id or len(reason)<3 or previous.content_sha256==data.report_pdf_hash:
            raise HTTPException(409,"Amendment requires the latest report, changed document and reason.")
    elif data.supersedes or reason or order.status == OrderStatus.COMPLETED:
        raise HTTPException(409,"Report history does not match the requested release.")
    if not await session.scalar(select(TestResult.id).where(TestResult.order_id == order.id).limit(1)):
        raise HTTPException(status_code=409, detail="Order has no results to certify")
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

    key = await session.scalar(select(PathologistSigningKey).where(
        PathologistSigningKey.user_id == current_user.id, PathologistSigningKey.laboratory_id == laboratory_id,
        PathologistSigningKey.status == "ACTIVE",
    ).with_for_update())
    if not key:
        raise HTTPException(status_code=403, detail="Enroll an active laboratory signing key first.")
    recipient = await get_order_recipient(session, order.id)
    if recipient != data.recipient_public_key:
        raise HTTPException(status_code=409, detail="Patient key changed. Encrypt the report again.")
    signed_payload = f"aarogen-report:v1:{laboratory_id}:{order.id}:{recipient}:{data.report_pdf_hash}"
    if previous:
        signed_payload += f":amends:{previous.id}:{hashlib.sha256(reason.encode()).hexdigest()}"
    if issuance:
        if (not session.info.get("clinical005") or not previous or str(previous.id) != issuance["source"]
                or previous.version+1 != issuance["number"] or str(key.id) != issuance["key"]):
            raise HTTPException(409, "Signing context changed")
        from app.booking.versioning import signing_message
        signed_payload = signing_message(laboratory_id, order.id, recipient, data.report_pdf_hash, issuance)
    if not verify_report_ed25519(signed_payload.encode(), data.signature_ed25519, bytes.fromhex(key.public_key_hex)):
        raise HTTPException(status_code=400, detail="Signature does not match your enrolled key.")
    report_id = uuid.UUID(issuance["id"]) if issuance else uuid.uuid4()
    report = DiagnosticReport(
        id=report_id, tenant_id=laboratory_id, order_id=order.id, version=previous.version + 1 if previous else 1,
        amendment_reason=reason or None, status=ReportStatus.AMENDED if previous else ReportStatus.FINAL,
        content_sha256=data.report_pdf_hash, signature_ed25519=data.signature_ed25519,
        signer_user_id=current_user.id, signed_at=datetime.now(timezone.utc), s3_storage_key=f"db:{report_id}",
        encrypted_payload={"ciphertext": data.ciphertext, "nonce": data.nonce,
                           "signer_public_key_hex": key.public_key_hex, "signed_payload": signed_payload,
                           **({"issuance": issuance} if issuance else {}),
                           **({"provenance": provenance} if provenance else {})},
    )
    session.add(report)
    await session.flush()
    session.add(ReportKeyCapsule(report_id=report_id, recipient_type="PATIENT", **data.key_capsule.model_dump()))

    await record_audit_event(session,"REPORT_AMENDED" if previous else "REPORT_RELEASED",user_id=current_user.id,
                             laboratory_id=laboratory_id,details={"report":str(report_id),"version":report.version})
    # 3. Mark parent order completed
    await session.execute(
        update(TestOrder)
        .where(TestOrder.id == data.order_id)
        .values(status=OrderStatus.COMPLETED)
    )
    await session.flush()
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
    enrolled = await persist_signing_key(laboratory_id, data, current_user, session)
    await session.commit()
    return enrolled


async def persist_signing_key(laboratory_id, data, current_user, session):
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
