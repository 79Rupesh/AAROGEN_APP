"""BRANCH-003: Laboratory Branch Management backend integration and RLS tests."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text

from app.branch_sandbox.app import create_branch_sandbox_app
from app.branch_sandbox import models as sb
from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.user import User
from app.main import create_application
from branch_test_support import sandbox_urls


@pytest_asyncio.fixture
async def branch003_env():
    writer, _admin = sandbox_urls()
    assert "medconnect_app_user" in writer or "127.0.0.1" in writer
    app = create_application()
    sandbox_app = create_branch_sandbox_app(AsyncSessionLocal)
    now = datetime.now(timezone.utc)
    pw = "Branch003-Test-Password!"
    pw_hash = hash_password(pw)

    async with AsyncSessionLocal() as s:
        lab_a = Laboratory(name="Branch003 Lab A", code=f"B3A{uuid4().hex[:6]}", license_number="LIC-B3A")
        lab_b = Laboratory(name="Branch003 Lab B", code=f"B3B{uuid4().hex[:6]}", license_number="LIC-B3B")
        s.add_all([lab_a, lab_b])
        await s.flush()

        owner = User(
            email=f"owner_{uuid4().hex[:8]}@example.com",
            full_name="Owner A",
            password_hash=pw_hash,
            is_active=True,
            is_platform_admin=False,
        )
        branch_admin = User(
            email=f"badmin_{uuid4().hex[:8]}@example.com",
            full_name="Branch Admin A",
            password_hash=pw_hash,
            is_active=True,
            is_platform_admin=False,
        )
        pathologist = User(
            email=f"path_{uuid4().hex[:8]}@example.com",
            full_name="Pathologist A",
            password_hash=pw_hash,
            is_active=True,
            is_platform_admin=False,
        )
        outsider = User(
            email=f"outsider_{uuid4().hex[:8]}@example.com",
            full_name="Outsider B",
            password_hash=pw_hash,
            is_active=True,
            is_platform_admin=False,
        )
        reviewer = User(
            email=f"rev_{uuid4().hex[:8]}@example.com",
            full_name="Reviewer",
            password_hash=pw_hash,
            is_active=True,
            is_platform_admin=True,
        )
        s.add_all([owner, branch_admin, pathologist, outsider, reviewer])
        await s.flush()

        s.add_all([
            LaboratoryMembership(laboratory_id=lab_a.id, user_id=owner.id, role=LaboratoryRole.LAB_ADMIN, is_active=True),
            LaboratoryMembership(laboratory_id=lab_a.id, user_id=branch_admin.id, role=LaboratoryRole.LAB_ADMIN, is_active=True),
            LaboratoryMembership(laboratory_id=lab_a.id, user_id=pathologist.id, role=LaboratoryRole.PATHOLOGIST, is_active=True),
            LaboratoryMembership(laboratory_id=lab_b.id, user_id=outsider.id, role=LaboratoryRole.LAB_ADMIN, is_active=True),
        ])
        await s.flush()

        await s.execute(text("SELECT set_config('app.current_tenant_id', :tid, true)"), {"tid": str(lab_a.id)})
        tenure = sb.SandboxOwnerTenure(
            laboratory_id=lab_a.id,
            user_id=owner.id,
            is_verified=True,
            is_active=True,
            disputed=False,
            evidence_ref="MCA-OWNER-001",
            revision=1,
            valid_from=now - timedelta(days=1),
        )
        s.add(tenure)
        await s.commit()

    async def login_and_confirm(user_email: str, target_lab_id):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://prod.local") as prod_client:
            r = await prod_client.post("/api/v1/auth/login", json={"email": user_email, "password": pw})
            assert r.status_code == 200, r.text
            cookies = dict(r.cookies)
            csrf = cookies.get("csrf_token", "")
        async with AsyncClient(transport=ASGITransport(app=sandbox_app), base_url="http://sandbox.local", cookies=cookies) as sb_client:
            if target_lab_id:
                c = await sb_client.post(
                    f"/sandbox/laboratories/{target_lab_id}/session/confirm",
                    json={"password": pw},
                    headers={"X-CSRF-Token": csrf},
                )
                assert c.status_code == 200, c.text
        return cookies, csrf

    owner_cookies, owner_csrf = await login_and_confirm(owner.email, lab_a.id)
    badmin_cookies, badmin_csrf = await login_and_confirm(branch_admin.email, lab_a.id)
    outsider_cookies, outsider_csrf = await login_and_confirm(outsider.email, lab_b.id)

    yield {
        "sandbox_app": sandbox_app,
        "lab_a": lab_a,
        "lab_b": lab_b,
        "owner": owner,
        "branch_admin": branch_admin,
        "pathologist": pathologist,
        "outsider": outsider,
        "reviewer": reviewer,
        "owner_cookies": owner_cookies,
        "owner_csrf": owner_csrf,
        "badmin_cookies": badmin_cookies,
        "badmin_csrf": badmin_csrf,
        "outsider_cookies": outsider_cookies,
        "outsider_csrf": outsider_csrf,
        "now": now,
    }


@pytest.mark.asyncio
async def test_branch_003_lifecycle_isolation_and_audit(branch003_env):
    env = branch003_env
    lab_a = env["lab_a"].id
    lab_b = env["lab_b"].id
    now = env["now"]

    async with AsyncClient(
        transport=ASGITransport(app=env["sandbox_app"]),
        base_url="http://sandbox.local",
        cookies=env["owner_cookies"],
        headers={"X-CSRF-Token": env["owner_csrf"]},
    ) as owner_client:
        # 1. Forged x-sandbox-* header rejected
        forged = await owner_client.get(
            f"/sandbox/laboratories/{lab_a}/branches",
            headers={"x-sandbox-user-id": str(env["owner"].id)},
        )
        assert forged.status_code == 403

        # 2. Owner creates unverified branch A1
        create_res = await owner_client.post(
            f"/sandbox/laboratories/{lab_a}/branches",
            json={
                "code": "BLR-CENTRAL",
                "display_name": "Bengaluru Central",
                "site_evidence_ref": "PENDING-SITE",
                "site_verified": False,
                "reason": "Initial branch registration",
                "request_uuid": str(uuid4()),
            },
        )
        assert create_res.status_code == 201, create_res.text
        branch_id = create_res.json()["id"]

        # 3. Unverified site cannot be activated (409)
        act_fail = await owner_client.post(
            f"/sandbox/laboratories/{lab_a}/branches/{branch_id}/activate",
            json={
                "staged_admin_user_id": str(env["branch_admin"].id),
                "expected_revision": 1,
                "reason": "Attempt activate before site verification",
                "request_uuid": str(uuid4()),
            },
        )
        assert act_fail.status_code == 409

        # 4. Verify site, then activate branch
        ver_res = await owner_client.post(
            f"/sandbox/laboratories/{lab_a}/branches/{branch_id}/verify-site",
            json={
                "site_evidence_ref": "CEA-REG-2026-BLR01",
                "expected_revision": 1,
                "reason": "Physical inspection passed",
                "request_uuid": str(uuid4()),
            },
        )
        assert ver_res.status_code == 200, ver_res.text
        assert ver_res.json()["site_verified"] is True

        act_ok = await owner_client.post(
            f"/sandbox/laboratories/{lab_a}/branches/{branch_id}/activate",
            json={
                "staged_admin_user_id": str(env["branch_admin"].id),
                "expected_revision": 2,
                "reason": "Activate verified branch",
                "request_uuid": str(uuid4()),
            },
        )
        assert act_ok.status_code == 200, act_ok.text
        assert act_ok.json()["status"] == "ACTIVE"

        # 5. Update branch details (revision 3 -> 4)
        upd_res = await owner_client.patch(
            f"/sandbox/laboratories/{lab_a}/branches/{branch_id}",
            json={
                "display_name": "Bengaluru Central Hub",
                "expected_revision": 3,
                "reason": "Update public branch name",
                "request_uuid": str(uuid4()),
            },
        )
        assert upd_res.status_code == 200, upd_res.text
        assert upd_res.json()["display_name"] == "Bengaluru Central Hub"
        assert upd_res.json()["revision"] == 4

        # 6. Owner lists branches & audit history
        list_res = await owner_client.get(f"/sandbox/laboratories/{lab_a}/branches")
        assert list_res.status_code == 200
        assert len(list_res.json()["branches"]) == 1

        audit_res = await owner_client.get(f"/sandbox/laboratories/{lab_a}/branches/{branch_id}/audit-history")
        assert audit_res.status_code == 200
        event_types = {e["event_type"] for e in audit_res.json()["events"]}
        assert {"BRANCH_SITE_VERIFIED", "BRANCH_UPDATED"}.issubset(event_types)

        # 7. Deactivate branch
        deact_res = await owner_client.post(
            f"/sandbox/laboratories/{lab_a}/branches/{branch_id}/deactivate",
            json={
                "expected_revision": 4,
                "reason": "Scheduled maintenance shutdown",
                "request_uuid": str(uuid4()),
            },
        )
        assert deact_res.status_code == 200
        assert deact_res.json()["status"] == "DEACTIVATED"

    # 8. Cross-laboratory outsider cannot list Lab A branches (403)
    async with AsyncClient(
        transport=ASGITransport(app=env["sandbox_app"]),
        base_url="http://sandbox.local",
        cookies=env["outsider_cookies"],
    ) as out_client:
        cross_res = await out_client.get(f"/sandbox/laboratories/{lab_a}/branches")
        assert cross_res.status_code == 403

    # 9. Branch admin sees assigned branch via /branches/assigned
    async with AsyncClient(
        transport=ASGITransport(app=env["sandbox_app"]),
        base_url="http://sandbox.local",
        cookies=env["badmin_cookies"],
    ) as ba_client:
        assigned_res = await ba_client.get(f"/sandbox/laboratories/{lab_a}/branches/assigned")
        assert assigned_res.status_code == 200
        assert len(assigned_res.json()["branches"]) == 1

    # 10. D6 legacy attribution: conflicting evidence remains LEGACY_UNASSIGNED
    async with AsyncSessionLocal() as s:
        await s.execute(text("SELECT set_config('app.current_tenant_id', :tid, true)"), {"tid": str(lab_a)})
        legacy_origin = sb.SandboxRecordOrigin(
            laboratory_id=lab_a,
            record_type="ORDER",
            record_id=uuid4(),
            origin_branch_id=None,
            attribution_state="LEGACY_UNASSIGNED",
        )
        s.add(legacy_origin)
        await s.commit()

    async with AsyncClient(
        transport=ASGITransport(app=env["sandbox_app"]),
        base_url="http://sandbox.local",
        cookies=env["owner_cookies"],
        headers={"X-CSRF-Token": env["owner_csrf"]},
    ) as owner_client:
        conflict_res = await owner_client.post(
            f"/sandbox/laboratories/{lab_a}/legacy-attributions/{legacy_origin.id}/resolve",
            json={
                "target_branch_id": branch_id,
                "authoritative_evidence": False,
                "conflicting_evidence": True,
                "evidence_sources": ["ledger_a", "manifest_b"],
                "reviewer_2_id": str(env["reviewer"].id),
                "reason": "Conflicting branch receipts",
            },
        )
        assert conflict_res.status_code == 200
        assert conflict_res.json()["attribution_state"] == "LEGACY_UNASSIGNED"

        # Authoritative evidence resolves to ASSIGNED
        auth_res = await owner_client.post(
            f"/sandbox/laboratories/{lab_a}/legacy-attributions/{legacy_origin.id}/resolve",
            json={
                "target_branch_id": branch_id,
                "authoritative_evidence": True,
                "conflicting_evidence": False,
                "evidence_sources": ["signed_manifest_hash"],
                "reason": "Verified signed manifest attribution",
            },
        )
        assert auth_res.status_code == 200
        assert auth_res.json()["attribution_state"] == "ASSIGNED"
        assert auth_res.json()["origin_branch_id"] == branch_id
