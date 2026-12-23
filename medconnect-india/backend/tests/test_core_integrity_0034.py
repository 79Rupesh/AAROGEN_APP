"""CORE-INTEGRITY-0034: Regression suite for financial, administrative, and identity-scope remediation."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import hashlib
import hmac
import json
import os
import time
import uuid

import httpx
import jwt as pyjwt
import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.core.database import AsyncSessionLocal, set_tenant_context
from app.core.security import hash_password
from app.main import app
from app.models.audit import AuditEvent
from app.models.diagnostic import OrderStatus, TestOrder
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.patient import GlobalPatient, LabPatientRecord
from app.models.user import User
from app.services import health_id_v1
from app.services.finance_gateway import SyntheticPaymentGateway, get_synthetic_webhook_secret
from app.services.finance_service import JournalLine, post_balanced_journal
from app.services.notifications import FcmHttpTransport
from tests.session_helpers import issue_test_token


async def _enable_and_verify_mfa(user_id: uuid.UUID, token: str) -> None:
    sid = pyjwt.decode(token, options={"verify_signature": False})["session_id"]
    async with AsyncSessionLocal() as db:
        await db.execute(
            text(
                """
                INSERT INTO user_mfa_factors (user_id, secret_encrypted, is_enabled)
                VALUES (:uid, 'TEST_ONLY_SECRET', true)
                ON CONFLICT (user_id) DO UPDATE SET is_enabled = true
                """
            ),
            {"uid": user_id},
        )
        db.add(
            AuditEvent(
                user_id=user_id,
                event_type="MFA_VERIFIED",
                details={"session_id": sid},
                created_at=datetime.now(timezone.utc),
            )
        )
        await db.commit()


async def _require_0034() -> None:
    async with AsyncSessionLocal() as chk:
        ok = await chk.scalar(
            text(
                "SELECT to_regprocedure('public.fn_finance_ledger_no_append_finalized()') IS NOT NULL "
                "AND to_regclass('branch_sandbox.laboratory_branches') IS NOT NULL"
            )
        )
        if not ok:
            if os.environ.get("INTEGRATION_READER"):
                pytest.fail("0034 mandatory trigger function or branch schema missing")
            pytest.skip("Requires 0034_core_integrity_0034 migration")


async def _seed_lab_two_branches_and_patient():
    await _require_0034()
    async with AsyncSessionLocal() as db:
        owner = User(
            email=f"ci34_own_{uuid.uuid4().hex[:6]}@example.in",
            password_hash=hash_password("Pass123!"),
            full_name="Owner",
            is_active=True,
        )
        staff_a = User(
            email=f"ci34_stf_{uuid.uuid4().hex[:6]}@example.in",
            password_hash=hash_password("Pass123!"),
            full_name="StaffA",
            is_active=True,
        )
        gp = GlobalPatient(
            full_name="CI34 Patient",
            permanent_patient_id=health_id_v1.generate(),
        )
        db.add(gp)
        await db.flush()

        patient_user = User(
            email=f"ci34_pat_{uuid.uuid4().hex[:6]}@example.in",
            password_hash=hash_password("Pass123!"),
            full_name="Patient",
            global_patient_id=gp.id,
            is_active=True,
        )
        lab = Laboratory(
            name=f"CI34Lab_{uuid.uuid4().hex[:6]}",
            code=f"C34{uuid.uuid4().hex[:5]}",
            license_number=f"LIC34-{uuid.uuid4().hex[:6]}",
            is_active=True,
        )
        db.add_all([owner, staff_a, patient_user, lab])
        await db.flush()

        db.add_all([
            LaboratoryMembership(user_id=owner.id, laboratory_id=lab.id, role=LaboratoryRole.LAB_ADMIN, is_active=True),
            LaboratoryMembership(user_id=staff_a.id, laboratory_id=lab.id, role=LaboratoryRole.RECEPTIONIST, is_active=True),
        ])

        branch_a = uuid.uuid4()
        branch_b = uuid.uuid4()
        await set_tenant_context(db, lab.id)
        await db.execute(
            text(
                """
                INSERT INTO branch_sandbox.laboratory_branches
                    (id, laboratory_id, code, display_name, status, site_evidence_ref, site_verified, revision, created_at)
                VALUES
                    (:ba, :lid, :ca, 'Branch A', 'ACTIVE', 'SITE-A', true, 1, now()),
                    (:bb, :lid, :cb, 'Branch B', 'ACTIVE', 'SITE-B', true, 1, now())
                """
            ),
            {
                "ba": branch_a,
                "bb": branch_b,
                "lid": lab.id,
                "ca": f"BA{uuid.uuid4().hex[:5]}",
                "cb": f"BB{uuid.uuid4().hex[:5]}",
            },
        )
        await db.execute(
            text(
                """
                INSERT INTO branch_sandbox.owner_tenures
                    (id, laboratory_id, user_id, is_verified, is_active, disputed, evidence_ref, revision, valid_from)
                VALUES (:tid, :lid, :oid, true, true, false, 'CI34-OWN', 1, now())
                """
            ),
            {"tid": uuid.uuid4(), "lid": lab.id, "oid": owner.id},
        )
        await db.execute(
            text(
                """
                INSERT INTO branch_sandbox.branch_memberships
                    (id, laboratory_id, branch_id, user_id, approved_role, status, starts_at, grantor_id, reason, revision)
                VALUES (:mid, :lid, :ba, :uid, 'RECEPTIONIST', 'ACTIVE', now(), :oid, 'Branch A assignment', 1)
                """
            ),
            {"mid": uuid.uuid4(), "lid": lab.id, "ba": branch_a, "uid": staff_a.id, "oid": owner.id},
        )

        lpr = LabPatientRecord(
            tenant_id=lab.id,
            global_patient_id=gp.id,
            lab_mrn=f"MRN-{uuid.uuid4().hex[:6]}",
            full_name_encrypted="CI34_ENC_PATIENT",
        )
        db.add(lpr)
        await db.flush()

        order_a = TestOrder(
            tenant_id=lab.id,
            lab_patient_record_id=lpr.id,
            order_number=f"ORDA-{uuid.uuid4().hex[:6]}",
            status=OrderStatus.PENDING,
            booked_items=[{"code": "CBC", "name": "CBC", "price": "500.00"}],
        )
        order_b = TestOrder(
            tenant_id=lab.id,
            lab_patient_record_id=lpr.id,
            order_number=f"ORDB-{uuid.uuid4().hex[:6]}",
            status=OrderStatus.PENDING,
            booked_items=[{"code": "LFT", "name": "LFT", "price": "600.00"}],
        )
        db.add_all([order_a, order_b])
        await db.flush()

        patient_user_id = patient_user.id
        lab_id_val = lab.id
        gp_id = gp.id
        oa_id, ob_id = order_a.id, order_b.id
        ids = {
            "owner_id": owner.id,
            "staff_a_id": staff_a.id,
            "patient_user_id": patient_user_id,
            "lab_id": lab_id_val,
            "branch_a": branch_a,
            "branch_b": branch_b,
            "order_a_id": oa_id,
            "order_b_id": ob_id,
        }
        await db.commit()

    owner_t = await issue_test_token(str(ids["owner_id"]))
    owner_sid = pyjwt.decode(owner_t, options={"verify_signature": False})["session_id"]
    pat_t = await issue_test_token(str(patient_user_id))
    pat_sid = pyjwt.decode(pat_t, options={"verify_signature": False})["session_id"]
    async with AsyncSessionLocal() as db:
        await set_tenant_context(db, lab_id_val)
        await db.execute(
            text("SELECT set_config('app.actor_id', :uid, true), set_config('app.session_id', :sid, true)"),
            {"uid": str(ids["owner_id"]), "sid": str(owner_sid)},
        )
        await db.execute(
            text(
                """
                INSERT INTO booking_sandbox.sites (lab, site, profile)
                VALUES (:lid, :ba, '{"name":"Branch A"}'::jsonb),
                       (:lid, :bb, '{"name":"Branch B"}'::jsonb)
                """
            ),
            {"lid": lab_id_val, "ba": branch_a, "bb": branch_b},
        )
        await db.execute(
            text("SELECT set_config('app.actor_id', :uid, true), set_config('app.session_id', :sid, true)"),
            {"uid": str(patient_user_id), "sid": str(pat_sid)},
        )
        await db.execute(
            text(
                """
                INSERT INTO booking_sandbox.bookings
                    (id, reference, lab, site, patient, request_id, fingerprint, items, starts, ends, timezone, method, fee, total, status, order_id)
                VALUES
                    (:bka, :refa, :lid, :ba, :pid, :rqa, 'fp-a', '[]'::jsonb, now(), now() + interval '1 hour', 'Asia/Kolkata', 'BRANCH', 0, 500, 'CHECKED_IN', :oa),
                    (:bkb, :refb, :lid, :bb, :pid, :rqb, 'fp-b', '[]'::jsonb, now(), now() + interval '1 hour', 'Asia/Kolkata', 'BRANCH', 0, 600, 'CHECKED_IN', :ob)
                """
            ),
            {
                "bka": uuid.uuid4(),
                "bkb": uuid.uuid4(),
                "refa": f"BK-A-{uuid.uuid4().hex[:6]}",
                "refb": f"BK-B-{uuid.uuid4().hex[:6]}",
                "pid": gp_id,
                "lid": lab_id_val,
                "ba": branch_a,
                "bb": branch_b,
                "rqa": uuid.uuid4(),
                "rqb": uuid.uuid4(),
                "oa": oa_id,
                "ob": ob_id,
            },
        )
        await db.commit()
    return ids


@pytest.mark.asyncio
async def test_issue_invoice_branch_attribution_and_cross_branch_billing_denial():
    ids = await _seed_lab_two_branches_and_patient()
    owner_t = await issue_test_token(str(ids["owner_id"]))
    staff_a_t = await issue_test_token(str(ids["staff_a_id"]))

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8000") as client:
        # Staff assigned only to branch A can issue invoice for branch A order
        ok_a = await client.post(
            f"/api/v1/laboratories/{ids['lab_id']}/billing/invoices",
            headers={"Authorization": f"Bearer {staff_a_t}"},
            json={"order_id": str(ids["order_a_id"])},
        )
        assert ok_a.status_code == 200, ok_a.text
        inv_a_id = ok_a.json()["id"]

        # Staff assigned only to branch A CANNOT issue invoice for branch B order
        deny_b = await client.post(
            f"/api/v1/laboratories/{ids['lab_id']}/billing/invoices",
            headers={"Authorization": f"Bearer {staff_a_t}"},
            json={"order_id": str(ids["order_b_id"])},
        )
        assert deny_b.status_code == 403

        # Owner can issue invoice for branch B order
        ok_b = await client.post(
            f"/api/v1/laboratories/{ids['lab_id']}/billing/invoices",
            headers={"Authorization": f"Bearer {owner_t}"},
            json={"order_id": str(ids["order_b_id"])},
        )
        assert ok_b.status_code == 200, ok_b.text
        inv_b_id = ok_b.json()["id"]

        # Staff A cannot pay or cancel branch B invoice
        pay_deny = await client.post(
            f"/api/v1/laboratories/{ids['lab_id']}/billing/invoices/{inv_b_id}/payments",
            headers={"Authorization": f"Bearer {staff_a_t}"},
            json={"request_id": str(uuid.uuid4()), "amount": 100, "mode": "CASH"},
        )
        assert pay_deny.status_code == 403

        cancel_deny = await client.post(
            f"/api/v1/laboratories/{ids['lab_id']}/billing/invoices/{inv_b_id}/cancel",
            headers={"Authorization": f"Bearer {staff_a_t}"},
            json={"reason": "Unauthorized branch attempt"},
        )
        assert cancel_deny.status_code == 403

    async with AsyncSessionLocal() as db:
        await set_tenant_context(db, ids["lab_id"])
        row_a = (
            await db.execute(text("SELECT branch_id FROM lab_invoices WHERE id = :iid"), {"iid": uuid.UUID(inv_a_id)})
        ).mappings().one()
        row_b = (
            await db.execute(text("SELECT branch_id FROM lab_invoices WHERE id = :iid"), {"iid": uuid.UUID(inv_b_id)})
        ).mappings().one()
        assert row_a["branch_id"] == ids["branch_a"]
        assert row_b["branch_id"] == ids["branch_b"]


@pytest.mark.asyncio
async def test_idempotent_payment_order_retry_after_paid_and_concurrent_record_payment():
    ids = await _seed_lab_two_branches_and_patient()
    owner_t = await issue_test_token(str(ids["owner_id"]))
    pat_t = await issue_test_token(str(ids["patient_user_id"]))

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8000") as client:
        inv_res = await client.post(
            f"/api/v1/laboratories/{ids['lab_id']}/billing/invoices",
            headers={"Authorization": f"Bearer {owner_t}"},
            json={"order_id": str(ids["order_a_id"])},
        )
        assert inv_res.status_code == 200, inv_res.text
        inv_id = inv_res.json()["id"]

        ikey = f"idem-retry-{uuid.uuid4().hex[:8]}"
        po1 = await client.post(
            f"/api/v1/finance/invoices/{inv_id}/payment-orders",
            headers={"Authorization": f"Bearer {pat_t}"},
            json={"idempotency_key": ikey, "laboratory_id": str(ids["lab_id"])},
        )
        assert po1.status_code == 200, po1.text
        po1_id = po1.json()["id"]

        cap = await client.post(
            f"/api/v1/finance/payment-orders/{po1_id}/verify?laboratory_id={ids['lab_id']}",
            headers={"Authorization": f"Bearer {pat_t}"},
            json={"simulated_outcome": "CAPTURED"},
        )
        assert cap.status_code == 200
        assert cap.json()["status"] == "CAPTURED"

        # A delayed response cannot report FAILED for an already captured order.
        stale = await client.post(
            f"/api/v1/finance/payment-orders/{po1_id}/verify?laboratory_id={ids['lab_id']}",
            headers={"Authorization": f"Bearer {pat_t}"},
            json={"simulated_outcome": "FAILED"},
        )
        assert stale.status_code == 409

        # Retry with SAME idempotency_key after invoice is already paid -> returns existing order
        po_retry = await client.post(
            f"/api/v1/finance/invoices/{inv_id}/payment-orders",
            headers={"Authorization": f"Bearer {pat_t}"},
            json={"idempotency_key": ikey, "laboratory_id": str(ids["lab_id"])},
        )
        assert po_retry.status_code == 200, po_retry.text
        assert po_retry.json()["id"] == po1_id

        # New idempotency_key on already-paid invoice -> rejected 409
        po_new = await client.post(
            f"/api/v1/finance/invoices/{inv_id}/payment-orders",
            headers={"Authorization": f"Bearer {pat_t}"},
            json={"idempotency_key": f"new-{uuid.uuid4().hex[:6]}", "laboratory_id": str(ids["lab_id"])},
        )
        assert po_new.status_code == 409

        # Concurrent manual payments on branch B invoice do not deadlock or overpay
        inv_b_res = await client.post(
            f"/api/v1/laboratories/{ids['lab_id']}/billing/invoices",
            headers={"Authorization": f"Bearer {owner_t}"},
            json={"order_id": str(ids["order_b_id"])},
        )
        assert inv_b_res.status_code == 200
        inv_b_id = inv_b_res.json()["id"]

        r1, r2 = await asyncio.gather(
            client.post(
                f"/api/v1/laboratories/{ids['lab_id']}/billing/invoices/{inv_b_id}/payments",
                headers={"Authorization": f"Bearer {owner_t}"},
                json={"request_id": str(uuid.uuid4()), "amount": 600, "mode": "CASH"},
            ),
            client.post(
                f"/api/v1/laboratories/{ids['lab_id']}/billing/invoices/{inv_b_id}/payments",
                headers={"Authorization": f"Bearer {owner_t}"},
                json={"request_id": str(uuid.uuid4()), "amount": 600, "mode": "UPI"},
            ),
        )
        statuses = sorted([r1.status_code, r2.status_code])
        assert statuses in ([200, 409], [200, 422]), f"Expected [200, 409/422], got {statuses}: {r1.text} | {r2.text}"


@pytest.mark.asyncio
async def test_synthetic_webhook_durable_events_and_reconciliation_outcomes():
    ids = await _seed_lab_two_branches_and_patient()
    owner_t = await issue_test_token(str(ids["owner_id"]))
    pat_t = await issue_test_token(str(ids["patient_user_id"]))

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8000") as client:
        inv_res = await client.post(
            f"/api/v1/laboratories/{ids['lab_id']}/billing/invoices",
            headers={"Authorization": f"Bearer {owner_t}"},
            json={"order_id": str(ids["order_a_id"])},
        )
        inv_id = inv_res.json()["id"]

        po1 = await client.post(
            f"/api/v1/finance/invoices/{inv_id}/payment-orders",
            headers={"Authorization": f"Bearer {pat_t}"},
            json={"idempotency_key": f"wh1-{uuid.uuid4().hex[:6]}", "laboratory_id": str(ids["lab_id"])},
        )
        po2 = await client.post(
            f"/api/v1/finance/invoices/{inv_id}/payment-orders",
            headers={"Authorization": f"Bearer {pat_t}"},
            json={"idempotency_key": f"wh2-{uuid.uuid4().hex[:6]}", "laboratory_id": str(ids["lab_id"])},
        )
        assert po1.status_code == 200 and po2.status_code == 200
        po1_ref = po1.json()["provider_order_ref"]
        po2_ref = po2.json()["provider_order_ref"]

        secret = get_synthetic_webhook_secret()

        def _sign(body_dict: dict) -> tuple[bytes, str, str]:
            ts = int(time.time())
            raw = json.dumps(body_dict, separators=(",", ":")).encode("utf-8")
            sig = SyntheticPaymentGateway.sign_webhook(raw, ts, secret)
            return raw, str(ts), sig

        # 1. Valid CAPTURED callback
        p1 = {
            "laboratory_id": str(ids["lab_id"]),
            "event_id": f"EVT-{uuid.uuid4().hex[:8]}",
            "provider_order_ref": po1_ref,
            "provider_tx_ref": f"TX-{uuid.uuid4().hex[:8]}",
            "event_type": "PAYMENT_CAPTURED",
            "amount_minor": 50000,
            "currency": "INR",
        }
        raw1, ts1, sig1 = _sign(p1)
        w1 = await client.post(
            "/api/v1/finance/webhooks/synthetic",
            content=raw1,
            headers={
                "Content-Type": "application/json",
                "X-Webhook-Timestamp": ts1,
                "X-Webhook-Signature": sig1,
            },
        )
        assert w1.status_code == 200, w1.text

        # 2. Second order captured on already-paid invoice -> RECONCILIATION_REQUIRED persisted
        p2 = {
            "laboratory_id": str(ids["lab_id"]),
            "event_id": f"EVT-{uuid.uuid4().hex[:8]}",
            "provider_order_ref": po2_ref,
            "provider_tx_ref": f"TX-{uuid.uuid4().hex[:8]}",
            "event_type": "PAYMENT_CAPTURED",
            "amount_minor": 50000,
            "currency": "INR",
        }
        raw2, ts2, sig2 = _sign(p2)
        w2 = await client.post(
            "/api/v1/finance/webhooks/synthetic",
            content=raw2,
            headers={
                "Content-Type": "application/json",
                "X-Webhook-Timestamp": ts2,
                "X-Webhook-Signature": sig2,
            },
        )
        assert w2.status_code == 200, w2.text
        assert w2.json()["accepted"] is True

    async with AsyncSessionLocal() as db:
        await set_tenant_context(db, ids["lab_id"])
        ev = (
            await db.execute(
                text("SELECT event_type FROM finance_payment_events WHERE provider_event_id = :tx"),
                {"tx": p2["event_id"]},
            )
        ).scalar_one_or_none()
        assert ev == "PAYMENT_CAPTURED"
        exc_cnt = (
            await db.execute(
                text("SELECT count(*) FROM finance_reconciliation_exceptions WHERE tenant_id = :lid"),
                {"lid": ids["lab_id"]},
            )
        ).scalar_one()
        assert exc_cnt >= 1


@pytest.mark.asyncio
async def test_ledger_finalized_journal_append_and_duplicate_business_line_blocked():
    ids = await _seed_lab_two_branches_and_patient()
    ref_id = uuid.uuid4()
    async with AsyncSessionLocal() as db:
        await set_tenant_context(db, ids["lab_id"])
        jid = await post_balanced_journal(
            db,
            tenant_id=ids["lab_id"],
            reference_type="TEST_LEDGER_34",
            reference_id=ref_id,
            created_by=ids["owner_id"],
            lines=[
                JournalLine("PAYMENT_RECEIPT", "1010_CLEARING_GATEWAY", 1000, 0, "Debit"),
                JournalLine("INVOICE_RECEIVABLE", "1200_ACCOUNTS_RECEIVABLE", 0, 1000, "Credit"),
            ],
        )
        await db.commit()

    # Attempt to append to finalized journal_id -> blocked by trigger
    async with AsyncSessionLocal() as db:
        await set_tenant_context(db, ids["lab_id"])
        with pytest.raises(DBAPIError):
            await db.execute(
                text(
                    """
                    INSERT INTO finance_ledger_entries
                        (tenant_id, journal_id, entry_type, account_code, debit_minor, credit_minor, currency, reference_type, reference_id, description, created_by)
                    VALUES
                        (:lid, :jid, 'ADJUSTMENT', '1010_CLEARING_GATEWAY', 100, 0, 'INR', 'TEST_LEDGER_34', :rid, 'Extra', :uid)
                    """
                ),
                {
                    "jid": jid,
                    "lid": ids["lab_id"],
                    "rid": uuid.uuid4(),
                    "uid": ids["owner_id"],
                },
            )
            await db.commit()
        await db.rollback()

    # Attempt duplicate business line -> blocked by unique index
    async with AsyncSessionLocal() as db:
        await set_tenant_context(db, ids["lab_id"])
        with pytest.raises(DBAPIError):
            await post_balanced_journal(
                db,
                tenant_id=ids["lab_id"],
                reference_type="TEST_LEDGER_34",
                reference_id=ref_id,
                created_by=ids["owner_id"],
                lines=[
                    JournalLine("PAYMENT_RECEIPT", "1010_CLEARING_GATEWAY", 1000, 0, "Debit"),
                    JournalLine("INVOICE_RECEIVABLE", "1200_ACCOUNTS_RECEIVABLE", 0, 1000, "Credit"),
                ],
            )
            await db.commit()
        await db.rollback()


@pytest.mark.asyncio
async def test_settlement_cross_branch_duplicate_and_reconciled_status():
    ids = await _seed_lab_two_branches_and_patient()
    owner_t = await issue_test_token(str(ids["owner_id"]))
    pat_t = await issue_test_token(str(ids["patient_user_id"]))
    await _enable_and_verify_mfa(ids["owner_id"], owner_t)

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8000") as client:
        inv_a = await client.post(
            f"/api/v1/laboratories/{ids['lab_id']}/billing/invoices",
            headers={"Authorization": f"Bearer {owner_t}"},
            json={"order_id": str(ids["order_a_id"])},
        )
        inv_b = await client.post(
            f"/api/v1/laboratories/{ids['lab_id']}/billing/invoices",
            headers={"Authorization": f"Bearer {owner_t}"},
            json={"order_id": str(ids["order_b_id"])},
        )
        po_a = await client.post(
            f"/api/v1/finance/invoices/{inv_a.json()['id']}/payment-orders",
            headers={"Authorization": f"Bearer {pat_t}"},
            json={"idempotency_key": f"sa-{uuid.uuid4().hex[:6]}", "laboratory_id": str(ids["lab_id"])},
        )
        po_b = await client.post(
            f"/api/v1/finance/invoices/{inv_b.json()['id']}/payment-orders",
            headers={"Authorization": f"Bearer {pat_t}"},
            json={"idempotency_key": f"sb-{uuid.uuid4().hex[:6]}", "laboratory_id": str(ids["lab_id"])},
        )
        cap_a = await client.post(
            f"/api/v1/finance/payment-orders/{po_a.json()['id']}/verify?laboratory_id={ids['lab_id']}",
            headers={"Authorization": f"Bearer {pat_t}"},
            json={"simulated_outcome": "CAPTURED"},
        )
        cap_b = await client.post(
            f"/api/v1/finance/payment-orders/{po_b.json()['id']}/verify?laboratory_id={ids['lab_id']}",
            headers={"Authorization": f"Bearer {pat_t}"},
            json={"simulated_outcome": "CAPTURED"},
        )
        my_pos = await client.get(
            "/api/v1/finance/patients/me/payment-orders",
            headers={"Authorization": f"Bearer {pat_t}"},
        )
        assert my_pos.status_code == 200
        po_map = {item["id"]: item["provider_tx_ref"] for item in my_pos.json()}
        tx_a = po_map[po_a.json()["id"]]
        tx_b = po_map[po_b.json()["id"]]

        # Cross-branch settlement import rejected
        cross = await client.post(
            f"/api/v1/finance/laboratories/{ids['lab_id']}/settlements/import?branch_id={ids['branch_a']}",
            headers={"Authorization": f"Bearer {owner_t}"},
            json={
                "settlement_date": "2026-12-19",
                "batch_ref": f"BATCH-X-{uuid.uuid4().hex[:6]}",
                "items": [{"provider_tx_ref": tx_b, "settled_amount": 600}],
            },
        )
        assert cross.status_code in (403, 409), cross.text

        # Branch A import with one mismatch -> DISCREPANCY
        imp = await client.post(
            f"/api/v1/finance/laboratories/{ids['lab_id']}/settlements/import?branch_id={ids['branch_a']}",
            headers={"Authorization": f"Bearer {owner_t}"},
            json={
                "settlement_date": "2026-12-19",
                "batch_ref": f"BATCH-A-{uuid.uuid4().hex[:6]}",
                "items": [{"provider_tx_ref": tx_a, "settled_amount": 490}],
            },
        )
        assert imp.status_code == 200, imp.text
        batch_id = imp.json()["batch_id"]
        assert imp.json()["status"] == "DISCREPANCY"

        # Resolve discrepancy -> batch becomes RECONCILED
        batches = await client.get(
            f"/api/v1/finance/laboratories/{ids['lab_id']}/settlements",
            headers={"Authorization": f"Bearer {owner_t}"},
        )
        item_id = next(
            it["id"]
            for it in batches.json()["items"]
            if it["batch_id"] == batch_id
        )
        res_ok = await client.post(
            f"/api/v1/finance/laboratories/{ids['lab_id']}/settlements/items/{item_id}/resolve",
            headers={"Authorization": f"Bearer {owner_t}"},
            json={"resolution_note": "Gateway fee verified"},
        )
        assert res_ok.status_code == 200, res_ok.text
        assert res_ok.json()["batch_status"] == "RECONCILED"

        # Duplicate settlement of tx_a in a new batch -> 409
        dup = await client.post(
            f"/api/v1/finance/laboratories/{ids['lab_id']}/settlements/import?branch_id={ids['branch_a']}",
            headers={"Authorization": f"Bearer {owner_t}"},
            json={
                "settlement_date": "2026-12-19",
                "batch_ref": f"BATCH-DUP-{uuid.uuid4().hex[:6]}",
                "items": [{"provider_tx_ref": tx_a, "settled_amount": 500}],
            },
        )
        assert dup.status_code == 409


@pytest.mark.asyncio
async def test_admin_branch_verification_real_branch_and_doctor_state_machine():
    await _require_0034()
    async with AsyncSessionLocal() as db:
        adm1 = User(
            email=f"ci34_adm1_{uuid.uuid4().hex[:6]}@example.in",
            password_hash=hash_password("Pass123!"),
            full_name="Adm1",
            is_platform_admin=True,
            is_active=True,
        )
        adm2 = User(
            email=f"ci34_adm2_{uuid.uuid4().hex[:6]}@example.in",
            password_hash=hash_password("Pass123!"),
            full_name="Adm2",
            is_platform_admin=True,
            is_active=True,
        )
        lab_usr = User(
            email=f"ci34_lusr_{uuid.uuid4().hex[:6]}@example.in",
            password_hash=hash_password("Pass123!"),
            full_name="LabUsr",
            is_active=True,
        )
        doc_usr = User(
            email=f"ci34_dusr_{uuid.uuid4().hex[:6]}@example.in",
            password_hash=hash_password("Pass123!"),
            full_name="DocUsr",
            is_doctor=True,
            is_active=True,
        )
        lab = Laboratory(
            name=f"CI34AdmLab_{uuid.uuid4().hex[:6]}",
            code=f"AL{uuid.uuid4().hex[:6]}",
            license_number=f"LICA-{uuid.uuid4().hex[:6]}",
            is_active=True,
        )
        db.add_all([adm1, adm2, lab_usr, doc_usr, lab])
        await db.flush()
        db.add(LaboratoryMembership(user_id=lab_usr.id, laboratory_id=lab.id, role=LaboratoryRole.LAB_ADMIN, is_active=True))
        await db.execute(
            text(
                """
                INSERT INTO admin_role_grants (user_id, capability, granted_by, reason)
                VALUES (:a1, 'BRANCH_VERIFICATION', :a2, 'Test'),
                       (:a1, 'DOCTOR_VERIFICATION', :a2, 'Test')
                """
            ),
            {"a1": adm1.id, "a2": adm2.id},
        )
        real_branch = uuid.uuid4()
        await set_tenant_context(db, lab.id)
        await db.execute(
            text(
                """
                INSERT INTO branch_sandbox.laboratory_branches
                    (id, laboratory_id, code, display_name, status, site_evidence_ref, site_verified, revision, created_at)
                VALUES (:bid, :lid, :bc, 'Verify Site', 'INACTIVE', 'NABL-SITE', false, 1, now())
                """
            ),
            {"bid": real_branch, "lid": lab.id, "bc": f"VS{uuid.uuid4().hex[:5]}"},
        )
        adm1_id, lab_usr_id, doc_usr_id, lab_id = adm1.id, lab_usr.id, doc_usr.id, lab.id
        await db.commit()

    adm1_t = await issue_test_token(str(adm1_id))
    lab_t = await issue_test_token(str(lab_usr_id))
    doc_t = await issue_test_token(str(doc_usr_id))
    await _enable_and_verify_mfa(adm1_id, adm1_t)

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8000") as client:
        # Unknown branch -> 404
        bad_br = await client.post(
            "/api/v1/admin/branches/applications",
            headers={"Authorization": f"Bearer {lab_t}"},
            json={"laboratory_id": str(lab_id), "branch_id": str(uuid.uuid4()), "evidence_ref": "NABL-404"},
        )
        assert bad_br.status_code == 404

        # Real branch submit -> duplicate blocked -> APPROVE -> SUSPEND
        sub1 = await client.post(
            "/api/v1/admin/branches/applications",
            headers={"Authorization": f"Bearer {lab_t}"},
            json={"laboratory_id": str(lab_id), "branch_id": str(real_branch), "evidence_ref": "NABL-REAL"},
        )
        assert sub1.status_code == 200
        app_id = sub1.json()["id"]

        sub_dup = await client.post(
            "/api/v1/admin/branches/applications",
            headers={"Authorization": f"Bearer {lab_t}"},
            json={"laboratory_id": str(lab_id), "branch_id": str(real_branch), "evidence_ref": "NABL-DUP"},
        )
        assert sub_dup.status_code == 409

        dec_app = await client.post(
            f"/api/v1/admin/branches/applications/{app_id}/decide",
            headers={"Authorization": f"Bearer {adm1_t}"},
            json={"action": "APPROVED", "decision_note": "Verified site"},
        )
        assert dec_app.status_code == 200

        dec_susp = await client.post(
            f"/api/v1/admin/branches/applications/{app_id}/decide",
            headers={"Authorization": f"Bearer {adm1_t}"},
            json={"action": "SUSPENDED", "decision_note": "Temporary audit hold"},
        )
        assert dec_susp.status_code == 200

        # Doctor application duplicate + stale decision rejection
        d_sub = await client.post(
            "/api/v1/admin/doctors/applications",
            headers={"Authorization": f"Bearer {doc_t}"},
            json={"doctor_user_id": str(doc_usr_id), "nmc_registration_ref": f"NMC-{uuid.uuid4().hex[:6]}"},
        )
        assert d_sub.status_code == 200, d_sub.text
        d_id = d_sub.json()["id"]

        d_dup = await client.post(
            "/api/v1/admin/doctors/applications",
            headers={"Authorization": f"Bearer {doc_t}"},
            json={"doctor_user_id": str(doc_usr_id), "nmc_registration_ref": f"NMC-{uuid.uuid4().hex[:6]}"},
        )
        assert d_dup.status_code == 409

        d_ok = await client.post(
            f"/api/v1/admin/doctors/applications/{d_id}/decide",
            headers={"Authorization": f"Bearer {adm1_t}"},
            json={"action": "VERIFIED", "decision_note": "Verified credentials"},
        )
        assert d_ok.status_code == 200, d_ok.text

        # Stale VERIFIED -> VERIFIED again blocked
        d_stale = await client.post(
            f"/api/v1/admin/doctors/applications/{d_id}/decide",
            headers={"Authorization": f"Bearer {adm1_t}"},
            json={"action": "VERIFIED", "decision_note": "Stale replay"},
        )
        assert d_stale.status_code == 409

    async with AsyncSessionLocal() as db:
        await set_tenant_context(db, lab_id)
        br_row = (
            await db.execute(
                text("SELECT status, site_verified FROM branch_sandbox.laboratory_branches WHERE id = :bid"),
                {"bid": real_branch},
            )
        ).mappings().one()
        assert br_row["status"] == "SUSPENDED"
        assert br_row["site_verified"] is False


def test_fcm_http_transport_is_synthetic_only():
    assert FcmHttpTransport.is_synthetic_only is True
