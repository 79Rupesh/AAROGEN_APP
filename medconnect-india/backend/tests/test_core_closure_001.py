"""CORE-CLOSURE-001: Targeted defect regression tests for Finance, Admin, Metrics & Durable Callbacks."""

from __future__ import annotations

from decimal import Decimal
import hashlib
import hmac
import json
import time
import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import text

from app.core.config import settings
from app.core.database import AsyncSessionLocal, set_tenant_context
from app.core.security import hash_password
from app.models.audit import AuditEvent
from app.models.diagnostic import TestCatalog
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.patient import GlobalPatient
from app.models.user import User
from app.services import health_id_v1
from app.services.finance_gateway import SyntheticPaymentGateway, get_synthetic_webhook_secret
from app.services.finance_service import record_captured_payment
from app.services.provider_callbacks import ProviderCallbackPayload, verify_and_record_durable_callback
from session_helpers import issue_test_token


@pytest.mark.asyncio
async def test_synthetic_routes_blocked_and_no_secret_key_fallback(client: AsyncClient, monkeypatch):
    # Secret helper never falls back to SECRET_KEY
    sec = get_synthetic_webhook_secret()
    assert sec != settings.SECRET_KEY.encode("utf-8")

    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    with pytest.raises(RuntimeError):
        get_synthetic_webhook_secret()
    res = await client.post(
        "/api/v1/finance/webhooks/synthetic",
        content=b"{}",
        headers={"X-Webhook-Timestamp": str(int(time.time())), "X-Webhook-Signature": "0" * 64},
    )
    assert res.status_code == 404


@pytest.mark.asyncio
async def test_invoice_concurrency_idempotency_and_reconciliation_exception(client: AsyncClient):
    async with AsyncSessionLocal() as chk:
        if not await chk.scalar(text("SELECT to_regclass('public.finance_reconciliation_exceptions') IS NOT NULL")):
            pytest.skip("Requires 0032_core_closure_001 migration")

    async with AsyncSessionLocal() as db:
        async with db.begin():
            lab = Laboratory(name="Concurrency Lab", code=f"CC{uuid.uuid4().hex[:5]}", license_number=f"LCC-{uuid.uuid4().hex[:6]}", is_active=True)
            gp = GlobalPatient(full_name="CC Patient", permanent_patient_id=health_id_v1.generate())
            db.add_all([lab, gp])
            await db.flush()
            pat = User(email=f"cc_pat_{uuid.uuid4().hex[:6]}@example.in", password_hash=hash_password("Pass123!"), full_name="CC Patient", global_patient_id=gp.id, is_active=True)
            rec = User(email=f"cc_rec_{uuid.uuid4().hex[:6]}@example.in", password_hash=hash_password("Pass123!"), full_name="CC Recep", is_active=True)
            db.add_all([pat, rec])
            await db.flush()
            db.add(LaboratoryMembership(user_id=rec.id, laboratory_id=lab.id, role=LaboratoryRole.RECEPTIONIST, is_active=True))
            await set_tenant_context(db, lab.id)
            db.add(TestCatalog(tenant_id=lab.id, code="CBC", name="CBC", department="HEM", specimen_type="BLOOD", price=Decimal("300.00"), is_active=True))

    pat_h = {"Authorization": f"Bearer {await issue_test_token(subject=str(pat.id))}"}
    rec_h = {"Authorization": f"Bearer {await issue_test_token(subject=str(rec.id))}"}

    # Book 2 orders -> 2 invoices of same amount 300.00
    inv_ids = []
    for _ in range(2):
        b = await client.post(f"/api/v1/patients/me/booking/{lab.id}", json={"request_id": str(uuid.uuid4()), "test_codes": ["CBC"]}, headers=pat_h)
        assert b.status_code == 200
        bill = await client.get(f"/api/v1/laboratories/{lab.id}/billing", headers=rec_h)
        oid = [o["id"] for o in bill.json()["unbilled"] if o["order_number"] == b.json()["order_number"]][0]
        inv = await client.post(f"/api/v1/laboratories/{lab.id}/billing/invoices", json={"order_id": oid, "discount": "0.00", "tax": "0.00"}, headers=rec_h)
        inv_ids.append(inv.json()["id"])

    # Idempotency key bound to invoice_1 must fail on invoice_2 even with same amount
    ikey = f"same-ikey-{uuid.uuid4().hex}"
    po1 = await client.post(f"/api/v1/finance/invoices/{inv_ids[0]}/payment-orders", json={"idempotency_key": ikey, "laboratory_id": str(lab.id)}, headers=pat_h)
    assert po1.status_code == 200
    po_conflict = await client.post(f"/api/v1/finance/invoices/{inv_ids[1]}/payment-orders", json={"idempotency_key": ikey, "laboratory_id": str(lab.id)}, headers=pat_h)
    assert po_conflict.status_code == 409

    # Two concurrent payment orders on invoice 0: first succeeds, second hits invoice lock -> 409 interactive, or reconciliation exception on webhook
    po1b = await client.post(f"/api/v1/finance/invoices/{inv_ids[0]}/payment-orders", json={"idempotency_key": f"k2-{uuid.uuid4().hex}", "laboratory_id": str(lab.id)}, headers=pat_h)
    assert po1b.status_code == 200
    cap1 = await client.post(f"/api/v1/finance/payment-orders/{po1.json()['id']}/verify", params={"laboratory_id": str(lab.id)}, json={"simulated_outcome": "CAPTURED"}, headers=pat_h)
    assert cap1.status_code == 200
    cap2 = await client.post(f"/api/v1/finance/payment-orders/{po1b.json()['id']}/verify", params={"laboratory_id": str(lab.id)}, json={"simulated_outcome": "CAPTURED"}, headers=pat_h)
    assert cap2.status_code == 409

    # Late webhook excess capture enters explicit reconciliation queue
    wh_body = json.dumps({"laboratory_id": str(lab.id), "event_id": f"evt_{uuid.uuid4().hex[:8]}", "provider_order_ref": po1b.json()["provider_order_ref"], "provider_tx_ref": "syn_tx_late", "event_type": "PAYMENT_CAPTURED", "amount_minor": 30000, "currency": "INR"}).encode()
    ts = int(time.time())
    sig = SyntheticPaymentGateway.sign_webhook(wh_body, ts, get_synthetic_webhook_secret())
    wh = await client.post("/api/v1/finance/webhooks/synthetic", content=wh_body, headers={"X-Webhook-Timestamp": str(ts), "X-Webhook-Signature": sig, "Content-Type": "application/json"})
    assert wh.status_code == 200
    async with AsyncSessionLocal() as chk:
        await set_tenant_context(chk, lab.id)
        exc_cnt = await chk.scalar(text("SELECT count(*) FROM finance_reconciliation_exceptions WHERE invoice_id = :inv AND status = 'OPEN'"), {"inv": inv_ids[0]})
        assert exc_cnt == 1


@pytest.mark.asyncio
async def test_admin_ownership_transitions_support_role_and_durable_callback(client: AsyncClient):
    async with AsyncSessionLocal() as chk:
        if not await chk.scalar(text("SELECT to_regclass('public.provider_callback_nonces') IS NOT NULL")):
            pytest.skip("Requires 0032_core_closure_001 migration")

    async with AsyncSessionLocal() as db:
        async with db.begin():
            granter = User(email=f"cc_g_{uuid.uuid4().hex[:6]}@example.in", password_hash=hash_password("Pass123!"), full_name="Granter", is_active=True, is_platform_admin=True)
            admin = User(email=f"cc_a_{uuid.uuid4().hex[:6]}@example.in", password_hash=hash_password("Pass123!"), full_name="Admin", is_active=True, is_platform_admin=True)
            pat = User(email=f"cc_p_{uuid.uuid4().hex[:6]}@example.in", password_hash=hash_password("Pass123!"), full_name="Pat", is_active=True)
            lab = Laboratory(name="Owned Lab", code=f"OL{uuid.uuid4().hex[:5]}", license_number=f"LOL-{uuid.uuid4().hex[:6]}", is_active=False)
            db.add_all([granter, admin, pat, lab])
            await db.flush()
            await db.execute(text("INSERT INTO user_mfa_factors (user_id, secret_encrypted, is_enabled) VALUES (:u, 'TEST_ONLY', true)"), {"u": admin.id})
            for cap in ("LAB_VERIFICATION", "USER_MANAGEMENT"):
                await db.execute(text("INSERT INTO admin_role_grants (user_id, capability, granted_by, reason) VALUES (:u, :c, :g, 'test')"), {"u": admin.id, "c": cap, "g": granter.id})

    adm_tok = await issue_test_token(subject=str(admin.id))
    async with AsyncSessionLocal() as db:
        async with db.begin():
            sid = await db.scalar(text("SELECT id FROM user_sessions WHERE user_id = :u ORDER BY created_at DESC LIMIT 1"), {"u": admin.id})
            db.add(AuditEvent(event_type="MFA_VERIFIED", user_id=admin.id, details={"session_id": str(sid)}))
    adm_h = {"Authorization": f"Bearer {adm_tok}"}
    pat_h = {"Authorization": f"Bearer {await issue_test_token(subject=str(pat.id))}"}

    # Patient cannot submit lab application (403)
    assert (await client.post("/api/v1/admin/laboratories/applications", json={"laboratory_id": str(lab.id), "evidence_ref": "fake"}, headers=pat_h)).status_code == 403
    # Patient cannot spoof DOCTOR support role (403), but PATIENT succeeds & my-tickets returns it
    assert (await client.post("/api/v1/admin/support/tickets", json={"requester_role": "DOCTOR", "category": "BILLING", "subject": "Spoof attempt"}, headers=pat_h)).status_code == 403
    ok_t = await client.post("/api/v1/admin/support/tickets", json={"requester_role": "PATIENT", "category": "BILLING", "subject": "Valid help"}, headers=pat_h)
    assert ok_t.status_code == 200
    my_t = await client.get("/api/v1/admin/support/my-tickets", headers=pat_h)
    assert my_t.status_code == 200 and len(my_t.json()["tickets"]) == 1
    # Modifying platform admin without SECURITY_OPERATIONS rejected (403)
    assert (await client.post(f"/api/v1/admin/users/{granter.id}/status", json={"is_active": False, "reason": "Unauthorized disable"}, headers=adm_h)).status_code == 403

    # Durable callback replay test across fresh DB sessions
    secret = b"t" * 32
    ep = int(time.time())
    nonce = f"nonce-{uuid.uuid4().hex}"
    canon = f"{ep}.{nonce}.provider-test-1.DELIVERED".encode()
    sig = hmac.new(secret, canon, hashlib.sha256).hexdigest()
    payload = ProviderCallbackPayload(provider_id="provider-test-1", status="DELIVERED", epoch=ep, nonce=nonce, signature=sig)
    async with AsyncSessionLocal() as db1:
        async with db1.begin():
            ok1, msg1 = await verify_and_record_durable_callback(db1, payload, secret, now_epoch=ep)
            assert ok1 and msg1 == "VERIFIED"
    async with AsyncSessionLocal() as db2:
        async with db2.begin():
            ok2, msg2 = await verify_and_record_durable_callback(db2, payload, secret, now_epoch=ep)
            assert (not ok2) and msg2 == "REPLAY_DETECTED"
