from uuid import UUID, uuid4
import pytest
from sqlalchemy import select, text

from app.phr.app import _set_patient_rls
from app.phr.models import PHRRecordSource, PHRMedicalRecord, PHR_RLS_TABLES
from test_vault_002_api import api  # noqa: F401
from vault_fixtures import vault_env  # noqa: F401


@pytest.mark.asyncio
async def test_source_and_all_patient_tables_restricted_role(api):  # noqa: F811
    r = (await api.upload()).json()
    async with api.sf() as s:
        identity = (
            await s.execute(
                text(
                    "SELECT current_user,rolsuper,rolbypassrls FROM pg_roles WHERE rolname=current_user"
                )
            )
        ).one()
        assert tuple(identity) == ("medconnect_app_user", False, False)
        rows = (
            await s.execute(
                text("""
            SELECT c.relname,c.relrowsecurity,c.relforcerowsecurity FROM pg_class c
            JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='phr_sandbox' AND c.relkind='r'
        """)
            )
        ).all()
        assert {name for name, enabled, forced in rows if enabled and forced} == set(
            PHR_RLS_TABLES
        )
        assert len(rows) == len(PHR_RLS_TABLES)
        assert (await s.scalars(select(PHRRecordSource))).all() == []
        await _set_patient_rls(s, api.patient.id)
        rec = await s.get(PHRMedicalRecord, UUID(r["record_id"]))
        src = rec.source_id
        assert (
            await s.scalar(select(PHRRecordSource.id).where(PHRRecordSource.id == src))
            == src
        )
        await s.rollback()
        assert (await s.scalars(select(PHRRecordSource))).all() == []
        await _set_patient_rls(s, uuid4())
        assert (
            await s.scalar(select(PHRRecordSource.id).where(PHRRecordSource.id == src))
            is None
        )
        for table in (
            "medical_record_versions",
            "record_sources",
            "record_access_logs",
        ):
            assert not await s.scalar(
                text("SELECT has_table_privilege(current_user,:table,'UPDATE')"),
                {"table": "phr_sandbox." + table},
            )
        for name in PHR_RLS_TABLES:
            assert not await s.scalar(
                text("SELECT has_table_privilege(current_user,:table,'DELETE')"),
                {"table": "phr_sandbox." + name},
            )


@pytest.mark.asyncio
async def test_parent_patient_binding_on_restricted_insert(api):  # noqa: F811
    from sqlalchemy.exc import IntegrityError
    from app.phr.models import PHRMedicalRecordVersion

    upload = (await api.upload()).json()
    async with api.sf() as s:
        other = uuid4()
        await _set_patient_rls(s, other)
        s.add(
            PHRMedicalRecordVersion(
                record_id=UUID(upload["record_id"]),
                global_patient_id=other,
                version_number=90,
                author_user_id=api.owner.id,
                change_reason="Synthetic constraint check",
                sha256_digest="0" * 64,
            )
        )
        with pytest.raises(IntegrityError) as failed:
            await s.flush()
        assert failed.value.orig.sqlstate == "23503"
        await s.rollback()
