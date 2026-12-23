from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID, uuid5
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    get_current_user,
    Permission,
    TenantContext,
    TenantSecurityDependency,
)
from app.core.database import get_db, set_tenant_context
from app.models.diagnostic import TestOrder, TestCatalog
from app.models.patient import GlobalPatient, LabPatientRecord
from app.api.v1.diagnostics import place_order
from app.api.v1.patients import new_lab_record
from app.schemas.patient import PatientCreate
from app.schemas.diagnostic import OrderCreate
from app.models.laboratory import Laboratory
from app.models.user import User
from app.services.audit import record_audit_event

router = APIRouter()
operator = Depends(TenantSecurityDependency(Permission.CREATE_ORDER))


async def _has_invoice_branch_col(db: AsyncSession) -> bool:
    return bool(
        await db.scalar(
            text(
                """
                SELECT EXISTS(
                    SELECT 1 FROM information_schema.columns
                    WHERE table_schema = 'public' AND table_name = 'lab_invoices' AND column_name = 'branch_id'
                )
                """
            )
        )
    )


class IssueInvoice(BaseModel):
    order_id: UUID
    discount: Decimal = Field(default=Decimal(0), ge=0, max_digits=12, decimal_places=2)
    tax: Decimal = Field(default=Decimal(0), ge=0, max_digits=12, decimal_places=2)


class ReceivePayment(BaseModel):
    request_id: UUID
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    mode: Literal["CASH", "CARD", "UPI", "BANK"]


invoice_query = """SELECT i.*, o.order_number, r.lab_mrn, l.name AS laboratory_name,
    i.subtotal-i.discount+i.tax AS total, coalesce(pay.paid,0) AS paid,
    CASE WHEN v.id IS NULL THEN i.subtotal-i.discount+i.tax-coalesce(pay.paid,0) ELSE 0 END AS due,
    v.reason AS cancellation_reason, coalesce(pay.receipts,'[]'::jsonb) AS receipts
    FROM lab_invoices i JOIN test_orders o ON o.id=i.order_id JOIN laboratories l ON l.id=i.tenant_id
    JOIN lab_patient_records r ON r.id=o.lab_patient_record_id
    LEFT JOIN lab_invoice_voids v ON v.id=i.id
    LEFT JOIN LATERAL (SELECT sum(p.amount) AS paid, jsonb_agg(jsonb_build_object('id',p.id,'mode',p.mode,
    'amount',p.amount,'created_at',p.created_at) ORDER BY p.created_at) AS receipts
    FROM lab_payments p WHERE p.invoice_id=i.id) pay ON true """


@router.get("/laboratories/{laboratory_id}/billing")
async def lab_billing(
    laboratory_id: UUID,
    ctx: TenantContext = operator,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from app.api.v1.finance import _resolve_authorized_branches

    allowed = await _resolve_authorized_branches(db, user_id=user.id, laboratory_id=laboratory_id)
    if allowed is not None:
        bills = (
            (await db.execute(text(invoice_query + " WHERE i.branch_id = ANY(:branches) ORDER BY i.created_at DESC"), {"branches": allowed}))
            .mappings()
            .all()
        )
    else:
        bills = (
            (await db.execute(text(invoice_query + " ORDER BY i.created_at DESC")))
            .mappings()
            .all()
        )
    orders = (
        (
            await db.execute(
                text(
                    """SELECT o.id,o.order_number,r.lab_mrn,o.booked_items FROM test_orders o
        JOIN lab_patient_records r ON r.id=o.lab_patient_record_id LEFT JOIN lab_invoices i ON i.order_id=o.id
        WHERE i.id IS NULL AND o.booked_items IS NOT NULL ORDER BY o.created_at DESC"""
                )
            )
        )
        .mappings()
        .all()
    )
    return {"invoices": bills, "unbilled": orders}


@router.post("/laboratories/{laboratory_id}/billing/invoices")
async def issue_invoice(
    laboratory_id: UUID,
    data: IssueInvoice,
    ctx: TenantContext = operator,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from app.api.v1.finance import _resolve_authorized_branches

    row = (
        await db.execute(
            select(TestOrder.id, TestOrder.booked_items)
            .where(TestOrder.id == data.order_id)
            .with_for_update()
        )
    ).first()
    if not row:
        raise HTTPException(404, "Order not found.")
    if not row.booked_items:
        raise HTTPException(409, "The order has no recorded booking prices.")

    branch_id = None
    has_booking = await db.scalar(text("SELECT to_regclass('booking_sandbox.bookings') IS NOT NULL"))
    if has_booking:
        branch_id = await db.scalar(
            text("SELECT booking_sandbox.order_branch_id(:lab, :order)"),
            {"lab": laboratory_id, "order": row.id},
        )
    allowed = await _resolve_authorized_branches(db, user_id=user.id, laboratory_id=laboratory_id)
    if allowed is not None:
        if branch_id is None and len(allowed) == 1:
            branch_id = allowed[0]
        if branch_id is None or branch_id not in allowed:
            raise HTTPException(403, "Explicit active branch assignment required to issue invoice")

    existing = (
        (
            await db.execute(
                text("SELECT id,discount,tax FROM lab_invoices WHERE order_id=:order"),
                {"order": row.id},
            )
        )
        .mappings()
        .first()
    )
    if existing:
        if existing["discount"] != data.discount or existing["tax"] != data.tax:
            raise HTTPException(
                409, "An invoice has already been issued with different adjustments."
            )
        return {"id": existing["id"]}
    subtotal = sum(Decimal(item["price"]) for item in row.booked_items)
    if data.discount > subtotal:
        raise HTTPException(422, "Discount exceeds the subtotal.")
    if await _has_invoice_branch_col(db):
        invoice = await db.scalar(
            text(
                """INSERT INTO lab_invoices(tenant_id,branch_id,order_id,items,subtotal,discount,tax)
            SELECT tenant_id,:branch_id,id,booked_items,:subtotal,:discount,:tax FROM test_orders WHERE id=:order RETURNING id"""
            ),
            {
                "order": row.id,
                "branch_id": branch_id,
                "subtotal": subtotal,
                "discount": data.discount,
                "tax": data.tax,
            },
        )
    else:
        invoice = await db.scalar(
            text(
                """INSERT INTO lab_invoices(tenant_id,order_id,items,subtotal,discount,tax)
            SELECT tenant_id,id,booked_items,:subtotal,:discount,:tax FROM test_orders WHERE id=:order RETURNING id"""
            ),
            {
                "order": row.id,
                "subtotal": subtotal,
                "discount": data.discount,
                "tax": data.tax,
            },
        )
    await record_audit_event(
        db,
        "INVOICE_ISSUED",
        user_id=user.id,
        laboratory_id=laboratory_id,
        details={"invoice": str(invoice)},
    )
    await db.commit()
    return {"id": invoice}


@router.post("/laboratories/{laboratory_id}/billing/invoices/{invoice_id}/payments")
async def record_payment(
    laboratory_id: UUID,
    invoice_id: UUID,
    data: ReceivePayment,
    ctx: TenantContext = operator,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Serialize on shared invoice advisory lock + order row (shared with online payment capture).
    await db.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:inv_key, 0))"),
        {"inv_key": str(invoice_id)},
    )
    if await _has_invoice_branch_col(db):
        order_row = (
            await db.execute(
                text(
                    """SELECT o.id, i.branch_id FROM test_orders o JOIN lab_invoices i ON i.order_id=o.id
            WHERE i.id=:invoice FOR UPDATE OF o"""
                ),
                {"invoice": invoice_id},
            )
        ).first()
    else:
        order_row = (
            await db.execute(
                text(
                    """SELECT o.id, NULL::uuid AS branch_id FROM test_orders o JOIN lab_invoices i ON i.order_id=o.id
            WHERE i.id=:invoice FOR UPDATE OF o"""
                ),
                {"invoice": invoice_id},
            )
        ).first()
    if not order_row:
        raise HTTPException(404, "Invoice not found.")
    from app.api.v1.finance import _resolve_authorized_branches

    allowed = await _resolve_authorized_branches(db, user_id=user.id, laboratory_id=laboratory_id)
    if allowed is not None and (order_row.branch_id is None or order_row.branch_id not in allowed):
        raise HTTPException(403, "Explicit active branch assignment required to record payment")
    args = {
        "invoice": invoice_id,
        "request": data.request_id,
        "lab": laboratory_id,
        "user": user.id,
        "mode": data.mode,
        "amount": data.amount,
    }
    prior = (
        await db.execute(
            text(
                "SELECT id,amount,mode FROM lab_payments WHERE invoice_id=:invoice AND request_id=:request"
            ),
            args,
        )
    ).first()
    if prior:
        if prior.amount != data.amount or prior.mode != data.mode:
            raise HTTPException(409, "Payment reference already used.")
        return {"id": prior.id}
    bill = (
        (await db.execute(text(invoice_query + "WHERE i.id=:invoice"), args))
        .mappings()
        .one()
    )
    if data.amount > bill["due"]:
        raise HTTPException(422, "Payment exceeds the outstanding amount.")
    receipt = await db.scalar(
        text(
            """INSERT INTO lab_payments(tenant_id,invoice_id,request_id,received_by,mode,amount)
        VALUES (:lab,:invoice,:request,:user,:mode,:amount) RETURNING id"""
        ),
        args,
    )
    from app.services.finance_gateway import to_minor_units
    from app.services.finance_service import JournalLine, post_balanced_journal

    amt_minor = to_minor_units(data.amount)
    if amt_minor > 0 and await db.scalar(text("SELECT to_regclass('public.finance_ledger_entries') IS NOT NULL")):
        await post_balanced_journal(
            db,
            tenant_id=laboratory_id,
            branch_id=order_row.branch_id,
            reference_type="MANUAL_PAYMENT",
            reference_id=receipt,
            created_by=user.id,
            lines=[
                JournalLine(
                    entry_type="PAYMENT_RECEIPT",
                    account_code=f"1000_COUNTER_{data.mode}",
                    debit_minor=amt_minor,
                    credit_minor=0,
                    description=f"Manual {data.mode} payment for invoice {invoice_id}",
                ),
                JournalLine(
                    entry_type="INVOICE_RECEIVABLE",
                    account_code="1200_ACCOUNTS_RECEIVABLE",
                    debit_minor=0,
                    credit_minor=amt_minor,
                    description=f"Invoice {invoice_id} counter settlement",
                ),
            ],
        )
    await record_audit_event(
        db,
        "PAYMENT_RECORDED",
        user_id=user.id,
        laboratory_id=laboratory_id,
        details={"receipt": str(receipt)},
    )
    await db.commit()
    return {"id": receipt}


@router.get("/patients/me/bills")
async def my_bills(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    if not user.global_patient_id:
        return []
    rows = []
    for lab_id in (
        await db.scalars(select(Laboratory.id).where(Laboratory.is_active.is_(True)))
    ).all():
        await set_tenant_context(db, lab_id)
        rows.extend(
            (
                await db.execute(
                    text(invoice_query + " WHERE r.global_patient_id=:patient"),
                    {"patient": user.global_patient_id},
                )
            )
            .mappings()
            .all()
        )
    return sorted(rows, key=lambda row: row["created_at"], reverse=True)


@router.get("/laboratories/{laboratory_id}/billing/collections")
async def collections(
    laboratory_id: UUID,
    day: date,
    ctx: TenantContext = operator,
    db: AsyncSession = Depends(get_db),
):
    return (
        (
            await db.execute(
                text(
                    """SELECT mode,count(*) AS receipts,sum(amount) AS collected FROM lab_payments
        WHERE (created_at AT TIME ZONE 'Asia/Kolkata')::date=:day GROUP BY mode ORDER BY mode"""
                ),
                {"day": day},
            )
        )
        .mappings()
        .all()
    )


class BookTests(BaseModel):
    request_id: UUID
    test_codes: list[str] = Field(min_length=1, max_length=100)


async def booking_lab(db, laboratory_id):
    if not await db.scalar(
        select(Laboratory.id).where(
            Laboratory.id == laboratory_id, Laboratory.is_active.is_(True)
        )
    ):
        raise HTTPException(404, "Laboratory not available.")
    await set_tenant_context(db, laboratory_id)


@router.get("/patients/me/booking/{laboratory_id}")
async def patient_catalog(
    laboratory_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await booking_lab(db, laboratory_id)
    return (
        (
            await db.execute(
                select(
                    TestCatalog.code,
                    TestCatalog.name,
                    TestCatalog.price,
                    TestCatalog.department,
                )
                .where(TestCatalog.is_active.is_(True))
                .order_by(TestCatalog.name)
            )
        )
        .mappings()
        .all()
    )


@router.post("/patients/me/booking/{laboratory_id}")
async def book_tests(
    laboratory_id: UUID,
    data: BookTests,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await booking_lab(db, laboratory_id)
    patient = await db.scalar(
        select(GlobalPatient)
        .where(GlobalPatient.id == user.global_patient_id)
        .with_for_update()
    )
    if not patient:
        raise HTTPException(
            409, "Open your digital health card to activate your patient identity."
        )
    order_id = uuid5(user.id, str(laboratory_id) + str(data.request_id))
    existing = (
        await db.execute(
            select(TestOrder.order_number, TestOrder.booked_items).where(
                TestOrder.id == order_id
            )
        )
    ).first()
    codes = list(dict.fromkeys(code.strip().upper() for code in data.test_codes))
    if existing:
        if [item["code"] for item in existing.booked_items] != codes:
            raise HTTPException(409, "Booking reference already used.")
        return {"order_number": existing.order_number}
    records = (
        await db.scalars(
            select(LabPatientRecord)
            .where(
                LabPatientRecord.global_patient_id == patient.id,
                LabPatientRecord.is_active.is_(True),
            )
            .limit(2)
        )
    ).all()
    if len(records) > 1:
        raise HTTPException(409, "Ask the laboratory to confirm your record.")
    record = (
        records[0]
        if records
        else new_lab_record(
            laboratory_id,
            PatientCreate(full_name=patient.full_name or user.full_name),
            patient,
        )
    )
    if not records:
        db.add(record)
        await db.flush()
    await record_audit_event(
        db,
        "PATIENT_TEST_BOOKED",
        user_id=user.id,
        laboratory_id=laboratory_id,
        details={"order": str(order_id)},
    )
    order = await place_order(
        db,
        laboratory_id,
        OrderCreate(lab_patient_record_id=record.id, test_codes=codes),
        order_id,
    )
    return {"order_number": order.order_number}


@router.get("/laboratories/{laboratory_id}/released-reports")
async def report_index(
    laboratory_id: UUID,
    q: str = Query("", max_length=100),
    since: date | None = None,
    until: date | None = None,
    page: int = Query(1, ge=1),
    ctx: TenantContext = Depends(TenantSecurityDependency(Permission.SIGN_REPORT)),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if since and until and since > until:
        raise HTTPException(422, "The end date precedes the start date.")
    filters = []
    args = {"skip": (page - 1) * 50}
    if q.strip():
        filters.append(
            "position(lower(:q) in lower(concat_ws(' ',d.id::text,o.order_number,g.full_name,r.lab_mrn,u.full_name)))>0"
        )
        args["q"] = q.strip()
    for field, operator, value in (("since", ">=", since), ("until", "<=", until)):
        if value:
            filters.append(
                f"(d.signed_at AT TIME ZONE 'Asia/Kolkata')::date {operator} :{field}"
            )
            args[field] = value
    statement = """SELECT d.id,d.order_id,o.order_number, g.full_name AS patient,r.lab_mrn,
        i.created_at AS bill_date,u.full_name AS pathologist,d.signed_at,d.version,d.status,d.amendment_reason
        FROM diagnostic_reports d JOIN test_orders o ON o.id=d.order_id JOIN lab_patient_records r ON r.id=o.lab_patient_record_id
        LEFT JOIN global_patients g ON g.id=r.global_patient_id JOIN users u ON u.id=d.signer_user_id
        LEFT JOIN lab_invoices i ON i.order_id=o.id"""
    where = " WHERE " + " AND ".join(filters) if filters else ""
    rows = (
        (
            await db.execute(
                text(
                    statement
                    + where
                    + " ORDER BY d.signed_at DESC,d.id LIMIT 50 OFFSET :skip"
                ),
                args,
            )
        )
        .mappings()
        .all()
    )
    await record_audit_event(
        db, "LAB_REPORT_INDEX_VIEWED", user_id=user.id, laboratory_id=laboratory_id
    )
    await db.commit()
    return rows


class Expense(BaseModel):
    request_id: UUID
    description: str = Field(min_length=2, max_length=180)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    spent_on: date


@router.post("/laboratories/{laboratory_id}/billing/expenses")
async def add_expense(
    laboratory_id: UUID,
    data: Expense,
    ctx: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_INVENTORY)),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    args = {**data.model_dump(), "lab": laboratory_id, "user": user.id}
    saved = await db.scalar(
        text(
            """INSERT INTO lab_expenses(id,tenant_id,description,amount,spent_on,recorded_by)
        VALUES (:request_id,:lab,:description,:amount,:spent_on,:user) ON CONFLICT (id) DO NOTHING RETURNING id"""
        ),
        args,
    )
    if not saved:
        old = (
            (
                await db.execute(
                    text(
                        "SELECT description,amount,spent_on FROM lab_expenses WHERE id=:request_id"
                    ),
                    args,
                )
            )
            .mappings()
            .first()
        )
        if not old or any(old[k] != args[k] for k in old):
            raise HTTPException(409, "Expense reference already used.")
    else:
        await record_audit_event(
            db,
            "EXPENSE_RECORDED",
            user_id=user.id,
            laboratory_id=laboratory_id,
            details={"expense": str(saved)},
        )
        await db.commit()
    return {"id": data.request_id}


@router.get("/laboratories/{laboratory_id}/billing/expenses")
async def day_expenses(
    laboratory_id: UUID,
    day: date,
    ctx: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_INVENTORY)),
    db: AsyncSession = Depends(get_db),
):
    return (
        (
            await db.execute(
                text(
                    "SELECT id,description,amount FROM lab_expenses WHERE spent_on=:day ORDER BY created_at DESC"
                ),
                {"day": day},
            )
        )
        .mappings()
        .all()
    )


@router.get("/laboratories/{laboratory_id}/critical-alerts")
async def critical_alerts(
    laboratory_id: UUID,
    ctx: TenantContext = Depends(TenantSecurityDependency(Permission.REVIEW_RESULT)),
    db: AsyncSession = Depends(get_db),
):
    return (
        (
            await db.execute(
                text("""SELECT a.id,a.created_at,a.details->>'order' AS order_number,
        a.details->>'parameter' AS parameter,EXISTS(SELECT 1 FROM audit_events ack WHERE ack.laboratory_id=a.laboratory_id
        AND ack.event_type='CRITICAL_ALERT_ACK' AND ack.details->>'alert'=a.id::text) AS acknowledged
        FROM audit_events a WHERE a.laboratory_id=:lab AND a.event_type='CRITICAL_VALUE_ALERT'
        ORDER BY a.created_at DESC LIMIT 200"""),
                {"lab": laboratory_id},
            )
        )
        .mappings()
        .all()
    )


@router.post("/laboratories/{laboratory_id}/critical-alerts/{alert_id}/acknowledge")
async def acknowledge_alert(
    laboratory_id: UUID,
    alert_id: UUID,
    ctx: TenantContext = Depends(TenantSecurityDependency(Permission.REVIEW_RESULT)),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Serialize acknowledgements without changing the original audit event.
    await db.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:key,0))"),
        {"key": str(alert_id)},
    )
    alert = await db.scalar(
        text(
            "SELECT id FROM audit_events WHERE id=:id AND laboratory_id=:lab AND event_type='CRITICAL_VALUE_ALERT'"
        ),
        {"id": alert_id, "lab": laboratory_id},
    )
    if not alert:
        raise HTTPException(404, "Alert not found.")
    if not await db.scalar(
        text(
            "SELECT id FROM audit_events WHERE laboratory_id=:lab AND event_type='CRITICAL_ALERT_ACK' AND details->>'alert'=:key LIMIT 1"
        ),
        {"lab": laboratory_id, "key": str(alert_id)},
    ):
        await record_audit_event(
            db,
            "CRITICAL_ALERT_ACK",
            user_id=user.id,
            laboratory_id=laboratory_id,
            details={"alert": str(alert_id)},
        )
        await db.commit()
    return {"acknowledged": True}


@router.get("/laboratories/{laboratory_id}/operations")
async def lab_operations(
    laboratory_id: UUID,
    day: date,
    page: int = Query(1, ge=1),
    ctx: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_STAFF)),
    db: AsyncSession = Depends(get_db),
):
    lab = await db.get(Laboratory, laboratory_id)
    args = {"lab": laboratory_id, "day": day, "skip": (page - 1) * 50}
    audit = (
        (
            await db.execute(
                text(
                    """SELECT a.id,a.created_at,a.event_type,u.full_name AS actor FROM audit_events a
        LEFT JOIN users u ON u.id=a.user_id WHERE a.laboratory_id=:lab AND (a.created_at AT TIME ZONE 'Asia/Kolkata')::date=:day
        ORDER BY a.created_at DESC LIMIT 50 OFFSET :skip"""
                ),
                args,
            )
        )
        .mappings()
        .all()
    )
    tests = (
        (
            await db.execute(
                text(
                    """SELECT parameter_code,count(*) AS count FROM test_results
        WHERE (created_at AT TIME ZONE 'Asia/Kolkata')::date=:day GROUP BY parameter_code ORDER BY parameter_code"""
                ),
                args,
            )
        )
        .mappings()
        .all()
    )
    totals = (
        (
            await db.execute(
                text(
                    """SELECT count(*) AS invoices,coalesce(sum(subtotal-discount+tax),0) AS billed,
        coalesce(sum(discount),0) AS discounts,coalesce(sum(tax),0) AS tax FROM lab_invoices
        WHERE id NOT IN (SELECT id FROM lab_invoice_voids) AND (created_at AT TIME ZONE 'Asia/Kolkata')::date=:day"""
                ),
                args,
            )
        )
        .mappings()
        .one()
    )
    return {
        "name": lab.name,
        "code": lab.code,
        "license": lab.license_number,
        "audit": audit,
        "tests": tests,
        "billing": totals,
    }


class CancelInvoice(BaseModel):
    reason: str = Field(min_length=3, max_length=240)


@router.post("/laboratories/{laboratory_id}/billing/invoices/{invoice_id}/cancel")
async def cancel_invoice(
    laboratory_id: UUID,
    invoice_id: UUID,
    data: CancelInvoice,
    ctx: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_ORDER)),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    args = {
        "id": invoice_id,
        "lab": laboratory_id,
        "reason": data.reason.strip(),
        "user": user.id,
    }
    if len(args["reason"]) < 3:
        raise HTTPException(422, "Provide a cancellation reason.")
    await db.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:inv_key, 0))"),
        {"inv_key": str(invoice_id)},
    )
    if await _has_invoice_branch_col(db):
        inv_row = (
            await db.execute(
                text(
                    "SELECT o.id, i.branch_id FROM test_orders o JOIN lab_invoices i ON i.order_id=o.id WHERE i.id=:id FOR UPDATE OF o"
                ),
                args,
            )
        ).first()
    else:
        inv_row = (
            await db.execute(
                text(
                    "SELECT o.id, NULL::uuid AS branch_id FROM test_orders o JOIN lab_invoices i ON i.order_id=o.id WHERE i.id=:id FOR UPDATE OF o"
                ),
                args,
            )
        ).first()
    if not inv_row:
        raise HTTPException(404, "Invoice not found.")
    from app.api.v1.finance import _resolve_authorized_branches

    allowed = await _resolve_authorized_branches(db, user_id=user.id, laboratory_id=laboratory_id)
    if allowed is not None and (inv_row.branch_id is None or inv_row.branch_id not in allowed):
        raise HTTPException(403, "Explicit active branch assignment required to cancel invoice")
    if await db.scalar(
        text("SELECT id FROM lab_payments WHERE invoice_id=:id LIMIT 1"), args
    ):
        raise HTTPException(409, "Paid invoices require an accounting adjustment.")
    saved = await db.scalar(
        text(
            "INSERT INTO lab_invoice_voids(id,tenant_id,reason,cancelled_by) VALUES(:id,:lab,:reason,:user) ON CONFLICT(id) DO NOTHING RETURNING id"
        ),
        args,
    )
    if saved:
        await record_audit_event(
            db,
            "INVOICE_CANCELLED",
            user_id=user.id,
            laboratory_id=laboratory_id,
            details={"invoice": str(invoice_id)},
        )
        await db.commit()
    return {"cancelled": True}
