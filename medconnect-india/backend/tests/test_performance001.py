"""Patient history enrichment must fail closed across batches and laboratories."""

from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

from fastapi import HTTPException
import pytest

from app.booking import versioning
from app.core import database


def item(lab):
    rid = uuid4()
    return SimpleNamespace(
        tenant_id=lab, report_id=rid, order_id=uuid4(), model_dump=lambda: {"id": rid}
    )


def meta(report, stop=None):
    return dict(
        order_id=report.order_id,
        id=report.report_id,
        latest=2,
        version=1,
        stop=stop,
        issuance=None,
        content_sha256="TEST ONLY",
        pathologist_name=None,
        branch_name=str(report.tenant_id),
    )


@pytest.mark.asyncio
async def test_history_grouping_and_visibility(monkeypatch):
    a, b, db = uuid4(), uuid4(), object()
    history = [item(a) for _ in range(101)]
    history.insert(1, item(b))
    ids = {r.report_id: r for r in history}
    contexts, sizes = [], []

    async def bind(session, lab):
        assert session is db
        contexts.append(lab)

    async def fetch(session, query, **params):
        assert session is db and params["lab"] == contexts[-1]
        reports = [ids[key] for key in reversed(params["ids"])]
        assert all(r.tenant_id == contexts[-1] for r in reports)
        sizes.append(len(reports))
        return [meta(r, "ON_HOLD" if r.tenant_id == b else None) for r in reports]

    monkeypatch.setattr(database, "set_tenant_context", bind)
    monkeypatch.setattr(versioning, "rows", fetch)
    assert await versioning.patient_history_items(db, []) == []
    result = await versioning.patient_history_items(db, history)
    assert contexts == [a, b] and sizes == [100, 1, 1]
    assert [r["id"] for r in result] == list(ids)
    assert result[1]["lifecycle"] == "ON_HOLD"
    for r, source in zip(result, history):
        assert r["branch_name"] == str(source.tenant_id)
        if source.tenant_id == a:
            assert r["lifecycle"] == "SUPERSEDED"


@pytest.mark.asyncio
@pytest.mark.parametrize("failure,status", [("missing", 404), ("order", 404), ("duplicate", 409)])
async def test_history_inconsistent_enrichment(monkeypatch, failure, status):
    r = item(uuid4())
    row = meta(r)
    rows = {"order": [row | {"order_id": uuid4()}], "missing": [], "duplicate": [row, row]}
    monkeypatch.setattr(database, "set_tenant_context", AsyncMock())
    monkeypatch.setattr(versioning, "rows", AsyncMock(return_value=rows[failure]))
    with pytest.raises(HTTPException) as exc:
        await versioning.patient_history_items(object(), [r])
    assert exc.value.status_code == status


@pytest.mark.parametrize("hold", ["ON_HOLD", "WITHDRAWN"])
def test_protected_content_unavailable(hold):
    with pytest.raises(HTTPException) as exc:
        versioning._describe(meta(item(uuid4()), hold), protect=True)
    assert exc.value.status_code == 410
