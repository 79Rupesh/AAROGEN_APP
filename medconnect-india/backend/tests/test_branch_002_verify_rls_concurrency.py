import asyncio
import uuid
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.branch_sandbox.app import create_branch_sandbox_app
from app.branch_sandbox.models import (
    RLS_TABLES,
    SANDBOX_SCHEMA,
    SandboxAuditEvent,
    SandboxBranch,
    SandboxBranchMembership,
    SandboxInvoice,
    SandboxOwnershipReview,
    SandboxRecordOrigin,
)


from branch_test_support import legacy_transport, sandbox_urls


@pytest_asyncio.fixture
async def rls_pool():
    SANDBOX_DB_URL, ADMIN_DB_URL = sandbox_urls()
    app_engine = create_async_engine(SANDBOX_DB_URL, pool_size=1, max_overflow=0, connect_args={"connect_timeout": 5})
    yield app_engine
    await app_engine.dispose()


@pytest.mark.asyncio
async def test_postgresql_rls_flags_role_isolation_and_pool_cleanup(rls_pool):
    sf = async_sessionmaker(bind=rls_pool, class_=AsyncSession, expire_on_commit=False)

    # 1. Verify application role is NOSUPERUSER and NOBYPASSRLS, and all RLS_TABLES have ENABLE+FORCE RLS
    async with sf() as s:
        role_row = (await s.execute(text("SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user"))).fetchone()
        assert role_row == (False, False)

        for tbl in RLS_TABLES:
            rel = (
                await s.execute(
                    text("""
                        SELECT c.relrowsecurity, c.relforcerowsecurity
                        FROM pg_class c
                        JOIN pg_namespace n ON n.oid = c.relnamespace
                        WHERE n.nspname = :ns AND c.relname = :tbl
                    """),
                    {"ns": SANDBOX_SCHEMA, "tbl": tbl},
                )
            ).fetchone()
            assert rel == (True, True), f"RLS not enabled+forced on {SANDBOX_SCHEMA}.{tbl}"

    # 2. Seed two distinct labs and verify cross-tenant isolation & pooled connection cleanup
    lab_a = uuid.uuid4()
    lab_b = uuid.uuid4()
    async with sf() as s:
        await s.execute(text("SELECT set_config('app.current_tenant_id', :tid, true)"), {"tid": str(lab_a)})
        b_a = SandboxBranch(laboratory_id=lab_a, code=f"RLS-A-{lab_a.hex[:6]}", display_name="RLS A", status="ACTIVE", site_evidence_ref="E-A")
        s.add(b_a)
        await s.flush()
        await s.execute(text("SELECT set_config('app.current_tenant_id', :tid, true)"), {"tid": str(lab_b)})
        b_b = SandboxBranch(laboratory_id=lab_b, code=f"RLS-B-{lab_b.hex[:6]}", display_name="RLS B", status="ACTIVE", site_evidence_ref="E-B")
        s.add(b_b)
        await s.commit()

    # Transaction 1: Lab A context sees only Lab A
    async with sf() as s1:
        await s1.execute(text("SELECT set_config('app.current_tenant_id', :tid, true)"), {"tid": str(lab_a)})
        rows_a = (await s1.execute(select(SandboxBranch))).scalars().all()
        assert len(rows_a) == 1 and rows_a[0].laboratory_id == lab_a
        await s1.commit()

    # Transaction 2 on the EXACT same pooled physical connection (pool_size=1) WITHOUT setting context -> 0 rows!
    async with sf() as s2:
        rows_empty = (await s2.execute(select(SandboxBranch))).scalars().all()
        assert len(rows_empty) == 0

    # 3. Composite FK integrity: forged cross-lab branch_id fails at DB boundary
    async with sf() as s3:
        await s3.execute(text("SELECT set_config('app.current_tenant_id', :tid, true)"), {"tid": str(lab_a)})
        s3.add(SandboxInvoice(laboratory_id=lab_a, branch_id=b_b.id, total_amount=100, paid_amount=0, status="UNPAID"))
        with pytest.raises(IntegrityError):
            await s3.commit()
        await s3.rollback()


@pytest.mark.asyncio
async def test_concurrency_races_and_atomic_rollback(rls_pool):
    # Use a multi-connection pool for concurrent asyncio.gather requests
    SANDBOX_DB_URL, _ = sandbox_urls()
    conc_engine = create_async_engine(SANDBOX_DB_URL, pool_size=5, max_overflow=5, connect_args={"connect_timeout": 5})
    sf = async_sessionmaker(bind=conc_engine, class_=AsyncSession, expire_on_commit=False)
    app = create_branch_sandbox_app(sf)

    lab_id = uuid.uuid4()
    admin_id = uuid.uuid4()
    async with sf() as s:
        await s.execute(text("SELECT set_config('app.current_tenant_id', :tid, true)"), {"tid": str(lab_id)})
        br = SandboxBranch(laboratory_id=lab_id, code=f"CONC-{lab_id.hex[:6]}", display_name="Concurrent Branch", status="ACTIVE", site_evidence_ref="C-1")
        s.add(br)
        await s.flush()
        s.add(SandboxBranchMembership(laboratory_id=lab_id, branch_id=br.id, user_id=admin_id, approved_role="BRANCH_ADMIN", status="ACTIVE", grantor_id=uuid.uuid4(), reason="Concurrent admin"))
        inv = SandboxInvoice(laboratory_id=lab_id, branch_id=br.id, total_amount=500, paid_amount=0, status="UNPAID")
        orig = SandboxRecordOrigin(laboratory_id=lab_id, origin_branch_id=None, record_type="ORDER", record_id=uuid.uuid4(), attribution_state="LEGACY_UNASSIGNED")
        s.add_all([inv, orig])
        await s.flush()
        rev = SandboxOwnershipReview(laboratory_id=lab_id, record_origin_id=orig.id, candidate_branch_id=br.id)
        s.add(rev)
        await s.commit()

    async with AsyncClient(transport=legacy_transport(app), base_url="http://sandbox.local") as client:
        # 1. Concurrent invoice void requests with distinct request_uuids -> only ONE 200, second 409!
        r1, r2 = await asyncio.gather(
            client.post(
                f"/sandbox/laboratories/{lab_id}/branches/{br.id}/invoices/{inv.id}/void",
                headers={"x-sandbox-user-id": str(admin_id)},
                json={"reason": "Concurrent void 1", "expected_revision": 1, "request_uuid": str(uuid.uuid4())},
            ),
            client.post(
                f"/sandbox/laboratories/{lab_id}/branches/{br.id}/invoices/{inv.id}/void",
                headers={"x-sandbox-user-id": str(admin_id)},
                json={"reason": "Concurrent void 2", "expected_revision": 1, "request_uuid": str(uuid.uuid4())},
            ),
        )
        statuses = sorted([r1.status_code, r2.status_code])
        assert statuses == [200, 409]

        # Confirm only ONE INVOICE_VOIDED audit event exists
        async with sf() as s:
            await s.execute(text("SELECT set_config('app.current_tenant_id',:lab,true)"), {"lab":str(lab_id)})
            audits = (
                await s.execute(
                    select(SandboxAuditEvent).where(
                        SandboxAuditEvent.laboratory_id == lab_id,
                        SandboxAuditEvent.event_type == "INVOICE_VOIDED",
                    )
                )
            ).scalars().all()
            assert len(audits) == 1

    await conc_engine.dispose()
