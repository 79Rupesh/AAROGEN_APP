import uuid
from datetime import datetime, timedelta, timezone
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.branch_sandbox.app import create_branch_sandbox_app
from app.branch_sandbox.models import (
    SandboxAuditEvent,
    SandboxInvoice,
    SandboxOwnershipReview,
    SandboxRecordOrigin,
)


from branch_test_support import legacy_transport, sandbox_urls


@pytest_asyncio.fixture
async def sandbox_env():
    # Use restricted app user if schema already exists, or superuser if available to initialize isolated branch_sandbox schema
    SANDBOX_DB_URL, ADMIN_DB_URL = sandbox_urls()
    app_engine = create_async_engine(SANDBOX_DB_URL, echo=False, connect_args={"connect_timeout": 5})
    sf = async_sessionmaker(bind=app_engine, class_=AsyncSession, expire_on_commit=False)
    app = create_branch_sandbox_app(sf)
    transport = legacy_transport(app)
    async with AsyncClient(transport=transport, base_url="http://sandbox.local") as client:
        yield client, sf

    await app_engine.dispose()


@pytest.mark.asyncio
async def test_branch_002_sandbox_d1_to_d7_and_d5_invoice_void_clarification(sandbox_env):
    client, sf = sandbox_env
    now = datetime.now(timezone.utc)
    step_up = now.isoformat()

    lab_id = uuid.uuid4()
    reviewer_id = uuid.uuid4()
    owner_id = uuid.uuid4()
    admin_a_id = uuid.uuid4()
    admin_b_id = uuid.uuid4()
    tech_a_id = uuid.uuid4()
    pathologist_id = uuid.uuid4()

    # D1: Verify first owner (self-nomination blocked, platform reviewer succeeds)
    bad_owner = await client.post(
        f"/sandbox/laboratories/{lab_id}/owner-claims",
        headers={
            "x-sandbox-user-id": str(owner_id),
            "x-sandbox-platform-reviewer": "true",
            "x-sandbox-step-up-at": step_up,
        },
        json={"candidate_user_id": str(owner_id), "evidence_ref": "REG-001", "reason": "Self claim", "request_uuid": str(uuid.uuid4())},
    )
    assert bad_owner.status_code == 403

    ok_owner = await client.post(
        f"/sandbox/laboratories/{lab_id}/owner-claims",
        headers={
            "x-sandbox-user-id": str(reviewer_id),
            "x-sandbox-platform-reviewer": "true",
            "x-sandbox-step-up-at": step_up,
        },
        json={"candidate_user_id": str(owner_id), "evidence_ref": "MCA-DOC-99", "reason": "Verified owner tenure", "request_uuid": str(uuid.uuid4())},
    )
    assert ok_owner.status_code == 201

    owner_headers = {
        "x-sandbox-user-id": str(owner_id),
        "x-sandbox-step-up-at": step_up,
    }

    # D2: Create Branch A and Branch B (initially INACTIVE) and activate atomically with accountable Branch Admins
    b_a = (await client.post(
        f"/sandbox/laboratories/{lab_id}/branches",
        headers=owner_headers,
        json={"code": "BLR-A", "display_name": "Bengaluru North", "site_evidence_ref": "SITE-A", "reason": "Open site A", "request_uuid": str(uuid.uuid4())},
    )).json()
    b_b = (await client.post(
        f"/sandbox/laboratories/{lab_id}/branches",
        headers=owner_headers,
        json={"code": "BLR-B", "display_name": "Bengaluru South", "site_evidence_ref": "SITE-B", "reason": "Open site B", "request_uuid": str(uuid.uuid4())},
    )).json()
    branch_a_id = uuid.UUID(b_a["id"])
    branch_b_id = uuid.UUID(b_b["id"])

    act_a = await client.post(
        f"/sandbox/laboratories/{lab_id}/branches/{branch_a_id}/activate",
        headers=owner_headers,
        json={"staged_admin_user_id": str(admin_a_id), "expected_revision": 1, "reason": "Activate A with admin", "request_uuid": str(uuid.uuid4())},
    )
    assert act_a.status_code == 200
    admin_a_mem_id = act_a.json()["admin_membership_id"]

    act_b = await client.post(
        f"/sandbox/laboratories/{lab_id}/branches/{branch_b_id}/activate",
        headers=owner_headers,
        json={"staged_admin_user_id": str(admin_b_id), "expected_revision": 1, "reason": "Activate B with admin", "request_uuid": str(uuid.uuid4())},
    )
    assert act_b.status_code == 200

    # D3: Grant ROSTER_ROUTINE mandate to Admin A; verify Admin A can assign Technician at A, cannot self-grant or appoint BRANCH_ADMIN
    mandate_res = await client.post(
        f"/sandbox/laboratories/{lab_id}/branches/{branch_a_id}/admin-mandates",
        headers=owner_headers,
        json={"branch_membership_id": admin_a_mem_id, "capability": "ROSTER_ROUTINE", "reason": "Delegate routine roster", "request_uuid": str(uuid.uuid4())},
    )
    assert mandate_res.status_code == 201

    admin_a_headers = {"x-sandbox-user-id": str(admin_a_id), "x-sandbox-step-up-at": step_up}
    assign_tech = await client.post(
        f"/sandbox/laboratories/{lab_id}/branches/{branch_a_id}/staff-assignments",
        headers=admin_a_headers,
        json={"user_id": str(tech_a_id), "approved_role": "TECHNICIAN", "reason": "Bench tech shift", "request_uuid": str(uuid.uuid4())},
    )
    assert assign_tech.status_code == 201

    deny_elevate = await client.post(
        f"/sandbox/laboratories/{lab_id}/branches/{branch_a_id}/staff-assignments",
        headers=admin_a_headers,
        json={"user_id": str(uuid.uuid4()), "approved_role": "BRANCH_ADMIN", "reason": "Try elevate", "request_uuid": str(uuid.uuid4())},
    )
    assert deny_elevate.status_code == 403

    # D4: Pathologist temporary assignment max 7 days + remote signing disabled
    deny_remote = await client.post(
        f"/sandbox/laboratories/{lab_id}/branches/{branch_a_id}/pathologist-assignments",
        headers=owner_headers,
        json={
            "user_id": str(pathologist_id),
            "credential_verifier_id": str(reviewer_id),
            "credential_valid_until": (now + timedelta(days=30)).isoformat(),
            "is_temporary": True,
            "ends_at": (now + timedelta(days=5)).isoformat(),
            "workstation_attested": False,
            "reason": "Remote attempt",
            "request_uuid": str(uuid.uuid4()),
        },
    )
    assert deny_remote.status_code == 403

    deny_8_days = await client.post(
        f"/sandbox/laboratories/{lab_id}/branches/{branch_a_id}/pathologist-assignments",
        headers=owner_headers,
        json={
            "user_id": str(pathologist_id),
            "credential_verifier_id": str(reviewer_id),
            "credential_valid_until": (now + timedelta(days=30)).isoformat(),
            "is_temporary": True,
            "ends_at": (now + timedelta(days=8)).isoformat(),
            "workstation_attested": True,
            "reason": "Exceeds 7d",
            "request_uuid": str(uuid.uuid4()),
        },
    )
    assert deny_8_days.status_code == 422

    # D5 Clarification: Seed unpaid, partially paid, paid invoices at Branch A and unpaid invoice at Branch B
    async with sf() as s:
        await s.execute(text("SELECT set_config('app.current_tenant_id', :tid, true)"), {"tid": str(lab_id)})
        inv_unpaid_a = SandboxInvoice(laboratory_id=lab_id, branch_id=branch_a_id, total_amount=1500, paid_amount=0, status="UNPAID")
        inv_partial_a = SandboxInvoice(laboratory_id=lab_id, branch_id=branch_a_id, total_amount=1500, paid_amount=500, status="PARTIALLY_PAID")
        inv_paid_a = SandboxInvoice(laboratory_id=lab_id, branch_id=branch_a_id, total_amount=1500, paid_amount=1500, status="PAID")
        inv_unpaid_b = SandboxInvoice(laboratory_id=lab_id, branch_id=branch_b_id, total_amount=900, paid_amount=0, status="UNPAID")
        origin_legacy = SandboxRecordOrigin(
            laboratory_id=lab_id, origin_branch_id=None, record_type="ORDER", record_id=uuid.uuid4(), attribution_state="LEGACY_UNASSIGNED"
        )
        s.add_all([inv_unpaid_a, inv_partial_a, inv_paid_a, inv_unpaid_b, origin_legacy])
        await s.flush()
        rev_case = SandboxOwnershipReview(laboratory_id=lab_id, record_origin_id=origin_legacy.id, candidate_branch_id=branch_a_id)
        s.add(rev_case)
        await s.commit()

    # 1) Void without mandatory reason -> 422
    no_reason = await client.post(
        f"/sandbox/laboratories/{lab_id}/branches/{branch_a_id}/invoices/{inv_unpaid_a.id}/void",
        headers=admin_a_headers,
        json={"reason": "no", "expected_revision": 1, "request_uuid": str(uuid.uuid4())},
    )
    assert no_reason.status_code == 422

    # 2) Void partially paid or paid invoice -> 409
    void_partial = await client.post(
        f"/sandbox/laboratories/{lab_id}/branches/{branch_a_id}/invoices/{inv_partial_a.id}/void",
        headers=admin_a_headers,
        json={"reason": "Duplicate billing entry", "expected_revision": 1, "request_uuid": str(uuid.uuid4())},
    )
    assert void_partial.status_code == 409

    void_paid = await client.post(
        f"/sandbox/laboratories/{lab_id}/branches/{branch_a_id}/invoices/{inv_paid_a.id}/void",
        headers=admin_a_headers,
        json={"reason": "Customer cancelled", "expected_revision": 1, "request_uuid": str(uuid.uuid4())},
    )
    assert void_paid.status_code == 409

    # 3) Admin A cannot void Branch B's unpaid invoice -> 403
    void_cross_branch = await client.post(
        f"/sandbox/laboratories/{lab_id}/branches/{branch_b_id}/invoices/{inv_unpaid_b.id}/void",
        headers=admin_a_headers,
        json={"reason": "Cross branch test", "expected_revision": 1, "request_uuid": str(uuid.uuid4())},
    )
    assert void_cross_branch.status_code == 403

    # 4) Refund/settlement requires separate authorization -> 403
    refund_deny = await client.post(
        f"/sandbox/laboratories/{lab_id}/branches/{branch_a_id}/invoices/{inv_paid_a.id}/refund",
        headers=admin_a_headers,
        json={"amount": 500, "reason": "Partial refund request"},
    )
    assert refund_deny.status_code == 403

    # 5) Admin A voids UNPAID invoice at Branch A with valid reason + idempotent replay
    idem_uuid = uuid.uuid4()
    void_ok = await client.post(
        f"/sandbox/laboratories/{lab_id}/branches/{branch_a_id}/invoices/{inv_unpaid_a.id}/void",
        headers=admin_a_headers,
        json={"reason": "Patient rescheduled booking before payment", "expected_revision": 1, "request_uuid": str(idem_uuid)},
    )
    assert void_ok.status_code == 200
    assert void_ok.json()["status"] == "VOIDED"

    replay_ok = await client.post(
        f"/sandbox/laboratories/{lab_id}/branches/{branch_a_id}/invoices/{inv_unpaid_a.id}/void",
        headers=admin_a_headers,
        json={"reason": "Patient rescheduled booking before payment", "expected_revision": 1, "request_uuid": str(idem_uuid)},
    )
    assert replay_ok.status_code == 200
    assert replay_ok.json() == void_ok.json()

    # Verify permanent audit record was created
    async with sf() as s:
        await s.execute(text("SELECT set_config('app.current_tenant_id',:lab,true)"), {"lab":str(lab_id)})
        audits = (
            await s.execute(
                select(SandboxAuditEvent).where(
                    SandboxAuditEvent.laboratory_id == lab_id,
                    SandboxAuditEvent.event_type == "INVOICE_VOIDED",
                    SandboxAuditEvent.target_ref == f"invoice:{inv_unpaid_a.id}",
                )
            )
        ).scalars().all()
        assert len(audits) == 1
        assert audits[0].reason == "Patient rescheduled booking before payment"

    # D6: Two distinct reviewers required for LEGACY_UNASSIGNED release
    r1_id = uuid.uuid4()
    r2_id = uuid.uuid4()
    d6_step1 = await client.post(
        f"/sandbox/laboratories/{lab_id}/ownership-reviews/{rev_case.id}/decisions",
        headers={"x-sandbox-user-id": str(r1_id)},
        json={"approve": True, "reason": "Corroborating receipt log"},
    )
    assert d6_step1.status_code == 200
    assert d6_step1.json()["state"] == "PENDING_SECOND_REVIEWER"

    d6_same = await client.post(
        f"/sandbox/laboratories/{lab_id}/ownership-reviews/{rev_case.id}/decisions",
        headers={"x-sandbox-user-id": str(r1_id)},
        json={"approve": True, "reason": "Self second review"},
    )
    assert d6_same.status_code == 403

    d6_step2 = await client.post(
        f"/sandbox/laboratories/{lab_id}/ownership-reviews/{rev_case.id}/decisions",
        headers={"x-sandbox-user-id": str(r2_id)},
        json={"approve": True, "reason": "Independent confirmation"},
    )
    assert d6_step2.status_code == 200
    assert d6_step2.json()["state"] == "APPROVED"

    # D2: Small-cell suppression (< 5) on owner operations summary
    summary = await client.get(f"/sandbox/laboratories/{lab_id}/operations/summary", headers=owner_headers)
    assert summary.status_code == 200
    assert summary.json()["branch_invoice_counts"][str(branch_a_id)] == "<5 (suppressed)"
