"""FINANCE-001: End-to-End Synthetic Acceptance, Security, Double-Entry Ledger, Refunds & Reconciliation Tests."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
import time
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.core.config import settings
from app.core.database import AsyncSessionLocal, set_tenant_context
from app.core.security import hash_password
from app.models.diagnostic import TestCatalog
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.patient import GlobalPatient
from app.models.user import User
from app.services import health_id_v1
from app.services.finance_gateway import (
    SyntheticPaymentGateway,
    from_minor_units,
    get_synthetic_webhook_secret,
    to_minor_units,
)
from session_helpers import issue_test_token


async def _setup_finance_fixture():
    async with AsyncSessionLocal() as db:
        async with db.begin():
            lab_a = Laboratory(
                name="Finance Lab A",
                code=f"FINA{uuid.uuid4().hex[:5]}",
                license_number=f"LICA-{uuid.uuid4().hex[:6]}",
                is_active=True,
            )
            lab_b = Laboratory(
                name="Finance Lab B",
                code=f"FINB{uuid.uuid4().hex[:5]}",
                license_number=f"LICB-{uuid.uuid4().hex[:6]}",
                is_active=True,
            )
            patient_a_gp = GlobalPatient(
                full_name="Synthetic Finance Patient A",
                permanent_patient_id=health_id_v1.generate(),
            )
            patient_b_gp = GlobalPatient(
                full_name="Synthetic Finance Patient B",
                permanent_patient_id=health_id_v1.generate(),
            )
            db.add_all([lab_a, lab_b, patient_a_gp, patient_b_gp])
            await db.flush()

            pat_a_user = User(
                email=f"fin_pata_{uuid.uuid4().hex[:8]}@example.in",
                password_hash=hash_password("Pass123!"),
                full_name="Patient A",
                global_patient_id=patient_a_gp.id,
                is_active=True,
            )
            pat_b_user = User(
                email=f"fin_patb_{uuid.uuid4().hex[:8]}@example.in",
                password_hash=hash_password("Pass123!"),
                full_name="Patient B",
                global_patient_id=patient_b_gp.id,
                is_active=True,
            )
            recep = User(
                email=f"fin_rec_{uuid.uuid4().hex[:8]}@example.in",
                password_hash=hash_password("Pass123!"),
                full_name="Receptionist A",
                is_active=True,
            )
            admin = User(
                email=f"fin_adm_{uuid.uuid4().hex[:8]}@example.in",
                password_hash=hash_password("Pass123!"),
                full_name="Lab Admin A",
                is_active=True,
            )
            db.add_all([pat_a_user, pat_b_user, recep, admin])
            await db.flush()

            db.add_all(
                [
                    LaboratoryMembership(
                        user_id=recep.id,
                        laboratory_id=lab_a.id,
                        role=LaboratoryRole.RECEPTIONIST,
                        is_active=True,
                    ),
                    LaboratoryMembership(
                        user_id=admin.id,
                        laboratory_id=lab_a.id,
                        role=LaboratoryRole.LAB_ADMIN,
                        is_active=True,
                    ),
                ]
            )
            await set_tenant_context(db, lab_a.id)
            db.add(
                TestCatalog(
                    tenant_id=lab_a.id,
                    code="CBC",
                    name="Complete Blood Count",
                    department="HEMATOLOGY",
                    specimen_type="EDTA_BLOOD",
                    price=Decimal("450.50"),
                    is_active=True,
                )
            )
        tokens = {
            "pat_a": await issue_test_token(subject=str(pat_a_user.id)),
            "pat_b": await issue_test_token(subject=str(pat_b_user.id)),
            "recep": await issue_test_token(subject=str(recep.id)),
            "admin": await issue_test_token(subject=str(admin.id)),
        }
        import jwt as pyjwt
        from app.core.config import settings
        from app.services.audit import record_audit_event

        admin_sid = pyjwt.decode(tokens["admin"], options={"verify_signature": False})["session_id"]
        async with AsyncSessionLocal() as db:
            await db.execute(
                text(
                    """
                    INSERT INTO user_mfa_factors (user_id, secret_encrypted, is_enabled)
                    VALUES (:uid, 'TEST_ONLY_SECRET', true)
                    ON CONFLICT (user_id) DO UPDATE SET is_enabled = true
                    """
                ),
                {"uid": admin.id},
            )
            await record_audit_event(
                db,
                "MFA_VERIFIED",
                user_id=admin.id,
                details={"session_id": admin_sid},
            )
            await db.commit()
        return lab_a.id, lab_b.id, tokens


def test_exact_monetary_arithmetic():
    assert to_minor_units(Decimal("450.50")) == 45050
    assert from_minor_units(45050) == Decimal("450.50")
    assert to_minor_units("19.99") == 1999


@pytest.mark.asyncio
async def test_finance_e2e_payment_webhook_refund_ledger_and_reconciliation(client: AsyncClient):
    async with AsyncSessionLocal() as chk:
        has_finance = await chk.scalar(text("SELECT to_regclass('public.finance_payment_orders') IS NOT NULL"))
        if not has_finance:
            pytest.skip("Requires 0030_finance_001 migration")
    lab_a_id, lab_b_id, tokens = await _setup_finance_fixture()
    pat_a_h = {"Authorization": f"Bearer {tokens['pat_a']}"}
    pat_b_h = {"Authorization": f"Bearer {tokens['pat_b']}"}
    recep_h = {"Authorization": f"Bearer {tokens['recep']}"}
    admin_h = {"Authorization": f"Bearer {tokens['admin']}"}

    # 1. Patient A books CBC (450.50 INR)
    book = await client.post(
        f"/api/v1/patients/me/booking/{lab_a_id}",
        json={"request_id": str(uuid.uuid4()), "test_codes": ["CBC"]},
        headers=pat_a_h,
    )
    assert book.status_code == 200
    order_number = book.json()["order_number"]

    # Receptionist inspects unbilled order and issues invoice
    billing = await client.get(f"/api/v1/laboratories/{lab_a_id}/billing", headers=recep_h)
    assert billing.status_code == 200
    unbilled = [o for o in billing.json()["unbilled"] if o["order_number"] == order_number]
    assert len(unbilled) == 1
    order_id = unbilled[0]["id"]

    inv_res = await client.post(
        f"/api/v1/laboratories/{lab_a_id}/billing/invoices",
        json={"order_id": order_id, "discount": "50.50", "tax": "0.00"},
        headers=recep_h,
    )
    assert inv_res.status_code == 200
    invoice_id = inv_res.json()["id"]

    # Unpaid invoice has no verified receipt yet
    no_rcpt = await client.get(
        f"/api/v1/finance/invoices/{invoice_id}/receipt",
        params={"laboratory_id": str(lab_a_id)},
        headers=pat_a_h,
    )
    assert no_rcpt.status_code == 409

    # 2. Wrong patient (Patient B) cannot create payment order or view receipt
    bad_po = await client.post(
        f"/api/v1/finance/invoices/{invoice_id}/payment-orders",
        json={"idempotency_key": f"po-{uuid.uuid4().hex}", "laboratory_id": str(lab_a_id)},
        headers=pat_b_h,
    )
    assert bad_po.status_code == 403

    # 3. Patient A creates server-authoritative payment order (450.50 - 50.50 = 400.00 INR = 40000 paise)
    ikey = f"po-{uuid.uuid4().hex}"
    po_res = await client.post(
        f"/api/v1/finance/invoices/{invoice_id}/payment-orders",
        json={"idempotency_key": ikey, "laboratory_id": str(lab_a_id)},
        headers=pat_a_h,
    )
    assert po_res.status_code == 200
    po_data = po_res.json()
    assert po_data["amount_minor"] == 40000
    assert po_data["amount"] == "400.00"
    assert po_data["currency"] == "INR"
    po_id = po_data["id"]
    pref = po_data["provider_order_ref"]

    # Idempotent retry returns same order
    po_dup = await client.post(
        f"/api/v1/finance/invoices/{invoice_id}/payment-orders",
        json={"idempotency_key": ikey, "laboratory_id": str(lab_a_id)},
        headers=pat_a_h,
    )
    assert po_dup.status_code == 200 and po_dup.json()["id"] == po_id

    # 4. Simulate uncertain PENDING verification first -> does not mark paid
    pend = await client.post(
        f"/api/v1/finance/payment-orders/{po_id}/verify",
        params={"laboratory_id": str(lab_a_id)},
        json={"simulated_outcome": "PENDING"},
        headers=pat_a_h,
    )
    assert pend.status_code == 200 and pend.json()["status"] == "PENDING"

    # 5. Durable Webhook Security: invalid signature & expired timestamp rejected, valid accepted once, duplicate deduplicated
    tx_ref = f"syn_tx_{uuid.uuid4().hex[:12]}"
    event_id = f"evt_{uuid.uuid4().hex[:12]}"
    wh_body = json.dumps(
        {
            "laboratory_id": str(lab_a_id),
            "event_id": event_id,
            "provider_order_ref": pref,
            "provider_tx_ref": tx_ref,
            "event_type": "PAYMENT_CAPTURED",
            "amount_minor": 40000,
            "currency": "INR",
        }
    ).encode("utf-8")
    now_ts = int(time.time())
    secret = get_synthetic_webhook_secret()
    good_sig = SyntheticPaymentGateway.sign_webhook(wh_body, now_ts, secret)

    bad_sig_res = await client.post(
        "/api/v1/finance/webhooks/synthetic",
        content=wh_body,
        headers={"X-Webhook-Timestamp": str(now_ts), "X-Webhook-Signature": "0" * 64, "Content-Type": "application/json"},
    )
    assert bad_sig_res.status_code == 401

    old_ts = now_ts - 600
    old_sig = SyntheticPaymentGateway.sign_webhook(wh_body, old_ts, secret)
    exp_res = await client.post(
        "/api/v1/finance/webhooks/synthetic",
        content=wh_body,
        headers={"X-Webhook-Timestamp": str(old_ts), "X-Webhook-Signature": old_sig, "Content-Type": "application/json"},
    )
    assert exp_res.status_code == 401

    wh_ok = await client.post(
        "/api/v1/finance/webhooks/synthetic",
        content=wh_body,
        headers={"X-Webhook-Timestamp": str(now_ts), "X-Webhook-Signature": good_sig, "Content-Type": "application/json"},
    )
    assert wh_ok.status_code == 200 and wh_ok.json() == {"accepted": True, "duplicate": False}

    wh_dup = await client.post(
        "/api/v1/finance/webhooks/synthetic",
        content=wh_body,
        headers={"X-Webhook-Timestamp": str(now_ts), "X-Webhook-Signature": good_sig, "Content-Type": "application/json"},
    )
    assert wh_dup.status_code == 200 and wh_dup.json() == {"accepted": True, "duplicate": True}

    # 6. Verified Receipt now available
    rcpt = await client.get(
        f"/api/v1/finance/invoices/{invoice_id}/receipt",
        params={"laboratory_id": str(lab_a_id)},
        headers=pat_a_h,
    )
    assert rcpt.status_code == 200
    assert rcpt.json()["status"] == "PAID"
    assert rcpt.json()["confirmed_paid"] == "400.00"

    # 7. Controlled Refund with Segregation of Duties
    rf_excess = await client.post(
        f"/api/v1/finance/invoices/{invoice_id}/refunds",
        params={"laboratory_id": str(lab_a_id)},
        json={
            "idempotency_key": f"rf-{uuid.uuid4().hex}",
            "payment_order_id": po_id,
            "amount": "500.00",
            "reason": "Excessive refund attempt",
        },
        headers=recep_h,
    )
    assert rf_excess.status_code == 422

    rf_req = await client.post(
        f"/api/v1/finance/invoices/{invoice_id}/refunds",
        params={"laboratory_id": str(lab_a_id)},
        json={
            "idempotency_key": f"rf-{uuid.uuid4().hex}",
            "payment_order_id": po_id,
            "amount": "150.00",
            "reason": "Partial test cancellation by patient",
        },
        headers=recep_h,
    )
    assert rf_req.status_code == 200
    refund_id = rf_req.json()["id"]

    # Same user cannot approve own refund even if granted admin later; here recep lacks MANAGE_STAFF (403)
    self_app = await client.post(
        f"/api/v1/finance/refunds/{refund_id}/approve",
        params={"laboratory_id": str(lab_a_id)},
        json={"decision_note": "Self approve attempt"},
        headers=recep_h,
    )
    assert self_app.status_code == 403

    # Approval before independent review must be rejected (409)
    premature_app = await client.post(
        f"/api/v1/finance/refunds/{refund_id}/approve",
        params={"laboratory_id": str(lab_a_id)},
        json={"decision_note": "Premature approval attempt"},
        headers=admin_h,
    )
    assert premature_app.status_code == 409

    # Independent review -> then Lab Admin approves refund
    rev_ok = await client.post(
        f"/api/v1/finance/refunds/{refund_id}/review",
        params={"laboratory_id": str(lab_a_id)},
        json={"action": "UNDER_REVIEW", "decision_note": "Reviewed prior to approval"},
        headers=admin_h,
    )
    assert rev_ok.status_code == 200

    app_ok = await client.post(
        f"/api/v1/finance/refunds/{refund_id}/approve",
        params={"laboratory_id": str(lab_a_id)},
        json={"decision_note": "Approved partial refund"},
        headers=admin_h,
    )
    assert app_ok.status_code == 200
    assert app_ok.json()["status"] == "COMPLETED"

    # 8. Double-entry Ledger Balance Check (restricted to MANAGE_ORDER / LAB_ADMIN)
    recep_ledger = await client.get(f"/api/v1/finance/laboratories/{lab_a_id}/ledger", headers=recep_h)
    assert recep_ledger.status_code == 403
    ledger = await client.get(f"/api/v1/finance/laboratories/{lab_a_id}/ledger", headers=admin_h)
    assert ledger.status_code == 200
    entries = ledger.json()["entries"]
    assert len(entries) >= 4
    total_debits = sum(e["debit_minor"] for e in entries)
    total_credits = sum(e["credit_minor"] for e in entries)
    assert total_debits == total_credits == 55000  # 40000 payment + 15000 refund

    # 9. Settlement Reconciliation & Discrepancy Resolution
    settle = await client.post(
        f"/api/v1/finance/laboratories/{lab_a_id}/settlements/import",
        json={
            "provider": "synthetic",
            "batch_ref": f"BATCH-{uuid.uuid4().hex[:8]}",
            "settlement_date": date.today().isoformat(),
            "items": [
                {"provider_tx_ref": tx_ref, "settled_amount": "392.00", "fee_amount": "8.00"},
                {"provider_tx_ref": "syn_tx_unknown_missing", "settled_amount": "100.00", "fee_amount": "0.00"},
            ],
        },
        headers=admin_h,
    )
    assert settle.status_code == 200
    assert settle.json()["status"] == "DISCREPANCY"
    assert settle.json()["discrepancies"] == 1

    # Cross-lab financial summary isolation
    cross_lab = await client.get(f"/api/v1/finance/laboratories/{lab_b_id}/summary", headers=admin_h)
    assert cross_lab.status_code == 403

    summary = await client.get(f"/api/v1/finance/laboratories/{lab_a_id}/summary", headers=recep_h)
    assert summary.status_code == 200
    assert summary.json()["captured_total"] == "400.00"
    assert summary.json()["refunded_total"] == "150.00"
    assert summary.json()["net_collections"] == "250.00"
