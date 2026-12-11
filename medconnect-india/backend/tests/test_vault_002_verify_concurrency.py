import asyncio
import threading
from uuid import UUID
import pytest
from sqlalchemy import select

from app.phr.app import _set_patient_rls
from app.phr.models import PHRAccessLog
from app.phr.vault_maintenance import maintain
from test_vault_002_api import api, DATA  # noqa: F401
from vault_fixtures import vault_env  # noqa: F401


@pytest.mark.asyncio
async def test_atomic_grant_redemption(api):  # noqa: F811
    doc = (await api.upload()).json()["document_id"]
    token = (await api.grant(doc)).json()["token"]
    responses = await asyncio.gather(*(api.download(doc, token) for _ in range(3)))
    assert sorted(r.status_code for r in responses) == [200, 403, 403]
    assert [r.content for r in responses if r.status_code == 200] == [DATA]
    async with api.sf() as s:
        await _set_patient_rls(s, api.patient.id)
        logs = (
            await s.scalars(
                select(PHRAccessLog.action).where(PHRAccessLog.document_id == UUID(doc))
            )
        ).all()
        assert (
            logs.count("DOCUMENT_DOWNLOAD") == 1 and logs.count("DOCUMENT_DENIED") == 2
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("operation", ["REWRAP", "DELETE"])
async def test_document_changed_during_download(api, operation):  # noqa: F811
    doc = (await api.upload()).json()["document_id"]
    token = (await api.grant(doc)).json()["token"]
    started, resume = threading.Event(), threading.Event()

    def pause():
        started.set()
        assert resume.wait(12)

    store = api.svc.stores[api.patient.id]
    # Pause after the bytes have been captured to exercise the final release check.
    original_read = store.read

    def read(*args):
        result = original_read(*args)
        pause()
        return result

    store.read = read
    task = asyncio.create_task(api.download(doc, token))
    try:
        assert await asyncio.to_thread(started.wait, 10)
        if operation == "REWRAP":
            api.svc.kms.current[api.patient.id] = 2
            async with api.sf() as s:
                await maintain(
                    s, api.svc.vault, api.patient.id, UUID(doc), api.owner.id, "REWRAP"
                )
        else:
            assert (
                await api.client.delete(api.root + "/documents/" + doc, headers=api.ph)
            ).status_code == 204
    finally:
        resume.set()
    result = await task
    assert (
        result.status_code == (409 if operation == "REWRAP" else 404)
        and DATA not in result.content
    )
    store.read = original_read
    if operation == "REWRAP":
        assert (await api.download(doc, token)).content == DATA
