import uuid
from datetime import datetime, timedelta, timezone
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.branch_sandbox.app import create_branch_sandbox_app
from app.branch_sandbox.models import (
    SandboxDenialLog,
    SandboxInvoice,
    SandboxPathologistAssignment,
    SandboxRecordOrigin,
)


from branch_test_support import legacy_transport, sandbox_urls


@pytest_asyncio.fixture
async def sb():
    SANDBOX_DB_URL, ADMIN_DB_URL = sandbox_urls()
    app_engine = create_async_engine(SANDBOX_DB_URL, echo=False, connect_args={"connect_timeout": 5})
    sf = async_sessionmaker(bind=app_engine, class_=AsyncSession, expire_on_commit=False)
    app = create_branch_sandbox_app(sf)
    async with AsyncClient(transport=legacy_transport(app), base_url="http://sandbox.local") as client:
        yield client, sf
    await app_engine.dispose()


@pytest.mark.asyncio
async def test_d1_ownership_transfers_recovery_and_duplicate_prevention(sb):
    client, _ = sb
    now = datetime.now(timezone.utc)
    step_up = now.isoformat()
    lab_id = uuid.uuid4()
    rev1 = uuid.uuid4()
    rev2 = uuid.uuid4()
    owner1 = uuid.uuid4()
    owner2 = uuid.uuid4()
    owner3 = uuid.uuid4()
    outsider = uuid.uuid4()

    # Create verified owner1
    r = await client.post(
        f"/sandbox/laboratories/{lab_id}/owner-claims",
        headers={"x-sandbox-user-id": str(rev1), "x-sandbox-platform-reviewer": "true", "x-sandbox-step-up-at": step_up},
        json={"candidate_user_id": str(owner1), "evidence_ref": "MCA-1", "reason": "Initial verified owner", "request_uuid": str(uuid.uuid4())},
    )
    assert r.status_code == 201

    # Duplicate active owner prevented -> 409
    dup = await client.post(
        f"/sandbox/laboratories/{lab_id}/owner-claims",
        headers={"x-sandbox-user-id": str(rev1), "x-sandbox-platform-reviewer": "true", "x-sandbox-step-up-at": step_up},
        json={"candidate_user_id": str(owner2), "evidence_ref": "MCA-2", "reason": "Duplicate owner", "request_uuid": str(uuid.uuid4())},
    )
    assert dup.status_code == 409

    # Unauthorized standard transfer rejected -> 403
    bad_tr = await client.post(
        f"/sandbox/laboratories/{lab_id}/ownership-transfers",
        headers={"x-sandbox-user-id": str(outsider), "x-sandbox-step-up-at": step_up},
        json={"incoming_user_id": str(owner2), "mode": "STANDARD", "evidence_ref": "TR-BAD", "expected_tenure_revision": 1, "reason": "Unauthorized"},
    )
    assert bad_tr.status_code == 403

    # Standard transfer: owner1 initiates, owner2 accepts, rev1 approves
    tr = await client.post(
        f"/sandbox/laboratories/{lab_id}/ownership-transfers",
        headers={"x-sandbox-user-id": str(owner1), "x-sandbox-step-up-at": step_up},
        json={"incoming_user_id": str(owner2), "mode": "STANDARD", "evidence_ref": "TR-1", "expected_tenure_revision": 1, "reason": "Succession"},
    )
    assert tr.status_code == 202
    tr_id = tr.json()["transfer_id"]

    # Reviewer cannot approve before incoming acceptance -> 409
    early = await client.post(
        f"/sandbox/laboratories/{lab_id}/ownership-transfers/{tr_id}/decisions",
        headers={"x-sandbox-user-id": str(rev1), "x-sandbox-platform-reviewer": "true", "x-sandbox-step-up-at": step_up},
        json={"action": "APPROVE", "reason": "Approve early"},
    )
    assert early.status_code == 409

    acc = await client.post(
        f"/sandbox/laboratories/{lab_id}/ownership-transfers/{tr_id}/decisions",
        headers={"x-sandbox-user-id": str(owner2), "x-sandbox-step-up-at": step_up},
        json={"action": "ACCEPT", "reason": "Incoming owner accepts"},
    )
    assert acc.status_code == 200

    app1 = await client.post(
        f"/sandbox/laboratories/{lab_id}/ownership-transfers/{tr_id}/decisions",
        headers={"x-sandbox-user-id": str(rev1), "x-sandbox-platform-reviewer": "true", "x-sandbox-step-up-at": step_up},
        json={"action": "APPROVE", "reason": "Independent approval"},
    )
    assert app1.status_code == 200
    assert app1.json()["new_owner_user_id"] == str(owner2)

    # Outgoing owner unavailable recovery requires TWO distinct platform reviewers
    rec = await client.post(
        f"/sandbox/laboratories/{lab_id}/ownership-transfers",
        headers={"x-sandbox-user-id": str(rev1), "x-sandbox-platform-reviewer": "true", "x-sandbox-step-up-at": step_up},
        json={"incoming_user_id": str(owner3), "mode": "RECOVERY_UNAVAILABLE", "evidence_ref": "BOARD-RES", "expected_tenure_revision": 1, "reason": "Owner unavailable"},
    )
    assert rec.status_code == 202
    rec_id = rec.json()["transfer_id"]
    await client.post(
        f"/sandbox/laboratories/{lab_id}/ownership-transfers/{rec_id}/decisions",
        headers={"x-sandbox-user-id": str(owner3), "x-sandbox-step-up-at": step_up},
        json={"action": "ACCEPT", "reason": "Accept recovery"},
    )
    r1_ok = await client.post(
        f"/sandbox/laboratories/{lab_id}/ownership-transfers/{rec_id}/decisions",
        headers={"x-sandbox-user-id": str(rev1), "x-sandbox-platform-reviewer": "true", "x-sandbox-step-up-at": step_up},
        json={"action": "APPROVE", "reason": "Reviewer 1"},
    )
    assert r1_ok.json()["state"] == "PENDING_SECOND_REVIEWER"

    # Same reviewer cannot give second approval -> 403
    r1_dup = await client.post(
        f"/sandbox/laboratories/{lab_id}/ownership-transfers/{rec_id}/decisions",
        headers={"x-sandbox-user-id": str(rev1), "x-sandbox-platform-reviewer": "true", "x-sandbox-step-up-at": step_up},
        json={"action": "APPROVE", "reason": "Self second"},
    )
    assert r1_dup.status_code == 403

    r2_ok = await client.post(
        f"/sandbox/laboratories/{lab_id}/ownership-transfers/{rec_id}/decisions",
        headers={"x-sandbox-user-id": str(rev2), "x-sandbox-platform-reviewer": "true", "x-sandbox-step-up-at": step_up},
        json={"action": "APPROVE", "reason": "Reviewer 2 confirms"},
    )
    assert r2_ok.status_code == 200
    assert r2_ok.json()["new_owner_user_id"] == str(owner3)


@pytest.mark.asyncio
async def test_d2_d3_d4_d5_d6_d7_complete_workflows(sb):
    client, sf = sb
    now = datetime.now(timezone.utc)
    step_up = now.isoformat()
    stale_step_up = (now - timedelta(minutes=6)).isoformat()

    lab_a = uuid.uuid4()
    lab_b = uuid.uuid4()
    rev_id = uuid.uuid4()
    owner_a = uuid.uuid4()
    admin_a = uuid.uuid4()
    tech_a = uuid.uuid4()
    recep_a = uuid.uuid4()
    path_a = uuid.uuid4()
    outsider = uuid.uuid4()

    # Setup verified owner A
    await client.post(
        f"/sandbox/laboratories/{lab_a}/owner-claims",
        headers={"x-sandbox-user-id": str(rev_id), "x-sandbox-platform-reviewer": "true", "x-sandbox-step-up-at": step_up},
        json={"candidate_user_id": str(owner_a), "evidence_ref": "MCA-A", "reason": "Verify Lab A owner", "request_uuid": str(uuid.uuid4())},
    )
    owner_h = {"x-sandbox-user-id": str(owner_a), "x-sandbox-step-up-at": step_up}

    # D7: Stale step-up rejected -> 403
    stale_res = await client.post(
        f"/sandbox/laboratories/{lab_a}/branches",
        headers={"x-sandbox-user-id": str(owner_a), "x-sandbox-step-up-at": stale_step_up},
        json={"code": "STALE", "display_name": "Stale Site", "site_evidence_ref": "S-0", "reason": "Stale test", "request_uuid": str(uuid.uuid4())},
    )
    assert stale_res.status_code == 403

    # D2: Unverified site cannot be activated -> 409
    unver = (await client.post(
        f"/sandbox/laboratories/{lab_a}/branches",
        headers=owner_h,
        json={"code": "UNV", "display_name": "Unverified Site", "site_evidence_ref": "PENDING", "site_verified": False, "reason": "Create unverified", "request_uuid": str(uuid.uuid4())},
    )).json()
    unver_act = await client.post(
        f"/sandbox/laboratories/{lab_a}/branches/{unver['id']}/activate",
        headers=owner_h,
        json={"staged_admin_user_id": str(admin_a), "expected_revision": 1, "reason": "Try activate unverified", "request_uuid": str(uuid.uuid4())},
    )
    assert unver_act.status_code == 409

    # Create & activate Branch A1 and Branch A2
    b1 = (await client.post(
        f"/sandbox/laboratories/{lab_a}/branches",
        headers=owner_h,
        json={"code": "A1", "display_name": "Site A1", "site_evidence_ref": "CERT-A1", "site_verified": True, "reason": "Open A1", "request_uuid": str(uuid.uuid4())},
    )).json()
    b2 = (await client.post(
        f"/sandbox/laboratories/{lab_a}/branches",
        headers=owner_h,
        json={"code": "A2", "display_name": "Site A2", "site_evidence_ref": "CERT-A2", "site_verified": True, "reason": "Open A2", "request_uuid": str(uuid.uuid4())},
    )).json()
    b1_id = uuid.UUID(b1["id"])
    b2_id = uuid.UUID(b2["id"])

    # Unauthorized user cannot activate -> 403
    assert (await client.post(
        f"/sandbox/laboratories/{lab_a}/branches/{b1_id}/activate",
        headers={"x-sandbox-user-id": str(outsider), "x-sandbox-step-up-at": step_up},
        json={"staged_admin_user_id": str(admin_a), "expected_revision": 1, "reason": "Hijack", "request_uuid": str(uuid.uuid4())},
    )).status_code == 403

    await client.post(
        f"/sandbox/laboratories/{lab_a}/branches/{b1_id}/activate",
        headers=owner_h,
        json={"staged_admin_user_id": str(admin_a), "expected_revision": 1, "reason": "Activate A1", "request_uuid": str(uuid.uuid4())},
    )
    await client.post(
        f"/sandbox/laboratories/{lab_a}/branches/{b2_id}/activate",
        headers=owner_h,
        json={"staged_admin_user_id": str(uuid.uuid4()), "expected_revision": 1, "reason": "Activate A2", "request_uuid": str(uuid.uuid4())},
    )

    # D3: Assign Tech & Receptionist at A1; check worklist at A1 ok, A2 denied, Lab B denied; then revoke Tech & check same session denied
    tech_mem = (await client.post(
        f"/sandbox/laboratories/{lab_a}/branches/{b1_id}/staff-assignments",
        headers=owner_h,
        json={"user_id": str(tech_a), "approved_role": "TECHNICIAN", "reason": "Tech at A1", "request_uuid": str(uuid.uuid4())},
    )).json()
    await client.post(
        f"/sandbox/laboratories/{lab_a}/branches/{b1_id}/staff-assignments",
        headers=owner_h,
        json={"user_id": str(recep_a), "approved_role": "RECEPTIONIST", "reason": "Recep at A1", "request_uuid": str(uuid.uuid4())},
    )

    tech_h = {"x-sandbox-user-id": str(tech_a)}
    assert (await client.get(f"/sandbox/laboratories/{lab_a}/branches/{b1_id}/worklist", headers=tech_h)).status_code == 200
    assert (await client.get(f"/sandbox/laboratories/{lab_a}/branches/{b2_id}/worklist", headers=tech_h)).status_code == 403
    assert (await client.get(f"/sandbox/laboratories/{lab_b}/branches/{b1_id}/worklist", headers=tech_h)).status_code == 403

    await client.post(
        f"/sandbox/laboratories/{lab_a}/branches/{b1_id}/staff-assignments/{tech_mem['membership_id']}/revoke",
        headers=owner_h,
    )
    # Revoked session immediately blocked -> 403
    assert (await client.get(f"/sandbox/laboratories/{lab_a}/branches/{b1_id}/worklist", headers=tech_h)).status_code == 403

    # D4: Pathologist signing, key rotation, revocation, wrong branch & expired term
    path_h = {"x-sandbox-user-id": str(path_a)}
    await client.post(
        f"/sandbox/laboratories/{lab_a}/branches/{b1_id}/pathologist-assignments",
        headers=owner_h,
        json={
            "user_id": str(path_a),
            "credential_verifier_id": str(rev_id),
            "credential_valid_until": (now + timedelta(days=30)).isoformat(),
            "is_temporary": True,
            "ends_at": (now + timedelta(days=5)).isoformat(),
            "workstation_attested": True,
            "reason": "Pathologist A1",
            "request_uuid": str(uuid.uuid4()),
        },
    )
    # Without signing key -> 403
    case_id = uuid.uuid4()
    assert (await client.post(
        f"/sandbox/laboratories/{lab_a}/branches/{b1_id}/cases/sign",
        headers=path_h,
        json={"case_id": str(case_id), "content_hash": "a" * 64, "signature_hex": "b" * 64, "workstation_attested": True},
    )).status_code == 403

    k1 = (await client.post(f"/sandbox/laboratories/{lab_a}/signing-keys/enroll", headers=path_h, json={"public_key_hex": "11" * 32})).json()
    sign1 = await client.post(
        f"/sandbox/laboratories/{lab_a}/branches/{b1_id}/cases/sign",
        headers=path_h,
        json={"case_id": str(case_id), "content_hash": "a" * 64, "signature_hex": "b" * 64, "workstation_attested": True},
    )
    assert sign1.status_code == 201
    # Wrong branch rejected -> 403
    assert (await client.post(
        f"/sandbox/laboratories/{lab_a}/branches/{b2_id}/cases/sign",
        headers=path_h,
        json={"case_id": str(case_id), "content_hash": "a" * 64, "signature_hex": "b" * 64, "workstation_attested": True},
    )).status_code == 403

    # Revoke k1 -> signing rejected -> rotate to k2 -> prior report unchanged
    await client.post(f"/sandbox/laboratories/{lab_a}/signing-keys/{k1['key_id']}/revoke", headers=path_h)
    assert (await client.post(
        f"/sandbox/laboratories/{lab_a}/branches/{b1_id}/cases/sign",
        headers=path_h,
        json={"case_id": str(case_id), "content_hash": "c" * 64, "signature_hex": "d" * 64, "workstation_attested": True},
    )).status_code == 403

    # Expired assignment cannot sign
    async with sf() as s:
        await s.execute(text("SELECT set_config('app.current_tenant_id', :tid, true)"), {"tid": str(lab_a)})
        pa = (await s.execute(select(SandboxPathologistAssignment).where(SandboxPathologistAssignment.user_id == path_a))).scalar_one()
        pa.ends_at = now - timedelta(minutes=1)
        await s.commit()
    await client.post(f"/sandbox/laboratories/{lab_a}/signing-keys/enroll", headers=path_h, json={"public_key_hex": "22" * 32})
    assert (await client.post(
        f"/sandbox/laboratories/{lab_a}/branches/{b1_id}/cases/sign",
        headers=path_h,
        json={"case_id": str(case_id), "content_hash": "c" * 64, "signature_hex": "d" * 64, "workstation_attested": True},
    )).status_code == 403

    # D5: Handoff same-lab vs cross-lab + Receptionist payment + Voiding
    async with sf() as s:
        await s.execute(text("SELECT set_config('app.current_tenant_id', :tid, true)"), {"tid": str(lab_a)})
        orig = SandboxRecordOrigin(laboratory_id=lab_a, origin_branch_id=b1_id, record_type="ORDER", record_id=uuid.uuid4(), attribution_state="ASSIGNED")
        inv = SandboxInvoice(laboratory_id=lab_a, branch_id=b1_id, total_amount=1000, paid_amount=0, status="UNPAID")
        s.add_all([orig, inv])
        await s.commit()

    # Cross-lab handoff denied -> 403
    assert (await client.post(
        f"/sandbox/laboratories/{lab_a}/branches/{b1_id}/work-handoffs",
        headers=owner_h,
        json={"record_origin_id": str(orig.id), "receiving_branch_id": str(uuid.uuid4()), "assigned_user_id": str(tech_a), "purpose": "PROCESS"},
    )).status_code == 403

    hf = await client.post(
        f"/sandbox/laboratories/{lab_a}/branches/{b1_id}/work-handoffs",
        headers=owner_h,
        json={"record_origin_id": str(orig.id), "receiving_branch_id": str(b2_id), "assigned_user_id": str(tech_a), "purpose": "PROCESS"},
    )
    assert hf.status_code == 201
    ack = await client.post(
        f"/sandbox/laboratories/{lab_a}/branches/{b2_id}/work-handoffs/{hf.json()['handoff_id']}/acknowledge",
        headers=owner_h,
    )
    assert ack.status_code == 200
    assert ack.json()["status"] == "ACCEPTED"

    # Receptionist receives partial payment -> invoice becomes PARTIALLY_PAID -> Branch Admin void rejected -> 409
    pay = await client.post(
        f"/sandbox/laboratories/{lab_a}/branches/{b1_id}/invoices/{inv.id}/payments",
        headers={"x-sandbox-user-id": str(recep_a)},
        json={"amount": 250},
    )
    assert pay.status_code == 200
    assert pay.json()["status"] == "PARTIALLY_PAID"

    void_partial = await client.post(
        f"/sandbox/laboratories/{lab_a}/branches/{b1_id}/invoices/{inv.id}/void",
        headers={"x-sandbox-user-id": str(admin_a)},
        json={"reason": "Attempt void partial", "expected_revision": 2, "request_uuid": str(uuid.uuid4())},
    )
    assert void_partial.status_code == 409

    # Verify durable denial log recorded
    async with sf() as s:
        await s.execute(text("SELECT set_config('app.current_tenant_id', :lab,true)"), {"lab":str(lab_a)})
        denials = (await s.execute(select(SandboxDenialLog).where(SandboxDenialLog.laboratory_id == lab_a))).scalars().all()
        assert len(denials) >= 2
