"""TEST ONLY one-shot Alembic job. Never imported by serving processes."""
import asyncio
from pathlib import Path
import os
from alembic import command
from alembic.config import Config
import sys
from urllib.parse import urlsplit

import psycopg
from sqlalchemy.ext.asyncio import create_async_engine
from app.phr.models import ensure_phr_schema


async def phr(url):
    engine = create_async_engine(url)
    try:
        await ensure_phr_schema(engine)
    finally:
        await engine.dispose()


def main():
    url = os.environ["MIGRATION_DATABASE_URL"]
    target = urlsplit(url)
    if (os.environ.get("ENVIRONMENT") != "testing" or os.environ.get("INTEGRATION_JOB") != "TEST_ONLY"
            or target.hostname != "127.0.0.1" or target.path != "/aarogen_auth004_test"
            or target.username != "medconnect_migrator" or target.query or target.fragment):
        raise RuntimeError("Unapproved migration target")
    with psycopg.connect(url.replace("postgresql+psycopg:", "postgresql:"), autocommit=True) as db:
        if not db.execute("SELECT pg_try_advisory_lock(8829001)").fetchone()[0]:
            raise RuntimeError("Concurrent migration refused")
        if db.execute("SELECT rolsuper OR rolbypassrls OR rolcreatedb OR rolcreaterole FROM pg_roles WHERE rolname=current_user").fetchone()[0]:
            raise RuntimeError("Unexpected migrator privileges")
        command.upgrade(Config("alembic.ini"),"head")
        if sys.platform == "win32":
            asyncio.run(phr(url),loop_factory=asyncio.SelectorEventLoop)
        else:
            asyncio.run(phr(url))
        with db.transaction():
            db.execute(Path(os.environ["INTEGRATION_READER_GRANTS"]).read_text(encoding="utf-8"))
            db.execute("""GRANT USAGE ON SCHEMA mobile_notice TO aarogen_notification_worker;
                GRANT EXECUTE ON FUNCTION mobile_notice.take(),mobile_notice.finish(uuid,text,text),
                mobile_notice.dispatch_allowed(uuid,uuid,uuid,uuid,text,text),
                mobile_notice.confirm_receipt(text) TO aarogen_notification_worker;
                REVOKE INSERT, UPDATE, DELETE ON alembic_version FROM medconnect_app_user""")
            revision = db.execute("SELECT version_num FROM alembic_version").fetchone()[0]
            if revision != "0037_clinical_acceptance":
                raise RuntimeError("Unexpected revision")
        print("TEST ONLY migrated under medconnect_migrator", revision, flush=True)


if __name__ == "__main__":
    main()
