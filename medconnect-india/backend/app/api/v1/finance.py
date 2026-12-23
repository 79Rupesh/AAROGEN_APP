"""FINANCE-001: Payment Orders, Durable Webhooks, Controlled Refunds, Ledger, Reconciliation & Receipts."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import hashlib
import json
import time
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    Permission,
    TenantContext,
    TenantSecurityDependency,
    get_current_user,
)
from app.api.doctor_access import assurance
from app.core.config import settings
from app.core.database import get_db, set_tenant_context
from app.models.laboratory import Laboratory
from app.models.user import User
from app.services.audit import record_audit_event
from app.services.finance_gateway import (
    SyntheticPaymentGateway,
    from_minor_units,
    get_synthetic_webhook_secret,
    to_minor_units,
)
from app.services.finance_service import (
    JournalLine,
    execute_refund_approval,
    post_balanced_journal,
    record_captured_payment,
)

router = APIRouter()


def _require_isolated_testing() -> None:
    if settings.ENVIRONMENT != "testing":
        raise HTTPException(404, "Synthetic payment route is disabled outside isolated testing")


def _canonical_sha256(payload: dict) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


async def _resolve_authorized_branches(
    db: AsyncSession,
    *,
    user_id: UUID,
    laboratory_id: UUID,
    requested_branch_id: UUID | None = None,
) -> list[UUID] | None:
    """
    Returns None for lab-wide OWNER/LAB_ADMIN (all branches + NULL historical),
    or a list of active assigned branch UUIDs for branch-scoped roles.
    """
    has_branch_schema = await db.scalar(
        text("SELECT to_regclass('branch_sandbox.branch_memberships') IS NOT NULL")
    )
    if not has_branch_schema:
        return None

    has_lab_branches = await db.scalar(
        text("SELECT 1 FROM branch_sandbox.laboratory_branches WHERE laboratory_id = :lab LIMIT 1"),
        {"lab": laboratory_id},
    )
    role = await db.scalar(
        text(
            """
            SELECT role FROM laboratory_memberships
            WHERE laboratory_id = :lab AND user_id = :uid AND is_active = true
            LIMIT 1
            """
        ),
        {"lab": laboratory_id, "uid": user_id},
    )
    is_branch_scoped = await db.scalar(
        text(
            """
            SELECT 1 FROM branch_sandbox.branch_memberships
            WHERE laboratory_id = :lab AND user_id = :uid
            LIMIT 1
            """
        ),
        {"lab": laboratory_id, "uid": user_id},
    )
    if role in {"OWNER", "LAB_ADMIN"} and not is_branch_scoped:
        if requested_branch_id is not None:
            branch_exists = await db.scalar(
                text("SELECT 1 FROM branch_sandbox.laboratory_branches WHERE id = :br AND laboratory_id = :lab"),
                {"br": requested_branch_id, "lab": laboratory_id},
            )
            if not branch_exists:
                raise HTTPException(403, "Branch does not belong to this laboratory")
            return [requested_branch_id]
        return None

    active_rows = (
        await db.scalars(
            text(
                """
                SELECT branch_id
                FROM branch_sandbox.branch_memberships
                WHERE laboratory_id = :lab AND user_id = :uid
                  AND status = 'ACTIVE' AND revoked_at IS NULL
                  AND starts_at <= now()
                  AND branch_id IN (SELECT id FROM branch_sandbox.laboratory_branches
                                    WHERE laboratory_id = :lab AND status = 'ACTIVE')
                  AND (ends_at IS NULL OR ends_at > now())
                """
            ),
            {"lab": laboratory_id, "uid": user_id},
        )
    ).all()
    if requested_branch_id is not None:
        if requested_branch_id not in active_rows:
            raise HTTPException(403, "Explicit active branch assignment required for financial access")
        return [requested_branch_id]
    if has_lab_branches and not active_rows:
        raise HTTPException(403, "Explicit active branch assignment required for financial access")
    return list(active_rows) if has_lab_branches else None


async def _enforce_branch_scope(
    db: AsyncSession,
    *,
    user_id: UUID,
    laboratory_id: UUID,
    branch_id: UUID | None,
) -> None:
    allowed = await _resolve_authorized_branches(
        db, user_id=user_id, laboratory_id=laboratory_id, requested_branch_id=branch_id
    )
    if allowed is not None and branch_id is None:
        # Branch-scoped users cannot access unknown/null-branch historical records
        raise HTTPException(403, "Branch-scoped user cannot access unattributed historical records")
    if allowed is not None and branch_id not in allowed:
        raise HTTPException(403, "Explicit active branch assignment required for financial access")


_gateway = SyntheticPaymentGateway()


class CreatePaymentOrderRequest(BaseModel):
    idempotency_key: str = Field(min_length=8, max_length=96)
    laboratory_id: UUID


class VerifyPaymentOrderRequest(BaseModel):
    simulated_outcome: Literal["PENDING", "AUTHORIZED", "CAPTURED", "FAILED", "EXPIRED"] = "CAPTURED"


class CreateRefundRequest(BaseModel):
    idempotency_key: str = Field(min_length=8, max_length=96)
    payment_order_id: UUID
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    reason: str = Field(min_length=5, max_length=240)


class ReviewRefundRequest(BaseModel):
    action: Literal["UNDER_REVIEW", "REJECTED"]
    decision_note: str = Field(min_length=3, max_length=240)


class ApproveRefundRequest(BaseModel):
    decision_note: str = Field(min_length=3, max_length=240)


class SettlementLineImport(BaseModel):
    provider_tx_ref: str = Field(min_length=4, max_length=128)
    settled_amount: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    fee_amount: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=12, decimal_places=2)


class ImportSettlementRequest(BaseModel):
    provider: Literal["synthetic"] = "synthetic"
    batch_ref: str = Field(min_length=4, max_length=96)
    settlement_date: date
    items: list[SettlementLineImport] = Field(min_length=1, max_length=500)


class ResolveDiscrepancyRequest(BaseModel):
    resolution_note: str = Field(min_length=5, max_length=240)


async def _load_authorized_invoice(
    db: AsyncSession,
    *,
    invoice_id: UUID,
    laboratory_id: UUID,
    user: User,
    require_patient_owner: bool = False,
) -> dict:
    lab_ok = await db.scalar(
        select(Laboratory.id).where(Laboratory.id == laboratory_id, Laboratory.is_active.is_(True))
    )
    if not lab_ok:
        raise HTTPException(404, "Laboratory not found")
    await set_tenant_context(db, laboratory_id)

    row = (
        (
            await db.execute(
                text(
                    """
                    SELECT i.id, i.tenant_id, i.branch_id, i.order_id, i.subtotal, i.discount, i.tax,
                           (i.subtotal - i.discount + i.tax) AS total,
                           coalesce((SELECT sum(p.amount) FROM lab_payments p WHERE p.invoice_id = i.id), 0) AS paid,
                           r.global_patient_id, o.order_number, l.name AS laboratory_name,
                           (v.id IS NOT NULL) AS is_voided
                    FROM lab_invoices i
                    JOIN test_orders o ON o.id = i.order_id
                    JOIN lab_patient_records r ON r.id = o.lab_patient_record_id
                    JOIN laboratories l ON l.id = i.tenant_id
                    LEFT JOIN lab_invoice_voids v ON v.id = i.id
                    WHERE i.id = :inv
                    """
                ),
                {"inv": invoice_id},
            )
        )
        .mappings()
        .first()
    )
    if not row:
        raise HTTPException(404, "Invoice not found")
    if require_patient_owner and (not user.global_patient_id or row["global_patient_id"] != user.global_patient_id):
        raise HTTPException(403, "Patient ownership verification failed")
    return dict(row)


@router.post("/invoices/{invoice_id}/payment-orders")
async def create_payment_order(
    invoice_id: UUID,
    data: CreatePaymentOrderRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _require_isolated_testing()
    # Use the latest committed balance after pending manual payment/void writers.
    await db.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:inv_key, 0))"),
        {"inv_key": str(invoice_id)},
    )

    inv = await _load_authorized_invoice(
        db,
        invoice_id=invoice_id,
        laboratory_id=data.laboratory_id,
        user=user,
        require_patient_owner=True,
    )

    due_minor = to_minor_units(inv["total"]) - to_minor_units(inv["paid"])
    existing = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, invoice_id, created_by, amount_minor, currency, provider, provider_order_ref, status, request_sha256
                    FROM finance_payment_orders
                    WHERE tenant_id = :lab AND idempotency_key = :ikey
                    """
                ),
                {"lab": data.laboratory_id, "ikey": data.idempotency_key},
            )
        )
        .mappings()
        .first()
    )
    if existing:
        if existing["invoice_id"] != invoice_id or existing["created_by"] != user.id:
            raise HTTPException(409, "Idempotency key already bound to another invoice or actor")
        if due_minor > 0 and existing["amount_minor"] != due_minor:
            raise HTTPException(409, "Idempotency key already bound to another amount")
        return {
            "id": existing["id"],
            "amount": str(from_minor_units(existing["amount_minor"])),
            "amount_minor": existing["amount_minor"],
            "currency": existing["currency"],
            "provider": existing["provider"],
            "provider_order_ref": existing["provider_order_ref"],
            "status": existing["status"],
        }

    if inv["is_voided"]:
        raise HTTPException(409, "Cannot create payment order for cancelled invoice")
    if due_minor <= 0:
        raise HTTPException(409, "Invoice has no outstanding balance")

    req_sha = _canonical_sha256({
        "op": "create_payment_order",
        "tenant_id": str(data.laboratory_id),
        "invoice_id": str(invoice_id),
        "actor_id": str(user.id),
        "amount_minor": due_minor,
    })

    order_id = uuid4()
    gw = _gateway.create_order(internal_order_id=order_id, amount_minor=due_minor, currency="INR")
    await db.execute(
        text(
            """
            INSERT INTO finance_payment_orders (
                id, tenant_id, branch_id, invoice_id, global_patient_id, idempotency_key,
                request_sha256, amount_minor, currency, provider, provider_order_ref, status, created_by
            ) VALUES (
                :id, :lab, :br, :inv, :pat, :ikey,
                :rsha, :amt, 'INR', :prov, :pref, :status, :uid
            )
            """
        ),
        {
            "id": order_id,
            "lab": data.laboratory_id,
            "br": inv["branch_id"],
            "inv": invoice_id,
            "pat": inv["global_patient_id"],
            "ikey": data.idempotency_key,
            "rsha": req_sha,
            "amt": due_minor,
            "prov": gw.provider,
            "pref": gw.provider_order_ref,
            "status": gw.status,
            "uid": user.id,
        },
    )
    await record_audit_event(
        db,
        "PAYMENT_ORDER_CREATED",
        user_id=user.id,
        laboratory_id=data.laboratory_id,
        details={"payment_order": str(order_id), "invoice": str(invoice_id), "amount_minor": due_minor},
    )
    await db.commit()
    return {
        "id": order_id,
        "amount": str(from_minor_units(due_minor)),
        "amount_minor": due_minor,
        "currency": "INR",
        "provider": gw.provider,
        "provider_order_ref": gw.provider_order_ref,
        "checkout_url": gw.checkout_url,
        "status": gw.status,
    }


@router.post("/payment-orders/{order_id}/verify")
async def verify_payment_order(
    order_id: UUID,
    laboratory_id: UUID,
    data: VerifyPaymentOrderRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _require_isolated_testing()
    await set_tenant_context(db, laboratory_id)
    order = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, tenant_id, invoice_id, global_patient_id, amount_minor,
                           currency, provider_order_ref, status
                    FROM finance_payment_orders
                    WHERE id = :oid
                    """
                ),
                {"oid": order_id},
            )
        )
        .mappings()
        .first()
    )
    if not order:
        raise HTTPException(404, "Payment order not found")
    if not user.global_patient_id or order["global_patient_id"] != user.global_patient_id:
        raise HTTPException(403, "Unauthorized payment verification")

    gw_res = _gateway.verify_payment(
        provider_order_ref=order["provider_order_ref"],
        amount_minor=order["amount_minor"],
        outcome=data.simulated_outcome,
    )
    if gw_res.amount_minor != order["amount_minor"] or gw_res.currency != order["currency"]:
        raise HTTPException(409, "Verified amount or currency mismatch")

    if gw_res.status == "CAPTURED":
        result = await record_captured_payment(
            db,
            tenant_id=laboratory_id,
            payment_order_id=order_id,
            provider_tx_ref=gw_res.provider_tx_ref or f"syn_tx_{order_id.hex[:12]}",
            actor_id=user.id,
        )
        await record_audit_event(
            db,
            "PAYMENT_VERIFIED_CAPTURED",
            user_id=user.id,
            laboratory_id=laboratory_id,
            details={"payment_order": str(order_id)},
        )
        await db.commit()
        return result

    updated = await db.execute(
        text(
            """
            UPDATE finance_payment_orders
            SET status = :status, provider_tx_ref = coalesce(:tx, provider_tx_ref), updated_at = now()
            WHERE id = :oid AND status IN ('CREATED', 'PENDING', 'AUTHORIZED')
            """
        ),
        {"status": gw_res.status, "tx": gw_res.provider_tx_ref, "oid": order_id},
    )
    if updated.rowcount != 1:
        raise HTTPException(409, "Payment already finalized. Reload payment history.")
    await db.commit()
    return {"payment_order_id": order_id, "status": gw_res.status}


@router.post("/webhooks/synthetic")
async def synthetic_payment_webhook(
    request: Request,
    x_webhook_timestamp: str = Header(..., alias="X-Webhook-Timestamp"),
    x_webhook_signature: str = Header(..., alias="X-Webhook-Signature"),
    db: AsyncSession = Depends(get_db),
):
    _require_isolated_testing()
    raw_body = await request.body()
    if len(raw_body) > 16384:
        raise HTTPException(413, "Webhook payload too large")
    try:
        ts = int(x_webhook_timestamp)
    except ValueError:
        raise HTTPException(401, "Invalid webhook timestamp") from None

    if abs(int(time.time()) - ts) > 120:
        raise HTTPException(401, "Expired webhook timestamp")

    secret_bytes = get_synthetic_webhook_secret()
    if not _gateway.verify_webhook_signature(raw_body, ts, x_webhook_signature, secret_bytes):
        raise HTTPException(401, "Invalid webhook signature")

    try:
        payload = json.loads(raw_body.decode("utf-8"))
        laboratory_id = UUID(str(payload["laboratory_id"]))
        event_id = str(payload["event_id"])
        provider_order_ref = str(payload["provider_order_ref"])
        provider_tx_ref = str(payload["provider_tx_ref"])
        event_type = str(payload["event_type"])
        amount_minor = int(payload["amount_minor"])
        currency = str(payload.get("currency", "INR"))
    except (KeyError, ValueError, TypeError):
        raise HTTPException(422, "Malformed webhook payload") from None

    if event_type not in {"PAYMENT_CAPTURED", "PAYMENT_FAILED"} or currency != "INR" or amount_minor <= 0:
        raise HTTPException(422, "Unsupported webhook event")

    await set_tenant_context(db, laboratory_id)
    payload_sha = hashlib.sha256(raw_body).hexdigest()
    dup = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, payload_sha256
                    FROM finance_payment_events
                    WHERE provider = 'synthetic' AND provider_event_id = :eid
                    """
                ),
                {"eid": event_id},
            )
        )
        .mappings()
        .first()
    )
    if dup:
        if dup["payload_sha256"] != payload_sha:
            raise HTTPException(409, "Conflicting duplicate webhook event payload")
        return {"accepted": True, "duplicate": True}

    order = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, amount_minor, currency, created_by
                    FROM finance_payment_orders
                    WHERE provider = 'synthetic' AND provider_order_ref = :pref
                    """
                ),
                {"pref": provider_order_ref},
            )
        )
        .mappings()
        .first()
    )
    if not order:
        raise HTTPException(404, "Payment order not found")
    if order["amount_minor"] != amount_minor or order["currency"] != currency:
        raise HTTPException(409, "Webhook amount/currency mismatch")
    # Claim the signed event in the very same transaction as its effects.
    # The initial replay read can miss another uncommitted transaction.
    claimed = await db.scalar(
        text("""
            INSERT INTO finance_payment_events (
                tenant_id, payment_order_id, provider, provider_event_id, event_type,
                provider_tx_ref, amount_minor, currency, signature_verified, payload_sha256
            ) VALUES (
                :lab, :oid, 'synthetic', :eid, :kind, :tx, :amt, 'INR', true, :sha
            ) ON CONFLICT (provider, provider_event_id) DO NOTHING RETURNING id
        """),
        {"lab": laboratory_id, "oid": order["id"], "eid": event_id, "kind": event_type,
         "tx": provider_tx_ref, "amt": amount_minor, "sha": payload_sha},
    )
    if claimed is None:
        existing = await db.scalar(
            text("""SELECT payload_sha256 FROM finance_payment_events
                WHERE tenant_id=:lab AND payment_order_id=:oid
                AND provider='synthetic' AND provider_event_id=:eid"""),
            {"lab": laboratory_id, "oid": order["id"], "eid": event_id},
        )
        if existing != payload_sha:
            raise HTTPException(409, "Conflicting duplicate webhook event payload")
        return {"accepted": True, "duplicate": True}

    if event_type == "PAYMENT_CAPTURED":
        cap_res = await record_captured_payment(
            db,
            tenant_id=laboratory_id,
            payment_order_id=order["id"],
            provider_tx_ref=provider_tx_ref,
            actor_id=order["created_by"],
            allow_reconciliation_exception=True,
        )
        # Record durable callback nonce if padded nonce length >= 12
        from app.services.provider_callbacks import ProviderCallbackPayload, verify_and_record_durable_callback

        nonce_val = event_id if len(event_id) >= 12 else f"evt-{event_id}"
        cb_status = "PROVIDER_ACCEPTED" if cap_res.get("status") == "CAPTURED" else "FAILED"
        cb_canonical = f"{ts}.{nonce_val}.synthetic_pay.{cb_status}".encode("utf-8")
        import hmac as _hmac

        cb_sig = _hmac.new(secret_bytes, cb_canonical, hashlib.sha256).hexdigest()
        await verify_and_record_durable_callback(
            db,
            ProviderCallbackPayload(
                provider_id="synthetic_pay",
                status=cb_status,
                epoch=ts,
                nonce=nonce_val[:64],
                signature=cb_sig,
            ),
            secret_bytes,
            now_epoch=ts,
        )
    else:
        await db.execute(
            text(
                """
                UPDATE finance_payment_orders
                SET status = 'FAILED', updated_at = now()
                WHERE id = :oid AND status IN ('CREATED', 'PENDING', 'AUTHORIZED')
                """
            ),
            {"oid": order["id"]},
        )

    await db.commit()
    return {"accepted": True, "duplicate": False}


@router.get("/patients/me/payment-orders")
async def list_my_payment_orders(
    invoice_id: UUID | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not user.global_patient_id:
        return []
    rows = []
    for lab_id in (await db.scalars(select(Laboratory.id).where(Laboratory.is_active.is_(True)))).all():
        await set_tenant_context(db, lab_id)
        sql = """
            SELECT po.id, po.tenant_id, po.branch_id, po.invoice_id, po.amount_minor, po.currency,
                   po.provider, po.provider_order_ref, po.provider_tx_ref, po.status, po.created_at,
                   o.order_number, l.name AS laboratory_name
            FROM finance_payment_orders po
            JOIN lab_invoices i ON i.id = po.invoice_id
            JOIN test_orders o ON o.id = i.order_id
            JOIN laboratories l ON l.id = po.tenant_id
            WHERE po.global_patient_id = :pat
        """
        params: dict = {"pat": user.global_patient_id}
        if invoice_id is not None:
            sql += " AND po.invoice_id = :inv"
            params["inv"] = invoice_id
        sql += " ORDER BY po.created_at DESC LIMIT 100"
        for r in (await db.execute(text(sql), params)).mappings().all():
            item = dict(r)
            item["amount"] = str(from_minor_units(int(r["amount_minor"])))
            rows.append(item)
    return sorted(rows, key=lambda r: r["created_at"], reverse=True)


@router.get("/patients/me/refunds")
async def list_my_refunds(
    invoice_id: UUID | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not user.global_patient_id:
        return []
    rows = []
    for lab_id in (await db.scalars(select(Laboratory.id).where(Laboratory.is_active.is_(True)))).all():
        await set_tenant_context(db, lab_id)
        sql = """
            SELECT rr.id, rr.tenant_id, rr.branch_id, rr.invoice_id, rr.payment_order_id,
                   rr.amount_minor, rr.currency, rr.reason, rr.status, rr.decision_note,
                   rr.provider_refund_ref, rr.created_at, rr.updated_at,
                   o.order_number, l.name AS laboratory_name
            FROM finance_refund_requests rr
            JOIN lab_invoices i ON i.id = rr.invoice_id
            JOIN test_orders o ON o.id = i.order_id
            JOIN laboratories l ON l.id = rr.tenant_id
            JOIN lab_patient_records lpr ON lpr.id = o.lab_patient_record_id
            WHERE lpr.global_patient_id = :pat
        """
        params: dict = {"pat": user.global_patient_id}
        if invoice_id is not None:
            sql += " AND rr.invoice_id = :inv"
            params["inv"] = invoice_id
        sql += " ORDER BY rr.created_at DESC LIMIT 100"
        for r in (await db.execute(text(sql), params)).mappings().all():
            item = dict(r)
            item["amount"] = str(from_minor_units(int(r["amount_minor"])))
            rows.append(item)
    return sorted(rows, key=lambda r: r["created_at"], reverse=True)


@router.post("/patients/me/invoices/{invoice_id}/refunds")
async def request_patient_refund(
    invoice_id: UUID,
    laboratory_id: UUID,
    data: CreateRefundRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    inv = await _load_authorized_invoice(
        db,
        invoice_id=invoice_id,
        laboratory_id=laboratory_id,
        user=user,
        require_patient_owner=True,
    )
    return await _create_refund_request_internal(
        db=db,
        laboratory_id=laboratory_id,
        branch_id=inv["branch_id"],
        invoice_id=invoice_id,
        data=data,
        actor_id=user.id,
    )


async def _create_refund_request_internal(
    *,
    db: AsyncSession,
    laboratory_id: UUID,
    branch_id: UUID | None,
    invoice_id: UUID,
    data: CreateRefundRequest,
    actor_id: UUID,
) -> dict:
    amount_minor = to_minor_units(data.amount)
    req_sha = _canonical_sha256({
        "op": "request_refund",
        "tenant_id": str(laboratory_id),
        "invoice_id": str(invoice_id),
        "payment_order_id": str(data.payment_order_id),
        "actor_id": str(actor_id),
        "amount_minor": amount_minor,
        "reason": data.reason.strip(),
    })
    await db.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:inv_key, 0))"),
        {"inv_key": str(invoice_id)},
    )
    existing = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, invoice_id, payment_order_id, requested_by, amount_minor, status, request_sha256
                    FROM finance_refund_requests
                    WHERE tenant_id = :lab AND idempotency_key = :ikey
                    """
                ),
                {"lab": laboratory_id, "ikey": data.idempotency_key},
            )
        )
        .mappings()
        .first()
    )
    if existing:
        if (
            existing["invoice_id"] != invoice_id
            or existing["payment_order_id"] != data.payment_order_id
            or existing["requested_by"] != actor_id
            or existing["amount_minor"] != amount_minor
            or (existing["request_sha256"] and existing["request_sha256"] != req_sha)
        ):
            raise HTTPException(409, "Refund idempotency key mismatch")
        return {"id": existing["id"], "status": existing["status"]}

    order = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, branch_id, amount_minor, status
                    FROM finance_payment_orders
                    WHERE id = :oid AND invoice_id = :inv
                    """
                ),
                {"oid": data.payment_order_id, "inv": invoice_id},
            )
        )
        .mappings()
        .first()
    )
    if not order or order["status"] not in {"CAPTURED", "PARTIALLY_REFUNDED"}:
        raise HTTPException(409, "No captured payment order eligible for refund")

    committed_or_pending = await db.scalar(
        text(
            """
            SELECT coalesce(sum(amount_minor), 0)
            FROM finance_refund_requests
            WHERE payment_order_id = :oid AND status IN ('REQUESTED', 'UNDER_REVIEW', 'APPROVED', 'PROCESSING', 'COMPLETED')
            """
        ),
        {"oid": order["id"]},
    ) or 0
    if int(committed_or_pending) + amount_minor > int(order["amount_minor"]):
        raise HTTPException(422, "Requested refund exceeds refundable captured amount")

    refund_id = uuid4()
    await db.execute(
        text(
            """
            INSERT INTO finance_refund_requests (
                id, tenant_id, branch_id, invoice_id, payment_order_id, idempotency_key,
                request_sha256, amount_minor, currency, reason, status, requested_by
            ) VALUES (
                :id, :lab, :br, :inv, :oid, :ikey,
                :rsha, :amt, 'INR', :reason, 'REQUESTED', :uid
            )
            """
        ),
        {
            "id": refund_id,
            "lab": laboratory_id,
            "br": branch_id or order["branch_id"],
            "inv": invoice_id,
            "oid": order["id"],
            "ikey": data.idempotency_key,
            "rsha": req_sha,
            "amt": amount_minor,
            "reason": data.reason.strip(),
            "uid": actor_id,
        },
    )
    await record_audit_event(
        db,
        "REFUND_REQUESTED",
        user_id=actor_id,
        laboratory_id=laboratory_id,
        details={"refund": str(refund_id), "amount_minor": amount_minor},
    )
    await db.commit()
    return {"id": refund_id, "status": "REQUESTED"}


@router.post("/invoices/{invoice_id}/refunds")
async def request_refund(
    invoice_id: UUID,
    laboratory_id: UUID,
    data: CreateRefundRequest,
    ctx: TenantContext = Depends(TenantSecurityDependency(Permission.CREATE_ORDER)),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await set_tenant_context(db, laboratory_id)
    inv_branch = await db.scalar(
        text("SELECT branch_id FROM lab_invoices WHERE id = :inv"),
        {"inv": invoice_id},
    )
    allowed = await _resolve_authorized_branches(db, user_id=user.id, laboratory_id=laboratory_id)
    if allowed is not None and (inv_branch is None or inv_branch not in allowed):
        raise HTTPException(403, "Explicit active branch assignment required for refund request")
    return await _create_refund_request_internal(
        db=db,
        laboratory_id=laboratory_id,
        branch_id=inv_branch,
        invoice_id=invoice_id,
        data=data,
        actor_id=user.id,
    )


@router.post("/refunds/{refund_id}/review")
async def review_refund(
    refund_id: UUID,
    laboratory_id: UUID,
    data: ReviewRefundRequest,
    ctx: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_ORDER)),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await set_tenant_context(db, laboratory_id)
    row = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, branch_id, requested_by, status
                    FROM finance_refund_requests
                    WHERE id = :rid FOR UPDATE
                    """
                ),
                {"rid": refund_id},
            )
        )
        .mappings()
        .first()
    )
    if not row or row["status"] not in {"REQUESTED", "UNDER_REVIEW"}:
        raise HTTPException(404, "Refund request not found or not reviewable")
    if row["status"] == "UNDER_REVIEW" and data.action == "UNDER_REVIEW":
        raise HTTPException(409, "Refund already under review")
    if row["requested_by"] == user.id:
        raise HTTPException(403, "Segregation of duties: requester cannot review own refund")
    allowed = await _resolve_authorized_branches(db, user_id=user.id, laboratory_id=laboratory_id)
    if allowed is not None and (row["branch_id"] is None or row["branch_id"] not in allowed):
        raise HTTPException(403, "Explicit active branch assignment required for refund review")

    await db.execute(
        text(
            """
            UPDATE finance_refund_requests
            SET status = :status, reviewed_by = :uid, decision_note = :note, updated_at = now()
            WHERE id = :rid AND status IN ('REQUESTED', 'UNDER_REVIEW')
            """
        ),
        {"status": data.action, "uid": user.id, "note": data.decision_note.strip(), "rid": refund_id},
    )
    await record_audit_event(
        db,
        "REFUND_REVIEWED",
        user_id=user.id,
        laboratory_id=laboratory_id,
        details={"refund": str(refund_id), "action": data.action},
    )
    await db.commit()
    return {"id": refund_id, "status": data.action}


@router.post("/refunds/{refund_id}/approve")
async def approve_refund(
    refund_id: UUID,
    laboratory_id: UUID,
    data: ApproveRefundRequest,
    request: Request,
    ctx: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_STAFF)),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await set_tenant_context(db, laboratory_id)
    role = await db.scalar(
        text(
            """
            SELECT role FROM laboratory_memberships
            WHERE laboratory_id = :lab AND user_id = :uid AND is_active = true
            LIMIT 1
            """
        ),
        {"lab": laboratory_id, "uid": user.id},
    )
    has_branch_schema = await db.scalar(text("SELECT to_regclass('branch_sandbox.branch_memberships') IS NOT NULL"))
    is_branch_admin_only = False
    if has_branch_schema:
        is_branch_admin_only = bool(
            await db.scalar(
                text(
                    """
                    SELECT 1 FROM branch_sandbox.branch_memberships
                    WHERE laboratory_id = :lab AND user_id = :uid AND approved_role = 'BRANCH_ADMIN'
                    LIMIT 1
                    """
                ),
                {"lab": laboratory_id, "uid": user.id},
            )
        )
    if role not in {"OWNER", "LAB_ADMIN"} or is_branch_admin_only:
        raise HTTPException(403, "Dedicated refund approval authority (OWNER or LAB_ADMIN) required")

    mfa_state = await assurance(db, user, getattr(request.state, "session_id", None))
    if not mfa_state["verified"]:
        raise HTTPException(
            403,
            "Recent MFA verification required for refund approval",
            headers={"X-Aarogen-Step-Up": "required"},
        )

    refund_branch = await db.scalar(
        text("SELECT branch_id FROM finance_refund_requests WHERE id = :rid"),
        {"rid": refund_id},
    )
    if refund_branch is not None and await db.scalar(text("SELECT to_regclass('branch_sandbox.laboratory_branches') IS NOT NULL")):
        branch_ok = await db.scalar(
            text(
                """
                SELECT 1 FROM branch_sandbox.laboratory_branches
                WHERE id = :br AND laboratory_id = :lab AND status = 'ACTIVE'
                """
            ),
            {"br": refund_branch, "lab": laboratory_id},
        )
        if not branch_ok:
            raise HTTPException(409, "Refund branch is not active or does not belong to this laboratory")

    res = await execute_refund_approval(
        db,
        tenant_id=laboratory_id,
        refund_id=refund_id,
        approver_id=user.id,
        decision_note=data.decision_note.strip(),
        gateway=_gateway,
    )
    await record_audit_event(
        db,
        "REFUND_APPROVAL_REPLAY" if res["already_completed"] else "REFUND_COMPLETED",
        user_id=user.id,
        laboratory_id=laboratory_id,
        details={"refund": str(refund_id)},
    )
    await db.commit()
    return res


@router.get("/laboratories/{laboratory_id}/invoices")
async def list_laboratory_invoices(
    laboratory_id: UUID,
    branch_id: UUID | None = Query(default=None),
    q: str | None = Query(default=None, max_length=64),
    ctx: TenantContext = Depends(TenantSecurityDependency(Permission.CREATE_ORDER)),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await set_tenant_context(db, laboratory_id)
    allowed = await _resolve_authorized_branches(
        db, user_id=user.id, laboratory_id=laboratory_id, requested_branch_id=branch_id
    )
    sql = """
        SELECT i.id, i.tenant_id, i.branch_id, i.order_id, o.order_number,
               (i.subtotal - i.discount + i.tax) AS total,
               coalesce((SELECT sum(p.amount) FROM lab_payments p WHERE p.invoice_id = i.id), 0) AS paid,
               coalesce((SELECT sum(rr.amount_minor) FROM finance_refund_requests rr
                         WHERE rr.invoice_id = i.id AND rr.status = 'COMPLETED'), 0) AS refunded_minor,
               (v.id IS NOT NULL) AS is_voided,
               v.reason AS cancellation_reason,
               i.created_at
        FROM lab_invoices i
        JOIN test_orders o ON o.id = i.order_id
        LEFT JOIN lab_invoice_voids v ON v.id = i.id
        WHERE 1=1
    """
    params: dict = {}
    if allowed is not None:
        sql += " AND i.branch_id = ANY(:branches)"
        params["branches"] = allowed
    if q and q.strip():
        sql += " AND o.order_number ILIKE :q"
        params["q"] = f"%{q.strip()}%"
    sql += " ORDER BY i.created_at DESC LIMIT 100"
    inv_rows = (await db.execute(text(sql), params)).mappings().all()

    po_rows = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, invoice_id, amount_minor, status, provider_order_ref, provider_tx_ref, created_at
                    FROM finance_payment_orders
                    WHERE status IN ('CAPTURED', 'PARTIALLY_REFUNDED', 'PENDING', 'AUTHORIZED', 'CREATED')
                    ORDER BY created_at DESC
                    LIMIT 300
                    """
                )
            )
        )
        .mappings()
        .all()
    )
    po_by_inv: dict[UUID, list[dict]] = {}
    for po in po_rows:
        item = dict(po)
        item["amount"] = str(from_minor_units(int(po["amount_minor"])))
        po_by_inv.setdefault(po["invoice_id"], []).append(item)

    result = []
    for r in inv_rows:
        total_minor = to_minor_units(r["total"])
        paid_minor = to_minor_units(r["paid"])
        refunded_minor = int(r["refunded_minor"] or 0)
        result.append(
            {
                "id": r["id"],
                "tenant_id": r["tenant_id"],
                "branch_id": r["branch_id"],
                "order_id": r["order_id"],
                "order_number": r["order_number"],
                "total": str(Decimal(r["total"]).quantize(Decimal("0.01"))),
                "paid": str(Decimal(r["paid"]).quantize(Decimal("0.01"))),
                "due": str(from_minor_units(max(0, total_minor - paid_minor))),
                "refunded": str(from_minor_units(refunded_minor)),
                "refundable_minor": max(0, paid_minor - refunded_minor),
                "is_voided": bool(r["is_voided"]),
                "cancellation_reason": r["cancellation_reason"],
                "created_at": r["created_at"],
                "payment_orders": po_by_inv.get(r["id"], []),
            }
        )
    return {"invoices": result}


@router.get("/laboratories/{laboratory_id}/refunds")
async def list_laboratory_refunds(
    laboratory_id: UUID,
    branch_id: UUID | None = Query(default=None),
    ctx: TenantContext = Depends(TenantSecurityDependency(Permission.CREATE_ORDER)),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await set_tenant_context(db, laboratory_id)
    allowed = await _resolve_authorized_branches(
        db, user_id=user.id, laboratory_id=laboratory_id, requested_branch_id=branch_id
    )
    sql = """
        SELECT rr.id, rr.tenant_id, rr.branch_id, rr.invoice_id, rr.payment_order_id,
               rr.amount_minor, rr.currency, rr.reason, rr.status, rr.requested_by,
               rr.reviewed_by, rr.approved_by, rr.decision_note, rr.provider_refund_ref,
               rr.created_at, rr.updated_at, o.order_number
        FROM finance_refund_requests rr
        JOIN lab_invoices i ON i.id = rr.invoice_id
        JOIN test_orders o ON o.id = i.order_id
        WHERE 1=1
    """
    params: dict = {}
    if allowed is not None:
        sql += " AND rr.branch_id = ANY(:branches)"
        params["branches"] = allowed
    sql += " ORDER BY rr.created_at DESC LIMIT 150"
    rows = (await db.execute(text(sql), params)).mappings().all()
    out = []
    for r in rows:
        item = dict(r)
        item["amount"] = str(from_minor_units(int(r["amount_minor"])))
        out.append(item)
    return {"refunds": out}


@router.get("/laboratories/{laboratory_id}/ledger")
async def list_ledger_entries(
    laboratory_id: UUID,
    branch_id: UUID | None = Query(default=None),
    ctx: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_ORDER)),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await set_tenant_context(db, laboratory_id)
    allowed = await _resolve_authorized_branches(
        db, user_id=user.id, laboratory_id=laboratory_id, requested_branch_id=branch_id
    )
    sql = """
        SELECT id, branch_id, journal_id, entry_type, account_code, debit_minor, credit_minor,
               currency, reference_type, reference_id, description, created_at
        FROM finance_ledger_entries
        WHERE 1=1
    """
    params: dict = {}
    if allowed is not None:
        sql += " AND branch_id = ANY(:branches)"
        params["branches"] = allowed
    sql += " ORDER BY created_at DESC, id LIMIT 200"
    rows = (await db.execute(text(sql), params)).mappings().all()
    return {"entries": rows}


@router.get("/laboratories/{laboratory_id}/settlements")
async def list_settlements(
    laboratory_id: UUID,
    branch_id: UUID | None = Query(default=None),
    ctx: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_ORDER)),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await set_tenant_context(db, laboratory_id)
    allowed = await _resolve_authorized_branches(
        db, user_id=user.id, laboratory_id=laboratory_id, requested_branch_id=branch_id
    )
    batches_sql = """
        SELECT id, branch_id, provider, batch_ref, settlement_date, gross_minor, fee_minor, net_minor, currency, status, created_at
        FROM finance_settlement_batches
        WHERE 1=1
    """
    items_sql = """
        SELECT i.id, i.batch_id, i.branch_id, i.payment_order_id, i.provider_tx_ref,
               i.expected_minor, i.settled_minor, i.fee_minor, i.match_status,
               i.resolution_note, i.resolved_by, i.resolved_at, i.created_at,
               b.batch_ref
        FROM finance_settlement_items i
        JOIN finance_settlement_batches b ON b.id = i.batch_id
        WHERE 1=1
    """
    params: dict = {}
    if allowed is not None:
        batches_sql += " AND branch_id = ANY(:branches)"
        items_sql += " AND i.branch_id = ANY(:branches)"
        params["branches"] = allowed
    batches_sql += " ORDER BY created_at DESC LIMIT 50"
    items_sql += " ORDER BY i.created_at DESC LIMIT 200"
    batches = (await db.execute(text(batches_sql), params)).mappings().all()
    items = (await db.execute(text(items_sql), params)).mappings().all()
    return {"batches": batches, "items": items}


@router.get("/laboratories/{laboratory_id}/reconciliation-exceptions")
async def list_reconciliation_exceptions(
    laboratory_id: UUID,
    branch_id: UUID | None = Query(default=None),
    ctx: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_ORDER)),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await set_tenant_context(db, laboratory_id)
    allowed = await _resolve_authorized_branches(
        db, user_id=user.id, laboratory_id=laboratory_id, requested_branch_id=branch_id
    )
    sql = """
        SELECT id, branch_id, invoice_id, payment_order_id, expected_minor, captured_minor,
               reason, status, resolution_note, resolved_by, created_at, resolved_at
        FROM finance_reconciliation_exceptions
        WHERE 1=1
    """
    params: dict = {}
    if allowed is not None:
        sql += " AND branch_id = ANY(:branches)"
        params["branches"] = allowed
    sql += " ORDER BY created_at DESC LIMIT 100"
    rows = (await db.execute(text(sql), params)).mappings().all()
    return {"exceptions": rows}


@router.post("/laboratories/{laboratory_id}/reconciliation-exceptions/{exception_id}/resolve")
async def resolve_reconciliation_exception(
    laboratory_id: UUID,
    exception_id: UUID,
    data: ResolveDiscrepancyRequest,
    ctx: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_STAFF)),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await set_tenant_context(db, laboratory_id)
    row = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, branch_id, expected_minor, captured_minor, status
                    FROM finance_reconciliation_exceptions
                    WHERE id = :eid
                    FOR UPDATE
                    """
                ),
                {"eid": exception_id},
            )
        )
        .mappings()
        .first()
    )
    if not row or row["status"] != "OPEN":
        raise HTTPException(404, "Reconciliation exception not found or already resolved")
    allowed = await _resolve_authorized_branches(db, user_id=user.id, laboratory_id=laboratory_id)
    if allowed is not None and (row["branch_id"] is None or row["branch_id"] not in allowed):
        raise HTTPException(403, "Explicit active branch assignment required")

    await db.execute(
        text(
            """
            UPDATE finance_reconciliation_exceptions
            SET status = 'RESOLVED', resolution_note = :note, resolved_by = :uid, resolved_at = now()
            WHERE id = :eid
            """
        ),
        {"note": data.resolution_note.strip(), "uid": user.id, "eid": exception_id},
    )
    diff_minor = abs(int(row["captured_minor"]) - int(row["expected_minor"]))
    if diff_minor > 0:
        await post_balanced_journal(
            db,
            tenant_id=laboratory_id,
            branch_id=row["branch_id"],
            reference_type="RECONCILIATION_EXCEPTION",
            reference_id=exception_id,
            created_by=user.id,
            lines=[
                JournalLine(
                    entry_type="RECONCILIATION_ADJUSTMENT",
                    account_code="1010_CLEARING_GATEWAY",
                    debit_minor=diff_minor,
                    credit_minor=0,
                    description=f"Reconciliation resolution {exception_id}",
                ),
                JournalLine(
                    entry_type="RECONCILIATION_ADJUSTMENT",
                    account_code="2200_UNAPPLIED_RECEIPTS",
                    debit_minor=0,
                    credit_minor=diff_minor,
                    description=f"Unapplied receipt tracked {data.resolution_note.strip()[:120]}",
                ),
            ],
        )
    await db.commit()
    return {"id": exception_id, "status": "RESOLVED"}


@router.post("/laboratories/{laboratory_id}/settlements/import")
async def import_settlement_batch(
    laboratory_id: UUID,
    data: ImportSettlementRequest,
    branch_id: UUID | None = Query(default=None),
    ctx: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_STAFF)),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await set_tenant_context(db, laboratory_id)
    allowed = await _resolve_authorized_branches(
        db, user_id=user.id, laboratory_id=laboratory_id, requested_branch_id=branch_id
    )
    if allowed is not None and branch_id is None and len(allowed) == 1:
        branch_id = allowed[0]
    elif allowed is not None and branch_id is None:
        raise HTTPException(403, "Branch-scoped user must specify an authorized branch_id")

    gross_minor = sum(to_minor_units(i.settled_amount) + to_minor_units(i.fee_amount) for i in data.items)
    fee_minor = sum(to_minor_units(i.fee_amount) for i in data.items)
    net_minor = sum(to_minor_units(i.settled_amount) for i in data.items)

    batch_id = uuid4()
    discrepancies = 0
    await db.execute(
        text(
            """
            INSERT INTO finance_settlement_batches (
                id, tenant_id, branch_id, provider, batch_ref, settlement_date,
                gross_minor, fee_minor, net_minor, currency, status, created_by
            ) VALUES (
                :id, :lab, :br, :prov, :ref, :sdate,
                :gross, :fee, :net, 'INR', 'IMPORTED', :uid
            )
            """
        ),
        {
            "id": batch_id,
            "lab": laboratory_id,
            "br": branch_id,
            "prov": data.provider,
            "ref": data.batch_ref,
            "sdate": data.settlement_date,
            "gross": gross_minor,
            "fee": fee_minor,
            "net": net_minor,
            "uid": user.id,
        },
    )

    for line in data.items:
        settled_minor = to_minor_units(line.settled_amount)
        line_fee_minor = to_minor_units(line.fee_amount)
        po = (
            (
                await db.execute(
                    text(
                        """
                        SELECT id, branch_id, amount_minor
                        FROM finance_payment_orders
                        WHERE provider = :prov AND provider_tx_ref = :tx AND status IN ('CAPTURED', 'PARTIALLY_REFUNDED', 'REFUNDED')
                        """
                    ),
                    {"prov": data.provider, "tx": line.provider_tx_ref},
                )
            )
            .mappings()
            .first()
        )
        if not po:
            match_status = "MISSING_INTERNAL"
            expected_minor = 0
            po_id = None
            item_branch = branch_id
            discrepancies += 1
        elif branch_id is not None and po["branch_id"] is not None and po["branch_id"] != branch_id:
            raise HTTPException(403, f"Transaction {line.provider_tx_ref} belongs to another branch")
        else:
            already_settled = await db.scalar(
                text(
                    """
                    SELECT 1 FROM finance_settlement_items
                    WHERE provider_tx_ref = :tx AND match_status IN ('MATCHED', 'RESOLVED')
                    LIMIT 1
                    """
                ),
                {"tx": line.provider_tx_ref},
            )
            if already_settled:
                raise HTTPException(409, f"Transaction {line.provider_tx_ref} already settled in another batch")
            if int(po["amount_minor"]) != settled_minor + line_fee_minor:
                match_status = "AMOUNT_MISMATCH"
                expected_minor = int(po["amount_minor"])
                po_id = po["id"]
                item_branch = po["branch_id"] or branch_id
                discrepancies += 1
            else:
                match_status = "MATCHED"
                expected_minor = int(po["amount_minor"])
                po_id = po["id"]
                item_branch = po["branch_id"] or branch_id

        await db.execute(
            text(
                """
                INSERT INTO finance_settlement_items (
                    tenant_id, branch_id, batch_id, payment_order_id, provider_tx_ref,
                    expected_minor, settled_minor, fee_minor, match_status
                ) VALUES (
                    :lab, :br, :bid, :oid, :tx,
                    :exp, :set, :fee, :mstatus
                )
                """
            ),
            {
                "lab": laboratory_id,
                "br": item_branch,
                "bid": batch_id,
                "oid": po_id,
                "tx": line.provider_tx_ref,
                "exp": expected_minor,
                "set": settled_minor,
                "fee": line_fee_minor,
                "mstatus": match_status,
            },
        )

    if gross_minor > 0:
        settlement_lines = []
        if net_minor > 0:
            settlement_lines.append(
                JournalLine(
                    entry_type="SETTLEMENT",
                    account_code="1020_SETTLEMENT_BANK",
                    debit_minor=net_minor,
                    credit_minor=0,
                    description=f"Settlement batch {data.batch_ref} net payout",
                )
            )
        if fee_minor > 0:
            settlement_lines.append(
                JournalLine(
                    entry_type="PROCESSING_FEE",
                    account_code="5010_GATEWAY_FEES",
                    debit_minor=fee_minor,
                    credit_minor=0,
                    description=f"Settlement batch {data.batch_ref} processing fees",
                )
            )
        settlement_lines.append(
            JournalLine(
                entry_type="SETTLEMENT",
                account_code="1010_CLEARING_GATEWAY",
                debit_minor=0,
                credit_minor=gross_minor,
                description=f"Settlement batch {data.batch_ref} clearing",
            )
        )
        await post_balanced_journal(
            db,
            tenant_id=laboratory_id,
            branch_id=branch_id,
            reference_type="SETTLEMENT_BATCH",
            reference_id=batch_id,
            created_by=user.id,
            lines=settlement_lines,
        )

    batch_status = "DISCREPANCY" if discrepancies > 0 else "RECONCILED"
    await db.execute(
        text("UPDATE finance_settlement_batches SET status = :st WHERE id = :bid"),
        {"st": batch_status, "bid": batch_id},
    )
    await db.commit()
    return {"batch_id": batch_id, "status": batch_status, "discrepancies": discrepancies}


@router.post("/laboratories/{laboratory_id}/settlements/items/{item_id}/resolve")
async def resolve_settlement_discrepancy(
    laboratory_id: UUID,
    item_id: UUID,
    data: ResolveDiscrepancyRequest,
    ctx: TenantContext = Depends(TenantSecurityDependency(Permission.MANAGE_STAFF)),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await set_tenant_context(db, laboratory_id)
    row = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, batch_id, branch_id, expected_minor, settled_minor, fee_minor, match_status
                    FROM finance_settlement_items
                    WHERE id = :iid
                    FOR UPDATE
                    """
                ),
                {"iid": item_id},
            )
        )
        .mappings()
        .first()
    )
    if not row or row["match_status"] not in {"MISSING_INTERNAL", "MISSING_PROVIDER", "AMOUNT_MISMATCH", "UNMATCHED_REFUND"}:
        raise HTTPException(404, "Discrepancy item not found or already resolved")
    allowed = await _resolve_authorized_branches(db, user_id=user.id, laboratory_id=laboratory_id)
    if allowed is not None and (row["branch_id"] is None or row["branch_id"] not in allowed):
        raise HTTPException(403, "Explicit active branch assignment required")

    await db.execute(
        text(
            """
            UPDATE finance_settlement_items
            SET match_status = 'RESOLVED', resolution_note = :note,
                resolved_by = :uid, resolved_at = now()
            WHERE id = :iid
            """
        ),
        {"note": data.resolution_note.strip(), "uid": user.id, "iid": item_id},
    )
    remaining_open = await db.scalar(
        text(
            """
            SELECT count(*) FROM finance_settlement_items
            WHERE batch_id = :bid
              AND match_status IN ('MISSING_INTERNAL', 'MISSING_PROVIDER', 'AMOUNT_MISMATCH', 'UNMATCHED_REFUND')
            """
        ),
        {"bid": row["batch_id"]},
    ) or 0
    if remaining_open == 0:
        await db.execute(
            text("UPDATE finance_settlement_batches SET status = 'RECONCILED' WHERE id = :bid"),
            {"bid": row["batch_id"]},
        )
    await db.commit()
    return {"id": item_id, "match_status": "RESOLVED", "batch_status": "RECONCILED" if remaining_open == 0 else "DISCREPANCY"}


@router.get("/laboratories/{laboratory_id}/summary")
async def laboratory_financial_summary(
    laboratory_id: UUID,
    branch_id: UUID | None = Query(default=None),
    ctx: TenantContext = Depends(TenantSecurityDependency(Permission.CREATE_ORDER)),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await set_tenant_context(db, laboratory_id)
    allowed = await _resolve_authorized_branches(
        db, user_id=user.id, laboratory_id=laboratory_id, requested_branch_id=branch_id
    )
    inv_sql = """
        SELECT count(*) AS invoice_count,
               coalesce(sum(subtotal - discount + tax), 0) AS gross_billed
        FROM lab_invoices
        WHERE id NOT IN (SELECT id FROM lab_invoice_voids)
    """
    pay_sql = """
        SELECT coalesce(sum(p.amount), 0)
        FROM lab_payments p
        JOIN lab_invoices i ON i.id = p.invoice_id
        WHERE 1=1
    """
    ref_sql = "SELECT coalesce(sum(amount_minor), 0) FROM finance_refund_requests WHERE status = 'COMPLETED'"
    params: dict = {}
    if allowed is not None:
        inv_sql += " AND branch_id = ANY(:branches)"
        pay_sql += " AND i.branch_id = ANY(:branches)"
        ref_sql += " AND branch_id = ANY(:branches)"
        params["branches"] = allowed

    inv_row = (await db.execute(text(inv_sql), params)).mappings().one()
    captured_total = await db.scalar(text(pay_sql), params) or Decimal("0.00")
    refunded_minor = await db.scalar(text(ref_sql), params) or 0
    refunded_total = from_minor_units(refunded_minor)
    return {
        "currency": "INR",
        "invoice_count": int(inv_row["invoice_count"]),
        "gross_billed": str(Decimal(inv_row["gross_billed"]).quantize(Decimal("0.01"))),
        "captured_total": str(Decimal(captured_total).quantize(Decimal("0.01"))),
        "refunded_total": str(refunded_total),
        "net_collections": str((Decimal(captured_total) - refunded_total).quantize(Decimal("0.01"))),
    }


@router.get("/invoices/{invoice_id}/receipt")
async def get_verified_receipt(
    invoice_id: UUID,
    laboratory_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    inv = await _load_authorized_invoice(
        db,
        invoice_id=invoice_id,
        laboratory_id=laboratory_id,
        user=user,
        require_patient_owner=True,
    )
    payments = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, mode, amount, created_at
                    FROM lab_payments
                    WHERE invoice_id = :inv
                    ORDER BY created_at
                    """
                ),
                {"inv": invoice_id},
            )
        )
        .mappings()
        .all()
    )
    if not payments:
        raise HTTPException(409, "No verified payment recorded for this invoice")

    refunded_minor = await db.scalar(
        text(
            """
            SELECT coalesce(sum(amount_minor), 0)
            FROM finance_refund_requests
            WHERE invoice_id = :inv AND status = 'COMPLETED'
            """
        ),
        {"inv": invoice_id},
    ) or 0
    original_total = Decimal(inv["total"]).quantize(Decimal("0.01"))
    confirmed_paid = Decimal(inv["paid"]).quantize(Decimal("0.01"))
    confirmed_refunded = from_minor_units(int(refunded_minor))
    net_paid = max(Decimal("0.00"), (confirmed_paid - confirmed_refunded).quantize(Decimal("0.01")))
    outstanding_due = Decimal("0.00") if inv["is_voided"] else max(Decimal("0.00"), (original_total - confirmed_paid).quantize(Decimal("0.01")))
    if inv["is_voided"]:
        rcpt_status = "VOIDED"
    elif confirmed_refunded >= confirmed_paid and confirmed_paid > 0:
        rcpt_status = "REFUNDED"
    elif confirmed_refunded > 0:
        rcpt_status = "PARTIALLY_REFUNDED"
    elif confirmed_paid >= original_total:
        rcpt_status = "PAID"
    else:
        rcpt_status = "PARTIALLY_PAID"

    return {
        "receipt_ref": f"RCPT-{inv['order_number']}",
        "invoice_id": inv["id"],
        "laboratory_name": inv["laboratory_name"],
        "currency": "INR",
        "total": str(original_total),
        "original_total": str(original_total),
        "confirmed_paid": str(confirmed_paid),
        "confirmed_refunded": str(confirmed_refunded),
        "net_paid": str(net_paid),
        "outstanding_due": str(outstanding_due),
        "status": rcpt_status,
        "payments": [
            {
                "id": p["id"],
                "mode": p["mode"],
                "amount": str(Decimal(p["amount"]).quantize(Decimal("0.01"))),
                "created_at": p["created_at"],
            }
            for p in payments
        ],
    }
