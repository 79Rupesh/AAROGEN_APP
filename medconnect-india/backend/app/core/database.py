import uuid
import sys
import asyncio
from typing import AsyncGenerator

if sys.platform == "win32":
    # See app.main: Psycopg async is incompatible with ProactorEventLoop.
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine
)
from app.core.config import settings
from app.core.logging import logger

# Construct async engine with pooling parameters
engine: AsyncEngine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_timeout=settings.DB_POOL_TIMEOUT,
    pool_pre_ping=True,
    echo=False
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency injecting an isolated database session per request."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def set_tenant_context(session: AsyncSession, tenant_id: uuid.UUID) -> None:
    """Sets PostgreSQL transaction-local variable for Row-Level Security (RLS) enforcement.
    
    Using SELECT set_config(..., true) binds the tenant context strictly to the active transaction (is_local=true).
    When the transaction commits or aborts, PostgreSQL automatically purges the variable.
    """
    await session.execute(
        text("SELECT set_config('app.current_tenant_id', :tenant_id, true)"),
        {"tenant_id": str(tenant_id)}
    )


async def check_db_health() -> bool:
    """Evaluates database responsiveness by executing a low-overhead probe query."""
    try:
        async with AsyncSessionLocal() as session:
            result = await session.execute(text("SELECT 1"))
            return result.scalar() == 1
    except Exception as exc:
        logger.error("Database health check probe failed: %s", str(exc))
        return False
