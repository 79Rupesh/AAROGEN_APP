import asyncio
from unittest.mock import AsyncMock
from uuid import uuid4

from sqlalchemy import select
import pytest

from app.phr.app import _set_patient_rls
from app.phr.documents import LimitUploads
from app.phr.models import PHRVaultObject, PHRMedicalRecord, PHRAccessLog
from test_vault_002_api import api  # noqa: F401
from vault_fixtures import vault_env  # noqa: F401


@pytest.mark.asyncio
async def test_prepublication_key_and_storage_outages(api, monkeypatch):  # noqa: F811
    a = api
    key = uuid4()
    a.svc.kms.timeout = True
    assert (await a.upload(key)).status_code == 503
    async with a.sf() as s:
        await _set_patient_rls(s, a.patient.id)
        for table in (PHRMedicalRecord, PHRVaultObject, PHRAccessLog):
            assert (await s.scalars(select(table))).all() == []
    a.svc.kms.timeout = False
    store = a.svc.vault.store_for(a.patient.id)
    with monkeypatch.context() as m:

        def unavailable(*args):
            raise TimeoutError("synthetic outage before put")

        m.setattr(store, "put", unavailable)
        assert (await a.upload(key)).status_code == 503
    assert store.objects == {}
    async with a.sf() as s:
        await _set_patient_rls(s, a.patient.id)
        pending = (await s.scalars(select(PHRVaultObject))).one()
        assert pending.state == "STAGED" and pending.staged
        assert (await a.grant(str(pending.document_id))).status_code == 409
    assert (await a.upload(key)).status_code == 201 and len(store.objects) == 1


@pytest.mark.asyncio
async def test_request_limits_release_capacity_after_timeout_or_oversize():
    def scope():
        return {
            "type": "http",
            "path": "/phr/patients/test/documents/upload",
            "client": ("fixture", 0),
        }

    downstream = AsyncMock()
    gate = LimitUploads(downstream, 10, max_active=1, per_minute=2, body_timeout=0.03)
    sent = AsyncMock()

    async def slow_body():
        await asyncio.Event().wait()

    await gate(scope(), slow_body, sent)
    assert sent.await_args_list[0].args[0]["status"] == 408 and gate.active == 0
    sent.reset_mock()
    receive = AsyncMock(return_value={"type": "http.request", "body": bytes(11)})
    await gate(scope(), receive, sent)
    assert sent.await_args_list[0].args[0]["status"] == 413 and gate.active == 0
    sent.reset_mock()
    await gate(scope(), receive, sent)
    assert sent.await_args_list[0].args[0]["status"] == 429
    downstream.assert_not_called()


@pytest.mark.asyncio
async def test_active_download_capacity_is_released_on_completion():
    entered, finish = asyncio.Event(), asyncio.Event()

    async def hold(scope, receive, send):
        entered.set()
        await finish.wait()

    gate = LimitUploads(hold, 10, max_active=1)
    scope = {
        "type": "http",
        "path": "/phr/patients/test/documents/item/download",
        "client": ("fixture", 0),
    }
    first = asyncio.create_task(gate(scope, AsyncMock(), AsyncMock()))
    try:
        await asyncio.wait_for(entered.wait(), 2)
        reply = AsyncMock()
        await gate(scope, AsyncMock(), reply)
        assert reply.await_args_list[0].args[0]["status"] == 429
    finally:
        finish.set()
        await first
    assert gate.active == 0
