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


async def main():
    admin = create_async_engine(os.environ["AUTH004_ADMIN_URL"])
    try:
        await ensure_sandbox_schema(admin)
    finally:
        await admin.dispose()
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
