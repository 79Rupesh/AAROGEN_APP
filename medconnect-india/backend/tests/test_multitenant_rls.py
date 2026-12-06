import uuid
import asyncio
import os
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.core.database import AsyncSessionLocal
from app.models.user import User
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from app.models.resource import LaboratoryResource
from session_helpers import issue_test_token
from app.core.security import hash_password


@pytest_asyncio.fixture
async def restricted_app_engine():
    """Provide the actual restricted-role connection used for RLS verification.

    RLS checks must never silently fall back to the migration/application test
    role.  Local contributors who have not started the dedicated PostgreSQL
    integration database get an explicit skip rather than a suite that waits
    indefinitely on an unreachable TCP port.
    """
    app_db_url = os.getenv(
        "RLS_TEST_DATABASE_URL",
        "postgresql+psycopg://medconnect_app_user:medconnect_app_pw@127.0.0.1:5433/medconnect_db",
    )
    app_engine = create_async_engine(app_db_url, echo=False, connect_args={"connect_timeout": 5})
    try:
        async with app_engine.connect() as connection:
            await asyncio.wait_for(connection.execute(text("SELECT 1")), timeout=6)
    except Exception as exc:
        await app_engine.dispose()
        pytest.skip(f"Restricted-role PostgreSQL RLS integration database unavailable: {exc.__class__.__name__}")

    try:
        yield app_engine
    finally:
        await app_engine.dispose()


@pytest_asyncio.fixture
async def setup_test_laboratories():
    """Sets up Laboratory A, Laboratory B, Rupesh (Lab A), and Test User B (Lab B)."""
    async with AsyncSessionLocal() as session:
        # Create Laboratory A & Laboratory B
        lab_a = Laboratory(
            name="Apollo Diagnostics Lab A",
            code=f"LAB-A-{uuid.uuid4().hex[:6].upper()}",
            license_number="LIC-LAB-A-001",
            is_active=True
        )
        lab_b = Laboratory(
            name="Metropolis Pathology Lab B",
            code=f"LAB-B-{uuid.uuid4().hex[:6].upper()}",
            license_number="LIC-LAB-B-002",
            is_active=True
        )
        session.add_all([lab_a, lab_b])
        await session.flush()

        # Create Rupesh (Lab A Admin)
        rupesh = User(
            email=f"rupesh_{uuid.uuid4().hex[:6]}@lab-a.in",
            password_hash=hash_password("RupeshSecurePass123!"),
            full_name="Rupesh Kumar",
            is_active=True
        )
        # Create Test User B (Lab B Admin)
        user_b = User(
            email=f"user_b_{uuid.uuid4().hex[:6]}@lab-b.in",
            password_hash=hash_password("UserBSecurePass123!"),
            full_name="Dr. Bhavna Patel",
            is_active=True
        )
        # Create Non-member User
        outsider = User(
            email=f"outsider_{uuid.uuid4().hex[:6]}@external.in",
            password_hash=hash_password("OutsiderPass123!"),
            full_name="External Visitor",
            is_active=True
        )
        # Create Deactivated User in Lab A
        deactivated_user = User(
            email=f"deactivated_{uuid.uuid4().hex[:6]}@lab-a.in",
            password_hash=hash_password("DeactivatedPass123!"),
            full_name="Ex-Employee Sharma",
            is_active=False
        )
        session.add_all([rupesh, user_b, outsider, deactivated_user])
        await session.flush()

        # Memberships
        mem_a = LaboratoryMembership(laboratory_id=lab_a.id, user_id=rupesh.id, role=LaboratoryRole.LAB_ADMIN)
        mem_b = LaboratoryMembership(laboratory_id=lab_b.id, user_id=user_b.id, role=LaboratoryRole.LAB_ADMIN)
        mem_deact = LaboratoryMembership(laboratory_id=lab_a.id, user_id=deactivated_user.id, role=LaboratoryRole.TECHNICIAN)
        session.add_all([mem_a, mem_b, mem_deact])
        await session.flush()

        # Create Resources for Lab A (Requires tenant context for RLS WITH CHECK)
        await session.execute(
            text("SELECT set_config('app.current_tenant_id', :lab_id, true)"),
            {"lab_id": str(lab_a.id)}
        )
        res_a = LaboratoryResource(
            laboratory_id=lab_a.id,
            name="Sysmex XN-1000 Hematology Analyzer",
            resource_type="EQUIPMENT",
            data={"serial": "SYS-9021", "rack_capacity": 50}
        )
        session.add(res_a)
        await session.flush()

        # Create Resources for Lab B (Switch tenant context for Lab B)
        await session.execute(
            text("SELECT set_config('app.current_tenant_id', :lab_id, true)"),
            {"lab_id": str(lab_b.id)}
        )
        res_b = LaboratoryResource(
            laboratory_id=lab_b.id,
            name="Roche Cobas 6000 Clinical Chemistry",
            resource_type="EQUIPMENT",
            data={"serial": "ROCHE-8812", "throughput": "600/hr"}
        )
        session.add(res_b)
        await session.commit()

        return {
            "lab_a_id": str(lab_a.id),
            "lab_b_id": str(lab_b.id),
            "rupesh_id": str(rupesh.id),
            "user_b_id": str(user_b.id),
            "outsider_id": str(outsider.id),
            "deactivated_id": str(deactivated_user.id),
            "res_a_id": str(res_a.id),
            "res_b_id": str(res_b.id)
        }


@pytest.mark.asyncio
async def test_tenant_isolation_scenarios_1_to_7(client: AsyncClient, setup_test_laboratories):
    data = setup_test_laboratories
    lab_a = data["lab_a_id"]
    lab_b = data["lab_b_id"]

    rupesh_token = await issue_test_token(subject=data["rupesh_id"], claims={"laboratory_id": lab_a})
    rupesh_headers = {"Authorization": f"Bearer {rupesh_token}"}

    user_b_token = await issue_test_token(subject=data["user_b_id"], claims={"laboratory_id": lab_b})
    user_b_headers = {"Authorization": f"Bearer {user_b_token}"}

    outsider_token = await issue_test_token(subject=data["outsider_id"])
    outsider_headers = {"Authorization": f"Bearer {outsider_token}"}

    deactivated_token = await issue_test_token(subject=data["deactivated_id"], claims={"laboratory_id": lab_a})
    deactivated_headers = {"Authorization": f"Bearer {deactivated_token}"}

    # 1. Rupesh CAN access Laboratory A's resources
    res1 = await client.get(f"/api/v1/laboratories/{lab_a}/resources", headers=rupesh_headers)
    assert res1.status_code == 200, res1.text
    items = res1.json()
    assert len(items) >= 1
    assert any(item["name"] == "Sysmex XN-1000 Hematology Analyzer" for item in items)
    # Ensure Lab B resources are NOT returned
    assert not any(item["name"] == "Roche Cobas 6000 Clinical Chemistry" for item in items)

    # 2. Rupesh CANNOT access Laboratory B's resources (Cross-tenant breach attempt)
    res2 = await client.get(f"/api/v1/laboratories/{lab_b}/resources", headers=rupesh_headers)
    assert res2.status_code == 403
    assert "Access denied" in res2.json()["detail"]

    # 3. Test User B CANNOT access Laboratory A's resources
    res3 = await client.get(f"/api/v1/laboratories/{lab_a}/resources", headers=user_b_headers)
    assert res3.status_code == 403
    assert "Access denied" in res3.json()["detail"]

    # 4. User without membership cannot access laboratory resources
    res4 = await client.get(f"/api/v1/laboratories/{lab_a}/resources", headers=outsider_headers)
    assert res4.status_code == 403
    assert "Access denied" in res4.json()["detail"]

    # 5. Deactivated user cannot access protected endpoints
    res5 = await client.get(f"/api/v1/laboratories/{lab_a}/resources", headers=deactivated_headers)
    assert res5.status_code == 403
    assert "deactivated" in res5.json()["detail"].lower()

    # 6. Missing tenant context (anonymous / unauthenticated request) results in denied access
    res6 = await client.get(f"/api/v1/laboratories/{lab_a}/resources")
    assert res6.status_code == 401

    # 7. Changing a request's tenant identifier cannot bypass authorization
    # Rupesh tries to pass Lab B's ID in path while using his Lab A token
    res7 = await client.post(
        f"/api/v1/laboratories/{lab_b}/resources",
        headers=rupesh_headers,
        json={"name": "Malicious Resource Injection", "resource_type": "EXPLOIT"}
    )
    assert res7.status_code == 403


@pytest.mark.asyncio
async def test_direct_database_queries_through_restricted_role_respect_rls(setup_test_laboratories, restricted_app_engine):
    """Verification 8: Direct database queries through the restricted application role respect RLS."""
    data = setup_test_laboratories
    lab_a_id = uuid.UUID(data["lab_a_id"])
    lab_b_id = uuid.UUID(data["lab_b_id"])

    # Connect strictly as restricted application role: medconnect_app_user (NOSUPERUSER, NOBYPASSRLS)
    AppSession = async_sessionmaker(bind=restricted_app_engine, class_=AsyncSession, expire_on_commit=False)

    async with AppSession() as session:
        # A. Query WITHOUT setting app.current_tenant_id (Should FAIL CLOSED -> return 0 rows)
        res_no_context = await session.execute(select(LaboratoryResource))
        rows_no_context = res_no_context.scalars().all()
        assert len(rows_no_context) == 0, "Security violation: Query without tenant context returned rows!"

        # B. Set transaction-scoped tenant context to Lab A
        await session.execute(
            text("SELECT set_config('app.current_tenant_id', :lab_id, true)"),
            {"lab_id": str(lab_a_id)}
        )
        res_lab_a = await session.execute(select(LaboratoryResource))
        rows_lab_a = res_lab_a.scalars().all()
        assert len(rows_lab_a) >= 1
        # All returned rows MUST belong to Lab A
        for row in rows_lab_a:
            assert row.laboratory_id == lab_a_id
            assert row.laboratory_id != lab_b_id

        # C. Switch transaction-scoped tenant context to Lab B
        await session.execute(
            text("SELECT set_config('app.current_tenant_id', :lab_id, true)"),
            {"lab_id": str(lab_b_id)}
        )
        res_lab_b = await session.execute(select(LaboratoryResource))
        rows_lab_b = res_lab_b.scalars().all()
        assert len(rows_lab_b) >= 1
        for row in rows_lab_b:
            assert row.laboratory_id == lab_b_id
            assert row.laboratory_id != lab_a_id

@pytest.mark.asyncio
async def test_connection_and_transaction_reuse_does_not_leak_tenant_context(setup_test_laboratories, restricted_app_engine):
    """Verification 9: Connection and transaction reuse do not leak tenant context."""
    data = setup_test_laboratories
    lab_a_id = uuid.UUID(data["lab_a_id"])

    # Use a single-connection pool so the next transaction proves that SET
    # LOCAL tenant context does not leak when the same physical connection is reused.
    app_engine = create_async_engine(restricted_app_engine.url, pool_size=1, max_overflow=0, connect_args={"connect_timeout": 5})
    AppSession = async_sessionmaker(bind=app_engine, class_=AsyncSession, expire_on_commit=False)

    # Transaction 1: Sets context to Lab A and commits
    async with AppSession() as session1:
        await session1.execute(
            text("SELECT set_config('app.current_tenant_id', :lab_id, true)"),
            {"lab_id": str(lab_a_id)}
        )
        res1 = await session1.execute(select(LaboratoryResource))
        assert len(res1.scalars().all()) >= 1
        await session1.commit()

    # Transaction 2: Acquires the exact same pooled physical connection WITHOUT setting context
    async with AppSession() as session2:
        res2 = await session2.execute(select(LaboratoryResource))
        rows2 = res2.scalars().all()
        # SET LOCAL must have been automatically cleared on commit: exactly 0 rows returned!
        assert len(rows2) == 0, "Security violation: Reused connection leaked tenant context from previous transaction!"

    await app_engine.dispose()
