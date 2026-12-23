"""BACKEND-INTEGRATION-001: Unified Backend, Staging Boundary, Migration, RLS, Pool & Backup/Restore Verification."""

from __future__ import annotations

import os
import shutil
import subprocess
import uuid
from pathlib import Path
from urllib.parse import urlparse

import psycopg
import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from httpx import AsyncClient
from sqlalchemy import text

from app.core.config import settings
from app.core.database import AsyncSessionLocal, set_tenant_context
from app.core.rate_limit import check_rate_limit
from app.main import app


BACKEND_DIR = Path(__file__).resolve().parents[1]


@pytest.mark.asyncio
async def test_production_router_excludes_sandbox_mounts_and_correlates_request_id(client: AsyncClient):
    route_paths = {getattr(r, "path", "") for r in app.routes}
    forbidden_prefixes = ("/lab-booking", "/phr", "/branch-sandbox", "/sandbox")
    for path in route_paths:
        assert not path.startswith(forbidden_prefixes), f"Sandbox route leaked into main app: {path}"

    custom_id = f"nginx-req-{uuid.uuid4().hex[:12]}"
    res = await client.get("/api/v1/health", headers={"X-Request-ID": custom_id})
    assert res.status_code == 200
    assert res.headers.get("x-request-id") == custom_id
    assert res.headers.get("x-content-type-options") == "nosniff"
    assert res.headers.get("x-frame-options") == "DENY"
    assert res.headers.get("cache-control") == "no-store"
    body = res.json()
    assert body["status"] == "healthy"
    assert body["database_connected"] is True

    # Invalid/malicious X-Request-ID must be replaced with a clean UUID4
    bad_res = await client.get("/api/v1/ready", headers={"X-Request-ID": "bad id with spaces & ; chars"})
    assert bad_res.status_code == 200
    echoed = bad_res.headers.get("x-request-id", "")
    assert echoed != "bad id with spaces & ; chars"
    uuid.UUID(echoed)
    ready_body = bad_res.json()
    assert ready_body["status"] == "ready"
    assert ready_body["database_connected"] is True


@pytest.mark.asyncio
async def test_readiness_and_rate_limiter_degraded_when_redis_unreachable(client: AsyncClient, monkeypatch):
    monkeypatch.setattr(settings, "REDIS_URL", "redis://127.0.0.1:59999/0")
    res = await client.get("/api/v1/ready")
    assert res.status_code == 503
    body = res.json()
    assert body["status"] == "degraded"
    assert body["redis_configured"] is True
    assert body["redis_connected"] is False

    # Fail-closed outage behavior
    closed = await check_rate_limit(
        f"bi001-{uuid.uuid4().hex}",
        limit=5,
        window_seconds=60,
        fail_closed_on_redis_outage=True,
    )
    assert closed.allowed is False
    assert closed.backend == "redis-fail-closed"

    # PostgreSQL fallback when fail_closed_on_redis_outage=False
    async with AsyncSessionLocal() as session:
        async with session.begin():
            fb = await check_rate_limit(
                f"bi001-{uuid.uuid4().hex[:16]}",
                limit=5,
                window_seconds=60,
                session=session,
                fail_closed_on_redis_outage=False,
            )
            assert fb.allowed is True
            assert fb.backend == "postgres"


def test_alembic_migration_lineage_single_head():
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    script = ScriptDirectory.from_config(cfg)
    heads = script.get_heads()
    assert heads == ["0037_clinical_acceptance"], f"Expected single head 0037_clinical_acceptance, got {heads}"
    revisions = list(script.walk_revisions("base", "heads"))
    assert len(revisions) >= 29
    seen_ids = set()
    for rev in revisions:
        assert rev.revision not in seen_ids, f"Duplicate revision {rev.revision}"
        seen_ids.add(rev.revision)


@pytest.mark.asyncio
async def test_rls_force_enabled_and_pool_reuse_does_not_leak_tenant_context():
    lab_a = uuid.uuid4()
    lab_b = uuid.uuid4()

    async with AsyncSessionLocal() as session:
        # Verify FORCE ROW LEVEL SECURITY on core multi-tenant tables
        rls_rows = (
            await session.execute(
                text(
                    """
                    SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity
                    FROM pg_class c
                    JOIN pg_namespace n ON n.oid = c.relnamespace
                    WHERE n.nspname = 'public'
                      AND c.relname IN ('lab_patient_records', 'test_orders', 'test_results', 'diagnostic_reports')
                    ORDER BY c.relname
                    """
                )
            )
        ).all()
        assert len(rls_rows) == 4
        for relname, rls_on, force_rls in rls_rows:
            assert rls_on is True, f"RLS disabled on {relname}"
            assert force_rls is True, f"FORCE RLS disabled on {relname}"
        await session.commit()

        # Tx 1 sets tenant A
        async with session.begin():
            await set_tenant_context(session, lab_a)
            val_a = await session.scalar(text("SELECT current_setting('app.current_tenant_id', true)"))
            assert val_a == str(lab_a)

        # Tx 2 on the same session/pooled connection must NOT retain tenant A
        async with session.begin():
            val_after = await session.scalar(text("SELECT current_setting('app.current_tenant_id', true)"))
            assert val_after in (None, ""), f"Tenant context leaked across transaction boundary: {val_after!r}"
            await set_tenant_context(session, lab_b)
            val_b = await session.scalar(text("SELECT current_setting('app.current_tenant_id', true)"))
            assert val_b == str(lab_b)


def test_disposable_postgres_backup_and_restore_preserves_health_id(tmp_path):
    pg_bin = os.environ.get("PG_BINDIR")
    pg_dump = shutil.which("pg_dump", path=pg_bin)
    psql = shutil.which("psql", path=pg_bin)
    if not pg_dump or not psql:
        pytest.skip("pg_dump/psql not available on PATH or PG_BINDIR")

    db_url = (
        os.environ.get("AUTH004_ADMIN_URL")
        or os.environ.get("MIGRATION_DATABASE_URL")
        or os.environ.get("DATABASE_URL")
        or settings.DATABASE_URL
    )
    parsed = urlparse(db_url.replace("+psycopg", ""))
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 5432
    user = parsed.username or "medconnect_migrator"
    password = parsed.password or ""
    src_db = (parsed.path or "/").lstrip("/")

    env = os.environ.copy()
    env["PGPASSWORD"] = password

    # Check if current role can create a restore DB; otherwise skip gracefully
    admin_url = f"postgresql://{user}:{password}@{host}:{port}/postgres"
    restore_db = f"aarogen_restore_{uuid.uuid4().hex[:8]}"
    dump_file = tmp_path / "backup.sql"

    try:
        with psycopg.connect(admin_url, autocommit=True) as conn:
            row = conn.execute(
                "SELECT rolcreatedb OR rolsuper FROM pg_roles WHERE rolname = current_user"
            ).fetchone()
            can_create = bool(row and row[0])
            if not can_create:
                pytest.skip("Current DB role lacks CREATEDB/SUPERUSER for disposable restore verification")
            conn.execute(f'CREATE DATABASE "{restore_db}"')
    except psycopg.Error as exc:
        pytest.skip(f"Disposable restore DB creation unavailable: {exc}")

    try:
        src_dsn = f"postgresql://{user}:{password}@{host}:{port}/{src_db}"
        dst_dsn = f"postgresql://{user}:{password}@{host}:{port}/{restore_db}"
        subprocess.run(
            [pg_dump, "--no-owner", "--no-privileges", "-f", str(dump_file), "-h",host,"-p",str(port),"-U",user,"-d",src_db],
            env=env,
            check=True,
            capture_output=True,
            text=True,
        )
        assert dump_file.exists() and dump_file.stat().st_size > 1024

        subprocess.run(
            [psql, "-v", "ON_ERROR_STOP=1", "-h",host,"-p",str(port),"-U",user,"-d",restore_db, "-f", str(dump_file)],
            env=env,
            check=True,
            capture_output=True,
            text=True,
        )

        with psycopg.connect(src_dsn) as sconn, psycopg.connect(dst_dsn) as dconn:
            src_count = sconn.execute("SELECT count(*) FROM global_patients").fetchone()[0]
            dst_count = dconn.execute("SELECT count(*) FROM global_patients").fetchone()[0]
            assert dst_count == src_count
            src_rev = sconn.execute("SELECT version_num FROM alembic_version").fetchone()[0]
            dst_rev = dconn.execute("SELECT version_num FROM alembic_version").fetchone()[0]
            assert dst_rev == src_rev
            assert dst_rev in {"0019_numeric_health_ids", "0029_gateway_002", "0030_finance_001", "0031_admin_001", "0032_core_closure_001", "0033_core_closure_001_fix", "0034_core_integrity_0034", "0035_hardware_001", "0036_notice_dispatch", "0037_clinical_acceptance"}
    finally:
        with psycopg.connect(admin_url, autocommit=True) as conn:
            conn.execute(
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = %s AND pid <> pg_backend_pid()",
                (restore_db,),
            )
            conn.execute(f'DROP DATABASE IF EXISTS "{restore_db}"')
