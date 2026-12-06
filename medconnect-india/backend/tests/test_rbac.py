import uuid
import pytest
from httpx import AsyncClient
from app.core.database import AsyncSessionLocal
from app.models.user import User
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from session_helpers import issue_test_token
from app.core.security import hash_password


@pytest.mark.asyncio
async def test_rbac_member_management_permissions(client: AsyncClient):
    uid = uuid.uuid4().hex[:6]
    async with AsyncSessionLocal() as session:
        lab = Laboratory(
            name="RBAC Lab",
            code=f"RBAC-{uid.upper()}",
            license_number=f"LIC-RBAC-{uid}",
            is_active=True
        )
        session.add(lab)
        await session.flush()

        admin_user = User(
            email=f"admin_{uid}@lab.in",
            password_hash=hash_password("Pass123!"),
            full_name="Lab Admin User",
            is_active=True
        )
        tech_user = User(
            email=f"tech_{uid}@lab.in",
            password_hash=hash_password("Pass123!"),
            full_name="Technician User",
            is_active=True
        )
        candidate_user = User(
            email=f"candidate_{uid}@lab.in",
            password_hash=hash_password("Pass123!"),
            full_name="Candidate Staff",
            is_active=True
        )
        session.add_all([admin_user, tech_user, candidate_user])
        await session.flush()

        # Admin membership
        mem_admin = LaboratoryMembership(laboratory_id=lab.id, user_id=admin_user.id, role=LaboratoryRole.LAB_ADMIN)
        # Tech membership
        mem_tech = LaboratoryMembership(laboratory_id=lab.id, user_id=tech_user.id, role=LaboratoryRole.TECHNICIAN)
        session.add_all([mem_admin, mem_tech])
        await session.commit()

        lab_id = str(lab.id)
        admin_id = str(admin_user.id)
        tech_id = str(tech_user.id)
        candidate_email = candidate_user.email

    # 1. Tech attempts to add a new member (Should be forbidden: requires MANAGE_MEMBERS)
    tech_token = await issue_test_token(subject=tech_id, claims={"laboratory_id": lab_id})
    tech_headers = {"Authorization": f"Bearer {tech_token}"}
    tech_res = await client.post(
        f"/api/v1/laboratories/{lab_id}/members",
        headers=tech_headers,
        json={"email": candidate_email, "role": "TECHNICIAN"}
    )
    assert tech_res.status_code == 403
    assert "Insufficient permissions" in tech_res.json()["detail"]

    # 2. Lab Admin adds the new member (Should succeed)
    admin_token = await issue_test_token(subject=admin_id, claims={"laboratory_id": lab_id})
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    admin_res = await client.post(
        f"/api/v1/laboratories/{lab_id}/members",
        headers=admin_headers,
        json={"email": candidate_email, "role": "TECHNICIAN"}
    )
    assert admin_res.status_code == 201
    assert admin_res.json()["user_email"] == candidate_email
