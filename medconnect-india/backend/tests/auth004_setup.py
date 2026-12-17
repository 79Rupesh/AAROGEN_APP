"""Provision the standalone sandbox after the runner has verified the clinical migration head."""

import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.database import (
    engine,
)  # installs Windows selector policy before starting the loop
from app.branch_sandbox.models import ensure_sandbox_schema
from sqlalchemy.ext.asyncio import create_async_engine


def install_mfa_fixture(connection):
    # This runner independently rehearses the fixed 0019 branch ancestry.
    # Add the real 0025 factor table for the security tests without installing
    # the later booking sandbox into the legacy branch fixture.
    import runpy
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    revision = Path(__file__).parents[1] / "alembic/versions/0025_security_001_mfa.py"
    with Operations.context(MigrationContext.configure(connection)):
        runpy.run_path(str(revision))["upgrade"]()


async def main():
    admin = create_async_engine(os.environ["AUTH004_ADMIN_URL"])
    try:
        if "--mfa-only" not in sys.argv:
            await ensure_sandbox_schema(admin)
        async with admin.begin() as connection:
            await connection.run_sync(install_mfa_fixture)
    finally:
        await admin.dispose()
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
