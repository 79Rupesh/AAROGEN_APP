"""FINANCE-001: Double-entry ledger, payment verification, refunds, and settlement reconciliation."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.finance_gateway import (
    SyntheticPaymentGateway,
    can_transition_payment,
    from_minor_units,
    to_minor_units,
)


@dataclass(frozen=True)
class JournalLine:
    entry_type: str
    account_code: str
    debit_minor: int
    credit_minor: int
    description: str


async def post_balanced_journal(
    db: AsyncSession,
    *,
    tenant_id: UUID,
    reference_type: str,
    reference_id: UUID,
    lines: list[JournalLine],
    created_by: UUID,
    branch_id: UUID | None = None,
) -> UUID:
    """Posts an immutable balanced double-entry journal (sum(debits) == sum(credits))."""
    if len(lines) < 2:
        raise ValueError("A balanced journal requires at least two lines")
    total_debits = sum(line.debit_minor for line in lines)
    total_credits = sum(line.credit_minor for line in lines)
    if total_debits <= 0 or total_debits != total_credits:
        raise ValueError("Unbalanced journal entry rejected")

    journal_id = uuid4()
    for line in lines:
        if (line.debit_minor > 0 and line.credit_minor > 0) or (line.debit_minor == 0 and line.credit_minor == 0):
            raise ValueError("Each journal line must have strictly one non-zero side")
        await db.execute(
            text(
                """
                INSERT INTO finance_ledger_entries (
                    tenant_id, branch_id, journal_id, entry_type, account_code,
                    debit_minor, credit_minor, currency, reference_type,
                    reference_id, description, created_by
                ) VALUES (
                    :tenant_id, :branch_id, :journal_id, :entry_type, :account_code,
                    :debit_minor, :credit_minor, 'INR', :reference_type,
                    :reference_id, :description, :created_by
                )
                """
            ),
            {
                "tenant_id": tenant_id,
                "branch_id": branch_id,
                "journal_id": journal_id,
                "entry_type": line.entry_type,
                "account_code": line.account_code,
                "debit_minor": line.debit_minor,
                "credit_minor": line.credit_minor,
                "reference_type": reference_type,
                "reference_id": reference_id,
                "description": line.description[:240],
                "created_by": created_by,
            },
        )
    return journal_id


async def record_captured_payment(
    db: AsyncSession,
    *,
    tenant_id: UUID,
    payment_order_id: UUID,
    provider_tx_ref: str,
    actor_id: UUID,
    event_id: str | None = None,
    payload_sha256: str | None = None,
    allow_reconciliation_exception: bool = False,
) -> dict:
    """Atomically locks invoice + order, verifies remaining balance, captures, and posts balanced ledger lines."""
    order = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, tenant_id, branch_id, invoice_id, amount_minor, currency, provider, provider_order_ref, status
                    FROM finance_payment_orders
                    WHERE id = :oid
                    FOR UPDATE
                    """
                ),
                {"oid": payment_order_id},
            )
        )
        .mappings()
        .first()
    )
    if not order:
        raise HTTPException(404, "Payment order not found")

    if order["status"] == "CAPTURED":
        return {"payment_order_id": order["id"], "status": "CAPTURED", "already_captured": True}

    if not can_transition_payment(order["status"], "CAPTURED"):
        raise HTTPException(409, f"Cannot capture payment order from state {order['status']}")

    # Serialize concurrent online/manual/void operations on this invoice via transaction advisory lock
    await db.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:inv_key, 0))"),
        {"inv_key": str(order["invoice_id"])},
    )
    inv = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, branch_id, subtotal, discount, tax
                    FROM lab_invoices
                    WHERE id = :inv
                    """
                ),
                {"inv": order["invoice_id"]},
            )
        )
        .mappings()
        .first()
    )
    if not inv:
        raise HTTPException(404, "Invoice not found")

    # Check if invoice was voided before capture
    voided = await db.scalar(
        text("SELECT id FROM lab_invoice_voids WHERE id = :inv"),
        {"inv": order["invoice_id"]},
    )
    if voided:
        if allow_reconciliation_exception:
            await db.execute(
                text(
                    """
                    INSERT INTO finance_reconciliation_exceptions (
                        tenant_id, branch_id, invoice_id, payment_order_id, expected_minor, captured_minor, reason
                    ) VALUES (:lab, :br, :inv, :oid, 0, :cap, 'CAPTURED_ON_VOIDED_INVOICE')
                    """
                ),
                {"lab": tenant_id, "br": order["branch_id"] or inv["branch_id"], "inv": order["invoice_id"], "oid": payment_order_id, "cap": order["amount_minor"]},
            )
            return {"payment_order_id": order["id"], "status": "RECONCILIATION_REQUIRED", "excess_captured": True}
        raise HTTPException(409, "Cannot capture payment for a cancelled invoice")

    already_paid = await db.scalar(
        text("SELECT coalesce(sum(amount), 0) FROM lab_payments WHERE invoice_id = :inv"),
        {"inv": order["invoice_id"]},
    ) or Decimal("0.00")
    total_minor = to_minor_units(Decimal(inv["subtotal"]) - Decimal(inv["discount"]) + Decimal(inv["tax"]))
    remaining_minor = max(0, total_minor - to_minor_units(already_paid))
    if order["amount_minor"] > remaining_minor:
        if allow_reconciliation_exception:
            await db.execute(
                text(
                    """
                    INSERT INTO finance_reconciliation_exceptions (
                        tenant_id, branch_id, invoice_id, payment_order_id, expected_minor, captured_minor, reason
                    ) VALUES (:lab, :br, :inv, :oid, :exp, :cap, 'EXCESS_OR_CONCURRENT_CAPTURE')
                    """
                ),
                {
                    "lab": tenant_id,
                    "br": order["branch_id"] or inv["branch_id"],
                    "inv": order["invoice_id"],
                    "oid": payment_order_id,
                    "exp": remaining_minor,
                    "cap": order["amount_minor"],
                },
            )
            return {"payment_order_id": order["id"], "status": "RECONCILIATION_REQUIRED", "excess_captured": True}
        raise HTTPException(409, "Captured amount exceeds remaining invoice balance")

    await db.execute(
        text(
            """
            UPDATE finance_payment_orders
            SET status = 'CAPTURED', provider_tx_ref = :tx_ref, updated_at = now()
            WHERE id = :oid
            """
        ),
        {"oid": payment_order_id, "tx_ref": provider_tx_ref},
    )

    if event_id and payload_sha256:
        await db.execute(
            text(
                """
                INSERT INTO finance_payment_events (
                    tenant_id, payment_order_id, provider, provider_event_id,
                    event_type, provider_tx_ref, amount_minor, currency,
                    signature_verified, payload_sha256
                ) VALUES (
                    :lab, :oid, :provider, :event_id,
                    'PAYMENT_CAPTURED', :tx_ref, :amount_minor, :currency,
                    true, :sha
                )
                ON CONFLICT (provider, provider_event_id) DO NOTHING
                """
            ),
            {
                "lab": tenant_id,
                "oid": payment_order_id,
                "provider": order["provider"],
                "event_id": event_id,
                "tx_ref": provider_tx_ref,
                "amount_minor": order["amount_minor"],
                "currency": order["currency"],
                "sha": payload_sha256,
            },
        )

    # Record into lab_payments idempotently using payment_order_id as request_id
    amount_dec = from_minor_units(order["amount_minor"])
    await db.execute(
        text(
            """
            INSERT INTO lab_payments (tenant_id, invoice_id, request_id, mode, amount, received_by)
            VALUES (:lab, :inv, :req, 'UPI', :amount, :user)
            ON CONFLICT (invoice_id, request_id) DO NOTHING
            """
        ),
        {
            "lab": tenant_id,
            "inv": order["invoice_id"],
            "req": payment_order_id,
            "amount": amount_dec,
            "user": actor_id,
        },
    )

    await post_balanced_journal(
        db,
        tenant_id=tenant_id,
        branch_id=order["branch_id"] or inv["branch_id"],
        reference_type="PAYMENT_ORDER",
        reference_id=payment_order_id,
        created_by=actor_id,
        lines=[
            JournalLine(
                entry_type="PAYMENT_RECEIPT",
                account_code="1010_CLEARING_GATEWAY",
                debit_minor=order["amount_minor"],
                credit_minor=0,
                description=f"Gateway capture {provider_tx_ref}",
            ),
            JournalLine(
                entry_type="INVOICE_RECEIVABLE",
                account_code="1200_ACCOUNTS_RECEIVABLE",
                debit_minor=0,
                credit_minor=order["amount_minor"],
                description=f"Invoice {order['invoice_id']} settled",
            ),
        ],
    )
    return {"payment_order_id": order["id"], "status": "CAPTURED", "already_captured": False}


async def execute_refund_approval(
    db: AsyncSession,
    *,
    tenant_id: UUID,
    refund_id: UUID,
    approver_id: UUID,
    decision_note: str,
    gateway: SyntheticPaymentGateway,
) -> dict:
    """Approves a refund with segregation of duties and posts balanced reversal ledger lines."""
    refund = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, tenant_id, branch_id, invoice_id, payment_order_id, amount_minor,
                           currency, status, requested_by, reviewed_by
                    FROM finance_refund_requests
                    WHERE id = :rid
                    FOR UPDATE
                    """
                ),
                {"rid": refund_id},
            )
        )
        .mappings()
        .first()
    )
    if not refund:
        raise HTTPException(404, "Refund request not found")
    if refund["requested_by"] == approver_id:
        raise HTTPException(403, "Segregation of duties: requester cannot approve own refund")
    if refund["status"] == "COMPLETED":
        return {"id": refund["id"], "status": "COMPLETED", "already_completed": True}
    if refund["status"] not in {"UNDER_REVIEW", "APPROVED"}:
        raise HTTPException(409, f"Refund requires independent review before approval (current state: {refund['status']})")
    await db.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:inv_key, 0))"),
        {"inv_key": str(refund["invoice_id"])},
    )

    # Re-check refundable balance under lock
    order = (
        (
            await db.execute(
                text(
                    """
                    SELECT id, amount_minor, provider_tx_ref, status
                    FROM finance_payment_orders
                    WHERE id = :oid
                    FOR UPDATE
                    """
                ),
                {"oid": refund["payment_order_id"]},
            )
        )
        .mappings()
        .first()
    )
    if not order or order["status"] not in {"CAPTURED", "PARTIALLY_REFUNDED"}:
        raise HTTPException(409, "Original payment order is not refundable")

    already_refunded = await db.scalar(
        text(
            """
            SELECT coalesce(sum(amount_minor), 0)
            FROM finance_refund_requests
            WHERE payment_order_id = :oid AND status = 'COMPLETED'
            """
        ),
        {"oid": order["id"]},
    ) or 0
    if int(already_refunded) + int(refund["amount_minor"]) > int(order["amount_minor"]):
        raise HTTPException(422, "Refund exceeds remaining captured balance")

    gw_res = gateway.create_refund(
        provider_tx_ref=order["provider_tx_ref"] or "",
        amount_minor=refund["amount_minor"],
        refund_id=refund["id"],
    )
    new_order_status = (
        "REFUNDED"
        if int(already_refunded) + int(refund["amount_minor"]) == int(order["amount_minor"])
        else "PARTIALLY_REFUNDED"
    )
    await db.execute(
        text(
            """
            UPDATE finance_payment_orders
            SET status = :status, updated_at = now()
            WHERE id = :oid
            """
        ),
        {"status": new_order_status, "oid": order["id"]},
    )
    await db.execute(
        text(
            """
            UPDATE finance_refund_requests
            SET status = 'COMPLETED', approved_by = :approver,
                provider_refund_ref = :pref, decision_note = :note, updated_at = now()
            WHERE id = :rid
            """
        ),
        {
            "approver": approver_id,
            "pref": gw_res.provider_refund_ref,
            "note": decision_note[:240],
            "rid": refund_id,
        },
    )

    await post_balanced_journal(
        db,
        tenant_id=tenant_id,
        branch_id=refund["branch_id"],
        reference_type="REFUND_REQUEST",
        reference_id=refund_id,
        created_by=approver_id,
        lines=[
            JournalLine(
                entry_type="REFUND_PAYOUT",
                account_code="2100_REFUND_LIABILITY",
                debit_minor=refund["amount_minor"],
                credit_minor=0,
                description=f"Refund {gw_res.provider_refund_ref}",
            ),
            JournalLine(
                entry_type="PAYMENT_RECEIPT",
                account_code="1010_CLEARING_GATEWAY",
                debit_minor=0,
                credit_minor=refund["amount_minor"],
                description=f"Refund payout for order {order['id']}",
            ),
        ],
    )
    return {
        "id": refund["id"],
        "status": "COMPLETED",
        "provider_refund_ref": gw_res.provider_refund_ref,
        "already_completed": False,
    }
