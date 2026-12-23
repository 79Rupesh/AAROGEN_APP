"""Review-only branch decision fixture. Production has no branch endpoints or assignments."""
from uuid import uuid4

import pytest
from sqlalchemy import text

from app.core.database import AsyncSessionLocal, engine
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.user import User
from session_helpers import issue_test_token


def test_access_decisions_describe_required_path_parameters():
    from app.branch_sandbox.app import create_branch_sandbox_app

    spec = create_branch_sandbox_app(AsyncSessionLocal).openapi()
    base = "/sandbox/laboratories/{lab_id}/branches/{branch_id}/access/{operation}"
    for suffix in ("", "/{resource}"):
        parameters = spec["paths"][base + suffix]["get"]["parameters"]
        names = ["lab_id", "branch_id", "operation"] + (["resource"] if suffix else [])
        assert [p["name"] for p in parameters if p["in"] == "path"] == names
        for p in parameters:
            if p["in"] == "path":
                assert p["required"] and p["schema"]["type"] == "string"
                assert p["schema"].get("format") == (None if p["name"] == "operation" else "uuid")


@pytest.mark.asyncio
async def test_revoke_branch_then_lab_with_same_live_credential(client):
    async with AsyncSessionLocal() as db:
        lab = Laboratory(name="Review lab", code=uuid4().hex, license_number="TEST")
        tech = User(email=f"{uuid4().hex}@example.in", full_name="Review staff", password_hash="unused")
        admin = User(email=f"{uuid4().hex}@example.in", full_name="Review admin", password_hash="unused")
        db.add_all([lab, tech, admin])
        await db.flush()
        lab_id, actor, admin_id = lab.id, tech.id, admin.id
        for user, role in [(tech, LaboratoryRole.TECHNICIAN), (admin, LaboratoryRole.LAB_ADMIN)]:
            db.add(LaboratoryMembership(laboratory_id=lab_id, user_id=user.id, role=role))
        await db.commit()

    headers = {"Authorization": "Bearer " + await issue_test_token(actor)}
    admin_headers = {"Authorization": "Bearer " + await issue_test_token(admin_id)}
    worklist = f"/api/v1/laboratories/{lab_id}/worklist"
    assert (await client.get(worklist, headers=headers)).status_code == 200
    branch_a, branch_b, other_lab = uuid4(), uuid4(), uuid4()
    # Pin one physical connection for TEMP storage. Each decision reads a fresh committed transaction.
    async with engine.connect() as conn:
        try:
            async with conn.begin():
                await conn.execute(text("""
                    CREATE TEMP TABLE review_grant (
                        lab uuid, branch uuid, actor uuid, active boolean NOT NULL,
                        PRIMARY KEY (lab, branch, actor)
                    )
                """))
                await conn.execute(
                    text("INSERT INTO review_grant VALUES (:lab, :branch, :actor, true)"),
                    [{"lab": lab_id, "branch": branch, "actor": actor} for branch in (branch_a, branch_b)],
                )

            async def allowed(lab_scope, branch_scope):
                profile = await client.get("/api/v1/auth/me", headers=headers)
                assert profile.status_code == 200
                body = profile.json()
                has_membership = any(
                    member["laboratory_id"] == str(lab_scope) and member["role"] == "TECHNICIAN"
                    for member in body["memberships"]
                )
                if not has_membership:
                    return False
                async with conn.begin():
                    return await conn.scalar(
                        text("""
                            SELECT EXISTS (
                                SELECT 1 FROM review_grant
                                WHERE active AND actor = :actor AND lab = :lab AND branch = :branch
                            )
                        """),
                        {"actor": body["id"], "lab": lab_scope, "branch": branch_scope},
                    )

            assert await allowed(lab_id, branch_a)
            assert await allowed(lab_id, branch_b)
            assert not await allowed(other_lab, branch_a)
            assert not await allowed(lab_id, None)
            async with conn.begin():
                await conn.execute(
                    text("UPDATE review_grant SET active=false WHERE lab=:lab AND branch=:branch AND actor=:actor"),
                    {"lab": lab_id, "branch": branch_a, "actor": actor},
                )
            assert not await allowed(lab_id, branch_a)
            assert await allowed(lab_id, branch_b)
            # Real FastAPI membership revocation, independent of the TEMP branch decision model.
            result = await client.patch(
                f"/api/v1/laboratories/{lab_id}/members/{actor}",
                headers=admin_headers,
                json={"is_active": False},
            )
            assert result.status_code == 200
            assert (await client.get(worklist, headers=headers)).status_code == 403
            assert not await allowed(lab_id, branch_b)
        finally:
            await conn.rollback()
            async with conn.begin():
                await conn.execute(text("DROP TABLE IF EXISTS pg_temp.review_grant"))
