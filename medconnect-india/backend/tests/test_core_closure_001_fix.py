"""CORE-CLOSURE-001-FIX: Comprehensive regression tests for financial concurrency, branch isolation, ledger triggers, refund MFA, admin DB auth, metrics, and FCM transport."""

from __future__ import annotations

import asyncio
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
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

from app.core.config import settings
from app.services import health_id_v1
from app.core.database import AsyncSessionLocal, set_tenant_context
from app.core.security import hash_password
from app.main import app
from app.models.diagnostic import TestOrder
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.patient import GlobalPatient, LabPatientRecord
from app.models.audit import AuditEvent
from app.models.user import User
from app.services.audit import record_audit_event
from app.services.finance_gateway import get_synthetic_webhook_secret
from app.services.finance_service import JournalLine, post_balanced_journal, record_captured_payment
from app.services.notifications import FcmHttpTransport
from app.services.provider_callbacks import ProviderCallbackPayload, verify_and_record_durable_callback
from tests.session_helpers import issue_test_token


async def _enable_and_verify_mfa(user_id: uuid.UUID, token: str, *, minutes_ago: int = 0) -> None:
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
        ev_time = datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)
        db.add(
            AuditEvent(
                user_id=user_id,
                event_type="MFA_VERIFIED",
                details={"session_id": sid},
                created_at=ev_time,
            )
        )
        await db.commit()


async def _require_0033() -> None:
    async with AsyncSessionLocal() as chk:
        ok = await chk.scalar(
            text(
                "SELECT to_regclass('public.finance_ledger_entries') IS NOT NULL "
                "AND to_regclass('branch_sandbox.laboratory_branches') IS NOT NULL"
            )
        )
        if not ok:
            pytest.skip("Requires 0033_core_closure_001_fix migration")


@pytest.mark.asyncio
async def test_ledger_triggers_immutability_and_balance():
    await _require_0033()
    async with AsyncSessionLocal() as db:
        lab = Laboratory(name=f"LedgerLab_{uuid.uuid4().hex[:6]}", code=f"LD{uuid.uuid4().hex[:6]}", license_number=f"LIC-{uuid.uuid4().hex[:6]}", is_active=True)
        actor = User(
            email=f"led_act_{uuid.uuid4().hex[:6]}@example.in",
            password_hash=hash_password("Pass123!"),
            full_name="Ledger Actor",
            is_active=True,
        )
        db.add_all([lab, actor])
        await db.flush()
        lab_id, actor_id = lab.id, actor.id
        await db.commit()
        await set_tenant_context(db, lab_id)

        # Unbalanced single-line insert must fail at commit via deferred constraint trigger
        jid_bad = uuid.uuid4()
        await db.execute(
            text(
                """
                INSERT INTO finance_ledger_entries (
                    tenant_id, journal_id, entry_type, account_code,
                    debit_minor, credit_minor, currency, reference_type,
                    reference_id, description, created_by
                ) VALUES (
                    :lab, :jid, 'PAYMENT_RECEIPT', '1010_CLEARING_GATEWAY',
                    5000, 0, 'INR', 'TEST_UNBALANCED', :ref, 'Unbalanced test', :uid
                )
                """
            ),
            {"lab": lab_id, "jid": jid_bad, "ref": uuid.uuid4(), "uid": actor_id},
        )
        with pytest.raises(Exception):
            await db.commit()
        await db.rollback()

        # Valid balanced journal commits cleanly
        await set_tenant_context(db, lab_id)
        jid_ok = await post_balanced_journal(
            db,
            tenant_id=lab_id,
            reference_type="TEST_BALANCED",
            reference_id=uuid.uuid4(),
            created_by=actor_id,
            lines=[
                JournalLine("PAYMENT_RECEIPT", "1010_CLEARING_GATEWAY", 5000, 0, "Balanced debit"),
                JournalLine("INVOICE_RECEIVABLE", "1200_ACCOUNTS_RECEIVABLE", 0, 5000, "Balanced credit"),
            ],
        )
        await db.commit()

        # Immutability trigger blocks UPDATE and DELETE
        await set_tenant_context(db, lab_id)
        with pytest.raises(Exception):
            await db.execute(
                text("UPDATE finance_ledger_entries SET debit_minor = 1 WHERE journal_id = :jid"),
                {"jid": jid_ok},
            )
        await db.rollback()

        await set_tenant_context(db, lab_id)
        with pytest.raises(Exception):
            await db.execute(
                text("DELETE FROM finance_ledger_entries WHERE journal_id = :jid"),
                {"jid": jid_ok},
            )
        await db.rollback()


@pytest.mark.asyncio
async def test_branch_isolation_and_refund_mfa_governance():
    await _require_0033()
    async with AsyncSessionLocal() as db:
        lab_a = Laboratory(name=f"BranchFinA_{uuid.uuid4().hex[:6]}", code=f"BA{uuid.uuid4().hex[:6]}", license_number=f"LICA-{uuid.uuid4().hex[:6]}", is_active=True)
        lab_b = Laboratory(name=f"BranchFinB_{uuid.uuid4().hex[:6]}", code=f"BB{uuid.uuid4().hex[:6]}", license_number=f"LICB-{uuid.uuid4().hex[:6]}", is_active=True)
        owner = User(email=f"bf_own_{uuid.uuid4().hex[:6]}@example.in", password_hash=hash_password("Pass123!"), full_name="Owner", is_active=True)
        ba1 = User(email=f"bf_ba1_{uuid.uuid4().hex[:6]}@example.in", password_hash=hash_password("Pass123!"), full_name="BA1", is_active=True)
        ba2 = User(email=f"bf_ba2_{uuid.uuid4().hex[:6]}@example.in", password_hash=hash_password("Pass123!"), full_name="BA2", is_active=True)
        rec1 = User(email=f"bf_rec1_{uuid.uuid4().hex[:6]}@example.in", password_hash=hash_password("Pass123!"), full_name="Rec1", is_active=True)
        gp = GlobalPatient(permanent_patient_id=health_id_v1.generate(), full_name="Pat Branch")
        db.add_all([lab_a, lab_b, owner, ba1, ba2, rec1, gp])
        await db.flush()
        pat = User(email=f"bf_pat_{uuid.uuid4().hex[:6]}@example.in", password_hash=hash_password("Pass123!"), full_name="Pat", global_patient_id=gp.id, is_active=True)
        db.add(pat)
        await db.flush()

        db.add_all(
            [
                LaboratoryMembership(user_id=owner.id, laboratory_id=lab_a.id, role=LaboratoryRole.LAB_ADMIN, is_active=True),
                LaboratoryMembership(user_id=ba1.id, laboratory_id=lab_a.id, role=LaboratoryRole.LAB_ADMIN, is_active=True),
                LaboratoryMembership(user_id=ba2.id, laboratory_id=lab_a.id, role=LaboratoryRole.LAB_ADMIN, is_active=True),
                LaboratoryMembership(user_id=rec1.id, laboratory_id=lab_a.id, role=LaboratoryRole.RECEPTIONIST, is_active=True),
            ]
        )
        await db.flush()

        br1 = uuid.uuid4()
        br2 = uuid.uuid4()
        await set_tenant_context(db, lab_a.id)
        has_branch_schema = await db.scalar(text("SELECT to_regclass('branch_sandbox.laboratory_branches') IS NOT NULL"))
        if has_branch_schema:
            await db.execute(
                text(
                    """
                    INSERT INTO branch_sandbox.laboratory_branches (id, laboratory_id, code, display_name, status, site_evidence_ref, site_verified, revision, created_at)
                    VALUES (:b1, :lab, 'BR1', 'Branch 1', 'ACTIVE', 'EV1', true, 1, now()),
                           (:b2, :lab, 'BR2', 'Branch 2', 'ACTIVE', 'EV2', true, 1, now())
                    """
                ),
                {"b1": br1, "b2": br2, "lab": lab_a.id},
            )
            await db.execute(
                text(
                    """
                    INSERT INTO branch_sandbox.branch_memberships (id, laboratory_id, branch_id, user_id, approved_role, status, starts_at, grantor_id, reason, revision)
                    VALUES (:m1, :lab, :b1, :ba1, 'BRANCH_ADMIN', 'ACTIVE', now(), :own, 'Test assignment', 1),
                           (:m2, :lab, :b2, :ba2, 'BRANCH_ADMIN', 'ACTIVE', now(), :own, 'Test assignment', 1),
                           (:m3, :lab, :b1, :rec1, 'RECEPTIONIST', 'ACTIVE', now(), :own, 'Test assignment', 1)
                    """
                ),
                {
                    "m1": uuid.uuid4(),
                    "m2": uuid.uuid4(),
                    "m3": uuid.uuid4(),
                    "lab": lab_a.id,
                    "b1": br1,
                    "b2": br2,
                    "ba1": ba1.id,
                    "ba2": ba2.id,
                    "rec1": rec1.id,
                    "own": owner.id,
                },
            )

        lpr = LabPatientRecord(tenant_id=lab_a.id, global_patient_id=gp.id, lab_mrn=f"MRN-{uuid.uuid4().hex[:8]}", full_name_encrypted="TEST_ENC_NAME")
        db.add(lpr)
        await db.flush()
        ord1 = TestOrder(tenant_id=lab_a.id, lab_patient_record_id=lpr.id, order_number=f"ORD-B1-{uuid.uuid4().hex[:6]}")
        ord2 = TestOrder(tenant_id=lab_a.id, lab_patient_record_id=lpr.id, order_number=f"ORD-B2-{uuid.uuid4().hex[:6]}")
        db.add_all([ord1, ord2])
        await db.flush()
        inv1_id = await db.scalar(
            text(
                """
                INSERT INTO lab_invoices (tenant_id, branch_id, order_id, items, subtotal, discount, tax)
                VALUES (:lab, :br, :ord, '[]'::jsonb, 500.00, 0.00, 0.00)
                RETURNING id
                """
            ),
            {"lab": lab_a.id, "br": br1, "ord": ord1.id},
        )
        inv2_id = await db.scalar(
            text(
                """
                INSERT INTO lab_invoices (tenant_id, branch_id, order_id, items, subtotal, discount, tax)
                VALUES (:lab, :br, :ord, '[]'::jsonb, 700.00, 0.00, 0.00)
                RETURNING id
                """
            ),
            {"lab": lab_a.id, "br": br2, "ord": ord2.id},
        )
        lab_a_id = lab_a.id
        pat_id, owner_id, ba1_id, ba2_id, rec1_id = pat.id, owner.id, ba1.id, ba2.id, rec1.id
        await db.commit()

    pat_t = await issue_test_token(str(pat_id))
    own_t = await issue_test_token(str(owner_id))
    ba1_t = await issue_test_token(str(ba1_id))
    ba2_t = await issue_test_token(str(ba2_id))
    rec1_t = await issue_test_token(str(rec1_id))

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8000") as client:
        # Patient creates & captures payment on inv1 (Branch 1)
        po = await client.post(
            f"/api/v1/finance/invoices/{inv1_id}/payment-orders",
            headers={"Authorization": f"Bearer {pat_t}"},
            json={"idempotency_key": f"br1-{uuid.uuid4()}", "laboratory_id": str(lab_a.id)},
        )
        assert po.status_code == 200
        po_id = po.json()["id"]
        ver = await client.post(
            f"/api/v1/finance/payment-orders/{po_id}/verify",
            params={"laboratory_id": str(lab_a.id)},
            headers={"Authorization": f"Bearer {pat_t}"},
            json={"simulated_outcome": "CAPTURED"},
        )
        assert ver.status_code == 200

        # Patient can view their payment orders and request a refund
        my_pos = await client.get("/api/v1/finance/patients/me/payment-orders", headers={"Authorization": f"Bearer {pat_t}"})
        assert my_pos.status_code == 200 and any(x["id"] == po_id for x in my_pos.json())

        pat_rf = await client.post(
            f"/api/v1/finance/patients/me/invoices/{inv1_id}/refunds",
            params={"laboratory_id": str(lab_a.id)},
            headers={"Authorization": f"Bearer {pat_t}"},
            json={"idempotency_key": f"prf-{uuid.uuid4()}", "payment_order_id": po_id, "amount": "100.00", "reason": "Patient cancellation"},
        )
        assert pat_rf.status_code == 200
        rf_id = pat_rf.json()["id"]

        my_rfs = await client.get("/api/v1/finance/patients/me/refunds", headers={"Authorization": f"Bearer {pat_t}"})
        assert my_rfs.status_code == 200 and any(x["id"] == rf_id for x in my_rfs.json())

        if has_branch_schema:
            # BA2 (Branch 2) cannot see Branch 1 invoice, ledger, or review Branch 1 refund
            ba2_invs = await client.get(f"/api/v1/finance/laboratories/{lab_a.id}/invoices", headers={"Authorization": f"Bearer {ba2_t}"})
            assert ba2_invs.status_code == 200
            assert all(x["id"] != str(inv1_id) for x in ba2_invs.json()["invoices"])

            ba2_cross = await client.get(
                f"/api/v1/finance/laboratories/{lab_a.id}/ledger",
                params={"branch_id": str(br1)},
                headers={"Authorization": f"Bearer {ba2_t}"},
            )
            assert ba2_cross.status_code == 403

            ba2_rev = await client.post(
                f"/api/v1/finance/refunds/{rf_id}/review",
                params={"laboratory_id": str(lab_a.id)},
                headers={"Authorization": f"Bearer {ba2_t}"},
                json={"action": "UNDER_REVIEW", "decision_note": "Cross-branch review"},
            )
            assert ba2_rev.status_code == 403

        # BA1 (Branch 1) reviews the refund
        ba1_rev = await client.post(
            f"/api/v1/finance/refunds/{rf_id}/review",
            params={"laboratory_id": str(lab_a.id)},
            headers={"Authorization": f"Bearer {ba1_t}"},
            json={"action": "UNDER_REVIEW", "decision_note": "Verified Branch 1 refund"},
        )
        assert ba1_rev.status_code == 200

        # BA1 lacks OWNER/LAB_ADMIN refund approval authority -> 403
        ba1_app = await client.post(
            f"/api/v1/finance/refunds/{rf_id}/approve",
            params={"laboratory_id": str(lab_a.id)},
            headers={"Authorization": f"Bearer {ba1_t}"},
            json={"decision_note": "Unauthorized branch admin approve"},
        )
        assert ba1_app.status_code == 403

        # Owner without MFA -> 403 with X-Aarogen-Step-Up: required
        own_no_mfa = await client.post(
            f"/api/v1/finance/refunds/{rf_id}/approve",
            params={"laboratory_id": str(lab_a_id)},
            headers={"Authorization": f"Bearer {own_t}"},
            json={"decision_note": "No MFA approve"},
        )
        assert own_no_mfa.status_code == 403
        assert own_no_mfa.headers.get("x-aarogen-step-up") == "required"

        # Owner with expired MFA (20 mins ago) -> 403
        await _enable_and_verify_mfa(owner_id, own_t, minutes_ago=20)
        own_exp_mfa = await client.post(
            f"/api/v1/finance/refunds/{rf_id}/approve",
            params={"laboratory_id": str(lab_a.id)},
            headers={"Authorization": f"Bearer {own_t}"},
            json={"decision_note": "Expired MFA approve"},
        )
        assert own_exp_mfa.status_code == 403

        # Owner with fresh MFA -> 200 COMPLETED
        await _enable_and_verify_mfa(owner_id, own_t, minutes_ago=0)
        own_ok = await client.post(
            f"/api/v1/finance/refunds/{rf_id}/approve",
            params={"laboratory_id": str(lab_a.id)},
            headers={"Authorization": f"Bearer {own_t}"},
            json={"decision_note": "MFA verified owner approval"},
        )
        assert own_ok.status_code == 200 and own_ok.json()["status"] == "COMPLETED"


@pytest.mark.asyncio
async def test_concurrent_manual_vs_synthetic_capture_and_durable_callback_conflict():
    await _require_0033()
    async with AsyncSessionLocal() as db:
        lab = Laboratory(name=f"ConcLab_{uuid.uuid4().hex[:6]}", code=f"CN{uuid.uuid4().hex[:6]}", license_number=f"LICC-{uuid.uuid4().hex[:6]}", is_active=True)
        rec = User(email=f"conc_rec_{uuid.uuid4().hex[:6]}@example.in", password_hash=hash_password("Pass123!"), full_name="Rec", is_active=True)
        gp = GlobalPatient(permanent_patient_id=health_id_v1.generate(), full_name="Pat Conc")
        db.add_all([lab, rec, gp])
        await db.flush()
        pat = User(email=f"conc_pat_{uuid.uuid4().hex[:6]}@example.in", password_hash=hash_password("Pass123!"), full_name="Pat", global_patient_id=gp.id, is_active=True)
        db.add(pat)
        await db.flush()
        db.add(LaboratoryMembership(user_id=rec.id, laboratory_id=lab.id, role=LaboratoryRole.RECEPTIONIST, is_active=True))
        await set_tenant_context(db, lab.id)
        lpr = LabPatientRecord(tenant_id=lab.id, global_patient_id=gp.id, lab_mrn=f"MRN-{uuid.uuid4().hex[:8]}", full_name_encrypted="TEST_ENC_NAME")
        db.add(lpr)
        await db.flush()
        order = TestOrder(tenant_id=lab.id, lab_patient_record_id=lpr.id, order_number=f"CONC-{uuid.uuid4().hex[:6]}")
        db.add(order)
        await db.flush()
        inv_id = await db.scalar(
            text(
                """
                INSERT INTO lab_invoices (tenant_id, order_id, items, subtotal, discount, tax)
                VALUES (:lab, :ord, '[]'::jsonb, 300.00, 0.00, 0.00)
                RETURNING id
                """
            ),
            {"lab": lab.id, "ord": order.id},
        )
        lab_c_id, pat_c_id, rec_c_id = lab.id, pat.id, rec.id
        await db.commit()

    pat_t = await issue_test_token(str(pat_c_id))
    rec_t = await issue_test_token(str(rec_c_id))
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8000") as client:
        po = await client.post(
            f"/api/v1/finance/invoices/{inv_id}/payment-orders",
            headers={"Authorization": f"Bearer {pat_t}"},
            json={"idempotency_key": f"conc-{uuid.uuid4()}", "laboratory_id": str(lab_c_id)},
        )
        assert po.status_code == 200
        po_id = po.json()["id"]

        # Race manual payment vs synthetic capture concurrently
        r_manual, r_synth = await asyncio.gather(
            client.post(
                f"/api/v1/laboratories/{lab_c_id}/billing/invoices/{inv_id}/payments",
                headers={"Authorization": f"Bearer {rec_t}"},
                json={"request_id": str(uuid.uuid4()), "mode": "CASH", "amount": "300.00"},
            ),
            client.post(
                f"/api/v1/finance/payment-orders/{po_id}/verify",
                params={"laboratory_id": str(lab_c_id)},
                headers={"Authorization": f"Bearer {pat_t}"},
                json={"simulated_outcome": "CAPTURED"},
            ),
        )
        statuses = sorted([r_manual.status_code, r_synth.status_code])
        assert statuses == [200, 409] or statuses == [200, 422], (r_manual.text, r_synth.text)

    # Durable callback conflict detection
    secret = get_synthetic_webhook_secret()
    ep = int(time.time())
    nonce = f"cb-conf-{uuid.uuid4().hex[:16]}"
    sig1 = hmac.new(secret, f"{ep}.{nonce}.fcm_provider.DELIVERED".encode(), hashlib.sha256).hexdigest()
    sig2 = hmac.new(secret, f"{ep}.{nonce}.fcm_provider.FAILED".encode(), hashlib.sha256).hexdigest()
    async with AsyncSessionLocal() as db1:
        ok1, m1 = await verify_and_record_durable_callback(
            db1,
            ProviderCallbackPayload(provider_id="fcm_provider", status="DELIVERED", epoch=ep, nonce=nonce, signature=sig1),
            secret,
            now_epoch=ep,
        )
        await db1.commit()
        assert ok1 and m1 == "VERIFIED"
    async with AsyncSessionLocal() as db2:
        ok2, m2 = await verify_and_record_durable_callback(
            db2,
            ProviderCallbackPayload(provider_id="fcm_provider", status="FAILED", epoch=ep, nonce=nonce, signature=sig2),
            secret,
            now_epoch=ep,
        )
        assert not ok2 and m2 == "REPLAY_PAYLOAD_CONFLICT"


@pytest.mark.asyncio
async def test_admin_branches_grants_sessions_privacy_metrics_and_fcm():
    await _require_0033()
    async with AsyncSessionLocal() as db:
        adm1 = User(email=f"adm1_{uuid.uuid4().hex[:6]}@example.in", password_hash=hash_password("Pass123!"), full_name="Adm1", is_platform_admin=True, is_active=True)
        adm2 = User(email=f"adm2_{uuid.uuid4().hex[:6]}@example.in", password_hash=hash_password("Pass123!"), full_name="Adm2", is_platform_admin=True, is_active=True)
        usr = User(email=f"usr_{uuid.uuid4().hex[:6]}@example.in", password_hash=hash_password("Pass123!"), full_name="Usr", is_active=True)
        lab = Laboratory(name=f"AdmBrLab_{uuid.uuid4().hex[:6]}", code=f"AB{uuid.uuid4().hex[:6]}", license_number=f"LICD-{uuid.uuid4().hex[:6]}", is_active=True)
        db.add_all([adm1, adm2, usr, lab])
        await db.flush()
        db.add(LaboratoryMembership(user_id=usr.id, laboratory_id=lab.id, role=LaboratoryRole.LAB_ADMIN, is_active=True))
        await db.execute(
            text(
                """
                INSERT INTO admin_role_grants (user_id, capability, granted_by, reason)
                VALUES (:a1, 'SECURITY_OPERATIONS', :a2, 'Test grant'),
                       (:a1, 'BRANCH_VERIFICATION', :a2, 'Test grant'),
                       (:a1, 'USER_MANAGEMENT', :a2, 'Test grant')
                """
            ),
            {"a1": adm1.id, "a2": adm2.id},
        )
        real_branch_id = uuid.uuid4()
        await set_tenant_context(db, lab.id)
        await db.execute(
            text(
                """
                INSERT INTO branch_sandbox.laboratory_branches
                    (id, laboratory_id, code, display_name, status, site_evidence_ref, site_verified, revision, created_at)
                VALUES
                    (:bid, :lid, :bcode, 'Admin Test Branch', 'INACTIVE', 'NABL-SITE-01', false, 1, now())
                """
            ),
            {
                "bid": real_branch_id,
                "lid": lab.id,
                "bcode": f"BR{uuid.uuid4().hex[:6]}",
            },
        )
        adm1_id, adm2_id, usr_id, lab_adm_id = adm1.id, adm2.id, usr.id, lab.id
        await db.commit()

    adm1_t = await issue_test_token(str(adm1_id))
    usr_t = await issue_test_token(str(usr_id))
    await _enable_and_verify_mfa(adm1_id, adm1_t)

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8000") as client:
        # Self-escalation denied & audited
        self_g = await client.post(
            "/api/v1/admin/grants",
            headers={"Authorization": f"Bearer {adm1_t}"},
            json={"user_id": str(adm1_id), "capability": "AUDIT_REVIEW", "reason": "Self escalation attempt"},
        )
        assert self_g.status_code == 403

        # Grant to adm2 -> list -> revoke
        g_ok = await client.post(
            "/api/v1/admin/grants",
            headers={"Authorization": f"Bearer {adm1_t}"},
            json={"user_id": str(adm2_id), "capability": "AUDIT_REVIEW", "reason": "Approved audit review grant"},
        )
        assert g_ok.status_code == 200
        gid = g_ok.json()["id"]
        rev_g = await client.post(
            f"/api/v1/admin/grants/{gid}/revoke",
            headers={"Authorization": f"Bearer {adm1_t}"},
            json={"reason": "Rotation complete"},
        )
        assert rev_g.status_code == 200

        # Branch verification submit -> decide
        br_sub = await client.post(
            "/api/v1/admin/branches/applications",
            headers={"Authorization": f"Bearer {usr_t}"},
            json={"laboratory_id": str(lab_adm_id), "branch_id": str(real_branch_id), "evidence_ref": "NABL-SITE-01"},
        )
        assert br_sub.status_code == 200
        app_id = br_sub.json()["id"]
        br_dec = await client.post(
            f"/api/v1/admin/branches/applications/{app_id}/decide",
            headers={"Authorization": f"Bearer {adm1_t}"},
            json={"action": "APPROVED", "decision_note": "Site verified independently"},
        )
        assert br_dec.status_code == 200

        # User privacy request & my-requests
        pr_sub = await client.post(
            "/api/v1/admin/privacy/requests",
            headers={"Authorization": f"Bearer {usr_t}"},
            json={"request_type": "EXPORT", "reason": "Download personal audit"},
        )
        assert pr_sub.status_code == 200
        my_pr = await client.get("/api/v1/admin/privacy/my-requests", headers={"Authorization": f"Bearer {usr_t}"})
        assert my_pr.status_code == 200 and len(my_pr.json()["requests"]) >= 1

        # Admin session revocation blocks usr_t immediately
        rev_sess = await client.post(
            f"/api/v1/admin/users/{usr_id}/revoke-sessions",
            headers={"Authorization": f"Bearer {adm1_t}"},
            json={"reason": "Security session reset"},
        )
        assert rev_sess.status_code == 200
        after_rev = await client.get("/api/v1/admin/privacy/my-requests", headers={"Authorization": f"Bearer {usr_t}"})
        assert after_rev.status_code == 401

        # Metrics rejects non-loopback X-Forwarded-For outside testing
        orig_env = settings.ENVIRONMENT
        try:
            object.__setattr__(settings, "ENVIRONMENT", "production")
            m_res = await client.get("/api/v1/metrics", headers={"X-Forwarded-For": "203.0.113.10"})
            assert m_res.status_code == 403
        finally:
            object.__setattr__(settings, "ENVIRONMENT", orig_env)

    # FcmHttpTransport synthetic test
    fcm = FcmHttpTransport(project_id="aarogen-test")
    rcpt = fcm.submit(channel="FCM", target=uuid.uuid4(), payload={"ref": "r1", "message": "Update"}, idempotency=uuid.uuid4())
    assert rcpt.state == "PROVIDER_ACCEPTED" and (rcpt.provider_id or "").startswith("fcm-syn-")
